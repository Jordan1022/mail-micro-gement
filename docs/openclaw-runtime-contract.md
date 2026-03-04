# OpenClaw Runtime Contract Decisions (2026-03-04)

## Decision Summary
- Backend stack: FastAPI (Python 3.11+).
- OpenClaw integration model: in-process plugin extension + skill folder.
- Command model: Agent tools are primary interface; gateway method used for plugin status/introspection.
- Compatibility model: semantic versioned contract (`skill_contract_version`) + versioned REST API (`/v1`).

## OpenClaw Runtime Expectations (Chosen)
### Plugin discovery and manifest
- Use `package.json` `openclaw.extensions` to register extension entrypoint(s).
- Include `openclaw.plugin.json` with `id`, `name`, `description`, `version`, and `skills`.
- Define `configSchema` in manifest so OpenClaw validates config before plugin code runs.

### Registration model
- Register tools with `registerTool(...)` and JSON schema parameters.
- Mark side-effect tools as optional (`{ optional: true }`) so the model can skip execution unless needed.
- Register `mailmanager.status` via `registerGatewayMethod(...)` for operational diagnostics.

### Naming conventions
- Keep tool names `snake_case`.
- Use gateway method names in `pluginId.action` form.

## Public Standards Applied
- API contract: OpenAPI 3.1 (FastAPI-generated OpenAPI docs).
- Schema contract: JSON Schema 2020-12 for tool params/config schemas.
- Versioning: Semantic Versioning 2.0.0 for contract and plugin version fields.

## Compatibility Policy
- Backward-compatible additions only within `/v1`.
- Breaking changes require parallel `/v2` and deprecation window.
- Plugin and API both include contract version, and execution is blocked on mismatch.
- Add contract tests + replay tests before release.

## Primary References
- OpenClaw plugin system and API: https://docs.openclaw.ai/plugins
- OpenClaw plugin manifest: https://docs.openclaw.ai/plugins/manifest
- OpenClaw plugin agent tools: https://docs.openclaw.ai/plugins/agent-tools
- OpenAPI 3.1: https://spec.openapis.org/oas/latest.html
- JSON Schema (draft 2020-12): https://json-schema.org/draft/2020-12
- Semantic Versioning 2.0.0: https://semver.org/
