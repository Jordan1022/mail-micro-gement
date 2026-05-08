import json
from pathlib import Path

from fastapi.testclient import TestClient

from app.core.config import settings
from app.main import app
from app.storage import sqlite_store


client = TestClient(app)


def configure_store(monkeypatch, tmp_path) -> Path:
    db_path = tmp_path / "mail-manager-test.sqlite3"
    monkeypatch.setattr("app.core.config.settings.sqlite_db_path", str(db_path))
    monkeypatch.setattr("app.api.v1.endpoints.readiness.settings.sqlite_db_path", str(db_path))
    monkeypatch.setattr("app.storage.sqlite_store.settings.sqlite_db_path", str(db_path))
    sqlite_store.initialize_database()
    return db_path


def test_sqlite_store_persists_preview_messages_and_audit(monkeypatch, tmp_path) -> None:
    configure_store(monkeypatch, tmp_path)

    sqlite_store.save_preview(
        preview_operation_id="preview_1",
        account_id="acct_1",
        operation="archive",
        filter_query={"sender": "sender@example.com"},
        target_folder=None,
        estimated_count=2,
        previewed_count=2,
        has_more=False,
        estimated_bytes=20,
        ttl_minutes=30,
        messages=[
            {
                "provider_message_id": "m_1",
                "from_address": "sender@example.com",
                "subject": "Hello",
                "sent_at": "2026-03-05T00:00:00+00:00",
                "size_estimate": 10,
            },
            {
                "provider_message_id": "m_2",
                "from_address": "sender@example.com",
                "subject": "World",
                "sent_at": "2026-03-05T00:01:00+00:00",
                "size_estimate": 10,
            },
        ],
    )
    sqlite_store.save_audit_event(
        audit_event_id="audit_1",
        operation_id="operation_1",
        preview_operation_id="preview_1",
        idempotency_key="idem_1",
        account_id="acct_1",
        operation="archive",
        status="completed",
        applied_count=2,
        error=None,
        request_payload={"preview_operation_id": "preview_1"},
        response_payload={"status": "completed"},
    )

    preview = sqlite_store.get_preview("preview_1")
    assert preview is not None
    assert preview["filter_query"] == {"sender": "sender@example.com"}
    assert [message["provider_message_id"] for message in preview["messages"]] == ["m_1", "m_2"]

    audit = sqlite_store.find_audit_by_idempotency_key("idem_1")
    assert audit is not None
    assert audit["status"] == "completed"
    assert audit["applied_count"] == 2


def test_readiness_reports_sqlite_and_gws_status(monkeypatch, tmp_path) -> None:
    db_path = configure_store(monkeypatch, tmp_path)
    monkeypatch.setattr("app.api.v1.endpoints.readiness.which", lambda _binary: None)

    response = client.get("/v1/readiness")

    assert response.status_code == 200
    payload = response.json()
    assert payload["status"] == "not_ready"
    assert payload["contract_version"] == "1.2.0"
    assert payload["checks"]["sqlite"]["ok"] is True
    assert payload["checks"]["sqlite"]["path"] == str(db_path)
    assert payload["checks"]["gws_binary"]["ok"] is False


def test_contract_version_is_consistent_across_runtime_files() -> None:
    repo = Path(__file__).resolve().parents[2]
    env_example = (repo / "api" / ".env.example").read_text()
    plugin_source = (repo / "plugin-openclaw-mail-manager" / "src" / "index.ts").read_text()
    manifest = json.loads((repo / "plugin-openclaw-mail-manager" / "openclaw.plugin.json").read_text())

    assert settings.contract_version == "1.2.0"
    assert "SKILL_CONTRACT_VERSION=1.2.0" in env_example
    assert 'const DEFAULT_CONTRACT_VERSION = "1.2.0";' in plugin_source
    assert manifest["configSchema"]["properties"]["contractVersion"]["default"] == "1.2.0"
