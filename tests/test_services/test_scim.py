"""
Tests for SCIMService.
"""
import pytest
from unittest.mock import Mock, patch, MagicMock
from sqlalchemy.orm import Session
from datetime import datetime
import httpx
from scim2_client import SCIMClient, SCIMRequestError, SCIMResponseError

from src.backend.services.scim import SCIMService
from src.backend.models.iam import IAMConfiguration, IAMUser
from src.backend.schemas.iam import IAMUserCreate, IAMUserUpdate


class TestSCIMService:
    """Test suite for SCIMService."""

    @pytest.fixture
    def mock_db(self):
        """Mock database session."""
        return Mock(spec=Session)

    @pytest.fixture
    def scim_service(self, mock_db):
        """Create SCIMService instance with mocked db."""
        return SCIMService(db=mock_db)

    @pytest.fixture
    def sample_config(self):
        """Sample IAMConfiguration for SCIM."""
        config = Mock(spec=IAMConfiguration)
        config.id = 1
        config.name = "Test SCIM"
        config.iam_type = "scim"
        config.endpoint_url = "https://scim.example.com/v2"
        config.entity_id = None
        config.metadata_url = None
        config.client_id = "client123"
        config.client_secret_encrypted = "encrypted_secret"
        config.tenant_id = "tenant123"
        config.mapping_rules = {"email": "emails[0].value"}
        config.is_active = True
        config.sync_interval_minutes = 60
        config.last_sync = None
        config.created_by = 1
        return config

    def test_get_scim_config_found(self, scim_service, mock_db, sample_config):
        """Test get_scim_config returns active SCIM configuration."""
        mock_db.query.return_value.filter.return_value.first.return_value = sample_config
        config = scim_service.get_scim_config(1)
        assert config is sample_config
        mock_db.query.assert_called_once_with(IAMConfiguration)

    def test_get_scim_config_not_found(self, scim_service, mock_db):
        """Test get_scim_config returns None when not found."""
        mock_db.query.return_value.filter.return_value.first.return_value = None
        config = scim_service.get_scim_config(999)
        assert config is None

    @patch('src.backend.services.scim.encryption_service')
    def test_create_client_success_with_basic_auth(self, mock_encryption, scim_service, sample_config):
        """Test create_client returns SCIMClient with basic auth."""
        mock_encryption.decrypt.return_value = "decrypted_secret"
        with patch('src.backend.services.scim.SCIMClient') as mock_client_class:
            mock_client = Mock()
            mock_client_class.return_value = mock_client
            client = scim_service.create_client(sample_config)
            assert client is mock_client
            mock_client_class.assert_called_once_with(
                base_url=sample_config.endpoint_url,
                auth=("client123", "decrypted_secret"),
                headers={
                    'Content-Type': 'application/scim+json',
                    'Accept': 'application/scim+json',
                },
                verify_ssl=True,
                timeout=30.0,
            )

    @patch('src.backend.services.scim.encryption_service')
    def test_create_client_with_bearer_token(self, mock_encryption, scim_service, sample_config):
        """Test create_client uses bearer token when no client secret."""
        sample_config.client_secret_encrypted = None
        mock_encryption.decrypt.return_value = None
        with patch('src.backend.services.scim.SCIMClient') as mock_client_class:
            mock_client = Mock()
            mock_client_class.return_value = mock_client
            client = scim_service.create_client(sample_config)
            assert client is mock_client
            # Should have Authorization header
            call_kwargs = mock_client_class.call_args[1]
            assert 'Authorization' in call_kwargs['headers']
            assert call_kwargs['headers']['Authorization'] == 'Bearer client123'
            assert call_kwargs['auth'] is None

    @patch('src.backend.services.scim.encryption_service')
    def test_create_client_no_auth(self, mock_encryption, scim_service, sample_config):
        """Test create_client with no authentication."""
        sample_config.client_id = None
        sample_config.client_secret_encrypted = None
        with patch('src.backend.services.scim.SCIMClient') as mock_client_class:
            mock_client = Mock()
            mock_client_class.return_value = mock_client
            client = scim_service.create_client(sample_config)
            assert client is mock_client
            call_kwargs = mock_client_class.call_args[1]
            assert call_kwargs['auth'] is None
            assert 'Authorization' not in call_kwargs['headers']

    def test_create_client_missing_endpoint(self, scim_service, sample_config):
        """Test create_client returns None when endpoint_url missing."""
        sample_config.endpoint_url = None
        client = scim_service.create_client(sample_config)
        assert client is None

    @patch('src.backend.services.scim.encryption_service')
    def test_create_client_exception(self, mock_encryption, scim_service, sample_config):
        """Test create_client returns None on exception."""
        mock_encryption.decrypt.return_value = "secret"
        with patch('src.backend.services.scim.SCIMClient', side_effect=Exception("Connection failed")):
            client = scim_service.create_client(sample_config)
            assert client is None

    @patch('src.backend.services.scim.SCIMClient')
    @patch('src.backend.services.scim.encryption_service')
    def test_test_connection_success(self, mock_encryption, mock_client_class, scim_service, sample_config):
        """Test test_connection returns success."""
        mock_encryption.decrypt.return_value = "secret"
        mock_client = Mock()
        mock_response = Mock()
        mock_response.status_code = 200
        mock_response.text = "OK"
        mock_client.get_service_provider_config.return_value = mock_response
        mock_client_class.return_value = mock_client
        with patch.object(scim_service, 'get_scim_config', return_value=sample_config):
            success, error = scim_service.test_connection(1)
            assert success is True
            assert error is None
            mock_client.get_service_provider_config.assert_called_once()

    def test_test_connection_no_config(self, scim_service):
        """Test test_connection returns failure when config not found."""
        with patch.object(scim_service, 'get_scim_config', return_value=None):
            success, error = scim_service.test_connection(1)
            assert success is False
            assert "not found" in error

    @patch('src.backend.services.scim.SCIMClient')
    @patch('src.backend.services.scim.encryption_service')
    def test_test_connection_http_error(self, mock_encryption, mock_client_class, scim_service, sample_config):
        """Test test_connection returns failure on HTTP error."""
        mock_encryption.decrypt.return_value = "secret"
        mock_client = Mock()
        mock_response = Mock()
        mock_response.status_code = 401
        mock_response.text = "Unauthorized"
        mock_client.get_service_provider_config.return_value = mock_response
        mock_client_class.return_value = mock_client
        with patch.object(scim_service, 'get_scim_config', return_value=sample_config):
            success, error = scim_service.test_connection(1)
            assert success is False
            assert "HTTP 401" in error

    @patch('src.backend.services.scim.SCIMClient')
    @patch('src.backend.services.scim.encryption_service')
    def test_test_connection_exception(self, mock_encryption, mock_client_class, scim_service, sample_config):
        """Test test_connection returns failure on exception."""
        mock_encryption.decrypt.return_value = "secret"
        mock_client = Mock()
        mock_client.get_service_provider_config.side_effect = Exception("Network error")
        mock_client_class.return_value = mock_client
        with patch.object(scim_service, 'get_scim_config', return_value=sample_config):
            success, error = scim_service.test_connection(1)
            assert success is False
            assert "Network error" in error

    @patch('src.backend.services.scim.SCIMClient')
    @patch('src.backend.services.scim.encryption_service')
    def test_sync_users_success(self, mock_encryption, mock_client_class, scim_service, sample_config, mock_db):
        """Test sync_users returns counts and errors."""
        mock_encryption.decrypt.return_value = "secret"
        mock_client = Mock()
        mock_response = Mock()
        mock_response.status_code = 200
        mock_response.json.return_value = {
            "Resources": [
                {
                    "id": "user1",
                    "userName": "johndoe",
                    "emails": [{"value": "john@example.com", "primary": True}],
                    "name": {"givenName": "John", "familyName": "Doe"},
                    "active": True,
                },
                {
                    "id": "user2",
                    "userName": "janedoe",
                    "emails": [{"value": "jane@example.com", "primary": True}],
                    "name": {"givenName": "Jane", "familyName": "Doe"},
                    "active": False,
                },
            ]
        }
        mock_client.get_users.return_value = mock_response
        mock_client_class.return_value = mock_client

        # Mock database queries
        mock_db.query.return_value.filter.return_value.first.return_value = None  # No existing users

        with patch.object(scim_service, 'get_scim_config', return_value=sample_config):
            total, synced, errors = scim_service.sync_users(1, force_full_sync=False)
            assert total == 2
            assert synced == 2
            assert errors == []
            # Ensure last_sync was updated
            assert sample_config.last_sync is not None
            mock_db.commit.assert_called()

    @patch('src.backend.services.scim.SCIMClient')
    @patch('src.backend.services.scim.encryption_service')
    def test_sync_users_http_error(self, mock_encryption, mock_client_class, scim_service, sample_config):
        """Test sync_users returns error when HTTP request fails."""
        mock_encryption.decrypt.return_value = "secret"
        mock_client = Mock()
        mock_response = Mock()
        mock_response.status_code = 500
        mock_response.text = "Internal Server Error"
        mock_client.get_users.return_value = mock_response
        mock_client_class.return_value = mock_client

        with patch.object(scim_service, 'get_scim_config', return_value=sample_config):
            total, synced, errors = scim_service.sync_users(1)
            assert total == 0
            assert synced == 0
            assert len(errors) == 1
            assert "HTTP 500" in errors[0]["error"]

    def test_sync_users_no_config(self, scim_service):
        """Test sync_users returns error when config not found."""
        with patch.object(scim_service, 'get_scim_config', return_value=None):
            total, synced, errors = scim_service.sync_users(1)
            assert total == 0
            assert synced == 0
            assert len(errors) == 1
            assert "not found" in errors[0]["error"]

    @patch('src.backend.services.scim.SCIMClient')
    @patch('src.backend.services.scim.encryption_service')
    def test_sync_users_client_failure(self, mock_encryption, mock_client_class, scim_service, sample_config):
        """Test sync_users returns error when client creation fails."""
        mock_encryption.decrypt.return_value = "secret"
        mock_client_class.return_value = None
        with patch.object(scim_service, 'get_scim_config', return_value=sample_config):
            total, synced, errors = scim_service.sync_users(1)
            assert total == 0
            assert synced == 0
            assert len(errors) == 1
            assert "Failed to create SCIM client" in errors[0]["error"]

    def test_extract_username_from_userName(self, scim_service):
        """Test _extract_username returns userName field."""
        scim_user = {"userName": "johndoe", "id": "123"}
        username = scim_service._extract_username(scim_user)
        assert username == "johndoe"

    def test_extract_username_from_email(self, scim_service):
        """Test _extract_username extracts from email."""
        scim_user = {
            "id": "123",
            "emails": [{"value": "john.doe@example.com", "primary": True}]
        }
        username = scim_service._extract_username(scim_user)
        assert username == "john.doe"

    def test_extract_username_fallback_to_id(self, scim_service):
        """Test _extract_username falls back to id."""
        scim_user = {"id": "user-123"}
        username = scim_service._extract_username(scim_user)
        assert username == "user-123"

    def test_extract_email_primary(self, scim_service):
        """Test _extract_email returns primary email."""
        scim_user = {
            "emails": [
                {"value": "secondary@example.com", "primary": False},
                {"value": "primary@example.com", "primary": True},
            ]
        }
        email = scim_service._extract_email(scim_user)
        assert email == "primary@example.com"

    def test_extract_email_first(self, scim_service):
        """Test _extract_email returns first email if no primary."""
        scim_user = {
            "emails": [
                {"value": "first@example.com"},
                {"value": "second@example.com"},
            ]
        }
        email = scim_service._extract_email(scim_user)
        assert email == "first@example.com"

    def test_extract_email_no_emails(self, scim_service):
        """Test _extract_email returns None when no emails."""
        scim_user = {}
        email = scim_service._extract_email(scim_user)
        assert email is None

    def test_extract_first_name(self, scim_service):
        """Test _extract_first_name returns givenName."""
        scim_user = {"name": {"givenName": "John", "familyName": "Doe"}}
        first_name = scim_service._extract_first_name(scim_user)
        assert first_name == "John"

    def test_extract_first_name_missing(self, scim_service):
        """Test _extract_first_name returns empty string."""
        scim_user = {}
        first_name = scim_service._extract_first_name(scim_user)
        assert first_name == ""

    def test_extract_last_name(self, scim_service):
        """Test _extract_last_name returns familyName."""
        scim_user = {"name": {"givenName": "John", "familyName": "Doe"}}
        last_name = scim_service._extract_last_name(scim_user)
        assert last_name == "Doe"

    def test_extract_last_name_missing(self, scim_service):
        """Test _extract_last_name returns empty string."""
        scim_user = {}
        last_name = scim_service._extract_last_name(scim_user)
        assert last_name == ""

    def test_extract_attributes(self, scim_service):
        """Test _extract_attributes returns filtered attributes."""
        scim_user = {
            "id": "123",
            "userName": "johndoe",
            "emails": [{"value": "john@example.com"}],
            "name": {"givenName": "John"},
            "meta": {"resourceType": "User"},
            "extraField": "extra",
        }
        attributes = scim_service._extract_attributes(scim_user)
        # Should exclude standard fields
        assert "id" not in attributes
        assert "userName" not in attributes
        assert "emails" not in attributes
        assert "name" not in attributes
        assert "meta" not in attributes
        # Should include extra fields
        assert attributes["extraField"] == "extra"

    @patch('src.backend.services.scim.datetime')
    def test_process_scim_user_create_new(self, mock_datetime, scim_service, sample_config, mock_db):
        """Test _process_scim_user creates new IAMUser."""
        mock_now = datetime(2026, 5, 18, 10, 0, 0)
        mock_datetime.utcnow.return_value = mock_now
        scim_user = {
            "id": "ext123",
            "userName": "newuser",
            "emails": [{"value": "new@example.com", "primary": True}],
            "name": {"givenName": "New", "familyName": "User"},
            "active": True,
            "department": "IT",
        }
        # Mock no existing user
        mock_db.query.return_value.filter.return_value.first.return_value = None

        success = scim_service._process_scim_user(sample_config, scim_user, False)
        assert success is True
        # Should have added a new IAMUser
        mock_db.add.assert_called_once()
        added_user = mock_db.add.call_args[0][0]
        assert added_user.iam_config_id == sample_config.id
        assert added_user.external_id == "ext123"
        assert added_user.username == "newuser"
        assert added_user.email == "new@example.com"
        assert added_user.first_name == "New"
        assert added_user.last_name == "User"
        assert added_user.is_active is True
        assert added_user.attributes == {"department": "IT"}
        assert added_user.last_sync == mock_now
        mock_db.commit.assert_called_once()

    @patch('src.backend.services.scim.datetime')
    def test_process_scim_user_update_existing(self, mock_datetime, scim_service, sample_config, mock_db):
        """Test _process_scim_user updates existing IAMUser."""
        mock_now = datetime(2026, 5, 18, 10, 0, 0)
        mock_datetime.utcnow.return_value = mock_now
        scim_user = {
            "id": "ext123",
            "userName": "updateduser",
            "emails": [{"value": "updated@example.com", "primary": True}],
            "name": {"givenName": "Updated", "familyName": "User"},
            "active": False,
            "department": "HR",
        }
        existing_user = Mock(spec=IAMUser)
        existing_user.username = "olduser"
        existing_user.email = "old@example.com"
        existing_user.first_name = "Old"
        existing_user.last_name = "User"
        existing_user.is_active = True
        existing_user.attributes = {"department": "IT"}
        mock_db.query.return_value.filter.return_value.first.return_value = existing_user

        success = scim_service._process_scim_user(sample_config, scim_user, False)
        assert success is True
        # Should have updated fields
        assert existing_user.username == "updateduser"
        assert existing_user.email == "updated@example.com"
        assert existing_user.first_name == "Updated"
        assert existing_user.last_name == "User"
        assert existing_user.is_active is False
        assert existing_user.attributes == {"department": "HR"}
        assert existing_user.last_sync == mock_now
        mock_db.commit.assert_called_once()

    def test_process_scim_user_no_id(self, scim_service, sample_config):
        """Test _process_scim_user returns False when SCIM user missing id."""
        scim_user = {"userName": "user"}
        success = scim_service._process_scim_user(sample_config, scim_user, False)
        assert success is False

    @patch('src.backend.services.scim.datetime')
    def test_process_scim_user_no_update_needed(self, mock_datetime, scim_service, sample_config, mock_db):
        """Test _process_scim_user returns False when no changes."""
        mock_now = datetime(2026, 5, 18, 10, 0, 0)
        mock_datetime.utcnow.return_value = mock_now
        scim_user = {
            "id": "ext123",
            "userName": "sameuser",
            "emails": [{"value": "same@example.com", "primary": True}],
            "name": {"givenName": "Same", "familyName": "User"},
            "active": True,
        }
        existing_user = Mock(spec=IAMUser)
        existing_user.username = "sameuser"
        existing_user.email = "same@example.com"
        existing_user.first_name = "Same"
        existing_user.last_name = "User"
        existing_user.is_active = True
        existing_user.attributes = {}
        mock_db.query.return_value.filter.return_value.first.return_value = existing_user

        success = scim_service._process_scim_user(sample_config, scim_user, False)
        assert success is False
        mock_db.commit.assert_not_called()

    @patch('src.backend.services.scim.datetime')
    def test_process_scim_user_force_full_sync(self, mock_datetime, scim_service, sample_config, mock_db):
        """Test _process_scim_user updates even if no changes when force_full_sync=True."""
        mock_now = datetime(2026, 5, 18, 10, 0, 0)
        mock_datetime.utcnow.return_value = mock_now
        scim_user = {
            "id": "ext123",
            "userName": "sameuser",
            "emails": [{"value": "same@example.com", "primary": True}],
            "name": {"givenName": "Same", "familyName": "User"},
            "active": True,
        }
        existing_user = Mock(spec=IAMUser)
        existing_user.username = "sameuser"
        existing_user.email = "same@example.com"
        existing_user.first_name = "Same"
        existing_user.last_name = "User"
        existing_user.is_active = True
        existing_user.attributes = {}
        mock_db.query.return_value.filter.return_value.first.return_value = existing_user

        success = scim_service._process_scim_user(sample_config, scim_user, True)
        assert success is True
        # Should have updated last_sync
        assert existing_user.last_sync == mock_now
        mock_db.commit.assert_called_once()