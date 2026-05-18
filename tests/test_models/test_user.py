"""
Tests for User model.
"""
import pytest
from datetime import datetime
from src.backend.models.user import User


def test_user_creation(db_session):
    """Test creating a user."""
    user = User(
        username="testuser",
        password_hash="hashed_password",
        email="test@example.com",
        is_active=True,
        is_superuser=False
    )
    db_session.add(user)
    db_session.commit()
    
    assert user.id is not None
    assert user.username == "testuser"
    assert user.email == "test@example.com"
    assert user.is_active is True
    assert user.is_superuser is False
    assert isinstance(user.created_at, datetime)
    assert isinstance(user.updated_at, datetime)


def test_user_unique_username(db_session):
    """Test that usernames must be unique."""
    user1 = User(
        username="uniqueuser",
        password_hash="hash1",
        email="user1@example.com"
    )
    db_session.add(user1)
    db_session.commit()
    
    user2 = User(
        username="uniqueuser",  # same username
        password_hash="hash2",
        email="user2@example.com"
    )
    db_session.add(user2)
    
    with pytest.raises(Exception):
        db_session.commit()
    db_session.rollback()


def test_user_to_dict(db_session):
    """Test to_dict method."""
    user = User(
        username="dictuser",
        password_hash="hash",
        email="dict@example.com"
    )
    db_session.add(user)
    db_session.commit()
    
    user_dict = user.to_dict()
    assert user_dict["id"] == user.id
    assert user_dict["username"] == "dictuser"
    assert user_dict["email"] == "dict@example.com"
    assert "created_at" in user_dict
    assert "updated_at" in user_dict
    assert "password_hash" in user_dict


def test_user_repr(db_session):
    """Test string representation."""
    user = User(
        username="repruser",
        password_hash="hash",
        email="repr@example.com"
    )
    db_session.add(user)
    db_session.commit()
    
    repr_str = repr(user)
    assert "User" in repr_str
    assert "repruser" in repr_str
    assert str(user.id) in repr_str


def test_user_relationships(db_session):
    """Test relationships (audit_logs, connections, etc.) are accessible."""
    user = User(
        username="reluser",
        password_hash="hash",
        email="rel@example.com"
    )
    db_session.add(user)
    db_session.commit()
    
    # Relationships should be empty lists initially
    assert user.audit_logs == []
    assert user.connections == []
    assert user.clickhouse_roles == []
    assert user.superset_roles == []