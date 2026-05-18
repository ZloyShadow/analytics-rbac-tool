"""
System configuration model.
"""
from sqlalchemy import Column, String, Text
from .base import BaseModel


class SystemConfig(BaseModel):
    """
    System configuration model for storing key-value settings.
    """
    __tablename__ = "system_config"
    
    config_key = Column(String(100), unique=True, nullable=False, index=True)
    config_value = Column(Text, nullable=False)
    config_type = Column(String(20), nullable=False)  # 'string', 'integer', 'boolean', 'json'
    description = Column(Text, nullable=True)
    
    def __repr__(self):
        return f"<SystemConfig(id={self.id}, key='{self.config_key}')>"