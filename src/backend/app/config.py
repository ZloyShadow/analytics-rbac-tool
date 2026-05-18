"""
Application configuration.
"""
from pydantic_settings import BaseSettings
from typing import List


class Settings(BaseSettings):
    """Application settings."""
    
    # Application
    APP_NAME: str = "Analytics RBAC Tool"
    APP_VERSION: str = "1.0.0"
    DEBUG: bool = False
    
    # Security
    SECRET_KEY: str = "your-secret-key-change-in-production"
    ALGORITHM: str = "HS256"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 30
    
    # Database
    DATABASE_URL: str = "sqlite:///./rbac_tool.db"
    
    # CORS
    CORS_ORIGINS: List[str] = ["http://localhost:8080", "http://localhost:3000"]
    
    # ClickHouse defaults
    CLICKHOUSE_DEFAULT_HOST: str = "localhost"
    CLICKHOUSE_DEFAULT_PORT: int = 8123
    CLICKHOUSE_DEFAULT_USER: str = "default"
    CLICKHOUSE_DEFAULT_PASSWORD: str = ""
    
    # Superset defaults
    SUPERSET_DEFAULT_HOST: str = "localhost"
    SUPERSET_DEFAULT_PORT: int = 8088
    SUPERSET_DEFAULT_USERNAME: str = "admin"
    SUPERSET_DEFAULT_PASSWORD: str = "admin"
    
    # Docker
    DOCKER_SOCKET_PATH: str = "/var/run/docker.sock"

    # IAM Integration
    IAM_ENCRYPTION_KEY: str = "your-iam-encryption-key-change-in-production"
    SAML_SP_ENTITY_ID: str = "https://rbac-tool.example.com/saml"
    SAML_SP_ACS_URL: str = "https://rbac-tool.example.com/api/v1/iam/saml/acs"
    SAML_SP_SLS_URL: str = "https://rbac-tool.example.com/api/v1/iam/saml/sls"
    SAML_SP_CERT_PATH: str = "./certs/saml_sp.crt"
    SAML_SP_KEY_PATH: str = "./certs/saml_sp.key"
    SCIM_BASE_URL: str = "https://rbac-tool.example.com/api/v1/iam/scim"
    SCIM_BEARER_TOKEN: str = "your-scim-bearer-token-change-in-production"
    REDIS_URL: str = "redis://localhost:6379/0"
    CELERY_BROKER_URL: str = "redis://localhost:6379/0"
    CELERY_RESULT_BACKEND: str = "redis://localhost:6379/0"

    class Config:
        env_file = ".env"
        case_sensitive = True


settings = Settings()