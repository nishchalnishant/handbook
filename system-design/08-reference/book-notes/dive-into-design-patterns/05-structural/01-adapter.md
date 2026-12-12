---
module: "System Design / Reference"
topic: "Adapter"
subtopic: "Object adapter, class adapter, interface translation"
difficulty: "beginner"
tags: ["system-design", "08-reference", "design-patterns", "structural", "adapter"]
status: "unread"
---

# Adapter

**The point.** An adapter sits between your code and a class you cannot (or should not) modify, and translates calls from the interface you want into the one the class has. Also called Wrapper. The wrapped object never knows it is being adapted.

## Problem it solves

Say your billing service calls `charge(cents: int)`, and you adopt a payment SDK whose method is `make_payment(amount: Decimal, currency: str)`. Editing the SDK is impossible or a maintenance trap, and rewriting every caller couples them to a vendor. Put the translation in one place instead.

## Structure

- **Client:** your business logic, depends only on the target interface.
- **Target interface:** what the client expects.
- **Adaptee:** the useful but incompatible class.
- **Adapter:** implements the target, holds an adaptee, converts arguments and results in both directions.

The **object adapter** uses composition (hold the adaptee) and works in any language. The **class adapter** inherits from both target and adaptee, which needs multiple inheritance (C++, Python) and ties you to one concrete adaptee. Prefer the object form.

## Minimal example

```python
from decimal import Decimal

class PaymentGateway:                      # target
    def charge(self, cents: int) -> bool: ...

class VendorSdk:                           # adaptee, not ours
    def make_payment(self, amount: Decimal, currency: str) -> dict:
        return {"status": "ok"}

class VendorAdapter(PaymentGateway):
    def __init__(self, sdk: VendorSdk, currency: str = "USD"):
        self._sdk, self._currency = sdk, currency

    def charge(self, cents: int) -> bool:
        res = self._sdk.make_payment(Decimal(cents) / 100, self._currency)
        return res["status"] == "ok"
```

Swapping vendors later means writing one more adapter, not touching callers.

## Tradeoffs

- Isolates vendor quirks and keeps the client clean (single responsibility, open/closed).
- One extra class and one extra hop per call.
- When the interfaces differ wildly, the adapter grows into a mini-translation layer and needs its own tests.

**When not to use it:** if you own both sides, just change the interface. An adapter over your own code is usually a sign of a missed refactor.

**Differs from Decorator/Proxy:** an adapter changes the interface; those two keep it. See the [overview](00-structural-overview.md).

## Where this shows up in the handbook

- Lesson: [Adapter pattern](../../../../06-lld/03-design-patterns/02-structural/adapter-pattern.md)
- Previous: [Structural overview](00-structural-overview.md). Next: [Bridge](02-bridge.md)
