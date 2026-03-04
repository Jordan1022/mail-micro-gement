from fastapi import APIRouter

from app.schemas.contracts import RuleCreateRequest, RuleCreateResponse

router = APIRouter(prefix="/rules")


@router.post("", response_model=RuleCreateResponse)
def create_rule(request: RuleCreateRequest) -> RuleCreateResponse:
    return RuleCreateResponse(
        skill_contract_version=request.skill_contract_version,
        account_id=request.account_id,
        rule_id="rule-pending-creation",
        enabled=request.enabled,
        status="queued",
    )
