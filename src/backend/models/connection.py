"""
Connection model for ClickHouse and Superset connections.
"""
from sqlalchemy import Column, String, Integer, Boolean, ForeignKey, Text
from sqlalchemy.orm import relationship
from .base import BaseModel


class Connection(BaseModel):
    """
    Connection model for ClickHouse and Superset instances.
    """
    __tablename__ = "connections"
    
    name = Column(String(100), nullable=False)
    type = Column(String(20), nullable=False)  # 'clickhouse' or 'superset'
    host = Column(String(255), nullable=False)
    port = Column(Integer, nullable=False)
    username = Column(String(100), nullable=False)
    password_encrypted = Column(Text, nullable=False)
    database = Column(String(100), nullable=True)
    use_ssl = Column(Boolean, default=False, nullable=False)
    connection_mode = Column(String(20), default="external", nullable=False)  # 'external' or 'docker'
    docker_socket = Column(String(255), nullable=True)
    created_by = Column(Integer, ForeignKey("users.id"), nullable=False)
    is_active = Column(Boolean, default=True, nullable=False)
    
    # Relationships
    creator = relationship("User", back_populates="connections")
    clickhouse_roles = relationship("ClickHouseRole", back_populates="connection", cascade="all, delete-orphan")
    superset_roles = relationship("SupersetRole", back_populates="connection", cascade="all, delete-orphan")
    
    def __repr__(self):
        return f"<Connection(id={self.id}, name='{self.name}', type='{self.type}')>"