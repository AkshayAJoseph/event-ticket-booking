from collections.abc import Callable
from datetime import datetime, timezone

from fastapi import HTTPException, status
from sqlalchemy import select
from sqlalchemy.orm import Session, joinedload

from app.models.booking import Booking, BookingStatus
from app.models.event import Event
from app.schemas.booking import AddSeatsRequest, BookTicketsRequest


def _utc_now() -> datetime:
    return datetime.now(timezone.utc)


def book_tickets(
    db: Session,
    event_id: int,
    user_id: int,
    payload: BookTicketsRequest,
    now_fn: Callable[[], datetime] = _utc_now,
) -> Booking:
    # Lock the event row so concurrent bookings serialize cleanly and cannot oversell
    event = db.scalar(
        select(Event)
        .where(Event.id == event_id, Event.deleted_at.is_(None))
        .with_for_update()
    )
    if not event:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Event not found.")

    if event.event_time <= now_fn():
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Cannot book tickets for an event that has already started.",
        )

    if payload.tickets > event.seats_available:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Only {event.seats_available} seat(s) available.",
        )

    event.seats_available -= payload.tickets
    booking = Booking(
        user_id=user_id,
        event_id=event.id,
        tickets=payload.tickets,
        total_price=event.ticket_price * payload.tickets,
        booked_at=now_fn(),
        status=BookingStatus.CONFIRMED.value,
    )
    db.add(booking)
    db.commit()
    db.refresh(booking)
    return booking


def add_seats(db: Session, event_id: int, payload: AddSeatsRequest) -> Event:
    event = db.scalar(
        select(Event)
        .where(Event.id == event_id, Event.deleted_at.is_(None))
        .with_for_update()
    )
    if not event:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Event not found.")

    event.seats_available += payload.seats
    event.total_seats += payload.seats
    db.commit()
    db.refresh(event)
    return event


def list_user_bookings(db: Session, user_id: int) -> list[Booking]:
    query = (
        select(Booking)
        .options(joinedload(Booking.event))
        .where(Booking.user_id == user_id)
        .order_by(Booking.booked_at.desc())
    )
    return list(db.scalars(query).all())


def cancel_booking(
    db: Session,
    booking_id: int,
    user_id: int,
    now_fn: Callable[[], datetime] = _utc_now,
) -> Booking:
    booking = db.scalar(
        select(Booking)
        .where(Booking.id == booking_id)
        .with_for_update()
    )
    if not booking:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Booking not found.")

    if booking.user_id != user_id:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="You can only cancel your own bookings.",
        )

    if booking.status == BookingStatus.CANCELLED.value:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Booking is already cancelled.",
        )

    event = db.scalar(
        select(Event).where(Event.id == booking.event_id).with_for_update()
    )
    if event.event_time <= now_fn():
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Cannot cancel a booking after the event has started.",
        )

    booking.status = BookingStatus.CANCELLED.value
    event.seats_available += booking.tickets
    db.commit()
    db.refresh(booking)
    return booking