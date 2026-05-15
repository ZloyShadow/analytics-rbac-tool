# Analytics RBAC Tool

A web-based utility for managing Role-Based Access Control (RBAC) in ClickHouse and Apache Superset analytics platforms.

## Features

- **Unified RBAC Management**: Manage users, roles, and permissions across ClickHouse and Superset
- **Web UI**: Intuitive interface for configuration and management
- **Flexible Connections**: Connect via external network or Docker socket
- **Role Templates**: Predefined and customizable role templates
- **Audit Logging**: Comprehensive audit trail of all changes
- **Configuration Management**: Web-based configuration (no env files)
- **Docker Container**: Easy deployment as a single container

## Quick Start

### Using Docker Compose

```bash
# Clone the repository
git clone https://github.com/your-org/analytics-rbac-tool.git
cd analytics-rbac-tool

# Start the application
docker-compose up -d

# Access the application
open http://localhost:8080
```

Default credentials: `admin` / `admin`

### Manual Docker Run

```bash
docker run -d \
  --name analytics-rbac-tool \
  -p 8080:8080 \
  -v rbac_data:/data \
  -v /var/run/docker.sock:/var/run/docker.sock:ro \
  analytics-rbac-tool:latest
```

## Architecture

The tool consists of:

1. **Frontend**: Vanilla JavaScript web interface
2. **Backend**: FastAPI Python application
3. **Database**: SQLite for configuration storage
4. **Reverse Proxy**: Nginx for serving static files and proxying API

## Configuration

All configuration is managed through the web UI, including:

- ClickHouse and Superset connection details
- Role templates and permissions
- System settings
- User management

## Development

### Prerequisites

- Python 3.11+
- Node.js 18+ (for frontend development)
- Docker and Docker Compose

### Setup Development Environment

```bash
# Clone the repository
git clone https://github.com/your-org/analytics-rbac-tool.git
cd analytics-rbac-tool

# Install Python dependencies
pip install -r requirements.txt

# Install frontend dependencies
cd src/frontend
npm install

# Start development environment
docker-compose -f docker-compose.yml -f docker-compose.dev.yml up
```

### Running Tests

```bash
# Backend tests
pytest tests/

# Frontend tests
cd src/frontend
npm test
```

## API Documentation

The API is documented using OpenAPI/Swagger. After starting the application:

- Swagger UI: `http://localhost:8080/docs`
- ReDoc: `http://localhost:8080/redoc`

## Deployment

### Production Deployment

1. **Docker Compose** (Recommended for single server):
   ```bash
   docker-compose up -d
   ```

2. **Kubernetes** (For cluster deployment):
   ```bash
   kubectl apply -f kubernetes/
   ```

3. **Manual Docker**:
   ```bash
   docker run -d \
     --name analytics-rbac-tool \
     -p 8080:8080 \
     -v /path/to/data:/data \
     -v /var/run/docker.sock:/var/run/docker.sock:ro \
     -e SECRET_KEY=your-secret-key \
     analytics-rbac-tool:latest
   ```

### Environment Variables

| Variable | Default | Description |
|----------|---------|-------------|
| `DATABASE_PATH` | `/data/rbac.db` | SQLite database path |
| `SECRET_KEY` | Randomly generated | Application secret key |
| `JWT_SECRET_KEY` | Randomly generated | JWT token secret |
| `DEFAULT_ADMIN_USERNAME` | `admin` | Default admin username |
| `DEFAULT_ADMIN_PASSWORD` | `admin` | Default admin password |
| `LOG_LEVEL` | `INFO` | Logging level |

## Security

- Default admin password should be changed on first login
- JWT-based authentication with configurable expiration
- All passwords stored using bcrypt hashing
- SQL injection protection through parameterized queries
- HTTPS recommended for production deployments

## Monitoring

The application provides:

- Health endpoint: `/api/v1/health`
- Metrics endpoint: `/metrics` (Prometheus format)
- Detailed audit logs in the web UI
- Application logs via Docker logs

## Backup and Recovery

### Database Backup

```bash
# Backup SQLite database
sqlite3 /data/rbac.db ".backup /backup/rbac_backup_$(date +%Y%m%d).db"

# Restore from backup
sqlite3 /data/rbac.db ".restore /backup/rbac_backup_20240115.db"
```

### Docker Volume Backup

```bash
# Backup volume
docker run --rm -v rbac_data:/source -v $(pwd)/backups:/backup alpine \
  tar czf /backup/rbac_data_$(date +%Y%m%d).tar.gz -C /source .
```

## Contributing

1. Fork the repository
2. Create a feature branch
3. Make your changes
4. Add tests
5. Submit a pull request

## License

MIT License - see LICENSE file for details.

## Support

- Documentation: [docs.analytics-rbac-tool.com](https://docs.analytics-rbac-tool.com)
- Issues: [GitHub Issues](https://github.com/your-org/analytics-rbac-tool/issues)
- Discussions: [GitHub Discussions](https://github.com/your-org/analytics-rbac-tool/discussions)

## Roadmap

- [ ] Multi-tenant support
- [ ] LDAP/Active Directory integration
- [ ] Advanced permission inheritance
- [ ] Bulk operations
- [ ] API key authentication
- [ ] Webhook notifications
- [ ] Custom report generation