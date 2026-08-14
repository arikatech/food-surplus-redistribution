from datetime import datetime, timedelta, timezone
from uuid import uuid4

import pytest
from pydantic import ValidationError

from common.models import StorageType, SurplusCreatedEvent, Unit


def test_surplus_event_rejects_invalid_expiry() -> None:
    now = datetime.now(timezone.utc)
    with pytest.raises(ValidationError):
        SurplusCreatedEvent(
            event_id=uuid4(),
            occurred_at=now,
            producer_id=uuid4(),
            listing_id=uuid4(),
            donor_id=uuid4(),
            category_id=1,
            quantity=10,
            unit=Unit.ITEM,
            storage_type=StorageType.AMBIENT,
            available_from=now,
            expires_at=now - timedelta(minutes=1),
        )
