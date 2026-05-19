#!/bin/bash
set -e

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

export DATABASE_URL="sqlite:////data/rbac.db"

exec uvicorn src.backend.app.main:app --host 0.0.0.0 --port 8080
