from pydantic_settings import BaseSettings
from typing import List


class Settings(BaseSettings):
    APP_NAME: str = "Analytics RBAC Tool"
    APP_VERSION: str = "1.0.0"
    DEBUG: bool = False

    SECRET_KEY: str = "your-secret-key-change-in-production"
    ALGORITHM: str = "HS256"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 30

    DATABASE_URL: str = "sqlite:///./rbac_tool.db"

    CORS_ORIGINS: List[str] = ["http://localhost:8080", "http://localhost:3000"]

    CLICKHOUSE_DEFAULT_HOST: str = "localhost"
    CLICKHOUSE_DEFAULT_PORT: int = 8123
    CLICKHOUSE_DEFAULT_USER: str = "default"
    CLICKHOUSE_DEFAULT_PASSWORD: str = ""

    SUPERSET_DEFAULT_HOST: str = "localhost"
    SUPERSET_DEFAULT_PORT: int = 8088
    SUPERSET_DEFAULT_USERNAME: str = "admin"
    SUPERSET_DEFAULT_PASSWORD: str = "admin"

    DOCKER_SOCKET_PATH: str = "/var/run/docker.sock"

    class Config:
        env_file = ".env"
        case_sensitive = True


settings = Settings()
