---
module: "System Design / Building Blocks"
topic: "Distributed Locks"
subtopic: "Leases and TTLs, fencing tokens, Redis locks, Redlock critique, ZooKeeper/etcd ephemeral-node locks, GC pause trace"
prerequisites: ["../../01-foundations/05-advanced-distributed-theory/02-consensus-algorithms.md", "01-message-brokers.md"]
difficulty: "advanced"
tags: ["distributed-locks", "redlock", "fencing-token", "zookeeper", "etcd", "leases"]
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

The [message brokers lesson](01-message-brokers.md) ended with consumers that must not process the same work twice. Locks are the tool people reach for next, so it is worth being precise about what they can and cannot promise. Two servers try to buy the last airplane seat in the same millisecond. Each reads "seat free", each writes "seat sold", and the seat is sold twice. Within one process a mutex fixes this; across processes on different machines you need a lock held by a third party that everybody can reach.

The first version of that lock has an obvious flaw: if the holder crashes with the lock, nobody can ever acquire it (a deadlock). The fix is a **lease**: the lock carries a TTL and expires on its own. That fix creates a subtler flaw. If the holder is merely slow (a long GC pause, a stalled VM, a network delay) rather than dead, the lease expires, a second client gets the lock, and then the first client wakes up still believing it holds the lock. Both write. The lock has failed even though no component crashed.

The root cause is that a process cannot observe its own pause. Between the instruction "am I still the holder?" and the instruction "write to storage" there is no atomicity, and any delay in that gap (a stop-the-world GC, a page fault, a descheduled VM, a TCP retransmit that holds the write packet) lets the lease lapse unnoticed. So a correct distributed lock needs two things: leases to survive crashes, and **fencing tokens** so the protected resource can reject stale holders. Everything else, including the Redlock debate, is about whether the lock service can provide those guarantees.

## 2. First-Principles Mechanics

### Two different purposes

Martin Kleppmann's framing is the cleanest way to choose a tool:

- **Efficiency lock:** the lock only avoids duplicated work (two workers sending the same email). If it occasionally fails, the cost is a duplicate. A single Redis node with `SET NX PX` is fine.
- **Correctness lock:** the lock protects data integrity (seat inventory, ledger balance). If it fails, data is corrupted. This needs a fencing token checked by the resource, issued by a consensus-backed service.

### Leases, renewal and the watchdog

A lease is a lock with an expiry that the holder must renew. Renewal is a heartbeat: the client extends the TTL every TTL/3 or so (Redisson calls this the watchdog, with a 30 s default lease renewed every 10 s; etcd calls it a keepalive on the lease). Renewal solves "the work legitimately takes longer than I guessed" but not "the process froze", because a frozen process also stops renewing, and, worse, a process that froze after its last renewal still believes it is the holder when it wakes. Leases give liveness (the system recovers from a dead holder). They never give safety (at most one actor) by themselves. A client can reduce its own exposure by tracking the lease deadline on a monotonic clock and refusing to start a write when less than the expected write time remains, but that is a heuristic, not a guarantee.

### Single-node Redis lock

Acquire with one atomic command: `SET lock:seat:12A <random-value> NX PX 10000`. `NX` means set only if absent, `PX` sets the TTL, and the random value identifies the owner. Release must be a compare-and-delete in Lua so a client whose lease expired cannot delete a successor's lock. The weaknesses: a single Redis node is a single point of failure; with replication, replication is asynchronous, so a primary can acknowledge the lock and crash before the key reaches the replica, and the promoted replica then grants the same lock to a second client; and nothing issues an increasing token.

### Redlock and its critique

Redlock tries to make Redis safe by using N independent nodes (typically 5, no replication between them): acquire on all in sequence with a short per-node timeout, count the lock acquired only if a majority (3 of 5) agree and the elapsed time is less than the TTL. The remaining validity is `TTL - elapsed - clock_drift`.

Kleppmann's critique, which you should be able to reproduce:

1. **Timing assumptions.** Redlock assumes bounded network delay, bounded process pauses and bounded clock drift. Real systems violate all three (GC pauses, NTP jumps, VM migration), and a pause between "check validity" and "write to storage" defeats the TTL. Checking validity right before the write does not help, because the pause can strike after the check.
2. **No fencing token.** Redlock's random value is unique but not monotonic, so the storage layer cannot order two holders. There is also no cheap way to add one: counters on five independent nodes do not agree.
3. **Cost without a guarantee.** Five nodes give the cost of a distributed protocol without the safety of a consensus protocol. A node that restarts without persisting its keys can also forget a granted lock and re-grant it, which is why the Redlock spec asks for delayed restarts or fsync on every write.

Antirez's rebuttal is that clock jumps and pauses can be handled operationally and that the validity-time check covers pauses before the write. The pragmatic reading: Redlock is acceptable for efficiency locks and is not a sound basis for correctness locks.

### Consensus-backed locks: ZooKeeper and etcd

ZooKeeper and etcd build locks on a linearizable, consensus-replicated store (see [consensus algorithms](../../01-foundations/05-advanced-distributed-theory/02-consensus-algorithms.md) and [ZooKeeper internals](../../04-advanced-topics/03-internals/10-zookeeper-internals.md)). Because the lock state is replicated by a majority, a single node loss cannot lose or duplicate a grant, which is exactly what async-replicated Redis cannot promise.

**ZooKeeper recipe.** Each contender creates an ephemeral sequential znode, for example `/locks/seat-12A/lock-0000000042`. It lists the children; if its node has the lowest sequence number it holds the lock, otherwise it sets a watch on the node immediately before its own (not on the lowest) and waits. Watching only the predecessor avoids the herd effect: when the holder releases, exactly one waiter wakes, instead of all N. The znode is ephemeral, so it disappears when the client's session ends (session timeout, typically 6 to 40 s), which is the lease. The sequence number, or the znode's `czxid`, is a monotonic fencing token. One subtlety: the client learns its session expired only when it next talks to the ensemble, so a paused client is in the same position as a Redis client. ZooKeeper's guarantee comes from the token, not from the session.

**etcd.** A client grants a lease (`etcdctl lease grant 10`), attaches a key to it, and keeps the lease alive with periodic keepalives. The lock recipe writes a key under a lock prefix with the lease attached; the holder is the key with the lowest `create_revision`, and the others wait for the preceding key to be deleted. The key's revision is a cluster-wide monotonic number, so it serves as the fencing token. `etcdctl lock <name>` and the `concurrency.Mutex` client library implement this.

**Chubby, the original.** Google's Chubby paper introduced coarse-grained locks with sequencers: the holder asks for an opaque sequencer string and passes it to the resource, which validates it against Chubby or against its own highest-seen value. That is the fencing token protocol, described years before the Redlock debate.

### The fencing protocol

The lock service hands out a strictly increasing token with each grant. The client sends the token with every write. The resource remembers the highest token it has accepted and rejects anything lower. This makes correctness independent of clocks and pauses, because the *resource* is the final arbiter. It requires the resource to participate; a database with a version column and a conditional update (`WHERE max_token < :t`) is enough. Where the resource is a third-party system with no token field, you can often still fence through its own conditional primitive: S3 conditional writes (`If-Match` / `If-None-Match`), or DynamoDB condition expressions. If the resource offers none of these, the lock is advisory at best and you should say so.

| Mechanism | Crash safety | Pause safety | Needs resource support | Typical use |
|---|---|---|---|---|
| Redis `SET NX PX` (single node) | TTL | No | No | Efficiency locks, cron dedup |
| Redlock (5 nodes) | TTL | Weak, timing-dependent | No | Efficiency with higher availability |
| ZooKeeper / etcd lock | Session/lease | Yes, with fencing token | Yes (token check) | Correctness locks, leader election |
| DB row lock / optimistic version | Transaction | Yes | Built in | Single-database cases |
| Postgres advisory lock | Session end releases it | Yes within one DB | Built in | Singleton jobs on one Postgres |

Often the best answer is to avoid a distributed lock: use a database transaction with a unique constraint or a conditional update (optimistic concurrency), or partition ownership so only one worker ever touches a given key (a partitioned Kafka consumer group is exactly this). Leader election is a lock with a long lease, and it has the same fencing requirement: the old leader must be rejected by followers or storage by epoch number, which is what Raft terms provide.

## 3. Worked Numerical / Trace Example

**Redlock validity.** N=5, quorum 3, TTL 10,000 ms. Clock drift factor 0.01 plus 2 ms: `drift = 10,000 x 0.01 + 2 = 102 ms`. The client contacts nodes sequentially and finishes getting 3 acks after 120 ms.

```text
validity = TTL - elapsed - drift = 10,000 - 120 - 102 = 9,778 ms
```

The client must finish its critical section within 9,778 ms or treat the lock as lost. If the quorum took 10,200 ms to assemble, validity is negative and the client must release everywhere and retry.

**Pause trace with fencing (the Kleppmann scenario).**

```text
t=0s   A acquires lock, token 33, TTL 10s
t=1s   A pauses (stop-the-world GC for 15s)
t=10s  lease expires; B acquires, token 34
t=11s  B writes seat 12A with token 34; storage records max_token=34
t=16s  A resumes, writes seat 12A with token 33
       storage: 33 < 34 -> reject
```

Without the token check, A overwrites B and the seat is double-sold. A TTL longer than the pause (say 20 s) would have hidden the bug in testing and failed in production under a worse pause. Note what the lock service did right: it behaved correctly and granted the lock to B after 10 s. The failure was entirely in A's belief, and only the resource can correct that belief.

**Trace: Redis failover loses a lock (no pause needed).**

```text
t=0    A: SET lock NX PX 10000 on primary -> OK (not yet replicated)
t=1ms  primary crashes; replica promoted, it has no 'lock' key
t=2ms  B: SET lock NX PX 10000 on new primary -> OK
       A and B both believe they hold the lock; no GC pause involved
```

The window is one replication delay (sub-millisecond to a few ms), so it is rare, but it happens exactly when the system is already unstable. Redis `WAIT` narrows it and does not close it.

**Trace: ZooKeeper with a zxid fence.**

```text
t=0   A creates /locks/seat/lock-0000000042 (czxid 9001), lowest -> holds lock
t=1   B creates lock-0000000043, watches 42
t=2   A's JVM freezes 20s; session timeout 10s -> ZK deletes lock-...42
t=12  B's watch fires, B holds lock with token 43, writes storage (max_token=43)
t=22  A thaws, still thinks it holds the lock, writes with token 42 -> rejected
```

**Contention arithmetic.** With 1,000 workers contending for one lock and a naive "everyone watches the lock node" design, each release wakes 1,000 clients and 999 immediately go back to waiting: 1,000 notifications plus 1,000 reads per handoff. Predecessor-watching makes that 1 notification and 1 read per handoff, a 1,000x reduction.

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

RELEASE_LUA = """
if redis.call('GET', KEYS[1]) == ARGV[1] then return redis.call('DEL', KEYS[1]) else return 0 end
"""


def with_lock(redis, key, ttl_ms, fn):
    token = str(uuid.uuid4())
    if not redis.set(key, token, nx=True, px=ttl_ms):
        return None  # lock busy: caller retries with jitter or gives up
    try:
        return fn()
    finally:
        # compare-and-delete so we never remove a successor's lock
        redis.eval(RELEASE_LUA, 1, key, token)
```

A runnable simulation of the fencing protocol, reproducing the pause trace above with a logical clock:

```python
class Storage:
    """The resource: the final arbiter, remembers the highest token seen."""
    def __init__(self):
        self.max_token = 0
        self.value = None

    def write(self, token, value):
        if token < self.max_token:
            return False  # stale holder, reject
        self.max_token = token
        self.value = value
        return True


class LockService:
    """Grants a lock with a lease; each grant carries a larger token."""
    def __init__(self, ttl):
        self.ttl = ttl
        self.token = 0
        self.expires_at = 0

    def acquire(self, now):
        if now < self.expires_at:
            return None
        self.token += 1
        self.expires_at = now + self.ttl
        return self.token


def main():
    store = Storage()
    lock = LockService(ttl=10)
    a_token = lock.acquire(now=0)          # A holds token 1
    b_token = lock.acquire(now=10)         # A's lease lapsed during its pause
    assert (a_token, b_token) == (1, 2)
    assert store.write(b_token, "B") is True
    assert store.write(a_token, "A") is False  # A wakes at t=16 and is fenced
    assert store.value == "B"


if __name__ == "__main__":
    main()
```

```bash
# etcd: lease-backed lock; the printed key's revision is the fencing token
etcdctl lease grant 10                 # -> lease 694d7a...
etcdctl lock seat-12A --ttl=10         # blocks until acquired, prints key
etcdctl get --write-out=json <key>     # create_revision is monotonic cluster-wide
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
| Renewal thread starved | Lease expires although client is "alive" | Heartbeat runs in the same paused process | Treat renewal failure as lock loss and abort the work |
| Lock service outage | All writers blocked | Lock service is now on the critical path | Fail closed for correctness locks; size the ensemble (3 or 5); alert on session churn |
| Non-fenceable resource | Token issued but nothing checks it | Third-party API with no conditional write | Route writes through a service you own that checks the token, or use idempotent operations |

**What breaks first in practice:** the TTL-versus-pause mismatch. Teams size the TTL for the happy path, a GC pause or slow dependency exceeds it, and two writers proceed. The second most common failure is an unsafe release (no ownership check). Both disappear if the resource enforces a fencing token or a conditional update. A lock also adds a hop and a failure domain to every operation it guards, so a lock held across a network call to a slow dependency makes the dependency's latency your throughput limit: with a 100 ms critical section, one lock serves at most 10 operations per second, no matter how many workers you add.

## 6. Interview Angles

**[Easy] Why do we need a TTL on a distributed lock?**
To prevent deadlock: if the holder crashes, the lock would be held forever. The TTL (lease) makes it expire automatically so the system self-heals within the TTL. I would renew it with a watchdog while work is in progress, and still treat a failed renewal as lost ownership.
**Cross-questions to expect:** How do you pick the TTL? What if the work takes longer? How does renewal work?
**Trap:** Thinking the TTL alone makes the lock safe; it only handles crashes, not slow holders.

**[Medium] What is a fencing token and why is it necessary?**
A monotonically increasing number issued with each lock grant and sent with every write. It covers the case where a client pauses, its lease expires, a second client acquires, then the first wakes and writes. The resource rejects any token lower than the highest it has seen. In ZooKeeper that is the sequence number or zxid; in etcd it is the key revision.
**Cross-questions to expect:** Who generates the token? What if the resource can't check tokens? How does this relate to optimistic concurrency?
**Trap:** Saying the lock service can enforce it; only the resource can.

**[Hard] Is Redlock safe? When would you use it?**
It depends on bounded delays, pauses and clock drift, and it issues no monotonic token, so it is not safe for correctness locks. It is fine for efficiency locks where a rare duplicate is cheap. For correctness use ZooKeeper or etcd with fencing, or avoid the lock with a DB constraint. Antirez's counter is that you can check remaining validity before writing; the reply is that the pause can happen after the check, so only the resource-side token closes the gap.
**Cross-questions to expect:** Reproduce the Kleppmann pause scenario. What would antirez answer? What is the alternative with Postgres advisory locks?
**Trap:** Defending Redlock as "just use 5 nodes so it's safe"; node count does not fix process pauses.

**[Hard] How would you stop double-booking the last seat without a distributed lock?**
Use a conditional write: `UPDATE seats SET status='held' WHERE seat_id=? AND status='free'` and check the affected-row count, or a unique constraint on `(flight, seat)`. The database serializes the race. See [booking system](../../05-hld-problems/01-easy/booking-system.md).
**Cross-questions to expect:** What about holds that expire? Multi-seat bookings? Sharded inventory?
**Trap:** Reaching for a lock service when a single-row atomic update already provides correctness.

**[Medium] Design leader election for a singleton job scheduler so two schedulers never run the same job.**
Elect through ZooKeeper or etcd with an ephemeral node or lease, use the election revision as an epoch, and have job executions carry the epoch so workers or the job table reject a stale leader. Make jobs idempotent anyway, since a deposed leader may finish an in-flight dispatch.
**Cross-questions to expect:** What is the failover time? (Session timeout plus watch latency.) What if the leader is partitioned from ZK but not from workers? (Epoch check at workers.)
**Trap:** Believing that "only one leader at a time" holds from the leader's own point of view.

## 7. Takeaways & Connections

- Lease TTLs handle crashes; fencing tokens handle slow holders; you need both for correctness.
- Efficiency lock: Redis is fine. Correctness lock: consensus store plus fencing, or avoid the lock with a conditional write or partitioned ownership.
- Always release with compare-and-delete; never trust wall clocks for safety.
- Consensus background: [consensus algorithms](../../01-foundations/05-advanced-distributed-theory/02-consensus-algorithms.md), [ZooKeeper internals](../../04-advanced-topics/03-internals/10-zookeeper-internals.md), [Redis internals](../../04-advanced-topics/03-internals/04-redis-internals.md).
- Related: [message brokers](01-message-brokers.md), [retry and idempotency](../../09-patterns/02-architecture-and-scaling/03-retry-and-idempotency.md), [rate limiting](../02-performance/02-rate-limiting.md), [API design contracts](../05-composition/02-api-design-contracts.md) (idempotency keys and ETags are the HTTP-level cousins of fencing).
- Used in [Booking System](../../05-hld-problems/01-easy/booking-system.md), [Rate Limiter](../../05-hld-problems/01-easy/rate-limiter.md), [Payment System](../../05-hld-problems/03-hard/payment-system.md), [Distributed Job Scheduler](../../05-hld-problems/03-hard/distributed-job-scheduler.md).
