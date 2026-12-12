---
module: "System Design / Low-Level Design"
topic: "Adapter Pattern"
subtopic: "Converting an incompatible third-party or legacy interface into the target contract via object composition"
prerequisites: ["../../02-solid-principles/02-open-closed.md", "../../02-solid-principles/05-dependency-inversion.md"]
difficulty: "beginner"
tags: ["lld", "design-patterns", "structural", "adapter", "legacy-integration"]
status: "unread"
---

# Adapter Pattern

```mermaid
classDiagram
    class PaymentGateway {
        <<interface>>
        +charge(double amount, String currency)
    }
    class CheckoutService {
        -PaymentGateway gateway
        +checkout(Order order)
    }
    class RazorpayAdapter {
        -RazorpayClient razorpayClient
        +charge(double amount, String currency)
    }
    class RazorpayClient {
        +initiatePayment(RazorpayRequest request)
    }
    PaymentGateway <|.. RazorpayAdapter
    RazorpayAdapter o-- RazorpayClient : "adapts"
    CheckoutService ..> PaymentGateway : "uses"
```

## 1. The Problem & Intuition

Your `CheckoutService` already talks to a clean `PaymentGateway.charge(amount, currency)` interface. Product integrates Razorpay, whose third-party SDK exposes `razorpayClient.initiatePayment(RazorpayRequest)`—expecting amounts in paise (`int`) rather than rupees (`double`) and an uppercase currency code. You cannot modify Razorpay's SDK, and rewriting `CheckoutService` breaks every caller:

```java
class CheckoutService {
    public void checkout(Order order) {
        RazorpayRequest req = new RazorpayRequest();
        req.setAmount((int) (order.getAmount() * 100));
        req.setCurrencyCode(order.getCurrency().toUpperCase());
        razorpayClient.initiatePayment(req);
    }
}
```

Three things break immediately. `CheckoutService` violates Single Responsibility by mixing checkout flow with Razorpay-specific unit conversion. It becomes tightly coupled to one vendor SDK—switching to Stripe forces another core rewrite. And you cannot unit-test checkout without testing vendor translation rules beside it.

The **Adapter pattern** solves this by placing a thin translator class between your code and the incompatible dependency, matching the exact travel power plug analogy: your laptop plug and the foreign wall socket stay unchanged while the adapter converts the interface in between.

## 2. First-Principles Mechanics

Three participants carry the pattern:

- **Target (`PaymentGateway`)**: the interface your core domain already expects.
- **Adaptee (`RazorpayClient`, `LegacyLogger`)**: the third-party or legacy class with an incompatible signature or data model.
- **Adapter (`RazorpayAdapter`)**: implements `Target` and holds a reference to `Adaptee`, translating incoming arguments into the adaptee's calls and mapping responses or exceptions back.

### Object adapter vs class adapter

Java and most modern languages favor the **object adapter** (composition: holding an `Adaptee` field) over the **class adapter** (multiple inheritance: subclassing both `Target` and `Adaptee`). Composition works when `Adaptee` is `final`, works with subclasses of `Adaptee`, and avoids diamond inheritance issues (class adapters require C++-style multiple inheritance or single-class inheritance constraints).

### Adapter vs Facade vs Decorator vs Proxy

| Pattern | Interface Changed? | Objects Wrapped | Primary Intent |
|---|---|---|---|
| **Adapter** | Yes (existing -> expected) | Usually 1 | Make incompatible interfaces collaborate |
| [Facade](facade-pattern.md) | Yes (new simplified API) | Many subsystem classes | Hide multi-service orchestration complexity |
| [Decorator](decorator-pattern.md) | No (identical contract) | 1 (recursive chain) | Dynamically stack extra behavior |
| [Proxy](proxy-pattern.md) | No (identical contract) | 1 (often internal) | Control access (lazy load, auth, cache, RPC stub) |

In the JDK, `java.io.InputStreamReader` adapts byte-oriented `InputStream` to character-oriented `Reader`, and `Arrays.asList()` adapts an array to `List`. In distributed migrations, Adapters implement the translation boundary inside the [Strangler Fig](../../../09-patterns/03-migration-and-pitfalls/01-strangler-fig.md) pattern so legacy modules plug into new services untouched.

## 3. Worked Numerical / Trace Example

Trace of `CheckoutService.checkout(Order(amount=499.50, currency="inr"))` through `RazorpayAdapter`:

| Step | Component | Input | Action / Translation | Output / State |
|---|---|---|---|---|
| 1 | `CheckoutService` | `Order(499.50, "inr")` | Calls `gateway.charge(499.50, "inr")` | Unaware of Razorpay |
| 2 | `RazorpayAdapter` | `(499.50, "inr")` | Converts rupees -> paise (`49950`) and `"inr"` -> `"INR"` | Builds `RazorpayRequest` |
| 3 | `RazorpayClient` | `RazorpayRequest(49950, "INR")` | Calls `initiatePayment(req)` | Charges 499.50 INR |

Compare edit blast radius when adding Stripe: without Adapter, you open `CheckoutService` and add vendor branches (`if/else`); with Adapter, `CheckoutService` touches **0 lines**, and you add one `StripeAdapter` class (~15 lines) implementing `PaymentGateway`.

## 4. Minimal Code / Config / Execution Pattern

```java
// 1. Target interface expected by core business logic
interface PaymentGateway {
    void charge(double amount, String currency);
}

// 2. Third-party Adaptee (cannot be modified)
class RazorpayRequest {
    int amountInPaise;
    String currencyCode;
}

class RazorpayClient {
    public void initiatePayment(RazorpayRequest req) {
        System.out.println("Razorpay charged " + req.amountInPaise + " " + req.currencyCode);
    }
}

// 3. Object Adapter — implements Target, composes Adaptee
class RazorpayAdapter implements PaymentGateway {
    private final RazorpayClient client;

    public RazorpayAdapter(RazorpayClient client) {
        this.client = client;
    }

    @Override
    public void charge(double amount, String currency) {
        RazorpayRequest req = new RazorpayRequest();
        req.amountInPaise = (int) Math.round(amount * 100);
        req.currencyCode = currency.toUpperCase();
        client.initiatePayment(req);
    }
}

// 4. Legacy logging adapter example
interface Logger {
    void log(String level, String message);
}

class LegacyLogger {
    public void writeLog(int severity, String msg) {
        System.out.println("[" + severity + "] " + msg);
    }
}

class LegacyLoggerAdapter implements Logger {
    private final LegacyLogger legacy;

    public LegacyLoggerAdapter(LegacyLogger legacy) {
        this.legacy = legacy;
    }

    @Override
    public void log(String level, String message) {
        int severity = "ERROR".equals(level) ? 1 : "WARN".equals(level) ? 2 : 3;
        legacy.writeLog(severity, message);
    }
}
```

Python equivalent using structural `Protocol` typing:

```python
from typing import Protocol


class PaymentGateway(Protocol):
    def charge(self, amount: float, currency: str) -> str: ...


class RazorpayClient:
    def initiate_payment(self, amount_paise: int, currency_code: str) -> str:
        return f"Razorpay:{amount_paise}:{currency_code}"


class RazorpayAdapter:
    def __init__(self, client: RazorpayClient) -> None:
        self._client = client

    def charge(self, amount: float, currency: str) -> str:
        return self._client.initiate_payment(round(amount * 100), currency.upper())


class CheckoutService:
    def __init__(self, gateway: PaymentGateway) -> None:
        self._gateway = gateway

    def checkout(self, amount: float, currency: str) -> str:
        return self._gateway.charge(amount, currency)
```

## 5. Failure Modes, Tradeoffs & Production Reality

| Failure Mode | Symptom | Root Cause | Fix |
|---|---|---|---|
| Adapter accumulates business logic | Discount rules or retries live inside `RazorpayAdapter` | Treating Adapter as a service layer | Keep Adapter strictly as a stateless signature/data translator |
| Leaky vendor exceptions | `CheckoutService` catches `RazorpaySDKException` | Adapter lets vendor errors bubble untranslated | Map vendor exceptions to domain errors (`PaymentFailedException`) |
| Adapter chains | `AdapterA` wrapping `AdapterB` wrapping `Adaptee` | Retrofitting interfaces across multiple rewrites | Collapse chains into one clean adapter or refactor internal contract |
| Silent precision loss | `(int)(amount * 100)` truncates `$19.99` to `1998` cents | Floating-point binary representation rounding error | Use `BigDecimal` / integer minor units (`cents`) across domain boundary |
| Two-way coupling | Adapter reads private state or config of both sides | Passing whole domain `Order` into vendor adapter | Narrow `Target` parameters to primitives/value objects |

**What breaks first in practice:** **leaky error and precision semantics**, not method signatures. A signature adapter looks clean in a diagram, then leaks a vendor-specific timeout exception or truncates `19.99 * 100` floating-point arithmetic in production. Always translate errors and units at the adapter boundary.

### When not to use it

Do not write an Adapter for an interface you control: change the interface instead. Skip it when the mismatch is semantic rather than syntactic (sync versus async, at-most-once versus at-least-once), because a wrapper will hide the difference and the bug shows up in production. If one wrapper starts to coordinate many subsystem calls, it has become a Facade, and if it adds behaviour such as retries or caching on the same contract, it is a Decorator or Proxy. Adapters per vendor also multiply quickly, so keep each one thin and test it against recorded vendor responses.

## 6. Interview Angles

**[Easy] What problem does Adapter solve, and give a real-world JDK or production example?**
Adapter converts an existing incompatible interface (`Adaptee`) into the interface (`Target`) your application expects, without modifying either side. Classic examples: `InputStreamReader` adapting byte `InputStream` to character `Reader`, or wrapping Razorpay's `initiatePayment(RazorpayRequest)` behind an internal `PaymentGateway.charge(amount, currency)` interface.
**Cross-questions to expect:** Why wrap the adaptee instead of editing it? What does the adapter own?
**Trap:** Putting business logic (pricing, retries, persistence) inside the adapter instead of pure translation.

**[Medium] Compare Adapter vs Facade vs Decorator, and Object Adapter vs Class Adapter.**
Adapter changes one incompatible interface to match a target interface; Facade invents a *new simplified* interface over many subsystem classes; Decorator *preserves* the exact interface while stacking extra behavior. Object Adapter uses composition (preferred in Java/Python because it works with subclasses and `final` classes); Class Adapter uses inheritance and cannot wrap an adaptee's subclasses dynamically.
**Cross-questions to expect:** How does Adapter support Open/Closed and Dependency Inversion? When is a two-way adapter justified?
**Trap:** Confusing Facade ("simplify 5 services") with Adapter ("translate 1 incompatible contract").

**[Hard] You integrate three payment providers (Stripe sync, Razorpay async webhook, Adyen) behind `PaymentGateway`. Where does Adapter stop?**
Adapters normalize method names, field formats, currency units (`BigDecimal` -> minor units), and vendor exceptions into domain `PaymentResult` / `PaymentError`. However, semantic mismatches—like sync vs async webhook confirmation or idempotency semantics—cannot be papered over by a thin adapter alone; the `Target` contract itself must explicitly model `PENDING` states and idempotency keys rather than pretending an async gateway is synchronous.
**Cross-questions to expect:** How does Adapter interact with the Strangler Fig migration pattern? How do you test adapters against third-party SDK updates?
**Trap:** Forcing a fundamentally asynchronous provider behind a blocking synchronous `void charge()` interface and hiding dropped callbacks.

## 7. Takeaways & Connections

- Adapter translates **one existing incompatible interface** into the **Target contract** your core domain already speaks.
- Prefer **object adapters (composition)** over class adapters; translate exceptions and units cleanly at the boundary.
- Keep adapters thin—no domain logic—and do not mask incompatible async/sync semantics behind a misleading signature.
- Siblings: [Facade](facade-pattern.md) (simplifies many classes), [Decorator](decorator-pattern.md) (adds behavior, same interface), [Proxy](proxy-pattern.md) (controls access, same interface), [Bridge](bridge-pattern.md) (upfront dual-hierarchy split).
- Principles & method: [Open/Closed](../../02-solid-principles/02-open-closed.md), [Dependency Inversion](../../02-solid-principles/05-dependency-inversion.md), [Spotting the pattern](../../00-methodology/05-spotting-the-pattern.md), [LLD template](../../../07-interview-templates/01-frameworks/02-lld-template.md), [Strangler Fig](../../../09-patterns/03-migration-and-pitfalls/01-strangler-fig.md).
- Condensed book notes: [Adapter (Dive Into Design Patterns)](../../../08-reference/book-notes/dive-into-design-patterns/05-structural/01-adapter.md).
