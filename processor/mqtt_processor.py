"""MQTT subscriber that validates and processes food-surplus events."""

from __future__ import annotations

import json
import os
from datetime import datetime, timezone
from typing import Any
from urllib.parse import quote_plus
from decimal import Decimal
from uuid import uuid4

import paho.mqtt.client as mqtt
from dotenv import load_dotenv
from pydantic import ValidationError
from pymongo import MongoClient
from pymongo.errors import DuplicateKeyError

from common.models import ( RecipientRequestCreatedEvent, SurplusCreatedEvent,)
from handlers.surplus_created_handler import ( EventAlreadyProcessedError, handle_surplus_created,)
from handlers.request_created_handler import ( RequestEventAlreadyProcessedError, handle_request_created,)
from processor.matching_service import ( find_matches_for_listing, find_matches_for_request, )
from processor.neo4j_service import ( close_neo4j_driver, upsert_donor_supply_graph, upsert_recipient_need_graph)
load_dotenv()


# ------------------------------------------------------------------
# Configuration
# ------------------------------------------------------------------

MQTT_HOST = os.getenv("MQTT_HOST", "localhost")
MQTT_PORT = int(os.getenv("MQTT_PORT", "1883"))

MONGO_USERNAME = os.environ["MONGO_ROOT_USERNAME"]
MONGO_PASSWORD = os.environ["MONGO_ROOT_PASSWORD"]
MONGO_DATABASE = os.getenv(
    "MONGO_DATABASE",
    "food_surplus_events",
)

MONGO_URI = (
    f"mongodb://{quote_plus(MONGO_USERNAME)}:"
    f"{quote_plus(MONGO_PASSWORD)}@localhost:27017/"
    f"?authSource=admin"
)


# ------------------------------------------------------------------
# MongoDB
# ------------------------------------------------------------------

mongo_client = MongoClient(MONGO_URI)
database = mongo_client[MONGO_DATABASE]

raw_events = database["raw_events"]
processing_logs = database["processing_logs"]
match_explanations = database["match_explanations"]

# ------------------------------------------------------------------
# MQTT topics
# ------------------------------------------------------------------

TOPICS = [
    ("food/listings/new", 1),
    ("food/requests/new", 1),
]

EXPECTED_EVENT_TYPES = {
    "food/listings/new": "surplus.created",
    "food/requests/new": "request.created",
}


# ------------------------------------------------------------------
# Helper functions
# ------------------------------------------------------------------

def utc_now() -> datetime:
    """Return the current UTC datetime."""

    return datetime.now(timezone.utc)

def make_mongo_safe(value: Any) -> Any:
    """Convert MariaDB values into MongoDB-compatible values."""

    if isinstance(value, Decimal):
        return float(value)

    if isinstance(value, dict):
        return {
            key: make_mongo_safe(item)
            for key, item in value.items()
        }

    if isinstance(value, list):
        return [
            make_mongo_safe(item)
            for item in value
        ]

    return value

def make_json_safe(value: Any) -> Any:
    """Convert database values into JSON-compatible values."""

    if isinstance(value, Decimal):
        return float(value)

    if isinstance(value, datetime):
        return value.isoformat()

    if isinstance(value, dict):
        return {
            key: make_json_safe(item)
            for key, item in value.items()
        }

    if isinstance(value, list):
        return [
            make_json_safe(item)
            for item in value
        ]

    return value

def validate_topic_and_event_type(
    topic: str,
    payload: dict[str, Any],
) -> None:
    """Ensure that an event was published to the correct MQTT topic."""

    expected_event_type = EXPECTED_EVENT_TYPES.get(topic)

    if expected_event_type is None:
        raise ValueError(f"Unsupported MQTT topic: {topic!r}")

    actual_event_type = payload.get("event_type")

    if actual_event_type != expected_event_type:
        raise ValueError(
            f"Topic {topic!r} expects event_type "
            f"{expected_event_type!r}, but received "
            f"{actual_event_type!r}"
        )


def validate_event(
    payload: dict[str, Any],
) -> SurplusCreatedEvent | RecipientRequestCreatedEvent:
    """Select and apply the correct Pydantic event model."""

    event_type = payload.get("event_type")

    if event_type == "surplus.created":
        return SurplusCreatedEvent.model_validate(payload)

    if event_type == "request.created":
        return RecipientRequestCreatedEvent.model_validate(payload)

    raise ValueError(f"Unsupported event_type: {event_type!r}")


def process_validated_event(
    event: SurplusCreatedEvent | RecipientRequestCreatedEvent,
) -> list[dict[str, Any]]:
    """Process an event and search for compatible matches."""

    if isinstance(event, SurplusCreatedEvent):
        # 1. Store the listing in MariaDB.
        handle_surplus_created(event)

        # 2. Synchronise donor-category information to Neo4j.
        try:
            graph_result = upsert_donor_supply_graph(
                donor_id=str(event.donor_id),
                category_id=int(event.category_id),
            )

            print(
                "[NEO4J] Relationship created or updated: "
                f"{graph_result['donor_name']} "
                f"-[:CAN_SUPPLY]-> "
                f"{graph_result['category_name']}"
            )

        except Exception as error:
            print(
                "[NEO4J WARNING] Listing was saved in MariaDB, "
                "but CAN_SUPPLY synchronisation failed."
            )
            print(f"[NEO4J WARNING] Reason: {error}")

        # 3. Find compatible recipient requests.
        return find_matches_for_listing(
            str(event.listing_id)
        )


    if isinstance(event, RecipientRequestCreatedEvent):
        # 1. Store the request in MariaDB.
        handle_request_created(event)

        # 2. Synchronise recipient-category data to Neo4j.
        try:
            graph_result = upsert_recipient_need_graph(
                recipient_id=str(event.recipient_id),
                category_id=int(event.category_id),
            )

            print(
                "[NEO4J] Relationship created or updated: "
                f"{graph_result['recipient_name']} "
                f"-[:NEEDS]-> "
                f"{graph_result['category_name']}"
            )

        except Exception as error:
            print(
                "[NEO4J WARNING] Request was saved in MariaDB, "
                "but NEEDS synchronisation failed."
            )
            print(f"[NEO4J WARNING] Reason: {error}")

        # 3. Find compatible surplus listings.
        return find_matches_for_request(
            str(event.request_id)
        )

    raise ValueError(
        f"No event handler exists for {type(event).__name__}"
    )


def write_processing_log(
    *,
    event_id: str | None,
    topic: str,
    status: str,
    message: str,
) -> None:
    """Write the result of a processing attempt to MongoDB."""

    processing_logs.insert_one(
        {
            "event_id": event_id,
            "topic": topic,
            "processor": "mqtt-processor",
            "status": status,
            "message": message,
            "processed_at": utc_now(),
        }
    )

def save_match_explanation(
    *,
    trigger_event_id: str,
    trigger_event_type: str,
    matches: list[dict[str, Any]],
) -> None:
    """Save matching results and explanations in MongoDB."""

    document = {
        "trigger_event_id": trigger_event_id,
        "trigger_event_type": trigger_event_type,
        "candidate_count": len(matches),
        "candidates": make_mongo_safe(matches),
        "generated_at": utc_now(),
    }

    match_explanations.replace_one(
        {
            "trigger_event_id": trigger_event_id,
        },
        document,
        upsert=True,
    )

def publish_match_results(
    client: mqtt.Client,
    *,
    trigger_event_id: str,
    trigger_event_type: str,
    matches: list[dict[str, Any]],
) -> None:
    """Publish matching results through MQTT."""

    if not matches:
        print(
            "[MATCH PUBLISH] No candidates to publish"
        )
        return

    match_event = {
        "event_id": str(uuid4()),
        "event_type": "match.suggested",
        "occurred_at": utc_now().isoformat(),
        "producer_id": (
            "30000000-0000-0000-0000-"
            "000000000001"
        ),
        "schema_version": "1.0",
        "trigger_event_id": trigger_event_id,
        "trigger_event_type": trigger_event_type,
        "candidate_count": len(matches),
        "candidates": make_json_safe(matches),
    }

    result = client.publish(
        "food/matches/result",
        json.dumps(match_event),
        qos=1,
    )

    if result.rc != mqtt.MQTT_ERR_SUCCESS:
        raise RuntimeError(
            "Failed to publish matching result. "
            f"MQTT return code: {result.rc}"
        )

    print(
        f"[MATCH PUBLISHED] Published "
        f"{len(matches)} candidate(s) to "
        "food/matches/result"
    )


def update_raw_event_status(
    *,
    event_id: str,
    status: str,
    extra_fields: dict[str, Any] | None = None,
) -> None:
    """Update the processing status of a MongoDB raw event."""

    fields: dict[str, Any] = {
        "_processing_status": status,
        "_last_processing_attempt": utc_now(),
    }

    if extra_fields:
        fields.update(extra_fields)

    raw_events.update_one(
        {"event_id": event_id},
        {"$set": fields},
    )


def publish_dead_letter(
    client: mqtt.Client,
    *,
    original_topic: str,
    raw_payload: str,
    reason: str,
) -> None:
    """Publish an invalid event to the dead-letter topic."""

    dead_letter = {
        "original_topic": original_topic,
        "raw_payload": raw_payload,
        "reason": reason,
        "rejected_at": utc_now().isoformat(),
    }

    result = client.publish(
        "food/dead-letter",
        json.dumps(dead_letter),
        qos=1,
    )

    if result.rc != mqtt.MQTT_ERR_SUCCESS:
        print(
            "[WARNING] Failed to publish event to dead-letter topic. "
            f"MQTT code: {result.rc}"
        )


# ------------------------------------------------------------------
# MQTT callbacks
# ------------------------------------------------------------------

def on_connect(
    client: mqtt.Client,
    userdata: Any,
    flags: mqtt.ConnectFlags,
    reason_code: mqtt.ReasonCode,
    properties: mqtt.Properties | None,
) -> None:
    """Subscribe to event topics after connecting to Mosquitto."""

    if reason_code.is_failure:
        print(f"[ERROR] MQTT connection failed: {reason_code}")
        return

    print(
        f"[OK] Connected to MQTT broker at "
        f"{MQTT_HOST}:{MQTT_PORT}"
    )

    for topic, qos in TOPICS:
        client.subscribe(topic, qos=qos)
        print(f"[SUBSCRIBED] {topic}")


def on_message(
    client: mqtt.Client,
    userdata: Any,
    message: mqtt.MQTTMessage,
) -> None:
    """Validate, store and process one MQTT event."""

    raw_payload = message.payload.decode(
        "utf-8",
        errors="replace",
    )

    topic = message.topic
    event_id: str | None = None

    print(f"\n[RECEIVED] Topic: {topic}")
    print(raw_payload)

    try:
        # ----------------------------------------------------------
        # 1. Decode JSON
        # ----------------------------------------------------------

        parsed_payload = json.loads(raw_payload)

        if not isinstance(parsed_payload, dict):
            raise ValueError(
                "The MQTT payload must be a JSON object"
            )

        event_id_value = parsed_payload.get("event_id")

        if event_id_value is not None:
            event_id = str(event_id_value)

        # ----------------------------------------------------------
        # 2. Check topic routing
        # ----------------------------------------------------------

        validate_topic_and_event_type(
            topic,
            parsed_payload,
        )

        # ----------------------------------------------------------
        # 3. Validate with Pydantic
        # ----------------------------------------------------------

        validated_event = validate_event(parsed_payload)
        event_id = str(validated_event.event_id)

        # ----------------------------------------------------------
        # 4. Store raw event in MongoDB
        # ----------------------------------------------------------

        document = validated_event.model_dump(mode="json")
        document["_received_topic"] = topic
        document["_received_at"] = utc_now()
        document["_processing_status"] = "VALIDATED"

        try:
            raw_events.insert_one(document)
            raw_event_status = "STORED"

            print(
                f"[RAW STORED] Event "
                f"{validated_event.event_id}"
            )

        except DuplicateKeyError:
            raw_event_status = "ALREADY_STORED"

            print(
                f"[RAW DUPLICATE] Event "
                f"{validated_event.event_id} already exists "
                "in MongoDB"
            )

        # ----------------------------------------------------------
        # 5. Process event in MariaDB
        # ----------------------------------------------------------

        try:
            matches = process_validated_event(validated_event)
            save_match_explanation(
            trigger_event_id=str(validated_event.event_id),
            trigger_event_type=validated_event.event_type,
            matches=matches
            )
            publish_match_results(
                client,
                trigger_event_id=str(validated_event.event_id),
                trigger_event_type=validated_event.event_type,
                matches=matches,
            )
            
            if not matches:
                print("[MATCHING] No compatible matches found")

            else:
                print(
                    f"[MATCHING] Found {len(matches)} "
                    "compatible match(es)"
                )

                for position, match in enumerate(
                    matches,
                    start=1,
                ):
                    print(
                        f"[MATCH {position}] "
                        f"listing={match['listing_id']} "
                        f"request={match['request_id']} "
                        f"quantity={match['suggested_quantity']} "
                        f"{match['unit']} "
                        f"priority={match['priority']}"
                    )

        except (
            EventAlreadyProcessedError,
            RequestEventAlreadyProcessedError,
        ):
            print(
                f"[DUPLICATE] Event "
                f"{validated_event.event_id} was already "
                "processed in MariaDB"
            )

            update_raw_event_status(
                event_id=event_id,
                status="DUPLICATE",
            )

            write_processing_log(
                event_id=event_id,
                topic=topic,
                status="DUPLICATE",
                message=(
                    "Event already exists in MariaDB "
                    "processed_event"
                ),
            )

            return

        # ----------------------------------------------------------
        # 6. Mark successful processing
        # ----------------------------------------------------------

        update_raw_event_status(
            event_id=event_id,
            status="PROCESSED",
            extra_fields={
                "_processed_at": utc_now(),
            },
        )

        write_processing_log(
            event_id=event_id,
            topic=topic,
            status="SUCCESS",
            message=(
                "Event validated, stored and processed "
                f"successfully. Raw event status: "
                f"{raw_event_status}"
            ),
        )

        print(
            f"[OK] Processed event "
            f"{validated_event.event_id}"
        )

    except (
        json.JSONDecodeError,
        ValidationError,
        ValueError,
    ) as error:
        # Invalid JSON, invalid Pydantic fields, wrong topic,
        # unsupported event type, etc.

        reason = str(error)

        print(f"[REJECTED] {reason}")

        write_processing_log(
            event_id=event_id,
            topic=topic,
            status="REJECTED",
            message=reason,
        )

        publish_dead_letter(
            client,
            original_topic=topic,
            raw_payload=raw_payload,
            reason=reason,
        )

    except Exception as error:
        # Database outage, programming error or another
        # unexpected failure.

        reason = f"Unexpected processing error: {error}"

        print(f"[FAILED] {reason}")

        if event_id is not None:
            update_raw_event_status(
                event_id=event_id,
                status="FAILED",
                extra_fields={
                    "_failure_reason": reason,
                },
            )

        write_processing_log(
            event_id=event_id,
            topic=topic,
            status="FAILED",
            message=reason,
        )


# ------------------------------------------------------------------
# Application entry point
# ------------------------------------------------------------------

def main() -> None:
    """Start the MQTT processor."""

    raw_events.create_index(
        "event_id",
        unique=True,
    )

    processing_logs.create_index("event_id")
    processing_logs.create_index("processed_at")
    match_explanations.create_index("trigger_event_id", unique=True, )
    match_explanations.create_index("generated_at")

    client = mqtt.Client(
        callback_api_version=mqtt.CallbackAPIVersion.VERSION2,
        client_id="food-surplus-processor",
    )

    client.on_connect = on_connect
    client.on_message = on_message

    print("[STARTING] Food-surplus MQTT processor")

    client.connect(
        MQTT_HOST,
        MQTT_PORT,
        keepalive=60,
    )

    try:
        client.loop_forever()

    except KeyboardInterrupt:
        print("\n[STOPPING] Processor stopped by user")

    finally:
        client.disconnect()
        mongo_client.close()
        close_neo4j_driver()


if __name__ == "__main__":
    main()