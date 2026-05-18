"""
Tests for SystemConfig model.
"""
import pytest
from src.backend.models.config import SystemConfig


def test_system_config_creation(db_session):
    """Test creating a system configuration entry."""
    config = SystemConfig(
        config_key="app.theme",
        config_value="dark",
        config_type="string",
        description="Application theme"
    )
    db_session.add(config)
    db_session.commit()
    
    assert config.id is not None
    assert config.config_key == "app.theme"
    assert config.config_value == "dark"
    assert config.config_type == "string"
    assert config.description == "Application theme"


def test_system_config_unique_key(db_session):
    """Test that config keys must be unique."""
    config1 = SystemConfig(
        config_key="unique.key",
        config_value="value1",
        config_type="string"
    )
    db_session.add(config1)
    db_session.commit()
    
    config2 = SystemConfig(
        config_key="unique.key",  # same key
        config_value="value2",
        config_type="string"
    )
    db_session.add(config2)
    
    with pytest.raises(Exception):
        db_session.commit()
    db_session.rollback()


def test_system_config_to_dict(db_session):
    """Test to_dict method."""
    config = SystemConfig(
        config_key="dict.key",
        config_value="123",
        config_type="integer",
        description="Test config"
    )
    db_session.add(config)
    db_session.commit()
    
    config_dict = config.to_dict()
    assert config_dict["id"] == config.id
    assert config_dict["config_key"] == "dict.key"
    assert config_dict["config_value"] == "123"
    assert config_dict["config_type"] == "integer"
    assert config_dict["description"] == "Test config"
    assert "created_at" in config_dict
    assert "updated_at" in config_dict


def test_system_config_repr(db_session):
    """Test string representation."""
    config = SystemConfig(
        config_key="repr.key",
        config_value="true",
        config_type="boolean"
    )
    db_session.add(config)
    db_session.commit()
    
    repr_str = repr(config)
    assert "SystemConfig" in repr_str
    assert "repr.key" in repr_str
    assert str(config.id) in repr_str


def test_system_config_nullable_description(db_session):
    """Test that description can be null."""
    config = SystemConfig(
        config_key="nullable.key",
        config_value="value",
        config_type="string"
        # description omitted
    )
    db_session.add(config)
    db_session.commit()
    
    assert config.description is None