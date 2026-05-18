"""
Tests for SupersetRole model.
"""
import pytest
from src.backend.models.superset_role import SupersetRole
from src.backend.models.user import User
from src.backend.models.connection import Connection


def test_superset_role_creation(db_session):
    """Test creating a Superset role."""
    # Create user and connection first
    user = User(
        username="supersetuser",
        password_hash="hash",
        email="superset@example.com"
    )
    db_session.add(user)
    db_session.commit()
    
    connection = Connection(
        name="Superset Connection",
        type="superset",
        host="localhost",
        port=8088,
        username="admin",
        password_encrypted="encrypted",
        created_by=user.id
    )
    db_session.add(connection)
    db_session.commit()
    
    role = SupersetRole(
        role_name="superset_analyst",
        description="Analyst role in Superset",
        connection_id=connection.id,
        permissions={"can_read": True, "can_write": False},
        created_by=user.id
    )
    db_session.add(role)
    db_session.commit()
    
    assert role.id is not None
    assert role.role_name == "superset_analyst"
    assert role.description == "Analyst role in Superset"
    assert role.connection_id == connection.id
    assert role.permissions == {"can_read": True, "can_write": False}
    assert role.created_by == user.id


def test_superset_role_relationships(db_session):
    """Test relationships with connection and user."""
    user = User(
        username="reluser",
        password_hash="hash",
        email="rel@example.com"
    )
    db_session.add(user)
    db_session.commit()
    
    connection = Connection(
        name="Rel Superset",
        type="superset",
        host="host",
        port=8088,
        username="admin",
        password_encrypted="encrypted",
        created_by=user.id
    )
    db_session.add(connection)
    db_session.commit()
    
    role = SupersetRole(
        role_name="relrole",
        connection_id=connection.id,
        permissions={},
        created_by=user.id
    )
    db_session.add(role)
    db_session.commit()
    
    # Test relationship to connection
    assert role.connection.id == connection.id
    assert role.connection.name == "Rel Superset"
    
    # Test relationship to creator
    assert role.creator.id == user.id
    assert role.creator.username == "reluser"
    
    # Test back-population
    assert len(user.superset_roles) == 1
    assert user.superset_roles[0].id == role.id
    assert len(connection.superset_roles) == 1
    assert connection.superset_roles[0].id == role.id


def test_superset_role_defaults(db_session):
    """Test default values for JSON fields."""
    user = User(
        username="defaultuser",
        password_hash="hash",
        email="default@example.com"
    )
    db_session.add(user)
    db_session.commit()
    
    connection = Connection(
        name="Default Superset",
        type="superset",
        host="host",
        port=8088,
        username="admin",
        password_encrypted="encrypted",
        created_by=user.id
    )
    db_session.add(connection)
    db_session.commit()
    
    # Create role without specifying permissions
    role = SupersetRole(
        role_name="defaultrole",
        connection_id=connection.id,
        created_by=user.id
    )
    db_session.add(role)
    db_session.commit()
    
    assert role.permissions == {}


def test_superset_role_to_dict(db_session):
    """Test to_dict method."""
    user = User(
        username="dictuser",
        password_hash="hash",
        email="dict@example.com"
    )
    db_session.add(user)
    db_session.commit()
    
    connection = Connection(
        name="Dict Superset",
        type="superset",
        host="host",
        port=8088,
        username="admin",
        password_encrypted="encrypted",
        created_by=user.id
    )
    db_session.add(connection)
    db_session.commit()
    
    role = SupersetRole(
        role_name="dictrole",
        description="Test Superset role",
        connection_id=connection.id,
        permissions={"can_dashboard": True},
        created_by=user.id
    )
    db_session.add(role)
    db_session.commit()
    
    role_dict = role.to_dict()
    assert role_dict["id"] == role.id
    assert role_dict["role_name"] == "dictrole"
    assert role_dict["description"] == "Test Superset role"
    assert role_dict["connection_id"] == connection.id
    assert role_dict["permissions"] == {"can_dashboard": True}
    assert role_dict["created_by"] == user.id
    assert "created_at" in role_dict
    assert "updated_at" in role_dict


def test_superset_role_repr(db_session):
    """Test string representation."""
    user = User(
        username="repruser",
        password_hash="hash",
        email="repr@example.com"
    )
    db_session.add(user)
    db_session.commit()
    
    connection = Connection(
        name="Repr Superset",
        type="superset",
        host="host",
        port=8088,
        username="admin",
        password_encrypted="encrypted",
        created_by=user.id
    )
    db_session.add(connection)
    db_session.commit()
    
    role = SupersetRole(
        role_name="reprrole",
        connection_id=connection.id,
        permissions={},
        created_by=user.id
    )
    db_session.add(role)
    db_session.commit()
    
    repr_str = repr(role)
    assert "SupersetRole" in repr_str
    assert "reprrole" in repr_str
    assert str(role.id) in repr_str