# Open blockers and decisions

Review only material changes. Move resolved evidence into the [report](IMPLEMENTATION_REPORT.md) during an authorized update. A pending check does not establish failure.

## Immediate gates and dependencies

No unresolved infrastructure blocker. B04 closed after [successful retest](IMPLEMENTATION_REPORT.md). Phase 1.3 accepted. B08 resolved by D26–29. Await Phase 2 review before Phase 3.

## Future architectural decisions

| ID · category | Severity · phase | Issue and evidence | Options and recommendation | Owner intervention | Status |
| --- | --- | --- | --- | --- | --- |
| B06 Reassignment | High · 2, 4, 7 | Physical deletion frees codes. Old bookmarks and delayed cache writes create risks. See D19. | Confirm policy before reuse. Require race and invalidation tests or revisit constraints with approval. | Yes | Undecided |
| B07 Hosting | High · 10–11 | No verified independent ₹0 deployment for anonymous redirects and scheduled cleanup. See D21 and D30. | Check acceptable use, cold starts, quotas, private networking and scale-to-zero. Defer if infeasible. Escalate consolidation or schedule changes. | Yes before any change or provisioning | Unresolved |
