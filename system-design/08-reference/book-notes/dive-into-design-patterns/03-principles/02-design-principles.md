---
module: "System Design / Reference"
topic: "Dive Into Design Patterns: Design Principles"
subtopic: "Encapsulate what varies, program to an interface, favor composition over inheritance"
difficulty: "intermediate"
tags: ["system-design", "08-reference", "design-principles", "book-notes"]
status: "unread"
---

# Design Principles

**The point.** Three habits sit underneath nearly every pattern in the catalog. Isolate the parts that change, depend on abstractions rather than concrete classes, and assemble behavior from parts instead of inheriting it. When you can't remember why a pattern has the shape it has, check which of these three it is applying.

## 1. Encapsulate what varies

Find what changes (tax rules, shipping rates, output format) and put it behind a boundary so a change touches one place. The book's image is a ship's watertight compartments: a hit floods one section, not the hull.

At method level, pull the volatile expression into its own method. At class level, once that helper grows its own fields, move it into a class and delegate.

```python
class TaxCalculator:
    def rate(self, country: str, state: str) -> float:
        return {"US": 0.07, "DE": 0.19}.get(country, 0.0)


class Order:
    def __init__(self, items, country, state, tax=None):
        self.items, self.country, self.state = items, country, state
        self.tax = tax or TaxCalculator()

    def total(self) -> float:
        subtotal = sum(self.items)
        return subtotal * (1 + self.tax.rate(self.country, self.state))
```

`Order.total` no longer cares how tax works, and the tax rules can grow without growing `Order`.

## 2. Program to an interface, not an implementation

Say what one object needs from another as an interface, make the dependency implement it, and have the caller depend only on that. Recipe:

1. List exactly which methods the caller uses.
2. Declare them in an interface or abstract class.
3. Make the dependency implement it.
4. Make the caller depend on the interface.

Expect no benefit on day one; the code gets slightly more complex. Do it when the spot is a plausible extension point (or other people will extend it).

The book's worked case is a `Company` that creates `Designer`, `Programmer` and `Tester` directly. Extracting an `Employee` interface removes the type checks, but `Company` still instantiates the concretes. Making `get_employees()` abstract and letting `GameStudio` or `OutsourcingFirm` subclasses decide fixes that, and the result is the Factory Method pattern, arrived at by applying the principle.

## 3. Favor composition over inheritance

Inheritance is the first reuse tool people reach for and the one that hurts later. Its problems:

- A subclass cannot shrink its parent's interface.
- Overrides must stay compatible with the base behavior.
- It exposes parent internals, weakening encapsulation.
- Children are tightly coupled to the parent: a base change can break all of them.
- Reuse by inheritance tends to breed parallel hierarchies.

Composition replaces "is a" with "has a": hold a reference to a collaborator and delegate. Aggregation (a looser form with no lifecycle ownership) counts here too.

The book's example: vehicles that are car or truck, electric or gas, manual or autopilot. As subclasses that is 2 x 2 x 2 = 8 leaf classes, doubling every time you add a dimension. As composition you keep `Vehicle` with an `Engine` and a `Driver` strategy, so a new engine type is one class, and behavior can swap at runtime. This is exactly the Strategy pattern, and the same split is what Bridge formalizes.

When inheritance is still right: a true is-a relationship with stable behavior and a parent designed for extension (framework base classes, Template Method).

| Principle | Patterns that apply it |
|---|---|
| Encapsulate what varies | Strategy, State, Factory Method, Observer |
| Program to an interface | Almost all; Adapter, Abstract Factory, Bridge |
| Composition over inheritance | Strategy, Decorator, Bridge, Composite |

## Where this shows up in the handbook

- [Principles](../../../../06-lld/01-oop-fundamentals/principles.md), [Strategy](../../../../06-lld/03-design-patterns/03-behavioral/strategy-pattern.md), [Factory](../../../../06-lld/03-design-patterns/01-creational/factory-pattern.md), [Bridge](../../../../06-lld/03-design-patterns/02-structural/bridge-pattern.md)
- Previous: [Features of good design](01-features-of-good-design.md). Next: [SOLID principles](03-solid-principles.md)
