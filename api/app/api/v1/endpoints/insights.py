from fastapi import APIRouter

from app.schemas.contracts import InsightsResponse
from app.services.insights_service import get_latest_insights

router = APIRouter()


@router.get("/insights", response_model=InsightsResponse)
def get_insights(account_id: str) -> InsightsResponse:
    return get_latest_insights(account_id=account_id)
