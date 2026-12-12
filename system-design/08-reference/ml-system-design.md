---
module: "System Design / Reference"
topic: "ML System Design"
subtopic: "Feature stores, training-serving skew, batch vs online inference, A/B testing, drift monitoring"
prerequisites: ["../07-interview-templates/01-frameworks/01-hld-template.md", "cloud-services-cheat-sheet.md"]
difficulty: "intermediate"
tags: ["ml-system-design", "feature-store", "training-serving-skew", "inference", "drift", "monitoring"]
status: "unread"
---

# ML System Design

```mermaid
flowchart LR
    A["Raw data (warehouse + event logs)"] --> B["Validation + feature engineering"]
    B --> C["Offline store (S3 / BigQuery)"]
    B --> D["Online store (Redis / DynamoDB)"]
    C --> E["Training + evaluation"]
    E --> F["Model registry"]
    F --> G["Model server"]
    D --> G
    G --> H["Predictions + logging"]
    H --> I["Drift monitoring"]
    I -->|"Retrain trigger"| E
```

## 1. The Problem & Intuition

A fraud model scores 0.95 AUC offline and misses half the fraud in production, while every dashboard on the serving cluster is green. Nothing is "broken" in the software sense: the code runs, the latency is fine. The failure lives in the data. Three properties make ML systems different from ordinary services. They are data-dependent, so a bug may be a data problem rather than a code problem. They can be non-deterministic (sampling, model updates, hardware differences). And they decay, because the world changes and a model trained on last year's data degrades (concept drift).

Think of a restaurant that adapts its menu to what customers ordered last month. The kitchen can run flawlessly while sales fall because tastes shifted. That is why an ML system needs data pipelines beside code pipelines, model monitoring beside system monitoring, and retraining infrastructure beside serving infrastructure. The practical consequence for an interview: designing an ML system is mostly data engineering (pipelines, feature stores, monitoring) and a smaller part model training, so centre the design on data flow, not on the network architecture.

LLM serving, RAG, and agents have their own systems concerns and live in the AI engineering handbook: see [AI system design framework](../../ai-engineering/17-ai-system-design-cases/01-ai-system-design-framework-and-math.md), [inference serving](../../ai-engineering/12-inference-serving-and-ai-infra/README.md), and [RAG systems](../../ai-engineering/05-rag-systems/README.md). This page covers classical ML systems.

## 2. First-Principles Mechanics

### Feature store and training-serving skew

If feature logic differs between training (offline, SQL over history) and serving (online, application code), production inputs differ from what the model learned on and offline metrics stop predicting online behaviour. A feature store removes that gap by defining each feature once and serving it through two paths. Examples: Feast (open source), Tecton, SageMaker Feature Store, Vertex AI Feature Store.

| Component | Purpose | Latency | Storage |
|---|---|---|---|
| Online store | Features at inference time | < 10 ms | Redis, DynamoDB, Cassandra |
| Offline store | Features for training | Seconds | S3, HDFS, BigQuery |

Feature types: batch (daily/hourly, e.g. `user_avg_spend_last_30_days`, `item_purchase_count`), real-time computed on request (`time_since_last_click`, `cart_value_at_checkout`), and streaming pre-computed via Kafka + Flink (`user_click_rate_last_5_minutes`). Defence in depth against skew: shared definitions, integration tests comparing offline and online values for the same entity, and shadow mode.

### Training pipeline

The flow is data collection, validation, feature engineering, training, evaluation, registry, serving.

- **Collection:** batch from the warehouse (Snowflake, BigQuery, Redshift), streams from logs (Kafka to S3), labels from annotation or implicit feedback (clicks, purchases, ratings). Enforce schema, null-rate thresholds, and distribution checks as quality gates.
- **Validation** (often skipped, always regretted): schema, statistical shift versus the previous run, label balance and accuracy. Tools: TFX Data Validation, Great Expectations, Deequ.
- **Feature engineering:** normalisation, encoding, embeddings, rolling and lag features, cross features. Joins must be point-in-time correct: join features as of the label event's timestamp, never the current time, or the model sees the future (target leakage).
- **Training:** distributed (parameter servers, data parallelism with PyTorch DDP or Horovod), tuning (grid, random, Bayesian with Optuna), experiment tracking (MLflow, Weights & Biases). Classical theory lives in [ml/](../../ml/README.md).
- **Evaluation gates:** offline (AUC, precision@k, NDCG, RMSE), business in shadow mode (CTR, conversion, revenue per user), fairness across slices, regression tests on known edge cases. Offline metrics do not always predict online performance, so A/B test before full rollout.
- **Registry:** training dataset version and time range, metrics, feature schema version, artifact location, stage (staging, production, archived). Tools: MLflow, SageMaker, Vertex AI. Deeper treatment: [feature store architecture](../../ml/11-production-ml/06-feature-store-architecture.md), [model registry](../../ml/11-production-ml/08-model-registry-and-versioning.md).

### Batch versus online inference

| | Batch | Online |
|---|---|---|
| Flow | Nightly job scores everyone, writes to DB/cache; request does a lookup | Request calls feature store then model server |
| Pros | Simple, can use expensive models, batch GPU use | Fresh, uses real-time signals |
| Cons | Stale, cannot react to what the user just did | Latency SLA, always-on serving cost |
| Use | Weekly recommendations, email targeting, overnight risk scores | Fraud at transaction time, ranking, live recommendations |

Online path: client, API gateway, feature service (online store), model server (TF Serving, TorchServe, Triton). Latency budget: features < 5 ms (Redis or in-process cache), inference < 20 ms (ONNX, TensorRT, quantization), network < 10 ms, total < 50 ms. Serving optimisations: quantization (float32 to int8, 4x smaller), ONNX export, TensorRT on NVIDIA GPUs, distillation of a large teacher into a small student.

**Two-stage pattern** (recommendation, search): stage 1 retrieves cheaply (millions of items to ~100 candidates by embedding similarity with ANN such as FAISS or ScaNN); stage 2 ranks the candidates with a full-feature model to the top 10.

### Experimentation

Never send a new model to 100% of traffic. Shadow mode first: run the challenger on all traffic without serving it, compare predictions offline to catch data and logic bugs. Then split traffic (for example 90/10), track business metrics (CTR, conversion, revenue per session), latency (p50, p99), and prediction-confidence distribution. Size the test from minimum detectable effect and sample size; typical runs are 1-2 weeks at 95% confidence. Ramp 5% to 20% to 50% to 100% with auto-rollback on degradation. See [A/B testing](../../ml/04-evaluation/06-ab-testing-experimentation.md).

### Drift monitoring

| Drift | Definition | Example | Detection |
|---|---|---|---|
| Data (input) | Feature distributions move away from training | Pre-COVID fraud model sees COVID-era shopping | Track mean/std/percentiles; KS test or PSI vs training; alert on threshold |
| Concept | Input-to-label relationship changes | Device fingerprints once tied to fraud now belong to legitimate users | Delayed labels (chargebacks lag days/weeks), proxy metrics (dispute rate), periodic retraining every N days |
| Prediction | Output distribution shifts | CTR predictions drop from 0.05-0.15 to 0.01-0.04 | Monitor mean, variance, histogram; works without ground truth |

Also monitor infrastructure: p50/p99/p999 latency, error rate (server errors, feature store timeouts), CPU/GPU utilisation, throughput versus baseline. Concept drift is hardest because labels arrive late. Operations context: [MLOps](../../ml/11-production-ml/01-mlops-lifecycle-and-monitoring.md), [production diagnosis](../../ml/11-production-ml/09-production-diagnosis-playbook.md).

### Reference systems

Worked HLD walkthroughs for each reference system live in the ML-systems problem set rather than here:

- **Recommendation:** candidate generation then ranking, with latency (not accuracy) as the hard part. See [recommendation system](../05-hld-problems/04-ml-systems/02-recommendation-system.md) and [news feed ranking](../05-hld-problems/04-ml-systems/03-news-feed-ranking.md).
- **Ads and fraud:** calibrated probabilities, delayed labels and class imbalance (fraud is 0.1-1% of transactions, so use class weights, threshold tuning and precision-recall rather than accuracy). See [ad click prediction](../05-hld-problems/04-ml-systems/04-ad-click-prediction.md) and [fraud detection](../05-hld-problems/04-ml-systems/05-fraud-detection.md).
- **Search ranking:** retrieval then learning-to-rank, with position bias in click data corrected by inverse propensity weighting. See [search ranking](../05-hld-problems/04-ml-systems/06-search-ranking.md).
- **Platform pieces:** [serving platform](../05-hld-problems/04-ml-systems/07-model-serving-platform.md) and [feature store and training pipeline](../05-hld-problems/04-ml-systems/08-feature-store-and-training-pipeline.md). The interview framework is [ML system design framework](../05-hld-problems/04-ml-systems/01-ml-system-design-framework.md).

Tool map: feature store (Feast, Tecton), tracking (MLflow, W&B), serving (TF Serving, TorchServe, Triton, BentoML), ANN (FAISS, ScaNN, Pinecone, Weaviate), orchestration (Airflow, Kubeflow, Metaflow, Vertex Pipelines), monitoring (Evidently, Arize, WhyLabs, Grafana), distributed training (DDP, Horovod, SageMaker Training). Cloud equivalents: [cloud services cheat sheet](cloud-services-cheat-sheet.md).

## 3. Worked Numerical / Trace Example

Design: recommendations for 100M users and 10M items, 20M daily active users, 10 recommendation requests per active user per day.

1. Average QPS: 20M x 10 = 200M requests/day / 86,400 ≈ 2,315 QPS. Peak at 3x ≈ 7,000 QPS.
2. Ranking load: 100 candidates per request x 7,000 = 700K candidate scores/s. If one ranker replica (assumed) scores 20K candidates/s, that needs 700K / 20K = 35 replicas, plus headroom.
3. Online feature store: 100M users x 50 features x 4 B = 20 GB raw. At roughly 3x overhead for keys and structure (assumed) that is about 60 GB, which fits a small Redis cluster.
4. Item embeddings: 10M items x 128 dims x 4 B = 5.12 GB, which fits in memory on each ANN replica.
5. Latency budget: features 5 ms + inference 20 ms + network 10 ms = 35 ms of a 50 ms SLA, leaving 15 ms slack for the gateway and retries.
6. Drift check by PSI: training bins [0.5, 0.3, 0.2], production [0.4, 0.3, 0.3]. PSI = sum (a - e) ln(a / e) = (-0.1)(ln 0.8) + 0 + (0.1)(ln 1.5) = 0.0223 + 0.0405 ≈ 0.063. Common rules of thumb treat below 0.1 as stable, but this is an alerting convention, not a law; set thresholds per feature.
7. A/B ramp: 5% of 7,000 QPS is 350 QPS to the challenger, enough to compare latency early before widening.

Refresh cadence: item embeddings nightly, user embeddings hourly; A/B on CTR and revenue per session.

## 4. Minimal Code / Config / Execution Pattern

Point-in-time join (no leakage) and PSI drift score:

```python
import bisect
import math


def point_in_time_value(history, label_ts):
    """history: list of (ts, value) sorted by ts. Return latest value at or before label_ts."""
    times = [t for t, _ in history]
    i = bisect.bisect_right(times, label_ts) - 1
    return history[i][1] if i >= 0 else None


def psi(expected, actual, eps=1e-6):
    total = 0.0
    for e, a in zip(expected, actual):
        e, a = max(e, eps), max(a, eps)
        total += (a - e) * math.log(a / e)
    return total


history = [(1, 10.0), (5, 12.5), (9, 20.0)]
assert point_in_time_value(history, 6) == 12.5
print(round(psi([0.5, 0.3, 0.2], [0.4, 0.3, 0.3]), 3))
```

A feature definition shared by both paths (Feast style):

```yaml
feature_view: user_spend
entity: user_id
ttl: 7d
features: [avg_spend_30d, txn_count_1h]
online: true   # materialised to Redis
offline: true  # backed by BigQuery / Parquet on S3
```

## 5. Failure Modes, Tradeoffs & Reality

| Failure Mode | Symptom | Root Cause | Fix |
|---|---|---|---|
| Training-serving skew | Offline AUC high, online poor | Different feature logic per path | Shared feature definitions; offline-vs-online parity tests; shadow mode |
| Target leakage | Spectacular offline metric, collapse in production | Non point-in-time join | Join at label timestamp |
| Data drift | Input percentiles shift | World or upstream pipeline changed | PSI/KS alerts, retrain triggers |
| Concept drift | Quality decays with no input change | Label relationship changed | Delayed-label evaluation, proxy metrics, periodic retrain |
| Silent bad data | Model degrades after a pipeline change | Validation step skipped | Schema, null-rate, distribution gates |
| Latency SLA breach | p99 over 50 ms | Slow feature fetch or unoptimised model | Cache features, ONNX/TensorRT, quantize, distill |
| Cold start | Poor results for new users/items | No interaction history | Content features, popularity fallback |

What breaks first in practice: data quality and skew, long before model capacity. Offline metrics are necessary but not sufficient, so the real gate is shadow mode plus a staged A/B ramp with automatic rollback.

## 6. Interview Angles

**[Easy] How do you handle training-serving skew?** Define features once in a feature store used by both training and serving, add parity tests comparing offline and online values for the same entity, and run shadow mode before launch.
**Cross-questions to expect:** What does the online store use? Redis or DynamoDB, under 10 ms.
**Trap:** Saying "retrain more often"; skew is a logic mismatch, not staleness.

**[Medium] How do you detect a model degrading in production?** Layer signals by latency: prediction-distribution drift (immediate), proxy metrics (near-immediate), delayed ground-truth labels (hours to days). Alert on thresholds and trigger retraining.
**Cross-questions to expect:** Data versus concept drift? Which needs labels? Concept drift does.
**Trap:** Relying only on accuracy, which is unavailable until labels arrive.

**[Hard] Design recommendations for 100M users and 10M items.** Two stages: ANN candidate generation then a feature-rich ranker, with a feature store giving under 10 ms retrieval, embeddings refreshed nightly (items) and hourly (users), and A/B on CTR and revenue per session. Size it as in §3.
**Cross-questions to expect:** Cold start? Diversity? How many ranker replicas at peak? How to roll out a new ranker?
**Trap:** Scoring all 10M items with the heavy model per request.

## 7. Takeaways & Connections

- ML systems add data pipelines, drift, and retraining on top of ordinary system design.
- Prevent skew with one feature definition, point-in-time joins, and parity tests.
- Choose batch for stale-tolerant scoring and online for freshness, and budget latency per stage.
- Ship via registry, shadow mode, staged A/B ramp, and automatic rollback; monitor input, prediction, and delayed-label drift.
- ML HLD problems: [04-ml-systems](../05-hld-problems/04-ml-systems/README.md). LLM-side serving, ANN and RAG: [ai-engineering](../../ai-engineering/README.md).
- Related: [cloud services cheat sheet](cloud-services-cheat-sheet.md), [HLD template](../07-interview-templates/01-frameworks/01-hld-template.md), [capacity estimation](../07-interview-templates/02-cheat-sheets/02-capacity-estimation.md), [ML system design (classical)](../../ml/13-system-design/01-ml-system-design-framework.md), [LLM system design cases](../../ai-engineering/17-ai-system-design-cases/README.md).
