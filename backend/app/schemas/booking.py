from datetime import datetime
from decimal import Decimal

from pydantic import BaseModel, ConfigDict, Field, StrictInt


class BookTicketsRequest(BaseModel):
    tickets: StrictInt = Field(ge=1)


class AddSeatsRequest(BaseModel):
    seats: StrictInt = Field(ge=1)


class EventSummary(BaseModel):
    id: int
    event_code: str
    name: str
    venue: str
    category: str
    event_time: datetime
    deleted_at: datetime | None = None

    model_config = ConfigDict(from_attributes=True)


class BookingResponse(BaseModel):
    id: int
    user_id: int
    event_id: int
    tickets: int
    total_price: Decimal
    booked_at: datetime
    status: str
    event: EventSummary

    model_config = ConfigDict(from_attributes=True)