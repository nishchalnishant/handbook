---
module: "System Design / Patterns"
topic: "Retries, Backoff, and Idempotency"
subtopic: "Retry classification, exponential backoff with jitter, retry budgets, idempotency keys, naturally idempotent designs"
prerequisites: ["02-bulkhead-pattern.md", "../../02-building-blocks/02-performance/03-circuit-breaker.md"]
difficulty: "intermediate"
tags: ["retries", "backoff", "jitter", "idempotency", "exactly-once", "resilience"]
status: "unread"
---

# Retries, Backoff, and Idempotency

```mermaid
sequenceDiagram
    participant C as Client
    participant S as Payment Service
    participant K as Key Store
    C->>S: POST /charges (Idempotency-Key K)
    S->>K: insert K as IN_PROGRESS (atomic)
    S-->>C: response lost (timeout)
    C->>S: retry after backoff plus jitter (same K)
    S->>K: K exists with DONE
    S-->>C: replay stored response
```

## 1. The Problem & Intuition

The [bulkhead](02-bulkhead-pattern.md) caps how many callers a slow dependency can hold; this lesson is about what those callers do next, because a naive retry loop turns a contained slowdown back into an outage.

Your service calls the Payment Service and the connection times out after 30 seconds. Did the customer get charged? You cannot tell. Either the request never arrived (you must retry or the order is lost), or it arrived, the card was charged, and the response was lost (a retry charges twice). The two cases look identical from the caller. This ambiguity is a fundamental property of distributed systems, so the only correct design is one where **it does not matter**: make the operation idempotent so you can retry without knowing.

Retrying is itself dangerous. A downstream that timed out is probably struggling, and immediate retries triple its load. Retries fix transient failures, not broken systems. And if 10,000 clients fail together, they retry together, a synchronized battering ram that kills the service again the moment it recovers. So the topic is really one coupled problem: retry safely (backoff, jitter, budgets, one layer) and make duplicates harmless (idempotency). Any retry you add is a duplicate-execution bug unless the receiver is idempotent.

## 2. First-Principles Mechanics

### 2.1 What to retry

Retry infrastructure failures, never business rejections.

| Failure | Retry? | Why |
|---|---|---|
| Connection timeout, 503, 429 | Yes | Transient; honor `Retry-After` if present |
| 500 from a downstream bug | Maybe once | A deterministic bug returns the same crash |
| 400, 401, 404 | Never | The request is wrong and will be wrong again |
| Payment declined (insufficient funds) | Never | A business outcome; repeated retries can trigger bank fraud locks |

### 2.2 Exponential backoff and jitter

Wait longer after each failure so the dependency can recover: `wait = base x 2^attempt`, capped at `max_backoff`. Without jitter, all clients that failed together wait identical times and retry in lockstep (a **thundering herd**). **Jitter** randomizes the wait:

- **Full jitter** (recommended): `wait = uniform(0, min(cap, base x 2^attempt))`. Best spreading.
- **Equal jitter:** `temp/2 + uniform(0, temp/2)`. Guarantees a minimum wait, spreads less.
- **Decorrelated jitter:** `sleep = min(cap, uniform(base, previous_sleep x 3))`; each client's schedule depends on its own history, which spreads load about as well as full jitter with fewer total calls.
- **No jitter:** synchronized storms; never in production.

"Exponential backoff" is the mid-level answer; "exponential backoff with jitter, otherwise every client retries in lockstep" is the senior one.

### 2.3 Retry budgets, layers, and circuit breakers

Retries multiply load exactly when capacity is lowest. A **retry budget** caps retries at about 10% of total requests; past it, fail immediately. Retry at **one layer** only (usually the outermost): 3 attempts at the client, 3 at the gateway and 3 at the service is 3 x 3 x 3 = 27 downstream calls per user request. A [circuit breaker](../../02-building-blocks/02-performance/03-circuit-breaker.md) handles consistent failure: when open, do not even attempt the call. Retry attempts also consume [bulkhead](02-bulkhead-pattern.md) capacity, and the server-side counterpart is [rate limiting](../../02-building-blocks/02-performance/02-rate-limiting.md).

### 2.4 Idempotency

An operation is idempotent if running it five times leaves the same state as running it once. `GET`, `PUT` (set to 30), `DELETE` are idempotent; `POST /charges` is not.

**Idempotency keys:** the client generates a unique ID per *operation* (not per request) and reuses it on every retry. The server atomically records the key before doing the work, then stores the response.

| Question | Answer |
|---|---|
| Who generates the key? | The client; a server-side key changes per retry and defeats the purpose |
| How long to retain keys? | About 24 hours (Stripe-style window): outlives retries, bounds storage |
| Same key, different body? | Reject with 422; the client reused a key for a different operation |
| Where to store? | Redis for speed, or the same database as the work so key and effect commit in one transaction |
| Key insertion | Must be atomic: a unique constraint or Redis `SET NX`. Check-then-insert is a race |

**Naturally idempotent designs:** client-supplied deterministic IDs (duplicate insert hits the primary key); absolute rather than relative updates (`SET balance = 100`, not `balance = balance + 50`); conditional updates (`UPDATE ... SET status='SHIPPED' WHERE id=1 AND status='PENDING'` matches zero rows the second time); deduplication on a natural key (consumers record processed `message_id`s).

### 2.5 Exactly-once

Exactly-once *delivery* over an unreliable network is impossible. Real systems provide **at-least-once delivery plus idempotent consumers**, producing exactly-once *effects*. Kafka's exactly-once semantics works this way: idempotent producers with sequence numbers plus transactional offset commits. The [outbox](../01-data-consistency/01-outbox-pattern.md) guarantees at-least-once publishing, and [sagas](../01-data-consistency/03-saga-pattern.md) require idempotent steps.

## 3. Worked Numerical / Trace Example

### 3.1 Backoff schedule

Base 1 s, factor 2, cap 30 s, 4 attempts after the first failure:

| Retry | Computed ceiling | No jitter waits | Full jitter waits (uniform) | Expected full-jitter wait |
|---|---|---|---|---|
| 1 | 1 s | 1 s | 0 to 1 s | 0.5 s |
| 2 | 2 s | 2 s | 0 to 2 s | 1 s |
| 3 | 4 s | 4 s | 0 to 4 s | 2 s |
| 4 | 8 s | 8 s | 0 to 8 s | 4 s |

Total expected wait with full jitter: 0.5 + 1 + 2 + 4 = 7.5 s versus 15 s without jitter (the cost of jitter is lower average delay, since it only reduces waits).

### 3.1b One call with a failure injected, in milliseconds

Base 100 ms, cap 2,000 ms, full jitter. The service is down for the first 1,000 ms of the client's life, and the client draws the random waits below.

| Attempt | Time sent | Result | Ceiling = min(2000, 100 x 2^n) | Random draw | Next send |
|---|---|---|---|---|---|
| 0 | 0 ms | connection refused | 100 ms | 62 ms | 62 ms |
| 1 | 62 ms | connection refused | 200 ms | 171 ms | 233 ms |
| 2 | 233 ms | connection refused | 400 ms | 355 ms | 588 ms |
| 3 | 588 ms | connection refused | 800 ms | 790 ms | 1,378 ms |
| 4 | 1,378 ms | 200 OK (service is back) | | | done |

Four retries, 1,378 ms end to end. Without jitter the schedule would be fixed at 100, 200, 400, 800 ms, so every client that failed at t = 0 would land at exactly 100, 300, 700 and 1,500 ms. Attempt 3 at 588 ms still hit the outage (it lasts 1,000 ms), and the next draw landed after recovery. Had the outage outlasted the 4-retry limit, the client would surface the error rather than keep hammering.

### 3.2 Thundering herd with 10,000 clients

All fail at t = 0. Without jitter, 10,000 retries arrive at t = 1 s (one instant), then 10,000 at t = 3 s, and so on. With full jitter, the first retry spreads over [0, 1 s): about 10,000 per second (10 per ms). The second spreads over 2 s: about 5,000 per second. The peak load drops from 10,000 at once to roughly 10,000/s then 5,000/s, which the recovering service can absorb.

Retry budget: at 1,000 rps, a 10% budget allows at most 100 retries/s; if the dependency fails everything, total load is capped at about 1,100 rps instead of 3,000 to 4,000 (every request retried 2 to 3 times).

### 3.3 Idempotency key trace (POST /charges, USD 50)

| Event | Key store state | Server action | Response |
|---|---|---|---|
| Request 1 arrives, key K | none, insert K = IN_PROGRESS | Charge card | pending |
| Retry 1 arrives while charge runs | K = IN_PROGRESS | Do nothing | 409 Conflict |
| Charge completes, response lost | K = DONE + response | Store response | (client sees timeout) |
| Retry 2 arrives after backoff | K = DONE | No charge | Replay original 200 |
| Retry 3 same K, amount 70 | K = DONE, body hash differs | Reject | 422 |
| 24 h later | K expired | Treated as new | New operation |

Storage: at 1,000 writes/s, 86,400 x 1,000 = 86.4 M keys/day; at about 500 B each, about 43.2 GB for a 24 h window.

## 4. Minimal Code / Config / Execution Pattern

Backoff with full jitter (Python):

```python
import random
import time

RETRYABLE = (TimeoutError, ConnectionError)

def call_with_retry(fn, attempts=4, base=1.0, cap=30.0):
    for attempt in range(attempts + 1):
        try:
            return fn()
        except RETRYABLE:
            if attempt == attempts:
                raise
            ceiling = min(cap, base * (2 ** attempt))
            time.sleep(random.uniform(0, ceiling))   # full jitter
```

Idempotent charge endpoint (Python sketch; `store.insert_if_absent` is atomic):

```python
def charge(key, request, store, do_the_actual_charge):
    existing = store.get(key)
    if existing:
        if existing.request_hash != request.hash():
            raise HttpError(422)                 # same key, different body
        if existing.status == "IN_PROGRESS":
            raise HttpError(409)                 # retry arrived mid-flight
        return existing.response                 # replay

    if not store.insert_if_absent(key, status="IN_PROGRESS", request_hash=request.hash()):
        raise HttpError(409)                     # lost the race
    try:
        response = do_the_actual_charge(request)
        store.put(key, status="DONE", response=response)
        return response
    except Exception:
        store.delete(key)                        # allow a genuine retry
        raise
```

Runnable version of the same logic against SQLite, where the primary key is the atomic insert and the key row commits in the same transaction as the effect (the stuck IN_PROGRESS window disappears because a crash rolls both back):

```python
import hashlib
import sqlite3

db = sqlite3.connect(":memory:", isolation_level=None)
db.execute("CREATE TABLE idem (k TEXT PRIMARY KEY, req_hash TEXT, response TEXT)")
db.execute("CREATE TABLE charges (id INTEGER PRIMARY KEY, amount INTEGER)")


def charge(key, amount):
    h = hashlib.sha256(str(amount).encode()).hexdigest()
    db.execute("BEGIN IMMEDIATE")                     # serializes concurrent writers
    try:
        row = db.execute("SELECT req_hash, response FROM idem WHERE k=?", (key,)).fetchone()
        if row:
            db.execute("ROLLBACK")
            if row[0] != h:
                raise ValueError("422: key reused with a different body")
            return row[1]                              # replay stored response
        cur = db.execute("INSERT INTO charges(amount) VALUES (?)", (amount,))
        response = f"charged:{cur.lastrowid}"
        db.execute("INSERT INTO idem VALUES (?,?,?)", (key, h, response))
        db.execute("COMMIT")                           # effect and key commit together
        return response
    except sqlite3.Error:
        db.execute("ROLLBACK")
        raise


first = charge("k-1", 5000)
assert charge("k-1", 5000) == first                    # retry: same response, no second charge
assert db.execute("SELECT count(*) FROM charges").fetchone()[0] == 1
try:
    charge("k-1", 7000)
except ValueError:
    pass
else:
    raise AssertionError("expected 422")
```

Key table with unique constraint and request:

```sql
CREATE TABLE idempotency_key (
    idem_key      VARCHAR(64) PRIMARY KEY,        -- unique index = atomic insert
    request_hash  CHAR(64)    NOT NULL,
    status        VARCHAR(12) NOT NULL,           -- IN_PROGRESS | DONE
    response      JSONB,
    created_at    TIMESTAMPTZ NOT NULL DEFAULT now()
);
CREATE INDEX idx_idem_created ON idempotency_key (created_at);  -- TTL sweep
```

```http
POST /v1/charges
Idempotency-Key: 8f14e45f-ea2b-4c1e-9d3a-7b6f0c2e1a99
Content-Type: application/json

{ "amount": 5000, "currency": "usd", "customer": "cus_123" }
```

## 5. Failure Modes, Tradeoffs & Reality

| Failure Mode | Symptom | Root Cause | Fix |
|---|---|---|---|
| Retry without idempotency | Duplicate charges, orders, emails | Non-idempotent receiver | Idempotency key or naturally idempotent operation |
| Non-atomic key check | Two retries both charge | Check-then-insert race | Unique constraint or Redis `SET NX` |
| Backoff without jitter | Periodic load spikes, service cannot recover | Synchronized clients | Full jitter |
| Retrying business failures | Account locked by bank fraud systems | Treating declines as transient | Retry only infrastructure errors |
| Retries at every layer | Load multiplied (3 x 3 x 3 = 27) | Layered retry logic | Retry at one layer; inner layers fail fast |
| Retries into a dead service | Sustained overload | No circuit breaker or budget | Breaker plus 10% retry budget |
| Key stored outside the work's transaction | Key recorded but charge lost, or vice versa | Two non-atomic stores | Same DB transaction, or recover IN_PROGRESS with a reaper |
| Stuck IN_PROGRESS | Retries get 409 forever | Crash after insert | Lease timeout on IN_PROGRESS |

**What breaks first in practice:** the crash window between "key inserted as IN_PROGRESS" and "key marked DONE". Without a lease or same-transaction storage, retries are rejected forever or the work is repeated. Designing that recovery path is what separates a real idempotency layer from a demo.

## 6. Interview Angles

**[Easy] Your payment request times out. What do you do?**
I cannot tell whether the charge happened, so I retry safely. The client sends an idempotency key with the original request and reuses it on retry. The Payment Service checks the key and replays the stored response if it already processed it. Retries use exponential backoff with jitter inside a circuit breaker.

**Cross-questions to expect:** How long do you keep keys? What if the body differs? What if the server crashed mid-charge?
**Trap:** Retrying with a fresh key, or generating the key on the server.

**[Medium] Why is exponential backoff not enough, and how do you make `POST /orders` idempotent?**
All failing clients back off the same amount and retry in lockstep, creating a thundering herd; full jitter randomizes waits between 0 and the computed ceiling. For `POST /orders`, the client sends a UUID key, the server atomically inserts it under a unique constraint before working and returns the stored response on duplicates; alternatively the client supplies the order ID so a duplicate is a primary-key collision. Keys expire after about 24 hours.

**Cross-questions to expect:** Full versus equal jitter? Where is the retry budget enforced? Redis or SQL for keys?
**Trap:** Describing check-then-insert in two steps; it is a race.

**[Hard] What is the difference between at-least-once and exactly-once, and where do you put retry logic in a three-tier call chain?**
Exactly-once delivery over a lossy network is impossible; systems give at-least-once delivery plus idempotent consumers (deduplicating on message ID, or Kafka's idempotent producer plus transactional offsets), yielding exactly-once effects. For retries, choose one layer, ideally the outermost caller, because three layers of three attempts amplify to 27 downstream calls; inner layers fail fast, propagate deadlines, and surface retryable versus non-retryable errors. Add a retry budget (about 10%) and a circuit breaker.

**Cross-questions to expect:** How do deadlines propagate? What about Kafka transactions across topics? How do retries interact with a bulkhead?
**Trap:** Claiming a protocol or broker setting gives true exactly-once delivery.

## 7. Takeaways & Connections

- Retry infrastructure failures only; always with exponential backoff and full jitter, at one layer, under a retry budget and circuit breaker.
- Idempotency is what makes retries safe: client-generated keys, atomic insertion, replayed responses, request-hash check, about 24 h TTL.
- Prefer naturally idempotent designs (absolute updates, conditional updates, deterministic IDs).
- Exactly-once effects = at-least-once delivery + idempotent consumers.
- Related: [Bulkhead](02-bulkhead-pattern.md), [Circuit breaker](../../02-building-blocks/02-performance/03-circuit-breaker.md), [Rate limiting](../../02-building-blocks/02-performance/02-rate-limiting.md), [Saga](../01-data-consistency/03-saga-pattern.md), [Outbox](../01-data-consistency/01-outbox-pattern.md), [Anti-patterns](../03-migration-and-pitfalls/02-anti-patterns.md), [API design template](../../07-interview-templates/01-frameworks/03-api-design-template.md), [Failure recovery playbook](../../07-interview-templates/03-pitfalls-and-recovery/02-failure-recovery-playbook.md).
- Outbox-specific consumer dedup (the `processed_events` table) lives in the [outbox lesson](../01-data-consistency/01-outbox-pattern.md); this lesson owns the request-level idempotency key.
- Queueing and overload context: [queueing and tail latency](../../03-scaling/05-queueing-and-tail-latency.md), [overload control and timeouts](../../03-scaling/06-overload-control-and-timeouts.md).
- Applied in: [Payment System](../../05-hld-problems/03-hard/payment-system.md), [Distributed Job Scheduler](../../05-hld-problems/03-hard/distributed-job-scheduler.md), [Notification Service](../../05-hld-problems/02-medium/notification-service.md), [Distributed Message Queue](../../05-hld-problems/03-hard/distributed-message-queue.md).
