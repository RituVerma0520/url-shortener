# URL shortener · Phase 2

An anonymous URL shortener in development. **Only health endpoints are implemented.**
The gateway, reader and writer run independently. Compose also defines
PostgreSQL 17 and Redis 7.4. Read and write services use independent PostgreSQL pools.
Redis remains isolated. See the [database lab](docs/learning/phase-02-postgresql.md)
and [verification report](docs/coordination/IMPLEMENTATION_REPORT.md).
Creation, redirects, forwarding, cleanup, UI and deployment are future work.

## Environments and evidence

- **Local** — use existing Python and uv for editing, unit tests and native
  health checks. Phase 1 previously passed 11 tests and six native probes.
  Do not install Docker, PostgreSQL or Redis on the Mac.
- **Remote CI** — standard GitHub-hosted Linux only. The Foundation workflow
  checks Python and validates Compose. The manual Docker capability workflow
  checks the Engine, Compose and hello-world. See [workflow runs](https://github.com/RituVerma0520/url-shortener/actions)
  for actual outcomes. [Manual integration on 4f593f7](https://github.com/RituVerma0520/url-shortener/actions/runs/51030452497)
  passed five-service startup, six probes, networking, PostgreSQL persistence,
  Redis expiry, independent restarts and cleanup. See the [verifier](scripts/verify_infrastructure.py).
  The Phase 2 verifier also runs migrations and storage tests.
- **Public deployment** — none. Future HTTPS hosting must run independently
  of CI and developer machines within the zero-cost policy.

## Run without Docker

From the repository root use uv 0.13.15 and CPython 3.13 (tested on 3.13.18).
If this checkout has the local bootstrap, enable it in each terminal first:

```sh
export PATH="$PWD/.tools/bin:$PATH"
export UV_PYTHON_INSTALL_DIR="$PWD/.tools/python" UV_CACHE_DIR="$PWD/.tools/cache"
```

On another checkout with uv available, set those directories if local storage
is desired. Use the existing interpreter when available. In an approved fresh environment,
run setup once. The gateway works independently. Read and write processes
require DB_HOST, DB_NAME, DB_USER and DB_PASSWORD in their environment.
Use the remote runner for database tests. Local tests need no running stores.

```sh
uv python install 3.13 --no-bin
uv sync --locked
uv run --locked python -m services.gateway
```

Defaults are gateway 8000, read 8001 and write 8002 on 127.0.0.1.
For example, use `PORT=9010 APP_ENV=test uv run python -m services.gateway`.
PORT must be 1–65535. APP_ENV accepts local (default), test or production.
LOG_LEVEL accepts DEBUG, INFO (default), WARNING or ERROR. BIND_HOST defaults
to loopback. Leave it there outside containers. Identity comes from the module.
Python reads process variables directly. It does not automatically load .env.

```sh
curl -i http://127.0.0.1:8000/health/live
curl -i http://127.0.0.1:8000/health/ready
```

Expect 200, Cache-Control: no-store and e.g. `{"service":"gateway","status":"ready"}`.
Live reports responsiveness. Gateway readiness checks startup. Read and write readiness additionally
require a bounded database probe. An outage returns 503 on those readiness probes.
An uninitialized app returns 503 with not_ready when queried in-process.
Stop each server with Ctrl+C.

## Compose

These commands illustrate remote integration tests on a disposable
Linux runner. They are outside the capability check. Use a unique Compose
project and a temporary password in the same job. No local installation.

```sh
export COMPOSE_PROJECT_NAME="lab-${GITHUB_RUN_ID}-${GITHUB_RUN_ATTEMPT}"
export POSTGRES_PASSWORD="$(openssl rand -hex 24)"
export READ_PASSWORD="$(openssl rand -hex 24)"
export WRITE_PASSWORD="$(openssl rand -hex 24)"
docker compose config --quiet
docker compose build
docker compose up -d --wait --wait-timeout 120
docker compose ps
docker compose exec postgres sh -c 'pg_isready -U "$POSTGRES_USER" -d "$POSTGRES_DB"'
docker compose exec redis redis-cli ping
for port in 8000 8001 8002; do
  for probe in live ready; do
    curl -fsS "http://127.0.0.1:$port/health/$probe"
    echo
  done
done
docker compose down
```

Expect five healthy containers, accepting connections, PONG and six health
responses. The automated runner verified these contracts. These example commands illustrate a subset.
For just one container use e.g. `docker compose up -d --wait gateway`.
Use down only for this project you started. Keep the pgdata volume. Never add
-v when preserving data. Redis contents are disposable.

Compose interpolates .env into compose.yaml. GATEWAY_PORT, READ_PORT and
WRITE_PORT change loopback host bindings. Adjust curl accordingly. Each
container listens on 8000 internally. Only explicit environment entries reach
each process. Inside a container localhost means itself. Peers use service
names such as read-service:8000, postgres:5432 and redis:6379. The stores
have no published host ports. Keep .env private and avoid printing resolved
configuration. A public base URL is unnecessary until creation exists.

## Checks and troubleshooting

```sh
uv sync --locked
uv run ruff format --check .
uv run ruff check .
uv run mypy .
uv run pytest
```

Tests run without a daemon. The Compose commands above are separate smoke checks.
For a busy port change PORT or the Compose host setting. On validation failure
check the named field and spelling. For an unavailable CI daemon, check runner allocation and docker info. If PostgreSQL rejects a changed
password, check the original volume initialization settings before changing data.
For a lock mismatch check Python and uv versions and review manifest changes.

## Repository map

- services/{gateway,read,write} — independent entry points.
- shared/foundation.py — settings, JSON logging, lifecycle and probes.
- tests/ — deterministic configuration and ASGI checks.
- Dockerfile, compose.yaml and .env.example — container infrastructure.
- pyproject.toml, uv.lock and .python-version — dependencies and tool settings.
- .github/workflows/ci.yml — verification only.
- [Foundation lesson](docs/learning/phase-01-foundation.md),
  [architecture decision](docs/architecture/001-foundation.md),
  [pending regressions](docs/testing/redirect-regression-spec.md) and
  [engineering rules](AGENTS.md).

Phase 1.3 was accepted. The [six Phase 2 decisions](docs/coordination/DECISION_LOG.md)
govern storage and retries. Phase 3 requires separate authorization.
