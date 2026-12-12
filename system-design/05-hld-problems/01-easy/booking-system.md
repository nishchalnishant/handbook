---
module: "System Design / HLD Problems"
topic: "Booking System (Hotels / Flights)"
subtopic: "Hold-then-confirm reservation, optimistic vs pessimistic locking, Redis pre-filter, cancellation saga"
prerequisites: ["../../02-building-blocks/04-coordination/02-distributed-locks.md"]
difficulty: "intermediate"
tags: ["hld", "booking", "reservation", "optimistic-locking", "overbooking", "idempotency", "saga"]
status: "unread"
---

# Design a Booking System (Hotels / Flights)

```mermaid
sequenceDiagram
    participant C as "Client"
    participant S as "Search Service"
    participant B as "Booking Service"
    participant R as "Redis (hold TTL 10m)"
    participant P as "PostgreSQL"
    participant Pay as "Payment Service"
    C->>S: "GET /search (ES then availability SQL)"
    C->>B: "POST /reserve"
    B->>P: "UPDATE inventory (CAS on version)"
    B->>R: "SET hold:res123 EX 600"
    B-->>C: "reservation_id, expires_at"
    C->>B: "POST /confirm (payment_token, Idempotency-Key)"
    B->>Pay: "charge (outside DB transaction)"
    B->>P: "booking CONFIRMED, delete hold"
```

## 1. The Problem & Intuition

A reservation is a claim on a scarce resource, so it needs the mutual exclusion covered in [distributed locks](../../02-building-blocks/04-coordination/02-distributed-locks.md), with one twist: the claim must outlive a slow human payment step without holding a lock. Asked at Amazon, Booking.com, Expedia and Airbnb. Users search for availability, view listings and reserve a room or seat; two users must never get the same unit for the same dates.

**Functional requirements:** search availability by dates and criteria; reserve; cancel (releasing inventory); view booking; staff manage inventory.

**Non-functional requirements**

- Scale: 10M searches/day and 1M bookings/day, about 12 bookings/s average and 100/s at peak.
- Consistency: double-booking is a hard failure, so the reservation write needs ACID.
- Latency: search under 200 ms, booking under 500 ms P99.
- Availability: 99.99% for search, 99.9% for booking.
- Hot-item spikes: a concert or sports sale can send 10,000 attempts/s at a single inventory item.

**Why the naive design breaks.** The classic race: two users both read `available_count = 1`, both pass the check, both write. A second naive option is to hold a database lock while charging the card, but payment takes 300 ms or more, so the row lock is held across an external network call and throughput on a hot row collapses to a few requests per second. The fix is to separate "claiming inventory" (fast, local, ACID) from "taking money" (slow, external, retryable).

## 2. First-Principles Mechanics

### Two-step hold then confirm

1. **Reserve (hold):** atomically decrement inventory in PostgreSQL and create a reservation with a 10-minute TTL (Redis key plus an `expires_at` column).
2. **Confirm:** process payment outside any DB lock. On success mark the booking CONFIRMED and clear the hold. On failure or expiry, release the hold by incrementing `available_count`.

Users get time to pay, and no database lock is held during payment.

### Choosing concurrency control by contention

| Option | Mechanism | Strength | Weakness |
|---|---|---|---|
| Optimistic (version CAS) | `UPDATE ... WHERE version = :v AND available_count >= 1`; 0 rows affected means someone won | No lock between read and write, fails fast | Doomed retries pile up under heavy contention |
| Pessimistic | `SELECT ... FOR UPDATE` | Always correct | Serializes a hot row; the lock queue becomes the outage |
| Redis atomic DECR pre-filter + optimistic DB write | Lua check-and-decrement sheds sold-out traffic before Postgres | About 10x less DB contention in flash sales | Redis count can drift; DB remains the authority |

Recommendation: optimistic locking for normal traffic; Redis pre-filter plus optimistic locking for flash sales. Last lines of defense are DB constraints: `CHECK (available_count >= 0)` and a unique constraint on `(inventory_id, stay_date, booking_id)`.

### Multi-night stays

A stay of three nights touches three `inventory` rows (one per `stay_date`), and all three decrements must succeed or none. Run them in one transaction, updating rows in ascending date order so two overlapping bookings acquire row locks in the same order and cannot deadlock. If any CAS affects 0 rows, roll back the whole transaction and report the date that sold out.

### Search versus source of truth

Search filters (location, amenities, geo, price) go to Elasticsearch, fed from PostgreSQL by CDC (Debezium to Kafka to ES indexer; see [change data capture](../../01-foundations/05-advanced-distributed-theory/03-change-data-capture.md)). ES narrows to candidate `property_id`s in under 10 ms, then one SQL query reads authoritative availability for only those. Never trust the ES index for availability: it is seconds stale, and a stale "available" is a double-book. Popular weekends can be cached in Redis for 30 s and invalidated on any booking or cancellation.

### Cancellation as a local transaction plus a compensating saga

Cancel and inventory release happen in one local ACID transaction (set status CANCELLED, increment `available_count`, insert a `refund_request`). The refund is a separate, idempotent, retried step by the payment service; its failure never rolls back the cancellation. This is the reverse of the booking saga (see [saga pattern](../../09-patterns/01-data-consistency/03-saga-pattern.md)). Store the cancellation policy on the booking at creation (for example full refund over 7 days before check-in, 50% within 7 days, none under 24 hours) and apply it at cancel time.

## 3. Worked Numerical / Trace Example

```text
Bookings:        1M / day
Avg QPS:         1e6 / 86,400            = ~11.6 -> ~12/s
Peak:            ~100/s (flash sale), per hot item up to 10,000 attempts/s
Searches:        10M / day = ~116/s avg; peak 5x = ~580/s
Booking row:     ~300 B -> 1M * 300 B    = 300 MB/day = ~110 GB/yr
Inventory rows:  1,000 rooms * 365 days  = 365K rows per property
                 100K properties         = 36.5M rows * ~100 B = ~3.7 GB (fits in RAM / one primary)
Holds in Redis:  100/s * 600 s TTL       = ~60K live keys (negligible)
```

Flash sale trace, 1,000 seats and 100,000 users: Redis `inventory:evt42` starts at 1000. The Lua script admits the first 1,000 requests and rejects the other 99,000 in under a millisecond, so Postgres sees about 1,000 CAS writes instead of 100,000. Each admitted request creates a 10-minute hold; unpaid holds expire and a sweeper returns count to both Redis and Postgres.

## 4. Minimal Code / Config / Execution Pattern

```http
GET  /api/v1/search?location=NYC&check_in=2026-07-01&check_out=2026-07-03&guests=2
POST /api/v1/bookings/reserve   {"inventory_id":"inv456","check_in":"2026-07-01","check_out":"2026-07-03","user_id":"u789"}
     -> 200 {"reservation_id":"res123","expires_at":"2026-06-29T12:10:00Z","price":300}
POST /api/v1/bookings/confirm   {"reservation_id":"res123","payment_token":"tok_abc"}   Idempotency-Key: <uuid>
     -> 201 {"booking_id":"bk999","status":"CONFIRMED"}
DELETE /api/v1/bookings/{booking_id}
     -> 200 {"refund_amount":300,"status":"CANCELLED"}
```

```sql
CREATE TABLE inventory (
  inventory_id    TEXT PRIMARY KEY,
  property_id     TEXT NOT NULL,
  stay_date       DATE NOT NULL,
  available_count INT  NOT NULL CHECK (available_count >= 0),
  price_cents     INT  NOT NULL,
  version         INT  NOT NULL DEFAULT 0
);
CREATE INDEX idx_inv_search ON inventory (property_id, stay_date, available_count);

CREATE TABLE bookings (
  booking_id      TEXT PRIMARY KEY,
  user_id         TEXT NOT NULL,
  inventory_id    TEXT NOT NULL REFERENCES inventory(inventory_id),
  status          TEXT NOT NULL CHECK (status IN ('PENDING','CONFIRMED','CANCELLED')),
  idempotency_key TEXT NOT NULL UNIQUE,
  expires_at      TIMESTAMPTZ,
  total_cents     INT NOT NULL
);

-- Optimistic reserve: 0 rows affected means lost the race
UPDATE inventory
SET available_count = available_count - 1, version = version + 1
WHERE inventory_id = 'inv456' AND version = 42 AND available_count >= 1;
```

```lua
-- Redis pre-filter: atomic check-and-decrement (KEYS[1] = stock key)
local n = tonumber(redis.call('GET', KEYS[1]) or '0')
if n > 0 then
  redis.call('DECR', KEYS[1])
  return 1
end
return 0
```

Locks and holds only work if every writer follows the same protocol, which is why the `CHECK` constraint stays even though application code also checks. The `UNIQUE` idempotency key means a client retrying `/confirm` after a timeout hits the same row instead of charging twice.

## 5. Failure Modes, Tradeoffs & Reality

| Failure Mode | Symptom | Root Cause | Fix |
|---|---|---|---|
| Double-booking | Two confirmations for one room | Read-check-write without CAS or lock | Version CAS plus `CHECK (available_count >= 0)` |
| Lock-queue meltdown | Booking latency in seconds on a hot item | `FOR UPDATE` serializing 10K attempts/s | Redis pre-filter, optimistic CAS |
| Duplicate charge | Customer billed twice | Client retries confirm after timeout | Idempotency key, unique constraint |
| Phantom unavailable | Rooms stay held after abandonment | Hold never released | TTL expiry plus sweeper job incrementing count |
| Stale search | Shows available, booking fails | ES index lag from CDC | ES for filtering only; confirm via SQL |
| Cancelled but not refunded | Booking cancelled, money not returned | External refund failed | Queue refund with retries and idempotency; reconcile |
| Deadlock on multi-night stay | Occasional 40P01 errors | Rows locked in inconsistent date order | Update in ascending `stay_date` order, retry on deadlock |
| Redis/DB drift | Redis says sold out, DB has stock | Crash between DECR and DB write | Treat DB as authority, periodic reconcile |

**What breaks first in practice:** the hot inventory row. Average load (12 bookings/s) is trivial; one popular item under 10,000 attempts/s is what takes down a lock-based design, followed by hold-expiry bugs that leak inventory.

## 6. Interview Angles

**[Easy] How does optimistic locking prevent double-booking?**
Read the row with its version, then update with `WHERE version = :v AND available_count >= 1`. Only one concurrent writer matches; the other gets 0 rows affected and retries or is rejected, with no lock held between read and write.
**Cross-questions to expect:** When is pessimistic better? What does the 10-minute hold do?
**Trap:** Checking `available_count` in application code and then updating without a conditional write.

**[Medium] Payment fails after the hold is created. What happens?**
Payment runs outside the DB transaction. On failure, mark the reservation failed and release the hold (increment `available_count`); if the client never returns, the TTL plus a sweeper does it. Idempotency keys make a retried confirm safe.
**Cross-questions to expect:** What if payment succeeds but the confirm write fails? (Reconcile via payment webhook.) How do you size the TTL?
**Trap:** Wrapping the payment call inside the inventory transaction.

**[Hard] 100,000 users try to buy the last 1,000 seats at once. Design for it.**
Put a virtual queue or Redis Lua DECR in front to admit only 1,000 requests and shed the rest in microseconds. Admitted requests create holds with optimistic CAS in Postgres. Reconcile Redis against Postgres periodically, with Postgres authoritative. Optionally support configurable overbooking by raising the cap above physical capacity for airline-style models.
**Cross-questions to expect:** How do you keep Redis consistent with Postgres? How do you make admission fair? How do you support a configurable overbooking rate?
**Trap:** Using `SELECT FOR UPDATE` on the single hot row, which makes the lock queue the outage.

## 7. Takeaways & Connections

- Separate claiming inventory (fast, ACID) from charging (slow, external) with a hold-then-confirm flow.
- Pick concurrency control by contention: optimistic normally, Redis pre-filter for spikes; DB constraints are the final guard.
- Elasticsearch is for filtering, Postgres is the source of truth for availability.
- Cancellation is a local transaction plus an idempotent compensating refund.

Related: [Distributed locks](../../02-building-blocks/04-coordination/02-distributed-locks.md), [Retry and idempotency](../../09-patterns/02-architecture-and-scaling/03-retry-and-idempotency.md), [Overload control](../../03-scaling/06-overload-control-and-timeouts.md), [Two-phase commit](../../09-patterns/01-data-consistency/02-two-phase-commit.md), [Saga pattern](../../09-patterns/01-data-consistency/03-saga-pattern.md), [PostgreSQL internals](../../04-advanced-topics/03-internals/06-postgresql-internals.md), [Hotel booking (hard)](../03-hard/hotel-booking.md), [Payment system (hard)](../03-hard/payment-system.md). Frameworks: [HLD template](../../07-interview-templates/01-frameworks/01-hld-template.md), [Capacity estimation](../../07-interview-templates/02-cheat-sheets/02-capacity-estimation.md), [Trade-offs cheat sheet](../../07-interview-templates/02-cheat-sheets/01-trade-offs-cheat-sheet.md).
