from app.schemas.contracts import (
    BulkExecuteRequest,
    BulkExecuteResponse,
    BulkPreviewRequest,
    BulkPreviewResponse,
    PreviewSampleItem,
)


def preview_bulk_operation(request: BulkPreviewRequest) -> BulkPreviewResponse:
    safety_checks = ["dry_run_only", "protected_senders_excluded", "confirmation_required"]
    if request.operation == "delete":
        safety_checks.append("permanent_delete_blocked_without_override")

    return BulkPreviewResponse(
        skill_contract_version=request.skill_contract_version,
        account_id=request.account_id,
        operation=request.operation,
        estimated_count=218,
        estimated_bytes=154_300_000,
        safety_checks=safety_checks,
        sample=[
            PreviewSampleItem(
                provider_message_id="msg_001",
                from_address=request.filter.sender or "billing@example.com",
                subject="Monthly statement",
                sent_at="2026-03-01T08:03:12Z",
            )
        ],
    )


def execute_bulk_operation(request: BulkExecuteRequest) -> BulkExecuteResponse:
    return BulkExecuteResponse(
        skill_contract_version=request.skill_contract_version,
        operation_id=request.preview_operation_id,
        status="queued",
        applied_count=0,
        audit_event_id="audit_pending",
    )
