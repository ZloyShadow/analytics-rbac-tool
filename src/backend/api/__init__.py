from fastapi import APIRouter
from .auth import router as auth_router
from .connections import router as connections_router
from .clickhouse import router as clickhouse_router
from .superset import router as superset_router

router = APIRouter()

router.include_router(auth_router, prefix="/auth", tags=["authentication"])
router.include_router(connections_router, prefix="/connections", tags=["connections"])
router.include_router(clickhouse_router, prefix="/clickhouse", tags=["clickhouse"])
router.include_router(superset_router, prefix="/superset", tags=["superset"])
