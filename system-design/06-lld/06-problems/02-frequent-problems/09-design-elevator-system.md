---
module: "System Design / Low-Level Design"
topic: "Design Elevator System"
subtopic: "Directional SCAN/LOOK sweeping, Strategy-based elevator dispatch scoring, starvation aging, and per-elevator locks"
prerequisites: ["../../03-design-patterns/03-behavioral/state-pattern.md", "../../03-design-patterns/03-behavioral/strategy-pattern.md", "../../04-concurrency/concurrency-patterns.md"]
difficulty: "hard"
tags: ["lld", "elevator", "state-machine", "strategy", "scan-algorithm", "concurrency"]
status: "unread"
---

# Design Elevator System

```mermaid
classDiagram
    class ElevatorController {
        -List~Elevator~ elevators
        -SchedulingStrategy strategy
        +requestFloor(int floor, Direction dir) Elevator
        +selectFloor(int elevatorId, int floor)
        +moveStep()
    }
    class Elevator {
        -int elevatorId
        -int currentFloor
        -ElevatorState state
        -Set~int~ destinations
        -RLock lock
        +addDestination(int floor)
        +moveStep()
        +getNextDestination() int
    }
    class SchedulingStrategy {
        <<interface>>
        +assign(FloorRequest req, List~Elevator~ elevators) Elevator
    }
    class SCANStrategy {
        +assign(FloorRequest req, List~Elevator~ elevators) Elevator
        -score(Elevator e, FloorRequest req) int
    }
    class LOOKStrategy {
        +assign(FloorRequest req, List~Elevator~ elevators) Elevator
    }
    ElevatorController *-- Elevator : "manages N cars"
    ElevatorController --> SchedulingStrategy : "delegates dispatch"
    SchedulingStrategy <|.. SCANStrategy
    SchedulingStrategy <|.. LOOKStrategy
```

## 1. The Problem & Intuition

The [State pattern](../../03-design-patterns/03-behavioral/state-pattern.md) is about letting an object's legal actions depend on its phase, and an elevator car is the textbook case: a car that is `MOVING_UP` must behave differently from one in `EMERGENCY`. The new difficulty here is that several cars share one stream of requests, so a dispatch policy (Strategy) sits on top of the per-car state machine.

**Prompt:** Design a multi-elevator control system for a building handling both external hall calls (`floor, UP/DOWN`) and internal cabin selections (`destination floor`), with efficient directional scheduling and step-based simulation.

**Clarifying dialogue:**

- *Scale?* Configurable, e.g. up to 10 elevators and 20–60 floors.
- *Request types?* External hall buttons `(floor, direction)` and internal cabin buttons `(elevator_id, floor)`.
- *Scheduling algorithm?* Implement directional SCAN/LOOK sweep and compare alternatives (FCFS, C-SCAN, aging).
- *Execution model?* Step-based simulation (`move_step()` advances every car one floor per tick); emergency & maintenance modes as follow-ups.

**Scope:** **In scope:** multiple elevators with independent state (`IDLE`, `MOVING_UP`, `MOVING_DOWN`, plus `EMERGENCY`/`MAINTENANCE` extension), external & internal requests, SCAN/LOOK sweep, Strategy dispatch scoring, and per-elevator thread safety. **Out of scope:** real-time motor physics, weight load-cells.

**Why the naive design breaks.** Using a plain FIFO queue makes an elevator bounce erratically between floor 2 -> floor 18 -> floor 3 -> floor 15, multiplying wait times and energy wear. Using one global lock across the whole controller blocks internal cabin button presses on Elevator 1 while Elevator 4 steps floors.

## 2. First-Principles Mechanics

### Core entities and ownership

| Entity | Responsibility & Ownership |
|---|---|
| `ElevatorController` | Public API (`request_floor`, `select_floor`, `move_step`); delegates dispatch to `SchedulingStrategy` |
| `Elevator` | Owns `current_floor`, `state` (`IDLE`, `MOVING_UP`, `MOVING_DOWN`, `EMERGENCY`, `MAINTENANCE`), sorted `destinations`, and per-car `RLock` |
| `FloorRequest` | External hall request `(floor, direction, created_at_tick)` |
| `SchedulingStrategy` | Strategy interface (`assign(request, elevators)`) decoupling dispatch math from `ElevatorController` |
| `SCANStrategy` / `LOOKStrategy` | Concrete dispatchers scoring cars by direction alignment + distance (+ starvation aging) |

### SCAN vs LOOK and dispatch scoring

- **SCAN (elevator algorithm):** sweeps upward serving all destinations above `current_floor` all the way to the top extreme, then reverses down.
- **LOOK (optimized SCAN):** sweeps upward only to the *highest pending request*, then reverses immediately—avoiding empty trips to unused top/bottom floors.

When an external `FloorRequest(floor, dir)` arrives, `SCANStrategy` scores each eligible (non-maintenance, non-emergency) elevator:

1. **Same direction & ahead (`MOVING_UP` and `current <= req.floor`, or `MOVING_DOWN` and `current >= req.floor`):** `score = distance` (cheapest—car passes right by).
2. **`IDLE`:** `score = distance + 1` (slight preference to keep an already-moving aligned car serving in-flight).
3. **Opposite direction / already passed:** `score = distance + 100` (last resort).
4. **Anti-starvation aging:** subtract `max(0, age_ticks - threshold) * boost` so a long-waiting floor request eventually wins highest priority.

```mermaid
stateDiagram-v2
    [*] --> IDLE
    IDLE --> MOVING_UP : "destination above"
    IDLE --> MOVING_DOWN : "destination below"
    MOVING_UP --> MOVING_DOWN : "nothing ahead, stops below"
    MOVING_DOWN --> MOVING_UP : "nothing ahead, stops above"
    MOVING_UP --> IDLE : "queue empty"
    MOVING_DOWN --> IDLE : "queue empty"
    MOVING_UP --> MAINTENANCE : "queue drained, flag set"
    MOVING_DOWN --> MAINTENANCE : "queue drained, flag set"
    IDLE --> EMERGENCY : "alarm"
    MOVING_UP --> EMERGENCY : "alarm"
    MOVING_DOWN --> EMERGENCY : "alarm"
```

The code below implements the `LOOKStrategy` variant; `SCANStrategy` differs only in always travelling to the shaft extremes before reversing, so it is left as an exercise.

### Patterns applied and rejected

- **Strategy (`SchedulingStrategy`):** Swaps SCAN, LOOK, or A/B-tested scoring formulas at runtime without modifying `ElevatorController`.
- **State enum + guarded transitions:** Tracks `IDLE`, `MOVING_UP`, `MOVING_DOWN`, `MAINTENANCE`, `EMERGENCY`; rejected heavy per-state classes because movement is unified step logic.
- **Per-elevator `RLock` (vs global lock):** `add_destination` and `move_step` synchronize only on the target `Elevator`, eliminating global lock contention across cars.

## 3. Worked Numerical / Trace Example

Building: 10 floors, 2 elevators (`E1` at floor `1` IDLE, `E2` at floor `5` IDLE -> moves UP).

| Tick / Event | Action | `E1` Floor / State / Queue | `E2` Floor / State / Queue | Dispatch Decision |
|---|---|---|---|---|
| Init | — | `1 / IDLE / []` | `5 / IDLE / []` | — |
| External `(3, UP)` | `request_floor(3, UP)` | Score `abs(1-3)+1 = 3` | Score `abs(5-3)+1 = 3` (tie -> `E1`) | Assigned to `E1`: `[3]` |
| Internal `(E1, 7)` | `select_floor(1, 7)` | `1 / IDLE / [3, 7]` | `5 / IDLE / []` | Added to `E1` |
| Tick 1 (`move_step`) | Step 1 | `2 / MOVING_UP / [3, 7]` | `5 / IDLE / []` | `E1` moves `1 -> 2` |
| Tick 2 (`move_step`) | Step 2 | `3 / MOVING_UP / [7]` | `5 / IDLE / []` | `E1` serves `3`, continues UP |
| Ticks 3–6 | 4 steps | `7 / IDLE / []` | `5 / IDLE / []` | `E1` arrives `7`, queue empty -> `IDLE` |
| External `(9, DOWN)` | `request_floor(9, DOWN)` | Score `abs(7-9)+1 = 3` | Score `abs(5-9)+1 = 5` | Assigned to `E1` (closer) |

## 4. Minimal Code / Schema / Execution Pattern

```python
from __future__ import annotations

import threading
from dataclasses import dataclass, field
from enum import Enum
from typing import Dict, List, Optional, Protocol, Set


class Direction(Enum):
    UP = "UP"
    DOWN = "DOWN"


class ElevatorState(Enum):
    IDLE = "IDLE"
    MOVING_UP = "MOVING_UP"
    MOVING_DOWN = "MOVING_DOWN"
    MAINTENANCE = "MAINTENANCE"
    EMERGENCY = "EMERGENCY"


@dataclass(frozen=True)
class FloorRequest:
    floor: int
    direction: Direction
    created_tick: int = 0


class Elevator:
    def __init__(self, elevator_id: int, current_floor: int = 1, max_floor: int = 20) -> None:
        self.elevator_id = elevator_id
        self.current_floor = current_floor
        self.max_floor = max_floor
        self.state = ElevatorState.IDLE
        self.destinations: Set[int] = set()
        self.maintenance_pending = False
        self.lock = threading.RLock()

    def snapshot(self) -> tuple[int, ElevatorState, bool]:
        with self.lock:
            return self.current_floor, self.state, self.maintenance_pending

    def add_destination(self, floor: int) -> None:
        if not (0 <= floor <= self.max_floor):
            raise ValueError(f"Floor {floor} out of bounds")
        with self.lock:
            if self.state in (ElevatorState.EMERGENCY, ElevatorState.MAINTENANCE):
                return
            self.destinations.add(floor)
            if self.state == ElevatorState.IDLE:
                if floor > self.current_floor:
                    self.state = ElevatorState.MOVING_UP
                elif floor < self.current_floor:
                    self.state = ElevatorState.MOVING_DOWN

    def get_next_destination(self) -> Optional[int]:
        if not self.destinations:
            return None
        if self.state in (ElevatorState.MOVING_UP, ElevatorState.IDLE):
            above = [d for d in self.destinations if d >= self.current_floor]
            return min(above) if above else max(self.destinations)
        below = [d for d in self.destinations if d <= self.current_floor]
        return max(below) if below else min(self.destinations)

    def move_step(self) -> None:
        with self.lock:
            if self.state == ElevatorState.MAINTENANCE:
                return
            if not self.destinations:
                self.state = ElevatorState.IDLE if self.state != ElevatorState.EMERGENCY else ElevatorState.EMERGENCY
                return

            next_dest = self.get_next_destination()
            assert next_dest is not None
            if self.current_floor < next_dest:
                self.current_floor += 1
                if self.state != ElevatorState.EMERGENCY:
                    self.state = ElevatorState.MOVING_UP
            elif self.current_floor > next_dest:
                self.current_floor -= 1
                if self.state != ElevatorState.EMERGENCY:
                    self.state = ElevatorState.MOVING_DOWN

            if self.current_floor == next_dest:
                self.destinations.discard(next_dest)
                if self.state == ElevatorState.EMERGENCY:
                    return
                if not self.destinations:
                    self.state = ElevatorState.MAINTENANCE if self.maintenance_pending else ElevatorState.IDLE
                elif min(self.destinations) > self.current_floor:
                    self.state = ElevatorState.MOVING_UP
                elif max(self.destinations) < self.current_floor:
                    self.state = ElevatorState.MOVING_DOWN

    def trigger_emergency(self, safe_floor: int = 0) -> None:
        with self.lock:
            self.state = ElevatorState.EMERGENCY
            self.destinations = {safe_floor}


class SchedulingStrategy(Protocol):
    def assign(self, req: FloorRequest, elevators: List[Elevator], current_tick: int = 0) -> Elevator: ...


class LOOKStrategy:
    """Directional sweep with starvation aging; reverses immediately when ahead queue empties."""

    def __init__(self, starvation_threshold: int = 20) -> None:
        self.starvation_threshold = starvation_threshold

    def _score(self, elevator: Elevator, req: FloorRequest, current_tick: int) -> float:
        floor, state, maint = elevator.snapshot()
        if maint or state in (ElevatorState.MAINTENANCE, ElevatorState.EMERGENCY):
            return float("inf")
        dist = abs(floor - req.floor)
        if state == ElevatorState.MOVING_UP and req.direction == Direction.UP and floor <= req.floor:
            base = dist
        elif state == ElevatorState.MOVING_DOWN and req.direction == Direction.DOWN and floor >= req.floor:
            base = dist
        elif state == ElevatorState.IDLE:
            base = dist + 1
        else:
            base = dist + 100
        age = max(0, current_tick - req.created_tick)
        urgency = max(0, age - self.starvation_threshold) * 10
        return base - urgency

    def assign(self, req: FloorRequest, elevators: List[Elevator], current_tick: int = 0) -> Elevator:
        eligible = [e for e in elevators if self._score(e, req, current_tick) < float("inf")]
        if not eligible:
            raise RuntimeError("No available elevators")
        return min(eligible, key=lambda e: self._score(e, req, current_tick))


class ElevatorController:
    def __init__(self, num_elevators: int, max_floor: int = 20, strategy: Optional[SchedulingStrategy] = None) -> None:
        self.elevators = [Elevator(i, current_floor=1, max_floor=max_floor) for i in range(num_elevators)]
        self.strategy: SchedulingStrategy = strategy or LOOKStrategy()
        self.tick = 0

    def request_floor(self, floor: int, direction: Direction) -> Elevator:
        req = FloorRequest(floor=floor, direction=direction, created_tick=self.tick)
        chosen = self.strategy.assign(req, self.elevators, self.tick)
        chosen.add_destination(floor)
        return chosen

    def select_floor(self, elevator_id: int, floor: int) -> None:
        self.elevators[elevator_id].add_destination(floor)

    def move_step(self) -> None:
        self.tick += 1
        for e in self.elevators:
            e.move_step()

    def status(self) -> Dict[int, tuple[int, str]]:
        return {e.elevator_id: (e.current_floor, e.state.value) for e in self.elevators}
```

## 5. Failure Modes, Tradeoffs & Production Reality

| Failure Mode | Symptom | Root Cause | Fix |
|---|---|---|---|
| Erratic elevator bouncing | Car reverses mid-shaft after every new hall press | Using a naive FIFO queue instead of directional sorted destinations | Maintain directional LOOK/SCAN sweep over a sorted destination set |
| Floor starvation | Top-floor caller waits minutes during heavy mid-floor traffic | Continuous opposite-direction or closer requests win every dispatch | Apply age-based urgency boost past `starvation_threshold` (or C-SCAN) |
| Duplicate dispatch | Two elevators arrive for the exact same hall press | Calling `assign` concurrently without marking request assigned | Dispatch through `assign` once and track pending external requests |
| Global lock bottleneck | All 10 elevators stall while 1 updates | Synchronizing on `ElevatorController` instead of per-car locks | Lock each `Elevator` individually; read lightweight snapshots in `assign` |
| Stale score between `assign` and `add_destination` | Car chosen as nearest is already past the floor by the time the stop is queued | `assign()` reads a snapshot, then another thread (or the next tick) moves the car before `add_destination` runs | Accept it (the stop is served on the next sweep) or re-validate inside the car's lock and retry once |
| Emergency deadlock | Cars keep accepting new hall requests during fire alarm | Missing `EMERGENCY` guard in `add_destination` & `assign` | Reject normal requests in `EMERGENCY` and clear queue to ground floor `0` |

**What breaks first in practice:** **directional starvation** during morning/evening rush peaks (e.g., lobby-to-top traffic starving intermediate floors) and **inconsistent state snapshots** if `assign()` reads an elevator's `current_floor` and `state` unsynchronized mid-step.

## 6. Interview Angles

**[Easy] Why SCAN/LOOK instead of a FIFO queue, and how do internal vs external requests differ?**
FIFO causes erratic up-and-down thrashing across the shaft. SCAN/LOOK groups stops along the current sweep direction before reversing, cutting average travel distance sharply. External requests come from a hall `(floor, UP/DOWN)` and go through `SchedulingStrategy` to pick the best car; internal requests come from inside a specific car (`elevator_id, floor`) and enter that car's destination set directly.
**Cross-questions to expect:** How does LOOK improve on SCAN? Why use step-based `move_step()` in an interview?
**Trap:** Storing internal and external destinations in two uncoordinated queues without directional sweep ordering.

**[Medium] Walk through the dispatch scoring formula, thread safety, and emergency/maintenance modes.**
`LOOKStrategy` scores each elevator: aligned & ahead = `distance`, `IDLE` = `distance + 1`, wrong direction = `distance + 100`, subtracting an age bonus to prevent starvation. Thread safety uses a dedicated `RLock` per `Elevator` (`snapshot()`, `add_destination()`, `move_step()`) rather than a global controller lock. Maintenance sets a pending flag so the car drains current passengers before parking (`MAINTENANCE`); emergency clears queues, switches to `EMERGENCY`, rejects external calls, and routes all cars to floor `0`.
**Cross-questions to expect:** What happens when an elevator arrives at a floor and has pending destinations both above and below?
**Trap:** Reversing direction when there is still a pending stop ahead in the current travel direction.

**[Hard] A 60-floor tower wants to A/B test scheduling algorithms live, measure wait-time impact, and roll back in < 1 minute if top floors starve.**
Inject `SchedulingStrategy` via an atomic reference (`AtomicReference` / thread-safe swap) behind a config flag so `ElevatorController` switches dispatchers mid-flight without restarting cars (existing `Elevator.destinations` stay intact because state lives in `Elevator`, not the strategy). Gate the rollout on **P99 hall wait time** and **max single-request age** (specifically segmented by upper/lower floor bands, since mean wait time can look great while top floors starve!). Pair an automated circuit-breaker kill switch: if upper-zone P99 wait exceeds SLA (e.g., > 45 s for 2 consecutive 30 s windows), revert the strategy pointer immediately to the baseline `LOOKStrategy` in sub-second latency.
**Cross-questions to expect:** How do you partition elevators cleanly in a 60-floor tower (sky-lobby / express zoning)? How do you avoid thrashing passengers mid-ride on rollback?
**Trap:** Evaluating A/B experiments only on *average* wait time, completely missing P99 starvation on floors 50–60.

## 7. Takeaways & Connections

- Sweep directionally (**LOOK/SCAN**) over sorted destinations rather than bouncing on FIFO.
- Isolate dispatch heuristics behind **`SchedulingStrategy`** so SCAN, LOOK, aging, and A/B-tested algorithms swap without touching `Elevator`.
- Lock **per elevator** (`snapshot()` + `add_destination()` + `move_step()`) rather than locking the entire building controller.
- Extension follow-ups to be ready for: express and sky-lobby zoning, destination dispatch (passengers enter the target floor in the lobby so the controller can batch riders), and weight-limit rejection of new stops.
- Related patterns: [State Pattern](../../03-design-patterns/03-behavioral/state-pattern.md), [Strategy Pattern](../../03-design-patterns/03-behavioral/strategy-pattern.md), [Concurrency Patterns](../../04-concurrency/concurrency-patterns.md), [Producer-Consumer](../../04-concurrency/producer-consumer.md).
- SOLID & method: [Single Responsibility](../../02-solid-principles/01-single-responsibility.md), [Open/Closed](../../02-solid-principles/02-open-closed.md), [LLD Template](../../../07-interview-templates/01-frameworks/02-lld-template.md).
- Practice next: [Design Locker Service](15-design-locker-service.md), [Design Download Manager](../04-advanced-niche/32-design-download-manager.md).
