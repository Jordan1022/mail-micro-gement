from fastapi import APIRouter, HTTPException, status

from app.adapters.gws_cli import GwsCliError
from app.schemas.contracts import InsightsResponse
from app.services.insights_service import get_latest_insights

router = APIRouter()


@router.get("/insights", response_model=InsightsResponse)
def get_insights(account_id: str) -> InsightsResponse:
    try:
        return get_latest_insights(account_id=account_id)
    except GwsCliError as exc:
        raise HTTPException(status_code=status.HTTP_502_BAD_GATEWAY, detail=str(exc)) from exc
