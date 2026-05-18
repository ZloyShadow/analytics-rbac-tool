"""
FastAPI application entry point.
"""
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles

from .config import settings
from .database import engine, Base
from .security import create_admin_user_if_not_exists
from ..api import router as api_router


def create_application() -> FastAPI:
    """
    Create and configure FastAPI application.
    """
    app = FastAPI(
        title="Analytics RBAC Tool",
        description="Role-Based Access Control management for ClickHouse and Apache Superset",
        version="1.0.0",
        docs_url="/api/docs",
        redoc_url="/api/redoc",
    )

    # Configure CORS
    app.add_middleware(
        CORSMiddleware,
        allow_origins=settings.CORS_ORIGINS,
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )

    # Mount static files
    app.mount("/static", StaticFiles(directory="src/frontend"), name="static")

    # Include API router
    app.include_router(api_router, prefix="/api/v1")

    @app.on_event("startup")
    async def startup_event():
        """Initialize database and create admin user on startup."""
        # Create tables
        Base.metadata.create_all(bind=engine)
        
        # Create admin user if not exists
        create_admin_user_if_not_exists()

    @app.get("/")
    async def root():
        """Root endpoint redirects to frontend."""
        return {"message": "Analytics RBAC Tool API"}

    @app.get("/health")
    async def health_check():
        """Health check endpoint."""
        return {"status": "healthy"}

    return app


app = create_application()