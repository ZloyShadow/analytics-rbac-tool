# Analytics IAM Manager

A web-based utility for managing user credentials and permissions in ClickHouse and Apache Superset analytics tools.

## Features

- **WebUI Interface**: Modern, responsive web interface for managing users and permissions
- **ClickHouse Integration**: 
  - Create/delete users
  - Grant/revoke privileges (SELECT, INSERT, UPDATE, DELETE, ALL)
  - Column-level access control
  - Row-level security policies
  - Settings profiles management
- **Superset Integration**:
  - Create/delete users
  - Role management
  - Dataset access control
  - Dashboard and chart permissions
  - Row-Level Security (RLS) rules
- **IAM Integration**:
  - SAML support for enterprise identity providers
  - SCIM support for automated user provisioning
  - Bulk user synchronization
- **Docker Socket Support**: Connect to analytics tools running in the same Docker network
- **SQLite Storage**: All configuration stored in SQLite database (no env files needed)
- **Authentication**: Built-in login system with default admin/admin credentials

## Quick Start

### Using Docker Compose

```bash
cd docker
docker-compose up -d
```

Access the WebUI at `http://localhost:5000`

Default credentials:
- Username: `admin`
- Password: `admin`

### With Test Services

To start with test ClickHouse and Superset instances:

```bash
cd docker
docker-compose --profile with-clickhouse --profile with-superset up -d
```

### Manual Build

```bash
# Build the Docker image
docker build -f docker/Dockerfile -t analytics-iam-manager .

# Run the container
docker run -d \
  -p 5000:5000 \
  -v iam-data:/data \
  -e SECRET_KEY=your-secret-key \
  --name analytics-iam-manager \
  analytics-iam-manager
```

## Configuration

### Adding ClickHouse Connection

1. Navigate to ClickHouse section
2. Click "Add Connection"
3. Fill in connection details:
   - Name: Friendly name for the connection
   - Host: ClickHouse server hostname or IP
   - Port: Default 8443 for secure, 8123 for HTTP
   - Username/Password: Admin credentials for ClickHouse
   - Secure: Enable for HTTPS
   - Use Docker Socket: Enable if connecting via Docker network

### Adding Superset Connection

1. Navigate to Superset section
2. Click "Add Connection"
3. Fill in connection details:
   - Name: Friendly name
   - Base URL: Superset API URL (e.g., http://superset:8088)
   - Username/Password: Superset admin credentials

### IAM Configuration

For SAML:
```json
{
  "idp_metadata_url": "https://your-idp.com/metadata",
  "sp_entity_id": "analytics-iam-manager",
  "assertion_consumer_service_url": "https://your-app.com/saml/acs"
}
```

For SCIM:
```json
{
  "base_url": "https://your-idp.com/scim/v2",
  "token": "your-scim-token"
}
```

## API Endpoints

### Authentication
- `POST /login` - User login
- `GET /logout` - User logout

### ClickHouse
- `GET /api/clickhouse/connections` - List connections
- `POST /api/clickhouse/connections` - Create connection
- `DELETE /api/clickhouse/connections/<id>` - Delete connection
- `GET /api/clickhouse/users?connection_id=<id>` - List users
- `POST /api/clickhouse/users` - Create user
- `DELETE /api/clickhouse/users/<username>` - Delete user
- `GET /api/clickhouse/permissions?connection_id=<id>&username=<name>` - Get permissions
- `POST /api/clickhouse/permissions` - Set permissions

### Superset
- `GET /api/superset/connections` - List connections
- `POST /api/superset/connections` - Create connection
- `DELETE /api/superset/connections/<id>` - Delete connection
- `GET /api/superset/users?connection_id=<id>` - List users
- `POST /api/superset/users` - Create user
- `DELETE /api/superset/users/<id>` - Delete user
- `GET /api/superset/permissions?connection_id=<id>&user_id=<id>` - Get permissions
- `POST /api/superset/permissions` - Set permissions

### IAM
- `GET /api/iam/config` - Get IAM configuration
- `POST /api/iam/config` - Save IAM configuration
- `POST /api/iam/sync` - Sync users from IAM provider

## Permission Management

### ClickHouse Permissions

Granular control over:
- **Table-level**: GRANT SELECT ON database.table TO user
- **Column-level**: GRANT SELECT(column1, column2) ON database.table TO user
- **Row-level**: CREATE ROW POLICY policy_name ON database.table FOR user USING condition
- **Settings**: ALTER USER user SETTINGS max_execution_time = 60

### Superset Permissions

Control over:
- **Roles**: Admin, Alpha, Gamma, Public
- **Datasets**: Access to specific datasets
- **Dashboards**: View/edit permissions
- **Charts**: Individual chart access
- **RLS Rules**: Row-level security filters per dataset

## Security Considerations

1. **Change Default Credentials**: Immediately change admin/admin after first login
2. **Use Strong SECRET_KEY**: Generate a random secret key for production
3. **Enable HTTPS**: Use reverse proxy (nginx) with SSL/TLS
4. **Network Isolation**: Keep the service on internal network when possible
5. **Audit Logs**: Implement logging for compliance requirements

## Development

### Project Structure

```
analytics-iam-manager/
├── backend/
│   ├── app.py              # Main Flask application
│   └── requirements.txt    # Python dependencies
├── templates/
│   ├── login.html          # Login page
│   └── dashboard.html      # Main dashboard
├── static/
│   ├── css/
│   │   └── style.css       # Styles
│   └── js/
│       ├── login.js        # Login page scripts
│       └── dashboard.js    # Dashboard scripts
└── docker/
    ├── Dockerfile          # Docker image definition
    └── docker-compose.yml  # Docker Compose configuration
```

### Running Locally

```bash
cd backend
pip install -r requirements.txt
python app.py
```

Access at `http://localhost:5000`

## Troubleshooting

### Connection Issues

1. Verify network connectivity between containers
2. Check firewall rules
3. Ensure correct credentials
4. For Docker socket connections, verify socket path

### Permission Errors

1. Ensure admin user has sufficient privileges
2. Check ClickHouse user_profiles configuration
3. Verify Superset ROLE_ADMIN setting

## License

MIT License

## Contributing

Contributions welcome! Please submit pull requests or open issues for bugs and feature requests.
