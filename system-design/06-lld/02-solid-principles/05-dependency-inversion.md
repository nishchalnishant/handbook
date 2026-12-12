---
module: "System Design / Low-Level Design"
topic: "Dependency Inversion Principle (DIP)"
subtopic: "Inverting compile-time dependencies, abstractions owned by high-level policy, Dependency Injection vs DIP, composition root"
prerequisites: ["02-open-closed.md", "04-interface-segregation.md"]
difficulty: "beginner"
tags: ["lld", "solid", "dip", "dependency-injection", "testing"]
status: "unread"
---

# Dependency Inversion Principle (DIP)

```mermaid
flowchart LR
    subgraph "Before DIP (tight coupling)"
        OS1["OrderService (High-Level)"] -->|"new MySQLDatabase()"| DB1["MySQLDatabase (Low-Level)"]
    end
    subgraph "After DIP (inverted dependency)"
        OS2["OrderService (High-Level)"] -->|"depends on"| IF["OrderRepository (Abstraction)"]
        DB2["MySQLDatabase (Low-Level)"] -->|"implements"| IF
        DB3["InMemoryRepository (Test Fake)"] -->|"implements"| IF
    end
```

This lesson explains why high-level business logic should never instantiate concrete infrastructure directly, how DIP inverts source-code dependencies, and how DIP differs from Dependency Injection (DI).

## 1. The Problem & Intuition

[Interface Segregation](04-interface-segregation.md) gives you narrow contracts; DIP decides who owns them and which way the source-code arrows point. Imagine an `OrderService` that calls `new MySQLDatabase()` and `new GmailEmailSender()` inside its methods. When product asks to migrate from Gmail to SendGrid, or switch tests to an in-memory store, you have to edit `OrderService`, the core business policy class, just to swap plumbing. Worse, you cannot unit-test order validation without spinning up a live MySQL instance or triggering real emails.

Mental model: an AC wall socket standard. Your laptop (high-level policy) depends on a standard power-adapter interface, not on the specific power plant or wall wiring (low-level detail). Different countries (implementations) conform to the socket contract without changing the laptop.

## 2. First-Principles Mechanics

**Statement (two rules):**
1. *High-level modules should not depend on low-level modules. Both should depend on abstractions.*
2. *Abstractions should not depend on details. Details should depend on abstractions.*

Why is it called **Inversion**? At runtime, control still flows from `OrderService` down into `MySQLDatabase`. Without DIP, the source-code `import` / dependency arrow points the same way (`OrderService -> MySQLDatabase`). With DIP, `OrderService` defines the `OrderRepository` interface it needs (owned by the domain package), and `MySQLDatabase` implements it, so the **source-code dependency arrow points upward** (`MySQLDatabase -> OrderRepository`), inverting traditional layered coupling.

### DIP vs Dependency Injection (DI) vs IoC Container

| Concept | What It Is | Example |
|---|---|---|
| **DIP** (Principle) | Policy and detail both depend on an abstraction | `OrderService` depends on `OrderRepository` interface |
| **DI** (Technique) | Passing dependencies from outside (constructor/setter) | `new OrderService(repo)` instead of `new MySQLRepo()` inside |
| **IoC Container** (Framework) | Automates object graph wiring at startup | Spring, Guice, FastAPI `Depends` |

Note the critical distinction: **DI without an abstraction still violates DIP**. Writing `public OrderService(MySQLDatabase db)` uses constructor injection, yet `OrderService` remains hardwired to MySQL.

### Where `new` belongs: the Composition Root

Concrete instantiation does not disappear: it moves to one outer boundary called the **Composition Root** (`main()`, application bootstrap, or DI container config), where concrete implementations (`PostgresOrderRepository`, `SendGridEmailSender`) are constructed and injected into high-level services.

## 3. Worked Numerical / Trace Example

Trace an `OrderService` that relies on **3 infrastructure collaborators** (`OrderRepository`, `PaymentGateway`, `EmailSender`) across **50 unit tests** and **1 vendor swap** (Gmail $\rightarrow$ SendGrid):

| Metric | Without DIP (`new` inside `OrderService`) | With DIP (Constructor-injected interfaces) |
|---|---|---|
| Edits inside `OrderService` to swap Gmail $\rightarrow$ SendGrid | **3+ call sites** + imports inside business logic | **0 edits** in `OrderService`; **1 line** in Composition Root |
| Per-test latency (DB + HTTP + SMTP round-trip vs fake) | ~150 ms per test | <0.1 ms per test (in-memory fakes) |
| Total 50-test suite runtime | $50 \times 150\text{ ms} = 7{,}500\text{ ms}$ (**7.5 s**, network-flaky) | $50 \times 0.1\text{ ms} \approx 5\text{ ms}$ (deterministic, offline) |
| External accounts/containers needed in CI | 3 (MySQL + Stripe sandbox + SMTP) | **0** for unit suite |

Inverting those 3 dependencies reduces `OrderService` vendor-swap edits to zero and cuts unit-suite execution time by more than 1,000x.

## 4. Minimal Code / Config / Execution Pattern

### Java (Constructor Injection + Composition Root)

```java
import java.util.HashMap;
import java.util.Map;

// 1. Abstractions owned by high-level domain layer
interface OrderRepository {
    void save(String orderId, double amount);
    Double findAmount(String orderId);
}

interface EmailSender {
    void send(String to, String message);
}

// 2. Low-level details implement the abstractions
class MySQLOrderRepository implements OrderRepository {
    @Override public void save(String orderId, double amount) { /* JDBC INSERT */ }
    @Override public Double findAmount(String orderId) { return null; }
}

class InMemoryOrderRepository implements OrderRepository {
    private final Map<String, Double> store = new HashMap<>();
    @Override public void save(String orderId, double amount) { store.put(orderId, amount); }
    @Override public Double findAmount(String orderId) { return store.get(orderId); }
}

class SendGridEmailSender implements EmailSender {
    @Override public void send(String to, String message) {
        System.out.println("SendGrid -> " + to + ": " + message);
    }
}

// 3. High-level policy depends ONLY on abstractions
class OrderService {
    private final OrderRepository repository;
    private final EmailSender emailSender;

    public OrderService(OrderRepository repository, EmailSender emailSender) {
        this.repository = repository;
        this.emailSender = emailSender;
    }

    public void placeOrder(String orderId, String email, double amount) {
        if (amount <= 0) throw new IllegalArgumentException("Amount must be positive");
        repository.save(orderId, amount);
        emailSender.send(email, "Confirmed order " + orderId);
    }
}

// 4. Composition Root wires concretes once at the edge
class Main {
    public static void main(String[] args) {
        OrderService prod = new OrderService(new MySQLOrderRepository(), new SendGridEmailSender());
        prod.placeOrder("ORD-1", "alice@example.com", 99.0);
    }
}
```

### Python (`typing.Protocol` + Test Fake)

```python
from __future__ import annotations

from typing import Protocol


class OrderRepository(Protocol):
    def save(self, order_id: str, amount: float) -> None: ...
    def get(self, order_id: str) -> float | None: ...


class EmailSender(Protocol):
    def send(self, to: str, body: str) -> None: ...


class OrderService:
    def __init__(self, repo: OrderRepository, emailer: EmailSender) -> None:
        self._repo = repo
        self._emailer = emailer

    def place_order(self, order_id: str, email: str, amount: float) -> None:
        if amount <= 0:
            raise ValueError("Amount must be positive")
        self._repo.save(order_id, amount)
        self._emailer.send(email, f"Confirmed {order_id}")


class InMemoryOrderRepo:
    def __init__(self) -> None:
        self.rows: dict[str, float] = {}

    def save(self, order_id: str, amount: float) -> None:
        self.rows[order_id] = amount

    def get(self, order_id: str) -> float | None:
        return self.rows.get(order_id)


class FakeEmailSender:
    def __init__(self) -> None:
        self.sent: list[tuple[str, str]] = []

    def send(self, to: str, body: str) -> None:
        self.sent.append((to, body))


if __name__ == "__main__":
    repo = InMemoryOrderRepo()
    emailer = FakeEmailSender()
    service = OrderService(repo, emailer)
    service.place_order("ORD-42", "alice@example.com", 49.95)
    assert repo.get("ORD-42") == 49.95
    assert emailer.sent == [("alice@example.com", "Confirmed ORD-42")]
```

## 5. Failure Modes, Tradeoffs & Production Reality

| Failure Mode | Symptom | Root Cause | Production Fix |
|---|---|---|---|
| `new Concrete()` inside services | Cannot mock DB/HTTP in tests | High-level module instantiates low-level detail | Pass abstraction via constructor injection |
| DI with concrete type | Constructor takes `MySQLDatabase` directly | Confused DI with DIP | Type parameter as `OrderRepository` interface |
| Leaky abstraction | `OrderRepository` returns `java.sql.ResultSet` | Abstraction depends on low-level detail | Return domain objects (`Order`, `Money`) |
| Static global helpers | `EmailUtil.send(...)` called statically | Hidden concrete dependency | Wrap behind instance interface (`EmailSender`) |
| Service-locator anti-pattern | Passing `Container.resolve(...)` everywhere | Hides true dependencies until runtime crash | Prefer explicit constructor parameters |
| Over-abstracting stable libs | Creating `IMath` or `IStringHelper` | Applying DIP to unchanging utilities | Invert only volatile/I/O/external boundaries |

What breaks first in practice: **leaky abstractions and static singletons**. Teams create an interface like `DatabaseGateway` but leak SQL-specific exceptions or `ResultSet` types in its signatures, or leave `Config.getInstance()` / `Metrics.record()` static calls scattered through business logic, which makes both vendor swaps and isolated parallel unit tests break immediately.

## 6. Interview Angles

**[Easy] Explain the Dependency Inversion Principle with an example.**
High-level business logic should not depend directly on low-level infrastructure; both should depend on an abstraction. For example, `OrderService` should depend on a `PaymentGateway` interface rather than instantiating `StripeClient` directly. That lets you swap `StripeClient` for `AdyenClient` or a `FakePaymentGateway` in unit tests without editing `OrderService`.
**Cross-questions:** Where does `new StripeClient()` actually live? (In the composition root / `main` / DI config.)
**Trap:** Saying "DIP just means passing arguments into the constructor"; if you pass `StripeClient` directly instead of an interface, you have DI without DIP.

**[Medium] What is the difference between DIP, Dependency Injection (DI), and Inversion of Control (IoC)?**
DIP is the architectural *principle* that policy and detail both depend on an abstraction owned by the policy. DI is the *pattern* of supplying those dependencies from outside (via constructor, method, or setter) rather than calling `new` internally. IoC is the broader *control-flow shift*, often implemented by a framework like Spring or FastAPI—where the container/framework instantiates and wires the object graph and invokes your callbacks.
**Cross-questions:** Why is constructor injection preferred over field/setter injection? (Required dependencies are explicit, immutable via `final`, and objects cannot be constructed half-wired.)
**Trap:** Treating DIP and Spring annotations (`@Autowired`) as synonymous; DIP works cleanly in plain Java or Python with zero frameworks.

**[Hard] Your `OrderRepository` interface throws `SQLException` and accepts a `Connection` object. Does this satisfy DIP?**
No—it violates the second clause of DIP: *"Abstractions should not depend on details; details should depend on abstractions."* Exposing `SQLException` or `Connection` forces every implementation (including MongoDB, HTTP, or an in-memory test fake) to fake SQL concepts and forces `OrderService` to handle SQL details. Define domain-level methods (`save(Order)`, throwing a domain `StorageException`) and let the SQL adapter translate `SQLException` internally.
**Cross-questions:** How do DIP and [Interface Segregation](04-interface-segregation.md) reinforce each other at package boundaries?
**Trap:** Putting the interface inside the `mysql` infrastructure package instead of the domain package; the abstraction must be owned by the caller's layer.

## 7. Takeaways & Connections

- Depend on abstractions (`interface`, `Protocol`) owned by the high-level domain layer, never on concrete I/O classes.
- Use **constructor injection** to make dependencies explicit and keep concrete `new` calls isolated in the **Composition Root**.
- Never confuse DI (a wiring mechanism) with DIP (abstractions decoupling policy from detail), and never leak SQL/HTTP types into domain interfaces.
- Previous: [Interface Segregation](04-interface-segregation.md). Related: [Open/Closed](02-open-closed.md) (DIP is what makes the extension point pluggable), [Single Responsibility](01-single-responsibility.md).
- Patterns that embody DIP: [Abstract Factory](../03-design-patterns/01-creational/abstract-factory-pattern.md) and [Factory](../03-design-patterns/01-creational/factory-pattern.md) to build concretes behind an abstraction, [Adapter](../03-design-patterns/02-structural/adapter-pattern.md) to make a vendor SDK satisfy your interface, [Bridge](../03-design-patterns/02-structural/bridge-pattern.md) to keep abstraction and implementation hierarchies independent.
- Patterns & problems: [Factory Pattern](../03-design-patterns/01-creational/factory-pattern.md), [Strategy Pattern](../03-design-patterns/03-behavioral/strategy-pattern.md), [Notification System](../06-problems/02-frequent-problems/16-design-notification-system.md), [Logger Library](../06-problems/03-domain-specific/19-design-logger-library.md).
