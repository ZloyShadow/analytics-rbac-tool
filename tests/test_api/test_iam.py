"""
Integration tests for IAM API endpoints.
"""
import pytest
from fastapi.testclient import TestClient
from sqlalchemy.orm import Session
from datetime import datetime, timedelta

from src.backend.models.iam import IAMConfiguration, IAMUser, ProvisioningTask
from src.backend.models.user import User
from src.backend.app.security import get_password_hash


def test_list_iam_configurations_success(client: TestClient, db_session: Session, admin_token: str):
    """Test listing IAM configurations as superuser."""
    # Create a test IAM configuration
    config = IAMConfiguration(
        name="Test SAML",
        iam_type="saml",
        endpoint_url="https://saml.example.com",
        entity_id="https://sp.example.com",
        metadata_url="https://saml.example.com/metadata.xml",
        client_id=None,
        client_secret_encrypted=None,
        tenant_id=None,
        mapping_rules={"email": "email"},
        is_active=True,
        sync_interval_minutes=60,
        created_by=1
    )
    db_session.add(config)
    db_session.commit()

    response = client.get(
        "/api/v1/iam/configurations",
        headers={"Authorization": f"Bearer {admin_token}"}
    )
    assert response.status_code == 200
    data = response.json()
    assert data["success"] is True
    assert data["data"]["total"] >= 1
    assert len(data["data"]["items"]) >= 1
    assert data["data"]["items"][0]["name"] == "Test SAML"


def test_list_iam_configurations_forbidden(client: TestClient, db_session: Session):
    """Test listing IAM configurations as non-superuser."""
    # Create a regular user
    user = User(
        username="regular",
        email="regular@example.com",
        password_hash=get_password_hash("password"),
        is_active=True,
        is_superuser=False
    )
    db_session.add(user)
    db_session.commit()
    # Get token for regular user
    login_response = client.post(
        "/api/v1/auth/login",
        data={"username": "regular", "password": "password"},
        headers={"Content-Type": "application/x-www-form-urlencoded"}
    )
    token = login_response.json()["data"]["data"]["access_token"]

    response = client.get(
        "/api/v1/iam/configurations",
        headers={"Authorization": f"Bearer {token}"}
    )
    assert response.status_code == 403
    data = response.json()
    assert data["detail"] == "Insufficient permissions"


def test_create_iam_configuration_success(client: TestClient, db_session: Session, admin_token: str):
    """Test creating a new IAM configuration."""
    payload = {
        "name": "New SAML Config",
        "iam_type": "saml",
        "endpoint_url": "https://idp.example.com",
        "entity_id": "https://sp.example.com",
        "metadata_url": "https://idp.example.com/metadata.xml",
        "client_id": None,
        "client_secret": None,
        "tenant_id": None,
        "mapping_rules": {"email": "email"},
        "is_active": True,
        "sync_interval_minutes": 30
    }
    response = client.post(
        "/api/v1/iam/configurations",
        json=payload,
        headers={"Authorization": f"Bearer {admin_token}"}
    )
    assert response.status_code == 201
    data = response.json()
    assert data["success"] is True
    assert data["message"] == "IAM configuration created successfully"
    assert data["data"]["name"] == "New SAML Config"
    assert data["data"]["iam_type"] == "saml"
    assert data["data"]["is_active"] is True
    # Verify configuration was saved in database
    config = db_session.query(IAMConfiguration).filter(IAMConfiguration.name == "New SAML Config").first()
    assert config is not None
    assert config.endpoint_url == "https://idp.example.com"


def test_create_iam_configuration_with_secret(client: TestClient, db_session: Session, admin_token: str):
    """Test creating IAM configuration with encrypted client secret."""
    payload = {
        "name": "SCIM Config",
        "iam_type": "scim",
        "endpoint_url": "https://scim.example.com",
        "entity_id": None,
        "metadata_url": None,
        "client_id": "client123",
        "client_secret": "supersecret",
        "tenant_id": "tenant123",
        "mapping_rules": {"groups": "roles"},
        "is_active": True,
        "sync_interval_minutes": 60
    }
    response = client.post(
        "/api/v1/iam/configurations",
        json=payload,
        headers={"Authorization": f"Bearer {admin_token}"}
    )
    assert response.status_code == 201
    data = response.json()
    assert data["success"] is True
    # Verify secret is not returned in response
    assert "client_secret" not in data["data"]
    # Verify secret is encrypted in database
    config = db_session.query(IAMConfiguration).filter(IAMConfiguration.name == "SCIM Config").first()
    assert config.client_secret_encrypted is not None
    assert config.client_secret_encrypted != "supersecret"


def test_get_iam_configuration_success(client: TestClient, db_session: Session, admin_token: str):
    """Test retrieving a specific IAM configuration."""
    config = IAMConfiguration(
        name="Get Test",
        iam_type="saml",
        endpoint_url="https://get.example.com",
        entity_id="https://sp.example.com",
        metadata_url="https://get.example.com/metadata.xml",
        mapping_rules={},
        is_active=True,
        sync_interval_minutes=60,
        created_by=1
    )
    db_session.add(config)
    db_session.commit()
    config_id = config.id

    response = client.get(
        f"/api/v1/iam/configurations/{config_id}",
        headers={"Authorization": f"Bearer {admin_token}"}
    )
    assert response.status_code == 200
    data = response.json()
    assert data["success"] is True
    assert data["data"]["id"] == config_id
    assert data["data"]["name"] == "Get Test"


def test_get_iam_configuration_not_found(client: TestClient, admin_token: str):
    """Test retrieving non-existent IAM configuration."""
    response = client.get(
        "/api/v1/iam/configurations/99999",
        headers={"Authorization": f"Bearer {admin_token}"}
    )
    assert response.status_code == 404
    data = response.json()
    assert data["detail"] == "IAM configuration not found"


def test_update_iam_configuration_success(client: TestClient, db_session: Session, admin_token: str):
    """Test updating an IAM configuration."""
    config = IAMConfiguration(
        name="Update Test",
        iam_type="saml",
        endpoint_url="https://old.example.com",
        entity_id="https://sp.example.com",
        metadata_url="https://old.example.com/metadata.xml",
        mapping_rules={},
        is_active=False,
        sync_interval_minutes=30,
        created_by=1
    )
    db_session.add(config)
    db_session.commit()
    config_id = config.id

    payload = {
        "name": "Updated Name",
        "is_active": True,
        "sync_interval_minutes": 120
    }
    response = client.put(
        f"/api/v1/iam/configurations/{config_id}",
        json=payload,
        headers={"Authorization": f"Bearer {admin_token}"}
    )
    assert response.status_code == 200
    data = response.json()
    assert data["success"] is True
    assert data["message"] == "IAM configuration updated successfully"
    assert data["data"]["name"] == "Updated Name"
    assert data["data"]["is_active"] is True
    assert data["data"]["sync_interval_minutes"] == 120
    # Verify update in database
    updated = db_session.query(IAMConfiguration).filter(IAMConfiguration.id == config_id).first()
    assert updated.name == "Updated Name"
    assert updated.is_active is True
    assert updated.sync_interval_minutes == 120


def test_update_iam_configuration_with_secret(client: TestClient, db_session: Session, admin_token: str):
    """Test updating client secret."""
    config = IAMConfiguration(
        name="Secret Update",
        iam_type="scim",
        endpoint_url="https://scim.example.com",
        client_id="old_client",
        client_secret_encrypted=None,
        mapping_rules={},
        is_active=True,
        sync_interval_minutes=60,
        created_by=1
    )
    db_session.add(config)
    db_session.commit()
    config_id = config.id

    payload = {
        "client_secret": "newsecret123"
    }
    response = client.put(
        f"/api/v1/iam/configurations/{config_id}",
        json=payload,
        headers={"Authorization": f"Bearer {admin_token}"}
    )
    assert response.status_code == 200
    data = response.json()
    assert data["success"] is True
    # Verify secret is encrypted in database
    updated = db_session.query(IAMConfiguration).filter(IAMConfiguration.id == config_id).first()
    assert updated.client_secret_encrypted is not None
    assert updated.client_secret_encrypted != "newsecret123"


def test_delete_iam_configuration_success(client: TestClient, db_session: Session, admin_token: str):
    """Test deleting an IAM configuration without dependencies."""
    config = IAMConfiguration(
        name="Delete Me",
        iam_type="saml",
        endpoint_url="https://delete.example.com",
        entity_id="https://sp.example.com",
        mapping_rules={},
        is_active=True,
        sync_interval_minutes=60,
        created_by=1
    )
    db_session.add(config)
    db_session.commit()
    config_id = config.id

    response = client.delete(
        f"/api/v1/iam/configurations/{config_id}",
        headers={"Authorization": f"Bearer {admin_token}"}
    )
    assert response.status_code == 200
    data = response.json()
    assert data["success"] is True
    assert data["message"] == "IAM configuration deleted successfully"
    # Verify deletion
    deleted = db_session.query(IAMConfiguration).filter(IAMConfiguration.id == config_id).first()
    assert deleted is None


def test_delete_iam_configuration_with_dependencies(client: TestClient, db_session: Session, admin_token: str):
    """Test deleting configuration with dependent users fails."""
    config = IAMConfiguration(
        name="With Users",
        iam_type="saml",
        endpoint_url="https://users.example.com",
        entity_id="https://sp.example.com",
        mapping_rules={},
        is_active=True,
        sync_interval_minutes=60,
        created_by=1
    )
    db_session.add(config)
    db_session.commit()
    config_id = config.id

    # Create dependent IAM user
    iam_user = IAMUser(
        iam_config_id=config_id,
        external_id="ext123",
        username="user1",
        email="user1@example.com",
        first_name="John",
        last_name="Doe",
        attributes={},
        is_active=True,
        last_sync=datetime.utcnow()
    )
    db_session.add(iam_user)
    db_session.commit()

    response = client.delete(
        f"/api/v1/iam/configurations/{config_id}",
        headers={"Authorization": f"Bearer {admin_token}"}
    )
    assert response.status_code == 400
    data = response.json()
    assert data["detail"] == "Cannot delete configuration with dependent users or tasks"


def test_sync_iam_users_success(client: TestClient, db_session: Session, admin_token: str):
    """Test triggering user synchronization."""
    config = IAMConfiguration(
        name="Sync Test",
        iam_type="scim",
        endpoint_url="https://sync.example.com",
        client_id="client",
        client_secret_encrypted=None,
        mapping_rules={},
        is_active=True,
        sync_interval_minutes=60,
        created_by=1
    )
    db_session.add(config)
    db_session.commit()
    config_id = config.id

    payload = {
        "force_full_sync": True
    }
    response = client.post(
        f"/api/v1/iam/configurations/{config_id}/sync",
        json=payload,
        headers={"Authorization": f"Bearer {admin_token}"}
    )
    assert response.status_code == 200
    data = response.json()
    assert data["success"] is True
    assert data["message"] == "User synchronization started"
    assert data["data"]["task_type"] == "sync_users"
    assert data["data"]["status"] == "completed"  # because mock implementation
    # Verify task created
    task = db_session.query(ProvisioningTask).filter(ProvisioningTask.iam_config_id == config_id).first()
    assert task is not None
    assert task.task_type == "sync_users"


def test_sync_iam_users_inactive_config(client: TestClient, db_session: Session, admin_token: str):
    """Test sync fails for inactive configuration."""
    config = IAMConfiguration(
        name="Inactive",
        iam_type="scim",
        endpoint_url="https://inactive.example.com",
        mapping_rules={},
        is_active=False,
        sync_interval_minutes=60,
        created_by=1
    )
    db_session.add(config)
    db_session.commit()
    config_id = config.id

    payload = {"force_full_sync": False}
    response = client.post(
        f"/api/v1/iam/configurations/{config_id}/sync",
        json=payload,
        headers={"Authorization": f"Bearer {admin_token}"}
    )
    assert response.status_code == 400
    data = response.json()
    assert data["detail"] == "IAM configuration is not active"


def test_provision_users_success(client: TestClient, db_session: Session, admin_token: str):
    """Test triggering user provisioning."""
    config = IAMConfiguration(
        name="Provision Test",
        iam_type="scim",
        endpoint_url="https://provision.example.com",
        mapping_rules={},
        is_active=True,
        sync_interval_minutes=60,
        created_by=1
    )
    db_session.add(config)
    db_session.commit()
    config_id = config.id

    # Create IAM users
    user1 = IAMUser(
        iam_config_id=config_id,
        external_id="ext1",
        username="user1",
        email="user1@example.com",
        first_name="Alice",
        last_name="Smith",
        attributes={},
        is_active=True,
        last_sync=datetime.utcnow()
    )
    user2 = IAMUser(
        iam_config_id=config_id,
        external_id="ext2",
        username="user2",
        email="user2@example.com",
        first_name="Bob",
        last_name="Jones",
        attributes={},
        is_active=True,
        last_sync=datetime.utcnow()
    )
    db_session.add_all([user1, user2])
    db_session.commit()
    user_ids = [user1.id, user2.id]

    payload = {
        "user_ids": user_ids,
        "target_systems": ["clickhouse", "superset"],
        "password_strategy": "default",
        "custom_password": None,
        "role_mapping": {}
    }
    response = client.post(
        f"/api/v1/iam/configurations/{config_id}/provision",
        json=payload,
        headers={"Authorization": f"Bearer {admin_token}"}
    )
    assert response.status_code == 200
    data = response.json()
    assert data["success"] is True
    assert data["message"] == "User provisioning started"
    assert data["data"]["task_type"] == "provision_users"
    assert data["data"]["total_items"] == 2
    # Verify task created
    task = db_session.query(ProvisioningTask).filter(ProvisioningTask.iam_config_id == config_id).first()
    assert task is not None
    assert task.task_type == "provision_users"
    assert task.total_items == 2


def test_provision_users_invalid_user_ids(client: TestClient, db_session: Session, admin_token: str):
    """Test provisioning with invalid user IDs."""
    config = IAMConfiguration(
        name="Provision Invalid",
        iam_type="scim",
        endpoint_url="https://invalid.example.com",
        mapping_rules={},
        is_active=True,
        sync_interval_minutes=60,
        created_by=1
    )
    db_session.add(config)
    db_session.commit()
    config_id = config.id

    payload = {
        "user_ids": [999, 1000],  # non-existent
        "target_systems": ["clickhouse"],
        "password_strategy": "default"
    }
    response = client.post(
        f"/api/v1/iam/configurations/{config_id}/provision",
        json=payload,
        headers={"Authorization": f"Bearer {admin_token}"}
    )
    assert response.status_code == 400
    data = response.json()
    assert "invalid" in data["detail"].lower() or "belong" in data["detail"]


def test_list_iam_users_success(client: TestClient, db_session: Session, admin_token: str):
    """Test listing IAM users."""
    config = IAMConfiguration(
        name="User List Config",
        iam_type="saml",
        endpoint_url="https://users.example.com",
        entity_id="https://sp.example.com",
        mapping_rules={},
        is_active=True,
        sync_interval_minutes=60,
        created_by=1
    )
    db_session.add(config)
    db_session.commit()
    config_id = config.id

    for i in range(5):
        user = IAMUser(
            iam_config_id=config_id,
            external_id=f"ext{i}",
            username=f"user{i}",
            email=f"user{i}@example.com",
            first_name=f"First{i}",
            last_name=f"Last{i}",
            attributes={},
            is_active=True,
            last_sync=datetime.utcnow()
        )
        db_session.add(user)
    db_session.commit()

    response = client.get(
        "/api/v1/iam/users",
        headers={"Authorization": f"Bearer {admin_token}"}
    )
    assert response.status_code == 200
    data = response.json()
    assert data["success"] is True
    assert data["data"]["total"] >= 5
    assert len(data["data"]["items"]) >= 5

    # Filter by config_id
    response = client.get(
        f"/api/v1/iam/users?config_id={config_id}",
        headers={"Authorization": f"Bearer {admin_token}"}
    )
    assert response.status_code == 200
    data = response.json()
    assert data["data"]["total"] == 5
    assert all(item["iam_config_id"] == config_id for item in data["data"]["items"])


def test_get_iam_user_success(client: TestClient, db_session: Session, admin_token: str):
    """Test retrieving a specific IAM user."""
    config = IAMConfiguration(
        name="Get User Config",
        iam_type="saml",
        endpoint_url="https://getuser.example.com",
        entity_id="https://sp.example.com",
        mapping_rules={},
        is_active=True,
        sync_interval_minutes=60,
        created_by=1
    )
    db_session.add(config)
    db_session.commit()

    iam_user = IAMUser(
        iam_config_id=config.id,
        external_id="unique123",
        username="specificuser",
        email="specific@example.com",
        first_name="Specific",
        last_name="User",
        attributes={"department": "IT"},
        is_active=True,
        last_sync=datetime.utcnow()
    )
    db_session.add(iam_user)
    db_session.commit()
    user_id = iam_user.id

    response = client.get(
        f"/api/v1/iam/users/{user_id}",
        headers={"Authorization": f"Bearer {admin_token}"}
    )
    assert response.status_code == 200
    data = response.json()
    assert data["success"] is True
    assert data["data"]["id"] == user_id
    assert data["data"]["username"] == "specificuser"
    assert data["data"]["email"] == "specific@example.com"


def test_list_provisioning_tasks_success(client: TestClient, db_session: Session, admin_token: str):
    """Test listing provisioning tasks."""
    config = IAMConfiguration(
        name="Task Config",
        iam_type="scim",
        endpoint_url="https://tasks.example.com",
        mapping_rules={},
        is_active=True,
        sync_interval_minutes=60,
        created_by=1
    )
    db_session.add(config)
    db_session.commit()
    config_id = config.id

    for i in range(3):
        task = ProvisioningTask(
            iam_config_id=config_id,
            task_type="sync_users",
            status="completed",
            parameters={},
            result={"processed": i},
            total_items=i,
            processed_items=i,
            created_by=1,
            started_at=datetime.utcnow(),
            completed_at=datetime.utcnow()
        )
        db_session.add(task)
    db_session.commit()

    response = client.get(
        "/api/v1/iam/tasks",
        headers={"Authorization": f"Bearer {admin_token}"}
    )
    assert response.status_code == 200
    data = response.json()
    assert data["success"] is True
    assert data["data"]["total"] >= 3

    # Filter by config_id
    response = client.get(
        f"/api/v1/iam/tasks?config_id={config_id}",
        headers={"Authorization": f"Bearer {admin_token}"}
    )
    assert response.status_code == 200
    data = response.json()
    assert data["data"]["total"] == 3
    assert all(item["iam_config_id"] == config_id for item in data["data"]["items"])

    # Filter by status
    response = client.get(
        f"/api/v1/iam/tasks?status=completed",
        headers={"Authorization": f"Bearer {admin_token}"}
    )
    assert response.status_code == 200
    data = response.json()
    assert all(item["status"] == "completed" for item in data["data"]["items"])


def test_get_provisioning_task_success(client: TestClient, db_session: Session, admin_token: str):
    """Test retrieving a specific provisioning task."""
    config = IAMConfiguration(
        name="Task Detail Config",
        iam_type="scim",
        endpoint_url="https://taskdetail.example.com",
        mapping_rules={},
        is_active=True,
        sync_interval_minutes=60,
        created_by=1
    )
    db_session.add(config)
    db_session.commit()

    task = ProvisioningTask(
        iam_config_id=config.id,
        task_type="provision_users",
        status="pending",
        parameters={"target_systems": ["clickhouse"]},
        result=None,
        total_items=10,
        processed_items=0,
        created_by=1,
        started_at=None,
        completed_at=None
    )
    db_session.add(task)
    db_session.commit()
    task_id = task.id

    response = client.get(
        f"/api/v1/iam/tasks/{task_id}",
        headers={"Authorization": f"Bearer {admin_token}"}
    )
    assert response.status_code == 200
    data = response.json()
    assert data["success"] is True
    assert data["data"]["id"] == task_id
    assert data["data"]["task_type"] == "provision_users"
    assert data["data"]["status"] == "pending"
    assert data["data"]["total_items"] == 10