---
module: "System Design / Low-Level Design"
topic: "Factory Pattern"
subtopic: "Simple Factory, Factory Method, and where Abstract Factory differs"
prerequisites: ["../../02-solid-principles/02-open-closed.md"]
difficulty: "intermediate"
tags: ["06-lld", "design-patterns", "creational", "factory", "open-closed"]
status: "unread"
---

# Factory Pattern

```mermaid
classDiagram
    class Transport {
        <<interface>>
        +deliver()
    }
    class Truck
    class Ship
    class Logistics {
        <<abstract>>
        +planDelivery()
        #createTransport() Transport
    }
    class RoadLogistics
    class SeaLogistics
    Transport <|.. Truck
    Transport <|.. Ship
    Logistics <|-- RoadLogistics
    Logistics <|-- SeaLogistics
    RoadLogistics ..> Truck : "creates"
    SeaLogistics ..> Ship : "creates"
    Logistics ..> Transport : "uses"
```

## 1. The Problem & Intuition

You are building a notification service. It starts by sending email, then SMS is requested, then push. The first instinct is one method with branching on a type string:

```java
class NotificationService {
    void send(String type, String message) {
        if (type.equals("EMAIL")) {
            Notification n = new EmailNotification();
            n.send(message);
        } else if (type.equals("SMS")) {
            Notification n = new SMSNotification();
            n.send(message);
        } else if (type.equals("PUSH")) {
            Notification n = new PushNotification();
            n.send(message);
        }
        // Adding "SLACK" means editing this method
    }
}
```

Four things break as this grows:

1. **Open/Closed violation.** Every new channel edits `NotificationService`, so it is never closed for modification.
2. **Single Responsibility violation.** The service now knows how to construct every notification type, which is not its job.
3. **Untestable construction.** You cannot substitute a mock `EmailNotification` without changing the `if` block.
4. **Scattered `new`.** If `EmailNotification` gains a constructor argument, you hunt down every call site.

The constraint that fixes all four: the caller must not instantiate the concrete type. The mental model is a car rental counter. You say "I need a car"; the counter decides sedan, SUV or van based on availability. You depend on "something that drives", not on a model. In code, the caller depends on an interface (`Notification`) and delegates the `new` to one named place.

That one place can take two shapes, and the distinction is a favourite interview probe. A **Simple Factory** is a static helper that branches on input; it is not a GoF pattern but is the most used in practice. The **Factory Method** (GoF) is a polymorphic hook: an abstract creator declares `createX()`, and subclasses decide the concrete product. A third relative, **Abstract Factory**, builds whole families of products and has its own lesson: [abstract-factory-pattern.md](abstract-factory-pattern.md).

## 2. First-Principles Mechanics

### Participants

- **Product**: the interface callers use (`Notification`, `Transport`).
- **Concrete products**: `EmailNotification`, `Truck`, `Ship`, `Drone`.
- **Creator**: holds business logic that needs a product but defers its creation. In Simple Factory this is a static class; in Factory Method it is an abstract class with `createTransport()`.
- **Concrete creators** (Factory Method only): `RoadLogistics` returns `Truck`, `SeaLogistics` returns `Ship`.

The structural insight of Factory Method is that `Logistics.planDelivery()` calls `createTransport()` on `this`. The algorithm is written once against the `Transport` interface, and the varying step (which class to build) is pushed to a subclass. That is the Template Method idea applied to creation.

### Java idiom

In Java the product is an `interface` or abstract class and the simple factory is usually a `static` method. The JDK uses this everywhere, hiding `new` behind a named static method: `Calendar.getInstance()`, `NumberFormat.getInstance()`, `Collections.unmodifiableList()`, `EnumSet.of()`. To stop a Simple Factory from growing into a long `switch`, replace type dispatch with a `Map<String, Supplier<Product>>` registry so adding a product registers an entry rather than editing branches.

### Choosing a variant

| Variant | Creation decided by | Add a new product by | OCP | Use when |
|---|---|---|---|---|
| Direct `new` | Caller | Editing every caller | Violated | Exactly one concrete type, unlikely to change |
| Simple Factory (static) | `if`/`switch` in one method | Editing the factory | Violated locally | Small closed set; most interview LLD |
| Registry factory (`Map<String, Supplier>`) | Lookup table | Registering an entry | Satisfied | Plug-in style extension |
| Factory Method | Subclass override | Adding a new subclass | Satisfied | Creator has real logic around the product |
| Abstract Factory | Concrete factory object | New factory class (new family) | Satisfied for families | Products must match as a set; see [abstract-factory-pattern.md](abstract-factory-pattern.md) |

Factory Method creates **one** product whose concrete type a subclass picks. Abstract Factory creates a **family** of related products (Button + Checkbox) and guarantees they are consistent. A factory also versus a DI container: a container wires long-lived collaborators at startup, whereas a factory creates short-lived or runtime-chosen objects (a notification per request, a vehicle per ticket).

## 3. Worked Numerical / Trace Example

### Call trace: Simple Factory

`NotificationService.send("SMS", "OTP 4821")`:

1. `NotificationService` calls `NotificationFactory.create("SMS")`.
2. Factory matches the `"SMS"` branch and runs `new SMSNotification()`.
3. Factory returns it typed as `Notification`.
4. The service calls `n.send("OTP 4821")`; dynamic dispatch runs `SMSNotification.send`.

The service never names `SMSNotification`; only step 2 does.

### Classes touched when adding SLACK

| Design | Files edited | Files added | Risk |
|---|---|---|---|
| Branching inside `NotificationService` | `NotificationService` (every site that branches) | `SlackNotification` | Regression in unrelated send paths |
| Simple Factory | `NotificationFactory` (1 branch) | `SlackNotification` | Contained to one method |
| Registry factory | none (one `register` call at wiring) | `SlackNotification` | Lowest |
| Factory Method | none | `SlackNotification`, `SlackCreator` | No existing class modified |

### Call trace: Factory Method

`new AirLogistics().planDelivery()`:

1. `planDelivery()` is inherited from `Logistics`.
2. It calls `createTransport()`; virtual dispatch lands in `AirLogistics`.
3. `AirLogistics` returns `new Drone()` typed as `Transport`.
4. `planDelivery()` calls `t.deliver()` and prints "Delivering by air via drone".

Adding drones touched 0 existing classes and added 2 (`Drone`, `AirLogistics`). The Simple Factory equivalent edits one existing class. That one-line difference is what "Simple Factory violates OCP, Factory Method follows it" means in numbers.

## 4. Minimal Code / Config / Execution Pattern

### Simple Factory

```java
interface Notification {
    void send(String message);
}

class EmailNotification implements Notification {
    public void send(String message) { /* ... */ }
}

class SMSNotification implements Notification {
    public void send(String message) { /* ... */ }
}

class NotificationFactory {
    static Notification create(String type) {
        if (type.equals("EMAIL")) {
            return new EmailNotification();
        } else if (type.equals("SMS")) {
            return new SMSNotification();
        } else {
            throw new IllegalArgumentException("Unknown type: " + type);
        }
    }
}

class NotificationService {
    void send(String type, String message) {
        Notification n = NotificationFactory.create(type);
        n.send(message);
    }
}
```

A second example in the same shape:

```java
class VehicleFactory {
    static Vehicle createVehicle(String type) {
        String typeLower = type.toLowerCase();
        if (typeLower.equals("car")) {
            return new Car();
        } else if (typeLower.equals("bike")) {
            return new Bike();
        } else if (typeLower.equals("truck")) {
            return new Truck();
        } else {
            throw new IllegalArgumentException("Unknown vehicle type: " + type);
        }
    }
}

// Caller doesn't know or care about Car/Bike/Truck constructors
Vehicle car = VehicleFactory.createVehicle("car");
```

### Factory Method

```java
interface Transport {
    void deliver();
}

class Truck implements Transport {
    public void deliver() {
        System.out.println("Delivering by land in a box");
    }
}

class Ship implements Transport {
    public void deliver() {
        System.out.println("Delivering by sea in a container");
    }
}

class Drone implements Transport {
    public void deliver() {
        System.out.println("Delivering by air via drone");
    }
}

// Creator: core logic uses the product but doesn't create it directly
abstract class Logistics {
    void planDelivery() {
        Transport t = createTransport();  // the factory method
        t.deliver();
    }

    abstract Transport createTransport();
}

class RoadLogistics extends Logistics {
    Transport createTransport() { return new Truck(); }
}

class SeaLogistics extends Logistics {
    Transport createTransport() { return new Ship(); }
}

// Adding drone delivery = new subclass only
class AirLogistics extends Logistics {
    Transport createTransport() { return new Drone(); }
}

Logistics logistics = new RoadLogistics();
logistics.planDelivery();  // "Delivering by land in a box"

logistics = new AirLogistics();
logistics.planDelivery();  // "Delivering by air via drone"
```

### Registry factory (Python)

```python
from typing import Callable, Dict


class Notification:
    def send(self, message: str) -> None:
        raise NotImplementedError


class Email(Notification):
    def send(self, message: str) -> None:
        print(f"email: {message}")


class Sms(Notification):
    def send(self, message: str) -> None:
        print(f"sms: {message}")


_REGISTRY: Dict[str, Callable[[], Notification]] = {}


def register(kind: str, ctor: Callable[[], Notification]) -> None:
    _REGISTRY[kind] = ctor


def create(kind: str) -> Notification:
    try:
        return _REGISTRY[kind]()
    except KeyError:
        raise ValueError(f"Unknown type: {kind}")


register("EMAIL", Email)
register("SMS", Sms)
create("SMS").send("OTP 4821")
```

Adding Slack is a new class plus one `register("SLACK", Slack)`; `create` never changes.

## 5. Failure Modes, Tradeoffs & Reality

| Failure Mode | Symptom | Root Cause | Fix |
|---|---|---|---|
| `new ConcreteClass()` scattered in callers | Constructor change breaks many files | Creation not centralised | Route creation through a factory |
| Ever-growing `if/else` factory | Every new type edits one hot method | Simple Factory used past its closed set | Registry map or Factory Method (subclass per type) |
| Factory returns concrete type | `createTruck()` returns `Truck`, callers couple to it | Return type not the interface | Return the interface or abstract type |
| Factory for a single type | Extra classes, no variation | Over-engineering | Keep `new` until a second type appears |
| Stringly-typed dispatch | Typo `"Sms"` fails at runtime | Free-form type argument | Use an `enum` or a typed registry key |
| Subclass explosion | One creator subclass per trivial product | Factory Method where a parameter would do | Fall back to Simple Factory or registry |
| Factory hides required dependencies | Products built with hidden globals | Factory reaches into static state | Pass dependencies into the factory |

**What breaks first in practice:** the simple factory's `switch`. It is fine at three types and painful at thirty, and the real damage is merge conflicts and a factory that has grown a dependency on every product's collaborators. The usual correction is a registry or an enum with a constructor reference per constant, not jumping straight to a class hierarchy of creators.

### When not to use it

Factory is overkill when there is exactly one concrete type and no realistic second one: a direct `new` is simpler to read and to debug. Avoid it when the choice is really behaviour swapped at runtime on an existing object (that is Strategy), or when long-lived collaborators are better wired once by a DI container. A factory that merely forwards to `new X()` with no selection logic adds an indirection that earns nothing.

## 6. Interview Angles

**[Easy] What problem does the Factory pattern solve?**
It removes concrete-class instantiation from client code. Callers depend on an interface and ask a factory for an instance, so adding a type does not edit the caller, and construction logic lives in one place.

**Cross-questions to expect:** Where does the `new` go now? How does this help testing?
**Trap:** Saying the factory "removes" the `if/else`. A Simple Factory only relocates it; the benefit is isolation, not elimination.

**[Medium] Factory Method vs Abstract Factory?**
Factory Method creates one product and lets a subclass choose its concrete type (`Logistics.createTransport()`). Abstract Factory creates a family of related products (`GUIFactory` yielding a matching `Button` and `Checkbox`) and guarantees they belong together. Factory Method uses inheritance; Abstract Factory is usually an object passed in by composition, and often each of its methods is itself a factory method.

**Cross-questions to expect:** When would a family be wrong to mix? Can an Abstract Factory be built from Factory Methods?
**Trap:** Calling a static `create(type)` helper "Factory Method". That is Simple Factory; Factory Method requires subclass override.

**[Medium] How does Factory relate to OCP?**
Simple Factory violates it at the factory: a new type means editing it. Factory Method satisfies it: a new subclass is added, nothing existing is modified. A registry-based factory also satisfies it for callers and for the factory body. See [02-open-closed.md](../../02-solid-principles/02-open-closed.md).

**Cross-questions to expect:** Is it acceptable to violate OCP once in a Simple Factory? How would you avoid reflection in a registry?
**Trap:** Claiming Factory Method has no cost; it adds a class per product and requires the creator to be extensible.

**[Hard] Parking-lot LLD: vehicles, spot types, and payment methods all vary. Do you add a factory for each?**
Only where the variation is real and callers would otherwise branch. A `VehicleFactory` keyed by an enum is justified because tickets are created from runtime input; a factory for a class with one implementation is noise. I would use a registry or enum-keyed `Supplier` for closed sets, and a Factory Method only when the creator carries logic (for example a `PaymentFlow` base class whose subclass picks the processor). I would also check [05-spotting-the-pattern.md](../../00-methodology/05-spotting-the-pattern.md) to confirm the signal is "different types created from input", not "different behaviours", which is Strategy.

**Cross-questions to expect:** Factory vs DI container? Factory vs Strategy? How do you unit test the creator?
**Trap:** Adding factories for everything to look pattern-literate. Interviewers penalise indirection with no second implementation.

## 7. Takeaways & Connections

- Isolate `new` behind a named place so callers depend on an interface and new types do not edit them.
- Simple Factory is pragmatic but violates OCP locally; Factory Method satisfies OCP via subclassing; registries give OCP without a hierarchy.
- Factory Method = one product, subclass chooses; Abstract Factory = matched family, see [abstract-factory-pattern.md](abstract-factory-pattern.md).
- Do not add a factory for a single implementation.
- Sibling creational patterns: [builder-pattern.md](builder-pattern.md) (many optional fields), [prototype-pattern.md](prototype-pattern.md) (clone costly objects), [singleton.md](singleton.md) (one instance).
- Principle backing: [02-open-closed.md](../../02-solid-principles/02-open-closed.md), [05-dependency-inversion.md](../../02-solid-principles/05-dependency-inversion.md).
- Recognition and framing: [05-spotting-the-pattern.md](../../00-methodology/05-spotting-the-pattern.md), [02-lld-template.md](../../../07-interview-templates/01-frameworks/02-lld-template.md).
- Applied in: [Design Chess](../../06-problems/02-frequent-problems/07-design-chess.md), [Snake and Ladder](../../06-problems/02-frequent-problems/08-design-snake-and-ladder.md), [Hotel Management](../../06-problems/02-frequent-problems/11-design-hotel-management.md), [Locker Service](../../06-problems/02-frequent-problems/15-design-locker-service.md), [Notification System](../../06-problems/02-frequent-problems/16-design-notification-system.md), [Library Management](../../06-problems/03-domain-specific/20-design-library-management.md), [Ride Sharing](../../06-problems/03-domain-specific/22-design-ride-sharing.md), [Minesweeper](../../06-problems/04-advanced-niche/25-design-minesweeper.md).
- Condensed book notes: [Factory Method (Dive Into Design Patterns)](../../../08-reference/book-notes/dive-into-design-patterns/04-creational/01-factory-method.md).
