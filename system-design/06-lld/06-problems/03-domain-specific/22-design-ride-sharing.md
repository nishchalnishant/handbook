---
module: "System Design / Low-Level Design"
topic: "Design a Ride Sharing System"
subtopic: "Nearest-driver matching Strategy, Surge fare Strategy, Ride/Driver state machines, rematch on cancel, and concurrent dispatch locking"
prerequisites: ["../../03-design-patterns/03-behavioral/strategy-pattern.md", "../../03-design-patterns/03-behavioral/state-pattern.md", "../../03-design-patterns/03-behavioral/observer-pattern.md", "../../04-concurrency/concurrency-patterns.md"]
difficulty: "hard"
tags: ["06-lld", "lld", "ride-sharing", "state-pattern", "strategy", "observer", "concurrency"]
status: "unread"
---

# Design a Ride Sharing System

```mermaid
classDiagram
    class RideService {
        -drivers: dict~str, Driver~
        -rides: dict~str, Ride~
        -matcher: MatchingStrategy
        -fare_policy: FareStrategy
        -observers: list~RideObserver~
        +request_ride(rider_id, pickup, dropoff) Ride
        +driver_cancel(ride_id, driver_id) Ride
        +start_ride(ride_id) Ride
        +complete_ride(ride_id) Ride
    }
    class Driver {
        +driver_id: str
        +status: DriverStatus
        +location: Location
        +rating: float
        +go_online() None
        +go_offline() None
    }
    class Ride {
        +ride_id: str
        +status: RideStatus
        +skipped_drivers: set~str~
        +fare_cents: int
    }
    class Location {
        +lat: float
        +lon: float
        +distance_km(other) float
    }
    class MatchingStrategy {
        <<interface>>
        +find_driver(pickup, drivers, skipped) Driver
    }
    class FareStrategy {
        <<interface>>
        +calculate_cents(ride) int
    }
    class RideObserver {
        <<interface>>
        +on_ride_event(ride, event) None
    }
    RideService "1" o-- "0..*" Driver
    RideService "1" o-- "0..*" Ride
    Ride "0..*" --> "0..1" Driver
    RideService --> MatchingStrategy : "matches via"
    RideService --> FareStrategy : "prices via"
    RideService o-- RideObserver : "notifies"
```

## 1. The Problem & Intuition

This lesson combines the [Strategy Pattern](../../03-design-patterns/03-behavioral/strategy-pattern.md), [State Pattern](../../03-design-patterns/03-behavioral/state-pattern.md), and [Observer Pattern](../../03-design-patterns/03-behavioral/observer-pattern.md) under the locking rules from [Concurrency Patterns](../../04-concurrency/concurrency-patterns.md). Asked at Amazon, Uber, and Lyft. Design a ride-sharing dispatch system where riders request rides from pickup to dropoff, the platform matches the nearest available driver (with rating as tiebreaker), handles driver rejections/rematching, tracks `Ride` and `Driver` state machines, computes standard or surge fares on completion, and updates mutual ratings.

**Clarifying Q&A and scope:**

- *Matching criteria?* Nearest `AVAILABLE` driver to pickup; highest rating breaks distance ties; skip drivers who previously rejected or cancelled this ride.
- *Ride & Driver states?* `DriverStatus`: `OFFLINE`, `AVAILABLE`, `ON_RIDE` (cannot go offline mid-ride). `RideStatus`: `REQUESTED` $\rightarrow$ `MATCHED` $\rightarrow$ `IN_PROGRESS` $\rightarrow$ `COMPLETED`, plus `CANCELLED` before `IN_PROGRESS`.
- *Fare model?* Base fare + distance + duration, with pluggable surge multipliers (`SurgeFareStrategy`) applied per zone.
- *Concurrency & scale?* Prevent two simultaneous ride requests from claiming the same `AVAILABLE` driver; abstract spatial indexing (Geohash / QuadTree) behind `MatchingStrategy`.
- *Out of scope:* WebSocket streaming infrastructure and external card-settlement gateways.

**Why naive designs break.** Scanning all drivers and assigning `driver.status = ON_RIDE` outside a lock lets two nearby riders claim the same driver simultaneously. Hardcoding `distance` + `surge` math inside `RideService.complete_ride()` couples pricing experiments to core dispatch logic. And failing to track `skipped_drivers` on a `Ride` causes an infinite loop where a rejecting driver gets immediately re-matched to the exact same ride.

## 2. First-Principles Mechanics

### Core entities and ownership

| Entity | Classification | Responsibility & Ownership |
|---|---|---|
| `Location` | Value Object | Immutable `(lat, lon)` coordinate with Haversine/approximate `distance_km()` |
| `Rider` / `Driver` | Entities | Profile, running average rating, and (`Driver` only) `DriverStatus` + `Location` |
| `Ride` | Aggregate Root | Links `rider`, optional `driver`, `pickup`, `dropoff`, `RideStatus`, `skipped_drivers`, timestamps, `fare_cents` |
| `MatchingStrategy` | Interface | Selects candidate `Driver` (`NearestDriverMatcher`, `GridIndexMatcher`) |
| `FareStrategy` | Interface | Calculates integer `fare_cents` (`StandardFareStrategy`, `SurgeFareStrategy` Decorator/Strategy) |
| `RatingService` | Service | Aggregates rider/driver rating history into running averages |
| `RideService` | Facade | Coordinates dispatch lock, state transitions, rematching, and `RideObserver` events |

### GoF patterns applied and rejected

- **Strategy (`MatchingStrategy`, `FareStrategy`):** Swaps matching algorithms (linear nearest vs spatial grid/geohash) and pricing models (`StandardFareStrategy` vs `SurgeFareStrategy`) independently of `RideService`.
- **Observer (`RideObserver`):** Notifies rider/driver apps on `MATCHED`, `REMATCHED`, `STARTED`, `COMPLETED`, and `CANCELLED` without embedding push logic in state transitions.
- **State guards (`RideStatus`, `DriverStatus`):** Explicit transition checks (`start_ride` requires `MATCHED`; `go_offline` rejects `ON_RIDE`) enforce legal lifecycles cleanly without duplicating 10 State subclasses.
- **Rejected (`Singleton`, `Abstract Factory`):** Keep `RideService` dependency-injected for concurrent test isolation; `Ride` and `Location` construct directly.

## 3. Worked Numerical / Trace Example

`StandardFareStrategy` sets base `200` cents, `150` cents/km, and `25` cents/min. Driver `D1` is `1.0 km` from pickup (rating `4.8`) and `D2` is `2.5 km` away (rating `4.9`). Surge multiplier in the zone is `1.5x`:

| Step | Thread / Caller | Action | State Change & Calculation |
|---|---|---|---|
| 1 | `D1`, `D2` | `go_online()` | Both `DriverStatus: OFFLINE -> AVAILABLE` |
| 2 | `Rider R1` & `R2` (concurrent) | Both call `request_ride()` at same pickup | Dispatch lock serializes `R1` first: claims `D1` (`AVAILABLE -> ON_RIDE`), `Ride1 = MATCHED`. `R2` enters next, skips `D1` (`ON_RIDE`), claims `D2`, `Ride2 = MATCHED` |
| 3 | `D1` | `driver_cancel(Ride1, "D1")` | `D1 -> AVAILABLE`, `Ride1.skipped_drivers = {"D1"}`, `Ride1 -> REQUESTED`, rematch excludes `D1` (no other driver free $\rightarrow$ stays `REQUESTED`) |
| 4 | `D2` (`Ride2`) | `start_ride(Ride2)` $\rightarrow$ `complete_ride(Ride2)` (`5.0 km`, `10 min`) | `Ride2: MATCHED -> IN_PROGRESS -> COMPLETED`; `D2 -> AVAILABLE`. Standard $= 200 + 5 \times 150 + 10 \times 25 = 1200$ cents; with `1.5x` surge $= 1800$ cents |
| 5 | `R2` | `rate_driver(Ride2, 4.5)` | `D2` rating updated `(4.9 + 4.5) / 2 = 4.7` |

## 4. Minimal Code / Schema / Execution Pattern

```python
from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime, timedelta, timezone
from enum import Enum, auto
import math
import threading
from typing import Protocol
import uuid


class DriverStatus(Enum):
    OFFLINE = auto()
    AVAILABLE = auto()
    ON_RIDE = auto()


class RideStatus(Enum):
    REQUESTED = auto()
    MATCHED = auto()
    IN_PROGRESS = auto()
    COMPLETED = auto()
    CANCELLED = auto()


@dataclass(frozen=True)
class Location:
    lat: float
    lon: float

    def distance_km(self, other: Location) -> float:
        dlat = (self.lat - other.lat) * 111.0
        dlon = (self.lon - other.lon) * 111.0 * math.cos(math.radians(self.lat))
        return math.hypot(dlat, dlon)


@dataclass
class Rider:
    rider_id: str
    name: str
    rating: float = 5.0


@dataclass
class Driver:
    driver_id: str
    name: str
    vehicle: str
    location: Location = field(default_factory=lambda: Location(0.0, 0.0))
    rating: float = 5.0
    status: DriverStatus = DriverStatus.OFFLINE

    def go_online(self) -> None:
        if self.status == DriverStatus.ON_RIDE:
            raise RuntimeError("Driver already on a ride")
        self.status = DriverStatus.AVAILABLE

    def go_offline(self) -> None:
        if self.status == DriverStatus.ON_RIDE:
            raise RuntimeError("Cannot go offline mid-ride")
        self.status = DriverStatus.OFFLINE


@dataclass
class Ride:
    ride_id: str
    rider: Rider
    pickup: Location
    dropoff: Location
    status: RideStatus = RideStatus.REQUESTED
    driver: Driver | None = None
    skipped_drivers: set[str] = field(default_factory=set)
    requested_at: datetime = field(default_factory=lambda: datetime.now(timezone.utc))
    started_at: datetime | None = None
    completed_at: datetime | None = None
    distance_km: float = 0.0
    fare_cents: int = 0


class MatchingStrategy(Protocol):
    def find_driver(
        self, pickup: Location, drivers: list[Driver], skipped: set[str]
    ) -> Driver | None: ...


class NearestDriverMatcher:
    def find_driver(
        self, pickup: Location, drivers: list[Driver], skipped: set[str]
    ) -> Driver | None:
        candidates = [
            d for d in drivers
            if d.status == DriverStatus.AVAILABLE and d.driver_id not in skipped
        ]
        if not candidates:
            return None
        return min(candidates, key=lambda d: (round(d.location.distance_km(pickup), 6), -d.rating))


class FareStrategy(Protocol):
    def calculate_cents(self, ride: Ride) -> int: ...


class StandardFareStrategy:
    def __init__(self, base_cents: int = 200, per_km_cents: int = 150, per_min_cents: int = 25) -> None:
        self._base = base_cents
        self._per_km = per_km_cents
        self._per_min = per_min_cents

    def calculate_cents(self, ride: Ride) -> int:
        if ride.started_at is None or ride.completed_at is None:
            return 0
        minutes = (ride.completed_at - ride.started_at).total_seconds() / 60.0
        return round(self._base + ride.distance_km * self._per_km + minutes * self._per_min)


class SurgeFareStrategy:
    def __init__(self, base_strategy: FareStrategy, multiplier: float) -> None:
        self._base = base_strategy
        self._multiplier = multiplier

    def calculate_cents(self, ride: Ride) -> int:
        return round(self._base.calculate_cents(ride) * self._multiplier)


class RideObserver(Protocol):
    def on_ride_event(self, ride: Ride, event: str) -> None: ...


class RatingService:
    def __init__(self) -> None:
        self._driver_scores: dict[str, list[float]] = {}
        self._rider_scores: dict[str, list[float]] = {}
        self._lock = threading.Lock()

    def rate_driver(self, driver: Driver, score: float) -> float:
        with self._lock:
            scores = self._driver_scores.setdefault(driver.driver_id, [driver.rating])
            scores.append(score)
            driver.rating = round(sum(scores) / len(scores), 2)
            return driver.rating

    def rate_rider(self, rider: Rider, score: float) -> float:
        with self._lock:
            scores = self._rider_scores.setdefault(rider.rider_id, [rider.rating])
            scores.append(score)
            rider.rating = round(sum(scores) / len(scores), 2)
            return rider.rating


class RideService:
    def __init__(
        self,
        matcher: MatchingStrategy | None = None,
        fare_policy: FareStrategy | None = None,
    ) -> None:
        self._drivers: dict[str, Driver] = {}
        self._riders: dict[str, Rider] = {}
        self._rides: dict[str, Ride] = {}
        self._matcher: MatchingStrategy = matcher or NearestDriverMatcher()
        self._fare_policy: FareStrategy = fare_policy or StandardFareStrategy()
        self._ratings = RatingService()
        self._observers: list[RideObserver] = []
        self._dispatch_lock = threading.Lock()

    def add_observer(self, observer: RideObserver) -> None:
        self._observers.append(observer)

    def _notify(self, ride: Ride, event: str) -> None:
        for obs in self._observers:
            obs.on_ride_event(ride, event)

    def register_driver(self, driver: Driver) -> None:
        self._drivers[driver.driver_id] = driver

    def register_rider(self, rider: Rider) -> None:
        self._riders[rider.rider_id] = rider

    def set_fare_policy(self, fare_policy: FareStrategy) -> None:
        self._fare_policy = fare_policy

    def request_ride(self, rider_id: str, pickup: Location, dropoff: Location) -> Ride:
        rider = self._riders[rider_id]
        with self._dispatch_lock:
            ride = Ride(str(uuid.uuid4()), rider, pickup, dropoff)
            self._rides[ride.ride_id] = ride
            self._match_locked(ride)
        self._notify(ride, f"RIDE_{ride.status.name}")
        return ride

    def _match_locked(self, ride: Ride) -> None:
        driver = self._matcher.find_driver(
            ride.pickup, list(self._drivers.values()), ride.skipped_drivers
        )
        if driver is not None:
            driver.status = DriverStatus.ON_RIDE
            ride.driver = driver
            ride.status = RideStatus.MATCHED

    def driver_cancel(self, ride_id: str, driver_id: str) -> Ride:
        with self._dispatch_lock:
            ride = self._rides[ride_id]
            if ride.status != RideStatus.MATCHED or ride.driver is None or ride.driver.driver_id != driver_id:
                raise RuntimeError("Driver cannot cancel ride in current state")
            ride.driver.status = DriverStatus.AVAILABLE
            ride.skipped_drivers.add(driver_id)
            ride.driver = None
            ride.status = RideStatus.REQUESTED
            self._match_locked(ride)
        self._notify(ride, f"REMATCH_{ride.status.name}")
        return ride

    def start_ride(self, ride_id: str, now_utc: datetime | None = None) -> Ride:
        with self._dispatch_lock:
            ride = self._rides[ride_id]
            if ride.status != RideStatus.MATCHED:
                raise RuntimeError("Ride must be MATCHED to start")
            ride.status = RideStatus.IN_PROGRESS
            ride.started_at = now_utc or datetime.now(timezone.utc)
        self._notify(ride, "RIDE_STARTED")
        return ride

    def complete_ride(self, ride_id: str, now_utc: datetime | None = None) -> Ride:
        with self._dispatch_lock:
            ride = self._rides[ride_id]
            if ride.status != RideStatus.IN_PROGRESS or ride.driver is None:
                raise RuntimeError("Ride must be IN_PROGRESS to complete")
            ride.completed_at = now_utc or datetime.now(timezone.utc)
            ride.distance_km = ride.pickup.distance_km(ride.dropoff)
            ride.fare_cents = self._fare_policy.calculate_cents(ride)
            ride.status = RideStatus.COMPLETED
            ride.driver.status = DriverStatus.AVAILABLE
        self._notify(ride, "RIDE_COMPLETED")
        return ride

    def rider_cancel(self, ride_id: str) -> Ride:
        with self._dispatch_lock:
            ride = self._rides[ride_id]
            if ride.status in (RideStatus.IN_PROGRESS, RideStatus.COMPLETED, RideStatus.CANCELLED):
                raise RuntimeError("Cannot cancel ride in current state")
            if ride.driver is not None:
                ride.driver.status = DriverStatus.AVAILABLE
            ride.status = RideStatus.CANCELLED
        self._notify(ride, "RIDE_CANCELLED")
        return ride

    def rate_driver(self, ride_id: str, score: float) -> float:
        ride = self._rides[ride_id]
        if ride.status != RideStatus.COMPLETED or ride.driver is None:
            raise RuntimeError("Can only rate completed rides")
        return self._ratings.rate_driver(ride.driver, score)


if __name__ == "__main__":
    svc = RideService()
    d1 = Driver("d1", "Sam", "Sedan", Location(12.9716, 77.5946), rating=4.8)
    d2 = Driver("d2", "Mia", "Hatch", Location(12.9900, 77.6100), rating=4.9)
    d1.go_online()
    d2.go_online()
    svc.register_driver(d1)
    svc.register_driver(d2)
    svc.register_rider(Rider("r1", "Alice"))
    svc.register_rider(Rider("r2", "Bob"))

    # Concurrent requests must never assign the same driver twice
    pickup = Location(12.9716, 77.5946)
    dropoff = Location(12.9716 + 5.0 / 111.0, 77.5946)  # exact 5.0 km north
    assigned: list[str] = []
    alock = threading.Lock()

    def req(rid: str) -> None:
        r = svc.request_ride(rid, pickup, dropoff)
        with alock:
            if r.driver:
                assigned.append(r.driver.driver_id)

    t1 = threading.Thread(target=req, args=("r1",))
    t2 = threading.Thread(target=req, args=("r2",))
    t1.start()
    t2.start()
    t1.join()
    t2.join()
    assert sorted(assigned) == ["d1", "d2"]

    # Surge pricing + completion + rating + rematch on cancel
    r_d1 = next(r for r in svc._rides.values() if r.driver and r.driver.driver_id == "d1")
    r_d2 = next(r for r in svc._rides.values() if r.driver and r.driver.driver_id == "d2")
    svc.rider_cancel(r_d2.ride_id)
    assert d2.status == DriverStatus.AVAILABLE

    # D1 cancels -> ride rematches to D2 (not back to D1)
    rematched = svc.driver_cancel(r_d1.ride_id, "d1")
    assert rematched.driver is d2 and "d1" in rematched.skipped_drivers

    svc.set_fare_policy(SurgeFareStrategy(StandardFareStrategy(), 1.5))
    t0 = datetime(2026, 7, 1, 10, 0, tzinfo=timezone.utc)
    svc.start_ride(rematched.ride_id, t0)
    done = svc.complete_ride(rematched.ride_id, t0 + timedelta(minutes=10))
    assert done.status == RideStatus.COMPLETED and done.fare_cents == 1800
    assert svc.rate_driver(done.ride_id, 4.5) == 4.7
```

## 5. Failure Modes, Tradeoffs & Production Reality

| Failure Mode | Symptom | Root Cause | Production Fix |
|---|---|---|---|
| Double-dispatched driver | Same `Driver` matched to two concurrent `Ride`s | Reading `AVAILABLE` outside lock before setting `ON_RIDE` | Atomic check-and-claim inside dispatch lock / Redis Lua script / DB `UPDATE ... WHERE status='AVAILABLE'` |
| Rematch ping-pong loop | Driver rejects ride and immediately gets offered the same ride | Missing `skipped_drivers` tracking on `Ride` | Record `skipped_drivers` on `Ride` and exclude in `MatchingStrategy` |
| Driver offline mid-ride | Rider stuck in `IN_PROGRESS` with unreachable driver | Allowing `go_offline()` regardless of state, or lost heartbeats | Guard `go_offline()` when `ON_RIDE`; handle missed heartbeats via timeout escalation |
| O(N) city-wide driver scan | Dispatch latency spikes with 100k drivers | Linear scan over `drivers.values()` | Partition drivers by Geohash/H3 hex cell (query center + 8 neighbors) |
| Events reordered across observers | Rider sees `COMPLETED` before `IN_PROGRESS` | Observers notified outside the lock by different threads | Enqueue events inside the lock and publish them from one ordered dispatcher |
| Driver never answers an offer | Ride stuck in `REQUESTED` and driver held `ON_RIDE` | No accept deadline on the offer | Give each offer a 10-15 s lease; on expiry release the driver, add to `skipped_drivers`, rematch |
| Cancel races start | `rider_cancel` and `start_ride` both succeed | State check and transition not atomic | Perform both under the same ride or dispatch lock and re-read state after acquiring it |
| Boundary missed in Geohash | Nearest driver across a geohash edge is 100 m away but ignored | Querying only the pickup cell | Always query center cell + 8 adjacent cells (or k-ring in H3) |

What breaks first in practice: **double-claiming the same driver under concurrent requests** and **O(N) driver scans**. At production scale, move spatial lookup into an H3/Geohash index (Redis `GEO` or in-memory sharded spatial cells) and protect driver claim with a short-lived lease lock so a slow driver-accept UI timeout cleanly releases the driver and falls back to the next candidate.

## 6. Interview Angles

**[Easy] Walk through the valid transitions of `RideStatus` and `DriverStatus`.**
`DriverStatus` moves `OFFLINE -> AVAILABLE` (`go_online`), `AVAILABLE -> ON_RIDE` (matched), and `ON_RIDE -> AVAILABLE` (ride completed or cancelled), while `go_offline` is blocked during `ON_RIDE`. `RideStatus` moves `REQUESTED -> MATCHED -> IN_PROGRESS -> COMPLETED`, with `CANCELLED` permitted only from `REQUESTED` or `MATCHED` (never after `COMPLETED` or mid-trip without an emergency/support flow).
**Cross-questions to expect:** What happens when a driver cancels a `MATCHED` ride? (`skipped_drivers.add(driver_id)`, driver becomes `AVAILABLE`, ride transitions back to `REQUESTED` and immediately attempts rematch.)
**Trap:** Allowing a driver to go `OFFLINE` while `ON_RIDE`, stranding the rider state machine.

**[Medium] How do you scale nearest-driver matching from 100 drivers to 500,000 drivers across a city?**
Replace the linear scan with a spatial index such as **Geohash** (precision 6 $\approx 1.2\text{ km} \times 0.6\text{ km}$) or **Uber H3** hexagonal cells inside a `GeohashMatchingStrategy`. Maintain `cell_id -> set[driver_id]` updated asynchronously on driver GPS pings every 3–5 seconds; on `request_ride`, query the pickup cell **plus its 8 adjacent neighbor cells** (to avoid missing a driver 50 m across a cell boundary), filter `AVAILABLE`, and rank the small candidate set by distance + rating.
**Cross-questions to expect:** How do you prevent stale locations when a driver moves between cells? (Remove from old cell and insert into new cell atomically when `new_cell != old_cell`.)
**Trap:** Querying only the exact geohash cell of the pickup—drivers right across a grid line get skipped in favor of farther drivers inside the same cell.

**[Hard] Surge pricing and driver supply form a feedback loop. How do you safely test a new matching algorithm without permanently losing drivers, and how do you handle the Geohash boundary problem?**
Because driver supply responds to earnings, a bad user-level A/B test pollutes shared market supply (**network interference**). Use **switchback experiments** (alternating control and treatment across 30-minute time windows per city/zone) or isolated geographic **cluster randomization** rather than per-rider randomization, with automated guardrails that halt treatment if acceptance rate or driver idle time degrades beyond a threshold. For Geohash edge effects, switch to **H3 hexagonal grids** (uniform neighbor distances across all 6 edges, avoiding square diagonal distortion) and query $k$-ring neighbors dynamically expanding $k = 1, 2$ until at least $M$ candidates are found.
**Cross-questions to expect:** How do you decouple surge calculation from ride completion? (Quote and lock the surge multiplier at `REQUESTED`/`MATCHED` time so riders never suffer surprise price jumps mid-trip.)
**Trap:** Running naive 50/50 per-ride A/B tests—treatment and control riders compete for the exact same pool of drivers, invalidating metrics.

## 7. Takeaways & Connections

- Protect driver claim (`AVAILABLE -> ON_RIDE`) atomically inside dispatch locking so two riders never get the same driver.
- Track `skipped_drivers` on `Ride` so driver rejections rematch cleanly to the next candidate without loops.
- Isolate matching (`NearestDriverMatcher` / Geohash) and pricing (`StandardFareStrategy` / `SurgeFareStrategy`) behind Strategy interfaces.
- Patterns & SOLID: [Strategy Pattern](../../03-design-patterns/03-behavioral/strategy-pattern.md), [State Pattern](../../03-design-patterns/03-behavioral/state-pattern.md), [Observer Pattern](../../03-design-patterns/03-behavioral/observer-pattern.md), [Factory Pattern](../../03-design-patterns/01-creational/factory-pattern.md), [Dependency Inversion](../../02-solid-principles/05-dependency-inversion.md).
- HLD counterpart: [HLD Ride Sharing](../../../05-hld-problems/03-hard/ride-sharing.md), which scales this matcher across regions with a geospatial index and a location stream.
- Concurrency & practice: [Concurrency Patterns](../../04-concurrency/concurrency-patterns.md), [Futures & Async Patterns](../../04-concurrency/futures-async-patterns.md), [Design Food Delivery](../02-frequent-problems/14-design-food-delivery.md), [Design Mentorship Platform](18-design-mentorship-platform.md), [LLD Template](../../../07-interview-templates/01-frameworks/02-lld-template.md).
