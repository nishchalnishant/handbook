---
module: "System Design / Advanced Topics"
topic: "Why Distribution Is Hard"
subtopic: "Eight fallacies, partial failure, unreliable clocks, impossibility results, CAP and PACELC, the consistency ladder"
prerequisites: ["../../01-foundations/05-advanced-distributed-theory/01-consistency-and-conflicts.md"]
difficulty: "intermediate"
tags: ["distributed-systems", "cap", "pacelc", "fallacies", "consistency", "clocks"]
status: "unread"
---

# Why Distribution Is Hard

```mermaid
flowchart LR
    C["Client"] -->|"request"| S["Server"]
    S -->|"1. processed, reply lost"| X["Timeout at client"]
    S -->|"2. request lost"| X
    S -->|"3. server crashed mid-way"| X
    X --> Q["Outcome UNKNOWN: three different worlds look identical"]
```

## 1. The Problem & Intuition

On one machine, a function call either returns or throws. Components share memory and one clock, and when the process dies everything dies together. Split the same program across 100 machines and none of those guarantees survive. A call can succeed on the far side while its reply is lost. One node can be slow while its neighbour is dead. Two nodes can disagree about what time it is, and about who the leader is.

The defining difficulty is **partial failure**: some parts of the system fail while others keep running, and from the outside you often cannot tell which. Silence from a peer has at least three explanations (request lost, peer crashed, reply lost), and the correct recovery differs for each. Everything in this lesson, from the fallacies to CAP, is a consequence of that one fact. Distribution buys capacity, fault isolation, and geographic latency, and in exchange you must design for failure at every step.

This lesson is the "why". The mechanisms used to cope (quorums, leases, fencing tokens, logical clocks, idempotency keys) live in [Distributed Toolkit](02-distributed-concepts.md). Consensus itself is in [Consensus Algorithms](../../01-foundations/05-advanced-distributed-theory/02-consensus-algorithms.md).

## 2. First-Principles Mechanics

### The eight fallacies

Peter Deutsch's list (Sun Microsystems) is the checklist of assumptions that make first-draft distributed code brittle.

| Fallacy | Reality | Design consequence |
|---|---|---|
| The network is reliable | Cables are cut, routers crash, packets drop | Timeouts, retries, and idempotent operations |
| Latency is zero | Speed of light bounds cross-region calls | Batch calls, cache, co-locate chatty services |
| Bandwidth is infinite | Large payloads clog links | Compress, paginate, avoid shipping bulk data per request |
| The network is secure | Traffic can be observed or altered | TLS everywhere, mTLS between services |
| Topology doesn't change | Instances come and go, IPs change daily | Service discovery, no hard-coded addresses |
| There is one administrator | Many teams own different pieces | Versioned contracts, no "reboot everything" plans |
| Transport cost is zero | Cloud egress is billed per GB | Keep traffic in-zone, count egress in capacity plans |
| The network is homogeneous | Mixed OS, CPU architectures, protocol versions | Portable formats, backward-compatible schemas |

### Unreliable clocks

Wall-clock timestamps from different machines cannot be compared safely. Quartz drift, NTP corrections, and leap seconds mean one server can be seconds ahead of another, and a single machine's clock can jump backwards. Sorting events by timestamp therefore produces wrong orders. Three families of fixes exist:

- **Logical clocks** (Lamport, vector; see the [toolkit](02-distributed-concepts.md) and the runnable [CRDT and vector clock lab](../../labs/08_crdt_and_vector_clocks.py)) give up on real time and track only causality.
- **Hybrid logical clocks (HLC)**, used by CockroachDB and YugabyteDB, pair a physical timestamp with a small logical counter. The timestamp stays close to wall-clock time, so you can still ask "what did the table look like at 14:00", but if a message arrives from a node whose clock is ahead, the receiver takes `max(local, remote)` and bumps the counter, so causality is never violated even when NTP is off by tens of milliseconds.
- **Bounded-uncertainty clocks** such as Spanner's TrueTime (GPS plus atomic clocks) expose an interval `[earliest, latest]`, typically under 7 ms wide. Spanner assigns a commit timestamp at the top of the interval and then waits out the uncertainty (**commit wait**) before releasing locks, which is what makes its timestamps externally consistent.

Systems without such hardware, like Cassandra's last-write-wins, silently lose the "older" write when a skewed clock stamps it later. That is the practical cost of trusting wall clocks.

### Impossibility results that bound the design space

- **Two Generals:** over a lossy channel no finite exchange of messages guarantees both sides agree. This is the root reason exactly-once *delivery* is impossible. You get at-least-once plus idempotent consumers, or at-most-once.
- **FLP impossibility:** in a fully asynchronous network, no deterministic consensus protocol can guarantee both safety and liveness if even one node may crash, because a slow node is indistinguishable from a dead one. Real protocols (Raft, Paxos) keep safety always and obtain liveness through timeouts and randomized elections.
- **Failure detection is only ever a guess:** in an asynchronous system a perfect failure detector is impossible, so every detector (heartbeat timeout, phi-accrual, SWIM gossip; see the [toolkit](02-distributed-concepts.md)) is a tuned trade between false positives and detection time.
- **Byzantine faults:** all of the above assume nodes fail by stopping. Nodes that lie need BFT protocols, which are usually out of scope inside one trust domain, but name the distinction.

### CAP, stated precisely

A network **partition** is not optional: links fail (fallacy 1), so partition tolerance (P) is a given. CAP then says that *during a partition* a system must choose between:

- **Consistency (C):** every read sees the latest write (linearizability), so the minority side must refuse requests.
- **Availability (A):** every request to a live node gets a non-error answer, possibly stale.

A CP system (etcd, ZooKeeper, HBase, a bank ledger) returns errors or blocks on the minority side. An AP system (Cassandra, Dynamo, a social feed) keeps answering with possibly stale data and reconciles later. CAP says nothing about normal operation, which is the common case.

### PACELC completes the picture

**If Partition, choose A or C; Else, choose Latency or Consistency.** The Else branch applies to every request, not just outages. Strong consistency needs a quorum or leader round trip, so a perfectly healthy system still pays a latency tax for it.

| System | During partition | Normal operation | Class |
|---|---|---|---|
| Spanner, DynamoDB with consistent reads | Consistent | Consistent (higher latency) | PC/EC |
| Cassandra, Dynamo, Riak | Available | Low latency (tunable via `R+W>N`) | PA/EL |
| MongoDB (default primary reads) | Consistent | Consistent | PC/EC |

### The consistency ladder

"C or A" hides a spectrum, from strongest to weakest:

1. **Linearizable:** behaves as if one copy exists (Spanner, etcd, a Raft leader read).
2. **Sequential and causal:** if A caused B, everyone sees A first. Causal is the strongest model achievable while staying available.
3. **Session guarantees (read-your-writes, monotonic reads):** make eventual consistency tolerable for a single user.
4. **Eventual:** replicas converge when writes stop; conflicts are resolved by last-write-wins, version vectors, or CRDTs (see [Consistency and Conflicts](../../01-foundations/05-advanced-distributed-theory/01-consistency-and-conflicts.md) and [Global Distribution](../../03-scaling/04-global-distribution.md)).

A system offering causal plus read-your-writes feels far stronger than raw eventual, which is why "eventually consistent" is not one thing.

## 3. Worked Numerical / Trace Example

### Availability multiplies down the call chain

A request traverses 5 services in series, each at 99.9% availability. Assuming independent failures:

```text
A_total = 0.999^5 = 0.99501
downtime fraction = 1 - 0.99501 = 0.00499 (about 0.5%)
per year = 0.00499 * 8760 h = about 43.7 hours
single service: 0.001 * 8760 h = 8.76 hours
```

Five "three nines" services in series give barely two and a half nines. This is why synchronous fan-out chains erode availability, and why timeouts, fallbacks, and async decoupling matter.

### Latency floor

New York to Tokyo is roughly 10,800 km. Light in fibre travels at about 200,000 km/s (two thirds of c):

```text
one-way = 10,800 / 200,000 = 0.054 s = 54 ms
round trip = about 108 ms, before any routing or queuing
```

A strongly consistent write replicated synchronously across those regions cannot complete faster than ~108 ms. That is the PACELC "else" tax in concrete form.

### The unknown-outcome trace

```text
t=0     Client sends POST /charge (amount=5998)
t=0.01  Server commits charge, begins reply
t=0.02  Reply packet dropped
t=2.00  Client times out. State of the world: charge DID happen.
        Client cannot distinguish this from: request never arrived, or server crashed before commit.
        Blind retry => customer charged twice.
        Safe path: retry with the same idempotency key so the server returns the original result.
```

## 4. Minimal Code / Config / Execution Pattern

A client that models the third outcome explicitly instead of collapsing it into "failed":

```python
import enum
import time
import uuid


class Outcome(enum.Enum):
    COMMITTED = "committed"
    REJECTED = "rejected"      # definitively not applied
    UNKNOWN = "unknown"        # timeout: may or may not have applied


class Timeout(Exception):
    pass


def charge(send, amount_cents, attempts=3, deadline_s=2.0):
    """send(payload, timeout) -> dict or raises Timeout. Same key on every retry."""
    key = str(uuid.uuid4())
    payload = {"amount_cents": amount_cents, "idempotency_key": key}
    start = time.monotonic()           # monotonic: immune to wall-clock jumps
    for attempt in range(attempts):
        remaining = deadline_s - (time.monotonic() - start)
        if remaining <= 0:
            break
        try:
            reply = send(payload, timeout=remaining)
            return Outcome.COMMITTED if reply["ok"] else Outcome.REJECTED
        except Timeout:
            time.sleep(min(0.05 * 2 ** attempt, 0.5))   # backoff between retries
    return Outcome.UNKNOWN             # caller must reconcile, never assume failure
```

Two details carry the lesson: durations are measured with a monotonic clock, and the same key is reused so retries are safe (the server-side half is in [Retry and Idempotency](../../09-patterns/02-architecture-and-scaling/03-retry-and-idempotency.md)).

## 5. Failure Modes, Tradeoffs & Reality

| Failure Mode | Symptom | Root Cause | Fix |
|---|---|---|---|
| Duplicate side effects | Customer charged twice | Blind retry after timeout (reply lost) | Idempotency keys, at-least-once plus idempotent consumers |
| Wrong event order | Comment A shown after reply to A | Ordering by wall-clock timestamps across machines | Logical or vector clocks, per-key ordering in a log |
| Stale reads after write | User does not see own post | Replica lag with no session guarantee | Read-your-writes routing, sticky reads, read from leader |
| Cascading outage | One slow dependency freezes callers | Unbounded waits, retries amplifying load | Deadlines, circuit breakers, bulkheads |
| Availability erosion | Overall SLO below any single component | Serial dependency chain multiplies failures | Reduce synchronous depth, add fallbacks, async hand-offs |
| Cross-region slowness | Writes 100+ ms | Synchronous strong consistency over distance | Region-local writes, relaxed consistency for non-critical data |

**What breaks first in practice:** not the exotic theory but the timeout. A missing or too-generous timeout turns one slow node into exhausted thread pools upstream, and a naive retry on top of it doubles the load on the struggling dependency. Next comes the stale read that a user notices on their own data, because nobody specified a session guarantee.

## 6. Interview Angles

**[Easy] What is a distributed system, and name a few fallacies.**
A set of independent computers that coordinate by message passing and appear to users as one system. Fallacies include: the network is reliable, latency is zero, bandwidth is infinite, the network is secure, topology is static. Each assumption maps to a mitigation (retries and idempotency, caching, compression, TLS, service discovery).

**Cross-questions to expect:** Which fallacy causes the most production incidents? (Network reliability, via missing timeouts.) How do you test for them? (Fault injection, see [Chaos Engineering](../02-system-reliability/02-chaos-engineering.md).)

**Trap:** Reciting the list without tying each to a design response.

**[Medium] Explain CAP and why PACELC is more useful.**
During a partition a system must choose consistency or availability, since P is unavoidable. PACELC adds the normal-operation trade between latency and consistency, which applies to every request. Banking ledgers pick CP; feeds and carts pick AP; Cassandra with `R+W>N` quorums sits on a tunable dial.

**Cross-questions to expect:** Is "pick two of three" accurate? (No, P is not optional.) Where does Spanner sit? (PC/EC, using TrueTime to bound the latency cost.)

**Trap:** Saying "CA systems" exist for a distributed database.

**[Hard] Can you guarantee a message is processed exactly once? Why can't nodes just wait for agreement?**
Delivery cannot be exactly once (Two Generals): the sender cannot tell a lost request from a lost acknowledgement. Systems offering "exactly-once" mean at-least-once delivery plus idempotent or transactional processing. Waiting forever fails because of FLP: in an asynchronous network a slow node looks dead, so deterministic consensus cannot guarantee both safety and progress; real systems use timeouts and randomization.

**Cross-questions to expect:** How does Kafka's exactly-once work? (Idempotent producer plus transactions plus offset commits in the same transaction.) What does the sink need? (Transactional or idempotent writes.)

**Trap:** Claiming an exactly-once broker removes the need for idempotent consumers on non-Kafka side effects such as emails.

## 7. Takeaways & Connections

- Partial failure and unknowable outcomes are the root cause; the fallacies are symptoms.
- Timeouts, retries, and idempotency form the minimum viable discipline; never treat a timeout as a definite failure.
- Do not order by wall-clock time; use logical clocks or bounded-uncertainty clocks.
- CAP is a statement about partitions; PACELC adds the everyday latency versus consistency price.
- Next: [Distributed Toolkit](02-distributed-concepts.md) for the mechanisms, [Consensus Algorithms](../../01-foundations/05-advanced-distributed-theory/02-consensus-algorithms.md), [Retry and Idempotency](../../09-patterns/02-architecture-and-scaling/03-retry-and-idempotency.md), [Saga](../../09-patterns/01-data-consistency/03-saga-pattern.md), [Two-Phase Commit](../../09-patterns/01-data-consistency/02-two-phase-commit.md), [Microservices](03-microservices.md).
