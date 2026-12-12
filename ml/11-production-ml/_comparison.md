---
module: "11 — Production ML"
topic: "Comparison Cheat Sheet"
subtopic: "Rapid Decision Tables Across Rollouts, Serving, Streaming, Lakehouses, Feature Stores, ANN, and Drift"
prerequisites: ["README.md"]
difficulty: "intermediate"
tags: ["production-ml", "comparison", "cheatsheet", "decision-tables"]
status: "unread"
---
# Production ML — Comparison Cheat Sheet

Rapid decision tables grounded across [`01`–`09`](README.md). For LLM-specific serving internals (PagedAttention, continuous batching, speculative decoding) and LLMOps, see [`../../ai-engineering/12-inference-serving-and-ai-infra/README.md`](../../ai-engineering/12-inference-serving-and-ai-infra/README.md) and [`../../ai-engineering/13-ai-architecture-and-llmops/README.md`](../../ai-engineering/13-ai-architecture-and-llmops/README.md).

---

## 1. Deployment & Experimentation Strategies

| Pattern | Traffic Exposure | Compute Cost | Rollback Speed | Causal Lift Signal? | Best Used When | Avoid When |
|---|---|---|---|---|---|---|
| **Shadow** | $0\%$ served (async copy) | $2\times$ inference | Instant | No | High-stakes validation ([`02`](02-deployment-patterns.md), [`03`](03-model-governance.md)) | Need user behavioral feedback |
| **Blue-Green** | Atomic $0\% \to 100\%$ | $2\times$ standing infra | Seconds (LB flip) | No | Low-risk internal models, atomic schema cutover | Unvalidated consumer rankers |
| **Canary** | $1\% \to 5\% \to 25\% \to 100\%$ | $\sim 1.05\times$ initially | Fast (dial to $0\%$) | Guardrails only | Standard user-facing rollouts | Ultra-low QPS lacking power |
| **A/B Test** | Deterministic hashed split | $1\times$ | Fast (stop test) | **Yes** | Proving business KPI lift (CTR, retention) | Network interference without clustering |
| **Bandit (Thompson)** | Adaptive traffic allocation | $1\times$ | Fast | Biased unless logged | Immediate reward + high cost of losing arm | Delayed labels (D30 retention) |

---

## 2. Serving Tiers & Consistency Patterns

| Pattern / Store | Latency Profile | Delivery / Consistency | Best Fit | Reference |
|---|---|---|---|---|
| **Batch Inference** | Minutes–hours | Snapshot overwrite | Daily churn, non-urgent recommendations | [01](01-mlops-lifecycle-and-monitoring.md), [02](02-deployment-patterns.md) |
| **Synchronous REST** | $20\text{–}100\text{ ms}$ | Request/response JSON | External APIs, debuggability | [02](02-deployment-patterns.md) |
| **Synchronous gRPC** | $< 10\text{–}25\text{ ms}$ | Protobuf binary + HTTP/2 | Internal high-QPS ranking/fraud calls | [02](02-deployment-patterns.md), [04](04-real-time-and-streaming-ml.md) |
| **Event Sourcing (Kafka $\to$ Flink $\to$ Redis)** | $< 1\text{ s}$ feature lag | At-least-once + idempotent upsert | ML streaming features (eliminates dual-write skew) | [04](04-real-time-and-streaming-ml.md) |
| **CDC (Debezium WAL $\to$ Kafka)** | $100\text{–}500\text{ ms}$ lag | Atomic at source DB | Financial ledgers where DB is strict source of truth | [04](04-real-time-and-streaming-ml.md) |

---

## 3. Data Engineering, Lakehouses & Feature Stores

| Choice | Architecture / Mechanism | Strengths | Avoid / Watch Out | Reference |
|---|---|---|---|---|
| **Lambda vs. Kappa** | Lambda = Batch + Speed; Kappa = Single Flink replay | Kappa avoids dual-codebase skew | Lambda needed when late data exceeds watermark/retention | [05](05-data-engineering-pipelines.md) |
| **Apache Iceberg vs. Delta Lake** | Snapshot + manifest ACID over Parquet | **Iceberg:** multi-engine (Trino/Spark/Flink) + hidden partitioning; **Delta:** Databricks Z-order | Never filter partitions via `DATE(ts)` UDFs (kills pruning) | [05](05-data-engineering-pipelines.md) |
| **SCD Type 1 vs. SCD Type 2** | Type 1 overwrites; Type 2 appends `valid_from/to` | **Type 2** prevents future leakage in historical joins | Type 1 silently destroys historical ML training parity | [05](05-data-engineering-pipelines.md) |
| **Redis vs. DynamoDB/Cassandra (Online FS)** | Redis = RAM ($<2\text{ ms}$ p99); DynamoDB/Cassandra = SSD/Disk ($5\text{–}10\text{ ms}$) | Redis for hot scalar velocity; DynamoDB/Cassandra for TBs/embeddings | Set TTLs on Redis; monitor `feature_age_seconds` | [06](06-feature-store-architecture.md) |
| **Feast (OSS) vs. Managed (Tecton) vs. dbt-only** | Feast = pluggable OSS; Managed = turnkey streaming | dbt-only for 1–2 batch models; Feast $<100\text{ TB}$; Managed $>100\text{ TB}$ | Do not bypass Feature Registry with inline notebook SQL | [06](06-feature-store-architecture.md) |

---

## 4. Retrieval Indices, Model Registries & Drift Detectors

| Category | Option | Key Advantage | Critical Failure / Gotcha | Reference |
|---|---|---|---|---|
| **ANN Index** | **HNSW** vs. **IVF-PQ** vs. **ScaNN** | HNSW = fastest/high recall in RAM; IVF-PQ = $32\times$ memory cut; ScaNN = fast x86 SIMD | Must use `IndexIDMap2` for updates; re-normalize after PCA; match `int8` vs `uint8` bounds | [07](07-embedding-pipelines-for-search-recsys.md) |
| **Model Registry** | **MLflow** vs. **Unity Catalog** vs. **W&B** | MLflow = OSS portable; Unity = unified data+model ACLs; W&B = DL tracking | Bundle transforms + signature + data hash + ref PSI edges; archive prior champions | [08](08-model-registry-and-versioning.md), [03](03-model-governance.md) |
| **Drift Metric** | **PSI** vs. **KS $D$** vs. **ADWIN** | PSI = binned effect-size trigger ($>0.25$); KS = continuous CDF; ADWIN = online label stream | Lock reference PSI bins; deduplicate zero-inflated quantiles; never alert on KS p-values at scale | [01](01-mlops-lifecycle-and-monitoring.md), [02](02-deployment-patterns.md), [03](03-model-governance.md), [09](09-production-diagnosis-playbook.md) |

---

## 5. Quick Lesson Cross-Reference

| Topic | Lesson |
|---|---|
| MLOps maturity, CT/CD, drift & Evidently `Report` | [01 — MLOps Lifecycle & Monitoring](01-mlops-lifecycle-and-monitoring.md) |
| Shadow, canary, blue-green, A/B power, zero-inflated PSI | [02 — Deployment Patterns](02-deployment-patterns.md) |
| EU AI Act, SR 11-7, 4 gates, WORM audit logs, reference-locked PSI | [03 — Model Governance](03-model-governance.md) |
| SLA budgets, Kafka/Flink watermarks, backpressure, circuit breakers | [04 — Real-Time & Streaming ML](04-real-time-and-streaming-ml.md) |
| SCD Type 2, `AS OF` joins, idempotent backfills, Iceberg/Delta | [05 — Data Engineering Pipelines](05-data-engineering-pipelines.md) |
| Online/offline stores, streaming materialization, parity checks | [06 — Feature Store Architecture](06-feature-store-architecture.md) |
| Batch encoding, `int8`/`uint8` scalar quantization, `IndexIDMap2` deltas | [07 — Embedding Pipelines for Search & RecSys](07-embedding-pipelines-for-search-recsys.md) |
| Release bundles, semantic versioning, rollback circuit breakers | [08 — Model Registry & Versioning](08-model-registry-and-versioning.md) |
| Incident triage tree, silent `200 OK` decay, tail latency spikes | [09 — Production Diagnosis Playbook](09-production-diagnosis-playbook.md) |
