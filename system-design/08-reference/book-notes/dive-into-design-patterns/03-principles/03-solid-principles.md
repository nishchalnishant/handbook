---
module: "System Design / Reference"
topic: "Dive Into Design Patterns: SOLID Principles"
subtopic: "SRP, OCP, LSP (seven rules), ISP, DIP with examples and limits"
difficulty: "intermediate"
tags: ["system-design", "08-reference", "solid", "design-principles", "book-notes"]
status: "unread"
---

# SOLID Principles

**The point.** Robert Martin's five principles aim at designs that are easier to understand, change and test. The book adds a warning worth repeating in interviews: applied mechanically they produce more classes than the problem deserves. Know the failure each one prevents, and stop once that failure is no longer plausible.

## S: Single Responsibility

A class should have one reason to change. A 200-line script does not need this. A growing system does, because a class that does several things must be edited every time any of them changes, and each edit risks the others.

Example: `Employee` holds data and also formats a timesheet. Payroll rules and report layout change for different reasons, so move printing into `TimesheetReport`.

## O: Open/Closed

Open for extension, closed for modification: add features by adding code, not by editing tested code. Typical smell is an `if method == "ground" ... elif method == "air"` ladder inside `Order`. Replace it with a `Shipping` interface and let `Order` call `shipping.cost(order)`; a new carrier is a new class and `Order` is untouched. That is Strategy.

Caveat: do not subclass to dodge a bug fix. If the class is wrong, fix it. The principle covers new behavior.

## L: Liskov Substitution

A subclass instance must work anywhere the parent is expected. Unlike the others, this one has formal rules:

| Rule | Allowed | Not allowed |
|---|---|---|
| Parameter types | same or more general (`feed(Animal)` for `feed(Cat)`) | narrower (`feed(BengalCat)`) |
| Return type | same or more specific | more general |
| Exceptions | same or subtypes of what the base throws | new unrelated ones |
| Preconditions | same or weaker | stronger (suddenly rejecting negatives) |
| Postconditions | same or stronger | weaker (leaving connections open) |
| Invariants | preserved | broken |
| Parent's private state | untouched | modified via reflection or by convention |

The first three are enforced by compilers in Java and C#. The rest are on you. Classic violation: `ReadOnlyDocument extends Document` and `save()` throws. Callers that save any `Document` now crash. Fix the hierarchy instead: a base with `open()`, and `WritableDocument` extending it with `save()`. The safest extension is to add members and leave inherited ones alone. (The square/rectangle problem is the interview version of the same bug.)

## I: Interface Segregation

Clients should not depend on methods they do not use. A `CloudProvider` interface with storage, servers and CDN forces a storage-only vendor to stub the other methods. Split into `Storage`, `Hosting`, `CDN`; classes implement what applies. Do not over-split already narrow interfaces.

## D: Dependency Inversion

High-level policy should not depend on low-level detail; both depend on abstractions. The direction of the source dependency flips. Steps:

1. Define interfaces for what the high-level code needs, in business terms (`open_report(file)`, not `open_file`/`read_bytes`/`close`).
2. Make high-level code depend on them.
3. Make low-level classes implement them.

```python
from typing import Protocol


class ReportStore(Protocol):
    def load(self, month: str) -> dict: ...
    def save(self, month: str, data: dict) -> None: ...


class BudgetReport:
    def __init__(self, store: ReportStore):    # depends on the abstraction
        self.store = store

    def close_month(self, month: str) -> None:
        data = self.store.load(month)
        data["closed"] = True
        self.store.save(month, data)
```

A MySQL, S3 or in-memory fake implements `ReportStore`; `BudgetReport` never changes. DIP is not the same as dependency injection: injection is one way to supply the dependency, inversion is about who owns the interface.

## When to stop

If a class has one implementation and no foreseeable second, an interface for it is ceremony. If a class is 40 lines and one concern, splitting it harms readability. SOLID is a set of diagnostics for pain you already feel, not a checklist to pass.

## Where this shows up in the handbook

- [SRP](../../../../06-lld/02-solid-principles/01-single-responsibility.md), [OCP](../../../../06-lld/02-solid-principles/02-open-closed.md), [LSP](../../../../06-lld/02-solid-principles/03-liskov-substitution.md), [ISP](../../../../06-lld/02-solid-principles/04-interface-segregation.md), [DIP](../../../../06-lld/02-solid-principles/05-dependency-inversion.md)
- Previous: [Design principles](02-design-principles.md). Next: [Creational patterns overview](../04-creational/00-creational-overview.md)
