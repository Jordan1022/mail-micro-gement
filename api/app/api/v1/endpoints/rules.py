from fastapi import APIRouter, HTTPException, status

from app.adapters.gws_cli import GwsCliError
from app.core.contracts import ensure_contract_version
from app.schemas.contracts import RuleCreateRequest, RuleCreateResponse
from app.services.provider_service import get_mail_adapter

router = APIRouter(prefix="/rules")


@router.post("", response_model=RuleCreateResponse)
def create_rule(request: RuleCreateRequest) -> RuleCreateResponse:
    ensure_contract_version(request.skill_contract_version)

    try:
        created = get_mail_adapter().create_filter(request.condition, request.action)
    except GwsCliError as exc:
        raise HTTPException(status_code=status.HTTP_502_BAD_GATEWAY, detail=str(exc)) from exc

    return RuleCreateResponse(
        skill_contract_version=request.skill_contract_version,
        account_id=request.account_id,
        rule_id=str(created.get("id", "pending-provider-id")),
        enabled=request.enabled,
        status="created",
    )
