# Docker lab · URL shortener foundation

Read this alongside [Dockerfile](../../Dockerfile) and [compose.yaml](../../compose.yaml).
Docker commands illustrate Linux runner exercises. Desktop and local examples
explain platform differences only. Do not install local infrastructure.
The 1.2B capability and 1.2C integration jobs are separate. The evidence sections identify what actually ran. Unless explicitly
marked observed, results describe expectations. Use a separate Compose project
for experiments and never reuse a volume containing user data.

## 1. Fundamentals

Run the reader in a Python virtual environment and it uses the Mac's kernel,
system libraries and network. A virtual environment isolates Python imports
and executable selection. It cannot supply PostgreSQL, a Linux filesystem or
an isolated network stack. Docker packages a program with its userspace and
describes how to run it. This reduces differences between laptops and CI.

A container is one or more processes with a constrained view of the machine.
Linux namespaces isolate process IDs, networking and mounts. Control groups
account for and can limit CPU and memory. Processes in separate containers
still share a kernel. A traditional virtual machine boots a separate kernel,
usually with a full guest system and virtual hardware. A virtual environment
can live inside a container, exactly as /app/.venv does here.

macOS runs Darwin. Linux binaries need Linux system calls, so Docker Desktop
runs a Linux VM. On Apple Silicon choose native linux/arm64 images. The VM
can run all five containers without creating five VMs. A working macOS Python
installation proves little about availability of Linux binary wheels.

## 2. From CLI to process

The docker executable is a client. Compose is a plugin or standalone client
that translates YAML into operations. A context selects an Engine endpoint.
Docker Desktop manages the VM, client integration, networking and daemon.
Docker Engine includes the API and dockerd, the daemon handling images,
networks, volumes and container requests. A standalone Compose version check
requires no server. Listing containers does.

Trace docker run --rm hello-world:

1. The CLI parses arguments, chooses a context and asks the Engine to create
   a container over its API. Confirm the endpoint is local before doing this.
2. If absent locally, the image is retrieved from a registry. Docker Hub is
   the default for unqualified images. GHCR supplies our uv build tool.
   Registry manifests select platform-specific layers. Digests check content.
3. The Engine prepares storage and networking. containerd manages container
   execution and delegates low-level setup to an OCI runtime such as runc.
   OCI specifications define portable image and runtime formats.
4. The runtime starts the entry process in its isolation boundaries. Output
   flows back to the terminal. The process exits and --rm removes its container.
   The image remains. A cached hello-world alone cannot prove a fresh pull.

A successful version string proves the CLI exists. A server section in
docker version establishes API communication. A successful fresh pull plus
execution exercises more of the path. None verifies our application.

## 3. Images, layers and lifetime

An image is a read-only filesystem assembled from layer changes plus metadata
such as default command, working directory and user. Multiple containers can
share layers. A separate writable layer captures changes for each container.
Writing to a lower-layer file may require copying it to the writable layer.
An image cache stores downloaded content. The build cache separately reuses
the results of build instructions when inputs match.

Tags such as postgres:17.12-alpine identify releases but publishers can
move them. An immutable digest fixes specific content. Multi-platform index
digests can select architecture-specific manifests. Review digest updates
when stricter reproducibility is needed. A Python lockfile cannot pin a base OS.

Lifecycle: create → start → running → stop → stopped → start again or remove.
An exited main process stops the container. Stop normally sends SIGTERM and
later forces termination if the grace period expires. Restart retains the
same writable layer. Removal discards it. Rebuilding an image does not
automatically replace a running container. Compose up reconciles changes.

## 4. Dockerfile walkthrough

Line numbers refer to the Phase 1 file. Lines 6 and the spacing separate
stages visually. Build instructions execute during build unless marked as
runtime defaults. The build context is the repository root. .dockerignore
starts by excluding everything, reopens the manifest, lock and package trees,
then excludes bytecode, env files and selected key formats. Keep secrets
outside both source trees. A Git ignore rule alone cannot protect a build.

| Line | What happens and why | If omitted or changed |
| --- | --- | --- |
| 1 | FROM Python 3.13.18 slim Bookworm names the build stage build. Debian glibc supports common Linux wheels. | No starting filesystem or named source for line 9. Alpine uses musl and may need different wheels. |
| 2 | COPY takes only /uv from the versioned Astral image. No installer script or uv in the final stage. | Line 5 cannot run unless another verified build-time install supplies uv. |
| 3 | WORKDIR sets /app and creates it if needed. | Relative copies could land elsewhere and the later absolute source path would fail. Absolute paths are an alternative. |
| 4 | COPY places only pyproject.toml and uv.lock before dependency installation. | Missing either defeats locked sync. Copying all code here invalidates the expensive layer after every edit. |
| 5 | RUN creates /app/.venv. --locked rejects drift, --no-dev omits the dev group, --no-install-project leaves our modules to later COPY, --no-cache avoids retaining uv downloads. | Without sync the runtime lacks FastAPI. BuildKit cache mounts could accelerate changed dependency builds. Docker layer caching still works. |
| 7 | A second FROM starts clean on the same Python and OS. | A single-stage build retains tooling and extra files. Different interpreter paths or ABIs can break copied executables. |
| 8 | WORKDIR restores /app in the new stage. | Relative destinations and module imports would depend on the base directory. |
| 9 | COPY --from=build moves the Linux virtual environment to the same absolute path. | Imports fail without installed libraries. Copying a Mac .venv would introduce incompatible binaries and paths. |
| 10 | COPY shared supplies settings, logging and lifespan. | All entry points import shared.foundation. An installed internal package would be an alternative. |
| 11 | COPY services supplies all three Python packages after the dependency layer. | python -m cannot find the selected entry point. Separate images could reduce code exposure but duplicate build definitions. |
| 12 | ENV selects .venv/bin first, suppresses bytecode writes and disables Python stream buffering at runtime. | System Python might lack dependencies, read-only code may reject writes and diagnostics may lag. An explicit interpreter path and -u are alternatives. |
| 13 | USER selects numeric UID and GID 10001 at runtime. Root-owned readable code needs no write access. | The base default is privileged relative to this user. A named unprivileged account helps tools that need a home directory. |
| 14 | CMD sets the default exec-form gateway command. Compose overrides it per service. Python receives stop signals directly and Uvicorn can exit lifespan. | A plain run could inherit the base interpreter command. A shell wrapper must use exec or forward signals correctly. |

The two-stage design narrows the final image. It still depends on public
package access during a cold build. The configured package source must supply the locked
artifacts. Never bypass hash checks or bake access tokens into layers.

## 5. Compose walkthrough

```mermaid
flowchart LR
  H[Runner loopback] -->|8000 to 8000| G
  H -->|8001 to 8000| R
  H -->|8002 to 8000| W
  subgraph N[Runner project bridge]
    G[gateway]
    R[read-service]
    W[write-service]
    P[postgres 5432]
    D[redis 6379]
  end
  P --> V[(project pgdata)]
```

There are no application data connections yet. The bridge provides potential
reachability. No depends_on relationships force unused dependencies to start.

| Lines | Interpretation |
| --- | --- |
| 1–2 | x-app is an extension, not a sixth service. The YAML anchor &app names reusable settings. build: . points to the root Dockerfile and context. |
| 3–5 | environment passes APP_ENV and LOG_LEVEL into each app. Compose substitutes local and INFO for missing or empty host values via :- before startup. |
| 6–7 | BIND_HOST listens on all container interfaces so forwarded traffic arrives. PORT is the string 8000 for every app. Pydantic validates the resulting process environment. |
| 8–12 | Docker runs the CMD array directly. Python urllib requests the internal ready URL with a two-second I/O timeout. HTTP errors cause a nonzero exit. Engine timeout is three seconds, interval ten seconds, five consecutive failures mark unhealthy. No automatic restart policy is configured. |
| 14–18 | services starts the actual definitions. gateway merges *app and runs python -m services.gateway. Host GATEWAY_PORT defaults to 8000 on 127.0.0.1 and maps to 8000 inside. |
| 19–22 | read-service merges the same map, selects services.read and publishes READ_PORT or 8001 to internal 8000. |
| 23–26 | write-service selects services.write. WRITE_PORT defaults to 8002. These are distinct processes and network namespaces. |
| 27–34 | postgres uses 17.12-alpine. POSTGRES_USER and POSTGRES_DB default to shortener. :? rejects missing or empty POSTGRES_PASSWORD at interpolation time, even for some single-service commands. POSTGRES_INITDB_ARGS requests SCRAM for TCP, including loopback. Initialization settings apply only to a fresh data directory. |
| 35–36 | pgdata is mounted at /var/lib/postgresql/data for PostgreSQL 17. The project name scopes the volume. |
| 37–41 | CMD-SHELL runs pg_isready. Double dollars defer expansion to the container shell. Quoted user and DB select the target. Five-second intervals, three-second timeout and ten failures apply. Readiness is not authenticated SQL verification. |
| 42–44 | redis uses 7.4.12-alpine. redis-server gets an empty save schedule, appendonly no, REDIS_MAXMEMORY_MB or 128 followed by mb, and allkeys-lru eviction. Memory pressure can evict even permanent keys. This is a Redis data budget, not a container memory ceiling. |
| 45–49 | The shell pipes redis-cli ping to grep -qx PONG. Exact output determines success with the same timing as PostgreSQL. It does not test expiration. |
| 51–52 | Top-level volumes declares pgdata. Compose creates a default project network implicitly. Neither datastore publishes host ports. |

Compose first interpolates the shell and .env. Only declared environment
entries enter containers. Native Python reads process variables directly.
Use config --quiet to avoid revealing resolved passwords. Never use the
example password for a real database. For isolated verification use a fresh
project name and private temporary password, avoiding any existing .env.

## 6. Networking

A socket belongs to a network namespace. Three separate namespaces can each
listen on 8000. On the host only one process can normally own a particular
address and port. Docker Desktop forwards the loopback-only host mappings
into its VM. A container's 127.0.0.1 refers to itself. A successful internal
probe therefore does not prove the Mac can reach its published port.

Compose creates a project-scoped bridge. Its DNS resolves service names
to current container addresses. Future gateway calls should use
http://read-service:8000 and http://write-service:8000, never the host's
8001 or 8002. Recreated addresses can change. Use names and bounded
connections. A successful lookup proves naming, a TCP handshake proves
a listener, and HTTP or authenticated SQL proves more of the protocol.

## 7. Storage

A named volume has a stable logical name and an independent lifetime. An
anonymous volume has a generated name and may be hard to reconnect after
recreation. A bind mount exposes a particular host path. It is convenient
for live editing but may overwrite host files or hide image contents.
The project copies code at build time and has no source bind mount.

PostgreSQL writes to pgdata. Recreate the database container under the same
project name to test reuse. Save a harmless marker only in a dedicated test
database, record the mount name, recreate, reconnect over TCP and read the
marker. A successful SELECT 1 before and after cannot prove persistence.
Changing projects can select a different volume and make data appear missing.

Redis persistence is disabled. A newly started process has no guarantee of
retaining a key even if a data directory exists. TTL and eviction are separate
ways to lose entries. PostgreSQL will own durable mappings in a later phase.
A volume is still one copy, vulnerable to corruption and host failure.
Backups need independent copies and tested restoration.

## 8. Command cheat sheet

Examples assume your own isolated project, an approved remote Linux Engine
and a private local configuration. Use the same project selection throughout.
Replace ID with a verified container ID. Avoid sharing raw logs or full inspect
output, which may include environment secrets.

| Command | Effect and risk |
| --- | --- |
| docker ps / docker ps -a | List running containers / include stopped ones. |
| docker images | Inspect local images and sizes. Shared layers can make sums misleading. |
| docker pull redis:7.4.12-alpine | Download layers and update the local tag. |
| docker run --rm hello-world | Create and execute a short-lived container, automatically remove it. |
| docker build -t shortener-lab . | Build from the root. Consumes disk and may replace the local tag. |
| docker stop ID | Interrupt one process gracefully, then force stop if necessary. |
| docker start ID | Start the existing stopped container with its old configuration. |
| docker restart ID | Interrupt and restart that same container. |
| docker logs --tail 20 ID | Inspect bounded recent output. |
| docker exec ID id -u | Start an extra command in a running container and check its UID. |
| docker inspect --format '{{.State.Status}}' ID | Select only the required state field. |
| docker stats --no-stream | Sample CPU and memory once. |
| docker network ls / docker volume ls | Inventory networks / persistent storage. |
| docker compose build | Build the three application definitions without starting them. |
| docker compose up -d --wait --wait-timeout 120 | Create or reconcile and wait for health. Replacement can discard writable layers. |
| docker compose ps | Check this project's ports and health. |
| docker compose logs --tail 20 gateway | Inspect recent gateway events. |
| docker compose down | **Destructive to project containers and their writable layers**. Removes the project network and normally preserves named volumes. |

Never add the volume-removal option when preserving data. Avoid system prune,
volume removal, global Redis flushing and broad container removal. Use stop
when retaining a container matters. Never target another project's resources.

## 9. Troubleshooting by layer

### Observed on this checkout

Historical native checks found no local Docker Engine or socket. A project-local executable printed **Docker Compose version
v2.39.4**. Config validation succeeded. Querying running services returned
"Cannot connect to the Docker daemon at unix:///var/run/docker.sock."
The same result outside the restricted shell ruled out a sandbox-only
socket problem. This is not evidence of a broken Dockerfile.

The existing Python environment passed locked sync. A new empty-cache sync
could not download from files.pythonhosted.org, even outside the sandbox.
A fresh mirror installation using the lock export with --require-hashes
installed 30 packages and passed 11 tests. That verifies macOS packages,
not Linux network access. All six native probes returned 200, for example
`{"service":"read","status":"ready"}`. Native processes stopped after testing.

### Diagnosis order

| Symptom | First check and next action |
| --- | --- |
| Command not found | Check command -v docker and Docker.app. Check PATH and the hosted Linux runner image. Leave the Mac unchanged. |
| Daemon unavailable | Check docker context show and docker version server output on the runner. Wait with a deadline. Never broaden socket permissions or enable unauthenticated TCP. |
| Port busy | Identify the listener with lsof -nP -iTCP:8001 -sTCP:LISTEN. Use a different READ_PORT rather than killing someone else's process. |
| Immediate exit | Inspect compose ps -a and bounded logs. Check module name, working directory and validated environment fields. Exit is tied to the main process. |
| Unhealthy | Compare the internal probe with an external curl. Check port, status and timeout separately. The application check tests readiness only. |
| Build failure | Find the first failing Dockerfile step. FROM failures suggest registry, platform, network or disk. COPY failures suggest context or ignore rules. |
| Dependency failure | Distinguish stale lock, missing wheel, certificate error and unreachable artifact URL. Test in a clean environment. Do not weaken TLS or hashes. |
| DNS failure | Check that both containers belong to the same project network and use the Compose service name. Resolve before testing TCP. |
| PostgreSQL failure | Check pg_isready then authenticated TCP psql. A prior pgdata volume keeps original credentials. Never delete it to fix a password mismatch. |
| Redis failure | Check redis-cli ping inside Redis, then a TCP connection from the reader. Host localhost:6379 is intentionally unpublished. |
| Permission denied | Distinguish a host socket problem from UID 10001 writing to a root-owned directory. Grant only a specific required directory in an approved change. |
| Apple Silicon error | Check the image index for linux/arm64 and the Python wheel ABI. Avoid copying macOS executables or forcing amd64 by default. |
| Low disk | Compare df -h . with docker system df when available. Account for installer, VM growth, build layers and volumes. Never prune unrelated data. |
| High memory | Check docker stats --no-stream and host pressure. Redis maxmemory excludes some overhead. Inspect process counts and VM budget before raising limits. |

## 10. Production engineering

The container boundary helps isolate workloads but shares a kernel. Keep
untrusted processes away from the Engine socket, avoid privileged mode,
prefer a non-root user, patch base images and restrict published addresses.
The PostgreSQL bootstrap account has elevated privileges. Future application
connections should use narrower roles. Redis has no authentication in this
isolated local configuration. Other containers on the same network can reach
it. Never publish these defaults to the internet.

CPU quotas constrain scheduling time. Memory limits can trigger termination
when exceeded. A Desktop VM also has a shared resource budget. This Compose
file sets no per-container CPU or memory limits. Select budgets from measured
usage and leave room for PostgreSQL, filesystem cache and builds.

The apps currently hold only process state. Stateless replicas can scale
horizontally behind a load balancer once fixed host ports are removed or
routed through a single ingress. Each replica needs independent readiness.
PostgreSQL is stateful. Launching another writable database on the same
data directory is unsafe. Replication, failover and backups require their
own design. A disposable cache still needs outage planning.

A registry distributes built artifacts. CI can build once, test that image,
scan it and record its digest. CD would promote an approved artifact. The automatic
Foundation workflow checks Python and validates Compose YAML only. It cannot catch
a failed image pull, broken Linux wheel or unhealthy container. Future Docker
smoke checks need bounded waits and project-scoped shutdown.

Kubernetes schedules and reconciles containers across machines. Compose
is sufficient for this single developer environment. A working Mac stack
neither provides public HTTPS nor proves cloud capacity, security or uptime.
Hosting remains separately authorized and subject to the zero-cost boundary.

## 11. Practice and review

### Ten illustrative remote exercises

Use an isolated project with available ports, a temporary generated password and
a running Engine. Keep the same terminal and project name. Do not start
this lab on a nearly full disk. All commands below are illustrative.

1. **Trace interpolation.** Set a unique project name, then compare config
   --services with the five names in the diagram. Never print resolved secrets.

   ```sh
   export COMPOSE_PROJECT_NAME="shortlab-$(uuidgen | tr A-Z a-z)"
   export POSTGRES_PASSWORD="$(openssl rand -hex 24)"
   docker compose config --quiet
   docker compose config --services
   ```

2. **Build twice.** Run docker compose build twice and find cached layers
   in the second run. Explain why changing only services/read should leave
   the dependency layer reusable.
3. **Start one process.** Run docker compose up -d --wait --wait-timeout 120
   read-service, then docker compose ps. Predict which dependencies started.
   Fetch http://127.0.0.1:8001/health/live using curl -i.
4. **Compare scopes.** Start the remaining services using docker compose up
   -d --wait --wait-timeout 120. Compare docker compose port gateway 8000
   with docker compose port read-service 8000. Verify both health paths on
   ports 8000, 8001 and 8002. Expect exact identity, status and no-store.
5. **Resolve peers.** Run this inside the gateway, then repeat from each
   reader and writer. Expect a successful TCP connection for each name.

   ```sh
   docker compose exec -T gateway python - <<'PY'
   import socket
   for name, port in [('postgres', 5432), ('redis', 6379), ('gateway', 8000),
                      ('read-service', 8000), ('write-service', 8000)]:
       with socket.create_connection((name, port), timeout=2):
           print(name, 'connected')
   PY
   ```

6. **Check identity.** Run docker compose exec write-service python -c
   'import os; print(os.getuid())'. Expect 10001. Compare the other apps.
7. **Check SQL over TCP.** In this isolated project use the configured
   credentials without exposing the password on the command line.

   ```sh
   docker compose exec -T postgres sh -ec 'PGPASSWORD="$POSTGRES_PASSWORD" psql -h postgres -U "$POSTGRES_USER" -d "$POSTGRES_DB" -v ON_ERROR_STOP=1 -c "SELECT version(), 1;"'
   ```

8. **Prove persistence.** Only on a new isolated lab database, record
   `SELECT system_identifier FROM pg_control_system();` using the same
   authenticated command. Run docker compose up -d --no-deps --force-recreate
   --wait --wait-timeout 120 postgres. Confirm a new container ID, the same
   volume and the same cluster identifier. This checks cluster continuity
   without adding application tables. A dedicated marker test gives additional
   evidence of user writes surviving recreation.
9. **Watch expiration.** Use a unique key in the disposable lab Redis.
   Expect OK, sample, a positive remaining TTL and finally zero existing keys.

   ```sh
   key="lab:$(uuidgen)"
   docker compose exec -T redis redis-cli SET "$key" sample EX 5 NX
   docker compose exec -T redis redis-cli GET "$key"
   docker compose exec -T redis redis-cli TTL "$key"
   sleep 6
   docker compose exec -T redis redis-cli EXISTS "$key"
   ```

10. **Observe failure isolation.** Record service IDs, stop just the reader,
    probe the writer, start the reader and check readiness again. Compare
    restart with recreate. End with docker compose down only for this lab.
    The named volume remains. Unset POSTGRES_PASSWORD and COMPOSE_PROJECT_NAME
    in the dedicated lab shell. Do not reuse this lab for real data.

### Five debugging scenarios

1. **Compose validates but ps fails.** Parsing needs a client. Check for
   an actual local server on the runner before changing YAML.
2. **The reader is healthy but host 8001 refuses connections.** Inspect
   READ_PORT and published bindings. An internal check sees only container 8000.
3. **A changed database password has no effect.** Initialization already
   occurred. Confirm the volume identity and recover the original credentials
   through the approved secret source. Do not reset storage.
4. **Warm native sync passes but a clean build fails.** Find the failed
   artifact and platform. Test registry access separately from Python package
   access. Cached packages can conceal a network restriction.
5. **Redis answers PONG but a key vanished early.** Check TTL, process restart
   and eviction counters. A memory cap can evict an entry before its deadline.

### Fifteen interview questions and answers

1. **Why use Docker when uv exists?** uv manages Python packages. Docker also
   packages Linux userspace and defines process isolation. Compose connects
   that runtime to separately versioned infrastructure.
2. **Why does macOS need a VM?** Linux images expect Linux kernel calls.
   Desktop supplies one Linux guest shared across containers. Native arm64
   avoids translating instructions but does not replace the Linux kernel.
3. **What can a Compose plugin do without a daemon?** It can parse and validate
   the model and list service definitions. Runtime state comes from the Engine
   API, so ps and up require a reachable endpoint.
4. **How do containerd and an OCI runtime differ?** containerd manages ongoing
   execution and lifecycle. The lower-level runtime applies a container spec
   and creates an isolated process. The CLI talks to the Engine above them.
5. **Why copy the lock before code?** The dependency step depends only on
   earlier inputs. A handler edit changes later source layers without requiring
   another full package installation.
6. **Why copy only the built virtual environment?** It preserves the resolved
   libraries while dropping build tools. Matching Python paths and OS ABI
   prevent broken interpreter links and extension imports.
7. **Why can a tag change?** It is a registry reference that can be reassigned.
   A digest identifies exact content. Digest pins still require deliberate
   updates to receive security fixes.
8. **What happens on shutdown?** Exec form lets Uvicorn receive termination
   and finish lifespan cleanup. Forced termination can interrupt that cleanup,
   so durability must not rely on a final graceful callback alone.
9. **Why use 0.0.0.0 and 127.0.0.1 together?** The former lets the listener
   receive forwarded traffic inside its namespace. The latter limits the Mac
   publishing address. These settings operate at different boundaries.
10. **How does the gateway find a recreated reader?** Resolve read-service on
    the project network. The name stays stable even if the address changes.
    Existing connections may still fail and require bounded recovery.
11. **Why is SELECT 1 insufficient for storage verification?** Every fresh
    cluster can compute it. A persistent identifier or committed unique marker
    across replacement distinguishes reuse from reinitialization.
12. **Why can a healthy database reject the application?** pg_isready detects
    server responsiveness. Authentication, role grants and schema compatibility
    require independent checks using the intended client.
13. **How does a Redis memory limit differ from a TTL?** TTL defines a latest
    normal lifetime. Eviction under memory pressure may remove a key sooner.
    A future reader must tolerate a miss at any time.
14. **Why avoid root in the app?** A compromised process has fewer permissions
    over files and other processes. This complements network isolation and
    restricted mounts. It cannot protect a deliberately exposed daemon socket.
15. **Why can green CI miss a broken container?** Config validation does not
    execute layers or start services. A separate Linux build and bounded smoke
    test must prove that images, ports, users and health work together.

### Self-assessment

1. Which kernel runs the Linux containers on this Mac?
2. Which command lists running containers across the selected Engine?
3. What does --rm leave behind after hello-world?
4. Which file controls Docker context inclusion?
5. Which stage contains uv?
6. Which numeric application UID is intended?
7. Which port does the reader use inside Compose?
8. Which default host port reaches the writer?
9. Which DNS name reaches the reader from the gateway?
10. What does localhost mean inside Redis?
11. Which volume holds PostgreSQL data?
12. What does PONG establish?
13. Which process receives the stop signal in the app?
14. What does --locked guard against?
15. Can a successful health check prove URL creation?

### Answer key

1. Docker Desktop's Linux guest kernel.
2. docker ps.
3. The image and reusable layers.
4. .dockerignore.
5. The build stage.
6. 10001.
7. 8000.
8. 8002.
9. read-service.
10. The Redis container's own loopback.
11. Project-scoped pgdata.
12. A responsive Redis command endpoint.
13. Python running Uvicorn.
14. Silent lockfile changes during sync.
15. No. No creation route exists in this phase.

### Common misconceptions

- A stopped container still has its writable layer. Removal changes that.
- No published port still allows peers on the same network to connect.
- A healthy status alone neither restarts an unhealthy container nor verifies
  the external route.
- A named volume is not an independent recovery copy.
- Free local compute still consumes finite disk, memory and electricity.

### Before Phase 2

- [x] Check project authorization and hosted Engine health.
- [x] Verify image pulls, hello-world, Linux build and five healthy services.
- [x] Probe all six HTTP endpoints through published ports and restart each app.
- [x] Confirm non-root identities, service DNS, TCP and private datastore ports.
- [x] Authenticate to PostgreSQL 17 and verify isolated data across recreation.
- [x] Verify Redis version, PING, write, read, positive TTL and expiration.
- [x] Clean only the disposable CI project, preserving unrelated volumes.
- [ ] Obtain separate approval before implementing any schema.

References: [Mac installation](https://docs.docker.com/desktop/setup/install/mac-install/),
[Docker architecture](https://docs.docker.com/get-started/docker-overview/),
[Compose networking](https://docs.docker.com/compose/how-tos/networking/),
[volumes](https://docs.docker.com/engine/storage/volumes/).

## Phase 1.2B · Remote evidence, 22 December 2026

### From working tree to verified backup

The working tree holds files on disk. The index (staging area) records exactly
what the next snapshot will contain. We selected 31 reviewed paths with
git add -- followed by the explicit list and compared every staged blob to
its working file. A later edit stays local unless staged and committed again.
An initial commit has no parent. It names a root tree, message, author and
committer. Author identifies who wrote the change, committer who recorded it.
Both fields travel with a public push. We verified a GitHub-linked noreply
address, configured only this repository's email, used the public username
for this commit and checked both identities before publication. Recheck
future identities because the name override applied only to this commit.

Pushing main created a remote branch pointing at the commit. A local
origin/main is a cached reference, so we independently queried GitHub for
main and its recursive tree. Matching paths, modes and blob IDs confirmed
all 31 reviewed files. Untracked files, ignored dependencies and later
working-tree edits are outside that backup.

Read-only examples and observed results at publication:

```sh
git rev-parse HEAD
# 14802fa189e61312ee933d27c8b5a1c38be7804f
git rev-parse 'HEAD^{tree}'
# 2093dd4cc84baec1b1d9d6cd086c53b1c3934e8f
git ls-tree -r --name-only HEAD | wc -l
# 31
gh api repos/RituVerma0520/url-shortener/commits/main --jq .sha
# 14802fa189e61312ee933d27c8b5a1c38be7804f
```

### What actually ran

A workflow is a YAML event handler. A trigger starts a run. Each job receives
a runner and runs ordered steps. The push triggered [Foundation](https://github.com/RituVerma0520/url-shortener/actions/runs/50971993185)
on ubuntu-latest. Locked sync, formatting, lint, strict typing, 11 tests
(0.66 s) and Compose validation passed. The manual workflow_dispatch triggered
[Docker capability](https://github.com/RituVerma0520/url-shortener/actions/runs/50972010392)
once on ubuntu-24.04. Both ran the commit above. Independent jobs can finish
in either order. The Docker job finished first.

The capability job checks runner.environment, Linux and the Docker daemon.
It needs no checkout or repository permissions. Bash stops on failure.
Command substitution captures output and propagates a failed exit status.
The job appends selected evidence to the GitHub summary. These observations
come from the combined workflow checks, not a local Docker installation.

| Command or assertion | Observed |
| --- | --- |
| uname -srm | Linux 7.0.0-1020-azure x86_64 |
| docker version | Client 28.0.4, server 28.0.4 |
| docker info with OSType selected | linux |
| docker compose version --short | 2.38.2 |
| docker pull docker.io/library/hello-world:latest | hello-world@sha256:8c1bdbe92e92a6c632bd8ece95b3547a40c7607df1e44fd91f649a030a4abdd1 |
| docker run --rm --pull=never --network none with the retrieved digest | Hello from Docker! Exit code 0 |
| docker ps -a filtered by unique container name | No matching container |

The CLI requests operations from the Engine. Compose is a client that can
describe a multi-container project. The daemon contacted the registry during
pull. The run then used the resolved digest without a second pull. The Engine
prepared a writable layer and isolated process through containerd and the
runtime. The process printed its greeting without external networking.
Automatic removal discarded the container after exit. The image remained
available until the ephemeral runner was discarded. A unique name and an
exact-name filter prevented confusion with other containers.

A registry outage would fail the pull even with a responding daemon. A daemon
failure would prevent the server version check. A nonzero process exit stops
the script before the success summary. A greeting alone cannot prove removal.
No application image, database, integration network or volume was tested.
Phase 1.2C was subsequently authorized separately.

### Five interview questions

1. **Why compare remote trees as well as branch names?** A branch is movable.
   A commit identifies a snapshot and metadata. Comparing the server's full
   tree also checks that every reviewed path, mode and file content arrived.
2. **Why verify two Git identities?** Author and committer can differ because
   of overrides or rebasing. Authentication determines push access separately.
   A successful login cannot guarantee email privacy in commit metadata.
3. **Why separate manual Docker proof from push CI?** The minimal job isolates
   runner, registry and runtime faults from Python installation. Checkout is
   unnecessary for a public sample image, reducing permissions and work.
4. **How can Compose succeed while Docker is broken?** Compose can parse YAML
   and report a version without a daemon. Server version and docker info
   require communication, while a real run tests process creation and exit.
5. **Why inspect the digest after pulling a tag?** Tags can move. The digest
   records the exact pulled content for this run. Reusing it with --pull=never
   avoids silently fetching a different image during the execution step.

### Self-assessment

1. Which Git area selects the next snapshot?
2. What triggered Foundation?
3. Which output proves server contact?
4. Did --rm delete the image?
5. Did this run verify PostgreSQL persistence?

Answers: 1. Index. 2. Push. 3. Docker server version and Engine OS.
4. No, it removed the container. 5. No, that belongs to 1.2C.

### Three read-only exercises

1. Compare git diff --stat and git diff --cached --stat. Explain which
   documentation edits are outside the published tree.
2. Inspect the two run links above and match each event, revision and job
   label. Explain how a queued run differs from an allocated runner.
3. Read the capability workflow. Identify the three independent assertions
   for process exit, greeting and container removal. Predict which fails if
   --rm is omitted. Do not edit or redispatch the workflow.

## Phase 1.2C · Reading the integration experiment

Follow [the manual workflow](../../.github/workflows/docker-integration.yml)
and [the Python verifier](../../scripts/verify_infrastructure.py). This lab
extends the instruction tables above. Read the run evidence below alongside
the function names. No local Engine or datastore installation is needed.

### Why these Compose settings matter

| Lines | Consequence of removal or substitution |
| --- | --- |
| 1–2, 14–26 | The shared anchor keeps three services consistent. Without its merge each service needs a build definition or image and its own settings. An explicit shared image tag is an alternative when releasing one immutable image. Without command overrides every service inherits the gateway CMD. The exact identity checks catch this error. |
| 3–7 | Defaults allow repeatable CI startup. Omitting environment and level passes control to application defaults. Omit the container bind address and loopback inside the container can still pass health while peers fail. Omit PORT and the reader and writer choose different internal ports, breaking these probes and mappings. |
| 8–12 | Without the readiness check a running process might still be initializing. A timeout bounds each request and retries tolerate slow starts. An overly tight interval wastes CPU, especially when spawning Python for every check. A start period could accommodate future slow initialization. |
| 18, 22, 26 | Without publication, runner HTTP clients need a network peer to reach the apps. Removing just the loopback prefix broadens exposure. Host overrides permit isolated parallel work, while this experiment deliberately checks the defaults. |
| 27–34 | Pinning the PostgreSQL major preserves data directory assumptions. The user and database names avoid implicit defaults. Removing the required-password guard defers mistakes to startup. A production service should use a restricted role and secret injection. |
| 35–41, 51–52 | Without a stable named mount, recreating under a new volume can silently yield an empty cluster. A bind mount couples permissions to host paths. Removing the top-level declaration leaves an unresolved volume. Using a single dollar in the shell probe risks premature host substitution. SQL assertions complement the timed readiness check. |
| 42–49 | Pin Redis for consistent expiration behavior. Removing the empty save schedule or enabling append-only logging changes the loss experiment. Without the memory ceiling, heap growth competes with peers. With noeviction, writes may fail under pressure. Without the exact PONG test an error string might be mistaken for readiness. Short timeouts and bounded retries prevent indefinite waits. |

### Reading the script as an engineer

The runner controls Docker from outside the containers. No application gets
the Docker socket. The script creates a fresh password in process memory.
A unique project name scopes its resources. The manual workflow limits job
time and preserves a separate cleanup step for failures. Treat the process
environment as sensitive even for temporary credentials. Never publish full
inspect output. A runner administrator could inspect environment variables.

The script uses Python dictionaries to map app names to host ports, sets for
membership and image identity, and monotonic time for elapsed measurements.
Each docker invocation runs as an argument vector with a deadline. Assertions
stop a failed experiment, so optimized Python is rejected. No sleeps replace
checks. Reader and writer readiness still say nothing about SQL access.

For networking, getaddrinfo proves DNS. A socket handshake proves only a
listener. A gateway-side Python probe requests peer HTTP JSON. It does not
exercise gateway forwarding. SQL and Redis commands execute in the respective
data containers. These protocol tests do not prove application driver setup.

For persistence, a real table is deliberate. A SQL TEMP table would disappear
when its session closes even without a restart. A committed random marker,
different container ID, same mount name and second authenticated read together
test persistence. A wrong-password attempt must yield an authentication
error. A connection timeout would not establish that credentials were checked.

Redis TTL counts down until a key ceases to be visible. The test polls EXISTS
and expects PTTL -2. Eviction under memory pressure can discard data earlier.
Persistence determines whether restarting can recover data from disk. Future
application expiration must reject expired destinations even if Redis retains
an entry. These are four independent mechanisms. The recreation experiment
uses a separate non-expiring value to distinguish data loss from elapsed TTL.

### Lifecycle commands and their limits

| Command | What survives |
| --- | --- |
| docker compose stop | Stops processes, retaining containers, writable layers and volumes. |
| docker compose start | Starts those existing containers, without picking up new image or environment definitions. |
| docker compose restart --no-deps gateway | Restarts only the gateway process in its existing container. Compare IDs and StartedAt timestamps. |
| docker compose up -d --force-recreate --no-deps postgres | Replaces that container and its writable layer. Its named volume is attached again. |
| docker compose down | Removes project containers and the default network. Named data remains. |
| docker compose down -v | Also removes declared named and attached anonymous volumes. Destructive, only for isolated scratch resources here. |
| docker image rm IMAGE | Removes a tag or eligible image, independent of database volume contents. Shared layers may remain. |
| docker volume rm VOLUME | Deletes an unused volume and its stored data. Never use on a real database as a troubleshooting shortcut. |

The restart probe uses a background thread for the blocking restart while
the main thread samples peer HTTP. Container identity and start timestamps
catch an unexpected peer restart between samples. Brief unsampled disruptions
remain possible. A health transition can lag actual HTTP readiness by one
probe interval. Neither a single snapshot of CPU and memory nor sampled
availability is a production benchmark.

### Review exercises and answer key

Use the fifteen core interview questions plus the five publication questions
above for twenty interviews. The ten numbered remote exercises and five
debugging scenarios remain illustrative unless explicitly observed below.

16. Why assert a different PostgreSQL container ID?
17. Which negative test demonstrates authentication?
18. Why use a non-expiring key before Redis recreation?
19. Why compare peer start times as well as IDs?
20. What can survive a normal Compose down?

**Answer key, 16–20**

16. It rules out reading from the same still-running database container.
17. An incorrect password over TCP must produce a password rejection.
18. Expiry would otherwise be another explanation for a missing key.
19. A restarted peer keeps its ID but receives a new start time.
20. Named volumes and built images can survive removal of project containers.

### Observed evidence · 22 December 2026

The [first run](https://github.com/RituVerma0520/url-shortener/actions/runs/51030206343)
on 14b9c69 failed at the negative PostgreSQL login check after successful
build, startup, HTTP and networking. The test used the database container's
own loopback. A successful query over a potentially trusted local interface
cannot prove the password was checked. The original combined assertion
did not distinguish unexpected acceptance from a different error. We did
not retain the first cluster's authentication rules. Cleanup passed.

The [corrective revision](https://github.com/RituVerma0520/url-shortener/commit/4f593f709d7da5e177fbb01f65156c7c258f88ef)
sets --auth-host=scram-sha-256 on first initialization, uses the postgres
DNS name for TCP and checks the active cluster for host trust rules. It
separates a successful wrong-password login from an unrelated failure.
Changing initialization arguments does not rewrite a preexisting volume.
Never discard real data to apply this setting.

The [second run](https://github.com/RituVerma0520/url-shortener/actions/runs/51030452497)
tested that revision. A later documentation commit records these observations.
Command excerpts omit working credentials, generated identifiers and wrapper
arguments. The actual script is the reproducible procedure.

| Experiment and command | Observed result |
| --- | --- |
| A · docker compose build --pull, then build gateway | Base and uv stages succeeded. Eight cached steps on repeat including lock sync, virtual environment and source copies. |
| A · docker image inspect and Python probes | All three tags resolved to one image ID beginning 8c5d143c8bca. Linux amd64, 131,586,523 bytes (125.49 MiB), Python 3.13.18, /app and .venv. Module commands matched. No extra /app entries beyond .venv, shared and services. No pytest, Ruff or mypy modules. |
| B · docker compose up -d --no-build --wait --wait-timeout 150 | 14.58 s including pulls. Five running, healthy, restart counts zero. |
| C · HTTPConnection GET /health/live and /health/ready | 8000 gateway, 8001 read and 8002 write each returned 200 with exact service/status JSON, no-store and no Location. |
| D · network inspect, getaddrinfo, HTTP and socket probes | One project bridge. Every app resolved all five names. Gateway reached reader and writer readiness. Both reached PostgreSQL TCP, reader reached Redis TCP. Loopback host ports mapped to 8000. Neither store published a port. |
| E · psql -h postgres, SELECT 1, wrong password and recreation | PostgreSQL 17.12 accepted valid credentials and rejected invalid ones. ID 62b6f1899271 → 64214284e5bb. Same named pgdata mount and committed value. Table dropped and absence confirmed. |
| F · redis-cli PING, GET, SET EX 5 NX, PTTL, EXISTS and DEL | Redis 7.4.12 returned PONG, initial miss, exact value, 4824 ms remaining and automatic expiry. Explicit deletion passed. ID d85580c482a4 → 1ebb2f47163e. Non-expiring marker absent after recreation with snapshots and AOF off. |
| G · inspect and /proc/1/status | PID 1 UID 10001 for all apps, 70 for PostgreSQL and 999 for Redis. No privileged mode or socket mounts. App mounts empty. |
| H · docker compose restart --no-deps per application | Each retained its ID and changed its start time. Both probes recovered. Each restart had 24 successful peer sampling rounds. Other IDs and start times stayed unchanged. |
| I · docker stats --no-stream | Sequential samples below. Verification took 89.64 s before teardown. |
| J · docker compose down --volumes and project-label queries | Both runs left zero matching containers, networks or labeled volumes. Images stayed on disposable runners. |

| Service | Recovery to healthy | CPU sample | Memory sample |
| --- | ---: | ---: | ---: |
| gateway | 11.00 s | 0.12% | 36.89 MiB |
| read-service | 10.98 s | 0.12% | 36.62 MiB |
| write-service | 10.98 s | 0.11% | 36.63 MiB |
| postgres | Recreated | 2.37% | 23.53 MiB |
| redis | Recreated | 2.29% | 3.758 MiB |

The 15.61 GiB shown by stats is the visible memory ceiling. The services
were sampled without load. The three application tags share image content,
so tripling the image size overstates unique storage. Data container PID 1
observations are after startup. Official entrypoints may need initial privileges
to prepare directories before dropping them. Do not force an arbitrary UID.
These checks do not certify sandbox isolation, production authentication,
backup restoration, application fault tolerance or public service availability.
