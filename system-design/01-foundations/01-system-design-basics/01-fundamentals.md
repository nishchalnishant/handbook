---
module: "System Design / Foundations"
topic: "System Design: The Mental Model"
subtopic: "Scalability, availability math, consistency (CAP/PACELC), tail latency, the eight building blocks, latency numbers"
prerequisites: []
difficulty: "beginner"
tags: ["system-design", "foundations", "scalability", "availability", "cap-theorem", "pacelc", "tail-latency"]
status: "unread"
---

# System Design: The Mental Model

```mermaid
flowchart LR
    U["Users"] -->|"HTTPS"| LB["Load Balancer"]
    LB --> S1["App Server 1"]
    LB --> S2["App Server 2"]
    S1 --> C["Cache (RAM)"]
    S2 --> C
    C -->|"miss"| DB["Database (Disk)"]
    S1 -->|"async work"| Q["Message Queue"]
    Q --> W["Workers"]
    W --> DB
```

## 1. The Problem & Intuition

Build a website for a local bakery and it runs happily on one machine for 100 users. Then a celebrity mentions it, and 10 million people load it in the same second. The site falls over, and the cause is not bad code. A CPU only executes so many instructions per second, a disk only serves so many reads per second, and a network card only moves so many bits per second. System design is the discipline of predicting which of those physical limits breaks first and spreading the work so that no single limit becomes a ceiling.

Every large system answers four questions, and each answer costs something.

**Scalability: can it grow?** One server handles 1,000 requests per second today and 10,000 tomorrow. *Vertical scaling* buys a bigger machine. It is simple because no code changes, but it has a hard ceiling (no single box runs all of Google) and a single point of failure. *Horizontal scaling* adds many ordinary machines behind a load balancer. It has no practical ceiling, but your software must now tolerate state living on different machines.

**Availability: is it online?** If your only server's power supply dies at 2 AM, the product is down until a human wakes up. The cure is to remove single points of failure: run redundant copies so that when one dies the others absorb its traffic.

**Consistency: does everyone see the same thing?** Update your balance on a replica in New York and read it a microsecond later from London. Either London waits for New York (strong consistency, safe but slower) or London answers with what it has (eventual consistency, fast but possibly stale). Fine for a "like" count, catastrophic for a bank balance.

**Performance: is it fast?** *Latency* is how long one request takes. *Throughput* is how many requests per second the system completes. On a highway, latency is the speed limit and throughput is the number of lanes. You can add lanes (throughput) without making any single car faster (latency), and many designs trade one for the other.

The mental model for the rest of the handbook: every large product (Netflix, Uber, Amazon) is a composition of the same building blocks, balanced against speed, availability and consistency.

| Block | Role | Where it is covered |
|---|---|---|
| Load balancer | Spreads requests across servers, removes dead ones | [Load balancers](../../02-building-blocks/01-networking/01-load-balancers.md) |
| Cache | Keeps hot data in RAM so the database is not hammered | [Caching layer](../../02-building-blocks/02-performance/01-caching-layer.md) |
| Database | Durable storage on disk | [Databases](../03-database-foundations/01-databases.md) |
| Message queue | Absorbs bursts, decouples producers from slow consumers | [Message brokers](../../02-building-blocks/04-coordination/01-message-brokers.md) |
| CDN | Serves static content from a server near the user | [CDN](../../02-building-blocks/01-networking/05-cdn.md) |
| Reverse proxy | TLS termination, compression, buffering in front of servers | [Reverse proxy](../../02-building-blocks/01-networking/02-reverse-proxy.md) |
| API gateway | Single front door: auth, routing, rate limits for many services | [API gateway](../../02-building-blocks/01-networking/03-api-gateway.md) |
| Service discovery | Phonebook so services find each other's current addresses | [Service discovery](../../02-building-blocks/01-networking/04-service-discovery.md) |

## 2. First-Principles Mechanics

### Availability is arithmetic on nines

Availability is the fraction of time the system serves correctly. Downtime per year is `(1 - A) x 8,766 hours` (using 365.25 days).

| SLA | Downtime / year | Downtime / month | Typical use |
|---|---|---|---|
| 99% (two nines) | 3.65 days | 7.2 hours | Internal tools |
| 99.9% (three nines) | 8.77 hours | 43.8 min | Standard SaaS |
| 99.99% (four nines) | 52.6 min | 4.38 min | Payments, e-commerce |
| 99.999% (five nines) | 5.26 min | 26.3 sec | Telecom, critical infrastructure |

Two composition rules matter more than the table:

- **Serial dependencies multiply.** If a request must pass through components with availabilities `a1, a2, a3`, the total is `a1 x a2 x a3`, which is worse than the weakest component. Every hop in the critical path costs nines.
- **Independent redundancy uses the complement.** With two replicas each available with probability `a`, the system is down only if both are: `1 - (1 - a)^2`. Redundancy is how you buy back the nines that serial dependencies spend.

The practical instinct: count the components in the critical path, then add redundancy or remove hops until the product clears the SLO.

### CAP, and why PACELC is the better frame

CAP says a distributed system that must tolerate network partitions (P) can guarantee only one of consistency (C, every read sees the latest write) or availability (A, every request gets a non-error response) while the partition lasts. Partitions are not optional on real networks, so the real choice is CP (refuse to answer rather than risk stale data) or AP (answer, possibly stale).

CAP only speaks about the rare partition. PACELC extends it to normal operation: **if** Partition, choose A or C; **Else**, choose Latency or Consistency. Waiting for replicas to agree costs round trips even when nothing is broken.

| System | PACELC | Reading |
|---|---|---|
| DynamoDB, Cassandra (default) | PA/EL | Gives up consistency during a partition and in normal operation to keep latency low |
| MongoDB | PA/EC | Available under partition, favors consistency when healthy |
| HBase, Bigtable, Spanner | PC/EC | Consistent always; pays latency (Spanner uses TrueTime plus Paxos) |
| PostgreSQL (single node) | PC/EC | Not partition tolerant by design; strong consistency |

"Cassandra is AP" is a mid-level answer. "Cassandra is PA/EL and the consistency level is a per-query knob (`ONE` versus `QUORUM`)" is a senior one. For the consistency spectrum and conflict handling see [Consistency and conflicts](../05-advanced-distributed-theory/01-consistency-and-conflicts.md).

### Latency numbers and why they dictate design

| Operation | Latency | Why |
|---|---|---|
| L1 cache reference | 0.5 ns | On-die SRAM |
| Branch mispredict | 5 ns | Pipeline flush |
| L2 cache reference | 7 ns | Still on-die |
| Mutex acquire and release | 25 ns | Uncontended |
| Main memory (RAM) | 100 ns | About 200x L1, so cache misses are expensive |
| Compress 1 KB (Snappy) | 3 us | CPU-bound |
| Send 1 KB over 1 Gbps | 10 us | Serialization delay |
| SSD random read | 150 us | About 1,000x slower than RAM |
| Read 1 MB sequentially from RAM | 250 us | Memory bandwidth |
| Round trip within a datacenter | 500 us | Switch hops |
| Read 1 MB sequentially from SSD | 1 ms | About 4x RAM |
| HDD seek | 10 ms | Mechanical head movement |
| Read 1 MB sequentially from HDD | 20 ms | Platter rotation |
| Round trip CA to Netherlands and back | 150 ms | Speed of light in fiber is the floor |

Scale it to human time: if an L1 hit took one second, an HDD seek would take roughly 230 days, and a cross-ocean round trip about nine years. Three cliffs follow: RAM is ~200x L1, SSD is ~1,000x RAM, and cross-region latency is bounded by physics, not by a slow server. Hence the standing advice: keep hot data in memory, avoid random disk reads on the request path, and replicate data toward the user instead of crossing the planet per request. The full reference is [Numbers to know](../../08-reference/numbers-to-know.md).

### Tail latency is the real SLO

Averages hide the slow minority. p99 means 99% of requests are faster and 1% are slower; at 1M requests that is 10,000 slow ones. Worse, **fan-out amplifies the tail**: a page that makes `n` parallel backend calls, each with probability `p` of being slow, hits at least one slow call with probability `1 - (1 - p)^n`. At `n = 100` and `p = 0.01` that is about 63%, so the typical page load experiences your p99.

Mitigations: *hedged requests* (send the read to two replicas, take the first answer, cancel the other, for a few percent of extra load), *tied requests* (issue the second copy only after the p95 delay passes), and *deadline budgets* that return partial results rather than waiting on the slowest shard.

## 3. Worked Numerical / Trace Example

### A. Composite availability

A request passes a load balancer (99.99%), an app service (99.9%) and a database (99.95%) in series.

```text
A = 0.9999 x 0.999 x 0.9995
  = 0.9989001 x 0.9995
  = 0.99840...  ~ 99.84%
```

99.84% of a year is `0.0016 x 8,766 h` = about 14 hours of downtime, even though each component alone looks respectable. Now put the database behind two independent replicas with automatic failover, treating the pair as `1 - (1 - 0.9995)^2 = 0.99999975`:

```text
A = 0.9999 x 0.999 x 0.99999975
  = 0.9989001 x 0.99999975
  = 0.9988998  ~ 99.89%
```

Redundancy on the database lifted the system from 99.84% to 99.89%, and the app service (99.9%) is now the weakest link. The next dollar goes into a second app instance: `1 - 0.001^2 = 0.999999`, giving `0.9999 x 0.999999 x 0.99999975 ~ 99.99%`. The exercise shows you attack the lowest term first.

### B. Latency budget across regions

A client in Frankfurt calls an API in us-east (RTT 90 ms to 150 ms depending on route; use 150 ms). A naive design makes four sequential calls: authenticate, load profile, load feed, load ads.

```text
4 serial round trips x 150 ms = 600 ms before any compute
```

Fix 1: batch profile, feed and ads into one request: `2 x 150 = 300 ms`. Fix 2: serve from a regional edge or replica so each round trip is ~10 ms: `2 x 10 = 20 ms`. Latency is mostly round trips times distance, which is why batching and colocation beat faster CPUs.

### C. Tail amplification

A page fans out to 100 backends with a 1% slow-call rate each:

```text
P(at least one slow) = 1 - 0.99^100 = 1 - 0.366 = 0.634
```

If a slow call takes 1 s, 63% of page loads take at least a second even though 99% of individual calls are fast. Hedging the slowest 5% of calls with a second replica adds about 5% load and removes most of that tail.

### D. Back-of-envelope sizing

Estimation exists to find the first resource that breaks, so keep it to one significant digit and powers of ten. Take a photo-sharing app with 10 M daily active users, each viewing 50 photos and uploading 0.5 per day.

```text
Read QPS  = 10M x 50 / 86,400 s ~= 5,800 /s average   (use 10^5 s/day: 5,000)
Peak      = average x 2-3 (diurnal)               ~= 15,000 /s
Write QPS = 10M x 0.5 / 86,400                    ~= 58 /s
Storage   = 5M uploads/day x 2 MB x 365           ~= 3.6 PB/year
Egress    = 15,000 reads/s x 200 KB thumbnail     ~= 3 GB/s = 24 Gbps at peak
```

Read the result, not the arithmetic. Reads outnumber writes 100 to 1, so caching and a CDN carry the design. Writes at about 60/s are trivial for one database, but 3.6 PB a year forces object storage, and 24 Gbps of egress forces a CDN. Useful anchors: one day is about 10^5 seconds, 1 M requests per day is about 12 QPS, and 2^10 is about 10^3, so 2^30 bytes is about 1 GB. You can run the same exercise in the [capacity estimator lab](../../labs/07_capacity_estimator.py).

## 4. Minimal Code / Config / Execution Pattern

A small calculator for the two compositions you will do live in an interview:

```python
from functools import reduce

HOURS_PER_YEAR = 8766  # 365.25 * 24


def serial(*avail: float) -> float:
    """Availability of components that must all be up."""
    return reduce(lambda a, b: a * b, avail, 1.0)


def parallel(*avail: float) -> float:
    """Availability of independent redundant replicas (any one suffices)."""
    down = reduce(lambda a, b: a * (1 - b), avail, 1.0)
    return 1 - down


def downtime_hours(avail: float) -> float:
    return (1 - avail) * HOURS_PER_YEAR


def p_any_slow(p_slow: float, fanout: int) -> float:
    """Probability that at least one of `fanout` parallel calls is a tail call."""
    return 1 - (1 - p_slow) ** fanout


if __name__ == "__main__":
    lb, app, db = 0.9999, 0.999, 0.9995
    print(f"serial   : {serial(lb, app, db):.5f}")
    print(f"db x2    : {serial(lb, app, parallel(db, db)):.5f}")
    print(f"downtime : {downtime_hours(serial(lb, app, db)):.1f} h/yr")
    print(f"tail     : {p_any_slow(0.01, 100):.3f}")
```

A latency-friendly client call with a deadline budget and a hedge, in pseudo-code:

```text
send read to replica A
if no reply within p95 (e.g. 20 ms): send same read to replica B
take first reply, cancel the other
if total elapsed > deadline: return partial result
```

## 5. Failure Modes, Tradeoffs & Reality

| Failure Mode | Symptom | Root Cause | Fix |
|---|---|---|---|
| Single point of failure | Total outage when one box or AZ dies | One instance of a critical-path component | Redundant replicas across failure domains; remove hops |
| Serial dependency erosion | Availability below the SLO although each service "looks fine" | Product of component availabilities in the critical path | Add redundancy, fallbacks, or cut synchronous dependencies |
| Averages hide the tail | Mean latency 20 ms but users complain | p99 is seconds; fan-out amplifies it | Track p99/p99.9, hedged requests, deadlines, partial results |
| Wrong consistency choice | Stale balance or double spend; or an over-slow feed | Strong consistency where eventual suffices, or the reverse | Decide per data class; tune consistency per query |
| Premature horizontal scale | Complexity with no throughput gain | Scaling out a stateful, unpartitioned design | Scale vertically first; make state external before cloning |
| Cross-region chatter | 600 ms API despite fast servers | Serial round trips over 150 ms links | Batch, colocate, replicate toward users, CDN |

**What breaks first in practice:** rarely the CPU. It is usually the database (connection limits, random disk I/O) or a serial dependency whose p99 you never measured. Teams that look only at averages discover the tail when a fan-out page starts timing out. Design reviews should therefore ask two questions first: what is in the critical path, and what is the p99 of each hop?

## 6. Interview Angles

**[Easy] What is the difference between latency and throughput?**
Latency is the time one request takes; throughput is the number of requests completed per unit time. They are related but independent: adding servers raises throughput without improving single-request latency, and batching can raise throughput while worsening latency.
**Cross-questions to expect:** How do you measure each? (percentiles for latency, QPS for throughput.) Can they conflict? (yes: batching, queuing.)
**Trap:** Quoting average latency. State percentiles.

**[Medium] Your service needs 99.99% but depends serially on three services each at 99.99%. What do you get, and what do you do?**
`0.9999^3 ~ 99.97%`, below the target. Each hop needs more nines than the goal, or you add redundancy, caching, or fallbacks so a dependency failure degrades rather than fails the request, or you make the dependency asynchronous so it leaves the critical path.
**Cross-questions to expect:** What if the replicas share a failure domain (same rack, same bug)? What about correlated failures?
**Trap:** Applying the parallel formula to non-independent replicas. Shared deploys and shared dependencies break the independence assumption.

**[Hard] Average latency is 20 ms but a fan-out page is slow for most users. Why, and how do you fix it without slowing the median?**
With fan-out `n = 100` and a 1% per-call tail, `1 - 0.99^100 ~ 63%` of pages contain a slow call, so the typical user sees your p99. Fix the tail, not the average: hedged or tied requests, per-call deadlines with partial results, removing serial hops, and reducing fan-out through caching or pre-aggregation.
**Cross-questions to expect:** What is the cost of hedging? (extra load, so cap it and make reads idempotent.) How do you pick the hedge delay? (around p95.)
**Trap:** Proposing faster servers. The tail comes from queuing, GC pauses, and noisy neighbors, not mean speed.

**[Medium] Is Cassandra CP or AP?**
Neither statically. It is PA/EL by default and tunable: with replication factor N=3, `W=QUORUM` and `R=QUORUM` satisfies `R + W > N`, giving read-your-writes at higher latency; `ONE` is fast and eventual.
**Cross-questions to expect:** What changes during a partition at `QUORUM`? (the minority side cannot reach quorum.)
**Trap:** Treating CAP as a per-database label rather than a per-operation choice.

**[Easy] When is vertical scaling the right answer?**
When the system is small, state makes horizontal scaling expensive to retrofit, and a larger instance solves the problem cheaply now. It buys time; it does not remove the ceiling or the single point of failure.
**Cross-questions to expect:** What changes first when you go horizontal? (session state, locks, caches.)
**Trap:** Saying horizontal is always better.

## 7. Takeaways & Connections

- Design starts from the first physical limit that breaks; RAM, SSD, HDD and the network differ by orders of magnitude, so place data accordingly.
- Availability composes by multiplication in series and by complement in parallel; fix the lowest term first.
- Prefer PACELC over bare CAP: consistency costs latency even without partitions.
- Optimize p99, not the mean, and remember that fan-out makes the tail typical.
- Next: [Storage fundamentals](../02-hardware-and-networking/01-storage-fundamentals.md), [Networking](../02-hardware-and-networking/02-networking.md), [Databases](../03-database-foundations/01-databases.md).
- Scaling this model out: [Scaling fundamentals](../../03-scaling/01-scaling-fundamentals.md); estimation method: [Capacity estimation](../../07-interview-templates/02-cheat-sheets/02-capacity-estimation.md); latency table: [Numbers to know](../../08-reference/numbers-to-know.md).
- Why the tail appears under load: [Queueing and tail latency](../../03-scaling/05-queueing-and-tail-latency.md) and the [queueing lab](../../labs/04_queueing_tail_latency.py).
- Interview structure: [HLD template](../../07-interview-templates/01-frameworks/01-hld-template.md).
