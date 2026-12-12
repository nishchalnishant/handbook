---
module: "System Design / Advanced Topics"
topic: "Distributed Toolkit"
subtopic: "Quorums, split-brain defenses, leases and fencing tokens, failure detection, Lamport and vector clocks, idempotency keys"
prerequisites: ["01-distributed-systems.md"]
difficulty: "intermediate"
tags: ["quorum", "split-brain", "fencing-token", "lease", "vector-clock", "lamport", "idempotency"]
status: "unread"
---

# Distributed Toolkit

```mermaid
flowchart TD
    A["Leader A (old, paused)"] -->|"write token=33"| R["Storage"]
    B["Leader B (new, elected)"] -->|"write token=34"| R
    R -->|"rejects token 33 < 34"| A
    R -->|"accepts token 34"| B
```

## 1. The Problem & Intuition

[Why Distribution Is Hard](01-distributed-systems.md) established that a node cannot tell a dead peer from a slow one, and that clocks cannot be trusted. Real systems still have to make decisions: which replica holds the latest write, who is the leader, whether two writes conflict, whether a retried request was already applied. Each question has a standard mechanism, and this lesson is that toolkit.

Take the failure that motivates most of it. Server A is the leader. A long GC pause freezes it for 20 seconds; followers time out and elect B. A wakes up, still believes it is leader, and writes to shared storage. Two leaders now write at once (split brain) and data corrupts. "Use an odd number of nodes" prevents two *elections* from succeeding but does not stop a deposed leader from acting on stale belief. Closing that gap requires quorums, leases, and fencing tokens working together.

## 2. First-Principles Mechanics

### Quorums

Waiting for all N replicas is accurate but one dead node freezes the system; waiting for one is fast but loses data if it fails. A **quorum** is a strict majority, `floor(N/2) + 1`. With N=5, quorum is 3: any two quorums overlap in at least one node, so two disjoint groups can never both make decisions, and the cluster tolerates 2 failures.

Leaderless stores (Dynamo, Cassandra) expose the dial directly with N replicas, W write acks, and R read acks:

```text
R + W > N   => read set and write set overlap in >= 1 up-to-date replica
```

| Config (N=3) | Behavior |
|---|---|
| W=3, R=1 | Fast reads; a single dead replica blocks writes |
| W=1, R=3 | Fast writes; slow, fragile reads |
| W=2, R=2 | Balanced default; tolerates 1 failure on both paths |
| R+W <= N | Low latency but stale reads possible (the freshness guarantee is dropped) |

Quorum overlap alone is not linearizability. Concurrent writes still need read-repair and conflict resolution, and sloppy quorum with hinted handoff trades freshness for availability.

### Odd node counts

A 4-node cluster split 2/2 leaves neither side with a majority, so it freezes; and 4 nodes tolerate no more failures than 3 (quorum 3 each). Odd counts (3, 5, 7) give the best failure tolerance per node: 3 tolerates 1, 5 tolerates 2, 7 tolerates 3. A split always leaves at most one majority side, which continues while the minority pauses.

### Split-brain defenses in production

- **Witness (tiebreaker) node:** a lightweight voter that holds no data, giving a two-site deployment a majority.
- **Leases:** leadership is granted for a bounded time (say 10 s) and must be renewed. If the leader cannot renew, it must stop acting when the lease expires. Leases substitute bounded time for unbounded waiting, and they assume clocks drift by less than the lease margin.
- **Fencing tokens:** every lease or lock grant carries a monotonically increasing number. The *resource* rejects any request with a token lower than the highest seen. This is what actually stops a paused zombie leader, because it does not rely on the zombie noticing it lost (see [Distributed Locks](../../02-building-blocks/04-coordination/02-distributed-locks.md)).
- **STONITH:** the survivor forcibly powers off the suspected-dead node before taking over.

### Failure detection

A timeout cannot separate a crashed node from a slow one, so every detector is a trade. Aggressive timeouts give fast failover and false positives (healthy but slow nodes evicted, causing flapping); conservative timeouts are stable but slow to react. **Phi-accrual detectors** (Cassandra, Akka) output a continuous suspicion level `phi = -log10(P(heartbeat still arrives))`, computed from the observed distribution of heartbeat gaps, and the application picks a threshold (Cassandra defaults to 8). A noisy network widens the distribution, so the same silence is treated as less suspicious.

At scale, all-to-all heartbeats cost O(N^2) messages. **SWIM** (used by Consul/Serf and Hashicorp memberlist) has each node probe one random peer per round and, if it gets no ack, ask k other nodes to probe indirectly before marking the peer suspect. This cuts the false positives caused by one bad link, keeps per-node load constant, and spreads membership changes by gossip in O(log N) rounds.

### Logical clocks

- **Lamport clock:** each node keeps a counter; increment on every local event, attach it to messages, and on receipt set `counter = max(local, received) + 1`. If A happened-before B then `L(A) < L(B)`, but the converse is false, so Lamport cannot tell concurrency from causality.
- **Vector clock:** one counter per node. Vector `V1` dominates `V2` if every entry is >= and at least one is greater. If neither dominates, the events are **concurrent**, which is a true conflict needing a merge (last-write-wins, app-level merge, or a CRDT). Dynamo uses this to detect sibling writes.

Use Lamport when you need *a* consistent total order; vector clocks when you must detect real conflicts. Vector clocks grow with the number of writers, so Dynamo-style stores prune them (Riak used dotted version vectors), and the managed DynamoDB service moved to last-write-wins; for wall-clock-flavoured ordering without TrueTime hardware, hybrid logical clocks are the usual choice (see [Why Distribution Is Hard](01-distributed-systems.md)). The theory of conflict resolution and CRDTs is in [Consistency and Conflicts](../../01-foundations/05-advanced-distributed-theory/01-consistency-and-conflicts.md), and you can run both clock types in the [CRDT and vector clock lab](../../labs/08_crdt_and_vector_clocks.py).

### Idempotency keys

Because delivery is at-least-once, an operation must be safe to repeat. The client attaches a unique key; the server records `key -> result` atomically with the effect and returns the stored result on replay. Full treatment, including key scoping, TTLs, and in-flight request handling, is in [Retry and Idempotency](../../09-patterns/02-architecture-and-scaling/03-retry-and-idempotency.md). "Exactly-once" in practice is this key mechanism plus a transactional sink: the effect and the dedupe record commit together, so a replay finds the record and skips. Agreement across nodes (leader election, replicated logs) is the job of [Consensus Algorithms](../../01-foundations/05-advanced-distributed-theory/02-consensus-algorithms.md).

## 3. Worked Numerical / Trace Example

### Quorum sizing for N=5

```text
quorum = floor(5/2) + 1 = 3
tolerated failures = 5 - 3 = 2
partition 3|2: majority side (3) keeps serving; minority side (2) pauses
partition 4-node 2|2: neither side has 3 of 4 -> total freeze
R=3, W=3: 3 + 3 = 6 > 5 -> every read intersects the latest write
R=2, W=2: 4 <= 5 -> a read can miss the newest write (stale)
```

### Vector clock trace (three nodes A, B, C)

```text
A writes x          A:[1,0,0]
B receives, writes  B:[1,1,0]   (dominates A's: causal successor)
C (never saw B) writes concurrently from A:[1,0,0] -> C:[1,0,1]
Compare B:[1,1,0] vs C:[1,0,1]: B has 1>0 in slot 2, C has 1>0 in slot 3.
Neither dominates -> CONCURRENT -> siblings kept, merge needed.
Lamport would have assigned numbers like 2 and 2 or 3 and 2 and implied an order that does not exist.
```

### Fencing in action

```text
t=0   A holds lock, token=33
t=5   A hits a 20 s GC pause; lease expires
t=15  B acquires lock, token=34, writes to storage (highest seen = 34)
t=25  A wakes, still thinks it holds the lock, writes with token=33
      storage: 33 < 34 -> REJECT. Corruption avoided.
```

## 4. Minimal Code / Config / Execution Pattern

Lamport and vector clocks, plus a fenced resource:

```python
class Lamport:
    def __init__(self):
        self.t = 0

    def tick(self):
        self.t += 1
        return self.t

    def receive(self, remote_t):
        self.t = max(self.t, remote_t) + 1
        return self.t


def compare(v1, v2):
    """Return 'before', 'after', 'equal', or 'concurrent' for equal-length vectors."""
    le = all(a <= b for a, b in zip(v1, v2))
    ge = all(a >= b for a, b in zip(v1, v2))
    if le and ge:
        return "equal"
    if le:
        return "before"
    if ge:
        return "after"
    return "concurrent"


class FencedStore:
    def __init__(self):
        self.max_token = 0
        self.data = {}

    def write(self, token, key, value):
        if token < self.max_token:
            raise PermissionError(f"stale token {token} < {self.max_token}")
        self.max_token = token
        self.data[key] = value


assert compare([1, 1, 0], [1, 0, 1]) == "concurrent"
assert compare([1, 0, 0], [1, 1, 0]) == "before"
```

The idempotency record in SQL (the unique constraint is the dedupe mechanism):

```sql
CREATE TABLE idempotency_keys (
    key         TEXT PRIMARY KEY,
    request_hash TEXT NOT NULL,
    response    JSONB,
    created_at  TIMESTAMPTZ NOT NULL DEFAULT now()
);
-- In the same transaction as the effect:
-- INSERT INTO idempotency_keys(key, request_hash) VALUES ($1, $2) ON CONFLICT DO NOTHING;
-- If 0 rows inserted, a prior attempt exists: return its stored response.
```

## 5. Failure Modes, Tradeoffs & Reality

| Failure Mode | Symptom | Root Cause | Fix |
|---|---|---|---|
| Split brain | Two leaders accept writes, data diverges | Partition with no majority rule; or deposed leader unaware | Quorum elections, leases, fencing tokens, STONITH |
| Zombie leader writes | Corrupt data after GC pause | Leader acts on expired lease | Resource-side fencing (reject stale tokens) |
| Flapping membership | Healthy node repeatedly evicted | Failure-detector timeout too aggressive | Longer timeouts or phi-accrual detector |
| Stale quorum reads | Read misses recent write | `R + W <= N`, or sloppy quorum | Raise R/W, use read-repair |
| Silent lost update | One concurrent write overwrites another | Last-write-wins with skewed clocks | Vector clocks, CRDTs, or app merge |
| Double effect | Repeated charge or email | Retry without idempotency key | Key plus atomic key-and-effect commit |

**What breaks first in practice:** leases and timeouts. Teams tune them against average latency, then a GC pause, VM migration, or noisy neighbour exceeds the margin and a "dead" leader returns. Systems without fencing fail silently here; systems with fencing fail loudly and safely.

## 6. Interview Angles

**[Easy] What is a quorum and why use odd cluster sizes?**
The minimum number of nodes, `floor(N/2)+1`, that must agree. It lets the cluster tolerate a minority of failures. Odd sizes avoid ties: a 2/2 split of 4 nodes freezes, and 4 tolerate no more failures than 3.

**Cross-questions to expect:** How many failures does a 7-node cluster tolerate? (3.) What happens to the minority side of a partition? (It pauses or serves stale reads, per CP/AP choice.)

**Trap:** Believing more nodes always means better write performance; quorum writes get slower with N.

**[Medium] With N=3, which R and W give consistent reads, and is that enough for strong consistency?**
Any `R + W > 3`, for example W=2, R=2, so read and write sets overlap on a fresh replica. It is not enough for linearizability: concurrent writes can diverge, so read-repair and conflict resolution are required, and sloppy quorums weaken the guarantee further.

**Cross-questions to expect:** What do you give up with W=1, R=1? (Freshness.) How do you detect conflicting siblings? (Vector clocks.)

**Trap:** Equating "quorum" with "linearizable".

**[Hard] The old leader kept writing after a GC pause even though a new one was elected. How do you prevent corruption?**
Fencing tokens: each lock or lease grant carries a monotonically increasing token, and the protected resource rejects any request whose token is lower than the highest it has seen. The zombie's write with token 33 is refused after token 34 was accepted. Leases bound how long a leader may act but cannot stop a paused process, so enforcement must live at the resource.

**Cross-questions to expect:** Why not just use a bigger timeout? (A pause can exceed any bound.) Does Redis-based locking give fencing? (Not by itself; the lock service must issue monotonic tokens and the resource must check them.)

**Trap:** Answering "use an odd number of nodes"; that addresses elections, not a stale leader acting after losing one.

## 7. Takeaways & Connections

- Quorum overlap (`R + W > N`, or majority) is the basic way to get agreement without waiting for everyone.
- Leases bound time; fencing tokens enforce safety at the resource; together they neutralize zombie leaders.
- Failure detectors always trade false positives against detection speed.
- Lamport clocks give order; vector clocks give concurrency detection.
- Idempotency keys turn at-least-once delivery into effectively-once processing.
- Back: [Why Distribution Is Hard](01-distributed-systems.md). Related: [Consensus Algorithms](../../01-foundations/05-advanced-distributed-theory/02-consensus-algorithms.md), [Distributed Locks](../../02-building-blocks/04-coordination/02-distributed-locks.md), [Retry and Idempotency](../../09-patterns/02-architecture-and-scaling/03-retry-and-idempotency.md), [Event-Driven Architecture](04-event-driven-architecture.md).
