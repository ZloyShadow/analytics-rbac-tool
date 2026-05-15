# Analytics RBAC Tool - API Specification

## Overview
This document describes the REST API endpoints for the Analytics RBAC Tool. The API follows RESTful principles and uses JSON for request/response payloads.

## Base URL
```
http://localhost:8000/api/v1
```

## Authentication
All endpoints (except `/auth/login`) require JWT authentication via Bearer token in the Authorization header.

```
Authorization: Bearer <jwt_token>
```

## Response Format
### Success Response
```json
{
  "success": true,
  "data": { ... },
  "message": "Operation successful"
}
```

### Error Response
```json
{
  "success": false,
  "error": {
    "code": "ERROR_CODE",
    "message": "Error description",
    "details": { ... }
  }
}
```

## Status Codes
- `200` - Success
- `201` - Created
- `400` - Bad Request
- `401` - Unauthorized
- `403` - Forbidden
- `404` - Not Found
- `422` - Validation Error
- `500` - Internal Server Error

## API Endpoints

### Authentication

#### POST /auth/login
Authenticate user and obtain JWT token.

**Request:**
```json
{
  "username": "admin",
  "password": "admin"
}
```

**Response:**
```json
{
  "success": true,
  "data": {
    "access_token": "eyJ0eXAiOiJKV1QiLCJhbGciOiJIUzI1NiJ9...",
    "token_type": "bearer",
    "user": {
      "id": 1,
      "username": "admin",
      "email": null,
      "is_superuser": true
    }
  }
}
```

#### POST /auth/logout
Invalidate current JWT token.

**Response:**
```json
{
  "success": true,
  "message": "Successfully logged out"
}
```

#### GET /auth/me
Get current user information.

**Response:**
```json
{
  "success": true,
  "data": {
    "id": 1,
    "username": "admin",
    "email": null,
    "is_active": true,
    "is_superuser": true,
    "created_at": "2024-01-15T10:30:00Z",
    "last_login": "2024-01-15T12:45:00Z"
  }
}
```

### Users Management

#### GET /users
Get list of all users (admin only).

**Query Parameters:**
- `page` (optional): Page number, default 1
- `per_page` (optional): Items per page, default 20

**Response:**
```json
{
  "success": true,
  "data": {
    "users": [
      {
        "id": 1,
        "username": "admin",
        "email": null,
        "is_active": true,
        "is_superuser": true,
        "created_at": "2024-01-15T10:30:00Z",
        "last_login": "2024-01-15T12:45:00Z"
      }
    ],
    "total": 1,
    "page": 1,
    "per_page": 20,
    "total_pages": 1
  }
}
```

#### POST /users
Create new user (admin only).

**Request:**
```json
{
  "username": "newuser",
  "password": "SecurePass123",
  "email": "user@example.com",
  "is_superuser": false
}
```

**Response:**
```json
{
  "success": true,
  "data": {
    "id": 2,
    "username": "newuser",
    "email": "user@example.com",
    "is_active": true,
    "is_superuser": false,
    "created_at": "2024-01-15T13:00:00Z"
  }
}
```

#### PUT /users/{user_id}
Update user information.

**Request:**
```json
{
  "email": "updated@example.com",
  "is_active": true
}
```

#### DELETE /users/{user_id}
Delete user (cannot delete self).

### Connections Management

#### GET /connections
Get list of all connections.

**Query Parameters:**
- `type` (optional): Filter by type (`clickhouse` or `superset`)
- `page` (optional): Page number

**Response:**
```json
{
  "success": true,
  "data": {
    "connections": [
      {
        "id": 1,
        "name": "Production ClickHouse",
        "type": "clickhouse",
        "host": "clickhouse.example.com",
        "port": 8123,
        "username": "admin",
        "database": "analytics",
        "use_ssl": true,
        "connection_mode": "external",
        "is_active": true,
        "created_at": "2024-01-15T10:30:00Z",
        "updated_at": "2024-01-15T10:30:00Z"
      }
    ],
    "total": 1
  }
}
```

#### POST /connections
Create new connection.

**Request:**
```json
{
  "name": "Test ClickHouse",
  "type": "clickhouse",
  "host": "localhost",
  "port": 8123,
  "username": "default",
  "password": "password123",
  "database": "default",
  "use_ssl": false,
  "connection_mode": "docker",
  "docker_socket": "/var/run/docker.sock"
}
```

**Response:**
```json
{
  "success": true,
  "data": {
    "id": 2,
    "name": "Test ClickHouse",
    "type": "clickhouse",
    "host": "localhost",
    "port": 8123,
    "username": "default",
    "database": "default",
    "use_ssl": false,
    "connection_mode": "docker",
    "is_active": true,
    "created_at": "2024-01-15T13:00:00Z"
  }
}
```

#### GET /connections/{connection_id}
Get connection details.

#### PUT /connections/{connection_id}
Update connection.

#### DELETE /connections/{connection_id}
Delete connection.

#### POST /connections/{connection_id}/test
Test connection.

**Response:**
```json
{
  "success": true,
  "data": {
    "connected": true,
    "version": "23.8.1.1",
    "message": "Successfully connected to ClickHouse"
  }
}
```

### ClickHouse RBAC Management

#### GET /connections/{connection_id}/clickhouse/users
Get ClickHouse users.

**Response:**
```json
{
  "success": true,
  "data": {
    "users": [
      {
        "name": "default",
        "host": "%",
        "auth_type": "sha256_password",
        "grants": ["ALL ON *.*"],
        "quotas": {}
      }
    ]
  }
}
```

#### POST /connections/{connection_id}/clickhouse/users
Create ClickHouse user.

**Request:**
```json
{
  "username": "analyst",
  "password": "secure_password",
  "host": "%",
  "grants": ["SELECT ON analytics.*"],
  "settings": {
    "readonly": 1,
    "max_memory_usage": 10000000000
  }
}
```

#### DELETE /connections/{connection_id}/clickhouse/users/{username}
Delete ClickHouse user.

#### GET /connections/{connection_id}/clickhouse/roles
Get ClickHouse roles.

**Response:**
```json
{
  "success": true,
  "data": {
    "roles": [
      {
        "name": "analyst_role",
        "grants": ["SELECT ON analytics.sales"],
        "settings": {"readonly": 1}
      }
    ]
  }
}
```

#### POST /connections/{connection_id}/clickhouse/roles
Create ClickHouse role.

**Request:**
```json
{
  "role_name": "analyst_role",
  "grants": [
    {
      "database": "analytics",
      "table": "sales",
      "privileges": ["SELECT"]
    }
  ],
  "settings": {
    "readonly": 1
  }
}
```

#### PUT /connections/{connection_id}/clickhouse/roles/{role_name}
Update ClickHouse role.

#### DELETE /connections/{connection_id}/clickhouse/roles/{role_name}
Delete ClickHouse role.

#### POST /connections/{connection_id}/clickhouse/roles/{role_name}/grant
Grant role to user.

**Request:**
```json
{
  "username": "analyst",
  "host": "%"
}
```

#### POST /connections/{connection_id}/clickhouse/roles/{role_name}/revoke
Revoke role from user.

### Superset RBAC Management

#### GET /connections/{connection_id}/superset/roles
Get Superset roles.

**Response:**
```json
{
  "success": true,
  "data": {
    "roles": [
      {
        "id": 1,
        "name": "Admin",
        "permissions": [
          "all_datasource_access",
          "can_write",
          "can_export"
        ]
      }
    ]
  }
}
```

#### POST /connections/{connection_id}/superset/roles
Create Superset role.

**Request:**
```json
{
  "role_name": "Data Analyst",
  "permissions": [
    "datasource_access",
    "can_sqllab",
    "can_csv"
  ],
  "view_menu_names": ["Dashboard", "Chart"]
}
```

#### PUT /connections/{connection_id}/superset/roles/{role_id}
Update Superset role.

#### DELETE /connections/{connection_id}/superset/roles/{role_id}
Delete Superset role.

#### GET /connections/{connection_id}/superset/users
Get Superset users.

#### POST /connections/{connection_id}/superset/users/{user_id}/roles
Assign roles to Superset user.

**Request:**
```json
{
  "role_ids": [1, 2, 3]
}
```

### Role Templates

#### GET /templates
Get all role templates.

**Query Parameters:**
- `system_type` (optional): `clickhouse` or `superset`
- `template_type` (optional): `basic`, `advanced`, `custom`

**Response:**
```json
{
  "success": true,
  "data": {
    "templates": [
      {
        "id": 1,
        "template_name": "clickhouse_viewer",
        "system_type": "clickhouse",
        "template_type": "basic",
        "permissions": {
          "database_permissions": {},
          "settings": {"readonly": 1}
        },
        "description": "Basic read-only access"
      }
    ]
  }
}
```

#### POST /templates
Create role template.

**Request:**
```json
{
  "template_name": "custom_analyst",
  "system_type": "clickhouse",
  "template_type": "custom",
  "permissions": {
    "database_permissions": {
      "analytics": {
        "select": true,
        "insert": false
      }
    }
  },
  "description": "Custom analyst role"
}
```

#### GET /templates/{template_id}
Get template details.

#### PUT /templates/{template_id}
Update template.

#### DELETE /templates/{template_id}
Delete template.

#### POST /templates/{template_id}/apply
Apply template to create role.

**Request:**
```json
{
  "connection_id": 1,
  "role_name": "new_role_from_template",
  "customizations": {
    "additional_permissions": {
      "database_permissions": {
        "reporting": {"select": true}
      }
    }
  }
}
```

### Configuration Management

#### GET /config
Get all system configurations.

**Response:**
```json
{
  "success": true,
  "data": {
    "configs": [
      {
        "key": "session_timeout_minutes",
        "value": "30",
        "type": "integer",
        "description": "Session timeout in minutes"
      }
    ]
  }
}
```

#### GET /config/{key}
Get specific configuration.

#### PUT /config/{key}
Update configuration.

**Request:**
```json
{
  "value": "60",
  "type": "integer"
}
```

### Audit Logs

#### GET /audit
Get audit logs.

**Query Parameters:**
- `start_date` (optional): Start date filter
- `end_date` (optional): End date filter
- `action_type` (optional): Filter by action type
- `resource_type` (optional): Filter by resource type
- `user_id` (optional): Filter by user
- `page` (optional): Page number

**Response:**
```json
{
  "success": true,
  "data": {
    "logs": [
      {
        "id": 1,
        "user_id": 1,
        "username": "admin",
        "action_type": "create",
        "resource_type": "connection",
        "resource_id": 1,
        "old_value": null,
        "new_value": {
          "name": "Test ClickHouse",
          "type": "clickhouse"
        },
        "ip_address": "192.168.1.100",
        "created_at": "2024-01-15T13:00:00Z"
      }
    ],
    "total": 100,
    "page": 1
  }
}
```

### System Health

#### GET /health
Get system health status.

**Response:**
```json
{
  "success": true,
  "data": {
    "status": "healthy",
    "timestamp": "2024-01-15T13:00:00Z",
    "version": "1.0.0",
    "database": {
      "status": "connected",
      "tables": 7,
      "size_mb": 2.5
    },
    "services": {
      "clickhouse": "available",
      "superset": "available"
    }
  }
}
```

#### GET /metrics
Get system metrics (admin only).

## WebSocket Endpoints

### WS /ws/notifications
WebSocket for real-time notifications.

**Messages:**
- Connection events
- Role changes
- System alerts

## Data Models

### User Model
```python
class UserCreate(BaseModel):
    username: str = Field(..., min_length=3, max_length=50)
    password: str = Field(..., min_length=8)
    email: Optional[str] = Field(None, pattern=r'^[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}$')
    is_superuser: bool = False

class UserResponse(BaseModel):
    id: int
    username: str
    email: Optional[str]
    is_active: bool
    is_superuser: bool
    created_at: datetime
    last_login: Optional[datetime]
```

### Connection Model
```python
class ConnectionCreate(BaseModel):
    name: str = Field(..., min_length=1, max_length=100)
    type: Literal["clickhouse", "superset"]
    host: str = Field(..., min_length=1)
    port: int = Field(..., gt=0, lt=65536)
    username: str = Field(..., min_length=1)
    password: str = Field(..., min_length=1)
    database: Optional[str] = None
    use_ssl: bool = False
    connection_mode: Literal["external", "docker"] = "external"
    docker_socket: Optional[str] = None
```

### ClickHouse Role Model
```python
class ClickHouseRoleCreate(BaseModel):
    role_name: str = Field(..., min_length=1, max_length=100)
    description: Optional[str] = None
    permissions: Dict[str, Any]
    settings: Optional[Dict[str, Any]] = None
```

### Superset Role Model
```python
class SupersetRoleCreate(BaseModel):
    role_name: str = Field(..., min_length=1, max_length=100)
    description: Optional[str] = None
    permissions: List[str]
    view_menu_names: Optional[List[str]] = None
```

## Rate Limiting
- Authentication endpoints: 5 requests per minute
- Other endpoints: 60 requests per minute
- Admin endpoints: 100 requests per minute

## CORS Configuration
- Allowed origins: Configured via settings
- Allowed methods: GET, POST, PUT, DELETE, OPTIONS
- Allowed headers: Content-Type, Authorization

## API Versioning
- Current version: v1
- Version in URL path: `/api/v1/`
- Future versions: `/api/v2/`

## Error Codes
| Code | Description |
|------|-------------|
| AUTH_001 | Invalid credentials |
| AUTH_002 | Token expired |
| AUTH_003 | Insufficient permissions |
| VALID_001 | Validation error |
| DB_001 | Database error |
| CONN_001 | Connection failed |
| CONN_002 | Connection timeout |
| NOT_FOUND | Resource not found |
| INTERNAL | Internal server error |

## Testing
API endpoints can be tested using:
- Swagger UI: `/docs`
- ReDoc: `/redoc`
- Postman collection (provided separately)

This API specification provides a comprehensive interface for managing RBAC across ClickHouse and Superset systems.