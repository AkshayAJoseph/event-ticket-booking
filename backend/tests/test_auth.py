def test_register_user_succeeds_and_forces_user_role(client):
    response = client.post(
        "/api/auth/register",
        json={
            "name": "Alice",
            "email": "alice@example.com",
            "password": "password123",
            "role": "admin",  # Should be ignored; public registration must never grant admin
        },
    )

    assert response.status_code == 201
    data = response.json()
    assert data["email"] == "alice@example.com"
    assert data["name"] == "Alice"
    assert data["role"] == "user"
    assert "password" not in data
    assert "password_hash" not in data


def test_register_duplicate_email_returns_409(client):
    payload = {"name": "Alice", "email": "alice@example.com", "password": "password123"}
    client.post("/api/auth/register", json=payload)

    response = client.post("/api/auth/register", json=payload)

    assert response.status_code == 409


def test_login_returns_jwt_token(client):
    client.post(
        "/api/auth/register",
        json={"name": "Bob", "email": "bob@example.com", "password": "secret123"},
    )

    response = client.post(
        "/api/auth/login",
        json={"email": "bob@example.com", "password": "secret123"},
    )

    assert response.status_code == 200
    data = response.json()
    assert "access_token" in data
    assert data["token_type"] == "bearer"
    assert data["user"]["email"] == "bob@example.com"


def test_login_wrong_password_returns_401(client):
    client.post(
        "/api/auth/register",
        json={"name": "Bob", "email": "bob@example.com", "password": "secret123"},
    )

    response = client.post(
        "/api/auth/login",
        json={"email": "bob@example.com", "password": "wrongpassword"},
    )

    assert response.status_code == 401


def test_me_endpoint_requires_valid_token(client):
    unauth = client.get("/api/auth/me")
    assert unauth.status_code == 401

    client.post(
        "/api/auth/register",
        json={"name": "Carol", "email": "carol@example.com", "password": "password123"},
    )
    login = client.post(
        "/api/auth/login",
        json={"email": "carol@example.com", "password": "password123"},
    )
    token = login.json()["access_token"]

    me = client.get("/api/auth/me", headers={"Authorization": f"Bearer {token}"})
    assert me.status_code == 200
    assert me.json()["email"] == "carol@example.com"