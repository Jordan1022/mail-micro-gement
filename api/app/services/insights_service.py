from app.schemas.contracts import InsightsResponse


def get_latest_insights(account_id: str) -> InsightsResponse:
    # Placeholder values until sync/index jobs are connected.
    return InsightsResponse(
        skill_contract_version="1.0.0",
        account_id=account_id,
        inbox_health_score=74,
        capacity_used_pct=62.5,
        unread_count=381,
        stale_threads_count=47,
        top_cleanup_sender="newsletters@example.com",
    )
