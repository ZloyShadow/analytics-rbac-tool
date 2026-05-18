"""
ClickHouse role model.
"""
from sqlalchemy import Column, String, Integer, ForeignKey, Text
from sqlalchemy.dialects.sqlite import JSON
from sqlalchemy.orm import relationship
from .base import BaseModel


class ClickHouseRole(BaseModel):
    """
    ClickHouse role model.
    """
    __tablename__ = "clickhouse_roles"
    
    role_name = Column(String(100), nullable=False)
    description = Column(Text, nullable=True)
    connection_id = Column(Integer, ForeignKey("connections.id"), nullable=False)
    permissions = Column(JSON, nullable=False, default=dict)
    settings = Column(JSON, nullable=False, default=dict)
    created_by = Column(Integer, ForeignKey("users.id"), nullable=False)
    
    # Relationships
    connection = relationship("Connection", back_populates="clickhouse_roles")
    creator = relationship("User", back_populates="clickhouse_roles")
    
    def __repr__(self):
        return f"<ClickHouseRole(id={self.id}, role_name='{self.role_name}')>"