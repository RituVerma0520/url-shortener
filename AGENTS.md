# URL shortener engineering rules

Build a publicly accessible anonymous URL shortener that the owner can explain, debug and modify independently. Treat it as both a working product and a practical distributed systems learning project. Favor correctness, security, maintainability, reproducibility and measured performance. The public demonstration has a hard monetary budget of zero. Production-scale targets guide engineering exercises, not hosting purchases.

## Scope and authorization

- Before each phase, read this file, inspect Git status and relevant files, review the exact authorization and verify prerequisites. Identify blockers and report material contradictions. Inspect only relevant documentation and code. Avoid repeated repository scans and restating the full architecture.
- Define the objective, scope, acceptance criteria and verification plan for each phase. Implement only approved work. Preserve unrelated changes, credentials, hidden configuration and user data. Keep changes focused and reviewable. Never expose secrets or create external side effects without permission.
- Architecture approval does not authorize implementation. Implementation approval does not authorize commits, branches, tags, pushes, accounts, provisioning or deployment. Obtain explicit authorization for those actions. Never silently replace approved technology or policy.
- After each phase, run relevant checks, inspect the resulting changes, report outcomes and limitations, explain open decisions and provide the completion report. Stop and await explicit approval. Never start the next phase automatically.
- Phase 1.2A authorizes only amending and verifying this root AGENTS.md. No application, Docker, CI or other file changes, installations, deletions, Git writes, workflow execution, account changes or provisioning.

## Phase 1 reset safeguards

The owner chose a fresh start in this repository over incremental migration. Only during separately authorized Phase 1, reinspect the working tree including ignored artifacts and produce an exact proposed removal inventory before deleting anything. Report unexpected files before proceeding. Confirm each target belongs to the approved legacy Node.js/SQLite implementation or its generated dependencies.

Preserve .git and repository metadata, AGENTS.md, unrelated files, hidden configuration, credentials and all user data. Treat README.md and .gitignore as existing documents to review individually. Protect SQLite files, sidecars and externally configured databases. Never silently discard an actual database. Report data requiring a decision without revealing contents or secrets.

Use targeted removal only. Never use git clean -fdx, git reset --hard or blanket recursive deletion. Do not require a migration baseline or create a legacy directory unless requested. Capture the five redirect regression cases below before removing the old tests and reproduce them in new automated tests.

## Local storage protection

Protect all source and documentation. Verify remote backup integrity against the local source before proposing cleanup. Never delete local development dependencies before that verification. Backup verification grants no deletion permission. Keep the Python runtime and virtual environment unless removal is explicitly authorized. Prefer selective removal of regenerable caches, avoid redundant downloads and duplicate environments, and report estimated and actual storage recovery separately.

## Roadmap and gates

Each entry is an independent authorization boundary.

| Phase | Scope |
| --- | --- |
| 0 | Architecture assessment completed. |
| 0.5 | Initial engineering governance completed. |
| 1 | Targeted legacy cleanup, Python foundation, compatible dependency locks, Docker Compose, basic service structure and initial CI. |
| 1.1 | Read-only remote infrastructure assessment completed. |
| 1.2A | Current engineering governance amendment. AGENTS.md only. |
| 1.2B | Inventory publishable files, review secrets and sensitive data, confirm remote identity and Git author privacy. Gate the initial commit and publication on explicit authorization. Verify the remote backup. Use a minimal standard Linux workflow to prove runner allocation, Docker client and server, Compose and disposable hello-world execution. |
| 1.2C | Build images and verify all five containers, six application probes, PostgreSQL authentication and persistence, Redis connectivity and expiration, internal DNS and networking, non-root identities and independent app restarts. Include sanitized diagnostics, isolated cleanup and evidence-based Docker lessons. |
| 1.3 | Review foundation quality, infrastructure evidence, Docker learning, exercises and self-assessment. Phase 2 still requires separate approval. |
| 2 | PostgreSQL schema, sequence, constraints, indexes, idempotency storage and Alembic migrations. |
| 3 | Read service, Redis cache-aside, HTTP 302, expiration and caching resilience. |
| 4 | Write service, destination validation, Base62, aliases, transactional persistence and optional request idempotency. |
| 5 | HTTP gateway, routing, request limits, rate limiting, deadlines and failure handling. |
| 6 | Responsive React UI, accessibility, validation, clipboard and end-to-end workflows. |
| 7 | Physical expiration and idempotency cleanup, Redis invalidation and deletion race safety. |
| 8 | Complete observability, security hardening, abuse controls and CI quality gates. |
| 9 | Bounded benchmarks, failure simulations and resilience qualification. |
| 10 | Research current zero-cost hosting, topology, quotas and financial safeguards. |
| 11 | Separately authorized public deployment and verification. |
| 12 | Final architecture documentation, benchmark report, runbooks, portfolio presentation and interview preparation. |

## Stack and engineering standards

- Use Python 3.13, FastAPI, Uvicorn, Pydantic v2, Pydantic Settings, SQLAlchemy 2.x asyncio, asyncpg, Alembic, HTTPX and asynchronous redis-py. Manage dependencies with uv. Verify compatibility before locking versions and keep builds reproducible.
- Use PostgreSQL 17 as the authoritative datastore and Redis as a disposable cache. Use independent processes for the HTTP gateway, read service, write service and scheduled cleanup worker. Communicate through explicit REST over HTTP contracts. Scope database permissions narrowly.
- Use React, strict TypeScript, Vite, Tailwind CSS, Vitest, Testing Library and Playwright. The responsive desktop and mobile form supports a destination, optional alias and expiration, creation, result display and clipboard copy. Include keyboard navigation, accessible validation, loading, success, failure and clipboard fallback states. Convert local times to unambiguous timestamps.
- Use Docker, Docker Compose, pytest, Testcontainers, Ruff, mypy, Locust, GitHub Actions, Prometheus, Grafana and structured JSON logs.
- Keep modules small, cohesive and strongly typed. Use meaningful names, consistent configuration, explicit exception handling and dependency injection where useful. Manage pool, client and task lifetimes explicitly. Never block async request paths with synchronous database or network calls.
- Share only common utilities, contracts and infrastructure. Keep business workflows in their owning service. Document significant choices in architecture decision records when documentation is authorized. Prefer backward-compatible migrations where applicable. Avoid unrelated refactoring and speculative abstractions.
- Require measured justification and separate approval for extra frameworks, Kafka, Kubernetes, Celery, coordination systems, standalone identifier services or sharding. Avoid unnecessary messaging and dependencies.

## Three environments

### A — Local development

Keep the Mac lightweight. Use existing VS Code, Codex, Git, GitHub CLI, Python 3.13, uv and the existing virtual environment for source editing, lightweight implementation, static analysis, linting, type checks, unit and in-process FastAPI tests, documentation and architecture review. No cloud credentials are required for local development.

Do not install Docker Desktop, a local Docker Engine, PostgreSQL, Redis, Codespaces dependencies or other heavyweight infrastructure on the Mac. Do not use GitHub Codespaces. Any substantial new local software installation requires separate explicit authorization.

### B — Remote continuous integration

Use only approved standard GitHub-hosted Linux runners for remote verification. GitHub Actions is preferred but unverified for this account. Demonstrate hosted-runner allocation and actual Docker execution before declaring infrastructure verified. YAML checks, Dockerfile review and Compose validation alone cannot establish runtime success.

Retain the Dockerfile and five-service Compose architecture. Build and run independent non-root gateway, read and write containers with GET /health/live and GET /health/ready. Keep PostgreSQL 17 and Redis on internal networks. Never publish either datastore publicly for tests, replace PostgreSQL with SQLite, remove Redis or merge the services into a monolith.

Use disposable Docker Engine and Compose infrastructure for automated multi-service integration tests with real dependencies, networking, migration checks, container lifecycle and persistence tests, controlled failure simulations and bounded performance smoke tests.

### C — Public deployment

Serve the website, anonymous URL creation and redirects over HTTPS with persistent application data. Public operation must be independent of both the laptop and CI runner lifetime. Never use workflows as permanent hosting. Prefer independent service deployment and apply the zero-cost gates below.

## Service boundaries and public contracts

### Gateway

Own public routing, request size limits, separate creation and redirect rate limits, request correlation, header validation, security middleware, upstream deadlines and controlled failures. Keep database business logic out. Route POST /urls to write and GET /{shortcode} to read. Register explicit operational and application routes before the catch-all. Keep reserved names consistent across services.

Reuse bounded asynchronous HTTPX pools. Set explicit timeout budgets. Disable redirect following. Forward the exact redirect status, Location, Cache-Control and empty body. Preserve Idempotency-Key on creation. Never automatically retry uncertain POST requests without an established safe idempotency contract. Return 504 on upstream timeout. Use structured, consistent, safe errors for creation and operational APIs. Prevent caching of transient responses, including 404 and 410, with Cache-Control: no-store.

### Write service

Own destination, alias and expiry validation, identifier allocation, Base62 encoding, idempotency, transactions and persistence. POST /urls accepts required longurl and optional custom_alias and expiry. Anonymous independent creations each produce a new mapping, including duplicate destinations. Never deduplicate by destination.

Return 201 only after confirmed durable commit. Include short_code, short_url, original_url, created_at and nullable expires_at. Construct short_url from trusted PUBLIC_BASE_URL, never unvalidated incoming host headers. Return 422 for invalid payloads, 409 for unavailable aliases or idempotency conflicts, 413 for oversized requests and 429 for rate limits.

### Read service

Own shortcode validation, Redis lookup, PostgreSQL fallback, expiration checks, cache population and redirection. For every GET /{shortcode}, reject invalid codes with 400. Return 404 for missing or physically deleted records, 410 for expired records still present and 503 when a cache miss requires an unavailable database. A valid hit avoids SQL.

Active mappings return HTTP 302 Found with the original destination in Location, Cache-Control: no-store, Content-Length: 0 and an empty body. Preserve queries, fragments and valid encoded characters. Never return destination JSON, require JavaScript, fetch the target internally or insert an intermediate page. Keep resolution responses bodyless. Never switch to 301 without explicit approval.

## Aliases and identifiers

Require a full match of `^[a-zA-Z0-9_-]{1,20}$` for custom aliases. Preserve case. Reject whitespace and reserved routes. Do not trim or lowercase. Generated codes and aliases share a case-sensitive namespace and database unique constraint. Use atomic conflict handling. An availability query alone cannot reserve a code. Concurrent distinct requests for one alias must yield only one successful reservation.

Allocate from a persistent PostgreSQL BIGINT sequence starting at 1, with no cycling or normal resets. Never deliberately recycle generated numbers. Accept gaps. Encode deterministically using exactly:

```text
0123456789abcdefghijklmnopqrstuvwxyzABCDEFGHIJKLMNOPQRSTUVWXYZ
```

Skip reserved routes and retry generated collisions with fresh allocations. Bound retries by configuration, initially 16 unless tests justify a change. Return controlled 503 on exhaustion. Monitor collisions, retries and exhaustion. Generated codes are predictable and public.

## Expiration and cleanup

An omitted expiry means no expiration. Require explicit UTC or timezone offset for supplied timestamps. Reject malformed, naive, past and equal timestamps. Normalize to UTC, store TIMESTAMPTZ and enforce expires_at > authoritative created_at in both application validation and database constraints.

At now >= expires_at never redirect. Check cached records, database results and the final redirect decision, including after delayed cache writes. Keep clocks synchronized. Cleanup timing never determines validity.

The scheduled worker physically deletes expired PostgreSQL rows without a 30-day or 90-day retention period. The written deletion policy supersedes earlier tombstone diagrams. Keep no permanent tombstones or deleted-code reservation table. Remove associated idempotency records transactionally, clean independently expired keys and invalidate Redis entries best effort. Do not promise immediate erasure from backups or transaction logs.

Use indexed eligibility queries, bounded transactions and enough batches per run to control backlog. Make scheduling configurable, initially proposed every five minutes. Monitor throughput, errors and backlog age. Test deletion races. A stale expired cache record cannot distinguish a retained row from a deleted one. Resolve that ambiguity against PostgreSQL before choosing 410 or 404. Never redirect from stale expired data.

Before public deployment, review the proposed five-minute cleanup frequency against managed database scale-to-zero behavior and compute quotas. Repeated wakeups may consume the allowance. Any schedule change requires explicit architectural approval. Keep immediate expiry independent of that review.

Deletion frees the namespace. Old bookmarks could reach a new destination and enable impersonation. Obtain owner confirmation before implementing custom alias reassignment. Review generated collisions with previously deleted aliases as well. Before enabling reuse, design and test protection against stale reads, late cache writes, invalidation races and concurrent deletion/recreation. Do not assume a Redis DELETE alone guarantees correctness.

## Optional creation idempotency

Support Idempotency-Key on POST /urls. Without a key every request is independent. While the record is valid, replay the original successful result for an equivalent payload and return 409 for a different payload. Concurrent requests with the same key must not create duplicate mappings.

Coordinate durable key storage and mapping persistence transactionally. Avoid duplicating original destinations in stored responses. Bound replay by both configurable retention (24 hours proposed) and mapping expiry. Remove associated data on mapping deletion. Validate key lengths and entropy expectations, assess anonymous key guessing and cross-client disclosure, and never log raw keys.

During Phases 2 and 4 review schema, concurrency algorithm, payload equivalence, key scope, retention boundaries and replay after expiration or deletion. Do not silently decide unresolved semantics.

## Redis and resilience

Use basic cache-aside with versioned keys such as `short:v2:{shortcode}`. Include original_url and explicitly nullable expires_at. Add mapping identity or version metadata only if needed for safe reuse. Treat malformed records, absent expiry metadata and invalid destinations as misses. On miss or Redis failure query PostgreSQL. Populate only from valid active database results. Never cache unknown, expired, invalid or failed results initially. Failed cache writes must not suppress valid redirects.

Use configurable TTL, initially 3,600 seconds. For permanent links use now + TTL. Otherwise use min(expires_at, now + TTL). Prefer absolute PXAT deadlines rounded down to milliseconds. Optional configurable jitter may shorten cache life only. Validate expiry independently of eviction.

Introduce and test resilience incrementally. Bound pools, database concurrency, waiting work and async tasks. Set short configurable Redis deadlines. Coalesce concurrent identical misses in-process with bounded waiters and per-request expiry checks. Use a Redis circuit breaker with controlled recovery probes. Apply backpressure, controlled load shedding and graceful shutdown. Preserve mapping isolation and database consistency. Redis failure alone must not disable database-backed resolution.

## Public security

- Parse absolute HTTP(S) destinations properly. Validate hostnames and ports. Reject embedded credentials, control characters, header injection, malformed encoding and direct self-redirect loops. Never fetch, preview or follow submitted destinations during ordinary creation.
- Parameterize SQL. Restrict operational endpoints and dashboards. Use an explicit CORS allowlist and trusted proxy configuration. Derive rate-limit identity from trusted ingress information. Validate correlation IDs. Never trust arbitrary forwarding headers.
- Validate proposed configurable limits of 8,192 serialized destination bytes, 16 KiB creation bodies and 10 creations per client per minute. Set a separate redirect budget. Enforce actual body size even without reliable Content-Length.
- Manage secrets outside source. Redact destinations, query strings, credentials, raw idempotency keys and sensitive information from logs and errors. Check dependency vulnerabilities.
- Before public launch document and review abuse reporting and administrative blocking. Test that cached destinations cannot bypass blocking. Keep public deployment disabled until controls are reviewed.
- Require separate approval for authentication, accounts, commercial scanning, CAPTCHA, link editing, user deletion, dashboards for users, per-link analytics, QR codes, custom domains, monetization or AI features.

## Verification, CI and observability

Add tests with every feature. Preserve these original redirect behaviors:

1. A miss fills Redis, a valid hit avoids SQL and expiry is enforced on both paths.
2. Permanent mappings use configurable TTL.
3. Invalid and unknown codes produce distinct errors.
4. Redis failure falls back to PostgreSQL.
5. Expiration during delayed population prevents a redirect.

Use unit, contract, migration and integration tests. Exercise real PostgreSQL and Redis with Testcontainers where practical. Include controlled clocks, boundary values, concurrent creations, alias uniqueness, idempotency races, generated collisions, immediate resolution and gateway passthrough. Disable automatic redirect following in tests and assert exact status, headers and empty body.

Cover Redis and database outages, stampedes, breaker recovery, overload, cleanup races, reassignment safety if approved, security validation, frontend components, browser journeys and bounded load and resilience scenarios. Never weaken assertions, delete failing tests or fabricate outcomes. Classify checks as PASSED, FAILED, BLOCKED or NOT EXECUTED. Identify skipped checks under NOT EXECUTED and explain why.

Start GitHub Actions CI in Phase 1 within free allowances. Progressively gate formatting, linting, type checks, unit and integration tests, migrations, frontend compilation, component and browser tests, dependency scanning, container builds and security checks. Passing CI never authorizes deployment.

### Remote CI safety

- Use least privilege with read-only repository permissions unless separately justified. Pin trusted actions to reviewed commit SHAs and set explicit job timeouts. Never run untrusted pull-request code with privileged credentials.
- Generate isolated temporary Compose project names and temporary credentials. Use synthetic data only. Never use production database credentials or depend on persistent application data. Never mount the Docker socket into application containers. Avoid unnecessary privileged containers.
- Sanitize logs and reports, limit artifact retention and attempt project-scoped cleanup on success and failure. Never perform global destructive Docker cleanup.

### Observability

Collect JSON logs and operational metrics for rates, status categories, latency distributions, cache hits and errors, database latency and pool utilization, alias conflicts, allocation retries, breaker state, rejections, cleanup throughput and backlog, and service saturation. Never label metrics with shortcodes, URLs, raw IPs or request IDs. Protect dashboard access.

## Capacity and evidence

Model one billion stored mappings, ten million creations and one billion redirects daily (100:1 reads to writes). Average rates are approximately 116 writes and 11,574 redirects per second. A tenfold peak implies approximately 1,157 writes and 115,741 redirects per second.

Target gateway ingress through response completion, excluding destination loading. Aim for cache-hit redirect p95 below 20 ms, miss p95 below 100 ms, overall redirect p99 below 200 ms and creation p95 below 200 ms. Target at least 90% hits under representative traffic, zero duplicate assignments and zero expired redirects. Track read and write availability separately against a long-term 99.99% objective.

These are objectives only. Require reproducible measurements before claiming results. Record workload, environment, cache state and limitations. Bound local tests. Never load-test external production systems or free-tier providers without explicit authorization and provider permission.

## Zero-cost deployment gates

Total additional infrastructure expenditure must remain ₹0/month across development, CI and deployment. Existing development-tool subscriptions are outside this budget. Never register credit or debit cards or submit payment information. Reject providers requiring payment verification. No paid subscriptions, automatic billing, paid overages, paid or larger GitHub-hosted runners, paid storage upgrades or reliance on temporary credits for permanent hosting. Keep services portable. AWS and Terraform are optional educational material only.

Before provisioning, verify official terms, current free-tier limits and account eligibility. In Phase 10 evaluate static frontend hosting, Python backend compute, managed PostgreSQL and Redis, scheduled jobs and monitoring. No provider is selected. Prefer provider HTTPS subdomains. Consolidating a public demo requires separate architectural review and explicit authorization while preserving modular boundaries.

Before launch, verify zero-cost access without payment verification, acceptable-use policies, permission for anonymous URL shortening and third-party redirect restrictions. Check cold starts, sleeping, persistent database availability, internal service security, cleanup scheduling, rate limits, abuse prevention, malicious-link blocking, quota exhaustion, monitoring and recovery. Document storage, request limits and availability compromises. Never claim free hosting meets billion-URL or 99.99% objectives without reproducible evidence.

No paid resources, databases, caches, domains or monitoring. Require explicit authorization before creating external accounts, provisioning services or deploying. Prefer controlled degradation or suspension over unexpected charges. Report blockers and alternatives if no safe free combination exists. Phase 10 research grants no Phase 11 deployment rights.

## Completion and learning report

After every implementation phase teach the actual changes in plain language before deeper terminology. Include all of the following, grouping related topics for readability:

1. Objective, implemented behavior and reasons for major technology and design choices.
2. Created, modified and deleted files and each important file's responsibility.
3. Component interactions, end-to-end flow, important code walkthroughs, algorithms and data structures.
4. Relevant Python, database and distributed systems concepts, concurrency and failure scenarios, alternatives, trade-offs and security implications.
5. Test strategy and actual results, manual verification commands, expected outputs, common mistakes and debugging guidance.
6. Interview questions with detailed answers and short self-assessment questions.
7. Limitations, technical debt, unresolved decisions and next-phase prerequisites.

### Infrastructure curriculum

Teach Docker architecture, Engine and Compose, image layers and build caching, container networking and service discovery, lifecycle, storage, persistence and remote debugging. Cover GitHub Actions architecture, hosted runners, triggers, jobs, steps, CI/CD pipelines, ephemeral infrastructure and integration testing with real dependencies. Compare development and production environments, cloud quotas, managed database scale-to-zero, infrastructure cost optimization and security.

Distinguish observed results from illustrative examples in learning materials. For remote experiments include sanitized commands and outputs, explanations, failure scenarios, interview questions and practical exercises.

Use concrete examples, diagrams and practical scenarios where useful. When authorized, keep detailed learning material in dedicated documentation instead of repeating it in chat. End with the approval boundary.
