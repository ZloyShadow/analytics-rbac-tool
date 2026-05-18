"""
Tests for AuditLog model.
"""
import pytest
from src.backend.models.audit import AuditLog
from src.backend.models.user import User


def test_audit_log_creation(db_session):
    """Test creating an audit log entry."""
    user = User(
        username="audituser",
        password_hash="hash",
        email="audit@example.com"
    )
    db_session.add(user)
    db_session.commit()
    
    audit = AuditLog(
        user_id=user.id,
        action_type="create",
        resource_type="user",
        resource_id=123,
        old_value={"name": "old"},
        new_value={"name": "new"},
        ip_address="192.168.1.1",
        user_agent="Mozilla/5.0"
    )
    db_session.add(audit)
    db_session.commit()
    
    assert audit.id is not None
    assert audit.user_id == user.id
    assert audit.action_type == "create"
    assert audit.resource_type == "user"
    assert audit.resource_id == 123
    assert audit.old_value == {"name": "old"}
    assert audit.new_value == {"name": "new"}
    assert audit.ip_address == "192.168.1.1"
    assert audit.user_agent == "Mozilla/5.0"


def test_audit_log_relationships(db_session):
    """Test relationships with user."""
    user = User(
        username="reluser",
        password_hash="hash",
        email="rel@example.com"
    )
    db_session.add(user)
    db_session.commit()
    
    audit = AuditLog(
        user_id=user.id,
        action_type="update",
        resource_type="role",
        resource_id=456
    )
    db_session.add(audit)
    db_session.commit()
    
    # Test relationship to user
    assert audit.user.id == user.id
    assert audit.user.username == "reluser"
    
    # Test back-population
    assert len(user.audit_logs) == 1
    assert user.audit_logs[0].id == audit.id


def test_audit_log_nullable_fields(db_session):
    """Test nullable fields."""
    user = User(
        username="nulluser",
        password_hash="hash",
        email="null@example.com"
    )
    db_session.add(user)
    db_session.commit()
    
    # Create audit log with minimal fields
    audit = AuditLog(
        user_id=user.id,
        action_type="delete",
        resource_type="connection"
        # resource_id, old_value, new_value, ip_address, user_agent are nullable
    )
    db_session.add(audit)
    db_session.commit()
    
    assert audit.resource_id is None
    assert audit.old_value is None
    assert audit.new_value is None
    assert audit.ip_address is None
    assert audit.user_agent is None


def test_audit_log_to_dict(db_session):
    """Test to_dict method."""
    user = User(
        username="dictuser",
        password_hash="hash",
        email="dict@example.com"
    )
    db_session.add(user)
    db_session.commit()
    
    audit = AuditLog(
        user_id=user.id,
        action_type="grant",
        resource_type="permission",
        resource_id=789,
        old_value={"old": "data"},
        new_value={"new": "data"},
        ip_address="10.0.0.1",
        user_agent="curl/7.68.0"
    )
    db_session.add(audit)
    db_session.commit()
    
    audit_dict = audit.to_dict()
    assert audit_dict["id"] == audit.id
    assert audit_dict["user_id"] == user.id
    assert audit_dict["action_type"] == "grant"
    assert audit_dict["resource_type"] == "permission"
    assert audit_dict["resource_id"] == 789
    assert audit_dict["old_value"] == {"old": "data"}
    assert audit_dict["new_value"] == {"new": "data"}
    assert audit_dict["ip_address"] == "10.0.0.1"
    assert audit_dict["user_agent"] == "curl/7.68.0"
    assert "created_at" in audit_dict
    assert "updated_at" in audit_dict


def test_audit_log_repr(db_session):
    """Test string representation."""
    user = User(
        username="repruser",
        password_hash="hash",
        email="repr@example.com"
    )
    db_session.add(user)
    db_session.commit()
    
    audit = AuditLog(
        user_id=user.id,
        action_type="create",
        resource_type="template"
    )
    db_session.add(audit)
    db_session.commit()
    
    repr_str = repr(audit)
    assert "AuditLog" in repr_str
    assert "create" in repr_str
    assert "template" in repr_str
    assert str(audit.id) in repr_str