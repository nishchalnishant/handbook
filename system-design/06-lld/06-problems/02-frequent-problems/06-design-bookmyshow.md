---
module: "System Design / Low-Level Design"
topic: "Design BookMyShow"
subtopic: "ShowSeat locking with TTL, atomic check-and-lock, booking state machine, and pluggable cancellation refunds"
prerequisites: ["../../03-design-patterns/03-behavioral/state-pattern.md", "../../03-design-patterns/03-behavioral/strategy-pattern.md", "../../04-concurrency/concurrency-patterns.md"]
difficulty: "hard"
tags: ["lld", "bookmyshow", "ticket-booking", "state-pattern", "strategy", "seat-lock", "concurrency"]
status: "unread"
---

# Design BookMyShow

```mermaid
classDiagram
    class Movie {
        -String movieId
        -String title
        -int durationMinutes
    }
    class Hall {
        -String hallId
        -int rows
        -int cols
        -List~Seat~ seats
    }
    class Seat {
        -String seatId
        -int row
        -int col
        -SeatCategory category
    }
    class Show {
        -String showId
        -Movie movie
        -Hall hall
        -Map~String, SeatLock~ seatLocks
        -Set~String~ confirmedSeats
        -ReentrantLock lock
    }
    class SeatLock {
        -String lockId
        -String seatId
        -String userId
        -datetime expiresAt
        +isExpired() bool
    }
    class Booking {
        -String bookingId
        -BookingStatus status
        -double totalAmount
    }
    class CancellationPolicy {
        <<interface>>
        +computeRefund(Booking b, datetime at) double
    }
    Hall *-- Seat : "contains"
    Show --> Movie : "screens"
    Show --> Hall : "hosted in"
    Show *-- SeatLock : "holds TTL locks"
    Booking --> Show : "books"
    Booking ..> CancellationPolicy : "uses"
```

## 1. The Problem & Intuition

The State and Strategy lessons both assume one thread drives the object; a ticketing system breaks that assumption on day one, because thousands of users race for the same row of seats and payment takes seconds.

**Prompt:** Design a movie ticket booking system (BookMyShow) where users browse shows across cinemas and halls, temporarily lock seats before paying, confirm bookings, and cancel with refunds—while preventing double-booking under concurrent traffic.

**Clarifying dialogue:**

- *Multiple movies, halls, and shows?* Yes—a `Hall` screens different `Show` instances for different `Movie` titles at distinct times.
- *How long can a user hold seats before paying?* 10 minutes (`TTL = 600s`); release seats if payment is not completed.
- *Payment integration?* Abstract behind `PaymentService` (`charge` / `refund` returning IDs or raising errors).
- *Concurrency?* Two users racing for the same seat simultaneously must never both succeed.
- *Cancellation & seat recommendations?* Full refund within 2 hours of booking, partial after (pluggable policy); best-available seat recommendation is a nice-to-have follow-up.

**Scope:** **In scope:** browse shows, atomic multi-seat locking with 10-minute TTL, payment confirmation (`PENDING -> CONFIRMED -> CANCELLED`), cancellation refunds, lazy/scheduled TTL expiry, and best-available seat scoring. **Out of scope:** authentication, ticket printing, and cross-show cart splitting.

**Why the naive design breaks.** Storing an `is_booked` boolean directly on the physical `Seat` fails because seat `A1` is simultaneously free for the 7 PM show and booked for the 9 PM show—availability belongs to `(Show, Seat)`. Worse, checking seat availability in one step and locking it in a second step without a per-show mutex creates a classic TOCTOU race where two concurrent buyers both pass the check and double-book the same seat.

## 2. First-Principles Mechanics

### Core entities and ownership

| Entity | Responsibility & Ownership |
|---|---|
| `Movie` | Immutable metadata (`movie_id`, `title`, `duration_minutes`, `language`) |
| `Hall` & `Seat` | Physical venue grid (`row`, `col`, `SeatCategory`: `STANDARD`/`PREMIUM`/`VIP`) |
| `Show` | Specific `(Movie, Hall, start_time)` screening; **owns `seat_locks`, `confirmed_seats`, and the per-show mutex** |
| `SeatLock` | Temporary hold (`lock_id`, `seat_id`, `user_id`, `expires_at`) with `is_expired()` |
| `Booking` | Purchase record (`PENDING -> CONFIRMED -> CANCELLED`), `seats`, `total_amount`, `payment_id` |
| `PaymentService` | Abstract gateway (`charge`, `refund`) decoupled via Dependency Inversion |
| `CancellationPolicy` | Swappable refund rule (`TimedRefundPolicy`) |

### Patterns applied and rejected

- **Strategy (`CancellationPolicy`, `PaymentService`):** Swaps refund tiers (full within 2h, 50% within 24h, 0% after) and payment providers without modifying `BookingService`.
- **State (`BookingStatus`):** Enforces valid transitions (`PENDING -> CONFIRMED -> CANCELLED` or `PENDING -> CANCELLED` on lock expiry/payment failure); rejected full State classes because transitions are simple guard checks rather than heavy per-state behavior.
- **Factory (rejected):** Only one uniform `Booking` and `Show` model exists; direct instantiation avoids pointless boilerplate.

### Locking & TTL mechanics

1. **Two-pass all-or-nothing lock:** Under `show.lock`, first evict expired locks lazily, then verify *all* requested seats are free; only if all pass, insert every `SeatLock`. Partial failures leave zero stale locks.
2. **External payment outside or guarded carefully:** In single-node LLD, `confirm_booking` validates active non-expired locks owned by `booking.user_id` under `show.lock` before finalizing; in distributed production, Redis `SET seat_lock:{show}:{seat} {user} NX PX 600000` (with rollback `DEL` if any seat in a multi-seat selection fails) holds the distributed lease while `PaymentService` executes, followed by an atomic DB `INSERT` / unique constraint on `(show_id, seat_id)` as the final correctness barrier.
3. **Lazy vs scheduled expiry:** Lazy eviction at the start of `lock_seats` guarantees correctness with zero background threads; a periodic 30-second sweeper keeps displayed seat counts fresh if users abandon carts.

## 3. Worked Numerical / Trace Example

Trace: Show `S1` (Hall `H1`, 100 seats). User A locks `["A1", "A2"]` at `10:05`, User B races for `["A1"]` at `10:05`, User A confirms at `10:12` (within 10-min TTL).

| Time | Actor | Operation | `show.confirmed_seats` | `show.seat_locks` | Outcome |
|---|---|---|---|---|---|
| `10:05:00` | User A | `lock_seats(["A1","A2"])` | `{}` | `{"A1": A@10:15, "A2": A@10:15}` | Returns `Booking(PENDING)` |
| `10:05:00` | User B | `lock_seats(["A1"])` | `{}` | Blocks on `show.lock`, sees active `A1` | Raises `SeatUnavailableError` |
| `10:12:00` | User A | `confirm_booking()` | `{"A1", "A2"}` | `{}` | Charges payment, `CONFIRMED` |
| `10:12:05` | User B | `lock_seats(["A1"])` | `{"A1", "A2"}` | `{}` | Rejects (`A1` in `confirmed_seats`) |
| `10:45:00` | User A | `cancel_booking()` | `{}` | `{}` | 100% refund (<2h), `CANCELLED` |

## 4. Minimal Code / Schema / Execution Pattern

```python
from __future__ import annotations

import threading
import uuid
from dataclasses import dataclass, field
from datetime import datetime, timedelta, timezone
from enum import Enum
from typing import Dict, List, Optional, Protocol, Set


class SeatCategory(Enum):
    STANDARD = "STANDARD"
    PREMIUM = "PREMIUM"
    VIP = "VIP"


class BookingStatus(Enum):
    PENDING = "PENDING"
    CONFIRMED = "CONFIRMED"
    CANCELLED = "CANCELLED"


class SeatUnavailableError(Exception):
    pass


class LockExpiredError(Exception):
    pass


@dataclass(frozen=True)
class Movie:
    movie_id: str
    title: str
    duration_minutes: int


@dataclass(frozen=True)
class Seat:
    seat_id: str
    row: int
    col: int
    category: SeatCategory


@dataclass
class Hall:
    hall_id: str
    name: str
    rows: int
    cols: int
    seats: List[Seat]

    @property
    def total_capacity(self) -> int:
        return len(self.seats)


@dataclass
class SeatLock:
    lock_id: str
    seat_id: str
    show_id: str
    user_id: str
    locked_at: datetime
    expires_at: datetime

    def is_expired(self, now: Optional[datetime] = None) -> bool:
        return (now or datetime.now(timezone.utc)) > self.expires_at


class PaymentService(Protocol):
    def charge(self, user_id: str, amount: float, booking_id: str) -> str: ...
    def refund(self, payment_id: str, amount: float) -> bool: ...


class CancellationPolicy(Protocol):
    def compute_refund(self, booking: Booking, cancelled_at: datetime) -> float: ...


class TimedRefundPolicy:
    def compute_refund(self, booking: Booking, cancelled_at: datetime) -> float:
        if booking.confirmed_at is None:
            return 0.0
        hours = (cancelled_at - booking.confirmed_at).total_seconds() / 3600.0
        if hours <= 2.0:
            return booking.total_amount
        if hours <= 24.0:
            return booking.total_amount * 0.5
        return 0.0


@dataclass
class Show:
    show_id: str
    movie: Movie
    hall: Hall
    start_time: datetime
    seat_prices: Dict[SeatCategory, float]
    seat_locks: Dict[str, SeatLock] = field(default_factory=dict)
    confirmed_seats: Set[str] = field(default_factory=set)
    lock: threading.RLock = field(default_factory=threading.RLock)


@dataclass
class Booking:
    booking_id: str
    user_id: str
    show: Show
    seats: List[Seat]
    total_amount: float
    status: BookingStatus = BookingStatus.PENDING
    payment_id: Optional[str] = None
    confirmed_at: Optional[datetime] = None
    cancelled_at: Optional[datetime] = None


class BookingService:
    def __init__(self, payment_service: PaymentService, cancellation_policy: CancellationPolicy) -> None:
        self._payment = payment_service
        self._policy = cancellation_policy

    def _evict_expired(self, show: Show, now: datetime) -> int:
        expired = [sid for sid, lk in show.seat_locks.items() if lk.is_expired(now)]
        for sid in expired:
            del show.seat_locks[sid]
        return len(expired)

    def create_booking(self, show: Show, seat_ids: List[str], user_id: str, ttl_minutes: int = 10) -> Booking:
        seat_map = {s.seat_id: s for s in show.hall.seats}
        now = datetime.now(timezone.utc)
        with show.lock:
            self._evict_expired(show, now)
            selected: List[Seat] = []
            for sid in seat_ids:
                if sid not in seat_map:
                    raise SeatUnavailableError(f"Unknown seat {sid}")
                if sid in show.confirmed_seats or sid in show.seat_locks:
                    raise SeatUnavailableError(f"Seat {sid} unavailable")
                selected.append(seat_map[sid])

            for sid in seat_ids:
                show.seat_locks[sid] = SeatLock(
                    lock_id=str(uuid.uuid4()),
                    seat_id=sid,
                    show_id=show.show_id,
                    user_id=user_id,
                    locked_at=now,
                    expires_at=now + timedelta(minutes=ttl_minutes),
                )

            total = sum(show.seat_prices[s.category] for s in selected)
            return Booking(
                booking_id=str(uuid.uuid4()),
                user_id=user_id,
                show=show,
                seats=selected,
                total_amount=total,
            )

    def confirm_booking(self, booking: Booking) -> Booking:
        if booking.status != BookingStatus.PENDING:
            raise ValueError(f"Cannot confirm booking in state {booking.status}")
        now = datetime.now(timezone.utc)
        with booking.show.lock:
            for s in booking.seats:
                lk = booking.show.seat_locks.get(s.seat_id)
                if lk is None or lk.is_expired(now) or lk.user_id != booking.user_id:
                    booking.status = BookingStatus.CANCELLED
                    raise LockExpiredError("Seat lock expired or owned by another user")
            try:
                payment_id = self._payment.charge(booking.user_id, booking.total_amount, booking.booking_id)
            except Exception:
                for s in booking.seats:
                    booking.show.seat_locks.pop(s.seat_id, None)
                booking.status = BookingStatus.CANCELLED
                raise

            for s in booking.seats:
                booking.show.seat_locks.pop(s.seat_id, None)
                booking.show.confirmed_seats.add(s.seat_id)
            booking.status = BookingStatus.CONFIRMED
            booking.payment_id = payment_id
            booking.confirmed_at = now
            return booking

    def cancel_booking(self, booking: Booking) -> float:
        if booking.status != BookingStatus.CONFIRMED:
            raise ValueError("Only CONFIRMED bookings can be cancelled")
        now = datetime.now(timezone.utc)
        if booking.show.start_time <= now:
            raise ValueError("Cannot cancel after show has started")
        refund = self._policy.compute_refund(booking, now)
        if refund > 0 and booking.payment_id:
            self._payment.refund(booking.payment_id, refund)
        with booking.show.lock:
            for s in booking.seats:
                booking.show.confirmed_seats.discard(s.seat_id)
        booking.status = BookingStatus.CANCELLED
        booking.cancelled_at = now
        return refund
```

## 5. Failure Modes, Tradeoffs & Production Reality

| Failure Mode | Symptom | Root Cause | Fix |
|---|---|---|---|
| Double-booking TOCTOU race | Two users hold tickets for the same seat | Availability check and lock creation not atomic | Guard validate + insert inside one `show.lock` (or DB `UNIQUE(show_id, seat_id)`) |
| Partial multi-seat lock leak | Locking `[A1, A2]` fails on `A2` but leaves `A1` locked | Mutating locks in pass 1 before validating all seats | Validate all seats first; insert locks only after all pass |
| Slow payment under `show.lock` | Every other user of the show stalls while one card gateway call runs (1-3 s) | The single-node sketch calls `charge` inside the critical section | In production, charge outside the lock against the Redis lease, then re-take the lock (or DB transaction) only to verify ownership and commit; money should be integer cents, not `float` |
| Payment succeeds after TTL expires | User charged, yet another user already booked seat | Payment call takes longer than remaining lock TTL | Re-verify lock ownership inside DB transaction before capture/commit; refund on race |
| Stale "Sold Out" ghost seats | Abandoned checkouts stay locked indefinitely | Relying only on lazy eviction when nobody clicks seat | Run background TTL sweeper every 30s alongside lazy eviction |
| Hot-show lock contention | One blockbuster show saturates single Redis/DB row | 500K users polling seat map and calling `SET NX` on one key | Cache seat map at edge (1–2 s TTL) + virtual waiting room admission queue |

**What breaks first in practice:** **blockbuster opening-night seat-map read/lock storms** and **payment-vs-TTL expiry races** (a slow 3DS bank OTP finishing at minute 10:02 right as another buyer grabs the newly expired seat). Always pair Redis TTL leases with a final DB `UNIQUE(show_id, seat_id)` constraint and idempotent refund compensation.

## 6. Interview Angles

**[Easy] Why separate `Seat` from `Show`/`SeatLock`, and walk through `PENDING -> CONFIRMED -> CANCELLED`.**
`Seat` is physical hardware (`Row A, Col 5` in `Hall 1`), whereas availability exists per screening (`Show`). A `SeatLock` holds the seat temporarily (`PENDING`) during the 2–5 second payment window; payment success moves seats to `confirmed_seats` (`CONFIRMED`), while failure, expiry, or user cancellation releases them (`CANCELLED`).
**Cross-questions to expect:** Why not lock only during `confirm_booking()`? What happens on payment failure?
**Trap:** Storing `is_booked` on `Seat`, breaking multiple showtimes in the same hall.

**[Medium] Implement atomic multi-seat `lock_seats`, compare lazy vs scheduled TTL cleanup, and add best-available seat recommendation.**
Validate every requested seat under `show.lock` before inserting any `SeatLock` so partial failures roll back cleanly. Lazy eviction removes expired locks on the next `lock_seats` call; a 30-second background scheduler keeps browse counts accurate. Best-available seat selection scores seats with no booking or active hold by matching `SeatCategory` first, then Manhattan distance to `(rows/2, cols/2)`, preferring `count` contiguous seats in one row.
**Cross-questions to expect:** How do you compute `is_sold_out` accurately with lazy expiry? Why check `lk.user_id == booking.user_id` on confirm?
**Trap:** Updating `seat_locks` as you iterate seat-by-seat and leaking `A1` locked when `A2` is taken.

**[Hard] Distributed Redis `SET NX PX` locking, payment-TTL overlap, and 500K-user blockbuster waiting room.**
In multi-instance production, acquire `SET seat_lock:{show}:{seat} {user} NX PX 600000` in a pipeline (releasing acquired keys if any seat fails), backed by PostgreSQL `UNIQUE(show_id, seat_id)` on `confirmed_bookings` so a slow payment cannot double-book even if a Redis lock expired mid-flight (refund via compensating call if commit fails). At 500K concurrent fans hitting one show, offload seat-map reads to short-TTL cached snapshots and place a **virtual waiting room** in front of the lock endpoint—using randomized lottery admission for high-demand drops (defeating bots that camp clock-zero) or FIFO tokens with strict rate limits + proof-of-humanity, capping active checkout concurrency to what the lock tier can sustain.
**Cross-questions to expect:** FIFO queue vs randomized admission fairness tradeoffs against scalper bots? How do you extend lock TTL during active 3DS verification?
**Trap:** Relying solely on Redis `SET NX` without a database uniqueness constraint when payment gateways stall past TTL.

## 7. Takeaways & Connections

- Anchor availability to `(Show, Seat)`, never to physical `Seat`.
- Always validate all seats before mutating locks (all-or-nothing under `show.lock`), and back TTL leases with DB uniqueness on confirmation.
- Isolate payment and refund rules behind `PaymentService` and `CancellationPolicy` (Strategy + DIP).
- Related patterns: [State Pattern](../../03-design-patterns/03-behavioral/state-pattern.md), [Strategy Pattern](../../03-design-patterns/03-behavioral/strategy-pattern.md), [Concurrency Patterns](../../04-concurrency/concurrency-patterns.md).
- SOLID & method: [Single Responsibility](../../02-solid-principles/01-single-responsibility.md), [Dependency Inversion](../../02-solid-principles/05-dependency-inversion.md), [LLD Template](../../../07-interview-templates/01-frameworks/02-lld-template.md).
- HLD counterpart: [Ticketmaster Seat Booking](../../../05-hld-problems/03-hard/ticketmaster-seat-booking.md) covers the distributed lease, waiting room, and DB uniqueness barrier.
- Practice next: [Design Hotel Management](11-design-hotel-management.md), [Design Locker Service](15-design-locker-service.md).
