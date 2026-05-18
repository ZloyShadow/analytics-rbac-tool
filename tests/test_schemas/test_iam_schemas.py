"""
Tests for IAM Pydantic schemas.
"""
import pytest
from datetime import datetime, timedelta
from pydantic import ValidationError
from src.backend.schemas.iam import (
    IAMConfigurationBase,
    IAMConfigurationCreate,
    IAMConfigurationUpdate,
    IAMConfigurationResponse,
    IAMUserBase,
    IAMUserCreate,
    IAMUserUpdate,
    IAMUserResponse,
    ProvisioningTaskBase,
    ProvisioningTaskCreate,
    ProvisioningTaskUpdate,
    ProvisioningTaskResponse,
    SyncUsersRequest,
    ProvisionUsersRequest,
    IAMConfigurationListResponse,
    IAMUserListResponse,
    ProvisioningTaskListResponse,
)


def test_iam_configuration_base():
    """Test IAMConfigurationBase schema."""
    data = {
        "name": "Test SAML",
        "iam_type": "saml",
        "endpoint_url": "https://idp.example.com/saml",
        "entity_id": "https://sp.example.com/metadata",
        "metadata_url": "https://idp.example.com/metadata.xml",
        "client_id": "client123",
        "client_secret": "secret123",
        "tenant_id": "tenant123",
        "mapping_rules": {"email": "email", "username": "username"},
        "is_active": True,
        "sync_interval_minutes": 60,
    }
    config = IAMConfigurationBase(**data)
    assert config.name == "Test SAML"
    assert config.iam_type == "saml"
    assert config.endpoint_url == "https://idp.example.com/saml"
    assert config.entity_id == "https://sp.example.com/metadata"
    assert config.metadata_url == "https://idp.example.com/metadata.xml"
    assert config.client_id == "client123"
    assert config.client_secret == "secret123"
    assert config.tenant_id == "tenant123"
    assert config.mapping_rules == {"email": "email", "username": "username"}
    assert config.is_active is True
    assert config.sync_interval_minutes == 60


def test_iam_configuration_base_validation():
    """Test validation errors for IAMConfigurationBase."""
    # Missing required fields
    with pytest.raises(ValidationError):
        IAMConfigurationBase(name="Test")
    # Invalid iam_type
    with pytest.raises(ValidationError):
        IAMConfigurationBase(
            name="Test",
            iam_type="invalid_type",
            endpoint_url="https://example.com"
        )
    # sync_interval_minutes negative
    with pytest.raises(ValidationError):
        IAMConfigurationBase(
            name="Test",
            iam_type="saml",
            endpoint_url="https://example.com",
            sync_interval_minutes=-5
        )


def test_iam_configuration_create():
    """Test IAMConfigurationCreate schema (same as base)."""
    data = {
        "name": "Test SCIM",
        "iam_type": "scim",
        "endpoint_url": "https://scim.example.com",
        "client_id": "client456",
        "client_secret": "secret456",
        "mapping_rules": {"email": "emails[0].value"},
        "is_active": False,
        "sync_interval_minutes": 120,
    }
    config = IAMConfigurationCreate(**data)
    assert config.name == "Test SCIM"
    assert config.iam_type == "scim"
    assert config.endpoint_url == "https://scim.example.com"
    assert config.client_id == "client456"
    assert config.client_secret == "secret456"
    assert config.mapping_rules == {"email": "emails[0].value"}
    assert config.is_active is False
    assert config.sync_interval_minutes == 120


def test_iam_configuration_update():
    """Test IAMConfigurationUpdate schema (all optional)."""
    # Partial update
    data = {"name": "Updated Name", "is_active": False}
    update = IAMConfigurationUpdate(**data)
    assert update.name == "Updated Name"
    assert update.is_active is False
    assert update.endpoint_url is None
    assert update.sync_interval_minutes is None

    # Empty update (should be valid)
    update2 = IAMConfigurationUpdate()
    assert update2.name is None
    assert update2.iam_type is None


def test_iam_configuration_response():
    """Test IAMConfigurationResponse schema (includes id and timestamps)."""
    data = {
        "id": 1,
        "name": "Test Config",
        "iam_type": "saml",
        "endpoint_url": "https://idp.example.com",
        "entity_id": "https://sp.example.com/metadata",
        "metadata_url": "https://idp.example.com/metadata.xml",
        "client_id": "client123",
        "client_secret_encrypted": "encrypted_secret",
        "tenant_id": "tenant123",
        "mapping_rules": {"email": "email"},
        "is_active": True,
        "sync_interval_minutes": 30,
        "last_sync": datetime.utcnow(),
        "created_by": 1,
        "created_at": datetime.utcnow(),
        "updated_at": datetime.utcnow(),
    }
    response = IAMConfigurationResponse(**data)
    assert response.id == 1
    assert response.name == "Test Config"
    assert response.client_secret_encrypted == "encrypted_secret"
    assert isinstance(response.last_sync, datetime)
    assert isinstance(response.created_at, datetime)
    assert isinstance(response.updated_at, datetime)


def test_iam_user_base():
    """Test IAMUserBase schema."""
    data = {
        "external_id": "ext-123",
        "username": "johndoe",
        "email": "john@example.com",
        "first_name": "John",
        "last_name": "Doe",
        "attributes": {"department": "Engineering", "groups": ["admin"]},
        "is_active": True,
    }
    user = IAMUserBase(**data)
    assert user.external_id == "ext-123"
    assert user.username == "johndoe"
    assert user.email == "john@example.com"
    assert user.first_name == "John"
    assert user.last_name == "Doe"
    assert user.attributes == {"department": "Engineering", "groups": ["admin"]}
    assert user.is_active is True


def test_iam_user_create():
    """Test IAMUserCreate schema (includes iam_config_id)."""
    data = {
        "iam_config_id": 5,
        "external_id": "ext-456",
        "username": "janedoe",
        "email": "jane@example.com",
        "first_name": "Jane",
        "last_name": "Doe",
        "attributes": {"role": "viewer"},
        "is_active": False,
    }
    user = IAMUserCreate(**data)
    assert user.iam_config_id == 5
    assert user.external_id == "ext-456"
    assert user.username == "janedoe"
    assert user.email == "jane@example.com"
    assert user.first_name == "Jane"
    assert user.last_name == "Doe"
    assert user.attributes == {"role": "viewer"}
    assert user.is_active is False


def test_iam_user_update():
    """Test IAMUserUpdate schema (all optional)."""
    data = {"username": "newusername", "is_active": False}
    update = IAMUserUpdate(**data)
    assert update.username == "newusername"
    assert update.is_active is False
    assert update.email is None
    assert update.attributes is None


def test_iam_user_response():
    """Test IAMUserResponse schema (includes id, timestamps, and iam_config_id)."""
    data = {
        "id": 10,
        "iam_config_id": 5,
        "external_id": "ext-789",
        "username": "responseuser",
        "email": "response@example.com",
        "first_name": "Response",
        "last_name": "User",
        "attributes": {"test": True},
        "is_active": True,
        "last_sync": datetime.utcnow(),
        "created_at": datetime.utcnow(),
        "updated_at": datetime.utcnow(),
    }
    response = IAMUserResponse(**data)
    assert response.id == 10
    assert response.iam_config_id == 5
    assert response.external_id == "ext-789"
    assert response.username == "responseuser"
    assert isinstance(response.last_sync, datetime)
    assert isinstance(response.created_at, datetime)
    assert isinstance(response.updated_at, datetime)


def test_provisioning_task_base():
    """Test ProvisioningTaskBase schema."""
    data = {
        "task_type": "sync",
        "status": "pending",
        "parameters": {"users": ["user1", "user2"]},
        "result": {"processed": 2},
        "total_items": 10,
        "processed_items": 0,
        "error_message": "Something went wrong",
    }
    task = ProvisioningTaskBase(**data)
    assert task.task_type == "sync"
    assert task.status == "pending"
    assert task.parameters == {"users": ["user1", "user2"]}
    assert task.result == {"processed": 2}
    assert task.total_items == 10
    assert task.processed_items == 0
    assert task.error_message == "Something went wrong"


def test_provisioning_task_create():
    """Test ProvisioningTaskCreate schema (includes iam_config_id and created_by)."""
    data = {
        "iam_config_id": 3,
        "task_type": "provision",
        "status": "pending",
        "parameters": {"target": "clickhouse"},
        "created_by": 1,
    }
    task = ProvisioningTaskCreate(**data)
    assert task.iam_config_id == 3
    assert task.task_type == "provision"
    assert task.status == "pending"
    assert task.parameters == {"target": "clickhouse"}
    assert task.created_by == 1
    assert task.total_items is None
    assert task.processed_items is None


def test_provisioning_task_update():
    """Test ProvisioningTaskUpdate schema (all optional)."""
    data = {
        "status": "completed",
        "processed_items": 5,
        "error_message": None,
        "completed_at": datetime.utcnow(),
    }
    update = ProvisioningTaskUpdate(**data)
    assert update.status == "completed"
    assert update.processed_items == 5
    assert update.error_message is None
    assert isinstance(update.completed_at, datetime)
    assert update.started_at is None
    assert update.result is None


def test_provisioning_task_response():
    """Test ProvisioningTaskResponse schema (includes id and timestamps)."""
    started = datetime.utcnow()
    completed = started + timedelta(minutes=5)
    data = {
        "id": 100,
        "iam_config_id": 3,
        "task_type": "sync",
        "status": "completed",
        "parameters": {"users": ["user1"]},
        "result": {"success": True},
        "total_items": 1,
        "processed_items": 1,
        "error_message": None,
        "created_by": 1,
        "started_at": started,
        "completed_at": completed,
        "created_at": started,
        "updated_at": completed,
    }
    response = ProvisioningTaskResponse(**data)
    assert response.id == 100
    assert response.iam_config_id == 3
    assert response.task_type == "sync"
    assert response.status == "completed"
    assert response.total_items == 1
    assert response.processed_items == 1
    assert response.error_message is None
    assert response.created_by == 1
    assert response.started_at == started
    assert response.completed_at == completed
    assert response.created_at == started
    assert response.updated_at == completed


def test_sync_users_request():
    """Test SyncUsersRequest schema."""
    data = {"full_sync": True, "user_ids": ["ext1", "ext2"]}
    req = SyncUsersRequest(**data)
    assert req.full_sync is True
    assert req.user_ids == ["ext1", "ext2"]

    # Default values
    req2 = SyncUsersRequest()
    assert req2.full_sync is False
    assert req2.user_ids is None


def test_provision_users_request():
    """Test ProvisionUsersRequest schema."""
    data = {
        "user_ids": ["ext1", "ext2"],
        "target_system": "clickhouse",
        "role_mapping": {"ext1": "admin", "ext2": "viewer"},
        "password_strategy": "default",
        "custom_password": "secret123",
    }
    req = ProvisionUsersRequest(**data)
    assert req.user_ids == ["ext1", "ext2"]
    assert req.target_system == "clickhouse"
    assert req.role_mapping == {"ext1": "admin", "ext2": "viewer"}
    assert req.password_strategy == "default"
    assert req.custom_password == "secret123"

    # Default values
    req2 = ProvisionUsersRequest(user_ids=["ext3"])
    assert req2.target_system == "both"
    assert req2.role_mapping is None
    assert req2.password_strategy == "default"
    assert req2.custom_password is None


def test_iam_configuration_list_response():
    """Test IAMConfigurationListResponse schema."""
    config_data = {
        "id": 1,
        "name": "Config1",
        "iam_type": "saml",
        "endpoint_url": "https://example.com",
        "client_id": "client1",
        "client_secret_encrypted": "enc",
        "is_active": True,
        "sync_interval_minutes": 30,
        "last_sync": datetime.utcnow(),
        "created_by": 1,
        "created_at": datetime.utcnow(),
        "updated_at": datetime.utcnow(),
    }
    config = IAMConfigurationResponse(**config_data)
    list_resp = IAMConfigurationListResponse(
        items=[config],
        total=1,
        page=1,
        page_size=10,
        total_pages=1
    )
    assert len(list_resp.items) == 1
    assert list_resp.total == 1
    assert list_resp.page == 1
    assert list_resp.page_size == 10
    assert list_resp.total_pages == 1
    assert list_resp.items[0].id == 1


def test_iam_user_list_response():
    """Test IAMUserListResponse schema."""
    user_data = {
        "id": 5,
        "iam_config_id": 1,
        "external_id": "ext5",
        "username": "user5",
        "email": "user5@example.com",
        "first_name": "First",
        "last_name": "Last",
        "attributes": {},
        "is_active": True,
        "last_sync": datetime.utcnow(),
        "created_at": datetime.utcnow(),
        "updated_at": datetime.utcnow(),
    }
    user = IAMUserResponse(**user_data)
    list_resp = IAMUserListResponse(
        items=[user],
        total=1,
        page=1,
        page_size=20,
        total_pages=1
    )
    assert len(list_resp.items) == 1
    assert list_resp.total == 1
    assert list_resp.items[0].external_id == "ext5"


def test_provisioning_task_list_response():
    """Test ProvisioningTaskListResponse schema."""
    task_data = {
        "id": 10,
        "iam_config_id": 1,
        "task_type": "sync",
        "status": "completed",
        "parameters": {},
        "result": {},
        "total_items": 0,
        "processed_items": 0,
        "error_message": None,
        "created_by": 1,
        "started_at": datetime.utcnow(),
        "completed_at": datetime.utcnow(),
        "created_at": datetime.utcnow(),
        "updated_at": datetime.utcnow(),
    }
    task = ProvisioningTaskResponse(**task_data)
    list_resp = ProvisioningTaskListResponse(
        items=[task],
        total=1,
        page=1,
        page_size=5,
        total_pages=1
    )
    assert len(list_resp.items) == 1
    assert list_resp.total == 1
    assert list_resp.items[0].task_type == "sync"