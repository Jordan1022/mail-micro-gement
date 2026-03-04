from fastapi import APIRouter, HTTPException, status

from app.core.config import settings
from app.schemas.contracts import (
    BulkExecuteRequest,
    BulkExecuteResponse,
    BulkPreviewRequest,
    BulkPreviewResponse,
)
from app.services.bulk_service import execute_bulk_operation, preview_bulk_operation

router = APIRouter(prefix="/bulk")


@router.post("/preview", response_model=BulkPreviewResponse)
def bulk_preview(request: BulkPreviewRequest) -> BulkPreviewResponse:
    return preview_bulk_operation(request=request)


@router.post("/execute", response_model=BulkExecuteResponse)
def bulk_execute(request: BulkExecuteRequest) -> BulkExecuteResponse:
    if request.skill_contract_version != settings.contract_version:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail=(
                "Contract version mismatch. "
                f"client={request.skill_contract_version}, server={settings.contract_version}"
            ),
        )
    return execute_bulk_operation(request=request)
