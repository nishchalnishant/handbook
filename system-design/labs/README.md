---
module: "Labs"
topic: "System Design Labs"
subtopic: "Overview"
prerequisites: ["../README.md"]
difficulty: "intermediate"
tags: [labs, system-design, interview-prep]
status: unread
---
# Labs: System Design Mechanisms in Code

Nine small, single-file, stdlib-only labs. Each one rebuilds a mechanism that system design answers lean on, so that numbers like "about 1/N of keys move" or "a minority partition cannot commit" are things you have watched happen rather than facts you memorized. Clocks and random seeds are fixed, so every run prints the same report and `tests/test_labs.py` can pin the invariants.

## Run

```bash
python3 system-design/labs/01_consistent_hashing.py     # any lab, no install needed
pip install -r system-design/labs/requirements.txt       # only for the tests
python3 -m pytest system-design/labs/tests -q            # under a second
```

## The labs

| Lab | What it teaches | Pairs with |
|---|---|---|
| `01_consistent_hashing.py` | Why `hash % N` reshuffles almost everything and a ring moves about 1/N. Virtual nodes and load spread, rendezvous and jump hashing, bounded-load caps. | [Consistent hashing](../02-building-blocks/03-data-partitioning/03-consistent-hashing.md) |
| `02_rate_limiters.py` | Token bucket, leaky bucket, fixed window, sliding log and sliding counter on a fake clock. Shows the fixed-window boundary burst that lets 2x the limit through. | [Rate limiting](../02-building-blocks/02-performance/02-rate-limiting.md) |
| `03_cache_policies_and_stampede.py` | LRU vs LFU hit rates on a Zipf workload, TTL jitter, and how single-flight and XFetch cut origin load when a hot key expires. | [Caching layer](../02-building-blocks/02-performance/01-caching-layer.md) |
| `04_queueing_tail_latency.py` | M/M/1 and Erlang C formulas checked against a simulation, why p99 explodes near full utilization, fan-out amplification, and hedged requests. | [Queueing and tail latency](../03-scaling/05-queueing-and-tail-latency.md) |
| `05_probabilistic_structures.py` | Bloom filter sizing and measured false-positive rate, Count-Min Sketch with heavy hitters, HyperLogLog error. | [Bloom filter](../02-building-blocks/02-performance/04-bloom-filter.md) |
| `06_raft_leader_election.py` | Terms, randomized timeouts, votes, log replication, commit index, leader crash, and a minority partition that cannot commit. | [Consensus algorithms](../01-foundations/05-advanced-distributed-theory/02-consensus-algorithms.md) |
| `07_capacity_estimator.py` | Turning DAU and payload size into QPS, storage, bandwidth, cache size and server count, with URL shortener and chat worked examples. | [Capacity estimation](../07-interview-templates/02-cheat-sheets/02-capacity-estimation.md), [URL shortener](../05-hld-problems/01-easy/url-shortener.md) |
| `08_crdt_and_vector_clocks.py` | Happens-before vs concurrent events, and G-Counter, PN-Counter, OR-Set and LWW-Register with commutative, associative and idempotent merges checked. | [Consistency and conflicts](../01-foundations/05-advanced-distributed-theory/01-consistency-and-conflicts.md) |
| `09_id_generation.py` | Snowflake bit layout, clock-backward and sequence-overflow handling, UUIDv4 vs time-ordered v7 and ULID, base62 short codes. | [URL shortener](../05-hld-problems/01-easy/url-shortener.md) |

## Exercises to try

1. **Consistent hashing.** Plot (or print) keys moved against vnode count when adding a node. Add weights so a node with twice the capacity gets twice the vnodes, then measure the load ratio.
2. **Rate limiters.** Make the sliding counter's error visible: find a request pattern where it allows more than the limit. Then add a per-key limiter map and measure memory against the sliding log.
3. **Cache and stampede.** Change the Zipf exponent from 1.1 to 0.7 and see when LFU stops beating LRU. Add stale-while-revalidate and count origin hits.
4. **Queueing.** Find the utilization where p99 passes 10x the service time. Add a second hedging threshold (p95 of observed latency) and compare extra load against p99 gain.
5. **Probabilistic structures.** Bloom filter: fill it to 2x its design capacity and watch the false-positive rate. Count-Min: compare plain updates with conservative updates. HyperLogLog: merge two sketches and check the union estimate.
6. **Raft.** Crash two of five nodes and confirm commits continue, then crash a third and confirm they stop. Add the fast log-backtracking optimization so a lagging follower catches up in one round trip.
7. **Capacity.** Re-run the chat example with 10x DAU and find which resource (QPS, storage, bandwidth) breaks first. Add a media-attachment payload class.
8. **CRDTs.** Implement a delta-state G-Counter that ships only the changed entry. Build a case where LWW silently drops a write and explain which CRDT would keep both.
9. **ID generation.** Count how many Snowflake IDs one worker can issue per second at 4096 per ms. Change the layout to 8 worker bits and 14 sequence bits and compute the new limits.
