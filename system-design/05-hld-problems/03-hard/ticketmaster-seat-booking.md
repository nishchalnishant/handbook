---
module: "System Design / HLD Problems"
topic: "Ticketmaster Seat Booking"
subtopic: "Virtual waiting room load shedding, Redis bitmask + SET NX seat-hold state machine, optimistic CAS booking commit, and SKIP LOCKED waitlist"
prerequisites: ["../01-easy/booking-system.md", "../../02-building-blocks/04-coordination/02-distributed-locks.md", "../../02-building-blocks/02-performance/01-caching-layer.md"]
difficulty: "advanced"
tags: ["hld", "ticketmaster", "seat-booking", "flash-sale", "redis", "optimistic-locking", "skip-locked", "waitlist"]
status: "unread"
---

# Design a Ticket Booking System (Ticketmaster)

```mermaid
flowchart LR
    U["10M Flash-Sale Users"] -->|"static venue SVG"| CDN["CDN Edge (CloudFront)"]
    U -->|"pre-sale queue"| WR["Virtual Waiting Room (Redis ZSET)"]
    WR -->|"admit ~83 users/sec"| API["Booking API"]
    API <-->|"bitmask reads & SET NX EX 600 hold"| REDIS["Redis Cluster (Holds & Bitfields)"]
    API -->|"CAS UPDATE status='booked' + outbox"| PG[("PostgreSQL (Seats, Bookings, Waitlist)")]
    API -->|"charge card (async)"| PSP["Payment Service (Stripe)"]
    PG -->|"seat-released events"| K["Kafka"]
    K -->|"FOR UPDATE SKIP LOCKED"| WL["Waitlist Notifier (15m Token)"]
```

## 1. The Problem & Intuition

The [easy booking system](../01-easy/booking-system.md) gets away with a database transaction per reservation because contention is low; here the same seat is wanted by thousands of people in the same second. Millions of fans hit refresh at 10:00 AM for a 50,000-seat stadium concert, pick exact seats on a venue chart, hold them during checkout, pay, and join a fair waitlist if sold out. The system must guarantee **zero double-bookings** under extreme contention without collapsing under a 1,000x flash-sale thundering herd.

**Functional requirements:** browse events and live seat maps; temporarily hold specific seats (e.g., 10 minutes) while checking out; confirm purchase and issue tickets (or release the hold on payment failure/timeout); throttle flash-sale spikes fairly via a virtual waiting room; support FIFO waitlists for sold-out shows and booking cancellations.

**Non-functional requirements:**

- Scale: 10M concurrent flash-sale users, 100K seat hold attempts/sec at peak, 5M availability bitmask reads/sec, ~1,667 confirmed bookings/sec during a 30-second sellout.
- Latency: seat hold confirmation under 500 ms; seating chart + availability load under 1 second.
- Correctness: strictly zero double-bookings across concurrent holds, payment timeouts, and hold expirations.
- Availability and fairness: 99.99% uptime during on-sale windows; earlier queue arrivals receive priority admission.

**Why the naive design breaks.** Let 10M users hit the database directly and run `SELECT ... FOR UPDATE` on hot seats: row locks serialize thousands of requests per seat while TCP connections exhaust the database pool, turning the lock queue itself into an outage. Serving 500 KB venue maps from origin saturates 5 TB of bandwidth in seconds. And holding a PostgreSQL row lock across a 1.5-second external Stripe API call freezes inventory for everyone else.

## 2. First-Principles Mechanics

### Core entities and seat-hold state machine

| Entity | Key Fields |
|---|---|
| `Event` | `event_id`, `venue_id`, `title`, `starts_at`, `status` (`on_sale`/`sold_out`/`cancelled`) |
| `Seat` | `seat_id`, `event_id`, `section`, `row`, `seat_number`, `seat_index`, `price_cents`, `status`, `version` |
| `SeatHold` | `hold_id`, `seat_id`, `user_id`, `expires_at`, `status` (`active`/`converted`/`expired`) |
| `Booking` | `booking_id`, `user_id`, `event_id`, `hold_id`, `total_cents`, `status`, `created_at` |
| `WaitlistEntry` | `entry_id`, `event_id`, `user_id`, `position`, `status` (`waiting`/`offered`/`booked`/`expired`) |

Every seat follows an explicit finite state machine: `AVAILABLE -> HELD (10-min TTL) -> BOOKED` (plus `HELD -> AVAILABLE` on TTL expiry or failed payment, and `BOOKED -> AVAILABLE` on user cancellation).

### Concurrency control: Pessimistic vs Optimistic CAS vs Redis Atomic Hold

| Strategy | Mechanism | Peak Contention Behavior | Best Role |
|---|---|---|---|
| Pessimistic (`SELECT FOR UPDATE`) | Acquires exclusive DB row lock until transaction commits | Blocking queues pile up; deadlocks on multi-seat selections | Low-contention admin edits |
| Optimistic CAS (`WHERE status='available' AND version=v`) | Atomic conditional `UPDATE`; checks `rows_affected == 1` | Non-blocking; losers fail fast (`409 Conflict`) | **Durable final booking commit** in PostgreSQL |
| Redis atomic hold (`SET key val NX EX 600`) | Single-threaded atomic set-if-not-exists with auto-expiry | ~1M ops/s per shard, sub-ms, zero DB lock load | **Fast 10-min temporary hold** during flash sales |

**Two-tier lock architecture:** Use **Redis `SET seat_hold:{event_id}:{seat_id} {user_id} NX EX 600`** (via Lua for multi-seat all-or-nothing holds) to absorb 100K/s hold races with zero database contention. Once the user submits payment, charge the PSP (never inside a DB lock), then execute a durable **optimistic CAS commit in PostgreSQL** verifying the hold hasn't expired and transitioning `status` from `available` (or `held` by `user_id`) to `booked`. If payment fails or the Redis hold expires before DB commit, a compensating action releases the Redis key (`DEL` only if value matches `user_id` via Lua) and flips the bitmask back to `0`. What if Redis crashes mid-hold? PostgreSQL's `seat_holds` / `seats` CAS constraint remains the source of truth so a seat can *never* be double-booked even if Redis loses a hold key (worst case: a user's soft hold expires early and someone else legitimately acquires it).

Redis Cluster rejects a multi-key script whose keys land in different slots, so all keys for one event's holds share a hash tag (`seat_hold:{e123}:s456`). That pins one event to one shard, which is acceptable at 100K holds/s (10% of a shard) and keeps the all-or-nothing script atomic. Two holds expiring on the same second are harmless; what needs care is the bitmask, which is not cleared by key expiry. A sweeper (or keyspace-notification consumer) clears bits for expired holds, and a hold that is lost early is simply re-acquirable.

### Flash-sale load shedding: Virtual waiting room & bitmask reads

A virtual waiting room converts an **unbounded 10M-user spike** into a **bounded admission rate** (e.g., 83 users/sec) that downstream services can comfortably sustain:

1. **Randomized pre-sale queue (Redis Sorted Set):** Users arriving before 10:00 AM join `ZADD queue:{event_id} {score} {user_id}` (randomized at gate open so bot bursts don't win by millisecond jitter; FIFO timestamps for post-open arrivals). An admission worker advances `queue_cutoff` steadily and issues short-lived 15-minute `admitted:{event_id}:{user_id}` tokens.
2. **Static vs dynamic read split:** Cache the heavy 500 KB venue SVG + seat coordinates on the **CDN** (99% edge hit rate). Serve live seat status from a compact **Redis bitfield/bitmask** (`SETBIT` / `GETBIT` / `BITCOUNT`), where 1 bit = 1 seat (`0 = available`, `1 = held/booked`). A 50,000-seat stadium requires just **6.25 KB** (`5,000 seats = 625 bytes`), easily served at 5M reads/sec across a 5-node Redis read cluster.
3. **Per-user hold cap:** Enforce max 4 seats per user via Redis `INCR holds:{event_id}:{user_id}` with `EXPIRE 600` to stop scalper hoarding.

**Hot seats and "best available".** Everyone wants the same front-row seats, so per-seat `SET NX` produces a storm of failed attempts on a few keys. Offering a "best available in section" button moves allocation server-side: the service scans the section's bitmask for the best contiguous run, tries the hold, and on a conflict moves to the next candidate without a client round trip. Admission can also be adaptive: the waiting room releases users in proportion to remaining inventory (when 90% is gone, slow admission) rather than at a fixed 83/s.

### Fair waitlist via `FOR UPDATE SKIP LOCKED`

When a booking cancels or an offer expires, `Seat Service` resets the seat to `available` and publishes `seat-released` to Kafka. Waitlist joiners receive a monotonic `INCR waitlist_counter:{event_id}` position stored in PostgreSQL. Multiple notification consumer replicas pull the next eligible waiter using `SELECT ... WHERE event_id = $1 AND status = 'waiting' ORDER BY position ASC LIMIT 1 FOR UPDATE SKIP LOCKED`—guaranteeing competing workers never offer the same released seat to two users simultaneously without needing a separate lock service. The winner receives a 15-minute Redis `waitlist_token:{token}`; if unused on TTL expiry, the seat cascades automatically to the next waiter.

## 3. Worked Numerical / Trace Example

```text
Flash-sale spike:   10M concurrent users; 50,000 stadium seats; 100K seat hold attempts/s peak
Waiting room:       10M entries in Redis ZSET (~40 B/entry) = ~400 MB RAM
                    Admit rate: 50,000 seats / 10 min avg checkout = 5,000 users/min = ~83 users/s
Seat map reads:     500 KB static SVG on CDN (99% hit) + 625 B–6.25 KB dynamic bitmask from Redis
                    10M users polling every 2s = 5M reads/s -> 5 Redis read nodes (~1M ops/s each)
Hold writes:        100K SET NX EX 600 ops/s = 10% of one Redis shard's 1M ops/s capacity
Confirmed bookings: 50,000 seats sold in 30s = 1,667 writes/s to PostgreSQL (well under 10K writes/s)
```

**Trace of a multi-seat hold and checkout (`s456`, `s457`):**

1. User `u101` passes the waiting room at 10:00:12 with an admission token, loads the CDN venue SVG + 6.25 KB Redis bitmask, and selects `s456` and `s457`.
2. Seat Service executes an atomic Redis Lua script: checks per-user hold cap (`<= 4`), verifies both `seat_hold:e123:s456` and `seat_hold:e123:s457` do not exist, sets both to `"u101"` with `EX 600`, and flips bits `456` and `457` to `1` in `avail:e123`.
3. User `u102` clicks `s456` 2 ms later -> Lua sees `seat_hold:e123:s456` exists -> fails fast with `409 Conflict` in < 1 ms (zero DB load).
4. `u101` pays \$300 via Stripe (1.2 s, no DB locks held). On Stripe confirmation, Booking Service runs PostgreSQL `UPDATE seats SET status='booked', version=version+1 WHERE event_id='e123' AND seat_id IN ('s456','s457') AND status='available'` (checking `rows_affected == 2`), inserts `bookings`, and deletes the temporary hold keys (bitmask stays `1`).

## 4. Minimal Code / Schema / Execution Pattern

```http
GET /api/v1/events/{event_id}/availability
Response 200: { "event_id": "e123", "bitmask_base64": "AP//8A==", "total_available": 412 }

POST /api/v1/seats/hold
Body: { "event_id": "e123", "seat_ids": ["s456", "s457"], "user_id": "u101" }
Response 200: { "hold_id": "h202", "expires_at": "2026-06-29T14:35:00Z" }
Response 409: { "error": "seat_unavailable", "seat_id": "s456" }

POST /api/v1/bookings
Body: { "hold_id": "h202", "payment_method_id": "pm_visa_1", "idempotency_key": "bk-991" }
Response 201: { "booking_id": "b404", "status": "confirmed", "total_cents": 30000 }
```

```sql
CREATE TABLE seats (
    seat_id      TEXT NOT NULL,
    event_id     TEXT NOT NULL,
    section      TEXT NOT NULL,
    row_label    TEXT NOT NULL,
    seat_number  TEXT NOT NULL,
    seat_index   INT NOT NULL,
    price_cents  BIGINT NOT NULL,
    status       TEXT NOT NULL CHECK (status IN ('available', 'booked')),
    version      INT NOT NULL DEFAULT 0,
    PRIMARY KEY (event_id, seat_id)
);

CREATE TABLE waitlist (
    entry_id     UUID PRIMARY KEY,
    event_id     TEXT NOT NULL,
    user_id      TEXT NOT NULL,
    position     BIGINT NOT NULL,
    status       TEXT NOT NULL DEFAULT 'waiting' CHECK (status IN ('waiting', 'offered', 'booked', 'expired')),
    notified_at  TIMESTAMPTZ,
    UNIQUE (event_id, user_id)
);
CREATE INDEX idx_waitlist_next ON waitlist (event_id, position) WHERE status = 'waiting';
```

```lua
-- Atomic all-or-nothing multi-seat hold in Redis.
-- KEYS = seat_hold keys; ARGV[1] = user_id, ARGV[2] = ttl_seconds (600)
for i = 1, #KEYS do
    if redis.call('EXISTS', KEYS[i]) == 1 then
        return 0
    end
end
for i = 1, #KEYS do
    redis.call('SET', KEYS[i], ARGV[1], 'EX', tonumber(ARGV[2]))
end
return 1
```

```python
from __future__ import annotations

from dataclasses import dataclass
from typing import Optional


@dataclass
class SeatRecord:
    seat_id: str
    status: str = "available"  # "available" | "booked"
    version: int = 0


class SeatBookingCoordinator:
    """Two-tier seat reservation: fast TTL holds + optimistic CAS durable commit."""

    def __init__(self, seats: dict[str, SeatRecord], hold_ttl_s: int = 600) -> None:
        self.seats = seats
        self.hold_ttl_s = hold_ttl_s
        self.holds: dict[str, tuple[str, int]] = {}  # seat_id -> (user_id, expires_at)

    def acquire_hold(self, seat_ids: list[str], user_id: str, now_s: int) -> bool:
        self._evict_expired(seat_ids, now_s)
        for sid in seat_ids:
            if self.seats[sid].status != "available" or sid in self.holds:
                return False
        for sid in seat_ids:
            self.holds[sid] = (user_id, now_s + self.hold_ttl_s)
        return True

    def confirm_booking(self, seat_ids: list[str], user_id: str, now_s: int) -> bool:
        self._evict_expired(seat_ids, now_s)
        expected: list[tuple[str, int]] = []
        for sid in seat_ids:
            holder: Optional[tuple[str, int]] = self.holds.get(sid)
            if holder is None or holder[0] != user_id:
                return False
            seat = self.seats[sid]
            if seat.status != "available":
                return False
            expected.append((sid, seat.version))
        # Optimistic CAS transition in PostgreSQL
        for sid, expected_ver in expected:
            seat = self.seats[sid]
            if seat.version != expected_ver or seat.status != "available":
                return False
            seat.status = "booked"
            seat.version += 1
            self.holds.pop(sid, None)
        return True

    def _evict_expired(self, seat_ids: list[str], now_s: int) -> None:
        for sid in seat_ids:
            holder = self.holds.get(sid)
            if holder is not None and holder[1] <= now_s:
                self.holds.pop(sid, None)


if __name__ == "__main__":
    coord = SeatBookingCoordinator({"s456": SeatRecord("s456"), "s457": SeatRecord("s457")})
    assert coord.acquire_hold(["s456", "s457"], "u101", now_s=1000) is True
    assert coord.acquire_hold(["s456"], "u102", now_s=1001) is False
    assert coord.confirm_booking(["s456", "s457"], "u101", now_s=1100) is True
    assert coord.seats["s456"].status == "booked"
```

## 5. Failure Modes, Tradeoffs & Production Reality

| Failure Mode | Symptom | Root Cause | Fix |
|---|---|---|---|
| DB connection exhaustion | Checkout collapses into timeouts at 10:00 AM | Pessimistic `SELECT FOR UPDATE` queues thousands of requests on hot rows | Shed load with virtual waiting room + Redis `SET NX` holds + optimistic CAS commit |
| Partial multi-seat hold deadlock | User gets 1 of 2 adjacent seats, abandons cart | Non-atomic sequential holds race across seats | Single Redis Lua script checking all `KEYS` before setting any, or sorted lock order |
| PSP charged, DB commit fails | Customer billed but seat shows available | Network crash or expired hold between Stripe charge and DB write | Keep hold TTL > payment timeout; retry DB idempotently; else auto-refund via Saga |
| Redis hold key evicted/lost | Hold disappears early before 10 min | Redis node failover without synchronous replication | PostgreSQL `seat_holds` / `seats` CAS prevents double-booking; only soft-hold UX degrades |
| Stale availability bitmask | Users keep clicking already-taken seats | Redis `SETBIT` out of sync with DB after hold expiry | Sync bitmask from keyspace-expiry / sweeper job; rely on `409` on hold as truth |
| Bot hoarding | Inventory held by scripts, humans locked out | Cheap holds with no identity cost | Per-user cap of 4, admission tokens bound to a verified account, CAPTCHA at admission, hold cooldown after repeated abandon |
| Duplicate waitlist offers | Two users get offered the same cancelled seat | Competing Kafka workers query `LIMIT 1` without lock skip | `SELECT ... FOR UPDATE SKIP LOCKED` inside transaction |

**What breaks first in practice:** **thundering-herd origin bandwidth on the seating chart** and **database lock queues during hot-seat contention**, long before confirmed-booking throughput (~1,667 writes/s) challenges PostgreSQL. Without the virtual waiting room and CDN/bitmask split, 10M browsers overwhelm TCP sockets before a single ticket is sold.

## 6. Interview Angles

**[Easy] Walk through the seat state machine (`AVAILABLE -> HELD -> BOOKED`) and why holds need an automatic TTL.**
A seat transitions from `AVAILABLE` to `HELD` with a 10-minute expiration while the buyer enters payment details, and to `BOOKED` only after payment confirmation. Without an automatic TTL (`EX 600`), abandoned carts or crashed browsers would permanently lock seats out of inventory.
**Cross-questions to expect:** How do you compare Redis `EX` TTL vs a database cron sweeper? What happens if a user cancels a confirmed booking?
**Trap:** Marking a seat `BOOKED` before payment succeeds, leaving phantom unpaid inventory if the card declines.

**[Medium] Compare pessimistic locking, optimistic CAS, and Redis `SET NX` for seat holds—and how do you serve live seat maps to 10M users?**
Pessimistic `SELECT FOR UPDATE` blocks competing threads and creates lock queues under flash-sale contention; optimistic CAS (`WHERE status='available' AND version=v`) fails losers fast without blocking; Redis `SET NX EX 600` moves temporary 100K/s hold races off the database entirely while PostgreSQL CAS enforces final durable booking uniqueness. Serve the 500 KB static venue SVG from a CDN and only push the 6.25 KB dynamic Redis bitmask over a lightweight endpoint.
**Cross-questions to expect:** How do you guarantee two adjacent seats are held atomically all-or-nothing? What happens if Redis crashes while holds are active?
**Trap:** Holding a PostgreSQL row lock open while waiting 1.5 seconds for the Stripe payment API call.

**[Hard] Design the virtual waiting room, Saga recovery when payment succeeds after hold expiry, and fair multi-worker waitlists.**
Put a randomized Redis Sorted Set waiting room in front of the booking flow to turn an unbounded 10M spike into a steady ~83 users/s admission stream. If a Stripe charge finishes right after a 10-minute hold expired and another user already grabbed the seat, PostgreSQL CAS fails cleanly (`rows_affected == 0`) and triggers a Saga compensating transaction issuing an idempotent full refund plus an alternative-seat prompt—never a double-booking. For waitlists, assign monotonic Redis `INCR` positions and consume `seat-released` Kafka events using PostgreSQL `FOR UPDATE SKIP LOCKED` so parallel workers issue 15-minute exclusive booking tokens without double-offering.
**Cross-questions to expect:** How do you stop scalper bots from gaming queue timestamps or hoarding 50 holds? How do you scale Redis when 5M reads/s poll the availability bitmask?
**Trap:** Designing a waiting room without randomizing pre-open entrants, or ignoring the split-window race between hold expiration and late payment completion.

## 7. Takeaways & Connections

- **Virtual waiting rooms** convert unbounded flash-sale spikes into bounded admission rates so downstream caches and databases never saturate.
- **Separate static from dynamic:** cache venue geometry on the CDN and serve live availability from a tiny Redis bitmask (~6.25 KB for 50K seats).
- **Fast Redis `SET NX` holds + durable PostgreSQL CAS** eliminate DB lock contention while keeping inventory correctness strictly ACID.
- **`FOR UPDATE SKIP LOCKED`** turns PostgreSQL into a fair, competing-consumer-safe waitlist engine with zero extra coordination infrastructure.

Related: [Booking System](../01-easy/booking-system.md), [Hotel Booking](hotel-booking.md), [Payment System](payment-system.md), [Distributed Locks](../../02-building-blocks/04-coordination/02-distributed-locks.md), [Saga Pattern](../../09-patterns/01-data-consistency/03-saga-pattern.md), [Two-Phase Commit](../../09-patterns/01-data-consistency/02-two-phase-commit.md), [Caching Layer](../../02-building-blocks/02-performance/01-caching-layer.md), [PostgreSQL Internals](../../04-advanced-topics/03-internals/06-postgresql-internals.md). Frameworks: [HLD Template](../../07-interview-templates/01-frameworks/01-hld-template.md), [Capacity Estimation](../../07-interview-templates/02-cheat-sheets/02-capacity-estimation.md), [Trade-offs Cheat Sheet](../../07-interview-templates/02-cheat-sheets/01-trade-offs-cheat-sheet.md).
