"""
Role template model.
"""
from sqlalchemy import Column, String, Text
from sqlalchemy.dialects.sqlite import JSON
from .base import BaseModel


class RoleTemplate(BaseModel):
    """
    Role template model for predefined role configurations.
    """
    __tablename__ = "role_templates"
    
    template_name = Column(String(100), nullable=False)
    system_type = Column(String(20), nullable=False)  # 'clickhouse' or 'superset'
    template_type = Column(String(20), nullable=False)  # 'basic', 'advanced', 'custom'
    permissions = Column(JSON, nullable=False, default=dict)
    settings = Column(JSON, nullable=True, default=dict)
    description = Column(Text, nullable=True)
    
    def __repr__(self):
        return f"<RoleTemplate(id={self.id}, template_name='{self.template_name}', system_type='{self.system_type}')>"