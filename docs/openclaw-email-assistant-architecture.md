# OpenClaw Email Assistant: Architecture v0.1

## 1) Product Intent
Build an OpenClaw skill/plugin/tool that acts as an AI email operations assistant:
- Read and analyze mailbox state continuously.
- Suggest and execute bulk mailbox actions safely.
- Provide a dashboard with inbox health, cleanup opportunities, risk/spam signals, and capacity guidance.

## 2) Scope (MVP)
### In scope
- Gmail first (OAuth via `gws` CLI).
- Mailbox analytics:
  - Inbox fullness/usage and threshold alerts (60%+, 80%+, 95%+).
  - Unread trend, stale thread count, high-volume senders, newsletter/promotional load.
  - Spam/suspicious mail risk flags.
- Bulk actions:
  - Archive/delete all email from sender.
  - Move sender/category to folder/label.
  - Create folder/label and route matching emails.
  - Mark read/unread by filter.
- Safety controls:
  - Dry-run preview before destructive action.
  - Hard confirmation for delete/permanent-delete.
  - Undo (where provider allows) and full audit log.
- OpenClaw command surface + dashboard.

### Out of scope (initially)
- Multi-mailbox unified inbox.
- Fully autonomous deletion without user approval.
- Enterprise compliance features beyond baseline encryption/auditing.

## 3) User Stories
- As a user, I can ask: "Delete all mail from X sender older than 30 days" and get a preview count before execution.
- As a user, I can ask: "Create a folder 'Receipts' and move all invoice emails there."
- As a user, I can see inbox health with top cleanup recommendations.
- As a user, when inbox usage passes 60%, I get targeted cleanup playbooks.
- As a user, suspicious/spammy messages are highlighted with safety recommendations.

## 4) High-Level System Design
```
OpenClaw Skill/Plugin Layer
        |
        v
Orchestrator API (FastAPI)
  |- Provider Adapter Layer (Gmail via gws CLI, Outlook later)
  |- Mail Sync + Indexer (incremental sync)
  |- Insights Engine (rules + optional ML classifiers)
  |- Action Planner (preview + risk checks)
  |- Action Executor (idempotent operations)
        |
        +-> Postgres (metadata, stats, rules, audit)
        +-> Redis/Queue (background sync/jobs)
        +-> Object store optional (attachments metadata)
        +-> Dashboard API/Web UI
```

## 5) Core Components
### A) OpenClaw Integration Layer
Expose explicit skills/commands, for example:
- `mail.analyze`
- `mail.insights`
- `mail.bulk.preview`
- `mail.bulk.execute`
- `mail.rule.create`
- `mail.folder.create`
- `mail.safety.scan`

Expected behavior:
- Parse natural language request.
- Convert to structured action plan.
- Require confirmation token for destructive operations.

### B) Provider Adapter Interface
Create a provider-agnostic interface. Current implementation executes Gmail operations through `gws`:
- `list_messages(filter, page_token)`
- `get_message(id)`
- `batch_modify(ids, labels, remove_labels)`
- `trash_messages(ids)` for beta delete actions
- `batch_delete(ids)` reserved for a future permanently-delete capability
- `create_folder_or_label(name)`
- `get_quota_usage()`
- `watch_or_poll_changes(cursor)`

Implementations:
- `gmail_adapter` (`gws gmail users ...` command execution)
- `outlook_adapter` (phase 2)

Compatibility requirements for adapters:
- Implement a capability registry per provider (`supports_batch_delete`, `supports_undo`, `max_batch_size`, etc.).
- Never hardcode provider assumptions in orchestration logic; gate behavior via capability checks.
- Maintain provider contract tests that run against recorded fixtures and sandbox accounts.
- Add adapter version metadata so behavior changes are tracked and rollbacks are possible.

### C) Sync and Index Service
- Initial backfill: last N months (configurable).
- Incremental sync via provider change cursor (e.g., Gmail history).
- Normalize messages into internal schema.
- Keep lightweight searchable index for sender, thread, category, age, labels.

### D) Insights Engine
Rules + scoring pipeline:
- Inbox Health Score (0-100).
- Capacity score based on quota usage and growth trend.
- Clutter score from promotional/newsletter/redundant notifications.
- Attention score for unread important threads.
- Safety score for suspicious signals (domain mismatch, unusual sender patterns, known spam cues).

Example triggered guidance:
- Usage >60%: suggest top 3 sender-based cleanup candidates.
- Usage >80%: suggest bulk archive + attachment-heavy cleanup.
- Usage >95%: high-priority guided cleanup flow.

### E) Action Planner + Executor
- Planner converts request into explicit filter + operation.
- Dry-run computes impacted count/sample list.
- Executor runs idempotent batched actions with retry policy.
- Log every operation in audit table.
- Provide rollback if provider supports reversible operation.

### F) Dashboard
Views:
- Inbox Health overview.
- Sender Volume matrix.
- Cleanup Opportunities list (estimated reclaimed space/time).
- Safety Alerts panel.
- Automation Rules panel (new rule creation and status).

## 6) Data Model (Postgres)
Suggested tables:
- `accounts` (provider, oauth metadata, sync status)
- `folders` (provider_folder_id, name, type)
- `messages` (provider_msg_id, thread_id, sender, subject, date, size, flags, folder)
- `message_features` (promotion_score, risk_score, category, attachment_bytes)
- `insight_snapshots` (health_score, capacity_pct, clutter_pct, unread_important)
- `cleanup_candidates` (sender/domain filter, count, estimated_bytes, confidence)
- `user_rules` (condition JSON, action JSON, enabled)
- `bulk_operations` (operation type, filter JSON, dry_run, status, counts)
- `audit_events` (actor, action, before/after, timestamp)

## 7) Safety and Trust Standards
- Principle of least privilege for OAuth scopes.
- Encrypt tokens at rest; rotate encryption keys.
- Never perform permanent deletion without explicit confirmation.
- Require dry-run before bulk destructive operations.
- Allowlist critical senders/domains (never auto-delete).
- Spam/safety alerts should be advisory unless user opts into auto-quarantine rule.

## 8) API Surface (Draft)
- `POST /v1/analyze` -> run insight refresh
- `GET /v1/insights` -> current dashboard metrics
- `POST /v1/bulk/preview` -> preview affected messages
- `POST /v1/bulk/execute` -> execute approved operation
- `POST /v1/folders` -> create folder/label
- `POST /v1/rules` -> create automation rule
- `GET /v1/audit` -> operation history

Runtime decisions:
- Backend stack is FastAPI (Python) for API and orchestration services.
- Gmail execution runtime uses `gws` CLI with JSON output (`--format json`).
- OpenClaw integration uses plugin extensions + skill folder with manifest-driven config validation.
- See `docs/openclaw-runtime-contract.md` for concrete plugin/manifest/command contract choices.

Versioning policy:
- Keep API routes versioned (`/v1/...`) and only add backward-compatible fields within a version.
- For breaking changes, ship parallel versions (`/v1` + `/v2`) with deprecation windows.
- Use explicit schema contracts (OpenAPI + JSON schema) for OpenClaw command payloads.

## 9) Forward Compatibility Strategy
- Use a plugin contract layer for OpenClaw commands with semantic versioning (`skill_contract_version`).
- Add a feature-flag system to release new behaviors progressively and disable regressions quickly.
- Store normalized internal enums (message state/category) separately from provider-specific values.
- Add migration-safe persistence:
  - append-only audit events
  - additive-first DB migrations
  - dual-read/dual-write for major model transitions when needed
- Run a compatibility CI suite:
  - API contract tests
  - provider adapter contract tests
  - replay tests against historical mailbox snapshots
- Publish a deprecation policy:
  - announce change
  - keep old path active for defined grace period
  - provide automatic migration checks/warnings in dashboard and logs

## 10) Recommendation/Tip Engine
When mailbox usage or clutter thresholds are crossed, generate structured tips:
- Problem summary (why this matters)
- Suggested actions (1-click previews)
- Expected impact (emails affected, estimated space reduction)
- Safety checks (what is excluded)

## 11) Delivery Plan
### Phase 0 (1 week)
- Repository bootstrap, auth skeleton, provider abstraction, schema migration baseline.

### Phase 1 (2-3 weeks)
- Gmail connector + incremental sync.
- Core insights (usage, sender volume, unread/stale).
- Preview-only bulk actions.

### Phase 2 (2 weeks)
- Execute actions + audit + undo where possible.
- Folder creation + rules engine v1.
- Safety scoring and alerts.

### Phase 3 (2 weeks)
- Dashboard UI and OpenClaw interaction polish.
- Threshold-triggered cleanup playbooks.
- Beta hardening with test mailbox.

## 12) Success Metrics
- Time-to-inbox-cleanup reduced by >50% for pilot users.
- 95%+ action preview accuracy.
- <1% failed batch operations.
- Zero destructive action without confirmation.

## 13) Open Decisions
- Primary storage choice if Postgres is not available.
- Whether to include a local-only mode (privacy-first) in MVP.
- Which spam intelligence source(s) to use initially.
- Required minimum backward compatibility window for API/plugin contracts.
