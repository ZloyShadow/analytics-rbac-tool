"""
Tests for authentication API endpoints.
"""
import pytest
from fastapi.testclient import TestClient
from src.backend.app.security import hash_password


def test_login_success(client, db_session):
    """Test successful login."""
    from src.backend.models.user import User
    
    # Create a test user
    user = User(
        username="testuser",
        password_hash=hash_password("testpass123"),
        email="test@example.com",
        is_active=True,
        is_superuser=False
    )
    db_session.add(user)
    db_session.commit()
    
    # Login with correct credentials
    response = client.post(
        "/api/v1/auth/login",
        data={"username": "testuser", "password": "testpass123"},
        headers={"Content-Type": "application/x-www-form-urlencoded"}
    )
    
    assert response.status_code == 200
    data = response.json()
    assert data["success"] is True
    assert data["message"] == "Login successful"
    assert "data" in data
    assert "data" in data["data"]  # nested data field
    assert "access_token" in data["data"]["data"]
    assert data["data"]["data"]["token_type"] == "bearer"
    
    # Verify token is valid
    token = data["data"]["data"]["access_token"]
    from src.backend.app.security import verify_token
    token_data = verify_token(token)
    assert token_data is not None
    assert token_data.username == "testuser"
    assert token_data.user_id == user.id


def test_login_invalid_username(client, db_session):
    """Test login with non-existent username."""
    response = client.post(
        "/api/v1/auth/login",
        data={"username": "nonexistent", "password": "password"},
        headers={"Content-Type": "application/x-www-form-urlencoded"}
    )
    
    assert response.status_code == 401
    data = response.json()
    assert data["detail"] == "Incorrect username or password"


def test_login_invalid_password(client, db_session):
    """Test login with wrong password."""
    from src.backend.models.user import User
    
    user = User(
        username="validuser",
        password_hash=hash_password("correctpass"),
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
    data = response.json()
    assert data["detail"] == "Incorrect username or password"


def test_login_inactive_user(client, db_session):
    """Test login with inactive user."""
    from src.backend.models.user import User
    
    user = User(
        username="inactive",
        password_hash=hash_password("password"),
        email="inactive@example.com",
        is_active=False  # inactive user
    )
    db_session.add(user)
    db_session.commit()
    
    response = client.post(
        "/api/v1/auth/login",
        data={"username": "inactive", "password": "password"},
        headers={"Content-Type": "application/x-www-form-urlencoded"}
    )
    
    # authenticate_user will return None because user is_active=False
    assert response.status_code == 401
    data = response.json()
    assert data["detail"] == "Incorrect username or password"


def test_logout(client, auth_headers):
    """Test logout endpoint (stateless JWT)."""
    response = client.post(
        "/api/v1/auth/logout",
        headers=auth_headers
    )
    
    assert response.status_code == 200
    data = response.json()
    assert data["success"] is True
    assert data["data"]["message"] == "Successfully logged out"


def test_get_current_user_success(client, auth_headers, db_session):
    """Test getting current user with valid token."""
    response = client.get(
        "/api/v1/auth/me",
        headers=auth_headers
    )
    
    assert response.status_code == 200
    data = response.json()
    assert data["success"] is True
    assert "data" in data
    user_data = data["data"]
    assert user_data["username"] == "admin"
    assert user_data["email"] == "admin@example.com"
    assert user_data["is_active"] is True
    assert user_data["is_superuser"] is True
    assert "id" in user_data
    assert "created_at" in user_data
    assert "updated_at" in user_data


def test_get_current_user_invalid_token(client):
    """Test getting current user with invalid token."""
    response = client.get(
        "/api/v1/auth/me",
        headers={"Authorization": "Bearer invalid_token"}
    )
    
    assert response.status_code == 401
    data = response.json()
    assert data["detail"] == "Invalid authentication credentials"


def test_get_current_user_missing_token(client):
    """Test getting current user without token."""
    response = client.get("/api/v1/auth/me")
    
    assert response.status_code == 401
    data = response.json()
    assert data["detail"] == "Not authenticated"


def test_get_current_user_user_not_found(client, db_session):
    """Test getting current user when user no longer exists in database."""
    from src.backend.models.user import User
    from src.backend.app.security import create_access_token
    
    # Create a user and token
    user = User(
        username="temporary",
        password_hash=hash_password("pass"),
        email="temp@example.com"
    )
    db_session.add(user)
    db_session.commit()
    
    token = create_access_token(data={"sub": user.username, "user_id": user.id})
    
    # Delete the user
    db_session.delete(user)
    db_session.commit()
    
    # Try to get current user with token for deleted user
    response = client.get(
        "/api/v1/auth/me",
        headers={"Authorization": f"Bearer {token}"}
    )
    
    assert response.status_code == 404
    data = response.json()
    assert data["detail"] == "User not found"


def test_login_updates_last_login(client, db_session):
    """Test that login updates the user's last_login timestamp."""
    from src.backend.models.user import User
    from datetime import datetime
    
    user = User(
        username="loginuser",
        password_hash=hash_password("loginpass"),
        email="login@example.com"
    )
    db_session.add(user)
    db_session.commit()
    
    initial_last_login = user.last_login
    
    response = client.post(
        "/api/v1/auth/login",
        data={"username": "loginuser", "password": "loginpass"},
        headers={"Content-Type": "application/x-www-form-urlencoded"}
    )
    
    assert response.status_code == 200
    
    # Refresh user from database
    db_session.refresh(user)
    assert user.last_login is not None
    assert user.last_login != initial_last_login
    # Check it's a recent timestamp (within last minute)
    assert (datetime.utcnow() - user.last_login).total_seconds() < 60