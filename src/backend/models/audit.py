"""
Audit log model.
"""
from sqlalchemy import Column, String, Integer, ForeignKey, Text
from sqlalchemy.dialects.sqlite import JSON
from sqlalchemy.orm import relationship
from .base import BaseModel


class AuditLog(BaseModel):
    """
    Audit log model for tracking all RBAC changes.
    """
    __tablename__ = "audit_logs"
    
    user_id = Column(Integer, ForeignKey("users.id"), nullable=False)
    action_type = Column(String(50), nullable=False)  # 'create', 'update', 'delete', 'grant', 'revoke'
    resource_type = Column(String(50), nullable=False)  # 'user', 'role', 'connection', 'template', 'config'
    resource_id = Column(Integer, nullable=True)
    old_value = Column(JSON, nullable=True)
    new_value = Column(JSON, nullable=True)
    ip_address = Column(String(45), nullable=True)  # IPv4 or IPv6
    user_agent = Column(Text, nullable=True)
    
    # Relationships
    user = relationship("User", back_populates="audit_logs")
    
    def __repr__(self):
        return f"<AuditLog(id={self.id}, action='{self.action_type}', resource='{self.resource_type}')>"