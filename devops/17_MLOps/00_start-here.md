---
module: "17 — MLOps"
topic: "MLOps Start Here"
subtopic: "Mental model, study sequence, and DevOps-to-MLOps bridge"
prerequisites: ["../16_Platform_Engineering_and_FinOps/README.md"]
difficulty: "intermediate"
tags: ["mlops", "roadmap", "devops-bridge", "model-lifecycle"]
status: "unread"
---

# MLOps for DevOps Engineers — Start Here

If you already operate CI/CD pipelines, Kubernetes clusters, Terraform modules, and Prometheus alerts, you already know roughly 80% of MLOps. This track assumes zero ML background and translates every ML concept directly into systems engineering primitives you already trust.

```mermaid
flowchart LR
    DEV["Traditional Software: Code + Config"] --> SVC1["Running Service"]
    ML["ML System: Code + Data + Config"] --> TRAIN["Training Run (GPU Batch)"]
    TRAIN --> MODEL["Trained Model Artifact"]
    MODEL --> SVC2["Inference Service + Drift Loop"]
```

## Why MLOps Exists

In conventional software, behavior lives in human-written code plus configuration. Checking out a tagged Git commit and running the same container build produces identical runtime behavior. In machine learning, a **trained model** is a binary artifact synthesized from historical **data**, not hand-written branching logic.

> **Core Mental Model:** MLOps is DevOps extended for an artifact (`model weights`) whose "source code" is historical data — meaning it can silently go stale and produce wrong answers even when zero code has changed and every pod returns `HTTP 200`.

Every specialized MLOps component exists solely to close the gap caused by that third input (**data**): data versioning (`DVC`/`Iceberg`), consistent feature computation (`Feast`), experiment lineage (`MLflow`), automated retraining (`CT`), shadow rollouts, and distribution drift checks.

## Recommended Study Sequence

Read files `01` through `09` in sequence because each layer builds directly on the previous invariant:

| # | Lesson | Core Mechanism Covered | DevOps Equivalent |
|---|---|---|---|
| **01** | [ML Basics for DevOps](01_ml-basics-for-devops.md) | Model artifacts, training vs inference, features & labels | Build vs runtime container |
| **02** | [ML Lifecycle & Artifacts](02_ml-lifecycle-and-artifacts.md) | Three-artifact provenance, reproducibility, MLOps L0/L1/L2 | Immutable builds & CI/CD maturity |
| **03** | [Data & Feature Management](03_data-and-feature-management.md) | DVC, offline/online feature stores, training-serving skew, leakage | Artifact store + config parity |
| **04** | [Experiment Tracking & Registry](04_experiment-tracking-and-registry.md) | Run lineage, hyperparameters vs weights, champion/challenger registry | Build history + ECR/ACR tags |
| **05** | [Pipelines: CI / CT / CD / CM](05_pipelines-ci-ct-cd-cm.md) | Continuous Training DAGs, schema checks, evaluation gates | CI test gates + nightly rebuilds |
| **06** | [Deployment & Serving](06_deployment-and-serving.md) | Batch/online/async inference, KServe/Triton, shadow → canary → A/B | Envoy/Argo Rollouts traffic split |
| **07** | [Monitoring & Drift](07_monitoring-and-drift.md) | Data vs concept drift, PSI/KS tests, delayed labels | Blackbox probing + SLO burn rates |
| **08** | [Platform, GPU & Cost](08_platform-gpu-and-cost.md) | Kubernetes GPU taints, Karpenter scale-to-zero, Spot checkpoints, MIG | Bin-packing + Spot batch pools |
| **09** | [LLMOps & GenAI](09_llmops-and-genai.md) | Prompt versioning, RAG evaluation, vLLM PagedAttention, semantic cache | Search index + gateway routing |

For holistic architecture synthesis, start with the [Module 17 Overview](README.md). If you are revising directly before an interview loop, pair that overview with the consolidated [MLOps Interview Q&A](interview.md) and deeper LLM engineering modules in [AI Engineering](../../ai-engineering/README.md).
