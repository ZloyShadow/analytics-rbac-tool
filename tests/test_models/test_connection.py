"""
Tests for Connection model.
"""
import pytest
from src.backend.models.connection import Connection
from src.backend.models.user import User


def test_connection_creation(db_session):
    """Test creating a connection."""
    # First create a user
    user = User(
        username="connuser",
        password_hash="hash",
        email="conn@example.com"
    )
    db_session.add(user)
    db_session.commit()
    
    connection = Connection(
        name="Test ClickHouse",
        type="clickhouse",
        host="localhost",
        port=8123,
        username="default",
        password_encrypted="encrypted_password",
        database="default",
        use_ssl=False,
        connection_mode="external",
        docker_socket=None,
        created_by=user.id,
        is_active=True
    )
    db_session.add(connection)
    db_session.commit()
    
    assert connection.id is not None
    assert connection.name == "Test ClickHouse"
    assert connection.type == "clickhouse"
    assert connection.host == "localhost"
    assert connection.port == 8123
    assert connection.username == "default"
    assert connection.password_encrypted == "encrypted_password"
    assert connection.database == "default"
    assert connection.use_ssl is False
    assert connection.connection_mode == "external"
    assert connection.docker_socket is None
    assert connection.created_by == user.id
    assert connection.is_active is True


def test_connection_relationships(db_session):
    """Test relationships with user."""
    user = User(
        username="reluser",
        password_hash="hash",
        email="rel@example.com"
    )
    db_session.add(user)
    db_session.commit()
    
    connection = Connection(
        name="Rel Connection",
        type="superset",
        host="superset.local",
        port=8088,
        username="admin",
        password_encrypted="encrypted",
        created_by=user.id
    )
    db_session.add(connection)
    db_session.commit()
    
    # Test relationship to creator
    assert connection.creator.id == user.id
    assert connection.creator.username == "reluser"
    
    # Test back-population
    assert len(user.connections) == 1
    assert user.connections[0].id == connection.id


def test_connection_to_dict(db_session):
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
        port=9000,
        username="user",
        password_encrypted="encrypted",
        created_by=user.id
    )
    db_session.add(connection)
    db_session.commit()
    
    conn_dict = connection.to_dict()
    assert conn_dict["id"] == connection.id
    assert conn_dict["name"] == "Dict Connection"
    assert conn_dict["type"] == "clickhouse"
    assert conn_dict["host"] == "host"
    assert conn_dict["port"] == 9000
    assert conn_dict["username"] == "user"
    assert conn_dict["password_encrypted"] == "encrypted"
    assert "created_at" in conn_dict
    assert "updated_at" in conn_dict


def test_connection_repr(db_session):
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
        type="superset",
        host="host",
        port=8088,
        username="admin",
        password_encrypted="encrypted",
        created_by=user.id
    )
    db_session.add(connection)
    db_session.commit()
    
    repr_str = repr(connection)
    assert "Connection" in repr_str
    assert "Repr Connection" in repr_str
    assert "superset" in repr_str
    assert str(connection.id) in repr_str


def test_connection_defaults(db_session):
    """Test default values."""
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
        # omit optional fields
    )
    db_session.add(connection)
    db_session.commit()
    
    assert connection.database is None
    assert connection.use_ssl is False
    assert connection.connection_mode == "external"
    assert connection.docker_socket is None
    assert connection.is_active is True