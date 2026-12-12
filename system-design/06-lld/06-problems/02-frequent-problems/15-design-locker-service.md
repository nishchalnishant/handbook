---
module: "System Design / Low-Level Design"
topic: "Design Locker Service"
subtopic: "Best-fit O(1) size allocation, collision-free PINs, 3-day expiry sweeps, and geohash lookup"
prerequisites: ["../../03-design-patterns/03-behavioral/strategy-pattern.md", "../../04-concurrency/concurrency-patterns.md"]
difficulty: "intermediate"
tags: ["06-lld", "lld", "locker-service", "strategy", "geohash", "concurrency"]
status: "unread"
---

# Design Locker Service

```mermaid
flowchart LR
    Courier["Courier / Delivery Event"] --> LS["LockerService"]
    LS -->|"geo lookup"| Geo["LockerStationIndex (Geohash + Haversine)"]
    LS -->|"best-fit O(1)"| Strat["BestFitStrategy"]
    Strat -->|"pops S/M/L queue"| Station["LockerStation (Per-Size Deques)"]
    Station -->|"locks & assigns"| Locker["Locker (AVAILABLE -> OCCUPIED)"]
    LS -->|"generates 6-digit PIN"| Pin["PINGenerator (CSPRNG)"]
    LS -->|"fires PackageAssigned"| Obs["NotificationObserver"]
```

## 1. The Problem & Intuition

**Prompt:** Design an Amazon Hub / Locker service where couriers deposit packages into appropriately sized lockers at a station, customers receive a 6-digit PIN to retrieve their package, and unclaimed packages expire after 3 days so lockers return to service.

### Clarifying Questions & Scope

- **Sizes:** *"Which locker and package sizes do we support?"* `SMALL`, `MEDIUM`, `LARGE` (optionally `XL`). A package fits in its exact size or any larger size.
- **Retrieval credential:** *"How does a customer open the locker?"* A unique 6-digit PIN that is invalidated immediately upon retrieval or expiry.
- **Capacity per locker:** One package per locker.
- **Hold TTL:** 3 days (72 hours); expired packages trigger a return-to-sender flow and release the locker.
- **Geo-search:** Cover nearest-station lookup via geohash + Haversine in deep dive.

**In scope:** Best-fit locker assignment, $O(1)$ free-slot lookup, collision-safe 6-digit PIN generation, package retrieval, 3-day expiry sweep, thread-safe locker allocation, geohash station search. **Out of scope:** Physical solenoid door hardware integration, payment/refund settlement.

### The Core Naive Bug

First-fit scanning (`for locker in station.lockers: if locker.fits(pkg)`) fails in two ways: (1) it can drop a `SMALL` package into a `LARGE` locker even when `SMALL` lockers are free, starving large deliveries later; and (2) checking `locker.is_available()` and then calling `locker.assign(pkg)` without a lock allows two concurrent couriers to deposit packages into the exact same locker.

## 2. First-Principles Mechanics

### Core Entities & Ownership

| Entity | Responsibility | Key Fields / Invariants |
|---|---|---|
| `LockerSize` | Ordered enum (`SMALL=1`, `MEDIUM=2`, `LARGE=3`) | Natural size ordering enables `BestFitStrategy` |
| `Locker` | Physical slot (`id`, `size`, `status`, `current_package`) | Protected by `threading.Lock` (or DB CAS) so two couriers cannot claim it simultaneously |
| `LockerStation` | Physical hub at `(lat, lng)` owning per-size `deque`s of free lockers | `available[size]` gives $O(1)$ pop/return per tier instead of scanning $N$ lockers |
| `Package` | Delivery item (`tracking_id`, `size`) | Immutable once dispatched |
| `LockerAssignment` | Active reservation (`pin`, `locker`, `package`, `assigned_at`, `expires_at`, `retrieved`) | Links PIN to locker and 3-day TTL |
| `PINGenerator` | Produces collision-free 6-digit codes via `secrets.randbelow` | Checks active `assignments` map before issuing |
| `LockerAssignmentStrategy` | Strategy interface choosing the optimal locker | `BestFitStrategy` tries `[required_size, ..., LARGE]` in ascending order |
| `LockerStationIndex` | Geospatial index mapping geohash prefixes to stations | Filters candidate cells + neighbors, then sorts by Haversine |
| `LockerService` | Orchestrates assignment, retrieval, expiry sweeping, and observer notifications | Owns `stations`, `assignments_by_pin`, and `observers` |

### Patterns Justified vs. Rejected

- **Strategy (`LockerAssignmentStrategy`):** Justified because allocation rules vary (`BestFitStrategy` preserves large lockers; `PreferLowestRowStrategy` for accessibility) without touching `LockerService`.
- **Observer (`PackageAssignedEvent`):** Justified so SMS/email PIN delivery happens outside the critical lock path.
- **Factory / Subclass Inheritance for Locker Sizes (Rejected):** Creating `SmallLocker`, `MediumLocker`, and `LargeLocker` subclasses adds class proliferation when behavior is identical and only `LockerSize` differs; a single `Locker` class parameterized by `LockerSize(IntEnum)` is cleaner.

## 3. Worked Numerical / Trace Example

Station `S1` starts with `[L_S1 (SMALL), L_M1 (MEDIUM), L_L1 (LARGE)]`, indexed in per-size deques.

| Step | Operation | Queue State Before | Strategy / Validation | Queue State After | Result |
|---|---|---|---|---|---|
| 1 | `assign_locker(P1: MEDIUM, "S1")` | `S:[L_S1], M:[L_M1], L:[L_L1]` | Checks `M` first $\rightarrow$ pops `L_M1`; generates PIN `"482910"`, `expires = t0 + 3d` | `S:[L_S1], M:[], L:[L_L1]` | Assigned `L_M1`, PIN `"482910"` |
| 2 | `assign_locker(P2: MEDIUM, "S1")` | `S:[L_S1], M:[], L:[L_L1]` | `M` empty $\rightarrow$ spills up to `L` $\rightarrow$ pops `L_L1`; PIN `"109482"` | `S:[L_S1], M:[], L:[]` | Assigned `L_L1` (best remaining fit) |
| 3 | `assign_locker(P3: LARGE, "S1")` | `S:[L_S1], M:[], L:[]` | `L` empty $\rightarrow$ no larger tier | `S:[L_S1], M:[], L:[]` | Returns `None` gracefully |
| 4 | `retrieve_package("482910")` | `M:[]` | Valid PIN, `not retrieved`, `now <= expires_at`; releases `L_M1` back to `M` | `S:[L_S1], M:[L_M1], L:[]` | Returns `P1`; PIN invalidated |
| 5 | Clock advances `+4 days`; `expire_stale_assignments()` | `L:[]` | Finds `"109482"` expired; releases `L_L1` to `L`, triggers return flow | `S:[L_S1], M:[L_M1], L:[L_L1]` | `L_L1` freed; PIN `"109482"` purged |

## 4. Minimal Code / Config / Execution Pattern

```python
from __future__ import annotations

from abc import ABC, abstractmethod
from collections import deque
from dataclasses import dataclass
from datetime import datetime, timedelta, timezone
from enum import Enum, IntEnum
import math
import secrets
import threading
from typing import Callable, Deque, Dict, List, Optional


class LockerSize(IntEnum):
    SMALL = 1
    MEDIUM = 2
    LARGE = 3


class LockerStatus(Enum):
    AVAILABLE = "AVAILABLE"
    OCCUPIED = "OCCUPIED"


@dataclass(frozen=True)
class Package:
    tracking_id: str
    size: LockerSize


class Locker:
    def __init__(self, locker_id: str, size: LockerSize) -> None:
        self.locker_id = locker_id
        self.size = size
        self.status = LockerStatus.AVAILABLE
        self.current_package: Optional[Package] = None
        self._lock = threading.Lock()

    def try_assign(self, pkg: Package) -> bool:
        with self._lock:
            if self.status != LockerStatus.AVAILABLE or self.size < pkg.size:
                return False
            self.current_package = pkg
            self.status = LockerStatus.OCCUPIED
            return True

    def release(self) -> Optional[Package]:
        with self._lock:
            pkg = self.current_package
            self.current_package = None
            self.status = LockerStatus.AVAILABLE
            return pkg


class LockerStation:
    def __init__(self, station_id: str, lat: float, lon: float) -> None:
        self.station_id = station_id
        self.lat = lat
        self.lon = lon
        self._lock = threading.Lock()
        self._available: Dict[LockerSize, Deque[Locker]] = {s: deque() for s in LockerSize}

    def add_locker(self, locker: Locker) -> None:
        with self._lock:
            if locker.status == LockerStatus.AVAILABLE:
                self._available[locker.size].append(locker)

    def pop_available(self, size: LockerSize) -> Optional[Locker]:
        with self._lock:
            q = self._available[size]
            return q.popleft() if q else None

    def return_locker(self, locker: Locker) -> None:
        locker.release()
        with self._lock:
            self._available[locker.size].append(locker)


class LockerAssignmentStrategy(ABC):
    @abstractmethod
    def allocate(self, station: LockerStation, pkg: Package) -> Optional[Locker]:
        pass


class BestFitStrategy(LockerAssignmentStrategy):
    def allocate(self, station: LockerStation, pkg: Package) -> Optional[Locker]:
        for size in LockerSize:
            if size < pkg.size:
                continue
            locker = station.pop_available(size)
            if locker is None:
                continue
            if locker.try_assign(pkg):
                return locker
            station.add_locker(locker)  # never leak a popped locker
        return None


@dataclass
class LockerAssignment:
    pin: str
    station_id: str
    locker: Locker
    package: Package
    assigned_at: datetime
    expires_at: datetime
    retrieved: bool = False


class PINGenerator:
    def generate(self, active_pins: Dict[str, LockerAssignment]) -> str:
        for _ in range(20):
            pin = f"{secrets.randbelow(1_000_000):06d}"
            if pin not in active_pins:
                return pin
        raise RuntimeError("Unable to generate unique 6-digit PIN")


def haversine_km(lat1: float, lon1: float, lat2: float, lon2: float) -> float:
    r = 6371.0
    dlat = math.radians(lat2 - lat1)
    dlon = math.radians(lon2 - lon1)
    a = (
        math.sin(dlat / 2) ** 2
        + math.cos(math.radians(lat1)) * math.cos(math.radians(lat2)) * math.sin(dlon / 2) ** 2
    )
    return r * 2 * math.asin(math.sqrt(a))


def encode_geohash(lat: float, lon: float, precision: int = 5) -> str:
    base32 = "0123456789bcdefghjkmnpqrstuvwxyz"
    lat_rng, lon_rng = [-90.0, 90.0], [-180.0, 180.0]
    bits, bit, ch, even = [], 0, 0, True
    while len(bits) < precision:
        mid = (lon_rng[0] + lon_rng[1]) / 2 if even else (lat_rng[0] + lat_rng[1]) / 2
        val = lon if even else lat
        rng = lon_rng if even else lat_rng
        if val >= mid:
            ch = (ch << 1) | 1
            rng[0] = mid
        else:
            ch = ch << 1
            rng[1] = mid
        even = not even
        bit += 1
        if bit == 5:
            bits.append(base32[ch])
            bit = 0
            ch = 0
    return "".join(bits)


class LockerStationIndex:
    def __init__(self, precision: int = 4) -> None:
        self._precision = precision
        self._buckets: Dict[str, List[LockerStation]] = {}
        self._all: List[LockerStation] = []

    def add_station(self, station: LockerStation) -> None:
        self._all.append(station)
        gh = encode_geohash(station.lat, station.lon, self._precision)
        self._buckets.setdefault(gh, []).append(station)

    def find_nearest(self, lat: float, lon: float, k: int = 3) -> List[LockerStation]:
        gh = encode_geohash(lat, lon, self._precision)
        candidates = list(self._buckets.get(gh, []))
        # Sparse cell: fall back to the full list. Production would also scan the
        # 8 neighbouring cells before falling back (see Failure Modes).
        if len(candidates) < k:
            candidates = list(self._all)
        candidates.sort(key=lambda s: haversine_km(lat, lon, s.lat, s.lon))
        return candidates[:k]


class LockerService:
    def __init__(
        self,
        strategy: Optional[LockerAssignmentStrategy] = None,
        hold_days: int = 3,
        clock: Callable[[], datetime] = lambda: datetime.now(timezone.utc),
    ) -> None:
        self._stations: Dict[str, LockerStation] = {}
        self._index = LockerStationIndex()
        self._assignments: Dict[str, LockerAssignment] = {}
        self._strategy = strategy or BestFitStrategy()
        self._pin_gen = PINGenerator()
        self._hold_days = hold_days
        self._clock = clock
        self._lock = threading.Lock()

    def register_station(self, station: LockerStation) -> None:
        self._stations[station.station_id] = station
        self._index.add_station(station)

    def find_nearest_stations(self, lat: float, lon: float, k: int = 3) -> List[LockerStation]:
        return self._index.find_nearest(lat, lon, k)

    def assign_locker(self, pkg: Package, station_id: str) -> Optional[LockerAssignment]:
        station = self._stations.get(station_id)
        if station is None:
            return None
        locker = self._strategy.allocate(station, pkg)
        if locker is None:
            return None
        now = self._clock()
        with self._lock:
            pin = self._pin_gen.generate(self._assignments)
            assignment = LockerAssignment(
                pin=pin,
                station_id=station_id,
                locker=locker,
                package=pkg,
                assigned_at=now,
                expires_at=now + timedelta(days=self._hold_days),
            )
            self._assignments[pin] = assignment
            return assignment

    def retrieve_package(self, pin: str) -> Package:
        now = self._clock()
        with self._lock:
            assignment = self._assignments.get(pin)
            if assignment is None or assignment.retrieved:
                raise KeyError("Invalid or already-used PIN")
            del self._assignments[pin]
            expired = now > assignment.expires_at
            assignment.retrieved = not expired
            pkg = assignment.package
        if expired:
            # Free the slot now; the package goes through return-to-sender.
            self._stations[assignment.station_id].return_locker(assignment.locker)
            raise TimeoutError("PIN has expired")
        self._stations[assignment.station_id].return_locker(assignment.locker)
        return pkg

    def expire_stale_assignments(self) -> int:
        now = self._clock()
        expired: List[LockerAssignment] = []
        with self._lock:
            stale_pins = [
                pin
                for pin, a in self._assignments.items()
                if not a.retrieved and now > a.expires_at
            ]
            for pin in stale_pins:
                a = self._assignments.pop(pin)
                expired.append(a)
        for a in expired:
            self._stations[a.station_id].return_locker(a.locker)
        return len(expired)


if __name__ == "__main__":
    fake_now = [datetime(2026, 6, 1, 10, 0, tzinfo=timezone.utc)]
    svc = LockerService(clock=lambda: fake_now[0])
    st = LockerStation("S1", 12.9716, 77.5946)
    st.add_locker(Locker("L_S1", LockerSize.SMALL))
    st.add_locker(Locker("L_M1", LockerSize.MEDIUM))
    st.add_locker(Locker("L_L1", LockerSize.LARGE))
    svc.register_station(st)

    a1 = svc.assign_locker(Package("TRK1", LockerSize.MEDIUM), "S1")
    assert a1 is not None and a1.locker.locker_id == "L_M1"
    a2 = svc.assign_locker(Package("TRK2", LockerSize.MEDIUM), "S1")
    assert a2 is not None and a2.locker.locker_id == "L_L1"  # spills up to LARGE
    assert svc.assign_locker(Package("TRK3", LockerSize.LARGE), "S1") is None

    pkg1 = svc.retrieve_package(a1.pin)
    assert pkg1.tracking_id == "TRK1"

    fake_now[0] += timedelta(days=4)
    assert svc.expire_stale_assignments() == 1
    a4 = svc.assign_locker(Package("TRK4", LockerSize.LARGE), "S1")
    assert a4 is not None and a4.locker.locker_id == "L_L1"
    print("Locker service smoke test passed.")
```

## 5. Failure Modes, Tradeoffs & Production Reality

| Failure Mode | Symptom | Root Cause | Fix |
|---|---|---|---|
| Putting small boxes in large lockers | `LARGE` packages fail despite empty `SMALL` slots | First-fit scan instead of smallest-fit | Use `BestFitStrategy` ordered `SMALL -> MEDIUM -> LARGE` |
| Two couriers claim same locker | Physical door collision or overwritten `current_package` | Unsynchronized `is_available()` check-then-assign | Pop from locked per-size deque + per-locker lock / DB CAS (`WHERE status='AVAILABLE'`) |
| $O(N)$ locker scan at busy hubs | Latency degrades at stations with 500+ doors | Iterating `station.lockers` linearly on every drop | Partition free lockers in per-size `deque`s for $O(1)$ pop/return |
| PIN guessing / brute-force | Attacker tries `000000..999999` on kiosk | No attempt throttling or shared global PIN namespace | Scope PINs per `station_id`, enforce 5-attempt lockout, or use 8-char alphanumeric / QR token |
| Boundary cell miss in geohash | Nearby station 100 m away across a geohash edge is skipped | Querying only exact geohash cell | Always query center cell + its 8 neighbor cells before Haversine ranking |

**What breaks first in practice:** Brute-force / expired-slot leakage and geohash boundary edges. A 6-digit numeric PIN has only $10^6$ combinations, so kiosks must rate-limit failed entries and scope PINs per station (or require phone last-4 + PIN), while background expiry jobs must run idempotently so an already-retrieved locker is never accidentally re-opened for return-to-sender.

## 6. Interview Angles

**[Easy] Why assign the smallest fitting locker instead of any available locker, and why use an Enum over `SmallLocker`/`LargeLocker` subclasses?**
Best-fit preserves scarce `LARGE` lockers for large packages that cannot fit anywhere else, maximizing station utilization. A `LockerSize` enum avoids empty subclass hierarchies (`SmallLocker`, `MediumLocker`) because every locker shares identical open/close/assign behavior—only its size attribute differs.
**Cross-questions to expect:** What happens when `MEDIUM` lockers are full and a `MEDIUM` package arrives? (Spill up to `LARGE`.)
**Trap:** Refusing a `SMALL` package when `SMALL` is full even though `MEDIUM`/`LARGE` lockers sit empty.

**[Medium] How do you achieve $O(1)$ locker lookup and prevent two couriers from claiming the same locker?**
Maintain a `Map<LockerSize, Deque<Locker>>` per `LockerStation` so finding the next free locker for a tier is an $O(1)$ queue pop rather than an $O(N)$ scan. Guard the pop/assign in-memory with a lock, and in a distributed backend execute an atomic DB CAS (`UPDATE lockers SET status='OCCUPIED' WHERE id=? AND status='AVAILABLE'`); if `rows_affected == 0`, pop another locker.
**Cross-questions to expect:** How do you avoid PIN collisions? How does geohash nearest-station search work across cell boundaries?
**Trap:** Querying only the exact geohash cell without checking the 8 neighboring cells—a station 50 meters away across a grid line will be missed.

**[Hard] Three internal teams (returns, grocery with 2-hour chilled TTL, pharmacy with ID-verification) want to build on your locker platform. Design the extension boundary without forking the core service.**
Keep the core `LockerService` strictly responsible for **physical slot inventory, atomic slot reservation/release, and access-token verification**—never let tenant-specific business rules (refunds, cold-chain sensors, prescriptions) leak into core entities. Expose a versioned platform API (`/v1/reservations`) accepting a `TenantPolicy` / strategy configuration (`size_requirements`, `hold_ttl_seconds`, `auth_mode` such as PIN vs OTP+ID, `attribute_constraints` like `REFRIGERATED`) plus webhook/event callbacks (`ReservationExpired`, `PackageRetrieved`) so each team implements its own downstream workflow externally.
**Cross-questions to expect:** How do you prevent a tenant from starving shared lockers with 30-day holds? How do you evolve `/v1/reservations` to `/v2` cleanly?
**Trap:** Adding `if tenant == "GROCERY"` branches inside `LockerService.assign_locker()` or `expire_stale_assignments()`.

## 7. Takeaways & Connections

- **Allocation invariant:** Best-fit over `SMALL -> MEDIUM -> LARGE` backed by per-size `deque`s gives $O(1)$ assignment without wasting large compartments.
- **Concurrency & expiry:** Guard physical slot claims atomically (lock or DB CAS) and run idempotent TTL sweeps to reclaim 3-day-old lockers.
- **Geospatial scaling:** Encode station coordinates into geohash buckets + 8 neighbors, then rank candidates by exact Haversine distance.
- SOLID: [Open/Closed](../../02-solid-principles/02-open-closed.md) is why new allocation rules arrive as strategies, and [Single Responsibility](../../02-solid-principles/01-single-responsibility.md) keeps PIN generation out of `LockerService`.
- Patterns & concurrency: [Strategy Pattern](../../03-design-patterns/03-behavioral/strategy-pattern.md), [Observer Pattern](../../03-design-patterns/03-behavioral/observer-pattern.md), [Factory Pattern](../../03-design-patterns/01-creational/factory-pattern.md), [Concurrency Patterns](../../04-concurrency/concurrency-patterns.md).
- Companion lessons & problems: [API Design for LLD](../../05-architecture-and-data/02-api-design-for-lld.md), [Design Elevator System](09-design-elevator-system.md), [Design Hotel Management](11-design-hotel-management.md), [LLD Template](../../../07-interview-templates/01-frameworks/02-lld-template.md).
