# OpenClaw Runtime Contract Decisions (2026-03-05)

## Decision Summary

- Backend stack: FastAPI (Python 3.11+)
- Mail execution runtime: `gws` CLI (`@googleworkspace/cli`) for Gmail operations
- OpenClaw integration model: in-process plugin extension + skill folder
- Command model: Agent tools are primary interface; gateway method used for plugin status/introspection
- Compatibility model: semantic versioned contract (`skill_contract_version=1.2.0`) + versioned REST API (`/v1`)

## OpenClaw Runtime Expectations

### Plugin discovery and manifest

- Use `package.json` `openclaw.extensions` to register extension entrypoint(s)
- Include `openclaw.plugin.json` with `id`, `name`, `description`, `version`, and `skills`
- Define `configSchema` in manifest so OpenClaw validates config before plugin code runs

### Registration model

- Register tools with `registerTool(...)` and JSON schema parameters
- Mark side-effect tools as optional (`{ optional: true }`) so the model can skip execution unless needed
- Register `mailmanager.status` via `registerGatewayMethod(...)` for diagnostics

### Naming conventions

- Tool names use `snake_case`
- Gateway method names use `pluginId.action` form

## gws CLI Contract

- CLI command shape: `gws <service> <resource> [sub-resource] <method> [flags]`
- All API calls in backend use `--format json`
- Gmail methods used:
  - `gmail users messages list/get/batchModify`
  - `gmail users messages trash` for beta delete actions
  - `gmail users labels list/create`
  - `gmail users settings filters create`
  - `gmail users getProfile`

Beta delete policy:
- OpenClaw/API `operation=delete` maps to Gmail Trash, not permanent deletion.
- Permanent `batchDelete` is not used by the beta cleanup workflow.
- Execute requests include an `idempotency_key` so a retried tool call returns the original result.

## Public Standards Applied

- API contract: OpenAPI 3.1 (FastAPI generated)
- Schema contract: JSON Schema 2020-12 for tool params/config schemas
- Versioning: Semantic Versioning 2.0.0 for contract and plugin versions

## Compatibility Policy

- Backward-compatible additions only within `/v1`
- Breaking changes require parallel `/v2` and deprecation window
- Plugin and API both include contract version, and execution is blocked on mismatch
- Contract `1.2.0` adds durable preview snapshots, execute idempotency, readiness checks, and recoverable Trash-based delete behavior.

## Primary References

- OpenClaw plugin system: [https://docs.openclaw.ai/tools/plugin](https://docs.openclaw.ai/tools/plugin)
- OpenClaw plugin manifest: [https://docs.openclaw.ai/tools/plugin/manifest](https://docs.openclaw.ai/tools/plugin/manifest)
- OpenClaw agent tools: [https://docs.openclaw.ai/tools/plugin/agent-tools](https://docs.openclaw.ai/tools/plugin/agent-tools)
- gws CLI README: [https://github.com/googleworkspace/cli](https://github.com/googleworkspace/cli)
- OpenAPI 3.1: [https://spec.openapis.org/oas/latest.html](https://spec.openapis.org/oas/latest.html)
- JSON Schema 2020-12: [https://json-schema.org/draft/2020-12](https://json-schema.org/draft/2020-12)
- Semantic Versioning 2.0.0: [https://semver.org/](https://semver.org/)
