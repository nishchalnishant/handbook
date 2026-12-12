---
module: "System Design / Low-Level Design"
topic: "Chain of Responsibility Pattern"
subtopic: "Passing requests along a handler chain; short-circuit vs pipeline; CoR vs Decorator and Strategy"
prerequisites: ["../../02-solid-principles/01-single-responsibility.md", "../../02-solid-principles/02-open-closed.md"]
difficulty: "intermediate"
tags: ["lld", "design-patterns", "behavioral", "chain-of-responsibility", "middleware", "java"]
status: "unread"
---

# Chain of Responsibility Pattern

```mermaid
classDiagram
    class SupportHandler {
        <<abstract>>
        #SupportHandler nextHandler
        +setNextHandler(SupportHandler next) SupportHandler
        +handleRequest(String requestType)
        #passToNext(String requestType)
    }
    class GeneralSupport {
        +handleRequest(String requestType)
    }
    class BillingSupport {
        +handleRequest(String requestType)
    }
    class TechnicalSupport {
        +handleRequest(String requestType)
    }
    class DeliverySupport {
        +handleRequest(String requestType)
    }
    SupportHandler <|-- GeneralSupport
    SupportHandler <|-- BillingSupport
    SupportHandler <|-- TechnicalSupport
    SupportHandler <|-- DeliverySupport
    SupportHandler o-- SupportHandler : "nextHandler"
```

## 1. The Problem & Intuition

A customer support router sends tickets to four tiers: general FAQ, billing refunds, technical issues, and delivery complaints. The straightforward implementation puts all routing rules in one `if/else` method:

```java
class SupportService {
    public void handleRequest(String requestType, Complexity complexity) {
        if (requestType.equals("general")) {
            bot.answer(requestType);
        } else if (requestType.equals("refund") && complexity == Complexity.LOW) {
            billingTeam.handle(requestType);
        } else if (requestType.equals("technical")) {
            techSupport.handle(requestType);
        } else if (requestType.equals("delivery")) {
            deliveryTeam.handle(requestType);
        } else {
            System.out.println("No handler available");
        }
    }
}
```

Four things break as tiers and rules multiply. Every new tier (say, `FraudSupport`) edits `handleRequest`, violating the Open/Closed Principle. `SupportService` has to know the decision boundary for every team, violating the Single Responsibility Principle. Routing conditions and execution calls are welded into one method, so you cannot test `BillingSupport`'s rule in isolation. And reordering tiers requires rewriting conditional branches rather than rewiring objects.

The constraint is that **the sender should hand a request to the chain head without knowing which tier handles it, and each handler should decide independently to resolve or forward**. The **Chain of Responsibility (CoR)** pattern links handler objects sequentially: each inspects the request, either handles it or passes it to `next`. Mental model: a support escalation desk (L1 helpdesk -> L2 technical -> L3 engineering). L1 resolves password resets and stops; deeper bugs escalate upward until someone owns them.

## 2. First-Principles Mechanics

Three participants carry the pattern:

| Participant | Role | Example |
|---|---|---|
| **Handler** | Declares `handleRequest()` and holds the `next` link | `SupportHandler` |
| **Concrete Handler** | Evaluates its own condition; either processes the request or calls `passToNext()` | `GeneralSupport`, `BillingSupport` |
| **Client** | Wires the chain once and submits requests to the head | `SupportRouter` |

In practice, CoR appears in two distinct execution semantics, and interviewers expect you to declare which one you are building up front:

1. **First-match short-circuit (classic GoF CoR):** Exactly one matching handler resolves the request and stops propagation (support escalation, log-level filtering `DEBUG -> INFO -> ERROR`, GUI event bubbling). Always place a terminal/fallback handler at the tail so unmatched requests do not vanish silently.
2. **All-run pipeline (interceptor / middleware chain):** Every handler runs in sequence, often wrapping both inbound and outbound paths via `chain.doFilter(req, res)`. Java's Servlet `Filter` chain, Spring Security's `FilterChain`, Spring MVC `HandlerInterceptor`, and Express.js `next()` use this variant—any stage can still short-circuit (for example, returning HTTP 401 in an auth filter) by refusing to call `next`. Since Java 8, simple chains can also be composed from `Predicate` and `Function` pipelines.

### Chain of Responsibility versus its neighbours

| Pattern | Propagation rule | Primary intent | Runtime order change |
|---|---|---|---|
| **Chain of Responsibility** | Handler chooses: handle (stop) or forward | Decouple sender from candidate receivers | Yes (`setNext`) |
| **[Decorator](../02-structural/decorator-pattern.md)** | Always delegates to wrapped target | Layer extra behavior unconditionally onto an object | By re-wrapping |
| **[Strategy](strategy-pattern.md)** | Client selects one algorithm directly | Swap how a single task is computed | Yes (`setStrategy`) |
| **Middleware / Filter Pipeline** | Each stage runs pre/post around `next()` | Cross-cutting request/response processing (auth, rate limit, logging) | Yes (filter list) |
| **[Command](command-pattern.md)** | Invoker triggers one bound `(receiver, action)` | Defer, queue, log, or undo a specific request | Queued dynamically |

The crisp distinction against Decorator: a Decorator cannot normally decide "do not call the inner object, I handled it myself" as a routing rule—it augments every call. A Chain handler explicitly owns a predicate that decides whether the request goes further.

## 3. Worked Numerical / Trace Example

Suppose the chain is wired as `GeneralSupport -> BillingSupport -> TechnicalSupport -> DeliverySupport -> FallbackHandler`.

| Request | Hop 1 (`General`) | Hop 2 (`Billing`) | Hop 3 (`Technical`) | Hop 4 (`Delivery`) | Hop 5 (`Fallback`) | Total hops |
|---|---|---|---|---|---|---|
| `"general"` | Match -> handled | - | - | - | - | 1 |
| `"refund"` | Pass | Match -> handled | - | - | - | 2 |
| `"delivery"` | Pass | Pass | Pass | Match -> handled | - | 4 |
| `"unknown"` | Pass | Pass | Pass | Pass | Match -> logged & rejected | 5 |

For a chain of length $N$, dispatch cost is $O(1)$ best case and $O(N)$ worst case. If routing depends only on an exact enum key (`"refund" -> Billing`), a `HashMap<String, Handler>` gives $O(1)$ lookup without walking links; CoR earns its keep when handlers evaluate **arbitrary predicates** (amount thresholds, auth headers, risk scores, complex multi-field rules) or when multiple stages transform a request in sequence.

In **middleware pipeline** mode with 3 filters (`Logging -> Auth -> RateLimit -> Controller`), a valid request traverses `3` inbound steps plus `3` outbound unwind steps (`6` filter invocations + `1` controller call). If `Auth` rejects an invalid token, hops drop to `2` inbound + `2` outbound = `4`, never reaching `RateLimit` or `Controller`.

## 4. Minimal Code / Config / Execution Pattern

Java implementation showing fluent chain construction, short-circuiting, and a terminal fallback handler so requests never drop silently:

```java
abstract class SupportHandler {
    private SupportHandler next;

    public SupportHandler setNext(SupportHandler next) {
        this.next = next;
        return next; // allows fluent chaining: a.setNext(b).setNext(c)
    }

    public abstract void handle(String requestType);

    protected void passToNext(String requestType) {
        if (next != null) {
            next.handle(requestType);
        } else {
            System.out.println("Fallback: no handler for '" + requestType + "'");
        }
    }
}

class GeneralSupport extends SupportHandler {
    @Override
    public void handle(String requestType) {
        if ("general".equalsIgnoreCase(requestType)) {
            System.out.println("GeneralSupport: answered FAQ");
        } else {
            passToNext(requestType);
        }
    }
}

class BillingSupport extends SupportHandler {
    @Override
    public void handle(String requestType) {
        if ("refund".equalsIgnoreCase(requestType)) {
            System.out.println("BillingSupport: processed refund");
        } else {
            passToNext(requestType);
        }
    }
}

class TechnicalSupport extends SupportHandler {
    @Override
    public void handle(String requestType) {
        if ("technical".equalsIgnoreCase(requestType)) {
            System.out.println("TechnicalSupport: triaged bug");
        } else {
            passToNext(requestType);
        }
    }
}

class DeliverySupport extends SupportHandler {
    @Override
    public void handle(String requestType) {
        if ("delivery".equalsIgnoreCase(requestType)) {
            System.out.println("DeliverySupport: updated shipment");
        } else {
            passToNext(requestType);
        }
    }
}

public class Main {
    public static void main(String[] args) {
        SupportHandler head = new GeneralSupport();
        head.setNext(new BillingSupport())
            .setNext(new TechnicalSupport())
            .setNext(new DeliverySupport());

        head.handle("refund");    // General -> Billing (stops)
        head.handle("delivery");  // General -> Billing -> Technical -> Delivery (stops)
        head.handle("unknown");   // Reaches tail -> Fallback message
    }
}
```

Python equivalent modeling a **Servlet/Express-style HTTP middleware pipeline** where every handler inspects, can short-circuit, or delegates via `next`:

```python
from abc import ABC, abstractmethod
from dataclasses import dataclass, field
from typing import Optional


@dataclass
class HttpRequest:
    path: str
    token: Optional[str] = None
    user_id: Optional[str] = None
    trace: list[str] = field(default_factory=list)


class Middleware(ABC):
    def __init__(self) -> None:
        self._next: Optional[Middleware] = None

    def set_next(self, nxt: "Middleware") -> "Middleware":
        self._next = nxt
        return nxt

    @abstractmethod
    def handle(self, req: HttpRequest) -> tuple[int, str]:
        ...

    def _call_next(self, req: HttpRequest) -> tuple[int, str]:
        if self._next is None:
            return (404, "No terminal handler")
        return self._next.handle(req)


class LoggingMiddleware(Middleware):
    def handle(self, req: HttpRequest) -> tuple[int, str]:
        req.trace.append("log:in")
        status, body = self._call_next(req)
        req.trace.append(f"log:out:{status}")
        return (status, body)


class AuthMiddleware(Middleware):
    def handle(self, req: HttpRequest) -> tuple[int, str]:
        req.trace.append("auth")
        if req.token != "valid-jwt":
            return (401, "Unauthorized")  # short-circuit
        req.user_id = "user-42"
        return self._call_next(req)


class OrderController(Middleware):
    def handle(self, req: HttpRequest) -> tuple[int, str]:
        req.trace.append("controller")
        return (200, f"Orders for {req.user_id}")


pipeline = LoggingMiddleware()
pipeline.set_next(AuthMiddleware()).set_next(OrderController())

bad_req = HttpRequest(path="/orders", token=None)
print(pipeline.handle(bad_req), bad_req.trace)
# (401, 'Unauthorized') ['log:in', 'auth', 'log:out:401']

good_req = HttpRequest(path="/orders", token="valid-jwt")
print(pipeline.handle(good_req), good_req.trace)
# (200, 'Orders for user-42') ['log:in', 'auth', 'controller', 'log:out:200']
```

## 5. Failure Modes, Tradeoffs & Production Reality

| Failure Mode | Symptom | Root Cause | Fix |
|---|---|---|---|
| **Unhandled request drops silently** | Requests return nothing or no-op | No handler matched and tail had `next == null` | Add a terminal `FallbackHandler` or return an explicit `Result`/`Optional` |
| **Shadowed / wrong handler order** | Specific rule never fires | Catch-all or broader predicate wired ahead of narrow rule | Enforce explicit ordering, priority metadata, and topology unit tests |
| **Cyclic chain** | Infinite loop or `StackOverflowError` | `A.setNext(B)` and `B.setNext(A)` wired accidentally | Validate DAG/acyclic invariant in `setNext` or iterate a list-backed chain |
| **Long chain latency & hard debugging** | P99 climbs; unclear which handler acted | O(N) sequential checks with no trace | Keep chains short, replace exact-key chains with a map, emit trace tags per link |
| **Shared mutable state in handler** | Cross-request data corruption | Handler stores per-request fields on `this` | Keep handlers stateless; pass all per-request state inside `Request`/`Context` |
| **Broken pipeline unwind** | Post-processing never runs or target skipped | Handler forgets `passToNext()` in pipeline mode | Separate filter-chain runner (`List<Filter>` + index) from handler logic |

### When not to use it

Avoid a chain when the receiver is known up front (a `Map<Type, Handler>` dispatches in O(1) and is easier to debug), when exactly one handler must always run (that is a plain call), or when the order is so intricate that nobody can reason about it without running the code. Chains also hurt when every request traverses every link just to fail a cheap check: put the common-case filter first or index the rules.

### Where it shows up in real systems

Servlet filters, Spring Security's filter chain, Express and Koa middleware, gRPC server interceptors and Envoy's HTTP filter chain are all all-run pipelines with short-circuit. Approval workflows (L1 to L3 support, expense limits) and payment-routing rule lists are first-match chains. Against [Command](command-pattern.md): a chain asks who will handle a request, a command packages what to do so it can be queued or undone.

**What breaks first in practice:** silent drops at the tail of the chain and ordering bugs where a permissive rule intercepts requests meant for a downstream handler. Notice also that Servlet `FilterChain` uses an index over a `List<Filter>` rather than a linked list of `next` pointers—that makes handler instances reusable across multiple pipelines without mutating `next` links.

## 6. Interview Angles

**[Easy] What problem does Chain of Responsibility solve, and what is a real-world example?**
It decouples the sender of a request from the concrete handler by passing the request along a chain where each link decides whether to process or forward. Real-world examples include HTTP middleware stacks (Servlet `Filter`, Spring Security `FilterChain`, Express `next()`), logging level pipelines (`DEBUG -> INFO -> ERROR`), and UI event bubbling.
**Cross-questions:** Does CoR guarantee a request will be handled? Why not just use a `HashMap` of handlers?
**Trap:** Assuming every chain stops at one handler without clarifying first-match CoR vs all-run filter pipelines.

**[Medium] Chain of Responsibility vs Decorator vs Strategy?**
Strategy picks one algorithm directly at the call site; CoR evaluates candidates sequentially. Decorator wraps an object to unconditionally layer behavior before/after delegation; CoR grants each link the autonomy to consume and stop propagation or forward.
**Cross-questions:** When is a Servlet Filter a CoR vs a Decorator? How do you avoid `StackOverflowError` in long chains?
**Trap:** Answering that CoR and Decorator are identical because both hold a reference to the same supertype—their intent and short-circuiting contract differ.

**[Hard] Design a thread-safe, dynamically configurable HTTP middleware pipeline (Auth, Rate Limit, Cache, Logging) with observability and fault isolation.**
Keep each middleware stateless and store them in an immutable `List<Middleware>` swapped atomically on config reload (no mutable `next` pointers shared across chains). Pass an immutable-index `ChainContext` per request (`chain.next(req, res)`). Record per-stage latency and short-circuit reason on a request trace object so debugging never guesses which filter rejected the call. Put fail-open vs fail-closed policies around optional filters like caching or analytics so a Redis timeout does not drop all traffic.
**Cross-questions:** How do you support hot-reloading filter order under load? How do you prevent a slow filter from starving threads? What if a filter must run cleanup on the outbound path even if a downstream handler throws?
**Trap:** Storing `next` inside singleton handler beans and mutating them during hot reload, which creates torn chains and race conditions mid-flight.

## 7. Takeaways & Connections

- Chain of Responsibility turns a monolithic routing `if/else` into composable links where each handler owns one predicate and one action.
- Always clarify **first-match short-circuit** vs **all-run pipeline**, and guard the tail with a fallback handler.
- Prefer a list-backed chain runner (like Servlet `FilterChain`) over mutable `next` pointers when handlers are shared singletons.
- Sibling behavioral patterns: [Strategy](strategy-pattern.md), [Command](command-pattern.md), [State](state-pattern.md), [Observer](observer-pattern.md), [Mediator](mediator-pattern.md), [Iterator](iterator-pattern.md), [Memento](memento-pattern.md), [Template Method](template-method-pattern.md), [Visitor](visitor-pattern.md), [Interpreter](interpreter-pattern.md).
- Structural cousin: [Decorator](../02-structural/decorator-pattern.md); principles: [Single Responsibility](../../02-solid-principles/01-single-responsibility.md), [Open/Closed](../../02-solid-principles/02-open-closed.md).
- Method & framework: [Spotting the pattern](../../00-methodology/05-spotting-the-pattern.md), [LLD template](../../../07-interview-templates/01-frameworks/02-lld-template.md).
- Applied in: [Design an ATM System](../../06-problems/02-frequent-problems/12-design-atm.md), [Design Notification System](../../06-problems/02-frequent-problems/16-design-notification-system.md), [Design Coupon System](../../06-problems/02-frequent-problems/17-design-coupon-system.md), [Design a Logger Library](../../06-problems/03-domain-specific/19-design-logger-library.md).
- Condensed book notes: [Chain of Responsibility (Dive Into Design Patterns)](../../../08-reference/book-notes/dive-into-design-patterns/06-behavioral/01-chain-of-responsibility.md); overview of the family in [behavioral overview](../../../08-reference/book-notes/dive-into-design-patterns/06-behavioral/00-behavioral-overview.md).
