---
module: "System Design / Building Blocks"
topic: "Circuit Breaker"
subtopic: "Closed/open/half-open states, failure thresholds, fallbacks, cascading failure"
prerequisites: ["02-rate-limiting.md", "../../01-foundations/01-system-design-basics/01-fundamentals.md"]
difficulty: "intermediate"
tags: ["circuit-breaker", "resilience", "cascading-failure", "fallback", "resilience4j"]
status: "unread"
---

# Circuit Breaker

```mermaid
stateDiagram-v2
    [*] --> Closed
    Closed --> Open: "failure rate >= threshold"
    Open --> HalfOpen: "open timer expires"
    HalfOpen --> Closed: "probes succeed"
    HalfOpen --> Open: "any probe fails"
```

## 1. The Problem & Intuition

Picture an assembly line where the labeler runs out of labels. The taper waits for the labeler, the packer waits for the taper, and soon the whole factory is idle because of one missing resource. Microservices fail the same way, and it is called a cascading failure. A slow dependency is more dangerous than a dead one: a dead service returns errors instantly, but a slow one holds your threads, connections and memory while you wait.

Take a Search Service that calls a database which now takes 30 seconds instead of 1. Every incoming request parks a thread for 30 seconds. With a 200-thread pool and 100 requests per second, the pool is exhausted in about 2 seconds; then even requests that do not need that database queue up, memory fills, and Search itself dies, followed by every service that calls Search.

The circuit breaker is the electrical breaker in your house. It watches calls to a dependency, and when the failure rate crosses a threshold it trips: for a while, calls fail immediately without being attempted. That frees the caller's threads, spares the struggling dependency from extra load so it can recover, and lets you return a fallback response instead of a stack trace.

## 2. First-Principles Mechanics

The breaker is a small state machine wrapped around a remote call.

- **Closed (normal):** calls pass through. The breaker records outcomes in a rolling window (by count, such as the last 10 calls, or by time, such as the last 10 seconds). If the failure rate (including timeouts and, optionally, calls slower than a latency threshold) reaches the threshold, for example 50%, it trips to Open. A minimum call count prevents tripping on one failed request out of two.
- **Open (tripped):** every call is rejected immediately with an error or fallback, without touching the dependency. A timer (for example 30 seconds) runs. This is the recovery period: hammering a sick service with 1,000 more requests will only prolong the outage.
- **Half-open (testing):** when the timer expires, the breaker lets a limited number of probe calls through (for example 5). If they succeed, it returns to Closed and clears the window. If any fail, it returns to Open for another full timer. Limiting probes matters: opening the floodgates at once could knock the recovering service over again.

### Fallbacks

When Open, return something useful rather than a raw HTTP 500: a cached or default response, a degraded feature, or a clear error. If Netflix's recommendation engine trips, show a static "Top 10 Classic Movies" list and the user never notices. If a cart's price lookup trips, use prices cached an hour ago. A fallback sacrifices one feature to save the rest of the system.

### Breaker, retry, timeout, bulkhead, rate limiter

These tools solve adjacent problems and are layered:

| Tool | Protects against | Mechanism |
|---|---|---|
| Timeout | Waiting forever on one call | Bound each call's duration |
| Retry + backoff + jitter | Transient, accidental failure | Re-attempt idempotent calls ([retry lesson](../../09-patterns/02-architecture-and-scaling/03-retry-and-idempotency.md)) |
| Circuit breaker | A dependency failing consistently | Stop calling, fail fast, probe later |
| Bulkhead | One slow dependency eating all threads | Separate pools per dependency ([bulkhead lesson](../../09-patterns/02-architecture-and-scaling/02-bulkhead-pattern.md)) |
| Rate limiter | Callers overwhelming a service | Cap inbound rate ([rate limiting](02-rate-limiting.md)) |

Order matters: retries run inside the breaker, so when the breaker is Open no attempt is made at all. Retries need exponential backoff with jitter, or every client retries in lockstep and re-kills the service the moment it recovers. Retrying a failing dependency without a breaker multiplies its load by the retry count: three attempts per call at 1,000 requests per second is 3,000 requests per second against a service that is already failing. A retry budget (retries capped at, say, 10% of recent request volume, as in Envoy and the Finagle/gRPC retry throttling designs) bounds that amplification even before the breaker trips. Where the breaker sits relative to [load shedding and timeouts](../../03-scaling/06-overload-control-and-timeouts.md) is the same layering question: timeouts bound one call, the breaker bounds a pattern of calls, shedding bounds total load.

## 3. Worked Numerical / Trace Example

### Why fail-fast saves the caller (Little's law)

Concurrent in-flight calls = arrival rate x time each call holds a thread. At 100 requests per second:

- Dependency timeout 30 s: `100 x 30 = 3,000` threads needed. A 200-thread pool saturates after `200 / 100 = 2 s`.
- Timeout cut to 1 s: `100 x 1 = 100` threads busy, which fits the pool.
- Breaker Open: calls fail in about 0 ms, so concurrency from this dependency is about 0 and the pool stays free for other work.

### State trace

Configuration: window of 10 calls, trip at failure rate >= 50%, open timer 30 s, 5 probes in half-open.

| Step | Event | State | Failures in window | Action |
|---|---|---|---|---|
| 1 | Calls 1-5 succeed | Closed | 0 / 5 | pass through |
| 2 | Calls 6-10: 5 time out | Closed | 5 / 10 = 50% | threshold reached, trip |
| 3 | T=0 s: trip | Open | n/a | start 30 s timer |
| 4 | T=10 s: 200 calls arrive | Open | n/a | all 200 rejected instantly, fallback served |
| 5 | T=30 s: timer expires | Half-open | n/a | admit 5 probe calls |
| 6a | All 5 probes succeed | Closed | window reset to 0 | resume normal traffic |
| 6b | Alternative: probe 3 fails | Open | n/a | restart 30 s timer |

In step 4, 200 requests that would each have held a thread for up to 30 s cost nothing, and the dependency received zero extra load during its recovery.

## 4. Minimal Code / Config / Execution Pattern

A compact, thread-safe Python breaker with a count-based rolling window:

```python
import threading
import time
from collections import deque


class CircuitOpenError(Exception):
    pass


class CircuitBreaker:
    def __init__(self, window=10, failure_threshold=0.5, min_calls=10,
                 open_seconds=30.0, half_open_probes=5):
        self.window = window
        self.failure_threshold = failure_threshold
        self.min_calls = min_calls
        self.open_seconds = open_seconds
        self.half_open_probes = half_open_probes
        self.state = "CLOSED"
        self.results = deque(maxlen=window)  # True = success
        self.opened_at = 0.0
        self.probes_in_flight = 0
        self.probe_successes = 0
        self.lock = threading.Lock()

    def call(self, fn, *args, fallback=None, **kwargs):
        with self.lock:
            if self.state == "OPEN":
                if time.monotonic() - self.opened_at >= self.open_seconds:
                    self.state = "HALF_OPEN"
                    self.probes_in_flight = 0
                    self.probe_successes = 0
                else:
                    return self._reject(fallback)
            if self.state == "HALF_OPEN":
                if self.probes_in_flight >= self.half_open_probes:
                    return self._reject(fallback)
                self.probes_in_flight += 1
        try:
            result = fn(*args, **kwargs)
        except Exception:
            self._record(False)
            raise
        self._record(True)
        return result

    def _reject(self, fallback):
        if fallback is not None:
            return fallback()
        raise CircuitOpenError("circuit open")

    def _record(self, ok):
        with self.lock:
            if self.state == "HALF_OPEN":
                if not ok:
                    self._trip()
                else:
                    self.probe_successes += 1
                    if self.probe_successes >= self.half_open_probes:
                        self.state = "CLOSED"
                        self.results.clear()
                return
            self.results.append(ok)
            if len(self.results) >= self.min_calls:
                failures = self.results.count(False)
                if failures / len(self.results) >= self.failure_threshold:
                    self._trip()

    def _trip(self):
        self.state = "OPEN"
        self.opened_at = time.monotonic()
        self.results.clear()
```

Two refinements matter in production. A slow-call threshold (Resilience4j's `slowCallDurationThreshold` and `slowCallRateThreshold`) counts calls above, say, 2 seconds as failures even when they eventually succeed, which catches the slow-dependency case that exceptions alone miss. And the open duration should back off (30 s, then 60 s, then 120 s) while probes keep failing, so a long outage is not probed every 30 seconds forever.

Production systems usually use a library (Resilience4j on the JVM, Polly on .NET, a service mesh such as Envoy outlier detection) rather than hand-rolled code. The sketch also leaves out slow-call thresholds and per-instance breakers, which matter in practice.

## 5. Failure Modes, Tradeoffs & Reality

| Failure Mode | Symptom | Root Cause | Fix |
|---|---|---|---|
| Trips on low volume | Breaker opens after 1 failure in 2 calls | No minimum call count | Set `min_calls` before evaluating the rate |
| Flapping | Closed, Open, Closed repeatedly | Short timer or too few probes | Longer open timer, more probes, exponential open duration |
| Recovery stampede | Dependency dies again right after closing | All traffic returns at once | Limit half-open probes; ramp traffic gradually |
| Counts the wrong errors | Breaker trips on 4xx client errors | Treating every exception as failure | Count only timeouts, 5xx and connection errors |
| One breaker for many instances | Healthy instances cut off | Breaker keyed per service, not per host | Per-instance breakers or outlier ejection |
| No fallback | Users see raw errors while Open | Open state just throws | Cached/default/degraded responses |
| Retry amplification | Dependency overloaded further | Retries outside or without a breaker | Retries inside breaker, with backoff and jitter |

What breaks first in practice: tuning, not the pattern. Thresholds that are too sensitive trip on noise and remove healthy capacity; thresholds that are too lax let a slow dependency drain thread pools before the breaker reacts. Combine the breaker with tight timeouts and bulkheads, and alert on breaker state, because an Open breaker is a degraded product even if every service is "up".

## 6. Interview Angles

**[Easy] What problem does a circuit breaker solve?**
It prevents cascading failure. When a downstream service fails or slows, callers stop waiting on it, fail fast, and avoid exhausting their own threads and memory, while the dependency gets breathing room to recover.

**Cross-questions to expect:** What is a cascading failure? Why is a slow dependency worse than a dead one?

**Trap:** Describing it as a retry mechanism; it does the opposite, it stops calls.

**[Medium] Walk through the three states.**
Closed passes calls and tracks failures; when the failure rate crosses a threshold it moves to Open, which rejects calls immediately for a timer period. After the timer it enters Half-open and admits a few probes: success closes the circuit, any failure reopens it.

**Cross-questions to expect:** How do you choose the threshold, window, and timer? What counts as a failure?

**Trap:** Forgetting the minimum call volume, which causes false trips.

**[Hard] Circuit breaker or retries?**
Both, at different layers. Retries handle accidental, transient failures; the breaker handles consistent failure, where retries are actively harmful because they add load to something already struggling. Put retries inside the breaker so nothing is attempted when Open, and use exponential backoff with jitter so clients do not retry in lockstep. Retried operations must be idempotent.

**Cross-questions to expect:** How do you size timeouts so retries do not blow the overall deadline? How does a bulkhead complement the breaker? What about retry budgets?

**Trap:** Saying retries make systems more reliable without mentioning amplification during overload.

**[Medium] How do you test a breaker?**
Inject faults (latency, errors, dropped connections) with chaos tools, confirm the breaker trips, the fallback serves, and the system recovers through half-open without a recovery stampede.

**Cross-questions to expect:** What metrics and alerts do you add? How do you test half-open behavior deterministically?

**Trap:** Only testing the happy path with unit mocks.

## 7. Takeaways & Connections

- A breaker converts slow, resource-draining failure into fast, cheap failure, protecting the caller and giving the dependency time to heal.
- Three states, a rolling failure rate with a minimum volume, a timer, and a small set of probes are the whole algorithm.
- Pair with timeouts, jittered retries inside the breaker, bulkheads, and meaningful fallbacks.
- Alert on breaker state; tuning and observability decide whether it helps or hurts.

Related lessons: [Overload Control and Timeouts](../../03-scaling/06-overload-control-and-timeouts.md), [Queueing and Tail Latency](../../03-scaling/05-queueing-and-tail-latency.md), [Retries, Backoff, and Idempotency](../../09-patterns/02-architecture-and-scaling/03-retry-and-idempotency.md), [Bulkhead Pattern](../../09-patterns/02-architecture-and-scaling/02-bulkhead-pattern.md), [Rate Limiting](02-rate-limiting.md), [Failure Recovery Playbook](../../07-interview-templates/03-pitfalls-and-recovery/02-failure-recovery-playbook.md). Applied in: [Design a Rate Limiter](../../05-hld-problems/01-easy/rate-limiter.md), [E-Commerce Platform](../../05-hld-problems/02-medium/e-commerce-platform.md), [Notification Service](../../05-hld-problems/02-medium/notification-service.md), [LLM Chat System](../../05-hld-problems/03-hard/llm-chat-system.md), [Stock Exchange](../../05-hld-problems/03-hard/stock-exchange.md).
