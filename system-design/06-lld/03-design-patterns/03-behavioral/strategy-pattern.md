---
module: "System Design / Low-Level Design"
topic: "Strategy Pattern"
subtopic: "Interchangeable algorithms behind an interface, injected into a context"
prerequisites: ["../../02-solid-principles/02-open-closed.md"]
difficulty: "beginner"
tags: ["lld", "design-patterns", "behavioral", "strategy", "ocp"]
status: "unread"
---

# Strategy Pattern

```mermaid
classDiagram
    class PaymentStrategy {
        <<interface>>
        +pay(double amount)
    }
    class ShoppingCart {
        -PaymentStrategy paymentStrategy
        +setPaymentStrategy(PaymentStrategy s)
        +checkout(double amount)
    }
    PaymentStrategy <|.. CreditCardStrategy
    PaymentStrategy <|.. PayPalStrategy
    PaymentStrategy <|.. CryptoStrategy
    ShoppingCart o-- PaymentStrategy
```

## 1. The Problem & Intuition

You have a `PaymentProcessor` that handles Stripe. Product asks for PayPal, then crypto, then bank transfer. The quick fix is a branch on a type string:

```java
class PaymentProcessor {
    public void pay(String paymentType, double amount) {
        if (paymentType.equals("STRIPE")) {
            // 20 lines of Stripe SDK setup and API calls
        } else if (paymentType.equals("PAYPAL")) {
            // 20 lines of PayPal OAuth and API calls
        } else if (paymentType.equals("CRYPTO")) {
            // 20 lines of wallet address resolution and broadcast
        }
        // 4th type: edit this method
    }
}
```

Four things break as this grows. Every new type edits the class, so it is never closed for modification (OCP violation). The class knows the internals of every provider (SRP violation). You cannot test Stripe logic without compiling PayPal and crypto logic beside it. And a bug introduced while adding PayPal can break the already-working Stripe path, because they share one method body.

The constraint is that the algorithm (how to pay) must be swappable without changing the class that uses it. The **Strategy pattern** defines a family of algorithms, encapsulates each behind one interface, and makes them interchangeable, so the algorithm varies independently of the client. The mental model is a GPS with buttons for Fastest, Shortest, and Avoid Tolls: the GPS calls `getRoute()` and the chosen strategy figures out the path. Adding "Avoid Highways" adds a class, not a rewrite.

## 2. First-Principles Mechanics

Three participants carry the pattern:

- **Strategy interface** (`PaymentStrategy.pay(amount)`) is the contract every algorithm fulfils.
- **Concrete strategies** (`CreditCardStrategy`, `PayPalStrategy`, `CryptoStrategy`) each own one algorithm and the data it needs (card number, email).
- **Context** (`ShoppingCart`) holds a reference to the interface, never to a concrete class, and delegates with no branching. The strategy arrives by constructor (fixed for the object's life) or by setter (swappable at runtime).

Adding the fourth payment type is one new class and zero edits to the context. That is the Open/Closed Principle realised through composition (see [Open/Closed](../../02-solid-principles/02-open-closed.md)).

### Strategy versus its neighbours

| Pattern | Who chooses the variant | Mechanism | Swappable at runtime | Distinguishing trait |
|---|---|---|---|---|
| Strategy | The client (or DI config) | Composition | Yes | Pure algorithm; stable for the task |
| [State](state-pattern.md) | The object itself, on transitions | Composition | Yes, automatically | States know each other and trigger transitions |
| [Template Method](template-method-pattern.md) | Compile time (subclass) | Inheritance | No | Skeleton fixed in the base class; subclass fills steps |
| [Command](command-pattern.md) | The invoker's caller | Composition | Yes | Bundles receiver plus arguments as a deferred, storable request; supports undo/queue |
| Plain `if/else` | The context | Branching | Yes | Fine for two stable variants; costly at 3+ or when variants grow |

Strategy versus Template Method is composition against inheritance: Strategy replaces the whole algorithm and can change while running; Template Method freezes the order of steps and lets subclasses override some. Strategy versus State is about who drives change: if the client picks it and it stays put, it is Strategy; if the object flips behaviour as it moves through a lifecycle, it is State. Strategy versus Command is about intent: a strategy is "how to compute this", a command is "do this thing later, maybe undo it". Dependency injection is the usual way a strategy is wired into the context.

A related note: a strategy may hold configuration (the card number) and still be a strategy; what it should not do is drive the context's lifecycle.

## 3. Worked Numerical / Trace Example

Trace of the `Main` program in §4 with a call count per class:

| Step | Call | Strategy in context | Output | Classes touched |
|---|---|---|---|---|
| 1 | `new ShoppingCart()` | none (null) | - | `ShoppingCart` |
| 2 | `setPaymentStrategy(new CreditCardStrategy("1234-5678"))` | CreditCard | - | `ShoppingCart`, `CreditCardStrategy` |
| 3 | `checkout(100)` | CreditCard | `Paid 100.0 using Credit Card 1234-5678` | `CreditCardStrategy.pay` |
| 4 | `setPaymentStrategy(new PayPalStrategy("user@example.com"))` | PayPal | - | `PayPalStrategy` |
| 5 | `checkout(200)` | PayPal | `Paid 200.0 using PayPal user@example.com` | `PayPalStrategy.pay` |

Two checkouts, two different algorithms, zero branches inside `ShoppingCart`. Compare with the if/else version: with N payment types the method grows linearly (about 20 lines per type, so roughly 80 lines for four), and every addition re-opens that 80-line method. With Strategy, adding type N+1 adds one ~10-line class and touches 0 existing lines.

Sorting is the same trace in the JDK: `names.sort(cmp)` on `["John","Alice","Bob"]` with `Comparator.naturalOrder()` gives `[Alice, Bob, John]`; with reverse `(a,b)->b.compareTo(a)` it gives `[John, Bob, Alice]`; with last-character comparison it gives `[Alice, John, Bob]`... checking last chars: Alice='e', John='n', Bob='b', so the order is Bob, Alice, John. The sort routine never changes; only the strategy does.

## 4. Minimal Code / Config / Execution Pattern

```java
// 1. Strategy Interface — the contract all algorithms must fulfill
interface PaymentStrategy {
    void pay(double amount);
}


// 2. Concrete Strategies — each algorithm is its own class
class CreditCardStrategy implements PaymentStrategy {
    private final String cardNumber;

    public CreditCardStrategy(String cardNumber) {
        this.cardNumber = cardNumber;
    }

    @Override
    public void pay(double amount) {
        System.out.println("Paid " + amount + " using Credit Card " + cardNumber);
    }
}


class PayPalStrategy implements PaymentStrategy {
    private final String email;

    public PayPalStrategy(String email) {
        this.email = email;
    }

    @Override
    public void pay(double amount) {
        System.out.println("Paid " + amount + " using PayPal " + email);
    }
}


class CryptoStrategy implements PaymentStrategy {
    @Override
    public void pay(double amount) {
        System.out.println("Paid " + amount + " using Bitcoin");
    }
}


// 3. Context — holds a reference to the current strategy, delegates to it
class ShoppingCart {
    private PaymentStrategy paymentStrategy;

    public void setPaymentStrategy(PaymentStrategy strategy) {
        this.paymentStrategy = strategy;
    }

    public void checkout(double amount) {
        paymentStrategy.pay(amount);  // Delegate — doesn't know or care which strategy
    }
}


// Usage
public class Main {
    public static void main(String[] args) {
        ShoppingCart cart = new ShoppingCart();

        cart.setPaymentStrategy(new CreditCardStrategy("1234-5678"));
        cart.checkout(100);

        // Switch to PayPal at runtime — same cart, different algorithm
        cart.setPaymentStrategy(new PayPalStrategy("user@example.com"));
        cart.checkout(200);

        // Adding UPI later requires zero changes to ShoppingCart
    }
}
```

Since Java 8, a strategy with one method is usually a lambda against a functional interface. `Comparator` passed to `sort` is the textbook JDK example (as are `Predicate` and `Function`):

```java
List<String> names = new ArrayList<>(List.of("John", "Alice", "Bob"));
names.sort(Comparator.naturalOrder());                              // natural order
names.sort(Comparator.comparing(s -> s.charAt(s.length() - 1)));    // by last character
names.sort((a, b) -> b.compareTo(a));                               // reverse
```

Python equivalent, where a callable is the strategy:

```python
from typing import Callable, Protocol


class PaymentStrategy(Protocol):
    def pay(self, amount: float) -> str: ...


class CreditCard:
    def __init__(self, number: str) -> None:
        self.number = number

    def pay(self, amount: float) -> str:
        return f"Paid {amount} using Credit Card {self.number}"


class PayPal:
    def __init__(self, email: str) -> None:
        self.email = email

    def pay(self, amount: float) -> str:
        return f"Paid {amount} using PayPal {self.email}"


class ShoppingCart:
    def __init__(self, strategy: PaymentStrategy) -> None:
        self.strategy = strategy

    def checkout(self, amount: float) -> str:
        return self.strategy.pay(amount)


cart = ShoppingCart(CreditCard("1234-5678"))
print(cart.checkout(100))
cart.strategy = PayPal("user@example.com")
print(cart.checkout(200))

# A function is also a strategy
Pricing = Callable[[float], float]
vip: Pricing = lambda total: total * 0.8
print(vip(100.0))
```

Other typical strategy families: route planning (`FastestRoute`, `ShortestRoute`, `AvoidTolls`, `Walking`, all with `getRoute(origin, destination)`), compression (`Zip`, `Rar`, `Gzip`), pricing tiers (`NormalPricing`, `VipPricing`), and rate-limiting algorithms.

## 5. Failure Modes, Tradeoffs & Reality

| Failure Mode | Symptom | Root Cause | Fix |
|---|---|---|---|
| Strategy explosion | Dozens of one-line classes | Pattern applied to two trivial variants | Use if/else for 2 stable variants; lambdas or enum with behaviour for small ones |
| Client must know all strategies | Callers contain a `switch` that builds the strategy | Selection logic leaked to the caller | Put a factory or registry map in front; see [Factory](../01-creational/factory-pattern.md) |
| Strategy needs context data | Interface bloats with parameters, or strategy reaches into the context | Algorithm depends on context internals | Pass a small immutable input object, or pass the context as an argument |
| Strategy secretly drives lifecycle | Strategies call `context.setStrategy(next)` | State pattern disguised as Strategy | Model it explicitly as [State](state-pattern.md) |
| Null strategy | `NullPointerException` at `checkout` | Context created without a default | Constructor injection, or a `NoOpStrategy` default |
| Shared mutable strategy | Race conditions under concurrency | Stateful strategy instance shared across threads | Keep strategies stateless or create per use |

What breaks first in practice is selection, not the pattern itself. Teams extract the strategies cleanly, then re-grow the `if/else` in the one place that decides which strategy to build. The fix is a map from key to strategy, so the branching becomes data.

### When not to use it

Do not add a strategy interface for a rule with one implementation and no foreseeable second one; the interface is speculative generality, and it is cheap to extract later. In languages with first-class functions a one-method strategy is just a lambda (`Comparator`, `Function`), so do not write a class hierarchy for it. Avoid it when the variants must change as a consequence of the object's own history, which is [State](state-pattern.md), and when the variants share most of their steps and differ in two hooks, where [Template Method](template-method-pattern.md) is shorter. A long `if/else` over a closed set of values that never grows is also fine as is.

## 6. Interview Angles

**[Easy] How is Strategy different from a simple if/else?**
Both select behaviour, but Strategy moves each branch into its own class behind an interface. New behaviour is a new class, existing code is untouched (OCP), each algorithm is testable alone, and the context stays free of provider details. For two stable variants, if/else is fine; apply Strategy at about three or more, or when variants grow.
**Cross-questions to expect:** When would you not use it? Can an enum with a method replace it? How do you test the context?
**Trap:** Claiming Strategy is always better; over-engineering a two-case branch.

**[Medium] Strategy vs State vs Template Method?**
Strategy: client-chosen, interchangeable algorithms by composition, usually stable for the task. State: the object transitions itself, states know about each other. Template Method: inheritance, the skeleton is fixed in a base class and subclasses fill steps, not swappable at runtime.
**Cross-questions to expect:** Can a strategy hold state? How would you convert a Template Method into a Strategy? Which is easier to unit test?
**Trap:** Saying "State and Strategy have the same UML so they are the same". The structure matches; the intent and who triggers change differ.

**[Hard] Design a pricing engine with per-customer-tier discounts, promotions stacked on top, and A/B experiments, without a growing conditional.**
Model `PricingStrategy` as the base algorithm chosen from a registry by tier. Promotions layer on top as a decorator chain or an ordered list of `DiscountRule` strategies, since stacking is wrapping rather than replacing (see [Decorator](../02-structural/decorator-pattern.md)). Experiments choose the strategy key via a feature-flag service, so the context stays untouched. Keep strategies stateless and pure so they are cacheable and thread-safe.
**Cross-questions to expect:** How do you guarantee rule ordering? Where does rounding live? How do you audit which strategy priced an order?
**Trap:** Using one strategy per combination of tier and promotion, which causes combinatorial explosion.

## 7. Takeaways & Connections

- Strategy = interface plus concrete algorithms plus a context that delegates; selection is by the client or DI, change is by composition.
- Trigger phrase in an interview: "multiple ways to do X" (payment, pricing, sorting, routing, rate limiting).
- Strategy is client-driven and stable; [State](state-pattern.md) self-transitions; [Template Method](template-method-pattern.md) fixes a skeleton by inheritance; [Command](command-pattern.md) packages a deferred, undoable request.
- Siblings: [Observer](observer-pattern.md), [Chain of Responsibility](chain-of-responsibility.md), [Iterator](iterator-pattern.md), [Mediator](mediator-pattern.md), [Memento](memento-pattern.md), [Visitor](visitor-pattern.md), [Interpreter](interpreter-pattern.md).
- Related families: [creational](../01-creational/README.md), [structural](../02-structural/README.md); principles: [SOLID](../../02-solid-principles/README.md).
- Method: [Spotting the pattern](../../00-methodology/05-spotting-the-pattern.md); framework: [LLD template](../../../07-interview-templates/01-frameworks/02-lld-template.md).
- Used in: [Parking Lot](../../06-problems/01-core-problems/01-design-parking-lot.md), [Rate Limiter](../../06-problems/01-core-problems/02-design-rate-limiter.md), [Splitwise](../../06-problems/01-core-problems/05-design-splitwise.md), [BookMyShow](../../06-problems/02-frequent-problems/06-design-bookmyshow.md), [Chess](../../06-problems/02-frequent-problems/07-design-chess.md), [Elevator System](../../06-problems/02-frequent-problems/09-design-elevator-system.md).
- Condensed book notes: [Dive into Design Patterns, Strategy](../../../08-reference/book-notes/dive-into-design-patterns/06-behavioral/08-strategy.md).
