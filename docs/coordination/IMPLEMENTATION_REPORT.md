# Phase 2 · PostgreSQL engineering · 22 December 2026

Phase 1.3 accepted. The owner authorized implementation, verification, commits and publication. Base 4aa0445 on clean main. The [lab](../learning/phase-02-postgresql.md) covers schema, transactions, configuration, diagnostics and exercises. The six owner decisions are [D25–30](DECISION_LOG.md).

## Changes

- Added shared/database.py, models.py, storage.py and fingerprint.py for independent async pools, typed storage and global retry claims. Adapted shared/foundation.py for application lifespan and bounded database readiness. The gateway owns no database.
- Added alembic.ini, migrations/env.py, migrations/script.py.mako and migrations/versions/0001_storage.py. Added scripts/init_roles.sh, grants.sql and database_checks.py. Updated compose.yaml, .env.example, scripts/verify_infrastructure.py and the manual Docker integration workflow. No change to the multi-stage Dockerfile.
- Added tests/test_database.py and tests/test_fingerprint.py. Updated pyproject.toml and uv.lock for SQLAlchemy 2.1.10, asyncpg 0.32.0 and Alembic 1.20.1. Updated README and all five coordination files. Added the Phase 2 lesson. No tracked deletions.

## Verification

- **PASSED locally** — uv lock check, locked inexact offline sync preserving local packages, uv pip check, Ruff formatting and lint, strict mypy (20 files), 30 pytest cases, Alembic head 0001, Compose config and diff checks. Direct PyPI file downloads failed. Used official metadata and verified six mirror wheels against PyPI SHA-256 before installation. No mirror configuration in the project lock.
- [1c009c4](https://github.com/RituVerma0520/url-shortener/commit/1c009c48dfdaedabcf12010979615df5507da8b2) — [Foundation PASSED](https://github.com/RituVerma0520/url-shortener/actions/runs/51105820531). [Docker FAILED](https://github.com/RituVerma0520/url-shortener/actions/runs/51105818069) after successful migrations. PostgreSQL rejected the excessive length with DataError. The original test expected IntegrityError. Project cleanup passed.
- [637093c](https://github.com/RituVerma0520/url-shortener/commit/637093cc015f037c3cd89f0c9744e76ed58a82dc) — corrected the test to require SQLSTATE 22001 and added rollback, reclamation, timeout and error checks. [Foundation PASSED](https://github.com/RituVerma0520/url-shortener/actions/runs/51106242997) including locked Linux installation and 30 tests.

- [Docker PASSED on 637093c](https://github.com/RituVerma0520/url-shortener/actions/runs/51106241688) in 2m06s. PostgreSQL 17.12 accepted TCP credentials, rejected a bad password and retained committed data. Fresh upgrade, metadata comparison, isolated downgrade, reinstallation, repeated upgrade and second comparison passed. All 11 database cases completed, including 12 competing writers per race, 24 concurrent allocations, digest and expiry constraints, catalog checks, a bounded EXPLAIN, independent reads, role restrictions, rollback gaps, pool exhaustion and reuse. Sequence advancement survived database recreation and service restarts.
- **PASSED infrastructure** — isolated networking, non-root processes, live probes during PostgreSQL outage, read/write readiness failure and recovery, gateway independence and Redis 7.4.12 TTL and recreation loss. Gateway, read and write HTTP success first observed at 2.20, 2.21 and 2.21 seconds from restart command timing. Docker health confirmed at 11.03, 11.01 and 11.00 seconds. Samples include scheduling and polling. Cleanup confirmed no project containers, networks or labeled volumes remained.

## Review limits

Only standard hosted Linux and disposable synthetic data. No payment, deployment, provisioned cloud service or local server installation. Billing was not independently audited. No capacity, durability under disaster or availability guarantee. Production cleanup, alias reuse review, endpoint validation and Redis remain deferred. Readiness tests connectivity. Deployment must separately check schema revision and grants. Phase 1 and Phase 2 learning assessments remain pending.

---

# Phase 1.2C · PASSED · 22 December 2026

Objective — demonstrate the real five-service Docker foundation on a disposable standard Ubuntu 24.04 runner. This evidence synchronization changes documentation only. The integration-tested revision is **4f593f7**.

## Changes, tests and review

- [Implementation](https://github.com/RituVerma0520/url-shortener/commit/14b9c69f81eb4a0fbe60331a311775cb81b8b552) preserved the six 1.2B updates and added the manual workflow and standard-library verifier. [Foundation](https://github.com/RituVerma0520/url-shortener/actions/runs/51030205279) PASSED.
- [First integration](https://github.com/RituVerma0520/url-shortener/actions/runs/51030206343) FAILED to establish wrong-password rejection over loopback. Redis and restart checks NOT EXECUTED on that attempt. Cleanup PASSED.
- [Correction](https://github.com/RituVerma0520/url-shortener/commit/4f593f709d7da5e177fbb01f65156c7c258f88ef) tightened fresh Compose TCP authentication and separated the negative assertions in the script. Local locked sync, Ruff, strict mypy and 11 tests PASSED after correction. [Foundation](https://github.com/RituVerma0520/url-shortener/actions/runs/51030450240) PASSED.
- [Second integration](https://github.com/RituVerma0520/url-shortener/actions/runs/51030452497) PASSED. Three tags shared one image. Five healthy containers, six exact probes, private data ports, service DNS and TCP, gateway-side HTTP, non-root processes, authenticated PostgreSQL persistence, Redis TTL and recreation, independent restarts and scoped cleanup verified. See [Docker evidence and exercises](../learning/phase-01-docker-deep-dive.md#observed-evidence--22-december-2026).
- Updated README, learning guide and coordination records. No project files deleted. Only isolated synthetic test resources removed. No payment information, paid infrastructure, external deployment or local service installation.

## Limits and next action

Health proves initialization only. Peer probes are samples. No application schema, application cache, load test or business readiness claim. See [open decisions](BLOCKERS.md). Await authorization for 1.3.

---

# Phase 1.2B · PASSED · 22 December 2026

Objective — publish a privacy-reviewed backup and establish standard Linux Docker capability. Historical result incorporated into 14b9c69.

## Changes and review

Created the manual capability workflow. Updated ignore rules, README, both learning guides and all five coordination files. No deletions. Initial Git import included 31 reviewed files. No application, governance, Dockerfile, Compose or Foundation workflow changes. No additional push.

Both origin URLs and the active owner matched the intended empty public repository. Corrected the non-noreply identity using a verified GitHub-linked noreply at repository scope and a commit-specific public name. Checked author and committer. No publishable secrets identified. Corrected a trailing whitespace warning before commit. Future commits should recheck identity.

## Evidence

- PASSED — locked sync, Ruff format and lint, strict mypy, 11 local tests, workflow YAML and Bash syntax, staged content checks.
- PASSED — [initial commit](https://github.com/RituVerma0520/url-shortener/commit/14802fa189e61312ee933d27c8b5a1c38be7804f) and tree 2093dd4cc84baec1b1d9d6cd086c53b1c3934e8f matched remote main including every file path, mode and blob.
- PASSED — [Foundation](https://github.com/RituVerma0520/url-shortener/actions/runs/50971993185) on push, 11 tests and Compose validation. The earlier direct download failure did not recur on this runner.
- PASSED — [manual capability](https://github.com/RituVerma0520/url-shortener/actions/runs/50972010392) on hosted Ubuntu 24.04 x86_64. Client and server 28.0.4, Compose 2.38.2, official hello-world pulled, exit 0 and removal verified.
- NOT EXECUTED — full application builds and datastore checks. Await separate 1.2C authorization. No deployment.

The coordinating documents and Docker lesson were subsequently published. See [open decisions](BLOCKERS.md). The published history retains the initial snapshot and earlier failure evidence.

## Reuse

For each authorized update retain these headings, task ID, outcome, objective, file operations, implementation details, test counts, failures, fixes, retests, security review, limitations, learning links, decisions and next action. Preserve failures alongside recoveries in approved permanent documentation and future authorized Git history. Distinguish historical evidence from new observations. Aim for 300–500 words on material changes, with detailed lessons elsewhere.
