"""
Tests for ClickHouseRole model.
"""
import pytest
from src.backend.models.clickhouse_role import ClickHouseRole
from src.backend.models.user import User
from src.backend.models.connection import Connection


def test_clickhouse_role_creation(db_session):
    """Test creating a ClickHouse role."""
    # Create user and connection first
    user = User(
        username="roleuser",
        password_hash="hash",
        email="role@example.com"
    )
    db_session.add(user)
    db_session.commit()
    
    connection = Connection(
        name="CH Connection",
        type="clickhouse",
        host="localhost",
        port=8123,
        username="default",
        password_encrypted="encrypted",
        created_by=user.id
    )
    db_session.add(connection)
    db_session.commit()
    
    role = ClickHouseRole(
        role_name="analyst",
        description="Analyst role with read permissions",
        connection_id=connection.id,
        permissions={"select": True, "insert": False},
        settings={"max_memory_usage": 1000000},
        created_by=user.id
    )
    db_session.add(role)
    db_session.commit()
    
    assert role.id is not None
    assert role.role_name == "analyst"
    assert role.description == "Analyst role with read permissions"
    assert role.connection_id == connection.id
    assert role.permissions == {"select": True, "insert": False}
    assert role.settings == {"max_memory_usage": 1000000}
    assert role.created_by == user.id


def test_clickhouse_role_relationships(db_session):
    """Test relationships with connection and user."""
    user = User(
        username="reluser",
        password_hash="hash",
        email="rel@example.com"
    )
    db_session.add(user)
    db_session.commit()
    
    connection = Connection(
        name="Rel Connection",
        type="clickhouse",
        host="host",
        port=8123,
        username="user",
        password_encrypted="encrypted",
        created_by=user.id
    )
    db_session.add(connection)
    db_session.commit()
    
    role = ClickHouseRole(
        role_name="relrole",
        connection_id=connection.id,
        permissions={},
        settings={},
        created_by=user.id
    )
    db_session.add(role)
    db_session.commit()
    
    # Test relationship to connection
    assert role.connection.id == connection.id
    assert role.connection.name == "Rel Connection"
    
    # Test relationship to creator
    assert role.creator.id == user.id
    assert role.creator.username == "reluser"
    
    # Test back-population
    assert len(user.clickhouse_roles) == 1
    assert user.clickhouse_roles[0].id == role.id
    assert len(connection.clickhouse_roles) == 1
    assert connection.clickhouse_roles[0].id == role.id


def test_clickhouse_role_defaults(db_session):
    """Test default values for JSON fields."""
    user = User(
        username="defaultuser",
        password_hash="hash",
        email="default@example.com"
    )
    db_session.add(user)
    db_session.commit()
    
    connection = Connection(
        name="Default Connection",
        type="clickhouse",
        host="host",
        port=8123,
        username="user",
        password_encrypted="encrypted",
        created_by=user.id
    )
    db_session.add(connection)
    db_session.commit()
    
    # Create role without specifying permissions and settings
    role = ClickHouseRole(
        role_name="defaultrole",
        connection_id=connection.id,
        created_by=user.id
    )
    db_session.add(role)
    db_session.commit()
    
    assert role.permissions == {}
    assert role.settings == {}


def test_clickhouse_role_to_dict(db_session):
    """Test to_dict method."""
    user = User(
        username="dictuser",
        password_hash="hash",
        email="dict@example.com"
    )
    db_session.add(user)
    db_session.commit()
    
    connection = Connection(
        name="Dict Connection",
        type="clickhouse",
        host="host",
        port=8123,
        username="user",
        password_encrypted="encrypted",
        created_by=user.id
    )
    db_session.add(connection)
    db_session.commit()
    
    role = ClickHouseRole(
        role_name="dictrole",
        description="Test role",
        connection_id=connection.id,
        permissions={"select": True},
        settings={"setting": "value"},
        created_by=user.id
    )
    db_session.add(role)
    db_session.commit()
    
    role_dict = role.to_dict()
    assert role_dict["id"] == role.id
    assert role_dict["role_name"] == "dictrole"
    assert role_dict["description"] == "Test role"
    assert role_dict["connection_id"] == connection.id
    assert role_dict["permissions"] == {"select": True}
    assert role_dict["settings"] == {"setting": "value"}
    assert role_dict["created_by"] == user.id
    assert "created_at" in role_dict
    assert "updated_at" in role_dict


def test_clickhouse_role_repr(db_session):
    """Test string representation."""
    user = User(
        username="repruser",
        password_hash="hash",
        email="repr@example.com"
    )
    db_session.add(user)
    db_session.commit()
    
    connection = Connection(
        name="Repr Connection",
        type="clickhouse",
        host="host",
        port=8123,
        username="user",
        password_encrypted="encrypted",
        created_by=user.id
    )
    db_session.add(connection)
    db_session.commit()
    
    role = ClickHouseRole(
        role_name="reprrole",
        connection_id=connection.id,
        permissions={},
        settings={},
        created_by=user.id
    )
    db_session.add(role)
    db_session.commit()
    
    repr_str = repr(role)
    assert "ClickHouseRole" in repr_str
    assert "reprrole" in repr_str
    assert str(role.id) in repr_str