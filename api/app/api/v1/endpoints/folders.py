from fastapi import APIRouter

from app.schemas.contracts import FolderCreateRequest, FolderCreateResponse

router = APIRouter(prefix="/folders")


@router.post("", response_model=FolderCreateResponse)
def create_folder(request: FolderCreateRequest) -> FolderCreateResponse:
    return FolderCreateResponse(
        skill_contract_version=request.skill_contract_version,
        account_id=request.account_id,
        folder_name=request.folder_name,
        provider_folder_id="pending-provider-id",
        status="queued",
    )
