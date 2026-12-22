# URL shortener · project state

**22 December 2026 · Coordination checkpoint complete.** Last completed roadmap phase 1.2A. Current [1.2B](CURRENT_TASK.md) authorized. This snapshot precedes the initial push. Check the remote revision and Actions results for later evidence.

Build a public anonymous shortener that the owner can operate, explain and modify. The project doubles as a distributed systems learning lab.

## Start here

Authority, highest first: explicit owner decisions and authorization → [AGENTS.md](../../AGENTS.md) → approved architecture and [decision records](DECISION_LOG.md) → authorized task → implementation and verification reports. These files convey state only. A plan, architect recommendation or report never grants permission.

The owner decides major issues and phase approvals. The architect reviews design and results. Codex implements, tests, fixes and documents within scope, then returns [evidence](IMPLEMENTATION_REPORT.md) for review. Check [blockers](BLOCKERS.md) before starting. Share the same file revision with reviewers. File edits do not trigger another session.

## Implementation and evidence

- **Implemented** — three independently runnable Python 3.13 FastAPI services, validated configuration, JSON lifecycle logs, live and ready probes, one Dockerfile, five-service Compose definition and initial CI configuration. See [ADR 001](../architecture/001-foundation.md).
- **Previously tested** — 11 foundation tests passed and six native HTTP probes succeeded. Readiness covers application initialization only. See [foundation lab](../learning/phase-01-foundation.md).
- **Infrastructure** — Compose configuration previously validated. Hosted runner allocation, image builds and real database/cache integration remain unverified. Public origin confirmed empty with Actions enabled before initial publication.
- **Public deployment** — none. No creation, redirect, cleanup or frontend functionality yet. The [redirect regressions](../testing/redirect-regression-spec.md) remain specifications.
- **Pre-commit snapshot** — main, no commits, 25 untracked project files before this checkpoint and 31 including these records and the manual workflow. No verified remote backup. Preserve source, docs and dependencies. Verify remote integrity before proposing cleanup. Removing Python or its environment needs explicit approval.

## Direction and milestones

Completed assessment and governance (0–0.5), foundation implementation (1), remote assessment (1.1) and governance amendment (1.2A). Keep the Mac lightweight with existing Python, uv, Git and editor tools. Use only standard GitHub-hosted Linux runners for disposable Docker verification. No local infrastructure installs or Codespaces. Additional infrastructure budget ₹0/month, no payment details, paid overages or promotional dependency.

- **1.2B–1.3** — publication safety and runner proof, full container verification, learning and readiness review.
- **2–5** — PostgreSQL 17, async SQLAlchemy/asyncpg and Alembic, Redis cache-aside, creation and HTTPX gateway. Resolve idempotency semantics before persistence.
- **6–9** — React, strict TypeScript, Vite and Tailwind, physical cleanup, security, Prometheus/Grafana and bounded Locust testing. Reassignment remains undecided.
- **10–12** — validate independent free hosting and cleanup costs, separately approve deployment, then prepare final reports and runbooks. No provider or consolidation approved.

Each phase requires its own authorization. Follow the [roadmap](../../AGENTS.md#roadmap-and-gates) for full scope.
