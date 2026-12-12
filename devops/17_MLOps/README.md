---
module: "DevOps"
topic: "MLOps for DevOps Engineers"
subtopic: "Module overview"
prerequisites: ["../16_Platform_Engineering_and_FinOps/README.md"]
difficulty: "advanced"
tags: [mlops, ml-pipelines, model-registry, drift, feature-store, llmops, kubeflow, mlflow]
status: "unread"
---

# MLOps for DevOps Engineers

MLOps is DevOps extended for one new mutable artifact: **the trained model**. Conventional services ship deterministic behavior compiled from `Code + Config`; ML systems build behavior dynamically from `Code + Config + Data` — producing weights that degrade silently over months as the live world shifts even when zero code changes and every pod stays `HTTP 200`.

```mermaid
flowchart LR
    RAW["Raw Data"] -->|"ETL + Point-in-Time Join"| FS["Feature Store (Offline & Online)"]
    FS -->|"Batch Retrieval"| CT["CT Training Pipeline (Kubeflow / Spot GPUs)"]
    CT -->|"Gate Pass + Signature"| REG["Model Registry (@challenger -> @champion)"]
    REG -->|"Shadow -> Canary -> A/B"| INF["Serving Layer (KServe / Triton / vLLM)"]
    FS -->|"Low-Latency Lookups (<10 ms)"| INF
    INF -->|"Logs + Probabilities"| MON["Drift & Quality Monitoring (PSI / RAGAS)"]
    MON -->|"Drift Breach Triggers Retrain"| CT
```

## 1. The Problem & Intuition

Platform engineers joining ML or GenAI teams quickly spot failure modes absent in standard microservices: a model scores `98%` validation accuracy offline yet fails completely on live traffic (`label leakage` or `training-serving skew`), a fraud classifier stays `100% HTTP 200` at 12 ms while false-declining real customers for two weeks (`data/concept drift`), or an unthrottled dev team drains thousands of dollars leaving idle `8xA100` training nodes pinned overnight. Every MLOps primitive exists specifically to govern that **Code + Data + Model** triad.

## 2. First-Principles Mechanics

- **Three Coupled Artifacts & Lifecycle (`Code + Data + Model`):** Checking out a Git commit rebuilds a binary reliably only if the **exact training snapshot (`DVC` / `Iceberg`)**, environment lockfile, hyperparameters, and random seed are jointly pinned in your **Model Registry** (`MLflow`).
- **Dual-Store Feature Parity (`Feast` / `Tecton`):** Define each feature calculation once and materialize it cleanly into an **Offline Store** (`S3 Parquet / BigQuery` for historical batch training via **point-in-time `ASOF` joins** preventing future leakage) and a low-latency **Online Store** (`Redis / DynamoDB` for `<10 ms` live lookups) — crushing **training-serving skew** at its root.
- **Pipelines (`CI / CT / CD / CM`) & Progressive Rollout:** **CI** validates code and schemas (`Great Expectations` before wasting GPU time); **CT** retrains challengers automatically on drift/schedule/label-volume triggers; **CD** promotes candidates across **Shadow (`0%` user risk) $\to$ Canary (`5%`) $\to$ A/B (`50/50`) $\to$ Production**.
- **GPU Economics & LLMOps:** Protect GPU clusters with `nvidia.com/gpu=true:NoSchedule` taints, Karpenter scale-to-zero, and **Spot training + S3 checkpointing**. For generative LLMs, shift primary governance from weight training toward **Prompt Registries**, **RAG retrieval + generation (`RAGAS` evaluation gates)**, **`vLLM` PagedAttention + Continuous Batching**, **model routing**, and **tenant-scoped semantic caching**.

| ML Component | Software DevOps Analog | Core Production Purpose | Representative Tools |
|---|---|---|---|
| **DVC / Iceberg Snapshots** | Git LFS / Immutable Tarball Hash | Pin multi-GB training datasets reproducibly | `DVC`, `Apache Iceberg`, `Delta Lake` |
| **Feature Store (Offline/Online)** | Warehouse + Read-Through Redis Cache | Eliminate train/serve code drift & time leakage | `Feast`, `Tecton` |
| **MLflow Registry (`@champion`)** | OCI Registry with signed promotion tags | Audit lineage, schemas & safe model rollbacks | `MLflow`, `W&B`, `Vertex Model Registry` |
| **KServe / Triton / vLLM** | Envoy + Gunicorn / App Server | Micro-batching, PagedAttention & canary traffic split | `KServe`, `NVIDIA Triton`, `vLLM` |
| **Evidently / Arize / RAGAS** | Prometheus Blackbox + SLO Burn Rate | Detect PSI/KS distribution shift & hallucinations | `Evidently AI`, `RAGAS`, `Prometheus` |

## 3. Worked Numerical / Trace Example

Calculate **vLLM GPU VRAM Sizing + Concurrency Capacity** before deploying a self-hosted 8B LLM (`FP16`, `~16 GB` weights) on an `80 GB A100` (`~76 GB` usable CUDA HBM) vs a `24 GB A10G`:
1. **Reserve weights:** `16 GB` static (`FP16`, 2 bytes/param).
2. **Reserve activation/CUDA runtime overhead:** `~4 GB` buffer.
   - On a `24 GB A10G`: $24 - 16 - 4 = \mathbf{4\text{ GB}}$ remains for KV cache (tight under long contexts!).
   - On an `80 GB A100`: $76 - 16 - 4 = \mathbf{56\text{ GB}}$ remains strictly for KV cache!
3. **Check KV cache per active sequence (`Llama-3 8B` GQA = `~0.13 MB / token` at FP16, average `2,000` context tokens = `~260 MB` per live sequence):**
   - With naive contiguous pre-allocation reserving `8k` worst-case max length (`1.04 GB/req`), `56 GB` holds at most `53` sequences and wastes ~75% VRAM.
   - With **vLLM `PagedAttention` + Continuous Batching**, only active token pages allocate dynamically: `56 GB / 0.26 GB` $\approx \mathbf{215}$ concurrent requests comfortably served on one A100 (`~4x` throughput!). Switching to **INT8/AWQ 4-bit quantization** drops weights to `~4.5 GB`, unlocking single-`A10G` serving at 1/3rd the hourly instance spend!

## 4. Minimal Configuration Pattern

Model tracking + signature enforcement in Python (`ast.parse`-clean) + Kubernetes GPU training Job (`Spot` + toleration):

```python
import mlflow
from sklearn.ensemble import GradientBoostingClassifier
from sklearn.metrics import roc_auc_score

def run_tracked_training(X_train, y_train, X_val, y_val) -> str:
    mlflow.set_tracking_uri("http://mlflow.platform.svc.cluster.local:5000")
    with mlflow.start_run(run_name="fraud-gbdt-v4") as run:
        mlflow.log_params({"n_estimators": 200, "max_depth": 5, "random_state": 42})
        model = GradientBoostingClassifier(n_estimators=200, max_depth=5, random_state=42).fit(X_train, y_train)
        auc = float(roc_auc_score(y_val, model.predict_proba(X_val)[:, 1]))
        mlflow.log_metric("val_auc_roc", auc)
        sig = mlflow.models.infer_signature(X_train, model.predict(X_train))
        mlflow.sklearn.log_model(model, "model", signature=sig, registered_model_name="fraud-detector")
        return run.info.run_id
```

```yaml
# Kubernetes inference Deployment / GPU training isolation pattern
apiVersion: batch/v1
kind: Job
metadata:
  name: train-fraud-model
spec:
  template:
    spec:
      restartPolicy: OnFailure
      tolerations:
        - key: "nvidia.com/gpu"
          operator: "Exists"
          effect: "NoSchedule"
      containers:
        - name: trainer
          image: registry.company.com/ml/trainer:v4.1
          resources:
            limits:
              nvidia.com/gpu: "1"
```

## 5. Failure Modes, Edge Cases & Reality

| Failure Mode | Symptom | Root Cause | Fix |
|---|---|---|---|
| **Training-serving skew** | Model returns `HTTP 200` yet production decisions miss systematically | Separate batch Python prep vs real-time API code drifted subtly | Compute features via shared **Feature Store (`Feast`)** definition + parity tests |
| **Label leakage** | Offline validation scores `0.98+ AUC`, live production collapses | Joined post-outcome column or future aggregate lacking time boundary | Enforce strict **`ASOF` point-in-time joins (`feature_ts < label_ts`)** |
| **Data vs Concept drift blind spot** | Business KPI tanks while Prometheus stays 100% green | Input features shifted (`PSI > 0.25`) or real behavior changed | Layer **PSI/JS drift alerts** + confidence tracking + feedback CT pipelines |
| **GPU cluster burn / `Pending` loop** | Massive monthly GPU bill or stalled training pods | Missing taints/Karpenter idle culling, or cloud regional GPU quota ceiling | Enforce `NoSchedule` GPU taints, idle TTL termination, and Spot checkpoints |
| **RAG hallucination blamed blindly on LLM** | Assistant fabricates answers despite indexed docs | Missing reranker or bad prompt grounding instructions | Measure `context_recall` vs `faithfulness` independently using **RAGAS** gates |

*What breaks first in practice:* **Silent training-serving skew & unmonitored upstream data drift** — followed rapidly by **GPU cold-start timeouts (`>30s` weight pulls)** and **cloud GPU quota exhaustion** during autoscaling bursts.

## 6. Interview Angles

- **[Easy]** Contrast Data Drift and Concept Drift, and explain why Prometheus HTTP health metrics miss both.
  - *Answer:* **Data drift** shifts input distribution $P(X)$ while the underlying rule $P(Y \mid X)$ stays valid (`inflated transaction amounts`). **Concept drift** shifts the ground-truth relationship $P(Y \mid X)$ itself (`new attacker evasion patterns`). Because both still return valid floats inside `HTTP 200` responses, infrastructure uptime dashboards remain blind unless distribution/quality monitors run above them.
- **[Medium]** Why do production ML pipelines enforce **Shadow $\to$ Canary $\to$ A/B** rollouts instead of simple Kubernetes rolling updates?
  - *Answer:* Kubernetes rolling readiness verifies HTTP liveness, not predictive calibration. **Shadow** logs live inputs asynchronously with zero user exposure to expose memory/latency/schema skew safely; **Canary (`5%`)** validates live runtime distributions on a bounded blast radius; **A/B (`50/50`)** proves statistically significant business KPI lift via sticky user bucketing before 100% promotion.
- **[Hard]** Design an enterprise MLOps + LLMOps platform serving both tabular real-time fraud scoring (`<25 ms` p99, 2,000 QPS) and a multi-tenant RAG assistant on Kubernetes.
  - *Answer:* Split serving stacks by workload physics: (1) **Fraud Tier:** Author single-source transformations in **Feast** (Iceberg/BigQuery offline store + clustered Redis online store), run **CI/CT** on Kubeflow Pipelines with Great Expectations data gating + MLflow registry `@champion`/`@challenger` aliases, and deploy ONNX/XGBoost pods on CPU compute (`minReplicas` fixed above peak floor, zero unnecessary GPUs) with Shadow+Canary validation plus **Evidently PSI** feeding retrain alerts. (2) **GenAI / RAG Tier:** Serve open models via **vLLM (`PagedAttention` + Continuous Batching)** on tainted GPU nodes fronted by an AI Gateway enforcing **tenant-ACL-scoped semantic caching** + **complexity model routing**, gating every prompt/index change in CI against **RAGAS** faithfulness/recall regression thresholds. See [AI Engineering System Design Cases](../../ai-engineering/17-ai-system-design-cases/01-ai-system-design-framework-and-math.md).
- **Cross-questions to expect:** How do Spot checkpoint intervals trade off S3 overhead vs preemption rework? How does `PagedAttention` eliminate KV-cache VRAM fragmentation?
- **Trap:** Benchmarking a retrained challenger against historical champion scores saved months ago instead of running both Champion and Challenger cleanly across the **exact same post-cutoff validation dataset**.

## 7. Takeaways & Connections

- Always pin **Code + Data Snapshot + Seed + Schema Signature** jointly so every deployed prediction can be reproduced and rolled back instantly.
- Separate infra liveness from **prediction drift (`PSI/JS`)**, protect GPUs via **Karpenter + Spot checkpoints**, and pair GenAI apps cleanly with **RAGAS gates + vLLM + deep AI Engineering references**.
- **Deepen:** [00 — Start Here](00_start-here.md) through [09 — LLMOps & GenAI](09_llmops-and-genai.md) · [Interview Q&A (35 Questions)](interview.md) · [AI Engineering Curriculum](../../ai-engineering/README.md)
- **Next module:** [18 — Helm Package Management](../18_Helm/README.md)
