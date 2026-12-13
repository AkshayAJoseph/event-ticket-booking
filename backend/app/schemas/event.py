from datetime import datetime, timezone
from decimal import Decimal

from pydantic import BaseModel, ConfigDict, Field, field_validator


def _ensure_utc(value: datetime | None) -> datetime | None:
    if value is None:
        return None
    if value.tzinfo is None:
        return value.replace(tzinfo=timezone.utc)
    return value.astimezone(timezone.utc)


class EventCreate(BaseModel):
    event_code: str = Field(min_length=1, max_length=50)
    name: str = Field(min_length=1, max_length=200)
    venue: str = Field(min_length=1, max_length=200)
    category: str = Field(min_length=1, max_length=50)
    event_time: datetime
    ticket_price: Decimal = Field(ge=0, decimal_places=2)
    seats_available: int = Field(ge=0)

    @field_validator("event_code")
    @classmethod
    def normalize_code(cls, v: str) -> str:
        return v.strip().upper()

    @field_validator("event_time")
    @classmethod
    def normalize_time(cls, v: datetime) -> datetime:
        return _ensure_utc(v)


class EventUpdate(BaseModel):
    event_code: str | None = Field(default=None, min_length=1, max_length=50)
    name: str | None = Field(default=None, min_length=1, max_length=200)
    venue: str | None = Field(default=None, min_length=1, max_length=200)
    category: str | None = Field(default=None, min_length=1, max_length=50)
    event_time: datetime | None = None
    ticket_price: Decimal | None = Field(default=None, ge=0, decimal_places=2)
    seats_available: int | None = Field(default=None, ge=0)

    @field_validator("event_code")
    @classmethod
    def normalize_code(cls, v: str | None) -> str | None:
        return v.strip().upper() if v is not None else None

    @field_validator("event_time")
    @classmethod
    def normalize_time(cls, v: datetime | None) -> datetime | None:
        return _ensure_utc(v)


class EventResponse(BaseModel):
    id: int
    event_code: str
    name: str
    venue: str
    category: str
    event_time: datetime
    ticket_price: Decimal
    seats_available: int
    total_seats: int

    model_config = ConfigDict(from_attributes=True)