---
module: "System Design / Building Blocks"
topic: "Distributed Locks"
subtopic: "Leases and TTLs, fencing tokens, Redis locks, Redlock critique, ZooKeeper/etcd locks"
prerequisites: ["../../01-foundations/05-advanced-distributed-theory/02-consensus-algorithms.md"]
difficulty: "advanced"
tags: ["distributed-locks", "redlock", "fencing-token", "zookeeper", "leases"]
status: "unread"
---

# Distributed Locks

```mermaid
sequenceDiagram
    participant A as "Client A"
    participant L as "Lock Service"
    participant B as "Client B"
    participant S as "Storage"
    A->>L: "acquire (token 33, TTL 10s)"
    Note over A: "GC pause 15s"
    L-->>B: "TTL expired, grant (token 34)"
    B->>S: "write with token 34"
    A->>S: "write with token 33"
    S-->>A: "rejected (33 < 34)"
```

## 1. The Problem & Intuition

Two servers try to buy the last airplane seat in the same millisecond. Each reads "seat free", each writes "seat sold", and the seat is sold twice. Within one process a mutex fixes this; across processes on different machines you need a lock held by a third party that everybody can reach.

The first version of that lock has an obvious flaw: if the holder crashes with the lock, nobody can ever acquire it (a deadlock). The fix is a **lease**: the lock carries a TTL and expires on its own. That fix creates a subtler flaw. If the holder is merely slow (a long GC pause, a stalled VM, a network delay) rather than dead, the lease expires, a second client gets the lock, and then the first client wakes up still believing it holds the lock. Both write. The lock has failed even though no component crashed.

So a correct distributed lock needs two things: leases to survive crashes, and **fencing tokens** so the protected resource can reject stale holders. Everything else, including the Redlock debate, is about whether the lock service can provide those guarantees.

## 2. First-Principles Mechanics

### Two different purposes

Martin Kleppmann's framing is the cleanest way to choose a tool:

- **Efficiency lock:** the lock only avoids duplicated work (two workers sending the same email). If it occasionally fails, the cost is a duplicate. A single Redis node with `SET NX PX` is fine.
- **Correctness lock:** the lock protects data integrity (seat inventory, ledger balance). If it fails, data is corrupted. This needs a fencing token checked by the resource, issued by a consensus-backed service.

### Single-node Redis lock

Acquire with one atomic command: `SET lock:seat:12A <random-value> NX PX 10000`. `NX` means set only if absent, `PX` sets the TTL, and the random value identifies the owner. Release must be a compare-and-delete in Lua so a client whose lease expired cannot delete a successor's lock. The weaknesses: a single Redis node is a single point of failure; with replication, a failover before the key replicates lets two clients hold the lock; and nothing issues an increasing token.

### Redlock and its critique

Redlock tries to make Redis safe by using N independent nodes (typically 5): acquire on all in sequence with a short per-node timeout, count the lock acquired only if a majority (3 of 5) agree and the elapsed time is less than the TTL. The remaining validity is `TTL - elapsed - clock_drift`.

Kleppmann's critique, which you should be able to reproduce:

1. **Timing assumptions.** Redlock assumes bounded network delay, bounded process pauses and bounded clock drift. Real systems violate all three (GC pauses, NTP jumps, VM migration), and a pause between "check validity" and "write to storage" defeats the TTL.
2. **No fencing token.** Redlock's random value is unique but not monotonic, so the storage layer cannot order two holders.
3. **Cost without a guarantee.** Five nodes give the cost of a distributed protocol without the safety of a consensus protocol.

Antirez's rebuttal is that clock jumps and pauses can be handled operationally and that the validity-time check covers pauses before the write. The pragmatic reading: Redlock is acceptable for efficiency locks and is not a sound basis for correctness locks.

### Consensus-backed locks and fencing tokens

ZooKeeper and etcd build locks on a linearizable, consensus-replicated store (see [consensus algorithms](../../01-foundations/05-advanced-distributed-theory/02-consensus-algorithms.md) and [ZooKeeper internals](../../04-advanced-topics/03-internals/10-zookeeper-internals.md)). ZooKeeper uses ephemeral sequential znodes: each contender creates `/locks/seat-12A/lock-0000000042`; the lowest sequence number holds the lock; others watch their predecessor. The ephemeral node vanishes when the session dies, which is the lease, and the sequence number (or the znode `zxid`) is a natural fencing token. etcd offers leases plus revision numbers that play the same role.

### The fencing protocol

The lock service hands out a strictly increasing token with each grant. The client sends the token with every write. The resource remembers the highest token it has accepted and rejects anything lower. This makes correctness independent of clocks and pauses, because the *resource* is the final arbiter. It requires the resource to participate; a database with a version column and a conditional update (`WHERE token < :t`) is enough.

| Mechanism | Crash safety | Pause safety | Needs resource support | Typical use |
|---|---|---|---|---|
| Redis `SET NX PX` (single node) | TTL | No | No | Efficiency locks, cron dedup |
| Redlock (5 nodes) | TTL | Weak, timing-dependent | No | Efficiency with higher availability |
| ZooKeeper / etcd lock | Session/lease | Yes, with fencing token | Yes (token check) | Correctness locks, leader election |
| DB row lock / optimistic version | Transaction | Yes | Built in | Single-database cases |

Often the best answer is to avoid a distributed lock: use a database transaction with a unique constraint or a conditional update (optimistic concurrency), or partition ownership so only one worker ever touches a given key.

## 3. Worked Numerical / Trace Example

**Redlock validity.** N=5, quorum 3, TTL 10,000 ms. Clock drift factor 0.01 plus 2 ms: `drift = 10,000 x 0.01 + 2 = 102 ms`. The client contacts nodes sequentially and finishes getting 3 acks after 120 ms.

```text
validity = TTL - elapsed - drift = 10,000 - 120 - 102 = 9,778 ms
```

The client must finish its critical section within 9,778 ms or treat the lock as lost. If the quorum took 10,200 ms to assemble, validity is negative and the client must release everywhere and retry.

**Pause trace with fencing.**

```text
t=0s   A acquires lock, token 33, TTL 10s
t=1s   A pauses (stop-the-world GC for 15s)
t=10s  lease expires; B acquires, token 34
t=11s  B writes seat 12A with token 34; storage records max_token=34
t=16s  A resumes, writes seat 12A with token 33
       storage: 33 < 34 -> reject
```

Without the token check, A overwrites B and the seat is double-sold. A TTL longer than the pause (say 20 s) would have hidden the bug in testing and failed in production under a worse pause.

## 4. Minimal Code / Config / Execution Pattern

```text
-- Acquire (single Redis node): value is a random UUID per attempt
SET lock:seat:12A 7f3c-uuid NX PX 10000
```

```lua
-- Release: only delete if we still own the lock
if redis.call("GET", KEYS[1]) == ARGV[1] then
  return redis.call("DEL", KEYS[1])
else
  return 0
end
```

```sql
-- Fencing at the resource: reject writes carrying a stale token
CREATE TABLE seats (
  seat_id     TEXT PRIMARY KEY,
  holder      TEXT,
  max_token   BIGINT NOT NULL DEFAULT 0
);

UPDATE seats
SET holder = $1, max_token = $2
WHERE seat_id = $3 AND max_token < $2;
-- 0 rows affected => stale token, abort
```

```python
import uuid

def with_lock(redis, key, ttl_ms, fn):
    token = str(uuid.uuid4())
    if not redis.set(key, token, nx=True, px=ttl_ms):
        return None  # lock busy: caller retries with jitter or gives up
    try:
        return fn()
    finally:
        # compare-and-delete so we never remove a successor's lock
        redis.eval(RELEASE_LUA, 1, key, token)

RELEASE_LUA = """
if redis.call('GET', KEYS[1]) == ARGV[1] then return redis.call('DEL', KEYS[1]) else return 0 end
"""
```

## 5. Failure Modes, Tradeoffs & Reality

| Failure Mode | Symptom | Root Cause | Fix |
|---|---|---|---|
| Deadlock after crash | Resource locked indefinitely | Holder died without releasing, no TTL | Always set a lease TTL or use ephemeral nodes |
| Stale holder writes | Double sale, lost update | GC pause or delay outlives the TTL | Fencing token checked by the resource |
| Deleting someone else's lock | Two holders at once | Release without ownership check | Random value plus compare-and-delete Lua |
| Redis failover loses lock | Two clients hold the lock | Async replication drops the key before promotion | Use consensus-backed lock for correctness |
| Clock jump | Premature or late expiry | Wall-clock TTL on skewed clocks | Monotonic clocks; do not rely on timing for safety |
| Lock contention | Latency spikes, thundering herd | Many clients spinning on one key | Backoff with jitter, watch predecessor (ZK), shard locks per key |
| TTL too short | Lock lost mid-operation | Work outlives lease | Lease renewal (watchdog) plus fencing |

**What breaks first in practice:** the TTL-versus-pause mismatch. Teams size the TTL for the happy path, a GC pause or slow dependency exceeds it, and two writers proceed. The second most common failure is an unsafe release (no ownership check). Both disappear if the resource enforces a fencing token or a conditional update.

## 6. Interview Angles

**[Easy] Why do we need a TTL on a distributed lock?**
To prevent deadlock: if the holder crashes, the lock would be held forever. The TTL (lease) makes it expire automatically so the system self-heals within the TTL.
**Cross-questions to expect:** How do you pick the TTL? What if the work takes longer? How does renewal work?
**Trap:** Thinking the TTL alone makes the lock safe; it only handles crashes, not slow holders.

**[Medium] What is a fencing token and why is it necessary?**
A monotonically increasing number issued with each lock grant and sent with every write. It covers the case where a client pauses, its lease expires, a second client acquires, then the first wakes and writes. The resource rejects any token lower than the highest it has seen.
**Cross-questions to expect:** Who generates the token? What if the resource can't check tokens? How does this relate to optimistic concurrency?
**Trap:** Saying the lock service can enforce it; only the resource can.

**[Hard] Is Redlock safe? When would you use it?**
It depends on bounded delays, pauses and clock drift, and it issues no monotonic token, so it is not safe for correctness locks. It is fine for efficiency locks where a rare duplicate is cheap. For correctness use ZooKeeper or etcd with fencing, or avoid the lock with a DB constraint.
**Cross-questions to expect:** Reproduce the Kleppmann pause scenario. What would antirez answer? What is the alternative with Postgres advisory locks?
**Trap:** Defending Redlock as "just use 5 nodes so it's safe"; node count does not fix process pauses.

**[Hard] How would you stop double-booking the last seat without a distributed lock?**
Use a conditional write: `UPDATE seats SET status='held' WHERE seat_id=? AND status='free'` and check the affected-row count, or a unique constraint on `(flight, seat)`. The database serializes the race. See [booking system](../../05-hld-problems/01-easy/booking-system.md).
**Cross-questions to expect:** What about holds that expire? Multi-seat bookings? Sharded inventory?
**Trap:** Reaching for a lock service when a single-row atomic update already provides correctness.

## 7. Takeaways & Connections

- Lease TTLs handle crashes; fencing tokens handle slow holders; you need both for correctness.
- Efficiency lock: Redis is fine. Correctness lock: consensus store plus fencing, or avoid the lock with a conditional write.
- Always release with compare-and-delete; never trust wall clocks for safety.
- Consensus background: [consensus algorithms](../../01-foundations/05-advanced-distributed-theory/02-consensus-algorithms.md), [ZooKeeper internals](../../04-advanced-topics/03-internals/10-zookeeper-internals.md), [Redis internals](../../04-advanced-topics/03-internals/04-redis-internals.md).
- Related: [message brokers](01-message-brokers.md), [retry and idempotency](../../09-patterns/02-architecture-and-scaling/03-retry-and-idempotency.md), [rate limiting](../02-performance/02-rate-limiting.md).
- Used in [Booking System](../../05-hld-problems/01-easy/booking-system.md), [Rate Limiter](../../05-hld-problems/01-easy/rate-limiter.md), [Payment System](../../05-hld-problems/03-hard/payment-system.md), [Distributed Job Scheduler](../../05-hld-problems/03-hard/distributed-job-scheduler.md).
