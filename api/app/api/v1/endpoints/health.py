from datetime import UTC, datetime
from shutil import which

from fastapi import APIRouter

from app.core.config import settings

router = APIRouter()


@router.get("/health")
def healthcheck() -> dict[str, str | bool]:
    return {
        "status": "ok",
        "app_env": settings.app_env,
        "contract_version": settings.contract_version,
        "gws_binary": settings.gws_binary,
        "gws_available": bool(which(settings.gws_binary)),
        "timestamp_utc": datetime.now(UTC).isoformat(),
    }
