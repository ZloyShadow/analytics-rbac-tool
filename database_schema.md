# Analytics RBAC Tool - Database Schema Design

## Overview
This document describes the SQLite database schema for the Analytics RBAC Tool. The database stores configuration, user data, connection details, audit logs, and role templates.

## Database Schema Diagram

```mermaid
erDiagram
    users ||--o{ audit_logs : creates
    users ||--o{ connections : creates
    users ||--o{ iam_configurations : creates
    connections ||--o{ clickhouse_roles : "manages via"
    connections ||--o{ superset_roles : "manages via"
    iam_configurations ||--o{ iam_users : "synchronizes"
    iam_configurations ||--o{ provisioning_tasks : "triggers"
    
    users {
        integer id PK "Primary Key"
        string username "Unique username"
        string password_hash "BCrypt hash"
        string email "Optional email"
        boolean is_active "Account status"
        boolean is_superuser "Admin privileges"
        datetime created_at "Creation timestamp"
        datetime updated_at "Last update"
        datetime last_login "Last login time"
    }
    
    connections {
        integer id PK "Primary Key"
        string name "Connection name"
        string type "clickhouse or superset"
        string host "Hostname or IP"
        integer port "Port number"
        string username "Connection username"
        string password_encrypted "Encrypted password"
        string database "Database name (optional)"
        boolean use_ssl "SSL enabled"
        string connection_mode "external or docker"
        string docker_socket "Docker socket path"
        integer created_by FK "User ID"
        datetime created_at "Creation timestamp"
        datetime updated_at "Last update"
        boolean is_active "Connection status"
    }
    
    clickhouse_roles {
        integer id PK "Primary Key"
        string role_name "Role name in ClickHouse"
        string description "Role description"
        integer connection_id FK "Connection ID"
        json permissions "JSON permissions structure"
        json settings "JSON settings structure"
        datetime created_at "Creation timestamp"
        datetime updated_at "Last update"
        integer created_by FK "User ID"
    }
    
    superset_roles {
        integer id PK "Primary Key"
        string role_name "Role name in Superset"
        string description "Role description"
        integer connection_id FK "Connection ID"
        json permissions "JSON permissions structure"
        datetime created_at "Creation timestamp"
        datetime updated_at "Last update"
        integer created_by FK "User ID"
    }
    
    role_templates {
        integer id PK "Primary Key"
        string template_name "Template name"
        string system_type "clickhouse or superset"
        string template_type "basic, advanced, custom"
        json permissions "Default permissions JSON"
        json settings "Default settings JSON"
        string description "Template description"
        datetime created_at "Creation timestamp"
        datetime updated_at "Last update"
    }
    
    audit_logs {
        integer id PK "Primary Key"
        integer user_id FK "User ID"
        string action_type "create, update, delete, grant, revoke"
        string resource_type "user, role, connection, etc."
        integer resource_id "Resource ID"
        json old_value "Previous value (JSON)"
        json new_value "New value (JSON)"
        string ip_address "User IP address"
        string user_agent "Browser user agent"
        datetime created_at "Action timestamp"
    }
    
    system_config {
        integer id PK "Primary Key"
        string config_key "Configuration key"
        string config_value "Configuration value"
        string config_type "string, integer, boolean, json"
        string description "Config description"
        datetime created_at "Creation timestamp"
        datetime updated_at "Last update"
    }
    
    iam_configurations {
        integer id PK "Primary Key"
        string name "Configuration name"
        string iam_type "saml or scim"
        string endpoint_url "IAM endpoint URL"
        string entity_id "SAML Entity ID"
        string metadata_url "SAML metadata URL"
        string client_id "SCIM client ID"
        string client_secret_encrypted "Encrypted client secret"
        string tenant_id "Tenant/organization ID"
        json mapping_rules "User attribute mapping"
        boolean is_active "Configuration status"
        integer sync_interval_minutes "Sync interval"
        datetime last_sync "Last synchronization"
        integer created_by FK "User ID"
        datetime created_at "Creation timestamp"
        datetime updated_at "Last update"
    }
    
    iam_users {
        integer id PK "Primary Key"
        integer iam_config_id FK "IAM Configuration ID"
        string external_id "External user ID"
        string username "Username"
        string email "Email address"
        string first_name "First name"
        string last_name "Last name"
        json attributes "Additional attributes"
        boolean is_active "User active status"
        datetime last_sync "Last synchronization"
        datetime created_at "Creation timestamp"
        datetime updated_at "Last update"
        UNIQUE(iam_config_id, external_id)
    }
    
    provisioning_tasks {
        integer id PK "Primary Key"
        integer iam_config_id FK "IAM Configuration ID"
        string task_type "sync_users or provision_users"
        string status "pending, running, completed, failed"
        json parameters "Task parameters"
        json result "Task result"
        integer total_items "Total items to process"
        integer processed_items "Processed items"
        integer created_by FK "User ID"
        datetime created_at "Creation timestamp"
        datetime started_at "Start time"
        datetime completed_at "Completion time"
        string error_message "Error details"
    }
```

## Detailed Table Definitions

### 1. Users Table
Stores tool administrator accounts (initially single admin, extensible for multi-user).

```sql
CREATE TABLE users (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    username VARCHAR(50) UNIQUE NOT NULL,
    password_hash VARCHAR(255) NOT NULL,
    email VARCHAR(100),
    is_active BOOLEAN DEFAULT 1,
    is_superuser BOOLEAN DEFAULT 0,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    last_login TIMESTAMP,
    CONSTRAINT chk_username_length CHECK (LENGTH(username) >= 3),
    CONSTRAINT chk_email_format CHECK (email IS NULL OR email LIKE '%@%.%')
);

CREATE TRIGGER update_users_timestamp 
AFTER UPDATE ON users 
BEGIN
    UPDATE users SET updated_at = CURRENT_TIMESTAMP WHERE id = NEW.id;
END;
```

### 2. Connections Table
Stores connection configurations for ClickHouse and Superset instances.

```sql
CREATE TABLE connections (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    name VARCHAR(100) NOT NULL,
    type VARCHAR(20) NOT NULL CHECK (type IN ('clickhouse', 'superset')),
    host VARCHAR(255) NOT NULL,
    port INTEGER NOT NULL,
    username VARCHAR(100) NOT NULL,
    password_encrypted TEXT NOT NULL,
    database VARCHAR(100),
    use_ssl BOOLEAN DEFAULT 0,
    connection_mode VARCHAR(20) DEFAULT 'external' CHECK (connection_mode IN ('external', 'docker')),
    docker_socket VARCHAR(255),
    created_by INTEGER NOT NULL,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    is_active BOOLEAN DEFAULT 1,
    FOREIGN KEY (created_by) REFERENCES users(id) ON DELETE CASCADE,
    CONSTRAINT chk_port_range CHECK (port > 0 AND port < 65536),
    CONSTRAINT chk_host_not_empty CHECK (LENGTH(host) > 0)
);

CREATE TRIGGER update_connections_timestamp 
AFTER UPDATE ON connections 
BEGIN
    UPDATE connections SET updated_at = CURRENT_TIMESTAMP WHERE id = NEW.id;
END;
```

### 3. ClickHouse Roles Table
Stores ClickHouse role definitions and permissions.

```sql
CREATE TABLE clickhouse_roles (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    role_name VARCHAR(100) NOT NULL,
    description TEXT,
    connection_id INTEGER NOT NULL,
    permissions JSON NOT NULL,
    settings JSON,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    created_by INTEGER NOT NULL,
    FOREIGN KEY (connection_id) REFERENCES connections(id) ON DELETE CASCADE,
    FOREIGN KEY (created_by) REFERENCES users(id) ON DELETE CASCADE,
    UNIQUE(connection_id, role_name)
);

CREATE TRIGGER update_clickhouse_roles_timestamp 
AFTER UPDATE ON clickhouse_roles 
BEGIN
    UPDATE clickhouse_roles SET updated_at = CURRENT_TIMESTAMP WHERE id = NEW.id;
END;
```

### 4. Superset Roles Table
Stores Superset role definitions and permissions.

```sql
CREATE TABLE superset_roles (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    role_name VARCHAR(100) NOT NULL,
    description TEXT,
    connection_id INTEGER NOT NULL,
    permissions JSON NOT NULL,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    created_by INTEGER NOT NULL,
    FOREIGN KEY (connection_id) REFERENCES connections(id) ON DELETE CASCADE,
    FOREIGN KEY (created_by) REFERENCES users(id) ON DELETE CASCADE,
    UNIQUE(connection_id, role_name)
);

CREATE TRIGGER update_superset_roles_timestamp 
AFTER UPDATE ON superset_roles 
BEGIN
    UPDATE superset_roles SET updated_at = CURRENT_TIMESTAMP WHERE id = NEW.id;
END;
```

### 5. Role Templates Table
Predefined role templates for quick role creation.

```sql
CREATE TABLE role_templates (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    template_name VARCHAR(100) NOT NULL UNIQUE,
    system_type VARCHAR(20) NOT NULL CHECK (system_type IN ('clickhouse', 'superset')),
    template_type VARCHAR(20) NOT NULL CHECK (template_type IN ('basic', 'advanced', 'custom')),
    permissions JSON NOT NULL,
    settings JSON,
    description TEXT,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

CREATE TRIGGER update_role_templates_timestamp 
AFTER UPDATE ON role_templates 
BEGIN
    UPDATE role_templates SET updated_at = CURRENT_TIMESTAMP WHERE id = NEW.id;
END;
```

### 6. Audit Logs Table
Tracks all changes made through the system for accountability.

```sql
CREATE TABLE audit_logs (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    user_id INTEGER NOT NULL,
    action_type VARCHAR(50) NOT NULL CHECK (action_type IN (
        'create', 'update', 'delete', 'grant', 'revoke', 
        'login', 'logout', 'connect', 'disconnect'
    )),
    resource_type VARCHAR(50) NOT NULL CHECK (resource_type IN (
        'user', 'connection', 'clickhouse_role', 'superset_role', 
        'template', 'config', 'system'
    )),
    resource_id INTEGER,
    old_value JSON,
    new_value JSON,
    ip_address VARCHAR(45),
    user_agent TEXT,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE
);

CREATE INDEX idx_audit_logs_user_id ON audit_logs(user_id);
CREATE INDEX idx_audit_logs_created_at ON audit_logs(created_at);
CREATE INDEX idx_audit_logs_resource ON audit_logs(resource_type, resource_id);
```

### 7. System Config Table
Stores system-wide configuration settings.

```sql
CREATE TABLE system_config (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    config_key VARCHAR(100) NOT NULL UNIQUE,
    config_value TEXT NOT NULL,
    config_type VARCHAR(20) NOT NULL CHECK (config_type IN ('string', 'integer', 'boolean', 'json')),
    description TEXT,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

CREATE TRIGGER update_system_config_timestamp 
AFTER UPDATE ON system_config 
BEGIN
    UPDATE system_config SET updated_at = CURRENT_TIMESTAMP WHERE id = NEW.id;
END;
```

## JSON Schema Definitions

### ClickHouse Permissions JSON Structure
```json
{
  "database_permissions": {
    "database_name": {
      "select": true,
      "insert": false,
      "create": false,
      "drop": false,
      "alter": false
    }
  },
  "table_permissions": {
    "database_name.table_name": {
      "select": true,
      "insert": false,
      "alter": false,
      "truncate": false
    }
  },
  "row_policies": [
    {
      "database": "db_name",
      "table": "table_name",
      "filter": "user_id = currentUser()",
      "apply_to": ["select", "insert"]
    }
  ],
  "settings": {
    "max_memory_usage": 10000000000,
    "readonly": 0
  },
  "quotas": {
    "interval": "month",
    "queries": 1000,
    "errors": 10,
    "result_rows": 1000000
  }
}
```

### Superset Permissions JSON Structure
```json
{
  "model_view_permissions": {
    "datasource_access": ["database_name", "table_name"],
    "dashboard_access": ["dashboard_slug"],
    "chart_access": ["chart_id"]
  },
  "all_datasource_access": false,
  "all_database_access": false,
  "can_write": false,
  "can_export": true,
  "can_share": false,
  "can_sqllab": true,
  "can_csv": true,
  "can_excel": true,
  "can_json": true,
  "custom_permissions": [
    "menu_access_on_[menu_name]",
    "can_this_form_get",
    "can_that_form_post"
  ]
}
```

## Initial Data

### Default Admin User
```sql
INSERT INTO users (username, password_hash, is_active, is_superuser) 
VALUES ('admin', '$2b$12$YourBcryptHashHere', 1, 1);
```

### Default Role Templates
```sql
-- ClickHouse Basic Viewer
INSERT INTO role_templates (template_name, system_type, template_type, permissions, description)
VALUES (
  'clickhouse_viewer',
  'clickhouse',
  'basic',
  '{
    "database_permissions": {},
    "table_permissions": {},
    "row_policies": [],
    "settings": {"readonly": 1},
    "quotas": {}
  }',
  'Basic read-only access to ClickHouse'
);

-- Superset Analyst
INSERT INTO role_templates (template_name, system_type, template_type, permissions, description)
VALUES (
  'superset_analyst',
  'superset',
  'basic',
  '{
    "model_view_permissions": {},
    "all_datasource_access": false,
    "all_database_access": false,
    "can_write": false,
    "can_export": true,
    "can_share": false,
    "can_sqllab": true,
    "can_csv": true,
    "can_excel": true,
    "can_json": true,
    "custom_permissions": []
  }',
  'Standard analyst role for Superset'
);
```

### System Configuration
```sql
INSERT INTO system_config (config_key, config_value, config_type, description)
VALUES 
  ('session_timeout_minutes', '30', 'integer', 'Session timeout in minutes'),
  ('default_connection_timeout', '10', 'integer', 'Default connection timeout in seconds'),
  ('enable_audit_logging', 'true', 'boolean', 'Enable audit logging'),
  ('password_min_length', '8', 'integer', 'Minimum password length'),
  ('ui_theme', 'light', 'string', 'Default UI theme');
```

## Indexes for Performance

```sql
-- Additional indexes for performance
CREATE INDEX idx_users_username ON users(username);
CREATE INDEX idx_connections_type ON connections(type);
CREATE INDEX idx_connections_created_by ON connections(created_by);
CREATE INDEX idx_clickhouse_roles_connection ON clickhouse_roles(connection_id);
CREATE INDEX idx_superset_roles_connection ON superset_roles(connection_id);
CREATE INDEX idx_role_templates_system_type ON role_templates(system_type);
```

## Migration Strategy

1. **Version 1.0**: Initial schema as described above
2. **Future versions**: Use Alembic or custom migration scripts
3. **Backup**: Regular SQLite database backups
4. **Recovery**: Schema validation on startup

## Security Considerations

1. **Password Storage**: BCrypt hashing for user passwords
2. **Connection Credentials**: Encrypted storage for ClickHouse/Superset passwords
3. **Audit Trail**: Comprehensive logging of all changes
4. **Input Validation**: SQL injection prevention through parameterized queries
5. **Access Control**: Row-level security in application layer

This schema provides a robust foundation for the Analytics RBAC Tool with extensibility for future features.