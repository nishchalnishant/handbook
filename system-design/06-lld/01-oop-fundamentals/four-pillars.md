---
module: "System Design / Low-Level Design"
topic: "Four Pillars of OOP"
subtopic: "Encapsulation, abstraction, inheritance, polymorphism, IS-A vs HAS-A"
prerequisites: ["introduction.md"]
difficulty: "beginner"
tags: ["lld", "oop", "encapsulation", "abstraction", "inheritance", "polymorphism"]
status: "unread"
---

# Four Pillars of OOP

```mermaid
classDiagram
    class Shape {
        <<abstract>>
        +area() double
        +perimeter() double
    }
    Shape <|-- Circle
    Shape <|-- Rectangle
    Shape <|-- Triangle
    class Engine
    class Car
    Car *-- Engine : HAS-A
```

## 1. The Problem & Intuition

Each pillar is the cure for one concrete bug.

- **Encapsulation.** Ten places read and update `balance` directly and balances go negative. The "no negative balance" rule is copy-pasted wherever the field is touched and inevitably one copy is missed. Cure: make the field private and put the rule in the one method that changes it.
- **Abstraction.** A caller invokes `emailService.sendEmail(...)`. SMS arrives, then push; the caller changes for every channel because it knows every implementation. Cure: depend on a `NotificationChannel` interface so a new channel is a new class.
- **Inheritance.** `Employee`, `Manager`, `Intern` each copy `name`, `email`, `clockIn()`, `clockOut()`. When clock-in logic changes you update three places, and miss one. Cure: pull the shared code into a parent.
- **Polymorphism.** A loop totals areas of circles, rectangles and triangles with an `if/else` per type; every new shape means editing the loop and every other loop that handles shapes. Cure: every shape overrides `area()` and the loop calls it blindly.

Mental model, a restaurant kitchen: head chef, pastry chef and line cook each own a station, tools and interface. Adding a dish changes one station. That is encapsulation plus abstraction; "serve it" meaning different things per dish is polymorphism; every station inheriting common kitchen rules is inheritance.

## 2. First-Principles Mechanics

| Pillar | One-line definition | Mechanism | Real-life analogy |
|---|---|---|---|
| Encapsulation | Bundle data with the methods enforcing its invariants; restrict direct access | `private` fields, public methods | Nurse operates the blood-pressure cuff; you get the number |
| Abstraction | Expose what an object does, hide how | Interface / abstract class | Airline passenger books a seat, not a flight plan |
| Inheritance | Child derives state and behaviour from parent (IS-A) | `extends`, `super(...)` | Doctor, nurse, admin all inherit "staff" behaviour |
| Polymorphism | Same call, different behaviour per actual type | Overriding (runtime dispatch), overloading (compile time) | Waiter says "serve" to pasta, steak, salad |

### Encapsulation vs abstraction

Encapsulation protects state (hiding data); abstraction simplifies a system by hiding implementation behind a clean interface (hiding complexity). A TV remote encapsulates its circuit board (you cannot open it) and abstracts the IR protocol (you do not know it exists). Abstraction is about what you choose to expose, not what you hide.

### Abstract class vs interface

An abstract class provides partial implementation and may hold state; a subclass completes it. An interface is a pure contract (no instance state). Use either for payment methods (CreditCard, UPI, Wallet), notification channels (Email, SMS, Push), or storage backends (S3, GCS, LocalDisk). The caller depends on the abstraction, which is what makes the system extensible.

### Inheritance types

| Type | Description | Example |
|---|---|---|
| Single | One parent, one child | `Car extends Vehicle` |
| Multilevel | Chain | `Labrador -> Dog -> Animal` |
| Hierarchical | One parent, many children | `Dog`, `Cat`, `Lion` extend `Animal` |
| Multiple | Several parents; in Java only via interfaces | `Bird extends Animal implements Flying` |

Keep hierarchies shallow; more than two levels is usually a smell.

### Polymorphism flavours

Compile-time (overloading): same name, different parameter lists, chosen by the compiler. Runtime (overriding): a subclass replaces a parent's method and the JVM picks the implementation from the actual object type (dynamic dispatch). Runtime polymorphism is what makes the Open/Closed Principle real.

### IS-A vs HAS-A (short form)

`Dog` IS-A `Animal` is inheritance; `Car` HAS-A `Engine` is composition. The pillars give you both tools, but the judgment of which to reach for (composition by default, the fragile base class problem, DRY/KISS/YAGNI/Demeter and where they conflict) is owned by [principles.md](principles.md), and the motivation for bundling state at all is in [introduction.md](introduction.md).

## 3. Worked Numerical / Trace Example

### Dispatch trace for the shapes loop

`shapes = [Circle(5), Rectangle(4, 6), Triangle(3, 8)]`, `total = 0`.

| Iteration | Static type | Actual type | Method resolved at runtime | Value | total |
|---|---|---|---|---|---|
| 1 | `Shape` | `Circle` | `Circle.area()` = PI * 5 * 5 | 78.54 | 78.54 |
| 2 | `Shape` | `Rectangle` | `Rectangle.area()` = 4 * 6 | 24.00 | 102.54 |
| 3 | `Shape` | `Triangle` | `Triangle.area()` = 0.5 * 3 * 8 | 12.00 | 114.54 |

The loop has zero `instanceof` checks. Adding `Hexagon` costs 1 new class and 0 edits to the loop. With the `if/else` version, adding it costs 1 class plus 1 edit in every loop that handles shapes (if 4 such loops exist, 4 edits and 4 chances to forget one).

### Inheritance lookup

`myLabrador.breathe()` is not defined on `Labrador`. The call walks `Labrador -> Dog -> Animal` and finds `breathe()` on `Animal`. `makeSound()` is found first on `Dog`, so it returns "Bark!"; `Animal`'s version is never reached.

### Edit count for the clock-in change

Copy-pasted into 3 classes: 3 edits. In a parent `Employee`: 1 edit.

## 4. Minimal Code / Config / Execution Pattern

Encapsulation ([introduction.md](introduction.md) shows the basic private-field before/after; this version closes the leak that `private` alone misses, a getter that hands out the internal collection):

```java
import java.util.ArrayList;
import java.util.Collections;
import java.util.List;

class Ledger {
    private final List<Double> entries = new ArrayList<>();  // private mechanism
    private double balance;

    public void deposit(double amount) {
        if (amount <= 0) throw new IllegalArgumentException("amount must be positive");
        entries.add(amount);
        balance += amount;
    }

    public void withdraw(double amount) {
        if (amount <= 0 || amount > balance) throw new IllegalStateException("insufficient funds");
        entries.add(-amount);
        balance -= amount;
    }

    public double getBalance() { return balance; }

    // Returning `entries` directly would let callers add() and desync balance.
    public List<Double> getEntries() { return Collections.unmodifiableList(entries); }
}
```

Abstraction and runtime polymorphism:

```java
abstract class Shape {
    abstract double area();
    abstract double perimeter();
}

class Rectangle extends Shape {
    private final double width;
    private final double height;
    Rectangle(double width, double height) { this.width = width; this.height = height; }
    @Override double area()      { return width * height; }
    @Override double perimeter() { return 2 * (width + height); }
}

class Circle extends Shape {
    private final double radius;
    Circle(double radius) { this.radius = radius; }
    @Override double area()      { return Math.PI * radius * radius; }
    @Override double perimeter() { return 2 * Math.PI * radius; }
}

class Triangle extends Shape {  // right triangle: legs are base and height
    private final double base, height;
    Triangle(double base, double height) { this.base = base; this.height = height; }
    @Override double area()      { return 0.5 * base * height; }
    @Override double perimeter() { return base + height + Math.hypot(base, height); }  // right triangle
}

List<Shape> shapes = List.of(new Circle(5), new Rectangle(4, 6), new Triangle(3, 8));
double total = 0.0;
for (Shape s : shapes) {
    total += s.area();  // dynamic dispatch
}
System.out.println("Total area: " + total);
```

Inheritance (multilevel):

```java
class Animal {
    protected final String name;
    Animal(String name) { this.name = name; }
    void breathe() { System.out.println(name + " is breathing."); }
    String makeSound() { return "Some generic sound"; }
}

class Dog extends Animal {
    private final String breed;
    Dog(String name, String breed) { super(name); this.breed = breed; }
    @Override String makeSound() { return "Bark!"; }
}

class Labrador extends Dog {
    Labrador(String name) { super(name, "Labrador"); }
    void retrieve() { System.out.println(name + " fetches and returns the ball."); }
}
```

Compile-time polymorphism (overloading):

```java
class Calculator {
    int add(int a, int b) { return a + b; }
    int add(int a, int b, int c) { return a + b + c; }
    double add(double a, double b) { return a + b; }
}
// add(5, 10) -> 15, add(5, 10, 20) -> 35, add(1.5, 2.5) -> 4.0
```

The composition counterpart (`Car` holding an `Engine`, and swappable collaborators) is worked through in [principles.md](principles.md).

The same dispatch in Python (see [python-oops.md](python-oops.md) for language mechanics):

```python
import math
from abc import ABC, abstractmethod


class Shape(ABC):
    @abstractmethod
    def area(self) -> float: ...


class Circle(Shape):
    def __init__(self, r: float) -> None:
        self.r = r

    def area(self) -> float:
        return math.pi * self.r * self.r


class Rectangle(Shape):
    def __init__(self, w: float, h: float) -> None:
        self.w, self.h = w, h

    def area(self) -> float:
        return self.w * self.h


print(round(sum(s.area() for s in [Circle(5), Rectangle(4, 6)]), 2))  # 102.54
```

## 5. Failure Modes, Tradeoffs & Reality

| Failure Mode | Symptom | Root Cause | Fix |
|---|---|---|---|
| Public mutable field | Invariant violated from anywhere (`account.balance = -999999`) | No single enforcement point | Private field, validating method |
| Getter/setter wrapper only | `private` present, yet rules live in callers | Encapsulation of syntax, not invariants | Move the rule into the owning class |
| Leaky abstraction | Interface mentions `emailAddress` while claiming "any channel" | Interface shaped by first implementation | Shape it by the caller's needs (`recipient`) |
| Wrong IS-A | `Square extends Rectangle`, `Penguin extends Bird` throws on `fly()` | Subtype breaks parent's contract | Redesign; see [Liskov](../02-solid-principles/03-liskov-substitution.md) |
| Inheritance for reuse | `Car extends Engine` | "I need engine methods" | Composition |
| `instanceof` ladders | Type checks in loops | Missing polymorphism | Move behaviour into the types |
| Leaked internal collection | Callers mutate state behind your back | Getter returns the live `List` | Return an unmodifiable view or a copy |
| Overload vs override confusion | Wrong method called with a base-typed reference | Overloads resolve on static type | Override when you need runtime choice |

What breaks first in practice: inheritance hierarchies and anemic classes. Hierarchies break when a new subtype cannot honour a parent's guarantee; anemic classes break when invariants are enforced by callers and one forgets. A `User` with a public `password` field is the classic red flag in an LLD round.

## 6. Interview Angles

**[Easy] Name the four pillars and give one sentence on each.**
Model answer: Encapsulation bundles data with methods and restricts access to protect invariants. Abstraction exposes the interface and hides the implementation. Inheritance lets a child reuse and specialize a parent (IS-A). Polymorphism lets one call behave differently per actual type, via overriding at runtime or overloading at compile time.
**Cross-questions to expect:** Encapsulation vs abstraction? Overloading vs overriding?
**Trap:** Describing abstraction as "hiding data". That is encapsulation.

**[Medium] How does polymorphism make a system extensible? Use "add a new payment method" as the example.**
Model answer: Define `PaymentMethod.process()`. The processing loop calls `payment.process()` on the interface type. A new `UpiPayment` class implements it and is picked up with no edits to existing code, which is the Open/Closed Principle enabled by dynamic dispatch. The alternative is a `switch` on type repeated everywhere.
**Cross-questions to expect:** How does the JVM pick the method (vtable lookup on actual type)? What if two payment types need different arguments?
**Trap:** Putting the type check in a factory and claiming OCP while the `switch` still lives somewhere that must be edited.

**[Hard] When does inheritance hurt, and how would you fix a `Square extends Rectangle` design?**
Model answer: Rectangle callers assume width and height vary independently. `Square.setWidth` must also set height, so `r.setWidth(5); r.setHeight(4); area()==20` fails for a Square: the subtype violates the parent's contract. Fix by making them siblings under `Shape` (immutable value objects) or compose, so no caller can rely on independent mutation. The broader rule is that IS-A is about behaviour, not the dictionary definition; [principles.md](principles.md) covers when inheritance is still the right call.
**Cross-questions to expect:** How would you detect this in review? How does it connect to LSP?
**Trap:** "A square is a rectangle in maths, so it is fine."

## 7. Takeaways & Connections

- Each pillar solves one bug: unprotected invariants, caller-implementation coupling, duplicated code, type-switch ladders.
- Polymorphism via interfaces is the most interview-relevant pillar: Strategy, Observer and OCP all depend on it.
- Prefer composition for HAS-A and runtime swapping; reserve inheritance for stable IS-A.
- Applied to a shapes loop above: Circle(5) + Rectangle(4, 6) + right Triangle(3, 8) = 114.54 total area.
- Next: [principles.md](principles.md) (DRY/KISS/YAGNI/Demeter), [java-oops.md](java-oops.md) and [python-oops.md](python-oops.md) for language mechanics, [UML relationships](UML-terms.md), then [SOLID](../02-solid-principles/README.md), [design patterns](../03-design-patterns/README.md) and the [LLD template](../../07-interview-templates/01-frameworks/02-lld-template.md).
- Applied in: [Parking Lot](../06-problems/01-core-problems/01-design-parking-lot.md), [Tic-Tac-Toe](../06-problems/01-core-problems/03-design-tic-tac-toe.md), [Vending Machine](../06-problems/01-core-problems/04-design-vending-machine.md).
