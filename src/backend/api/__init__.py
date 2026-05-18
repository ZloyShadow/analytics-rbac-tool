"""
API router package.
"""
from fastapi import APIRouter
from .auth import router as auth_router
from .connections import router as connections_router
from .clickhouse import router as clickhouse_router
from .superset import router as superset_router
from .templates import router as templates_router
from .users import router as users_router
from .config import router as config_router
from .audit import router as audit_router
from .iam import router as iam_router

router = APIRouter()

# Include all routers
router.include_router(auth_router, prefix="/auth", tags=["authentication"])
router.include_router(connections_router, prefix="/connections", tags=["connections"])
router.include_router(clickhouse_router, prefix="/clickhouse", tags=["clickhouse"])
router.include_router(superset_router, prefix="/superset", tags=["superset"])
router.include_router(templates_router, prefix="/templates", tags=["templates"])
router.include_router(users_router, prefix="/users", tags=["users"])
router.include_router(config_router, prefix="/config", tags=["configuration"])
router.include_router(audit_router, prefix="/audit", tags=["audit"])
router.include_router(iam_router, prefix="/iam", tags=["iam"])