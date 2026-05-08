![Jim moved Dwight's desk](https://media.giphy.com/media/bXuqFRsEZGTlRktcXN/giphy.gif)

# Mail Micro-gement

OpenClaw-powered mailbox assistant rebuilt around the new `gws` Google Workspace CLI.

## What Changed

- Gmail operations now run through `gws` (no direct Gmail API client code in this repo).
- API endpoints execute real Gmail actions: insights, bulk preview/execute, folder creation, and filter rules.
- Bulk actions enforce preview-first workflow, stored message IDs, idempotency, and explicit confirmation.
- Delete actions move messages to Gmail Trash for the beta; permanent deletion is disabled.
- Plugin + API contract moved to `1.2.0`.

## Architecture

- `api/`: FastAPI orchestration API (`/v1`)
- `plugin-openclaw-mail-manager/`: OpenClaw plugin tools (`mail_insights`, `mail_bulk_preview`, etc.)
- `skills/email-manager/`: OpenClaw skill guidance for safe mailbox operations

## Prerequisites

- Python 3.11+
- Node.js 18+
- `gws` CLI installed and authenticated

Install/auth:

```bash
npm install -g @googleworkspace/cli
gws auth setup
gws auth login --scopes gmail
```

## API Setup

```bash
cd api
python -m venv .venv
source .venv/bin/activate
pip install -e .[dev]
uvicorn app.main:app --reload
```

Environment variables (optional):

- `SKILL_CONTRACT_VERSION` (default `1.2.0`)
- `GWS_BINARY` (default `gws`)
- `GWS_ACCOUNT` (optional account override)
- `GMAIL_USER_ID` (default `me`)
- `SQLITE_DB_PATH` (default `.data/mail-manager.sqlite3`)
- `BETA_MAX_EXECUTE_MESSAGES` (default `500`)
- `DESTRUCTIVE_CONFIRMATION_TOKEN` (default `CONFIRM`)
- `ENABLE_PERMANENT_DELETE` (default `false`; beta keeps delete as Trash)
- `PROTECTED_SENDERS` (comma-separated list)

## Plugin Setup

Configure `plugin-openclaw-mail-manager/openclaw.plugin.json` in OpenClaw with:

- `apiBaseUrl` (e.g. `http://localhost:8000`)
- `defaultAccountId`
- optional `contractVersion` (`1.2.0`)

## Safety Model

1. `mail_runtime_status` confirms local API, SQLite, and `gws` readiness
2. `mail_bulk_preview` stores the exact message IDs eligible for one capped batch
3. user reviews impact and safety checks
4. `mail_bulk_execute` only with explicit confirmation token and idempotency key
5. repeat preview/execute for additional batches

For the beta, `delete` means "move to Gmail Trash" so cleanup remains recoverable through
Gmail's normal Trash behavior.

## References

- gws CLI: [https://github.com/googleworkspace/cli](https://github.com/googleworkspace/cli)
- OpenClaw plugin docs: [https://docs.openclaw.ai/tools/plugin](https://docs.openclaw.ai/tools/plugin)
