---
module: "System Design / Low-Level Design"
topic: "Open/Closed Principle"
subtopic: "Polymorphism over type switches, Strategy, extension points, premature abstraction"
prerequisites: ["01-single-responsibility.md"]
difficulty: "intermediate"
tags: ["lld", "solid", "ocp", "polymorphism", "strategy"]
status: "unread"
---

# Open/Closed Principle (OCP)

```mermaid
flowchart LR
    A["AreaCalculator (closed)"] -->|"calls area()"| B["Shape (stable interface)"]
    B --> C["Rectangle"]
    B --> D["Circle"]
    B --> E["Triangle (new)"]
    B --> F["Hexagon (new)"]
```

## 1. The Problem & Intuition

[Single Responsibility](01-single-responsibility.md) keeps a class small; OCP decides how that class grows when requirements do. Your `AreaCalculator` handles circles and rectangles with an `instanceof` chain and works perfectly. Product asks for a triangle, so you open the class and add an `else if`. Three months later comes a hexagon, and you open it again. Each visit edits code that is already tested and in production, so each visit risks breaking the rectangle branch. Every class that depends on `AreaCalculator` must be retested too. The class that sums areas should never need to know individual shape formulas, yet it grows forever.

The mental model is a vending machine: you add new product slots (extension) without rewiring the dispensing mechanism (modification). Put differently, find the part of the system that varies, hide it behind a stable interface, and let new variants arrive as new classes.

## 2. First-Principles Mechanics

**Statement.** Software entities should be **open for extension** (new behavior is added by writing new code) and **closed for modification** (adding that behavior does not require editing existing, working code).

**Mechanism.** Polymorphism. The caller depends on an abstraction (`Shape`, `NotificationChannel`); each variation implements it. Dispatch moves from a conditional the caller owns to a virtual call the runtime owns, so the set of variants can grow without the caller's source changing. Practical tools: interfaces and abstract classes, dependency injection of the implementation, and patterns that enforce OCP naturally: [Strategy](../03-design-patterns/03-behavioral/strategy-pattern.md) (swap algorithms), [Decorator](../03-design-patterns/02-structural/decorator-pattern.md) (add behavior), [Factory](../03-design-patterns/01-creational/factory-pattern.md) (create without coupling to concrete types). Function objects and composition also achieve OCP without inheritance.

OCP has limits. It is only closed against the changes you anticipated: if the interface itself must change (for instance `calculateArea` needs a parameter), existing code must change. OCP minimizes modification; it never eliminates it. Bug fixes legitimately modify existing code.

| Aspect | Violation (type switch) | Compliant (polymorphism) |
|---|---|---|
| Add a variant | Edit the central class | Add a new class |
| Regression risk | Touches working branches | Existing classes untouched |
| Caller knowledge | Knows every concrete type | Knows only the interface |
| Cost profile | Cheap first, rising per variant | Costly first (interface plus first impl), cheap after |
| Risk | Never "done", growing chain | Wrong abstraction chosen too early |

When to apply: behavior varies across types (payment providers, shapes, exporters, discount rules), the variation point is known, and new variants are expected. When not to: do not abstract before you have two concrete cases (YAGNI); a premature interface is often the wrong one and blocks real extension.

## 3. Worked Numerical / Trace Example

Add three shapes over time to each design and count edits.

| Step | Shapes supported | Violating design: classes edited | Compliant design: classes edited, added |
|---|---|---|---|
| Initial | Rectangle, Circle | 1 created | 3 created (`Shape`, 2 impls) plus `AreaCalculator` |
| Add Triangle | 3 | 1 edited (`AreaCalculator`) | 0 edited, 1 added |
| Add Hexagon | 4 | 1 edited | 0 edited, 1 added |
| Add Ellipse | 5 | 1 edited | 0 edited, 1 added |

After 3 additions the violating design re-opened tested code 3 times and its chain has 5 branches, each of which must be regression tested on every change (3 edits touching up to 5 branches). The compliant design edited 0 existing classes. The first extension was the expensive one (introducing the interface); additions 2 and later cost one class each.

Dispatch trace for `calculateTotalArea([Rectangle(2,3), Circle(1), Triangle(4,5)])`: the stream calls `Shape::calculateArea` on each element. Rectangle returns 6, Circle returns pi (about 3.1416), Triangle returns 0.5 x 4 x 5 = 10. Total is about 19.1416. `AreaCalculator` never saw a concrete type.

Notification example: the `if/else` on `"email"`, `"sms"`, `"push"` needs one edit per new channel. With `NotificationChannel`, adding `SlackChannel` is 1 new class and 0 edits to `NotificationSender`.

## 4. Minimal Code / Config / Execution Pattern

Violation:

```java
class AreaCalculator {
    public double calculateArea(Object shape) {
        if (shape instanceof Rectangle) {
            Rectangle r = (Rectangle) shape;
            return r.length * r.width;
        } else if (shape instanceof Circle) {
            Circle c = (Circle) shape;
            return Math.PI * c.radius * c.radius;
        }
        // To add Triangle, we MUST MODIFY this class!
        return 0;
    }
}
```

Compliant:

```java
import java.util.List;

// 1. Define an interface (Contract) - this is the stable abstraction
interface Shape {
    double calculateArea();
}


// 2. Each shape owns its own calculation logic
class Rectangle implements Shape {
    private final double length;
    private final double width;

    public Rectangle(double length, double width) {
        this.length = length;
        this.width = width;
    }

    @Override
    public double calculateArea() {
        return length * width;
    }
}


class Circle implements Shape {
    private final double radius;

    public Circle(double radius) {
        this.radius = radius;
    }

    @Override
    public double calculateArea() {
        return Math.PI * radius * radius;
    }
}


// 3. Adding Triangle = zero changes to AreaCalculator
class Triangle implements Shape {
    private final double base;
    private final double height;

    public Triangle(double base, double height) {
        this.base = base;
        this.height = height;
    }

    @Override
    public double calculateArea() {
        return 0.5 * base * height;
    }
}


// 4. AreaCalculator never needs to change
class AreaCalculator {
    public double calculateTotalArea(List<Shape> shapes) {
        return shapes.stream().mapToDouble(Shape::calculateArea).sum(); // Polymorphism does the work
    }
}
```

Notification service, violation then compliant:

```java
class NotificationSender {
    public void send(String type, String message) {
        if (type.equals("email")) {
            // SMTP logic
        } else if (type.equals("sms")) {
            // Twilio logic
        } else if (type.equals("push")) {
            // FCM logic - had to modify this class to add push!
        }
        // Slack? Webhook? Modify again...
    }
}
```

```java
interface NotificationChannel {
    void send(String message);
}


class EmailChannel implements NotificationChannel {
    @Override
    public void send(String message) {
        // SMTP logic
    }
}


class SMSChannel implements NotificationChannel {
    @Override
    public void send(String message) {
        // Twilio logic
    }
}


class PushChannel implements NotificationChannel {
    @Override
    public void send(String message) {
        // FCM logic
    }
}


// New channel? Just add a new class. NotificationSender never changes.
class SlackChannel implements NotificationChannel {
    @Override
    public void send(String message) {
        // Slack webhook logic
    }
}


class NotificationSender {
    private final NotificationChannel channel;

    public NotificationSender(NotificationChannel channel) {
        this.channel = channel;
    }

    public void notify(String message) {
        channel.send(message); // Closed for modification
    }
}
```

Python equivalent. A registry decorator keeps the factory closed as well, because a new shape registers itself and the lookup code never changes:

```python
import math
from abc import ABC, abstractmethod


class Shape(ABC):
    @abstractmethod
    def area(self) -> float: ...


class Circle(Shape):
    def __init__(self, r: float):
        self.r = r

    def area(self) -> float:
        return math.pi * self.r ** 2


class Triangle(Shape):
    def __init__(self, b: float, h: float):
        self.b, self.h = b, h

    def area(self) -> float:
        return 0.5 * self.b * self.h


_REGISTRY: dict[str, type] = {}


def register(name: str):
    def deco(cls):
        _REGISTRY[name] = cls
        return cls
    return deco


def make(name: str, *args) -> Shape:
    return _REGISTRY[name](*args)


def total_area(shapes: list[Shape]) -> float:
    return sum(s.area() for s in shapes)


register("circle")(Circle)
register("triangle")(Triangle)

assert abs(total_area([make("circle", 1), make("triangle", 4, 5)]) - (math.pi + 10)) < 1e-9
```

## 5. Failure Modes, Tradeoffs & Reality

| Failure Mode | Symptom | Root Cause | Fix |
|---|---|---|---|
| Long if/else or switch on type | `if (type == "X") ... else if (type == "Y")` | Caller owns variant knowledge | Interface plus polymorphism |
| Edit core class per feature | Every PR touches the same central class | No extension point | Extract abstract type, add implementors |
| Strategy embedded in client | Business rule logic inside the caller | Variation not isolated | Extract a Strategy interface |
| Premature abstraction | Interface with one impl, awkward signature | Guessed the variation point | Wait for the second concrete case |
| Interface churn | Changing the interface edits every implementor | Wrong abstraction level | Keep interface minimal; see [ISP](04-interface-segregation.md) |
| Indirection overload | Hard to trace what runs | Too many layers | Limit abstraction to real variation points |

What breaks first in practice is the guessed abstraction: the team builds an extension point for variation that never arrives, and the variation that does arrive does not fit the interface, forcing the very modification OCP was supposed to avoid. Prefer a rule of three: tolerate a conditional for the first or second case, and refactor to polymorphism when the pattern is clear.

## 6. Interview Angles

**[Easy] State OCP and show a violation.**
Open for extension, closed for modification. An `instanceof` chain in `AreaCalculator` forces an edit per new shape; the fix is a `Shape` interface with `calculateArea()` so the calculator just sums polymorphic calls.

**Cross-questions to expect:** How is OCP related to polymorphism? Can you achieve it without interfaces? Where would the shape instances be created?

**Trap:** Claiming OCP forbids all edits. Bug fixes and interface evolution are legitimate.

**[Medium] Design a discount engine so a new promotion does not change existing code.**
Define `DiscountStrategy.apply(cart)`; each promotion (summer, student, coupon) is a class; the checkout holds a list or is injected a strategy. A new promotion is a new class; selection can come from a registry or DI container so the factory is not a growing switch either.

**Cross-questions to expect:** How do you combine multiple discounts? Where does ordering live? How do you stop the registry from becoming the new switch?

**Trap:** Moving the `if/else` into a factory and calling it done; that relocates the modification point.

**[Hard] Can you ever be 100% closed, and when is OCP harmful?**
No. Closure is relative to anticipated changes; if the contract changes (a new parameter), all callers and implementors change. OCP is harmful when applied speculatively: a one-implementation interface adds indirection and often the wrong seam. Apply it at proven axes of change (payment providers, exporters), keep the interface small, and rely on tests for everything else.

**Cross-questions to expect:** How do plugin systems such as IDE extensions embody OCP? How do you version an extension interface? How does OCP interact with LSP?

**Trap:** Forgetting LSP: if a new subtype breaks the contract, polymorphic extension corrupts the caller; see [Liskov Substitution](03-liskov-substitution.md).

## 7. Takeaways & Connections

- Isolate what varies behind a stable interface; add variants as new classes.
- The first extension is costly, later ones are cheap; do not abstract before the second concrete case.
- OCP minimizes modification, it does not eliminate it.
- Previous: [Single Responsibility](01-single-responsibility.md). Next: [Liskov Substitution](03-liskov-substitution.md), then [Interface Segregation](04-interface-segregation.md) and [Dependency Inversion](05-dependency-inversion.md).
- Foundations: [Four pillars (polymorphism)](../01-oop-fundamentals/four-pillars.md).
- Patterns: [Strategy](../03-design-patterns/03-behavioral/strategy-pattern.md), [Decorator](../03-design-patterns/02-structural/decorator-pattern.md), [Factory](../03-design-patterns/01-creational/factory-pattern.md).
- Method: [Spotting the pattern](../00-methodology/05-spotting-the-pattern.md); framework: [LLD template](../../07-interview-templates/01-frameworks/02-lld-template.md).
- Applied in: [Parking Lot](../06-problems/01-core-problems/01-design-parking-lot.md), [Rate Limiter](../06-problems/01-core-problems/02-design-rate-limiter.md), [Tic-Tac-Toe](../06-problems/01-core-problems/03-design-tic-tac-toe.md), [Chess](../06-problems/02-frequent-problems/07-design-chess.md).
