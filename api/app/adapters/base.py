from dataclasses import dataclass
from typing import Protocol


@dataclass(frozen=True)
class ProviderCapabilities:
    supports_batch_delete: bool
    supports_undo: bool
    supports_watch_api: bool
    max_batch_size: int


class MailProviderAdapter(Protocol):
    provider_name: str
    adapter_version: str

    def capabilities(self) -> ProviderCapabilities: ...

    def list_messages(self, filter_query: dict, page_token: str | None = None) -> dict: ...

    def get_message(self, message_id: str) -> dict: ...

    def batch_modify(self, ids: list[str], labels: list[str], remove_labels: list[str]) -> dict: ...

    def batch_delete(self, ids: list[str]) -> dict: ...

    def trash_messages(self, ids: list[str]) -> dict: ...

    def create_folder_or_label(self, name: str) -> dict: ...

    def get_quota_usage(self) -> dict: ...

    def watch_or_poll_changes(self, cursor: str | None = None) -> dict: ...
