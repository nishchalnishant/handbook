---
module: "System Design / Patterns"
topic: "System Design Anti-Patterns"
subtopic: "Distributed monolith, shared database, synchronous chains, god service, N+1, missing idempotency, premature optimization, thundering herd, chatty services"
prerequisites: ["01-strangler-fig.md"]
difficulty: "intermediate"
tags: ["anti-patterns", "microservices", "n-plus-one", "thundering-herd", "idempotency", "bff"]
status: "unread"
---

# System Design Anti-Patterns

```mermaid
flowchart TB
    subgraph Structure["Structural"]
        DM["Distributed Monolith"]
        SD["Shared Database"]
        GS["God Service"]
    end
    subgraph Runtime["Runtime"]
        SC["Synchronous Call Chains"]
        CS["Chatty Services"]
        N1["N+1 Queries"]
        TH["Thundering Herd"]
    end
    subgraph Process["Process"]
        MI["Missing Idempotency"]
        PO["Premature Optimization"]
    end
    DM --> SD
    SC --> TH
    CS --> N1
```

## 1. The Problem & Intuition

The [strangler fig](01-strangler-fig.md) shows how to move a system toward independent services; this lesson catalogues the ways that move, or any greenfield design, goes wrong.

Most production outages and failed rewrites trace back to a short list of recurring design mistakes. They are tempting because each looks reasonable locally: sharing a table saves an API, a synchronous call is the simplest code, a retry loop is "obviously" safe, an auto-scaling Kubernetes cluster feels future-proof. The damage appears only at scale, under failure, or after three years of growth. Senior engineers are distinguished less by the patterns they know than by the traps they recognize before drawing the first box. In an interview, naming the anti-pattern in a proposed design and explaining its failure mode is a strong signal.

## 2. First-Principles Mechanics

Each anti-pattern violates one of three principles: **independence** (a failure or change in one component must not force changes or failures in another), **bounded work** (the work per request and per retry must be bounded and spread over time), and **proportionality** (complexity must be justified by measured need).

### 2.1 Distributed monolith

Services are split but remain coupled: deployed together in lockstep, one down means all down, and they share a database. You pay microservice costs (network hops, partial failure, operational overhead) while gaining no independence. Test: can you deploy Checkout on a Tuesday afternoon while the User service is broken, and does Checkout still work (degraded if necessary)? If not, it is a distributed monolith. Fix: independent deploys, per-service data, contract-first APIs, timeouts with fallbacks and [bulkheads](../02-architecture-and-scaling/02-bulkhead-pattern.md) so a neighbor's failure stays contained.

### 2.2 Shared database

Two services reading and writing the same tables are coupled by schema: rename a column and the other service crashes; one team's heavy query slows the other's transactions. The database becomes an undocumented, unversioned API. Fix: **database per service**; other services obtain data through the owner's API or by consuming its events ([outbox](../01-data-consistency/01-outbox-pattern.md), [CDC](../../01-foundations/05-advanced-distributed-theory/03-change-data-capture.md)) into their own read stores. Cross-service consistency moves to [sagas](../01-data-consistency/03-saga-pattern.md).

### 2.3 Synchronous call chains

Order calls Payment, which calls Email. Availability multiplies (three services at 99.9% give about 99.7%), latency adds, and a slow tail anywhere stalls everyone upstream while holding their threads. Fix: keep only the steps the user must see in the synchronous path; move the rest (email, analytics, search indexing) to a queue so a slow consumer is invisible to the user. Add timeouts and [circuit breakers](../../02-building-blocks/02-performance/03-circuit-breaker.md) for what must remain synchronous.

### 2.4 God service

One "backend API" accumulates login, billing, PDFs, analytics and video encoding. Fifty engineers edit the same code, changes break unrelated features, deploys take 45 minutes, and scaling one function means scaling everything. Fix: split by business capability using domain-driven design (billing code in a billing service), extracting incrementally with the [strangler fig](01-strangler-fig.md). Do not over-correct into nano-services.

### 2.5 N+1 queries

Fetch 100 orders (1 query), then fetch each order's user (100 queries): 101 round trips. It is invisible in development with 3 rows and fatal in production. Fix: batch with `WHERE id IN (...)`, JOINs, ORM eager loading, or a DataLoader-style batcher.

### 2.6 Missing idempotency

A timed-out request is retried by the client, the gateway, or a queue redelivery; without a deduplication key the user is charged twice. Fix: client-generated idempotency keys stored atomically, or naturally idempotent operations. Full treatment in [retry and idempotency](../02-architecture-and-scaling/03-retry-and-idempotency.md).

### 2.7 Premature optimization

A 500-user startup builds an auto-scaling Kubernetes mesh with Kafka and Cassandra "for 100 million users", spends six months on infrastructure and ships no product. Fix: start with a modular monolith and PostgreSQL; add components only when measurement shows a specific limit (see [architecture by scale](../../07-interview-templates/02-cheat-sheets/04-architecture-by-scale.md)). The inverse mistake also exists: ignoring a known, imminent, measured bottleneck.

### 2.8 Thundering herd

After an outage, queued or cached-and-expired work all arrives at the same instant: 10,000 waiting clients retry together, a hot cache key expires and every request hits the database, a cron fires on every node at the top of the hour. The recovering system is crushed again. Fix: **jitter** on retries and TTLs, exponential backoff, request coalescing (single-flight) on cache misses, staggered schedules, rate limiting and load shedding ([rate limiting](../../02-building-blocks/02-performance/02-rate-limiting.md)).

### 2.9 Chatty services

A dashboard issues 15 API calls to 15 services, each paying connection setup, TLS, and header overhead from a high-latency mobile network. Fix: a **Backend for Frontend** or GraphQL aggregation endpoint that fans out over fast internal links and returns one payload. Chatty chains are often a symptom of wrong service boundaries; if two services always call each other, merge them.

### 2.10 Checklist

| Anti-pattern | Telltale sign | Fix |
|---|---|---|
| Distributed monolith | Lockstep deploys; one outage cascades | Independent deployability and data, timeouts, bulkheads |
| Shared database | Schema change breaks another team | Database per service; API or events |
| Synchronous call chains | Latency sums, availability multiplies | Async queues for non-critical steps |
| God service | Everyone edits the same repo; slow deploys | Split by domain (DDD), strangler fig |
| N+1 queries | Query count scales with result size | Batch, JOIN, eager load |
| Missing idempotency | Double charges after retries | Idempotency keys |
| Premature optimization | Infra built far ahead of users | Start simple, measure, then scale |
| Thundering herd | Spikes at recovery or expiry | Jitter, coalescing, load shedding |
| Chatty services | Many calls per screen | BFF or GraphQL aggregation |

## 3. Worked Numerical / Trace Example

### 3.1 N+1 cost

100 orders, 2 ms per database round trip. N+1: 1 + 100 = 101 queries x 2 ms = 202 ms of pure round-trip latency (serial). Batched: 2 queries x 2 ms = 4 ms. At 1,000 requests/s the N+1 version issues 101,000 queries/s versus 2,000/s, a 50x load difference on the database.

### 3.2 Availability of a chain

Three synchronous services at 99.9% each: 0.999 x 0.999 x 0.999 = 0.997, about 99.7%, or roughly 26 hours of annual downtime versus 8.8 hours for a single service (365 x 24 x 0.001 = 8.76 h; 8,760 x 0.003 = about 26.3 h). Moving email off the synchronous path restores the user-visible path to two services (0.998, about 17.5 h).

### 3.3 Thundering herd after a 60 s outage

10,000 clients retry. Without jitter: all 10,000 hit at t = 60 s sharp, against a database that handles, say, 2,000 req/s, so 8,000 fail and retry together again at the next fixed interval. With full jitter over a 10 s window: about 1,000 arrivals per second, under capacity, and all succeed within 10 s.

## 4. Minimal Code / Config / Execution Pattern

N+1 and its fix (Python):

```python
# Anti-pattern: 101 round trips
def orders_with_users_slow(db):
    orders = db.get_recent_orders(limit=100)           # 1 query
    return [(o, db.get_user(o.user_id)) for o in orders]   # 100 queries

# Fix: 2 round trips
def orders_with_users(db):
    orders = db.get_recent_orders(limit=100)           # 1 query
    users = db.get_users_by_ids({o.user_id for o in orders})   # 1 query: WHERE id IN (...)
    by_id = {u.id: u for u in users}
    return [(o, by_id[o.user_id]) for o in orders]
```

Single-flight cache fill to prevent a stampede (Python):

```python
import threading

_locks = {}
_guard = threading.Lock()

def get_with_single_flight(key, cache, loader, ttl=300):
    value = cache.get(key)
    if value is not None:
        return value
    with _guard:
        lock = _locks.setdefault(key, threading.Lock())
    with lock:                       # only one caller recomputes
        value = cache.get(key)       # re-check after acquiring
        if value is None:
            value = loader(key)
            cache.set(key, value, ttl)
    return value
```

Aggregated dashboard endpoint instead of 15 client calls (HTTP sketch):

```http
GET /bff/dashboard
-> { "name": "...", "balance": 120.50, "history": [ ... ] }
```

## 5. Failure Modes, Tradeoffs & Reality

| Failure Mode | Symptom | Root Cause | Fix |
|---|---|---|---|
| Cascading outage | One slow service freezes the site | Distributed monolith plus sync chains with no timeouts | Timeouts, bulkheads, circuit breakers, async paths |
| Schema breakage | Another team's service crashes after a migration | Shared database | Database per service; versioned APIs |
| Database overload under normal traffic | Query rate scales with list sizes | N+1 queries | Batch loading; monitor queries per request |
| Duplicate side effects | Double charge, duplicate email | Retries without idempotency | Idempotency keys |
| Recovery failure | Service falls over again right after restart | Synchronized retries, cache stampede | Jitter, single-flight, load shedding |
| Slow delivery | Weeks to ship small changes | God service | Domain split |
| Burned runway | Infrastructure done, no product | Premature optimization | Monolith first; scale on measured need |
| Slow mobile screens | Dashboard takes seconds | Chatty client-to-service calls | BFF aggregation |
| Over-correction | Hundreds of nano-services | Fixing god service too far | Align services to bounded contexts and team ownership |

**What breaks first in practice:** the thundering herd and the shared database. The herd appears the first time you recover from a real outage; the shared database appears the first time two teams need to change the same schema independently.

## 6. Interview Angles

**[Easy] What is a distributed monolith, and how do you spot one?**
Services that are separately deployed in name but coupled in practice: lockstep releases, shared database, and failures that propagate to all. You get network costs without independence. Spot it by asking whether one service can be deployed or can fail without the others noticing.

**Cross-questions to expect:** How do you decouple? Is a shared database ever acceptable? Should you go back to a monolith?
**Trap:** Counting services as proof of a microservice architecture.

**[Medium] A page takes 3 seconds and the database CPU is high even with modest traffic. Where do you look?**
Count queries per request; an N+1 pattern (one list query plus a query per item) is the usual culprit. Batch the lookups with `IN` or JOINs, add eager loading, and set a query-count assertion in tests. Also check chatty client calls and cache stampedes on hot keys.

**Cross-questions to expect:** How do you detect N+1 automatically? When is a JOIN worse than two queries? How do you handle pagination with batching?
**Trap:** Adding a cache in front of the N+1 instead of fixing it.

**[Hard] After a 60-second database outage the service crashes again as soon as it recovers. Diagnose and fix.**
Queued clients and in-flight retries arrive simultaneously, a thundering herd, exceeding capacity even though steady-state load is fine. Add exponential backoff with full jitter on clients, a retry budget, circuit breakers so clients stop hammering, load shedding and rate limiting at the server, request coalescing for cache misses, warm-up or gradual traffic ramp (slow start in the load balancer), and staggered cache TTLs. Verify idempotency so retries are safe.

**Cross-questions to expect:** Full versus equal jitter? How does a circuit breaker's half-open state help? How would you test this?
**Trap:** Raising capacity only; the next herd will be bigger.

## 7. Takeaways & Connections

- Judge designs by independence (deploy and fail separately), bounded work (no N+1, no synchronized retries) and proportionality (complexity earned by measurement).
- Database per service; communicate by API or events; non-critical work goes async.
- Jitter, backoff, single-flight and load shedding defuse the herd; idempotency makes retries safe.
- Split god services along domain lines using the [strangler fig](01-strangler-fig.md) rather than rewriting.
- Hands-on: the [cache stampede lab](../../labs/03_cache_policies_and_stampede.py) reproduces the thundering herd and single-flight fix, and the [queueing lab](../../labs/04_queueing_tail_latency.py) shows why synchronous chains amplify tail latency. Background: [overload control and timeouts](../../03-scaling/06-overload-control-and-timeouts.md).
- Related: [Bulkhead](../02-architecture-and-scaling/02-bulkhead-pattern.md), [Retry and idempotency](../02-architecture-and-scaling/03-retry-and-idempotency.md), [Saga](../01-data-consistency/03-saga-pattern.md), [Outbox](../01-data-consistency/01-outbox-pattern.md), [Circuit breaker](../../02-building-blocks/02-performance/03-circuit-breaker.md), [Interview anti-patterns](../../07-interview-templates/03-pitfalls-and-recovery/01-interview-anti-patterns.md).
