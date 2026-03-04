---
name: email-manager
description: AI mailbox management and operations skill for analyzing inbox health, planning safe bulk mailbox actions, creating folders/rules, and executing approved cleanup workflows. Use when users ask for email insights, sender/domain cleanup, inbox capacity guidance, spam/safety review, or mailbox automation.
---

# Email Manager

Use registered tools in this order for safe operations:

1. Run `mail_insights` to summarize mailbox state before proposing changes.
2. Run `mail_bulk_preview` for any bulk action request.
3. Explain safety checks and impact from preview results.
4. Run `mail_bulk_execute` only after explicit user confirmation.
5. Use `mail_folder_create` and `mail_rule_create` to implement persistent organization rules.

Safety requirements:
- Never skip preview for archive/delete/move actions.
- Treat sender/domain deletes as destructive and require explicit confirmation.
- Prefer reversible actions (archive/move) if user intent is ambiguous.
- Surface suspicious/spam patterns and advise quarantine over deletion when uncertain.

Compatibility requirements:
- Include `skill_contract_version` in all API payloads.
- If the API reports contract mismatch, request migration/retry instead of forcing execution.
