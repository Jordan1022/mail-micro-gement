from datetime import UTC, datetime
from uuid import uuid4

from app.core.config import settings
from app.schemas.contracts import (
    BulkExecuteRequest,
    BulkExecuteResponse,
    BulkPreviewRequest,
    BulkPreviewResponse,
    OperationType,
    PreviewSampleItem,
)
from app.services.provider_service import get_mail_adapter
from app.storage import sqlite_store


def preview_bulk_operation(request: BulkPreviewRequest) -> BulkPreviewResponse:
    adapter = get_mail_adapter()

    filter_query = request.filter.model_dump(exclude_none=True)
    safety_checks = [
        "dry_run_only",
        "confirmation_required",
        "protected_senders_excluded",
        "stored_preview_ids_required_for_execute",
        f"beta_batch_cap_{settings.beta_max_execute_messages}",
    ]

    sender = (request.filter.sender or "").strip().lower()
    if sender and sender in settings.protected_senders:
        safety_checks.append("blocked_protected_sender")
        return BulkPreviewResponse(
            skill_contract_version=settings.contract_version,
            account_id=request.account_id,
            operation=request.operation,
            preview_operation_id="blocked",
            confirmation_token_hint="Protected sender matched; no execution available.",
            estimated_count=0,
            previewed_count=0,
            has_more=False,
            estimated_bytes=0,
            safety_checks=safety_checks,
            sample=[],
        )

    if request.operation == OperationType.delete:
        safety_checks.append("delete_moves_to_gmail_trash")
    if request.operation == OperationType.move and not request.target_folder:
        safety_checks.append("move_requires_target_folder")

    preview_limit = min(settings.preview_max_results, settings.beta_max_execute_messages)
    listed = adapter.list_messages(filter_query, max_results=preview_limit)
    message_ids = [
        msg.get("id")
        for msg in listed.get("messages", [])
        if isinstance(msg, dict) and isinstance(msg.get("id"), str)
    ]

    sample_items: list[PreviewSampleItem] = []
    stored_messages: list[dict] = []
    sample_sizes: list[int] = []
    for message_id in message_ids:
        metadata = adapter.get_message_metadata(message_id)
        stored_messages.append(
            {
                "provider_message_id": metadata.provider_message_id,
                "from_address": metadata.from_address,
                "subject": metadata.subject,
                "sent_at": metadata.sent_at,
                "size_estimate": metadata.size_estimate,
            }
        )
        if len(sample_items) < 5:
            sample_items.append(
                PreviewSampleItem(
                    provider_message_id=metadata.provider_message_id,
                    from_address=metadata.from_address,
                    subject=metadata.subject,
                    sent_at=metadata.sent_at,
                )
            )
        if metadata.size_estimate > 0:
            sample_sizes.append(metadata.size_estimate)

    estimated_count = int(listed.get("resultSizeEstimate", len(message_ids)) or 0)
    avg_size = int(sum(sample_sizes) / len(sample_sizes)) if sample_sizes else 0
    estimated_bytes = estimated_count * avg_size
    previewed_count = len(message_ids)
    has_more = estimated_count > previewed_count

    preview_operation_id = str(uuid4())
    sqlite_store.save_preview(
        preview_operation_id=preview_operation_id,
        account_id=request.account_id,
        operation=request.operation.value,
        filter_query=filter_query,
        target_folder=request.target_folder,
        estimated_count=estimated_count,
        previewed_count=previewed_count,
        has_more=has_more,
        estimated_bytes=estimated_bytes,
        ttl_minutes=settings.preview_ttl_minutes,
        messages=stored_messages,
    )

    return BulkPreviewResponse(
        skill_contract_version=settings.contract_version,
        account_id=request.account_id,
        operation=request.operation,
        preview_operation_id=preview_operation_id,
        confirmation_token_hint=(
            f"Use confirmation token '{settings.destructive_confirmation_token}' to execute."
        ),
        estimated_count=estimated_count,
        previewed_count=previewed_count,
        has_more=has_more,
        estimated_bytes=estimated_bytes,
        safety_checks=safety_checks,
        sample=sample_items,
    )


def execute_bulk_operation(request: BulkExecuteRequest) -> BulkExecuteResponse:
    if request.confirmation_token != settings.destructive_confirmation_token:
        raise ValueError("Invalid confirmation token.")

    existing_audit = sqlite_store.find_audit_by_idempotency_key(request.idempotency_key)
    if existing_audit and existing_audit["status"] == "completed":
        return BulkExecuteResponse(**existing_audit["response_payload"])

    prepared = sqlite_store.get_preview(request.preview_operation_id)
    if not prepared:
        raise ValueError("Preview operation not found or expired.")
    if prepared["status"] != "previewed":
        raise ValueError("Preview operation already executed or unavailable.")
    if _is_expired(str(prepared["expires_at"])):
        response = _failed_audit_response(request, prepared, "Preview operation not found or expired.")
        sqlite_store.save_audit_event(**response)
        sqlite_store.mark_preview_status(request.preview_operation_id, "expired")
        raise ValueError("Preview operation not found or expired.")

    adapter = get_mail_adapter()
    message_ids = [
        str(message["provider_message_id"])
        for message in prepared["messages"]
        if str(message.get("provider_message_id", "")).strip()
    ]

    applied_count = 0
    operation = OperationType(str(prepared["operation"]))
    if operation == OperationType.archive:
        result = adapter.batch_modify(message_ids, labels=[], remove_labels=["INBOX"])
        applied_count = int(result.get("modified_count", len(message_ids)) or 0)
    elif operation == OperationType.mark_read:
        result = adapter.batch_modify(message_ids, labels=[], remove_labels=["UNREAD"])
        applied_count = int(result.get("modified_count", len(message_ids)) or 0)
    elif operation == OperationType.mark_unread:
        result = adapter.batch_modify(message_ids, labels=["UNREAD"], remove_labels=[])
        applied_count = int(result.get("modified_count", len(message_ids)) or 0)
    elif operation == OperationType.move:
        if not prepared["target_folder"]:
            raise ValueError("Missing target folder for move operation.")
        label_id = adapter.resolve_label_id(str(prepared["target_folder"]))
        result = adapter.batch_modify(message_ids, labels=[label_id], remove_labels=["INBOX"])
        applied_count = int(result.get("modified_count", len(message_ids)) or 0)
    elif operation == OperationType.delete:
        result = adapter.trash_messages(message_ids)
        applied_count = int(result.get("trashed_count", len(message_ids)) or 0)

    operation_id = request.preview_operation_id
    audit_event_id = f"audit_{operation_id}"
    response = BulkExecuteResponse(
        skill_contract_version=settings.contract_version,
        operation_id=operation_id,
        status="completed",
        applied_count=applied_count,
        audit_event_id=audit_event_id,
    )
    sqlite_store.save_audit_event(
        audit_event_id=audit_event_id,
        operation_id=operation_id,
        preview_operation_id=request.preview_operation_id,
        idempotency_key=request.idempotency_key,
        account_id=str(prepared["account_id"]),
        operation=operation.value,
        status="completed",
        applied_count=applied_count,
        error=None,
        request_payload=request.model_dump(),
        response_payload=response.model_dump(),
    )
    sqlite_store.mark_preview_status(request.preview_operation_id, "completed")
    return response


def _is_expired(expires_at: str) -> bool:
    return datetime.fromisoformat(expires_at) <= datetime.now(UTC)


def _failed_audit_response(
    request: BulkExecuteRequest, prepared: dict, error: str
) -> dict:
    operation_id = request.preview_operation_id
    audit_event_id = f"audit_{operation_id}"
    response = BulkExecuteResponse(
        skill_contract_version=settings.contract_version,
        operation_id=operation_id,
        status="failed",
        applied_count=0,
        audit_event_id=audit_event_id,
    )
    return {
        "audit_event_id": audit_event_id,
        "operation_id": operation_id,
        "preview_operation_id": request.preview_operation_id,
        "idempotency_key": request.idempotency_key,
        "account_id": str(prepared["account_id"]),
        "operation": str(prepared["operation"]),
        "status": "failed",
        "applied_count": 0,
        "error": error,
        "request_payload": request.model_dump(),
        "response_payload": response.model_dump(),
    }
