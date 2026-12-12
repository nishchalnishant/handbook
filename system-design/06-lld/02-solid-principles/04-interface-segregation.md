---
module: "System Design / Low-Level Design"
topic: "Interface Segregation Principle (ISP)"
subtopic: "Role interfaces, fat interfaces, client-centric contracts, LSP connection, Java & Python Protocol"
prerequisites: ["01-single-responsibility.md", "03-liskov-substitution.md"]
difficulty: "beginner"
tags: ["lld", "solid", "isp", "interfaces", "coupling"]
status: "unread"
---

# Interface Segregation Principle (ISP)

```mermaid
flowchart LR
    A["Worker (fat: work, eat, sleep)"] -->|"forces stub"| B["Robot (throws on eat/sleep)"]
    C["Workable (work)"] --> D["Robot (implements Workable)"]
    C --> E["HumanWorker"]
    F["Eatable (eat)"] --> E
    G["Sleepable (sleep)"] --> E
```

This lesson explains why bloated interfaces break substitution guarantees, how to split them around client roles, and how to avoid the opposite extreme of one-method interface explosion.

## 1. The Problem & Intuition

[Liskov Substitution](03-liskov-substitution.md) showed that a subtype which cannot keep a method's promise breaks callers; ISP removes the cause by not offering the promise in the first place. Suppose you define a `Worker` interface with `work()`, `eat()`, and `sleep()`. Both `HumanWorker` and `Robot` implement `Worker`. What should `robot.eat()` do? Robots do not eat or sleep, so the author of `Robot` has only two bad options: throw `UnsupportedOperationException` (breaking Liskov Substitution for any caller holding a `Worker`) or return silently (a lie, since the caller thinks `eat()` succeeded). Worse, whenever someone adds `takeBreak()` to `Worker`, `Robot` must be edited, recompiled, and retested even though `Robot` never uses that capability.

Mental model: a TV remote with 200 buttons versus small remotes built for each viewer. Design interfaces from the **caller's** need ("what does the shift scheduler need?"), not from the **fattest implementer's** complete feature list ("everything a human or enterprise printer can do").

## 2. First-Principles Mechanics

**Statement.** *Clients should not be forced to depend on interfaces (methods) they do not use.*

ISP solves two distinct problems:
1. **Contract integrity (prevents LSP breaches):** A class forced to implement an irrelevant method resorts to `UnsupportedOperationException`, `return null`, or empty no-ops. Callers then resort to `instanceof` checks before calling methods, defeating polymorphism.
2. **Change & compile isolation:** If Caller A uses `placeOrder()` and Caller B uses `exportToCsv()` on one giant `OrderService` interface, changing the CSV export signature forces Caller A to recompile and redeploy even though A never touches exports.

### ISP vs SRP vs DIP

| Principle | Operates On | Core Question | Effect |
|---|---|---|---|
| **SRP** | Classes / modules | Does this class serve more than one actor? | Cohesive implementations |
| **ISP** | Interfaces / protocols | Does any client depend on methods it never calls? | Narrow, role-specific contracts |
| **DIP** | Dependency direction | Do high-level policies depend on abstractions? | Pluggable details |

### Avoiding interface explosion

ISP does **not** mean "one method per interface" mechanically. Group methods that **always change together for the same client** (e.g., `Queue` keeps `enqueue()` and `dequeue()` together for a queue user, whereas a producer-only client might take a narrower `Enqueuer` interface). In Java, an interface can compose narrow roles via `interface ReadWriteStore extends Reader, Writer {}` when a caller genuinely needs both; in Python, `typing.Protocol` makes structural role segregation zero-boilerplate because a class never has to list ten base classes explicitly.

## 3. Worked Numerical / Trace Example

Trace a fat `OrderService` interface with **7 methods** (`placeOrder`, `cancelOrder`, `trackOrder`, `generateInvoice`, `applyDiscount`, `exportToCsv`, `sendEmail`) consumed by **4 callers** (`CheckoutAPI`, `SupportPortal`, `BillingWorker`, `AnalyticsJob`), each having a unit-test suite with a mock `OrderService`:

| Metric | Before ISP (1 fat interface, 7 methods) | After ISP (4 role interfaces) |
|---|---|---|
| Methods exposed to `CheckoutAPI` | 7 (uses only `placeOrder`, `applyDiscount` = 2) | **2** (`OrderPlacement` = 2) |
| Methods exposed to `AnalyticsJob` | 7 (uses only `exportToCsv` = 1) | **1** (`OrderExporter` = 1) |
| Stub methods written across 4 test mocks | $4 \times 7 = 28$ stubs | $2 + 2 + 1 + 1 = 6$ stubs (**79% fewer**) |
| Callers impacted if `exportToCsv` changes | **4** callers recompile/retest | **1** caller (`AnalyticsJob`) |

Splitting by client role shrinks each caller's surface area from 7 methods to 1–2 methods and cuts the blast radius of a reporting change from 4 callers down to 1.

## 4. Minimal Code / Config / Execution Pattern

### Java (Role Interfaces for Workers & Printers)

```java
// Segregated role interfaces
interface Workable {
    void work();
}

interface Eatable {
    void eat();
}

interface Sleepable {
    void sleep();
}

class HumanWorker implements Workable, Eatable, Sleepable {
    @Override public void work()  { System.out.println("Human working"); }
    @Override public void eat()   { System.out.println("Human eating"); }
    @Override public void sleep() { System.out.println("Human sleeping"); }
}

class RobotWorker implements Workable {
    @Override public void work()  { System.out.println("Robot working"); }
    // No eat() or sleep() stubs required
}

// Composed printer roles: BasicPrinter vs EnterprisePrinter
interface Printable { void print(String doc); }
interface Scannable { void scan(String doc); }
interface Faxable   { void fax(String doc); }

class BasicPrinter implements Printable, Scannable {
    @Override public void print(String doc) { System.out.println("Print: " + doc); }
    @Override public void scan(String doc)  { System.out.println("Scan: " + doc); }
}

class EnterprisePrinter implements Printable, Scannable, Faxable {
    @Override public void print(String doc) { System.out.println("Print: " + doc); }
    @Override public void scan(String doc)  { System.out.println("Scan: " + doc); }
    @Override public void fax(String doc)   { System.out.println("Fax: " + doc); }
}
```

### Python (`typing.Protocol` Structural Segregation)

```python
from __future__ import annotations

from typing import Protocol


class Workable(Protocol):
    def work(self) -> str: ...


class Eatable(Protocol):
    def eat(self) -> str: ...


class HumanWorker:
    def work(self) -> str:
        return "human:working"

    def eat(self) -> str:
        return "human:eating"


class RobotWorker:
    def work(self) -> str:
        return "robot:working"


def run_shift(workers: list[Workable]) -> list[str]:
    return [w.work() for w in workers]


def serve_lunch(diners: list[Eatable]) -> list[str]:
    return [d.eat() for d in diners]


if __name__ == "__main__":
    human = HumanWorker()
    robot = RobotWorker()
    assert run_shift([human, robot]) == ["human:working", "robot:working"]
    assert serve_lunch([human]) == ["human:eating"]
```

## 5. Failure Modes, Tradeoffs & Production Reality

| Failure Mode | Symptom | Root Cause | Production Fix |
|---|---|---|---|
| `UnsupportedOperationException` stubs | Runtime crash when calling an interface method | Fat interface forced unimplementable methods | Split interface by capability (`Workable` vs `Eatable`) |
| Silent no-op implementation | Method succeeds with wrong/empty behavior | Subclass hides inability to fulfill contract | Extract optional capability into separate interface |
| `instanceof` guard in callers | `if (p instanceof Faxable)` or `if (!(w instanceof Robot))` | Callers cannot trust the fat contract | Inject the narrow interface (`Faxable`) directly |
| Single-method explosion | 40 tiny interfaces for one cohesive domain | Applying ISP mechanically without cohesion check | Keep methods together when the same clients always use them |
| Fat `Repository<T>` | Read-only services can call `deleteAll()` | Read and write clients share one interface | Split into `ReadRepository<T>` and `WriteRepository<T>` (CQRS-lite) |

What breaks first in practice: **shared "Manager" or `Repository` interfaces**. Every service starts wanting just `findById`, then someone adds `bulkDelete`, `exportCsv`, and `reindex`. Soon read-only analytics workers depend on a massive interface and require heavy mocks for trivial tests; splitting read vs write vs admin interfaces at the client boundary prevents this decay.

## 6. Interview Angles

**[Easy] Give a concrete example of an ISP violation and how you fix it.**
A `MultiFunctionPrinter` interface declaring `print()`, `scan()`, `fax()`, and `staple()` forces a `BasicPrinter` to throw `UnsupportedOperationException` on `fax()` and `staple()`. Fix it by splitting into `Printable`, `Scannable`, `Faxable`, and `Stapleable`: `BasicPrinter` implements only `Printable` and `Scannable`, while `EnterprisePrinter` implements all four.
**Cross-questions:** How do you spot an ISP violation during code review? (Empty methods, `UnsupportedOperationException`, or `NotImplementedError`.)
**Trap:** Leaving `fax()` on the base interface with a `default` no-op body in Java; that hides the violation instead of fixing the contract.

**[Medium] How does violating ISP lead directly to violating Liskov Substitution (LSP)?**
LSP requires every subtype to be safely substitutable wherever its supertype is expected without surprising callers. When a fat interface forces `Robot` to throw `UnsupportedOperationException` inside `eat()`, passing a `Robot` into a method expecting `Worker` breaks the caller's contract at runtime, a classic LSP violation caused directly by an unsegregated interface.
**Cross-questions:** Can you fix that LSP breach without splitting `Worker`? (Only awkwardly, e.g., `canEat()` checks, which still leak subtype knowledge.)
**Trap:** Treating SOLID letters in isolation instead of explaining how ISP enforces LSP and enables clean DIP.

**[Hard] Suppose a payment or storage abstraction grows to 12 methods across 3 teams. How do you refactor it without breaking existing callers?**
Keep the legacy fat interface temporarily as a **composed bridge** (`interface LegacyStore extends Reader, Writer, AdminOperations {}`) so existing callers compile unchanged. Introduce narrow role interfaces (`Reader`, `Writer`) at new or refactored caller boundaries, migrate each client one PR at a time to accept the narrowest role it actually calls, and deprecate the fat composite interface once no caller references it.
**Cross-questions:** How does Python's `typing.Protocol` simplify this migration compared to Java? (Existing concrete classes satisfy the new narrow `Protocol` immediately with zero edits to the implementers.)
**Trap:** Splitting 12 methods into 12 one-method interfaces (`FindByIdable`, `Saveable`, etc.) when one client always calls 4 related methods together.

## 7. Takeaways & Connections

- ISP means **client-centric contracts**: never force a caller or implementer to depend on methods it does not use.
- `UnsupportedOperationException`, `NotImplementedError`, and silent no-op methods are the clearest smells of a fat interface.
- Group methods that serve the same client role together so you get cohesive narrow interfaces without single-method clutter.
- Patterns that embody ISP: [Adapter](../03-design-patterns/02-structural/adapter-pattern.md) to present a narrow role over a wide legacy API, and [Facade](../03-design-patterns/02-structural/facade-pattern.md) to expose a small client-specific surface.
- Previous: [Liskov Substitution](03-liskov-substitution.md). Next: [Dependency Inversion](05-dependency-inversion.md).
- Adjacent SOLID lessons: [Single Responsibility](01-single-responsibility.md), [Liskov Substitution](03-liskov-substitution.md), [Dependency Inversion](05-dependency-inversion.md).
- Methodology & problems: [Verbs to Methods and Interfaces](../00-methodology/04-verbs-to-methods-and-interfaces.md), [LRU Cache](../06-problems/02-frequent-problems/13-design-lru-cache.md), [Pub-Sub Messaging System](../06-problems/03-domain-specific/23-design-pub-sub.md).
