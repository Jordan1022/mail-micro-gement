from fastapi import APIRouter, HTTPException, status

from app.adapters.gws_cli import GwsCliError
from app.core.contracts import ensure_contract_version
from app.schemas.contracts import FolderCreateRequest, FolderCreateResponse
from app.services.provider_service import get_mail_adapter

router = APIRouter(prefix="/folders")


@router.post("", response_model=FolderCreateResponse)
def create_folder(request: FolderCreateRequest) -> FolderCreateResponse:
    ensure_contract_version(request.skill_contract_version)

    try:
        created = get_mail_adapter().create_folder_or_label(request.folder_name)
    except GwsCliError as exc:
        raise HTTPException(status_code=status.HTTP_502_BAD_GATEWAY, detail=str(exc)) from exc

    return FolderCreateResponse(
        skill_contract_version=request.skill_contract_version,
        account_id=request.account_id,
        folder_name=request.folder_name,
        provider_folder_id=str(created.get("id", "")),
        status="created",
    )
