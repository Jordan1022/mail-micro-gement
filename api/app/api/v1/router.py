from fastapi import APIRouter

from app.api.v1.endpoints.bulk import router as bulk_router
from app.api.v1.endpoints.folders import router as folders_router
from app.api.v1.endpoints.health import router as health_router
from app.api.v1.endpoints.insights import router as insights_router
from app.api.v1.endpoints.readiness import router as readiness_router
from app.api.v1.endpoints.rules import router as rules_router

router = APIRouter()
router.include_router(health_router, tags=["health"])
router.include_router(readiness_router, tags=["readiness"])
router.include_router(insights_router, tags=["insights"])
router.include_router(bulk_router, tags=["bulk"])
router.include_router(folders_router, tags=["folders"])
router.include_router(rules_router, tags=["rules"])
