---
module: "System Design / Low-Level Design"
topic: "Design an Order Management System"
subtopic: "Idempotent order placement, inventory reserve-vs-deduct Saga, rollback compensations, state guards, and Observer notifications"
prerequisites: ["../../03-design-patterns/03-behavioral/state-pattern.md", "../../03-design-patterns/03-behavioral/observer-pattern.md", "../../04-concurrency/concurrency-patterns.md"]
difficulty: "intermediate"
tags: ["06-lld", "lld", "order-management", "state-pattern", "saga", "observer", "idempotency"]
status: "unread"
---

# Design an Order Management System

```mermaid
classDiagram
    class OrderService {
        -orders: dict~str, Order~
        -idempotency_map: dict~str, Order~
        -inventory: Inventory
        -payment: PaymentGateway
        -shipping: ShippingGateway
        +place_order(user_id, items, key) Order
        +confirm_order(order_id) Order
        +ship_order(order_id, tracking) Order
        +cancel_order(order_id) Order
    }
    class Order {
        +order_id: str
        +idempotency_key: str
        +status: OrderStatus
        +total_cents() int
        +can_cancel() bool
    }
    class OrderItem {
        +product_id: str
        +quantity: int
        +unit_price_cents: int
    }
    class Inventory {
        -stock: dict~str, StockLevel~
        +reserve_all(items) None
        +release_all(items) None
        +deduct_all(items) None
    }
    class PaymentGateway {
        <<interface>>
        +charge(user_id, amount_cents, key) bool
    }
    class OrderObserver {
        <<interface>>
        +on_status_change(order) None
    }
    OrderService --> Inventory : "reserves / deducts / compensates"
    OrderService --> PaymentGateway : "charges"
    OrderService "1" o-- "0..*" Order
    Order "1" *-- "1..*" OrderItem
    OrderService o-- OrderObserver : "notifies"
```

## 1. The Problem & Intuition

Asked at Amazon and Flipkart. Design an Order Management System (OMS) that places multi-item orders idempotently, reserves stock on placement, charges payment and deducts stock on confirmation (with compensating rollback on failure), ships/delivers orders, and enforces cancellation cutoffs.

**Clarifying Q&A and scope:**

- *When is inventory reserved vs deducted?* Soft-reserve (`available -= qty`, `reserved += qty`) at `place_order`; permanently deduct (`reserved -= qty`) at `confirm_order` once payment succeeds.
- *What if payment fails or an item lacks stock mid-order?* Compensate immediately—release all reserved items back to `available` and mark the order `FAILED`.
- *Client retries?* Support an `idempotency_key` on `place_order` so network retries never create duplicate orders or double-reserve inventory.
- *Cancellation rule?* Permitted in `PLACED` or `CONFIRMED` (before `SHIPPED`); blocked once `SHIPPED` or `DELIVERED`.
- *Out of scope:* Partial item fulfillment, split-seller shipments, and physical returns workflow (covered in Interview Angles).

**Why naive designs break.** Deducting inventory permanently before payment lets abandoned checkouts drain stock forever. Charging payment without reserving stock first causes overselling when two users buy the last unit concurrently. Reserving items one-by-one without a compensating rollback on item #2 failure leaks reserved stock permanently. And missing idempotency keys turn client timeouts into double charges and double reservations.

## 2. First-Principles Mechanics

### Core entities and ownership

| Entity | Classification | Responsibility & Ownership |
|---|---|---|
| `Order` | Aggregate Root | Tracks `order_id`, `user_id`, `idempotency_key`, `items`, `OrderStatus`, `tracking_number` |
| `OrderItem` | Value Object | Immutable line item (`product_id`, `quantity`, `unit_price_cents`) |
| `OrderStatus` | Enum | `PLACED`, `CONFIRMED`, `SHIPPED`, `DELIVERED`, `CANCELLED`, `FAILED` |
| `Inventory` | Service / Store | Tracks `{available, reserved}` per `product_id` under lock; runs atomic multi-item `reserve_all` |
| `PaymentGateway` | Interface | Charges `amount_cents` idempotently (`charge`) |
| `ShippingGateway` | Interface | Generates shipment tracking IDs (`create_shipment`) |
| `OrderObserver` | Interface | Reacts to status transitions (email, push, analytics) |
| `OrderService` | Saga Orchestrator | Enforces idempotency, state transitions, and compensating rollbacks |

### GoF & concurrency patterns applied and rejected

- **Saga Orchestrator (`OrderService`):** Executes local steps (`reserve_all` $\rightarrow$ `charge` $\rightarrow$ `deduct_all`) and runs reverse compensations (`release_all`) on any failure, avoiding distributed 2PC locks.
- **Observer (`OrderObserver`):** Emits notifications on every valid status transition without mixing email/SMS logic into `OrderService`.
- **State Enum (`OrderStatus`):** Enforces legal transitions (`PLACED -> CONFIRMED -> SHIPPED -> DELIVERED`, `PLACED/CONFIRMED -> CANCELLED`, `PLACED -> FAILED`) cleanly without 6 boilerplate State classes, while remaining easy to promote if state-specific behaviors multiply.
- **Concurrency safety:** `Inventory` sorts `product_id` keys before acquiring locks (or uses a coarse stock lock in single-node LLD) to avoid deadlocks when two concurrent orders reserve `(A, B)` and `(B, A)` simultaneously; `OrderService` guards `idempotency_map` and per-order state transitions with locks so concurrent retries never double-create or double-confirm.

## 3. Worked Numerical / Trace Example

Product `P1` starts with `available=5, reserved=0`, and `P2` starts with `available=1, reserved=0`:

| Step | Action | Inventory State (`P1`, `P2`) | Order State & Side Effect |
|---|---|---|---|
| 1 | `place_order("u1", [(P1, 2), (P2, 1)], key="k1")` | `P1: (3 avail, 2 res)`, `P2: (0 avail, 1 res)` | `O1` created (`PLACED`), `idempotency_map["k1"] = O1` |
| 2 | Retry `place_order("u1", [(P1, 2), (P2, 1)], key="k1")` | Unchanged (`P1: 3/2`, `P2: 0/1`) | Returns existing `O1` (0 duplicate reservations) |
| 3 | `place_order("u2", [(P1, 2), (P2, 1)], key="k2")` | Reserves `P1` (`1/4`), fails on `P2` (`0 avail`) $\rightarrow$ **compensates `P1` back to `3/2`** | Raises `InsufficientStockError` (no stock leaked!) |
| 4 | `confirm_order(O1)` when `PaymentGateway` declines | Saga compensates: releases `(P1, 2), (P2, 1)` $\rightarrow$ `P1: (5/0)`, `P2: (1/0)` | `O1.status = FAILED`, observers notified |
| 5 | New order `O2` (`P1: 2`), `confirm_order(O2)` succeeds | `P1: (3 avail, 2 res) -> (3 avail, 0 res)` (deducted) | `O2.status = CONFIRMED` $\rightarrow$ `ship_order` $\rightarrow$ `SHIPPED` |
| 6 | `cancel_order(O2)` after shipping | Unchanged | `can_cancel()` is `False` $\rightarrow$ **raises `InvalidStateError`** |

## 4. Minimal Code / Schema / Execution Pattern

```python
from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime, timedelta, timezone
from enum import Enum, auto
import threading
from typing import Protocol
import uuid


class OrderStatus(Enum):
    PLACED = auto()
    CONFIRMED = auto()
    SHIPPED = auto()
    DELIVERED = auto()
    CANCELLED = auto()
    FAILED = auto()


class InsufficientStockError(RuntimeError):
    pass


class PaymentFailedError(RuntimeError):
    pass


class InvalidOrderStateError(RuntimeError):
    pass


@dataclass(frozen=True)
class OrderItem:
    product_id: str
    quantity: int
    unit_price_cents: int

    def __post_init__(self) -> None:
        if self.quantity <= 0 or self.unit_price_cents < 0:
            raise ValueError("Quantity must be positive and price non-negative")

    @property
    def subtotal_cents(self) -> int:
        return self.quantity * self.unit_price_cents


@dataclass
class Order:
    order_id: str
    user_id: str
    idempotency_key: str
    items: list[OrderItem]
    status: OrderStatus = OrderStatus.PLACED
    created_at: datetime = field(default_factory=lambda: datetime.now(timezone.utc))
    tracking_number: str | None = None

    @property
    def total_cents(self) -> int:
        return sum(i.subtotal_cents for i in self.items)

    def can_cancel(self) -> bool:
        return self.status in (OrderStatus.PLACED, OrderStatus.CONFIRMED)


@dataclass
class StockLevel:
    available: int
    reserved: int = 0


class Inventory:
    def __init__(self) -> None:
        self._stock: dict[str, StockLevel] = {}
        self._lock = threading.Lock()

    def add_product(self, product_id: str, qty: int) -> None:
        with self._lock:
            lvl = self._stock.setdefault(product_id, StockLevel(0, 0))
            lvl.available += qty

    def get_levels(self, product_id: str) -> tuple[int, int]:
        with self._lock:
            lvl = self._stock.get(product_id)
            return (lvl.available, lvl.reserved) if lvl else (0, 0)

    def reserve_all(self, items: list[OrderItem]) -> None:
        # Lock all items atomically (or lock per SKU in sorted product_id order to prevent deadlock)
        with self._lock:
            for item in items:
                lvl = self._stock.get(item.product_id)
                if lvl is None or lvl.available < item.quantity:
                    raise InsufficientStockError(f"Insufficient stock for {item.product_id}")
            for item in items:
                lvl = self._stock[item.product_id]
                lvl.available -= item.quantity
                lvl.reserved += item.quantity

    def release_all(self, items: list[OrderItem]) -> None:
        with self._lock:
            for item in items:
                lvl = self._stock[item.product_id]
                lvl.reserved -= item.quantity
                lvl.available += item.quantity

    def deduct_all(self, items: list[OrderItem]) -> None:
        with self._lock:
            for item in items:
                self._stock[item.product_id].reserved -= item.quantity


class PaymentGateway(Protocol):
    def charge(self, user_id: str, amount_cents: int, idempotency_key: str) -> bool: ...
    def refund(self, user_id: str, amount_cents: int, idempotency_key: str) -> None: ...


class ShippingGateway(Protocol):
    def create_shipment(self, order_id: str) -> str: ...


class OrderObserver(Protocol):
    def on_status_change(self, order: Order) -> None: ...


class StubPaymentGateway:
    def __init__(self, should_succeed: bool = True) -> None:
        self.should_succeed = should_succeed
        self.refunded: list[tuple[str, int]] = []

    def charge(self, user_id: str, amount_cents: int, idempotency_key: str) -> bool:
        return self.should_succeed

    def refund(self, user_id: str, amount_cents: int, idempotency_key: str) -> None:
        self.refunded.append((user_id, amount_cents))


class StubShippingGateway:
    def create_shipment(self, order_id: str) -> str:
        return f"TRACK-{order_id[:8].upper()}"


class OrderService:
    def __init__(
        self,
        inventory: Inventory,
        payment: PaymentGateway,
        shipping: ShippingGateway,
    ) -> None:
        self._inventory = inventory
        self._payment = payment
        self._shipping = shipping
        self._orders: dict[str, Order] = {}
        self._idempotency: dict[str, Order] = {}
        self._observers: list[OrderObserver] = []
        self._lock = threading.Lock()

    def add_observer(self, obs: OrderObserver) -> None:
        self._observers.append(obs)

    def _notify(self, order: Order) -> None:
        for obs in self._observers:
            obs.on_status_change(order)

    def place_order(self, user_id: str, items: list[OrderItem], idempotency_key: str) -> Order:
        if not items:
            raise ValueError("Order must contain at least one item")
        with self._lock:
            if idempotency_key in self._idempotency:
                return self._idempotency[idempotency_key]
            self._inventory.reserve_all(items)
            order = Order(str(uuid.uuid4()), user_id, idempotency_key, list(items))
            self._orders[order.order_id] = order
            self._idempotency[idempotency_key] = order
        self._notify(order)
        return order

    def confirm_order(self, order_id: str) -> Order:
        with self._lock:
            order = self._orders[order_id]
            if order.status != OrderStatus.PLACED:
                raise InvalidOrderStateError("Can only confirm a PLACED order")
            charged = self._payment.charge(order.user_id, order.total_cents, order.idempotency_key)
            if not charged:
                self._inventory.release_all(order.items)
                order.status = OrderStatus.FAILED
                self._notify(order)
                raise PaymentFailedError("Payment declined; reservation released")
            self._inventory.deduct_all(order.items)
            order.status = OrderStatus.CONFIRMED
        self._notify(order)
        return order

    def ship_order(self, order_id: str, tracking: str | None = None) -> Order:
        with self._lock:
            order = self._orders[order_id]
            if order.status != OrderStatus.CONFIRMED:
                raise InvalidOrderStateError("Can only ship a CONFIRMED order")
            order.tracking_number = tracking or self._shipping.create_shipment(order_id)
            order.status = OrderStatus.SHIPPED
        self._notify(order)
        return order

    def deliver_order(self, order_id: str) -> Order:
        with self._lock:
            order = self._orders[order_id]
            if order.status != OrderStatus.SHIPPED:
                raise InvalidOrderStateError("Can only deliver a SHIPPED order")
            order.status = OrderStatus.DELIVERED
        self._notify(order)
        return order

    def cancel_order(self, order_id: str) -> Order:
        with self._lock:
            order = self._orders[order_id]
            if not order.can_cancel():
                raise InvalidOrderStateError(f"Cannot cancel order in {order.status.name}")
            if order.status == OrderStatus.PLACED:
                self._inventory.release_all(order.items)
            else:  # CONFIRMED: stock already deducted and payment already captured
                for it in order.items:
                    self._inventory.add_product(it.product_id, it.quantity)
                self._payment.refund(order.user_id, order.total_cents, order.idempotency_key)
            order.status = OrderStatus.CANCELLED
        self._notify(order)
        return order

    def expire_unpaid_orders(self, now_utc: datetime, ttl_minutes: int = 15) -> int:
        cutoff = now_utc - timedelta(minutes=ttl_minutes)
        expired_ids = [
            o.order_id for o in list(self._orders.values())
            if o.status == OrderStatus.PLACED and o.created_at < cutoff
        ]
        for oid in expired_ids:
            try:
                self.cancel_order(oid)
            except InvalidOrderStateError:
                pass
        return len(expired_ids)


if __name__ == "__main__":
    inv = Inventory()
    inv.add_product("P1", 5)
    inv.add_product("P2", 1)
    pay = StubPaymentGateway(should_succeed=False)
    svc = OrderService(inv, pay, StubShippingGateway())

    items = [OrderItem("P1", 2, 1000), OrderItem("P2", 1, 500)]
    o1 = svc.place_order("u1", items, "key-1")
    assert svc.place_order("u1", items, "key-1") is o1  # idempotent retry
    assert inv.get_levels("P1") == (3, 2) and inv.get_levels("P2") == (0, 1)

    # Atomic multi-item rollback when P2 lacks stock
    try:
        svc.place_order("u2", items, "key-2")
        raise AssertionError("Should fail insufficient stock")
    except InsufficientStockError:
        pass
    assert inv.get_levels("P1") == (3, 2)

    # Saga payment failure releases P1 & P2 back to available
    try:
        svc.confirm_order(o1.order_id)
        raise AssertionError("Payment should fail")
    except PaymentFailedError:
        pass
    assert o1.status == OrderStatus.FAILED
    assert inv.get_levels("P1") == (5, 0) and inv.get_levels("P2") == (1, 0)

    # Happy path: place -> confirm -> ship -> block late cancel
    pay.should_succeed = True
    o2 = svc.place_order("u1", [OrderItem("P1", 2, 1000)], "key-3")
    svc.confirm_order(o2.order_id)
    assert inv.get_levels("P1") == (3, 0)
    svc.ship_order(o2.order_id)
    try:
        svc.cancel_order(o2.order_id)
        raise AssertionError("Should block cancel after shipment")
    except InvalidOrderStateError:
        pass
```

## 5. Failure Modes, Tradeoffs & Production Reality

| Failure Mode | Symptom | Root Cause | Production Fix |
|---|---|---|---|
| Partial reservation leak | Stock disappears permanently after multi-SKU failure | Reserving item A without rolling back when item B fails | Validate all items before mutating, or run compensating `release` in reverse |
| Deadlock on multi-SKU locks | Two orders `(A, B)` and `(B, A)` hang forever | Acquiring SKU row locks in caller-supplied order | Sort `items` by `product_id` before locking rows |
| Missing idempotency persistence | Retried request creates 2 orders after server restart | Storing `idempotency_map` only in process RAM | Unique DB constraint `(user_id, idempotency_key)` storing serialized order result |
| Cancel `CONFIRMED` without refund | Stock returned or lost, customer still charged | Treating `PLACED` and `CONFIRMED` cancellations identically | `PLACED` releases reservation; `CONFIRMED` restocks available + refunds payment |
| Abandoned `PLACED` carts | Inventory stuck in `reserved` indefinitely | Users abandon checkout without calling `cancel` | TTL reaper (`expire_unpaid_orders`) releases stale `PLACED` holds |

What breaks first in practice: **partial reservation leaks and missing idempotency under network timeouts**. When a mobile client retries `POST /orders` over flaky LTE, a non-idempotent endpoint reserves stock twice and charges twice; meanwhile, un-expired `PLACED` orders quietly lock up flash-sale inventory unless a TTL reaper sweeps them.

## 6. Interview Angles

**[Easy] Why reserve inventory at placement and deduct only at confirmation instead of deducting immediately?**
Reserving moves stock from `available` to `reserved` so concurrent shoppers see accurate availability and cannot oversell, while preserving a clean distinction between "soft-held in checkout" and "permanently sold." If payment fails, times out, or cancels, `release` restores `available` without distorting sales/audit ledgers.
**Cross-questions to expect:** How do you prevent abandoned `PLACED` orders from holding inventory forever? (TTL expiration job.)
**Trap:** Leaving stock permanently deducted when payment fails—or skipping reservation and failing after charging the customer's card.

**[Medium] Explain how idempotency keys work end-to-end and what edge cases exist.**
The client generates a UUID `idempotency_key` per logical checkout attempt and attaches it to retries. The server stores `(idempotency_key, request_hash, order_id, response)` in a durable unique-indexed store; duplicate keys return the stored `Order` without re-reserving or re-charging. Reject with `422/409` if the same key arrives with a *different* item payload, and serialize concurrent in-flight duplicates so the second thread waits or sees a `409 In-Progress` instead of racing past the check.
**Cross-questions to expect:** What happens if the server crashes *after* calling `PaymentGateway.charge()` but *before* committing `CONFIRMED`? (Pass the same `idempotency_key` to `PaymentGateway` so retry reconciles rather than double-charging.)
**Trap:** Keeping `idempotency_map` only in process memory across multiple stateless web instances.

**[Hard] Your order Saga now spans 6 microservices owned by 4 teams. How do you guarantee compensation when a compensating action itself fails, and why choose Orchestration over Choreography here?**
Store each Saga step and its state in a durable **Saga execution log** owned by the central `OrderOrchestrator`. Make every forward and compensating step **idempotent** (`release_reservation(order_id)` succeeds cleanly if called 3 times) and retry failed compensations with exponential backoff + jitter; after max attempts, park the Saga in a **Dead-Letter Queue (DLQ)** with an automated alert for reconciliation/manual refund. **Orchestration** beats choreography for a 6-step checkout because one `SagaState` table lets engineers answer "where is order X right now?" with a single `SELECT` query, whereas choreography scatters workflow state across 6 services' event handlers and creates cyclic failure modes.
**Cross-questions to expect:** How do you support returns and partial refunds cleanly? (`Return` entity with `REQUESTED -> APPROVED -> REFUNDED/RESTOCKED` only on `DELIVERED` orders within 30 days.)
**Trap:** Using two-phase commit (2PC) across external payment/shipping APIs—third-party HTTP gateways do not support distributed XA transactions.

## 7. Takeaways & Connections

- Separate **`available`** vs **`reserved`** inventory and validate/lock multi-item orders atomically (sorted by `product_id` to prevent deadlocks).
- Orchestrate `reserve -> charge -> deduct` as a **Saga** with deterministic compensating rollbacks and TTL expiration for unpaid holds.
- Enforce **idempotency** across both your API (`idempotency_key`) and downstream `PaymentGateway` calls, and store money in exact integer cents.
- Patterns & SOLID: [State Pattern](../../03-design-patterns/03-behavioral/state-pattern.md), [Observer Pattern](../../03-design-patterns/03-behavioral/observer-pattern.md), [Command Pattern](../../03-design-patterns/03-behavioral/command-pattern.md), [Strategy Pattern](../../03-design-patterns/03-behavioral/strategy-pattern.md), [Single Responsibility](../../02-solid-principles/01-single-responsibility.md).
- Practice next: [Design Inventory Management](24-design-inventory-management.md), [Design Food Delivery](../02-frequent-problems/14-design-food-delivery.md), [Concurrency Patterns](../../04-concurrency/concurrency-patterns.md), [LLD Template](../../../07-interview-templates/01-frameworks/02-lld-template.md).
- HLD counterpart: [E-Commerce Platform](../../../05-hld-problems/02-medium/e-commerce-platform.md) scales the same reserve, charge, deduct saga across services.
