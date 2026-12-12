---
module: "System Design / Scaling"
topic: "Scaling Fundamentals"
subtopic: "Vertical vs horizontal, statelessness, Amdahl, USL, Little's Law, utilization headroom, autoscaling, cost"
prerequisites: ["../02-building-blocks/05-composition/01-architecture-composition.md"]
difficulty: "intermediate"
tags: ["scaling", "stateless", "amdahl", "usl", "littles-law", "autoscaling"]
status: "unread"
---

# Scaling Fundamentals

```mermaid
flowchart TD
    A["One server"] -->|"CPU or RAM limit"| B["Vertical: bigger box"]
    A -->|"need more than one box"| C["Horizontal: many boxes behind LB"]
    C -->|"requires"| D["Stateless services"]
    D --> E["State in Redis / DB"]
    E -->|"becomes the bottleneck"| F["Partition and replicate data tier"]
```

## 1. The Problem & Intuition

A pizzeria with one oven bakes 5 pizzas an hour. A Super Bowl order of 50,000 in one hour does not break the pizzas; it breaks the oven. "Scaling" in system design means handling more traffic, data and users without slowing down or falling over.

There are two ways out. **Vertical scaling** buys a bigger oven: more RAM, more cores (say an EC2 `t2.micro` to `c5.24xlarge`). It needs no code changes, but it has a hard ceiling and is a single point of failure. **Horizontal scaling** adds many ordinary ovens behind a load balancer: effectively unbounded capacity and fault tolerance (one of 100 servers dying costs 1%), at the price of coordination.

Choose vertical for a small, predictable workload, when speed of development matters most, or for a legacy relational database that is hard to shard. Choose horizontal when you need headroom or availability. But horizontal scaling only works if servers are interchangeable, which leads to the golden rule and to the laws that limit how far it goes.

## 2. First-Principles Mechanics

### Statelessness

A stateful server remembers a user in its own RAM. Call support, tell agent A your name, get disconnected, and agent B asks again. With 100 stateful servers users are routed to a server that does not know them and keep getting logged out. A stateless server keeps nothing locally; sessions, cache and data live in shared stores such as Redis or a database. Any instance can serve any request, so you can destroy 50 servers and create 50 new ones without breaking users.

Where statelessness leaks:

- **Sessions:** externalize to Redis or use signed tokens (JWT).
- **WebSockets and long-lived connections:** the connection is state pinned to one server. Scale with a connection-routing layer plus pub/sub for cross-server delivery. See [WebSockets and SSE](../02-building-blocks/01-networking/06-websockets-sse.md).
- **Sticky sessions:** an anti-pattern; they break even distribution and lose state when an instance dies. A last resort.
- **Stateful systems (databases, Kafka, ZooKeeper):** cannot be cloned casually; they scale through partitioning, replication and consensus.

### The laws that cap speedup

- **Amdahl's Law:** if a fraction `s` of work is serial, speedup on N workers is `1 / (s + (1 - s)/N)`. Even 5% serial work caps you at 20x regardless of hardware. Find and kill the serial part (global lock, single-writer DB, coordinator).
- **Universal Scalability Law:** adds a coherency cost: `X(N) = N / (1 + sigma(N-1) + kappa N(N-1))`, where `sigma` is contention and `kappa` is crosstalk. Throughput peaks at `N* = sqrt((1 - sigma)/kappa)` and then *falls*, because nodes spend more time coordinating than working. "Just add servers" can make things worse.
- **Little's Law:** `L = lambda x W` (concurrency = arrival rate x latency). It sizes pools, and shows why a latency spike silently multiplies concurrency and exhausts thread and connection pools.

USL is also the real reason sharding is the endgame: it turns one coordinating cluster into many non-coordinating ones, driving `kappa` toward zero, rather than merely "splitting data". The derivations, the utilization knee and tail-latency fan-out are in [Queueing and Tail Latency](05-queueing-and-tail-latency.md).

### Scale the constrained dimension

| Bottleneck | Scale by |
|---|---|
| Read QPS | Read replicas and cache |
| Write QPS | Sharding |
| Storage | Sharding or tiered storage |
| CPU-bound compute | Horizontal stateless fleet |
| Connection count | Connection pooling, L4 LB, edge termination |
| Fan-out and tail latency | Fewer dependencies, hedged requests |

Measure to find the binding constraint, then scale that one. Adding app servers when the DB is the bottleneck just moves the queue.

### Autoscaling

Reactive autoscaling lags, and CPU is the laziest signal: queue builds, latency rises, CPU climbs, the threshold trips, and only then do instances spend minutes booting. Latency scales roughly as `1/(1 - utilization)` (10x idle at 90%), so latency-sensitive tiers target 50-70% utilization and scale on leading indicators such as queue depth or in-flight concurrency. A sharp spike still hits an under-provisioned fleet. Mitigate with pre-baked images, headroom, and predictive or scheduled scaling for known peaks (business hours, flash sales). The stateless tier scales easily; the database rarely autoscales the same way, so shield it with caching and async writes. Spikes arrive in seconds while boots take minutes, so there is always a window where you can only serve less; see [Overload Control and Timeouts](06-overload-control-and-timeouts.md) for shedding, backpressure and deadlines. Cost is part of the design: cross-AZ transfer is billed (chatty services can cost more than compute), and provisioning for peak wastes the peak-to-median gap, hence autoscaling and spot capacity for batch. Kubernetes autoscaling mechanics live in [devops](../../devops/README.md).

## 3. Worked Numerical / Trace Example

**Amdahl.** `s = 0.05`.

```text
N = 100 : 1 / (0.05 + 0.95/100) = 1 / 0.0595 = 16.8x
N = inf : 1 / 0.05              = 20x
```

100 servers deliver 16.8x, not 100x; going to infinity gains only 3.2x more.

**USL.** `sigma = 0.05`, `kappa = 0.001`, per-node rate 1.

```text
N* = sqrt(0.95 / 0.001) = sqrt(950) ~ 30.8
X(10) = 10 / (1 + 0.05*9  + 0.001*10*9)  = 10 / 1.54  = 6.49
X(32) = 32 / (1 + 0.05*31 + 0.001*32*31) = 32 / 3.542 = 9.03
X(64) = 64 / (1 + 0.05*63 + 0.001*64*63) = 64 / 8.182 = 7.82
```

Throughput peaks near 31 nodes at about 9.0 and *drops* by 13% at 64 nodes.

**Little's Law.** 10,000 req/s at 20 ms: `10,000 x 0.020 = 200` concurrent slots. At 50 ms: `10,000 x 0.05 = 500`. If latency degrades from 20 ms to 200 ms, required concurrency jumps from 200 to 2,000, and a pool sized at 300 saturates, queueing every request.

**Debugging "50 servers, no throughput gain."** Check for a serial bottleneck (single-writer DB, global lock) per Amdahl, then coordination overhead per USL.

## 4. Minimal Code / Config / Execution Pattern

```python
import math

def amdahl(serial_fraction, n):
    return 1.0 / (serial_fraction + (1 - serial_fraction) / n)

def usl(n, sigma, kappa, lam=1.0):
    return lam * n / (1 + sigma * (n - 1) + kappa * n * (n - 1))

def usl_peak(sigma, kappa):
    return math.sqrt((1 - sigma) / kappa)

def pool_size(rps, latency_s, headroom=1.3):
    return math.ceil(rps * latency_s * headroom)   # Little's Law plus headroom

def externalize_session(redis, session_id, data, ttl=1800):
    """Stateless web tier: sessions live in Redis, not process memory."""
    redis.setex(f"sess:{session_id}", ttl, data)
```

```text
# Reactive + scheduled scaling policy (conceptual)
target_tracking: cpu 55%
scheduled: scale to 3x capacity at 08:45 on weekdays and before known sale starts
min_headroom: 30%
instance_boot: pre-baked image, warm cache on start
```

## 5. Failure Modes, Tradeoffs & Reality

| Failure Mode | Symptom | Root Cause | Fix |
|---|---|---|---|
| No gain from more servers | Throughput flat after adding nodes | Serial bottleneck (Amdahl) | Remove the lock or single writer; partition |
| Throughput falls with N | More nodes, less throughput | Coordination cost (USL) | Reduce cross-node chatter; shard instead of replicate state |
| Users logged out randomly | Session loss on instance change | Local session state | Externalize sessions |
| Uneven load | Some servers hot | Sticky sessions or long-lived connections | Remove stickiness; connection routing |
| Pool exhaustion | Timeouts across the fleet | Latency spike multiplied concurrency (Little) | Timeouts, bulkheads, shed load |
| Autoscaler too slow | Errors during a spike | Boot and warm-up lag; scaling on lagging CPU | Headroom, pre-warming, scheduled scaling, scale on queue depth |
| Running hot | p99 spikes at 85-95% utilization | Queueing knee | Keep 50-70% on request paths |
| Moved the queue | App scaled, DB saturated | Wrong bottleneck | Measure first; cache and offload the DB |

**What breaks first in practice:** the stateful tier, specifically the primary database and connection pools, not the stateless app fleet. Latency spikes then amplify via Little's Law until pools collapse.

## 6. Interview Angles

**[Easy] Vertical vs horizontal scaling?**
Vertical adds power to one machine: simple, no code change, but capped and a single point of failure. Horizontal adds machines behind a load balancer: near-unbounded and highly available but needs distributed coordination.
**Cross-questions to expect:** When is vertical the right answer? What breaks first when you go horizontal?
**Trap:** Saying horizontal is always better; for a small app or an unshardable DB, vertical wins.

**[Medium] Why must web servers be stateless to scale horizontally?**
Local state forces sticky routing, which breaks even load balancing and loses state when a node dies. Externalized state means any instance can serve any request and the fleet can be cloned or replaced freely.
**Cross-questions to expect:** Where do sessions go? How do you handle WebSockets? JWT vs Redis session tradeoffs?
**Trap:** Forgetting that the state still exists, and moves the bottleneck to the shared store.

**[Hard] You added 50 servers and throughput barely moved. Why?**
Amdahl: a serial part (single-writer DB, global lock, coordinator) dominates. USL: coordination overhead can even reduce throughput past a peak. Profile, find the binding constraint, remove it.
**Cross-questions to expect:** Compute the Amdahl cap for 5% serial. What does the USL curve look like? How would you measure `sigma` and `kappa`?
**Trap:** Proposing more servers again.

**[Hard] How many worker threads for 10k req/s at 50 ms?**
Little's Law: `10,000 x 0.05 = 500` concurrent, plus headroom. Also state what happens if latency triples.
**Cross-questions to expect:** How do you pick headroom? What about connection pool size vs DB max connections?
**Trap:** Sizing for average latency, not tail.

## 7. Takeaways & Connections

- Stateless services are the precondition for horizontal scaling; state moves to Redis, DB or a partitioned store.
- Amdahl and USL bound speedup; Little's Law sizes pools.
- Scale the measured bottleneck, and remember the database usually is it.
- Go deeper on the quantitative limits: [queueing and tail latency](05-queueing-and-tail-latency.md), then [overload control and timeouts](06-overload-control-and-timeouts.md).
- Next: [database internals](02-database-internals.md), [database scaling](03-database-scaling.md), [global distribution](04-global-distribution.md).
- Hands-on: [queueing and tail latency lab](../labs/04_queueing_tail_latency.py) and [capacity estimator lab](../labs/07_capacity_estimator.py).
- Related building blocks: [load balancers](../02-building-blocks/01-networking/01-load-balancers.md), [architecture composition](../02-building-blocks/05-composition/01-architecture-composition.md), [sharding](../02-building-blocks/03-data-partitioning/01-sharding.md).
