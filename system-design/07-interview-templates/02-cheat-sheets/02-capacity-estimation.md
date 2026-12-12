---
module: "System Design / Interview Templates"
topic: "Capacity Estimation"
subtopic: "DAU to QPS, storage, bandwidth, cache RAM and server count with three worked problems"
prerequisites: ["../../05-hld-problems/00-methodology/02-capacity-estimation.md", "../../08-reference/numbers-to-know.md"]
difficulty: "beginner"
tags: ["system-design", "capacity-estimation", "back-of-envelope", "qps", "storage", "bandwidth", "interview-templates"]
status: "unread"
---

# Capacity Estimation

```mermaid
flowchart LR
    A["DAU x actions/day"] --> B["Avg QPS (÷ 86,400)"]
    B --> C["Peak QPS (x 2-3)"]
    A --> D["Storage/day (x size)"]
    D --> E["Storage over N years (x replication)"]
    C --> F["Bandwidth (QPS x payload)"]
    C --> G["Servers (÷ per-server QPS)"]
    D --> H["Cache RAM (hot 20%)"]
```

## 1. The Problem & Intuition

An architecture is only correct for a size. A URL shortener at 10 writes per second is one Postgres box; the same product at 100,000 writes per second needs partitioning, an ID service and a cache fleet. If you draw boxes before you know which regime you are in, you will either over-build (Kafka for a 20 QPS tool) or under-build (one database for a petabyte). Capacity estimation is the 3-minute calculation that tells you whether you are designing a shed or a skyscraper.

The interviewer does not grade arithmetic precision. They grade whether you pick sensible inputs, carry units correctly, and, most importantly, **let the result change the design**: "this is 100 Tbps, so a CDN is mandatory" is the sentence that earns the points. This lesson owns the method and worked examples; the constants (powers of two, latency, per-component throughput, availability nines) are in [numbers to know](../../08-reference/numbers-to-know.md). The longer interview-oriented walk-through is in [HLD capacity estimation](../../05-hld-problems/00-methodology/02-capacity-estimation.md).

## 2. First-Principles Mechanics

Every estimate is a chain of multiplications from a user count to a resource, with one rounding rule: a day is 86,400 s, which you may round to 10^5 for mental math, an error of about 16% that is irrelevant at order-of-magnitude scale. State the rounding out loud.

### 2.1 The six steps

| Step | Formula | Notes |
|---|---|---|
| Traffic | avg QPS = DAU x actions per user per day ÷ 86,400 | Split reads and writes; most products are read-heavy (10:1 to 100:1) |
| Peak | peak QPS = avg x 2 to 3 | Size for peak, not average; viral or event spikes can be 10x, handled by autoscaling and queues |
| Storage | per day = writes/day x object size; total = per day x 365 x years x replication | Replication factor 3 is the default; add 50-100% for indexes in a database |
| Bandwidth | ingress = write QPS x object size; egress = read QPS x object size | Use bytes/s then convert x 8 to bits for network links |
| Cache RAM | hot working set = daily read volume x 20% | The 80/20 rule: a fifth of the data serves most reads; check by hit-rate target |
| Servers | ceil(peak QPS ÷ QPS per server) + 1 | Per-server QPS depends on work per request; 5K-10K for typical app logic, see reference |

### 2.2 Read the answer, then change the design

| Result | Design consequence |
|---|---|
| Storage under about 1 TB | One database node with replicas is enough |
| Tens of TB | Partition the data; plan the shard key |
| Petabytes | Object store plus metadata database; erasure coding instead of 3x copies |
| Peak read QPS above about 50K on one dataset | Cache tier mandatory |
| Peak writes above one primary (low thousands to ~10K/s) | Shard or use a log-structured store, or queue and batch |
| Egress in Gbps for media | CDN mandatory |

## 3. Worked Numerical / Trace Example

### Problem A: Twitter-like text feed

Assumptions: 100M tweets/day written, 500 bytes each, read:write = 100:1, 5-year retention, replication 3.

1. Write QPS: 100,000,000 ÷ 86,400 = 1,157 avg; peak x 3 = **3,472**.
2. Read QPS: 100 x 1,157 = 115,700 avg; peak x 3 = **347,100**.
3. Storage per day: 100M x 500 B = 50 GB. Per year: 50 GB x 365 = 18.25 TB. Five years: 91.25 TB. With replication 3: **273.75 TB** (about 274 TB), which is beyond one node, so tweets are sharded.
4. Bandwidth: ingress 1,157 x 500 B = 0.58 MB/s (4.6 Mbps). Egress average 115,700 x 500 B = 57.9 MB/s = 463 Mbps; peak x 3 = **1.39 Gbps**, comfortably within a few load balancers.
5. Cache: reads per day = 100 x 100M = 10B; 10B x 500 B = 5 TB/day of read traffic; hot 20% = **1 TB**. At 64 GB per cache node that is 16 nodes (1,000 GB ÷ 64 = 15.6, rounded up).
6. Servers: 347,100 peak QPS ÷ 10,000 per server = 34.7, so **35 servers**, plus 1 for N+1 = 36. With a 90% cache hit rate the database sees 10% of 347K, about 35K reads/s at peak, still a read-replica fleet.

Conclusion to say aloud: "Text is cheap on bandwidth but 274 TB and 347K read QPS force sharding and a read cache."

### Problem B: Photo sharing

Assumptions: 50M DAU, 0.2 uploads per user per day, original 2 MB, 100 views per user per day at 200 KB (resized), 5 years, replication 3.

1. Uploads: 50M x 0.2 = 10M/day ÷ 86,400 = 116 QPS avg; peak 347.
2. Storage per day: 10M x 2 MB = 20 TB. Per year 20 TB x 365 = 7.3 PB. Five years 36.5 PB. With 3x replication: **109.5 PB**; erasure coding at roughly 1.5x overhead would be about 55 PB, which is why blob stores do not triple-copy.
3. Ingress: 116 x 2 MB = 232 MB/s = 1.85 Gbps avg; peak **5.6 Gbps**.
4. Views: 50M x 100 = 5B/day ÷ 86,400 = 57,870 QPS avg. Egress: 57,870 x 200 KB = 11.57 GB/s = 92.6 Gbps avg; peak x 3 = **278 Gbps**. No origin data center serves that: a CDN is mandatory, and the origin only sees cache misses.
5. Metadata (photo id, owner, URL, timestamps) at 1 KB: 10M x 1 KB x 365 x 5 = 18.25 TB; relational, sharded by owner.

### Problem C: Video streaming bandwidth

20M concurrent viewers at 5 Mbps (1080p): 20,000,000 x 5 Mbps = 100,000,000 Mbps = **100 Tbps**. A single site cannot terminate that, so traffic is served from thousands of edge caches inside ISPs. This is the whole argument for CDNs, derived in one line. See [CDN](../../02-building-blocks/01-networking/05-cdn.md).

### Quick server count (the phrase to say)

100M DAU x 5 requests/day = 500M/day. With the 10^5 rounding: 5,000 QPS avg, 15,000 peak; exact: 5,787 avg, 17,361 peak. At 5,000 QPS per server that is 3 or 4 servers, plus one spare. The two roundings agree on the answer, which is the point.

## 4. Minimal Code / Config / Execution Pattern

A reusable estimator you can sketch on a whiteboard or run to sanity-check your arithmetic:

```python
import math

SECONDS_PER_DAY = 86_400


def estimate(dau, reads_per_user, writes_per_user, obj_bytes,
             years=5, replication=3, peak=3, hot_fraction=0.2,
             qps_per_server=10_000):
    write_qps = dau * writes_per_user / SECONDS_PER_DAY
    read_qps = dau * reads_per_user / SECONDS_PER_DAY
    per_day = dau * writes_per_user * obj_bytes
    total = per_day * 365 * years * replication
    egress_bps = read_qps * peak * obj_bytes * 8
    cache = dau * reads_per_user * obj_bytes * hot_fraction
    servers = math.ceil(read_qps * peak / qps_per_server) + 1
    return {
        "write_qps_peak": round(write_qps * peak),
        "read_qps_peak": round(read_qps * peak),
        "storage_TB": round(total / 1e12, 2),
        "egress_Gbps_peak": round(egress_bps / 1e9, 2),
        "cache_GB": round(cache / 1e9),
        "servers": servers,
    }


if __name__ == "__main__":
    # Problem A: 100M tweets/day. 100M DAU writing 1 and reading 100 gives the same totals.
    print(estimate(100_000_000, 100, 1, 500))
```

For Problem A this prints peak write QPS 3,472, peak read QPS 347,222 (using exact 86,400), storage 273.75 TB, 1.39 Gbps, 1,000 GB cache and 36 servers, matching the hand calculation to within rounding.

The runnable version with a dataclass of assumptions, headroom and per-resource output is [lab 07, the capacity estimator](../../labs/07_capacity_estimator.py). Use it to check your whiteboard numbers after the session, not during it.

## 5. Failure Modes, Tradeoffs & Reality

| Failure Mode | Symptom | Root Cause | Fix |
|---|---|---|---|
| Forgot peak factor | System meets "average" and falls over at noon | Sized on 24-hour mean | Multiply by 2-3 (or measure the diurnal ratio) |
| Bits versus bytes | Bandwidth off by 8x | Mixed MB/s and Mbps | Convert once, label units on every line |
| Ignored replication and indexes | Disk fills at 33% of projection | Counted raw bytes only | x3 replicas, +50-100% index overhead |
| Averaging media sizes | Under-provisioned egress | One average hides large-file tail | Estimate by tier (thumbnail, original, video) |
| Cache sized from total data | 100x too much RAM | Skipped working-set reasoning | Hot 20% of daily reads, or hit-rate target against a Zipf curve |
| Estimation without a decision | Long math, no architecture change | Treated as ceremony | End each step with "therefore ..." |

**What breaks first in practice:** the assumptions, not the arithmetic. Read:write ratio, object size and peak factor move the answer by 10x. Say them first, ask whether the interviewer agrees, and carry a sensitivity note ("if reads are 1000:1, the cache matters more").

## 6. Interview Angles

**[Easy] Estimate QPS for 100M DAU making 5 requests a day.**
500M ÷ 86,400 = about 5,800 QPS average, about 17,000 at 3x peak. Using 10^5 for the day gives 5,000 and 15,000, same order of magnitude. At 5K QPS per server that is 4 servers plus one spare behind a load balancer.
**Cross-questions to expect:** "Why 3x?" (diurnal and event peaks; measure instead if you can); "Per-server QPS?" (depends on work per request).
**Trap:** quoting average QPS as the design target.

**[Medium] How much storage for 5 years of 10M daily 2 MB photo uploads?**
20 TB/day, 7.3 PB/year, 36.5 PB over 5 years; 109.5 PB with 3 replicas, about 55 PB with 1.5x erasure coding. This sits in an object store with a sharded metadata DB.
**Cross-questions to expect:** "Hot versus cold data?" (lifecycle to cheaper tiers); "Do you store every resolution?" (store the original and derive variants on demand or at upload).
**Trap:** forgetting derived thumbnails (add 10-30%) or metadata.

**[Hard] Size the cache for a read-heavy system and justify it.**
Estimate daily read bytes, assume a Zipfian popularity so about 20% of items yield about 80% of reads, size for that working set, then validate with expected hit rate: at 90% hit rate the database load drops 10x. Check that the cache tier's own QPS capacity (roughly 100K ops/s per Redis node) is not the limit; add shards by key hash if it is.
**Cross-questions to expect:** "What if the working set does not fit?" (accept a lower hit rate, add a second tier, or shrink objects); "Hot key?" (replicate or local-cache the hot key).
**Trap:** sizing by total dataset or ignoring that 80/20 is an assumption.

## 7. Takeaways & Connections

- Chain: DAU, QPS, peak, storage x replication, bandwidth, cache, servers; then say what each result forces.
- Round with intent (86,400 to 10^5) and state it; always size for peak.
- Keep units honest: bytes versus bits, per day versus per second.
- The reference constants live in [numbers to know](../../08-reference/numbers-to-know.md); the full method in an interview context is [HLD capacity estimation](../../05-hld-problems/00-methodology/02-capacity-estimation.md).

Next: [architecture by scale](04-architecture-by-scale.md), [trade-offs cheat sheet](01-trade-offs-cheat-sheet.md), and applied examples in [URL shortener](../../05-hld-problems/01-easy/url-shortener.md), [Instagram](../../05-hld-problems/02-medium/instagram.md), [YouTube](../../05-hld-problems/02-medium/youtube.md).
