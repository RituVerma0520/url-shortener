"""Synthetic integration cases run only in the isolated verification container."""

import asyncio
import os
import unittest
from datetime import UTC, datetime, timedelta

from pydantic import SecretStr
from sqlalchemy import text
from sqlalchemy.exc import DataError, IntegrityError, ProgrammingError
from sqlalchemy.exc import TimeoutError as PoolTimeout

from shared.database import Database, DatabaseSettings
from shared.models import Idempotency, Mapping
from shared.storage import Claim, CodeTaken, KeyConflict, allocate, persist

URL = "https://example.invalid/a?x=1#frag"
KEY = Claim.for_request("synthetic", timedelta(hours=24), URL)


class StorageChecks(unittest.IsolatedAsyncioTestCase):
    async def asyncSetUp(self) -> None:
        config = DatabaseSettings()
        self.admin = Database(config)
        self.reader = Database(
            config.model_copy(
                update={
                    "user": "url_reader",
                    "password": SecretStr(os.environ["READ_PASSWORD"]),
                }
            )
        )
        self.writer = Database(
            config.model_copy(
                update={
                    "user": "url_writer",
                    "password": SecretStr(os.environ["WRITE_PASSWORD"]),
                }
            )
        )
        for db in (self.admin, self.reader, self.writer):
            self.addAsyncCleanup(db.engine.dispose)
            self.assertTrue(await db.available())

    async def test_pool(self) -> None:
        db = Database(DatabaseSettings(pool_size=1, max_overflow=0, pool_timeout=0.15))
        self.addAsyncCleanup(db.engine.dispose)
        async with db.sessions.begin() as first:
            pid = await first.scalar(text("SELECT pg_backend_pid()"))
            with self.assertRaises(PoolTimeout):
                async with db.sessions.begin() as second:
                    await second.scalar(text("SELECT 1"))
        async with db.sessions.begin() as third:
            self.assertEqual(await third.scalar(text("SELECT pg_backend_pid()")), pid)

    async def test_catalog(self) -> None:
        async with self.admin.sessions.begin() as s:
            indexes: dict[str, str] = dict(
                (
                    await s.execute(
                        text(
                            "SELECT indexname,indexdef FROM pg_indexes "
                            "WHERE tablename IN ('url_mappings','idempotency_records')"
                        )
                    )
                )
                .tuples()
                .all()
            )
            for index, columns in [
                ("ix_key_mapping", "(short_code)"),
                ("ix_idempotency_records_expires_at", "(expires_at)"),
                ("ix_mapping_expiry", "(expires_at, short_code)"),
            ]:
                self.assertIn(columns, indexes[index])
            await s.execute(
                text(
                    "INSERT INTO url_mappings(short_code,original_url,expires_at) "
                    "SELECT 'plan'||g,'synthetic',clock_timestamp()+interval '2 days' "
                    "FROM generate_series(1,256) g"
                )
            )
            plan = await s.execute(
                text(
                    "EXPLAIN SELECT short_code FROM url_mappings "
                    "WHERE expires_at<=now() ORDER BY expires_at,short_code LIMIT 10"
                )
            )
            self.assertIn("Limit", plan.scalars().first() or "")
            await s.execute(
                text("DELETE FROM url_mappings WHERE short_code LIKE 'plan%'")
            )

    async def test_mapping(self) -> None:
        async with self.writer.sessions.begin() as s:
            await persist(s, "Case", URL)
            await persist(s, "case", URL)
        async with self.reader.sessions.begin() as s:
            self.assertEqual((await s.get_one(Mapping, "Case")).original_url, URL)
            self.assertIsNone((await s.get_one(Mapping, "case")).generated_id)
        with self.assertRaises(ProgrammingError):
            async with self.reader.sessions.begin() as s:
                await persist(s, "forbidden", URL)
        with self.assertRaises(ProgrammingError):
            async with self.writer.sessions.begin() as s:
                await s.execute(text("DELETE FROM url_mappings WHERE false"))

    async def test_constraints(self) -> None:
        with self.assertRaises(DataError) as error:
            async with self.writer.sessions.begin() as s:
                await persist(s, "x" * 21, URL)
        self.assertEqual(getattr(error.exception.orig, "sqlstate", None), "22001")
        for bad in ("", "a!", "é"):
            with self.assertRaises(IntegrityError):
                async with self.writer.sessions.begin() as s:
                    await persist(s, bad, URL)
        with self.assertRaises(ValueError):
            async with self.writer.sessions.begin() as s:
                await persist(
                    s, "past", URL, expiry=datetime.now(UTC) - timedelta(days=1)
                )
        with self.assertRaises(IntegrityError):
            async with self.admin.sessions.begin() as s:
                await s.execute(
                    text(
                        "INSERT INTO url_mappings "
                        "(short_code,original_url,created_at,expires_at) "
                        "VALUES ('equal','test',now(),now())"
                    )
                )
        with self.assertRaises(IntegrityError):
            async with self.admin.sessions.begin() as s:
                await s.execute(
                    text(
                        "INSERT INTO url_mappings "
                        "(short_code,original_url,expires_at) "
                        "VALUES ('past_db','test',now()-interval '1 hour')"
                    )
                )
        async with self.admin.sessions.begin() as s:
            self.assertFalse(
                (
                    await s.execute(
                        text(
                            "SELECT cycle FROM pg_sequences "
                            "WHERE sequencename='shortcode_sequence'"
                        )
                    )
                ).scalar_one()
            )
            self.assertIn(
                "IS NOT NULL",
                str(
                    await s.scalar(
                        text(
                            "SELECT indexdef FROM pg_indexes "
                            "WHERE indexname='ix_mapping_expiry'"
                        )
                    )
                ),
            )

    async def test_races(self) -> None:
        async def create(code: str, claim: Claim | None = None) -> str:
            async with self.writer.sessions.begin() as s:
                ident = await allocate(s)
                try:
                    return (
                        await persist(s, code, URL, generated_id=ident, claim=claim)
                    ).short_code
                except CodeTaken:
                    return ""

        winners = await asyncio.gather(*(create("race") for _ in range(12)))
        self.assertEqual(winners.count("race"), 1)
        results = await asyncio.gather(*(create(f"key{i}", KEY) for i in range(12)))
        self.assertEqual(len(set(results)), 1)
        self.assertTrue(results[0])
        with self.assertRaises(KeyConflict):
            await create("conflict", Claim(KEY.key, b"d" * 32, KEY.retention))
        async with self.admin.sessions.begin() as s:
            self.assertEqual(
                await s.scalar(
                    text(
                        "SELECT count(*) FROM url_mappings WHERE short_code LIKE 'key%'"
                    )
                ),
                1,
            )
            await s.execute(
                text("DELETE FROM url_mappings WHERE short_code=:c"), {"c": results[0]}
            )
        async with self.admin.sessions.begin() as s:
            self.assertIsNone(await s.get(Idempotency, KEY.key))

    async def test_rollback(self) -> None:
        claim = Claim(b"r" * 32, KEY.payload, KEY.retention)
        with self.assertRaisesRegex(RuntimeError, "abort"):
            async with self.writer.sessions.begin() as s:
                prior = await allocate(s)
                await persist(s, "abort", URL, generated_id=prior, claim=claim)
                raise RuntimeError("abort")
        async with self.writer.sessions.begin() as s:
            self.assertGreater(await allocate(s), prior)
            self.assertIsNone(await s.get(Mapping, "abort"))
            self.assertIsNone(await s.get(Idempotency, claim.key))

    async def test_expiry(self) -> None:
        claim = Claim(b"e" * 32, KEY.payload, KEY.retention)
        async with self.writer.sessions.begin() as s:
            until = datetime.now(UTC) + timedelta(minutes=1)
            await persist(s, "short", URL, claim=claim, expiry=until)
            self.assertEqual(
                (await s.get_one(Idempotency, claim.key)).expires_at, until
            )
        async with self.admin.sessions.begin() as s:
            await s.execute(
                text(
                    "UPDATE idempotency_records SET "
                    "created_at=now()-interval '1 hour', expires_at=now() "
                    "WHERE short_code='short'"
                )
            )
        with self.assertRaises(ValueError):
            async with self.writer.sessions.begin() as s:
                await persist(
                    s,
                    "past2",
                    URL,
                    claim=claim,
                    expiry=datetime.now(UTC) - timedelta(hours=1),
                )

        async def reclaim(i: int) -> str:
            async with self.writer.sessions.begin() as s:
                result = await persist(s, f"fresh{i}", URL, claim=claim)
                return result.short_code

        results = await asyncio.gather(*(reclaim(i) for i in range(12)))
        self.assertEqual(len(set(results)), 1)
        self.assertTrue(results[0].startswith("fresh"))
        async with self.reader.sessions.begin() as s:
            self.assertIsNotNone(await s.get(Mapping, "short"))
            self.assertEqual(
                await s.scalar(
                    text(
                        "SELECT count(*) FROM url_mappings "
                        "WHERE short_code LIKE 'fresh%'"
                    )
                ),
                1,
            )

    async def test_permanent_reclaim(self) -> None:
        old = Claim.for_request("reuse", self.writer.retention, URL)
        new = Claim.for_request("reuse", self.writer.retention, URL + "new")
        async with self.writer.sessions.begin() as s:
            prior = await persist(s, "permanent", URL, claim=old)
            self.assertIsNone(prior.expires_at)
            self.assertEqual(prior.created_at.utcoffset(), timedelta(0))
        async with self.admin.sessions.begin() as s:
            await s.execute(
                text(
                    "UPDATE idempotency_records SET "
                    "created_at=now()-interval '2 days', expires_at=now() "
                    "WHERE short_code='permanent'"
                )
            )
        async with self.writer.sessions.begin() as s:
            result = await persist(s, "another", URL + "new", claim=new)
            self.assertEqual(result.short_code, "another")
        async with self.reader.sessions.begin() as s:
            self.assertEqual((await s.get_one(Mapping, "permanent")).original_url, URL)

    async def test_conflicting_retry(self) -> None:
        async def compete(i: int) -> str:
            url = f"{URL}{i % 2}"
            claim = Claim.for_request("compete", self.writer.retention, url)
            try:
                async with self.writer.sessions.begin() as s:
                    return (await persist(s, f"mixed{i}", url, claim=claim)).short_code
            except KeyConflict:
                return "conflict"

        results = await asyncio.gather(*(compete(i) for i in range(12)))
        self.assertEqual(results.count("conflict"), 6)
        self.assertEqual(len(set(results)), 2)
        async with self.writer.sessions.begin() as s:
            record = (
                await s.execute(
                    text(
                        "SELECT key_hash,request_hash,expires_at-created_at "
                        "FROM idempotency_records WHERE short_code LIKE 'mixed%'"
                    )
                )
            ).one()
            self.assertEqual(
                record[0], Claim.for_request("compete", KEY.retention, URL).key
            )
            self.assertEqual(len(record[1]), 32)
            self.assertEqual(record[2], timedelta(days=1))

    async def test_allocations(self) -> None:
        async def take() -> int:
            async with self.writer.sessions.begin() as s:
                return await allocate(s)

        values = await asyncio.gather(*(take() for _ in range(24)))
        self.assertEqual(len(set(values)), 24)
        self.assertGreater(min(values), 0)
        async with self.writer.sessions() as s:
            await s.begin()
            await persist(s, "explicit", URL)
            await s.rollback()
            self.assertIsNone(await s.get(Mapping, "explicit"))

    async def test_invalid_rows(self) -> None:
        for value in (0, -1):
            with self.assertRaises(IntegrityError):
                async with self.writer.sessions.begin() as s:
                    await persist(s, "invalid", URL, generated_id=value)
        for k, r in ((31, 32), (32, 33)):
            with self.assertRaises(IntegrityError):
                async with self.writer.sessions.begin() as s:
                    m = await persist(s, "digests", URL)
                    s.add(
                        Idempotency(
                            key_hash=b"x" * k,
                            request_hash=b"y" * r,
                            short_code=m.short_code,
                            created_at=m.created_at,
                            expires_at=m.created_at + timedelta(hours=1),
                        )
                    )
        async with self.reader.sessions.begin() as s:
            self.assertIsNone(await s.get(Mapping, "digests"))


if __name__ == "__main__":
    if os.getenv("DB_HOST") != "postgres" or os.getenv("PHASE2_DISPOSABLE") != "yes":
        raise SystemExit("Requires isolated verification environment")
    if not unittest.main(exit=False).result.wasSuccessful():
        raise SystemExit(1)
    print("database checks passed")
