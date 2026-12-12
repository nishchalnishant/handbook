---
module: "System Design / Low-Level Design"
topic: "Design a Parking Lot"
subtopic: "Per-floor locking, size-compatibility allocation, Singleton + Strategy + Decorator pricing, and double-exit protection"
prerequisites: ["../../03-design-patterns/01-creational/singleton.md", "../../03-design-patterns/03-behavioral/strategy-pattern.md", "../../04-concurrency/concurrency-patterns.md"]
difficulty: "intermediate"
tags: ["06-lld", "lld", "parking-lot", "singleton", "strategy", "concurrency"]
status: "unread"
---

# Design a Parking Lot

```mermaid
classDiagram
    class ParkingLot {
        -floors: list~Floor~
        -active_tickets: dict~str, Ticket~
        -pricing_strategy: PricingStrategy
        +park_vehicle(vehicle) Ticket
        +exit_vehicle(ticket_id) int
        +get_availability() dict
    }
    class Floor {
        -floor_number: int
        -spots: list~ParkingSpot~
        -availability: dict~SpotType, int~
        +find_and_assign(vehicle) ParkingSpot
        +release_spot(spot) None
    }
    class ParkingSpot {
        -spot_id: str
        -spot_type: SpotType
        -is_occupied: bool
        +can_fit(vehicle) bool
        +assign(vehicle) None
        +release() None
    }
    class Vehicle {
        -license_plate: str
        -vehicle_type: VehicleType
    }
    class Ticket {
        -ticket_id: str
        -entry_ts: int
        -exit_ts: int
        -fee_cents: int
    }
    class PricingStrategy {
        <<interface>>
        +calculate_cents(entry_ts, exit_ts, spot_type) int
    }
    ParkingLot "1" *-- "1..*" Floor
    Floor "1" *-- "1..*" ParkingSpot
    ParkingLot "1" o-- "0..*" Ticket
    Ticket "1" --> "1" Vehicle
    Ticket "1" --> "1" ParkingSpot
    ParkingLot --> PricingStrategy
    PricingStrategy <|.. HourlyPricing
    PricingStrategy <|.. FlatRatePricing
    PricingStrategy <|.. OccupancySurgePricing
```

## 1. The Problem & Intuition

The Singleton and Strategy lessons give you the skeleton (one lot, swappable pricing); the interview difficulty here is concurrency, because two entry lanes can otherwise hand the same spot to two cars.

Asked at Amazon, Microsoft, and Uber. Design a multi-floor parking lot system that allocates compatible spots to incoming vehicles (motorcycle, car, truck), issues entry tickets, computes fees upon exit, and remains safe under concurrent entry and exit lanes.

**Clarifying Q&A and scope:**

- *One lot or multiple lots?* One physical lot with multiple ordered floors (multi-lot indexing is discussed as a Staff extension).
- *Size compatibility?* Motorcycle `<` Car `<` Truck: a smaller vehicle may overflow into a larger spot if its native size is full, never the reverse.
- *Reservations?* Out of scope (first-come, first-served); hardware barriers and payment gateways are also out of scope.
- *Pricing & concurrency?* Pluggable pricing strategies (hourly, flat, surge); multiple entry/exit gates run concurrently and must never double-book a spot or double-charge a ticket.

**Why naive designs break.** Guarding the entire `ParkingLot` with one coarse lock serializes a car entering Floor 1 behind a truck exiting Floor 4. Checking `if not spot.is_occupied` outside a lock causes classic check-then-act double-booking when two lanes race for the last spot. Hardcoding hourly rates inside `exit_vehicle()` violates the Open/Closed Principle every time weekend or surge pricing is introduced.

## 2. First-Principles Mechanics

### Core entities and ownership

| Entity | Classification | Responsibility & Ownership |
|---|---|---|
| `ParkingLot` | Singleton / Facade | Owns `floors`, `active_tickets`, and `pricing_strategy`; coordinates `park_vehicle` and `exit_vehicle` |
| `Floor` | Entity | Owns ordered `spots`, per-type `availability` counts, and a per-floor `threading.Lock` |
| `ParkingSpot` | Entity | Tracks `spot_type`, `floor_number`, `spot_number`, `is_occupied`, and parked `Vehicle` |
| `Vehicle` | Value / Entity | Holds `license_plate` and `VehicleType` (`MOTORCYCLE`, `CAR`, `TRUCK`) |
| `Ticket` | Entity | Join record linking `Vehicle`, `ParkingSpot`, `entry_ts`, `exit_ts`, and `fee_cents` |
| `PricingStrategy` | Interface | Computes integer `fee_cents` from duration and `SpotType` |

### GoF patterns applied and rejected

- **Strategy (`PricingStrategy`):** Isolates billing rules (`HourlyPricing`, `FlatRatePricing`) behind a single `calculate_cents()` interface so pricing swaps without editing `ParkingLot`.
- **Decorator (`OccupancySurgePricing`):** Wraps any base `PricingStrategy` and applies a capped occupancy multiplier at exit time without exploding into `HourlyWeekendSurge` subclasses.
- **Singleton (`ParkingLot`):** Optional for a single physical lot (or managed via dependency injection in tests so multiple isolated lot instances can run in parallel).
- **Rejected (`Factory`, `Observer`):** Creating `Vehicle` or `ParkingSpot` objects takes a trivial constructor—wrapping them in a Factory adds boilerplate without polymorphism. Live lobby displays can poll `get_availability()` or attach an Observer later only once multiple independent listeners (LED signs, mobile push, analytics) exist.

### Concurrency design

Lock granularity sits at **two independent levels**: a `Floor._lock` protecting spot scan/assignment/release on that floor, and `ParkingLot._tickets_lock` protecting `active_tickets` (duplicate-plate rejection on entry and atomic `pop` on exit to prevent double-exit). Because `park_vehicle` never holds `_tickets_lock` while iterating floors, and `exit_vehicle` pops the ticket before releasing the floor spot, lock ordering is acyclic and deadlock-free.

## 3. Worked Numerical / Trace Example

Suppose Floor 0 has 1 Motorcycle spot (`M0`) and 1 Car spot (`C0`), and `HourlyPricing` charges `$2.00/hr` (200 cents) for Motorcycle, `$4.00/hr` (400 cents) for Car, and `$8.00/hr` (800 cents) for Truck:

| Step | Caller / Thread | Action | State Change & Lock Path |
|---|---|---|---|
| 1 | Gate A (`t=0s`) | `park_vehicle(Car("ABC-123"))` | `_tickets_lock`: no active `"ABC-123"`. Acquires `Floor0._lock`, skips `M0` (`0 < 1`), assigns `C0`. `avail[CAR]: 1 -> 0`. Issues `T1` |
| 2 | Gate B (`t=10s`) | `park_vehicle(Motorcycle("MOTO-1"))` | Acquires `Floor0._lock`, assigns `M0` (`0 >= 0`). `avail[MOTO]: 1 -> 0`. Issues `T2` |
| 3 | Gate C (`t=20s`) | `park_vehicle(Motorcycle("MOTO-2"))` | Acquires `Floor0._lock`: `M0` occupied, `C0` occupied -> returns `None` -> raises `ParkingLotFullError` |
| 4 | Gate D (`t=20s`) | `park_vehicle(Car("ABC-123"))` | `_tickets_lock` detects `"ABC-123"` already active -> raises `ValueError` |
| 5 | Exit (`t=9000s`, 2.5h) | `exit_vehicle("T1")` | `_tickets_lock` pops `T1` atomically (a concurrent second exit sees missing key -> `KeyError`). Duration 2.5h -> `ceil(2.5) = 3` billable hrs -> `3 x 400 = 1200` cents (`$12.00`). Acquires `Floor0._lock`, frees `C0`, `avail[CAR]: 0 -> 1` |

## 4. Minimal Code / Schema / Execution Pattern

```python
from __future__ import annotations

from abc import ABC, abstractmethod
from dataclasses import dataclass
from enum import IntEnum
import math
import threading
from typing import Optional
import uuid


class VehicleType(IntEnum):
    MOTORCYCLE = 0
    CAR = 1
    TRUCK = 2


class SpotType(IntEnum):
    MOTORCYCLE = 0
    CAR = 1
    TRUCK = 2


class ParkingLotFullError(RuntimeError):
    pass


@dataclass(frozen=True)
class Vehicle:
    license_plate: str
    vehicle_type: VehicleType
    needs_charging: bool = False


class ParkingSpot:
    def __init__(
        self,
        spot_id: str,
        spot_type: SpotType,
        floor_number: int,
        spot_number: int,
        has_charger: bool = False,
    ) -> None:
        self.spot_id = spot_id
        self.spot_type = spot_type
        self.floor_number = floor_number
        self.spot_number = spot_number
        self.has_charger = has_charger
        self.is_occupied = False
        self.vehicle: Optional[Vehicle] = None

    def can_fit(self, vehicle: Vehicle) -> bool:
        if self.spot_type.value < vehicle.vehicle_type.value:
            return False
        if vehicle.needs_charging and not self.has_charger:
            return False
        return True

    def assign(self, vehicle: Vehicle) -> None:
        self.is_occupied = True
        self.vehicle = vehicle

    def release(self) -> None:
        self.is_occupied = False
        self.vehicle = None


class Floor:
    def __init__(self, floor_number: int, spots: list[ParkingSpot]) -> None:
        self.floor_number = floor_number
        self.spots = sorted(spots, key=lambda s: s.spot_number)
        self.availability: dict[SpotType, int] = {st: 0 for st in SpotType}
        for spot in self.spots:
            self.availability[spot.spot_type] += 1
        self._lock = threading.Lock()

    def find_and_assign(self, vehicle: Vehicle) -> Optional[ParkingSpot]:
        with self._lock:
            for spot in self.spots:
                if not spot.is_occupied and spot.can_fit(vehicle):
                    spot.assign(vehicle)
                    self.availability[spot.spot_type] -= 1
                    return spot
        return None

    def release_spot(self, spot: ParkingSpot) -> None:
        with self._lock:
            if spot.is_occupied:
                spot.release()
                self.availability[spot.spot_type] += 1

    def snapshot_availability(self) -> dict[SpotType, int]:
        with self._lock:
            return dict(self.availability)


@dataclass
class Ticket:
    ticket_id: str
    vehicle: Vehicle
    spot: ParkingSpot
    entry_ts: float
    exit_ts: Optional[float] = None
    fee_cents: Optional[int] = None


class PricingStrategy(ABC):
    @abstractmethod
    def calculate_cents(self, entry_ts: float, exit_ts: float, spot_type: SpotType) -> int:
        raise NotImplementedError


class HourlyPricing(PricingStrategy):
    DEFAULT_RATES = {
        SpotType.MOTORCYCLE: 200,
        SpotType.CAR: 400,
        SpotType.TRUCK: 800,
    }

    def __init__(self, rates: Optional[dict[SpotType, int]] = None) -> None:
        self.rates = rates or dict(self.DEFAULT_RATES)

    def calculate_cents(self, entry_ts: float, exit_ts: float, spot_type: SpotType) -> int:
        duration_hours = max(0.0, exit_ts - entry_ts) / 3600.0
        billable_hours = max(1, math.ceil(duration_hours))
        return billable_hours * self.rates[spot_type]


class FlatRatePricing(PricingStrategy):
    def __init__(self, flat_cents: int = 1500) -> None:
        self.flat_cents = flat_cents

    def calculate_cents(self, entry_ts: float, exit_ts: float, spot_type: SpotType) -> int:
        return self.flat_cents


class OccupancySurgePricing(PricingStrategy):
    """Decorator adding a capped multiplier when lot occupancy exceeds threshold."""

    def __init__(
        self,
        lot: ParkingLot,
        base: PricingStrategy,
        surge_threshold: float = 0.8,
        max_multiplier: float = 2.0,
    ) -> None:
        self.lot = lot
        self.base = base
        self.surge_threshold = surge_threshold
        self.max_multiplier = max_multiplier

    def calculate_cents(self, entry_ts: float, exit_ts: float, spot_type: SpotType) -> int:
        base_fee = self.base.calculate_cents(entry_ts, exit_ts, spot_type)
        occ = self.lot.get_occupancy_rate(spot_type)
        if occ <= self.surge_threshold:
            return base_fee
        surge = 1.0 + (occ - self.surge_threshold) / (1.0 - self.surge_threshold)
        mult = min(surge, self.max_multiplier)
        return round(base_fee * mult)


class ParkingLot:
    _instance: Optional[ParkingLot] = None
    _instance_lock = threading.Lock()

    def __init__(self, floors: list[Floor], pricing_strategy: PricingStrategy) -> None:
        self.floors = sorted(floors, key=lambda f: f.floor_number)
        self.pricing_strategy = pricing_strategy
        self.active_tickets: dict[str, Ticket] = {}
        self.active_plates: set[str] = set()
        self._tickets_lock = threading.Lock()

    @classmethod
    def get_instance(cls, floors: list[Floor], pricing_strategy: PricingStrategy) -> ParkingLot:
        if cls._instance is None:
            with cls._instance_lock:
                if cls._instance is None:
                    cls._instance = cls(floors, pricing_strategy)
        return cls._instance

    def park_vehicle(self, vehicle: Vehicle, now_ts: float = 0.0) -> Ticket:
        with self._tickets_lock:
            if vehicle.license_plate in self.active_plates:
                raise ValueError(f"Vehicle {vehicle.license_plate} already parked")
            self.active_plates.add(vehicle.license_plate)

        assigned: Optional[ParkingSpot] = None
        try:
            for floor in self.floors:
                assigned = floor.find_and_assign(vehicle)
                if assigned is not None:
                    break
            if assigned is None:
                raise ParkingLotFullError("No available spot for vehicle")
            ticket = Ticket(str(uuid.uuid4()), vehicle, assigned, now_ts)
            with self._tickets_lock:
                self.active_tickets[ticket.ticket_id] = ticket
            return ticket
        except Exception:
            with self._tickets_lock:
                self.active_plates.discard(vehicle.license_plate)
            if assigned is not None:
                self.floors[assigned.floor_number].release_spot(assigned)
            raise

    def exit_vehicle(self, ticket_id: str, now_ts: float = 3600.0) -> int:
        with self._tickets_lock:
            ticket = self.active_tickets.pop(ticket_id, None)
            if ticket is None:
                raise KeyError(f"No active ticket: {ticket_id}")
            self.active_plates.discard(ticket.vehicle.license_plate)

        ticket.exit_ts = now_ts
        fee_cents = self.pricing_strategy.calculate_cents(
            ticket.entry_ts, now_ts, ticket.spot.spot_type
        )
        ticket.fee_cents = fee_cents
        self.floors[ticket.spot.floor_number].release_spot(ticket.spot)
        return fee_cents

    def get_availability(self) -> dict[int, dict[SpotType, int]]:
        return {f.floor_number: f.snapshot_availability() for f in self.floors}

    def get_occupancy_rate(self, spot_type: SpotType) -> float:
        total = sum(1 for f in self.floors for s in f.spots if s.spot_type == spot_type)
        if total == 0:
            return 0.0
        free = sum(f.snapshot_availability()[spot_type] for f in self.floors)
        return (total - free) / total


if __name__ == "__main__":
    # 1. Concurrency smoke test: 100 threads compete for 50 car spots
    spots = [ParkingSpot(f"s{i}", SpotType.CAR, 0, i) for i in range(50)]
    lot = ParkingLot([Floor(0, spots)], HourlyPricing())
    ok_tickets: list[Ticket] = []
    full_errors: list[int] = []
    res_lock = threading.Lock()

    def try_park(idx: int) -> None:
        v = Vehicle(f"PLATE-{idx}", VehicleType.CAR)
        try:
            t = lot.park_vehicle(v, now_ts=0.0)
            with res_lock:
                ok_tickets.append(t)
        except ParkingLotFullError:
            with res_lock:
                full_errors.append(idx)

    threads = [threading.Thread(target=try_park, args=(i,)) for i in range(100)]
    for th in threads:
        th.start()
    for th in threads:
        th.join()

    assert len(ok_tickets) == 50 and len(full_errors) == 50
    assert len({t.spot.spot_id for t in ok_tickets}) == 50

    # 2. Concurrent exit + spot reuse + pricing check (2.5h -> 3h * 400 = 1200 cents)
    fees: list[int] = []
    exit_threads = [
        threading.Thread(target=lambda tid=t.ticket_id: fees.append(lot.exit_vehicle(tid, 9000.0)))
        for t in ok_tickets
    ]
    for th in exit_threads:
        th.start()
    for th in exit_threads:
        th.join()
    assert len(fees) == 50 and all(f == 1200 for f in fees)
    assert lot.get_availability()[0][SpotType.CAR] == 50

    # 3. Duplicate plate race under concurrency
    dup_results: list[str] = []

    def try_dup() -> None:
        try:
            lot.park_vehicle(Vehicle("SAME-1", VehicleType.CAR), now_ts=0.0)
            with res_lock:
                dup_results.append("ok")
        except ValueError:
            with res_lock:
                dup_results.append("dup")

    t1, t2 = threading.Thread(target=try_dup), threading.Thread(target=try_dup)
    t1.start()
    t2.start()
    t1.join()
    t2.join()
    assert sorted(dup_results) == ["dup", "ok"]
```

## 5. Failure Modes, Tradeoffs & Production Reality

| Failure Mode | Symptom | Root Cause | Fix |
|---|---|---|---|
| Double-booked spot | Two active tickets point to the same `ParkingSpot` | Unsynchronized `is_occupied` check before `assign()` | Protect scan + `assign()` + availability decrement inside `Floor._lock` |
| Duplicate plate race | Same car receives two tickets simultaneously | Read-only check on `active_tickets` released lock before insert | Reserve `license_plate` inside `_tickets_lock` *before* scanning floors; rollback on failure |
| Double-exit billing | Exiting twice frees the spot twice, corrupting `availability` | `exit_vehicle` reads `active_tickets` without atomic removal | Pop `ticket_id` atomically under `_tickets_lock`; reject missing IDs |
| Coarse global lock stall | Entry lanes on Floor 1 wait behind Floor 5 | Single lock wraps `ParkingLot.park_vehicle` | Per-floor locks (`Floor._lock`) allow parallel multi-floor traffic |
| Floating-point billing drift | `$0.01` rounding discrepancies on receipts | Storing fees as binary `float` dollars | Compute and store `fee_cents` as exact integers |
| EV subclass explosion | `ElectricCompactSpot`, `ElectricLargeSpot`, etc. | Modeling orthogonal capability as inheritance | Composition attribute `has_charger: bool` checked in `can_fit()` |

**What breaks first in practice:** the **duplicate-plate TOCTOU race** and **global-lock contention** when scaling from one gate to many entry/exit lanes, followed by O(N) linear floor scans once a garage exceeds a few thousand spots (fixed by maintaining per-type min-heaps of free spots inside each `Floor`).

## 6. Interview Angles

**[Easy] How do you model size compatibility and why keep `Ticket` separate from `ParkingSpot`?**
Represent sizes as ordered ranks (`MOTORCYCLE=0, CAR=1, TRUCK=2`) so `spot_type >= vehicle_type` allows smaller vehicles to fall back to larger spots while blocking larger vehicles from smaller spots. `ParkingSpot` only tracks current physical occupancy, whereas `Ticket` records time-stamped billing history that outlives the spot release.
**Cross-questions to expect:** How do you support EV charging spots cleanly? How do you round partial hours?
**Trap:** Creating an `ElectricCarSpot` subclass hierarchy instead of a `has_charger` boolean attribute on `ParkingSpot`.

**[Medium] Explain your locking strategy to prevent double-booking and duplicate-plate races without deadlocks.**
Use per-floor locks (`Floor._lock`) for spot scan/assign/release so vehicles entering different floors never contend, and a separate `_tickets_lock` solely for `active_plates` reservation and atomic `active_tickets.pop()` on exit. Never hold `_tickets_lock` while acquiring `Floor._lock`, eliminating lock-inversion deadlocks.
**Cross-questions to expect:** How would you achieve O(log N) nearest-spot allocation instead of an O(N) scan? Why inject `PricingStrategy` rather than coding pricing on `ParkingLot`?
**Trap:** Acquiring `_tickets_lock` around the entire `park_vehicle()` body, which turns per-floor locks into theater because callers still serialize globally.

**[Hard] Extend this single-lot design to reservations and 500 lots across 12 cities with a live availability app.**
For reservations, store time-sorted `Reservation(start, end)` intervals on spots and skip spots with `!(end <= r.start || start >= r.end)` (plus lazy/TTL expiry for no-shows). Across 500 lots, split the consistency boundary: treat live display counts as **eventually consistent** via an edge-cached/Redis availability index updated asynchronously from lot events (SLO: `< 2s` staleness, occasional race resolved cleanly at the gate), while **strong consistency** (`SERIALIZABLE` or `SELECT ... FOR UPDATE` / conditional `UPDATE`) enforces ticket creation and spot allocation per lot so two drivers are never double-charged or assigned the same stall.
**Cross-questions to expect:** What happens when a driver sees "1 spot left" in the app and arrives to find it full? How do you migrate off in-memory `Floor` maps with zero downtime?
**Trap:** Attempting synchronous cross-region distributed locks across 500 garages just to keep an informational availability counter strictly consistent.

## 7. Takeaways & Connections

- **Per-floor locking + atomic plate reservation** eliminates double-booking and global lock contention while remaining deadlock-free.
- **Strategy + Decorator** (`HourlyPricing` wrapped by `OccupancySurgePricing`) keeps billing rules extensible without modifying `ParkingLot`.
- **Attributes over inheritance:** model `has_charger` as a boolean field on `ParkingSpot` instead of multiplying spot subclasses.
- **Integer cents (`fee_cents`)** avoid floating-point rounding bugs in financial calculations.

Related: [Singleton Pattern](../../03-design-patterns/01-creational/singleton.md), [Strategy Pattern](../../03-design-patterns/03-behavioral/strategy-pattern.md), [Single Responsibility](../../02-solid-principles/01-single-responsibility.md), [Open/Closed](../../02-solid-principles/02-open-closed.md), [Concurrency Patterns](../../04-concurrency/concurrency-patterns.md), [Thread-Safe Singleton](../../04-concurrency/thread-safe-singleton.md), [Design Vending Machine](04-design-vending-machine.md), [Design Hotel Management](../02-frequent-problems/11-design-hotel-management.md), [LLD Template](../../../07-interview-templates/01-frameworks/02-lld-template.md).
