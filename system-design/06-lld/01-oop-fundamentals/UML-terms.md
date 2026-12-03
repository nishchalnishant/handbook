---
module: "System Design / Low-Level Design"
topic: "UML Class Relationships & Multiplicity"
subtopic: "Association, Aggregation, Composition, Generalization, Realization, Dependency, Multiplicity"
prerequisites: ["four-pillars.md", "principles.md"]
difficulty: "beginner"
tags: ["lld", "uml", "relationships", "composition", "aggregation", "multiplicity"]
status: "unread"
---

# UML Class Relationships & Multiplicity

```mermaid
classDiagram
    class PaymentGateway {
        <<interface>>
        +charge(amount) bool
    }
    class StripeGateway {
        +charge(amount) bool
    }
    class BankAccount {
        #balance double
        +deposit(amount) void
    }
    class SavingsAccount {
        +addInterest() void
    }
    class Order {
        -items List~OrderItem~
    }
    class OrderItem {
        -sku String
        -qty int
    }
    class Team {
        -players List~Player~
    }
    class Player {
        -name String
    }
    class Driver {
        +drive(car) void
    }
    class Car {
        +start() void
    }

    StripeGateway ..|> PaymentGateway : "Realization"
    SavingsAccount --|> BankAccount : "Generalization (IS-A)"
    Order "1" *-- "1..*" OrderItem : "Composition (owns)"
    Team "1" o-- "0..*" Player : "Aggregation (shares)"
    Driver "1" --> "0..*" Car : "Association"
    Order ..> PaymentGateway : "Dependency (uses)"
```

This lesson defines the six UML class relationships and multiplicity rules used across every LLD diagram, ordered from weakest to strongest coupling.

## 1. The Problem & Intuition

Candidates often say "A has a B" and draw a random arrow on the whiteboard. In an LLD interview, that arrow is a design commitment: it tells the interviewer whether `A` creates `B` inside its constructor, receives `B` from outside, shares `B` with other objects, or deletes `B` when `A` is deleted. Confusing **Aggregation** with **Composition**—for example, drawing composition between `ShoppingCart` and `Product`—implies that emptying a user's cart deletes the product from the store catalog.

Mental model: think of the relationships as an **ownership and coupling ladder**. At the bottom (`Dependency`), two classes briefly cross paths inside a method; in the middle (`Association` $\rightarrow$ `Aggregation` $\rightarrow$ `Composition`), ownership and lifetime lock together; at the top (`Realization` and `Generalization`), types share contracts or full implementations.

## 2. First-Principles Mechanics

### The six UML relationships

1. **Dependency (`A ..> B`, dashed open arrow):** `A` temporarily uses `B` as a method parameter, local variable, or return type without storing `B` as a field. If `B`'s signature changes, `A` may need to recompile, but `A` owns nothing.
2. **Association (`A --> B` or `A -- B`, solid line):** `A` holds a reference to `B` as a field so `A` can navigate to `B` over time. Neither owns the other's lifecycle. Can be unidirectional (`-->`) or bidirectional (`--`).
3. **Aggregation (`A o-- B`, hollow diamond at whole `A`):** A specialized "whole-part" association with **weak ownership**. `A` holds `B` (typically passed into `A`'s constructor or setter), but `B` is created externally, can be shared across multiple owners, and survives if `A` is destroyed.
4. **Composition (`A *-- B`, filled diamond at whole `A`):** A strict "whole-part" relationship with **strong ownership**. `A` creates and exclusively owns `B`. `B` cannot exist meaningfully outside `A` and dies when `A` is destroyed.
5. **Generalization / Inheritance (`Child --|> Parent`, solid line, hollow triangle):** An **IS-A** type hierarchy. `Child` inherits state and behavior from `Parent` and must honor `Parent`'s contract (Liskov Substitution).
6. **Realization (`Impl ..|> Interface`, dashed line, hollow triangle):** A **fulfills-contract** relationship. `Impl` provides concrete implementations for the operations declared by an interface without inheriting implementation state.

### Multiplicity (cardinality)

Multiplicity sits at each end of a relationship line to specify how many instances of one class can link to one instance of the other:

| Notation | Meaning | Example |
|---|---|---|
| `1` | Exactly one (mandatory) | `Order "1" -- "1" Payment` |
| `0..1` | Zero or one (optional) | `Trip "0..1" -- "1" Driver` |
| `1..*` | One or more (non-empty) | `Order "1" *-- "1..*" OrderItem` |
| `0..*` or `*` | Zero or more | `ParkingFloor "1" *-- "0..*" ParkingSpot` |
| `m..n` | Bounded range | `Course "1" o-- "5..60" Student` |

### Summary comparison & code signals

| Relationship | Coupling | Lifecycle Owner | Code Signal (Java / Python) |
|---|---|---|---|
| **Dependency** | Very Weak | Independent | Method parameter: `void print(Logger log)` |
| **Association** | Weak–Medium | Independent | Stored field reference: `this.card = card` |
| **Aggregation** | Medium | External (shared) | Injected collection/ref: `Team(List<Player> p)` |
| **Composition** | Strong | Whole creates & owns part | `new` inside constructor: `this.engine = new Engine()` |
| **Realization** | Contractual | N/A (behavior contract) | `implements Interface` / `Protocol` or `ABC` |
| **Generalization** | Very Strong | Shared object identity | `extends Parent` / `class Child(Parent)` |

### The 4-question disambiguation rule

For any pair `(A, B)`, stop at the first "yes":
1. Is `B` an interchangeable subtype of `A` everywhere (`LSP`)? $\rightarrow$ **Generalization** (or **Realization** if `A` is an interface).
2. Does deleting `A` require deleting `B`, and is `B` unshared? (**Delete Test**) $\rightarrow$ **Composition**.
3. Does `A` hold `B` as a whole-part relationship where `B` can outlive `A` or be shared? $\rightarrow$ **Aggregation**.
4. Does `A` just reference `B` long-term (Association) or briefly in a method (Dependency)? $\rightarrow$ **Association** or **Dependency**.

## 3. Worked Numerical / Trace Example

Trace an e-commerce checkout snapshot with concrete instance counts:

- `1` `Customer` (`Alice`) creates `1` `ShoppingCart`.
- `Alice` adds `3` `CartItem` rows pointing to `2` distinct catalog `Product`s (`Book` qty 2, `Pen` qty 1).
- At checkout, `OrderService` invokes `PaymentGateway.charge(...)` (implemented by `StripeGateway`) and passes a `ReceiptFormatter` into `sendConfirmation(formatter)`.

Now run the **Delete Test** when `ShoppingCart` is deleted after checkout:

| Pair | Relationship | Multiplicity | Before Delete | After Deleting `ShoppingCart` |
|---|---|---|---|---|
| `ShoppingCart` – `CartItem` | **Composition** (`*--`) | `1` to `0..*` | `3` `CartItem`s | **`0` `CartItem`s** (destroyed with cart) |
| `CartItem` – `Product` | **Association** (`-->`) | `0..*` to `1` | `2` `Product`s | **`2` `Product`s** (catalog unaffected) |
| `Customer` – `ShoppingCart` | **Association / Agg.** | `1` to `0..1` | `1` `Customer` | **`1` `Customer`** (survives) |
| `OrderService` – `ReceiptFormatter` | **Dependency** (`..>`) | method-scoped | `0` stored refs | `0` stored refs (no field existed) |
| `StripeGateway` – `PaymentGateway` | **Realization** (`..|>`) | type contract | `1` impl | Implements `charge()` contract |

Notice how multiplicity exposes missing classes: a direct `ShoppingCart "0..*" -- "0..*" Product` link cannot store `quantity = 2` on the edge. Introducing `CartItem` turns many-to-many into `ShoppingCart "1" *-- "0..*" CartItem` and `CartItem "0..*" --> "1" Product`.

## 4. Minimal Code / Config / Execution Pattern

### Java

```java
import java.util.ArrayList;
import java.util.List;

// Realization contract
interface PaymentGateway {
    boolean charge(double amount);
}

class StripeGateway implements PaymentGateway { // Realization
    @Override
    public boolean charge(double amount) { return amount > 0; }
}

// Generalization hierarchy
abstract class Account {
    protected double balance;
    public void deposit(double amount) { balance += amount; }
}

class SavingsAccount extends Account { // Generalization (IS-A)
    public void addInterest(double rate) { balance += balance * rate; }
}

// Composition vs Aggregation vs Association vs Dependency
class Room {
    private final String name;
    Room(String name) { this.name = name; }
}

class House { // Composition: House creates and exclusively owns Room
    private final List<Room> rooms = new ArrayList<>();
    House() {
        rooms.add(new Room("Kitchen"));
        rooms.add(new Room("Bedroom"));
    }
}

class Player {
    private final String name;
    Player(String name) { this.name = name; }
}

class Team { // Aggregation: Players exist independently and are passed in
    private final List<Player> players;
    Team(List<Player> players) { this.players = new ArrayList<>(players); }
}

class ReceiptPrinter {
    void print(String text) { System.out.println(text); }
}

class CheckoutService {
    private final PaymentGateway gateway; // Association to interface

    CheckoutService(PaymentGateway gateway) { this.gateway = gateway; }

    // Dependency: ReceiptPrinter is used only inside this method
    void pay(double amount, ReceiptPrinter printer) {
        if (gateway.charge(amount)) {
            printer.print("Paid " + amount);
        }
    }
}
```

### Python

```python
from __future__ import annotations

from dataclasses import dataclass
from typing import Protocol


class PaymentGateway(Protocol):
    def charge(self, amount: float) -> bool: ...


class StripeGateway:  # Realization (structural)
    def charge(self, amount: float) -> bool:
        return amount > 0


@dataclass(frozen=True)
class Room:
    name: str


class House:  # Composition: creates its own rooms
    def __init__(self) -> None:
        self._rooms = [Room("Kitchen"), Room("Bedroom")]

    def room_count(self) -> int:
        return len(self._rooms)


@dataclass(frozen=True)
class Player:
    name: str


class Team:  # Aggregation: receives externally created players
    def __init__(self, players: list[Player]) -> None:
        self._players = list(players)


class ReceiptPrinter:
    def format_receipt(self, amount: float) -> str:
        return f"Paid {amount:.2f}"


class CheckoutService:
    def __init__(self, gateway: PaymentGateway) -> None:  # Association
        self._gateway = gateway

    def pay(self, amount: float, printer: ReceiptPrinter) -> str:  # Dependency
        if not self._gateway.charge(amount):
            raise ValueError("Charge failed")
        return printer.format_receipt(amount)


if __name__ == "__main__":
    p = Player("Alice")
    team = Team([p])
    del team  # Aggregation: Player still exists
    assert p.name == "Alice"
    assert House().room_count() == 2
    assert CheckoutService(StripeGateway()).pay(49.5, ReceiptPrinter()) == "Paid 49.50"
```

## 5. Failure Modes, Tradeoffs & Production Reality

| Failure Mode | Symptom | Root Cause | Production Fix |
|---|---|---|---|
| Composition vs Aggregation mix-up | Deleting a `Playlist` implies deleting `Song`s | Used `*--` instead of `o--` | Apply the Delete Test; use Aggregation when parts are shareable |
| Inheritance for roles | `Driver extends Customer` breaks when one user has both roles | Confused dynamic role with permanent IS-A | Model roles with Composition (`User` holds `DriverProfile` / `RiderProfile`) |
| Missing join entity | Many-to-many arrow has no place for `quantity` or `bookedAt` | Modeled link directly instead of reifying it | Introduce an association class (`OrderItem`, `Booking`) |
| Bidirectional association tangle | `Order` holds `List<Item>` and every `Item` holds `Order` | Cycles complicate serialization and memory cleanup | Make associations unidirectional unless reverse navigation is required |
| Diagram clutter | Drawing `String`, `int`, and `Status` enum as separate class boxes | Treated primitive/enum attributes as domain entities | Keep primitives and simple enums inside the class compartment |

What breaks first in practice: **modeling temporary roles or varying behaviors with Generalization (`--|>`) instead of Composition + Realization (`*--` / `..|>`)**. Deep inheritance trees freeze decisions at compile time; swapping a `PricingStrategy` or `NotificationChannel` at runtime requires composition pointing to an interface.

## 6. Interview Angles

**[Easy] What is the difference between Aggregation and Composition, and how does each look in code?**
Both represent whole-part `HAS-A` relationships, but they differ on lifecycle ownership. In **Composition** (`*--`), the whole creates its parts (e.g., `House` instantiates `Room` inside its constructor), the parts are not shared, and destroying the whole destroys the parts. In **Aggregation** (`o--`), parts are created outside and passed into the whole (e.g., `Team` receives `List<Player>`), can belong to multiple owners, and outlive the container.
**Cross-questions:** In Java/Python with garbage collection, how do you enforce composition? (Do not expose mutable internal references; instantiate parts inside the owner.)
**Trap:** Saying "Composition uses a field and Aggregation uses a method parameter"—a method parameter is a *Dependency*, not Aggregation.

**[Medium] When does a many-to-many association require a new class in your class diagram?**
Whenever the relationship itself carries attributes, timestamps, or status—for example, `User` and `Movie` have a many-to-many relationship, or `Cart` and `Product` have a `quantity` and `unitPrice` at the time of purchase. Split `Cart "0..*" -- "0..*" Product` into `Cart "1" *-- "0..*" CartItem` and `CartItem "0..*" --> "1" Product` so the edge data has an explicit home.
**Cross-questions:** Is `CartItem` composed or aggregated by `Cart`? What about `CartItem` to `Product`?
**Trap:** Storing parallel `List<Product>` and `List<Integer> quantities` on `Cart`, which creates synchronization bugs.

**[Hard] Distinguish Dependency, Association, and Realization in a service layer and explain how Dependency Inversion uses them.**
A class has an **Association** when it stores a collaborator in a field (`private final PaymentGateway gateway`), a **Dependency** when it only takes a collaborator as a method argument or local type (`Printer`), and **Realization** when a concrete class implements that interface (`StripeGateway ..|> PaymentGateway`). Dependency Inversion changes the direction of the Association/Dependency arrow so high-level policy points to an abstract interface (`--> PaymentGateway`) rather than a concrete vendor (`--> StripeGateway`), keeping low-level details pluggable.
**Cross-questions:** Why is an Association to a concrete class tighter coupling than a Dependency on an interface? How do you prevent circular dependencies across modules?
**Trap:** Drawing `OrderService *-- PaymentGateway` (Composition) when `PaymentGateway` is an injected singleton/shared service—that should be Association or Dependency, not exclusive lifecycle ownership.

## 7. Takeaways & Connections

- Order relationships by coupling: Dependency (`..>`) $\rightarrow$ Association (`-->`) $\rightarrow$ Aggregation (`o--`) $\rightarrow$ Composition (`*--`) $\rightarrow$ Realization (`..|>`) $\rightarrow$ Generalization (`--|>`).
- Use the **Delete Test** to separate Composition from Aggregation, and state multiplicity (`1`, `0..1`, `1..*`, `0..*`) on both ends of every link.
- Reify any many-to-many link that carries its own data (`Booking`, `OrderItem`, `Enrollment`).
- Next: [uml-diagrams.md](uml-diagrams.md) for turning these relationships into Class, Sequence, State, and Activity diagrams; [Step 3: Relationships and UML](../00-methodology/03-relationships-and-uml.md) for applying the 4-question filter live.
- Foundations: [four-pillars.md](four-pillars.md), [principles.md](principles.md), [glossary.md](../glossary.md), and the [LLD interview template](../../07-interview-templates/01-frameworks/02-lld-template.md).
