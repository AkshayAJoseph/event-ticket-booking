from collections.abc import Callable
from datetime import datetime, timezone
from decimal import Decimal

from fastapi import HTTPException, status
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models.event import Event
from app.schemas.event import EventCreate, EventUpdate


def _utc_now() -> datetime:
    return datetime.now(timezone.utc)


def _ensure_unique_code(db: Session, event_code: str, exclude_id: int | None = None) -> None:
    query = select(Event).where(Event.event_code == event_code)
    if exclude_id is not None:
        query = query.where(Event.id != exclude_id)
    if db.scalar(query):
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail=f"Event code '{event_code}' already exists.",
        )


def get_active_event_or_404(db: Session, event_id: int) -> Event:
    event = db.scalar(
        select(Event).where(Event.id == event_id, Event.deleted_at.is_(None))
    )
    if not event:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Event not found.",
        )
    return event


def create_event(db: Session, payload: EventCreate) -> Event:
    _ensure_unique_code(db, payload.event_code)

    event = Event(
        event_code=payload.event_code,
        name=payload.name.strip(),
        venue=payload.venue.strip(),
        category=payload.category.strip().lower(),
        event_time=payload.event_time,
        ticket_price=payload.ticket_price,
        seats_available=payload.seats_available,
        total_seats=payload.seats_available,
    )
    db.add(event)
    db.commit()
    db.refresh(event)
    return event


def list_upcoming_events(
    db: Session, now_fn: Callable[[], datetime] = _utc_now
) -> list[Event]:
    now = now_fn()
    query = (
        select(Event)
        .where(Event.deleted_at.is_(None), Event.event_time > now)
        .order_by(Event.event_time.asc())
    )
    return list(db.scalars(query).all())


def search_events(
    db: Session,
    name: str | None = None,
    venue: str | None = None,
    category: str | None = None,
    start_date: datetime | None = None,
    end_date: datetime | None = None,
    min_price: Decimal | None = None,
    max_price: Decimal | None = None,
) -> list[Event]:
    query = select(Event).where(Event.deleted_at.is_(None))

    if name:
        query = query.where(Event.name.ilike(f"%{name.strip()}%"))
    if venue:
        query = query.where(Event.venue.ilike(f"%{venue.strip()}%"))
    if category:
        query = query.where(Event.category.ilike(category.strip()))
    if start_date:
        query = query.where(Event.event_time >= start_date)
    if end_date:
        query = query.where(Event.event_time <= end_date)
    if min_price is not None:
        query = query.where(Event.ticket_price >= min_price)
    if max_price is not None:
        query = query.where(Event.ticket_price <= max_price)

    return list(db.scalars(query.order_by(Event.event_time.asc())).all())


def update_event(db: Session, event_id: int, payload: EventUpdate) -> Event:
    event = get_active_event_or_404(db, event_id)
    updates = payload.model_dump(exclude_unset=True)

    if "event_code" in updates and updates["event_code"] != event.event_code:
        _ensure_unique_code(db, updates["event_code"], exclude_id=event.id)

    for field, value in updates.items():
        if field == "category" and isinstance(value, str):
            value = value.strip().lower()
        elif isinstance(value, str) and field in {"name", "venue"}:
            value = value.strip()
        setattr(event, field, value)

    if "seats_available" in updates and event.seats_available > event.total_seats:
        event.total_seats = event.seats_available

    db.commit()
    db.refresh(event)
    return event


def soft_delete_event(
    db: Session, event_id: int, now_fn: Callable[[], datetime] = _utc_now
) -> None:
    event = get_active_event_or_404(db, event_id)
    event.deleted_at = now_fn()
    db.commit()