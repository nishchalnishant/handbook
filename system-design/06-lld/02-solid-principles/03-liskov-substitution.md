---
module: "System Design / Low-Level Design"
topic: "Liskov Substitution Principle"
subtopic: "Behavioral subtyping, contracts, Square/Rectangle, capability interfaces"
prerequisites: ["02-open-closed.md"]
difficulty: "intermediate"
tags: ["lld", "solid", "lsp", "inheritance", "contracts"]
status: "unread"
---

# Liskov Substitution Principle (LSP)

```mermaid
flowchart TD
    A["PaymentProcessor (processPayment)"] --> B["StripeProcessor"]
    A --> C["GiftCardProcessor"]
    D["Refundable (refund)"] --> B
    E["processRefund(Refundable)"] -->|"only accepts"| D
```

## 1. The Problem & Intuition

[Open/Closed](02-open-closed.md) lets callers stay unchanged while new subtypes arrive, but that only works if every subtype keeps the base type's promises, which is exactly what LSP states. You have `processPayment(PaymentMethod p)` which calls `p.refund()`. Someone adds `GiftCardPayment extends PaymentMethod`, and now a call with a gift card throws `UnsupportedOperationException` because gift cards are not refundable. The caller accepted a contract that promised `refund()` would work; the subclass broke that promise at runtime. Now every caller must `instanceof`-check before calling `refund()`, which defeats polymorphism and drags OCP down with it. The subtype is not substitutable for its base type.

Mental model: inheritance is a promise about behavior, not about shape. "Is-a" in mathematics is not "is-a" in code. A square is a rectangle in geometry, but if a caller holds a `Rectangle` and calls `setWidth(5)`, it expects the height to stay put. A `Square` that changes both dimensions breaks that expectation silently.

## 2. First-Principles Mechanics

**Statement.** If `B` is a subtype of `A`, any program written against `A` must keep behaving correctly when given a `B`. Simple test: can every subclass pass the parent's test suite unchanged?

**Behavioral contract rules** (design by contract):

- **Preconditions may only be weakened.** An override must accept at least everything the parent accepted. Rejecting inputs the parent allowed (for example only positive numbers) is a violation.
- **Postconditions may only be strengthened.** An override must deliver at least what the parent promised. Returning `null` when the parent promised non-null is a violation.
- **No new exception types** the parent contract does not allow. `UnsupportedOperationException` in an override is the canonical red flag.
- **Invariants of the parent must be preserved** (for example independence of width and height).

If a subclass cannot honor a method, the hierarchy is wrong. The fix is to narrow the promise: extract a capability interface (`Refundable`, `Flyable`) that only the types able to keep it implement, and have callers depend on that narrower type. Alternatively, use a common abstraction without mutators or use composition instead of inheritance.

| Aspect | Violation | Compliant |
|---|---|---|
| Override throws unsupported | Gift card `refund()` throws | `Refundable` implemented only by refundable types |
| Hidden side effect | Square `setWidth` also sets height | Shared `Shape` with `getArea()`, no coupled setters |
| Narrowed input | Accepts only positives | Same or wider accepted input |
| Weakened output | May return null | Same or stronger guarantee |
| Caller code | `instanceof` before every call | Pure polymorphic call |

## 3. Worked Numerical / Trace Example

Rectangle/Square trace with the shared test `setWidth(5); setHeight(10); area == 50`.

| Step | Rectangle (w, h) | Square (w, h) |
|---|---|---|
| construct (4,4) as Square, or (4,4) rectangle | (4, 4) | (4, 4) |
| `setWidth(5)` | (5, 4) | (5, 5) |
| `setHeight(10)` | (5, 10) | (10, 10) |
| `getArea()` | 5 x 10 = 50, passes | 10 x 10 = 100, fails |

One test, 2 subtypes, 1 failure: the parent's own test suite already catches the violation.

Payment trace. With the violating hierarchy `PaymentProcessor { processPayment, refund }`, a `GiftCardProcessor` makes `refund` throw. A refund job over 1,000 mixed processors needs an `instanceof` guard or a try/catch on each call; any one missed guard is a production exception. After splitting into `PaymentProcessor` (1 method) and `Refundable` (1 method), the refund job takes `List<Refundable>`; the compiler rejects a gift card, so runtime failures from this cause drop from possible to impossible, and the number of `instanceof` checks drops to 0.

## 4. Minimal Code / Config / Execution Pattern

Violation: Square extends Rectangle.

```java
class Rectangle {
    protected int width;
    protected int height;

    public Rectangle(int width, int height) {
        this.width = width;
        this.height = height;
    }

    public void setWidth(int width) {
        this.width = width;
    }

    public void setHeight(int height) {
        this.height = height;
    }

    public int getArea() {
        return width * height;
    }
}


class Square extends Rectangle {
    public Square(int side) {
        super(side, side);
    }

    @Override
    public void setWidth(int width) {
        this.width = width;
        this.height = width; // Violates LSP: setWidth changes height too
    }

    @Override
    public void setHeight(int height) {
        this.width = height;
        this.height = height; // Violates LSP: setHeight changes width too
    }
}
```

Why it breaks:

```java
// This test passes for Rectangle but FAILS for Square
void testRectangle(Rectangle r) {
    r.setWidth(5);
    r.setHeight(10);
    assert r.getArea() == 50; // Passes for Rectangle, FAILS for Square (returns 100)
}

Rectangle r = new Square(4);
testRectangle(r); // Square breaks the caller's valid assumption
```

Compliant: a shared abstraction without conflicting mutators.

```java
// Abstract Shape - no conflicting contract
interface Shape {
    int getArea();
}


class Rectangle implements Shape {
    private int width;
    private int height;

    public Rectangle(int width, int height) {
        this.width = width;
        this.height = height;
    }

    public void setWidth(int width) {
        this.width = width;
    }

    public void setHeight(int height) {
        this.height = height;
    }

    @Override
    public int getArea() {
        return width * height;
    }
}


class Square implements Shape {
    private int side;

    public Square(int side) {
        this.side = side;
    }

    public void setSide(int side) {
        this.side = side;
    }

    @Override
    public int getArea() {
        return side * side;
    }
}
```

The "do nothing or throw" override:

```java
class Bird {
    public void fly() {
        System.out.println("Flying...");
    }
}


class Penguin extends Bird {
    @Override
    public void fly() {
        throw new UnsupportedOperationException("Penguins can't fly!");
        // LSP violated - caller expected Bird to fly, Penguin breaks that
    }
}
```

Fix: separate the behavior into an interface.

```java
interface Flyable {
    void fly();
}


class Sparrow implements Flyable {
    @Override
    public void fly() {
        System.out.println("Sparrow flying...");
    }
}


class Penguin {
    // No fly() - Penguin never claimed to fly
    public void swim() {
        System.out.println("Penguin swimming...");
    }
}
```

Payment processors, violation:

```java
interface PaymentProcessor {
    boolean processPayment(double amount);
    boolean refund(String transactionId);
}


class StripeProcessor implements PaymentProcessor {
    @Override
    public boolean processPayment(double amount) {
        // Stripe API
        return true;
    }

    @Override
    public boolean refund(String transactionId) {
        // Stripe refund
        return true;
    }
}


// LSP VIOLATION: GiftCardProcessor can't refund
class GiftCardProcessor implements PaymentProcessor {
    @Override
    public boolean processPayment(double amount) {
        // Deduct from card
        return true;
    }

    @Override
    public boolean refund(String transactionId) {
        throw new UnsupportedOperationException("Gift cards are non-refundable");
        // Breaks substitutability - any code using PaymentProcessor expects refund to work
    }
}
```

Fix: separate the contract.

```java
interface Refundable {
    boolean refund(String transactionId);
}


interface PaymentProcessor {
    boolean processPayment(double amount);
}


class StripeProcessor implements PaymentProcessor, Refundable {
    @Override
    public boolean processPayment(double amount) {
        return true;
    }

    @Override
    public boolean refund(String transactionId) {
        return true;
    }
}


class GiftCardProcessor implements PaymentProcessor {
    @Override
    public boolean processPayment(double amount) {
        return true; // No refund
    }
}
```

Python: a contract test that every subtype must pass.

```python
from abc import ABC, abstractmethod


class Shape(ABC):
    @abstractmethod
    def area(self) -> int: ...


class Rectangle(Shape):
    def __init__(self, w: int, h: int):
        self.w, self.h = w, h

    def area(self) -> int:
        return self.w * self.h


class Square(Shape):
    def __init__(self, side: int):
        self.side = side

    def area(self) -> int:
        return self.side * self.side


def contract_test(shapes: list[Shape]) -> None:
    for s in shapes:
        assert s.area() >= 0  # postcondition every Shape must keep


contract_test([Rectangle(5, 10), Square(4)])
```

## 5. Failure Modes, Tradeoffs & Reality

| Failure Mode | Symptom | Root Cause | Fix |
|---|---|---|---|
| `UnsupportedOperationException` in override | Runtime throw on a valid base call | Subclass cannot honor parent method | Extract a capability interface |
| Silent behavior change | Square `setWidth` alters height | Inherited mutators with coupled state | Do not extend; common interface or immutability |
| Narrowed input | Override rejects inputs parent accepted | Strengthened precondition | Keep preconditions equal or weaker |
| Weakened output | Override returns null | Weakened postcondition | Keep postconditions equal or stronger |
| `instanceof` guards in callers | Type checks before polymorphic calls | Hierarchy lies about capabilities | Fix the hierarchy, not the callers |
| Interface explosion | One interface per method (`Walkable`, `Swimmable`, ...) | Over-applying capability split | Group capabilities that always go together |

What breaks first in practice is a mutable inheritance hierarchy where a child overrides a method "just to make it work": it passes the compiler and the happy-path test, and fails only when some distant caller relies on the parent's invariant. A parent-suite-against-child test run catches it early.

## 6. Interview Angles

**[Easy] Give an example of an LSP violation.**
Square extends Rectangle. A caller sets width 5 and height 10 and expects area 50; a Square's overrides make both sides 10 and the area 100. The subtype broke an assumption that is valid for the base type.

**Cross-questions to expect:** How do you fix it? Is a square not a rectangle? What changes if the types are immutable?

**Trap:** Answering "geometry says a square is a rectangle". Substitutability depends on behavior in code, not on taxonomy.

**[Medium] How do you detect LSP violations in code review?**
Look for overrides that throw `UnsupportedOperationException` or empty-body overrides, preconditions stricter than the parent, nullable returns where the parent was non-null, and callers that `instanceof` before calling a base method. Then run the parent's test suite against each subclass.

**Cross-questions to expect:** How do you fix a violation without changing callers? Does a no-op override violate LSP? What about `Collections.unmodifiableList` in Java?

**Trap:** Treating a no-op override as harmless. It can silently violate a postcondition ("item was added").

**[Hard] Explain how LSP relates to OCP and DIP, and how you would restructure a `PaymentProcessor` hierarchy where gift cards cannot refund.**
OCP relies on substitution: adding a subtype is safe only if it honors the contract. DIP trusts abstractions; LSP is what makes that trust valid. Split the interface: `PaymentProcessor.processPayment` for all, `Refundable.refund` for types that can; refund code accepts `Refundable`, so the compiler enforces the contract.

**Cross-questions to expect:** What about a type that refunds only sometimes? (model it with an explicit result type or state, not an exception) How is this related to [ISP](04-interface-segregation.md)? Variance rules for parameter and return types?

**Trap:** Fixing by returning `false` from `refund` and calling it done; the caller now cannot distinguish "refused" from "failed" and the contract is still ambiguous.

## 7. Takeaways & Connections

- Subtypes must honor the parent's behavioral contract: weaker preconditions, stronger postconditions, no new failures, preserved invariants.
- `UnsupportedOperationException` in an override means the hierarchy is wrong; extract a narrower interface.
- Test: run the parent's tests against every subclass.
- Previous: [Open/Closed](02-open-closed.md). Next: [Interface Segregation](04-interface-segregation.md), then [Dependency Inversion](05-dependency-inversion.md). Start: [Single Responsibility](01-single-responsibility.md).
- Foundations: [Four pillars (inheritance, polymorphism)](../01-oop-fundamentals/four-pillars.md).
- Patterns and principles: [Strategy](../03-design-patterns/03-behavioral/strategy-pattern.md) and [Adapter](../03-design-patterns/02-structural/adapter-pattern.md) as composition alternatives to risky inheritance, [Template Method](../03-design-patterns/03-behavioral/template-method-pattern.md) where overriding is constrained to fixed hook points, and [State](../03-design-patterns/03-behavioral/state-pattern.md) to replace subclass-per-mode hierarchies.
- Method: [Relationships and UML](../00-methodology/03-relationships-and-uml.md); framework: [LLD template](../../07-interview-templates/01-frameworks/02-lld-template.md).
- Applied in: [Chess](../06-problems/02-frequent-problems/07-design-chess.md), [Coupon System](../06-problems/02-frequent-problems/17-design-coupon-system.md).
