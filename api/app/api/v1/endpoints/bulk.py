from fastapi import APIRouter, HTTPException, status

from app.adapters.gws_cli import GwsCliError
from app.core.contracts import ensure_contract_version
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
    ensure_contract_version(request.skill_contract_version)
    try:
        return preview_bulk_operation(request=request)
    except GwsCliError as exc:
        raise HTTPException(status_code=status.HTTP_502_BAD_GATEWAY, detail=str(exc)) from exc


@router.post("/execute", response_model=BulkExecuteResponse)
def bulk_execute(request: BulkExecuteRequest) -> BulkExecuteResponse:
    ensure_contract_version(request.skill_contract_version)
    try:
        return execute_bulk_operation(request=request)
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(exc)) from exc
    except GwsCliError as exc:
        raise HTTPException(status_code=status.HTTP_502_BAD_GATEWAY, detail=str(exc)) from exc
