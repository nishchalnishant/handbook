---
module: "System Design / Low-Level Design"
topic: "State Pattern"
subtopic: "State-specific behavior and self-transitions; State vs Strategy vs transition tables"
prerequisites: ["../../02-solid-principles/01-single-responsibility.md", "../../02-solid-principles/02-open-closed.md", "strategy-pattern.md"]
difficulty: "intermediate"
tags: ["lld", "design-patterns", "behavioral", "state", "fsm", "java"]
status: "unread"
---

# State Pattern

```mermaid
classDiagram
    class State {
        <<interface>>
        +insertCoin(VendingMachine m)
        +selectProduct(VendingMachine m)
        +dispense(VendingMachine m)
    }
    class VendingMachine {
        -State currentState
        -int stock
        +setState(State s)
        +insertCoin()
        +selectProduct()
        +dispense()
    }
    class IdleState {
        +insertCoin(VendingMachine m)
        +selectProduct(VendingMachine m)
        +dispense(VendingMachine m)
    }
    class HasCoinState {
        +insertCoin(VendingMachine m)
        +selectProduct(VendingMachine m)
        +dispense(VendingMachine m)
    }
    class DispensingState {
        +insertCoin(VendingMachine m)
        +selectProduct(VendingMachine m)
        +dispense(VendingMachine m)
    }
    class OutOfStockState {
        +insertCoin(VendingMachine m)
        +selectProduct(VendingMachine m)
        +dispense(VendingMachine m)
    }
    State <|.. IdleState
    State <|.. HasCoinState
    State <|.. DispensingState
    State <|.. OutOfStockState
    VendingMachine o-- State : "delegates to"
```

## 1. The Problem & Intuition

You are designing a `VendingMachine` with four states (`IDLE`, `HAS_COIN`, `DISPENSING`, `OUT_OF_STOCK`) and three actions (`insertCoin()`, `selectProduct()`, `dispense()`). The intuitive first attempt tracks a state string and branches inside every method:

```java
class VendingMachine {
    private String state = "IDLE";

    public void insertCoin() {
        if (state.equals("IDLE")) { state = "HAS_COIN"; }
        else if (state.equals("HAS_COIN")) { reject("Coin already inserted"); }
        else if (state.equals("DISPENSING")) { reject("Wait, dispensing"); }
        else if (state.equals("OUT_OF_STOCK")) { reject("Sold out"); }
    }

    public void selectProduct() {
        if (state.equals("IDLE")) { reject("Insert coin first"); }
        else if (state.equals("HAS_COIN")) { state = "DISPENSING"; }
        // ... repeated across every action
    }
}
```

Four things break as the state machine grows. Conditional branches multiply as $O(S \times A)$ ($S$ states $\times$ $A$ actions): `6` states and `5` actions scatter `30` `if/else` blocks across five methods. Adding one new state (`MAINTENANCE`) forces edits inside every method, violating the Open/Closed Principle. Behavior for a single state is fragmented across the entire file instead of living in one cohesive unit. And invalid transitions compile without warning until an ad-hoc runtime branch catches them.

The constraint is that **each state should encapsulate all behavior valid in that state and drive valid transitions to successor states**. The **State** pattern models every state as a class implementing a common `State` interface, while the `Context` (`VendingMachine`) holds `currentState` and delegates every action to it—so the object appears to change its class at runtime. Mental model: a traffic light. Green lets cars pass and advances to Yellow; Yellow slows traffic and advances to Red; Red stops traffic and advances to Green. The intersection controller does not contain a giant `if (color == ...)` table—each phase knows its own rules and next phase.

## 2. First-Principles Mechanics

Three participants define the pattern:

| Participant | Role | Example |
|---|---|---|
| **State** | Declares all operations whose behavior varies by state | `VendingState` |
| **Concrete State** | Implements behavior for one state and triggers transitions via `context.setState(...)` | `IdleState`, `HasCoinState`, `DispensingState`, `OutOfStockState` |
| **Context** | Holds `currentState` and delegates all external calls; exposes controlled transition hooks | `VendingMachine` |

Two design choices always come up in LLD reviews:

1. **Where do transitions live?** Putting `context.setState(next)` inside **ConcreteState** localizes each state's exits cleanly, though states now know their direct neighbors. Putting transitions in a **central transition table** (`Map<(State, Event), State>`) inside the Context keeps states decoupled from each other and makes the full FSM graph auditable in one place.
2. **Stateless Flyweight states vs per-instance states:** If state methods accept `Context` (`insertCoin(VendingMachine m)`) instead of storing a `machine` field, each state class can be a reusable singleton/[Flyweight](../02-structural/flyweight-pattern.md) shared across 10,000 `VendingMachine` instances with zero allocation per transition. In Java, simple state machines also fit cleanly into **enums with abstract methods** (`enum OrderState { NEW { ... }, PAID { ... }; abstract OrderState next(); }`).

### State versus its neighbours

| Pattern / Approach | Who chooses / drives changes | Sibling awareness | Mechanism | Best when |
|---|---|---|---|---|
| **State** | Context / states self-transition automatically on events | Yes (states know successor states) | Composition + polymorphism | Entity moves through a multi-step lifecycle (`VendingMachine`, `Order`, `Elevator`) |
| **[Strategy](strategy-pattern.md)** | Client / DI injects once for the task | No (algorithms are independent) | Composition + polymorphism | Swapping interchangeable algorithms (`CreditCard` vs `PayPal`) |
| **Enum + Transition Table** | Centralized `(State, Event) -> NextState` lookup | Enum entries stay decoupled | Data table / enum methods | Transitions are pure data with little per-state code |
| **[Chain of Responsibility](chain-of-responsibility.md)** | Chain links pass or handle one request | Only `next` link | Linked pipeline | Routing a request to an unknown handler |

State and Strategy share the exact same UML diagram; the distinction is **intent and transition ownership** (client-selected algorithm vs internal lifecycle self-transition).

## 3. Worked Numerical / Trace Example

Trace of `VendingMachine` starting with `stock = 1`, `currentState = IDLE`:

| Step | Action | State before | Guard / Action taken | `stock` after | State after |
|---|---|---|---|---|---|
| 1 | `selectProduct()` | `IDLE` | Rejected ("Insert coin first") | 1 | `IDLE` |
| 2 | `insertCoin()` | `IDLE` | Coin accepted | 1 | `HAS_COIN` |
| 3 | `insertCoin()` | `HAS_COIN` | Rejected ("Coin already inserted") | 1 | `HAS_COIN` |
| 4 | `selectProduct()` | `HAS_COIN` | Item selected; start dispense | 1 | `DISPENSING` |
| 5 | `dispense()` | `DISPENSING` | Item dropped; `stock--` (`1 -> 0`) | 0 | `OUT_OF_STOCK` |
| 6 | `insertCoin()` | `OUT_OF_STOCK` | Rejected ("Out of stock") | 0 | `OUT_OF_STOCK` |

**Branching complexity comparison:** With $S = 4$ states and $A = 3$ actions, naive conditionals require $4 \times 3 = 12$ scattered branches across 3 methods. At $S = 8$ states and $A = 6$ actions (such as an e-commerce `Order` lifecycle), naive code explodes to $48$ intertwined branches, whereas State gives 8 focused classes where adding `REFUND_PENDING` adds 1 class and touches only the `PAID`/`DELIVERED` exit edges.

## 4. Minimal Code / Config / Execution Pattern

Thread-safe Java `VendingMachine` using stateless flyweight state objects (zero allocation on transition) plus a synchronized context:

```java
interface VendingState {
    void insertCoin(VendingMachine machine);
    void selectProduct(VendingMachine machine);
    void dispense(VendingMachine machine);
}

class IdleState implements VendingState {
    static final IdleState INSTANCE = new IdleState();
    private IdleState() {}

    public void insertCoin(VendingMachine m) {
        System.out.println("Coin accepted");
        m.setState(HasCoinState.INSTANCE);
    }
    public void selectProduct(VendingMachine m) { System.out.println("Insert coin first"); }
    public void dispense(VendingMachine m)      { System.out.println("Insert coin first"); }
}

class HasCoinState implements VendingState {
    static final HasCoinState INSTANCE = new HasCoinState();
    private HasCoinState() {}

    public void insertCoin(VendingMachine m)    { System.out.println("Coin already inserted"); }
    public void selectProduct(VendingMachine m) {
        System.out.println("Product selected");
        m.setState(DispensingState.INSTANCE);
    }
    public void dispense(VendingMachine m)      { System.out.println("Select product first"); }
}

class DispensingState implements VendingState {
    static final DispensingState INSTANCE = new DispensingState();
    private DispensingState() {}

    public void insertCoin(VendingMachine m)    { System.out.println("Dispensing in progress"); }
    public void selectProduct(VendingMachine m) { System.out.println("Dispensing in progress"); }
    public void dispense(VendingMachine m) {
        m.releaseItem();
        if (m.getStock() > 0) {
            m.setState(IdleState.INSTANCE);
        } else {
            m.setState(OutOfStockState.INSTANCE);
        }
    }
}

class OutOfStockState implements VendingState {
    static final OutOfStockState INSTANCE = new OutOfStockState();
    private OutOfStockState() {}

    public void insertCoin(VendingMachine m)    { System.out.println("Machine out of stock"); }
    public void selectProduct(VendingMachine m) { System.out.println("Machine out of stock"); }
    public void dispense(VendingMachine m)      { System.out.println("Machine out of stock"); }
}

class VendingMachine {
    private VendingState state;
    private int stock;

    public VendingMachine(int initialStock) {
        this.stock = initialStock;
        this.state = initialStock > 0 ? IdleState.INSTANCE : OutOfStockState.INSTANCE;
    }

    public synchronized void insertCoin()    { state.insertCoin(this); }
    public synchronized void selectProduct() { state.selectProduct(this); }
    public synchronized void dispense()      { state.dispense(this); }

    void setState(VendingState next) { this.state = next; }
    int getStock()                   { return stock; }
    void releaseItem()               { stock--; System.out.println("Dispensed! Stock left: " + stock); }
}

public class Main {
    public static void main(String[] args) {
        VendingMachine vm = new VendingMachine(1);
        vm.selectProduct(); // Insert coin first
        vm.insertCoin();    // IDLE -> HAS_COIN
        vm.selectProduct(); // HAS_COIN -> DISPENSING
        vm.dispense();      // Dispensed! -> OUT_OF_STOCK
        vm.insertCoin();    // Machine out of stock
    }
}
```

Compact Java `enum` state machine idiom (ideal when states are fixed and concise):

```java
enum OrderState {
    NEW {
        OrderState pay() { return PAID; }
        OrderState cancel() { return CANCELLED; }
    },
    PAID {
        OrderState pay() { throw new IllegalStateException("Already paid"); }
        OrderState cancel() { return REFUNDED; }
    },
    CANCELLED {
        OrderState pay() { throw new IllegalStateException("Order cancelled"); }
        OrderState cancel() { return CANCELLED; }
    },
    REFUNDED {
        OrderState pay() { throw new IllegalStateException("Order refunded"); }
        OrderState cancel() { throw new IllegalStateException("Already refunded"); }
    };
    abstract OrderState pay();
    abstract OrderState cancel();
}
```

Python equivalent using stateless flyweight state classes and explicit invalid-transition errors:

```python
from abc import ABC, abstractmethod


class State(ABC):
    @abstractmethod
    def insert_coin(self, vm: "VendingMachine") -> str: ...
    @abstractmethod
    def dispense(self, vm: "VendingMachine") -> str: ...


class IdleState(State):
    def insert_coin(self, vm: "VendingMachine") -> str:
        vm.state = HAS_COIN
        return "Coin accepted"

    def dispense(self, vm: "VendingMachine") -> str:
        return "Insert coin first"


class HasCoinState(State):
    def insert_coin(self, vm: "VendingMachine") -> str:
        return "Coin already inserted"

    def dispense(self, vm: "VendingMachine") -> str:
        vm.stock -= 1
        vm.state = IDLE if vm.stock > 0 else OUT_OF_STOCK
        return "Item dispensed"


class OutOfStockState(State):
    def insert_coin(self, vm: "VendingMachine") -> str:
        return "Machine out of stock"

    def dispense(self, vm: "VendingMachine") -> str:
        return "Machine out of stock"


IDLE = IdleState()
HAS_COIN = HasCoinState()
OUT_OF_STOCK = OutOfStockState()


class VendingMachine:
    def __init__(self, stock: int) -> None:
        self.stock = stock
        self.state: State = IDLE if stock > 0 else OUT_OF_STOCK

    def insert_coin(self) -> str:
        return self.state.insert_coin(self)

    def dispense(self) -> str:
        return self.state.dispense(self)


vm = VendingMachine(stock=1)
print(vm.dispense())     # Insert coin first
print(vm.insert_coin())  # Coin accepted
print(vm.dispense())     # Item dispensed
print(vm.insert_coin())  # Machine out of stock
```

## 5. Failure Modes, Tradeoffs & Production Reality

| Failure Mode | Symptom | Root Cause | Fix |
|---|---|---|---|
| **Concurrent state transition race** | Two threads read `IDLE` and both dispense 1 remaining item | Unsynchronized `state` delegation and check-then-act | Synchronize Context methods or use optimistic CAS (`version` column in DB) |
| **Combinatorial state explosion** | `HasCoinAndCouponAndDiscountState` proliferates | Modeling orthogonal flags as Cartesian state classes | Keep flags as Context attributes / guards; only model primary lifecycle states |
| **Non-atomic side effect + transition** | Stock decremented, exception thrown, machine stuck in `DISPENSING` | Side effects happen without compensating transition on failure | Update state/invariants transactionally or catch and transition to `Error`/`Refunding` state |
| **Allocation churn under high QPS** | GC spikes from `new HasCoinState(this)` on every event | States store a `Context` reference and are re-allocated per transition | Make states stateless singletons/flyweights taking `Context` as a parameter |
| **Over-engineering 2 states** | 4 files for a simple `open`/`closed` boolean | Pattern applied to trivial binary flag | Use a plain boolean or enum until 3+ states with distinct multi-method behavior appear |

**What breaks first in practice:** **concurrent state races** (two API requests racing on the same `Order` or `VendingMachine` in `IDLE`/`PENDING` and double-fulfilling) and **state explosion** when independent flags are baked into state names instead of Context fields.

### When not to use it

With two or three states and one or two transitions, a boolean or an `enum` plus a `switch` is easier to read than five classes. If the transitions are data rather than logic (loaded from config, shown in an admin UI, or audited), prefer a transition table (`Map<State, Map<Event, State>>`) over classes. And if the behaviour varies by something the *client* picks and that never changes by itself, you want [Strategy](strategy-pattern.md), not State: the class diagrams match, but in State the objects replace each other from the inside, and in Strategy the caller swaps them from the outside.

## 6. Interview Angles

**[Easy] What is the State pattern, and when should you use it over `if/else`?**
State encapsulates each lifecycle phase into its own class behind a shared `State` interface, delegating actions from the Context to `currentState`. Use it when an object has 3+ distinct states whose behavior varies across multiple methods—eliminating $O(S \times A)$ conditionals. For 2 trivial states, a boolean or simple enum is cleaner.
**Cross-questions:** What is the downside of State? How can you avoid allocating a new state object on every transition?
**Trap:** Using State for a single flag (`isActive`) where only one method differs, adding unnecessary boilerplate.

**[Medium] State vs Strategy: identical UML, how do they differ?**
Structurally both use composition + a polymorphic interface. Intent and control differ: in **Strategy**, the *client* selects and injects an algorithm, and concrete strategies are independent and unaware of each other. In **State**, the *object itself* drives internal transitions through its lifecycle, and concrete states know which sibling state comes next.
**Cross-questions:** Should transitions live inside ConcreteState classes or a centralized transition table in the Context? How do Java enums model State cleanly?
**Trap:** Saying "State and Strategy are interchangeable because they have the same class diagram."

**[Hard] Design a thread-safe, crash-recoverable Order / Payment state machine (`CREATED -> AUTHORIZED -> CAPTURED -> SETTLED / FAILED`) handling concurrent webhooks and retries.**
Persist the state and a monotonic `version` in the database; perform every transition atomically with optimistic locking (`UPDATE orders SET state = :next, version = version + 1 WHERE id = :id AND state = :expected AND version = :ver`). Store an idempotency key per webhook/event so duplicate retries in `CAPTURED` return 200 OK instead of throwing or double-charging. Drive external side effects (gateway capture) via an outbox table so the DB state and external call never drift on crash. Enforce valid transitions via a central declarative transition table alongside state-specific handlers.
**Cross-questions:** How do you handle out-of-order webhooks (`CAPTURED` arriving before `AUTHORIZED`)? How do you model sub-states (e.g., `DISPUTED` inside `SETTLED`) without state explosion?
**Trap:** Using in-memory `synchronized` blocks on a stateless web server pod, which fails across multiple replicas and loses state on pod restart.

## 7. Takeaways & Connections

- State replaces $O(S \times A)$ scattered `if/else` state checks with cohesive per-state classes that own both behavior and transitions.
- Prefer stateless singleton/[Flyweight](../02-structural/flyweight-pattern.md) state instances (`method(Context)`) or Java enum state machines to avoid allocation churn.
- Protect transitions against concurrency races (`synchronized` in memory; optimistic locking + idempotency in distributed systems).
- Sibling behavioral patterns: [Strategy](strategy-pattern.md) (same UML, client-chosen algorithm), [Chain of Responsibility](chain-of-responsibility.md), [Command](command-pattern.md), [Observer](observer-pattern.md), [Mediator](mediator-pattern.md), [Iterator](iterator-pattern.md), [Memento](memento-pattern.md), [Template Method](template-method-pattern.md), [Visitor](visitor-pattern.md), [Interpreter](interpreter-pattern.md).
- Principles: [Single Responsibility](../../02-solid-principles/01-single-responsibility.md), [Open/Closed](../../02-solid-principles/02-open-closed.md); framework: [LLD template](../../../07-interview-templates/01-frameworks/02-lld-template.md).
- Applied in: [Design Tic-Tac-Toe](../../06-problems/01-core-problems/03-design-tic-tac-toe.md), [Design a Vending Machine](../../06-problems/01-core-problems/04-design-vending-machine.md), [Design BookMyShow](../../06-problems/02-frequent-problems/06-design-bookmyshow.md), [Design Elevator System](../../06-problems/02-frequent-problems/09-design-elevator-system.md), [Design a Hotel Management System](../../06-problems/02-frequent-problems/11-design-hotel-management.md), [Design an ATM System](../../06-problems/02-frequent-problems/12-design-atm.md), [Design a Food Delivery System](../../06-problems/02-frequent-problems/14-design-food-delivery.md), [Design Mentorship Platform](../../06-problems/03-domain-specific/18-design-mentorship-platform.md).
- Condensed book notes: [Dive into Design Patterns, State](../../../08-reference/book-notes/dive-into-design-patterns/06-behavioral/07-state.md).
