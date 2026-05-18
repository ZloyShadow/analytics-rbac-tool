"""
IAM models for SAML/SCIM integration.
"""
from sqlalchemy import Column, String, Integer, Boolean, ForeignKey, Text, JSON, DateTime
from sqlalchemy.orm import relationship
from .base import BaseModel


class IAMConfiguration(BaseModel):
    """
    IAM Configuration model for SAML/SCIM integration.
    """
    __tablename__ = "iam_configurations"
    
    name = Column(String(100), nullable=False)
    iam_type = Column(String(20), nullable=False)  # 'saml' or 'scim'
    endpoint_url = Column(String(500), nullable=True)  # SCIM endpoint or SAML metadata URL
    entity_id = Column(String(500), nullable=True)  # SAML Entity ID
    metadata_url = Column(String(500), nullable=True)  # SAML metadata URL
    client_id = Column(String(255), nullable=True)  # SCIM client ID
    client_secret_encrypted = Column(Text, nullable=True)  # Encrypted client secret
    tenant_id = Column(String(255), nullable=True)  # Tenant/organization ID
    mapping_rules = Column(JSON, nullable=True)  # User attribute mapping rules
    is_active = Column(Boolean, default=True, nullable=False)
    sync_interval_minutes = Column(Integer, default=60, nullable=False)  # Sync interval in minutes
    last_sync = Column(DateTime, nullable=True)  # Last synchronization timestamp
    created_by = Column(Integer, ForeignKey("users.id"), nullable=False)
    
    # Relationships
    creator = relationship("User")
    iam_users = relationship("IAMUser", back_populates="iam_config", cascade="all, delete-orphan")
    provisioning_tasks = relationship("ProvisioningTask", back_populates="iam_config", cascade="all, delete-orphan")
    
    def __repr__(self):
        return f"<IAMConfiguration(id={self.id}, name='{self.name}', iam_type='{self.iam_type}')>"


class IAMUser(BaseModel):
    """
    IAM User model for synchronized users from corporate IAM.
    """
    __tablename__ = "iam_users"
    
    iam_config_id = Column(Integer, ForeignKey("iam_configurations.id"), nullable=False)
    external_id = Column(String(255), nullable=False)  # External user ID from IAM
    username = Column(String(100), nullable=False)
    email = Column(String(255), nullable=True)
    first_name = Column(String(100), nullable=True)
    last_name = Column(String(100), nullable=True)
    attributes = Column(JSON, nullable=True)  # Additional attributes from IAM
    is_active = Column(Boolean, default=True, nullable=False)
    last_sync = Column(DateTime, nullable=True)  # Last synchronization timestamp
    
    # Relationships
    iam_config = relationship("IAMConfiguration", back_populates="iam_users")
    
    def __repr__(self):
        return f"<IAMUser(id={self.id}, username='{self.username}', external_id='{self.external_id}')>"
    
    __table_args__ = (
        # Unique constraint per configuration and external ID
        {'sqlite_autoincrement': True},
    )


class ProvisioningTask(BaseModel):
    """
    Provisioning Task model for tracking IAM synchronization and provisioning tasks.
    """
    __tablename__ = "provisioning_tasks"
    
    iam_config_id = Column(Integer, ForeignKey("iam_configurations.id"), nullable=False)
    task_type = Column(String(50), nullable=False)  # 'sync_users' or 'provision_users'
    status = Column(String(20), nullable=False)  # 'pending', 'running', 'completed', 'failed'
    parameters = Column(JSON, nullable=True)  # Task parameters (e.g., user list, password settings)
    result = Column(JSON, nullable=True)  # Task result (e.g., success count, errors)
    total_items = Column(Integer, default=0, nullable=False)  # Total items to process
    processed_items = Column(Integer, default=0, nullable=False)  # Processed items count
    created_by = Column(Integer, ForeignKey("users.id"), nullable=False)
    started_at = Column(DateTime, nullable=True)  # Task start time
    completed_at = Column(DateTime, nullable=True)  # Task completion time
    error_message = Column(Text, nullable=True)  # Error details if failed
    
    # Relationships
    iam_config = relationship("IAMConfiguration", back_populates="provisioning_tasks")
    creator = relationship("User")
    
    def __repr__(self):
        return f"<ProvisioningTask(id={self.id}, task_type='{self.task_type}', status='{self.status}')>"