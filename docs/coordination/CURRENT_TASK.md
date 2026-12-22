# Active task · Phase 1.2C

**AUTHORIZED · VERIFICATION PENDING**

Objective — verify the complete application stack on a disposable standard Linux runner. Prerequisites are the [verified 1.2B backup and runner](IMPLEMENTATION_REPORT.md), [governance](../../AGENTS.md), review of local evidence edits and explicit scope for workflow changes, publication and execution.

## Approved scope and acceptance

Build application images, start all five services with bounded waits and verify six health contracts. Verify authenticated PostgreSQL and isolated persistence across recreation, Redis connectivity and expiry, internal DNS and ports, non-root identities and independent application restarts. Require sanitized diagnostics, isolated cleanup, a test report and evidence-based Docker learning material. Correlate checks to the exact revision. Report PASSED, FAILED, BLOCKED and NOT EXECUTED separately.

No local infrastructure, production credentials, paid resources, deployment, application features or Phase 2. Owner authorized up to three reviewed publications (implementation, one necessary fix, final evidence) and three justified manual integration runs. Automatic Foundation runs permitted. Stop for review before 1.3.

## Working protocol for authorized phases

Inspect context → confirm scope → implement → test → diagnose → fix in scope → retest → self-review → verify security and architecture → update authorized records and learning materials → report. Handle routine troubleshooting autonomously. Escalate material design changes, external effects outside approval, destructive actions, unresolved blockers and phase boundaries.
