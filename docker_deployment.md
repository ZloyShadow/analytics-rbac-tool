# Analytics RBAC Tool - Docker Containerization & Deployment

## Overview
This document describes the Docker containerization strategy and deployment options for the Analytics RBAC Tool. The tool is packaged as a single Docker container with all dependencies included.

## Container Architecture

### Single Container Design
```
┌─────────────────────────────────────────────────────┐
│  Analytics RBAC Tool Container                      │
│                                                     │
│  ┌─────────────┐  ┌─────────────┐  ┌─────────────┐ │
│  │   Nginx     │  │   FastAPI   │  │   Static    │ │
│  │  (Reverse   │  │  (Python    │  │   Files     │ │
│  │   Proxy)    │  │   Backend)  │  │  (Frontend) │ │
│  └─────────────┘  └─────────────┘  └─────────────┘ │
│                                                     │
│  ┌─────────────────────────────────────────────┐   │
│  │            SQLite Database                  │   │
│  │            (Volume Mount)                   │   │
│  └─────────────────────────────────────────────┘   │
│                                                     │
└─────────────────────────────────────────────────────┘
```

## Dockerfile

### Multi-Stage Dockerfile
```dockerfile
# Stage 1: Frontend Build
FROM node:18-alpine AS frontend-builder

WORKDIR /app/frontend

# Copy package files
COPY src/frontend/package*.json ./

# Install dependencies
RUN npm ci --only=production

# Copy frontend source
COPY src/frontend/ .

# Build frontend (if needed) or just copy static files
RUN mkdir -p /app/dist && cp -r . /app/dist/

# Stage 2: Python Dependencies
FROM python:3.11-slim AS python-deps

WORKDIR /app

# Install system dependencies
RUN apt-get update && apt-get install -y \
    gcc \
    g++ \
    && rm -rf /var/lib/apt/lists/*

# Copy requirements
COPY requirements.txt .

# Install Python dependencies
RUN pip install --no-cache-dir -r requirements.txt

# Stage 3: Final Image
FROM python:3.11-slim

WORKDIR /app

# Install runtime dependencies
RUN apt-get update && apt-get install -y \
    nginx \
    sqlite3 \
    curl \
    && rm -rf /var/lib/apt/lists/*

# Copy Python dependencies
COPY --from=python-deps /usr/local/lib/python3.11/site-packages /usr/local/lib/python3.11/site-packages
COPY --from=python-deps /usr/local/bin /usr/local/bin

# Copy application code
COPY src/backend ./src/backend
COPY --from=frontend-builder /app/dist ./src/frontend

# Copy configuration files
COPY docker/nginx.conf /etc/nginx/nginx.conf
COPY docker/entrypoint.sh /entrypoint.sh
COPY docker/supervisord.conf /etc/supervisor/supervisord.conf

# Create necessary directories
RUN mkdir -p /var/log/nginx /var/log/supervisor /data \
    && chmod +x /entrypoint.sh

# Create non-root user
RUN useradd -r -s /bin/false appuser \
    && chown -R appuser:appuser /app /data /var/log

# Switch to non-root user
USER appuser

# Expose ports
EXPOSE 8080

# Health check
HEALTHCHECK --interval=30s --timeout=3s --start-period=5s --retries=3 \
    CMD curl -f http://localhost:8080/api/v1/health || exit 1

# Entrypoint
ENTRYPOINT ["/entrypoint.sh"]
CMD ["supervisord", "-c", "/etc/supervisor/supervisord.conf"]
```

## Docker Compose Configuration

### docker-compose.yml
```yaml
version: '3.8'

services:
  analytics-rbac-tool:
    build:
      context: .
      dockerfile: docker/Dockerfile
    container_name: analytics-rbac-tool
    ports:
      - "8080:8080"
    volumes:
      # Persistent database storage
      - rbac_data:/data
      # Docker socket for container mode connections
      - /var/run/docker.sock:/var/run/docker.sock:ro
      # Custom configuration (optional)
      - ./config:/app/config:ro
    environment:
      - APP_ENV=production
      - DATABASE_PATH=/data/rbac.db
      - SECRET_KEY=${SECRET_KEY:-default-secret-change-in-production}
      - JWT_SECRET_KEY=${JWT_SECRET_KEY:-default-jwt-secret}
      - LOG_LEVEL=INFO
      - DEFAULT_ADMIN_USERNAME=admin
      - DEFAULT_ADMIN_PASSWORD=admin
    restart: unless-stopped
    networks:
      - rbac-network
    healthcheck:
      test: ["CMD", "curl", "-f", "http://localhost:8080/api/v1/health"]
      interval: 30s
      timeout: 10s
      retries: 3
      start_period: 40s

  # Optional: PostgreSQL for production (instead of SQLite)
  postgres:
    image: postgres:15-alpine
    container_name: rbac-postgres
    environment:
      - POSTGRES_DB=rbac_tool
      - POSTGRES_USER=rbac_user
      - POSTGRES_PASSWORD=${POSTGRES_PASSWORD:-change-me}
    volumes:
      - postgres_data:/var/lib/postgresql/data
    networks:
      - rbac-network
    restart: unless-stopped

volumes:
  rbac_data:
    driver: local
  postgres_data:
    driver: local

networks:
  rbac-network:
    driver: bridge
```

### docker-compose.dev.yml (Development)
```yaml
version: '3.8'

services:
  analytics-rbac-tool:
    build:
      context: .
      dockerfile: docker/Dockerfile.dev
    container_name: analytics-rbac-tool-dev
    ports:
      - "8080:8080"
      - "5678:5678"  # Debug port
    volumes:
      - ./src/backend:/app/src/backend
      - ./src/frontend:/app/src/frontend
      - ./tests:/app/tests
      - rbac_dev_data:/data
      - /var/run/docker.sock:/var/run/docker.sock:ro
    environment:
      - APP_ENV=development
      - DATABASE_PATH=/data/rbac_dev.db
      - DEBUG=true
      - RELOAD=true
      - LOG_LEVEL=DEBUG
    command: ["uvicorn", "src.backend.app.main:app", "--host", "0.0.0.0", "--port", "8000", "--reload"]
    networks:
      - rbac-dev-network

  # Test ClickHouse instance
  clickhouse-test:
    image: clickhouse/clickhouse-server:latest
    container_name: clickhouse-test
    ports:
      - "8123:8123"
      - "9000:9000"
    environment:
      - CLICKHOUSE_DB=test
      - CLICKHOUSE_USER=admin
      - CLICKHOUSE_PASSWORD=admin
    volumes:
      - clickhouse_data:/var/lib/clickhouse
    networks:
      - rbac-dev-network

  # Test Superset instance
  superset-test:
    image: apache/superset:latest
    container_name: superset-test
    ports:
      - "8088:8088"
    environment:
      - SUPERSET_SECRET_KEY=test-secret-key
      - FLASK_APP=superset.app:create_app()
    volumes:
      - superset_data:/app/superset_home
    networks:
      - rbac-dev-network
    depends_on:
      - superset-db

  superset-db:
    image: postgres:15-alpine
    container_name: superset-db
    environment:
      - POSTGRES_DB=superset
      - POSTGRES_USER=superset
      - POSTGRES_PASSWORD=superset
    volumes:
      - superset_db_data:/var/lib/postgresql/data
    networks:
      - rbac-dev-network

volumes:
  rbac_dev_data:
  clickhouse_data:
  superset_data:
  superset_db_data:

networks:
  rbac-dev-network:
    driver: bridge
```

## Configuration Files

### Nginx Configuration (nginx.conf)
```nginx
worker_processes auto;
pid /tmp/nginx.pid;

events {
    worker_connections 1024;
}

http {
    include /etc/nginx/mime.types;
    default_type application/octet-stream;

    # Logging
    access_log /var/log/nginx/access.log;
    error_log /var/log/nginx/error.log;

    # Basic settings
    sendfile on;
    tcp_nopush on;
    tcp_nodelay on;
    keepalive_timeout 65;
    types_hash_max_size 2048;
    client_max_body_size 10M;

    # Gzip compression
    gzip on;
    gzip_vary on;
    gzip_min_length 1024;
    gzip_types text/plain text/css text/xml text/javascript application/json application/javascript application/xml+rss application/atom+xml;

    # Security headers
    add_header X-Frame-Options SAMEORIGIN;
    add_header X-Content-Type-Options nosniff;
    add_header X-XSS-Protection "1; mode=block";

    # Upstream for FastAPI
    upstream fastapi {
        server 127.0.0.1:8000;
    }

    # Main server block
    server {
        listen 8080;
        server_name _;
        root /app/src/frontend;

        # Frontend static files
        location / {
            try_files $uri $uri/ /index.html;
            expires 1h;
            add_header Cache-Control "public, immutable";
        }

        # API proxy
        location /api/ {
            proxy_pass http://fastapi;
            proxy_set_header Host $host;
            proxy_set_header X-Real-IP $remote_addr;
            proxy_set_header X-Forwarded-For $proxy_add_x_forwarded_for;
            proxy_set_header X-Forwarded-Proto $scheme;
            
            # Timeouts
            proxy_connect_timeout 60s;
            proxy_send_timeout 60s;
            proxy_read_timeout 60s;
        }

        # Health check endpoint
        location /health {
            access_log off;
            return 200 "healthy\n";
            add_header Content-Type text/plain;
        }

        # Static assets
        location ~* \.(js|css|png|jpg|jpeg|gif|ico|svg|woff|woff2|ttf|eot)$ {
            expires 1y;
            add_header Cache-Control "public, immutable";
        }
    }
}
```

### Entrypoint Script (entrypoint.sh)
```bash
#!/bin/bash
set -e

# Function to initialize database
init_database() {
    local db_path="${DATABASE_PATH:-/data/rbac.db}"
    
    if [ ! -f "$db_path" ]; then
        echo "Initializing database at $db_path..."
        
        # Create directory if it doesn't exist
        mkdir -p "$(dirname "$db_path")"
        
        # Initialize database using Python script
        python /app/src/backend/scripts/init_db.py \
            --database "$db_path" \
            --admin-username "${DEFAULT_ADMIN_USERNAME:-admin}" \
            --admin-password "${DEFAULT_ADMIN_PASSWORD:-admin}"
        
        echo "Database initialized successfully."
    else
        echo "Database already exists at $db_path"
    fi
}

# Function to wait for database
wait_for_database() {
    local db_path="${DATABASE_PATH:-/data/rbac.db}"
    local max_attempts=30
    local attempt=1
    
    while [ $attempt -le $max_attempts ]; do
        if [ -f "$db_path" ] && sqlite3 "$db_path" "SELECT 1;" >/dev/null 2>&1; then
            echo "Database is ready."
            return 0
        fi
        
        echo "Waiting for database... (attempt $attempt/$max_attempts)"
        sleep 2
        attempt=$((attempt + 1))
    done
    
    echo "Database not ready after $max_attempts attempts."
    return 1
}

# Function to apply migrations
apply_migrations() {
    local db_path="${DATABASE_PATH:-/data/rbac.db}"
    
    if [ -f "/app/src/backend/scripts/migrate.py" ]; then
        echo "Applying database migrations..."
        python /app/src/backend/scripts/migrate.py --database "$db_path"
    fi
}

# Main execution
main() {
    echo "Starting Analytics RBAC Tool..."
    
    # Set environment variables
    export DATABASE_PATH="${DATABASE_PATH:-/data/rbac.db}"
    
    # Initialize database
    init_database
    
    # Wait for database to be ready
    wait_for_database || exit 1
    
    # Apply migrations
    apply_migrations
    
    # Start services via supervisord
    echo "Starting services..."
    exec "$@"
}

# Run main function
main "$@"
```

### Supervisor Configuration (supervisord.conf)
```ini
[supervisord]
nodaemon=true
logfile=/var/log/supervisor/supervisord.log
pidfile=/tmp/supervisord.pid
childlogdir=/var/log/supervisor

[program:nginx]
command=nginx -g "daemon off;"
autostart=true
autorestart=true
startretries=3
stdout_logfile=/dev/stdout
stdout_logfile_maxbytes=0
stderr_logfile=/dev/stderr
stderr_logfile_maxbytes=0

[program:fastapi]
command=uvicorn src.backend.app.main:app --host 0.0.0.0 --port 8000 --workers 2
directory=/app
autostart=true
autorestart=true
startretries=3
environment=PYTHONPATH="/app",DATABASE_PATH="%(ENV_DATABASE_PATH)s"
stdout_logfile=/dev/stdout
stdout_logfile_maxbytes=0
stderr_logfile=/dev/stderr
stderr_logfile_maxbytes=0

[program:health-check]
command=python /app/src/backend/scripts/health_check.py
autostart=true
autorestart=true
startretries=3
stdout_logfile=/dev/stdout
stdout_logfile_maxbytes=0
stderr_logfile=/dev/stderr
stderr_logfile_maxbytes=0
```

## Deployment Strategies

### 1. Single Container Deployment
```bash
# Build and run
docker build -t analytics-rbac-tool:latest .
docker run -d \
  --name analytics-rbac-tool \
  -p 8080:8080 \
  -v rbac_data:/data \
  -v /var/run/docker.sock:/var/run/docker.sock:ro \
  -e SECRET_KEY=$(openssl rand -hex 32) \
  analytics-rbac-tool:latest
```

### 2. Docker Compose Deployment
```bash
# Create .env file
cat > .env << EOF
SECRET_KEY=$(openssl rand -hex 32)
JWT_SECRET_KEY=$(openssl rand -hex 32)
POSTGRES_PASSWORD=$(openssl rand -hex 16)
EOF

# Start with Docker Compose
docker-compose up -d

# View logs
docker-compose logs -f
```

### 3. Kubernetes Deployment
```yaml
# kubernetes/deployment.yaml
apiVersion: apps/v1
kind: Deployment
metadata:
  name: analytics-rbac-tool
spec:
  replicas: 2
  selector:
    matchLabels:
      app: analytics-rbac-tool
  template:
    metadata:
      labels:
        app: analytics-rbac-tool
    spec:
      containers:
      - name: analytics-rbac-tool
        image: analytics-rbac-tool:latest
        ports:
        - containerPort: 8080
        env:
        - name: DATABASE_PATH
          value: "/data/rbac.db"
        - name: SECRET_KEY
          valueFrom:
            secretKeyRef:
              name: rbac-secrets
              key: secret-key
        volumeMounts:
        - name: data-volume
          mountPath: /data
        - name: docker-socket
          mountPath: /var/run/docker.sock
          readOnly: true
        resources:
          requests:
            memory: "256Mi"
            cpu: "250m"
          limits:
            memory: "512Mi"
            cpu: "500m"
        livenessProbe:
          httpGet:
            path: /api/v1/health
            port: 8080
          initialDelaySeconds: 30
          periodSeconds: 10
        readinessProbe:
          httpGet:
            path: /api/v1/health
            port: 8080
          initialDelaySeconds: 5
          periodSeconds: 5
      volumes:
      - name: data-volume
        persistentVolumeClaim:
          claimName: rbac-data-pvc
      - name: docker-socket
        hostPath:
          path: /var/run/docker.sock
```

## Network Configuration

### Connection Modes
1. **External Network Mode**: Connect to ClickHouse/Superset via network
2. **Docker Socket Mode**: Connect to containers via Docker socket

### Docker Socket Access
```yaml
# Grant Docker socket access
volumes:
  - /var/run/docker.sock:/var/run/docker.sock:ro

# Required capabilities
capabilities:
  - SYS_ADMIN  # For Docker operations
```

## Security Considerations

### 1. Container Security
- Run as non-root user
- Read-only root filesystem where possible
- No privileged mode
- Resource limits
- Security context constraints

### 2. Secret Management
```bash
# Docker secrets
echo "my-secret-password" | docker secret create db_password -

# Kubernetes secrets
kubectl create secret generic rbac-secrets \
  --from-literal=secret-key=$(openssl rand -hex 32) \
  --from-literal=jwt-secret=$(openssl rand -hex 32)
```

### 3. Network Security
- Internal networks for service communication
- TLS termination at ingress
- Network policies to restrict traffic

## Monitoring & Logging

### 1. Logging Configuration
```python
# Logging configuration in Python
import logging
import json_log_formatter

formatter = json_log_formatter.JSONFormatter()

handler = logging.StreamHandler()
handler.setFormatter(formatter)

logger = logging.getLogger()
logger.addHandler(handler)
logger.setLevel(logging.INFO)
```

### 2. Metrics Endpoint
```python
# Prometheus metrics endpoint
from prometheus_client import generate_latest, Counter, Histogram

REQUEST_COUNT = Counter('http_requests_total', 'Total HTTP requests')
REQUEST_LATENCY = Histogram('http_request_duration_seconds', 'HTTP request latency')

@app.get("/metrics")
async def metrics():
    return Response(generate_latest(), media_type="text/plain")
```

## Backup & Recovery

### 1. Database Backup
```bash
# Backup script
#!/bin/bash
BACKUP_DIR="/backups"
DB_PATH="/data/rbac.db"
TIMESTAMP=$(date +%Y%m%d_%H%M%S)

sqlite3 "$DB_PATH" ".backup '$BACKUP_DIR/rbac_backup_$TIMESTAMP.db'"
```

### 2. Docker Volume Backup
```bash
# Backup Docker volume
docker run --rm -v rbac_data:/source -v $(pwd)/backups:/backup alpine \
  tar czf /backup/rbac_data_$(date +%Y%m%d).tar.gz -C /source .
```

## Performance Tuning

### 1. Resource Limits
```yaml
# Docker Compose resource limits
services:
  analytics-rbac-tool:
    deploy:
      resources:
        limits:
          cpus: '1'
          memory: 1G
        reservations:
          cpus: '0.5'
          memory: 512M
```

### 2. Database Optimization
```sql
-- SQLite optimizations
PRAGMA journal_mode = WAL;
PRAGMA synchronous = NORMAL;
PRAGMA cache_size = -2000; -- 2MB cache
```

## Development Workflow

### 1. Local Development
```bash
# Start development environment
docker-compose -f docker-compose.yml -f docker-compose.dev.yml up

# Run tests
docker-compose exec analytics-rbac-tool pytest

# Access logs
docker-compose logs -f analytics-rbac-tool
```

### 2. CI/CD Pipeline
```yaml
# GitHub Actions example
name: Build and Deploy

on:
  push:
    branches: [ main ]

jobs:
  build:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v3
      
      - name: Build Docker image
        run: docker build -t analytics-rbac-tool:${{ github.sha }} .
      
      - name: Run tests
        run: docker run --rm analytics-rbac-tool:${{ github.sha }} pytest
      
      - name: Push to registry
        run: |
          docker tag analytics-rbac-tool:${{ github.sha }} myregistry/analytics-rbac-tool:latest
          docker push myregistry/analytics-rbac-tool:latest
```

This Docker deployment plan provides a robust, scalable, and secure containerization strategy for the Analytics RBAC Tool, supporting both development and production environments.