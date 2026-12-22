"""Explicit online migrations under a separate owner connection."""

import asyncio

from alembic import context
from sqlalchemy import Connection

from shared.database import DatabaseSettings, engine_for
from shared.models import Base


def migrate(connection: Connection) -> None:
    context.configure(
        connection=connection,
        target_metadata=Base.metadata,
        compare_type=True,
        compare_server_default=True,
    )
    with context.begin_transaction():
        context.run_migrations()


async def main() -> None:
    engine = engine_for(DatabaseSettings())
    try:
        async with engine.connect() as conn:
            await conn.run_sync(migrate)
    finally:
        await engine.dispose()


asyncio.run(main())
