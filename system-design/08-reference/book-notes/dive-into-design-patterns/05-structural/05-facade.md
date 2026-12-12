---
module: "System Design / Reference"
topic: "Facade"
subtopic: "Simplified entry point over a complex subsystem"
difficulty: "beginner"
tags: ["system-design", "08-reference", "design-patterns", "structural", "facade"]
status: "unread"
---

# Facade

**The point.** A facade is a small class that exposes the handful of operations most callers need and hides the dozens of classes behind them. It does not forbid direct access to the subsystem; it just stops everyone from having to learn it.

## Problem it solves

Placing an order touches inventory, payment, tax, shipping, and notification services, each with its own setup and call order. If every controller repeats that choreography, business logic gets coupled to all five APIs and any change ripples everywhere.

## Structure

- **Subsystem classes:** do the real work, unaware of the facade.
- **Facade:** knows which subsystem pieces to call and in what order, exposes methods like `place_order()`.
- **Client:** talks to the facade.
- Optionally, an **additional facade** keeps a large facade from becoming a god object, for example one for checkout and one for returns.

## Minimal example

```python
class Inventory:
    def reserve(self, sku, qty): return True
class Payments:
    def charge(self, user, cents): return "txn-1"
class Shipping:
    def schedule(self, user, sku): return "ship-1"

class OrderFacade:
    def __init__(self):
        self.inv, self.pay, self.ship = Inventory(), Payments(), Shipping()

    def place_order(self, user, sku, qty, cents):
        if not self.inv.reserve(sku, qty):
            raise RuntimeError("out of stock")
        txn = self.pay.charge(user, cents)
        return txn, self.ship.schedule(user, sku)
```

## Tradeoffs

- Callers depend on one class; subsystem can be refactored behind it.
- Facades attract logic. If it starts holding business rules it becomes a god object.
- Does not isolate failures: if `charge` succeeds and `schedule` fails you still need compensation (see saga-style handling).

**When not to use it:** if the subsystem is already simple, or you actually need callers to use its full flexibility.

**Differs from Adapter:** Facade defines a new, simpler interface over many classes; Adapter makes one class fit an existing interface. **Differs from Mediator:** a facade is one-way (clients call it, subsystem does not call back); a mediator is a two-way hub between peers.

## Where this shows up in the handbook

- Lesson: [Facade pattern](../../../../06-lld/03-design-patterns/02-structural/facade-pattern.md)
- Previous: [Decorator](04-decorator.md). Next: [Flyweight](06-flyweight.md)
