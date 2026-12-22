"""Process-owned PostgreSQL resources. No connections at import time."""

import asyncio
from collections.abc import AsyncIterator
from contextlib import asynccontextmanager
from datetime import timedelta

from fastapi import Request
from pydantic import Field, SecretStr
from pydantic_settings import BaseSettings, SettingsConfigDict
from sqlalchemy import URL, text
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.ext.asyncio import (
    AsyncEngine,
    AsyncSession,
    async_sessionmaker,
    create_async_engine,
)


class DatabaseSettings(BaseSettings):
    model_config = SettingsConfigDict(
        env_prefix="DB_", frozen=True, hide_input_in_errors=True
    )
    host: str = Field(min_length=1)
    port: int = Field(default=5432, ge=1, le=65535)
    user: str = Field(min_length=1)
    password: SecretStr = Field(min_length=1)
    name: str = Field(min_length=1)
    pool_size: int = Field(default=4, ge=1, le=32)
    max_overflow: int = Field(default=0, ge=0, le=16)
    timeout: float = Field(default=3, gt=0, le=30)
    pool_timeout: float = Field(default=2, gt=0, le=30)
    pre_ping: bool = True
    retention_seconds: int = Field(default=86400, gt=0, le=31536000)
    probe_timeout: float = Field(default=1, gt=0, le=2)

    def url(self) -> URL:
        return URL.create(
            "postgresql+asyncpg",
            username=self.user,
            password=self.password.get_secret_value(),
            host=self.host,
            port=self.port,
            database=self.name,
        )


def engine_for(config: DatabaseSettings) -> AsyncEngine:
    return create_async_engine(
        config.url(),
        pool_size=config.pool_size,
        max_overflow=config.max_overflow,
        pool_timeout=config.pool_timeout,
        pool_pre_ping=config.pre_ping,
        hide_parameters=True,
        connect_args={
            "timeout": config.timeout,
            "command_timeout": config.timeout,
            "server_settings": {
                "timezone": "UTC",
                "statement_timeout": str(max(1, int(config.timeout * 1000))),
            },
        },
    )


class Database:
    def __init__(self, config: DatabaseSettings):
        self.retention = timedelta(seconds=config.retention_seconds)
        self.engine = engine_for(config)
        self.sessions = async_sessionmaker(self.engine, expire_on_commit=False)
        self.probe_timeout = config.probe_timeout

    async def available(self) -> bool:
        try:
            async with (
                asyncio.timeout(self.probe_timeout),
                self.engine.connect() as conn,
            ):
                return bool((await conn.scalar(text("SELECT 1"))) == 1)
        except Exception:
            # Driver failures may include credentials or parameter values.
            return False


@asynccontextmanager
async def database_lifespan(
    config: DatabaseSettings | None,
) -> AsyncIterator[Database | None]:
    db = Database(config) if config else None
    try:
        yield db
    finally:
        if db:
            await db.engine.dispose()


class StorageUnavailable(Exception):
    """Safe boundary for future service error handlers."""


async def request_session(request: Request) -> AsyncIterator[AsyncSession]:
    """One session per request. Commit via session.begin() before responding."""
    db: Database = request.app.state.db
    try:
        async with db.sessions() as session:
            yield session
    except (SQLAlchemyError, OSError, TimeoutError):
        raise StorageUnavailable("Storage operation failed") from None
