---
module: "System Design / HLD Problems"
topic: "ML Systems — HLD Problems"
subtopic: "Machine-learning system design: framing, metrics, features, training, serving, monitoring"
prerequisites: ["../00-methodology/README.md", "../../02-building-blocks/README.md"]
difficulty: "advanced"
tags: ["system-design", "05-hld-problems", "ml-systems", "recommendation", "ranking", "feature-store"]
status: "unread"
---

# ML Systems — HLD Problems

An ML system design interview looks like an ordinary HLD round with one extra axis: the system's core behavior is learned from data, so its correctness is statistical and decays over time. A URL shortener either returns the right redirect or it does not. A recommender returns something plausible, and whether it is good depends on labels you may only observe days later, on features that must look identical in training and serving, and on a feedback loop in which the model's own outputs become tomorrow's training data.

That changes what you are expected to cover. You still do capacity math, APIs and failure analysis, but the interviewer is also listening for these steps in order:

1. **Problem framing:** what is the prediction target, who is the user, and what business metric moves if the model improves.
2. **Metrics:** an offline metric you can compute in minutes (AUC, NDCG, recall@K, PR-AUC), an online metric that decides launch (CTR, watch time, revenue, fraud loss), and guardrails (latency, diversity, complaint rate).
3. **Data and labels:** where positives and negatives come from, how long they take to arrive, and what bias the logging policy bakes in.
4. **Features:** which are computed in batch, which in a stream, which at request time, and how you prevent training-serving skew.
5. **Training pipeline:** cadence, point-in-time correctness, evaluation gates, model registry.
6. **Serving:** retrieval, ranking and re-ranking stages inside a latency budget; batch versus online inference.
7. **Monitoring and feedback loops:** drift, delayed labels, exploration, retraining triggers.

## Lessons

| # | Lesson | What it adds |
|---|---|---|
| 01 | [ML System Design Framework](01-ml-system-design-framework.md) | The interview script and a reference architecture reused by every other lesson |
| 02 | [Recommendation System](02-recommendation-system.md) | Two-tower retrieval, ANN, ranking, diversity, cold start |
| 03 | [News Feed Ranking](03-news-feed-ranking.md) | Multi-objective scoring, freshness, integrity filters |
| 04 | [Ad Click Prediction](04-ad-click-prediction.md) | CTR models, calibration, auction and eCPM, 100 ms budget |
| 05 | [Fraud Detection](05-fraud-detection.md) | Streaming velocity features, label delay, imbalance, review loop |
| 06 | [Search Ranking](06-search-ranking.md) | Hybrid retrieval, learning to rank, NDCG |
| 07 | [Model Serving Platform](07-model-serving-platform.md) | Batching, GPU use, autoscaling, canary and shadow |
| 08 | [Feature Store and Training Pipeline](08-feature-store-and-training-pipeline.md) | Skew, point-in-time joins, backfills, orchestration |

Read 01 first; it defines the vocabulary. Lessons 02 to 06 are problem walkthroughs, and 07 and 08 are the platform pieces they all lean on. For the classical modeling side of each case, see [ml/13-system-design/cases](../../../ml/13-system-design/cases/11-recommendation-system.md).
