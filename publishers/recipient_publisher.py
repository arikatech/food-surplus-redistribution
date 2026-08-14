"""Create and publish request.created events."""

from __future__ import annotations

from datetime import datetime, timezone
from uuid import UUID, uuid4
from typing import Any

from common.models import (
    RecipientRequestCreatedEvent,
    StorageType,
    Unit,
)
from publishers.mqtt_publisher import (
    publish_model_and_wait_for_match,
)


MQTT_TOPIC = "food/requests/new"


def create_recipient_request_event(
    *,
    recipient_id: UUID,
    category_id: int,
    required_quantity: float,
    unit: Unit,
    valid_until: datetime,
    priority: int,
    accepted_storage_types: list[StorageType],
    notes: str | None,
) -> RecipientRequestCreatedEvent:
    """Create a recipient request using user-provided values."""

    return RecipientRequestCreatedEvent(
        event_id=uuid4(),
        occurred_at=datetime.now(timezone.utc),
        producer_id=recipient_id,
        request_id=uuid4(),
        recipient_id=recipient_id,
        category_id=category_id,
        required_quantity=required_quantity,
        unit=unit,
        valid_until=valid_until,
        priority=priority,
        accepted_storage_types=accepted_storage_types,
        notes=notes,
    )


def publish_recipient_request_event(
    event: RecipientRequestCreatedEvent,
) -> dict[str, Any] | None:
    """Publish a request and wait for its match result."""

    return publish_model_and_wait_for_match(
        topic=MQTT_TOPIC,
        event=event,
        client_prefix="recipient-publisher",
    )