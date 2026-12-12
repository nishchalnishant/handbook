---
module: "07 — Domains"
topic: "Domains Overview"
subtopic: "Applied NLP, Computer Vision, and Time Series"
prerequisites: ["../03-classical-ml/README.md", "../06-architectures/README.md"]
difficulty: "intermediate"
tags: ["nlp", "computer-vision", "object-detection", "segmentation", "time-series", "anomaly-detection"]
status: "unread"
---
# Module 07: Applied Domains

General optimization and architectural building blocks meet strict domain physics here: subword boundaries and inverted indexes in NLP, pixel resolution and bounding-box geometry in Computer Vision, and causal non-stationarity and backfill lags in Time Series.

## Lessons

| Lesson | Core Focus | Difficulty |
|---|---|---|
| [01 — Classical and Task NLP](01-classical-and-task-nlp.md) | BPE / WordPiece / SentencePiece, BM25 vs. SPLADE, Word2Vec negative sampling, BIO NER & Viterbi/CRF, bi-encoder vs. cross-encoder reranking | intermediate |
| [02 — CV Foundations: CNNs and ViTs](02-cv-foundations-cnns-and-vits.md) | ConvNeXt vs. ViT patchify & FLOPs scaling, Swin shifted windows, CLIP symmetric InfoNCE, MAE & DINOv2 self-supervision, label-preserving augmentations | intermediate |
| [03 — Object Detection and Segmentation](03-object-detection-and-segmentation.md) | FPN multi-scale pyramids, anchor-based vs. anchor-free vs. DETR Hungarian matching, worked IoU & AP50, Soft-NMS, U-Net, Mask R-CNN, Mask2Former & SAM | intermediate |
| [04 — Time Series: Classical & Features](04-time-series-classical-and-features.md) | ADF/KPSS stationarity, STL, ACF/PACF, ARIMA/SARIMA, Granger causality, ETS/Prophet, leakage-free `.shift(1)` GBDT features, Walk-Forward CV & MASE | intermediate |
| [05 — Time Series: Deep & Foundation Models](05-time-series-deep-and-foundation.md) | TCNs, N-BEATS/N-HiTS, Temporal Fusion Transformer, Pinball loss trace, PatchTST vs. iTransformer, Chronos/TimesFM/Moirai, MinT reconciliation, conformal ACI | advanced |
| [06 — Time Series: Anomaly & Drift](06-time-series-anomaly-and-drift.md) | Shift-safe `.shift(1)` rolling Z-score & MAD, STL S-H-ESD, Matrix Profile, PELT/CUSUM/ADWIN, Isolation Forest/LSTM-AE, alert fatigue & backfill traps | intermediate |

## Cross-Module Routing (No Duplication)

- **LLM & Transformer Deep Internals:** Covered in [`../../ai-engineering/08-transformer-and-nlp-foundations/README.md`](../../ai-engineering/08-transformer-and-nlp-foundations/README.md) and [`../../ai-engineering/09-model-architectures-and-families/README.md`](../../ai-engineering/09-model-architectures-and-families/README.md) (instead of maintaining drifting copies in `07-domains/`).
- **Multimodal & Vision-Language Systems:** Covered in [`../../ai-engineering/16-multimodal-and-voice-ai/README.md`](../../ai-engineering/16-multimodal-and-voice-ai/README.md).
- **Recommender Systems & Ranking:** Covered with full two-tower retrieval math, hard-negative mining, and production case studies under `../13-system-design/`:
  - [01 — Design Interview Framework](../13-system-design/01-ml-system-design-framework.md) & [02 — ML System Design](../13-system-design/02-ml-engineering-and-patterns.md)
  - Case studies: [08 — News Feed Ranking](../13-system-design/cases/08-news-feed-ranking.md), [10 — Personalization](../13-system-design/cases/10-personalization.md), [11 — Recommendation System](../13-system-design/cases/11-recommendation-system.md), and [12 — Video Recommendation](../13-system-design/cases/12-video-recommendation.md).
- **Tabular ML:** Covered in [`../03-classical-ml/README.md`](../03-classical-ml/README.md).
