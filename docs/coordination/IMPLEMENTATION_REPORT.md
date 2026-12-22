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
