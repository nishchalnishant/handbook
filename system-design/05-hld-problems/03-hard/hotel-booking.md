---
module: "System Design / HLD Problems"
topic: "Design a Hotel Booking System (Booking.com)"
subtopic: "Double-booking prevention, availability search at scale, hold-then-confirm, materialized per-night pricing"
prerequisites: ["../01-easy/booking-system.md", "../../02-building-blocks/04-coordination/02-distributed-locks.md"]
difficulty: "advanced"
tags: ["hld", "hotel-booking", "double-booking", "availability", "exclusion-constraint", "elasticsearch", "pricing"]
status: "unread"
---

# Design a Hotel Booking System (Booking.com)

Asked at Booking.com, Expedia, Airbnb, and Amazon. The easy lesson, [Booking System](../01-easy/booking-system.md), introduces the hold-then-confirm reservation model for a single inventory. This hard variant adds what changes at marketplace scale: **date-range inventory** (a stay is many nights), **two-stage search** over hundreds of thousands of hotels with deliberately stale availability, **materialized per-night pricing**, and flash-sale contention. Read the easy one first. This lesson does not re-derive hold and confirm basics, and it leans on the same idea as [Distributed Locks](../../02-building-blocks/04-coordination/02-distributed-locks.md): a correctness guarantee must live where the data lives, not in a lock a client can lose.

```mermaid
flowchart LR
    U["User"] -->|"search"| SS["Search Service"]
    SS -->|"geo + price + rating"| ES["Elasticsearch (candidates)"]
    SS -->|"pipelined availability check"| RD["Redis (availability counters)"]
    U -->|"book"| BS["Booking Service"]
    BS -->|"hold (TTL 10 min)"| PG["PostgreSQL (room_nights, bookings)"]
    BS -->|"authorize"| PAY["Payment Service"]
    BS -->|"booking-events"| K["Kafka"]
    K --> RD
    K --> EM["Email / Review Prompt"]
```

## 1. The Problem & Intuition

Users search hotels by city, dates, and guests, view available rooms, book with payment, cancel, and review. Hotels set prices per room type per date. Scale: 500K hotels, 2M rooms, 10M searches/day, 500K bookings/day, 100K concurrent searches. Targets: search under 1 s, booking confirmation under 3 s, **no double-booking under any concurrency**, 99.99% availability.

Why naive designs break:

1. **Check-then-insert.** Alice and Bob both read "R456 available July 1 to 5" and both insert a booking. Application-level checks cannot close that window.
2. **Query live availability per hotel during search.** Paris has about 50,000 hotels. A search that touches each one's calendar means tens of thousands of DB queries per request.
3. **Compute price from rules at checkout.** A manager edits a rule mid-transaction and the guest is charged a total they never saw.
4. **Hold a DB lock across payment.** Payment takes 2 to 5 seconds. Locks held that long serialize a hot room.

The central principle is a separation of concerns. **Inventory correctness is enforced by the database and must be strong. Search availability is allowed to be stale. The soft hold is for user experience, not correctness.**

## 2. First-Principles Mechanics

### Entities

| Entity | Key fields |
|---|---|
| `Hotel` | hotel_id, name, city, lat, lng, star_rating, amenities[] |
| `Room` | room_id, hotel_id, room_type, max_guests |
| `Booking` | booking_id, user_id, room_id, stay (check_in to check_out), status, total_price, payment_id |
| `RoomPricing` | room_id, date, base_price, min_stay_nights |
| `Review` | review_id, hotel_id, user_id, booking_id, rating, text |

### Preventing double-booking

A pre-seeded `room_availability(room_id, date)` table with a `UNIQUE(room_id, date)` constraint does not prevent anything on its own, because the rows already exist. Correctness needs one of two real mechanisms:

- **Row locks on per-night rows.** `SELECT ... FOR UPDATE` over the date range, check every night is `available`, update to `booked`, insert the booking, all in one transaction. Correct, but under a flash sale on one room every attempt queues on the same locks.
- **A constraint that rejects overlap.** Store each booking's stay as a `daterange` and add a Postgres exclusion constraint `EXCLUDE USING gist (room_id WITH =, stay WITH &&)` (needs `btree_gist`). Concurrent attempts race optimistically, and the database rejects the loser with no held locks. Equivalent variant: one `room_nights` row per booked night with a `UNIQUE(room_id, night)` primary key, so any overlap collides on at least one night.

Either way the DB is the arbiter. Both are cheap at this write volume (peak under 100 bookings/s).

### Hold, then confirm

To avoid users paying and then discovering a conflict, a booking first writes a `held` row (the same constraint applies, so a hold really reserves) with `expires_at = now() + 10 min`. Payment is then authorized (card hold, not capture), and the row is flipped to `confirmed`. A sweeper releases expired holds. The hold is a UX optimization. The constraint is the guarantee. Payment calls need an idempotency key per booking to avoid double charges on retries (see [Retry and Idempotency](../../09-patterns/02-architecture-and-scaling/03-retry-and-idempotency.md)), and cancellation or payment failure after confirmation is a compensation flow ([Saga Pattern](../../09-patterns/01-data-consistency/03-saga-pattern.md)).

### Availability search: two-stage and deliberately stale

Split the query. **Stage 1 (expensive filter):** Elasticsearch returns candidates by geo, price, rating, and amenities, ranked, in pages. **Stage 2 (cheap check):** a pipelined Redis lookup of per-hotel, per-date available-room counters (`DECRBY` on booking, `INCRBY` on cancel) filters candidates to those with `count > 0` for every night. Counters may be up to about 60 s stale. A user occasionally sees "sold out" at checkout, which is acceptable, because the double-booking guarantee lives in the DB. Making search strongly consistent would require a live DB read per hotel and collapse the design.

### Materialized per-night pricing

A rate plan is a policy that changes, but a booking is a contract that must not. Flatten policy into `room_pricing(room_id, date, base_price, min_stay_nights)`. At booking, sum the concrete per-night prices and **snapshot** them on the booking. Manager edits affect only future bookings, and the table doubles as the audit record for disputes. Minimum stay is the `max()` across the range, so one holiday night with a 3-night minimum gates the whole stay.

### Sharding, modification and cancellation

Bookings shard cleanly by `hotel_id`: every overlap check involves one room, and a room belongs to one hotel, so the exclusion constraint stays inside a single shard and no cross-shard transaction is needed. Search is the only read path that crosses hotels, and it goes through Elasticsearch and Redis, not the bookings shards. Modifying dates is a cancel plus a new hold done in one transaction, so the guest never ends up with neither stay if the new dates conflict. Cancellation flips the row to `cancelled`, which removes it from the partial exclusion constraint, then emits a `booking-events` message so Redis counters are `INCRBY`-ed back. Refund amount comes from the cancellation policy applied to the snapshotted prices, not today's prices.

### Flash sales

When one hotel drops prices at midnight and 100,000 users chase 50 rooms, contention is on a handful of rows. Use the optimistic constraint approach, a Redis atomic `DECR` as a fast admission semaphore in front (reject early when it hits zero, reconcile with the DB asynchronously), and a queue or waiting room to smooth the burst (admission and shedding mechanics are in [Overload Control and Timeouts](../../03-scaling/06-overload-control-and-timeouts.md); the waiting room is a queue whose depth you bound, see [Queueing and Tail Latency](../../03-scaling/05-queueing-and-tail-latency.md)).

| Concern | Naive | Chosen design | Tradeoff |
|---|---|---|---|
| Double-booking | App check | Exclusion constraint or per-night unique rows | Needs btree_gist or finer schema |
| Hot room | Pessimistic locks | Optimistic race plus Redis admission semaphore | Rare rejected attempts |
| Search | Live per-hotel DB query | ES candidates then Redis counters | Up to 60 s stale |
| Price | Rules at checkout | Materialized per night, snapshotted | More rows |
| Payment | Lock across charge | Hold with TTL, then confirm | Sweeper required |

## 3. Worked Numerical / Trace Example

Inputs: 500K hotels, 2M rooms, 10M searches/day, 500K bookings/day.

**Search load**

- 10M / 86,400 = about 115 searches/s average. Peak at 10x = about 1,150/s.
- Naive live check: each search touching 2M rooms is impossible. Even one overlap query per room for the 50K Paris hotels is far beyond any DB.
- Two-stage: ES returns candidates in pages of 100. Redis checks 100 hotels per page, one pipelined hash lookup per hotel returning the 4 to 7 nightly counters for the stay. 1,150 x 100 = 115,000 hash lookups/s, easily spread over a small Redis cluster.

**Availability cache size**

- 500K hotels x 365 days x 10 B = 1.825 GB. Fits one instance (replicate for HA).

**Calendar rows (if per-night rows are used)**

- 2M rooms x 365 = 730M rows. At about 50 B each, about 36.5 GB. Partition by `room_id` hash or date to keep indexes small. The exclusion-constraint design stores only actual bookings instead.

**Booking writes**

- 500K / 86,400 = about 5.8/s average. Peak 10x = about 58/s. At 500 B each, 58 x 500 B = 29 KB/s. This is trivially small for a DB, and the problem is concurrency, not throughput.

**Payments**

- 500K x 150 dollars = 75 million dollars/day. Authorization at booking, capture at check-in or 24 h before.

**Trace: two users, one room.** Alice and Bob both click book for R456, July 1 to 5. Each inserts a `held` booking with `stay = [2026-07-01, 2026-07-05)`. Alice's insert commits. Bob's insert violates the exclusion constraint and returns SQLSTATE 23P01. The service returns 409 and the UI offers alternatives. No locks were held while Alice authorizes payment. If Alice's payment fails, her hold is set to `cancelled` and the dates reopen. If she abandons it, the sweeper expires it after 10 minutes.

**Trace: flash sale.** 100,000 requests, 50 rooms. A Redis `DECR avail:{hotel}:{date}` admits the first 50. The other 99,950 get an immediate "sold out" without touching Postgres. Admitted requests then race on the DB constraint. The 1,150-searches/s search path is unaffected because it reads counters.

## 4. Minimal Code / Config / Execution Pattern

```http
GET /api/v1/hotels/search?city=Paris&check_in=2026-07-01&check_out=2026-07-05&guests=2
-> 200 { "hotels": [{ "hotel_id": "h123", "name": "Hotel Lumiere", "rating": 4.5, "min_price": 150 }] }

POST /api/v1/bookings
Idempotency-Key: 7f3c...
{ "room_id": "r456", "check_in": "2026-07-01", "check_out": "2026-07-05", "guest_count": 2 }
-> 201 { "booking_id": "b789", "status": "held", "expires_at": "2026-06-29T15:10:00Z", "total_price": 720 }
-> 409 { "error": "room_unavailable" }

POST /api/v1/bookings/{id}/confirm   -> 200 { "status": "confirmed" }
DELETE /api/v1/bookings/{id}         -> 200 { "status": "cancelled", "refund_amount": 720 }
```

```sql
CREATE EXTENSION IF NOT EXISTS btree_gist;

CREATE TABLE bookings (
  booking_id   BIGINT PRIMARY KEY,
  user_id      BIGINT NOT NULL,
  hotel_id     BIGINT NOT NULL,
  room_id      BIGINT NOT NULL,
  stay         DATERANGE NOT NULL,                 -- [check_in, check_out)
  status       TEXT NOT NULL CHECK (status IN ('held','confirmed','cancelled','expired')),
  expires_at   TIMESTAMPTZ,
  total_price  NUMERIC(10,2) NOT NULL,
  price_snapshot JSONB NOT NULL,                   -- per-night prices at booking time
  payment_id   TEXT,
  idempotency_key TEXT UNIQUE,
  -- the correctness floor: no overlapping live stays for the same room
  CONSTRAINT no_overlap EXCLUDE USING gist (room_id WITH =, stay WITH &&)
    WHERE (status IN ('held','confirmed'))
);
CREATE INDEX idx_bookings_hotel_stay ON bookings USING gist (hotel_id, stay);

CREATE TABLE room_pricing (
  room_id        BIGINT NOT NULL,
  date           DATE NOT NULL,
  base_price     NUMERIC(10,2) NOT NULL,
  min_stay_nights INT NOT NULL DEFAULT 1,
  PRIMARY KEY (room_id, date)
);

-- Sweeper: release expired holds
UPDATE bookings SET status = 'expired'
WHERE status = 'held' AND expires_at < now();
```

```python
from datetime import date, timedelta

class BookingError(Exception):
    pass

def quote(prices_by_date, check_in, check_out):
    """prices_by_date: {date: (base_price, min_stay_nights)}. Returns (total, snapshot)."""
    nights = (check_out - check_in).days
    days = [check_in + timedelta(n) for n in range(nights)]
    rows = [prices_by_date[d] for d in days]
    if nights < max(r[1] for r in rows):
        raise BookingError("minimum stay not met")
    snapshot = {d.isoformat(): r[0] for d, r in zip(days, rows)}
    subtotal = sum(snapshot.values())
    total = subtotal * (0.9 if nights >= 7 else 1.0)  # weekly discount
    return total, snapshot

prices = {date(2026, 7, d): (180, 1) for d in range(1, 5)}
total, snap = quote(prices, date(2026, 7, 1), date(2026, 7, 5))
assert total == 720 and len(snap) == 4
```

Redis admission semaphore (Lua is not required because `DECR` is atomic):

```text
DECR avail:h123:2026-07-01      # <0 means sold out; INCR to undo and reject
```

## 5. Failure Modes, Tradeoffs & Reality

| Failure Mode | Symptom | Root Cause | Fix |
|---|---|---|---|
| Double booking | Two guests, one room | Check-then-insert race | Exclusion constraint or per-night unique rows |
| Phantom "sold out" at checkout | User sees room, then 409 | Stale Redis counters | Accept up to 60 s staleness, refresh counters from booking-events, clear message plus alternatives |
| Counter drift | Hotel shows availability it lacks, or hides rooms | Missed DECR/INCR on failure or crash | Event-driven updates, periodic reconciliation from DB |
| Abandoned holds block inventory | Rooms look unavailable | No expiry | `expires_at` plus sweeper, short TTL |
| Price changed mid-checkout | Guest charged unexpected total | Rules evaluated at read time | Snapshot per-night prices at hold time |
| Flash-sale lock queue | Latency spikes on one hotel | Pessimistic locking on hot rows | Optimistic constraint, Redis semaphore, waiting room |
| Double charge | Guest billed twice on retry | Non-idempotent payment | Idempotency key per booking, authorize then capture |
| Overbooking by policy | Hotel intentionally sells more than rooms | Business overbooking | Model as separate capacity above physical, with relocation workflow |

**What breaks first in practice:** counter drift between Redis and the DB, followed by hot-hotel contention in flash sales. Neither affects correctness, because the DB constraint holds, but they affect trust (rooms shown then lost) and tail latency on a single hot partition.

## 6. Interview Angles

**[Easy] Why can't the application just check availability before inserting a booking?**
Two requests can both read "available" before either writes. The invariant must be enforced atomically by the database, via row locks in a transaction or a constraint that rejects overlapping stays.
**Cross-questions to expect:** Which isolation level helps? What does the client see for the loser?
**Trap:** Believing a Redis lock or in-memory check is sufficient across multiple app servers.

**[Medium] How do you search available hotels across 50,000 properties in a city?**
Two stages. Elasticsearch generates ranked candidates from geo, price, and rating filters. A pipelined Redis check against per-hotel date counters filters to available ones, a page at a time. Counters can be about 60 s stale because the DB constraint is the real guard.
**Cross-questions to expect:** How are counters kept in sync? How do you rank with personalization (ML rerank over the filtered set)?
**Trap:** Strongly consistent search availability, which forces live DB reads.

**[Hard] Design the inventory model so a multi-night stay cannot overlap, and discuss tradeoffs.**
Option A: per-night rows locked with `FOR UPDATE` in one transaction. Option B: a `daterange` per booking with a gist exclusion constraint. B stores far fewer rows and rejects overlaps without holding locks, so it is better under flash-sale contention. A is simpler and works on any SQL database. Both are cheap at about 58 peak bookings/s.
**Cross-questions to expect:** How do you shard bookings (by hotel)? How do you handle cancellation and modification of dates?
**Trap:** A unique constraint on pre-seeded (room_id, date) rows with no state transition, which prevents nothing.

**[Hard] 100,000 users hit 50 rooms at midnight. What do you do?**
Front-load an atomic Redis counter as an admission semaphore so excess requests are rejected without reaching the DB, let admitted requests race on the DB constraint, and use a queue or waiting room for fairness. The hold TTL returns unpaid rooms to the pool.
**Cross-questions to expect:** What if Redis loses the counter? How do you reconcile? How do you keep bots out?
**Trap:** Holding a DB lock through payment or trying to scale one hot row horizontally.

## 7. Takeaways & Connections

- Enforce non-overlap in the database. Treat holds as UX, search availability as best-effort, and pricing as a per-night snapshot.
- Two-stage search (ES candidates, Redis counters) is what makes 50K-hotel cities tractable.
- Payment needs idempotency keys, authorize-then-capture, and a compensation flow on cancellation.
- Related: [Booking System](../01-easy/booking-system.md), [Payment System](payment-system.md), [Ticketmaster Seat Booking](ticketmaster-seat-booking.md), [Distributed Locks](../../02-building-blocks/04-coordination/02-distributed-locks.md), [Saga Pattern](../../09-patterns/01-data-consistency/03-saga-pattern.md), [Two-Phase Commit](../../09-patterns/01-data-consistency/02-two-phase-commit.md), [Retry and Idempotency](../../09-patterns/02-architecture-and-scaling/03-retry-and-idempotency.md), [PostgreSQL Internals](../../04-advanced-topics/03-internals/06-postgresql-internals.md), [Caching Layer](../../02-building-blocks/02-performance/01-caching-layer.md), [Overload Control and Timeouts](../../03-scaling/06-overload-control-and-timeouts.md), [Search System](search-system.md).
- Frameworks: [HLD Template](../../07-interview-templates/01-frameworks/01-hld-template.md), [Capacity Estimation](../../07-interview-templates/02-cheat-sheets/02-capacity-estimation.md), [Trade-offs Cheat Sheet](../../07-interview-templates/02-cheat-sheets/01-trade-offs-cheat-sheet.md).
