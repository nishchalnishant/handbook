---
module: "System Design / Low-Level Design"
topic: "Design a Food Delivery System"
subtopic: "Order state DAG, Cart-to-Order snapshot, Strategy dispatch, and Observer notifications"
prerequisites: ["../../03-design-patterns/03-behavioral/state-pattern.md", "../../03-design-patterns/03-behavioral/strategy-pattern.md", "../../03-design-patterns/03-behavioral/observer-pattern.md"]
difficulty: "medium"
tags: ["06-lld", "lld", "food-delivery", "state-machine", "strategy", "observer"]
status: "unread"
---

# Design a Food Delivery System

```mermaid
flowchart LR
    OS["OrderService"] -->|"snapshots"| Cart["Cart (1 Restaurant)"]
    OS -->|"creates"| Order["Order (State DAG)"]
    Order -->|"notifies"| Obs["OrderObserver (Customer / Restaurant)"]
    OS -->|"CONFIRMED -> assign"| DS["DeliveryService"]
    DS -->|"uses"| Strat["AgentMatchingStrategy (Nearest Haversine)"]
    Strat -->|"claims"| Agent["DeliveryAgent (AVAILABLE -> BUSY)"]
```

```mermaid
stateDiagram-v2
    [*] --> PLACED
    PLACED --> CONFIRMED : "restaurant accepts, agent assigned"
    PLACED --> CANCELLED : "cancel"
    CONFIRMED --> PREPARING
    CONFIRMED --> CANCELLED : "cancel"
    PREPARING --> PICKED_UP
    PICKED_UP --> DELIVERED
    DELIVERED --> [*]
    CANCELLED --> [*]
```

## 1. The Problem & Intuition

The [Observer pattern](../../03-design-patterns/03-behavioral/observer-pattern.md) keeps producers of events ignorant of their consumers, and a delivery platform has many consumers of one event: the customer app, the restaurant tablet, the courier app and analytics all care when an order changes state. This lesson combines that fan-out with a strict state DAG and a contended resource (couriers).

**Prompt:** Design a food delivery platform (like Swiggy, UberEats, or DoorDash) where customers browse restaurant menus, manage a cart, place orders, track status from placement to delivery, and get matched automatically with an available delivery agent.

### Clarifying Questions & Scope

- **Single-restaurant cart:** *"Can a cart hold items from multiple restaurants?"* No—one restaurant per cart; switching restaurants clears the cart.
- **Agent assignment:** *"Automatic or manual dispatch?"* Automatic; pick the nearest available agent to the restaurant.
- **Order lifecycle:** `PLACED -> CONFIRMED -> PREPARING -> PICKED_UP -> DELIVERED`, plus `CANCELLED`.
- **Cancellation window:** *"When can a user cancel?"* Only while `PLACED` or `CONFIRMED`—once `PREPARING` starts, food cost is incurred and cancellation is blocked.
- **Live tracking & offline restaurants:** Discuss WebSockets vs polling and restaurant-offline mid-order handling in deep dive.

**In scope:** Menu browsing, single-restaurant cart, order placement snapshot, DAG state transitions, nearest-agent assignment, cancellation rules, status observers, and post-delivery reviews. **Out of scope:** Payment gateway settlement, live GPS streaming infra, surge pricing.

### The Core Naive Bug

Three bugs plague first drafts: (1) storing a live reference to `Cart` inside `Order` (when the user clears or mutates `Cart`, or when menu prices change later, past `Order` totals corrupt); (2) replacing a transition table with nested `if/else` status checks that allow illegal jumps like `DELIVERED -> CANCELLED`; and (3) assigning an `AVAILABLE` agent without locking, letting two concurrent orders claim the exact same courier.

## 2. First-Principles Mechanics

### Core Entities & Ownership

| Entity | Responsibility | Key Fields / Invariants |
|---|---|---|
| `Restaurant` & `MenuItem` | Owns menu catalog, open/closed status, and coordinates | `price_cents` (integer minor units), `available: bool`, `(lat, lng)` |
| `Cart` & `CartItem` | Mutable browsing basket for **one** `restaurant_id` per user | Clears items automatically if user adds from a different restaurant |
| `Order` | Immutable snapshot of `CartItem`s + prices at placement; owns `OrderStatus` DAG | `VALID_TRANSITIONS` map; `cancel()` allowed only in `{PLACED, CONFIRMED}` |
| `DeliveryAgent` | Tracks courier availability (`AVAILABLE`, `BUSY`, `OFFLINE`) and GPS coordinates | Atomic `try_claim()` / `release()` guarded by lock |
| `AgentMatchingStrategy` | Strategy interface selecting an agent for an order | Concrete `NearestAgentStrategy` (Haversine distance) |
| `DeliveryService` | Coordinates agent pool and delegates selection to `AgentMatchingStrategy` | Thread-safe agent claim on assignment |
| `OrderObserver` | Observer notified on status transitions and cancellations | Decouples `OrderService` from push/SMS delivery |
| `OrderService` | Application orchestrator for cart, order placement, status updates, offline/review flows | Coordinates `Order`, `DeliveryService`, and observers |

### Patterns Justified vs. Rejected

- **State Transition Table (`VALID_TRANSITIONS`):** Justified to enforce the order DAG (`PLACED -> CONFIRMED -> PREPARING -> PICKED_UP -> DELIVERED`, `CANCELLED` from `PLACED`/`CONFIRMED` only) declaratively without `if/else` sprawl.
- **Strategy (`AgentMatchingStrategy`):** Justified because dispatch rules evolve (`NearestAgentStrategy` $\rightarrow$ `HighestRatedStrategy` or ETA/batching optimizer) without editing `DeliveryService`.
- **Observer (`OrderObserver`):** Justified because multiple stakeholders (customer app, restaurant tablet, courier app, analytics) react to order status changes independently.
- **Builder (Rejected for `Order`):** `Order` is a deterministic snapshot of `Cart`, not a 10-optional-parameter config object.
- **Singleton (Rejected for `OrderService`):** Inject dependencies (`DeliveryService`, observers) via constructor for testability.

## 3. Worked Numerical / Trace Example

Restaurant `R1` is at `(12.9716, 77.5946)` with `Burger` (`1000` cents = 10.00 USD). Agents: `A1` at `(12.9720, 77.5950)` (~0.06 km away, `AVAILABLE`) and `A2` at `(12.9900, 77.6100)` (~2.64 km away, `AVAILABLE`).

| Step | Call | State / Calculation | Result |
|---|---|---|---|
| 1 | `add_to_cart("u1", R1, "b1", 2)` | Cart bound to `R1`, `2 x 1000` cents | Cart total = `2000` cents |
| 2 | `place_order("u1", R1)` | Snapshots 2x `Burger`, clears Cart, notifies observers | `Order(o1, status=PLACED, total=2000)` |
| 3 | `update_order_status("o1", CONFIRMED)` | `NearestAgentStrategy` picks `A1` (0.06 km < 2.64 km); claims `A1` | `o1.status=CONFIRMED`, `A1.status=BUSY` |
| 4 | `update_order_status("o1", PREPARING)` | Valid DAG transition `CONFIRMED -> PREPARING` | `o1.status=PREPARING` |
| 5 | `cancel_order("o1")` | `PREPARING` not in `{PLACED, CONFIRMED}` | Raises `ValueError` (blocked!) |
| 6 | `update_order_status("o1", PICKED_UP)` | Valid transition `PREPARING -> PICKED_UP` | `o1.status=PICKED_UP` |
| 7 | `update_order_status("o1", DELIVERED)` | Valid transition; releases `A1` | `o1.status=DELIVERED`, `A1.status=AVAILABLE` |
| 8 | `submit_review("o1", 5, 5, "Hot!")` | `DELIVERED` check + 1 review per `order_id` | `Review` stored |

## 4. Minimal Code / Config / Execution Pattern

```python
from __future__ import annotations

from abc import ABC, abstractmethod
from dataclasses import dataclass
from datetime import datetime, timezone
from enum import Enum
import math
import threading
from typing import Dict, List, Optional, Set
import uuid


class OrderStatus(Enum):
    PLACED = "PLACED"
    CONFIRMED = "CONFIRMED"
    PREPARING = "PREPARING"
    PICKED_UP = "PICKED_UP"
    DELIVERED = "DELIVERED"
    CANCELLED = "CANCELLED"


class AgentStatus(Enum):
    AVAILABLE = "AVAILABLE"
    BUSY = "BUSY"
    OFFLINE = "OFFLINE"


class MenuItem:
    def __init__(self, item_id: str, name: str, price_cents: int, available: bool = True) -> None:
        self.item_id = item_id
        self.name = name
        self.price_cents = price_cents
        self.available = available


class Restaurant:
    def __init__(self, restaurant_id: str, name: str, lat: float, lng: float) -> None:
        self.restaurant_id = restaurant_id
        self.name = name
        self.lat = lat
        self.lng = lng
        self.is_open = True
        self._menu: Dict[str, MenuItem] = {}

    def add_item(self, item: MenuItem) -> None:
        self._menu[item.item_id] = item

    def get_item(self, item_id: str) -> MenuItem:
        if item_id not in self._menu:
            raise KeyError(f"MenuItem {item_id} not found")
        return self._menu[item_id]


@dataclass(frozen=True)
class OrderLine:
    """Immutable snapshot of a cart item at order placement."""
    item_id: str
    name: str
    unit_price_cents: int
    quantity: int

    @property
    def subtotal_cents(self) -> int:
        return self.unit_price_cents * self.quantity


class CartItem:
    def __init__(self, item: MenuItem, quantity: int) -> None:
        self.item = item
        self.quantity = quantity


class Cart:
    def __init__(self, user_id: str) -> None:
        self.user_id = user_id
        self.restaurant_id: Optional[str] = None
        self.items: Dict[str, CartItem] = {}

    def add_item(self, restaurant: Restaurant, item: MenuItem, quantity: int) -> None:
        if quantity <= 0:
            raise ValueError("Quantity must be positive")
        if self.restaurant_id is not None and self.restaurant_id != restaurant.restaurant_id:
            self.clear()
        self.restaurant_id = restaurant.restaurant_id
        if item.item_id in self.items:
            self.items[item.item_id].quantity += quantity
        else:
            self.items[item.item_id] = CartItem(item, quantity)

    def clear(self) -> None:
        self.items.clear()
        self.restaurant_id = None

    def is_empty(self) -> bool:
        return len(self.items) == 0


class DeliveryAgent:
    def __init__(self, agent_id: str, name: str, lat: float, lng: float) -> None:
        self.agent_id = agent_id
        self.name = name
        self.lat = lat
        self.lng = lng
        self.status = AgentStatus.AVAILABLE
        self._lock = threading.Lock()

    def try_claim(self) -> bool:
        with self._lock:
            if self.status != AgentStatus.AVAILABLE:
                return False
            self.status = AgentStatus.BUSY
            return True

    def complete_delivery(self) -> None:
        with self._lock:
            self.status = AgentStatus.AVAILABLE


class Order:
    VALID_TRANSITIONS: Dict[OrderStatus, Set[OrderStatus]] = {
        OrderStatus.PLACED: {OrderStatus.CONFIRMED, OrderStatus.CANCELLED},
        OrderStatus.CONFIRMED: {OrderStatus.PREPARING, OrderStatus.CANCELLED},
        OrderStatus.PREPARING: {OrderStatus.PICKED_UP},
        OrderStatus.PICKED_UP: {OrderStatus.DELIVERED},
        OrderStatus.DELIVERED: set(),
        OrderStatus.CANCELLED: set(),
    }

    def __init__(
        self,
        order_id: str,
        user_id: str,
        restaurant: Restaurant,
        lines: List[OrderLine],
    ) -> None:
        self.order_id = order_id
        self.user_id = user_id
        self.restaurant = restaurant
        self.lines = tuple(lines)
        self.total_cents = sum(line.subtotal_cents for line in lines)
        self.status = OrderStatus.PLACED
        self.delivery_agent: Optional[DeliveryAgent] = None
        self.created_at = datetime.now(timezone.utc)

    def update_status(self, new_status: OrderStatus) -> None:
        if new_status not in self.VALID_TRANSITIONS[self.status]:
            raise ValueError(f"Cannot transition from {self.status.value} to {new_status.value}")
        self.status = new_status

    def cancel(self) -> None:
        if self.status not in (OrderStatus.PLACED, OrderStatus.CONFIRMED):
            raise ValueError(f"Cannot cancel order in status {self.status.value}")
        self.status = OrderStatus.CANCELLED
        if self.delivery_agent is not None:
            self.delivery_agent.complete_delivery()


def haversine_km(lat1: float, lng1: float, lat2: float, lng2: float) -> float:
    earth_r = 6371.0
    dlat = math.radians(lat2 - lat1)
    dlng = math.radians(lng2 - lng1)
    a = (
        math.sin(dlat / 2) ** 2
        + math.cos(math.radians(lat1)) * math.cos(math.radians(lat2)) * math.sin(dlng / 2) ** 2
    )
    return earth_r * 2 * math.asin(math.sqrt(a))


class AgentMatchingStrategy(ABC):
    @abstractmethod
    def rank_candidates(self, restaurant: Restaurant, agents: List[DeliveryAgent]) -> List[DeliveryAgent]:
        pass


class NearestAgentStrategy(AgentMatchingStrategy):
    def rank_candidates(self, restaurant: Restaurant, agents: List[DeliveryAgent]) -> List[DeliveryAgent]:
        available = [a for a in agents if a.status == AgentStatus.AVAILABLE]
        available.sort(key=lambda a: haversine_km(restaurant.lat, restaurant.lng, a.lat, a.lng))
        return available


class OrderObserver(ABC):
    @abstractmethod
    def on_status_changed(self, order: Order) -> None:
        pass


class NotificationLogger(OrderObserver):
    def __init__(self) -> None:
        self.events: List[str] = []

    def on_status_changed(self, order: Order) -> None:
        self.events.append(f"{order.order_id}:{order.status.value}")


class DeliveryService:
    def __init__(self, strategy: Optional[AgentMatchingStrategy] = None) -> None:
        self._agents: List[DeliveryAgent] = []
        self._strategy = strategy or NearestAgentStrategy()

    def add_agent(self, agent: DeliveryAgent) -> None:
        self._agents.append(agent)

    def assign_agent(self, order: Order) -> Optional[DeliveryAgent]:
        for candidate in self._strategy.rank_candidates(order.restaurant, self._agents):
            if candidate.try_claim():
                order.delivery_agent = candidate
                return candidate
        return None


@dataclass(frozen=True)
class Review:
    review_id: str
    order_id: str
    user_id: str
    restaurant_rating: int
    agent_rating: int
    comment: str


class OrderService:
    def __init__(self, delivery_service: DeliveryService) -> None:
        self.orders: Dict[str, Order] = {}
        self.carts: Dict[str, Cart] = {}
        self.restaurants: Dict[str, Restaurant] = {}
        self.reviews: Dict[str, Review] = {}
        self.delivery_service = delivery_service
        self._observers: List[OrderObserver] = []

    def add_observer(self, observer: OrderObserver) -> None:
        self._observers.append(observer)

    def register_restaurant(self, restaurant: Restaurant) -> None:
        self.restaurants[restaurant.restaurant_id] = restaurant

    def _notify(self, order: Order) -> None:
        for obs in self._observers:
            obs.on_status_changed(order)

    def add_to_cart(self, user_id: str, restaurant: Restaurant, item_id: str, quantity: int) -> None:
        item = restaurant.get_item(item_id)
        if not item.available:
            raise ValueError(f"Item {item.name} is unavailable")
        cart = self.carts.setdefault(user_id, Cart(user_id))
        cart.add_item(restaurant, item, quantity)

    def place_order(self, user_id: str, restaurant: Restaurant) -> Order:
        cart = self.carts.get(user_id)
        if cart is None or cart.is_empty():
            raise ValueError("Cart is empty")
        if not restaurant.is_open:
            raise ValueError("Restaurant is closed")
        lines = []
        for ci in cart.items.values():
            if not ci.item.available:
                raise ValueError(f"Item unavailable: {ci.item.name}")
            lines.append(OrderLine(ci.item.item_id, ci.item.name, ci.item.price_cents, ci.quantity))
        order = Order(str(uuid.uuid4()), user_id, restaurant, lines)
        self.orders[order.order_id] = order
        cart.clear()
        self._notify(order)
        return order

    def update_order_status(self, order_id: str, new_status: OrderStatus) -> None:
        order = self.orders[order_id]
        order.update_status(new_status)
        if new_status == OrderStatus.CONFIRMED:
            self.delivery_service.assign_agent(order)
        if new_status == OrderStatus.DELIVERED and order.delivery_agent is not None:
            order.delivery_agent.complete_delivery()
        self._notify(order)

    def cancel_order(self, order_id: str) -> None:
        order = self.orders[order_id]
        order.cancel()
        self._notify(order)

    def restaurant_go_offline(self, restaurant_id: str) -> None:
        rest = self.restaurants[restaurant_id]
        rest.is_open = False
        for order in self.orders.values():
            if order.restaurant.restaurant_id == restaurant_id and order.status in (
                OrderStatus.PLACED,
                OrderStatus.CONFIRMED,
            ):
                order.cancel()
                self._notify(order)

    def submit_review(
        self, order_id: str, restaurant_rating: int, agent_rating: int, comment: str
    ) -> Review:
        order = self.orders[order_id]
        if order.status != OrderStatus.DELIVERED:
            raise ValueError("Can only review delivered orders")
        if order_id in self.reviews:
            raise ValueError("Order already reviewed")
        if not (1 <= restaurant_rating <= 5 and 1 <= agent_rating <= 5):
            raise ValueError("Ratings must be 1..5")
        rev = Review(str(uuid.uuid4()), order_id, order.user_id, restaurant_rating, agent_rating, comment)
        self.reviews[order_id] = rev
        return rev


if __name__ == "__main__":
    rest = Restaurant("R1", "Burger Hub", 12.9716, 77.5946)
    burger = MenuItem("b1", "Burger", 1000)
    rest.add_item(burger)

    ds = DeliveryService()
    a1 = DeliveryAgent("A1", "Near Rider", 12.9720, 77.5950)
    a2 = DeliveryAgent("A2", "Far Rider", 12.9900, 77.6100)
    ds.add_agent(a2)
    ds.add_agent(a1)

    svc = OrderService(ds)
    svc.register_restaurant(rest)
    logger = NotificationLogger()
    svc.add_observer(logger)

    svc.add_to_cart("u1", rest, "b1", 2)
    order = svc.place_order("u1", rest)
    assert order.total_cents == 2000
    # Mutating menu price after placement must not mutate existing order
    burger.available = False

    svc.update_order_status(order.order_id, OrderStatus.CONFIRMED)
    assert order.delivery_agent is a1 and a1.status == AgentStatus.BUSY
    svc.update_order_status(order.order_id, OrderStatus.PREPARING)
    try:
        svc.cancel_order(order.order_id)
        assert False, "Should block cancel in PREPARING"
    except ValueError:
        pass
    svc.update_order_status(order.order_id, OrderStatus.PICKED_UP)
    svc.update_order_status(order.order_id, OrderStatus.DELIVERED)
    assert a1.status == AgentStatus.AVAILABLE
    svc.submit_review(order.order_id, 5, 5, "Fast delivery")
    print("Food delivery smoke test passed:", logger.events)
```

## 5. Failure Modes, Tradeoffs & Production Reality

| Failure Mode | Symptom | Root Cause | Fix |
|---|---|---|---|
| `Order` references mutable `Cart` | Past order prices/items change when menu updates or cart resets | Missing snapshot at `place_order()` | Copy cart into immutable `OrderLine` tuples with `unit_price_cents` |
| Double-assigning one courier | Two simultaneous orders claim the same `DeliveryAgent` | Scanning `status == AVAILABLE` and assigning without lock | Lock `DeliveryAgent.try_claim()` (or DB CAS `WHERE status='AVAILABLE'`) |
| $O(N)$ agent scan under load | Dispatch latency spikes at 100k active couriers | Linearly computing Haversine against all agents | Index locations via Redis `GEOSEARCH` / PostGIS / H3 cells and rank top-$K$ candidates |
| No agent available at confirmation | `assign_agent` returns `None`, order is `CONFIRMED` with no courier and nobody notices | The sketch ignores the return value | Treat `None` as a retryable state: re-queue assignment with backoff, alert after a timeout, and let the customer cancel for free |
| Concurrent updates to one order | Restaurant tablet and customer cancel race; both pass the transition check | `update_status` is check-then-set without a lock | Per-order lock in memory, or a conditional write (`UPDATE ... WHERE status = :expected`) in the database |
| Restaurant goes offline mid-order | Orders stuck in `PLACED`/`CONFIRMED` forever | No offline cascade handler | Auto-cancel + refund `PLACED`/`CONFIRMED` orders; let `PREPARING`+ finish |
| Client polling floods API | 1M active orders polling every 5 s = 200k QPS | `GET /orders/{id}/status` polling loop | Use WebSockets / SSE for live map screens and FCM/APNS push for milestone transitions |

**What breaks first in practice:** Dispatch races and $O(N)$ geospatial lookups. Two orders confirming in the same millisecond both pick the same nearest rider unless `try_claim()` is atomic, and scanning all city riders linearly collapses once active couriers pass a few thousand—requiring spatial indexing (H3/Geohash/Redis `GEOSEARCH`) and retry loops when a rider declines an offer.

## 6. Interview Angles

**[Easy] Why must `Order` snapshot `Cart` into immutable `OrderLine`s, and why does switching restaurants clear `Cart`?**
`Cart` is a mutable shopping scratchpad while `Order` is a legal financial record; if `MenuItem.price` rises or the user adds items later, an `Order` holding references would corrupt history. Restricting a cart to one restaurant guarantees a single pickup origin and simple checkout atomicity (multi-restaurant carts require splitting into sub-orders per restaurant).
**Cross-questions to expect:** How would you support a multi-restaurant cart? (Map `restaurant_id -> List[CartItem]` in `Cart` and spawn one `Order` per restaurant at checkout.)
**Trap:** Mutating `MenuItem` prices directly in place without snapshotting onto `OrderLine`.

**[Medium] How do you handle a restaurant going offline mid-order, or an assigned agent rejecting the delivery?**
If a restaurant goes offline (`isOpen = False`), cancel and refund orders still in `PLACED` or `CONFIRMED`, while allowing `PREPARING` and `PICKED_UP` orders to finish since food is already cooked. If an assigned `DeliveryAgent` rejects, mark that agent temporarily ineligible/cooldown for that order, release them, and re-run `assign_agent` on the next ranked candidate (escalating to manual dispatch after $N$ rejections).
**Cross-questions to expect:** Polling vs WebSocket vs SSE for live tracking? Why block cancellation once `PREPARING` starts?
**Trap:** Cancelling `PREPARING` orders silently when a restaurant toggles offline, wasting cooked food and confusing couriers already en route.

**[Hard] At 100k concurrent orders across 200 cities, how do you scale agent matching and safely ship a new dispatch algorithm?**
Replace linear agent scans with spatial bucketing (H3/geohash or Redis `GEOSEARCH` within 5 km) and formulate assignment as a periodic bipartite matching / batch optimization problem balancing courier utilization, restaurant prep-time ETA, and delivery SLA rather than pure greedy nearest-neighbor. Ship new algorithms via **shadow-mode evaluation** (scoring without dispatching), **city-by-city canary rollouts**, and automated rollback triggered if p95 delivery ETA or rider cancellation rate regresses beyond a threshold.
**Cross-questions to expect:** How do you keep agent GPS updates from overwhelming the DB? (Write high-frequency pings to Redis/time-series store; sync coarse milestones to relational DB.)
**Trap:** Picking the closest courier to the restaurant when the food still needs 25 minutes of prep time—the courier sits idle while a further rider finishing a drop-off in 20 minutes would have zero wait.

## 7. Takeaways & Connections

- **Core design:** Immutable `OrderLine` snapshots, declarative `VALID_TRANSITIONS` DAG, atomic `DeliveryAgent.try_claim()`, `NearestAgentStrategy`, and `OrderObserver`.
- **Scaling dispatch:** Move from $O(N)$ Haversine scan to spatial indexing (`GEOSEARCH`/H3) + batched ETA-aware matching.
- **Resilience:** Guard restaurant offline transitions, courier rejections, and one-review-per-order constraints explicitly.
- Patterns & principles: [State Pattern](../../03-design-patterns/03-behavioral/state-pattern.md), [Strategy Pattern](../../03-design-patterns/03-behavioral/strategy-pattern.md), [Observer Pattern](../../03-design-patterns/03-behavioral/observer-pattern.md), [Single Responsibility](../../02-solid-principles/01-single-responsibility.md), [Dependency Inversion](../../02-solid-principles/05-dependency-inversion.md).
- HLD counterpart for the platform behind this: [E-commerce Platform](../../../05-hld-problems/02-medium/e-commerce-platform.md) (order pipeline) and [Notification Service](../../../05-hld-problems/02-medium/notification-service.md) (observer fan-out at scale).
- Related lessons & problems: [Concurrency Patterns](../../04-concurrency/concurrency-patterns.md), [Design Ride-Sharing](../03-domain-specific/22-design-ride-sharing.md), [Design Order Management](../03-domain-specific/21-design-order-management.md), [LLD Template](../../../07-interview-templates/01-frameworks/02-lld-template.md).
