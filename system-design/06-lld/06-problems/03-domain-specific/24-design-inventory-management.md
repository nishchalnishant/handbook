---
module: "System Design / Low-Level Design"
topic: "Design an Inventory Management System"
subtopic: "Per-warehouse available vs reserved stock, optimistic CAS versioning, TTL reservation expiry, multi-warehouse rollback, and low-stock Observer"
prerequisites: ["../../03-design-patterns/03-behavioral/observer-pattern.md", "../../03-design-patterns/03-behavioral/strategy-pattern.md", "../../04-concurrency/concurrency-patterns.md"]
difficulty: "intermediate"
tags: ["06-lld", "lld", "inventory-management", "observer", "strategy", "concurrency", "optimistic-locking"]
status: "unread"
---

# Design an Inventory Management System

```mermaid
classDiagram
    class InventoryService {
        -inventory_repo: InventoryRepository
        -reservations: dict~str, Reservation~
        -movements: list~StockMovement~
        -observers: list~StockAlertObserver~
        +reserve(product_id, warehouse_id, order_id, qty, ttl_sec) Reservation
        +confirm_reservation(reservation_id) None
        +release_reservation(reservation_id) None
        +reserve_across_warehouses(product_id, order_id, qty) list~Reservation~
        +expire_stale_reservations(now_utc) int
    }
    class InventoryItem {
        +product_id: str
        +warehouse_id: str
        +available_qty: int
        +reserved_qty: int
        +version: int
        +total_qty() int
    }
    class Reservation {
        +reservation_id: str
        +quantity: int
        +expires_at: datetime
        +status: ReservationStatus
    }
    class StockMovement {
        +movement_id: str
        +delta: int
        +reason: str
        +timestamp_utc: datetime
    }
    class StockAlertObserver {
        <<interface>>
        +on_low_stock(product_id, warehouse_id, available, threshold) None
    }
    InventoryService "1" *-- "0..*" InventoryItem
    InventoryService "1" o-- "0..*" Reservation
    InventoryService "1" *-- "0..*" StockMovement
    InventoryService o-- StockAlertObserver : "alerts"
```

## 1. The Problem & Intuition

This lesson applies the [Observer Pattern](../../03-design-patterns/03-behavioral/observer-pattern.md) for low-stock alerts and the optimistic-locking ideas from [Concurrency Patterns](../../04-concurrency/concurrency-patterns.md). Asked at Amazon, Walmart, and Shopify. Design an inventory management system that tracks `available` vs `reserved` stock per product per warehouse, handles concurrent reservations without overselling (via optimistic CAS versioning), expires stale checkout holds by TTL, splits fulfillment across multiple warehouses with rollback, logs an audit trail of stock movements, and fires low-stock alerts.

**Clarifying Q&A and scope:**

- *Per-warehouse or global stock?* Per `(product_id, warehouse_id)`, with an optional multi-warehouse split helper.
- *Reserve vs deduct?* `reserve` places a time-bounded soft hold (`available -= qty`, `reserved += qty`); `confirm` permanently deducts (`reserved -= qty`); `release` returns held units back to `available`.
- *Concurrency model?* Prevent overselling the last unit under concurrent checkouts using optimistic Compare-And-Swap (`version` check + retry).
- *Alerts & audit?* Notify `StockAlertObserver`s whenever `available_qty < low_stock_threshold`, and append an immutable `StockMovement` record on every change.
- *Out of scope:* Supplier ERP/EDI integrations and perishable batch-expiry tracking.

**Why naive designs break.** Tracking only a single `quantity` integer cannot separate units sitting in unpaid checkouts from genuinely purchasable stock. Reading `available >= qty` in memory and writing `available -= qty` without a version CAS (or row lock) allows two concurrent shoppers to both reserve the last item (**overselling**). And multi-warehouse splits without rollback leak partial holds whenever warehouse #2 falls short.

## 2. First-Principles Mechanics

### Core entities and ownership

| Entity | Classification | Responsibility & Ownership |
|---|---|---|
| `Product` | Entity | SKU metadata and `low_stock_threshold` |
| `InventoryItem` | Entity | Per-`(product_id, warehouse_id)` `available_qty`, `reserved_qty`, and monotonic `version` |
| `Reservation` | Entity | Soft hold (`product_id`, `warehouse_id`, `order_id`, `quantity`, `expires_at`, `ReservationStatus`) |
| `StockMovement` | Value Object | Immutable audit entry (`product_id`, `warehouse_id`, `delta`, `reason`, `timestamp_utc`) |
| `InventoryRepository` | Store | Performs atomic `cas_update(product_id, warehouse_id, expected_version, avail_delta, res_delta)` |
| `StockAlertObserver` | Interface | Notified when `available_qty < low_stock_threshold` |
| `InventoryService` | Facade / Service | Runs CAS retry loops, reservation lifecycle, TTL expiry, and multi-warehouse rollback |

### Optimistic CAS locking & GoF patterns

In SQL, `cas_update` maps directly to:

```sql
UPDATE inventory
SET available_qty = available_qty + :avail_delta,
    reserved_qty  = reserved_qty  + :res_delta,
    version       = version + 1
WHERE product_id = :pid AND warehouse_id = :wid AND version = :expected_version
  AND available_qty + :avail_delta >= 0;
```

- **Optimistic CAS vs Pessimistic (`SELECT ... FOR UPDATE`):** Optimistic locking holds no row lock during read/validation—ideal for read-heavy, moderate-contention SKUs; hot flash-sale SKUs with high retry rates switch to pessimistic row locks or atomic conditional `UPDATE ... WHERE available_qty >= qty`.
- **Observer (`StockAlertObserver`):** Decouples email/Slack/auto-reorder triggers from `reserve()` and `restock()`.
- **Strategy (Multi-warehouse allocation, optional):** Pluggable warehouse ordering (nearest-to-customer vs highest-stock-first) cleanly extends `reserve_across_warehouses`.
- **Rejected (`Singleton`, `Decorator`):** Inject `InventoryService` via constructors for multi-warehouse tests; `StockMovement` is a flat audit record.

## 3. Worked Numerical / Trace Example

Product `P1` has `low_stock_threshold = 3`. Warehouse `W1` starts with `available=5, reserved=0, version=1`:

| Step | Actor / Operation | `available` | `reserved` | `version` | Outcome & Alerts |
|---|---|---|---|---|---|
| 1 | `reserve("P1", "W1", "ORD-1", qty=3)` | `5 -> 2` | `0 -> 3` | `1 -> 2` | CAS `version=1` succeeds; `R1 (ACTIVE)`; `2 < 3` $\rightarrow$ **fires LowStockAlert** |
| 2 | Thread A & B race `reserve(..., qty=2)` | `2 -> 0` (winner) | `3 -> 5` | `2 -> 3` | Thread A wins CAS `version=2` (`R2`). Thread B's CAS `version=2` fails, retries on `version=3`, sees `available=0 < 2` $\rightarrow$ **raises `InsufficientStockError`** |
| 3 | `confirm_reservation(R1)` | `0` | `5 -> 2` | `3 -> 4` | `R1: ACTIVE -> CONFIRMED` (permanently deducted) |
| 4 | `expire_stale_reservations()` after `R2` TTL | `0 -> 2` | `2 -> 0` | `4 -> 5` | `R2: ACTIVE -> RELEASED`; 2 units returned to `available` |

## 4. Minimal Code / Schema / Execution Pattern

```python
from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime, timedelta, timezone
from enum import Enum, auto
import threading
from typing import Protocol
import uuid


class ReservationStatus(Enum):
    ACTIVE = auto()
    CONFIRMED = auto()
    RELEASED = auto()


class InsufficientStockError(RuntimeError):
    pass


class ConcurrencyConflictError(RuntimeError):
    pass


@dataclass(frozen=True)
class Product:
    product_id: str
    name: str
    low_stock_threshold: int = 3


@dataclass
class InventoryItem:
    product_id: str
    warehouse_id: str
    available_qty: int
    reserved_qty: int = 0
    version: int = 1

    @property
    def total_qty(self) -> int:
        return self.available_qty + self.reserved_qty


@dataclass
class Reservation:
    reservation_id: str
    product_id: str
    warehouse_id: str
    order_id: str
    quantity: int
    created_at: datetime
    expires_at: datetime
    status: ReservationStatus = ReservationStatus.ACTIVE


@dataclass(frozen=True)
class StockMovement:
    movement_id: str
    product_id: str
    warehouse_id: str
    delta: int
    reason: str
    timestamp_utc: datetime = field(default_factory=lambda: datetime.now(timezone.utc))


class StockAlertObserver(Protocol):
    def on_low_stock(self, product_id: str, warehouse_id: str, available: int, threshold: int) -> None: ...


class InventoryRepository:
    def __init__(self) -> None:
        self._items: dict[tuple[str, str], InventoryItem] = {}
        self._lock = threading.Lock()

    def set_stock(self, product_id: str, warehouse_id: str, available_qty: int) -> None:
        with self._lock:
            self._items[(product_id, warehouse_id)] = InventoryItem(product_id, warehouse_id, available_qty)

    def get_snapshot(self, product_id: str, warehouse_id: str) -> InventoryItem | None:
        with self._lock:
            item = self._items.get((product_id, warehouse_id))
            if item is None:
                return None
            return InventoryItem(
                item.product_id, item.warehouse_id, item.available_qty, item.reserved_qty, item.version
            )

    def warehouses_for_product(self, product_id: str) -> list[str]:
        with self._lock:
            return [wid for (pid, wid) in self._items if pid == product_id]

    def cas_update(
        self, product_id: str, warehouse_id: str, expected_version: int, avail_delta: int, res_delta: int
    ) -> bool:
        with self._lock:
            item = self._items.get((product_id, warehouse_id))
            if item is None or item.version != expected_version:
                return False
            if item.available_qty + avail_delta < 0 or item.reserved_qty + res_delta < 0:
                return False
            item.available_qty += avail_delta
            item.reserved_qty += res_delta
            item.version += 1
            return True


class InventoryService:
    MAX_CAS_RETRIES = 5

    def __init__(self, repo: InventoryRepository) -> None:
        self._repo = repo
        self._products: dict[str, Product] = {}
        self._reservations: dict[str, Reservation] = {}
        self._movements: list[StockMovement] = []
        self._observers: list[StockAlertObserver] = []
        self._meta_lock = threading.Lock()

    def register_product(self, product: Product) -> None:
        self._products[product.product_id] = product

    def add_observer(self, observer: StockAlertObserver) -> None:
        self._observers.append(observer)

    def _log_movement(self, product_id: str, warehouse_id: str, delta: int, reason: str) -> None:
        with self._meta_lock:
            self._movements.append(
                StockMovement(str(uuid.uuid4()), product_id, warehouse_id, delta, reason)
            )

    def _check_low_stock(self, product_id: str, warehouse_id: str, available: int) -> None:
        prod = self._products.get(product_id)
        if prod is not None and available < prod.low_stock_threshold:
            for obs in self._observers:
                obs.on_low_stock(product_id, warehouse_id, available, prod.low_stock_threshold)

    def reserve(
        self, product_id: str, warehouse_id: str, order_id: str, qty: int,
        ttl_seconds: int = 900, now_utc: datetime | None = None,
    ) -> Reservation:
        if qty <= 0 or ttl_seconds <= 0:
            raise ValueError("qty and ttl_seconds must be positive")
        now = now_utc or datetime.now(timezone.utc)
        new_avail = 0
        for attempt in range(self.MAX_CAS_RETRIES):
            snap = self._repo.get_snapshot(product_id, warehouse_id)
            if snap is None:
                raise KeyError(f"Missing inventory for {(product_id, warehouse_id)}")
            if snap.available_qty < qty:
                raise InsufficientStockError(f"Only {snap.available_qty} available")
            if self._repo.cas_update(product_id, warehouse_id, snap.version, -qty, +qty):
                new_avail = snap.available_qty - qty
                break
            if attempt == self.MAX_CAS_RETRIES - 1:
                raise ConcurrencyConflictError("CAS retries exhausted")

        res = Reservation(
            reservation_id=str(uuid.uuid4()),
            product_id=product_id,
            warehouse_id=warehouse_id,
            order_id=order_id,
            quantity=qty,
            created_at=now,
            expires_at=now + timedelta(seconds=ttl_seconds),
        )
        with self._meta_lock:
            self._reservations[res.reservation_id] = res
        self._log_movement(product_id, warehouse_id, -qty, f"Reserved:{order_id}")
        self._check_low_stock(product_id, warehouse_id, new_avail)
        return res

    def confirm_reservation(self, reservation_id: str) -> None:
        with self._meta_lock:
            res = self._reservations[reservation_id]
            if res.status != ReservationStatus.ACTIVE:
                raise RuntimeError("Reservation is not ACTIVE")
            res.status = ReservationStatus.CONFIRMED
        for _ in range(self.MAX_CAS_RETRIES):
            snap = self._repo.get_snapshot(res.product_id, res.warehouse_id)
            assert snap is not None
            if self._repo.cas_update(res.product_id, res.warehouse_id, snap.version, 0, -res.quantity):
                self._log_movement(res.product_id, res.warehouse_id, 0, f"Confirmed:{res.order_id}")
                return
        raise ConcurrencyConflictError("Failed to confirm reservation")

    def release_reservation(self, reservation_id: str) -> None:
        with self._meta_lock:
            res = self._reservations[reservation_id]
            if res.status != ReservationStatus.ACTIVE:
                return
            res.status = ReservationStatus.RELEASED
        for _ in range(self.MAX_CAS_RETRIES):
            snap = self._repo.get_snapshot(res.product_id, res.warehouse_id)
            assert snap is not None
            if self._repo.cas_update(res.product_id, res.warehouse_id, snap.version, +res.quantity, -res.quantity):
                self._log_movement(res.product_id, res.warehouse_id, +res.quantity, f"Released:{res.order_id}")
                return
        raise ConcurrencyConflictError("Failed to release reservation")

    def reserve_across_warehouses(
        self, product_id: str, order_id: str, total_qty: int, now_utc: datetime | None = None
    ) -> list[Reservation]:
        remaining = total_qty
        acquired: list[Reservation] = []
        for wid in sorted(self._repo.warehouses_for_product(product_id)):
            snap = self._repo.get_snapshot(product_id, wid)
            if snap is None or snap.available_qty == 0:
                continue
            take = min(snap.available_qty, remaining)
            try:
                res = self.reserve(product_id, wid, order_id, take, now_utc=now_utc)
                acquired.append(res)
                remaining -= take
                if remaining == 0:
                    return acquired
            except InsufficientStockError:
                continue
        for res in acquired:
            self.release_reservation(res.reservation_id)
        raise InsufficientStockError("Insufficient stock across all warehouses")

    def expire_stale_reservations(self, now_utc: datetime) -> int:
        with self._meta_lock:
            stale = [
                r.reservation_id for r in self._reservations.values()
                if r.status == ReservationStatus.ACTIVE and now_utc > r.expires_at
            ]
        for rid in stale:
            self.release_reservation(rid)
        return len(stale)


if __name__ == "__main__":
    alerts: list[tuple[str, int]] = []

    class AlertRecorder:
        def on_low_stock(self, product_id: str, warehouse_id: str, available: int, threshold: int) -> None:
            alerts.append((warehouse_id, available))

    repo = InventoryRepository()
    repo.set_stock("P1", "W1", 5)
    repo.set_stock("P1", "W2", 3)
    svc = InventoryService(repo)
    svc.register_product(Product("P1", "Keyboard", low_stock_threshold=3))
    svc.add_observer(AlertRecorder())

    t0 = datetime(2026, 7, 1, 10, 0, tzinfo=timezone.utc)
    r1 = svc.reserve("P1", "W1", "ORD-1", qty=3, ttl_seconds=900, now_utc=t0)
    assert alerts == [("W1", 2)]

    # 8 concurrent threads trying to grab the remaining 2 units -> only 1 succeeds
    wins: list[Reservation] = []
    fails: list[int] = []
    wlock = threading.Lock()

    def race_reserve(idx: int) -> None:
        try:
            r = svc.reserve("P1", "W1", f"ORD-{idx}", qty=2, ttl_seconds=60, now_utc=t0)
            with wlock:
                wins.append(r)
        except (InsufficientStockError, ConcurrencyConflictError):
            with wlock:
                fails.append(idx)

    threads = [threading.Thread(target=race_reserve, args=(i,)) for i in range(8)]
    for t in threads:
        t.start()
    for t in threads:
        t.join()
    assert len(wins) == 1 and len(fails) == 7

    svc.confirm_reservation(r1.reservation_id)
    assert svc.expire_stale_reservations(t0 + timedelta(seconds=120)) == 1
    snap = repo.get_snapshot("P1", "W1")
    assert snap is not None and snap.available_qty == 2 and snap.reserved_qty == 0

    # Multi-warehouse rollback when total demand exceeds sum across W1(2)+W2(3)=5
    try:
        svc.reserve_across_warehouses("P1", "ORD-BIG", 6, now_utc=t0)
        raise AssertionError("Should roll back partial holds")
    except InsufficientStockError:
        pass
    assert repo.get_snapshot("P1", "W1").available_qty == 2  # type: ignore[union-attr]
    assert repo.get_snapshot("P1", "W2").available_qty == 3  # type: ignore[union-attr]
```

## 5. Failure Modes, Tradeoffs & Production Reality

| Failure Mode | Symptom | Root Cause | Production Fix |
|---|---|---|---|
| Overselling last unit | `available_qty` goes negative under concurrency | Unsynchronized read-check-write | Optimistic CAS (`WHERE version = ? AND available_qty >= ?`) or `SELECT ... FOR UPDATE` |
| CAS livelock on hot SKU | Flash sale exhausts 3–5 CAS retries, failing valid buyers | Optimistic contention on 1 row at 1,000+ RPS | Switch hot SKUs to pessimistic row lock, shard stock buckets, or atomic `UPDATE ... WHERE available_qty >= qty` |
| Partial multi-warehouse leak | `W1` remains reserved after `W2` fails | Missing compensating release on multi-warehouse split | Release every acquired `Reservation` in reverse if total remaining `> 0` |
| Zombie expired holds | Stock stuck in `reserved_qty` after abandoned carts | No periodic TTL expiry sweep | Run batched `expire_stale_reservations` using SQL `FOR UPDATE SKIP LOCKED` |
| Status flipped but stock update failed | Reservation shows `CONFIRMED` or `RELEASED` while `reserved_qty` is unchanged | `confirm_reservation` / `release_reservation` set `status` before the CAS and the CAS retries run out | Revert the status on failure, or do status change and stock update in one DB transaction |
| Double-release bug | `available_qty` inflated above physical stock | Expiry job and cancel API release the same reservation concurrently | Transition `status: ACTIVE -> RELEASED` atomically before crediting `available_qty` |

What breaks first in practice: **CAS retry exhaustion on hot flash-sale SKUs** and **double-release races between cancellation and TTL expiry**. For hot SKUs, skip read-then-CAS and use an atomic conditional decrement (`UPDATE ... SET available = available - qty, reserved = reserved + qty WHERE available >= qty`), and always guard `Reservation.status` transitions atomically so a hold can be released or confirmed at most once.

## 6. Interview Angles

**[Easy] Explain the difference between `available_qty`, `reserved_qty`, and `total_qty`, and how each changes across reserve, confirm, and release.**
`total_qty = available_qty + reserved_qty` represents physical units currently sitting in the warehouse. `reserve(qty)` shifts units from `available` to `reserved` (`total` unchanged); `confirm` permanently removes them from `reserved` (`total` drops because the item is sold/shipped); and `release` moves them back from `reserved` to `available`.
**Cross-questions to expect:** Why record a `StockMovement` audit row on every mutation? (Reconstruct historical stock and debug shrinkage/discrepancies.)
**Trap:** Returning `available_qty` when someone asks for physical warehouse count, or letting `confirm` decrement `available_qty` a second time.

**[Medium] When do you choose Optimistic CAS (`version`) vs Pessimistic (`SELECT ... FOR UPDATE`) locking for inventory updates?**
Use **optimistic CAS** when contention per `(product_id, warehouse_id)` is low to moderate—reads require zero locks and concurrent transactions on different SKUs proceed freely. Switch to **pessimistic row locking** (or Redis atomic Lua / single-statement conditional SQL `UPDATE`) when contention is very high (flash sales, concert drops), because optimistic retries thrash under heavy collision.
**Cross-questions to expect:** How do you keep the TTL expiry reaper from blocking live checkouts? (Batch expired rows with `SELECT ... FOR UPDATE SKIP LOCKED`.)
**Trap:** Retrying optimistic CAS infinitely in a tight `while True` loop—always cap retries with small jittered backoff.

**[Hard] Five sales channels (Web, Mobile, Marketplace, B2B, Store POS) share this inventory pool. How do you allocate scarce stock, and how do you reconcile drift against physical warehouse shelf counts?**
Use **tiered allocation**: reserve guaranteed minimum quotas for high-margin/SLAs channels (e.g., Store POS / B2B), route remaining stock into a shared strict-FIFO reservation pool, and allow priority preemption only via unconfirmed soft holds, never confirmed orders. For physical drift, treat `StockMovement` as an append-only ledger and run cycle counts (`physical_count - expected_total_qty`) that post an explicit `CYCLE_COUNT_ADJUSTMENT` movement; if `physical_count < reserved_qty` (shelf shortage), freeze new reservations (`available = 0`), flag affected unshipped orders for warehouse re-routing (`reserve_across_warehouses`), or trigger backorder/cancellation compensation.
**Cross-questions to expect:** How do you power a live stock dashboard without slowing down checkout writes? (Publish `StockChangedEvent` via an outbox to a separate read-model projection.)
**Trap:** Overwriting `available_qty = physical_count` directly during reconciliation, which ignores `reserved_qty` already promised to paying customers.

## 7. Takeaways & Connections

- Separate **`available_qty`** from **`reserved_qty`** and protect every reservation state transition (`ACTIVE -> CONFIRMED | RELEASED`) atomically so stock is never oversold or double-released.
- Use optimistic CAS (`version` + `available_qty >= qty`) for normal SKUs, and roll back partial holds on multi-warehouse splits.
- Sweep expired holds with `FOR UPDATE SKIP LOCKED`, fire low-stock alerts via Observer, and keep an immutable `StockMovement` ledger.
- Patterns & SOLID: [Observer Pattern](../../03-design-patterns/03-behavioral/observer-pattern.md), [Strategy Pattern](../../03-design-patterns/03-behavioral/strategy-pattern.md), [Single Responsibility](../../02-solid-principles/01-single-responsibility.md), [Open/Closed](../../02-solid-principles/02-open-closed.md).
- HLD counterparts: [HLD E-Commerce Platform](../../../05-hld-problems/02-medium/e-commerce-platform.md) and [HLD Booking System](../../../05-hld-problems/01-easy/booking-system.md), which add sharded stock rows and reservation holds at service scale.
- Concurrency & practice: [Concurrency Patterns](../../04-concurrency/concurrency-patterns.md), [Design Order Management](21-design-order-management.md), [Design Library Management](20-design-library-management.md), [LLD Template](../../../07-interview-templates/01-frameworks/02-lld-template.md).
