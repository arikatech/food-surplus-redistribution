"""Handle validated surplus.created events."""

from __future__ import annotations

import json

from mysql.connector import IntegrityError

from common.mariadb import get_connection
from common.models import SurplusCreatedEvent


class EventAlreadyProcessedError(Exception):
    """Raised when an event_id already exists in processed_event."""


def handle_surplus_created(event: SurplusCreatedEvent) -> None:
    connection = get_connection()
    cursor = connection.cursor()

    try:
        connection.start_transaction()

        # 1. Claim the event.
        try:
            cursor.execute(
                """
                INSERT INTO processed_event (
                    event_id,
                    event_type,
                    processing_status,
                    received_at
                )
                VALUES (
                    %s,
                    %s,
                    'RECEIVED',
                    UTC_TIMESTAMP()
                )
                """,
                (
                    str(event.event_id),
                    event.event_type,
                ),
            )

        except IntegrityError as error:
            if error.errno == 1062:
                raise EventAlreadyProcessedError(
                    f"Event {event.event_id} was already processed"
                ) from error

            raise

        # 2. Insert the actual food listing.
        cursor.execute(
        """
        INSERT INTO food_listing (
            listing_id,
            source_event_id,
            donor_id,
            category_id,
            quantity,
            unit,
            available_from,
            expires_at,
            pickup_start,
            pickup_end,
            status
        )
        VALUES (
            %s, %s, %s, %s, %s, %s,
            %s, %s, %s, %s, %s
        )
        """,
        (
            str(event.listing_id),
            str(event.event_id),
            str(event.donor_id),
            event.category_id,
            event.quantity,
            event.unit.value,
            event.available_from,
            event.expires_at,
            event.pickup_start,
            event.pickup_end,
            "AVAILABLE",
        ),
    )

        # 3. Mark the event as completed.
        cursor.execute(
            """
            UPDATE processed_event
            SET
                processing_status = 'COMPLETED',
                completed_at = UTC_TIMESTAMP(),
                error_message = NULL
            WHERE event_id = %s
            """,
            (str(event.event_id),),
        )

        connection.commit()

    except Exception:
        connection.rollback()
        raise

    finally:
        cursor.close()
        connection.close()