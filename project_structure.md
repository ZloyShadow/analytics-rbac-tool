# Analytics RBAC Tool - Project Structure

## Complete Project Structure

```
analytics-rbac-tool/
├── README.md                          # Project documentation
├── requirements.txt                   # Python dependencies
├── pyproject.toml                     # Python project configuration
├── .env.example                       # Example environment variables
├── .gitignore                         # Git ignore rules
├── docker/                            # Docker configuration
│   ├── Dockerfile                     # Production Dockerfile
│   ├── Dockerfile.dev                 # Development Dockerfile
│   ├── nginx.conf                     # Nginx configuration
│   ├── supervisord.conf               # Process manager configuration
│   └── entrypoint.sh                  # Container entrypoint script
├── docker-compose.yml                 # Production Docker Compose
├── docker-compose.dev.yml             # Development Docker Compose
├── src/                               # Source code
│   ├── backend/                       # FastAPI backend
│   │   ├── app/                       # Main application
│   │   │   ├── __init__.py
│   │   │   ├── main.py                # FastAPI application entry point
│   │   │   ├── config.py              # Application configuration
│   │   │   ├── database.py            # Database connection and models
│   │   │   └── security.py            # Authentication and security
│   │   ├── api/                       # API endpoints
│   │   │   ├── __init__.py
│   │   │   ├── auth.py                # Authentication endpoints
│   │   │   ├── connections.py         # Connection management
│   │   │   ├── clickhouse.py          # ClickHouse RBAC endpoints
│   │   │   ├── superset.py            # Superset RBAC endpoints
│   │   │   ├── templates.py           # Role templates
│   │   │   ├── users.py               # User management
│   │   │   ├── config.py              # Configuration endpoints
│   │   │   └── audit.py               # Audit log endpoints
│   │   ├── core/                      # Core functionality
│   │   │   ├── __init__.py
│   │   │   ├── exceptions.py          # Custom exceptions
│   │   │   ├── logging.py             # Logging configuration
│   │   │   └── middleware.py          # Custom middleware
│   │   ├── models/                    # SQLAlchemy models
│   │   │   ├── __init__.py
│   │   │   ├── base.py                # Base model class
│   │   │   ├── user.py                # User model
│   │   │   ├── connection.py          # Connection model
│   │   │   ├── clickhouse_role.py     # ClickHouse role model
│   │   │   ├── superset_role.py       # Superset role model
│   │   │   ├── template.py            # Role template model
│   │   │   ├── audit.py               # Audit log model
│   │   │   └── config.py              # Configuration model
│   │   ├── schemas/                   # Pydantic schemas
│   │   │   ├── __init__.py
│   │   │   ├── auth.py                # Authentication schemas
│   │   │   ├── user.py                # User schemas
│   │   │   ├── connection.py          # Connection schemas
│   │   │   ├── clickhouse.py          # ClickHouse schemas
│   │   │   ├── superset.py            # Superset schemas
│   │   │   └── common.py              # Common schemas
│   │   ├── services/                  # Business logic services
│   │   │   ├── __init__.py
│   │   │   ├── auth_service.py        # Authentication service
│   │   │   ├── connection_service.py  # Connection service
│   │   │   ├── clickhouse_service.py  # ClickHouse RBAC service
│   │   │   ├── superset_service.py    # Superset RBAC service
│   │   │   ├── template_service.py    # Template service
│   │   │   └── audit_service.py       # Audit service
│   │   ├── dependencies/              # FastAPI dependencies
│   │   │   ├── __init__.py
│   │   │   ├── auth.py                # Authentication dependencies
│   │   │   └── database.py            # Database dependencies
│   │   ├── utils/                     # Utility functions
│   │   │   ├── __init__.py
│   │   │   ├── crypto.py              # Cryptography utilities
│   │   │   ├── validation.py          # Data validation
│   │   │   ├── docker_client.py       # Docker client wrapper
│   │   │   └── helpers.py             # General helpers
│   │   └── scripts/                   # Management scripts
│   │       ├── __init__.py
│   │       ├── init_db.py             # Database initialization
│   │       ├── migrate.py             # Database migrations
│   │       ├── create_admin.py        # Create admin user
│   │       └── health_check.py        # Health check script
│   └── frontend/                      # JavaScript frontend
│       ├── index.html                 # Main HTML file
│       ├── css/                       # Stylesheets
│       │   ├── base.css               # Base styles
│       │   ├── layout.css             # Layout styles
│       │   ├── components.css         # Component styles
│       │   ├── utilities.css          # Utility classes
│       │   └── pages.css              # Page-specific styles
│       ├── js/                        # JavaScript files
│       │   ├── app.js                 # Main application
│       │   ├── api.js                 # API client
│       │   ├── auth.js                # Authentication handling
│       │   ├── router.js              # Client-side routing
│       │   ├── store.js               # State management
│       │   ├── components/            # Reusable components
│       │   │   ├── header.js
│       │   │   ├── sidebar.js
│       │   │   ├── modal.js
│       │   │   ├── table.js
│       │   │   └── form.js
│       │   ├── pages/                 # Page components
│       │   │   ├── login.js
│       │   │   ├── dashboard.js
│       │   │   ├── connections.js
│       │   │   ├── clickhouse.js
│       │   │   ├── superset.js
│       │   │   └── audit.js
│       │   └── utils/                 # Utility functions
│       │       ├── storage.js
│       │       ├── validation.js
│       │       └── helpers.js
│       └── assets/                    # Static assets
│           ├── images/
│           │   └── logo.svg
│           └── icons/
│               └── sprite.svg
├── tests/                             # Test suite
│   ├── __init__.py
│   ├── conftest.py                    # Test configuration
│   ├── test_api/                      # API tests
│   │   ├── test_auth.py
│   │   ├── test_connections.py
│   │   └── test_clickhouse.py
│   ├── test_services/                 # Service tests
│   │   ├── test_auth_service.py
│   │   └── test_clickhouse_service.py
│   ├── test_models/                   # Model tests
│   │   └── test_user.py
│   └── test_frontend/                 # Frontend tests
│       └── test_app.js
├── docs/                              # Documentation
│   ├── architecture.md                # System architecture
│   ├── api.md                         # API documentation
│   ├── deployment.md                  # Deployment guide
│   ├── development.md                 # Development guide
│   └── user_guide.md                  # User guide
├── kubernetes/                        # Kubernetes manifests
│   ├── deployment.yaml
│   ├── service.yaml
│   ├── ingress.yaml
│   └── configmap.yaml
└── scripts/                           # Build and deployment scripts
    ├── build.sh                       # Build script
    ├── deploy.sh                      # Deployment script
    └── backup.sh                      # Backup script
```

## Key Files Content

### 1. requirements.txt
```
fastapi==0.104.1
uvicorn[standard]==0.24.0
sqlalchemy==2.0.23
alembic==1.13.1
python-jose[cryptography]==3.3.0
passlib[bcrypt]==1.7.4
clickhouse-driver==0.2.6
superset-api-client==0.1.0
docker==6.1.3
pydantic==2.5.0
python-dotenv==1.0.0
httpx==0.25.1
structlog==23.2.0
prometheus-client==0.19.0
pytest==7.4.3
```

### 2. docker-compose.yml
```yaml
version: '3.8'

services:
  analytics-rbac-tool:
    build: .
    ports:
      - "8080:8080"
    volumes:
      - rbac_data:/data
      - /var/run/docker.sock:/var/run/docker.sock:ro
    environment:
      - DATABASE_PATH=/data/rbac.db
      - SECRET_KEY=${SECRET_KEY}
      - JWT_SECRET_KEY=${JWT_SECRET_KEY}
    restart: unless-stopped

volumes:
  rbac_data:
```

### 3. src/backend/app/main.py
```python
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles

from .config import settings
from .database import engine, Base
from .logging import setup_logging
from .api import router as api_router

# Create tables
Base.metadata.create_all(bind=engine)

# Setup logging
setup_logging()

# Create FastAPI app
app = FastAPI(
    title="Analytics RBAC Tool",
    description="Role-Based Access Control management for ClickHouse and Superset",
    version="1.0.0",
    docs_url="/api/docs",
    redoc_url="/api/redoc",
)

# CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.CORS_ORIGINS,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Include API router
app.include_router(api_router, prefix="/api/v1")

# Mount static files
app.mount("/", StaticFiles(directory="src/frontend", html=True), name="static")

@app.get("/health")
async def health_check():
    return {"status": "healthy", "version": "1.0.0"}
```

### 4. src/backend/app/config.py
```python
from pydantic_settings import BaseSettings
from typing import List

class Settings(BaseSettings):
    # Application
    APP_NAME: str = "Analytics RBAC Tool"
    APP_VERSION: str = "1.0.0"
    DEBUG: bool = False
    
    # Database
    DATABASE_PATH: str = "/data/rbac.db"
    DATABASE_URL: str = f"sqlite:///{DATABASE_PATH}"
    
    # Security
    SECRET_KEY: str
    JWT_SECRET_KEY: str
    JWT_ALGORITHM: str = "HS256"
    JWT_ACCESS_TOKEN_EXPIRE_MINUTES: int = 30
    
    # Default admin
    DEFAULT_ADMIN_USERNAME: str = "admin"
    DEFAULT_ADMIN_PASSWORD: str = "admin"
    
    # CORS
    CORS_ORIGINS: List[str] = ["http://localhost:8080"]
    
    # Logging
    LOG_LEVEL: str = "INFO"
    
    # ClickHouse defaults
    CLICKHOUSE_DEFAULT_PORT: int = 8123
    CLICKHOUSE_DEFAULT_USER: str = "default"
    
    # Superset defaults
    SUPERSET_DEFAULT_PORT: int = 8088
    
    class Config:
        env_file = ".env"

settings = Settings()
```

### 5. src/backend/models/user.py
```python
from sqlalchemy import Column, Integer, String, Boolean, DateTime
from sqlalchemy.sql import func
from .base import Base

class User(Base):
    __tablename__ = "users"
    
    id = Column(Integer, primary_key=True, index=True)
    username = Column(String(50), unique=True, index=True, nullable=False)
    password_hash = Column(String(255), nullable=False)
    email = Column(String(100))
    is_active = Column(Boolean, default=True)
    is_superuser = Column(Boolean, default=False)
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), onupdate=func.now())
    last_login = Column(DateTime(timezone=True))
```

### 6. src/frontend/index.html
```html
<!DOCTYPE html>
<html lang="en">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>Analytics RBAC Tool</title>
    <link rel="stylesheet" href="/css/base.css">
    <link rel="stylesheet" href="/css/layout.css">
    <link rel="stylesheet" href="/css/components.css">
    <link rel="icon" href="/assets/images/logo.svg" type="image/svg+xml">
</head>
<body>
    <div id="app">
        <!-- App will be rendered here -->
        <div class="loading-container">
            <div class="loading-spinner"></div>
            <p>Loading Analytics RBAC Tool...</p>
        </div>
    </div>
    
    <script type="module" src="/js/app.js"></script>
</body>
</html>
```

### 7. src/frontend/js/app.js
```javascript
import { ApiClient } from './api.js';
import { AuthManager } from './auth.js';
import { Router } from './router.js';
import { Store } from './store.js';

class AnalyticsRbacApp {
    constructor() {
        this.api = new ApiClient('/api/v1');
        this.auth = new AuthManager(this.api);
        this.store = new Store();
        this.router = new Router(this);
        
        this.init();
    }
    
    async init() {
        // Check authentication
        const isAuthenticated = await this.auth.checkAuth();
        
        if (!isAuthenticated && window.location.pathname !== '/login') {
            this.router.navigate('/login');
            return;
        }
        
        // Load initial data
        await this.loadInitialData();
        
        // Start router
        this.router.start();
    }
    
    async loadInitialData() {
        try {
            const [user, connections] = await Promise.all([
                this.api.get('/auth/me'),
                this.api.get('/connections')
            ]);
            
            this.store.setUser(user.data);
            this.store.setConnections(connections.data.connections);
        } catch (error) {
            console.error('Failed to load initial data:', error);
        }
    }
}

// Start application when DOM is loaded
document.addEventListener('DOMContentLoaded', () => {
    window.app = new AnalyticsRbacApp();
});
```

## Implementation Order

1. **Backend Core** (`src/backend/app/`)
   - Configuration system
   - Database models and connection
   - Basic FastAPI setup

2. **Authentication System** (`src/backend/api/auth.py`, `src/backend/services/auth_service.py`)
   - User model and CRUD
   - JWT authentication
   - Password hashing

3. **Connection Management** (`src/backend/api/connections.py`)
   - Connection model and CRUD
   - Connection testing
   - Docker socket integration

4. **ClickHouse Integration** (`src/backend/services/clickhouse_service.py`)
   - ClickHouse client
   - User/Role management
   - Permission management

5. **Superset Integration** (`src/backend/services/superset_service.py`)
   - Superset API client
   - Role and permission management

6. **Frontend Core** (`src/frontend/js/`)
   - API client
   - Authentication handling
   - Basic routing

7. **UI Components** (`src/frontend/js/components/`)
   - Header, sidebar, tables, forms
   - Modal dialogs and notifications

8. **Pages** (`src/frontend/js/pages/`)
   - Login page
   - Dashboard
   - Connection management
   - RBAC management pages

9. **Docker Configuration** (`docker/`)
   - Dockerfile
   - Nginx configuration
   - Entrypoint script

10. **Testing** (`tests/`)
    - API tests
    - Service tests
    - Integration tests

## Next Steps

This project structure provides a solid foundation for implementing the Analytics RBAC Tool. The next phase should be implementation in Code mode, starting with:

1. Backend core with FastAPI
2. Database models and migrations
3. Authentication system
4. Connection management
5. ClickHouse and Superset integration services

Each component has been designed to be modular and testable, following best practices for Python and JavaScript development.