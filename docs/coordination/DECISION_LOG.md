# Architecture decision log

The [engineering rules](../../AGENTS.md) govern every row. References below name sections of that file unless linked elsewhere. Accepted means an approved direction, independent of implementation status. Alternatives are comparison points only.

## Accepted decisions

| ID and topic | Decision and reason | Alternative | Consequence and reconsideration trigger | Reference |
| --- | --- | --- | --- | --- |
| D01 Runtime | Python 3.13 and FastAPI for typed async HTTP | Legacy Node.js | Verify locked compatibility. Review at runtime end of support. | Stack |
| D02 Boundaries | Independent gateway, reader and writer for distinct responsibilities and scaling | Monolith | More network hops. Review measured gateway overhead. | Service boundaries |
| D03 Storage | PostgreSQL 17 owns durable uniqueness and transactions | SQLite | Requires bounded pools. Review measured connection or storage pressure. | Stack |
| D04 Cache | Disposable Redis cache-aside reduces lookup traffic | SQL on every request | Enforce TTL and database fallback. Review hit rate and outage load. | Redis and resilience |
| D05 Allocation | Atomic PostgreSQL BIGINT sequence plus specified Base62 for compact concurrent issuance | Separate ID service | Predictability, gaps and bounded collision retries. Review contention or exhaustion. | Aliases and identifiers |
| D06 Access | Anonymous independent creations for public use, duplicate destinations allowed | Accounts or deduplication | Abuse controls essential. Review before launch and after abuse incidents. | Write service and public security |
| D07 Aliases | Case-sensitive 1–20 ASCII letters, digits, underscore or hyphen. Reserve routes and enforce database uniqueness | Separate namespaces | Conflicts return 409. Review route changes and collision rates. | Aliases and identifiers |
| D08 Expiry | Optional timezone-aware UTC expiry for immediate enforcement on hits and misses | Cleanup-only checks | Recheck before redirect. Review clock drift and boundary failures. | Expiration and cleanup |
| D09 Deletion | Physically remove expired rows and associated idempotency data, invalidate Redis best effort to minimize retention | Permanent tombstones | 410 while retained, 404 after removal absent recreation. Review reuse risk before enabling reassignment. | Expiration and cleanup |
| D10 Idempotency | Optional durable transactional key prevents duplicate retries | Unconditional POST retry | Different payload conflicts. Bound replay by expiry. Review transaction and replay details in 2 and 4. | Optional creation idempotency |
| D11 Containers | Retain five-service Docker Compose for reproducible integration | Native infrastructure installs | Non-root apps and private data ports. Review measured build or isolation failures. | [ADR 001](../architecture/001-foundation.md), environment B |
| D12 CI | Standard GitHub-hosted Linux only for disposable verification to avoid local infrastructure | Local Docker | Basic allocation and Docker execution verified in 1.2B. Five-container infrastructure verified at 4f593f7. Reassess if blocked, without bypassing restrictions. | Remote CI safety |
| D13 Local tools | Existing Python, uv, virtual environment, editor and Git tools conserve storage | Duplicate environments | Local tests cannot prove container behavior. Review before any substantial install. | Environment A and storage protection |
| D14 Budget | ₹0/month additional infrastructure to prevent costs | Paid compute or overages | Suspend on exhaustion. Recheck terms and quotas before provisioning. | Zero-cost deployment gates |
| D15 Payment | Prohibit card registration and payment information to prevent automatic charges | Card-verified tiers | Reject any provider introducing payment verification. | Zero-cost deployment gates |
| D16 Hosting | Defer provider choice until Phase 10 to verify terms and viability | Early provisioning | Independent public services preferred. Reassess feasibility against free limits. | Environment C and deployment gates |
| D17 Scale | Billion mappings and 99.99% availability guide engineering | Free-tier production guarantees | Require reproducible evidence. Review benchmarks and availability separately. | Capacity and evidence |
| D18 Redirects | Empty HTTP 302 with Location and no-store preserves expiration control | Cacheable 301 | Gateway must pass through. Changing strategy requires explicit approval. | Read service and gateway |
| D23 Publication | Owner approved one reviewed initial public commit and push, automatic CI and one manual capability run to establish backup and runner evidence | Keep only local files | Initial publication and both runs completed. Further publication or reruns need approval. Stop on identity or privacy conflict. | Phase 1.2B authorization and Scope and authorization |
| D24 CI database authentication | Require SCRAM on TCP at fresh initialization and verify wrong-password rejection through service DNS | Loopback-only success test | Existing data directories require separate review. Reassess when introducing restricted application roles. | [1.2C report](IMPLEMENTATION_REPORT.md) |

## Open decisions

| ID and status | Question and reason | Options and consequence | Review point and authority |
| --- | --- | --- | --- |
| D19 Unresolved | May deleted codes be reassigned? Old links could change targets. | Permit with race protections or revisit reservation policy. Neither approved. | Before reuse, owner decision under Expiration and cleanup |
| D20 Proposed | Five-minute cleanup may keep managed compute awake. | Retain proposal or request schedule change. Expiry stays immediate. | Before deployment, explicit architectural approval for changes |
| D21 Unresolved | Which hosting meets payment, policy, security and uptime constraints? | Evaluate independent services first. Consolidation needs separate review and approval. Defer launch if unsuitable. | Phases 10–11, zero-cost deployment gates |
| D22 Proposed | How long and under what key scope may anonymous clients replay? | Evaluate 24 hours or another approved bound, never beyond mapping expiry. Review disclosure and concurrency risks. | Phases 2 and 4, optional creation idempotency |
