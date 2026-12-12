---
module: "System Design / Low-Level Design"
topic: "Builder Pattern"
subtopic: "Step-by-step construction of immutable objects with many optional fields"
prerequisites: ["../../02-solid-principles/01-single-responsibility.md"]
difficulty: "beginner"
tags: ["06-lld", "design-patterns", "creational", "builder", "immutability"]
status: "unread"
---

# Builder Pattern

```mermaid
classDiagram
    class BurgerMeal {
        -String bunType
        -String patty
        -boolean hasCheese
        -List~String~ toppings
        -String side
        -String drink
        -BurgerMeal(BurgerBuilder builder)
    }
    class BurgerBuilder {
        -String bunType
        -String patty
        -boolean hasCheese
        -List~String~ toppings
        -String side
        -String drink
        +BurgerBuilder(String bunType, String patty)
        +withCheese(boolean hasCheese) BurgerBuilder
        +withToppings(List~String~ toppings) BurgerBuilder
        +withSide(String side) BurgerBuilder
        +withDrink(String drink) BurgerBuilder
        +build() BurgerMeal
    }
    BurgerMeal *-- BurgerBuilder : "nested static class"
    BurgerBuilder ..> BurgerMeal : "validates and constructs"
```

## 1. The Problem & Intuition

Suppose you are modeling a `User` (required `name`, `email`; optional `age`, `address`, `phoneNumber`, `profilePicture`) or a customizable `BurgerMeal` (required `bun`, `patty`; optional `cheese`, `toppings`, `side`, `drink`). Starting with a single all-arguments constructor produces an unreadable call site:

```java
// What do the nulls mean? Which String is address vs phone vs picture?
User u = new User("Alice", "alice@x.com", 0, null, null, null);
BurgerMeal meal = new BurgerMeal("wheat", "veg", false, null, null, null);
```

Trying to fix this with overloaded constructors leads to the **telescoping constructor anti-pattern**: one constructor for `(name, email)`, another for `(name, email, age)`, another for `(name, email, age, phone)`, and so on. Four optional fields produce up to $2^4 = 16$ combinations, and positional arguments of the same type (`String address, String phone`) remain dangerously easy to swap silently. Switching to JavaBeans setters (`user.setAge(30); user.setPhone("555-1234");`) makes call sites readable, but breaks immutability and leaves the object in a partially constructed, potentially invalid state between the first and last setter call.

The constraint that fixes all three problems is **separating step-by-step configuration from final immutable construction**. The **Builder pattern** (specifically Joshua Bloch's *Effective Java* Item 2 static nested Builder) moves configuration onto a mutable helper (`BurgerBuilder`), enforces mandatory fields in the builder's constructor, chains fluent setter methods returning `this`, and freezes the final object in `build()` via a `private` outer constructor. The mental model is ordering a custom PC or meal: you specify CPU, RAM, and storage one option at a time, and the shop validates compatibility before handing you a sealed, immutable machine.

## 2. First-Principles Mechanics

### Participants (Effective Java Idiom)

- **Product (`BurgerMeal`, `User`)**: holds `final` fields, exposes getters only (no setters), and declares a **`private` constructor** accepting the builder. Because no external caller can invoke the constructor directly, every instance is born fully validated and immutable.
- **Static Nested Builder (`BurgerMeal.BurgerBuilder`)**: mirrors the product's fields, initializes optional fields with sane defaults (`hasCheese = false`, `toppings = List.of()`), and accepts **required fields** in its constructor (`new BurgerBuilder(bunType, patty)`).
- **Fluent Configuration Methods (`withCheese`, `withSide`, `withDrink`)**: mutate the builder's state and `return this`, enabling readable method chaining.
- **`build()`**: validates cross-field invariants (e.g., non-null email, non-negative age, compatible options), performs defensive copies of mutable collections, and invokes `new BurgerMeal(this)`.

### Real-World Equivalents

In Java, `HttpRequest.newBuilder().uri(...).header(...).build()`, OkHttp's `Request.Builder`, `Stream.Builder`, and `StringBuilder` all use this model, and Lombok's `@Builder` generates the boilerplate automatically. In Python, keyword arguments with defaults and `@dataclass(frozen=True)` solve most simple optional-field cases natively; a fluent `Builder` class is still valuable when construction requires multi-step cross-field validation, staged assembly, or parity with a Java LLD design.

### Comparing Construction Strategies

| Approach | Readability | Immutability | Handles $k$ optional fields | Cross-field validation | Use when |
|---|---|---|---|---|---|
| Telescoping constructors | Poor (positional `null`s) | Yes | $O(2^k)$ overloads | Inside constructors | 1–3 parameters, mostly required |
| JavaBeans setters (`setX`) | Good | **No** (exposed mutability) | Linear ($k$ setters) | Weak (partially valid mid-setup) | Legacy mutable DTOs / frameworks |
| **Static Nested Builder** | **Excellent (fluent)** | **Yes (`final` fields)** | **Linear ($k$ methods)** | **Centralized in `build()`** | **4+ fields, optional params, immutable models** |
| [Factory Method](factory-pattern.md) | Good | Depends on product | Fixed presets only | Per subtype | Choosing *which subclass* to instantiate |

## 3. Worked Numerical / Trace Example

Compare constructor complexity and trace state transitions for `BurgerMeal` with **2 required fields** (`bunType`, `patty`) and **4 optional fields** (`hasCheese`, `toppings`, `side`, `drink`).

### Constructor combinatorics vs. Builder

- **Telescoping constructors:** Covering every subset of 4 optional fields requires up to $2^4 = 16$ constructors. Adding a 5th optional field (`sauce`) doubles that to $2^5 = 32$.
- **Builder:** 1 `private` constructor + 1 `BurgerBuilder` constructor + 4 fluent methods = 6 methods total. Adding `sauce` adds 1 field and 1 method (+1 linear growth).

### Execution trace of `loadedBurger`

| Step | Expression | `BurgerBuilder` state | `BurgerMeal` exists? |
|---|---|---|---|
| 1 | `new BurgerMeal.BurgerBuilder("multigrain", "chicken")` | `bun="multigrain"`, `patty="chicken"`, `cheese=false`, `toppings=[]`, `side=null`, `drink=null` | No |
| 2 | `.withCheese(true)` | `cheese=true` (returns `this`) | No |
| 3 | `.withToppings(List.of("lettuce", "onion"))` | `toppings=["lettuce", "onion"]` (returns `this`) | No |
| 4 | `.withSide("fries").withDrink("coke")` | `side="fries"`, `drink="coke"` (returns `this`) | No |
| 5 | `.build()` | Validates `bun` & `patty` non-blank, defensively copies `toppings`, calls `new BurgerMeal(this)` | **Yes (immutable)** |

Even if the caller mutates the original `toppings` list after step 5, `loadedBurger` stays intact because `build()` / the private constructor creates an unmodifiable defensive copy.

## 4. Minimal Code / Config / Execution Pattern

### Java: Immutable `BurgerMeal` with Static Nested Builder

```java
import java.util.ArrayList;
import java.util.Collections;
import java.util.List;
import java.util.Objects;

final class BurgerMeal {
    // Required components
    private final String bunType;
    private final String patty;
    // Optional components
    private final boolean hasCheese;
    private final List<String> toppings;
    private final String side;
    private final String drink;

    private BurgerMeal(BurgerBuilder builder) {
        this.bunType = builder.bunType;
        this.patty = builder.patty;
        this.hasCheese = builder.hasCheese;
        this.toppings = Collections.unmodifiableList(new ArrayList<>(builder.toppings));
        this.side = builder.side;
        this.drink = builder.drink;
    }

    public String getBunType() { return bunType; }
    public String getPatty() { return patty; }
    public boolean hasCheese() { return hasCheese; }
    public List<String> getToppings() { return toppings; }
    public String getSide() { return side; }
    public String getDrink() { return drink; }

    public static class BurgerBuilder {
        // Required fields enforced by constructor
        private final String bunType;
        private final String patty;
        // Optional fields with sane defaults
        private boolean hasCheese = false;
        private List<String> toppings = new ArrayList<>();
        private String side;
        private String drink;

        public BurgerBuilder(String bunType, String patty) {
            this.bunType = Objects.requireNonNull(bunType, "bunType is required");
            this.patty = Objects.requireNonNull(patty, "patty is required");
        }

        public BurgerBuilder withCheese(boolean hasCheese) {
            this.hasCheese = hasCheese;
            return this;
        }

        public BurgerBuilder withToppings(List<String> toppings) {
            this.toppings = new ArrayList<>(Objects.requireNonNull(toppings));
            return this;
        }

        public BurgerBuilder withSide(String side) {
            this.side = side;
            return this;
        }

        public BurgerBuilder withDrink(String drink) {
            this.drink = drink;
            return this;
        }

        public BurgerMeal build() {
            if (bunType.isBlank() || patty.isBlank()) {
                throw new IllegalStateException("bunType and patty must not be blank");
            }
            if (drink != null && side == null) {
                // Example cross-field rule if business logic requires combo validation
            }
            return new BurgerMeal(this);
        }
    }
}

public class Main {
    public static void main(String[] args) {
        BurgerMeal plainBurger = new BurgerMeal.BurgerBuilder("wheat", "veg").build();

        BurgerMeal loadedBurger = new BurgerMeal.BurgerBuilder("multigrain", "chicken")
            .withCheese(true)
            .withToppings(List.of("lettuce", "onion", "jalapeno"))
            .withSide("fries")
            .withDrink("coke")
            .build();

        System.out.println(plainBurger.getBunType() + " / " + loadedBurger.getToppings());
    }
}
```

### Python 3.9 equivalent (fluent Builder + frozen dataclass)

```python
from dataclasses import dataclass
from typing import List, Optional, Tuple


@dataclass(frozen=True)
class BurgerMeal:
    bun_type: str
    patty: str
    has_cheese: bool = False
    toppings: Tuple[str, ...] = ()
    side: Optional[str] = None
    drink: Optional[str] = None


class BurgerBuilder:
    def __init__(self, bun_type: str, patty: str) -> None:
        self._bun_type = bun_type
        self._patty = patty
        self._has_cheese = False
        self._toppings: List[str] = []
        self._side: Optional[str] = None
        self._drink: Optional[str] = None

    def with_cheese(self, has_cheese: bool) -> "BurgerBuilder":
        self._has_cheese = has_cheese
        return self

    def with_toppings(self, toppings: List[str]) -> "BurgerBuilder":
        self._toppings = list(toppings)
        return self

    def with_side(self, side: str) -> "BurgerBuilder":
        self._side = side
        return self

    def with_drink(self, drink: str) -> "BurgerBuilder":
        self._drink = drink
        return self

    def build(self) -> BurgerMeal:
        if not self._bun_type.strip() or not self._patty.strip():
            raise ValueError("bun_type and patty must not be blank")
        return BurgerMeal(
            bun_type=self._bun_type,
            patty=self._patty,
            has_cheese=self._has_cheese,
            toppings=tuple(self._toppings),
            side=self._side,
            drink=self._drink,
        )


meal = (
    BurgerBuilder("multigrain", "chicken")
    .with_cheese(True)
    .with_toppings(["lettuce", "onion"])
    .with_side("fries")
    .with_drink("coke")
    .build()
)
print(meal)
```

## 5. Failure Modes, Tradeoffs & Production Reality

| Failure Mode | Symptom | Root Cause | Production Fix |
|---|---|---|---|
| Builder on a 2-field class | Twice as much code for `Point(x, y)` | Applying pattern without parameter complexity | Use a plain constructor (or `record` in Java 16+) until 4+ fields/optional params appear |
| Mutable product after `build()` | Caller edits `meal.getToppings().add(...)` or calls setters | Missing `final` fields or leaking internal mutable list reference | Make product `final`, omit setters, and defensively copy collections in constructor/`build()` |
| Required fields left optional | `new User.Builder().build()` creates user with `email == null` | Required parameters placed in `.email()` instead of Builder constructor | Put all mandatory fields in `Builder(...)` constructor and check `Objects.requireNonNull` |
| Validation scattered in setters | Cross-field constraints (e.g., `startDate < endDate`) fail depending on call order | Validating prematurely inside setters instead of `build()` | Validate cross-field invariants inside `build()` before constructing the product |
| Reused builder leaks state | Second `.build()` inherits `side="fries"` from first order | Builder instance mutated and shared across calls | Instantiate a fresh builder per object (builders are cheap, short-lived, and not thread-safe) |
| Duplicated fields drift | New field added to `User` but forgotten in `User.Builder` | Manual mirroring of fields between outer class and inner builder | Use Lombok `@Builder` / IDE generation / tests verifying all fields map cleanly |

**What breaks first in practice:** Shallow copying of collections and shared builders. Developers faithfully make the outer fields `private final`, then assign `this.toppings = builder.toppings;` directly—allowing callers who kept a reference to the original `ArrayList` (or `getToppings()`) to mutate the "immutable" object later. Always wrap collections with `List.copyOf(...)` or `Collections.unmodifiableList(new ArrayList<>(...))` at the boundary.

### Versus the nearest pattern, and when not to use it

Builder is closest to Factory: a factory decides *which* type to return in one call, while a Builder assembles *one* complex object across many calls and validates it at `build()`. Do not reach for a Builder when a type has three or fewer fields, when every field is required (a plain constructor or a Java `record` is clearer), or when the object is mutable anyway and a setter-based bean would do. A Builder also doubles the class count, so it is wasted on short-lived internal types.

## 6. Interview Angles

**[Easy] Why use Builder instead of telescoping constructors or setters?**
Telescoping constructors do not scale ($2^k$ combinations for $k$ optional fields) and force callers to pass unreadable positional `null` values. Setters solve readability but leave the object mutable and potentially invalid mid-construction. Builder gives named fluent steps while producing an immutable, validated object in `build()`.

**Cross-questions:** When is a plain constructor better? How does Lombok's `@Builder` change this?
**Trap:** Using a Builder for a simple 2- or 3-field class where a constructor is clearer and faster to read.

**[Medium] How do you enforce required fields, immutability, and validation in Builder?**
Place required fields in the `Builder` constructor so the code will not compile without them. Enforce immutability by making the outer class's constructor `private`, marking all fields `private final`, omitting setters, and defensively copying mutable collections. Enforce single-field sanity checks early and **cross-field invariants** (like `endTime > startTime`) inside `build()` right before calling `new Product(this)`.

**Cross-questions:** Why validate in `build()` rather than in each fluent setter? What if a caller must be forced by the compiler to call `.withX()` before `.withY()`?
**Trap:** Putting `startDate` validation inside `setEndDate()`, which breaks if the caller invokes `.endDate()` before `.startDate()`. (If ordering matters at compile time, mention a Step Builder using chained interfaces.)

**[Hard] How do you support inheritance with the Builder pattern (e.g., `Pizza` base class and `NyPizza` subclass)?**
In Java, a subclass builder overriding `.addTopping()` would return `Pizza.Builder` instead of `NyPizza.Builder`, breaking fluent chaining for subclass methods like `.size()`. The standard fix (Effective Java Item 2) is a **recursive generic self-type**: `abstract static class Builder<T extends Builder<T>>` with a protected `abstract T self()` method overridden by each concrete builder to return `this`, and a covariant `abstract Pizza build()`.

**Cross-questions:** Does composition beat inheritance here? How would you handle a fluent builder that must be thread-safe?
**Trap:** Returning `this` directly from the abstract parent builder without `self()`, forcing ugly casts in every fluent chain on subclass instances.

## 7. Takeaways & Connections

- Builder separates step-by-step configuration from final instantiation, eliminating telescoping constructors and positional `null`s.
- Put **required fields** in `Builder(...)`, **optional fields** in fluent `withX()` methods returning `this`, and **invariant validation + defensive copies** in `build()`.
- Keep the product immutable (`private` constructor, `final` fields, no setters, unmodifiable collections).
- Sibling creational patterns: [Factory Pattern](factory-pattern.md) (deciding *which* subtype to build), [Abstract Factory](abstract-factory-pattern.md) (matched product families), [Prototype Pattern](prototype-pattern.md) (cloning costly pre-built objects), [Singleton Pattern](singleton.md) (single shared instance).
- Principle backing: [Single Responsibility](../../02-solid-principles/01-single-responsibility.md).
- Methodology & applied problems: [Creational Patterns Overview](README.md), [Spotting the Pattern](../../00-methodology/05-spotting-the-pattern.md), [Design a Coupon System](../../06-problems/02-frequent-problems/17-design-coupon-system.md), [LLD Template](../../../07-interview-templates/01-frameworks/02-lld-template.md).
- Condensed book notes: [Builder (Dive Into Design Patterns)](../../../08-reference/book-notes/dive-into-design-patterns/04-creational/03-builder.md).
