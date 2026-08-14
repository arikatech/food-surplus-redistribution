"""Create and publish surplus.created events."""

from __future__ import annotations

from datetime import datetime, timezone
from uuid import UUID, uuid4
from typing import Any

from common.models import (
    StorageType,
    SurplusCreatedEvent,
    Unit,
)
from publishers.mqtt_publisher import (
    publish_model_and_wait_for_match,
)

MQTT_TOPIC = "food/listings/new"


def create_surplus_event(
    *,
    donor_id: UUID,
    category_id: int,
    quantity: float,
    unit: Unit,
    storage_type: StorageType,
    available_from: datetime,
    expires_at: datetime,
    pickup_start: datetime | None,
    pickup_end: datetime | None,
    allergens: list[str],
    notes: str | None,
) -> SurplusCreatedEvent:
    """Create a surplus event using user-provided values."""

    return SurplusCreatedEvent(
        event_id=uuid4(),
        occurred_at=datetime.now(timezone.utc),
        producer_id=donor_id,
        listing_id=uuid4(),
        donor_id=donor_id,
        category_id=category_id,
        quantity=quantity,
        unit=unit,
        storage_type=storage_type,
        available_from=available_from,
        expires_at=expires_at,
        pickup_start=pickup_start,
        pickup_end=pickup_end,
        allergens=allergens,
        notes=notes,
    )


def publish_surplus_event(
    event: SurplusCreatedEvent,
) -> dict[str, Any] | None:
    """Publish a surplus event and wait for its match result."""

    return publish_model_and_wait_for_match(
        topic=MQTT_TOPIC,
        event=event,
        client_prefix="donor-publisher",
    )