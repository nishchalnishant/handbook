---
module: "11 — Production ML"
topic: "Revision Card"
subtopic: "10-Minute Pre-Interview Checklist Across Production ML (01–09)"
prerequisites: ["README.md"]
difficulty: "intermediate"
tags: ["production-ml", "revision", "cheatsheet", "mlops"]
status: "unread"
---
# Production ML — 10-Minute Revision Card

High-density checklist indexed to [`01`–`09`](README.md).

---

## Mental Model: Software + Decay + Silent Failure

Software rarely breaks without code edits. Production ML breaks silently with **`200 OK`** because data distributions, upstream schemas, feature freshness, and label semantics shift continuously.

**Closed-Loop Spine:** Versioned Data + Contract $\to$ Reproducible Train $\to$ 4-Gate Registry $\to$ Shadow/Canary $\to$ 3-Layer Drift Telemetry $\to$ Triage (Fix Pipeline vs. Rollback vs. Retrain)

---

## Core Checklists (`01`–`09`)

| Lesson | Non-Negotiable Invariant | Classic Trap to Avoid |
|---|---|---|
| **[01 — MLOps & Monitoring](01-mlops-lifecycle-and-monitoring.md)** | Pin Git SHA + data snapshot + container digest + seeds; monitor inputs, scores, and delayed labels; use modern `evidently.report.Report` | Retraining blindly on corrupt upstream data; alerting on KS $p$-values at scale instead of effect size |
| **[02 — Deployment Patterns](02-deployment-patterns.md)** | Shadow (0% risk, isolated compute) $\to$ User-hashed Canary + SRM check $\to$ Debounced rollback; deduplicate zero-inflated PSI bins with `np.unique` | Blue-green for unvalidated consumer rankers; graduating canary on CPU/5xx alone |
| **[03 — Model Governance](03-model-governance.md)** | EU AI Act tiering at kickoff, SR 11-7 independent validation, HMAC audit logs + snapshots, **lock PSI bin edges on training reference** | Recomputing PSI histogram bins on live batches (hides $+100$ shift); deleting retired weights |
| **[04 — Real-Time & Streaming](04-real-time-and-streaming-ml.md)** | Window on `event_time` + watermarks + DLQ; size concurrency via Little's Law; 10% dependency timeout behind circuit breaker | Processing-time windows; dual-writing Redis + Kafka from app; additive p50 budgeting |
| **[05 — Data Engineering](05-data-engineering-pipelines.md)** | SCD Type 2 `(valid_from, valid_to)`; atomic partition overwrites (`replaceWhere` / `MERGE`); filter raw partition columns | SCD Type 1 overwrites; blind `APPEND` retries; `WHERE YEAR(ts) = ...` disabling pruning |
| **[06 — Feature Stores](06-feature-store-architecture.md)** | Single Registry definition $\to$ Iceberg Offline (`AS OF` join) + Redis/DynamoDB Online; run daily KS + segment parity tests | Assuming shared code stops runtime timeout/TTL skew; storing huge embeddings in Redis RAM |
| **[07 — Embedding Pipelines](07-embedding-pipelines-for-search-recsys.md)** | L2-normalize after PCA; `int8` `[-127, 127]` or `uint8` `[0, 255]`; `faiss.IndexIDMap2` + `add_with_ids` + tombstones | Casting `[0, 255]` into `np.int8`; sequential `delta.add()` ID collisions; mixing encoder versions |
| **[08 — Model Registry](08-model-registry-and-versioning.md)** | Bundle weights + transforms + schema + data hash; `archive_existing_versions=True`; lock auto-promote after rollback | Serving raw `.pkl` separately from scalers; pods loading mutable `Production` alias at boot |
| **[09 — Diagnosis Playbook](09-production-diagnosis-playbook.md)** | Roll back recent broken deploy first; check onset (sudden vs. gradual), label-join rate, null spike, then drift | Jumping straight to retraining before verifying label pipeline and feature null rates |

---

## Key Thresholds & Formulas

- **PSI:** $< 0.10$ stable · $0.10\text{–}0.25$ monitor · $> 0.25$ significant shift (always using reference-locked bin edges).
- **Little's Law:** $N_{\text{workers}} = \lambda_{\text{QPS}} \cdot W_{\text{latency (s)}} \cdot \text{headroom}$.
- **Timeout rule:** Cap external feature-store call timeout at $\sim 10\%$ of total serving p99 SLA.
- **LLM Serving Bridge:** For PagedAttention, continuous batching, speculative decoding, and LLMOps evals, jump to [`../../ai-engineering/12-inference-serving-and-ai-infra/README.md`](../../ai-engineering/12-inference-serving-and-ai-infra/README.md) and [`../../ai-engineering/13-ai-architecture-and-llmops/README.md`](../../ai-engineering/13-ai-architecture-and-llmops/README.md).
