"""
Connection schemas for ClickHouse and Superset connections.
"""
from typing import Optional
from pydantic import BaseModel, Field


class ConnectionBase(BaseModel):
    """Base connection schema."""
    name: str = Field(..., min_length=1, max_length=100)
    type: str = Field(..., pattern="^(clickhouse|superset)$")
    host: str = Field(..., max_length=255)
    port: int = Field(..., ge=1, le=65535)
    username: str = Field(..., max_length=100)
    password: str = Field(..., min_length=1)
    database: Optional[str] = Field(None, max_length=100)
    use_ssl: bool = False
    connection_mode: str = Field("external", pattern="^(external|docker)$")
    docker_socket: Optional[str] = Field(None, max_length=255)
    is_active: bool = True


class ConnectionCreate(ConnectionBase):
    """Connection creation schema."""
    pass


class ConnectionUpdate(BaseModel):
    """Connection update schema."""
    name: Optional[str] = Field(None, min_length=1, max_length=100)
    type: Optional[str] = Field(None, pattern="^(clickhouse|superset)$")
    host: Optional[str] = Field(None, max_length=255)
    port: Optional[int] = Field(None, ge=1, le=65535)
    username: Optional[str] = Field(None, max_length=100)
    password: Optional[str] = Field(None, min_length=1)
    database: Optional[str] = Field(None, max_length=100)
    use_ssl: Optional[bool] = None
    connection_mode: Optional[str] = Field(None, pattern="^(external|docker)$")
    docker_socket: Optional[str] = Field(None, max_length=255)
    is_active: Optional[bool] = None


class ConnectionResponse(ConnectionBase):
    """Connection response schema."""
    id: int
    created_by: int
    created_at: str
    updated_at: str

    class Config:
        from_attributes = True