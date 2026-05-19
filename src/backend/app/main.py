from pathlib import Path
from fastapi import FastAPI
from fastapi.responses import FileResponse
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles

from .config import settings
from .database import engine, init_db
from .security import create_admin_user_if_not_exists
from ..api import router as api_router
from .. import models  # noqa: F401


def create_application() -> FastAPI:
    app = FastAPI(
        title="Analytics RBAC Tool",
        version="1.0.0",
        docs_url="/api/docs",
        redoc_url="/api/redoc",
    )

    app.add_middleware(
        CORSMiddleware,
        allow_origins=settings.CORS_ORIGINS,
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )

    static_dir = Path(__file__).parent.parent.parent / "frontend"
    app.mount("/static", StaticFiles(directory=str(static_dir)), name="static")

    app.include_router(api_router, prefix="/api/v1")

    @app.on_event("startup")
    async def startup_event():
        init_db()
        create_admin_user_if_not_exists()

    @app.get("/health")
    async def health_check():
        return {"status": "healthy"}

    @app.api_route("/{path:path}", methods=["GET"])
    async def serve_frontend(path: str):
        if path.startswith("api/") or path.startswith("static/"):
            from fastapi.responses import JSONResponse
            return JSONResponse({"detail": "Not Found"}, status_code=404)
        index = static_dir / "index.html"
        if index.exists():
            return FileResponse(str(index))
        return {"detail": "Frontend not built"}

    return app


app = create_application()
