---
module: "System Design / Low-Level Design"
topic: "Facade Pattern"
subtopic: "Coarse-grained orchestration entry point hiding multi-subsystem coordination without locking out power users"
prerequisites: ["../../02-solid-principles/01-single-responsibility.md", "../../02-solid-principles/05-dependency-inversion.md"]
difficulty: "beginner"
tags: ["lld", "design-patterns", "structural", "facade", "orchestration"]
status: "unread"
---

# Facade Pattern

```mermaid
classDiagram
    class OrderController {
        -OrderFacade orderFacade
        +placeOrder(Order order, User user)
    }
    class OrderFacade {
        -InventoryService inventory
        -PaymentService payment
        -InvoiceService invoice
        -ShippingService shipping
        -LoyaltyService loyalty
        +placeOrder(Order order, User user)
    }
    class InventoryService
    class PaymentService
    class InvoiceService
    class ShippingService
    class LoyaltyService
    OrderController ..> OrderFacade : "calls 1 method"
    OrderFacade o-- InventoryService
    OrderFacade o-- PaymentService
    OrderFacade o-- InvoiceService
    OrderFacade o-- ShippingService
    OrderFacade o-- LoyaltyService
```

## 1. The Problem & Intuition

Placing a single order requires calling five separate services in exact sequence: reserve inventory, charge payment, generate an invoice, schedule shipping, and award loyalty points. Putting that coordination directly inside the web controller forces every entry point to own the workflow:

```java
public class OrderController {
    public void placeOrder(Order order, User user) {
        inventoryService.reserve(order.getProductId(), order.getQty());
        paymentService.charge(user.getPaymentMethod(), order.getTotal());
        invoiceService.generate(order, user);
        shippingService.scheduleDelivery(order, user.getAddress());
        loyaltyService.addPoints(user.getId(), order.getTotal());
    }
}
```

Four things break as the system grows. The controller imports and couples directly to five downstream subsystems. It violates Single Responsibility by owning checkout orchestration alongside HTTP parsing. Mobile, CLI, and batch callers duplicate the exact five-step sequence (and drift when step order changes). And unit-testing the controller requires mocking five services instead of one.

The **Facade pattern** introduces one coarse-grained entry point (`OrderFacade.placeOrder()` or `HomeTheaterFacade.watchMovie()`) that coordinates the subsystem sequence internally—just like a hotel concierge who books the restaurant, calls the cab, and schedules room service from one phone call while still letting guests call departments directly when needed.

## 2. First-Principles Mechanics

Three participants carry the pattern:

- **Facade (`OrderFacade`, `HomeTheaterFacade`)**: exposes a small set of high-level workflow methods and holds references to the subsystem collaborators.
- **Subsystem classes (`InventoryService`, `PaymentService`, `Amplifier`, `Projector`)**: implement the actual domain work and know nothing about the facade.
- **Clients (`OrderController`)**: call the facade instead of orchestrating subsystem calls directly.

A Facade **simplifies without forbidding**: subsystem classes remain public and independently usable for advanced or low-level callers. In Java/Spring, `@Service` orchestration classes and logging facades like SLF4J (`LoggerFactory` hiding Logback/Log4j2 backends) or `java.net.URL.openConnection()` (hiding sockets and protocol handlers) are everyday facades.

### Facade vs Adapter vs Proxy

| Pattern | Interface Changed? | Objects Wrapped | Primary Intent |
|---|---|---|---|
| **Facade** | Yes (new simpler API) | Many subsystem classes | Simplify multi-step subsystem coordination |
| [Adapter](adapter-pattern.md) | Yes (existing -> expected) | Usually 1 | Translate an incompatible API into a target contract |
| [Proxy](proxy-pattern.md) | No (identical contract) | 1 | Control access (lazy init, auth, caching, RPC) |

## 3. Worked Numerical / Trace Example

Compare `OrderController` coupling and edit blast radius when loyalty points must move *before* invoice generation (or when `HomeTheaterFacade.watchMovie("Inception")` runs 8 subsystem steps):

| Metric | Direct Controller Orchestration | Via `OrderFacade` |
|---|---|---|
| Subsystem imports in Web + Mobile + Batch callers | `3 callers x 5 services = 15 edges` | `3 callers x 1 facade = 3 edges` |
| Files edited to reorder `invoice` & `loyalty` | 3 controller/job files | **1 file (`OrderFacade`)** |
| Mock objects needed in `OrderController` unit test | 5 mocks | 1 mock (`OrderFacade`) |

**Trace (`homeTheater.watchMovie("Inception")`):**

1. Client invokes 1 method: `homeTheater.watchMovie("Inception")`.
2. Facade executes 8 ordered subsystem calls: `lights.dim(10)` -> `proj.on()` -> `proj.setInput("HDMI-1")` -> `proj.setResolution("4K")` -> `amp.on()` -> `amp.setVolume(5)` -> `streaming.connect()` -> `streaming.play("Inception")`.
3. Client receives playback with zero imports of `Lights`, `Projector`, `Amplifier`, or `StreamingService`.

## 4. Minimal Code / Config / Execution Pattern

```java
class Amplifier {
    public void on()                 { System.out.println("Amp ON"); }
    public void off()                { System.out.println("Amp OFF"); }
    public void setVolume(int level) { System.out.println("Amp Volume: " + level); }
}

class Projector {
    public void on()                     { System.out.println("Projector ON"); }
    public void off()                    { System.out.println("Projector OFF"); }
    public void setInput(String src)     { System.out.println("Projector Input: " + src); }
    public void setResolution(String r)  { System.out.println("Projector Resolution: " + r); }
}

class Lights {
    public void on()           { System.out.println("Lights ON"); }
    public void dim(int level) { System.out.println("Lights dimmed to " + level + "%"); }
}

class StreamingService {
    public void connect()          { System.out.println("Streaming connected"); }
    public void play(String movie) { System.out.println("Playing: " + movie); }
    public void stop()             { System.out.println("Streaming stopped"); }
}

// Facade — orchestrates subsystems behind coarse-grained workflows
class HomeTheaterFacade {
    private final Amplifier amp;
    private final Projector proj;
    private final Lights lights;
    private final StreamingService streaming;

    public HomeTheaterFacade(Amplifier amp, Projector proj, Lights lights, StreamingService streaming) {
        this.amp = amp;
        this.proj = proj;
        this.lights = lights;
        this.streaming = streaming;
    }

    public void watchMovie(String movie) {
        lights.dim(10);
        proj.on();
        proj.setInput("HDMI-1");
        proj.setResolution("4K");
        amp.on();
        amp.setVolume(5);
        streaming.connect();
        streaming.play(movie);
    }

    public void endMovie() {
        streaming.stop();
        amp.off();
        proj.off();
        lights.on();
    }
}
```

Python equivalent showing `OrderFacade` coordinating five services cleanly:

```python
from typing import Protocol


class InventoryService(Protocol):
    def reserve(self, item_id: str, qty: int) -> None: ...


class PaymentService(Protocol):
    def charge(self, user_id: str, amount: float) -> str: ...


class ShippingService(Protocol):
    def schedule(self, order_id: str, address: str) -> None: ...


class OrderFacade:
    def __init__(self, inventory: InventoryService, payment: PaymentService, shipping: ShippingService) -> None:
        self._inventory = inventory
        self._payment = payment
        self._shipping = shipping

    def place_order(self, order_id: str, user_id: str, item_id: str, qty: int, amount: float, address: str) -> str:
        self._inventory.reserve(item_id, qty)
        receipt = self._payment.charge(user_id, amount)
        self._shipping.schedule(order_id, address)
        return receipt
```

## 5. Failure Modes, Tradeoffs & Production Reality

| Failure Mode | Symptom | Root Cause | Fix |
|---|---|---|---|
| God Object Facade | `AppFacade` grows to 2,000 lines & 25 injected services | Dumping unrelated workflows and business logic into one facade | Split into bounded facades (`OrderFacade`, `BillingFacade`); keep domain rules inside subsystems |
| 1-to-1 passthrough wrapper | Facade exposes 30 methods forwarding 1:1 to subsystems | Wrapping without simplifying or orchestrating workflows | Expose coarse-grained use cases (`placeOrder`), not fine-grained passthroughs |
| Facade hides failures silently | Payment fails after inventory reserved, leaving leaked stock | No rollback/compensation around multi-step orchestration | Handle error propagation / compensating rollback (or Saga) explicitly |
| Concrete `new` inside Facade | Impossible to unit-test `HomeTheaterFacade` with mocks | Facade instantiates `new Amplifier()` in constructor | Inject subsystems via constructor (Dependency Inversion) |
| Blocking power users | Callers forced to add weird boolean flags to `watchMovie()` | Hiding subsystems as package-private when advanced tweaks are needed | Keep subsystem classes accessible or layer smaller sub-facades |

### When not to use it

Do not add a Facade over a subsystem that already has three or four clear methods, because the extra layer only forces readers through another indirection. Avoid it as a way to hide a bad subsystem API permanently (fix the subsystem instead), and avoid putting business rules inside it: a facade orchestrates calls, the domain objects own the rules. If callers need different views of the same subsystem, several small facades beat one general one.

### Where it shows up in real systems

An API gateway or backend-for-frontend is a Facade at service scale: one `GET /home` call fans out to profile, recommendations and cart services. SLF4J hides Logback and Log4j2, and Spring's `JdbcTemplate` hides connection, statement and result-set handling. The same failure applies at both scales: once a facade coordinates several side effects, partial failure needs a compensating step or a saga, not a silent catch.

**What breaks first in practice:** the facade turning into a **God Object** and **partial-failure inconsistency** during multi-step workflows. Teams start with a clean `OrderFacade`, keep adding every feature (`refundOrder`, `applyPromo`, `generateTaxReport`) into the same class, and forget that orchestrating 5 services means step 3 failing requires compensating steps 1–2.

## 6. Interview Angles

**[Easy] What is the Facade pattern and how does it differ from Adapter?**
Facade creates a new, simplified, coarse-grained interface over a complex subsystem of many classes (like `OrderFacade.placeOrder()` coordinating inventory, payment, and shipping). Adapter translates *one* existing incompatible interface into another target interface your code expects. Facade is about simplification; Adapter is about compatibility.
**Cross-questions to expect:** Give a real-world or Spring/JDK example (Spring `@Service` layer, SLF4J, `URL.openConnection()`).
**Trap:** Saying Facade forbids callers from touching the underlying subsystems—it offers convenience, not mandatory encapsulation.

**[Medium] How do you prevent a Facade from becoming a God Class that violates SRP?**
Keep the Facade focused on *one cohesive workflow boundary* (e.g., `OrderFacade` for order placement, not entire user management) and restrict it strictly to **coordination**—validation, pricing, and inventory locking logic stay inside their respective domain services. Inject subsystem interfaces via constructor so the Facade remains testable and obeys Dependency Inversion.
**Cross-questions to expect:** When is a Facade just pointless boilerplate? How does Facade compare to Mediator?
**Trap:** Building a 1-to-1 passthrough facade where every method just forwards a single call with zero orchestration.

**[Hard] In `OrderFacade.placeOrder()`, `paymentService.charge()` succeeds but `shippingService.schedule()` throws. How does Facade handle partial failure?**
A naive sequential Facade leaves inventory reserved and money charged without a shipment. Keep the Facade clean by either wrapping steps in explicit compensating actions (e.g., `try/catch` calling `payment.refund()` and `inventory.release()`), or delegating asynchronous multi-service consistency to an explicit Saga / Outbox workflow while the Facade remains the thin synchronous API entry point returning `ACCEPTED` + `order_id`.
**Cross-questions to expect:** When do you split one Facade into multiple sub-facades? How do you evolve subsystem v1 -> v2 behind a Facade without breaking clients?
**Trap:** Assuming wrapping five remote service calls inside one Facade method gives transactional atomicity for free.

## 7. Takeaways & Connections

- Facade hides multi-subsystem coordination behind a small, cohesive workflow API (`placeOrder()`, `watchMovie()`) while keeping subsystems accessible for advanced callers.
- Inject dependencies into the Facade and keep business rules inside the subsystems so the Facade does not rot into a God Object.
- Facade *simplifies many* classes with a new API; [Adapter](adapter-pattern.md) *translates one* incompatible API; [Proxy](proxy-pattern.md) *controls access* through the same API.
- Principles & method: [Single Responsibility](../../02-solid-principles/01-single-responsibility.md), [Dependency Inversion](../../02-solid-principles/05-dependency-inversion.md), [Spotting the pattern](../../00-methodology/05-spotting-the-pattern.md), [LLD template](../../../07-interview-templates/01-frameworks/02-lld-template.md).
- Applied in: [S3 Object Storage](../../06-problems/04-advanced-niche/26-design-s3-object-storage.md).
- Condensed book notes: [Facade (Dive Into Design Patterns)](../../../08-reference/book-notes/dive-into-design-patterns/05-structural/05-facade.md); overview of the family in [structural overview](../../../08-reference/book-notes/dive-into-design-patterns/05-structural/00-structural-overview.md).
