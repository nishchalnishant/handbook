---
module: "13 — ML System Design"
topic: "ML System Design"
subtopic: "Case Study & Playbook Index"
status: "unread"
tags: ["system-design", "production-ml", "index"]
---
# ML System Design — Framework, Patterns & Case Studies

End-to-end interview playbooks and production ML case studies. Start with [ML System Design Framework & Capacity Math](01-ml-system-design-framework.md) for the 45-minute whiteboard structure and serving/KV-cache math, then read [ML Engineering & Production Design Patterns](02-ml-engineering-and-patterns.md) for reusable representation, funnel, cascade, and reliability building blocks.

## How This Module Fits the Handbook

- **13-system-design (this folder):** Interview-facing ML system architecture, capacity sizing, and 12 domain case studies.
- **[11-production-ml](../11-production-ml/README.md):** Operational depth (feature stores, registries, streaming pipelines, monitoring, and rollback mechanics).
- **[10-systems-and-scale](../10-systems-and-scale/README.md):** Distributed training, compression, quantization, and FinOps cost optimization.
- **[15-interview-prep](../15-interview-prep/README.md):** Timed drills, communication scripts, and tradeoff flashcards.
- **[AI System Design Cases](../../ai-engineering/17-ai-system-design-cases/README.md):** Modern LLM, ACL-aware RAG, multi-tenant inference, and agentic system design cases.

## Core Playbooks

| Lesson | Focus |
|---|---|
| [01 — ML System Design Framework & Capacity Math](01-ml-system-design-framework.md) | 7-step 45-min playbook, metric mapping, Little's Law, exact GQA/MHA KV cache math, and 3-layer monitoring |
| [02 — ML Engineering & Production Design Patterns](02-ml-engineering-and-patterns.md) | Feature hashing, feature crosses, negative downsampling recalibration, two-stage funnels, cascades, feature stores, and fallbacks |

## Domain Case Studies (`cases/`)

| Case Study | Domain | Core Bottleneck |
|---|---|---|
| [01 — Ad CTR Prediction](cases/01-ad-ctr-prediction.md) | Ads & Ranking | `<10 ms` scoring, extreme sparsity, downsampling calibration, GSP `eCPM` auction |
| [02 — Customer LTV Prediction](cases/02-customer-ltv-prediction.md) | Growth & Finance | Right-censoring, BG/NBD + Gamma-Gamma, segment calibration, value-based bidding |
| [03 — ETA & Surge Pricing](cases/03-eta-and-surge-pricing.md) | Marketplace & Logistics | Spatial-temporal road graphs, supply-demand elasticity, real-time map features |
| [04 — Real-Time Bidding (RTB)](cases/04-real-time-bidding.md) | AdTech Auctions | `<100 ms` bid-request SLA, bid shading, budget pacing, delayed conversion attribution |
| [05 — Fraud Detection](cases/05-fraud-detection.md) | Payments & Risk | `0.1%` imbalance, asymmetric cost matrix, adversarial drift, survivorship bias |
| [06 — Clinical ML System](cases/06-clinical-ml-system.md) | Healthcare | Regulatory calibration, subgroup fairness, EHR missingness, HITL alert fatigue |
| [07 — Content Moderation](cases/07-content-moderation.md) | Trust & Safety | Multimodal cascades, perceptual hashing, severity routing, human reviewer wellness |
| [08 — News Feed Ranking](cases/08-news-feed-ranking.md) | Social Feeds | Multi-objective score fusion, viral freshness, echo-chamber diversity |
| [09 — Search Ranking](cases/09-search-ranking.md) | Search & IR | Query understanding, hybrid BM25 + dense RRF, LambdaMART, position-bias IPS |
| [10 — Personalization System](cases/10-personalization.md) | Consumer Personalization | Long-term profile vs. session intent, tiered cold start, MMR diversity |
| [11 — Recommendation System](cases/11-recommendation-system.md) | E-Commerce / Media Recs | Two-tower ANN retrieval, multi-stage ranking, cold start, online A/B interleaving |
| [12 — Video Recommendation](cases/12-video-recommendation.md) | Short & Long-Form Video | Watch-time vs. satisfaction, multimodal video encoding, creator ecosystem |

## Related Platform & Infra References

- [Feature Store Architecture](../11-production-ml/06-feature-store-architecture.md)
- [Embedding Pipelines for Search & RecSys](../11-production-ml/07-embedding-pipelines-for-search-recsys.md)
- [Model Registry & Versioning](../11-production-ml/08-model-registry-and-versioning.md)
- [Production Diagnosis Playbook](../11-production-ml/09-production-diagnosis-playbook.md)
- [Distributed Training & Reliability](../10-systems-and-scale/04-distributed-training-and-reliability.md)
- [Cost Optimization & FinOps](../10-systems-and-scale/03-cost-optimization-and-finops.md)
- [A/B Testing & Experimentation](../04-evaluation/06-ab-testing-experimentation.md)
- [AI System Design Framework & Math](../../ai-engineering/17-ai-system-design-cases/01-ai-system-design-framework-and-math.md)
