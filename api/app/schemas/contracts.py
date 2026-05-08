from enum import StrEnum

from pydantic import BaseModel, ConfigDict, Field


class OperationType(StrEnum):
    archive = "archive"
    delete = "delete"
    move = "move"
    mark_read = "mark_read"
    mark_unread = "mark_unread"


class MailFilter(BaseModel):
    model_config = ConfigDict(extra="forbid")

    sender: str | None = None
    sender_domain: str | None = None
    older_than_days: int | None = Field(default=None, ge=1)
    folder: str | None = None
    category: str | None = None
    raw_query: str | None = None


class PreviewSampleItem(BaseModel):
    provider_message_id: str
    from_address: str
    subject: str
    sent_at: str


class InsightsResponse(BaseModel):
    skill_contract_version: str
    account_id: str
    inbox_health_score: int = Field(ge=0, le=100)
    capacity_used_pct: float = Field(ge=0.0, le=100.0)
    unread_count: int = Field(ge=0)
    stale_threads_count: int = Field(ge=0)
    top_cleanup_sender: str


class BulkPreviewRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    skill_contract_version: str
    account_id: str
    operation: OperationType
    filter: MailFilter
    target_folder: str | None = None


class BulkPreviewResponse(BaseModel):
    skill_contract_version: str
    account_id: str
    operation: OperationType
    preview_operation_id: str
    confirmation_token_hint: str
    estimated_count: int = Field(ge=0)
    previewed_count: int = Field(ge=0)
    has_more: bool
    estimated_bytes: int = Field(ge=0)
    safety_checks: list[str]
    sample: list[PreviewSampleItem]


class BulkExecuteRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    skill_contract_version: str
    preview_operation_id: str
    confirmation_token: str
    idempotency_key: str = Field(min_length=1)


class BulkExecuteResponse(BaseModel):
    skill_contract_version: str
    operation_id: str
    status: str
    applied_count: int = Field(ge=0)
    audit_event_id: str


class FolderCreateRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    skill_contract_version: str
    account_id: str
    folder_name: str


class FolderCreateResponse(BaseModel):
    skill_contract_version: str
    account_id: str
    folder_name: str
    provider_folder_id: str
    status: str


class RuleCreateRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    skill_contract_version: str
    account_id: str
    condition: dict
    action: dict
    enabled: bool = True


class RuleCreateResponse(BaseModel):
    skill_contract_version: str
    account_id: str
    rule_id: str
    enabled: bool
    status: str
