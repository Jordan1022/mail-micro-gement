import json
import sqlite3
from datetime import UTC, datetime, timedelta
from pathlib import Path
from typing import Any

from app.core.config import settings


def initialize_database() -> None:
    path = _db_path()
    path.parent.mkdir(parents=True, exist_ok=True)
    with _connect() as conn:
        conn.executescript(
            """
            CREATE TABLE IF NOT EXISTS preview_operations (
                preview_operation_id TEXT PRIMARY KEY,
                account_id TEXT NOT NULL,
                operation TEXT NOT NULL,
                filter_json TEXT NOT NULL,
                target_folder TEXT,
                status TEXT NOT NULL,
                created_at TEXT NOT NULL,
                expires_at TEXT NOT NULL,
                estimated_count INTEGER NOT NULL,
                previewed_count INTEGER NOT NULL,
                has_more INTEGER NOT NULL,
                estimated_bytes INTEGER NOT NULL
            );

            CREATE TABLE IF NOT EXISTS preview_messages (
                preview_operation_id TEXT NOT NULL,
                position INTEGER NOT NULL,
                provider_message_id TEXT NOT NULL,
                from_address TEXT NOT NULL,
                subject TEXT NOT NULL,
                sent_at TEXT NOT NULL,
                size_estimate INTEGER NOT NULL,
                PRIMARY KEY (preview_operation_id, provider_message_id),
                FOREIGN KEY (preview_operation_id)
                    REFERENCES preview_operations(preview_operation_id)
                    ON DELETE CASCADE
            );

            CREATE TABLE IF NOT EXISTS audit_events (
                audit_event_id TEXT PRIMARY KEY,
                operation_id TEXT NOT NULL,
                preview_operation_id TEXT NOT NULL,
                idempotency_key TEXT NOT NULL UNIQUE,
                account_id TEXT NOT NULL,
                operation TEXT NOT NULL,
                status TEXT NOT NULL,
                applied_count INTEGER NOT NULL,
                error TEXT,
                request_json TEXT NOT NULL,
                response_json TEXT NOT NULL,
                created_at TEXT NOT NULL,
                completed_at TEXT NOT NULL
            );
            """
        )


def is_database_writable() -> bool:
    try:
        initialize_database()
        with _connect() as conn:
            conn.execute("PRAGMA user_version")
        return True
    except sqlite3.Error:
        return False


def save_preview(
    *,
    preview_operation_id: str,
    account_id: str,
    operation: str,
    filter_query: dict[str, Any],
    target_folder: str | None,
    estimated_count: int,
    previewed_count: int,
    has_more: bool,
    estimated_bytes: int,
    ttl_minutes: int,
    messages: list[dict[str, Any]],
) -> None:
    initialize_database()
    now = _now()
    expires_at = now + timedelta(minutes=ttl_minutes)
    with _connect() as conn:
        conn.execute(
            """
            INSERT INTO preview_operations (
                preview_operation_id, account_id, operation, filter_json, target_folder,
                status, created_at, expires_at, estimated_count, previewed_count,
                has_more, estimated_bytes
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                preview_operation_id,
                account_id,
                operation,
                _to_json(filter_query),
                target_folder,
                "previewed",
                _to_iso(now),
                _to_iso(expires_at),
                estimated_count,
                previewed_count,
                int(has_more),
                estimated_bytes,
            ),
        )
        for position, message in enumerate(messages):
            conn.execute(
                """
                INSERT INTO preview_messages (
                    preview_operation_id, position, provider_message_id, from_address,
                    subject, sent_at, size_estimate
                ) VALUES (?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    preview_operation_id,
                    position,
                    str(message["provider_message_id"]),
                    str(message.get("from_address", "")),
                    str(message.get("subject", "")),
                    str(message.get("sent_at", "")),
                    int(message.get("size_estimate", 0) or 0),
                ),
            )


def get_preview(preview_operation_id: str) -> dict[str, Any] | None:
    initialize_database()
    with _connect() as conn:
        row = conn.execute(
            "SELECT * FROM preview_operations WHERE preview_operation_id = ?",
            (preview_operation_id,),
        ).fetchone()
        if row is None:
            return None
        message_rows = conn.execute(
            """
            SELECT * FROM preview_messages
            WHERE preview_operation_id = ?
            ORDER BY position ASC
            """,
            (preview_operation_id,),
        ).fetchall()

    preview = dict(row)
    preview["filter_query"] = json.loads(preview.pop("filter_json"))
    preview["has_more"] = bool(preview["has_more"])
    preview["messages"] = [dict(message) for message in message_rows]
    return preview


def mark_preview_status(preview_operation_id: str, status: str) -> None:
    initialize_database()
    with _connect() as conn:
        conn.execute(
            "UPDATE preview_operations SET status = ? WHERE preview_operation_id = ?",
            (status, preview_operation_id),
        )


def save_audit_event(
    *,
    audit_event_id: str,
    operation_id: str,
    preview_operation_id: str,
    idempotency_key: str,
    account_id: str,
    operation: str,
    status: str,
    applied_count: int,
    error: str | None,
    request_payload: dict[str, Any],
    response_payload: dict[str, Any],
) -> None:
    initialize_database()
    now = _to_iso(_now())
    with _connect() as conn:
        conn.execute(
            """
            INSERT INTO audit_events (
                audit_event_id, operation_id, preview_operation_id, idempotency_key,
                account_id, operation, status, applied_count, error, request_json,
                response_json, created_at, completed_at
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                audit_event_id,
                operation_id,
                preview_operation_id,
                idempotency_key,
                account_id,
                operation,
                status,
                applied_count,
                error,
                _to_json(request_payload),
                _to_json(response_payload),
                now,
                now,
            ),
        )


def find_audit_by_idempotency_key(idempotency_key: str) -> dict[str, Any] | None:
    initialize_database()
    with _connect() as conn:
        row = conn.execute(
            "SELECT * FROM audit_events WHERE idempotency_key = ?",
            (idempotency_key,),
        ).fetchone()
    if row is None:
        return None
    audit = dict(row)
    audit["request_payload"] = json.loads(audit.pop("request_json"))
    audit["response_payload"] = json.loads(audit.pop("response_json"))
    return audit


def _db_path() -> Path:
    return Path(settings.sqlite_db_path).expanduser()


def _connect() -> sqlite3.Connection:
    conn = sqlite3.connect(_db_path())
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    return conn


def _now() -> datetime:
    return datetime.now(UTC)


def _to_iso(value: datetime) -> str:
    return value.isoformat()


def _to_json(value: dict[str, Any]) -> str:
    return json.dumps(value, sort_keys=True, separators=(",", ":"))
