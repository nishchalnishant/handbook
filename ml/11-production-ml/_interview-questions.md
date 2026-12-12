---
module: "11 — Production ML"
topic: "Interview Questions"
subtopic: "Tiered Easy, Medium, and Hard Production ML Q&As Across 01–09"
prerequisites: ["README.md"]
difficulty: "intermediate"
tags: ["production-ml", "interview-questions", "mlops", "feature-store", "streaming", "governance"]
status: "unread"
---
# Production ML — Interview Questions

Cross-lesson rapid-drill bank aligned to [`01`–`09`](README.md). For system design case-study walkthroughs, see [`../13-system-design/README.md`](../13-system-design/README.md).

---

## Easy

### Q1: How does MLOps differ from DevOps, and what four artifacts must you pin to reproduce a model?
DevOps ships deterministic code binaries; MLOps versions **data** and **models** alongside code and guards against **silent `200 OK` behavioral decay** when real-world distributions shift without any code change. Full reproducibility requires pinning: (1) Git commit SHA, (2) immutable training data snapshot (DVC hash or Iceberg/Delta snapshot ID), (3) container/environment digest, and (4) hyperparameters + RNG seeds. (See [01 — MLOps Lifecycle & Monitoring](01-mlops-lifecycle-and-monitoring.md).)

### Q2: Compare Shadow, Canary, and Blue-Green deployments for ML models.
- **Shadow:** Runs asynchronously on 100% of traffic without returning outputs to users ($0\%$ exposure, $2\times$ compute, no user reaction metric).
- **Canary:** Routes a deterministic user-hashed slice ($1\%\to 5\%\to 25\%\to 100\%$), measuring real user guardrails cheaply.
- **Blue-Green:** Maintains two full environments for instant load-balancer cutover ($2\times$ standing infra, $100\%$ instant exposure on switch). (See [02 — Deployment Patterns](02-deployment-patterns.md).)

### Q3: What are the four components of a Feature Store, and why can't one database serve both training and inference?
(1) **Offline Store** (columnar historical snapshots for point-in-time joins), (2) **Online Store** (key-value cache like Redis/DynamoDB for $<5\text{ ms}$ lookups), (3) **Feature Registry** (canonical definitions, schemas, owners), and (4) **Transformation Layer** (batch/streaming compute). Training executes analytical scans over billions of historical rows (OLAP), while serving executes low-latency single-entity lookups (OLTP). (See [06 — Feature Store Architecture](06-feature-store-architecture.md).)

### Q4: What belongs inside a registered Model Bundle besides weights, and what does `Staging -> Production -> Archived` enable?
Bundle weights + serialized preprocessing transforms (`Pipeline`/ONNX) + input/output schema signature + data/code/env lineage + reference PSI bin edges. Archiving prior champions (`archive_existing_versions=True`) rather than deleting them enables deterministic $<60\text{ s}$ rollback without retraining. (See [08 — Model Registry & Versioning](08-model-registry-and-versioning.md).)

### Q5: How do data drift, prediction drift, and concept drift differ?
**Data drift** shifts input $P(X)$ (detectable in hours via PSI/KS without labels); **prediction drift** shifts output scores $P(\hat{Y})$ (detectable in minutes–hours); **concept drift** shifts $P(Y \mid X)$ (only confirmed once ground-truth labels arrive, or via streaming error detectors like ADWIN). (See [01](01-mlops-lifecycle-and-monitoring.md), [09](09-production-diagnosis-playbook.md).)

---

## Medium

### Q6: Why do naive quantile-binned PSI implementations crash on zero-inflated features, and what governance bug hides a pure location shift?
1. On sparse/zero-inflated features (`85%` zeros), `np.quantile(ref, linspace(0,1,11))` produces repeated `0.0` breakpoints that fail `np.histogram` / `pd.qcut`—fix by deduplicating with `np.unique` and anchoring `[-inf, +inf]` tails ([02](02-deployment-patterns.md)).
2. Inside validation gates, recomputing bin edges on the *current* batch instead of reusing locked **reference** training bin edges assigns equal counts per quantile bucket on both sides, outputting $\text{PSI} \approx 0.0$ even under a $+100$ shift ([03](03-model-governance.md)).

### Q7: Explain SCD Type 1 vs. SCD Type 2 and how `AS OF` joins prevent training leakage.
**SCD Type 1** mutates dimension rows in place, overwriting past user attributes (so historical labels accidentally see today's `enterprise` tier). **SCD Type 2** appends versioned `(valid_from, valid_to)` intervals, allowing a sorted $O((N + M)\log M)$ `AS OF` join (`valid_from <= label_ts < valid_to`) that reconstructs the exact feature state visible at decision time. (See [05 — Data Engineering Pipelines](05-data-engineering-pipelines.md).)

### Q8: How do Flink event-time watermarks, allowed lateness, and side-output DLQs handle out-of-order mobile events?
Window strictly on source `event_time` rather than server arrival time. A watermark $W = \max(\text{event\_time}) - \Delta_{\text{tol}}$ triggers timely window emission; bounded `allowed_lateness` accepts stragglers to emit retroactive Redis upserts; events beyond allowed lateness route to a side-output DLQ for offline reconciliation—preventing unbounded RocksDB state growth. (See [04 — Real-Time & Streaming ML](04-real-time-and-streaming-ml.md).)

### Q9: Why does wrapping a FAISS delta index with `IndexIDMap2` matter, and what breaks in naive FP32-to-`int8` embedding quantization?
Calling `delta_index.add(vecs)` ignores external `item_ids`, assigning sequential `0..k` IDs that collide with base-index IDs on updates/merges; `IndexIDMap2` + `add_with_ids` + tombstones preserve authoritative external IDs. Meanwhile, scaling `[min, max]` by `1/255` and casting to signed `np.int8` (`[-128, 127]`) wraps values $\ge 128$ negative—use symmetric `[-127, 127]` `int8` or affine `[0, 255]` `uint8`. (See [07 — Embedding Pipelines](07-embedding-pipelines-for-search-recsys.md).)

### Q10: Your Airflow backfill failed mid-partition and retried, duplicating rows. How do you make ML ETL idempotent?
Never run blind `APPEND`. Write to a staging prefix and execute an atomic partition-scoped overwrite (`replaceWhere` / `MERGE`) inside Iceberg or Delta Lake so retries produce identical partition state and readers never see partial writes. (See [05 — Data Engineering Pipelines](05-data-engineering-pipelines.md).)

---

## Hard

### Q11: Offline AUC is 0.85 (temporal split), yet live A/B CTR is flat and p99 latency jumped 80 ms $\to$ 350 ms with p50 flat. Diagnose both.
Flat p50 with a $4.3\times$ p99 jump points to a **tail/inter-span bottleneck** (Redis hot-key saturation, GC pauses, un-capped dependency timeouts, or connection-pool queueing)—cap dependency timeouts at ~10% of SLA behind a circuit breaker. Flat A/B CTR despite clean temporal offline AUC points to **candidate-pool mismatch** (Stage 1 retrieval changed the candidate distribution), **session substitution ceilings**, **probability miscalibration**, or **A/B statistical underpowering / SRM**. (See [09 — Production Diagnosis Playbook](09-production-diagnosis-playbook.md), [04](04-real-time-and-streaming-ml.md).)

### Q12: How do you satisfy GDPR Art. 17 erasure and Art. 22 explainability alongside 7-year FCRA financial audit retention and EU AI Act High-Risk rules?
Separate mutable personal stores from immutable audit records: (1) delete raw PII from lakes/feature stores and trace affected models via dataset hashes (using influence assessment or **SISA** sharded retraining for material weights); (2) emit TreeSHAP explanations over encrypted feature snapshots stored in an append-only WORM audit log keyed by **HMAC-SHA256** pseudonymized IDs (documenting the GDPR Art. 17 vs. FCRA statutory retention exemption); and (3) enforce all 4 approval gates (CI, owner attestation, independent SR 11-7 compliance, pre-agreed business rollback SLOs). (See [03 — Model Governance](03-model-governance.md).)

### Q13: Your CT pipeline auto-promoted a buggy model, rolled back, and then re-promoted a new buggy build over the same corrupt upstream data. Fix the loop.
Enforce three structural breakers: (1) **Pre-training data contracts** (abort CT before `train()` if null rates, schemas, or partition row counts fail); (2) **Debounced rollback + registry auto-promote lock** (require 3 consecutive breached windows to roll back, then lock automatic `Staging -> Production` transitions until human post-mortem sign-off); and (3) **Immutable version-pinned serving manifests** rather than mutable `Production` pod tags. (See [01](01-mlops-lifecycle-and-monitoring.md), [02](02-deployment-patterns.md), [08](08-model-registry-and-versioning.md).)
