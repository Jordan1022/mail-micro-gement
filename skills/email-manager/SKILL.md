---
name: email-manager
description: AI mailbox management and operations skill for analyzing inbox health, planning safe bulk mailbox actions, creating folders/rules, and executing approved cleanup workflows. Use when users ask for email insights, sender/domain cleanup, inbox capacity guidance, spam/safety review, or mailbox automation.
---

# Email Manager

Use registered tools in this order for safe operations:

1. Run `mail_runtime_status` before touching a real mailbox.
2. Run `mail_insights` to summarize mailbox state before proposing changes.
3. Run `mail_bulk_preview` for any bulk action request.
4. Explain safety checks, impact, and whether more batches remain.
5. Run `mail_bulk_execute` only after explicit user confirmation.
6. Use `mail_folder_create` and `mail_rule_create` to implement persistent organization rules.

Safety requirements:
- Never skip preview for archive/delete/move actions.
- Treat sender/domain deletes as destructive and require explicit confirmation.
- For beta, delete means move to Gmail Trash; do not permanently delete mail.
- For this repo defaults, use confirmation token `CONFIRM` unless overridden by server config.
- Prefer reversible actions (archive/move) if user intent is ambiguous.
- Repeat preview/execute in capped batches for large inbox cleanups.
- Surface suspicious/spam patterns and advise quarantine over deletion when uncertain.

Compatibility requirements:
- Include `skill_contract_version` in all API payloads.
- Use contract version `1.2.0`.
- If the API reports contract mismatch, request migration/retry instead of forcing execution.
