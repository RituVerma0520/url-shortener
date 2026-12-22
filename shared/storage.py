"""Atomic persistence primitives. Callers supply validated inputs and scoped digests."""

from dataclasses import dataclass
from datetime import datetime, timedelta

from sqlalchemy import func, select, text
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.ext.asyncio import AsyncSession

from shared.fingerprint import key_hash, normalize, request_hash
from shared.models import Idempotency, Mapping, identifiers


class CodeTaken(Exception):
    pass


class KeyConflict(Exception):
    pass


@dataclass(frozen=True, repr=False)
class Claim:
    key: bytes
    payload: bytes
    retention: timedelta

    def __post_init__(self) -> None:
        if (
            len(self.key) != 32
            or len(self.payload) != 32
            or self.retention <= timedelta(0)
        ):
            raise ValueError("Invalid claim")

    @classmethod
    def for_request(
        cls,
        key: str,
        retention: timedelta,
        longurl: str,
        custom_alias: str | None = None,
        expiry: datetime | None = None,
    ) -> "Claim":
        return cls(
            key_hash(key), request_hash(longurl, custom_alias, expiry), retention
        )


async def allocate(session: AsyncSession) -> int:
    return int((await session.execute(select(identifiers.next_value()))).scalar_one())


async def existing(session: AsyncSession, claim: Claim) -> Mapping | None:
    # Under READ COMMITTED the SELECT after the lock sees the previous commit.
    # A 64-bit collision only serializes work. The full digest decides identity.
    await session.execute(
        text("SELECT pg_advisory_xact_lock(CAST(:k AS bigint))"),
        {"k": int.from_bytes(claim.key[:8], signed=True)},
    )
    row = (
        await session.execute(
            select(Idempotency, Mapping)
            .join(Mapping)
            .where(Idempotency.key_hash == claim.key)
        )
    ).one_or_none()
    if row is None:
        return None
    record, mapping = row
    now = (await session.execute(select(func.clock_timestamp()))).scalar_one()
    if record.expires_at <= now or (mapping.expires_at and mapping.expires_at <= now):
        await session.delete(record)
        await session.flush()
        return None
    if record.request_hash != claim.payload:
        raise KeyConflict
    return mapping


async def persist(
    session: AsyncSession,
    code: str,
    destination: str,
    *,
    generated_id: int | None = None,
    expiry: datetime | None = None,
    claim: Claim | None = None,
) -> Mapping:
    """Persist within the caller’s transaction."""
    if not session.in_transaction():
        raise RuntimeError("Explicit transaction required")
    expiry = normalize(expiry)
    if claim:
        prior = await existing(session, claim)
        if prior:
            return prior
    if (
        expiry is not None
        and expiry
        <= (await session.execute(select(func.clock_timestamp()))).scalar_one()
    ):
        raise ValueError("Expiration must be in the future")
    stmt = (
        insert(Mapping)
        .values(
            short_code=code,
            original_url=destination,
            generated_id=generated_id,
            expires_at=expiry,
        )
        .on_conflict_do_nothing(index_elements=[Mapping.short_code])
        .returning(Mapping)
    )
    mapping = (await session.execute(stmt)).scalar_one_or_none()
    if mapping is None:
        raise CodeTaken
    if claim:
        until = mapping.created_at + claim.retention
        if expiry is not None:
            until = min(until, expiry)
        session.add(
            Idempotency(
                key_hash=claim.key,
                request_hash=claim.payload,
                short_code=code,
                created_at=mapping.created_at,
                expires_at=until,
            )
        )
        await session.flush()
    return mapping
