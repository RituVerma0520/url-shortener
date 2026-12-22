# URL shortener · project state

**22 December 2026 · Phase 1.3 accepted. Phase 2 implemented.** See [current task](CURRENT_TASK.md) and [evidence](IMPLEMENTATION_REPORT.md).

Build a public anonymous shortener that the owner can operate, explain and modify. The project doubles as a distributed systems learning lab.

## Start here

Authority, highest first: explicit owner decisions and authorization → [AGENTS.md](../../AGENTS.md) → approved architecture and [decision records](DECISION_LOG.md) → authorized task → implementation and verification reports. These files convey state only. A plan, architect recommendation or report never grants permission.

The owner decides major issues and phase approvals. The architect reviews design and results. Codex implements, tests, fixes and documents within scope, then returns [evidence](IMPLEMENTATION_REPORT.md) for review. Check [blockers](BLOCKERS.md) before starting. Share the same file revision with reviewers. File edits do not trigger another session.

## Implementation and evidence

- **Implemented** — three independently runnable Python 3.13 FastAPI services, validated configuration, JSON lifecycle logs, live and ready probes, one Dockerfile, five-service Compose definition and initial CI configuration. See [ADR 001](../architecture/001-foundation.md).
- **Previously tested** — 11 foundation tests passed and six native HTTP probes succeeded. Those earlier probes covered application initialization only. See [foundation lab](../learning/phase-01-foundation.md).
- **Infrastructure** — Compose configuration previously validated. Standard hosted Linux, Docker client/server 28.0.4, Compose 2.38.2 and hello-world verified. Hosted integration passed on 4f593f7 for images, five containers, network, six probes, PostgreSQL persistence, Redis expiry, restarts and cleanup. Phase 2 adds PostgreSQL storage and database-aware readiness. Redis application integration remains deferred.
- **Public deployment** — none. No creation, redirect, cleanup or frontend functionality yet. The [redirect regressions](../testing/redirect-regression-spec.md) remain specifications.
- **Backup** — main at 14802fa189e61312ee933d27c8b5a1c38be7804f matched all 31 remote files. Implementation 14b9c69 preserved 1.2B evidence. Corrective build 4f593f7 passed integration. The following documentation-only snapshot records those results. Preserve source, docs and dependencies. Verify remote integrity before proposing cleanup. Removing Python or its environment needs explicit approval.

## Direction and milestones

Completed assessment and governance (0–0.5), foundation implementation (1), remote assessment (1.1) and governance amendment (1.2A). Keep the Mac lightweight with existing Python, uv, Git and editor tools. Use only standard GitHub-hosted Linux runners for disposable Docker verification. No local infrastructure installs or Codespaces. Additional infrastructure budget ₹0/month, no payment details, paid overages or promotional dependency.

- **1.3** — accepted. Introductory assessment attempted. Service boundaries and cache fallback partially understood. Revise isolation and persistence. Capacity estimation introduced. Further assessment pending.
- **2** — PostgreSQL 17, SQLAlchemy, asyncpg, Alembic and D25–30 implemented within scope.
- **3–5** — Redis cache-aside, creation and HTTPX gateway remain future work.
- **6–9** — React, strict TypeScript, Vite and Tailwind, physical cleanup, security, Prometheus/Grafana and bounded Locust testing. Reassignment remains undecided.
- **10–12** — validate independent free hosting and cleanup costs, separately approve deployment, then prepare final reports and runbooks. No provider or consolidation approved.

Each phase requires its own authorization. Follow the [roadmap](../../AGENTS.md#roadmap-and-gates) for full scope.
