---
module: "System Design / Low-Level Design"
topic: "Decorator Pattern"
subtopic: "Layering responsibilities dynamically at runtime via recursive interface-preserving wrappers"
prerequisites: ["../../02-solid-principles/02-open-closed.md", "../../02-solid-principles/01-single-responsibility.md"]
difficulty: "beginner"
tags: ["lld", "design-patterns", "structural", "decorator", "composition"]
status: "unread"
---

# Decorator Pattern

```mermaid
classDiagram
    class Pizza {
        <<interface>>
        +getDesc() String
        +getCost() double
    }
    class Margherita {
        +getDesc() String
        +getCost() double
    }
    class VegDelight {
        +getDesc() String
        +getCost() double
    }
    class PizzaDecorator {
        <<abstract>>
        #Pizza pizza
        +PizzaDecorator(Pizza pizza)
        +getDesc() String
        +getCost() double
    }
    class ExtraCheese {
        +getDesc() String
        +getCost() double
    }
    class Olives {
        +getDesc() String
        +getCost() double
    }
    Pizza <|.. Margherita
    Pizza <|.. VegDelight
    Pizza <|.. PizzaDecorator
    PizzaDecorator <|-- ExtraCheese
    PizzaDecorator <|-- Olives
    PizzaDecorator o-- Pizza : "decorates"
```

## 1. The Problem & Intuition

You are pricing pizzas (`Margherita`, `VegDelight`) that can carry any combination of optional toppings (`ExtraCheese`, `Olives`, `Mushroom`), even doubled (`ExtraCheese` twice). Solving optional combinations with inheritance forces one subclass per combination:

```java
class MargheritaWithCheese extends Margherita { }
class MargheritaWithOlives extends Margherita { }
class MargheritaWithCheeseAndOlives extends Margherita { }
// N toppings x M bases = M * (2^N) subclasses
```

Three things break immediately. Subclasses explode exponentially (`2^N` per base item—adding 1 new topping doubles the class tree). Combinations are frozen at compile time, so you cannot assemble a custom order from runtime user clicks. And `CheeseMushroomPizza` duplicates pricing logic across multiple classes, violating Single Responsibility.

The **Decorator pattern** replaces static inheritance with dynamic wrapping. Every wrapper implements the *exact same interface* (`Pizza`) as the object it wraps (`Margherita`), delegates the core call down the chain, and adds its own cost or description before or after delegating.

## 2. First-Principles Mechanics

Four participants form a decorator stack:

- **Component (`Pizza`)**: common interface implemented by both base objects and wrappers.
- **Concrete Component (`Margherita`, `FileInputStream`)**: the core object being enriched.
- **Base Decorator (`PizzaDecorator`)**: implements `Pizza`, holds a `Pizza` reference injected from outside, and forwards calls by default.
- **Concrete Decorators (`ExtraCheese`, `Olives`, `BufferedInputStream`)**: override methods to add behavior before or after calling the wrapped `pizza`.

Because every decorator *is a* `Pizza` and *has a* `Pizza`, wrappers nest arbitrarily (`new Olives(new ExtraCheese(new Margherita()))`), and callers never know whether they hold a plain base object or a four-layer stack.

### Decorator vs Inheritance vs Proxy vs Adapter

| Mechanism | Decided When | Combinations for N Features | Interface Preserved? | Core Intent |
|---|---|---|---|---|
| Subclassing | Compile time | Up to `2^N` classes | Yes | Static specialization |
| **Decorator** | Runtime | `N` wrapper classes, any stack | Yes | Layer additive behaviors dynamically |
| [Proxy](proxy-pattern.md) | Compile/wiring time | 1 surrogate | Yes | Control access (auth, lazy load, cache) |
| [Adapter](adapter-pattern.md) | Integration time | 1 translator | **No** (translates) | Make incompatible interface fit |

In Java's `java.io`, `new BufferedReader(new InputStreamReader(new FileInputStream("data.bin"), "UTF-8"))` layers buffering and UTF-8 character decoding onto raw file bytes using the exact Decorator structure.

## 3. Worked Numerical / Trace Example

Trace `new Olives(new ExtraCheese(new Margherita()))` (`Margherita=100`, `ExtraCheese=+50`, `Olives=+20`):

| Call Stack Level | Object | Action | Return Value |
|---|---|---|---|
| 1 | `Olives.getCost()` | Calls inner `pizza.getCost()`, adds `20` | Waits for inner |
| 2 | `ExtraCheese.getCost()` | Calls inner `pizza.getCost()`, adds `50` | Waits for inner |
| 3 | `Margherita.getCost()` | Base case: returns `100` | `100.0` |
| 2 (unwind) | `ExtraCheese` | `100.0 + 50.0` | `150.0` |
| 1 (unwind) | `Olives` | `150.0 + 20.0` | `170.0` |

With `M = 2` base pizzas and `N = 5` toppings, inheritance requires `2 * 2^5 = 64` subclasses; Decorator requires `2 + 5 = 7` classes (plus 1 abstract base) and supports arbitrary repetition (`Double ExtraCheese`) with zero extra classes.

## 4. Minimal Code / Config / Execution Pattern

```java
// 1. Component interface
interface Pizza {
    String getDesc();
    double getCost();
}

// 2. Concrete components
class Margherita implements Pizza {
    public String getDesc() { return "Margherita"; }
    public double getCost() { return 100.0; }
}

class VegDelight implements Pizza {
    public String getDesc() { return "Veg Delight"; }
    public double getCost() { return 150.0; }
}

// 3. Base decorator — implements Pizza AND wraps Pizza
abstract class PizzaDecorator implements Pizza {
    protected final Pizza pizza;

    protected PizzaDecorator(Pizza pizza) {
        this.pizza = pizza;
    }

    public String getDesc() { return pizza.getDesc(); }
    public double getCost() { return pizza.getCost(); }
}

// 4. Concrete decorators
class ExtraCheese extends PizzaDecorator {
    public ExtraCheese(Pizza pizza) { super(pizza); }
    public String getDesc() { return pizza.getDesc() + ", Extra Cheese"; }
    public double getCost() { return pizza.getCost() + 50.0; }
}

class Olives extends PizzaDecorator {
    public Olives(Pizza pizza) { super(pizza); }
    public String getDesc() { return pizza.getDesc() + ", Olives"; }
    public double getCost() { return pizza.getCost() + 20.0; }
}

class Mushroom extends PizzaDecorator {
    public Mushroom(Pizza pizza) { super(pizza); }
    public String getDesc() { return pizza.getDesc() + ", Mushroom"; }
    public double getCost() { return pizza.getCost() + 30.0; }
}
```

Python equivalent using `Protocol` (and note Python `@functools.wraps` function decorators embody the exact same runtime wrapping idea):

```python
from typing import Protocol


class Pizza(Protocol):
    def get_desc(self) -> str: ...
    def get_cost(self) -> float: ...


class Margherita:
    def get_desc(self) -> str:
        return "Margherita"

    def get_cost(self) -> float:
        return 100.0


class PizzaDecorator:
    def __init__(self, inner: Pizza) -> None:
        self._inner = inner

    def get_desc(self) -> str:
        return self._inner.get_desc()

    def get_cost(self) -> float:
        return self._inner.get_cost()


class ExtraCheese(PizzaDecorator):
    def get_desc(self) -> str:
        return f"{self._inner.get_desc()}, Extra Cheese"

    def get_cost(self) -> float:
        return self._inner.get_cost() + 50.0


class Olives(PizzaDecorator):
    def get_desc(self) -> str:
        return f"{self._inner.get_desc()}, Olives"

    def get_cost(self) -> float:
        return self._inner.get_cost() + 20.0
```

## 5. Failure Modes, Tradeoffs & Production Reality

| Failure Mode | Symptom | Root Cause | Fix |
|---|---|---|---|
| Order-dependent bugs | Final discount differs between `PercentOff(FlatOff)` vs reverse | Non-commutative decorators stacked arbitrarily | Enforce canonical ordering in a builder/pipeline or separate pricing phases |
| Broken object identity | `wrapped instanceof Margherita` returns `false` | Wrapper is a distinct outer object around `Margherita` | Program strictly to `Pizza` interface; avoid `instanceof` checks |
| Interface bloat on `Component` | Every decorator forwards 15 unrelated methods | Fat interface violating ISP | Keep `Component` narrow so wrappers stay concise |
| Silent contract violation | Decorator drops calls or throws unexpectedly | Implementing access-blocking semantics inside a Decorator | Use a Protection [Proxy](proxy-pattern.md) when blocking/gating access |
| Deep debugging stack | Stack traces show 10 nested wrappers | Unbounded middleware/stream wrapping | Name wrappers clearly and group fixed pipelines behind a [Facade](facade-pattern.md) |

### When not to use it

Do not reach for Decorator when there are only two or three fixed variants (a plain subclass or a constructor flag is easier to read), when the stack order is semantically fixed (then a single class or a [Facade](facade-pattern.md) over the pipeline is safer), or when callers need to test concrete types. It is also the wrong tool when a layer must be able to refuse the call based on a routing predicate: that is [Chain of Responsibility](../03-behavioral/chain-of-responsibility.md), whose links decide whether to forward, whereas a decorator always delegates.

### Where it shows up in real systems

`java.io` streams are the textbook case. Servers use the same shape for retry, timeout, metrics and tracing wrappers around a client: gRPC client interceptors, OkHttp interceptors and Python's `@functools.wraps` function decorators all wrap a callable with the same signature. A middleware stack is a Decorator stack when every layer always calls the next one, and becomes Chain of Responsibility the moment a layer can short-circuit.

**What breaks first in practice:** **order sensitivity and broken `instanceof` checks**, not memory overhead. Adding a 10% coupon decorator before vs after a flat USD 5 discount silently changes customer totals, so wrap non-commutative decorators through an ordered builder or explicit rule stages.

## 6. Interview Angles

**[Easy] Why use Decorator instead of inheritance for pizza toppings or I/O streams?**
Inheritance binds combinations statically at compile time, requiring `2^N` subclasses for `N` optional features. Decorator needs only `N` small wrapper classes implementing the same interface, allowing any combination or repetition to be assembled dynamically at runtime (like `BufferedInputStream` wrapping `FileInputStream`).
**Cross-questions to expect:** Can you apply the same decorator twice (double cheese)? How does `java.io` use Decorator?
**Trap:** Assuming Decorator replaces the base class rather than implementing the same interface and delegating to an injected instance.

**[Medium] Decorator vs Proxy vs Strategy?**
Decorator and Proxy implement the same interface as the wrapped subject, but **Decorator** receives its target from outside and *adds behavior* (always delegating), whereas **Proxy** *controls access* (may lazy-create the subject or block unauthorized calls). [Strategy](../03-behavioral/strategy-pattern.md) *replaces* the core algorithm inside a context rather than wrapping layers around it.
**Cross-questions to expect:** How do you prevent callers from assembling invalid decorator orderings? What happens to `equals()`/`instanceof`?
**Trap:** Describing a Protection Proxy ("blocks non-admins") as a Decorator, or missing that Decorator preserves the interface while Adapter changes it.

**[Hard] Design a logger or HTTP middleware pipeline with encryption, compression, PII redaction, and async buffering.**
Model a narrow `LogSink` / `HttpHandler` interface and implement each cross-cutting capability as a Decorator. Because order is non-commutative (**redact PII before encrypting; compress before encrypting**, since encrypted ciphertext has high entropy and won't compress!), hide raw constructor nesting behind a fluent [Builder](../01-creational/builder-pattern.md) or factory that enforces canonical pipeline order (`Redact -> Compress -> Encrypt -> AsyncBuffer -> DiskSink`).
**Cross-questions to expect:** Why must compression precede encryption? How do you inspect or strip a specific decorator at runtime?
**Trap:** Letting callers freely nest `CompressDecorator(EncryptDecorator(sink))` and achieving zero compression ratio in production.

## 7. Takeaways & Connections

- Decorator implements the **same interface** as what it wraps, letting you stack optional behaviors at runtime (`N` wrappers instead of `2^N` subclasses).
- Watch out for **non-commutative ordering** (compress-before-encrypt; flat-vs-percentage discounts) and never rely on concrete `instanceof` checks on wrapped objects.
- Decorator *enriches* behavior; [Proxy](proxy-pattern.md) *controls access*; [Adapter](adapter-pattern.md) *translates interfaces*; [Strategy](../03-behavioral/strategy-pattern.md) *swaps* the inner algorithm.
- Principles & method: [Open/Closed](../../02-solid-principles/02-open-closed.md), [Single Responsibility](../../02-solid-principles/01-single-responsibility.md), [Spotting the pattern](../../00-methodology/05-spotting-the-pattern.md), [LLD template](../../../07-interview-templates/01-frameworks/02-lld-template.md).
- Applied in: [Design a Logger Library](../../06-problems/03-domain-specific/19-design-logger-library.md).
- Condensed book notes: [Decorator (Dive Into Design Patterns)](../../../08-reference/book-notes/dive-into-design-patterns/05-structural/04-decorator.md); overview of the family in [structural overview](../../../08-reference/book-notes/dive-into-design-patterns/05-structural/00-structural-overview.md).
