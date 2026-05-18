"""
Tests for RoleTemplate model.
"""
import pytest
from src.backend.models.template import RoleTemplate


def test_role_template_creation(db_session):
    """Test creating a role template."""
    template = RoleTemplate(
        template_name="Analyst Template",
        system_type="clickhouse",
        template_type="basic",
        permissions={"select": True, "insert": False},
        settings={"max_memory": 1000},
        description="Template for analyst role"
    )
    db_session.add(template)
    db_session.commit()
    
    assert template.id is not None
    assert template.template_name == "Analyst Template"
    assert template.system_type == "clickhouse"
    assert template.template_type == "basic"
    assert template.permissions == {"select": True, "insert": False}
    assert template.settings == {"max_memory": 1000}
    assert template.description == "Template for analyst role"


def test_role_template_defaults(db_session):
    """Test default values for JSON fields."""
    template = RoleTemplate(
        template_name="Default Template",
        system_type="superset",
        template_type="custom"
        # omit optional fields
    )
    db_session.add(template)
    db_session.commit()
    
    assert template.permissions == {}
    assert template.settings == {}
    assert template.description is None


def test_role_template_to_dict(db_session):
    """Test to_dict method."""
    template = RoleTemplate(
        template_name="Dict Template",
        system_type="clickhouse",
        template_type="advanced",
        permissions={"read": True},
        settings={"config": "value"},
        description="Test template"
    )
    db_session.add(template)
    db_session.commit()
    
    template_dict = template.to_dict()
    assert template_dict["id"] == template.id
    assert template_dict["template_name"] == "Dict Template"
    assert template_dict["system_type"] == "clickhouse"
    assert template_dict["template_type"] == "advanced"
    assert template_dict["permissions"] == {"read": True}
    assert template_dict["settings"] == {"config": "value"}
    assert template_dict["description"] == "Test template"
    assert "created_at" in template_dict
    assert "updated_at" in template_dict


def test_role_template_repr(db_session):
    """Test string representation."""
    template = RoleTemplate(
        template_name="Repr Template",
        system_type="superset",
        template_type="basic"
    )
    db_session.add(template)
    db_session.commit()
    
    repr_str = repr(template)
    assert "RoleTemplate" in repr_str
    assert "Repr Template" in repr_str
    assert "superset" in repr_str
    assert str(template.id) in repr_str


def test_role_template_unique_constraint(db_session):
    """Test that template names are not required to be unique (no constraint)."""
    template1 = RoleTemplate(
        template_name="Common Template",
        system_type="clickhouse",
        template_type="basic"
    )
    db_session.add(template1)
    db_session.commit()
    
    # Should allow duplicate template names (no unique constraint)
    template2 = RoleTemplate(
        template_name="Common Template",  # same name
        system_type="superset",
        template_type="basic"
    )
    db_session.add(template2)
    db_session.commit()  # Should not raise exception
    
    assert template1.id != template2.id
    assert template1.template_name == template2.template_name