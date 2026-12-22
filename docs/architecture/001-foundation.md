# ADR 001 — One lockfile and three process entry points

Accepted for Phase 1. Independent startup and a small dependency surface
matter more now than independent package releases. Keep one non-packaged
uv project, one reusable image definition and three Python module commands.
Share only lifecycle, health and process configuration. Keep future business
routes in their owning packages. Each service can start without another
container. This trades per-service dependency isolation for simpler local
testing. Revisit separate locks if runtimes diverge or image cost becomes
measurable. A process health result establishes no datastore connectivity.
