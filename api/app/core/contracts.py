from fastapi import HTTPException, status

from app.core.config import settings


def ensure_contract_version(client_version: str) -> None:
    if client_version == settings.contract_version:
        return

    raise HTTPException(
        status_code=status.HTTP_409_CONFLICT,
        detail=(
            "Contract version mismatch. "
            f"client={client_version}, server={settings.contract_version}"
        ),
    )
