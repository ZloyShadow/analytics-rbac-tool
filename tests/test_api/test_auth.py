import pytest
from src.backend.app.security import get_password_hash


def test_login_success(client, db_session):
    from src.backend.models.user import User

    user = User(
        username="testuser",
        password_hash=get_password_hash("testpass123"),
        email="test@example.com",
        is_active=True,
        is_superuser=False
    )
    db_session.add(user)
    db_session.commit()

    response = client.post(
        "/api/v1/auth/login",
        data={"username": "testuser", "password": "testpass123"},
        headers={"Content-Type": "application/x-www-form-urlencoded"}
    )

    assert response.status_code == 200
    data = response.json()
    assert "access_token" in data
    assert data["token_type"] == "bearer"
    assert data["user"]["username"] == "testuser"

    from src.backend.app.security import verify_token
    token_data = verify_token(data["access_token"])
    assert token_data is not None
    assert token_data.username == "testuser"
    assert token_data.user_id == user.id


def test_login_invalid_username(client, db_session):
    response = client.post(
        "/api/v1/auth/login",
        data={"username": "nonexistent", "password": "password"},
        headers={"Content-Type": "application/x-www-form-urlencoded"}
    )
    assert response.status_code == 401
    assert response.json()["detail"] == "Incorrect username or password"


def test_login_invalid_password(client, db_session):
    from src.backend.models.user import User

    user = User(
        username="validuser",
        password_hash=get_password_hash("correctpass"),
        email="valid@example.com"
    )
    db_session.add(user)
    db_session.commit()

    response = client.post(
        "/api/v1/auth/login",
        data={"username": "validuser", "password": "wrongpass"},
        headers={"Content-Type": "application/x-www-form-urlencoded"}
    )
    assert response.status_code == 401


def test_logout(client, auth_headers):
    response = client.post("/api/v1/auth/logout", headers=auth_headers)
    assert response.status_code == 200


def test_get_current_user_success(client, auth_headers):
    response = client.get("/api/v1/auth/me", headers=auth_headers)
    assert response.status_code == 200
    data = response.json()
    assert data["username"] == "admin"
    assert data["email"] == "admin@example.com"
    assert data["is_superuser"] is True


def test_get_current_user_invalid_token(client):
    response = client.get("/api/v1/auth/me", headers={"Authorization": "Bearer invalid"})
    assert response.status_code == 401


def test_get_current_user_missing_token(client):
    response = client.get("/api/v1/auth/me")
    assert response.status_code == 401


def test_get_current_user_not_found(client, db_session):
    from src.backend.models.user import User
    from src.backend.app.security import create_access_token

    user = User(
        username="temporary",
        password_hash=get_password_hash("pass"),
        email="temp@example.com"
    )
    db_session.add(user)
    db_session.commit()

    token = create_access_token(data={"sub": user.username, "user_id": user.id})

    db_session.delete(user)
    db_session.commit()

    response = client.get("/api/v1/auth/me", headers={"Authorization": f"Bearer {token}"})
    assert response.status_code == 404
