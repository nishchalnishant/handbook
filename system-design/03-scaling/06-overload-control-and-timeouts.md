---
module: "System Design / Scaling"
topic: "Overload Control and Timeouts"
subtopic: "Deadline propagation, bounded queues, load-shedding ladder, admission control, contention reduction"
prerequisites: ["05-queueing-and-tail-latency.md"]
difficulty: "advanced"
tags: ["timeouts", "deadlines", "bounded-queues", "backpressure", "load-shedding", "admission-control", "contention", "longadder"]
status: "unread"
---

# Overload Control and Timeouts

```mermaid
flowchart TD
    R["Request arrives"] --> A{"In-flight below limit?"}
    A -->|"no"| S["Shed: 503 + Retry-After"]
    A -->|"yes"| P{"Priority tier allowed?"}
    P -->|"no: low priority"| S
    P -->|"yes"| Q{"Bounded queue full?"}
    Q -->|"yes"| S
    Q -->|"no"| W["Worker with remaining deadline"]
    W -->|"deadline expired"| D["Drop: caller gave up"]
    W -->|"ok"| OK["Serve, degrade features if hot"]
```

## 1. The Problem & Intuition

[Queueing and Tail Latency](05-queueing-and-tail-latency.md) showed why overload is inevitable: traffic spikes arrive in seconds, instances boot in minutes, and a latency blip multiplies in-flight work. That gap is structural, no autoscaling configuration closes it. So every system has a regime where the only lever left is serving less, and the design question is *which* less.

The naive reactions all make it worse. With no timeout, threads park on a dead dependency until the pool drains and the service stops serving everything, including requests that never touch that dependency. With an unbounded queue, overload does not fail; it absorbs silently, latency grows for everything already inside, and the process dies of memory minutes later, looking like a leak. With unlimited admission, 10,000 requests contend for capacity sized for 2,000, and all of them finish too late. A system serving 80% of traffic well beats one serving 100% at 30-second latency, because the second is usually serving 0%: everything times out.

## 2. First-Principles Mechanics

### Timeouts must shrink down the chain

A call without a timeout is a thread leak waiting for a network hiccup. Connect and request timeouts are different knobs: connect covers establishing the socket (short, since a healthy connect is milliseconds), request covers the whole exchange. If the client has 5 s and you call a dependency with a 10 s timeout, the client has already given up while you hold a thread for an answer nobody will read. Budgets must decrease downstream:

```text
client   5s
  service 4s   (1s left for own work and the response)
    dep    3s
```

The better mechanism is a **deadline**, an absolute point in time propagated with the request. Each hop subtracts what has elapsed and forwards the remainder (gRPC does this natively; over HTTP carry it in a header). A static per-hop timeout restarts at every hop, so a chain of 3 s timeouts can exceed a 5 s client budget by the third hop. Pick the value from the dependency's p99 plus margin: below p99 you fail healthy requests, far above it you wait long after success was likely. Timeouts must actually be enforced by the client library; a socket with no read timeout blocks forever regardless of higher-level settings. The pieces form one system: the timeout bounds one attempt, the retry budget bounds aggregate attempts, the [circuit breaker](../02-building-blocks/02-performance/03-circuit-breaker.md) stops attempting. Any one alone has a gap. A timed-out call may still commit on the far side, which is why retries need idempotency ([Retries, Backoff, and Idempotency](../09-patterns/02-architecture-and-scaling/03-retry-and-idempotency.md)).

### Bounded queues, always

An unbounded queue converts a throughput problem into a memory problem and then a crash. In the JDK, `Executors.newFixedThreadPool()` and `newSingleThreadExecutor` use an unbounded `LinkedBlockingQueue`, while `newCachedThreadPool` has an unbounded *thread* count. Build `ThreadPoolExecutor` directly with a bounded queue and an explicit `RejectedExecutionHandler`. Then state the full-queue policy:

| Policy | Behavior | Use when |
|---|---|---|
| `put()` | Block the producer | Producer can afford to slow down (real backpressure) |
| `offer()` | Return false, drop | Data is droppable (metrics, logs) |
| `offer(timeout)` | Wait, then give up | Bounded latency requirement |
| Reject + 503 | Shed load | Request-serving path |
| `CallerRunsPolicy` | Run on submitting thread | Throttles the producer, but stalls it (even an accept loop) |

Queue depth is latency: depth divided by drain rate is the wait of the last entry. Size the bound from the delay you will tolerate, and if that exceeds the client timeout the queue should be shorter, since those entries are dead on arrival. Rejecting fast is honest and lets the client go elsewhere; queueing past the client's timeout burns capacity on requests nobody awaits.

### The load-shedding ladder

The ranking to state is **shed selectively > degrade features > queue (bounded) > fall over**:

1. **Load shedding:** reject a fraction early, at the edge, by declared priority. Drop background refreshes and analytics before checkout. Early matters: a request rejected after taking a database connection has already cost you. Criticality tiers must be set in advance, not decided mid-incident.
2. **Brownout (graceful degradation):** cut richness, not availability. Disable recommendations, serve stale cache, drop personalization, return a smaller page.
3. **Backpressure:** propagate "slow down" upstream rather than buffer, through bounded queues that reject when full.
4. **Admission control:** cap concurrency at the entry. If Little's Law says 2,000 in flight is capacity, admitting 10,000 does not serve more users; it makes all of them slow. [Rate limiting](../02-building-blocks/02-performance/02-rate-limiting.md) is the per-caller form of this rung.

Clients learn to back off from `503` with `Retry-After`, honored with jittered backoff. At this scale architecture is also cost: cross-AZ data transfer is billed (chatty microservices can cost more than compute), and provisioning for peak wastes the peak-to-median gap, hence autoscaling and spot capacity for batch.

### Retries: jitter and budgets

Retries are the client half of overload control, and badly done they are the main amplifier. With 3 layers each retrying 3 times, one user action can become `3^3 = 27` calls on the bottom service exactly when it is struggling. Two controls fix this. **Jittered exponential backoff** spaces attempts (`sleep = random(0, min(cap, base x 2^attempt))`, "full jitter"), because plain exponential backoff keeps every client that failed together retrying together, producing synchronized waves. A **retry budget** caps retries as a fraction of recent traffic (for example, retries allowed only while they are under 10% of requests in the last minute, the approach in Envoy and the gRPC retry-throttling design), so a total outage costs at most 1.1x load instead of 3x. Retry at one layer only, usually the one closest to the user, and honor `Retry-After` from the server.

### Adaptive concurrency: finding the limit automatically

A static in-flight cap from Little's Law goes stale as hardware, payloads and dependency latency change. Adaptive limiters measure and adjust. The TCP-style approach is **AIMD**: raise the limit by 1 per successful window, multiply by 0.5-0.9 on a timeout or rejection. The delay-based approach (Netflix's `concurrency-limits`, Envoy's adaptive concurrency filter) compares current latency to a minimum observed latency: if `minRTT / currentRTT` drops, a queue is forming, so the gradient shrinks the limit before any request fails. Either way the limit converges near the point where throughput stops improving and latency starts rising (the knee), and the server sheds the excess itself with a fast 503, rather than depending on a human-tuned number.

### Contention reduction: remove the serial fraction in code

Every `synchronized` block on a shared object is Amdahl's serial fraction in code form. The escalation for a hot counter:

- `synchronized`: every increment serializes on one lock.
- `AtomicLong`: no lock, but every thread CASes the same cache line, invalidating it in every other core's cache; the bottleneck moved to the memory subsystem.
- `LongAdder`: per-thread cells summed on read; trades read cost for write scalability. Reads are O(cells) and the sum is not an atomic snapshot, so it is right for metrics and wrong when you need an exact instantaneous value to decide on (a routing connection counter should use `AtomicInteger`).

The deeper principle is USL's `kappa` in code: *avoid* coordination rather than speed it up. Thread-local accumulation merged at the end; immutable objects (no synchronization at all); copy-on-write for extreme read/write ratios; sharded locks (database sharding one level down, with shard count near the concurrency level). A faster lock is still a serial section. `synchronized` is fine when uncontended: an uncontended lock is cheap and the JIT can elide it when escape analysis proves the object thread-local. Do not credit biased locking, which was disabled by default in JDK 15 and later obsoleted. See also [high-contention counter](../06-lld/06-problems/04-advanced-niche/36-design-high-contention-counter.md).

## 3. Worked Numerical / Trace Example

**Deadline propagation.** Client deadline at `t = 5.0 s`. Service receives at `t = 0.2`, spends 0.3 s of work, then calls the dependency at `t = 0.5`:

```text
remaining = 5.0 - 0.5 = 4.5 s, keep 0.5 s for own response -> dep timeout = 4.0 s
dep spends 1.2 s, then calls its own store at t = 1.7: remaining = 3.3 s
static 3 s timeouts, 3 hops: worst case 9 s > 5 s client budget (already gone)
```

**Queue depth is latency.** 1,000-deep queue drained at 500/s: last entry waits `1000 / 500 = 2 s`. With a 1 s client timeout, any entry beyond position 500 is dead on arrival, so cap the queue near 500 (or 250 if you want half the budget left for processing).

**Admission control versus none.** Capacity: 10,000 req/s with 200 ms latency, so 2,000 slots (Little). Offered load jumps to 15,000 req/s:

```text
No admission control: backlog grows 5,000/s; wait = backlog / 10,000
  wait exceeds a 2 s client timeout at backlog 20,000 -> after 4 s
  from then on responses arrive after clients left: goodput approaches 0
With in-flight cap = 2,000: serve 10,000/s, reject 5,000/s (33%) with fast 503s
  every admitted request still completes in about 200 ms
```

**Retry amplification.** A 3-tier chain where each tier makes up to 3 attempts: worst case `3 x 3 x 3 = 27` calls at the bottom per user request. With a 10% retry budget at each tier, steady-state amplification under full failure is at most `1.1^3 = 1.33x`. Full-jitter backoff on 1,000 clients that failed at the same instant spreads the first retry uniformly over `[0, 100 ms]` (about 10 per millisecond) instead of 1,000 at `t = 100 ms`.

Shedding one third deliberately beats losing nearly all of it by accident. If background traffic is 40% of the offered 15,000 (6,000 req/s), shedding only that tier leaves 9,000 req/s of foreground, under capacity, so checkout loses nothing.

## 4. Minimal Code / Config / Execution Pattern

```java
ThreadPoolExecutor pool = new ThreadPoolExecutor(
    20, 20, 0L, TimeUnit.MILLISECONDS,
    new ArrayBlockingQueue<>(500),                    // bounded: 500 / drain rate = added latency
    new ThreadPoolExecutor.AbortPolicy());            // reject -> map to 503 + Retry-After

HttpClient client = HttpClient.newBuilder().connectTimeout(Duration.ofSeconds(2)).build();
HttpRequest req = HttpRequest.newBuilder(uri).timeout(Duration.ofSeconds(5)).build();

LongAdder hits = new LongAdder();   // metrics counter; use AtomicInteger if reads must be exact
```

```python
import time
from dataclasses import dataclass


@dataclass
class Deadline:
    expires_at: float  # absolute, time.monotonic() basis

    @classmethod
    def from_timeout(cls, seconds: float) -> "Deadline":
        return cls(time.monotonic() + seconds)

    def remaining(self) -> float:
        return self.expires_at - time.monotonic()

    def child_timeout(self, reserve: float = 0.5) -> float:
        left = self.remaining() - reserve
        if left <= 0:
            raise TimeoutError("deadline exhausted; do not call downstream")
        return left


class Shedder:
    """Admission control with priority tiers (0 = critical)."""

    def __init__(self, max_inflight: int, shed_below_tier_at: float = 0.8):
        self.max_inflight = max_inflight
        self.soft = int(max_inflight * shed_below_tier_at)
        self.inflight = 0

    def admit(self, tier: int) -> bool:
        if self.inflight >= self.max_inflight:
            return False
        if self.inflight >= self.soft and tier > 0:
            return False  # protect checkout, drop background first
        self.inflight += 1
        return True

    def release(self) -> None:
        self.inflight -= 1


s = Shedder(max_inflight=2000)
assert s.admit(tier=0)
d = Deadline.from_timeout(5.0)
assert 4.0 < d.child_timeout(0.5) <= 4.5
```

Rejections should return `503` with `Retry-After`; clients retry with jittered exponential backoff under a budget, and the server can adapt its limit with AIMD:

```python
import random


def backoff_full_jitter(attempt: int, base: float = 0.1, cap: float = 10.0) -> float:
    return random.uniform(0, min(cap, base * 2 ** attempt))


class RetryBudget:
    """Allow retries only while they stay under ratio of recent requests."""

    def __init__(self, ratio: float = 0.1, min_per_s: int = 1):
        self.ratio, self.min_per_s = ratio, min_per_s
        self.requests = 0
        self.retries = 0

    def on_request(self) -> None:
        self.requests += 1

    def can_retry(self) -> bool:
        if self.retries < self.ratio * self.requests + self.min_per_s:
            self.retries += 1
            return True
        return False


class AIMDLimit:
    def __init__(self, limit: int = 100, lo: int = 10, hi: int = 5000):
        self.limit, self.lo, self.hi = limit, lo, hi

    def on_success(self) -> None:
        self.limit = min(self.hi, self.limit + 1)

    def on_overload(self) -> None:
        self.limit = max(self.lo, int(self.limit * 0.7))


b = RetryBudget()
for _ in range(100):
    b.on_request()
assert sum(b.can_retry() for _ in range(50)) == 11
a = AIMDLimit()
a.on_overload()
assert a.limit == 70
```

## 5. Failure Modes, Tradeoffs & Reality

| Failure Mode | Symptom | Root Cause | Fix |
|---|---|---|---|
| Missing timeout | Whole service stalls when one dependency dies | Threads parked, pool drained | Connect and request timeouts on every call |
| Timeout inversion | Threads busy for abandoned requests | Downstream timeout larger than caller's | Propagate remaining deadline; shrink per hop |
| Unbounded queue | Latency grows, OOM minutes later | `newFixedThreadPool` default, `LinkedList` queue | Bounded queue plus explicit rejection policy |
| Dead-on-arrival work | Capacity burned, goodput near 0 | Queue deeper than client timeout allows | Size depth from timeout; drop expired work |
| Shedding too late | DB connections consumed by rejected load | Reject after acquiring resources | Shed at the edge or LB |
| Undeclared priorities | Checkout shed with analytics | Priority decided during incident | Criticality tiers in the request contract |
| Retry storm | Load climbs after 503s | Immediate client retries, retries stacked at every layer | `Retry-After`, jittered backoff, retry budgets, retry at one layer |
| Stale static limit | Shedding too much or too little after a deploy | Hand-tuned in-flight cap no longer matches capacity | Adaptive concurrency (AIMD or gradient) |
| Hot counter | Throughput flat with more cores | One lock or one cache line | `LongAdder`, thread-local accumulation, sharded locks |

**What breaks first in practice:** the default executor. It ships an unbounded queue, so the first overload shows up as an OOM that points at allocation, not at capacity.

## 6. Interview Angles

**[Easy] Why must every network call have a timeout?**
Without one, a network hiccup parks threads indefinitely; the pool drains and the service stops serving everything, including calls that avoid the failing dependency. Pick the value from the dependency's p99 plus margin.
**Cross-questions to expect:** Connect vs request timeout? What if the call is slow but working? Does a timeout free the thread?
**Trap:** Assuming a higher-level timeout covers a client socket with no read timeout.

**[Medium] The client has a 5 s budget. How do you set timeouts down a 3-hop chain?**
Propagate a deadline, not a fixed timeout. Each hop subtracts elapsed time and forwards the remainder, keeping a reserve for its own response. Static timeouts restart per hop and can exceed the client budget.
**Cross-questions to expect:** Timeout vs deadline? How is it carried over HTTP? Why do retries need idempotency keys?
**Trap:** Giving the dependency a larger timeout than the caller holds.

**[Medium] What do you do when you cannot add capacity fast enough?**
Climb the ladder: shed by priority at the edge, degrade features (stale cache, no recommendations), apply bounded-queue backpressure, and cap in-flight with admission control. Serving 80% fast beats 100% timing out.
**Cross-questions to expect:** How do you decide what to shed? Where should shedding happen? How does the client know to back off?
**Trap:** Proposing only "autoscale", which cannot close a seconds-versus-minutes gap.

**[Hard] During a dependency brownout, load on it tripled although user traffic was flat. Why, and what do you change?**
Retry amplification: each layer retried immediately, so attempts multiplied across tiers (3 x 3 x 3 in the worst case), and synchronized retries arrived in waves. Add full-jitter backoff, a retry budget around 10% of requests, retries at a single layer, and `Retry-After` honoring; a circuit breaker stops attempts when the failure rate is high.
**Cross-questions to expect:** Why jitter and not just exponential? What is a retry budget vs a retry count? Which layer retries?
**Trap:** Adding more retries to "improve reliability" during an outage.

**[Hard] Your service OOMs under a traffic spike. Walk through the likely cause and fix.**
An unbounded queue (often `newFixedThreadPool`) absorbed overload while latency grew, until the heap filled. Replace it with a `ThreadPoolExecutor` using a bounded queue sized from the tolerated delay, reject with 503 plus `Retry-After`, and add admission control from Little's Law.
**Cross-questions to expect:** How deep should the queue be? What does `CallerRunsPolicy` do? Why is OOM a bad failure mode?
**Trap:** Increasing the heap, which only delays the crash and lengthens the wait.

**[Hard] A synchronized counter caps throughput as cores increase. What do you change?**
It is Amdahl's serial fraction. `AtomicLong` removes the lock but still contends on one cache line; `LongAdder` stripes cells and sums on read. Better still, avoid coordination: thread-local accumulation, immutability, sharded locks.
**Cross-questions to expect:** When is `LongAdder` wrong? When is `synchronized` fine? How many lock shards?
**Trap:** Using `LongAdder` where an exact instantaneous value drives a decision.

## 7. Takeaways & Connections

- Every call gets a timeout; propagate a shrinking deadline, not a fixed number.
- Bound every queue and choose the full-queue policy explicitly; depth divided by drain rate is added latency.
- Shed by declared priority, early, before resources are consumed; degrade before you queue; queue before you fall over.
- Admission control from Little's Law keeps admitted work fast; rate limiting is its per-caller form.
- Retries need jitter and a budget; adaptive concurrency keeps the limit near the knee without manual tuning.
- Remove coordination instead of optimizing it.
- Lab: [queueing and tail latency](../labs/04_queueing_tail_latency.py) simulates the knee and shedding.
- Previous: [Queueing and Tail Latency](05-queueing-and-tail-latency.md). See also [Scaling Fundamentals](01-scaling-fundamentals.md), [Rate Limiting](../02-building-blocks/02-performance/02-rate-limiting.md), [Circuit Breaker](../02-building-blocks/02-performance/03-circuit-breaker.md), [Bulkhead Pattern](../09-patterns/02-architecture-and-scaling/02-bulkhead-pattern.md), [Retries, Backoff, and Idempotency](../09-patterns/02-architecture-and-scaling/03-retry-and-idempotency.md), [API Gateway](../02-building-blocks/01-networking/03-api-gateway.md).
