# OpenClaw Email Assistant: Build Roadmap

## Milestone 1: Foundation (Week 1)
- Define service layout (`api`, `workers`, `dashboard`, `shared`).
- Add configuration and secret management.
- Implement `gws`-based auth/runtime integration (Gmail first).
- Create provider adapter interface + Gmail adapter stub.
- Create database schema migrations.
- Define contract versioning and deprecation policy (`/v1`, payload schemas, compatibility window).
- Stand up feature-flag framework for controlled rollout/rollback.

Exit criteria:
- Account can connect via OAuth.
- Healthcheck endpoint and DB migration pipeline work.
- Compatibility policy is documented and enforced in CI checks.

## Milestone 2: Mail Sync + Insights (Weeks 2-3)
- Implement initial mailbox backfill and incremental sync via `gws`.
- Persist normalized message metadata.
- Build core analytics jobs:
  - usage/fullness %
  - unread and stale thread counts
  - top senders and high-volume categories
- Expose `GET /v1/insights`.
- Add adapter capability registry + provider contract tests.

Exit criteria:
- Dashboard API returns accurate metrics for test inbox.
- Scheduled sync jobs run reliably.
- Capability checks gate provider-specific behavior paths.

## Milestone 3: Safe Bulk Management (Weeks 4-5)
- Build filter DSL for sender/domain/age/folder conditions.
- Implement preview endpoint for bulk actions.
- Implement execute endpoint with:
  - confirmation token
  - idempotency keys
  - audit logs
- Store preview message IDs durably so execution matches what the user reviewed.
- Keep beta deletes recoverable by moving messages to Trash instead of permanent deletion.
- Add folder/label create and message move operations.
- Add backward-compatible schema evolution checks for bulk operation payloads.

Exit criteria:
- User can run "preview then execute" for sender cleanup.
- Every operation is auditable and reversible where possible.
- Older client payloads remain accepted for the defined compatibility window.

## Milestone 4: Safety + Recommendations (Week 6)
- Add safety heuristics and risk scoring.
- Add threshold-triggered cleanup recommendations.
- Add allowlist/denylist controls.
- Add simple rule automation (if condition then action).

Exit criteria:
- Alerts and recommendations appear when thresholds are crossed.
- Risky actions are gated by extra confirmation.

## Milestone 5: OpenClaw Skill/Productization (Weeks 7-8)
- Implement OpenClaw skill command contract.
- Add natural-language intent to structured action mapping.
- Build dashboard UI with inbox health and opportunities.
- Add integration tests (sandbox mailbox), load and retry hardening.
- Add replay tests on historical mailbox snapshots to detect regressions.

Exit criteria:
- End-to-end: user asks in OpenClaw, gets preview, confirms, action executes, dashboard updates.
- Contract compatibility suite passes for current and previous supported version.

## Backlog (Post-MVP)
- Outlook/Microsoft Graph adapter.
- Multi-account support.
- Advanced phishing intelligence integrations.
- Personalization: learned sender preferences and focus score.
- Autonomous weekly cleanup mode with strict safety policy.

## Suggested Initial Stack
- API: FastAPI (Python)
- Jobs: Celery/RQ (Python) or BullMQ (Node)
- DB: Postgres
- Queue/cache: Redis
- Frontend: Next.js
- Auth/session: Provider OAuth + encrypted token store

## Test Strategy
- Unit tests: adapter methods, filter parser, risk scoring.
- Integration tests: provider sandbox mailbox, batch action idempotency.
- E2E tests: OpenClaw command -> preview -> execute -> audit trail.
- Safety tests: destructive action must fail without confirmation.
- Contract tests: OpenClaw payload schema and API backward compatibility.
- Replay tests: run insights/actions against versioned mailbox fixtures before release.
