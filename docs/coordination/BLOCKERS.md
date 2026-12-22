# Open blockers and decisions

Review only material changes. Move resolved evidence into the [report](IMPLEMENTATION_REPORT.md) during an authorized update. A pending check does not establish failure.

## Immediate gates and dependencies

| ID · category | Severity · phase | Issue and evidence | Options and recommendation | Owner intervention | Status |
| --- | --- | --- | --- | --- | --- |
| B03 Runner eligibility | High · 1.2B | Prior Actions settings were enabled without a run. Account allocation remains unknown. | Use a minimal authorized standard Linux job. If blocked, report evidence and seek review. | Initial run authorized | Awaiting result |
| B04 Infrastructure | High · 1.2B–C | Static Compose validation and native probes cannot prove Docker execution. | Prove Engine, Compose and hello-world first, then complete the separate five-service checks. | Yes for each gate | Depends on B03 |

## Future architectural decisions

| ID · category | Severity · phase | Issue and evidence | Options and recommendation | Owner intervention | Status |
| --- | --- | --- | --- | --- | --- |
| B06 Reassignment | High · 2, 4, 7 | Physical deletion frees codes. Old bookmarks and delayed cache writes create risks. See D19. | Confirm policy before reuse. Require race and invalidation tests or revisit constraints with approval. | Yes | Undecided |
| B07 Hosting | High · 10–11 | No verified independent ₹0 deployment for anonymous redirects and scheduled cleanup. See D20–21. | Check acceptable use, cold starts, quotas, private networking and scale-to-zero. Defer if infeasible. Escalate consolidation or schedule changes. | Yes before any change or provisioning | Unresolved |
| B08 Replay | Medium · 2, 4 | Anonymous key scope and post-expiry replay behavior remain open under D22. | Compare bounded retention and concurrency semantics before schema decisions. Never replay beyond expiration. | Yes for material policy decisions | Pending design review |
