from collections import Counter

from app.core.config import settings
from app.schemas.contracts import InsightsResponse
from app.services.provider_service import get_mail_adapter


def get_latest_insights(account_id: str) -> InsightsResponse:
    adapter = get_mail_adapter()

    unread_summary = adapter.list_messages({"raw_query": "is:unread"}, max_results=1)
    unread_count = int(unread_summary.get("resultSizeEstimate", 0) or 0)

    stale_summary = adapter.list_messages({"raw_query": "is:unread older_than:30d"}, max_results=1)
    stale_threads_count = int(stale_summary.get("resultSizeEstimate", 0) or 0)

    profile = adapter.get_quota_usage()
    messages_total = int(profile.get("messagesTotal", 0) or 0)
    baseline = max(settings.inbox_capacity_message_baseline, 1)
    capacity_used_pct = min(100.0, round((messages_total / baseline) * 100, 2))

    triage = adapter.unread_summary(max_messages=25, query="older_than:30d")
    top_cleanup_sender = _find_top_sender(triage.get("messages", []))

    health_score = _compute_health_score(
        unread_count=unread_count,
        stale_threads_count=stale_threads_count,
        capacity_used_pct=capacity_used_pct,
    )

    return InsightsResponse(
        skill_contract_version=settings.contract_version,
        account_id=account_id,
        inbox_health_score=health_score,
        capacity_used_pct=capacity_used_pct,
        unread_count=unread_count,
        stale_threads_count=stale_threads_count,
        top_cleanup_sender=top_cleanup_sender,
    )


def _compute_health_score(unread_count: int, stale_threads_count: int, capacity_used_pct: float) -> int:
    unread_penalty = min(40.0, unread_count / 12)
    stale_penalty = min(30.0, stale_threads_count / 2)
    capacity_penalty = min(30.0, capacity_used_pct * 0.3)
    score = 100.0 - unread_penalty - stale_penalty - capacity_penalty
    return max(0, min(100, int(round(score))))


def _find_top_sender(messages: list[dict]) -> str:
    counts: Counter[str] = Counter()
    for message in messages:
        sender = str(message.get("from", "")).strip()
        if sender:
            counts[sender] += 1
    if not counts:
        return ""
    return counts.most_common(1)[0][0]
