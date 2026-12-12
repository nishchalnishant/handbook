---
module: "System Design / Low-Level Design"
topic: "Bridge Pattern"
subtopic: "Decoupling two orthogonal dimensions of variation (abstraction and implementation) via composition"
prerequisites: ["../../02-solid-principles/02-open-closed.md", "../../02-solid-principles/01-single-responsibility.md"]
difficulty: "intermediate"
tags: ["lld", "design-patterns", "structural", "bridge", "composition"]
status: "unread"
---

# Bridge Pattern

```mermaid
classDiagram
    class VideoPlayer {
        <<abstract>>
        #VideoQuality quality
        +VideoPlayer(VideoQuality quality)
        +play(String title)*
    }
    class WebPlayer {
        +play(String title)
    }
    class MobilePlayer {
        +play(String title)
    }
    class VideoQuality {
        <<interface>>
        +load(String title)
    }
    class HDQuality {
        +load(String title)
    }
    class UltraHDQuality {
        +load(String title)
    }
    VideoPlayer <|-- WebPlayer
    VideoPlayer <|-- MobilePlayer
    VideoQuality <|.. HDQuality
    VideoQuality <|.. UltraHDQuality
    VideoPlayer o-- VideoQuality : "bridge"
```

## 1. The Problem & Intuition

You are building a video player that must run across platforms (`Web`, `Mobile`, `SmartTV`) and stream across quality tiers (`SD`, `HD`, `4K`). Modeling both dimensions through inheritance creates one subclass per pair:

```java
class WebSDPlayer { void play(String title) { } }
class WebHDPlayer { void play(String title) { } }
class Web4KPlayer { void play(String title) { } }
class MobileSDPlayer { void play(String title) { } }
// ... 3 platforms x 3 qualities = 9 classes
```

Three things break as this grows. First is **Cartesian-product class explosion**: `M` platforms x `N` qualities require `M * N` subclasses, so adding `SmartWatch` spawns 3 classes and adding `8K` spawns 4. Second is **duplication**: HD decoding logic is copied across `WebHDPlayer`, `MobileHDPlayer`, and `SmartTVHDPlayer`. Third is **static compile-time binding**: a mobile player cannot downgrade from `4K` to `SD` at runtime when cellular bandwidth drops because the quality is baked into the class name.

The **Bridge pattern** fixes this by splitting the two orthogonal dimensions into two independent hierarchies—an **Abstraction** (what platform/control you use) holding a reference to an **Implementor** (how the rendering/quality executes)—just like a TV remote (Basic, Universal, Smart) controlling any TV brand (Sony, LG, Samsung) through a common IR/API interface without needing `UniversalRemoteForSonyTV`.

## 2. First-Principles Mechanics

Four participants form the bridge:

- **Abstraction (`VideoPlayer`)**: defines the high-level control layer and holds a `protected` reference (`quality`) to the implementor—this reference *is* the bridge.
- **Refined Abstractions (`WebPlayer`, `MobilePlayer`, `SmartTVPlayer`)**: extend platform-specific control flow while delegating rendering work to `quality`.
- **Implementor (`VideoQuality`)**: defines the lower-level capability interface (`load(title)`), which does not have to match the Abstraction's methods 1-to-1.
- **Concrete Implementors (`SDQuality`, `HDQuality`, `UltraHDQuality`)**: supply each implementation independently.

Because both sides vary separately, `M` platforms + `N` qualities require `M + N` classes instead of `M * N`. Java's **JDBC** is the canonical JDK example: your application codes against `java.sql.Connection` / `Statement` (abstraction) while each vendor ships a `Driver` (implementor).

### Bridge vs Strategy vs Adapter

| Pattern | Intent | Structure | When Chosen |
|---|---|---|---|
| **Bridge** | Decouple two independent **class hierarchies** (M + N vs M x N) | Abstraction hierarchy composes Implementor hierarchy | Upfront design when two axes grow independently |
| [Strategy](../03-behavioral/strategy-pattern.md) | Swap one **algorithm** inside a context | Single Context composes interchangeable Strategy | Behavioral variation along one axis |
| [Adapter](adapter-pattern.md) | Retrofit **incompatible** existing interfaces | Wrapper translates Target -> Adaptee | Integration after classes already exist |

## 3. Worked Numerical / Trace Example

Compare class growth as platforms and quality tiers expand:

| Dimensions | Pure Inheritance (`M x N`) | Bridge (`M + N`) | Classes Saved |
|---|---|---|---|
| 3 platforms, 3 qualities | `3 x 3 = 9` | `3 + 3 = 6` | 3 |
| Add `SmartWatch` (+1 platform) | `4 x 3 = 12` (+3 classes) | `4 + 3 = 7` (+1 class) | 5 |
| Add `8K` (+1 quality) | `4 x 4 = 16` (+4 classes) | `4 + 4 = 8` (+1 class) | 8 |
| 5 shapes x 6 renderers | `5 x 6 = 30` | `5 + 6 = 11` | 19 |

**Runtime execution trace (`new MobilePlayer(new UltraHDQuality()).play("Inception")`):**

1. Caller constructs `UltraHDQuality` and injects it into `MobilePlayer`.
2. `MobilePlayer.play("Inception")` runs platform-specific setup (`"Mobile Platform:"`).
3. `MobilePlayer` delegates through the bridge field `quality.load("Inception")`.
4. Dynamic dispatch executes `UltraHDQuality.load("Inception")`. If network bandwidth drops mid-session, swapping the reference to `new SDQuality()` (via setter or new wrapper) changes streaming quality immediately without changing platform code.

## 4. Minimal Code / Config / Execution Pattern

```java
// 1. Implementor interface — quality dimension
interface VideoQuality {
    void load(String title);
}

class SDQuality implements VideoQuality {
    public void load(String title) { System.out.println("Streaming " + title + " in SD"); }
}

class HDQuality implements VideoQuality {
    public void load(String title) { System.out.println("Streaming " + title + " in HD"); }
}

class UltraHDQuality implements VideoQuality {
    public void load(String title) { System.out.println("Streaming " + title + " in 4K"); }
}

// 2. Abstraction — holds the bridge reference to VideoQuality
abstract class VideoPlayer {
    protected VideoQuality quality;

    protected VideoPlayer(VideoQuality quality) {
        this.quality = quality;
    }

    public void setQuality(VideoQuality quality) {
        this.quality = quality; // supports runtime switching
    }

    abstract void play(String title);
}

// 3. Refined Abstractions — platform dimension
class WebPlayer extends VideoPlayer {
    public WebPlayer(VideoQuality quality) { super(quality); }

    @Override
    void play(String title) {
        System.out.print("Web -> ");
        quality.load(title);
    }
}

class MobilePlayer extends VideoPlayer {
    public MobilePlayer(VideoQuality quality) { super(quality); }

    @Override
    void play(String title) {
        System.out.print("Mobile -> ");
        quality.load(title);
    }
}
```

Python equivalent using `ABC` and `Protocol`:

```python
from abc import ABC, abstractmethod
from typing import Protocol


class VideoQuality(Protocol):
    def load(self, title: str) -> str: ...


class HDQuality:
    def load(self, title: str) -> str:
        return f"Streaming {title} in HD"


class UltraHDQuality:
    def load(self, title: str) -> str:
        return f"Streaming {title} in 4K"


class VideoPlayer(ABC):
    def __init__(self, quality: VideoQuality) -> None:
        self.quality = quality

    @abstractmethod
    def play(self, title: str) -> str: ...


class WebPlayer(VideoPlayer):
    def play(self, title: str) -> str:
        return f"Web: {self.quality.load(title)}"


class MobilePlayer(VideoPlayer):
    def play(self, title: str) -> str:
        return f"Mobile: {self.quality.load(title)}"
```

## 5. Failure Modes, Tradeoffs & Production Reality

| Failure Mode | Symptom | Root Cause | Fix |
|---|---|---|---|
| Premature Bridge | Extra interfaces & classes for a single varying axis | Applying Bridge when only 1 dimension ever changes | Use simple [Strategy](../03-behavioral/strategy-pattern.md) or direct interface |
| Leaky implementor details | `WebPlayer` casts `quality` to `UltraHDQuality` | `VideoQuality` interface is too narrow for platform needs | Enrich the `Implementor` contract cleanly, never downcast |
| 3+ dimension creep | `VideoPlayer` grows `quality`, `drm`, `subtitle`, `codec` bridges | Stuffing every axis into one bloated constructor | Group cohesive capabilities or combine with [Decorator](decorator-pattern.md) |
| Confused call tracing | Developers struggle to trace where behavior executes | Jumping across two parallel hierarchies at runtime | Keep abstraction methods focused and document the bridge boundary |

**What breaks first in practice:** **over-abstraction on one stable dimension**. When one side only ever has one concrete class (for example, only one renderer), Bridge adds two files of indirection for zero decoupling gain. Introduce the bridge only when a second concrete variant on *both* axes is real or imminent.

### When not to use it

Bridge is a design-time decision about two axes that will both keep growing. Do not apply it to a hierarchy that has one axis, or where the second axis has a single implementation and no plausible sibling: you pay for an extra interface and a delegation hop with no payoff. If you are only swapping an algorithm inside one class, Strategy is the lighter tool, and if you are retrofitting two existing incompatible classes, you want Adapter. Refactor toward Bridge when you notice class names forming a grid such as `RedCircle`, `BlueCircle`, `RedSquare`.

## 6. Interview Angles

**[Easy] What problem does the Bridge pattern solve?**
It prevents combinatorial (`M x N`) subclass explosion when a class varies along two orthogonal dimensions (such as `Shape x Color` or `Platform x VideoQuality`) by splitting them into two separate hierarchies linked by composition (`M + N` classes).
**Cross-questions to expect:** Give a real-world analogy or JDK example (Remote + TV; JDBC `Connection` + `Driver`).
**Trap:** Explaining Bridge as just "an interface with implementations," missing that *both* sides are independent hierarchies.

**[Medium] Bridge vs Strategy vs Adapter?**
Bridge and Strategy share a similar UML shape (composition + delegation), but Strategy swaps one behavioral algorithm inside a context, whereas Bridge decouples two independent hierarchies (`Abstraction` and `Implementor`) upfront so both can be extended without modifying each other. Adapter is applied *retroactively* to make incompatible existing interfaces work together; Bridge is designed *upfront*.
**Cross-questions to expect:** Can you swap the Implementor at runtime? How do you model `Circle/Square` x `Vector/Raster` cleanly?
**Trap:** Claiming Bridge and Strategy are identical because both compose an interface.

**[Hard] Design a cross-platform notification/rendering engine with 3+ axes (channel, urgency, locale) without constructor bloat.**
Use Bridge along the two primary structural hierarchies (e.g., `Notification` urgency/workflow abstraction bridging to `ChannelProvider` like Email/SMS/Push), and handle orthogonal cross-cutting formatting or delivery wrappers (locale formatting, retry, encryption) via [Decorator](decorator-pattern.md) or [Strategy](../03-behavioral/strategy-pattern.md) rather than adding five separate bridge fields into one base class.
**Cross-questions to expect:** How do you prevent a Refined Abstraction from downcasting the Implementor? How do you test both hierarchies independently?
**Trap:** Creating `UrgentEmailWithRetryNotification` subclasses or cramming four unrelated bridge fields into one abstract constructor.

## 7. Takeaways & Connections

- Spot Bridge whenever two orthogonal dimensions threaten an `M x N` inheritance explosion—composition turns `M x N` into `M + N`.
- Abstraction = high-level control (`VideoPlayer`, JDBC `Connection`); Implementor = underlying mechanism (`VideoQuality`, vendor `Driver`).
- Bridge is an upfront structural split of two hierarchies; [Strategy](../03-behavioral/strategy-pattern.md) swaps one algorithm; [Adapter](adapter-pattern.md) retrofits incompatible existing APIs.
- Siblings: [Composite](composite-pattern.md), [Decorator](decorator-pattern.md), [Facade](facade-pattern.md).
- Principles & framing: [Open/Closed](../../02-solid-principles/02-open-closed.md), [Single Responsibility](../../02-solid-principles/01-single-responsibility.md), [Spotting the pattern](../../00-methodology/05-spotting-the-pattern.md), [LLD template](../../../07-interview-templates/01-frameworks/02-lld-template.md).
- Condensed book notes: [Bridge (Dive Into Design Patterns)](../../../08-reference/book-notes/dive-into-design-patterns/05-structural/02-bridge.md).
