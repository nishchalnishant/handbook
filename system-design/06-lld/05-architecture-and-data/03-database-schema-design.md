---
module: "System Design / Low-Level Design"
topic: "Database Schema Design for LLD"
subtopic: "ORM inheritance mapping, relationship tables, Splitwise schema, and optimistic vs pessimistic locking"
prerequisites: ["01-clean-architecture.md", "../04-concurrency/concurrency-patterns.md"]
difficulty: "hard"
tags: ["06-lld", "database", "schema", "orm", "locking"]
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

Your in-memory LLD class diagram looks crisp: `Car extends Vehicle`, `Truck extends Vehicle`, a `Seat` class with a `synchronized book()` method, and an `Expense` object holding a `List<Split>`. Then the interviewer asks two questions that separate mid-level from senior candidates: *"How do you persist this inheritance hierarchy in PostgreSQL?"* and *"What happens when two users on two different app servers click Book on Seat A12 at the exact same millisecond?"*

Two things fail immediately if you only designed for RAM:

1. **Object-Relational Impedance Mismatch.** Relational databases have tables, rows, and foreign keys—not class inheritance or object pointers. Picking the wrong table layout fills tables with `NULL`s or triggers expensive multi-table `JOIN`s on every read.
2. **Multi-node concurrency races.** A Java `synchronized` block or Python `threading.Lock` only coordinates threads inside **one process**. Across 5 stateless API containers, two requests hit separate JVMs and both overwrite the same database row—double-booking a seat or corrupting a wallet balance.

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

## 7. Takeaways & Connections

- **Inheritance mapping:** Default to **Single Table Inheritance** for simple hierarchies (fast, no joins) and **Class Table Inheritance** when subtypes diverge heavily.
- **Relationships & money:** Put FKs on the "Many" side, index join-table FKs explicitly, and store currency in `DECIMAL(12, 2)` or integer minor units—never `FLOAT`.
- **Concurrency at DB level:** JVM locks fail across multiple servers; use **optimistic locking (`version`)** for rare conflicts or **short pessimistic/atomic state transitions (`HELD` + TTL)** for high contention, always sorting multi-row IDs to prevent deadlocks.
- Architecture & API companions: [Clean Architecture in LLD](01-clean-architecture.md), [API Design for LLD](02-api-design-for-lld.md), [Architecture & Data Overview](README.md).
- Concurrency & selection guides: [Concurrency Patterns](../04-concurrency/concurrency-patterns.md), [Database Selection Tree](../../07-interview-templates/02-cheat-sheets/03-database-selection-tree.md).
- Applied in: [Design Splitwise](../06-problems/01-core-problems/05-design-splitwise.md), [Design BookMyShow](../06-problems/02-frequent-problems/06-design-bookmyshow.md), [Design a Parking Lot](../06-problems/01-core-problems/01-design-parking-lot.md).
