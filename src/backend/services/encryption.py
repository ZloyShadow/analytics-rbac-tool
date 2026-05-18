"""
Encryption service for IAM credentials and sensitive data.
"""
import base64
import os
from typing import Optional
from cryptography.fernet import Fernet
from cryptography.hazmat.primitives import hashes
from cryptography.hazmat.primitives.kdf.pbkdf2 import PBKDF2HMAC

from ..app.config import settings


class EncryptionService:
    """
    Service for encrypting and decrypting sensitive data (IAM credentials).
    Uses Fernet symmetric encryption with a key derived from settings.
    """
    
    def __init__(self, encryption_key: Optional[str] = None):
        """
        Initialize encryption service.
        
        Args:
            encryption_key: Optional custom encryption key. If not provided,
                uses settings.IAM_ENCRYPTION_KEY.
        """
        self.encryption_key = encryption_key or settings.IAM_ENCRYPTION_KEY
        self.fernet = self._create_fernet()
    
    def _create_fernet(self) -> Fernet:
        """
        Create Fernet instance from encryption key.
        """
        # Derive a 32-byte key from the encryption key using PBKDF2
        salt = b'analytics_rbac_tool_salt'  # Fixed salt for deterministic key derivation
        kdf = PBKDF2HMAC(
            algorithm=hashes.SHA256(),
            length=32,
            salt=salt,
            iterations=100000,
        )
        key = base64.urlsafe_b64encode(kdf.derive(self.encryption_key.encode()))
        return Fernet(key)
    
    def encrypt(self, plaintext: str) -> str:
        """
        Encrypt plaintext string.
        
        Args:
            plaintext: String to encrypt.
            
        Returns:
            Base64-encoded encrypted string.
        """
        if not plaintext:
            return ""
        encrypted = self.fernet.encrypt(plaintext.encode())
        return base64.urlsafe_b64encode(encrypted).decode()
    
    def decrypt(self, encrypted_text: str) -> str:
        """
        Decrypt encrypted string.
        
        Args:
            encrypted_text: Base64-encoded encrypted string.
            
        Returns:
            Decrypted plaintext string.
            
        Raises:
            ValueError: If decryption fails.
        """
        if not encrypted_text:
            return ""
        try:
            encrypted = base64.urlsafe_b64decode(encrypted_text.encode())
            decrypted = self.fernet.decrypt(encrypted)
            return decrypted.decode()
        except Exception as e:
            raise ValueError(f"Decryption failed: {str(e)}")
    
    def encrypt_dict(self, data: dict) -> dict:
        """
        Encrypt all string values in a dictionary.
        
        Args:
            data: Dictionary with string values to encrypt.
            
        Returns:
            Dictionary with encrypted values.
        """
        encrypted = {}
        for key, value in data.items():
            if isinstance(value, str):
                encrypted[key] = self.encrypt(value)
            else:
                encrypted[key] = value
        return encrypted
    
    def decrypt_dict(self, data: dict) -> dict:
        """
        Decrypt all string values in a dictionary.
        
        Args:
            data: Dictionary with encrypted string values.
            
        Returns:
            Dictionary with decrypted values.
        """
        decrypted = {}
        for key, value in data.items():
            if isinstance(value, str):
                try:
                    decrypted[key] = self.decrypt(value)
                except ValueError:
                    # If decryption fails, keep original value
                    decrypted[key] = value
            else:
                decrypted[key] = value
        return decrypted


# Global instance for convenience
encryption_service = EncryptionService()