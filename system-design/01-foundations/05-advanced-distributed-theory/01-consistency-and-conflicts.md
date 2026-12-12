---
module: "System Design / Foundations"
topic: "Consistency Models and Conflict Resolution"
subtopic: "Consistency ladder, linearizability vs serializability, LWW, vector clocks, CRDTs, split-brain, PACELC"
prerequisites: ["../01-system-design-basics/01-fundamentals.md"]
difficulty: "advanced"
tags: ["consistency", "linearizability", "causal", "crdt", "vector-clocks", "quorum", "pacelc"]
status: "unread"
---

# Consistency Models and Conflict Resolution

```mermaid
flowchart LR
    L["Linearizable"] --> S["Sequential"] --> C["Causal"] --> M["Monotonic reads / Read-your-writes"] --> E["Eventual"]
```

## 1. The Problem & Intuition

A user posts a comment, refreshes, and the comment is gone. Another user sees a reply to a question they cannot see. Two data centers accept different values for the same shopping cart. All three are the same underlying fact: data lives on several replicas, updates take time to travel, and a read can hit a replica that has not heard yet. "Strong consistency" is not a precise term; interviewers expect you to name the exact guarantee (linearizable, serializable, causal, read-your-writes) and justify its cost. Stronger models are easier to reason about but cost latency and availability; weaker models are fast but push complexity into the application. When replicas also accept concurrent writes, you additionally need a rule for resolving conflicts. This lesson climbs the ladder, then covers conflict resolution, and ends with the quorum rule that stops split-brain (the machinery behind it is in [consensus algorithms](02-consensus-algorithms.md)).

## 2. First-Principles Mechanics

### The consistency ladder (strongest to weakest)

- **Linearizable.** Every operation appears to take effect instantaneously at some point between its invocation and response, respecting real time: if write W completes before read R starts, R sees W. No stale reads ever. Cost: coordination (a consensus round or synchronous quorum) on every write, at least one quorum round trip, and unavailability on the minority side of a partition (CP). Used for leader election, locks, ledger balances, scarce inventory. Implemented by Raft systems (etcd, ZooKeeper), Spanner (TrueTime plus 2PC), single-leader DBs with synchronous replication.
- **Sequential.** All operations appear in one total order and each process's operations appear in program order, but that order need not match real time, so completion may lag in the order.
- **Causal.** If A happened-before B, every process sees A before B; concurrent events may appear in any order. Alice asks "lunch?", Bob replies "sure": nobody sees the reply without the question. Implemented with vector clocks. Used by collaborative tools, comment threads, MongoDB causal sessions.
- **Read-your-writes (RYW).** After you write, your own reads reflect it, even if others still see the old value. Achieved by reading from the primary for a window after a write, or by attaching a write token (LSN/version) that replicas must have reached before serving.
- **Monotonic reads.** Once you read version V you never see an older one; prevents a post disappearing on refresh. Achieved by pinning a user to one replica (sticky session or consistent hashing on user id).
- **Session guarantees (Terry et al.).** The four client-centric promises are read-your-writes, monotonic reads, monotonic writes (your writes apply in the order you issued them) and writes-follow-reads (a write is ordered after the reads that informed it). Together they give causal consistency for one session, and they are what users actually perceive.
- **Eventual.** Replicas with no new writes converge eventually; no bound on when, stale reads indefinitely. Fast and available (AP). Used for DNS, CDN invalidation, view and like counts.

### Linearizability vs serializability

| Property | Linearizability | Serializability |
|---|---|---|
| Scope | Single object, single operation | Multi-object transactions |
| Time ordering | Respects real-time order | Only requires equivalence to some serial order |
| Origin | Distributed-systems theory | Database ACID theory |
| Typical enforcement | Consensus (Raft/Paxos) | 2PL, MVCC with SSI, OCC |

**Strict serializability** is both: serializable transactions whose order respects real time (Spanner). A merely serializable database may serve a read from a snapshot before your transaction started, as long as the result matches some serial order; a linearizable system may not.

### Conflict resolution when replicas accept concurrent writes

- **Last Write Wins (LWW).** Highest timestamp wins, the other write is silently discarded. Simple, but physical clocks drift: a writer whose clock is 5 ms fast can overwrite a causally newer write. Data loss is silent. Acceptable for low-stakes fields (current avatar URL). Cassandra uses LWW by default, which surprises people expecting stronger semantics.
- **Vector clocks.** Each write carries `{node: counter}`. V1 dominates V2 if every counter in V1 is at least that in V2; then V1 is newer and no conflict exists. If neither dominates they are concurrent and surface as siblings for the application to merge. Example: write at A `{A:1,B:0}` sets email to old, write at B `{A:0,B:1}` sets new; neither dominates, so the app must merge. Amazon Dynamo returned both cart versions and let the client union them.
- **Application-level merge.** Domain logic: operational transforms in collaborative editors, three-way merge in Git.
- **CRDTs.** Data types whose merge is commutative, associative and idempotent (a join in a semilattice), so replicas converge in any order without coordination.

| CRDT | Example use | Merge rule |
|---|---|---|
| G-Counter | Grow-only view count | Per-node `max` |
| PN-Counter | Likes (up and down) | Two G-Counters, increments and decrements |
| LWW-Register | A field | Higher timestamp wins |
| OR-Set | Shopping cart | Add with unique tag; remove tombstones observed tags; union |

### Clocks: physical, logical and hybrid

Ordering needs a clock you can trust. **Lamport clocks** keep one counter per node, increment it on each event and set it to `max(local, received) + 1` on receipt; if A happened before B then `L(A) < L(B)`, but the converse does not hold, so they cannot detect concurrency (vector clocks can). **Hybrid logical clocks** pair a physical timestamp with a logical counter so values stay close to wall time yet respect causality; CockroachDB and MongoDB use them. **TrueTime** in Spanner exposes the clock error as an interval `[earliest, latest]` (a few ms, from GPS and atomic clocks), and a transaction waits out the uncertainty before committing, which is how it gets external consistency without a single sequencer.

Snapshot isolation and write skew, the single-node cousins of these anomalies, are covered in [Databases](../03-database-foundations/01-databases.md).

CRDTs suit Figma/Notion-style editing, offline-first apps, geo-distributed counters (Redis Enterprise active-active). Limit: they cannot express cross-item invariants ("cannot remove an item already shipped"); use a serializable transaction for those.

### Split-brain, quorum and fencing

A partition leaves two sides each thinking they lead, and each accepts writes the other never sees. Require acknowledgement from a majority `floor(N/2)+1` of an odd-sized cluster: only the majority side can write, the minority refuses. A cluster of 5 split into {A,B,C} and {D,E}: the first has 3 of 5 and continues, the second stops. Even then a slow ex-leader may still send writes, so storage uses **fencing tokens**: a monotonically increasing number issued by the lock or election service; storage rejects any write whose token is lower than the highest seen ([distributed locks](../../02-building-blocks/04-coordination/02-distributed-locks.md)).

For tunable quorum stores (Dynamo-style), reads and writes with `R + W > N` force overlap between read and write sets, giving read-your-latest-write only if no sloppy quorums or concurrent writes intervene.

### PACELC

CAP only speaks about partitions, which are rare. PACELC adds the daily trade-off: if **P**artition, choose **A** or **C**; **E**lse, choose **L**atency or **C**onsistency.

| System | Partition | Normal operation | Class |
|---|---|---|---|
| DynamoDB (default), Cassandra | A | L | PA/EL |
| Spanner, HBase | C | C | PC/EC |
| MySQL with synchronous replica | C | C | PC/EC |

### Choosing a model

| Use case | Model | Why |
|---|---|---|
| Bank balance, ticket inventory | Linearizable | Silent loss unacceptable |
| Profile update | Read-your-writes | User must see own change |
| Comment threads | Causal | Replies after parents |
| Shopping cart (offline) | CRDT (OR-Set) | Merge without coordination |
| Like/view counts | Eventual | Speed over accuracy |
| Lock / leader election | Linearizable | Single agreed value |
| Feed | Monotonic reads | No disappearing posts |

## 3. Worked Numerical / Trace Example

### Quorum arithmetic for a Dynamo-style store, N=3

| Config | R | W | R+W>N? | Behavior |
|---|---|---|---|---|
| Strong-ish | 2 | 2 | 4 > 3 yes | Read set always overlaps latest acked write |
| Fast writes | 1 | 3 | yes | Fast reads, writes fail if any replica down |
| Fast reads/writes | 1 | 1 | 2 > 3 no | Stale reads possible (eventual) |

Latency intuition: with replica latencies 2, 5 and 40 ms (the third cross-region), W=2 completes in 5 ms (second-fastest), W=3 in 40 ms.

### Trace: vector clocks

1. Client writes cart `{milk}` at node A: clock `{A:1}`.
2. Replicated to B. Partition occurs.
3. At A, user adds eggs: `{A:2}` content `{milk, eggs}`. At B, another device adds bread: `{A:1, B:1}` content `{milk, bread}`.
4. Heal: `{A:2}` vs `{A:1,B:1}`: A's B-counter is 0 < 1 and B's A-counter is 1 < 2, so neither dominates. Concurrent siblings.
5. Application unions: `{milk, eggs, bread}` with clock `{A:2,B:1}`, which dominates both. With LWW instead, one item would silently vanish.

### Trace: LWW clock-skew loss

Node X (clock +5 ms fast) writes `email=old` at real time t=100 and stamps 105. Node Y (accurate) writes `email=new` at real time t=102, stamped 102. Merge picks 105: the causally later `new` is discarded.

## 4. Minimal Code / Config / Execution Pattern

```python
from collections import defaultdict

def dominates(a: dict, b: dict) -> bool:
    keys = set(a) | set(b)
    return all(a.get(k, 0) >= b.get(k, 0) for k in keys)

def compare(a: dict, b: dict) -> str:
    if a == b: return "equal"
    if dominates(a, b): return "a_newer"
    if dominates(b, a): return "b_newer"
    return "concurrent"

class GCounter:
    def __init__(self, node: str):
        self.node, self.counts = node, defaultdict(int)
    def incr(self, n: int = 1):
        self.counts[self.node] += n
    def value(self) -> int:
        return sum(self.counts.values())
    def merge(self, other: "GCounter"):
        for k, v in other.counts.items():
            self.counts[k] = max(self.counts[k], v)

class ORSet:
    def __init__(self):
        self.adds, self.removes = set(), set()   # (element, unique_tag)
    def add(self, e, tag): self.adds.add((e, tag))
    def remove(self, e):
        self.removes |= {p for p in self.adds if p[0] == e}
    def elements(self):
        return {e for e, t in self.adds - self.removes}
    def merge(self, o):
        self.adds |= o.adds; self.removes |= o.removes
```

Read-your-writes via a version token (conceptual HTTP contract):

```text
PUT /profile            -> 200, header: X-Write-Token: lsn=0/3A1F0C8
GET /profile            header: X-Min-Token: lsn=0/3A1F0C8
  replica serves only if applied_lsn >= token, else proxies to primary
```

## 5. Failure Modes, Tradeoffs & Reality

| Failure Mode | Symptom | Root Cause | Fix |
|---|---|---|---|
| Silent overwrite (LWW) | Newer update vanishes | Clock skew picks wrong "latest" | Conditional writes, vector clocks, logical timestamps, avoid concurrent writes per key |
| Stale read after write | Own comment missing | Read hits lagging replica | RYW via primary-after-write window or LSN token |
| Disappearing data on refresh | Item shows, then not | Reads bounce between replicas | Sticky replica / monotonic reads |
| Reply before question | Causality violation | Eventual consistency across partitions | Causal consistency, dependency tracking |
| Split-brain | Divergent writes after partition | Both sides keep accepting writes | Majority quorum, fencing tokens |
| Zombie leader write | Old lock holder corrupts data | GC pause or partition, lock expired | Fencing tokens checked by storage |
| Sibling explosion | Reads return many versions | Vector-clock conflicts never merged | Merge on read and write back; prefer CRDTs |
| Over-strong consistency | High tail latency, cross-region writes 100+ ms | Linearizable everywhere | Reserve strong models for money, locks, scarce inventory |

**What breaks first in practice** is read-your-writes: replication lag of tens to hundreds of milliseconds is enough for a user to see their own change missing, and it generates the most support tickets. Second is trusting wall-clock timestamps for conflict resolution.

## 6. Interview Angles

**[Easy] Difference between linearizability and serializability?**
Linearizability concerns a single object and requires operations to respect real-time order: a completed write is visible to every later read. Serializability concerns multi-object transactions and only requires the outcome to equal some serial order, without regard to wall time. Strict serializability combines both and is what Spanner offers.

**Cross-questions to expect:** Which one does CAP's "C" mean? (Linearizability.) Can a serializable DB serve stale reads? (Yes, from an older snapshot.)

**Trap:** Treating "ACID consistency" and CAP consistency as the same thing.

**[Medium] A user posts a comment and refreshes; sometimes it is missing. What is violated and how do you fix it?**
Read-your-writes. Route that user's reads to the primary for a short window after a write (session cookie or timestamp), or attach a write token (LSN) and have replicas serve only once they have applied it, otherwise proxy to the primary. Also pin sessions to a replica to keep reads monotonic.

**Cross-questions to expect:** What about multi-device users? (Token must be per user, not per session.) What does it cost? (Extra primary load.)

**Trap:** Proposing synchronous replication to all replicas for everything, which destroys availability and latency.

**[Hard] CRDT vs serializable transaction, and what is wrong with LWW in Cassandra?**
CRDTs fit when merge semantics are well defined (counters, sets), updates are geo-distributed or offline, and coordination latency is unacceptable; replicas converge without coordination. Serializable transactions are needed for multi-key invariants a merge function cannot express. LWW silently discards the causally newer write when node clocks skew, so for critical data use lightweight transactions (`IF` conditions), logical clocks, or schema that avoids concurrent writes to one key.

**Cross-questions to expect:** How does an OR-Set handle add-then-remove concurrently? (Remove only tombstones observed tags, so a concurrent add survives.) Explain PACELC and why it beats CAP. (Captures the constant latency-vs-consistency trade-off, not just rare partitions.)

**Trap:** Claiming CRDTs give you strong consistency; they give strong eventual consistency.

## 7. Takeaways & Connections

- Name the exact model; pay for linearizability only where wrong answers cost money.
- RYW and monotonic reads solve most user-visible anomalies cheaply with sticky routing or version tokens.
- Prefer logical clocks, vector clocks or CRDTs to wall-clock LWW for anything that matters.
- Majority quorums plus fencing tokens prevent split-brain; the protocols are in [consensus algorithms](02-consensus-algorithms.md).
- PACELC is the everyday lens: latency vs consistency when nothing is broken.
- Runnable companion: the [CRDT and vector clock lab](../../labs/08_crdt_and_vector_clocks.py).

Related: [Change data capture](03-change-data-capture.md), [Distributed locks](../../02-building-blocks/04-coordination/02-distributed-locks.md), [Key-value store](../../05-hld-problems/01-easy/key-value-store.md), [WhatsApp](../../05-hld-problems/02-medium/whatsapp.md), [Chat system](../../05-hld-problems/03-hard/chat-system.md), [Distributed cache](../../05-hld-problems/03-hard/distributed-cache.md), [Distributed message queue](../../05-hld-problems/03-hard/distributed-message-queue.md), [Dropbox sync](../../05-hld-problems/03-hard/dropbox-sync.md), [Google Drive](../../05-hld-problems/03-hard/google-drive.md).
