from datetime import datetime, timedelta, timezone
from decimal import Decimal


def _future_iso(days: int = 5) -> str:
    return (datetime.now(timezone.utc) + timedelta(days=days)).isoformat()


def _past_iso(days: int = 2) -> str:
    return (datetime.now(timezone.utc) - timedelta(days=days)).isoformat()


def _sample_event(code: str = "EVT-101", **overrides) -> dict:
    data = {
        "event_code": code,
        "name": "Indie Rock Night",
        "venue": "City Arena",
        "category": "concert",
        "event_time": _future_iso(5),
        "ticket_price": "499.50",
        "seats_available": 100,
    }
    data.update(overrides)
    return data


def test_admin_can_create_event(client, admin_headers):
    response = client.post("/api/events", json=_sample_event(), headers=admin_headers)

    assert response.status_code == 201
    body = response.json()
    assert body["event_code"] == "EVT-101"
    assert body["name"] == "Indie Rock Night"
    assert Decimal(str(body["ticket_price"])) == Decimal("499.50")
    assert body["seats_available"] == 100
    assert body["total_seats"] == 100


def test_regular_user_cannot_create_update_or_delete_event(client, user_headers, admin_headers):
    create_res = client.post("/api/events", json=_sample_event(), headers=user_headers)
    assert create_res.status_code == 403

    created = client.post("/api/events", json=_sample_event(), headers=admin_headers).json()
    event_id = created["id"]

    update_res = client.put(
        f"/api/events/{event_id}", json={"name": "Hacked"}, headers=user_headers
    )
    assert update_res.status_code == 403

    delete_res = client.delete(f"/api/events/{event_id}", headers=user_headers)
    assert delete_res.status_code == 403


def test_duplicate_event_code_rejected_on_create_and_update(client, admin_headers):
    first = client.post("/api/events", json=_sample_event("DUP-01"), headers=admin_headers)
    assert first.status_code == 201

    dup_create = client.post("/api/events", json=_sample_event("dup-01"), headers=admin_headers)
    assert dup_create.status_code == 409

    second = client.post("/api/events", json=_sample_event("DUP-02"), headers=admin_headers).json()
    dup_update = client.put(
        f"/api/events/{second['id']}", json={"event_code": "DUP-01"}, headers=admin_headers
    )
    assert dup_update.status_code == 409


def test_list_events_returns_only_upcoming_non_deleted_events(client, admin_headers, user_headers):
    client.post("/api/events", json=_sample_event("UP-01", event_time=_future_iso(3)), headers=admin_headers)
    client.post("/api/events", json=_sample_event("PAST-01", event_time=_past_iso(1)), headers=admin_headers)
    deleted = client.post(
        "/api/events", json=_sample_event("DEL-01", event_time=_future_iso(4)), headers=admin_headers
    ).json()
    client.delete(f"/api/events/{deleted['id']}", headers=admin_headers)

    response = client.get("/api/events", headers=user_headers)

    assert response.status_code == 200
    codes = [e["event_code"] for e in response.json()]
    assert codes == ["UP-01"]


def test_admin_can_update_and_soft_delete_event(client, admin_headers, user_headers):
    created = client.post("/api/events", json=_sample_event("UPD-01"), headers=admin_headers).json()
    event_id = created["id"]

    updated = client.put(
        f"/api/events/{event_id}",
        json={"name": "Acoustic Night", "ticket_price": "750.00"},
        headers=admin_headers,
    )
    assert updated.status_code == 200
    assert updated.json()["name"] == "Acoustic Night"
    assert Decimal(str(updated.json()["ticket_price"])) == Decimal("750.00")

    deleted = client.delete(f"/api/events/{event_id}", headers=admin_headers)
    assert deleted.status_code == 204

    listed = client.get("/api/events", headers=user_headers).json()
    assert listed == []


def test_search_events_by_filters(client, admin_headers, user_headers):
    client.post(
        "/api/events",
        json=_sample_event(
            "CON-01",
            name="Jazz Fest",
            venue="Riverfront Park",
            category="concert",
            event_time=_future_iso(2),
            ticket_price="300.00",
        ),
        headers=admin_headers,
    )
    client.post(
        "/api/events",
        json=_sample_event(
            "TECH-01",
            name="PyCon India",
            venue="Convention Center",
            category="conference",
            event_time=_future_iso(10),
            ticket_price="1500.00",
        ),
        headers=admin_headers,
    )

    by_name = client.get("/api/events/search?name=jazz", headers=user_headers).json()
    assert [e["event_code"] for e in by_name] == ["CON-01"]

    by_category = client.get("/api/events/search?category=conference", headers=user_headers).json()
    assert [e["event_code"] for e in by_category] == ["TECH-01"]

    by_price = client.get(
        "/api/events/search?min_price=100&max_price=500", headers=user_headers
    ).json()
    assert [e["event_code"] for e in by_price] == ["CON-01"]

    by_date = client.get(
        "/api/events/search",
        params={"start_date": _future_iso(5), "end_date": _future_iso(15)},
        headers=user_headers,
    ).json()
    assert [e["event_code"] for e in by_date] == ["TECH-01"]