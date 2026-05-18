"""
Provisioning engine for ClickHouse and Superset user provisioning.
"""
import logging
from typing import List, Dict, Any, Optional, Tuple
from datetime import datetime
from sqlalchemy.orm import Session

from ..models.connection import Connection
from ..models.clickhouse_role import ClickHouseRole
from ..models.superset_role import SupersetRole
from ..models.iam import IAMUser, IAMConfiguration, ProvisioningTask
from ..services.encryption import EncryptionService
from ..app.config import settings

logger = logging.getLogger(__name__)


class ProvisioningEngine:
    """
    Engine for provisioning users to ClickHouse and Superset.
    """
    
    def __init__(self, db: Session):
        """
        Initialize provisioning engine.
        
        Args:
            db: SQLAlchemy database session.
        """
        self.db = db
        self.encryption_service = EncryptionService()
    
    def provision_users(
        self,
        iam_config_id: int,
        user_ids: List[int],
        password_strategy: str = "default",
        default_password: Optional[str] = None,
        custom_password: Optional[str] = None,
        target_systems: List[str] = None,
        role_mapping: Optional[Dict[str, List[str]]] = None
    ) -> Dict[str, Any]:
        """
        Provision users to target systems.
        
        Args:
            iam_config_id: IAM configuration ID.
            user_ids: List of IAM user IDs to provision.
            password_strategy: Password strategy ('default', 'custom', 'generate').
            default_password: Default password if strategy is 'default'.
            custom_password: Custom password if strategy is 'custom'.
            target_systems: List of target systems ('clickhouse', 'superset').
            role_mapping: Mapping of IAM groups to target system roles.
            
        Returns:
            Dictionary with provisioning results.
        """
        if target_systems is None:
            target_systems = ["clickhouse", "superset"]
        
        # Get IAM configuration
        iam_config = self.db.query(IAMConfiguration).filter(
            IAMConfiguration.id == iam_config_id
        ).first()
        
        if not iam_config:
            raise ValueError(f"IAM configuration {iam_config_id} not found")
        
        # Get IAM users
        users = self.db.query(IAMUser).filter(
            IAMUser.id.in_(user_ids),
            IAMUser.iam_config_id == iam_config_id
        ).all()
        
        if len(users) != len(user_ids):
            raise ValueError("Some user IDs are invalid or belong to different IAM configuration")
        
        # Get active connections for target systems
        connections = self._get_target_connections(target_systems)
        
        # Determine password for each user
        passwords = self._determine_passwords(
            users=users,
            password_strategy=password_strategy,
            default_password=default_password,
            custom_password=custom_password
        )
        
        results = {
            "total_users": len(users),
            "provisioned_users": 0,
            "failed_users": 0,
            "system_results": {},
            "errors": []
        }
        
        # Provision to each target system
        for system in target_systems:
            system_connections = [c for c in connections if c.type == system]
            
            if not system_connections:
                logger.warning(f"No active connections found for {system}")
                results["system_results"][system] = {
                    "status": "skipped",
                    "message": f"No active connections for {system}"
                }
                continue
            
            system_result = self._provision_to_system(
                system=system,
                connections=system_connections,
                users=users,
                passwords=passwords,
                role_mapping=role_mapping,
                iam_config=iam_config
            )
            
            results["system_results"][system] = system_result
            
            if system_result["status"] == "success":
                results["provisioned_users"] += system_result["provisioned_count"]
            else:
                results["failed_users"] += system_result["failed_count"]
                results["errors"].extend(system_result.get("errors", []))
        
        return results
    
    def _get_target_connections(self, target_systems: List[str]) -> List[Connection]:
        """
        Get active connections for target systems.
        
        Args:
            target_systems: List of target system types.
            
        Returns:
            List of active connections.
        """
        connections = self.db.query(Connection).filter(
            Connection.type.in_(target_systems),
            Connection.is_active == True
        ).all()
        
        return connections
    
    def _determine_passwords(
        self,
        users: List[IAMUser],
        password_strategy: str,
        default_password: Optional[str],
        custom_password: Optional[str]
    ) -> Dict[int, str]:
        """
        Determine passwords for users based on strategy.
        
        Args:
            users: List of IAM users.
            password_strategy: Password strategy.
            default_password: Default password.
            custom_password: Custom password.
            
        Returns:
            Dictionary mapping user ID to password.
            
        Raises:
            ValueError: If password strategy is invalid.
        """
        passwords = {}
        
        if password_strategy == "default":
            if not default_password:
                default_password = settings.DEFAULT_USER_PASSWORD or "12345"
            
            for user in users:
                passwords[user.id] = default_password
        
        elif password_strategy == "custom":
            if not custom_password:
                raise ValueError("Custom password required for 'custom' strategy")
            
            for user in users:
                passwords[user.id] = custom_password
        
        elif password_strategy == "generate":
            # Generate random passwords (simplified - in production use secure generation)
            import secrets
            import string
            
            for user in users:
                alphabet = string.ascii_letters + string.digits + "!@#$%^&*"
                password = ''.join(secrets.choice(alphabet) for _ in range(16))
                passwords[user.id] = password
        
        else:
            raise ValueError(f"Invalid password strategy: {password_strategy}")
        
        return passwords
    
    def _provision_to_system(
        self,
        system: str,
        connections: List[Connection],
        users: List[IAMUser],
        passwords: Dict[int, str],
        role_mapping: Optional[Dict[str, List[str]]],
        iam_config: IAMConfiguration
    ) -> Dict[str, Any]:
        """
        Provision users to a specific system.
        
        Args:
            system: Target system ('clickhouse' or 'superset').
            connections: List of connections for the system.
            users: List of IAM users to provision.
            passwords: Dictionary mapping user ID to password.
            role_mapping: Role mapping configuration.
            iam_config: IAM configuration.
            
        Returns:
            Dictionary with provisioning results.
        """
        if system == "clickhouse":
            return self._provision_to_clickhouse(
                connections=connections,
                users=users,
                passwords=passwords,
                role_mapping=role_mapping,
                iam_config=iam_config
            )
        elif system == "superset":
            return self._provision_to_superset(
                connections=connections,
                users=users,
                passwords=passwords,
                role_mapping=role_mapping,
                iam_config=iam_config
            )
        else:
            return {
                "status": "error",
                "message": f"Unsupported system: {system}",
                "provisioned_count": 0,
                "failed_count": len(users),
                "errors": [f"Unsupported system: {system}"]
            }
    
    def _provision_to_clickhouse(
        self,
        connections: List[Connection],
        users: List[IAMUser],
        passwords: Dict[int, str],
        role_mapping: Optional[Dict[str, List[str]]],
        iam_config: IAMConfiguration
    ) -> Dict[str, Any]:
        """
        Provision users to ClickHouse.
        
        Args:
            connections: ClickHouse connections.
            users: IAM users to provision.
            passwords: User passwords.
            role_mapping: Role mapping.
            iam_config: IAM configuration.
            
        Returns:
            Dictionary with provisioning results.
        """
        results = {
            "status": "success",
            "provisioned_count": 0,
            "failed_count": 0,
            "errors": [],
            "details": []
        }
        
        try:
            from clickhouse_driver import Client
        except ImportError:
            error_msg = "ClickHouse driver not installed"
            logger.error(error_msg)
            return {
                "status": "error",
                "message": error_msg,
                "provisioned_count": 0,
                "failed_count": len(users),
                "errors": [error_msg],
                "details": []
            }
        
        for connection in connections:
            connection_details = {
                "connection_id": connection.id,
                "connection_name": connection.name,
                "provisioned": 0,
                "failed": 0,
                "errors": []
            }
            
            try:
                # Decrypt connection password
                decrypted_password = self.encryption_service.decrypt(connection.password_encrypted)
                
                # Connect to ClickHouse
                client = Client(
                    host=connection.host,
                    port=connection.port,
                    user=connection.username,
                    password=decrypted_password,
                    database=connection.database,
                    secure=connection.use_ssl
                )
                
                # Get role templates for this connection
                role_templates = self.db.query(ClickHouseRole).filter(
                    ClickHouseRole.connection_id == connection.id
                ).all()
                
                for user in users:
                    try:
                        # Create user in ClickHouse
                        password = passwords.get(user.id)
                        username = self._generate_clickhouse_username(user)
                        
                        # Check if user already exists
                        existing_users = client.execute("SHOW USERS")
                        user_exists = any(existing_user[0] == username for existing_user in existing_users)
                        
                        if user_exists:
                            # Update user password
                            client.execute(f"ALTER USER {username} IDENTIFIED WITH sha256_password BY '{password}'")
                        else:
                            # Create new user
                            client.execute(f"CREATE USER {username} IDENTIFIED WITH sha256_password BY '{password}'")
                        
                        # Assign roles based on mapping
                        roles_to_assign = self._determine_clickhouse_roles(
                            user=user,
                            role_templates=role_templates,
                            role_mapping=role_mapping,
                            iam_config=iam_config
                        )
                        
                        for role_name in roles_to_assign:
                            client.execute(f"GRANT {role_name} TO {username}")
                        
                        connection_details["provisioned"] += 1
                        results["provisioned_count"] += 1
                        
                        connection_details["details"].append({
                            "user_id": user.id,
                            "username": username,
                            "status": "success",
                            "roles_assigned": roles_to_assign
                        })
                        
                    except Exception as e:
                        error_msg = f"Failed to provision user {user.id}: {str(e)}"
                        logger.error(error_msg)
                        connection_details["failed"] += 1
                        results["failed_count"] += 1
                        connection_details["errors"].append(error_msg)
                        results["errors"].append(error_msg)
                        
                        connection_details["details"].append({
                            "user_id": user.id,
                            "username": user.username,
                            "status": "failed",
                            "error": str(e)
                        })
                
                results["details"].append(connection_details)
                
            except Exception as e:
                error_msg = f"Failed to connect to ClickHouse {connection.name}: {str(e)}"
                logger.error(error_msg)
                results["failed_count"] += len(users)
                results["errors"].append(error_msg)
                
                results["details"].append({
                    "connection_id": connection.id,
                    "connection_name": connection.name,
                    "status": "failed",
                    "error": str(e)
                })
        
        return results
    
    def _provision_to_superset(
        self,
        connections: List[Connection],
        users: List[IAMUser],
        passwords: Dict[int, str],
        role_mapping: Optional[Dict[str, List[str]]],
        iam_config: IAMConfiguration
    ) -> Dict[str, Any]:
        """
        Provision users to Superset.
        
        Args:
            connections: Superset connections.
            users: IAM users to provision.
            passwords: User passwords.
            role_mapping: Role mapping.
            iam_config: IAM configuration.
            
        Returns:
            Dictionary with provisioning results.
        """
        results = {
            "status": "success",
            "provisioned_count": 0,
            "failed_count": 0,
            "errors": [],
            "details": []
        }
        
        try:
            import requests
        except ImportError:
            error_msg = "Requests library not available"
            logger.error(error_msg)
            return {
                "status": "error",
                "message": error_msg,
                "provisioned_count": 0,
                "failed_count": len(users),
                "errors": [error_msg],
                "details": []
            }
        
        for connection in connections:
            connection_details = {
                "connection_id": connection.id,
                "connection_name": connection.name,
                "provisioned": 0,
                "failed": 0,
                "errors": []
            }
            
            try:
                # Decrypt connection password
                decrypted_password = self.encryption_service.decrypt(connection.password_encrypted)
                
                # Superset API base URL
                base_url = f"{'https' if connection.use_ssl else 'http'}://{connection.host}:{connection.port}"
                
                # Authenticate to Superset API
                auth_payload = {
                    "username": connection.username,
                    "password": decrypted_password,
                    "provider": "db",
                    "refresh": True
                }
                
                auth_response = requests.post(
                    f"{base_url}/api/v1/security/login",
                    json=auth_payload,
                    verify=False  # In production, use proper SSL verification
                )
                
                if auth_response.status_code != 200:
                    raise ValueError(f"Superset authentication failed: {auth_response.text}")
                
                auth_data = auth_response.json()
                access_token = auth_data.get("access_token")
                
                if not access_token:
                    raise ValueError("No access token in Superset response")
                
                headers = {
                    "Authorization": f"Bearer {access_token}",
                    "Content-Type": "application/json"
                }
                
                # Get existing users
                users_response = requests.get(
                    f"{base_url}/api/v1/security/users",
                    headers=headers,
                    verify=False
                )
                
                existing_users = {}
                if users_response.status_code == 200:
                    for user_data in users_response.json().get("result", []):
                        existing_users[user_data["username"]] = user_data["id"]
                
                # Get role templates for this connection
                role_templates = self.db.query(SupersetRole).filter(
                    SupersetRole.connection_id == connection.id
                ).all()
                
                for user in users:
                    try:
                        password = passwords.get(user.id)
                        username = user.username
                        email = user.email or f"{username}@example.com"
                        first_name = user.first_name or username
                        last_name = user.last_name or ""
                        
                        # Check if user already exists
                        if username in existing_users:
                            # Update user (simplified - Superset API may not support direct update)
                            # For now, we'll skip existing users
                            connection_details["details"].append({
                                "user_id": user.id,
                                "username": username,
                                "status": "skipped",
                                "message": "User already exists"
                            })
                            continue
                        
                        # Create new user
                        user_payload = {
                            "username": username,
                            "password": password,
                            "email": email,
                            "first_name": first_name,
                            "last_name": last_name,
                            "active": True,
                            "roles": []
                        }
                        
                        # Determine roles based on mapping
                        roles_to_assign = self._determine_superset_roles(
                            user=user,
                            role_templates=role_templates,
                            role_mapping=role_mapping,
                            iam_config=iam_config
                        )
                        
                        # Get role IDs from Superset
                        roles_response = requests.get(
                            f"{base_url}/api/v1/security/roles",
                            headers=headers,
                            verify=False
                        )
                        
                        if roles_response.status_code == 200:
                            all_roles = roles_response.json().get("result", [])
                            role_id_map = {role["name"]: role["id"] for role in all_roles}
                            
                            for role_name in roles_to_assign:
                                if role_name in role_id_map:
                                    user_payload["roles"].append(role_id_map[role_name])
                        
                        create_response = requests.post(
                            f"{base_url}/api/v1/security/users",
                            headers=headers,
                            json=user_payload,
                            verify=False
                        )
                        
                        if create_response.status_code in [200, 201]:
                            connection_details["provisioned"] += 1
                            results["provisioned_count"] += 1
                            
                            connection_details["details"].append({
                                "user_id": user.id,
                                "username": username,
                                "status": "success",
                                "roles_assigned": roles_to_assign
                            })
                        else:
                            error_msg = f"Failed to create user {username}: {create_response.text}"
                            logger.error(error_msg)
                            connection_details["failed"] += 1
                            results["failed_count"] += 1
                            connection_details["errors"].append(error_msg)
                            results["errors"].append(error_msg)
                            
                            connection_details["details"].append({
                                "user_id": user.id,
                                "username": username,
                                "status": "failed",
                                "error": create_response.text
                            })
                        
                    except Exception as e:
                        error_msg = f"Failed to provision user {user.id}: {str(e)}"
                        logger.error(error_msg)
                        connection_details["failed"] += 1
                        results["failed_count"] += 1
                        connection_details["errors"].append(error_msg)
                        results["errors"].append(error_msg)
                        
                        connection_details["details"].append({
                            "user_id": user.id,
                            "username": user.username,
                            "status": "failed",
                            "error": str(e)
                        })
                
                results["details"].append(connection_details)
                
            except Exception as e:
                error_msg = f"Failed to connect to Superset {connection.name}: {str(e)}"
                logger.error(error_msg)
                results["failed_count"] += len(users)
                results["errors"].append(error_msg)
                
                results["details"].append({
                    "connection_id": connection.id,
                    "connection_name": connection.name,
                    "status": "failed",
                    "error": str(e)
                })
        
        return results
    
    def _generate_clickhouse_username(self, user: IAMUser) -> str:
        """
        Generate ClickHouse username from IAM user.
        
        Args:
            user: IAM user.
            
        Returns:
            ClickHouse username.
        """
        # Simple implementation - use IAM username
        # In production, you might want to sanitize or transform the username
        return user.username.replace("@", "_").replace(".", "_")
    
    def _determine_clickhouse_roles(
        self,
        user: IAMUser,
        role_templates: List[ClickHouseRole],
        role_mapping: Optional[Dict[str, List[str]]],
        iam_config: IAMConfiguration
    ) -> List[str]:
        """
        Determine ClickHouse roles for a user.
        
        Args:
            user: IAM user.
            role_templates: Available ClickHouse role templates.
            role_mapping: Role mapping configuration.
            iam_config: IAM configuration.
            
        Returns:
            List of role names to assign.
        """
        roles = []
        
        # Default role if no mapping
        default_role = "default"
        
        # Check if user has group attributes
        user_groups = user.attributes.get("groups", []) if user.attributes else []
        
        if role_mapping and user_groups:
            # Map IAM groups to ClickHouse roles
            for group in user_groups:
                if group in role_mapping:
                    roles.extend(role_mapping[group])
        else:
            # Assign default role
            roles.append(default_role)
        
        # Ensure roles exist in templates
        available_roles = [template.role_name for template in role_templates]
        valid_roles = [role for role in roles if role in available_roles]
        
        if not valid_roles and available_roles:
            # Assign first available role as fallback
            valid_roles = [available_roles[0]]
        
        return valid_roles
    
    def _determine_superset_roles(
        self,
        user: IAMUser,
        role_templates: List[SupersetRole],
        role_mapping: Optional[Dict[str, List[str]]],
        iam_config: IAMConfiguration
    ) -> List[str]:
        """
        Determine Superset roles for a user.
        
        Args:
            user: IAM user.
            role_templates: Available Superset role templates.
            role_mapping: Role mapping configuration.
            iam_config: IAM configuration.
            
        Returns:
            List of role names to assign.
        """
        roles = []
        
        # Default Superset roles
        default_roles = ["Gamma"]  # Read-only access
        
        # Check if user has group attributes
        user_groups = user.attributes.get("groups", []) if user.attributes else []
        
        if role_mapping and user_groups:
            # Map IAM groups to Superset roles
            for group in user_groups:
                if group in role_mapping:
                    roles.extend(role_mapping[group])
        else:
            # Assign default roles
            roles.extend(default_roles)
        
        # Ensure roles exist in templates
        available_roles = [template.role_name for template in role_templates]
        valid_roles = [role for role in roles if role in available_roles]
        
        if not valid_roles and available_roles:
            # Assign first available role as fallback
            valid_roles = [available_roles[0]]
        
        return valid_roles
    
    def update_provisioning_task(
        self,
        task_id: int,
        status: str,
        result: Optional[Dict[str, Any]] = None,
        processed_items: Optional[int] = None,
        error_message: Optional[str] = None
    ) -> ProvisioningTask:
        """
        Update provisioning task status.
        
        Args:
            task_id: Provisioning task ID.
            status: New status ('pending', 'running', 'completed', 'failed').
            result: Task result data.
            processed_items: Number of processed items.
            error_message: Error message if failed.
            
        Returns:
            Updated provisioning task.
        """
        task = self.db.query(ProvisioningTask).filter(ProvisioningTask.id == task_id).first()
        
        if not task:
            raise ValueError(f"Provisioning task {task_id} not found")
        
        task.status = status
        
        if result is not None:
            task.result = result
        
        if processed_items is not None:
            task.processed_items = processed_items
        
        if error_message:
            task.error_message = error_message
        
        if status == "running" and not task.started_at:
            task.started_at = datetime.utcnow()
        
        if status in ["completed", "failed"] and not task.completed_at:
            task.completed_at = datetime.utcnow()
        
        self.db.commit()
        self.db.refresh(task)
        
        return task