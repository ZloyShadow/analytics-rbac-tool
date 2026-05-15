# Analytics RBAC Tool - System Architecture

## Overview
The Analytics RBAC Tool is a web-based utility for managing Role-Based Access Control (RBAC) in ClickHouse and Apache Superset analytics platforms. It provides a unified interface for creating, managing, and fine-tuning user permissions across both systems.

## System Architecture

### High-Level Architecture Diagram

```mermaid
graph TB
    subgraph "User Interface Layer"
        UI[Web UI - JavaScript/HTML/CSS]
    end

    subgraph "Application Layer"
        API[FastAPI Backend]
        Auth[Authentication Service]
        CH_Service[ClickHouse Service]
        SS_Service[Superset Service]
        Config[Configuration Manager]
    end

    subgraph "Data Layer"
        SQLite[(SQLite Database)]
        CH[(ClickHouse)]
        SS[(Apache Superset)]
    end

    subgraph "Infrastructure"
        Docker[Docker Container]
        Network[Network Layer]
    end

    UI --> API
    API --> Auth
    API --> CH_Service
    API --> SS_Service
    API --> Config
    
    Auth --> SQLite
    Config --> SQLite
    CH_Service --> CH
    SS_Service --> SS
    
    Docker --> API
    Docker --> UI
    Network --> CH
    Network --> SS
```

## Component Details

### 1. Frontend (Web UI)
- **Technology**: Vanilla JavaScript with modern ES6+ features
- **Framework**: No framework - pure JavaScript for simplicity
- **Styling**: CSS3 with Flexbox/Grid for responsive design
- **Key Components**:
  - Login/authentication interface
  - Dashboard with system status
  - ClickHouse RBAC management interface
  - Superset RBAC management interface
  - Configuration management interface
  - User/role management tables
  - Permission matrix editor

### 2. Backend (FastAPI)
- **Framework**: FastAPI with Python 3.9+
- **Authentication**: JWT-based with admin/default credentials
- **Database**: SQLite for configuration storage
- **Key Modules**:
  - `auth.py` - Authentication and authorization
  - `clickhouse_service.py` - ClickHouse RBAC operations
  - `superset_service.py` - Superset RBAC operations
  - `config_manager.py` - Configuration management
  - `database.py` - SQLite ORM/models
  - `api.py` - REST API endpoints

### 3. Database Schema (SQLite)
- **Users Table**: Tool administrators (initially single admin)
- **Connections Table**: ClickHouse and Superset connection configurations
- **Audit Log Table**: Track all RBAC changes
- **Role Templates Table**: Predefined role templates
- **Configuration Table**: System settings and preferences

### 4. Integration Services

#### ClickHouse Integration
- **Connection**: HTTP/HTTPS or native TCP protocol
- **RBAC Methods**: SQL commands (CREATE USER, GRANT, REVOKE)
- **Supported Permissions**:
  - Database-level: SELECT, INSERT, CREATE, DROP
  - Table-level: SELECT, INSERT, ALTER, TRUNCATE
  - Column-level: SELECT (via row policies)
  - Row-level: Via row policies
  - Settings: Query limits, quotas

#### Superset Integration
- **Connection**: REST API and database connection
- **RBAC Methods**: Flask-AppBuilder API calls
- **Supported Permissions**:
  - Model & View permissions
  - Data source access
  - Dashboard permissions
  - Chart permissions
  - Database access
  - Custom permissions via roles

### 5. Configuration Management
- **Storage**: SQLite database (not env files)
- **Configuration Types**:
  - Connection parameters (host, port, credentials)
  - Default role templates
  - UI preferences
  - Audit settings
- **Management**: Web UI for all configurations

### 6. Authentication System
- **Default Credentials**: admin/admin (change on first login)
- **Session Management**: JWT tokens
- **Security**: Password hashing with bcrypt
- **Future Extension**: Multi-user support with roles

### 7. Deployment Architecture
- **Container**: Single Docker container
- **Network Modes**:
  - External network access for remote systems
  - Docker socket access for containerized systems
- **Ports**: 
  - Web UI: 8080 (default)
  - API: 8000 (internal)
- **Volumes**: SQLite database persistence

## Data Flow

### 1. Authentication Flow
```
User → Login Page → JWT Token → API Validation → Access Granted
```

### 2. RBAC Management Flow
```
UI Request → API Endpoint → Service Layer → Target System → Response → UI Update
```

### 3. Configuration Flow
```
UI Config Change → API Validation → SQLite Storage → Service Reload → Confirmation
```

## Security Considerations

1. **Authentication**: JWT with secure token storage
2. **Authorization**: Role-based access within the tool
3. **Data Protection**: Encrypted connections to target systems
4. **Audit Trail**: All changes logged with timestamps and user info
5. **Input Validation**: Comprehensive validation for all user inputs

## Scalability Considerations

1. **Single Container**: Designed for small to medium deployments
2. **SQLite**: Suitable for single-instance deployment
3. **Stateless Services**: Can be scaled horizontally if needed
4. **Caching**: Optional Redis integration for performance

## Monitoring and Logging

1. **Application Logs**: Structured logging for debugging
2. **Audit Logs**: All RBAC changes recorded
3. **Health Checks**: API endpoints for system status
4. **Metrics**: Basic performance metrics collection

## Technology Stack

### Backend
- Python 3.9+
- FastAPI
- SQLAlchemy (SQLite)
- Pydantic (validation)
- JWT (authentication)
- Requests (HTTP client)
- ClickHouse-driver
- Superset API client

### Frontend
- Vanilla JavaScript (ES6+)
- CSS3 with custom design
- Fetch API for HTTP requests
- LocalStorage for client-side state

### Infrastructure
- Docker
- Docker Compose (for development)
- SQLite
- Nginx (optional for production)

## Directory Structure

```
analytics-rbac-tool/
├── src/
│   ├── backend/
│   │   ├── app/
│   │   │   ├── __init__.py
│   │   │   ├── main.py
│   │   │   ├── api/
│   │   │   │   ├── __init__.py
│   │   │   │   ├── auth.py
│   │   │   │   ├── clickhouse.py
│   │   │   │   ├── superset.py
│   │   │   │   ├── config.py
│   │   │   │   └── users.py
│   │   │   ├── core/
│   │   │   │   ├── __init__.py
│   │   │   │   ├── config.py
│   │   │   │   ├── database.py
│   │   │   │   └── security.py
│   │   │   ├── services/
│   │   │   │   ├── __init__.py
│   │   │   │   ├── clickhouse_service.py
│   │   │   │   └── superset_service.py
│   │   │   └── models/
│   │   │       ├── __init__.py
│   │   │       ├── user.py
│   │   │       ├── connection.py
│   │   │       └── audit.py
│   │   └── frontend/
│   │       ├── index.html
│   │       ├── css/
│   │       │   └── style.css
│   │       ├── js/
│   │       │   ├── app.js
│   │       │   ├── auth.js
│   │       │   ├── clickhouse.js
│   │       │   └── superset.js
│   │       └── assets/
│   │           └── images/
│   ├── tests/
│   │   ├── __init__.py
│   │   ├── test_api.py
│   │   └── test_services.py
│   ├── docker/
│   │   ├── Dockerfile
│   │   └── docker-compose.yml
│   └── docs/
│       ├── architecture.md
│       └── api.md
├── requirements.txt
├── pyproject.toml
└── README.md
```

## Next Steps

1. **Database Schema Design**: Define detailed SQLite tables and relationships
2. **API Specification**: Design REST API endpoints with request/response formats
3. **UI Wireframes**: Create detailed UI mockups for all pages
4. **Implementation Plan**: Break down development into sprints/tasks

This architecture provides a solid foundation for building a robust, maintainable, and scalable RBAC management tool for ClickHouse and Superset.