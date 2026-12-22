import json
import logging

import pytest
from httpx import ASGITransport, AsyncClient
from pydantic import ValidationError

from shared.foundation import EventFormatter, Service, Settings, create_app


@pytest.fixture(autouse=True)
def clean_env(monkeypatch: pytest.MonkeyPatch) -> None:
    for name in ("PORT", "APP_ENV", "BIND_HOST", "LOG_LEVEL", "SERVICE"):
        monkeypatch.delenv(name, raising=False)


@pytest.fixture
def anyio_backend() -> str:
    return "asyncio"


@pytest.mark.anyio
@pytest.mark.parametrize("service", ["gateway", "read", "write"])
async def test_health(service: Service, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("POSTGRES_PASSWORD", "hidden")
    app = create_app(Settings(service=service))
    async with AsyncClient(
        transport=ASGITransport(app=app), base_url="http://test"
    ) as client:
        before = await client.get("/health/ready")
        assert before.status_code == 503
        assert before.json() == {"service": service, "status": "not_ready"}
        assert before.headers["cache-control"] == "no-store"
        async with app.router.lifespan_context(app):
            for status in ("live", "ready"):
                response = await client.get(f"/health/{status}")
                assert response.status_code == 200
                assert response.json() == {"service": service, "status": status}
                assert response.headers["cache-control"] == "no-store"
                assert "hidden" not in response.text
        assert (await client.get("/health/ready")).status_code == 503


def test_settings(monkeypatch: pytest.MonkeyPatch) -> None:
    defaults = Settings(service="read")
    assert defaults.port is None
    assert defaults.bind_host == "127.0.0.1"
    assert defaults.app_env == "local"
    assert defaults.log_level == "INFO"
    monkeypatch.setenv("APP_ENV", "test")
    monkeypatch.setenv("PORT", "9010")
    monkeypatch.setenv("LOG_LEVEL", "WARNING")
    monkeypatch.setenv("READ_PORT", "invalid")
    monkeypatch.setenv("SERVICE", "read")
    settings = Settings(service="write")
    assert settings.service == "write"
    assert settings.app_env == "test"
    assert settings.log_level == "WARNING"
    assert settings.port == 9010


@pytest.mark.parametrize(
    ("key", "value"),
    [
        ("PORT", "65536"),
        ("PORT", "0"),
        ("PORT", "private-value"),
        ("LOG_LEVEL", "private-value"),
        ("APP_ENV", "private-value"),
        ("BIND_HOST", "private-value"),
    ],
)
def test_invalid(monkeypatch: pytest.MonkeyPatch, key: str, value: str) -> None:
    monkeypatch.setenv(key, value)
    with pytest.raises(ValidationError) as exc:
        Settings(service="gateway")
    assert "private-value" not in str(exc.value)


def test_logs() -> None:
    formatter = EventFormatter(Settings(service="read"))
    for name, message, event in [
        ("foundation", "started", "started"),
        ("uvicorn.error", "/?secret=value", "server"),
    ]:
        record = logging.LogRecord(name, logging.INFO, "", 0, message, (), None)
        data = json.loads(formatter.format(record))
        assert data.pop("timestamp").endswith("+00:00")
        assert data == dict(
            level="INFO", event=event, service="read", environment="local"
        )
