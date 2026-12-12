---
module: "System Design / Low-Level Design"
topic: "Database Schema Design for LLD"
subtopic: "ORM inheritance mapping, relationships, normalization vs denormalization, index cost, soft deletes, audit columns, migrations, and optimistic vs pessimistic locking"
prerequisites: ["01-clean-architecture.md", "../04-concurrency/concurrency-patterns.md"]
difficulty: "hard"
tags: ["06-lld", "database", "schema", "orm", "locking", "indexing", "migrations"]
status: "unread"
---

# Database Schema Design for LLD

```mermaid
erDiagram
    USERS ||--o{ EXPENSES : "creates"
    USERS ||--o{ EXPENSE_PARTICIPANTS : "participates in"
    EXPENSES ||--o{ EXPENSE_PARTICIPANTS : "splits into"
    USERS {
        bigint id PK
        varchar name
        varchar email UK
    }
    EXPENSES {
        bigint id PK
        bigint creator_id FK
        varchar description
        decimal total_amount
        char currency
        timestamp created_at
    }
    EXPENSE_PARTICIPANTS {
        bigint id PK
        bigint expense_id FK
        bigint user_id FK
        decimal amount_owed
        decimal amount_paid
    }
```

## 1. The Problem & Intuition

[Clean Architecture](01-clean-architecture.md) keeps the domain free of SQL, but somebody still has to write the schema that the persistence adapter maps to. Your in-memory LLD class diagram looks crisp: `Car extends Vehicle`, `Truck extends Vehicle`, a `Seat` class with a `synchronized book()` method, and an `Expense` object holding a `List<Split>`. Then the interviewer asks two questions that separate mid-level from senior candidates: *"How do you persist this inheritance hierarchy in PostgreSQL?"* and *"What happens when two users on two different app servers click Book on Seat A12 at the exact same millisecond?"*

Three things fail if you only designed for RAM:

1. **Object-Relational Impedance Mismatch.** Relational databases have tables, rows, and foreign keys—not class inheritance or object pointers. Picking the wrong table layout fills tables with `NULL`s or triggers expensive multi-table `JOIN`s on every read.
2. **Multi-node concurrency races.** A Java `synchronized` block or Python `threading.Lock` only coordinates threads inside **one process**. Across 5 stateless API containers, two requests hit separate JVMs and both overwrite the same database row—double-booking a seat or corrupting a wallet balance.

3. **Schemas outlive code.** A class can be refactored in an afternoon; a column on a 100M-row table cannot. Indexes, deletion semantics and migration strategy have to be designed up front.

The fix is translating OOP hierarchies and relationships cleanly into relational normal forms while enforcing atomicity at the **database layer** via optimistic versioning (`version`) or pessimistic row locks (`SELECT ... FOR UPDATE`).

## 2. First-Principles Mechanics

### Mapping OOP Inheritance to Relational Tables

| Strategy | Table layout | Pros | Cons | Default rule |
|---|---|---|---|---|
| **Single Table Inheritance (STI)** | One `vehicles` table with `vehicle_type` discriminator + nullable subclass columns | Zero `JOIN`s, fast polymorphic queries | Many `NULL` columns; DB cannot enforce `NOT NULL` on subclass fields | **Default for simple hierarchies** with few subclass fields |
| **Class Table Inheritance (CTI)** | `vehicles` base table + `cars` and `trucks` tables with `PK=FK -> vehicles.id` | Normalized, zero wasted `NULL`s, strict constraints | Requires `JOIN` (or multiple queries) to hydrate one object | **Use when subclasses diverge heavily** with many unique columns |
| **Concrete Table Inheritance** | Separate `cars` and `trucks` tables duplicating base columns | Fast single-type queries, no `NULL`s | Polymorphic queries need `UNION ALL`; shared FKs break | Rare; only when subtypes are never queried together |

### Mapping Relationships

- **1-to-1 (`User` $\leftrightarrow$ `Profile`):** place a `FOREIGN KEY` on one table with a `UNIQUE` constraint (or share the same primary key).
- **1-to-Many (`Author` $\rightarrow$ `Books`):** place the `FOREIGN KEY` (`author_id`) on the **"Many"** side (`books`), indexed for fast child lookups.
- **Many-to-Many (`Students` $\leftrightarrow$ `Courses`, or `Expenses` $\leftrightarrow$ `Users`):** create a **junction / join table** (`expense_participants`) holding FKs to both sides plus edge attributes (`amount_owed`, `amount_paid`) and a composite uniqueness constraint `(expense_id, user_id)` if duplicates are disallowed.

### Normalization vs. denormalization

Normalize (3NF) first: every fact is stored once, so an update touches one row and the database can enforce constraints. Denormalize only for a measured read problem, and treat the duplicated value as a cache that your write path must keep correct. Take `expense_participants` with 30M rows (10M expenses, about 3 participants each). Showing "who owes what" needs the user's name: a normalized read joins `users` by primary key, about 3 index lookups per expense, which is negligible. Copying `user_name` into the participant row would save that join but turn a name change into an update of every row that user ever appeared in (say 300 rows for an average user, 30,000 for a heavy one), and any missed code path leaves stale names forever. By contrast, a per-user running balance is a good denormalization: computing `SUM(amount_paid - amount_owed)` over 30,000 rows per page load costs real I/O, while a `balances(user_id, group_id, net_amount)` table updated in the same transaction as the expense insert reads in one lookup. Rule of thumb: duplicate data that is read orders of magnitude more often than written, and update it inside the same transaction (or via an outbox event if it lives in another store). Never duplicate data whose source of truth changes often.

### Indexes: what they buy and what they cost

A B-tree index turns a full scan into a lookup of 3 to 4 page reads even at hundreds of millions of rows (see [Databases for System Design](../../01-foundations/03-database-foundations/01-databases.md) and [Index Structures](../../04-advanced-topics/03-internals/01-index-structures.md)). The cost is paid on every write and in storage. For a 50M-row table, one `BIGINT` index costs roughly 1 to 1.5 GB (key + row pointer + page overhead), and each `INSERT` updates every index, so a table with 6 secondary indexes does about 7 index and heap writes per insert and blocks heap-only updates in Postgres. Design rules that follow:

- Index every foreign key you filter or join on (Postgres does not do this for you), and every `WHERE`/`ORDER BY` pattern of a hot query.
- Use composite indexes with equality columns first, then the range or sort column: `(user_id, created_at DESC, id DESC)` serves "my latest items" and the keyset cursor from [API Design for LLD](02-api-design-for-lld.md). A leading-column prefix is reusable, so `(user_id, created_at)` makes a separate `(user_id)` index redundant.
- Low-selectivity columns (a `status` with 3 values) are poor standalone indexes. Use a partial index (`WHERE status = 'HELD'`) when only a small slice is queried, such as the hold-expiry sweeper.
- Use `UNIQUE` constraints for business invariants (`(expense_id, user_id)`, `(show_id, seat_no)`): they are an index and a correctness guarantee in one.

### Soft deletes and audit columns

A soft delete (`deleted_at TIMESTAMP NULL`) keeps history and allows undo, but it moves a rule from the database into every query: forget `WHERE deleted_at IS NULL` once and deleted data reappears. It also breaks plain `UNIQUE (email)` because a deleted user blocks re-registration. Mitigate with a partial unique index (`UNIQUE (email) WHERE deleted_at IS NULL`), a view or ORM filter that applies the predicate by default, and a retention job that hard-deletes after the window, since privacy rules (GDPR erasure) override "keep everything". For money, do not delete or update at all: ledgers are append-only and a correction is a new reversing row.

Put audit columns on every mutable table: `created_at`, `updated_at`, `created_by`, `updated_by`, plus `version` for optimistic locking. Use `TIMESTAMPTZ` (UTC) so rows from several regions order correctly. Anything stronger, such as who changed which field, belongs in an append-only `*_audit` table written by a trigger or from the same transaction.

### Migrations without downtime

Deployments are rolling, so for a while old and new code run against the same schema. Every migration must therefore be backward compatible with the previous release, which leads to the **expand / migrate / contract** pattern: (1) expand: add the new nullable column or table, deploy code that writes both; (2) migrate: backfill old rows in small batches; (3) contract: switch reads, then drop the old column one release later. Adding a `NOT NULL` column with a default, or building an index normally, can lock a big table for minutes, so use `CREATE INDEX CONCURRENTLY` and add constraints as `NOT VALID` followed by `VALIDATE CONSTRAINT`. Keep migrations versioned and forward-only in a tool such as Flyway or Alembic, and never edit a migration that has already run in any environment.

### Database-Level Concurrency: Optimistic vs. Pessimistic Locking

| Mechanism | SQL pattern | Conflict assumption | Latency & throughput profile | Best fit |
|---|---|---|---|---|
| **Optimistic Locking** | `UPDATE seats SET status='BOOKED', version=version+1 WHERE id=? AND version=?` | Conflicts are **rare** | Zero DB row locks held; caller checks `rows_affected == 1` and fails/retries on `0` | Normal booking flows, profile edits, inventory with low collision |
| **Pessimistic Locking** | `BEGIN; SELECT * FROM seats WHERE id=? FOR UPDATE; ... COMMIT;` | Conflicts are **frequent** | Blocks concurrent readers/writers on that row until `COMMIT`; risks pool exhaustion if held across HTTP calls | High-contention financial ledger rows, flash-sale queue slots (kept strictly short!) |

*Note on monetary columns:* Always store money as **`DECIMAL(12, 2)`** (or integer minor units like `BIGINT amount_cents`), **never `FLOAT`/`DOUBLE`**, to eliminate IEEE-754 rounding drift.

## 3. Worked Numerical / Trace Example

### Trace 1: Optimistic locking race on BookMyShow `Seat(id=123)`

Initial DB row: `(id=123, status='AVAILABLE', version=5)`.

| Time | Request A (Server 1) | Request B (Server 2) | DB row after step |
|---|---|---|---|
| $t=0\text{ ms}$ | `SELECT status, version FROM seats WHERE id=123` $\rightarrow$ `('AVAILABLE', 5)` | — | `('AVAILABLE', 5)` |
| $t=1\text{ ms}$ | — | `SELECT status, version FROM seats WHERE id=123` $\rightarrow$ `('AVAILABLE', 5)` | `('AVAILABLE', 5)` |
| $t=5\text{ ms}$ | `UPDATE seats SET status='BOOKED', version=6 WHERE id=123 AND version=5` $\rightarrow$ **1 row updated (Success!)** | — | `('BOOKED', 6)` |
| $t=7\text{ ms}$ | — | `UPDATE seats SET status='BOOKED', version=6 WHERE id=123 AND version=5` $\rightarrow$ **0 rows updated (Conflict!)** | `('BOOKED', 6)` |

Server 2 observes `rowcount == 0`, rolls back its transaction, and returns `409 Conflict` so User B chooses another seat—zero double-booking across distributed app servers.

### Trace 2: Splitwise `$120.00` equal dinner split (3 users)

Alice (`U1`) pays `$120.00` for dinner with Bob (`U2`) and Carol (`U3`):

- `expenses`: `(id=10, creator_id=1, description='Dinner', total_amount=120.00, currency='USD')`
- `expense_participants`:
  - `(expense_id=10, user_id=1, amount_paid=120.00, amount_owed=40.00)` $\rightarrow$ net balance `+80.00`
  - `(expense_id=10, user_id=2, amount_paid=0.00, amount_owed=40.00)` $\rightarrow$ net balance `-40.00`
  - `(expense_id=10, user_id=3, amount_paid=0.00, amount_owed=40.00)` $\rightarrow$ net balance `-40.00`

Invariant check: $\sum \text{amount\_paid} = 120.00 = \sum \text{amount\_owed}$, and $\sum \text{net} = +80 - 40 - 40 = 0.00$. Note how Splitwise's **Greedy Min-Cash Flow** simplification algorithm consumes these net balances purely in memory—independent of SQL—illustrating [Clean Architecture](01-clean-architecture.md).

### Trace 3: Splitwise gets groups, a new requirement on a populated schema

State today: `users` 1M rows, `expenses` 10M, `expense_participants` 30M. Product asks for groups and a fast "my balance in this group" screen.

1. **Expand.** `ALTER TABLE expenses ADD COLUMN group_id BIGINT NULL` is a metadata-only change, instant. Create `groups` and `group_members` (small tables). Deploy code that writes `group_id` for new expenses.
2. **Backfill.** Existing 10M expenses get a default personal group. Update in batches of 10,000 by primary-key range: 1,000 batches, each a short transaction, so no long locks and replication lag stays low.
3. **Index.** `CREATE INDEX CONCURRENTLY idx_expenses_group ON expenses (group_id, created_at DESC, id DESC)`: about 10M entries, roughly 0.3 GB, built without blocking writes.
4. **Contract.** `ALTER TABLE expenses ADD CONSTRAINT expenses_group_nn CHECK (group_id IS NOT NULL) NOT VALID`, then `VALIDATE CONSTRAINT` (scans without blocking writes), then the foreign key the same way.
5. **Denormalize.** Create `balances(group_id, user_id, net_amount)`. Without it, a heavy user's balance means summing 30,000 participant rows; with it, one primary-key lookup. The expense insert and the two `UPDATE balances` rows run in one transaction, and a nightly job recomputes from `expense_participants` and alerts on any drift.

## 4. Minimal Code / Config / Execution Pattern

### SQL DDL: Inheritance, Splitwise Schema, and Seat Locking

```sql
-- 1A. Single Table Inheritance (STI): fast, nullable subtype columns
CREATE TABLE vehicles_sti (
    id              BIGINT PRIMARY KEY,
    vehicle_type    VARCHAR(16) NOT NULL CHECK (vehicle_type IN ('CAR', 'TRUCK')),
    license_plate   VARCHAR(20) NOT NULL UNIQUE,
    num_doors       INT,            -- NULL for TRUCK
    payload_tons    DECIMAL(6, 2)   -- NULL for CAR
);

-- 1B. Class Table Inheritance (CTI): normalized, strict NOT NULL constraints
CREATE TABLE vehicles (
    id              BIGINT PRIMARY KEY,
    license_plate   VARCHAR(20) NOT NULL UNIQUE
);

CREATE TABLE cars (
    vehicle_id      BIGINT PRIMARY KEY REFERENCES vehicles(id) ON DELETE CASCADE,
    num_doors       INT NOT NULL
);

-- 2. Splitwise Relational Schema
CREATE TABLE users (
    id              BIGINT PRIMARY KEY,
    name            VARCHAR(100) NOT NULL,
    email           VARCHAR(255) NOT NULL UNIQUE
);

CREATE TABLE expenses (
    id              BIGINT PRIMARY KEY,
    creator_id      BIGINT NOT NULL REFERENCES users(id),
    description     VARCHAR(255) NOT NULL,
    total_amount    DECIMAL(12, 2) NOT NULL CHECK (total_amount > 0),
    currency        CHAR(3) NOT NULL,
    created_at      TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE expense_participants (
    id              BIGINT PRIMARY KEY,
    expense_id      BIGINT NOT NULL REFERENCES expenses(id) ON DELETE CASCADE,
    user_id         BIGINT NOT NULL REFERENCES users(id),
    amount_owed     DECIMAL(12, 2) NOT NULL CHECK (amount_owed >= 0),
    amount_paid     DECIMAL(12, 2) NOT NULL CHECK (amount_paid >= 0),
    UNIQUE (expense_id, user_id)
);

CREATE INDEX idx_expense_participants_user ON expense_participants(user_id, expense_id);

-- 2B. Soft delete, audit columns, partial indexes
CREATE TABLE app_users (
    id          BIGINT PRIMARY KEY,
    email       VARCHAR(255) NOT NULL,
    created_at  TIMESTAMPTZ NOT NULL DEFAULT now(),
    updated_at  TIMESTAMPTZ NOT NULL DEFAULT now(),
    created_by  BIGINT,
    version     INT NOT NULL DEFAULT 0,
    deleted_at  TIMESTAMPTZ                      -- NULL = live row
);
CREATE UNIQUE INDEX uq_app_users_email_live ON app_users (email) WHERE deleted_at IS NULL;
CREATE VIEW live_users AS SELECT * FROM app_users WHERE deleted_at IS NULL;

-- Partial index for the hold-expiry sweeper (tiny: only HELD rows)
CREATE INDEX idx_seats_held_expiry ON seats (hold_expires_at) WHERE status = 'HELD';

-- 2C. Online migration steps (expand / migrate / contract)
ALTER TABLE expenses ADD COLUMN group_id BIGINT;                       -- expand
UPDATE expenses SET group_id = 1 WHERE id BETWEEN 1 AND 10000 AND group_id IS NULL;  -- repeat per batch
CREATE INDEX CONCURRENTLY idx_expenses_group ON expenses (group_id, created_at DESC, id DESC);
ALTER TABLE expenses ADD CONSTRAINT expenses_group_nn CHECK (group_id IS NOT NULL) NOT VALID;
ALTER TABLE expenses VALIDATE CONSTRAINT expenses_group_nn;            -- contract

-- 3. Optimistic vs. Pessimistic Seat Booking
-- Optimistic (preferred when conflicts are rare):
UPDATE seats
SET status = 'BOOKED', version = version + 1
WHERE id = 123 AND version = 5;

-- Pessimistic (when conflicts are guaranteed; keep transaction ultra-short!):
BEGIN;
SELECT id, status FROM seats WHERE id = 123 FOR UPDATE;
UPDATE seats SET status = 'BOOKED' WHERE id = 123 AND status = 'AVAILABLE';
COMMIT;
```

### Python 3.9: Optimistic Locking Demonstration (SQLite)

```python
import sqlite3


def init_db(conn: sqlite3.Connection) -> None:
    conn.execute(
        "CREATE TABLE seats (id INTEGER PRIMARY KEY, status TEXT NOT NULL, version INTEGER NOT NULL)"
    )
    conn.execute("INSERT INTO seats (id, status, version) VALUES (123, 'AVAILABLE', 5)")
    conn.commit()


def book_seat_optimistic(conn: sqlite3.Connection, seat_id: int, expected_version: int) -> bool:
    cur = conn.execute(
        "UPDATE seats SET status = 'BOOKED', version = version + 1 WHERE id = ? AND version = ?",
        (seat_id, expected_version),
    )
    conn.commit()
    return cur.rowcount == 1


db = sqlite3.connect(":memory:")
init_db(db)
first_user_ok = book_seat_optimistic(db, 123, expected_version=5)
second_user_ok = book_seat_optimistic(db, 123, expected_version=5)
print(f"first={first_user_ok}, second={second_user_ok}")  # first=True, second=False
```

## 5. Failure Modes, Tradeoffs & Production Reality

| Failure Mode | Symptom | Root Cause | Production Fix |
|---|---|---|---|
| Using `FLOAT`/`DOUBLE` for money | Split totals differ by `0.01` (`39.999999` vs `40.00`) | Binary floating-point cannot represent base-10 decimals exactly | Use `DECIMAL(12, 2)` or `BIGINT` minor units (`cents`/`paise`) |
| Holding `FOR UPDATE` during HTTP payment | DB connection pool hits 100% and site stalls | Pessimistic row lock held across a 2–5 s Stripe/UPI call | Use a short DB transaction to mark `HELD` + `hold_expires_at`, release lock, pay, then finalize |
| In-memory `synchronized` for DB state | Double-booked seats across multiple API pods | JVM lock does not span across hosts | Enforce concurrency in DB (`version` optimistic check, `FOR UPDATE`, or `UNIQUE` constraint) |
| Lock-order deadlocks | `Deadlock found when trying to get lock` on multi-seat booking | Tx1 locks `[A2, A1]` while Tx2 locks `[A1, A2]` | Always sort locked resource IDs in canonical ascending order before `FOR UPDATE` |
| Unindexed foreign keys on join tables | `GET /users/42/expenses` degrades to full table scan | SQL creates indexes on `PK`/`UNIQUE`, not automatically on `FK`s in Postgres | Add explicit indexes on FK columns (`idx_expense_participants_user`) |
| Soft delete leaks | Deleted users reappear in a report; re-signup fails on duplicate email | Missing `deleted_at IS NULL` filter; plain `UNIQUE (email)` | Default filtered view or ORM filter, partial unique index, retention hard-delete |
| Over-indexing | Inserts slow down, disk grows faster than data | 8 secondary indexes on a write-heavy table, many redundant prefixes | Drop unused and prefix-redundant indexes (check `pg_stat_user_indexes`) |
| Blocking migration | API times out during deploy | `ALTER TABLE` or plain `CREATE INDEX` takes a lock on a 100M-row table | Expand/migrate/contract, `CONCURRENTLY`, `NOT VALID` then `VALIDATE`, batched backfill |
| Stale denormalized copy | `balances` disagrees with the participant rows | Write path updated one table but a bulk job skipped the other | Same-transaction update, reconciliation job with alerting |
| Polymorphic `entity_type + entity_id` | Orphaned child rows after parent deletion | One column points to multiple tables, so DB cannot enforce `FOREIGN KEY` | Use separate nullable FKs with a `CHECK` constraint or Class Table Inheritance |

**What breaks first in practice:** Holding `SELECT ... FOR UPDATE` across external network I/O (payment gateways or notification calls) and deadlocking on multi-row locks. A 3-second payment call inside a `FOR UPDATE` transaction ties up both the locked row and an entire DB connection; 30 concurrent users instantly starve a 20-connection pool. Always split **seat reservation** (`AVAILABLE -> HELD`) from **payment capture** and **final confirmation** (`HELD -> BOOKED`), and sort multi-seat IDs before locking.

## 6. Interview Angles

**[Easy] How do you map OOP inheritance (`Vehicle -> Car, Truck`) to SQL tables, and which strategy do you pick?**
The two primary choices are **Single Table Inheritance (STI)** (one `vehicles` table with a `type` column and nullable subtype fields) and **Class Table Inheritance (CTI)** (one base `vehicles` table plus `cars` and `trucks` tables linked by FK). Default to STI when subclasses share most columns and query speed matters; pick CTI when subclasses have many divergent fields and strict `NOT NULL` column constraints are required.

**Cross-questions:** What is Concrete Table Inheritance, and why is it usually avoided? How do you enforce that a `CAR` row in STI has `num_doors IS NOT NULL`? (`CHECK (vehicle_type <> 'CAR' OR num_doors IS NOT NULL)`.)
**Trap:** Saying "relational databases support inheritance directly"—even PostgreSQL table inheritance does not enforce cross-table unique/FK constraints the way developers expect.

**[Medium] For BookMyShow seat booking, would you use optimistic locking or pessimistic locking?**
For typical movie showtimes where conflicts on the exact same seat are rare, **optimistic locking** (`version` column in `WHERE id = ? AND version = ?`) is cleaner because it holds no database locks while users browse or enter card details. If contention is high (e.g., choosing any available seat during a flash sale), a very short **pessimistic** `SELECT ... FOR UPDATE SKIP LOCKED` or an atomic `UPDATE seats SET status = 'HELD', hold_expires_at = ... WHERE id = ? AND status = 'AVAILABLE'` prevents retry storms without holding locks during payment.

**Cross-questions:** How do you prevent a user from holding seats forever if they close their browser before paying? (Background sweeper or `WHERE status = 'AVAILABLE' OR (status = 'HELD' AND hold_expires_at < NOW())`.)
**Trap:** Relying on Java `synchronized` or `ReentrantLock` in `BookingService`—it fails as soon as you run two app servers behind a load balancer.

**[Hard] In a multi-seat checkout (`seats=["B4", "B3"]`), two users simultaneously try to book overlapping seats (`User 1: [B4, B3]`, `User 2: [B3, B4]`). How do you prevent DB deadlocks and phantom inconsistencies?**
Sort seat IDs deterministically (`["B3", "B4"]`) in the application before acquiring any row locks so every transaction acquires locks in the exact same order, eliminating circular wait (deadlocks). Wrap all seat updates + booking record creation in a single atomic transaction (`READ COMMITTED` with `FOR UPDATE` or optimistic `version` check across all rows verifying `updated_count == requested_seats.size()`). If `updated_count < requested_seats.size()`, roll back the entire transaction atomically so User 2 never gets half a booking.

**Cross-questions:** What isolation level does `UPDATE ... WHERE version = ?` require to prevent lost updates? (`READ COMMITTED` is sufficient in Postgres/MySQL because `UPDATE` re-evaluates the `WHERE` predicate against the latest committed row version after acquiring the row lock!)
**Trap:** Updating seats one by one in auto-commit mode without a transaction—leaving `B3` booked while `B4` fails.

**[Medium] When would you denormalize, and how do you keep the copy correct?**
Only after a measured read problem, and only for data that is read far more often than it changes. A per-group balance that would otherwise sum tens of thousands of rows is a good case; a copied display name is not, because one rename fans out into every row. Keep the copy correct by updating it in the same transaction as the source rows (or through an outbox event for another store), and run a periodic reconciliation that recomputes from the source of truth and alerts on drift.

**Cross-questions:** What if the balance table becomes a hot row for a very active group? (Shard the counter into N sub-rows and sum on read, or derive from an event stream.) How would you add a column to a 500M-row table without downtime?
**Trap:** Denormalizing up front "for speed" with no read pattern in hand, then paying for inconsistent data forever.

## 7. Takeaways & Connections

- **Inheritance mapping:** Default to **Single Table Inheritance** for simple hierarchies (fast, no joins) and **Class Table Inheritance** when subtypes diverge heavily.
- **Relationships & money:** Put FKs on the "Many" side, index join-table FKs explicitly, and store currency in `DECIMAL(12, 2)` or integer minor units—never `FLOAT`.
- **Concurrency at DB level:** JVM locks fail across multiple servers; use **optimistic locking (`version`)** for rare conflicts or **short pessimistic/atomic state transitions (`HELD` + TTL)** for high contention, always sorting multi-row IDs to prevent deadlocks.
- **Operational schema hygiene:** index FKs and hot filters but count the write cost, prefer partial unique indexes with soft deletes, put audit columns on every mutable table, and migrate with expand / migrate / contract.
- Database foundations and building blocks: [Databases for System Design](../../01-foundations/03-database-foundations/01-databases.md), [Index Structures](../../04-advanced-topics/03-internals/01-index-structures.md), [Sharding](../../02-building-blocks/03-data-partitioning/01-sharding.md), [Replication](../../02-building-blocks/03-data-partitioning/02-replication.md), [API Design and Contracts](../../02-building-blocks/05-composition/02-api-design-contracts.md).
- Architecture & API companions: [Clean Architecture in LLD](01-clean-architecture.md), [API Design for LLD](02-api-design-for-lld.md), [Architecture & Data Overview](README.md).
- Concurrency & selection guides: [Concurrency Patterns](../04-concurrency/concurrency-patterns.md), [Database Selection Tree](../../07-interview-templates/02-cheat-sheets/03-database-selection-tree.md).
- Applied in: [Design Splitwise](../06-problems/01-core-problems/05-design-splitwise.md), [Design BookMyShow](../06-problems/02-frequent-problems/06-design-bookmyshow.md), [Design a Parking Lot](../06-problems/01-core-problems/01-design-parking-lot.md).
