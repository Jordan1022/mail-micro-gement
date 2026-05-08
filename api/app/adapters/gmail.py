from dataclasses import dataclass
from datetime import UTC
from email.utils import parsedate_to_datetime

from app.adapters.base import ProviderCapabilities
from app.adapters.gws_cli import GwsCli


@dataclass(frozen=True)
class MessageMetadata:
    provider_message_id: str
    from_address: str
    subject: str
    sent_at: str
    size_estimate: int
    label_ids: list[str]


class GmailAdapter:
    provider_name = "gmail"
    adapter_version = "0.2.0"

    def __init__(self, cli: GwsCli, user_id: str = "me") -> None:
        self._cli = cli
        self._user_id = user_id

    def capabilities(self) -> ProviderCapabilities:
        return ProviderCapabilities(
            supports_batch_delete=True,
            supports_undo=False,
            supports_watch_api=True,
            max_batch_size=1000,
        )

    def list_messages(
        self,
        filter_query: dict,
        page_token: str | None = None,
        *,
        max_results: int = 500,
    ) -> dict:
        params: dict[str, object] = {
            "userId": self._user_id,
            "maxResults": max_results,
        }
        query = self._build_query(filter_query)
        if query:
            params["q"] = query
        if page_token:
            params["pageToken"] = page_token

        payload = self._cli.run(["gmail", "users", "messages", "list"], params=params)
        messages = payload.get("messages") or []
        return {
            "messages": messages,
            "nextPageToken": payload.get("nextPageToken"),
            "resultSizeEstimate": payload.get("resultSizeEstimate", len(messages)),
            "query": query,
        }

    def get_message(self, message_id: str) -> dict:
        params = {
            "userId": self._user_id,
            "id": message_id,
            "format": "metadata",
            "metadataHeaders": ["From", "Subject", "Date"],
        }
        return self._cli.run(["gmail", "users", "messages", "get"], params=params)

    def get_message_metadata(self, message_id: str) -> MessageMetadata:
        payload = self.get_message(message_id)
        headers = payload.get("payload", {}).get("headers", [])
        header_map = {
            header.get("name", ""): header.get("value", "")
            for header in headers
            if isinstance(header, dict)
        }
        sent_at = _to_iso8601(header_map.get("Date", ""))
        return MessageMetadata(
            provider_message_id=message_id,
            from_address=header_map.get("From", ""),
            subject=header_map.get("Subject", ""),
            sent_at=sent_at,
            size_estimate=int(payload.get("sizeEstimate", 0) or 0),
            label_ids=[label for label in payload.get("labelIds", []) if isinstance(label, str)],
        )

    def batch_modify(self, ids: list[str], labels: list[str], remove_labels: list[str]) -> dict:
        if not ids:
            return {"status": "no-op", "modified_count": 0}
        body: dict[str, object] = {"ids": ids}
        if labels:
            body["addLabelIds"] = labels
        if remove_labels:
            body["removeLabelIds"] = remove_labels

        self._cli.run(
            ["gmail", "users", "messages", "batchModify"],
            params={"userId": self._user_id},
            body=body,
        )
        return {"status": "ok", "modified_count": len(ids)}

    def batch_delete(self, ids: list[str]) -> dict:
        if not ids:
            return {"status": "no-op", "deleted_count": 0}
        self._cli.run(
            ["gmail", "users", "messages", "batchDelete"],
            params={"userId": self._user_id},
            body={"ids": ids},
        )
        return {"status": "ok", "deleted_count": len(ids)}

    def trash_messages(self, ids: list[str]) -> dict:
        if not ids:
            return {"status": "no-op", "trashed_count": 0}
        for message_id in ids:
            self._cli.run(
                ["gmail", "users", "messages", "trash"],
                params={"userId": self._user_id, "id": message_id},
            )
        return {"status": "ok", "trashed_count": len(ids)}

    def create_folder_or_label(self, name: str) -> dict:
        payload = self._cli.run(
            ["gmail", "users", "labels", "create"],
            params={"userId": self._user_id},
            body={"name": name},
        )
        return {
            "id": payload.get("id", ""),
            "name": payload.get("name", name),
            "raw": payload,
        }

    def list_labels(self) -> list[dict]:
        payload = self._cli.run(["gmail", "users", "labels", "list"], params={"userId": self._user_id})
        return payload.get("labels", []) if isinstance(payload.get("labels"), list) else []

    def resolve_label_id(self, label_name: str) -> str:
        normalized = label_name.strip().lower()
        for label in self.list_labels():
            if not isinstance(label, dict):
                continue
            current_name = str(label.get("name", "")).strip().lower()
            if current_name == normalized:
                label_id = str(label.get("id", "")).strip()
                if label_id:
                    return label_id

        created = self.create_folder_or_label(label_name)
        label_id = str(created.get("id", "")).strip()
        if not label_id:
            raise RuntimeError(f"Failed to resolve label id for '{label_name}'")
        return label_id

    def create_filter(self, condition: dict, action: dict) -> dict:
        return self._cli.run(
            ["gmail", "users", "settings", "filters", "create"],
            params={"userId": self._user_id},
            body={"criteria": condition, "action": action},
        )

    def get_quota_usage(self) -> dict:
        return self._cli.run(["gmail", "users", "getProfile"], params={"userId": self._user_id})

    def watch_or_poll_changes(self, cursor: str | None = None) -> dict:
        params: dict[str, object] = {"userId": self._user_id}
        if cursor:
            params["startHistoryId"] = cursor
        return self._cli.run(["gmail", "users", "history", "list"], params=params)

    def unread_summary(self, *, max_messages: int = 20, query: str = "is:unread") -> dict:
        params = {
            "userId": self._user_id,
            "maxResults": max_messages,
            "q": query,
        }
        listed = self._cli.run(["gmail", "users", "messages", "list"], params=params)
        messages = listed.get("messages", []) if isinstance(listed.get("messages"), list) else []

        summary_rows: list[dict[str, str]] = []
        for message in messages[:max_messages]:
            message_id = message.get("id")
            if not isinstance(message_id, str):
                continue
            metadata = self.get_message_metadata(message_id)
            summary_rows.append(
                {
                    "id": metadata.provider_message_id,
                    "from": metadata.from_address,
                    "subject": metadata.subject,
                    "date": metadata.sent_at,
                }
            )

        return {
            "messages": summary_rows,
            "resultSizeEstimate": int(listed.get("resultSizeEstimate", len(summary_rows)) or 0),
            "query": query,
        }

    @staticmethod
    def _build_query(filter_query: dict) -> str:
        parts: list[str] = []

        raw_query = str(filter_query.get("raw_query", "")).strip()
        if raw_query:
            parts.append(raw_query)

        sender = str(filter_query.get("sender", "")).strip()
        if sender:
            parts.append(f"from:{sender}")

        sender_domain = str(filter_query.get("sender_domain", "")).strip()
        if sender_domain:
            parts.append(f"from:*@{sender_domain}")

        older_than_days = filter_query.get("older_than_days")
        if isinstance(older_than_days, int) and older_than_days > 0:
            parts.append(f"older_than:{older_than_days}d")

        folder = str(filter_query.get("folder", "")).strip()
        if folder:
            parts.append(f"label:{folder}")

        category = str(filter_query.get("category", "")).strip()
        if category:
            parts.append(f"category:{category}")

        return " ".join(parts).strip()


def _to_iso8601(date_header: str) -> str:
    if not date_header:
        return ""
    try:
        parsed = parsedate_to_datetime(date_header)
    except (TypeError, ValueError):
        return date_header

    if parsed.tzinfo is None:
        parsed = parsed.replace(tzinfo=UTC)
    return parsed.astimezone(UTC).isoformat()
