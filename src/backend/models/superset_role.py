"""
Superset role model.
"""
from sqlalchemy import Column, String, Integer, ForeignKey, Text
from sqlalchemy.dialects.sqlite import JSON
from sqlalchemy.orm import relationship
from .base import BaseModel


class SupersetRole(BaseModel):
    """
    Superset role model.
    """
    __tablename__ = "superset_roles"
    
    role_name = Column(String(100), nullable=False)
    description = Column(Text, nullable=True)
    connection_id = Column(Integer, ForeignKey("connections.id"), nullable=False)
    permissions = Column(JSON, nullable=False, default=dict)
    created_by = Column(Integer, ForeignKey("users.id"), nullable=False)
    
    # Relationships
    connection = relationship("Connection", back_populates="superset_roles")
    creator = relationship("User", back_populates="superset_roles")
    
    def __repr__(self):
        return f"<SupersetRole(id={self.id}, role_name='{self.role_name}')>"