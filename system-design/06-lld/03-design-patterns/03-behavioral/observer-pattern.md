---
module: "System Design / Low-Level Design"
topic: "Observer Pattern"
subtopic: "One-to-many event subscription; push vs pull; lapsed-listener leak and thread-safe notification"
prerequisites: ["../../02-solid-principles/02-open-closed.md", "../../02-solid-principles/05-dependency-inversion.md"]
difficulty: "beginner"
tags: ["lld", "design-patterns", "behavioral", "observer", "pub-sub", "concurrency", "java"]
status: "unread"
---

# Observer Pattern

```mermaid
classDiagram
    class StockSubject {
        <<interface>>
        +registerObserver(StockObserver o)
        +removeObserver(StockObserver o)
        +notifyObservers()
    }
    class StockMarket {
        -List~StockObserver~ observers
        -String symbol
        -double price
        +setPrice(String symbol, double price)
        +registerObserver(StockObserver o)
        +removeObserver(StockObserver o)
        +notifyObservers()
    }
    class StockObserver {
        <<interface>>
        +update(String symbol, double price)
    }
    class MobileApp {
        -String name
        +update(String symbol, double price)
    }
    class DisplayBoard {
        +update(String symbol, double price)
    }
    StockSubject <|.. StockMarket
    StockObserver <|.. MobileApp
    StockObserver <|.. DisplayBoard
    StockMarket o-- StockObserver : "notifies"
```

## 1. The Problem & Intuition

A `StockMarket` ticker tracks live prices. Whenever AAPL moves, a `PriceAlert`, a `Chart`, and a `NewsFeed` all need to react. The direct implementation wires every dependent straight into `setPrice()`:

```java
class StockMarket {
    private double price;
    private final PriceAlert alert;
    private final Chart chart;
    private final NewsFeed feed;

    void setPrice(double price) {
        this.price = price;
        alert.onPriceChanged(price);  // hardcoded dependency
        chart.onPriceChanged(price);  // hardcoded dependency
        feed.onPriceChanged(price);   // hardcoded dependency
    }
}
```

Four things break immediately. `StockMarket` is tightly coupled to three concrete consumers and cannot run without them. Adding a fourth consumer (`MobileNotification`) edits `StockMarket.setPrice()`, violating the Open/Closed Principle. `StockMarket` handles both pricing state and subscriber routing, violating Single Responsibility. And subscribers cannot attach or detach dynamically at runtime (for example, a user closing a chart widget).

The constraint is that **the state owner must broadcast changes without knowing who is listening or how many listeners exist**. The **Observer** pattern defines a one-to-many subscription contract: observers register with a subject, and when the subject changes state it iterates its subscriber list and notifies them automatically. Mental model: YouTube channel subscriptions. When a creator uploads a video, every current subscriber receives a notification; subscribers join and leave anytime without the creator editing their upload workflow.

## 2. First-Principles Mechanics

Four participants carry the pattern:

| Participant | Role | Example |
|---|---|---|
| **Subject** | Declares `register`, `remove`, and `notify` operations | `StockSubject` |
| **Concrete Subject** | Owns state and holds the subscriber collection; triggers `notifyObservers()` on change | `StockMarket` |
| **Observer** | Single callback interface invoked on state changes | `StockObserver` |
| **Concrete Observer** | Reacts to updates independently | `MobileApp`, `DisplayBoard` |

Two delivery models shape the `Observer` contract:

- **Push model:** `observer.update(symbol, price)` sends changed data directly. Zero extra round trips, but couples the signature to fields some observers ignore.
- **Pull model:** `observer.update(subject)` (or `update()`) signals that something changed, and each observer queries `subject.getPrice()` for only what it needs. Cleaner when subjects carry many fields, at the cost of an extra lookup and a back-reference to the subject.

**Java and runtime mechanics:** Never cite `java.util.Observer` and `java.util.Observable` as modern practice—both were **deprecated in Java 9** because `Observable` was a concrete class (wasting single inheritance) and lacked thread-safe generic contracts. Modern Java uses `PropertyChangeListener` / `PropertyChangeSupport`, `java.util.concurrent.Flow` (reactive streams with backpressure), or Spring `@EventListener`. Under concurrency, iterating a plain `ArrayList` while an observer calls `removeObserver(this)` mid-notification throws `ConcurrentModificationException`—use `CopyOnWriteArrayList` or iterate over a snapshot copy. Most dangerously, **the lapsed-listener problem** occurs when a short-lived observer registers on a long-lived subject and forgets to unsubscribe: the subject's strong reference pins the dead observer in memory, leaking heap until OOM.

### Observer versus its neighbours

| Pattern / Architecture | Coupling & direction | Coordination logic | Transport / Execution |
|---|---|---|---|
| **Observer** | One-to-many; Subject holds direct references to `Observer` interface | None in Subject (independent listeners) | Typically synchronous in-process calls |
| **[Mediator](mediator-pattern.md)** | Many-to-many star; colleagues talk only to Mediator | Centralized bidirectional rules ("A changed -> update B, disable C") | In-process coordinator |
| **Pub-Sub (Broker / Event Bus)** | Zero direct references; publisher & subscriber know only topic + broker | Topic routing, filtering, retries | Asynchronous, often distributed (Kafka, RabbitMQ) |
| **[State](state-pattern.md)** | Context delegates all actions to one active state object | State objects drive transitions | Single active delegate at a time |

## 3. Worked Numerical / Trace Example

Trace of `StockMarket` with `MobileApp("User A")`, `MobileApp("User B")`, and `DisplayBoard`:

| Step | Call | Registered observers | Notifications fired | Output / State |
|---|---|---|---|---|
| 1 | `registerObserver(app1, app2, board)` | `[app1, app2, board]` | 0 | 3 active subscriptions |
| 2 | `setPrice("AAPL", 150.00)` | `[app1, app2, board]` | 3 | `app1`, `app2`, `board` receive `150.00` |
| 3 | `removeObserver(app2)` | `[app1, board]` | 0 | `app2` unsubscribed (eligible for GC) |
| 4 | `setPrice("AAPL", 155.00)` | `[app1, board]` | 2 | Only `app1` and `board` receive `155.00` |

**Memory leak & latency math:**
- **Lapsed-listener leak:** Suppose each UI widget registers a listener closure capturing `2 MB` of view state. If `1,000` widgets open and close without calling `removeObserver()`, the subject pins `1,000 * 2 MB = 2 GB` of unreachable UI objects on the heap. Using `WeakReference` or lifecycle `close()` cleanup prevents the leak.
- **Synchronous latency amplification:** With `50` synchronous observers where each handler takes `10 ms` (DB write or HTTP webhook), one `setPrice()` call blocks the publisher thread for `50 * 10 ms = 500 ms`—capping throughput at **2 price updates/sec** regardless of CPU cores. Moving slow I/O observers onto an async executor restores `setPrice()` to sub-millisecond publish latency.

## 4. Minimal Code / Config / Execution Pattern

Thread-safe Java implementation using `CopyOnWriteArrayList`, error isolation per observer, and `AutoCloseable` subscription handles to prevent lapsed listeners:

```java
import java.util.*;
import java.util.concurrent.CopyOnWriteArrayList;

interface StockObserver {
    void update(String symbol, double price);
}

interface StockSubject {
    AutoCloseable registerObserver(StockObserver observer);
    void removeObserver(StockObserver observer);
    void notifyObservers();
}

class StockMarket implements StockSubject {
    // Thread-safe & immune to ConcurrentModificationException if an observer unsubscribes mid-loop
    private final List<StockObserver> observers = new CopyOnWriteArrayList<>();
    private String symbol;
    private double price;

    public void setPrice(String symbol, double price) {
        if (Objects.equals(this.symbol, symbol) && Double.compare(this.price, price) == 0) {
            return; // skip redundant notifications
        }
        this.symbol = symbol;
        this.price = price;
        notifyObservers();
    }

    @Override
    public AutoCloseable registerObserver(StockObserver observer) {
        observers.add(observer);
        return () -> removeObserver(observer); // enables try-with-resources cleanup
    }

    @Override
    public void removeObserver(StockObserver observer) {
        observers.remove(observer);
    }

    @Override
    public void notifyObservers() {
        for (StockObserver observer : observers) {
            try {
                observer.update(symbol, price);
            } catch (RuntimeException ex) {
                // Isolate failing observer so remaining observers still run
                System.err.println("Observer failed: " + ex.getMessage());
            }
        }
    }
}

class MobileApp implements StockObserver {
    private final String name;
    MobileApp(String name) { this.name = name; }

    @Override
    public void update(String symbol, double price) {
        System.out.println("Mobile App (" + name + "): " + symbol + " -> " + price);
    }
}

class DisplayBoard implements StockObserver {
    @Override
    public void update(String symbol, double price) {
        System.out.println("Wall Display: " + symbol + " -> " + price);
    }
}

public class Main {
    public static void main(String[] args) throws Exception {
        StockMarket nasdaq = new StockMarket();
        MobileApp app1 = new MobileApp("User A");
        MobileApp app2 = new MobileApp("User B");
        DisplayBoard board = new DisplayBoard();

        nasdaq.registerObserver(app1);
        try (AutoCloseable sub2 = nasdaq.registerObserver(app2)) {
            nasdaq.registerObserver(board);
            nasdaq.setPrice("AAPL", 150.00); // all 3 notified
        } // app2 automatically unsubscribed on scope exit

        nasdaq.setPrice("AAPL", 155.00); // only app1 and board notified
    }
}
```

Python equivalent using `weakref.WeakSet` (mitigating lapsed-listener leaks automatically when observers go out of scope) plus snapshot iteration:

```python
from typing import Protocol
import weakref


class StockObserver(Protocol):
    def update(self, symbol: str, price: float) -> None: ...


class StockMarket:
    def __init__(self) -> None:
        self._observers: weakref.WeakSet[StockObserver] = weakref.WeakSet()

    def subscribe(self, observer: StockObserver) -> None:
        self._observers.add(observer)

    def unsubscribe(self, observer: StockObserver) -> None:
        self._observers.discard(observer)

    def set_price(self, symbol: str, price: float) -> None:
        # Snapshot list avoids mutation errors during iteration
        for obs in list(self._observers):
            try:
                obs.update(symbol, price)
            except Exception as exc:
                print(f"Observer error ignored: {exc}")


class PriceAlert:
    def __init__(self, threshold: float) -> None:
        self.threshold = threshold
        self.triggered: list[tuple[str, float]] = []

    def update(self, symbol: str, price: float) -> None:
        if price >= self.threshold:
            self.triggered.append((symbol, price))


market = StockMarket()
alert = PriceAlert(150.0)
temp_alert = PriceAlert(140.0)
market.subscribe(alert)
market.subscribe(temp_alert)

market.set_price("AAPL", 152.0)
del temp_alert  # automatically dropped from WeakSet without explicit unsubscribe
market.set_price("AAPL", 160.0)
print(alert.triggered)  # [('AAPL', 152.0), ('AAPL', 160.0)]
```

## 5. Failure Modes, Tradeoffs & Production Reality

| Failure Mode | Symptom | Root Cause | Fix |
|---|---|---|---|
| **Lapsed-listener memory leak** | Heap climbs steadily as views/tabs close | Subject holds strong references to observers never unsubscribed | Explicit `removeObserver` in `close()`/`onDestroy()`, `AutoCloseable` tokens, or `WeakReference` |
| **`ConcurrentModificationException`** | Crash when observer unsubscribes itself during `update()` | Mutating `ArrayList` while iterating it | Iterate a snapshot copy or use `CopyOnWriteArrayList` |
| **Slow observer stalls publisher** | `setPrice()` blocks for hundreds of ms | Synchronous loop runs heavy I/O inside observer callbacks | Dispatch to a bounded async executor or event queue |
| **Cascading update / infinite loop** | Stack overflow or CPU spike | Observer A triggers Subject B which updates Subject A | Emit only on true state change (`old != new`), add re-entrancy guards |
| **Uncaught exception aborts fan-out** | Observers 4..N never notified | Observer 3 threw an uncaught exception inside the loop | Wrap each `observer.update()` in `try/catch` and log metrics |
| **Order-dependent bugs** | Breaks when registration order changes | Observers implicitly assume A runs before B | Keep observers independent or sort by explicit priority |

**What breaks first in practice:** the **lapsed-listener memory leak** in long-lived applications and **one slow or throwing observer** stalling or aborting notifications for every other subscriber.

### From in-process Observer to distributed pub/sub

Observer holds object references and calls them on the publisher's thread, so it cannot survive a process boundary, a slow subscriber, or a restart. The distributed version replaces the subscriber list with a broker (Kafka, RabbitMQ, SNS/SQS, Redis Streams) and replaces the method call with a message. That buys you what Observer lacks: durability (a subscriber that was down can replay from its offset), independent consumer lag, fan-out across machines, and per-partition ordering (all `AAPL` ticks keyed to one partition arrive in order). It costs you at-least-once delivery, so subscribers must be idempotent, and you give up the immediate, synchronous feedback of a method call. The mechanics are covered in [Message Brokers](../../../02-building-blocks/04-coordination/01-message-brokers.md); the LLD exercise [Design a Pub-Sub Messaging System](../../06-problems/03-domain-specific/23-design-pub-sub.md) builds the in-process core.

### When not to use it

Do not use Observer when the order of reactions matters or one reaction must complete before the next starts; that is a pipeline, so use [Chain of Responsibility](chain-of-responsibility.md) or an explicit sequence. Do not use it when listeners need to talk back and coordinate (use [Mediator](mediator-pattern.md)), or for a single known dependent, where a direct call is easier to read and debug. Implicit notification chains are hard to trace in a stack trace, so keep the fan-out shallow.

## 6. Interview Angles

**[Easy] What is the Observer pattern, and what is the difference between Push and Pull?**
Observer defines a one-to-many dependency so when a subject changes state, all registered observers are notified automatically without coupling the subject to concrete subscriber types. In **Push**, the subject passes the changed fields directly in `update(data)`. In **Pull**, the subject sends a minimal notification (`update(subject)`) and each observer queries the getters it cares about.
**Cross-questions:** Why was `java.util.Observable` deprecated in Java 9? What replaces it?
**Trap:** Assuming observers run in parallel or in a guaranteed order—classic Observer is synchronous and order-agnostic.

**[Medium] Explain the lapsed-listener problem and concurrent modification during notification.**
If an observer subscribes to a long-lived subject and is destroyed without calling `removeObserver()`, the subject's strong reference keeps the observer alive forever, leaking memory. Fix this via `AutoCloseable` subscription handles, lifecycle cleanup, or `WeakReference` (careful: lambdas without external strong references get GC'd prematurely!). For `ConcurrentModificationException` when an observer unsubscribes mid-notification, iterate a snapshot or use `CopyOnWriteArrayList`.
**Cross-questions:** When can `WeakReference` cause silent missing notifications? What is the write cost of `CopyOnWriteArrayList`?
**Trap:** Using `WeakReference` with inline lambdas (`subject.subscribe(e -> log(e))`) that have no other strong reference and immediately vanish on the next GC cycle.

**[Hard] Contrast Observer with Pub-Sub at scale. How do you evolve an in-process Observer system for 100k events/sec and slow subscribers?**
In-process Observer is synchronous with direct object references; Pub-Sub decouples producer and consumer completely through an async broker/topic layer (Kafka, RabbitMQ, or a bounded in-memory ring buffer / Disruptor). At 100k events/sec, isolate slow consumers with per-subscriber bounded queues and backpressure policies (drop oldest for live stock tickers, block/retry + DLQ for billing events), use `Flow.Publisher`/`Flow.Subscriber` or async worker pools, and monitor consumer lag per subscriber so one slow webhook never degrades core state updates.
**Cross-questions:** How do you preserve per-key ordering (`AAPL` ticks in sequence) across async workers? How do you avoid cascading update loops?
**Trap:** Spawning an unbounded `CompletableFuture.runAsync` per observer per tick, which exhausts the thread pool or OOMs the executor queue under slow downstream I/O.

## 7. Takeaways & Connections

- Observer decouples a state-producing Subject from an arbitrary, dynamic list of reacting Observers.
- Always guard against **lapsed listeners** (lifecycle cleanup / `AutoCloseable` / `WeakReference`), **mid-loop mutation** (`CopyOnWriteArrayList`), **slow observers** (async dispatch), and **exception propagation** (`try/catch` per observer).
- Avoid legacy `java.util.Observable` (deprecated Java 9); prefer `PropertyChangeSupport`, `Flow`, or framework event buses.
- Sibling behavioral patterns: [Mediator](mediator-pattern.md) (many-to-many coordination vs one-way broadcast), [State](state-pattern.md), [Strategy](strategy-pattern.md), [Command](command-pattern.md), [Chain of Responsibility](chain-of-responsibility.md), [Iterator](iterator-pattern.md), [Memento](memento-pattern.md), [Template Method](template-method-pattern.md), [Visitor](visitor-pattern.md), [Interpreter](interpreter-pattern.md).
- Principles: [Open/Closed](../../02-solid-principles/02-open-closed.md), [Dependency Inversion](../../02-solid-principles/05-dependency-inversion.md); framework: [LLD template](../../../07-interview-templates/01-frameworks/02-lld-template.md).
- Applied in: [Design a Nested Comment System](../../06-problems/02-frequent-problems/10-design-comment-system.md), [Design a Food Delivery System](../../06-problems/02-frequent-problems/14-design-food-delivery.md), [Design Locker Service](../../06-problems/02-frequent-problems/15-design-locker-service.md), [Design Notification System](../../06-problems/02-frequent-problems/16-design-notification-system.md), [Design Mentorship Platform](../../06-problems/03-domain-specific/18-design-mentorship-platform.md), [Design a Library Management System](../../06-problems/03-domain-specific/20-design-library-management.md), [Design an Order Management System](../../06-problems/03-domain-specific/21-design-order-management.md), [Design a Ride Sharing System](../../06-problems/03-domain-specific/22-design-ride-sharing.md), [Design a Pub-Sub Messaging System](../../06-problems/03-domain-specific/23-design-pub-sub.md).
- Condensed book notes: [Dive into Design Patterns, Observer](../../../08-reference/book-notes/dive-into-design-patterns/06-behavioral/06-observer.md).
- Distributed counterpart: [Message Brokers](../../../02-building-blocks/04-coordination/01-message-brokers.md).
