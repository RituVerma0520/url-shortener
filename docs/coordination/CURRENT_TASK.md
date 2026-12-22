# Active task · Phase 1.2B

**AUTHORIZED · PRE-PUBLICATION SNAPSHOT**

Objective — establish a privacy-reviewed source backup and demonstrate that this repository can run Docker on a standard GitHub-hosted Linux runner. The owner authorized one initial commit and public push to RituVerma0520/url-shortener on main, automatic Foundation CI and one manual Docker capability dispatch. Additional publications and runs require further permission.

## Prerequisites

Review [state](PROJECT_STATE.md), [governance](../../AGENTS.md) and [open gates](BLOCKERS.md). Confirm the authorized operations individually. The repository previously appeared public and empty. The existing [workflow](../../.github/workflows/ci.yml) triggers on push and pull requests, so resolve workflow execution permission **before** any push.

## Authorized scope and deliverables

1. Confirm repository owner, destination, visibility, remote history and access. Stop on unexpected history or identity mismatch.
2. Inventory publishable files, including untracked and hidden candidates. Review secrets, sensitive data, generated files, ignore coverage and Git author/committer privacy. Produce a sanitized inventory and findings. Resolve disclosures before publication.
3. Only with explicit permission, stage reviewed files and make the initial commit. Public push requires explicit publication authorization. Verify the remote commit and tree against the approved local snapshot and check coverage of intended files.
4. With explicit workflow authorization, use a minimal, bounded, least-privilege standard Linux workflow. Capture runner allocation, Docker client and server versions, Compose version and disposable hello-world execution and removal.
5. Return sanitized evidence, test results, exceptions and a learning report. Update records only if authorized.

## Acceptance and verification

- Confirm the intended repository and private author preferences without exposing personal details. Reconcile the proposed inventory with the actual Git tree. No unresolved exposure findings.
- Verify the published revision and contents remotely. An empty origin or a local commit alone provides no remote backup.
- Correlate run evidence to that revision. Verify the server responds, Compose runs and hello-world exits successfully without retaining its container. Configuration validation alone is insufficient.
- Report each check as PASSED, FAILED, BLOCKED or NOT EXECUTED. Withhold completion if mandatory evidence is missing.

## Boundary

No local Docker or database installation, payment registration, paid runners, account changes, destructive cleanup, deployment, application features or Phase 2 work. Full five-service builds and integration checks belong to 1.2C. Stop after the report for architect review and separate owner approval.

## Working protocol for authorized phases

Inspect context → confirm scope → implement → test → diagnose → fix in scope → retest → self-review → verify security and architecture → update authorized records and learning materials → report. Handle routine troubleshooting autonomously. Escalate material design changes, external effects outside approval, destructive actions, unresolved blockers and phase boundaries.
