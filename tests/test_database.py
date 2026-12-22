from datetime import UTC, datetime, timedelta
from unittest.mock import AsyncMock, patch

import pytest
from httpx import ASGITransport, AsyncClient
from pydantic import SecretStr, ValidationError

from shared.database import DatabaseSettings
from shared.fingerprint import normalize
from shared.foundation import Settings, create_app
from shared.storage import Claim


@pytest.fixture
def anyio_backend() -> str:
    return "asyncio"


@pytest.fixture
def config() -> DatabaseSettings:
    return DatabaseSettings(
        host="postgres",
        user="reader",
        name="test",
        password=SecretStr("private/value@?"),
    )


def test_secrets(config: DatabaseSettings) -> None:
    assert "private" not in str(config.url())
    assert "private" not in repr(config)
    assert config.url().drivername == "postgresql+asyncpg"
    with pytest.raises(ValueError):
        create_app(Settings(service="gateway"), config)
    with pytest.raises(ValueError):
        create_app(Settings(service="read", app_env="production"))


@pytest.mark.parametrize(
    "name",
    [
        "DB_POOL_SIZE",
        "DB_RETENTION_SECONDS",
        "DB_POOL_TIMEOUT",
        "DB_PORT",
        "DB_TIMEOUT",
        "DB_PROBE_TIMEOUT",
    ],
)
def test_limits(monkeypatch: pytest.MonkeyPatch, name: str) -> None:
    monkeypatch.setenv(name, "0")
    with pytest.raises(ValidationError) as error:
        DatabaseSettings(
            host="postgres", user="writer", name="test", password=SecretStr("hidden")
        )
    assert "hidden" not in str(error.value)
    assert name[3:].lower() in str(error.value)


def test_expiry() -> None:
    assert normalize(None) is None
    with pytest.raises(ValueError):
        normalize(datetime(2026, 1, 1))
    assert normalize(datetime.fromisoformat("2026-12-22T05:30:00+05:30")) == datetime(
        2026, 12, 22, tzinfo=UTC
    )


def test_claim() -> None:
    with pytest.raises(ValueError):
        Claim(b"short", b"x" * 32, timedelta(hours=1))
    with pytest.raises(ValueError):
        Claim(b"a" * 32, b"x" * 32, timedelta(0))
    assert "aaaa" not in repr(Claim(b"a" * 32, b"x" * 32, timedelta(hours=1)))


@pytest.mark.anyio
@pytest.mark.parametrize("service", ["read", "write"])
async def test_outage(config: DatabaseSettings, service: str) -> None:
    app = create_app(Settings(service=service), config)
    with patch("shared.database.engine_for") as factory:
        engine = factory.return_value
        engine.dispose = AsyncMock()
        conn = engine.connect.return_value.__aenter__.return_value
        conn.scalar = AsyncMock(side_effect=[OSError("hidden"), 1])
        async with (
            app.router.lifespan_context(app),
            AsyncClient(
                transport=ASGITransport(app=app), base_url="http://test"
            ) as client,
        ):
            assert (await client.get("/health/live")).status_code == 200
            failed = await client.get("/health/ready")
            assert failed.status_code == 503 and "hidden" not in failed.text
            assert failed.headers["cache-control"] == "no-store"
            assert (await client.get("/health/ready")).status_code == 200
        engine.dispose.assert_awaited_once()
        assert app.state.db is None


@pytest.mark.anyio
async def test_request_isolation_and_sanitization(config: DatabaseSettings) -> None:
    from contextlib import asynccontextmanager

    from fastapi import Request
    from sqlalchemy.exc import StatementError

    from shared.database import StorageUnavailable, request_session

    app = create_app(Settings(service="write"), config)
    request = Request({"type": "http", "app": app})
    session_context = asynccontextmanager(request_session)
    async with app.router.lifespan_context(app):
        assert app.state.db.engine.sync_engine.hide_parameters
        assert app.state.db.retention == timedelta(hours=24)
        with pytest.raises(StorageUnavailable) as exc:
            async with (
                session_context(request) as first,
                session_context(request) as second,
            ):
                assert first is not second
                await first.begin()
                raise StatementError(
                    "private", "SELECT :s", {"s": "sensitive"}, ValueError("hidden")
                )
        assert not first.in_transaction()
        assert str(exc.value) == "Storage operation failed"
        assert exc.value.__suppress_context__


@pytest.mark.anyio
async def test_probe_timeout(config: DatabaseSettings) -> None:
    import asyncio

    from shared.database import Database

    with patch("shared.database.engine_for") as factory:
        engine = factory.return_value
        conn = engine.connect.return_value.__aenter__.return_value
        conn.scalar = AsyncMock()

        async def blocked(_: object) -> None:
            await asyncio.Event().wait()

        conn.scalar.side_effect = blocked
        db = Database(config.model_copy(update={"probe_timeout": 0.05}))
        async with asyncio.timeout(2):
            assert not await db.available()
        engine.connect.return_value.__aexit__.assert_awaited_once()
