# Database & API Design

Finding ID prefix: `DATA` (schema, queries, migrations), `API` (interface design)

## Database schema

Read the actual schema — migration files, `schema.prisma`, models, DDL, or a live introspection if available. Do not infer the schema from application code; the two diverge, and the divergence is itself a finding.

**Integrity constraints.** The most common serious finding in this domain is a schema that delegates integrity to application code:

- Foreign keys declared in the ORM but not in the database, so orphaned rows accumulate and any direct write (a script, a backfill, a second service) breaks referential integrity.
- Missing `NOT NULL` on columns the application always populates — nullable-everything schemas force defensive null checks throughout the codebase.
- Missing unique constraints where uniqueness is enforced only by a read-then-write in application code, which races. Check email, slug, external ID, and idempotency-key columns specifically.
- No `CHECK` constraints on values with a known domain (status enums stored as free text, quantities that must be positive).
- `ON DELETE` behavior unspecified or set to cascade where it will silently destroy data.

**Types and precision.**

- **Money in floats is a Blocker.** Look for `float`/`double`/`real` on any monetary column; require integer minor units or `DECIMAL`/`NUMERIC`.
- Timestamps without timezone (`timestamp` vs `timestamptz`), or timezone handled inconsistently between columns. Storage in local time is a bug waiting for a DST boundary.
- Strings sized arbitrarily (`VARCHAR(255)` for everything) or unbounded `TEXT` on user input with no application-level limit — a cheap DoS and a storage problem.
- Enums as unconstrained strings; booleans that need a third state later.
- IDs: sequential integers exposed in URLs enable enumeration (cross-reference `security.md` A01 IDOR) and leak business volume.

**Indexing.** Compare the schema's indexes against the queries the code actually issues:

- Foreign key columns without indexes — the single most common cause of slow joins and lock contention on delete.
- Columns used in `WHERE`, `ORDER BY`, and `JOIN` predicates in hot paths with no supporting index.
- Composite index column order wrong for the query's predicates (leading column not the equality filter).
- Redundant indexes, or an index on every column, which taxes every write.
- Missing partial or covering indexes on large tables with a dominant query shape.
- Unbounded queries: no `LIMIT`, `SELECT *` on wide tables, no pagination on list endpoints.

**Normalization and access patterns.** Judge against the workload, not a textbook. Denormalization is legitimate when it serves a read pattern — the finding is *unintentional* denormalization: duplicated data with no synchronization mechanism, so the copies drift. Look for JSON/JSONB columns holding data that is queried and filtered, which usually means a relational structure was avoided rather than chosen against.

**Query patterns in application code.**

- **N+1 queries** — a loop issuing a query per iteration, or an ORM relation accessed inside a `.map()` without eager loading (`include`, `select_related`, `prefetch_related`, `joins`, dataloader). Frequent, high impact, easy to point at.
- Queries inside transactions that call external services, holding locks across network latency.
- Missing transactions around multi-statement invariants (create order + decrement stock).
- Transaction isolation assumptions never stated; read-modify-write without locking or a conditional update.
- Connection pool sizing absent or mismatched to the runtime's concurrency model; connections not released on the error path.

**Migrations.**

- Are migrations version-controlled, ordered, and reproducible from scratch on an empty database?
- Are they reversible, or at least is the irreversibility deliberate and documented?
- Destructive operations (`DROP COLUMN`, `ALTER TYPE`, `NOT NULL` on a populated table) without a backfill-and-backfill-verify path — these break during a rolling deploy because old and new code run concurrently. This is a launch-blocking class of finding, so check whether the deploy strategy tolerates it (`deployment-ops.md`).
- Index creation without `CONCURRENTLY` on a large Postgres table (locks writes).
- Data migrations mixed into schema migrations, making them non-rerunnable.
- Seed data required for the app to function but not captured in migrations.

**Backup and recovery.** Whether backups exist, are automated, are tested by restore, and what the RPO/RTO are. If nothing in the repo addresses this, it's a `Question` for pre-launch and a Blocker if the answer is "none."

## API design

**Contract.** Is there a machine-readable specification (OpenAPI, GraphQL schema, protobuf), is it generated from or verified against the implementation, and is it current? A hand-maintained spec that has drifted from the code is worse than none because clients trust it. Check one or two endpoints against the spec to test drift.

HTTP semantics follow **RFC 9110** — safe methods must not mutate, status codes carry their defined meanings, and caching headers mean what they say. Wire-format conventions (ISO 8601 timestamps, ISO 4217 currency, BCP 47 language tags, UUIDv7/ULID identifiers) are in `engineering-standards.md` §6; getting them wrong is expensive to correct once stored data and client contracts depend on them.

**Consistency.** Pick a resource and trace it across endpoints:

- Naming: plural vs singular, camelCase vs snake_case in payloads, path vs query parameters — inconsistency within one API is the finding.
- Status codes used semantically: 200 for errors is common and breaks every client's error handling. 201 with `Location` on create, 204 on delete, 400 vs 422 vs 500 used deliberately, 401 vs 403 distinguished.
- Error format: is there a single error envelope with a stable machine-readable code, or does each endpoint invent its own shape? **RFC 9457 Problem Details** (July 2023, obsoletes RFC 7807) is the standard to recommend where an API has invented its own. Do errors leak internals (cross-reference `security.md` A10)?
- Response envelopes: some endpoints returning bare arrays and others `{data: [...]}`.

**Behavior.**

- **Pagination** on every collection endpoint, with a documented strategy. Offset pagination degrades on large tables and is unstable under concurrent writes; cursor pagination is the better default for feeds. Missing pagination on a collection that will grow is both a scalability and a stability finding.
- **Idempotency** on non-safe operations that a client may retry — payments, order creation, webhook handlers. An `Idempotency-Key` mechanism or a natural dedup key. Without it, retries duplicate charges.
- **Filtering and sorting** parameters: are they allowlisted, or interpolated into a query (injection) or passed straight to the ORM (allowing sorting on unindexed columns as a cheap DoS)?
- **Bulk endpoints** with no cap on batch size.
- **Versioning:** is there a strategy at all, is it applied, and is there a deprecation path? An unversioned public API is a launch-readiness finding.
- **Breaking-change discipline:** removed fields, changed types, or narrowed enums in the current diff, if reviewing changes.
- **Timeouts and retries** on every outbound call, with backoff and jitter. Retries without idempotency amplify failures; retries without a cap cause retry storms.
- **Webhooks** — signature verification, replay protection via timestamp, delivery retries, and an endpoint that responds before doing work.

**GraphQL specifics,** if present: query depth and complexity limits (absence is a DoS Blocker on a public endpoint), introspection disabled in production, per-resolver authorization rather than only at the top level, N+1 mitigated with dataloaders, and errors not leaking resolver internals.

**gRPC / event-driven specifics:** schema evolution compatibility (field numbers reused is a Blocker), consumer idempotency, dead-letter handling, ordering assumptions stated, and poison-message handling.

## Severity calibration

**Blocker:** money in floats; migration that will destroy data or break a rolling deploy; missing unique constraint on an identity field where duplicates corrupt business logic; no backups; unbounded public collection endpoint that will take the database down.

**High:** N+1 on a primary user path; missing FK constraints permitting orphan data; no idempotency on payment endpoints; no pagination on a growing collection; spec drift on a public API with third-party consumers.

**Medium:** inconsistent status codes and naming; missing indexes on secondary paths; offset pagination on moderate tables; absent API versioning on an internal API.

**Low:** naming conventions, redundant indexes, envelope inconsistency on internal endpoints.

## Boundaries

Query performance claims need either an `EXPLAIN` plan or an argument from the schema and the query shape. Without data volumes, say "will degrade as `orders` grows past roughly N rows" rather than asserting current slowness — and ask for the row counts, which the team can supply in a sentence.
