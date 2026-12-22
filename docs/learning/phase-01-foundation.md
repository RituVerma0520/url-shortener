# Phase 1 lab · Follow a health request through three processes

> Historical foundation lab. Keep native Python exercises lightweight.
> All Docker and database commands are conceptual examples for separately
> authorized remote GitHub-hosted Linux jobs. Do not install local infrastructure.
> Later governance and the coordination records supersede the original sequence.

## What you built

Start the reader on its own. Ask whether it is ready. Stop it. The gateway
and writer need never have existed for this to work. This is the first
observable service boundary. The goal is independent startup with a shared
contract, before adding any data access.

A **monorepo** puts several programs in one Git repository. A **microservice**
boundary describes what runs independently and owns a responsibility.
These answer different questions. One change can update every health contract,
while a stopped writer does not stop the reader. Sharing one lockfile keeps
local setup simple but couples dependency upgrades. Separate projects would
allow independent upgrades at the cost of more build and compatibility work.

```mermaid
flowchart LR
  host[Host client] -->|8000| g[Gateway]
  host -->|8001| r[Read]
  host -->|8002| w[Write]
  subgraph Compose network
    g
    r
    w
    pg[(PostgreSQL 17)] --> vol[(pgdata)]
    redis[(Redis 7.4)]
  end
```

Inside Compose each application uses port 8000. The missing arrows are
intentional. There is no forwarding or storage integration yet.

## Walk the files

| File or group | What to look for |
| --- | --- |
| AGENTS.md | Preserved authorization, architecture and cost limits. |
| README.md | Replaced legacy instructions with the native and container runbooks. |
| .gitignore and .dockerignore | Git excludes local state. Docker independently limits build inputs. |
| .python-version | Requests the 3.13 interpreter family. |
| pyproject.toml | Runtime requirements, dev group, pytest discovery, Ruff rules and strict mypy. |
| uv.lock | Resolved versions and artifact hashes. Review with the manifest when dependencies change. |
| services/__init__.py and shared/__init__.py | Mark ordinary importable Python packages. |
| services/{gateway,read,write}/__init__.py | Identify the three service packages without launching servers on import. |
| Each service's __main__.py | Supplies identity and default port to serve when invoked with -m. |
| shared/foundation.py | Settings, EventFormatter, create_app, lifespan, health handlers and serve. |
| .env.example | Documented Compose inputs, with a password placeholder only. |
| Dockerfile and compose.yaml | Shared build recipe and five isolated runtime definitions. |
| tests/test_foundation.py | Settings, HTTP contract, lifecycle and logging assertions. |
| .github/workflows/ci.yml | Read-only CI checks with no deployment step. |
| docs/architecture/001-foundation.md | Why one project serves three processes. |
| docs/testing/redirect-regression-spec.md | Five future regression cases captured before removal. |
| docs/learning/phase-01-foundation.md | This lab and review questions. |

Removed index.js, redirect.test.js, package.json, package-lock.json and
generated node_modules/. The old redirect behavior has a written specification
only. No SQL schema, Redis application calls or business endpoints exist.

## Reproduce the native run

Use the repository root. With an installed uv or this checkout's ignored
bootstrap, run:

```sh
export PATH="$PWD/.tools/bin:$PATH"
export UV_PYTHON_INSTALL_DIR="$PWD/.tools/python" UV_CACHE_DIR="$PWD/.tools/cache"
uv --version
uv python install 3.13 --no-bin
uv sync --locked
uv run python -V
uv run python -m services.read
```

The verified environment used uv 0.13.15 and Python 3.13.18. The patch may
change within 3.13. In another terminal:

```sh
curl -i http://127.0.0.1:8001/health/ready
curl -i http://127.0.0.1:8001/health/live
```

Look for HTTP 200 and Cache-Control: no-store. The respective bodies are:

```json
{"service":"read","status":"ready"}
```

```json
{"service":"read","status":"live"}
```

Stop with Ctrl+C. Repeat with `uv run python -m services.gateway` on 8000
and `uv run python -m services.write` on 8002. Each reports its own identity.

### Why this works

A module is an importable unit such as shared.foundation. A package groups
modules. Python runs the selected package's __main__.py with -m. The import
`from shared.foundation import serve` resolves from the repository root.
Running a nested file by pathname may put the wrong directory on the import
path. The main guard keeps ordinary imports free of server startup.

A virtual environment gives this checkout its own interpreter entry point
and installed libraries in .venv. uv resolves compatible packages from
pyproject.toml. The lock records the resulting dependency graph, including
transitive packages and hashes for multiple platforms. A locked sync rejects
manifest drift. Different platforms may select different wheels for the same
version. The interpreter and base OS still matter.

FastAPI, Uvicorn, Pydantic and Pydantic Settings are direct runtime dependencies.
HTTPX drives tests, AnyIO runs async tests, pytest discovers them, Ruff checks
style and mypy checks types. The image omits the dev group. A library like
AnyIO can still be present as a runtime dependency of another package.

## Trace execution

```mermaid
sequenceDiagram
    participant CLI as python -m services.read
    participant F as serve
    participant U as Uvicorn
    participant A as FastAPI lifespan
    CLI->>F: read, 8001
    F->>F: Validate settings and configure logging
    F->>F: create_app with ready false
    F->>U: Run ASGI server
    U->>A: startup
    A->>A: ready true, log started
    A-->>U: yield
    U->>A: shutdown after draining
    A->>A: finally sets ready false and logs stopped
```

A startup event describes application initialization. A successful HTTP
probe additionally confirms a listening socket and routing. A port conflict
can prevent serving even if application initialization succeeded.

FastAPI turns a path decorator and typed Python function into an HTTP route.
Uvicorn owns sockets and translates HTTP into ASGI events. Traditional WSGI
uses a synchronous callable per request. ASGI uses async callables with a
scope and receive/send functions, and supports lifecycle events. FastAPI
handles those low-level details for this app.

```mermaid
sequenceDiagram
    participant C as curl
    participant U as Uvicorn
    participant F as FastAPI
    participant H as ready handler
    C->>U: GET /health/ready
    U->>F: HTTP scope and request events
    F->>H: Inject Response
    H->>H: Read app.state.ready
    H-->>F: Dictionary and no-store header
    F-->>U: JSON plus status and headers
    U-->>C: 200 ready or 503 not_ready
```

Read create_app from top to bottom. Each call builds a separate app.
The inner handlers retain access to settings and app through closures.
The service name uses a Literal union. The optional port uses int | None.
A type hint helps mypy reason about code. Pydantic separately checks actual
runtime inputs. The response dictionary maps strings to strings and becomes
JSON. A Boolean readiness flag makes this a constant-time decision with no
network I/O. No queue, cache or allocator is needed.

The event loop schedules coroutines. An await can give another request a turn
while I/O is pending. In the tests, await client.get suspends the test until
the response arrives. The health handlers perform only short in-memory work,
so no artificial await is needed. Blocking calls would stall other requests
on that loop. Concurrency overlaps waiting. Parallelism executes work at
the same instant, for example in processes on different CPU cores.

The async context manager runs setup before yield and cleanup in finally.
Future pools should open and close there. Each process has independent app
state. A local flag cannot coordinate different machines.

Liveness asks whether the process responds. Readiness asks whether it has
initialized what it needs. Today that means only the app. In future, check
mandatory database access for writes, consider degraded reads with cached
results, and evaluate gateway upstream reachability per route. Redis failure
alone must preserve database-backed reads. Avoid restarting every process
because one shared dependency has failed.

## Configuration and safe diagnostics

An environment variable is a string supplied to a process. Settings converts
PORT to an integer between 1 and 65535 or leaves it unset for the module
default. Frozen settings prevent accidental mutation. Explicit service identity
wins over the environment. A typo in APP_ENV or LOG_LEVEL fails before
listening. The error names the field without echoing the input.

Try `PORT=0 uv run python -m services.read`. Expect a nonzero exit and
`Invalid configuration: port`. Then try
`PORT=9010 LOG_LEVEL=WARNING uv run python -m services.read`. Probe 9010.
The application still works even though INFO lifecycle messages disappear.

Hardcoding a host port would force source edits on a busy laptop. Hardcoding
a password would spread it into source history. Copy the example only when
.env is absent and replace its placeholder locally. Ignore rules cannot
protect values pasted into tickets or printed in CI.

Follow READ_PORT=9010 through Compose. Interpolation changes the host port
to 9010. The container receives PORT=8000 through the environment block.
Settings sees 8000. A native Python process reads neither Compose YAML nor
the .env file automatically. The database password goes only to PostgreSQL.

EventFormatter emits UTC timestamp, level, service, environment and event.
The process configures one standard logging handler and disables the Uvicorn
access log. Lifecycle events use fixed strings. Other server messages collapse
to "server" to avoid leaking parameters. This sacrifices diagnostic detail.
Future logging should allow safe event categories without raw request data.
Keep the foundation logger restricted to constant events.

## Container lab

An image is a filesystem and startup recipe. A container is a running instance
with its own process and network context. Compose describes how instances,
ports and volumes fit together. A shared Dockerfile avoids three drifting
recipes. The commands select distinct Python modules.

1. Docker uses the repository root as build context. The allowlist excludes
   local environments, Git history, credentials, caches and tests.
2. FROM starts the build stage on Python 3.13.18 slim. COPY brings in uv and
   then just the manifest and lock. WORKDIR fixes the import root.
3. RUN syncs runtime packages into .venv. Docker reuses that layer when only
   source changes. A changed lock invalidates the dependency layer.
4. A second matching Python stage copies the environment and source, leaving
   the build tool behind. ENV selects the virtual environment and prevents
   bytecode writes. Numeric USER limits privileges. Exec-form CMD lets Python
   receive shutdown signals directly. Compose overrides the command per app.

Use an approved remote Linux runner. These are reproduction instructions,
not a claim that containers ran here.

```sh
test -e .env || cp .env.example .env
# Replace POSTGRES_PASSWORD in .env before starting.
docker compose config --quiet
docker compose build
docker compose up -d --wait
docker compose ps
docker compose exec postgres sh -c 'pg_isready -U "$POSTGRES_USER" -d "$POSTGRES_DB"'
docker compose exec redis redis-cli ping
curl -i http://127.0.0.1:8002/health/ready
docker compose down
```

Expect five healthy services, PostgreSQL accepting connections, Redis PONG
and HTTP 200. Use a distinct project name consistently if sharing a Docker
host. Stop only your own stack. The named pgdata volume survives ordinary
down. Never remove volumes as a routine debugging step.

Inside the writer, 127.0.0.1 means the writer itself. Compose DNS maps postgres
and redis to other containers. No host port is published for either. Each app
binds all interfaces inside its own container, while host access is limited
to loopback. Container readiness calls the internal port via Python urllib.

PostgreSQL will enforce durable uniqueness and transactions. Redis will hold
rebuildable copies. Losing the latter should cost latency rather than data.
The Redis command disables both snapshot and append-only persistence and sets
an eviction budget. pg_isready checks server responsiveness, not application
permissions or schema. PONG proves Redis answered, not cache correctness.
Neither check exercises an application database driver.

## Verification and continuous integration

```sh
uv sync --locked
uv run ruff format --check .
uv run ruff check .
uv run mypy .
uv run pytest -q
docker compose --env-file .env.example config --quiet
```

pytest finds test_ functions under tests/. The autouse fixture removes host
settings and monkeypatch restores them after each case. Parametrization runs
the health scenario three times and invalid settings six times. The AnyIO
fixture selects asyncio. HTTPX ASGITransport calls the app in memory. The test
explicitly enters the lifespan context so it can check 503 before and after
and 200 while ready. Exact JSON equality guards against accidental extra data.

Settings and formatter checks are unit tests. In-process HTTP checks integrate
routing, lifecycle and serialization. A smoke test crosses a real socket or
checks a live dependency. None alone proves all three levels.

Observed locally: 11 pytest cases passed. Ruff formatting and lint passed.
Strict mypy checked ten source files after fixing a constructor alias mismatch.
Six real HTTP requests across three sequentially launched processes returned
200 with correct bodies and no-store. Each process logged one start and stop.
A synthetic query token stayed out of logs. Compose v2.39.4 validated the model.
Docker Engine was unreachable, so builds and container health remain unverified.
The workflow was parsed locally. Hosted execution and redirect tests were not run.

Ruff format checks layout, Ruff check catches code problems, and mypy checks
type contracts without running handlers. CI repeats these on pushes and pull
requests. A runner is the machine, verify is the job and each uses or run
entry is a step. The workflow checks out code, installs uv and Python, syncs
the lock and verifies code and Compose. Failures should block integration to
avoid shipping broken contracts. Branch protections are separate. CD would
release software and has no authorization here.

## Five safe debugging exercises

1. Start the reader twice on one port. Inspect the second exit and use
   `lsof -nP -iTCP:8001 -sTCP:LISTEN` to identify the owner. Restart the second
   on 9010. Stop only processes you started.
2. Set APP_ENV to an unsupported value for one command. Predict the failure
   field, then restore local. Verify the rejected value is absent.
3. Run `uv run pytest -q -k health`. Expect three passes. Locate where the
   test enters lifespan and explain why skipping it would leave readiness 503.
4. Run `READ_PORT=9010 docker compose --env-file .env.example config --quiet`.
   Predict the host and container ports without dumping sensitive settings.
5. Request `curl -i 'http://127.0.0.1:8001/health/live?sample=demo'` on your
   local reader. Compare the output with readiness and check logs for sample.
   Never use real credentials for this exercise.

If imports fail, return to the root and run uv sync --locked. If a probe
refuses connections, check the port, process exit and binding before debugging
FastAPI. If Compose cannot connect, verify docker info on the runner and the selected engine
context. If only PostgreSQL fails after changing .env, remember initialization
uses the original volume credentials. Preserve the volume and investigate.

## Interview practice

1. **How can one repository support three services?** The checkout organizes
   source. Each module command launches a separate process with its own socket
   and lifecycle. A shared lock simplifies development but couples upgrades.
2. **Why use python -m?** It executes the package entry point using Python's
   import machinery. From the root both services and shared resolve without
   modifying sys.path inside application code.
3. **What does the lock guarantee?** It fixes package versions and hashes for
   supported environments. It cannot guarantee identical OS libraries or
   network availability. Locked sync detects stale project metadata.
4. **Why keep HTTPX in development today?** Only the tests need the client.
   Moving it to runtime when forwarding exists keeps the current image smaller
   and makes the future dependency change explicit.
5. **Where does Uvicorn end and FastAPI begin?** Uvicorn handles sockets and
   ASGI events. FastAPI chooses the route, injects Response and serializes the
   return dictionary. ASGITransport exercises the latter without the former.
6. **Does async make CPU-heavy code parallel?** No. One event loop interleaves
   cooperative tasks. Long CPU work delays every task on that loop and may
   require separate execution resources.
7. **Why test readiness outside lifespan?** A handler returning a constant 200
   would pass a happy-path test. Observing both transitions proves the signal
   depends on initialization and is cleared during shutdown.
8. **Why avoid a Redis liveness check?** A cache outage would trigger restarts
   across healthy readers. That would remove the processes needed for database
   fallback and could worsen the outage.
9. **What does Pydantic add to mypy?** mypy reasons about declared types before
   execution. Pydantic parses real environment strings and rejects an invalid
   port even when every Python call is correctly typed.
10. **Why do all three containers listen on 8000?** Independent network
    namespaces isolate their sockets. Host bindings select different outside
    ports. Peers use the service DNS name and internal port.
11. **Why split the Docker build?** Dependency layers survive application-only
    edits. Copying the environment into a matching runtime excludes uv and
    development tooling while preserving interpreter paths.
12. **What can a green CI job miss?** The current job validates the Compose
    model but never pulls images or launches PostgreSQL. A bad image reference
    or volume permission error still needs a real container smoke run.

### Common misconceptions

A passing readiness test does not prove datastore access. A Docker image
does not contain the live named volume. A locked dependency graph does not
pin the host kernel. An ignored file is not automatically excluded from a
Docker context. A successful CI job does not deploy anything.

### Self-assessment

1. Which module selects port 8002?
2. Which function creates independent app state?
3. What is the status before initialization in the in-process test?
4. Which header prevents cached health responses?
5. Which tool detects type inconsistencies?
6. Which fixture selects asyncio?
7. What does a native PORT override change?
8. Which name resolves the database inside Compose?
9. What persists after ordinary Compose down?
10. Which integration remains untested by Redis PING?

### Answer key

1. services.write.__main__.
2. create_app.
3. HTTP 503 with not_ready.
4. Cache-Control: no-store.
5. mypy.
6. anyio_backend.
7. That process's listening port.
8. postgres.
9. The pgdata named volume and its database files.
10. Application cache reads, writes, expiration and fallback.

## Before Phase 2

After the 1.2B runner check, separately authorize 1.2C to verify the five-container run. Review the
sequence, uniqueness, expiry constraints, indexed cleanup and transactional
idempotency plan, including anonymous key scope and replay on expiry.
Alias reassignment remains undecided. The owner must separately authorize
Phase 2. Do not create tables or run migrations as part of this lab.
