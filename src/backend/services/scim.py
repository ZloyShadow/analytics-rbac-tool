"""
SCIM 2.0 service for user provisioning integration.
"""
import json
import logging
from typing import Optional, Dict, Any, List, Tuple
from datetime import datetime
import httpx
from scim2_client import SCIMClient, SCIMRequestError, SCIMResponseError

from sqlalchemy.orm import Session

from ..models.iam import IAMConfiguration, IAMUser
from ..schemas.iam import IAMUserCreate, IAMUserUpdate
from .encryption import encryption_service

logger = logging.getLogger(__name__)


class SCIMService:
    """
    SCIM 2.0 service for user provisioning with corporate IAM.
    Supports SCIM 2.0 REST API for user and group management.
    """
    
    def __init__(self, db: Session):
        """
        Initialize SCIM service.
        
        Args:
            db: SQLAlchemy database session.
        """
        self.db = db
    
    def get_scim_config(self, config_id: int) -> Optional[IAMConfiguration]:
        """
        Get SCIM configuration by ID.
        
        Args:
            config_id: IAM configuration ID.
            
        Returns:
            IAMConfiguration instance or None if not found.
        """
        config = self.db.query(IAMConfiguration).filter(
            IAMConfiguration.id == config_id,
            IAMConfiguration.iam_type == "scim",
            IAMConfiguration.is_active == True
        ).first()
        return config
    
    def create_client(self, config: IAMConfiguration) -> Optional[SCIMClient]:
        """
        Create SCIM client for a configuration.
        
        Args:
            config: IAMConfiguration instance.
            
        Returns:
            SCIMClient instance or None if configuration is invalid.
        """
        if not config.endpoint_url:
            logger.error(f"SCIM endpoint URL missing for config {config.id}")
            return None
        
        # Decrypt client secret if present
        client_secret = None
        if config.client_secret_encrypted:
            try:
                client_secret = encryption_service.decrypt(config.client_secret_encrypted)
            except ValueError:
                logger.warning(f"Failed to decrypt client secret for config {config.id}")
        
        # Prepare headers
        headers = {
            'Content-Type': 'application/scim+json',
            'Accept': 'application/scim+json',
        }
        
        # Add authentication
        if config.client_id and client_secret:
            # Basic authentication
            auth = (config.client_id, client_secret)
        elif config.client_id:
            # Bearer token
            headers['Authorization'] = f'Bearer {config.client_id}'
            auth = None
        else:
            auth = None
        
        try:
            client = SCIMClient(
                base_url=config.endpoint_url,
                auth=auth,
                headers=headers,
                verify_ssl=True,
                timeout=30.0,
            )
            return client
        except Exception as e:
            logger.error(f"Failed to create SCIM client for config {config.id}: {str(e)}")
            return None
    
    def test_connection(self, config_id: int) -> Tuple[bool, Optional[str]]:
        """
        Test SCIM connection by querying the /ServiceProviderConfig endpoint.
        
        Args:
            config_id: IAM configuration ID.
            
        Returns:
            Tuple of (success, error_message).
        """
        config = self.get_scim_config(config_id)
        if not config:
            return False, "Configuration not found or inactive"
        
        client = self.create_client(config)
        if not client:
            return False, "Failed to create SCIM client"
        
        try:
            # Try to get ServiceProviderConfig
            response = client.get_service_provider_config()
            if response.status_code == 200:
                return True, None
            else:
                return False, f"HTTP {response.status_code}: {response.text}"
        except Exception as e:
            return False, str(e)
    
    def sync_users(self, config_id: int, force_full_sync: bool = False) -> Tuple[int, int, List[Dict[str, Any]]]:
        """
        Synchronize users from SCIM endpoint to local database.
        
        Args:
            config_id: IAM configuration ID.
            force_full_sync: If True, ignore last_sync timestamp.
            
        Returns:
            Tuple of (total_users, synced_users, errors_list).
        """
        config = self.get_scim_config(config_id)
        if not config:
            return 0, 0, [{"error": "Configuration not found or inactive"}]
        
        client = self.create_client(config)
        if not client:
            return 0, 0, [{"error": "Failed to create SCIM client"}]
        
        errors = []
        synced_count = 0
        
        try:
            # Get users from SCIM
            users_response = client.get_users()
            if users_response.status_code != 200:
                errors.append({"error": f"HTTP {users_response.status_code}: {users_response.text}"})
                return 0, 0, errors
            
            users_data = users_response.json()
            scim_users = users_data.get('Resources', [])
            total_users = len(scim_users)
            
            # Process each user
            for scim_user in scim_users:
                try:
                    success = self._process_scim_user(config, scim_user, force_full_sync)
                    if success:
                        synced_count += 1
                except Exception as e:
                    user_id = scim_user.get('id', 'unknown')
                    errors.append({
                        "user_id": user_id,
                        "error": str(e)
                    })
            
            # Update last_sync timestamp
            config.last_sync = datetime.utcnow()
            self.db.commit()
            
            return total_users, synced_count, errors
            
        except Exception as e:
            logger.error(f"SCIM sync failed for config {config_id}: {str(e)}")
            errors.append({"error": f"Sync failed: {str(e)}"})
            return 0, 0, errors
    
    def _process_scim_user(self, config: IAMConfiguration, scim_user: Dict[str, Any], 
                          force_full_sync: bool) -> bool:
        """
        Process a single SCIM user and update local database.
        
        Args:
            config: IAMConfiguration instance.
            scim_user: SCIM user data dictionary.
            force_full_sync: If True, update even if user hasn't changed.
            
        Returns:
            True if user was processed successfully.
        """
        external_id = scim_user.get('id')
        if not external_id:
            logger.warning("SCIM user missing id field")
            return False
        
        # Extract user attributes
        username = self._extract_username(scim_user)
        email = self._extract_email(scim_user)
        first_name = self._extract_first_name(scim_user)
        last_name = self._extract_last_name(scim_user)
        active = scim_user.get('active', True)
        
        # Check if user already exists
        existing_user = self.db.query(IAMUser).filter(
            IAMUser.iam_config_id == config.id,
            IAMUser.external_id == external_id
        ).first()
        
        if existing_user:
            # Update existing user
            update_needed = False
            
            if existing_user.username != username:
                existing_user.username = username
                update_needed = True
            
            if existing_user.email != email:
                existing_user.email = email
                update_needed = True
            
            if existing_user.first_name != first_name:
                existing_user.first_name = first_name
                update_needed = True
            
            if existing_user.last_name != last_name:
                existing_user.last_name = last_name
                update_needed = True
            
            if existing_user.is_active != active:
                existing_user.is_active = active
                update_needed = True
            
            # Update attributes JSON
            attributes = self._extract_attributes(scim_user)
            if existing_user.attributes != attributes:
                existing_user.attributes = attributes
                update_needed = True
            
            if update_needed or force_full_sync:
                existing_user.last_sync = datetime.utcnow()
                self.db.commit()
                return True
            else:
                return False
        else:
            # Create new user
            new_user = IAMUser(
                iam_config_id=config.id,
                external_id=external_id,
                username=username,
                email=email,
                first_name=first_name,
                last_name=last_name,
                attributes=self._extract_attributes(scim_user),
                is_active=active,
                last_sync=datetime.utcnow(),
            )
            self.db.add(new_user)
            self.db.commit()
            return True
    
    def _extract_username(self, scim_user: Dict[str, Any]) -> str:
        """Extract username from SCIM user data."""
        # Try userName field first (SCIM standard)
        username = scim_user.get('userName')
        if username:
            return username
        
        # Try email
        emails = scim_user.get('emails', [])
        if emails:
            for email in emails:
                if isinstance(email, dict) and email.get('value'):
                    return email['value'].split('@')[0]
        
        # Fallback to id
        return scim_user.get('id', '')
    
    def _extract_email(self, scim_user: Dict[str, Any]) -> Optional[str]:
        """Extract email from SCIM user data."""
        emails = scim_user.get('emails', [])
        if emails:
            for email in emails:
                if isinstance(email, dict) and email.get('value'):
                    if email.get('primary', False):
                        return email['value']
            # Return first email if no primary
            for email in emails:
                if isinstance(email, dict) and email.get('value'):
                    return email['value']
        return None
    
    def _extract_first_name(self, scim_user: Dict[str, Any]) -> Optional[str]:
        """Extract first name from SCIM user data."""
        name = scim_user.get('name', {})
        if isinstance(name, dict):
            return name.get('givenName')
        return None
    
    def _extract_last_name(self, scim_user: Dict[str, Any]) -> Optional[str]:
        """Extract last name from SCIM user data."""
        name = scim_user.get('name', {})
        if isinstance(name, dict):
            return name.get('familyName')
        return None
    
    def _extract_attributes(self, scim_user: Dict[str, Any]) -> Dict[str, Any]:
        """Extract additional attributes from SCIM user data."""
        attributes = {}
        
        # Include standard fields
        standard_fields = ['displayName', 'title', 'department', 'organization', 'locale', 'timezone']
        for field in standard_fields:
            if field in scim_user:
                attributes[field] = scim_user[field]
        
        # Include groups
        groups = scim_user.get('groups', [])
        if groups:
            attributes['groups'] = groups
        
        # Include custom attributes (anything not in standard schema)
        standard_schema = {
            'id', 'externalId', 'meta', 'schemas', 'userName', 'name', 'displayName',
            'nickName', 'profileUrl', 'title', 'userType', 'preferredLanguage',
            'locale', 'timezone', 'active', 'password', 'emails', 'phoneNumbers',
            'ims', 'photos', 'addresses', 'groups', 'entitlements', 'roles',
            'x509Certificates', 'urn:ietf:params:scim:schemas:core:2.0:User',
            'urn:ietf:params:scim:schemas:extension:enterprise:2.0:User'
        }
        
        for key, value in scim_user.items():
            if key not in standard_schema:
                attributes[key] = value
        
        return attributes
    
    def create_user(self, config_id: int, user_data: Dict[str, Any]) -> Tuple[bool, Optional[str], Optional[Dict[str, Any]]]:
        """
        Create a user in the SCIM endpoint.
        
        Args:
            config_id: IAM configuration ID.
            user_data: User data dictionary in SCIM format.
            
        Returns:
            Tuple of (success, error_message, created_user_data).
        """
        config = self.get_scim_config(config_id)
        if not config:
            return False, "Configuration not found or inactive", None
        
        client = self.create_client(config)
        if not client:
            return False, "Failed to create SCIM client", None
        
        try:
            response = client.create_user(user_data)
            if response.status_code in [200, 201]:
                return True, None, response.json()
            else:
                return False, f"HTTP {response.status_code}: {response.text}", None
        except Exception as e:
            return False, str(e), None
    
    def update_user(self, config_id: int, user_id: str, user_data: Dict[str, Any]) -> Tuple[bool, Optional[str]]:
        """
        Update a user in the SCIM endpoint.
        
        Args:
            config_id: IAM configuration ID.
            user_id: SCIM user ID.
            user_data: User data dictionary in SCIM format.
            
        Returns:
            Tuple of (success, error_message).
        """
        config = self.get_scim_config(config_id)
        if not config:
            return False, "Configuration not found or inactive"
        
        client = self.create_client(config)
        if not client:
            return False, "Failed to create SCIM client"
        
        try:
            response = client.update_user(user_id, user_data)
            if response.status_code in [200, 204]:
                return True, None
            else:
                return False, f"HTTP {response.status_code}: {response.text}"
        except Exception as e:
            return False, str(e)
    
    def delete_user(self, config_id: int, user_id: str) -> Tuple[bool, Optional[str]]:
        """
        Delete a user from the SCIM endpoint.
        
        Args:
            config_id: IAM configuration ID.
            user_id: SCIM user ID.
            
        Returns:
            Tuple of (success, error_message).
        """
        config = self.get_scim_config(config_id)
        if not config:
            return False, "Configuration not found or inactive"
        
        client = self.create_client(config)
        if not client:
            return False, "Failed to create SCIM client"
        
        try:
            response = client.delete_user(user_id)
            if response.status_code in [200, 204]:
                return True, None
            else:
                return False, f"HTTP {response.status_code}: {response.text}"
        except Exception as e:
            return False, str(e)
    
    def get_groups(self, config_id: int) -> Tuple[bool, Optional[List[Dict[str, Any]]], Optional[str]]:
        """
        Get groups from SCIM endpoint.
        
        Args:
            config_id: IAM configuration ID.
            
        Returns:
            Tuple of (success, groups_list, error_message).
        """
        config = self.get_scim_config(config_id)
        if not config:
            return False, None, "Configuration not found or inactive"
        
        client = self.create_client(config)
        if not client:
            return False, None, "Failed to create SCIM client"
        
        try:
            response = client.get_groups()
            if response.status_code == 200:
                groups_data = response.json()
                groups = groups_data.get('Resources', [])
                return True, groups, None
            else:
                return False, None, f"HTTP {response.status_code}: {response.text}"
        except Exception as e:
            return False, None, str(e)
    
    def map_groups_to_roles(self, config_id: int, group_mapping: Dict[str, List[str]]) -> Dict[str, List[str]]:
        """
        Map SCIM groups to target system roles.
        
        Args:
            config_id: IAM configuration ID.
            group_mapping: Mapping of SCIM group names to role names.
            
        Returns:
            Dictionary mapping user IDs to role lists.
        """
        config = self.get_scim_config(config_id)
        if not config:
            return {}
        
        # Get users from local database (already synced)
        users = self.db.query(IAMUser).filter(
            IAMUser.iam_config_id == config.id,
            IAMUser.is_active == True
        ).all()
        
        user_roles = {}
        
        for user in users:
            roles = []
            user_groups = user.attributes.get('groups', []) if user.attributes else []
            
            for group in user_groups:
                if isinstance(group, dict):
                    group_name = group.get('display')
                else:
                    group_name = str(group)
                
                if group_name in group_mapping:
                    roles.extend(group_mapping[group_name])
            
            # Remove duplicates
            roles = list(set(roles))
            if roles:
                user_roles[user.external_id] = roles
        
        return user_roles