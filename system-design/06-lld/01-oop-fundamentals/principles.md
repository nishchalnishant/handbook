---
module: "System Design / Low-Level Design"
topic: "OOP Design Principles"
subtopic: "Composition vs inheritance, DRY, KISS, YAGNI, Law of Demeter"
prerequisites: ["introduction.md", "four-pillars.md"]
difficulty: "intermediate"
tags: ["lld", "oop", "composition-over-inheritance", "dry", "kiss", "yagni", "law-of-demeter"]
status: "unread"
---

# OOP Design Principles

```mermaid
flowchart TD
    A["New requirement arrives"] --> B{"Is the code copied elsewhere?"}
    B -->|"yes, 2nd real use"| C["DRY: extract one source of truth"]
    B -->|"no"| D{"Is the abstraction needed today?"}
    D -->|"no"| E["YAGNI / KISS: keep it simple"]
    D -->|"yes"| F{"Relationship is IS-A forever?"}
    F -->|"yes"| G["Inheritance"]
    F -->|"no"| H["Composition + delegation"]
    G --> I["Law of Demeter: do not expose internals"]
    H --> I
```

## 1. The Problem & Intuition

The four pillars tell you what tools exist; they do not tell you when to use them. Teams without judgment produce three recurring messes. A tax rate hard-coded in five services drifts when one copy is missed (duplication). A `Strategy` plus `Factory` is built to add two numbers (speculative complexity). A cashier method reaches `customer.getWallet().getMoney().deduct(x)` and breaks when `Wallet` is refactored (reaching through strangers). And underneath all of them sits the biggest call in LLD: should this class inherit or hold a collaborator?

These principles are the decision rules. They are heuristics with known tensions, not laws, and an interviewer is usually probing whether you can apply them and also say when they conflict. The common goal is maintainability: code a reasonable engineer can understand, change, and test six months later.

## 2. First-Principles Mechanics

### IS-A vs HAS-A, and why composition is the default

Inheritance couples a child to its parent's implementation, not only its interface. The child inherits every field and method, so any change in the parent can ripple into every subclass (the fragile base class problem), and the parent is fixed at compile time. Composition holds a collaborator behind an interface: you can swap it at runtime, test with a fake, and combine behaviours from several sources. Java also forbids multiple class inheritance, so composition is the way to combine unrelated behaviours without the diamond problem.

Use inheritance only when the relationship is IS-A today and permanently: `Dog` IS-A `Animal`, `SavingsAccount` IS-A `BankAccount`. Prefer composition when:

1. The relationship is HAS-A (`Car` has an `Engine`; `Logger` is not a `File`).
2. You want to swap behaviour at runtime (a `PaymentService` holding a `PaymentGateway` can switch Stripe, PayPal, Razorpay).
3. The parent is not designed for extension; inheriting to reuse one helper couples you to the whole class.
4. You need several unrelated behaviours.

Famous misuses: `Stack extends Vector` in the JDK exposes `insertElementAt` on a stack; `Square extends Rectangle` breaks the substitution of independent `setWidth/setHeight` (see [Liskov](../02-solid-principles/03-liskov-substitution.md)); `Penguin extends Bird` with a `fly()` that throws.

### The four heuristics

| Principle | Rule | Analogy | Failure when ignored |
|---|---|---|---|
| DRY | Each piece of knowledge has one authoritative representation | Update one address record, not 10 forms | Fix in one copy, bug survives in another |
| KISS | Simplest solution that correctly works | Fixed blade vs Swiss Army knife for a rope | Patterns and layers hide a trivial task |
| YAGNI | Build only what is needed now | No garage before you own a car | Dead code that must still be maintained and tested |
| Law of Demeter | Call only: yourself, parameters, objects you created, your direct fields | Cashier says "that is \$45", not "open your wallet" | Callers coupled to internal structure of strangers |

### When they conflict

- **DRY vs KISS:** removing duplication may need an abstraction harder to read than the duplication. Keep the duplication then.
- **DRY vs YAGNI:** extracting a reusable component "just in case" violates YAGNI. Extract at the second real use.
- **Demeter vs fluent APIs:** `StringBuilder.append("a").append("b")` is fine because every call returns the same object, not a different stranger you traverse into.

## 3. Worked Numerical / Trace Example

### DRY: counting edit sites

The 18% tax calculation is copied into `OrderService` and `InvoiceService`, plus 3 other services (5 copies). The rate becomes 12%.

1. Duplicated: 5 edits; one missed copy still charges 18%, a silent bug.
2. Single `TaxCalculator.TAX_RATE`: 1 edit. Check: on a 1,000 order, old tax = 1,000 * 0.18 = 180; new = 1,000 * 0.12 = 120, identical in all 5 call sites because they delegate.

### Demeter: counting types a method depends on

`processPayment` does `customer.getWallet().getMoney().deduct(amount)`.

1. Types it knows about: `Customer`, `Wallet`, `Money` = 3 types, 2 getters exposed on the public API.
2. If `Wallet` is refactored to `PaymentInstrument`, this method and every similar caller breaks.
3. After `customer.pay(amount)`: it knows 1 type (`Customer`); `Wallet` and `Money` can change freely. Dependency count 3 to 1. The same applies to `order.getCustomer().getAddress().getCity()` (3 types) vs `order.getCustomerCity()` (1).

### Composition vs inheritance: classes after a requirement

Requirement: add `SmsNotifier` and `PushNotifier` that each may be logged or retried. With inheritance on `Notifier`: 2 channels x {plain, logged, retried, logged+retried} = 8 subclasses. With composition (`Notifier` interface plus `LoggingNotifier` and `RetryingNotifier` wrappers): 2 channels + 2 wrappers = 4 classes, and combinations are assembled at construction time.

## 4. Minimal Code / Config / Execution Pattern

DRY and KISS:

```java
// DRY: one authoritative source
class TaxCalculator {
    static final double TAX_RATE = 0.18;
    static double calculateTax(double amount) { return amount * TAX_RATE; }
}

class OrderService {
    double calculateTax(double amount) { return TaxCalculator.calculateTax(amount); }
}

class InvoiceService {
    double calculateTax(double amount) { return TaxCalculator.calculateTax(amount); }
}

// KISS: no Strategy + Factory to add two numbers
static double add(double a, double b) {
    return a + b;
}
```

YAGNI (build what exists today):

```java
class UserService {
    User createUser(String name, String email) {
        return new User(name, email);
    }
    // createUserInTenant / createUserFromLdap: add when a real customer needs them
}
```

Law of Demeter:

```java
// Violation: cashier reaches customer -> wallet -> money
void processPayment(Customer customer, double amount) {
    customer.getWallet().getMoney().deduct(amount);
}

// Tell, do not ask
void processPayment(Customer customer, double amount) {
    customer.pay(amount);
}

class Customer {
    private final Wallet wallet = new Wallet();
    void pay(double amount) { wallet.deduct(amount); }
}

// Same idea for chained getters
String city = order.getCustomerCity();

class Order {
    private final Customer customer;
    Order(Customer customer) { this.customer = customer; }
    String getCustomerCity() { return customer.getCity(); }
}
```

Composition (swappable collaborator):

```java
class Engine {
    String start() { return "Engine running."; }
    String stop()  { return "Engine off."; }
}

class Car {
    private final String model;
    private final Engine engine;
    Car(String model) { this.model = model; this.engine = new Engine(); }
    String startCar() { return model + ": " + engine.start(); }
}
```

Python equivalent with an injected collaborator and decorator-style wrappers:

```python
from typing import Protocol


class Notifier(Protocol):
    def send(self, to: str, msg: str) -> None: ...


class SmsNotifier:
    def send(self, to: str, msg: str) -> None:
        print(f"sms {to}: {msg}")


class LoggingNotifier:
    def __init__(self, inner: Notifier) -> None:
        self._inner = inner

    def send(self, to: str, msg: str) -> None:
        print("sending")
        self._inner.send(to, msg)


n: Notifier = LoggingNotifier(SmsNotifier())
n.send("alice", "hi")
```

## 5. Failure Modes, Tradeoffs & Reality

| Failure Mode | Symptom | Root Cause | Fix |
|---|---|---|---|
| Inheritance for reuse | Subclass inherits methods that make no sense (`Stack.insertElementAt`) | IS-A claimed to save code | Hold the collaborator; delegate |
| Fragile base class | Base-class edit breaks distant subclasses | Child depends on parent internals | Final/sealed base, or composition |
| Wrong DRY | Two unrelated rules merged because they look alike; one change forces the other | Dedup by text, not by knowledge | Duplicate until the second genuine reuse |
| Over-engineering | Interface plus factory with a single implementation | Ignoring KISS/YAGNI | Inline; abstract at the second variant |
| Demeter violation | `a.getB().getC().x()` chains | Getters expose internals | Tell-don't-ask method on the owner |
| Wrapper Demeter overcorrection | Dozens of trivial pass-through methods | Applying the rule to value objects/DTOs | Allow chaining on pure data and fluent builders |

What breaks first in practice: inheritance hierarchies. A base class gains one field for the needs of subclass A, and subclasses B and C silently inherit behaviour they never wanted. Duplication, by contrast, usually only hurts after a second change. Review hierarchies deeper than two levels and any subclass that overrides to throw or no-op.

## 6. Interview Angles

**[Easy] State DRY, KISS, YAGNI and the Law of Demeter with one example each.**
Model answer: DRY is one source of truth (tax rate in `TaxCalculator`). KISS is the simplest working solution (plain `add`, not Strategy plus Factory). YAGNI is building only today's feature (no LDAP login until required). Demeter is `customer.pay(x)` instead of `customer.getWallet().getMoney().deduct(x)`.
**Cross-questions to expect:** Which one fails most often in practice? Can following one violate another?
**Trap:** Presenting them as absolute rules; the strong answer names the conflicts.

**[Medium] When would you choose inheritance over composition?**
Model answer: When the relationship is a stable IS-A, the subtype honours the parent's full contract (Liskov), and I control the parent so it is designed for extension (template method in a framework base class is a good fit). Otherwise compose: it allows runtime swapping, easy faking in tests, and avoids the base-class coupling.
**Cross-questions to expect:** Give an example where IS-A held and then broke. How does Strategy relate?
**Trap:** Claiming inheritance is always bad. The claim is "default to composition", not "never inherit".

**[Hard] Your team has `NotificationSender` with subclasses for each of 3 channels times 4 behaviour combinations. How do you restructure, and how do you know it improved?**
Model answer: 12 subclasses grow multiplicatively. Introduce a `Notifier` interface with 3 channel implementations and wrapper decorators (`Logging`, `Retrying`), 5 classes total, assembled at construction. Improvement is measurable: class count drops from 12 to 5 (adding a 4th channel adds 1 class, not 4), and each class has one reason to change and is unit-testable alone. See the [decorator pattern](../03-design-patterns/README.md).
**Cross-questions to expect:** How do you keep wrapper order from mattering? What if channels share a lot of code?
**Trap:** Introducing the wrappers without removing the old hierarchy, leaving both.

## 7. Takeaways & Connections

- Default to composition; use inheritance only for permanent, contract-honouring IS-A.
- DRY is about knowledge, not text; extract at the second real use.
- KISS and YAGNI guard against speculative layers; Demeter limits what a caller must know.
- All four are heuristics: state the tension (DRY/KISS, DRY/YAGNI, Demeter/fluent APIs) when asked.

Related: [introduction.md](introduction.md), [four-pillars.md](four-pillars.md), [SOLID principles](../02-solid-principles/README.md) (the formal versions of these ideas), [design patterns](../03-design-patterns/README.md), and the interview procedure in the [LLD template](../../07-interview-templates/01-frameworks/02-lld-template.md).
