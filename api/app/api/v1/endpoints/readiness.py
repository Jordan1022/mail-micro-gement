from shutil import which
from typing import Any

from fastapi import APIRouter

from app.adapters.gws_cli import GwsCliError
from app.core.config import settings
from app.services.provider_service import get_mail_adapter
from app.storage import sqlite_store

router = APIRouter()


@router.get("/readiness")
def readiness() -> dict[str, Any]:
    sqlite_ok = sqlite_store.is_database_writable()
    gws_path = which(settings.gws_binary)
    gws_ok = bool(gws_path)

    gmail_profile_ok = False
    gmail_profile_error: str | None = None
    if gws_ok:
        try:
            get_mail_adapter().get_quota_usage()
            gmail_profile_ok = True
        except GwsCliError as exc:
            gmail_profile_error = str(exc)

    checks: dict[str, Any] = {
        "sqlite": {
            "ok": sqlite_ok,
            "path": settings.sqlite_db_path,
        },
        "gws_binary": {
            "ok": gws_ok,
            "binary": settings.gws_binary,
            "path": gws_path,
        },
        "gmail_profile": {
            "ok": gmail_profile_ok,
            "checked": gws_ok,
            "error": gmail_profile_error,
        },
        "delete_policy": {
            "ok": not settings.enable_permanent_delete,
            "mode": "trash",
            "permanent_delete_enabled": settings.enable_permanent_delete,
        },
    }
    ready = sqlite_ok and gws_ok and gmail_profile_ok and not settings.enable_permanent_delete
    return {
        "status": "ready" if ready else "not_ready",
        "contract_version": settings.contract_version,
        "checks": checks,
    }
