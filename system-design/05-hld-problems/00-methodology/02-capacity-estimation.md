---
module: "System Design / HLD Problems"
topic: "Step 2: Capacity Estimation"
subtopic: "QPS, peak, storage, bandwidth, cache sizing derived for the read-it-later running example"
prerequisites: ["01-requirements-and-scope.md"]
difficulty: "intermediate"
tags: ["hld", "methodology", "capacity-estimation", "back-of-envelope"]
status: "unread"
---

# Step 2: Capacity Estimation

```mermaid
flowchart LR
    R["Step 1 numbers"] --> Q["QPS (avg and peak)"]
    R --> S["Storage per year"]
    Q --> B["Bandwidth"]
    S --> B
    Q --> M["Cache memory"]
    B --> T["Architecture tier"]
    M --> T
    S --> T
```

## 1. The Problem & Intuition

[Step 1](01-requirements-and-scope.md) told you what to build; this step tells you how big, and size decides which architectures are even legal. A design that is right at 10K users is wrong at 100M (it falls over), and the reverse is also wrong: Kafka and twelve shards for a 500-QPS internal tool is unjustifiable complexity. The failure mode is naming components by reflex ("we will shard by user_id") with no number behind them. An interviewer who asks "what number told you that you need sharding?" will find that out in one question.

So the discipline is: derive four numbers in a fixed order, from the Step 1 figures only, sanity-check them, then read them into a tier. This lesson teaches the derivation on one example. The reusable method and rounding tricks live in the [capacity estimation cheat sheet](../../07-interview-templates/02-cheat-sheets/02-capacity-estimation.md), and latency/throughput reference tables live in [numbers to know](../../08-reference/numbers-to-know.md); they are not repeated here.

## 2. First-Principles Mechanics

The arithmetic is also scripted in [labs/07_capacity_estimator.py](../../labs/07_capacity_estimator.py); change the inputs there to see how each number moves.

Compute in this order, because each step feeds the next:

1. **QPS.** Daily operations divided by about 100,000 (a deliberate round-up of 86,400 seconds/day). Do it separately for reads and writes. Then **peak** = average x 2-3, or 10-50x for spiky traffic like ticket sales and flash sales. Architecture must survive peak, not average.
2. **Storage.** Item size x items/day x retention. State retention aloud ("assuming one year").
3. **Bandwidth.** QPS x payload size, separately for the write and read paths; they usually differ wildly (a 200-byte write versus a 2 MB image read).
4. **Memory.** Only if caching is in play: estimate the hot working set (default 80/20, so cache the hot 20%) and size the cache to hold it.

Never invent a new input here. If you need a number Step 1 did not produce, go back and ask or state an assumption.

### Reading numbers into a tier

| Numbers land here | Ceiling of what is justified |
|---|---|
| Under 1K QPS, under 10 GB | Single server, single DB; no sharding, queue, or CDN yet |
| 1K-10K QPS, tens of GB | Add cache and read replicas; DB still one logical instance |
| 10K-100K QPS, hundreds of GB to low TB | Load balancer, horizontally scaled app tier, CDN for static/media |
| 100K+ QPS, multi-TB+ | Sharding, queue for write smoothing, likely multi-region |

The full ladder is in [architecture by scale](../../07-interview-templates/02-cheat-sheets/04-architecture-by-scale.md). Note that QPS and storage can point to different tiers: the read-it-later example is a modest-QPS system with a very large storage footprint.

## 3. Worked Numerical / Trace Example

Inputs from Step 1: 10M users, 5 saves/user/day, 200 KB per article. Reads (list views, content views, mark-read) are assumed about 3x writes. Assume 1-year retention.

**QPS**
- Daily saves = 10M x 5 = 50M.
- Write QPS = 50M / 100,000 = **500/s** average; peak at 3x = **1,500/s**.
- Read QPS = 3 x 500 = **1,500/s** average; peak = **4,500/s**.

**Storage (content)**
- 50M x 200 KB = 10,000,000 MB = **10 TB/day**; x 365 = **3.65 PB/year**.
- Sanity check, said aloud: that is a large-company number for a "lightweight" app. The inputs are consistent (5 saves/user/day x 10M users), but the 200 KB figure dominates. At the 50 KB text-only size the load is 50M x 50 KB = 2.5 TB/day. Either way the conclusion is the same: this is object-storage (S3-class) scale, never a relational blob column.

**Storage (metadata)**
- Assume about 500 B per `Article` row (ids, url, title, timestamps, state, content reference).
- 50M x 500 B = **25 GB/day**; x 365 = **9.1 TB/year**, or about 18.25 billion rows/year.
- This number matters in Step 4: write QPS alone would never force sharding (1,500/s peak fits one primary), but 9 TB/year of indexed rows pushes past a comfortable single instance.

**Bandwidth**
- Ingest: 500/s x 200 KB = **100 MB/s** (800 Mbps) average; **300 MB/s** (2.4 Gbps) at peak.
- Read (upper bound, if every read pulled full content): 1,500/s x 200 KB = **300 MB/s** (2.4 Gbps) average, **900 MB/s** (7.2 Gbps) peak. A CDN must absorb most of this.

**Replication overhead**
- The figures above are logical bytes. With 3-way replication the raw footprint is 3x (about 11 PB/year of content); erasure coding (for example 10+4 in S3-class stores) brings that to about 1.4x. Metadata indexes typically add 30-100% on top of row size, so the 9.1 TB/year is a floor. Quote the multiplier when you size disks, not when you tier.

**Memory**
- Content is served via CDN/object store, so the cache targets metadata. Keep the last 2 days of hot rows: 2 x 25 GB = **50 GB**, easily a small Redis cluster.
- Caching full content for even one day would be 10 TB, which is why the CDN, not an in-memory cache, handles content.

**Tier reading:** 1,500 write / 4,500 read QPS says load balancer plus horizontally scaled app tier plus cache plus CDN. Multi-TB/day says object storage. 9 TB/year of metadata says the metadata store must eventually partition. A queue is not needed for metadata writes at 500/s, though one may be justified for the slow fetch-and-clean step, which is Step 4's job to identify.

## 4. Minimal Code / Config / Execution Pattern

Keep the arithmetic in one place so assumptions are explicit and revisable:

```python
SECONDS_PER_DAY_ROUND = 100_000  # deliberate round-up of 86,400


def estimate(users, saves_per_user, kb_per_item, read_write_ratio=3,
             peak_factor=3, meta_bytes=500, retention_days=365):
    writes_day = users * saves_per_user
    w_qps = writes_day / SECONDS_PER_DAY_ROUND
    r_qps = w_qps * read_write_ratio
    content_tb_day = writes_day * kb_per_item / 1e9  # KB -> TB
    meta_gb_day = writes_day * meta_bytes / 1e9
    return {
        "write_qps_avg": w_qps,
        "write_qps_peak": w_qps * peak_factor,
        "read_qps_peak": r_qps * peak_factor,
        "content_tb_per_day": content_tb_day,
        "content_pb_per_year": content_tb_day * retention_days / 1000,
        "meta_gb_per_day": meta_gb_day,
        "ingest_mb_s": w_qps * kb_per_item / 1000,
    }


print(estimate(10_000_000, 5, 200))
```

Running it reproduces the figures above (500, 1,500, 4,500, 10 TB/day, 3.65 PB/year, 25 GB/day, 100 MB/s).

## 5. Failure Modes, Tradeoffs & Reality

| Failure Mode | Symptom | Root Cause | Fix |
|---|---|---|---|
| Naming components with no math | "Kafka and shards" with no justification | Pattern-matching a memorized design | Cite a computed number per component |
| Silently accepting absurd output | "3.65 PB/year" never questioned | Fear of revising | Say the surprise, re-derive, state the conclusion |
| Average-only sizing | Fine at noon, falls over at the spike | Ignoring peak factor | Always compute peak (2-3x, or 10-50x spiky) |
| One-dimension tiering | Using QPS only; ignoring storage growth | Overlooking 9 TB/year metadata | Tier on QPS, storage, and bandwidth separately |
| Disconnected ritual | Numbers never reused | Treating math as box-ticking | Every "why X" in Step 4 cites a number here |

What breaks first in practice is the storage dimension, not QPS: many systems at modest request rates still accumulate data past one machine's disk, and candidates who only compute QPS miss it. The second is bandwidth at the read edge, which is what justifies the CDN.

## 6. Interview Angles

**[Easy] How do you get QPS from "50M saves per day"?**
Model answer: divide by about 100,000 seconds (86,400 rounded up), giving about 500/s; multiply by 2-3 for peak. Mention you round for mental speed.
**Cross-questions to expect:** Why 100,000 rather than 86,400? What peak factor and why? How do you split read and write QPS?
**Trap:** Quoting average QPS as the design target.

**[Medium] Your math gives 3.65 PB/year. The interviewer says it seems high. What do you do?**
Model answer: confirm the inputs (10M x 5 x 200 KB), note the 200 KB average is the lever, show the 50 KB text-only alternative (2.5 TB/day), and state the architectural conclusion (object storage, lifecycle tiering) holds either way.
**Cross-questions to expect:** How would you cut the footprint? (Deduplicate by URL hash across users, compress, drop images, tier cold content.) What retention would you propose?
**Trap:** Quietly changing the input to make the answer look smaller.

**[Hard] The numbers say 1,500 write QPS, yet you shard the metadata DB. Justify it.**
Model answer: QPS alone does not justify it, since one primary handles that. Storage does: about 9.1 TB/year and 18B rows per year of indexed data exceeds a comfortable single instance, and index size outgrows RAM. Shard by `userId` so list queries stay single-shard. Rejected alternative: a Dynamo-style store, which also fits because the access pattern is key-and-range by user and sync tolerates eventual consistency.
**Cross-questions to expect:** What breaks with a hot user? How do you reshard? Why not partition by time?
**Trap:** Justifying sharding by "scale" with no number.

## 7. Takeaways & Connections

- Order: QPS (avg then peak), storage, bandwidth, memory; inputs only from Step 1.
- Tier on each dimension separately; storage often decides before QPS does.
- Sanity-check out loud; a caught implausible number is a positive signal.
- Method and rounding: [capacity estimation cheat sheet](../../07-interview-templates/02-cheat-sheets/02-capacity-estimation.md); constants: [numbers to know](../../08-reference/numbers-to-know.md); ladder: [architecture by scale](../../07-interview-templates/02-cheat-sheets/04-architecture-by-scale.md).
- Previous: [01-requirements-and-scope.md](01-requirements-and-scope.md). Next: [03-api-and-data-model.md](03-api-and-data-model.md), which keeps these volumes in view when it picks storage: the 10 TB/day pushes content out of the database, and the 9.1 TB/year of metadata shapes the shard key.
- Related building blocks: [caching and performance](../../02-building-blocks/02-performance/README.md) and [data partitioning](../../02-building-blocks/03-data-partitioning/README.md). Runnable estimator: [labs/07_capacity_estimator.py](../../labs/07_capacity_estimator.py).
