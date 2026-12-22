# Phase 2 lab · What happens when a client retries?

Imagine a creation succeeds and the client loses its connection before receiving
the answer. A retry with the same active key should get the original result.
A second independent creation for the same destination should still succeed.
Phase 2 builds the database operations behind those outcomes. Only health
routes exist. Start with [the six decisions](../coordination/DECISION_LOG.md).

## Trace the running processes

```text
Gateway                       Reader                    Writer
(no database)                 engine + pool             engine + pool
                              request session           request session
                                   | asyncpg                | asyncpg
                                   +-----------+------------+
                                               v
Alembic owner -------------------------> PostgreSQL 17
                                         named pgdata volume

Redis runs independently. Gateway forwarding and caching are future work.
```

SQL databases organize related facts into typed rows and columns. NoSQL
describes several models including key/value stores such as Redis. PostgreSQL
owns durable facts because a single transaction can enforce uniqueness and
referential integrity across both tables. A disposable cache can lose every key
without losing a mapping. Making it the allocator would couple uniqueness to
cache survival.

A PostgreSQL backend process serves each connection. The planner chooses a
way to access rows and the executor uses shared buffers and disk pages.
Multi-version concurrency control (MVCC) lets different statements see
different committed versions. Write-ahead logging records changes before
modified data pages must reach disk. Crash recovery replays that log.
The named volume survives container replacement. A lost volume still requires
a backup. This verification exercises persistence without testing disaster recovery.

## Read the schema

See [models.py](../../shared/models.py) and the independent
[initial migration](../../migrations/versions/0001_storage.py). A row describes
one mapping. An optional claim records one operation and references that row.

```text
shortcode_sequence -- allocate BIGINT --> url_mappings.generated_id

url_mappings                                  idempotency_records
  short_code PK VARCHAR(20) COLLATE "C" <----   short_code FK
  original_url TEXT                             key_hash BYTEA PK
  generated_id BIGINT UNIQUE                    request_hash BYTEA
  created_at TIMESTAMPTZ                        created_at TIMESTAMPTZ
  expires_at TIMESTAMPTZ nullable               expires_at TIMESTAMPTZ
                                  parent deletion cascades to children
```

- A primary key identifies one row and rejects nulls. The C collation gives
  deterministic comparisons. A pattern check limits codes to ASCII letters,
  digits, underscore and hyphen. Case and case variants remain distinct.
  The write phase must still reject reserved names and validate destinations.
- A unique positive generated number catches accidental duplicate allocation,
  at the cost of a second B-tree, additional write work and space including
  null entries. PostgreSQL allows multiple nulls here for aliases. Measure
  alias density before considering a smaller partial unique index. The TEXT
  destination has no index or uniqueness requirement.
- The sequence starts at one and advances by one without cycling. Two
  concurrent nextval calls receive different numbers. Roll back after taking
  41 and the next caller may receive 42. Reserving numbers outside transaction
  rollback avoids serializing all commits. MAX plus one races. Never reset the
  sequence in normal operation. Encoding comes later.
- PostgreSQL stores TIMESTAMPTZ instants. Sessions display UTC. The server
  default clock_timestamp() measures insertion time even in a long transaction.
  now() would keep the transaction start time. The check compares stored
  expiry and creation. SQL permits the unknown comparison for NULL expiry.
  At equality an expiring insertion fails. Future reads must reject expiry at
  or before the decision time, even while a row remains on disk.
- Both BYTEA hashes must be exactly 32 bytes. A foreign key prevents dangling
  claims. ON DELETE CASCADE removes associated claims in the same transaction.
  Physical deletion frees a name. An old bookmark could point to another
  person's destination. No production deletion, tombstones or automatic reuse
  are implemented. Revisit stale reads and late cache writes before Phase 7.

### Why these indexes?

The primary keys already have B-tree indexes. A B-tree keeps keys ordered,
so it can locate an exact match or start a range scan and stop after a batch.
The mapping expiry index omits permanent rows and breaks ties by shortcode.
An expiration index supports independent key cleanup. An index on the child
short_code helps PostgreSQL find children during cascades. PostgreSQL does
not automatically create that child index.

The [remote cases](../../scripts/database_checks.py) inspect actual catalog
definitions and run this bounded plan exercise on 256 synthetic rows.

```sql
EXPLAIN SELECT short_code FROM url_mappings
WHERE expires_at <= now() ORDER BY expires_at, short_code LIMIT 10;
```

Look for Limit, estimated rows and the scan or sort underneath. A sequential
scan can be cheaper on small tables. EXPLAIN estimates a plan. EXPLAIN ANALYZE
executes the statement. Never use it casually on writes. These cases establish
neither a production speedup nor a billion-row capacity estimate.

## Follow a transaction

[Fingerprinting](../../shared/fingerprint.py) accepts validated fields. It
normalizes aware instants to UTC, fills omitted optionals with null, sorts JSON
keys and encodes compact UTF-8. Changing query order, alias case, fragment or
percent encoding changes the fingerprint. An instant at 10:00 UTC and the
same day at 15:30 +05:30 agree. SHA-256 produces a fixed 32-byte digest.
It cannot turn a guessable key into a safe bearer secret. Future clients
must generate a fresh unpredictable key per operation and retain it for retries.

[Storage](../../shared/storage.py) uses ORM classes to map rows to Python
objects and SQLAlchemy Core expressions for PostgreSQL-specific insertion,
locks and sequence operations. In a transaction use a fresh session per task.
A future caller builds Claim.for_request from the same validated input used
for persistence, passing db.retention. The storage layer trusts this pairing.
A successful return inside the block is provisional until the block exits.

```python
async with db.sessions.begin() as session:
    mapping = await persist(session, alias, destination, expiry=instant, claim=claim)
# The context manager has committed here. Errors must leave the block.
```

1. Without a key, proceed to insertion. With a key, acquire a PostgreSQL
   transaction advisory lock using a signed 64-bit prefix of its digest.
   All writers must follow this convention. A prefix collision merely queues
   unrelated work. Compare full digests for identity.
2. At PostgreSQL's default READ COMMITTED isolation, the next statement sees
   the preceding lock holder's committed work. A lookup before the lock can
   miss an in-flight claim. Stronger snapshot isolation changes this reasoning
   and may need whole-transaction retries.
3. For an active key, replay the joined mapping on a fingerprint match or
   raise KeyConflict on mismatch. Expired claims are removed in the same
   transaction. Revalidate expiration against the database clock. Never
   extend an expired URL or change the old mapping.
4. INSERT ON CONFLICT DO NOTHING RETURNING atomically arbitrates the code.
   An empty result raises CodeTaken. A successful insertion supplies the
   database timestamp. Set claim expiration to the earlier of mapping expiry
   and creation plus configured retention. Flush to check constraints.
5. Commit both rows or roll back both. Let exceptions escape the transaction.
   Commit or rollback releases the lock. A failed reclaim restores the old
   claim. Concurrent retries then see either the new claim or the prior state.

ACID connects these steps. Atomicity prevents half a creation. Consistency
comes from constraints and business checks. Isolation controls what competing
transactions observe. Durability preserves confirmed commits under the assumed
storage configuration. A timeout after commit is ambiguous. Retry only with
a suitable idempotency contract. A permanent link may outlive a 24-hour key.
An expired key can create a different mapping after validation even when no
cleanup job has run.

## Own the connections

[database.py](../../shared/database.py) builds a URL from components so a
password containing @ or / stays data. [foundation.py](../../shared/foundation.py)
creates each engine during FastAPI lifespan. Construction is lazy. Readiness
borrows a connection and runs SELECT 1. A disconnected database leaves the
process live and returns a generic 503 for readiness. The gateway has no pool.
A later successful probe restores readiness. Connectivity alone does not
certify schema version or grants.

| Setting | Default and purpose |
| --- | --- |
| DB_HOST, DB_NAME, DB_USER, DB_PASSWORD | Required by reader and writer entry points |
| DB_PORT | 5432 |
| DB_POOL_SIZE, DB_MAX_OVERFLOW | 4 retained slots and zero additional connections per process |
| DB_POOL_TIMEOUT | 2 seconds waiting for a slot |
| DB_TIMEOUT | 3 seconds for connection, driver command and server statement limits |
| DB_PRE_PING | True, detects stale connections at checkout |
| DB_PROBE_TIMEOUT | 1 second overall readiness budget |
| DB_RETENTION_SECONDS | 86,400 by default, configurable from 1 to 31,536,000 |

asyncpg suspends the current coroutine during network I/O. A synchronous call
on the event loop could stall unrelated requests. AsyncSession tracks mutable
transaction state. Sharing it across tasks can mix writes or rollbacks.
request_session closes on exit. Use an explicit transaction and commit before
returning success. Engine disposal releases pooled connections on shutdown.

Two default processes can hold eight pooled connections. Multiply each pool
plus overflow by worker and replica counts, then reserve capacity for migrations,
administration and later cleanup. A caller waiting on a full pool times out.
First check for sessions left open and long transactions. Enlarging a pool
indiscriminately can move overload to PostgreSQL.

SecretStr masks settings and hide_parameters suppresses bind values. Driver
errors can still contain rejected rows. Never log exception chains, raw claims,
URLs, environment dumps or resolved Compose files. The session dependency
converts database failures into a safe exception. Keep future HTTP handlers
generic. Reader grants allow mapping SELECT. The writer can read and insert
both tables, reclaim claims and use the sequence. Only the isolated migration
process has owner access among Python processes.

## Reproduce and debug

Use the [README](../../README.md) environment and local checks. The remote
[workflow](../../.github/workflows/docker-integration.yml) runs
[verify_infrastructure.py](../../scripts/verify_infrastructure.py) on a standard
Linux runner. It generates isolated credentials, starts five containers,
uses a one-off Python container on the project network and always attempts
project-scoped cleanup. Operational checks fail explicitly. Embedded checks
reject optimized Python. No local database installation is needed.

[env.py](../../migrations/env.py) bridges async connections to Alembic's
synchronous migration API. The revision freezes DDL separately from evolving
ORM metadata. No replica creates tables at startup. The following commands
describe the isolated runner sequence with owner DB settings supplied privately.

```sh
alembic upgrade head
alembic check
# Disposable empty test environment only. Downgrade destroys stored rows.
alembic downgrade base
alembic upgrade head
alembic upgrade head
alembic check
```

Expect revision 0001, no unexpected generated operations and absent tables
and sequence after downgrade. Alembic comparison alone cannot prove every
check or sequence attribute. The verifier also inspects the catalog and runs
negative inserts. [init_roles.sh](../../scripts/init_roles.sh) creates roles
on fresh initialization. [grants.sql](../../scripts/grants.sql) must follow
schema creation. Existing volumes retain their original role and TCP rules.
Inspect them separately. Never erase a volume to fix authentication.

For a failed run, identify the last evidence marker. Check SQLSTATE 22001
for excess length, 23514 for check violations and 23505 for uniqueness.
Compare HTTP probes and Docker health separately. Restart measurements
include shutdown, startup and sampling delays. They cannot prove exact downtime.
Use the [report](../coordination/IMPLEMENTATION_REPORT.md) for actual outcomes.

## Exercises and interview practice

1. Trace two simultaneous creations with the same key and different aliases.
   Identify the waiting statement, the winner and the eventual conflict.
2. Set pool size to one on paper. Hold a transaction and predict which probe
   fails first. Compare with test_pool and test_probe_timeout.
3. Trace the same retry at hour 11 and hour 13 for a 12-hour mapping.
   Explain why the original timestamp fails validation at hour 13.
4. Sketch an expiry index containing four permanent and two expiring rows.
   Predict the number of entries and the order of tied expirations.

**Why is a unique key insufficient on its own?** It rejects duplicates, but
a writer that already committed the mapping can leave an unwanted extra link.
A single transaction plus ordered contention protects both records and lets
a waiter return the committed result.

**Why use a sequence if identifiers have gaps?** The allocator provides
concurrent uniqueness without holding a global transaction lock until commit.
Gaps are harmless because IDs carry no count or ordering promise.

**Why separate liveness and readiness?** Restarting healthy processes during
a database outage can create a reconnection storm. With separate probes the
process can recover without a restart while traffic is withheld.

**Self-assessment pending.** Can you explain a stale transaction clock,
a partial index, a pool timeout and a lost commit response? Which guarantees
disappear if another writer bypasses the advisory lock? What can go wrong
if a deleted alias is immediately reused?

Phase 3 requires architect review and separate authorization. Phase 1 learning
and this assessment remain open.
