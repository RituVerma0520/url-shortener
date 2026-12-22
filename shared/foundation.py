"""Process configuration, lifecycle and health contracts."""

import json
import logging
from collections.abc import AsyncIterator
from contextlib import asynccontextmanager
from datetime import UTC, datetime
from typing import Literal

import uvicorn
from fastapi import FastAPI, Response
from pydantic import Field, ValidationError
from pydantic_settings import BaseSettings, SettingsConfigDict

from shared.database import DatabaseSettings, database_lifespan

Service = Literal["gateway", "read", "write"]


class Settings(BaseSettings):
    model_config = SettingsConfigDict(hide_input_in_errors=True, frozen=True)

    service: Service
    app_env: Literal["local", "test", "production"] = "local"
    log_level: Literal["DEBUG", "INFO", "WARNING", "ERROR"] = "INFO"
    port: int | None = Field(default=None, ge=1, le=65535)
    bind_host: Literal["127.0.0.1", "0.0.0.0"] = "127.0.0.1"


class EventFormatter(logging.Formatter):
    def __init__(self, settings: Settings) -> None:
        super().__init__()
        self.settings = settings

    def format(self, record: logging.LogRecord) -> str:
        # Only application lifecycle constants may appear verbatim.
        event = record.msg if record.name == "foundation" else "server"
        return json.dumps(
            dict(
                timestamp=datetime.fromtimestamp(record.created, UTC).isoformat(),
                level=record.levelname,
                service=self.settings.service,
                environment=self.settings.app_env,
                event=event,
            )
        )


def create_app(settings: Settings, database: DatabaseSettings | None = None) -> FastAPI:
    if settings.service == "gateway" and database is not None:
        raise ValueError("Gateway cannot own a database")
    if (
        settings.service != "gateway"
        and settings.app_env == "production"
        and database is None
    ):
        raise ValueError("Database configuration required")
    logger = logging.getLogger("foundation")

    @asynccontextmanager
    async def lifespan(app: FastAPI) -> AsyncIterator[None]:
        async with database_lifespan(database) as db:
            app.state.db = db
            app.state.ready = True
            logger.info("started")
            try:
                yield
            finally:
                app.state.ready = False
                app.state.db = None
                logger.info("stopped")

    app = FastAPI(
        title=settings.service,
        lifespan=lifespan,
        docs_url=None,
        redoc_url=None,
        openapi_url=None,
    )
    app.state.ready = False

    @app.get("/health/live")
    async def live(response: Response) -> dict[str, str]:
        response.headers["Cache-Control"] = "no-store"
        return {"service": settings.service, "status": "live"}

    @app.get("/health/ready")
    async def ready(response: Response) -> dict[str, str]:
        response.headers["Cache-Control"] = "no-store"
        if not app.state.ready or (
            app.state.db is not None and not await app.state.db.available()
        ):
            response.status_code = 503
            return {"service": settings.service, "status": "not_ready"}
        return {"service": settings.service, "status": "ready"}

    return app


def serve(service: Service, default_port: int) -> None:
    try:
        settings = Settings(service=service)
        database = None if service == "gateway" else DatabaseSettings()
    except ValidationError as exc:
        fields = ", ".join(str(e["loc"][0]) for e in exc.errors())
        raise SystemExit(f"Invalid configuration: {fields}") from None
    handler = logging.StreamHandler()
    handler.setFormatter(EventFormatter(settings))
    logging.basicConfig(level=settings.log_level, handlers=[handler], force=True)
    uvicorn.run(
        create_app(settings, database),
        host=settings.bind_host,
        port=settings.port or default_port,
        log_config=None,
        access_log=False,
        proxy_headers=False,
    )
