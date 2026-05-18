"""
IAM (Identity and Access Management) schemas for SAML/SCIM integration.
"""
from datetime import datetime
from typing import Optional, Dict, Any, List, Literal
from pydantic import BaseModel, Field, validator, EmailStr
from .common import PaginationParams


# --- IAM Configuration Schemas ---

class IAMConfigurationBase(BaseModel):
    """Base IAM configuration schema."""
    name: str = Field(..., min_length=1, max_length=100, description="Configuration name")
    iam_type: Literal["saml", "scim"] = Field(..., description="IAM type: saml or scim")
    endpoint_url: Optional[str] = Field(None, max_length=500, description="SCIM endpoint or SAML metadata URL")
    entity_id: Optional[str] = Field(None, max_length=500, description="SAML Entity ID")
    metadata_url: Optional[str] = Field(None, max_length=500, description="SAML metadata URL")
    client_id: Optional[str] = Field(None, max_length=255, description="SCIM client ID")
    client_secret: Optional[str] = Field(None, description="Client secret (plaintext, will be encrypted)")
    tenant_id: Optional[str] = Field(None, max_length=255, description="Tenant/organization ID")
    mapping_rules: Optional[Dict[str, Any]] = Field(None, description="User attribute mapping rules")
    is_active: bool = Field(True, description="Whether configuration is active")
    sync_interval_minutes: int = Field(60, ge=1, le=1440, description="Sync interval in minutes")


class IAMConfigurationCreate(IAMConfigurationBase):
    """IAM configuration creation schema."""
    pass


class IAMConfigurationUpdate(BaseModel):
    """IAM configuration update schema."""
    name: Optional[str] = Field(None, min_length=1, max_length=100)
    endpoint_url: Optional[str] = Field(None, max_length=500)
    entity_id: Optional[str] = Field(None, max_length=500)
    metadata_url: Optional[str] = Field(None, max_length=500)
    client_id: Optional[str] = Field(None, max_length=255)
    client_secret: Optional[str] = Field(None)
    tenant_id: Optional[str] = Field(None, max_length=255)
    mapping_rules: Optional[Dict[str, Any]] = None
    is_active: Optional[bool] = None
    sync_interval_minutes: Optional[int] = Field(None, ge=1, le=1440)


class IAMConfigurationResponse(IAMConfigurationBase):
    """IAM configuration response schema."""
    id: int
    last_sync: Optional[datetime] = None
    created_by: int
    created_at: datetime
    updated_at: datetime

    class Config:
        from_attributes = True


# --- IAM User Schemas ---

class IAMUserBase(BaseModel):
    """Base IAM user schema."""
    external_id: str = Field(..., max_length=255, description="External user ID from IAM")
    username: str = Field(..., max_length=100, description="Username")
    email: Optional[EmailStr] = Field(None, max_length=255, description="Email address")
    first_name: Optional[str] = Field(None, max_length=100, description="First name")
    last_name: Optional[str] = Field(None, max_length=100, description="Last name")
    attributes: Optional[Dict[str, Any]] = Field(None, description="Additional attributes from IAM")
    is_active: bool = Field(True, description="Whether user is active")


class IAMUserCreate(IAMUserBase):
    """IAM user creation schema."""
    iam_config_id: int = Field(..., description="IAM configuration ID")


class IAMUserUpdate(BaseModel):
    """IAM user update schema."""
    username: Optional[str] = Field(None, max_length=100)
    email: Optional[EmailStr] = Field(None, max_length=255)
    first_name: Optional[str] = Field(None, max_length=100)
    last_name: Optional[str] = Field(None, max_length=100)
    attributes: Optional[Dict[str, Any]] = None
    is_active: Optional[bool] = None


class IAMUserResponse(IAMUserBase):
    """IAM user response schema."""
    id: int
    iam_config_id: int
    last_sync: Optional[datetime] = None
    created_at: datetime
    updated_at: datetime

    class Config:
        from_attributes = True


# --- Provisioning Task Schemas ---

class ProvisioningTaskBase(BaseModel):
    """Base provisioning task schema."""
    task_type: Literal["sync_users", "provision_users"] = Field(..., description="Task type")
    parameters: Optional[Dict[str, Any]] = Field(None, description="Task parameters")
    total_items: int = Field(0, ge=0, description="Total items to process")
    processed_items: int = Field(0, ge=0, description="Processed items count")


class ProvisioningTaskCreate(ProvisioningTaskBase):
    """Provisioning task creation schema."""
    iam_config_id: int = Field(..., description="IAM configuration ID")


class ProvisioningTaskUpdate(BaseModel):
    """Provisioning task update schema."""
    status: Optional[Literal["pending", "running", "completed", "failed"]] = None
    result: Optional[Dict[str, Any]] = None
    processed_items: Optional[int] = Field(None, ge=0)
    started_at: Optional[datetime] = None
    completed_at: Optional[datetime] = None
    error_message: Optional[str] = Field(None, max_length=2000)


class ProvisioningTaskResponse(ProvisioningTaskBase):
    """Provisioning task response schema."""
    id: int
    iam_config_id: int
    status: str
    result: Optional[Dict[str, Any]] = None
    created_by: int
    started_at: Optional[datetime] = None
    completed_at: Optional[datetime] = None
    error_message: Optional[str] = None
    created_at: datetime
    updated_at: datetime

    class Config:
        from_attributes = True


# --- Sync and Provisioning Request Schemas ---

class SyncUsersRequest(BaseModel):
    """Request to sync users from IAM."""
    force_full_sync: bool = Field(False, description="Perform full sync (ignore last sync timestamp)")


class ProvisionUsersRequest(BaseModel):
    """Request to provision users to target systems."""
    user_ids: List[int] = Field(..., description="List of IAM user IDs to provision")
    password_strategy: Literal["default", "custom", "generate"] = Field("default", description="Password strategy")
    default_password: Optional[str] = Field(None, min_length=1, max_length=100, description="Default password if strategy is 'default'")
    custom_password: Optional[str] = Field(None, min_length=8, max_length=100, description="Custom password if strategy is 'custom'")
    target_systems: List[Literal["clickhouse", "superset"]] = Field(["clickhouse", "superset"], description="Target systems to provision to")
    role_mapping: Optional[Dict[str, List[str]]] = Field(None, description="Mapping of IAM groups to target system roles")


# --- Paginated Responses ---

class IAMConfigurationListResponse(BaseModel):
    """Paginated list of IAM configurations."""
    items: List[IAMConfigurationResponse]
    total: int
    page: int
    per_page: int
    total_pages: int


class IAMUserListResponse(BaseModel):
    """Paginated list of IAM users."""
    items: List[IAMUserResponse]
    total: int
    page: int
    per_page: int
    total_pages: int


class ProvisioningTaskListResponse(BaseModel):
    """Paginated list of provisioning tasks."""
    items: List[ProvisioningTaskResponse]
    total: int
    page: int
    per_page: int
    total_pages: int