"""
Superset role schemas.
"""
from typing import Optional, Dict, Any
from pydantic import BaseModel, Field


class SupersetRoleBase(BaseModel):
    """Base Superset role schema."""
    role_name: str = Field(..., min_length=1, max_length=100)
    description: Optional[str] = None
    connection_id: int = Field(..., gt=0)
    permissions: Dict[str, Any] = Field(default_factory=dict)


class SupersetRoleCreate(SupersetRoleBase):
    """Superset role creation schema."""
    pass


class SupersetRoleUpdate(BaseModel):
    """Superset role update schema."""
    role_name: Optional[str] = Field(None, min_length=1, max_length=100)
    description: Optional[str] = None
    connection_id: Optional[int] = Field(None, gt=0)
    permissions: Optional[Dict[str, Any]] = None


class SupersetRoleResponse(SupersetRoleBase):
    """Superset role response schema."""
    id: int
    created_by: int
    created_at: str
    updated_at: str

    class Config:
        from_attributes = True