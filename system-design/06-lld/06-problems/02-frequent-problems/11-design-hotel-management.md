---
module: "System Design / Low-Level Design"
topic: "Design a Hotel Management System"
subtopic: "Half-open date-interval overlap detection, Room vs Reservation status separation, Strategy pricing, and overbooking guards"
prerequisites: ["../../03-design-patterns/01-creational/factory-pattern.md", "../../03-design-patterns/03-behavioral/state-pattern.md", "../../03-design-patterns/03-behavioral/strategy-pattern.md"]
difficulty: "medium"
tags: ["lld", "hotel-management", "factory", "state", "strategy", "interval-overlap"]
status: "unread"
---

# Design a Hotel Management System

```mermaid
classDiagram
    class Hotel {
        -String name
        -List~Room~ rooms
        -Map~String, Reservation~ reservations
        +searchAvailableRooms(checkIn, checkOut, RoomType) List~Room~
        +createReservation(Guest, Room, checkIn, checkOut) Reservation
        +checkIn(reservationId)
        +checkOut(reservationId) Bill
        +cancelReservation(reservationId)
    }
    class Room {
        <<abstract>>
        -String roomId
        -String roomNumber
        -RoomType roomType
        -RoomStatus status
        +basePrice()* double
    }
    class SingleRoom
    class DoubleRoom
    class Suite
    class Reservation {
        -String reservationId
        -Guest guest
        -Room room
        -LocalDate checkIn
        -LocalDate checkOut
        -ReservationStatus status
        +nights() int
    }
    class PricingStrategy {
        <<interface>>
        +nightlyRate(Room room, LocalDate night) double
    }
    class BillingService {
        -PricingStrategy strategy
        +generateBill(Reservation r) Bill
    }
    Hotel *-- Room : "owns rooms"
    Hotel *-- Reservation : "tracks date intervals"
    Room <|-- SingleRoom
    Room <|-- DoubleRoom
    Room <|-- Suite
    Reservation --> Room : "reserves"
    BillingService --> PricingStrategy : "computes stay cost"
```

## 1. The Problem & Intuition

A [State machine](../../03-design-patterns/03-behavioral/state-pattern.md) guards what a booking may do next, but the harder question in a hotel is inventory over time: a room is not simply free or taken, it is free or taken for a date range. That shifts the core of the design from status flags to interval arithmetic.

**Prompt:** Design a Hotel Management System where guests search available rooms by type and date range, create reservations, check in, check out with an itemized bill, and cancel reservations.

**Clarifying dialogue:**

- *Room types?* `SINGLE`, `DOUBLE`, and `SUITE`, each with distinct base pricing.
- *How is availability defined?* A room is available for `[check_in, check_out)` if it is not in `MAINTENANCE` and no active (`CONFIRMED` or `CHECKED_IN`) reservation overlaps those dates.
- *Check-out & cancellation?* Check-out transitions the room back to `AVAILABLE` and returns a `Bill`; cancellation supports tiered advance-notice refunds.
- *Scope?* Model a single hotel cleanly first, then discuss multi-hotel chains, dynamic pricing, waitlists, and concurrent bookings.

**Scope:** **In scope:** date-range search, reservation creation with overlap validation, `CONFIRMED -> CHECKED_IN -> CHECKED_OUT` / `CANCELLED` lifecycle, dynamic Strategy billing, and tiered refunds. **Out of scope:** external payment gateway calls, loyalty points.

**Why the naive design breaks.** Checking only `room.status == AVAILABLE` fails completely for time-varying inventory: Room `101` can be physically `AVAILABLE` today while already `RESERVED` for June 10–14—or physically `OCCUPIED` today (`May 31`) yet completely free for a reservation starting June 10! Availability must check **date-interval overlap** across active reservations, while `Room.status` tracks current physical state (`AVAILABLE`, `OCCUPIED`, `MAINTENANCE`).

## 2. First-Principles Mechanics

### Core entities and ownership

| Entity | Responsibility & Ownership |
|---|---|
| `Hotel` | Owns `rooms`, `reservations`, per-room locking, `has_conflict` interval check, and `search_available_rooms` |
| `Room` (abstract) | Subclassed by `SingleRoom` (100), `DoubleRoom` (150), `Suite` (300); owns physical `RoomStatus` (`AVAILABLE`, `RESERVED`, `OCCUPIED`, `MAINTENANCE`) |
| `Reservation` | Links `Guest`, `Room`, half-open stay `[check_in, check_out)`, and `ReservationStatus` (`CONFIRMED`, `CHECKED_IN`, `CHECKED_OUT`, `CANCELLED`) |
| `Guest` | Identity (`guest_id`, `name`, `email`) |
| `PricingStrategy` & `BillingService` | Computes nightly rates (`StandardPricing`, `WeekendPricing`, `OccupancyPricing`) and generates `Bill` |
| `Waitlist` (extension) | FIFO queue of `(Guest, check_in, check_out)` checked on cancellations |

### Date-range overlap invariant

Represent every stay as a **half-open interval** `[check_in, check_out)` (check-in afternoon to check-out morning, so a guest leaving June 4 lets the next guest check in June 4). Two intervals `[a_start, a_end)` and `[b_start, b_end)` overlap if and only if:

```text
a_start < b_end  AND  a_end > b_start
```

Negate to confirm: they are disjoint only when `a_end <= b_start` or `b_end <= a_start`. Filter out `CANCELLED` and `CHECKED_OUT` reservations before testing overlap.

### Patterns applied and rejected

- **Factory (`RoomFactory` / `Room` subclasses):** Creates `SingleRoom`, `DoubleRoom`, or `Suite` from `RoomType` without exposing subclasses to callers.
- **Strategy (`PricingStrategy`):** Swaps standard, weekend, or occupancy-surge per-night pricing cleanly inside `BillingService`.
- **State (`ReservationStatus` / `RoomStatus`):** Guards legal lifecycle transitions (`CONFIRMED -> CHECKED_IN -> CHECKED_OUT`, rejecting check-out on un-checked-in bookings).

## 3. Worked Numerical / Trace Example

Trace: Room `101` (`DoubleRoom`, USD 150/night). Alice books `2026-06-01` to `2026-06-04` (3 nights), Bob searches `2026-06-02` to `2026-06-03` and `2026-06-04` to `2026-06-06`:

| Step | Action | Overlap / State Check | Result |
|---|---|---|---|
| 1 | `search(06-01, 06-04, DOUBLE)` | No active reservations | `[Room 101]` |
| 2 | `create_reservation(Alice, 101, 06-01, 06-04)` | `has_conflict == False` | `r1 (CONFIRMED)` |
| 3 | `search(06-02, 06-03, DOUBLE)` | `06-01 < 06-03 AND 06-04 > 06-02` -> `True` | `[]` (blocked) |
| 4 | `search(06-04, 06-06, DOUBLE)` | `06-01 < 06-06 AND 06-04 > 06-04 (False)` | `[Room 101]` (back-to-back allowed!) |
| 5 | `check_in("r1")` | `r1: CONFIRMED -> CHECKED_IN` | `Room 101 = OCCUPIED` |
| 6 | `check_out("r1")` | `r1: CHECKED_IN -> CHECKED_OUT`, `Room 101 = AVAILABLE` | `Bill(nights=3, amount=450.0)` |

## 4. Minimal Code / Schema / Execution Pattern

```python
from __future__ import annotations

import threading
import uuid
from abc import ABC, abstractmethod
from dataclasses import dataclass, field
from datetime import date, datetime, timedelta
from enum import Enum
from typing import Dict, List, Optional, Protocol


class RoomType(Enum):
    SINGLE = "SINGLE"
    DOUBLE = "DOUBLE"
    SUITE = "SUITE"


class RoomStatus(Enum):
    AVAILABLE = "AVAILABLE"
    RESERVED = "RESERVED"
    OCCUPIED = "OCCUPIED"
    MAINTENANCE = "MAINTENANCE"


class ReservationStatus(Enum):
    CONFIRMED = "CONFIRMED"
    CHECKED_IN = "CHECKED_IN"
    CHECKED_OUT = "CHECKED_OUT"
    CANCELLED = "CANCELLED"


class Room(ABC):
    def __init__(self, room_id: str, room_number: str, floor: int, room_type: RoomType) -> None:
        self.room_id = room_id
        self.room_number = room_number
        self.floor = floor
        self.room_type = room_type
        self.status = RoomStatus.AVAILABLE
        self.lock = threading.RLock()

    @abstractmethod
    def base_price(self) -> float: ...


class SingleRoom(Room):
    def __init__(self, room_id: str, room_number: str, floor: int) -> None:
        super().__init__(room_id, room_number, floor, RoomType.SINGLE)

    def base_price(self) -> float:
        return 100.0


class DoubleRoom(Room):
    def __init__(self, room_id: str, room_number: str, floor: int) -> None:
        super().__init__(room_id, room_number, floor, RoomType.DOUBLE)

    def base_price(self) -> float:
        return 150.0


class Suite(Room):
    def __init__(self, room_id: str, room_number: str, floor: int) -> None:
        super().__init__(room_id, room_number, floor, RoomType.SUITE)

    def base_price(self) -> float:
        return 300.0


def create_room(room_id: str, room_number: str, floor: int, room_type: RoomType) -> Room:
    mapping = {RoomType.SINGLE: SingleRoom, RoomType.DOUBLE: DoubleRoom, RoomType.SUITE: Suite}
    return mapping[room_type](room_id, room_number, floor)


@dataclass(frozen=True)
class Guest:
    guest_id: str
    name: str
    email: str


@dataclass(frozen=True)
class Bill:
    reservation_id: str
    room_number: str
    nights: int
    amount: float
    generated_at: datetime = field(default_factory=datetime.utcnow)


class PricingStrategy(Protocol):
    def nightly_rate(self, room: Room, night: date) -> float: ...


class StandardPricing:
    def nightly_rate(self, room: Room, night: date) -> float:
        return room.base_price()


class WeekendPricing:
    def nightly_rate(self, room: Room, night: date) -> float:
        multiplier = 1.2 if night.weekday() >= 4 else 1.0
        return room.base_price() * multiplier


class Reservation:
    def __init__(self, reservation_id: str, guest: Guest, room: Room, check_in: date, check_out: date) -> None:
        if check_in >= check_out:
            raise ValueError("check_in must be strictly before check_out")
        self.reservation_id = reservation_id
        self.guest = guest
        self.room = room
        self.check_in = check_in
        self.check_out = check_out
        self.status = ReservationStatus.CONFIRMED

    def nights(self) -> int:
        return (self.check_out - self.check_in).days

    def check_in_guest(self) -> None:
        if self.status != ReservationStatus.CONFIRMED:
            raise ValueError(f"Cannot check in from {self.status}")
        self.status = ReservationStatus.CHECKED_IN
        self.room.status = RoomStatus.OCCUPIED

    def check_out_guest(self) -> None:
        if self.status != ReservationStatus.CHECKED_IN:
            raise ValueError(f"Cannot check out from {self.status}")
        self.status = ReservationStatus.CHECKED_OUT
        self.room.status = RoomStatus.AVAILABLE

    def cancel(self) -> None:
        if self.status in (ReservationStatus.CHECKED_OUT, ReservationStatus.CANCELLED):
            raise ValueError(f"Cannot cancel from {self.status}")
        self.status = ReservationStatus.CANCELLED
        if self.room.status == RoomStatus.RESERVED:
            self.room.status = RoomStatus.AVAILABLE


class BillingService:
    def __init__(self, strategy: Optional[PricingStrategy] = None) -> None:
        self._strategy: PricingStrategy = strategy or StandardPricing()

    def generate_bill(self, res: Reservation) -> Bill:
        total = 0.0
        cur = res.check_in
        while cur < res.check_out:
            total += self._strategy.nightly_rate(res.room, cur)
            cur += timedelta(days=1)
        return Bill(res.reservation_id, res.room.room_number, res.nights(), total)


class Hotel:
    def __init__(self, name: str, billing: Optional[BillingService] = None) -> None:
        self.name = name
        self.rooms: List[Room] = []
        self.reservations: Dict[str, Reservation] = {}
        self._by_room: Dict[str, List[Reservation]] = {}  # per-room index, so scans are O(R_room), not O(R_all)
        self.billing = billing or BillingService()

    def add_room(self, room: Room) -> None:
        self.rooms.append(room)

    @staticmethod
    def overlaps(a_start: date, a_end: date, b_start: date, b_end: date) -> bool:
        return a_start < b_end and a_end > b_start

    def _has_conflict(self, room: Room, check_in: date, check_out: date) -> bool:
        for res in list(self._by_room.get(room.room_id, ())):
            if res.status in (ReservationStatus.CANCELLED, ReservationStatus.CHECKED_OUT):
                continue
            if self.overlaps(res.check_in, res.check_out, check_in, check_out):
                return True
        return False

    def search_available_rooms(self, check_in: date, check_out: date, room_type: Optional[RoomType] = None) -> List[Room]:
        if check_in >= check_out:
            raise ValueError("check_in must be before check_out")
        results: List[Room] = []
        for room in self.rooms:
            if room.status == RoomStatus.MAINTENANCE:
                continue
            if room_type is not None and room.room_type != room_type:
                continue
            if not self._has_conflict(room, check_in, check_out):
                results.append(room)
        return results

    def create_reservation(self, guest: Guest, room: Room, check_in: date, check_out: date) -> Reservation:
        with room.lock:
            if room.status == RoomStatus.MAINTENANCE or self._has_conflict(room, check_in, check_out):
                raise ValueError(f"Room {room.room_number} unavailable for {check_in}..{check_out}")
            res = Reservation(str(uuid.uuid4()), guest, room, check_in, check_out)
            self.reservations[res.reservation_id] = res
            self._by_room.setdefault(room.room_id, []).append(res)
            return res

    def check_in(self, reservation_id: str) -> None:
        self.reservations[reservation_id].check_in_guest()

    def check_out(self, reservation_id: str) -> Bill:
        res = self.reservations[reservation_id]
        res.check_out_guest()
        return self.billing.generate_bill(res)

    def cancel_reservation(self, reservation_id: str, cancel_date: Optional[date] = None) -> float:
        res = self.reservations[reservation_id]
        bill = self.billing.generate_bill(res)
        days_ahead = (res.check_in - (cancel_date or date.today())).days
        res.cancel()
        if days_ahead >= 7:
            return bill.amount
        if days_ahead >= 3:
            return bill.amount * 0.5
        if days_ahead >= 1:
            return bill.amount * 0.25
        return 0.0
```

## 5. Failure Modes, Tradeoffs & Production Reality

| Failure Mode | Symptom | Root Cause | Fix |
|---|---|---|---|
| Concurrent room double-booking | Two guests receive confirmed bookings for same dates | Unsynchronized `has_conflict` + `insert` TOCTOU race | Lock per `Room` in memory; in PostgreSQL use `EXCLUDE USING gist (room_id WITH =, daterange(check_in, check_out) WITH &&)` |
| `Room.status` desync | Room marked `RESERVED` blocks bookings for next month | Using physical `RoomStatus` instead of reservation intervals | Reserve `RoomStatus` strictly for physical state (`AVAILABLE`/`OCCUPIED`/`MAINTENANCE`); query reservations for dates |
| Back-to-back check-in blocked | June 4 checkout prevents June 4 check-in | Inclusive overlap `<=` instead of strict `<` | Treat stays as half-open `[check_in, check_out)` (`a_start < b_end AND a_end > b_start`) |
| Zero/negative night stay | Free bill or negative refund on bad dates | Missing `check_in < check_out` validation | Validate `check_in < check_out` at both search and `Reservation` creation |
| Slow `O(R)` reservation scans | Search degrades as historical bookings accumulate | Scanning all past `CHECKED_OUT`/`CANCELLED` rows | The code keeps a per-room index (`_by_room`); at scale index active bookings by `(room_id, check_in, check_out)` or an interval tree, and archive finished stays |
| Iterating a shared dict during writes | `RuntimeError: dictionary changed size during iteration` under concurrent bookings of different rooms | A global `reservations` dict scanned by one thread while another inserts under a different room's lock | Scan a per-room list copy (as `_has_conflict` does) so per-room locks are sufficient |

**What breaks first in practice:** **concurrent reservation races on the last room** and **stale physical-vs-future status desync** if `Room.status` is overloaded to represent future bookings instead of querying active reservation date ranges.

## 6. Interview Angles

**[Easy] Explain the date-interval overlap formula and why both `RoomStatus` and `ReservationStatus` exist.**
Two half-open stays `[a_start, a_end)` and `[b_start, b_end)` overlap iff `a_start < b_end AND a_end > b_start`, which allows back-to-back check-out/check-in on the same day. `RoomStatus` tracks physical reality right now (`OCCUPIED`, `MAINTENANCE`, `AVAILABLE`), whereas `ReservationStatus` tracks future/current booking lifecycles (`CONFIRMED`, `CHECKED_IN`, `CHECKED_OUT`, `CANCELLED`).
**Cross-questions to expect:** How would you model room amenities (`wifi`, `ocean_view`)? Why use an abstract `Room` hierarchy + Factory?
**Trap:** Rejecting future bookings just because `room.status == OCCUPIED` today, or using `<=` on overlap checks and blocking same-day turnovers.

**[Medium] How do you implement dynamic nightly pricing, tiered cancellation refunds, waitlists, and multi-hotel search?**
Inject `PricingStrategy` into `BillingService` and iterate night-by-night from `check_in` to `check_out` so weekend or occupancy-based multipliers apply per night accurately. Tiered cancellation compares `check_in - cancel_date` (`>=7d: 100%`, `>=3d: 50%`, `>=1d: 25%`, `<1d: 0%`). Add a FIFO `Waitlist` checking compatible freed ranges on cancellation, and wrap multiple `Hotel` instances inside a `HotelChain` repository filtered by city/geohash.
**Cross-questions to expect:** How do you avoid `O(all_reservations)` scans when a hotel has 5 years of history?
**Trap:** Multiplying `base_price * nights` statically inside `Hotel.check_out()` when dynamic per-night pricing is required.

**[Hard] Prevent concurrent double-booking at 100K users, and design an OTA-synced overbooking policy engine.**
At database scale, enforce mutual exclusion atomically in SQL—either via `SELECT ... FOR UPDATE` on active bookings/inventory rows or PostgreSQL's `EXCLUDE USING gist (room_id WITH =, daterange(check_in, check_out) WITH &&) WHERE (status IN ('CONFIRMED', 'CHECKED_IN'))`—so the DB rejects overlapping commits deterministically. When syncing with 5 external OTAs (Booking, Expedia) that cache availability with sync lag, small **controlled overbooking** (`oversell_buffer = f(historical_no_show_rate, days_to_checkin)`) maximizes revenue by filling predictable 5–10% no-shows/late cancellations; revenue management owns that risk budget, backed by an automated **walk-compensation workflow** (upgrading to a higher room tier first, or rebooking at a partner hotel + covering transport/voucher) when arrivals exceed physical capacity.
**Cross-questions to expect:** Room-type inventory counters (`available_deluxe_count`) vs room-ID locking before check-in—which scales better for large chains? (Lock/decrement `(hotel_id, room_type, date)` inventory rows, and assign specific `room_number` at check-in!)
**Trap:** Trying to eliminate OTA sync lag completely with 2PC across external third-party partners instead of designing explicit inventory buffers and walk-compensation workflows.

## 7. Takeaways & Connections

- Treat hotel availability as **non-overlapping half-open date intervals `[check_in, check_out)`**, completely separate from current physical `RoomStatus`.
- Back concurrent booking checks with per-room locks (LLD) and DB exclusion constraints / row locks on `(room_type, date)` inventory (production).
- Keep pricing (`PricingStrategy`) and room creation (`Factory`) extensible without editing `Hotel` or `Reservation`.
- Related patterns: [Factory Pattern](../../03-design-patterns/01-creational/factory-pattern.md), [State Pattern](../../03-design-patterns/03-behavioral/state-pattern.md), [Strategy Pattern](../../03-design-patterns/03-behavioral/strategy-pattern.md).
- SOLID & method: [Single Responsibility](../../02-solid-principles/01-single-responsibility.md), [Open/Closed](../../02-solid-principles/02-open-closed.md), [LLD Template](../../../07-interview-templates/01-frameworks/02-lld-template.md).
- HLD counterpart (multi-hotel scale, inventory counters, payments): [Booking System](../../../05-hld-problems/01-easy/booking-system.md).
- Practice next: [Design BookMyShow](06-design-bookmyshow.md), [Design Library Management](../03-domain-specific/20-design-library-management.md).
