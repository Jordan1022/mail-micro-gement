from fastapi.testclient import TestClient

from app.main import app
from app.storage import sqlite_store


class FakeAdapter:
    def __init__(self) -> None:
        self.modified_calls: list[dict] = []
        self.deleted_calls: list[list[str]] = []
        self.trashed_calls: list[list[str]] = []
        self.list_calls = 0

    def list_messages(self, _filter_query: dict, page_token: str | None = None, *, max_results: int = 500) -> dict:
        _ = page_token
        self.list_calls += 1
        messages = [{"id": f"m_{idx}"} for idx in range(1, min(max_results, 3) + 1)]
        return {
            "messages": messages,
            "resultSizeEstimate": 5,
        }

    def get_message_metadata(self, message_id: str):
        return type(
            "Meta",
            (),
            {
                "provider_message_id": message_id,
                "from_address": "sender@example.com",
                "subject": "Hello",
                "sent_at": "2026-03-05T00:00:00+00:00",
                "size_estimate": 10,
            },
        )

    def batch_modify(self, ids: list[str], labels: list[str], remove_labels: list[str]) -> dict:
        self.modified_calls.append({"ids": ids, "labels": labels, "remove_labels": remove_labels})
        return {"modified_count": len(ids)}

    def batch_delete(self, ids: list[str]) -> dict:
        self.deleted_calls.append(ids)
        return {"deleted_count": len(ids)}

    def trash_messages(self, ids: list[str]) -> dict:
        self.trashed_calls.append(ids)
        return {"trashed_count": len(ids)}

    def resolve_label_id(self, label_name: str) -> str:
        return f"label:{label_name}"


client = TestClient(app)


def configure_store(monkeypatch, tmp_path) -> None:
    db_path = tmp_path / "mail-manager-test.sqlite3"
    monkeypatch.setattr("app.core.config.settings.sqlite_db_path", str(db_path))
    monkeypatch.setattr("app.services.bulk_service.settings.sqlite_db_path", str(db_path))
    monkeypatch.setattr("app.storage.sqlite_store.settings.sqlite_db_path", str(db_path))
    sqlite_store.initialize_database()


def test_preview_then_execute_archive_uses_stored_message_ids(monkeypatch, tmp_path) -> None:
    adapter = FakeAdapter()
    monkeypatch.setattr("app.services.bulk_service.get_mail_adapter", lambda: adapter)
    configure_store(monkeypatch, tmp_path)

    preview_response = client.post(
        "/v1/bulk/preview",
        json={
            "skill_contract_version": "1.2.0",
            "account_id": "acct_1",
            "operation": "archive",
            "filter": {"sender": "sender@example.com"},
        },
    )
    assert preview_response.status_code == 200
    preview_payload = preview_response.json()
    assert preview_payload["estimated_count"] == 5
    assert preview_payload["previewed_count"] == 3
    assert preview_payload["has_more"] is True

    execute_response = client.post(
        "/v1/bulk/execute",
        json={
            "skill_contract_version": "1.2.0",
            "preview_operation_id": preview_payload["preview_operation_id"],
            "confirmation_token": "CONFIRM",
            "idempotency_key": "tool-call-archive-1",
        },
    )
    assert execute_response.status_code == 200
    execute_payload = execute_response.json()

    assert execute_payload["status"] == "completed"
    assert execute_payload["applied_count"] == 3
    assert adapter.modified_calls
    assert adapter.modified_calls[0] == {
        "ids": ["m_1", "m_2", "m_3"],
        "labels": [],
        "remove_labels": ["INBOX"],
    }
    assert adapter.list_calls == 1


def test_execute_rejects_invalid_confirmation_token(monkeypatch, tmp_path) -> None:
    adapter = FakeAdapter()
    monkeypatch.setattr("app.services.bulk_service.get_mail_adapter", lambda: adapter)
    configure_store(monkeypatch, tmp_path)

    preview_response = client.post(
        "/v1/bulk/preview",
        json={
            "skill_contract_version": "1.2.0",
            "account_id": "acct_1",
            "operation": "delete",
            "filter": {"sender": "sender@example.com"},
        },
    )
    assert preview_response.status_code == 200

    execute_response = client.post(
        "/v1/bulk/execute",
        json={
            "skill_contract_version": "1.2.0",
            "preview_operation_id": preview_response.json()["preview_operation_id"],
            "confirmation_token": "WRONG",
            "idempotency_key": "tool-call-bad-token",
        },
    )
    assert execute_response.status_code == 400
    assert "Invalid confirmation token" in execute_response.json()["detail"]


def test_execute_is_idempotent_for_repeated_tool_call(monkeypatch, tmp_path) -> None:
    adapter = FakeAdapter()
    monkeypatch.setattr("app.services.bulk_service.get_mail_adapter", lambda: adapter)
    configure_store(monkeypatch, tmp_path)

    preview_response = client.post(
        "/v1/bulk/preview",
        json={
            "skill_contract_version": "1.2.0",
            "account_id": "acct_1",
            "operation": "archive",
            "filter": {"sender": "sender@example.com"},
        },
    )
    assert preview_response.status_code == 200

    payload = {
        "skill_contract_version": "1.2.0",
        "preview_operation_id": preview_response.json()["preview_operation_id"],
        "confirmation_token": "CONFIRM",
        "idempotency_key": "tool-call-repeat",
    }
    first = client.post("/v1/bulk/execute", json=payload)
    second = client.post("/v1/bulk/execute", json=payload)

    assert first.status_code == 200
    assert second.status_code == 200
    assert first.json() == second.json()
    assert len(adapter.modified_calls) == 1


def test_delete_moves_messages_to_trash_without_permanent_delete(monkeypatch, tmp_path) -> None:
    adapter = FakeAdapter()
    monkeypatch.setattr("app.services.bulk_service.get_mail_adapter", lambda: adapter)
    configure_store(monkeypatch, tmp_path)

    preview_response = client.post(
        "/v1/bulk/preview",
        json={
            "skill_contract_version": "1.2.0",
            "account_id": "acct_1",
            "operation": "delete",
            "filter": {"sender": "disposable@example.com"},
        },
    )
    assert preview_response.status_code == 200

    execute_response = client.post(
        "/v1/bulk/execute",
        json={
            "skill_contract_version": "1.2.0",
            "preview_operation_id": preview_response.json()["preview_operation_id"],
            "confirmation_token": "CONFIRM",
            "idempotency_key": "tool-call-trash",
        },
    )

    assert execute_response.status_code == 200
    assert adapter.trashed_calls == [["m_1", "m_2", "m_3"]]
    assert adapter.deleted_calls == []


def test_expired_preview_is_rejected_and_audited(monkeypatch, tmp_path) -> None:
    adapter = FakeAdapter()
    monkeypatch.setattr("app.services.bulk_service.get_mail_adapter", lambda: adapter)
    monkeypatch.setattr("app.services.bulk_service.settings.preview_ttl_minutes", 0)
    configure_store(monkeypatch, tmp_path)

    preview_response = client.post(
        "/v1/bulk/preview",
        json={
            "skill_contract_version": "1.2.0",
            "account_id": "acct_1",
            "operation": "archive",
            "filter": {"sender": "sender@example.com"},
        },
    )
    assert preview_response.status_code == 200

    execute_response = client.post(
        "/v1/bulk/execute",
        json={
            "skill_contract_version": "1.2.0",
            "preview_operation_id": preview_response.json()["preview_operation_id"],
            "confirmation_token": "CONFIRM",
            "idempotency_key": "tool-call-expired",
        },
    )

    assert execute_response.status_code == 400
    assert "expired" in execute_response.json()["detail"]
    audit = sqlite_store.find_audit_by_idempotency_key("tool-call-expired")
    assert audit is not None
    assert audit["status"] == "failed"
