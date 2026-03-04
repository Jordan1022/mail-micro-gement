from datetime import UTC, datetime

from fastapi import APIRouter

from app.core.config import settings

router = APIRouter()


@router.get("/health")
def healthcheck() -> dict[str, str]:
    return {
        "status": "ok",
        "app_env": settings.app_env,
        "contract_version": settings.contract_version,
        "timestamp_utc": datetime.now(UTC).isoformat(),
    }
