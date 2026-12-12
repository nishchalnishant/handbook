---
module: "11 — Production ML"
topic: "Real-Time and Streaming ML Systems"
subtopic: "SLA Latency Budgeting, Kafka/Flink Event-Time Watermarks, Windows, Backpressure, Two-Stage Serving, and Fallbacks"
prerequisites: ["02-deployment-patterns.md"]
difficulty: "intermediate"
tags: ["real-time-ml", "streaming", "kafka", "flink", "watermarks", "backpressure", "latency-budget", "circuit-breaker"]
status: "unread"
---
# Real-Time and Streaming ML Systems

```mermaid
flowchart LR
    EV["Events (Txns / Clicks)"] --> K["Kafka (Keyed / Salted Partitions)"]
    K --> F["Flink (Event-Time Watermarks + Tumbling/Sliding Windows)"]
    F -->|"Late Beyond Watermark"| DLQ["Side-Output DLQ (Offline Reconcile)"]
    F -->|"Idempotent Upsert <5ms"| REDIS["Online Store (Redis / Cassandra)"]
    REQ["Live Request (<100ms SLA)"] --> API["Serving API (Budget + Circuit Breaker)"]
    API -->|"10ms Timeout"| REDIS
    API -->|"Stage 1: ANN / Light Ranker"| RET["Candidate Gen (<10ms)"]
    RET -->|"Stage 2: Cross-Encoder / GBDT"| RANK["Final Scorer (<25ms)"]
    RANK --> LOG["Async Feature + Score Log -> Kafka"]
```

## 1. The Problem & Intuition

Batch ML scores users once a night, which is useless when a stolen credit card makes six rapid transactions inside 90 seconds or a user clicks three hiking boots in one session. Moving to real-time serving solves freshness, yet immediately exposes four coupled systems failures:
1. **Tail-latency compounding:** An SLA of 100 ms p99 easily blows past 250 ms if feature lookup, two-stage retrieval+ranking, network hops, and GC pauses stack sequentially without strict per-stage budgets.
2. **Out-of-order streams & hot keys:** Mobile clients drop offline and deliver click events 10 minutes late; if you window by server arrival time (*processing time*) or drop late events silently, velocity features diverge wildly from offline training.
3. **Dual-write inconsistency & cascading failure:** Updating Redis and Kafka independently splits state on partial failure, and synchronous waiting on a slow feature store stalls every worker thread under backpressure.

**The core insight:** real-time ML requires **strict latency budgeting (Little's Law + 10% timeout caps)**, **event-time streaming with watermarks and side-output reconciliation**, **single-source event-sourcing (Kafka-first)** to kill dual-write skew, and a **graceful degradation hierarchy** so downstream hiccups never cause 503 storms.

---

## 2. First-Principles Mechanics

### Latency Tiers, Budget Decomposition & Little's Law

| Tier | p99 Target | Typical Pattern | Engineering Cost Multiplier |
|---|---|---|---|
| **Ultra-Low Latency** | $< 10\text{ ms}$ | In-process ONNX/GBDT, pre-assembled Redis vectors, zero cross-service hops | $10\text{–}50\times$ batch |
| **Online Two-Stage Serving** | $< 80\text{–}100\text{ ms}$ | Two-tower ANN retrieval ($\sim 10\text{ ms}$) + Cross-encoder/GBDT ranker ($\sim 25\text{ ms}$) + Redis batch read ($\sim 5\text{ ms}$) | $5\text{–}10\times$ batch |
| **Soft Real-Time / Async** | $200\text{ ms}\text{–}1\text{ s}$ | Stream precomputed predictions cached per entity; sync fallback on cache miss | $2\text{–}5\times$ batch |

Note a subtle statistical trap: **end-to-end p99 is larger than the sum of stage medians**, yet smaller than summing worst-case stage p99s only if stages are independent; if a shared Redis pressure spike or GC pause correlates stages, tail latencies compound multiplicatively. Budget each dependency strictly (e.g., set Redis socket timeout to $\sim 10\%$ of total SLA) and size worker concurrency via **Little's Law**:

$$N_{\text{workers}} = \lambda_{\text{TPS}} \cdot W_{\text{latency (s)}} \cdot (1 + \text{headroom})$$

### Kafka Partitioning, Delivery Guarantees & Flink Windows

- **Partitioning & Hot Keys:** Keying Kafka by `user_id` preserves per-user event ordering for stateful Flink aggregations, but one high-volume merchant or bot generating 10,000 events/s saturates a single partition. Fix via **salted composite keys** (`hash(user_id) + "_" + (seq % S)`) with two-stage partial-then-global aggregation.
- **Delivery Semantics:** *At-most-once* drops data on crash; *Exactly-once* (Flink Chandy-Lamport snapshots + transactional Kafka sinks) adds $2\text{–}3\times$ latency/checkpoint overhead—reserve it for financial counters. For most ML velocity features, **at-least-once + idempotent upserts** keyed by `(event_id, window_end)` delivers low latency without double counting.
- **Event-Time vs. Processing-Time & Watermarks:** Always window on **client/source `event_time`**, never broker arrival time. A **watermark** $W(t) = \max(\text{event\_time}) - \Delta_{\text{tol}}$ declares how long Flink waits for out-of-order arrivals before emitting a window:
  - **Tumbling window (`TUMBLE`, e.g., 5 min):** Non-overlapping fixed buckets; cheap state footprint.
  - **Sliding/Hopping window (`HOP`, e.g., 1 h span, 1 min slide):** Smooth rolling velocity; $60\times$ overlapping pane updates unless split into incremental 1-min sub-panes.
  - **Allowed lateness + Side output:** Events arriving after watermark but within allowed lateness emit updated feature snapshots; stragglers beyond allowed lateness route to a **Dead Letter Queue / side output** for offline batch reconciliation instead of `/dev/null` or unbounded RocksDB state growth.

### Backpressure, Dual-Write Consistency & Graceful Degradation

When downstream Redis writes or model inference slows down, Kafka consumer lag climbs and Flink backpressure propagates upstream to sources. Protect serving with:
1. **Event-sourcing (Kafka-first) or CDC (Debezium Outbox):** Never dual-write directly from the app to both Redis and Kafka; let the app emit once to Kafka (or DB WAL) and let Flink materialize Redis projections asynchronously.
2. **5-Level Serving Fallback Ladder:** (1) Primary online features + full ranker $\to$ (2) Last-known cached prediction within safe TTL (never for fraud) $\to$ (3) In-process lightweight fallback model using request-only features $\to$ (4) Deterministic business rules $\to$ (5) Safe default action (`review` / `allow` per risk policy).
3. **Log-and-Train Parity:** Emit the exact feature vector assembled at inference time asynchronously to Kafka (`features_snapshot`) so offline training joins delayed labels against the exact live bits served—eliminating batch-vs-stream window skew.

---

## 3. Worked Numerical / Trace Example

Let us size a **two-stage recommendation/fraud API** targeting **10,000 QPS** with **p99 $< 100\text{ ms}$**, and trace a late-arriving streaming event.

**1. End-to-End 100 ms Latency Budget:**
- Client $\leftrightarrow$ Edge LB + gRPC hop: $8\text{ ms}$
- Batched Redis pipeline lookup (user + 50 candidate item keys; timeout capped at $10\text{ ms}$): $6\text{ ms}$
- Stage 1 Two-Tower ANN retrieval (top 200 out of 10M items via HNSW): $8\text{ ms}$
- Feature vector assembly (NumPy pre-allocated buffer): $2\text{ ms}$
- Stage 2 Batched ONNX/TensorRT Cross-Encoder/GBDT ranker (200 candidates): $22\text{ ms}$
- Business policy filter + async Kafka prediction log (non-blocking): $3\text{ ms}$
- **Expected sum:** $8 + 6 + 8 + 2 + 22 + 3 = \mathbf{49\text{ ms}}$ $\implies$ **51 ms tail buffer** before hitting the 100 ms p99 ceiling.

**2. Little's Law Concurrency & Connection Pool Sizing:**
At $\lambda = 10{,}000\text{ QPS}$ and average end-to-end service time $W = 0.049\text{ s}$ with $50\%$ burst headroom:
$$N_{\text{workers}} = 10{,}000 \times 0.049 \times 1.5 = \mathbf{735\text{ concurrent worker slots}}$$
For the Redis feature store ($W_{\text{redis}} = 0.006\text{ s}$), minimum active connections $= 10{,}000 \times 0.006 = 60$; with $2.5\times$ burst headroom, configure **150 pooled connections** across serving pods.

**3. Event-Time Watermark Trace:**
Suppose a Flink 5-minute tumbling window `[10:00, 10:05)` uses watermark tolerance $\Delta_{\text{tol}} = 15\text{ s}$ and allowed lateness $= 60\text{ s}$:
- Event $e_1$ (`event_time = 10:04:50`) arrives at `10:04:52` $\to$ advances max seen time to `10:04:50`, watermark $= 10:04:35$.
- Event $e_2$ (`event_time = 10:05:20`) arrives at `10:05:21` $\to$ watermark advances to $10:05:20 - 15\text{ s} = \mathbf{10:05:05} \ge 10:05:00$. Window `[10:00, 10:05)` fires and writes `txn_count_5min` to Redis!
- Mobile user exits subway and delivers $e_3$ (`event_time = 10:04:40`) at `10:05:45`: since $10:05:45$ is still within the 60 s allowed lateness (`< 10:06:00` firing horizon), Flink updates the window state and emits a corrected Redis upsert for future predictions; any event arriving after `10:06:00` routes to the side-output DLQ for batch training reconciliation.

---

## 4. Minimal Production / Reference Pattern

```python
from __future__ import annotations

import math
from dataclasses import dataclass, field
from typing import Dict, List, Tuple


def littles_law_capacity(target_qps: float, latency_ms: float, headroom_factor: float = 1.5) -> int:
    """Compute required concurrent slots (or pool connections) via N = lambda * W."""
    if target_qps <= 0 or latency_ms <= 0:
        raise ValueError("target_qps and latency_ms must be positive")
    return math.ceil(target_qps * (latency_ms / 1000.0) * headroom_factor)


@dataclass
class EventTimeTumblingWindow:
    """Minimal event-time tumbling window with watermark firing and late-event side output."""
    window_size_s: int = 300
    watermark_tol_s: int = 15
    allowed_lateness_s: int = 60
    max_event_time: int = 0
    buckets: Dict[Tuple[str, int], int] = field(default_factory=dict)
    emitted_windows: set[Tuple[str, int]] = field(default_factory=set)
    side_output_dlq: List[Tuple[str, int, int]] = field(default_factory=list)

    def ingest(self, user_id: str, event_time_s: int) -> str:
        self.max_event_time = max(self.max_event_time, event_time_s)
        watermark = self.max_event_time - self.watermark_tol_s
        win_start = (event_time_s // self.window_size_s) * self.window_size_s
        win_end = win_start + self.window_size_s
        key = (user_id, win_start)

        if watermark > win_end + self.allowed_lateness_s:
            self.side_output_dlq.append((user_id, event_time_s, win_start))
            return "routed_to_dlq"

        self.buckets[key] = self.buckets.get(key, 0) + 1
        if watermark >= win_end:
            status = "late_recompute_upsert" if key in self.emitted_windows else "emitted"
            self.emitted_windows.add(key)
            return status
        return "buffered"


def serve_with_degradation(
    primary_feature_fetch,
    primary_model,
    fallback_model,
    request_payload: dict,
) -> dict:
    """Execute strict fallback ladder when online feature store or primary model degrades."""
    try:
        features = primary_feature_fetch(request_payload["user_id"])
        score = float(primary_model(features))
        return {"score": score, "tier": "primary"}
    except TimeoutError:
        score = float(fallback_model(request_payload))
        return {"score": score, "tier": "degraded_inprocess_fallback"}
    except Exception:
        return {"score": 0.5, "tier": "safe_default_rule"}


if __name__ == "__main__":
    print("Workers for 10k QPS @ 49ms:", littles_law_capacity(10_000, 49.0))
    print("Redis pool for 10k QPS @ 6ms (2.5x):", littles_law_capacity(10_000, 6.0, headroom_factor=2.5))

    win = EventTimeTumblingWindow(window_size_s=300, watermark_tol_s=15, allowed_lateness_s=60)
    print("e1 (10:04:50):", win.ingest("u1", 290))
    print("e2 (10:05:20):", win.ingest("u1", 320))
    print("e3 late within lateness (10:04:40):", win.ingest("u1", 280))
    print("e4 too late (10:00:10 when max=10:07:00):", win.ingest("u1", 420), win.ingest("u1", 10))
    print("DLQ count:", len(win.side_output_dlq))
```

---

## 5. Failure Modes, Tradeoffs & Reality

| Failure Mode | Symptom | Root Cause | Fix |
|---|---|---|---|
| **Processing-time window skew** | Live velocity counts diverge sharply from offline backfills | Flink grouped by ingestion wall-clock time instead of source `event_time` | Window strictly on `event_time` with explicit watermarks and side-output DLQ |
| **Hot Kafka partition stall** | Consumer lag spikes on partition 3 while other 31 partitions sit idle | Partitioning by `user_id` or `merchant_id` hits a power-user/bot skew | Salt high-volume keys (`key + "_" + (seq % N)`) and merge partial aggregates |
| **Silent feature staleness** | Kafka broker metrics green, yet fraud precision erodes over hours | Unmonitored consumer lag or backpressure stalled Redis feature writes | Alert on `kafka_consumer_lag` + `feature_age_seconds`; include age feature in model |
| **Dual-write split brain** | Redis holds new velocity count while downstream audit Kafka topic missed event | App wrote to Redis and Kafka in two separate non-atomic calls | Adopt **Event Sourcing** (Kafka-first) or **CDC / Outbox** from single DB WAL |
| **Additive p99 miscalculation** | Component p99s look fine, end-to-end p99 doubles SLA | Unbounded retries, connection-pool queueing, or correlated GC pauses | Enforce 10% dependency timeout caps, circuit breakers, and end-to-end tracing |

**What breaks first in practice:** **ignoring Kafka consumer lag and backpressure under burst traffic.** Brokers report 100% availability while Flink checkpoints pile up behind a hot partition or slow Redis sink—silently feeding 20-minute-old features to a real-time fraud model that still returns HTTP `200 OK` in 15 ms.

---

## 6. Interview Angles

### [Easy] Compare Kafka delivery semantics (at-most-once, at-least-once, exactly-once) for ML feature pipelines.
*At-most-once* commits offsets before processing, risking silent event loss; *at-least-once* retries on failure, risking duplicate counts; *exactly-once* coordinates Flink distributed state snapshots (Chandy-Lamport) with transactional Kafka sinks, costing $2\text{–}3\times$ latency and checkpoint overhead. For most ML feature pipelines, **at-least-once paired with idempotent writes** (deduplicating/upserting by deterministic `event_id` or window key) is the pragmatic sweet spot, reserving true distributed exactly-once for financial ledgers or strict billing counters.

**Cross-questions to expect:**
- *Does enabling `acks=all` on a Kafka producer give you end-to-end exactly-once?* — No; `acks=all` + idempotent producer prevents broker duplicates, but true end-to-end exactly-once requires the consumer/stream engine (Flink) and sink to participate in atomic transactions.
- *When would you pick Kafka Streams vs. Flink vs. Spark Structured Streaming?* — Kafka Streams for simple stateless/local-state transforms inside a JVM app; Flink for complex low-latency stateful windowing; Spark Streaming for micro-batch ($>100\text{ ms}$) teams standardized on Spark.

**Trap:** Claiming "Kafka handles exactly-once automatically"—exactly-once is an end-to-end property of source, processor, and sink together.

### [Medium] A mobile user clicks an ad inside a subway tunnel and the event arrives 12 minutes late. How does your streaming feature pipeline handle it without blowing memory or losing data?
Use **event-time processing** with **watermarks** and **bounded allowed lateness**:
1. Window aggregations on the client's `event_time` (not server arrival time).
2. Configure a watermark tolerance (e.g., $\Delta = 15\text{ s}$) to emit timely online features with minimal lag, plus a bounded **allowed lateness** (e.g., 15 minutes) during which late arrivals update state and emit a retroactive Redis upsert for subsequent requests.
3. Route events arriving *after* allowed lateness to a **side-output Dead Letter Queue (DLQ)** archived to the data lake—preventing unbounded RocksDB window state while preserving raw events for offline backfill and training reconciliation.

**Cross-questions to expect:**
- *If the retroactive update changes the feature after the ad request was already scored, does that break training?* — Only if you train on *recomputed* historical features instead of logging the *actual served snapshot* at decision time! Log-and-train records what the model actually saw.
- *Why not set allowed lateness to 7 days so nothing ever hits the DLQ?* — Holding 7 days of active open window state per user in Flink RocksDB explodes memory/disk state and checkpoint duration.

**Trap:** Using processing-time windows, which attributes a 12-minute-old subway click to the current minute and corrupts velocity signals.

### [Hard] Design a two-stage recommendation / fraud API serving 10,000 QPS under an 80 ms p99 SLA when your online feature store experiences 300 ms tail spikes.
Combine strict **budgeting, batching, isolation, and degradation**:
1. **Stage latency budget:** Cap Redis batch-pipeline fetch at **8 ms timeout** (using 150+ pooled connections per Little's Law), HNSW/IVF ANN retrieval at **8 ms**, feature assembly at **2 ms**, and TensorRT/ONNX batched ranker at **22 ms** (~40 ms typical, leaving ~40 ms p99 headroom).
2. **Protect against the 300 ms Redis spike:** Wrap Redis inside a **Circuit Breaker** (trip `OPEN` after consecutive 8 ms timeouts) falling back to an in-process LRU cache of non-volatile user profile features or a degraded request-only baseline model—never block threads waiting 300 ms.
3. **Eliminate dual-write and train-serve skew:** Compute streaming velocity features via Kafka $\to$ Flink (event-time windows + idempotent Redis upserts), and log served feature vectors asynchronously to Kafka so training replays exact live snapshots.

**Cross-questions to expect:**
- *How do you mitigate a hot-key Redis bottleneck if one viral item/merchant is queried 5,000 times/sec?* — Add a short-TTL (1–5 s) **in-process local cache** on serving workers for hot read-only item embeddings/features, or replicate hot keys across shards (`item_id#0..k`).
- *If the circuit breaker routes 15% of requests to the degraded fallback model, how do you stop that from silently tanking KPIs?* — Emit a `serving_fallback_rate` metric and page on $>1\%$ degraded traffic; circuit breakers buy uptime, not permanent invisibility.

**Trap:** Budgeting p99 as the sum of component p50s or adding 3 synchronous retries to an 8 ms Redis timeout (causing retry storms).

---

## 7. Takeaways & Connections

- **Window on event time, not arrival time:** Pair watermarks with bounded allowed lateness and a side-output DLQ to balance freshness, accuracy, and RocksDB state bounds.
- **Size concurrency with Little's Law and guard the tail:** Cap downstream feature timeouts at ~10% of SLA behind a circuit breaker and a 5-level fallback ladder.
- **Kill dual-write skew architecturally:** Use Kafka-first Event Sourcing or Debezium CDC, and log served feature snapshots asynchronously for training.
- **Next lesson:** [05 — Data Engineering Pipelines](05-data-engineering-pipelines.md) covers SCD Type 2, point-in-time `AS OF` joins, idempotent backfills, and Iceberg/Delta Lake storage.
