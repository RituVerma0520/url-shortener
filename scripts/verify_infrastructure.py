"""Run only on a disposable GitHub-hosted runner. Never log environment dumps."""

import http.client
import json
import os
import re
import secrets
import subprocess
import sys
import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

APPS = {"gateway": 8000, "read-service": 8001, "write-service": 8002}
SERVICES = [*APPS, "postgres", "redis"]
PROJECT = os.environ["COMPOSE_PROJECT_NAME"]
START = time.monotonic()


def report(message: str) -> None:
    print("EVIDENCE", message, flush=True)
    with Path(os.environ["GITHUB_STEP_SUMMARY"]).open("a") as out:
        print("-", message, file=out)


def run(*args: str, timeout: int = 45, rejected: bool = False) -> str:
    result = subprocess.run(
        ["docker", *args], capture_output=True, text=True, timeout=timeout
    )
    if rejected:
        if not (result.returncode):
            raise RuntimeError("Invalid credentials unexpectedly accepted")
        if "password authentication failed" not in result.stderr:
            raise RuntimeError("Negative test failed for a non-authentication reason")
    elif result.returncode:
        # Selected diagnostics only. No inspect dumps, command arguments or secrets.
        lines = (result.stdout + result.stderr).splitlines()
        for line in [
            x
            for x in lines
            if re.search(
                "error|fail|denied|unhealthy|not found|timeout|refused", x, re.I
            )
        ][-6:]:
            safe = line
            for key in ("READ_PASSWORD", "WRITE_PASSWORD", "POSTGRES_PASSWORD"):
                safe = safe.replace(os.environ[key], "[redacted]")
            print("diagnostic", re.sub(r"https?://\S+", "[url]", safe)[:220])
        raise RuntimeError(f"{args[:2]} exited {result.returncode}")
    return (
        result.stdout + result.stderr
        if args[:2] == ("compose", "build")
        else result.stdout.strip()
    )


def inside(service: str, *args: str, rejected: bool = False) -> str:
    return run("compose", "exec", "-T", service, *args, rejected=rejected)


def field(cid: str, expr: str) -> str:
    return run("inspect", "--format", "{{" + expr + "}}", cid)


def cid(service: str) -> str:
    value = run("compose", "ps", "-q", service)
    if not (re.fullmatch("[a-f0-9]{12,64}", value)):
        raise RuntimeError(service)
    return value


def healthy(service: str) -> str:
    c = cid(service)
    status = field(c, ".State.Status}} {{.State.Health.Status}} {{.RestartCount")
    if not (status == "running healthy 0"):
        raise RuntimeError((service, status))
    return c


def check_http(service: str, *, outage: bool = False) -> None:
    for probe in ("live", "ready"):
        conn = http.client.HTTPConnection("127.0.0.1", APPS[service], timeout=3)
        try:
            conn.request("GET", "/health/" + probe)
            resp = conn.getresponse()
            unavailable = outage and service != "gateway" and probe == "ready"
            if not (
                resp.status == (503 if unavailable else 200)
                and resp.getheader("Location") is None
            ):
                raise RuntimeError("verification failed in check_http")
            if not (resp.getheader("Cache-Control") == "no-store"):
                raise RuntimeError("verification failed in check_http")
            if not (resp.getheader("Content-Type", "").startswith("application/json")):
                raise RuntimeError("verification failed in check_http")
            if not (
                json.load(resp)
                == {
                    "service": service.split("-")[0],
                    "status": "not_ready" if unavailable else probe,
                }
            ):
                raise RuntimeError("verification failed in check_http")
        finally:
            conn.close()


def build() -> None:
    run("compose", "config", "--quiet")
    report("A: pulling bases and building all app targets")
    first = run("compose", "build", "--pull", timeout=420)
    for key in ["python:3.13.18-slim-bookworm", "uv:0.13.15", "uv sync --locked"]:
        if key not in first:
            raise RuntimeError(key)
    report("A: base and uv stages, locked sync and runtime build passed")
    second = run("compose", "build", "gateway", timeout=150)
    report(f"A: repeat gateway build: {second.count('CACHED')} cached steps")
    for line in second.splitlines():
        if "CACHED" in line or "uv sync --locked" in line or "COPY " in line:
            print("cache", line[:135])


def startup() -> None:
    start = time.monotonic()
    run(
        "compose",
        "up",
        "-d",
        "--no-build",
        "--wait",
        "--wait-timeout",
        "150",
        timeout=240,
    )
    report(f"B: up including pulls and readiness {time.monotonic() - start:.2f}s")
    if not (set(run("compose", "ps", "--services").splitlines()) == set(SERVICES)):
        raise RuntimeError("verification failed in startup")
    images = set()
    for service in SERVICES:
        c = healthy(service)
        image = field(c, ".Image")
        ref = field(c, ".Config.Image")
        report(f"B: {service} running healthy restarts=0 {ref} {image[:19]}")
        if service in APPS:
            images.add(image)
            if not (field(c, ".Config.WorkingDir") == "/app"):
                raise RuntimeError("verification failed in startup")
            if not (
                json.loads(field(c, "json .Config.Cmd"))
                == ["python", "-m", "services." + service.split("-")[0]]
            ):
                raise RuntimeError("verification failed in startup")
            version = inside(
                service,
                "python",
                "-c",
                """
import sys,os,pathlib,importlib.util,fastapi,uvicorn
if not __debug__: raise SystemExit("optimized interpreter")
assert sys.version_info[:2]==(3,13) and sys.prefix=='/app/.venv'
assert os.getcwd()=='/app' and os.getuid()==os.getgid()==10001
assert set(os.listdir('.'))=={'.venv','services','shared'}
assert not any(importlib.util.find_spec(m) for m in ['pytest','mypy','ruff'])
assert not list(pathlib.Path('services').rglob('__pycache__'))
for name in ['gateway','read','write']:
    assert importlib.util.find_spec('services.'+name+'.__main__')
print(sys.version.split()[0])
""",
            )
            meta = run(
                "image", "inspect", "--format", "{{.Architecture}} {{.Size}}", image
            )
            if not (meta.startswith("amd64 ")):
                raise RuntimeError("verification failed in startup")
            report(f"A: {service} Python {version}, /app, image arch/bytes {meta}")
            check_http(service)
            report(f"C: {service} live + ready 200 exact JSON no-store, no redirect")
    report(f"A: {len(images)} distinct image IDs across three application tags")


def networking() -> None:
    network = PROJECT + "_default"
    if not (run("network", "inspect", "--format", "{{.Driver}}", network) == "bridge"):
        raise RuntimeError("verification failed in networking")
    for service in SERVICES:
        c = cid(service)
        if not (field(c, ".HostConfig.Privileged") == "false"):
            raise RuntimeError("verification failed in networking")
        if not (
            list(json.loads(field(c, "json .NetworkSettings.Networks"))) == [network]
        ):
            raise RuntimeError("verification failed in networking")
        ports = json.loads(field(c, "json .NetworkSettings.Ports"))
        published = {k: v for k, v in ports.items() if v}
        mounts = field(c, "range .Mounts}}{{.Source}} {{.Destination}} {{end")
        if not ("docker.sock" not in mounts):
            raise RuntimeError("verification failed in networking")
        if service in APPS:
            if not (not mounts):
                raise RuntimeError("verification failed in networking")
            if not (
                published
                == {
                    "8000/tcp": [
                        {"HostIp": "127.0.0.1", "HostPort": str(APPS[service])}
                    ]
                }
            ):
                raise RuntimeError("verification failed in networking")
        else:
            if not (not published):
                raise RuntimeError("verification failed in networking")
        uid = inside(service, "sh", "-c", "awk '/^Uid:/ {print $2}' /proc/1/status")
        if not (int(uid) > 0):
            raise RuntimeError("verification failed in networking")
        if service in APPS:
            if not (uid == "10001"):
                raise RuntimeError("verification failed in networking")
        report(f"G: {service} PID1 uid={uid}, unprivileged, no socket, ports OK")
    for service in APPS:
        inside(
            service,
            "python",
            "-c",
            """
import socket,sys,http.client,json
if not __debug__: raise SystemExit("optimized interpreter")
for name in ['gateway','read-service','write-service','postgres','redis']:
    socket.getaddrinfo(name,None)
if sys.argv[1]=='gateway':
    for peer in ('read','write'):
        conn=http.client.HTTPConnection(peer+'-service',8000,timeout=3)
        conn.request('GET','/health/ready')
        r=conn.getresponse()
        assert r.status==200 and json.load(r)==dict(service=peer,status='ready')
        conn.close()
else:
    with socket.create_connection(('postgres',5432),timeout=3): pass
    if sys.argv[1]=='read-service':
        with socket.create_connection(('redis',6379),timeout=3): pass
""",
            service,
        )
    report("D: bridge, DNS from all apps, gateway HTTP and datastore TCP passed")


def recreate(service: str) -> str:
    old = cid(service)
    run(
        "compose",
        "up",
        "-d",
        "--no-deps",
        "--force-recreate",
        "--wait",
        "--wait-timeout",
        "90",
        service,
        timeout=115,
    )
    new = healthy(service)
    if not (old != new):
        raise RuntimeError("verification failed in recreate")
    report(f"Recreated {service}: {old[:12]} to {new[:12]}")
    return new


def sql(query: str, invalid: bool = False) -> str:
    password = "invalid" if invalid else "$POSTGRES_PASSWORD"
    return inside(
        "postgres",
        "sh",
        "-ec",
        f'export PGPASSWORD="{password}"\n'
        'exec psql -XAtqw -h postgres -U "$POSTGRES_USER" -d "$POSTGRES_DB" '
        '-v ON_ERROR_STOP=1 -c "$1"',
        "check",
        query,
        rejected=invalid,
    )


def postgres() -> None:
    version = sql("SHOW server_version")
    if not (version.startswith("17.") and sql("SELECT 1") == "1"):
        raise RuntimeError("verification failed in postgres")
    if not (sql("SELECT inet_client_addr() IS NOT NULL") == "t"):
        raise RuntimeError("verification failed in postgres")
    if not (
        sql(
            "SELECT count(*) FROM pg_hba_file_rules "
            "WHERE type='host' AND auth_method='trust'"
        )
        == "0"
    ):
        raise RuntimeError("verification failed in postgres")
    sql("SELECT 1", invalid=True)
    report(f"E: PostgreSQL {version}, authenticated SELECT 1 and bad password rejected")
    mount = (
        'range .Mounts}}{{if eq .Destination "/var/lib/postgresql/data"}}'
        "{{.Name}}{{end}}{{end"
    )
    volume = field(cid("postgres"), mount)
    if not (volume == PROJECT + "_pgdata"):
        raise RuntimeError("verification failed in postgres")
    table = "probe_" + secrets.token_hex(8)
    marker = secrets.token_hex(12)
    sql(f"CREATE TABLE {table} (value text); INSERT INTO {table} VALUES ('{marker}')")
    if not (sql(f"SELECT value FROM {table}") == marker):
        raise RuntimeError("verification failed in postgres")
    if not (field(recreate("postgres"), mount) == volume):
        raise RuntimeError("verification failed in postgres")
    if not (sql(f"SELECT value FROM {table}") == marker):
        raise RuntimeError("verification failed in postgres")
    sql(f"DROP TABLE {table}")
    if not (sql(f"SELECT to_regclass('{table}') IS NULL") == "t"):
        raise RuntimeError("verification failed in postgres")
    report("E: same pgdata volume, committed marker survived, probe table dropped")


def redis() -> None:
    def cli(*args: str) -> str:
        return inside("redis", "redis-cli", "--raw", *args)

    if not (cli("PING") == "PONG"):
        raise RuntimeError("verification failed in redis")
    version = cli("INFO", "server").split("redis_version:")[1].splitlines()[0]
    if not (version.startswith("7.4.")):
        raise RuntimeError("verification failed in redis")
    if not (cli("CONFIG", "GET", "appendonly") == "appendonly\nno"):
        raise RuntimeError("verification failed in redis")
    if not (cli("CONFIG", "GET", "save") == "save"):
        raise RuntimeError("verification failed in redis")
    key = PROJECT + ":probe"
    if not (cli("GET", key) == "" and cli("EXISTS", key) == "0"):
        raise RuntimeError("verification failed in redis")
    if not (cli("SET", key, "sample", "EX", "5", "NX") == "OK"):
        raise RuntimeError("verification failed in redis")
    if not (cli("GET", key) == "sample"):
        raise RuntimeError("verification failed in redis")
    ttl = int(cli("PTTL", key))
    if not (0 < ttl <= 5000):
        raise RuntimeError("verification failed in redis")
    deadline = time.monotonic() + 12
    while cli("EXISTS", key) != "0":
        if not (time.monotonic() < deadline):
            raise RuntimeError("Redis expiration deadline")
        time.sleep(0.25)
    if not (cli("PTTL", key) == "-2"):
        raise RuntimeError("verification failed in redis")
    if not (cli("SET", key, "delete") == "OK" and cli("DEL", key) == "1"):
        raise RuntimeError("verification failed in redis")
    if not (cli("EXISTS", key) == "0"):
        raise RuntimeError("verification failed in redis")
    if not (cli("SET", key, "volatile") == "OK" and cli("GET", key) == "volatile"):
        raise RuntimeError("verification failed in redis")
    recreate("redis")
    if not (cli("PING") == "PONG" and cli("EXISTS", key) == "0"):
        raise RuntimeError("verification failed in redis")
    report(
        f"F: Redis {version} PONG miss SET GET PTTL={ttl}ms expired DEL recreation loss"
    )


def database() -> None:
    # One-off owner container on the isolated network. No owner secret in app services.
    image = field(cid("write-service"), ".Image")
    os.environ.update(
        DB_HOST="postgres",
        DB_NAME="shortener",
        DB_USER="shortener",
        DB_PASSWORD=os.environ["POSTGRES_PASSWORD"],
    )

    def execute(*command: str) -> str:
        return run(
            "run",
            "--rm",
            "-e",
            "PHASE2_DISPOSABLE=yes",
            "--network",
            PROJECT + "_default",
            "-e",
            "DB_HOST",
            "-e",
            "DB_NAME",
            "-e",
            "DB_USER",
            "-e",
            "DB_PASSWORD",
            "-e",
            "READ_PASSWORD",
            "-e",
            "WRITE_PASSWORD",
            "-v",
            f"{Path.cwd()}/migrations:/app/migrations:ro",
            "-v",
            f"{Path.cwd()}/alembic.ini:/app/alembic.ini:ro",
            "-v",
            f"{Path.cwd()}/scripts/database_checks.py:/app/database_checks.py:ro",
            image,
            *command,
            timeout=90,
        )

    execute("alembic", "upgrade", "head")
    execute("alembic", "check")
    execute("alembic", "downgrade", "base")
    for name in ("url_mappings", "idempotency_records", "shortcode_sequence"):
        if sql(f"SELECT to_regclass('{name}') IS NULL") != "t":
            raise RuntimeError("Incomplete downgrade")
    execute("alembic", "upgrade", "head")
    execute("alembic", "upgrade", "head")
    execute("alembic", "check")
    sql(Path("scripts/grants.sql").read_text())
    report("Migration upgrade, metadata check, downgrade and reinstall passed")
    if execute("python", "database_checks.py") != "database checks passed":
        raise RuntimeError("Missing database check result")
    report("PostgreSQL transaction, role, expiry and concurrency checks passed")
    prior = int(sql("SELECT nextval('shortcode_sequence')"))
    run("compose", "stop", "postgres")
    for service in APPS:
        check_http(service, outage=True)
    run(
        "compose",
        "up",
        "-d",
        "--force-recreate",
        "--no-deps",
        "--wait",
        "--wait-timeout",
        "60",
        "postgres",
        timeout=90,
    )
    if int(sql("SELECT nextval('shortcode_sequence')")) <= prior:
        raise RuntimeError("sequence reset")
    for service in APPS:
        check_http(service)
    report("Database outage, live probes, recovery and sequence persistence passed")


def lifecycle() -> None:
    before = int(sql("SELECT nextval('shortcode_sequence')"))
    for target in APPS:
        ids = {s: healthy(s) for s in SERVICES}
        started = {s: field(c, ".State.StartedAt") for s, c in ids.items()}
        peers = APPS.keys() - {target}
        start = time.monotonic()
        samples = 0
        with ThreadPoolExecutor(max_workers=1) as pool:
            restart = pool.submit(run, "compose", "restart", "--no-deps", target)
            while not restart.done():
                for peer in peers:
                    check_http(peer)
                samples += 1
                time.sleep(0.2)
            restart.result()
        first_http = None
        while True:
            for peer in peers:
                check_http(peer)
            samples += 1
            if (
                first_http is None
                and field(ids[target], ".State.StartedAt") != started[target]
            ):
                try:
                    check_http(target)
                except (OSError, http.client.HTTPException, RuntimeError):
                    pass
                else:
                    first_http = time.monotonic() - start
            if (
                first_http is not None
                and field(ids[target], ".State.Health.Status") == "healthy"
            ):
                break
            if not (time.monotonic() - start < 65):
                raise RuntimeError("restart deadline")
            time.sleep(0.5)
        check_http(target)
        elapsed = time.monotonic() - start
        for service, c in ids.items():
            if not (healthy(service) == c):
                raise RuntimeError("verification failed in lifecycle")
            if not (
                (field(c, ".State.StartedAt") != started[service])
                == (service == target)
            ):
                raise RuntimeError("verification failed in lifecycle")
        report(
            f"H: {target} HTTP observed {first_http:.2f}s, "
            f"healthy confirmed {elapsed:.2f}s, {samples} peer sample pairs OK"
        )
    if int(sql("SELECT nextval('shortcode_sequence')")) <= before:
        raise RuntimeError("sequence reset after app restart")
    for service in SERVICES:
        stats = run(
            "stats",
            "--no-stream",
            "--format",
            "{{.CPUPerc}} {{.MemUsage}}",
            cid(service),
        )
        report(f"I: {service} {stats}")
    report(f"I: verification before cleanup {time.monotonic() - START:.2f}s")


def cleanup() -> None:
    run("compose", "down", "--volumes", "--timeout", "10", timeout=100)
    for cmd in [("ps", "-aq"), ("network", "ls", "-q"), ("volume", "ls", "-q")]:
        if not (
            not run(*cmd, "--filter", f"label=com.docker.compose.project={PROJECT}")
        ):
            raise RuntimeError("verification failed in cleanup")
    report("J: no project containers, networks or labeled volumes remain")


if __name__ == "__main__":
    if (
        os.getenv("GITHUB_ACTIONS") != "true"
        or not __debug__
        or not re.fullmatch(r"verify-\d+-\d+", PROJECT)
    ):
        raise SystemExit("Require assertions and a disposable project")
    for key in ("POSTGRES_PASSWORD", "READ_PASSWORD", "WRITE_PASSWORD"):
        os.environ[key] = secrets.token_hex(24)
    if sys.argv[1:] == ["cleanup"]:
        cleanup()
    else:
        for check in (build, startup, networking, postgres, database, redis, lifecycle):
            report("Checking " + check.__name__)
            try:
                check()
            except Exception:
                report("FAILED " + check.__name__)
                raise
