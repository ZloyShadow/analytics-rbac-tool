"""
Tests for EncryptionService.
"""
import pytest
import base64
from unittest.mock import patch, MagicMock
from src.backend.services.encryption import EncryptionService, encryption_service
from src.backend.app.config import settings


class TestEncryptionService:
    """Test suite for EncryptionService."""

    def test_init_with_default_key(self):
        """Test initialization with default key from settings."""
        with patch('src.backend.services.encryption.settings') as mock_settings:
            mock_settings.IAM_ENCRYPTION_KEY = "test-encryption-key-123"
            service = EncryptionService()
            assert service.encryption_key == "test-encryption-key-123"

    def test_init_with_custom_key(self):
        """Test initialization with custom encryption key."""
        service = EncryptionService(encryption_key="custom-key-456")
        assert service.encryption_key == "custom-key-456"

    def test_encrypt_decrypt_roundtrip(self):
        """Test that encrypting and decrypting returns original text."""
        service = EncryptionService(encryption_key="test-key")
        plaintext = "super_secret_client_secret"
        encrypted = service.encrypt(plaintext)
        assert encrypted != plaintext
        assert isinstance(encrypted, str)
        # Should be base64 url-safe encoded
        try:
            base64.urlsafe_b64decode(encrypted.encode())
        except Exception:
            pytest.fail("Encrypted output is not valid base64 url-safe")

        decrypted = service.decrypt(encrypted)
        assert decrypted == plaintext

    def test_encrypt_empty_string(self):
        """Test encrypting empty string returns empty string."""
        service = EncryptionService(encryption_key="test-key")
        assert service.encrypt("") == ""

    def test_decrypt_empty_string(self):
        """Test decrypting empty string returns empty string."""
        service = EncryptionService(encryption_key="test-key")
        assert service.decrypt("") == ""

    def test_decrypt_invalid_base64(self):
        """Test decrypting invalid base64 raises ValueError."""
        service = EncryptionService(encryption_key="test-key")
        with pytest.raises(ValueError, match="Decryption failed"):
            service.decrypt("not-valid-base64!!")

    def test_decrypt_wrong_key(self):
        """Test decrypting with wrong key fails."""
        service1 = EncryptionService(encryption_key="key1")
        service2 = EncryptionService(encryption_key="key2")
        plaintext = "secret"
        encrypted = service1.encrypt(plaintext)
        with pytest.raises(ValueError, match="Decryption failed"):
            service2.decrypt(encrypted)

    def test_encrypt_dict(self):
        """Test encrypt_dict encrypts string values."""
        service = EncryptionService(encryption_key="test-key")
        data = {
            "client_secret": "secret123",
            "client_id": "id123",
            "number": 42,
            "nested": {"key": "value"},
            "list": ["a", "b"],
        }
        encrypted = service.encrypt_dict(data)
        assert encrypted["client_secret"] != "secret123"
        assert encrypted["client_id"] != "id123"
        assert encrypted["number"] == 42
        assert encrypted["nested"] == {"key": "value"}
        assert encrypted["list"] == ["a", "b"]
        # Ensure encrypted values are strings
        assert isinstance(encrypted["client_secret"], str)
        assert isinstance(encrypted["client_id"], str)

    def test_decrypt_dict(self):
        """Test decrypt_dict decrypts encrypted string values."""
        service = EncryptionService(encryption_key="test-key")
        original = {"secret": "mysecret", "id": "myid", "num": 100}
        encrypted = service.encrypt_dict(original)
        decrypted = service.decrypt_dict(encrypted)
        assert decrypted == original

    def test_decrypt_dict_with_non_encrypted_strings(self):
        """Test decrypt_dict leaves non-encrypted strings as is."""
        service = EncryptionService(encryption_key="test-key")
        data = {"plain": "plaintext", "encrypted": service.encrypt("secret")}
        decrypted = service.decrypt_dict(data)
        # plaintext remains unchanged because decryption fails
        assert decrypted["plain"] == "plaintext"
        assert decrypted["encrypted"] == "secret"

    def test_global_instance(self):
        """Test that global encryption_service instance works."""
        # Ensure it's an instance of EncryptionService
        assert isinstance(encryption_service, EncryptionService)
        # It should use settings.IAM_ENCRYPTION_KEY
        with patch('src.backend.services.encryption.settings') as mock_settings:
            mock_settings.IAM_ENCRYPTION_KEY = "global-key"
            # Re-import to pick up mocked settings? Instead, just test that the instance exists.
            pass

    def test_encrypt_long_string(self):
        """Test encrypting a long string."""
        service = EncryptionService(encryption_key="test-key")
        long_text = "x" * 1000
        encrypted = service.encrypt(long_text)
        decrypted = service.decrypt(encrypted)
        assert decrypted == long_text

    def test_encrypt_special_characters(self):
        """Test encrypting string with special characters."""
        service = EncryptionService(encryption_key="test-key")
        text = '!@#$%^&*()_+{}|:"<>?`~[]\\;\',./'
        encrypted = service.encrypt(text)
        decrypted = service.decrypt(encrypted)
        assert decrypted == text