"""Handle validated request.created events."""

from __future__ import annotations

from mysql.connector import IntegrityError

from common.mariadb import get_connection
from common.models import RecipientRequestCreatedEvent


class RequestEventAlreadyProcessedError(Exception):
    """Raised when a request event already exists in processed_event."""


def handle_request_created(
    event: RecipientRequestCreatedEvent,
) -> None:
    """Create a recipient request from a validated MQTT event."""

    connection = get_connection()
    cursor = connection.cursor()

    try:
        connection.start_transaction()

        # ----------------------------------------------------------
        # 1. Claim the event
        # ----------------------------------------------------------

        try:
            cursor.execute(
                """
                INSERT INTO processed_event (
                    event_id,
                    event_type,
                    processing_status
                )
                VALUES (%s, %s, 'RECEIVED')
                """,
                (
                    str(event.event_id),
                    event.event_type,
                ),
            )

        except IntegrityError as error:
            if error.errno == 1062:
                raise RequestEventAlreadyProcessedError(
                    f"Event {event.event_id} was already processed"
                ) from error

            raise

        # ----------------------------------------------------------
        # 2. Create the recipient request
        # ----------------------------------------------------------

        cursor.execute(
            """
            INSERT INTO recipient_request (
                request_id,
                source_event_id,
                recipient_id,
                category_id,
                required_quantity,
                unit,
                valid_until,
                priority,
                status
            )
            VALUES (
                %s, %s, %s, %s, %s,
                %s, %s, %s, 'OPEN'
            )
            """,
            (
                str(event.request_id),
                str(event.event_id),
                str(event.recipient_id),
                event.category_id,
                event.required_quantity,
                event.unit.value,
                event.valid_until,
                event.priority,
            ),
        )

        # ----------------------------------------------------------
        # 3. Mark event as completed
        # ----------------------------------------------------------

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