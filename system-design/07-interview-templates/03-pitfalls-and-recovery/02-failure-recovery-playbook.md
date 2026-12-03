---
module: "System Design / Interview Templates"
topic: "Failure Recovery Playbook"
subtopic: "Circuit breaker, graceful degradation, thundering herd, DB failover, and idempotent payments"
prerequisites: ["01-interview-anti-patterns.md"]
difficulty: "intermediate"
tags: ["failure-modes", "circuit-breaker", "thundering-herd", "failover", "idempotency"]
status: "unread"
---

# Failure Recovery Playbook

```mermaid
stateDiagram-v2
    [*] --> Closed
    Closed --> Open: "5 consecutive failures"
    Open --> HalfOpen: "after 30 s"
    HalfOpen --> Closed: "probe succeeds"
    HalfOpen --> Open: "probe fails"
```

## 1. The Problem & Intuition

"Everything fails, all the time" (Werner Vogels). The interviewer's favourite interruption is "what happens when this breaks?", and "it crashes" is a failing answer. The senior answer walks through detection, protection, and recovery, and says what happens to user data in the meantime.

Five failure scenarios cover most questions: a slow dependency, a non-critical feature failing, a cache expiry stampede, a dead primary database, and a payment whose response was lost. Each has a standard mechanism.

## 2. First-Principles Mechanics

| Scenario | Why naive fails | Mechanism | Guarantee |
|---|---|---|---|
| Email service takes 60 s per call | Caller threads all block; app dies | Circuit breaker | Fast failure, bounded thread use |
| Reviews database down | Whole site down for a side feature | Graceful degradation | Core flow (buy) keeps working |
| Hot key expires | N concurrent misses hit the DB | Mutex / single-flight on miss | One DB read per key per refill |
| Primary DB dies | Writes fail until a human acts | Health check, promote replica | Writes resume in tens of seconds |
| Charge succeeds, response lost, user retries | Double charge | Idempotency key | At most one charge per key |

### Circuit breaker

Three states. **Closed**: traffic flows. **Open**: after 5 failed attempts the breaker trips and instantly rejects calls ("email is down") so callers do not hang. **Half-open**: after 30 seconds, one probe request goes through; success closes the breaker, failure reopens it. The point is to protect the caller's threads and give the broken service time to recover. Canonical treatment: [bulkhead pattern](../../09-patterns/02-architecture-and-scaling/02-bulkhead-pattern.md).

### Graceful degradation

If the Product Reviews database crashes, hide the reviews section and keep "Buy Now" working. Revenue continues and most users never notice. Decide in advance which features are critical and which are decorative.

### Thundering herd (cache stampede)

A viral tweet is cached for 5 minutes. At expiry, 10,000 concurrent readers all miss and all query SQL. Fix with a mutex: the first reader takes the lock and refills the cache; the other 9,999 wait about 50 ms and then read the refreshed cache. Add TTL jitter so many keys do not expire together.

### Database failure

1. Detection: the primary fails health checks for 5 seconds.
2. Mitigation: stop accepting new writes (or buffer them durably).
3. Failover: promote a replica to primary.
4. Recovery: writes resume within about 60 seconds. With asynchronous replication, writes acknowledged by the old primary but not yet replicated can be lost; "no data lost" requires synchronous or semi-synchronous replication or a durable write buffer. State which you choose.

### Payment failures

A user clicks "Pay $50". The processor charges the card, but the success response is lost when your server's network drops. You retry and charge $100. The fix is an idempotency key: generate `UUID-1234` once per intent and send it with every attempt. The processor sees the key was already used and returns the original receipt. Canonical home: [retry and idempotency](../../09-patterns/02-architecture-and-scaling/03-retry-and-idempotency.md).

## 3. Worked Numerical / Trace Example

**Stampede.** Viral tweet, 5-minute TTL, 10,000 requests in the first 100 ms after expiry.

- No protection: 10,000 database reads for one row. If one read costs 2 ms of DB CPU, that is 20 s of work arriving in 0.1 s, a 200x overload.
- With single-flight: 1 read (2 ms) + 9,999 waiters sleeping 50 ms then hitting the cache. DB load drops by a factor of 10,000.

**Breaker timeline.** Email timeout = 60 s, 100 worker threads.

- Without breaker: each thread blocks 60 s. After 100 emails attempted, all threads are stuck; the app serves nothing. At 10 emails/s, that is exhausted in 10 s.
- With breaker (trip at 5 failures): the first 5 callers wait; calls 6 onward fail in microseconds; 95 threads stay free. After 30 s one probe is sent.

**Failover.** t=0 primary dies; t=5 s health check declares failure; t=5 to ~30 s replica promoted and traffic repointed; writes resume by t=60 s worst case. Writes during the gap are buffered (for example in Kafka) and drained after promotion.

## 4. Minimal Code / Config / Execution Pattern

```python
import time, threading

class CircuitBreaker:
    def __init__(self, max_failures=5, reset_after=30.0):
        self.max_failures = max_failures
        self.reset_after = reset_after
        self.failures = 0
        self.opened_at = None
        self.lock = threading.Lock()

    def call(self, fn, *args, **kwargs):
        with self.lock:
            if self.opened_at is not None:
                if time.time() - self.opened_at < self.reset_after:
                    raise RuntimeError("circuit open")
                # half-open: allow this one probe through
        try:
            result = fn(*args, **kwargs)
        except Exception:
            with self.lock:
                self.failures += 1
                if self.failures >= self.max_failures or self.opened_at is not None:
                    self.opened_at = time.time()
            raise
        with self.lock:
            self.failures = 0
            self.opened_at = None
        return result


def get_with_single_flight(cache, db, key, ttl=300, lock_ttl=5):
    value = cache.get(key)
    if value is not None:
        return value
    if cache.set(f"lock:{key}", "1", nx=True, ex=lock_ttl):
        value = db.read(key)
        cache.set(key, value, ex=ttl)
        cache.delete(f"lock:{key}")
        return value
    time.sleep(0.05)
    return cache.get(key) or db.read(key)
```

Idempotent charge request shape:

```text
POST /v1/charges
Idempotency-Key: 7c0f2e0a-0d5b-4b7e-9d6a-1234abcd5678
{"amount": 5000, "currency": "usd", "source": "tok_visa"}
-> same key within 24 h returns the original response; no second charge.
```

Interview phrase for DB failure:

```text
"I'd use Active-Passive failover. If the primary goes down, we buffer write requests
in a Kafka queue while a replica is promoted. Once it is online (typically 30-60
seconds) we drain the queue into the new primary so no user data is lost."
```

## 5. Failure Modes, Tradeoffs & Reality

| Failure Mode | Symptom | Root Cause | Fix |
|---|---|---|---|
| Thread pool exhaustion | All requests hang, CPU idle | No timeout or breaker on slow dependency | Timeouts, circuit breaker, bulkheads |
| Breaker flapping | Alternating open/closed | Probe too eager or threshold too low | Longer reset window, require several probe successes |
| Cache stampede | DB CPU spikes on expiry | Synchronized TTL, no single-flight | Mutex or single-flight, TTL jitter, serve stale while revalidating |
| Failover data loss | Recent writes missing after promotion | Async replication lag | Semi-sync replication, or buffer writes durably |
| Split brain | Two primaries accept writes | No fencing during failover | Quorum-based election, fencing tokens; see [consensus](../../01-foundations/05-advanced-distributed-theory/02-consensus-algorithms.md) |
| Double charge | Duplicate debits | Retry without idempotency key | Key per intent, dedup table at the processor or your side |

What breaks first in practice: the stampede and the slow dependency, because they need no outage, only a popular key or a latency spike. Failover logic usually fails at the edges (untested promotion, split brain), so say that you test it.

## 6. Interview Angles

**[Easy] What are the three states of a circuit breaker?**
Closed (normal), open (reject immediately after N failures), half-open (let a probe through after a timeout; success closes, failure reopens).
**Cross-questions to expect:** What do you return while open? How do you pick N and the timeout?
**Trap:** Describing it as a retry mechanism; it does the opposite.

**[Medium] A viral key expires and the database melts. Fix it.**
Single-flight or mutex on miss, TTL jitter, and optionally serve stale while one request refreshes. Prefer refreshing before expiry for known-hot keys.
**Cross-questions to expect:** What if the lock holder crashes? What about a hot key on one Redis node?
**Trap:** Forgetting a lock TTL, which deadlocks refills when the holder dies.

**[Hard] The primary dies. Walk through detection to recovery and say what data is at risk.**
Health-check detection (about 5 s), stop or buffer writes, promote the most caught-up replica with a fencing mechanism so the old primary cannot return as a second writer, repoint clients, replay buffered writes. Data at risk is the replication lag window under async replication; semi-sync shrinks it to zero at the cost of write latency.
**Cross-questions to expect:** How do you avoid split brain? How do you choose which replica? What is your RPO and RTO?
**Trap:** Claiming "no data lost" without naming the replication mode.

## 7. Takeaways & Connections

- Answer every failure question as detect, contain, recover, and state data impact.
- Breaker protects callers; degradation protects the business; single-flight protects the database; idempotency protects money.
- "No data lost" is a claim about replication mode, not about failover.
- Related: [Interview Anti-Patterns](./01-interview-anti-patterns.md), [Saga](../../09-patterns/01-data-consistency/03-saga-pattern.md), [Outbox](../../09-patterns/01-data-consistency/01-outbox-pattern.md), [payment system HLD](../../05-hld-problems/03-hard/payment-system.md), [SDE-3 rapid-recall bank](../04-practice-and-prep/05-sde3-rapid-recall-bank.md).
