---
module: "11 — Production ML"
topic: "Overview"
subtopic: "MLOps, Deployment Patterns, Governance, Streaming, Data Engineering, Feature Stores, Embeddings, Registry, and Diagnosis"
prerequisites: ["../04-evaluation/README.md", "../10-systems-and-scale/README.md"]
difficulty: "intermediate"
tags: ["production-ml", "mlops", "feature-store", "deployment", "monitoring", "governance", "index"]
status: "unread"
---
# 11 — Production ML

The gap between "model works in a notebook" and "model runs reliably under live traffic without silent decay" is where senior ML interviews actually test you.

While [10 — Systems and Scale](../10-systems-and-scale/README.md) covers GPU hardware, quantization, cost unit economics, and distributed training collectives, this module covers the **end-to-end production ML platform**: CT/CD loops, rollout safety, regulatory governance, Kafka/Flink streaming, lakehouse data contracts, feature stores, ANN embedding pipelines, model registries, and incident triage.

## Lessons in This Module (`01`–`09`)

| # | Lesson | Core Mechanics Covered |
|---|---|---|
| 01 | [MLOps Lifecycle & Monitoring](01-mlops-lifecycle-and-monitoring.md) | CT/CD loops, MLOps maturity 0–3, reproducibility pillars, data/prediction/concept drift, modern `evidently.report.Report` + PSI/KS effect size |
| 02 | [Deployment Patterns & Rollout Safety](02-deployment-patterns.md) | Shadow, canary, blue-green, A/B power & SRM, debounced rollback SLOs, zero-inflation-safe quantile PSI |
| 03 | [Model Governance & Regulatory Validation](03-model-governance.md) | EU AI Act risk tiers, SR 11-7 validation, 4 approval gates, immutable HMAC audit logs, GDPR Art. 17/22/33, reference-locked PSI |
| 04 | [Real-Time & Streaming ML Systems](04-real-time-and-streaming-ml.md) | SLA latency budget & Little's Law, Kafka partitioning/semantics, Flink event-time watermarks & windows, two-stage retrieval+ranking, circuit breakers |
| 05 | [Data Engineering Pipelines for ML](05-data-engineering-pipelines.md) | Point-in-time `AS OF` joins, SCD Type 2, idempotent partition-scoped backfills, data contracts, Parquet/Iceberg vs. Delta Lake |
| 06 | [Feature Store Architecture](06-feature-store-architecture.md) | Offline vs. online stores, dual-write vs. streaming materialization, train-serve skew elimination, freshness vs. latency tradeoffs, parity checks |
| 07 | [Embedding Pipelines for Search & RecSys](07-embedding-pipelines-for-search-recsys.md) | Batched encoders, PCA re-normalization, fixed `int8`/`uint8` scalar quantization, `faiss.IndexIDMap2` delta updates, ANN sharding |
| 08 | [Model Registry & Versioning](08-model-registry-and-versioning.md) | Self-contained release bundles, Semantic Versioning (`MAJOR.MINOR.PATCH`), stage gates (`Staging -> Production -> Archived`), rollback locks |
| 09 | [Production ML Diagnosis Playbook](09-production-diagnosis-playbook.md) | Mermaid incident triage tree, silent `200 OK` degradation, feature null spikes, label delay vs. skew, p99 tail latency compounding |

## Study Aids & Cross-Links

- **Comparison Cheat Sheet:** [`_comparison.md`](_comparison.md) — rapid pre-interview decision tables across deployment, streaming, feature stores, registries, and drift methods.
- **Interview Questions Bank:** [`_interview-questions.md`](_interview-questions.md) — tiered Easy/Medium/Hard Q&As aligned with `01`–`09`.
- **10-Minute Revision Card:** [`_revision.md`](_revision.md) — high-density pre-round checklist.
- **System Design Case Studies & Whiteboard Flow:** [`../13-system-design/README.md`](../13-system-design/README.md)
- **LLM Architecture, LLMOps & Evaluation:** [`../../ai-engineering/13-ai-architecture-and-llmops/README.md`](../../ai-engineering/13-ai-architecture-and-llmops/README.md) · [`../../ai-engineering/14-evaluation-and-error-analysis/README.md`](../../ai-engineering/14-evaluation-and-error-analysis/README.md)
