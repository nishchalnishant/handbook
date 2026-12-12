---
module: "System Design / HLD Problems"
topic: "Metrics Monitoring System (Prometheus + Grafana)"
subtopic: "Gorilla delta-of-delta + XOR compression, immutable TSDB chunks, recording rules, alert noise suppression, and HLL/CMS cardinality control"
prerequisites: ["../../04-advanced-topics/02-system-reliability/01-observability.md", "../../04-advanced-topics/01-distributed-architecture/05-stream-processing.md"]
difficulty: "hard"
tags: ["hld", "monitoring", "metrics", "prometheus", "gorilla", "tsdb", "alerting", "hyperloglog"]
status: "unread"
---

# Design a Metrics Monitoring System (Prometheus + Grafana)

```mermaid
flowchart LR
    SVC["Services (10K-1M Instances: /metrics or Agent Push)"] -->|"scrape / push"| GW["Ingest Gateway (HLL + CMS Cardinality Guard)"]
    GW -->|"partition by hash(metric_name)"| K["Kafka (metrics-raw)"]
    K -->|"10s -> 1m rollups"| FL["Flink Downsampler + Recording Rules"]
    FL --> TSDB["Hot TSDB (2h Immutable Gorilla Chunks + Inverted Index)"]
    TSDB -->|"compact & ship cold chunks"| S3[("S3 Cold Store (Thanos / Cortex, 1y)")]
    TSDB --> QE["PromQL Query Engine (Grafana)"]
    S3 --> QE
    QE -->|"eval every 10-30s"| AM["Alertmanager (PENDING -> FIRING, Inhibit & Silence)"]
    AM -->|"critical / warning"| PD["PagerDuty / Slack / Email"]
```

## 1. The Problem & Intuition

Asked at Google, Datadog, Netflix, and Uber. Observability tells you what to measure ([Observability](../../04-advanced-topics/02-system-reliability/01-observability.md)); this lesson is about storing and querying those measurements when the volume itself is the problem. Services emit counters, gauges, and histograms continuously; the observability platform must ingest millions of time-series samples per second, answer PromQL dashboard queries in seconds, and page on-call engineers reliably without drowning in false alarms or crashing during an outage.

**Clarifying scope and functional requirements:** ingest metrics via pull (`/metrics` scrape) or push (agents/Kafka for short-lived jobs), retain high-resolution samples for 2 weeks (10 s) and downsampled rollups for 1 year (1 min), support PromQL aggregation/rate queries and Grafana dashboards, evaluate alert rules every 10–30 s, and support anomaly detection.

**Non-functional requirements:**

- Scale: 10,000 services x 500 metrics = 5M active series at 500K samples/s (scaling up to 1M services x 100 metrics = 100M raw 1-second samples/s with edge/Kafka rollup).
- Query latency: < 5 s for 24-hour range; < 30 s for 30-day long-range queries.
- Alert latency: < 30–60 s from threshold breach to notification.
- Availability: 99.99%—engineers cannot fly blind during an outage.

**Why the naive design breaks.** Storing `(metric, labels, timestamp, value)` in a general row store wastes 16+ bytes per sample without compression and cannot `mmap` contiguous time ranges. Retaining raw 1-second metrics across 1M services requires ~864 TB/day. Worse, unbounded label values (`user_id`, `trace_id`) multiply 5M series into 500M overnight and OOM the TSDB right when you need telemetry most.

## 2. First-Principles Mechanics

### Pull vs push collection and multi-resolution rollups

Traditional Prometheus **pulls** `/metrics` every 15 s, which makes liveness detection trivial (`up == 0` when scrape fails) and centralizes scrape rate control. However, at 1M+ ephemeral emitters or 1-second granularity, maintaining 1M outbound scrape connections overwhelms scrapers—use **push-to-Kafka** (with Pushgateway for short batch jobs) and Flink 10 s / 1 min tumbling-window downsampling to cut the 864 TB/day raw stream by 10x (10 s) to 60x (1 min) before long-term storage.

### Gorilla compression and immutable 2-hour chunks

Time-series compression works because monitoring samples arrive on regular intervals and change slowly—and it requires **columnar, immutable chunks** (2-hour blocks per series):

1. **Timestamps (delta-of-delta):** Raw 64-bit timestamps `1735689600, 1735689610, 1735689620` have deltas `10, 10` and delta-of-delta `0`, encoding in **1–2 bits** per sample instead of 8 bytes.
2. **Values (XOR):** Consecutive floats (`42.0, 42.1, 41.9`) share most leading/trailing bits; XORing consecutive samples stores only the differing bit window (~3.5 bytes -> **~1.37 bytes/sample** combined with timestamps, or ~60–80 GB for 2 weeks after ZSTD vs 1.4 TB raw).

Sealing 2-hour chunks makes files immutable, enabling zero-copy `mmap` range scans and clean shipping to S3 via Thanos/Cortex.

### Scaling past one node

A single Prometheus handles roughly 1M to 10M active series on one big machine, which covers 5M series here. Beyond that the evolution is: shard scrape targets across several Prometheus servers by `hashmod` relabeling; run each shard as an HA pair that scrapes independently (the query layer deduplicates by an external replica label, as Thanos and Mimir do); ship sealed 2-hour blocks to object storage; and put a global query layer (Thanos Querier, Mimir, VictoriaMetrics cluster) in front. Federation of pre-aggregated series gives cross-region views without moving raw samples. The cost model changes with each step: HA pairs double ingest cost, while the global query layer turns a dashboard query into a fan-out whose tail latency is set by the slowest shard (see [Queueing and Tail Latency](../../03-scaling/05-queueing-and-tail-latency.md)).

### Inverted index and recording rules

Grafana runs identical `sum by (job) (rate(http_requests_total[5m]))` queries every 30 seconds for thousands of viewers. The TSDB first resolves label matchers via an **inverted index** (`status="5xx" -> [series_ids]`) in ~10 ms before touching chunks. To prevent re-scanning 10,000 series per dashboard refresh, **recording rules** materialize predictable aggregations once at write time (`O(series)` instead of `O(queries x series)`).

### Three-layer alert noise suppression and self-monitoring

Paging 50 times for one datacenter outage destroys on-call trust. Alertmanager suppresses noise across three orthogonal axes:

- **`for: 2m` (`INACTIVE -> PENDING -> FIRING -> RESOLVED`):** eliminates *temporal* noise from brief 5-second spikes.
- **Inhibition rules:** eliminates *causal* cascade storms (e.g., if `DatacenterDown` is `FIRING`, suppress downstream `ServiceHighLatency` alerts in that DC). Evaluate inhibition on alert *state* so dependents un-suppress automatically when the root alert resolves.
- **Silencing:** eliminates *known* noise during planned maintenance windows.

To ensure the monitor itself isn't silently dead, configure a dead-man's-switch heartbeat alert (`always_firing`) pushing continuously to an external pager/SaaS watchdog that fires if heartbeats stop.

### Cardinality control with constant-space sketches

Exact distinct-counting of `(metric_name, label_set)` reproduces the very memory explosion you are trying to stop. Pair two bounded-memory probabilistic sketches at the ingest gateway:

1. **HyperLogLog (HLL) per metric name (~12 KB/metric/hour):** tracks total distinct label-set cardinality in constant memory (`PFADD cardinality:{metric}:{hour} {labelset_hash}`); triggers alerts or shedding past a budget (e.g., 100K series).
2. **Count-Min Sketch (CMS, `w=2000, d=5`, ~40 KB):** tracks frequency of individual label keys/values (`user_id=...`). Because CMS has **one-sided error (never undercounts)**, a genuine top-talker label cannot hide. Drop runaway series at the gateway (`metrics_dropped_total{reason="cardinality"}`) to isolate blast radius to one offending team rather than crashing the entire TSDB.

## 3. Worked Numerical / Trace Example

```text
Hot TSDB sizing (500K/s): 5M series x 1 sample/10s x 14 days = 86B samples
                          Uncompressed (16 B) = 1.4 TB | Gorilla (1.37 B) = ~120 GB (~70 GB ZSTD)
Query scan (24h, 10K ser):10,000 series x 12 two-hour chunks x ~1 KB = ~120 MB parallel read
High-scale ingest (1M svc):100M/s x 100 B = 10 GB/s = 864 TB/day raw -> 1,000 Kafka partitions (10 MB/s each)
Rollup (1m, 100M series):  100M x 1,440 pts/day = 144B pts/day x 1.37 B = ~200 GB/day = ~72 TB/yr
Alert evaluation:         10K rules x 12 pts (2 min @ 10s) = 120K reads / 10s cycle = ~0.12 s in RAM
```

**Gorilla + Alert trace:**

1. Scraper collects `http_requests_total{service="pay",status="500"} = 42.0` at `t=1735689600`, `42.0` at `+10s`, `42.0` at `+20s`.
2. TSDB stores `delta_t = 10`, followed by `0` bits for subsequent timestamps, and `0` XOR bits for unchanged counter values—compressing 48 bytes into under 5 bytes inside the active 2-hour chunk.
3. At ingest, HLL confirms `http_requests_total` has only `450` distinct series (< `100K` limit).
4. Alertmanager evaluates `rate(errors_total[5m]) > 0.05` every 30 s: at `t=0s` it crosses `0.06` -> transitions `INACTIVE -> PENDING`; at `t=120s` it still exceeds `0.05` -> transitions `PENDING -> FIRING`, checks inhibition (`DatacenterDown` is inactive), and pages PagerDuty.

## 4. Minimal Code / Schema / Execution Pattern

```http
GET /metrics
Response 200 (text/plain):
  # TYPE http_requests_total counter
  http_requests_total{method="GET",status="200"} 12345 1735689600000

GET /api/v1/query_range?query=rate(http_requests_total[5m])&start=2026-06-29T00:00:00Z&end=2026-06-29T01:00:00Z&step=60s

POST /api/v1/rules
Body: { "name": "high_error_rate", "query": "rate(errors_total[5m]) > 0.05", "for": "2m", "severity": "critical" }
```

```python
import hashlib
from dataclasses import dataclass


@dataclass
class AlertRuleState:
    threshold: float
    for_duration_s: float
    state: str = "INACTIVE"
    pending_since: float = 0.0

    def evaluate(self, value: float, now_s: float) -> str:
        if value > self.threshold:
            if self.state in ("INACTIVE", "RESOLVED"):
                self.state = "PENDING"
                self.pending_since = now_s
            elif self.state == "PENDING" and (now_s - self.pending_since) >= self.for_duration_s:
                self.state = "FIRING"
        else:
            if self.state in ("PENDING", "FIRING"):
                self.state = "RESOLVED"
        return self.state


class CountMinSketch:
    """Fixed-space top-talker sketch; never undercounts true label frequency."""

    def __init__(self, width: int = 2000, depth: int = 5) -> None:
        self.width = width
        self.depth = depth
        self.table = [[0] * width for _ in range(depth)]

    def _idx(self, row: int, key: str) -> int:
        digest = hashlib.sha256(f"{row}:{key}".encode("utf-8")).digest()
        return int.from_bytes(digest[:8], "big") % self.width

    def add(self, key: str, count: int = 1) -> None:
        for r in range(self.depth):
            self.table[r][self._idx(r, key)] += count

    def estimate(self, key: str) -> int:
        return min(self.table[r][self._idx(r, key)] for r in range(self.depth))
```

## 5. Failure Modes, Tradeoffs & Production Reality

| Failure Mode | Symptom | Root Cause | Fix |
|---|---|---|---|
| Cardinality explosion / OOM | TSDB crashes mid-incident with `OOMKilled` | Unbounded labels (`user_id`, `request_id`) spawn 100M+ series | HLL + CMS cardinality guard at ingest; drop offending metric & alert |
| Pager alert storm | Engineers receive 100 pages for 1 outage | Correlated downstream alerts fire independently | Inhibition rules driven by root alert state (`DatacenterDown`) |
| Alert flapping | Repeated `FIRING -> RESOLVED` pages every minute | Firing immediately on single-sample threshold breach | Require `for: 2m` hysteresis window + `rate(...[5m])` smoothing |
| Silent monitoring blindness | Outage happens with zero alerts fired | Prometheus/Alertmanager crashed or lost network | External dead-man's-switch watchdog receiving continuous heartbeat |
| Scrape connection exhaustion | Scraper CPU/FD saturates polling fleet | Pull model trying to scrape 1M targets every 1 s | Switch high-fanout fleet to agent push -> Kafka -> Flink 10 s rollup |
| Slow dashboard timeouts | Grafana panels stall > 30 s on 10K-instance `sum()` | Computing expensive raw `rate()` across 10K series on read | Pre-compute via recording rules at write time |
| Out-of-order samples dropped | Late metrics rejected or break Gorilla encoding | Network jitter delivers older timestamp after chunk sealed | Maintain short out-of-order write window or buffer before sealing |

**What breaks first in practice:** **label cardinality explosion** (one innocent `http_requests_total{user_id=...}` deploy OOMing the TSDB inverted index) and alert cascade storms—not raw float compression speed.

## 6. Interview Angles

**[Easy] Compare counter vs gauge, pull vs push scraping, and what `for: 2m` accomplishes.**
A counter is monotonically non-decreasing (resetting only on process restart, queried with `rate()`), while a gauge goes up and down (like memory usage). Pull scraping (`/metrics` every 15 s) detects dead instances automatically; push works for ephemeral batch jobs or massive agent fleets. `for: 2m` requires the breach to hold continuously for 2 minutes (`PENDING -> FIRING`), suppressing transient spike noise.
**Cross-questions to expect:** Why query a counter with `rate()` instead of raw value? How do you compute P99 latency across pods?
**Trap:** Averaging pre-computed pod quantiles (`avg(p99)`) instead of aggregating histogram buckets (`histogram_quantile(0.99, sum by (le) (rate(...)))`).

**[Medium] Explain Gorilla compression, recording rules, and the `PENDING -> FIRING` alert state machine.**
Gorilla exploits regular scrape intervals via delta-of-delta timestamp encoding (1–2 bits) and slow-changing floats via XOR encoding (~1.37 bytes/sample total), stored in immutable 2-hour columnar chunks. Recording rules pre-materialize frequent expensive PromQL expressions at ingest time so N dashboard viewers hit one pre-computed series. Alertmanager moves `INACTIVE -> PENDING` on initial breach, promotes to `FIRING` after `for`, and suppresses cascades via inhibition and maintenance silences.
**Cross-questions to expect:** Why do chunks need to be immutable for Gorilla compression? How does Thanos stitch hot SSD + cold S3 queries?
**Trap:** Caching PromQL HTTP responses alone instead of materializing predictable aggregations via recording rules.

**[Hard] Design cardinality protection without unbounded memory, scale TSDB past one node, and build self-monitoring.**
Exact distinct-series tracking reproduces the OOM you are guarding against. Use HyperLogLog (~12 KB/metric/hour) to detect runaway metric cardinality and Count-Min Sketch (~40 KB, one-sided never-undercounting error) to pinpoint the exact culprit label (`user_id`), shedding excess samples at the gateway before the TSDB dies. Scale past one Prometheus node by sharding scrape/ingest across stateless collectors -> Kafka -> Flink multi-resolution rollups -> Thanos/Cortex/VictoriaMetrics with S3 object storage for sealed 2-hour chunks and an in-memory hot tier for sub-second alert evaluation. Run anomaly detection via seasonal baselines (comparing current 5 m `rate()` against same-hour-last-week mean +/- 3 sigma) and guard the monitor itself via an external DeadManSwitch heartbeat.
**Cross-questions to expect:** Why does CMS's one-sided error guarantee make it safe for top-talker enforcement? How do you handle multi-region monitoring during a cross-region partition?
**Trap:** Running exact `HashSet` cardinality tracking inside the ingest proxy—turning the safeguard itself into the OOM trigger.

## 7. Takeaways & Connections

- Cardinality control is survival: measure total series with **HLL** and isolate top-talker labels with **CMS** in bounded constant memory.
- Gorilla compression (`delta-of-delta + XOR`) achieves ~10x savings because 2-hour chunks are columnar and immutable—which also enables `mmap` scans and S3 tiering.
- Pre-aggregate predictable queries with recording rules (`O(series)`) and high-rate streams with multi-resolution rollups (10 s -> 1 m -> 1 h).
- Suppress noise on three distinct axes: `for` duration (temporal), inhibition (causal cascades), and silences (planned maintenance), backed by an external watchdog.

Related: [Observability](../../04-advanced-topics/02-system-reliability/01-observability.md), [Telemetry & Tracing](../../04-advanced-topics/02-system-reliability/03-telemetry-tracing.md), [Stream Processing](../../04-advanced-topics/01-distributed-architecture/05-stream-processing.md), [Cassandra Internals](../../04-advanced-topics/03-internals/05-cassandra-internals.md), [Stream vs Batch](../../04-advanced-topics/03-internals/12-stream-vs-batch.md), [Probabilistic structures lab](../../labs/05_probabilistic_structures.py), [Bloom Filter](../../02-building-blocks/02-performance/04-bloom-filter.md), [Ad Click Aggregator](ad-click-aggregator.md), [Distributed Job Scheduler](distributed-job-scheduler.md). Frameworks: [HLD Template](../../07-interview-templates/01-frameworks/01-hld-template.md), [Capacity Estimation](../../07-interview-templates/02-cheat-sheets/02-capacity-estimation.md), [Trade-offs Cheat Sheet](../../07-interview-templates/02-cheat-sheets/01-trade-offs-cheat-sheet.md).
