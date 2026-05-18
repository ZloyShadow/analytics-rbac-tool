"""
Pytest configuration and fixtures for backend tests.
"""
import os
os.environ["DEBUG"] = "false"
os.environ["SECRET_KEY"] = "test-secret-key-change-in-production"
os.environ["DATABASE_URL"] = "sqlite:///./rbac_tool.db"
os.environ["CORS_ORIGINS"] = '["http://localhost:8080","http://localhost:3000"]'

import pytest
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker, Session
from src.backend.app.database import Base, get_db
from src.backend.app.config import settings
from src.backend.app.security import get_password_hash, create_access_token
from fastapi.testclient import TestClient
from src.backend.app.main import create_app


# Override database URL for testing
TEST_DATABASE_URL = "sqlite:///:memory:"


@pytest.fixture(scope="session")
def engine():
    """Create a test database engine."""
    engine = create_engine(
        TEST_DATABASE_URL,
        connect_args={"check_same_thread": False}
    )
    Base.metadata.create_all(bind=engine)
    yield engine
    Base.metadata.drop_all(bind=engine)


@pytest.fixture(scope="function")
def db_session(engine):
    """Create a fresh database session for each test."""
    connection = engine.connect()
    transaction = connection.begin()
    SessionLocal = sessionmaker(bind=connection)
    session = SessionLocal()
    yield session
    session.close()
    transaction.rollback()
    connection.close()


@pytest.fixture(scope="function")
def client(db_session):
    """Create a test client with overridden database dependency."""
    app = create_app()
    
    def override_get_db():
        try:
            yield db_session
        finally:
            pass
    
    app.dependency_overrides[get_db] = override_get_db
    yield TestClient(app)
    del app.dependency_overrides[get_db]


@pytest.fixture(scope="function")
def admin_token(client, db_session):
    """Create an admin user and return a valid JWT token."""
    from src.backend.models.user import User
    
    # Create admin user directly
    admin = User(
        username="admin",
        email="admin@example.com",
        password_hash=get_password_hash("admin123"),
        is_active=True,
        is_superuser=True
    )
    db_session.add(admin)
    db_session.commit()
    
    token = create_access_token(data={"sub": admin.username, "user_id": admin.id})
    return token


@pytest.fixture(scope="function")
def auth_headers(admin_token):
    """Return authorization headers with admin token."""
    return {"Authorization": f"Bearer {admin_token}"}