---
module: "System Design / Building Blocks"
topic: "Architecture Composition"
subtopic: "Three-tier layout, request path, layer-shedding principle, latency budget, read vs write path"
prerequisites: ["../01-networking/01-load-balancers.md", "../02-performance/01-caching-layer.md", "../04-coordination/01-message-brokers.md"]
difficulty: "intermediate"
tags: ["architecture", "composition", "request-path", "latency-budget", "stateless"]
status: "unread"
---

# Architecture Composition

```mermaid
flowchart LR
    U["Client"] -->|"DNS"| CDN["CDN (static + edge)"]
    CDN -->|"miss"| LB["Load Balancer"]
    LB --> GW["API Gateway (auth, rate limit)"]
    GW --> SVC["Stateless Services"]
    SVC -->|"read"| C["Cache (Redis)"]
    C -->|"miss"| R["Read Replica"]
    SVC -->|"write"| P["Primary DB"]
    P -->|"CDC / outbox"| K["Message Broker"]
    K --> D["Search, Analytics, Notifications"]
```

## 1. The Problem & Intuition

The earlier lessons in this module each introduced one block in isolation: [load balancers](../01-networking/01-load-balancers.md), [caching](../02-performance/01-caching-layer.md), [brokers](../04-coordination/01-message-brokers.md). This lesson puts them together. You can know what a load balancer, CDN, gateway, cache and broker each do and still fail the interview, because the real question is *where each one goes and why*. A cache placed in front of the CDN is useless; a rate limiter placed behind the services lets abusive traffic burn CPU first. A pile of correct components is not an architecture.

The organizing principle is that **every box exists to shed one class of work before the next, more expensive layer sees it**. The database is the scarcest, hardest-to-scale resource, so the design pushes work outward and drops bad or cheap traffic as early as possible, so that the stateful tier sees as little as possible.

## 2. First-Principles Mechanics

### The three tiers

1. **Presentation tier:** mobile app, website, CDN. Optimized to look right and load fast.
2. **Logic tier:** API gateway and application services. Does computation, authentication, payments.
3. **Data tier:** primary database and cache. Stores information safely.

### What each layer sheds

| Layer | Sheds | If you skip it |
|---|---|---|
| CDN | Static-asset traffic and DDoS volume | Origin serves every image and melts |
| L4 load balancer | Uneven connection distribution | Hot servers beside cold ones |
| API gateway | Unauthenticated, rate-exceeded, malformed requests | Bad traffic reaches and can crash services |
| Cache | Repeated identical reads | Every read hits the DB |
| Message broker | Synchronous coupling to slow work | User waits on email and analytics; failures cascade |

### Read path and write path are different systems

- **Read path:** CDN, LB, gateway, service, cache, read replica. Optimized for throughput and low latency; tolerates slight staleness. Scale by adding replicas and cache.
- **Write path:** LB, gateway, service, primary DB (single writer), replicate out, invalidate or update cache, emit an event to the broker for downstream consumers (search index, analytics, notifications) through [CDC](../../01-foundations/05-advanced-distributed-theory/03-change-data-capture.md) or the [outbox pattern](../../09-patterns/01-data-consistency/01-outbox-pattern.md).

The write path is where consistency lives: cache-invalidation order, replication lag (read-your-writes) and the dual-write problem all bite here. The broker layer exists to fan one write out to many derived stores asynchronously and reliably.

### Synchronous versus asynchronous: what goes on the request path

The test for each step of a request is whether the user needs its result to see a correct response. Charging a card, reserving inventory and writing the order row must complete before you answer, so they stay synchronous and inside one transaction boundary. Sending the confirmation email, updating the search index, emitting analytics and recomputing recommendations do not, so they leave through the broker. Moving a step off the request path removes its latency and its failures from the user's experience, at the price of eventual consistency and the need for idempotent consumers ([retry and idempotency](../../09-patterns/02-architecture-and-scaling/03-retry-and-idempotency.md)). When a business flow spans several services with its own rollback needs, a [saga](../../09-patterns/01-data-consistency/03-saga-pattern.md) coordinates the steps instead of a distributed transaction.

### Stateless services, externalized state

The logic tier scales horizontally because services hold no state: sessions, cache and data live in the data tier. Any request can hit any instance, so you scale by cloning behind the LB. Local state (in-memory sessions, WebSocket connections) introduces sticky routing and a scaling ceiling.

### How the architecture grows

Nobody should draw the full diagram for a product with 1,000 users. A defensible evolution adds one block per observed bottleneck: (1) one app server and one database; (2) split the database onto its own host and add a load balancer with two or more stateless app servers; (3) add a cache when DB CPU or read latency becomes the limit; (4) add read replicas when the cache cannot absorb the remaining reads; (5) add a CDN when static bytes dominate egress; (6) add a broker when slow side effects start hurting request latency; (7) shard the database ([data partitioning](../03-data-partitioning/README.md)) only when a single primary cannot take the write volume. Writes scale last and cost most, which is why each earlier step is cheaper than the next. Interviewers reward candidates who say which numbers force each step.

### Latency is a budget

For a 200 ms p99 target, a typical allocation: CDN or edge TLS 10 to 30 ms (user to edge RTT); LB plus gateway 1 to 5 ms; service logic 5 to 20 ms; cache hit about 1 ms; cache miss plus DB 10 to 50 ms (the cliff). p99 is dominated by the miss path and by fan-out, because calling N services means waiting for the slowest of N. Tail-latency math is in [fundamentals](../../01-foundations/01-system-design-basics/01-fundamentals.md); numbers are in [numbers to know](../../08-reference/numbers-to-know.md).

## 3. Worked Numerical / Trace Example

**Trace: user opens a profile.**

1. Phone resolves the domain via DNS.
2. CDN serves the profile picture if cached; otherwise the request goes to origin.
3. The LB picks a healthy instance among, say, 1,000.
4. The gateway validates the JWT and checks the rate limiter; failures stop here.
5. The profile service asks Redis; a hit returns immediately.
6. On a miss it reads PostgreSQL (replica), then populates the cache.
7. Asynchronously it emits `user.login` to Kafka; analytics consumes later.

Budget: 20 (edge) + 4 (LB, gateway) + 10 (service) + 35 (miss, replica read) = 69 ms on a miss, about 35 ms on a hit. Well inside 200 ms.

**Capacity impact of the cache.** 50 M DAU, 30 requests each:

```text
requests/day = 50M x 30 = 1.5B
avg QPS      = 1.5B / 86,400 ~ 17,361
peak (3x)    ~ 52,083 QPS
no cache     : DB sees 52,083 QPS
95% hit rate : DB sees 52,083 x 0.05 ~ 2,604 QPS
```

A 95% hit rate cuts DB load 20x, which is the whole argument for the cache layer.

**Trace: the write path for "place order".**

1. Client sends `POST /v1/orders` with an `Idempotency-Key` ([API contracts](02-api-design-contracts.md)); the gateway authenticates and rate-limits it.
2. The order service opens one transaction on the primary: insert the order, decrement stock with a conditional update, and insert a row into an `outbox` table. Commit takes roughly 5 to 15 ms with a synchronous local fsync.
3. The service invalidates `order:{id}` and `user_orders:{uid}` in Redis (delete, not update, so a racing reader repopulates from fresh data) and returns `201`. The user-visible latency is steps 1 to 3, about 30 ms.
4. A relay (Debezium CDC or a poller) reads the outbox and publishes `order.created` to Kafka, usually within 100 ms.
5. Consumers (email, search indexer, analytics, fulfilment) process it independently. Each deduplicates on the event id, because delivery is at-least-once. If search is down for an hour, orders still succeed; the index catches up from its committed offset.
6. A replica lagging 200 ms means an immediate `GET /orders/{id}` could miss the new row; route that user's reads to the primary for a few seconds, or read from the cache that was just invalidated and repopulated from the primary.

**Sizing the logic tier with Little's Law.** Peak is 52,083 QPS (from the cache calculation below) and a service call averages 10 ms of work, so in-flight requests are `L = lambda x W = 52,083 x 0.010 ~ 521`. If an instance runs 50 concurrent requests and you want 50% utilization headroom for deploys and zone loss, you need `521 / 50 / 0.5 ~ 21` instances, and you must still be able to lose one of three zones, so about 32. When the DB slows from 10 ms to 100 ms, `L` becomes 5,208 and the same fleet exhausts its threads in seconds: this is why timeouts and bulkheads exist.

**Fan-out tail.** A request calls 5 services in parallel, each meeting its p99 target 99% of the time. Probability all five are fast: `0.99^5 = 0.951`, so about 4.9% of end-user requests hit at least one tail event. Fan-out turns one service's p99 into the caller's p95.

## 4. Minimal Code / Config / Execution Pattern

```python
import time

class CircuitOpen(Exception):
    pass

def get_profile(user_id, cache, replica, breaker, emit):
    """Read path: cache-aside with a circuit breaker and stale fallback."""
    key = f"profile:{user_id}"
    hit = cache.get(key)
    if hit is not None:
        return hit
    if not breaker.allow():
        stale = cache.get(key + ":stale")
        if stale is not None:
            return stale                  # degrade instead of hanging
        raise CircuitOpen()
    start = time.monotonic()
    try:
        row = replica.query_one("SELECT * FROM profiles WHERE id = %s", (user_id,), timeout=0.05)
        breaker.record_success()
    except TimeoutError:
        breaker.record_failure()
        raise
    cache.set(key, row, ttl=300)
    cache.set(key + ":stale", row, ttl=86400)
    emit("user.profile_viewed", {"user_id": user_id, "ms": (time.monotonic() - start) * 1000})
    return row
```

```text
Placement rule of thumb
edge:    CDN -> L4 LB -> L7 LB / gateway (TLS, authN, rate limit, routing)
logic:   stateless services (scale by cloning)
data:    cache -> read replicas -> primary; async fan-out through broker
```

## 5. Failure Modes, Tradeoffs & Reality

| Failure Mode | Symptom | Root Cause | Fix |
|---|---|---|---|
| Cascading failure | Slow DB makes every service hang | No timeouts or breaker on DB calls | Timeouts, [circuit breaker](../02-performance/03-circuit-breaker.md), fallback to cache |
| Cache stampede | DB spike when a hot key expires | Many misses recompute at once | Request coalescing, jittered TTL |
| Stale reads after write | User sees old data | Replica lag, cache not invalidated | Read-your-writes routing, invalidate on write |
| Dual-write drift | Search index disagrees with DB | App writes to both without atomicity | Outbox or CDC |
| Sticky-state ceiling | Uneven load, lost sessions on deploy | Local session or connection state | Externalize state to Redis/DB |
| Gateway bottleneck | Latency at edge for all traffic | Gateway does heavy per-request logic | Keep it thin; push business logic to services |
| Tail latency from fan-out | p99 far above service p99 | Waiting on slowest of N calls | Cut fan-out, hedge requests, raise hit rate |

Each block also has a defined degraded mode, and the architecture is only as good as these answers:

| Component down | Degraded behavior | Mechanism |
|---|---|---|
| CDN | Origin serves static files at higher latency and load | Origin shield, autoscale, serve stale |
| Cache | All reads hit the DB, stampede risk | Rate-limit cache-miss recomputation, shed non-critical reads |
| Read replica | Reads fall back to primary or stale cache | Health-checked replica pool, circuit breaker |
| Broker | Writes still succeed, side effects delayed | Outbox rows accumulate; relay drains on recovery |
| Primary DB | Writes fail; reads continue from replicas and cache | Automated failover, return `503` with `Retry-After` for writes |
| Whole zone | Capacity drops by a third | N+1 zone provisioning, LB drains the zone |

**What breaks first in practice:** the database, then tail latency. Adding stateless servers is easy, so the stateful tier saturates first; once cache hit rate dips (deploy, cold cache, key churn), the miss path dominates p99. Design the app so the DB is never on the hot path of every request.

## 6. Interview Angles

**[Easy] Draw a high-level architecture for a standard web application.**
Client, CDN, load balancer, API gateway, stateless services, cache, database, with a broker for async work. Name what each layer protects.
**Cross-questions to expect:** Why a gateway and an LB? Where does TLS terminate? Where do sessions live?
**Trap:** Drawing boxes without stating what each one sheds.

**[Medium] Where do you place the rate limiter, and why?**
At the gateway or a proxy just behind the edge, so abusive traffic is dropped before it spends service CPU or touches the DB. See [rate limiting](../02-performance/02-rate-limiting.md).
**Cross-questions to expect:** Per-user or per-IP? Where is the counter stored? What if Redis is down?
**Trap:** Putting it inside each service, which wastes the work already done.

**[Hard] The database is slow. How do you stop a cascading failure?**
Timeouts on every DB call, a circuit breaker that opens after repeated failures, a fallback (stale cache), bulkheads so one dependency cannot exhaust all threads ([bulkhead](../../09-patterns/02-architecture-and-scaling/02-bulkhead-pattern.md)), and load shedding at the gateway.
**Cross-questions to expect:** How does Little's Law explain the thread exhaustion? What threshold opens the breaker?
**Trap:** Retrying aggressively, which multiplies load on a struggling DB.

**[Hard] How does a write reach search, cache and analytics without dual-write bugs?**
Write once to the primary in one transaction; fan out asynchronously via outbox or CDC to the broker; each derived store is eventually consistent and independently retriable.
**Cross-questions to expect:** How do consumers handle duplicates? How do you backfill a new index?
**Trap:** Writing to DB and search in the request handler.

**[Medium] Walk me through what happens between a user tapping "Pay" and seeing a receipt, and which parts are asynchronous.**
Gateway authenticates and checks the idempotency key; the payment service writes the charge and an outbox row in one transaction and calls the card network with its own downstream idempotency key; the user gets the result synchronously. Receipt email, ledger export and analytics ride the broker. Only what the user must see to trust the answer stays on the request path.
**Cross-questions to expect:** What if the card network times out? (Record `pending`, reconcile.) What if the broker is down? (Outbox accumulates.) Where is the p99 spent?
**Trap:** Putting email or analytics inside the payment transaction.

## 7. Takeaways & Connections

- Each layer sheds a cheaper class of work so the database sees the least.
- Reads and writes compose differently; consistency problems live on the write path.
- Keep the logic tier stateless; budget latency; fan-out dominates the tail.
- Building blocks: [load balancers](../01-networking/01-load-balancers.md), [API gateway](../01-networking/03-api-gateway.md), [CDN](../01-networking/05-cdn.md), [caching](../02-performance/01-caching-layer.md), [message brokers](../04-coordination/01-message-brokers.md).
- Contract at the edge: [API design contracts](02-api-design-contracts.md); coordination inside: [distributed locks](../04-coordination/02-distributed-locks.md).
- Overload and queueing behind the gateway: [queueing and tail latency](../../03-scaling/05-queueing-and-tail-latency.md), [overload control and timeouts](../../03-scaling/06-overload-control-and-timeouts.md).
- Next: [scaling fundamentals](../../03-scaling/01-scaling-fundamentals.md).
- Worked examples: [Instagram](../../05-hld-problems/02-medium/instagram.md), [E-Commerce Platform](../../05-hld-problems/02-medium/e-commerce-platform.md), [Payment System](../../05-hld-problems/03-hard/payment-system.md), [Chat System](../../05-hld-problems/03-hard/chat-system.md).
