"""Shared event contracts for publishers and the processor."""

from datetime import datetime
from enum import Enum
from typing import Literal
from uuid import UUID

from pydantic import BaseModel, Field, model_validator


class Unit(str, Enum):
    KG = "KG"
    ITEM = "ITEM"
    PORTION = "PORTION"


class StorageType(str, Enum):
    AMBIENT = "AMBIENT"
    CHILLED = "CHILLED"
    FROZEN = "FROZEN"


class BaseEvent(BaseModel):
    event_id: UUID
    event_type: str
    occurred_at: datetime
    producer_id: UUID
    schema_version: Literal["1.0"] = "1.0"


class SurplusCreatedEvent(BaseEvent):
    event_type: Literal["surplus.created"] = "surplus.created"
    listing_id: UUID
    donor_id: UUID
    category_id: int = Field(gt=0)
    quantity: float = Field(gt=0)
    unit: Unit
    storage_type: StorageType
    available_from: datetime
    expires_at: datetime
    pickup_start: datetime | None = None
    pickup_end: datetime | None = None
    allergens: list[str] = Field(default_factory=list)
    notes: str | None = Field(default=None, max_length=1000)

    @model_validator(mode="after")
    def validate_times(self) -> "SurplusCreatedEvent":
        if self.expires_at <= self.available_from:
            raise ValueError("expires_at must be later than available_from")
        if self.pickup_start and self.pickup_end and self.pickup_end <= self.pickup_start:
            raise ValueError("pickup_end must be later than pickup_start")
        return self


class RecipientRequestCreatedEvent(BaseEvent):
    event_type: Literal["request.created"] = "request.created"
    request_id: UUID
    recipient_id: UUID
    category_id: int = Field(gt=0)
    required_quantity: float = Field(gt=0)
    unit: Unit
    valid_until: datetime
    priority: int = Field(default=3, ge=1, le=5)
    accepted_storage_types: list[StorageType] = Field(default_factory=list)
    notes: str | None = Field(default=None, max_length=1000)


class DeliveryStatusEvent(BaseEvent):
    event_type: Literal["delivery.status"] = "delivery.status"
    delivery_id: UUID
    status: Literal["ASSIGNED", "PICKED_UP", "DELIVERED", "FAILED", "CANCELLED"]
    note: str | None = Field(default=None, max_length=500)
