"""
SAML 2.0 service for Single Sign-On integration.
"""
import base64
import logging
from typing import Optional, Dict, Any, Tuple
from onelogin.saml2.auth import OneLogin_Saml2_Auth
from onelogin.saml2.settings import OneLogin_Saml2_Settings
from onelogin.saml2.utils import OneLogin_Saml2_Utils

from sqlalchemy.orm import Session

from ..models.iam import IAMConfiguration
from ..schemas.iam import IAMConfigurationResponse
from .encryption import encryption_service

logger = logging.getLogger(__name__)


class SAMLService:
    """
    SAML 2.0 service for handling Single Sign-On with corporate IAM.
    Supports multiple IdP configurations.
    """
    
    def __init__(self, db: Session):
        """
        Initialize SAML service.
        
        Args:
            db: SQLAlchemy database session.
        """
        self.db = db
    
    def get_saml_config(self, config_id: int) -> Optional[IAMConfiguration]:
        """
        Get SAML configuration by ID.
        
        Args:
            config_id: IAM configuration ID.
            
        Returns:
            IAMConfiguration instance or None if not found.
        """
        config = self.db.query(IAMConfiguration).filter(
            IAMConfiguration.id == config_id,
            IAMConfiguration.iam_type == "saml",
            IAMConfiguration.is_active == True
        ).first()
        return config
    
    def prepare_request(self, request_dict: Dict[str, Any]) -> Dict[str, Any]:
        """
        Prepare request dictionary for python3-saml.
        
        Args:
            request_dict: Flask/Django-like request dictionary.
            
        Returns:
            Prepared request dictionary.
        """
        return {
            'https': 'on' if request_dict.get('scheme') == 'https' else 'off',
            'http_host': request_dict.get('http_host', 'localhost'),
            'server_port': request_dict.get('server_port', '8000'),
            'script_name': request_dict.get('script_name', ''),
            'get_data': request_dict.get('get_data', {}),
            'post_data': request_dict.get('post_data', {}),
        }
    
    def create_saml_settings(self, config: IAMConfiguration, request_data: Optional[Dict[str, Any]] = None) -> Dict[str, Any]:
        """
        Create SAML settings dictionary for a configuration.
        
        Args:
            config: IAMConfiguration instance.
            request_data: Optional request data for generating URLs.
            
        Returns:
            SAML settings dictionary.
        """
        from ..app.config import settings
        
        # Base URL for SP
        if request_data:
            base_url = f"{'https' if request_data.get('https') == 'on' else 'http'}://{request_data.get('http_host')}"
            if request_data.get('server_port') not in ['80', '443']:
                base_url += f":{request_data.get('server_port')}"
        else:
            base_url = "https://rbac-tool.example.com"
        
        # Decrypt client secret if present
        client_secret = None
        if config.client_secret_encrypted:
            try:
                client_secret = encryption_service.decrypt(config.client_secret_encrypted)
            except ValueError:
                logger.warning(f"Failed to decrypt client secret for config {config.id}")
        
        # SAML settings structure
        saml_settings = {
            'strict': True,
            'debug': False,
            'sp': {
                'entityId': config.entity_id or settings.SAML_SP_ENTITY_ID,
                'assertionConsumerService': {
                    'url': f"{base_url}/api/v1/iam/saml/acs",
                    'binding': 'urn:oasis:names:tc:SAML:2.0:bindings:HTTP-POST'
                },
                'singleLogoutService': {
                    'url': f"{base_url}/api/v1/iam/saml/sls",
                    'binding': 'urn:oasis:names:tc:SAML:2.0:bindings:HTTP-Redirect'
                },
                'NameIDFormat': 'urn:oasis:names:tc:SAML:1.1:nameid-format:emailAddress',
                'x509cert': '',  # SP certificate (if using)
                'privateKey': '',  # SP private key (if using)
            },
            'idp': {
                'entityId': config.entity_id or config.endpoint_url,
                'singleSignOnService': {
                    'url': config.endpoint_url or '',
                    'binding': 'urn:oasis:names:tc:SAML:2.0:bindings:HTTP-Redirect'
                },
                'singleLogoutService': {
                    'url': '',
                    'binding': 'urn:oasis:names:tc:SAML:2.0:bindings:HTTP-Redirect'
                },
                'x509cert': config.metadata_url or '',  # IdP certificate or metadata URL
            },
            'security': {
                'nameIdEncrypted': False,
                'authnRequestsSigned': False,
                'logoutRequestSigned': False,
                'logoutResponseSigned': False,
                'signMetadata': False,
                'wantMessagesSigned': False,
                'wantAssertionsSigned': False,
                'wantAssertionsEncrypted': False,
                'wantNameIdEncrypted': False,
                'requestedAuthnContext': False,
                'signatureAlgorithm': 'http://www.w3.org/2001/04/xmldsig-more#rsa-sha256',
                'digestAlgorithm': 'http://www.w3.org/2001/04/xmlenc#sha256',
            },
            'contactPerson': {
                'technical': {
                    'givenName': 'Technical Support',
                    'emailAddress': 'support@example.com'
                },
                'support': {
                    'givenName': 'Support',
                    'emailAddress': 'support@example.com'
                }
            },
            'organization': {
                'en-US': {
                    'name': 'Analytics RBAC Tool',
                    'displayname': 'Analytics RBAC Tool',
                    'url': 'https://rbac-tool.example.com'
                }
            }
        }
        
        # If metadata URL is provided, we need to fetch metadata
        if config.metadata_url and config.metadata_url.startswith('http'):
            saml_settings['idp']['metadata'] = config.metadata_url
        
        return saml_settings
    
    def get_auth_instance(self, config_id: int, request_data: Dict[str, Any]) -> Optional[OneLogin_Saml2_Auth]:
        """
        Get SAML auth instance for a configuration.
        
        Args:
            config_id: IAM configuration ID.
            request_data: Request data dictionary.
            
        Returns:
            OneLogin_Saml2_Auth instance or None if configuration not found.
        """
        config = self.get_saml_config(config_id)
        if not config:
            return None
        
        saml_settings = self.create_saml_settings(config, request_data)
        prepared_request = self.prepare_request(request_data)
        
        try:
            auth = OneLogin_Saml2_Auth(prepared_request, saml_settings)
            return auth
        except Exception as e:
            logger.error(f"Failed to create SAML auth instance for config {config_id}: {str(e)}")
            return None
    
    def get_login_url(self, config_id: int, request_data: Dict[str, Any], 
                     return_to: Optional[str] = None) -> Optional[str]:
        """
        Get SAML login URL for redirecting to IdP.
        
        Args:
            config_id: IAM configuration ID.
            request_data: Request data dictionary.
            return_to: Optional URL to return to after authentication.
            
        Returns:
            Login URL or None if error.
        """
        auth = self.get_auth_instance(config_id, request_data)
        if not auth:
            return None
        
        try:
            login_url = auth.login(return_to=return_to)
            return login_url
        except Exception as e:
            logger.error(f"Failed to generate login URL for config {config_id}: {str(e)}")
            return None
    
    def process_response(self, config_id: int, request_data: Dict[str, Any]) -> Tuple[bool, Optional[Dict[str, Any]]]:
        """
        Process SAML response from IdP.
        
        Args:
            config_id: IAM configuration ID.
            request_data: Request data dictionary.
            
        Returns:
            Tuple of (success, user_attributes_dict) or (False, None) on error.
        """
        auth = self.get_auth_instance(config_id, request_data)
        if not auth:
            return False, None
        
        try:
            auth.process_response()
            errors = auth.get_errors()
            if errors:
                logger.error(f"SAML response errors for config {config_id}: {errors}")
                return False, None
            
            if not auth.is_authenticated():
                logger.warning(f"SAML authentication failed for config {config_id}")
                return False, None
            
            # Extract user attributes
            attributes = auth.get_attributes()
            nameid = auth.get_nameid()
            session_index = auth.get_session_index()
            
            user_data = {
                'nameid': nameid,
                'session_index': session_index,
                'attributes': attributes,
                'attribute_mapping': self._map_attributes(attributes, config_id)
            }
            
            return True, user_data
        except Exception as e:
            logger.error(f"Failed to process SAML response for config {config_id}: {str(e)}")
            return False, None
    
    def get_logout_url(self, config_id: int, request_data: Dict[str, Any],
                      name_id: Optional[str] = None, session_index: Optional[str] = None) -> Optional[str]:
        """
        Get SAML logout URL.
        
        Args:
            config_id: IAM configuration ID.
            request_data: Request data dictionary.
            name_id: NameID of the user to logout.
            session_index: Session index.
            
        Returns:
            Logout URL or None if error.
        """
        auth = self.get_auth_instance(config_id, request_data)
        if not auth:
            return None
        
        try:
            logout_url = auth.logout(name_id=name_id, session_index=session_index)
            return logout_url
        except Exception as e:
            logger.error(f"Failed to generate logout URL for config {config_id}: {str(e)}")
            return None
    
    def _map_attributes(self, attributes: Dict[str, Any], config_id: int) -> Dict[str, Any]:
        """
        Map SAML attributes to local user schema using configuration mapping rules.
        
        Args:
            attributes: SAML attributes dictionary.
            config_id: IAM configuration ID.
            
        Returns:
            Mapped attributes dictionary.
        """
        config = self.get_saml_config(config_id)
        if not config or not config.mapping_rules:
            # Default mapping
            return {
                'username': attributes.get('username', attributes.get('email', '')),
                'email': attributes.get('email', ''),
                'first_name': attributes.get('givenName', attributes.get('firstName', '')),
                'last_name': attributes.get('surname', attributes.get('lastName', '')),
                'groups': attributes.get('groups', []),
            }
        
        # Apply custom mapping rules
        mapped = {}
        for local_field, saml_field in config.mapping_rules.items():
            if isinstance(saml_field, str):
                mapped[local_field] = attributes.get(saml_field)
            elif isinstance(saml_field, list):
                # Try each field until we find a value
                for field in saml_field:
                    if field in attributes:
                        mapped[local_field] = attributes[field]
                        break
        
        return mapped
    
    def validate_metadata(self, metadata_xml: str) -> Tuple[bool, Optional[str]]:
        """
        Validate SAML metadata XML.
        
        Args:
            metadata_xml: SAML metadata XML string.
            
        Returns:
            Tuple of (is_valid, error_message).
        """
        try:
            # Try to parse metadata
            settings = OneLogin_Saml2_Settings({'idp': {'metadata': metadata_xml}}, validate=True)
            return True, None
        except Exception as e:
            return False, str(e)
    
    def get_metadata(self, config_id: int) -> Optional[str]:
        """
        Generate SP metadata XML for a configuration.
        
        Args:
            config_id: IAM configuration ID.
            
        Returns:
            SP metadata XML string or None if error.
        """
        config = self.get_saml_config(config_id)
        if not config:
            return None
        
        # Create dummy request for settings
        request_data = {
            'https': 'on',
            'http_host': 'rbac-tool.example.com',
            'server_port': '443',
            'script_name': '',
        }
        
        saml_settings = self.create_saml_settings(config, request_data)
        
        try:
            settings = OneLogin_Saml2_Settings(saml_settings, validate=True)
            metadata = settings.get_sp_metadata()
            errors = settings.validate_metadata(metadata)
            if errors:
                logger.error(f"SP metadata validation errors for config {config_id}: {errors}")
                return None
            return metadata
        except Exception as e:
            logger.error(f"Failed to generate SP metadata for config {config_id}: {str(e)}")
            return None