---
module: "System Design / Reference"
topic: "Strategy"
subtopic: "Interchangeable algorithms behind one interface"
difficulty: "beginner"
tags: ["system-design", "08-reference", "design-patterns", "behavioral", "strategy"]
status: "unread"
---

# Strategy

**The point.** When a class contains several ways of doing one job (sort, price, route, compress) selected by conditionals, pull each way into its own class behind a common interface and let the caller supply the one to use. The host class stops growing every time a new variant appears.

## Problem it solves

A shipping calculator with `if (carrier == "A") ... else if (carrier == "B")` has to be edited, retested, and redeployed for every new carrier, and its algorithms cannot be unit tested in isolation.

## Structure

- **Strategy interface:** one method describing the job.
- **Concrete strategies:** one algorithm each.
- **Context:** stores a strategy reference and calls it; it neither knows nor cares which one.
- **Client:** chooses and injects the strategy, at construction or through a setter.

```java
interface ShippingCost { double quote(double kg, double km); }

class Courier {
    private ShippingCost cost;
    Courier(ShippingCost cost) { this.cost = cost; }
    void setCost(ShippingCost c) { this.cost = c; }
    double price(double kg, double km) { return cost.quote(kg, km); }
}

Courier c = new Courier((kg, km) -> 5 + 0.8 * kg + 0.02 * km); // lambda strategy
```

With a single-method interface, a lambda or method reference replaces the whole concrete class. In Java and Python, most Strategy is now just passing a function.

## Tradeoffs

- Swap behavior at runtime; test each algorithm alone; replace inheritance with composition.
- Clients must understand the differences to pick well, so the choice leaks upward.
- If the algorithms rarely change, extra classes and interfaces are noise.

## Strategy vs State and vs Template Method

- **State:** same shape, but states know each other and transition on their own. Strategies are unaware of one another and the client picks.
- **Template Method:** varies steps of an algorithm through inheritance, fixed at compile time, skeleton owned by the base class. Strategy swaps the whole algorithm through composition, at runtime. Prefer Strategy when you need runtime choice or want to avoid a class hierarchy; prefer Template Method when the overall flow is invariant and only a few hooks differ.

## When not to use it

One algorithm that will never vary, or a variation that is a single parameter (a comparator argument or a rate) rather than a behavior.

## Where this shows up in the handbook

- Lesson: [Strategy pattern](../../../../06-lld/03-design-patterns/03-behavioral/strategy-pattern.md)
- Compare: [State](../../../../06-lld/03-design-patterns/03-behavioral/state-pattern.md), [Template Method](../../../../06-lld/03-design-patterns/03-behavioral/template-method-pattern.md)
- Previous: [State](07-state.md). Next: [Template Method](09-template-method.md)
