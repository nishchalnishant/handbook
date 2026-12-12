---
module: "System Design / Reference"
topic: "Numbers Every Engineer Should Know"
subtopic: "Latency hierarchy, throughput, powers of two, object sizes, per-component capacity, availability nines, scale bands and cost"
prerequisites: ["../07-interview-templates/02-cheat-sheets/02-capacity-estimation.md"]
difficulty: "beginner"
tags: ["system-design", "reference", "latency", "throughput", "availability", "back-of-envelope"]
status: "unread"
---

# Numbers Every Engineer Should Know

```mermaid
flowchart LR
    L1["L1 cache (0.5 ns)"] --> RAM["RAM (100 ns)"]
    RAM --> SSD["SSD read (about 100 us)"]
    SSD --> DC["Same-datacenter RTT (0.5 ms)"]
    DC --> HDD["HDD seek (10 ms)"]
    HDD --> WAN["Cross-continent RTT (150 ms)"]
```

## 1. The Problem & Intuition

Wrong orders of magnitude produce wrong architectures. If you believe a disk read is "about as fast as memory", you skip the cache; if you think a cross-region call is "a few milliseconds", you chain five of them in the request path and miss a 1-second SLO. The numbers below are not trivia to recite; they are the lookup table behind every "why" in a design: why cache (RAM vs disk is a 100,000x gap), why CDN (a 150 ms round trip cannot be engineered away), why replicate (nines of availability are measured in minutes per year).

You need orders of magnitude, not precision. The method that uses these constants (DAU to QPS to storage to servers, with worked examples) is in [capacity estimation](../07-interview-templates/02-cheat-sheets/02-capacity-estimation.md); this page owns the constants.

## 2. First-Principles Mechanics

### 2.1 Latency hierarchy

| Operation | Latency | Notes |
|---|---|---|
| L1 cache reference | 0.5 ns | about 1 CPU cycle |
| Branch mispredict | 5 ns | pipeline flush |
| L2 cache reference | 7 ns | 14x L1 |
| L3 cache reference | about 10 ns | shared across cores |
| Mutex lock/unlock | 25 ns | uncontended |
| Main memory reference | 100 ns | 200x L1 |
| Compress 1 KB with Snappy | 3 us | |
| Send 2 KB over 1 Gbps | 20 us | 16 us of serialization at 125 MB/s, plus overhead |
| NVMe SSD random read | about 100 us | |
| Read 1 MB sequentially from memory | 250 us | classic figure (4 GB/s); modern RAM is several times faster |
| Round trip within a datacenter | 500 us | 0.5 ms |
| Read 1 MB sequentially from SSD | 1 ms | |
| HDD seek | 10 ms | random access |
| Read 1 MB sequentially from HDD | 20 ms | |
| Packet CA to Netherlands and back | 150 ms | bounded by the speed of light in fiber |

Scaled to human time, with L1 = 1 second: L2 = 14 s, RAM = 200 s (about 3 minutes), SSD 1 MB read = 2,000,000 s (about 23 days), HDD seek = 20,000,000 s (about 231 days), cross-continent round trip = 300,000,000 s (about 9.5 years).

Ratios worth memorizing: RAM is about 100,000x faster than an HDD seek (100 ns vs 10 ms); SSD random reads (about 0.1 ms) are about 100x faster than HDD seeks; sequential disk access is far faster than random; a same-datacenter hop is about 300x cheaper than a cross-region one (0.5 ms vs 150 ms). Network distance comes in three bands: same datacenter about 0.5 ms, same region about 5-10 ms, cross-continent about 100-150 ms. Five design rules follow: cache aggressively (RAM beats SSD by about 1,000x at random access), minimize and batch round trips, keep data near compute, prefer sequential over random I/O, and compress before sending when the network is the bottleneck.

### 2.2 Bandwidth and storage throughput

| Link | Bandwidth | Real throughput |
|---|---|---|
| 4G LTE | 100 Mbps | about 12 MB/s |
| Home internet | 100-1000 Mbps | 12-125 MB/s |
| Datacenter NIC | 10 Gbps | about 1.25 GB/s |
| High-end NIC | 100 Gbps | about 12.5 GB/s |

Rule: MB/s = Mbps ÷ 8, so 1 Gbps = 125 MB/s.

| Storage | Sequential read | Random IOPS |
|---|---|---|
| HDD | 100-200 MB/s | 100-200 |
| SATA SSD | 500-600 MB/s | about 90K |
| NVMe SSD | 3-7 GB/s | 500K-1M |
| RAM | 20-100 GB/s | not applicable |

### 2.3 Per-component throughput (order of magnitude, one node, hardware dependent)

| Component | Typical capacity | Notes |
|---|---|---|
| Stateless HTTP server | 10K-50K req/s for tiny payloads; 1K-10K with real logic | Use 5K-10K when sizing app tiers |
| Redis / Memcached node | about 100K ops/s (higher with pipelining) | Single-threaded command execution for Redis; shard beyond this |
| PostgreSQL / MySQL primary | roughly 1K-10K write TPS; tens of thousands of indexed point reads/s | Depends on durability settings, row size and indexes |
| Cassandra node | roughly 10K-50K writes/s | LSM tree; scales near-linearly with nodes |
| Kafka broker | roughly 100-500 MB/s sequential throughput | Partition count bounds consumer parallelism |
| NGINX / L7 load balancer | tens of thousands req/s per node | L4 handles more than L7 |

Treat these as starting assumptions to state aloud ("assume about 100K ops/s per Redis node"), not as benchmarks.

### 2.4 Time and QPS conversions

| Period | Seconds | Mental-math value |
|---|---|---|
| 1 hour | 3,600 | |
| 1 day | 86,400 | about 10^5 |
| 1 week | 604,800 | about 600K |
| 1 month (30 d) | 2,592,000 | about 2.5M |
| 1 year | 31,536,000 | about 30M |

| Rate | Per day | Approximation |
|---|---|---|
| 1 req/s | 86,400 | 100K |
| 10 req/s | 864,000 | 1M |
| 100 req/s | 8.64M | 10M |
| 1,000 req/s | 86.4M | 100M |
| 10,000 req/s | 864M | 1B |

Quick formula: QPS is about daily requests ÷ 100,000 (an overestimate of the divisor by 16%). Exactly, 1M requests/day is 11.6 QPS, so "about 12" is precise and "about 10" is the mental-math version.

### 2.5 Sizes

| Power | Exact | Approximate | Name |
|---|---|---|---|
| 2^10 | 1,024 | thousand | KB |
| 2^20 | 1,048,576 | million | MB |
| 2^30 | 1,073,741,824 | billion | GB |
| 2^40 | 1,099,511,627,776 | trillion | TB |
| 2^50 | 1,125,899,906,842,624 | quadrillion | PB |

| Object | Size |
|---|---|
| ASCII character | 1 byte |
| UTF-8 character | 1-4 bytes (about 1.5 average text) |
| Emoji | 4 bytes |
| UUID | 16 bytes binary (32 hex chars, 36 with dashes) |
| IPv4 / IPv6 address | 4 / 16 bytes |
| Tweet text (140-280 chars) | 140-280 bytes; with metadata about 500 bytes |
| User profile row | 1-2 KB |
| JSON payload (small / medium) | 1 KB / 10 KB |
| HTML page | about 100 KB |
| Thumbnail / JPEG / high-res photo | 10-50 KB / 200-500 KB / 2-5 MB |
| MP3 song (3 min) | about 3 MB |
| Video, 1 min at 1080p / 4K | 50-100 MB / 300-400 MB |

Row estimate for a user table: BIGINT id 8 B, name about 20 B, email about 25 B, bcrypt hash 60 B, timestamp 8 B, JSONB metadata 100-500 B, total 300-700 B; use 1 KB with overhead. A social post: id 8 + user id 8 + text 280 + timestamps 16 + metadata 100 = about 412, so budget 400-500 bytes. Add 50-100% for indexes and multiply by the replication factor (typically 3).

### 2.6 Availability nines

Downtime = (1 - availability) x time. Year = 8,760 h (365 days); month = year ÷ 12 (30.4 days).

| Availability | Per year | Per month | Per day |
|---|---|---|---|
| 90% | 36.5 days | 3.04 days | 2.4 h |
| 99% | 3.65 days | 7.3 h | 14.4 min |
| 99.9% | 8.76 h | 43.8 min | 1.44 min (86.4 s) |
| 99.95% | 4.38 h | 21.9 min | 43.2 s |
| 99.99% | 52.6 min | 4.38 min | 8.64 s |
| 99.999% | 5.26 min | 26.3 s | 0.86 s |
| 99.9999% | 31.5 s | 2.63 s | 0.086 s |

Composition: components in series multiply (three 99.9% services in a chain give 0.999^3 = 99.70%); redundant components in parallel multiply their failure probabilities (two independent 99.9% replicas give 1 - 0.001^2 = 99.9999%, assuming independence, which shared dependencies break).

### 2.7 Scale bands

| Band | DAU | QPS | Storage | Typical shape |
|---|---|---|---|---|
| Small startup | 1K-10K | 1-10 | 10-100 GB | 1-2 servers, one database |
| Medium | 10K-1M | 10-1K | 100 GB-10 TB | Primary with replicas, Redis cluster |
| Large | 1M-100M | 1K-100K | 10 TB-1 PB | Sharded database, distributed cache, CDN |
| Massive | 100M+ | 100K-1M+ | 1 PB+ | Multi-region, heavily sharded, global CDN |

What to add at each band is explained in [architecture by scale](../07-interview-templates/02-cheat-sheets/04-architecture-by-scale.md).

### 2.8 Approximate cloud cost (AWS list prices, circa 2024; check current pricing)

| Item | Cost |
|---|---|
| t3.micro / t3.medium / m5.large / m5.xlarge / m5.2xlarge | $7 / $30 / $70 / $140 / $280 per month |
| EBS SSD / EBS HDD | $0.10 / $0.045 per GB-month |
| S3 Standard / Glacier | $0.023 / $0.004 per GB-month |
| Data transfer out / in | $0.09 per GB (first 10 TB) / free |
| CloudFront | $0.085 per GB |
| RDS db.m5.large | about $120 per month plus storage |

## 3. Worked Numerical / Trace Example

**Storage.** 100M users x 5 MB = 500M MB = 500 TB; x 3 replicas = 1,500 TB = 1.5 PB.

**QPS.** 10B requests/day ÷ 86,400 = 115.7K QPS (about 100K using 10^5); peak at 3x is about 300-350K QPS. At 10K QPS per server that is 35 servers for peak.

**Availability budget.** A 99.99% target over a 30-day month: 0.0001 x 30 x 24 x 60 = 4.32 minutes (4.38 using year ÷ 12). One 10-minute incident blows the monthly budget. If your service calls three dependencies at 99.9% each in series and your own code is 99.99%, the ceiling is 0.9999 x 0.999^3 = 0.9999 x 0.997003 = 99.69%, about 27 hours of downtime per year; you cannot promise 99.99% on top of such dependencies without redundancy, caching or graceful degradation.

**Cache payoff.** A hit costs 0.5 ms (cache) versus 10 ms (HDD seek-bound read); at 90% hit rate average = 0.9 x 0.5 + 0.1 x 10.5 = 1.5 ms. With the human-scale analogy: RAM at 100 ns is "3 minutes" while a disk seek is "231 days".

**Cost sanity check (1M DAU Twitter-like).** 10M posts/day = 116 writes/s; at 100:1 reads, about 11.6K reads/s average. Monthly: 50 x m5.large = $3,500; database (m5.2xlarge plus replicas) $1,200; Redis $500; S3 10 TB = 10,000 GB x $0.023 = $230; CDN 100 TB = 100,000 GB x $0.085 = $8,500; load balancers $100. Total = $14,030 per month, about $168K per year. The CDN dominates, so egress, not compute, is the cost lever.

## 4. Minimal Code / Config / Execution Pattern

```python
SECONDS_PER_YEAR = 365 * 24 * 3600


def downtime_seconds_per_year(availability: float) -> float:
    return (1 - availability) * SECONDS_PER_YEAR


def series(*a):
    out = 1.0
    for x in a:
        out *= x
    return out


def parallel(*a):
    fail = 1.0
    for x in a:
        fail *= (1 - x)
    return 1 - fail


def qps(requests_per_day: float, peak: float = 3.0) -> tuple:
    avg = requests_per_day / 86_400
    return round(avg), round(avg * peak)


for nines in (0.99, 0.999, 0.9999, 0.99999):
    print(nines, round(downtime_seconds_per_year(nines) / 60, 2), "min/yr")
print(round(series(0.9999, 0.999, 0.999, 0.999), 4))
print(round(parallel(0.999, 0.999), 6))
print(qps(10_000_000_000))
```

It prints 5256.0 min/yr for 99% (3.65 days), 525.6 for 99.9% (8.76 h), 52.56 for 99.99%, 5.26 for 99.999%, a series availability of 0.9969, parallel availability of 0.999999, and (115741, 347222) QPS.

## 5. Failure Modes, Tradeoffs & Reality

| Failure Mode | Symptom | Root Cause | Fix |
|---|---|---|---|
| Treating cross-region as local | p99 latency far above SLO | Chained synchronous cross-region calls (150 ms each) | Keep request path in-region; async replicate; cache |
| Using average instead of p99 | Dashboards fine, users complain | Tail latency compounds across fan-out | Budget p99; hedge or cap fan-out |
| Bits vs bytes confusion | Bandwidth wrong by 8x | Mbps read as MB/s | Divide by 8; label units |
| Stale constants | Over-sizing for HDD-era numbers | Quoting 2012 figures for SSD/NVMe, modern NICs | Use hierarchy ratios, note hardware class |
| Promising nines you cannot compose | SLA breached routinely | Series dependencies lower availability | Compute composite availability; add redundancy and degradation |
| Single-node throughput quoted as guarantee | Saturation below stated capacity | Benchmarks ignore payload, TLS, persistence | Load-test, leave 30-50% headroom |
| Ignoring index and replica overhead | Disk 3-6x projection | Raw size only | x replication, +50-100% indexes |

**What breaks first in practice:** the tail. Averages follow the table; p99 follows GC pauses, retries and the slowest of N parallel calls. With 100 parallel backend calls each exceeding its p99 1% of the time, 1 - 0.99^100 = 63% of requests hit at least one slow call.

## 6. Interview Angles

**[Easy] Roughly how much faster is memory than disk, and why does it matter?**
A RAM reference is about 100 ns and an HDD seek about 10 ms, so memory is about 100,000x faster for random access (SSD closes the gap to about 1,000x). That gap is the case for caching hot data in memory.
**Cross-questions to expect:** "What about sequential reads?" (the gap narrows to tens of x); "SSD versus HDD?"
**Trap:** quoting 10x or 1000x without distinguishing seek from sequential.

**[Medium] What downtime does 99.9% allow, and what would you do to reach 99.99%?**
8.76 hours per year (43.8 minutes per month); 99.99% allows 52.6 minutes per year (4.38 minutes per month). Reaching it requires removing single points of failure (multi-AZ replicas, automated failover), health-checked load balancing, fast rollbacks and graceful degradation, because deploys and dependencies, not hardware, cause most outages.
**Cross-questions to expect:** "What is the availability of three serial 99.9% services?" (99.70%); "Two replicas?" (99.9999% if independent).
**Trap:** forgetting that planned maintenance and dependency failures count against the budget.

**[Hard] Size a system for 10B requests/day and defend each number.**
10B ÷ 86,400 = 116K average QPS; peak 3x about 350K. At 10K QPS per stateless server, 35 plus spares; cache tier must absorb most reads at about 100K ops/s per Redis node, so at least 4 shards for 350K, more for headroom; a primary database at roughly 10K writes/s forces sharding if writes are even 5% of traffic (about 17K writes/s). State each constant as an assumption.
**Cross-questions to expect:** "Which assumption is most uncertain?" (per-server QPS and write fraction); "How would you verify?" (load test).
**Trap:** presenting benchmark-style numbers as facts rather than assumptions.

## 7. Takeaways & Connections

- Memorize the hierarchy as ratios: RAM 100 ns, same-DC 0.5 ms, SSD 0.1-1 ms, HDD seek 10 ms, WAN 150 ms.
- 1 day = 86,400 s (about 10^5); 1 Gbps = 125 MB/s; 99.9% = 8.76 h/yr; 99.99% = 52.6 min/yr.
- Per-component throughput figures are assumptions to state, then validate.
- Series multiplies availabilities down; independent parallel redundancy multiplies failures down.

Related: [capacity estimation](../07-interview-templates/02-cheat-sheets/02-capacity-estimation.md), [architecture by scale](../07-interview-templates/02-cheat-sheets/04-architecture-by-scale.md), [trade-offs](../07-interview-templates/02-cheat-sheets/01-trade-offs-cheat-sheet.md), [hardware and networking](../01-foundations/02-hardware-and-networking/README.md), [caching layer](../02-building-blocks/02-performance/01-caching-layer.md), [CDN](../02-building-blocks/01-networking/05-cdn.md).
