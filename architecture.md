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

## Testing Strategy

The Analytics RBAC Tool implements a comprehensive testing strategy to ensure reliability, security, and maintainability across all components.

### Testing Pyramid

```mermaid
graph TB
    subgraph "Testing Pyramid"
        E2E[End-to-End Tests<br/>10%]
        Integration[Integration Tests<br/>20%]
        Unit[Unit Tests<br/>70%]
    end
    
    E2E --> Integration
    Integration --> Unit
```

### 1. Unit Testing
- **Scope**: Individual functions, methods, and classes
- **Framework**: pytest for Python, Jest for JavaScript
- **Coverage Target**: 80%+ code coverage
- **Key Areas**:
  - Business logic validation
  - Data model transformations
  - Permission calculations
  - Configuration parsing
  - Security utilities

### 2. Integration Testing
- **Scope**: Component interactions and external system integrations
- **Key Areas**:
  - Database operations (SQLite)
  - ClickHouse API interactions
  - Superset REST API calls
  - Authentication flows
  - File system operations
- **Mocking Strategy**: Use pytest-mock for external dependencies

### 3. End-to-End Testing
- **Scope**: Complete user workflows
- **Framework**: Playwright for browser automation
- **Key Workflows**:
  - User authentication and authorization
  - Connection management
  - Role creation and assignment
  - Permission management
  - Audit log verification
- **Environment**: Docker-compose with test containers

### 4. Security Testing
- **Authentication Testing**: JWT token validation, password policies
- **Authorization Testing**: Role-based access control
- **Input Validation**: SQL injection prevention, XSS protection
- **Data Encryption**: Connection credential security
- **Audit Trail**: Comprehensive logging verification

### 5. Performance Testing
- **Load Testing**: Concurrent user sessions
- **Response Time**: API endpoint performance
- **Database Performance**: Query optimization
- **Memory Usage**: Resource consumption monitoring

### 6. Test Environment
- **Local Development**: SQLite in-memory database
- **CI/CD Pipeline**: GitHub Actions with Docker containers
- **Test Data**: Factory Boy for Python, Faker for JavaScript
- **Fixtures**: Reusable test setup patterns

### 7. Test Automation
- **Pre-commit Hooks**: Code formatting and linting
- **CI Pipeline**: Automated test execution on push/PR
- **Coverage Reporting**: Codecov integration
- **Test Reports**: HTML/XML output for analysis

### 8. Testing Tools Stack
- **Python**: pytest, pytest-cov, pytest-mock, factory-boy
- **JavaScript**: Jest, Testing Library, Playwright
- **API Testing**: pytest-httpx, requests-mock
- **Database**: SQLite in-memory, testcontainers
- **Coverage**: coverage.py, nyc

### 9. Test Directory Structure
```
tests/
├── unit/
│   ├── models/
│   │   ├── test_user.py
│   │   ├── test_connection.py
│   │   └── test_audit.py
│   ├── services/
│   │   ├── test_clickhouse_service.py
│   │   └── test_superset_service.py
│   └── utils/
│       ├── test_security.py
│       └── test_validators.py
├── integration/
│   ├── test_api_integration.py
│   ├── test_database_integration.py
│   └── test_external_services.py
├── e2e/
│   ├── test_auth_flows.py
│   ├── test_rbac_workflows.py
│   └── test_ui_components.py
└── fixtures/
    ├── conftest.py
    └── factories.py
```

### 10. Quality Gates
- **Code Coverage**: Minimum 80% overall, 90% critical paths
- **Test Passing**: 100% test pass rate required for deployment
- **Security Scans**: No critical vulnerabilities
- **Performance Benchmarks**: Meet SLA requirements
- **Documentation Coverage**: All public APIs documented

This testing strategy ensures the Analytics RBAC Tool meets enterprise-grade reliability and security standards while maintaining development velocity.

## Corporate IAM Integration (SAML/SCIM)

The Analytics RBAC Tool supports integration with corporate Identity and Access Management (IAM) systems via SAML 2.0 and SCIM 2.0 protocols for centralized user management and automated provisioning.

### IAM Integration Architecture

```mermaid
graph TB
    subgraph "Corporate IAM"
        AD[Active Directory]
        AzureAD[Azure AD]
        Okta[Okta]
        Keycloak[Keycloak]
    end
    
    subgraph "Analytics RBAC Tool"
        SAML[SAML Service]
        SCIM[SCIM Service]
        Sync[Sync Engine]
        Provisioning[Provisioning Engine]
    end
    
    subgraph "Target Systems"
        CH[ClickHouse]
        SS[Apache Superset]
    end
    
    AD -->|SAML/SCIM| SAML
    AzureAD -->|SAML/SCIM| SCIM
    Okta -->|SAML/SCIM| SAML
    Keycloak -->|SAML/SCIM| SCIM
    
    SAML --> Sync
    SCIM --> Sync
    Sync --> Provisioning
    Provisioning --> CH
    Provisioning --> SS
```

### SAML 2.0 Integration
- **Authentication**: Single Sign-On (SSO) for tool administrators
- **Configuration**: Metadata XML upload or URL-based configuration
- **Attributes Mapping**: User attributes mapping (email, groups, roles)
- **Security**: Signed assertions, encrypted responses
- **IdP Support**: Azure AD, Okta, Keycloak, ADFS, Ping Identity

### SCIM 2.0 Integration
- **User Provisioning**: Automated user creation/updates/deletion
- **Group Management**: Role assignment based on IAM groups
- **Synchronization**: Bi-directional sync with corporate directory
- **Webhook Support**: Real-time updates from IAM systems
- **Bulk Operations**: Efficient handling of large user directories

### Provisioning Workflow

```mermaid
sequenceDiagram
    participant IAM as Corporate IAM
    participant RBAC as Analytics RBAC Tool
    participant CH as ClickHouse
    participant SS as Superset
    
    IAM->>RBAC: SCIM User Created Event
    RBAC->>RBAC: Map IAM attributes to local user
    RBAC->>RBAC: Apply role templates based on groups
    
    alt ClickHouse Provisioning
        RBAC->>CH: CREATE USER with mapped credentials
        RBAC->>CH: GRANT roles based on templates
        CH-->>RBAC: Success confirmation
    end
    
    alt Superset Provisioning
        RBAC->>SS: Create user via REST API
        RBAC->>SS: Assign roles and permissions
        SS-->>RBAC: Success confirmation
    end
    
    RBAC->>IAM: SCIM confirmation response
    RBAC->>RBAC: Log audit entry
```

### Password Management
- **Default Passwords**: Configurable default password (e.g., 12345)
- **Password Policy**: Enforce corporate password policies
- **Password Rotation**: Automated password rotation schedules
- **Secure Storage**: Encrypted password storage in database
- **Web UI**: Password configuration interface for administrators

### Configuration Management
- **Multiple IAM Sources**: Support for multiple IAM configurations
- **Attribute Mapping**: Flexible mapping of IAM attributes to local schema
- **Sync Scheduling**: Configurable synchronization intervals
- **Conflict Resolution**: Rules for handling conflicting updates
- **Dry Run Mode**: Test provisioning without applying changes

### Security Considerations
- **Credential Security**: Encrypted storage of IAM credentials
- **TLS/SSL**: Secure communication with IAM endpoints
- **Audit Trail**: Comprehensive logging of all IAM operations
- **Access Control**: Role-based access to IAM configurations
- **Data Privacy**: GDPR-compliant user data handling

### User Interface Integration
- **IAM Configuration Page**: Web UI for SAML/SCIM configuration
- **User Sync Dashboard**: Real-time sync status and statistics
- **Provisioning Controls**: Manual trigger buttons for sync operations
- **Error Reporting**: Detailed error messages and resolution guidance
- **Log Viewer**: IAM operation logs with filtering capabilities

### Implementation Components
1. **SAML Service**: python-saml3 or python3-saml library integration
2. **SCIM Service**: Custom SCIM 2.0 compliant REST API
3. **Sync Engine**: Background worker for periodic synchronization
4. **Provisioning Engine**: Role-based provisioning to target systems
5. **Web UI**: React components for IAM management

This IAM integration enables enterprises to maintain centralized identity management while leveraging the Analytics RBAC Tool for fine-grained access control in ClickHouse and Superset environments.

## Next Steps

1. **Database Schema Design**: Define detailed SQLite tables and relationships
2. **API Specification**: Design REST API endpoints with request/response formats
3. **UI Wireframes**: Create detailed UI mockups for all pages
4. **Implementation Plan**: Break down development into sprints/tasks

This architecture provides a solid foundation for building a robust, maintainable, and scalable RBAC management tool for ClickHouse and Superset.