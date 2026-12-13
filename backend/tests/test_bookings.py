from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timedelta, timezone
from decimal import Decimal

from fastapi import HTTPException

from app.models.event import Event
from app.models.user import User, UserRole
from app.security import create_access_token, hash_password
from tests.conftest import TestingSessionLocal


def _future_iso(days: int = 5) -> str:
    return (datetime.now(timezone.utc) + timedelta(days=days)).isoformat()


def _past_iso(days: int = 2) -> str:
    return (datetime.now(timezone.utc) - timedelta(days=days)).isoformat()


def _create_event(client, admin_headers, **overrides) -> dict:
    payload = {
        "event_code": "BK-101",
        "name": "Symphony Live",
        "venue": "Grand Hall",
        "category": "concert",
        "event_time": _future_iso(5),
        "ticket_price": "500.00",
        "seats_available": 10,
    }
    payload.update(overrides)
    res = client.post("/api/events", json=payload, headers=admin_headers)
    assert res.status_code == 201
    return res.json()


def test_user_can_book_tickets_and_price_is_snapshotted(client, admin_headers, user_headers):
    event = _create_event(client, admin_headers, ticket_price="500.00", seats_available=10)

    book_res = client.post(
        f"/api/events/{event['id']}/book", json={"tickets": 2}, headers=user_headers
    )
    assert book_res.status_code == 201
    booking = book_res.json()
    assert booking["tickets"] == 2
    assert Decimal(str(booking["total_price"])) == Decimal("1000.00")
    assert booking["status"] == "confirmed"

    # Admin raises price later; existing booking must keep the original total_price
    client.put(
        f"/api/events/{event['id']}", json={"ticket_price": "900.00"}, headers=admin_headers
    )

    my_bookings = client.get("/api/bookings/me", headers=user_headers).json()
    assert len(my_bookings) == 1
    assert Decimal(str(my_bookings[0]["total_price"])) == Decimal("1000.00")

    events = client.get("/api/events", headers=user_headers).json()
    assert events[0]["seats_available"] == 8


def test_invalid_ticket_counts_rejected_without_changing_seats(client, admin_headers, user_headers):
    event = _create_event(client, admin_headers, seats_available=5)

    for bad_payload in [{"tickets": 0}, {"tickets": -2}, {"tickets": 1.5}]:
        res = client.post(
            f"/api/events/{event['id']}/book", json=bad_payload, headers=user_headers
        )
        assert res.status_code == 422

    too_many = client.post(
        f"/api/events/{event['id']}/book", json={"tickets": 6}, headers=user_headers
    )
    assert too_many.status_code == 400

    events = client.get("/api/events", headers=user_headers).json()
    assert events[0]["seats_available"] == 5


def test_cannot_book_past_or_deleted_event(client, admin_headers, user_headers):
    past = _create_event(client, admin_headers, event_code="PAST-BK", event_time=_past_iso(1))
    past_res = client.post(
        f"/api/events/{past['id']}/book", json={"tickets": 1}, headers=user_headers
    )
    assert past_res.status_code == 400

    deleted = _create_event(client, admin_headers, event_code="DEL-BK")
    client.delete(f"/api/events/{deleted['id']}", headers=admin_headers)
    del_res = client.post(
        f"/api/events/{deleted['id']}/book", json={"tickets": 1}, headers=user_headers
    )
    assert del_res.status_code == 404


def test_admin_can_add_seats_and_regular_user_cannot(client, admin_headers, user_headers):
    event = _create_event(client, admin_headers, seats_available=10)

    forbidden = client.post(
        f"/api/events/{event['id']}/add-seats", json={"seats": 20}, headers=user_headers
    )
    assert forbidden.status_code == 403

    invalid = client.post(
        f"/api/events/{event['id']}/add-seats", json={"seats": 0}, headers=admin_headers
    )
    assert invalid.status_code == 422

    ok = client.post(
        f"/api/events/{event['id']}/add-seats", json={"seats": 25}, headers=admin_headers
    )
    assert ok.status_code == 200
    assert ok.json()["seats_available"] == 35
    assert ok.json()["total_seats"] == 35


def test_user_can_cancel_own_booking_once_and_restore_seats(client, admin_headers, user_headers):
    event = _create_event(client, admin_headers, seats_available=10)
    booking = client.post(
        f"/api/events/{event['id']}/book", json={"tickets": 3}, headers=user_headers
    ).json()

    cancel_res = client.post(f"/api/bookings/{booking['id']}/cancel", headers=user_headers)
    assert cancel_res.status_code == 200
    assert cancel_res.json()["status"] == "cancelled"

    events = client.get("/api/events", headers=user_headers).json()
    assert events[0]["seats_available"] == 10

    # Second cancellation must be rejected
    second_cancel = client.post(f"/api/bookings/{booking['id']}/cancel", headers=user_headers)
    assert second_cancel.status_code == 409


def test_cannot_cancel_others_booking_or_started_event(
    client, db_session, admin_headers, user_headers
):
    event = _create_event(client, admin_headers, seats_available=10)
    booking = client.post(
        f"/api/events/{event['id']}/book", json={"tickets": 2}, headers=user_headers
    ).json()

    # Another user tries to cancel
    other_user = User(
        name="Other User",
        email="other@example.com",
        password_hash=hash_password("other123"),
        role=UserRole.USER.value,
    )
    db_session.add(other_user)
    db_session.commit()
    db_session.refresh(other_user)
    other_headers = {"Authorization": f"Bearer {create_access_token(other_user.id, other_user.role)}"}

    not_owner = client.post(f"/api/bookings/{booking['id']}/cancel", headers=other_headers)
    assert not_owner.status_code == 403

    # Move event into the past; owner can no longer cancel
    db_event = db_session.get(Event, event["id"])
    db_event.event_time = datetime.now(timezone.utc) - timedelta(minutes=5)
    db_session.commit()

    too_late = client.post(f"/api/bookings/{booking['id']}/cancel", headers=user_headers)
    assert too_late.status_code == 400


def test_concurrent_bookings_cannot_oversell(db_session):
    from app.schemas.booking import BookTicketsRequest
    from app.services.booking_service import book_tickets

    user = User(
        name="Racer",
        email="racer@example.com",
        password_hash=hash_password("pass123"),
        role=UserRole.USER.value,
    )
    event = Event(
        event_code="RACE-01",
        name="Flash Concert",
        venue="Stadium",
        category="concert",
        event_time=datetime.now(timezone.utc) + timedelta(days=3),
        ticket_price=Decimal("250.00"),
        seats_available=2,
        total_seats=2,
    )
    db_session.add_all([user, event])
    db_session.commit()
    user_id, event_id = user.id, event.id

    def attempt_booking() -> str:
        with TestingSessionLocal() as session:
            try:
                book_tickets(session, event_id, user_id, BookTicketsRequest(tickets=2))
                return "ok"
            except HTTPException:
                return "rejected"

    with ThreadPoolExecutor(max_workers=2) as pool:
        results = list(pool.map(lambda _: attempt_booking(), range(2)))

    assert sorted(results) == ["ok", "rejected"]
    db_session.expire_all()
    assert db_session.get(Event, event_id).seats_available == 0