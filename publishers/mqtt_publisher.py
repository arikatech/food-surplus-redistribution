"""Shared MQTT publication and match-response utilities."""

from __future__ import annotations

import json
import os
from threading import Event
from typing import Any
from uuid import uuid4

import paho.mqtt.client as mqtt
from dotenv import load_dotenv
from pydantic import BaseModel


load_dotenv()

MQTT_HOST = os.getenv("MQTT_HOST", "localhost")
MQTT_PORT = int(os.getenv("MQTT_PORT", "1883"))

MATCH_RESULT_TOPIC = "food/matches/result"


class MqttPublicationError(RuntimeError):
    """Raised when an MQTT event cannot be published."""


def result_belongs_to_event(
    payload: dict[str, Any],
    event: BaseModel,
) -> bool:
    """
    Determine whether a match response belongs to an event.

    Supports several possible correlation fields so the menu
    remains compatible with the current processor payload.
    """

    event_id = str(getattr(event, "event_id"))

    possible_trigger_ids = [
        payload.get("trigger_event_id"),
        payload.get("source_event_id"),
        payload.get("event_id"),
    ]

    if event_id in {
        str(value)
        for value in possible_trigger_ids
        if value is not None
    }:
        return True

    listing_id = getattr(event, "listing_id", None)

    if listing_id is not None:
        payload_listing_id = payload.get("listing_id")

        if (
            payload_listing_id is not None
            and str(payload_listing_id) == str(listing_id)
        ):
            return True

    request_id = getattr(event, "request_id", None)

    if request_id is not None:
        payload_request_id = payload.get("request_id")

        if (
            payload_request_id is not None
            and str(payload_request_id) == str(request_id)
        ):
            return True

    candidates = payload.get("candidates", [])

    for candidate in candidates:
        if (
            listing_id is not None
            and str(candidate.get("listing_id"))
            == str(listing_id)
        ):
            return True

        if (
            request_id is not None
            and str(candidate.get("request_id"))
            == str(request_id)
        ):
            return True

    return False


def publish_model_and_wait_for_match(
    topic: str,
    event: BaseModel,
    *,
    client_prefix: str,
    timeout_seconds: float = 8.0,
) -> dict[str, Any] | None:
    """
    Subscribe to match results, publish an event, and wait for
    the corresponding processor response.
    """

    payload = event.model_dump_json()

    response_received = Event()
    connected = Event()

    matching_result: dict[str, Any] | None = None

    def on_connect(
        client: mqtt.Client,
        userdata: Any,
        flags: Any,
        reason_code: Any,
        properties: Any,
    ) -> None:
        if reason_code != 0:
            return

        client.subscribe(
            MATCH_RESULT_TOPIC,
            qos=1,
        )

        connected.set()

    def on_message(
        client: mqtt.Client,
        userdata: Any,
        message: mqtt.MQTTMessage,
    ) -> None:
        nonlocal matching_result

        if message.topic != MATCH_RESULT_TOPIC:
            return

        try:
            result_payload = json.loads(
                message.payload.decode("utf-8")
            )
        except (UnicodeDecodeError, json.JSONDecodeError):
            return

        if result_belongs_to_event(
            result_payload,
            event,
        ):
            matching_result = result_payload
            response_received.set()

    client = mqtt.Client(
        callback_api_version=mqtt.CallbackAPIVersion.VERSION2,
        client_id=f"{client_prefix}-{uuid4()}",
    )

    client.on_connect = on_connect
    client.on_message = on_message

    loop_started = False

    try:
        client.connect(
            MQTT_HOST,
            MQTT_PORT,
            keepalive=60,
        )

        client.loop_start()
        loop_started = True

        if not connected.wait(timeout=5):
            raise MqttPublicationError(
                "The MQTT client connected, but could not "
                "subscribe to the matching-result topic."
            )

        publication = client.publish(
            topic=topic,
            payload=payload,
            qos=1,
        )

        publication.wait_for_publish()

        if publication.rc != mqtt.MQTT_ERR_SUCCESS:
            raise MqttPublicationError(
                "MQTT publication failed with code "
                f"{publication.rc}."
            )

        print()
        print("[PUBLISHED]")
        print(f"Topic: {topic}")

        print()
        print("Waiting for the matching processor...")

        response_received.wait(
            timeout=timeout_seconds
        )

        return matching_result

    except OSError as error:
        raise MqttPublicationError(
            f"Could not connect to MQTT broker at "
            f"{MQTT_HOST}:{MQTT_PORT}."
        ) from error

    finally:
        if loop_started:
            client.loop_stop()

        client.disconnect()


def publish_model(
    topic: str,
    event: BaseModel,
    *,
    client_prefix: str,
) -> None:
    """
    Publish without waiting for a result.

    Retained for scripts that do not need synchronous feedback.
    """

    publish_model_and_wait_for_match(
        topic=topic,
        event=event,
        client_prefix=client_prefix,
        timeout_seconds=0,
    )