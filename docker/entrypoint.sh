#!/bin/bash
set -e

# Initialize database if it doesn't exist
if [ ! -f "/data/rbac.db" ]; then
    echo "Initializing database..."
    python -c "
from src.backend.app.database import init_db
from src.backend.app.security import create_admin_user_if_not_exists
init_db()
create_admin_user_if_not_exists()
print('Database initialized successfully')
"
fi

# Set environment variables
export DATABASE_URL="sqlite:////data/rbac.db"

# Start services via supervisor
exec "$@"