---
module: "17 — MLOps"
topic: "ML Basics for DevOps"
subtopic: "Model artifacts, training vs inference workloads, features, labels, and ML vs rules"
prerequisites: ["00_start-here.md"]
difficulty: "beginner"
tags: ["mlops", "training", "inference", "features", "labels", "ml-fundamentals"]
status: "unread"
---

# 01 — ML Basics for DevOps Engineers

Before provisioning GPU clusters or debugging KServe deployments, you need an unshakeable systems view of what an ML model actually is. Strip away the math jargon and a trained model behaves like any other compiled binary — except its compiler runs on data instead of source syntax.

```mermaid
flowchart LR
    HIST["Historical Dataset (Features + Labels)"] --> TRAIN["Training Batch Job (GPUs, Hours)"]
    TRAIN --> WEIGHTS["Model Artifact (Weights + Schema)"]
    LIVE["Live Request (Features Only)"] --> INF["Inference Service (Low Latency)"]
    WEIGHTS --> INF
    INF --> PRED["Prediction + Confidence"]
```

## 1. The Problem & Intuition

Platform engineers often misallocate ML infrastructure because they treat all ML jobs identically. A team requests A100 GPUs for an endpoint serving 50 RPS of a 12 MB tree model (wasting thousands per month), or puts a 4-hour training script inside a web Deployment Pod (getting OOMKilled by kubelet).

That mismatch disappears once you separate **building the artifact** from **serving the artifact**:

- Hand-written software compiles rules written by engineers (`if age > 30 and missed_payments > 2: flag()`).
- Machine learning infers numeric rules (weights) by running an optimization algorithm across thousands or millions of historical outcomes.

Once produced, that weight file is just a serialized build artifact (`.pkl`, `.onnx`, `.safetensors`) loaded by a runtime server.

## 2. First-Principles Mechanics

Notice how cleanly every fundamental ML term maps to an everyday software and operations primitive:

| ML Term | Plain Engineering Meaning | DevOps Analogy | Critical Operational Detail |
|---|---|---|---|
| **Dataset** | Table of historical examples | Log / analytics database table | Quality determines ceiling; corrupt rows corrupt builds |
| **Feature** | Input column passed into model | Request field / config parameter | Must be computed identically at train and serve time |
| **Label** | Known historical outcome (`churn=1`) | Expected test assertion | Exists in historical logs; **never exists** at live inference |
| **Parameters (Weights)** | Numeric values learned by training | Compiled bytecode | Never tuned by hand; stored in model artifact |
| **Hyperparameters** | Pre-training knobs (`learning_rate`, `max_depth`) | Compiler flags (`-O2`, `--target`) | Chosen before build starts; alter training cost and accuracy |
| **Training** | Optimization job computing weights from data | `docker build` / heavy batch ETL | Offline, throughput-oriented, hours/days, often GPU-bound |
| **Inference** | Running loaded weights on a single new input | Running the built container | Online (`<100 ms`), SLA-bound, latency-sensitive |
| **Ground Truth** | Real-world outcome observed later | Actual outage verifying an alert | Often delayed days or months (e.g., 90-day loan default) |

### When *Not* to Use ML

The strongest senior signal is knowing when ML is unnecessary. Use deterministic rules when domain logic is simple and stable (`"block card after 5 failed PINs"`). Reach for ML only when:

1. Rules are too high-dimensional for humans to maintain cleanly (fraud scoring across 120 correlated signals, visual defect classification).
2. Behavior evolves continuously over time so static heuristics rot without automated adaptation.
3. Abundant labeled examples exist (`10^4+`) where statistical generalization outperforms brittle nested conditionals.

### Operational Workload Taxonomy

| ML Workload Type | Input $\to$ Output Shape | Typical Artifact Size | Primary Serving Bottleneck |
|---|---|---|---|
| **Tabular Classification / Regression** | Struct row $\to$ probability / scalar | 1 MB – 100 MB (XGBoost/LightGBM) | CPU serialization & feature lookup latency |
| **Ranking / Recommendations** | User + items $\to$ sorted candidate IDs | 50 MB – 2 GB (Two-tower / DLRM) | Embedding table RAM + 10 ms p99 budget |
| **Generative / LLMs** | Variable tokens $\to$ token stream | 4 GB – 140+ GB (weights + KV cache) | GPU HBM bandwidth, batching, cost per token |

## 3. Worked Numerical / Trace Example

Suppose an e-commerce platform predicts customer churn using 4 features for **1,000,000 historical customer-months**:
- Features: `days_since_signup = 180`, `tickets_30d = 4`, `monthly_spend = 29.50`, `logins_7d = 0`.
- Label (training only): `churned = 1`.

**Compare the resource math across both phases:**
1. **Training phase (weekly batch):** Loading `1,000,000` rows across 40 columns (~1.6 GB Parquet) and tuning 50 candidate boosted-tree runs takes **18 minutes** on an `8 vCPU / 32 GB` ephemeral batch node (`USD 0.38/hr` spot, roughly `USD 0.11` per retrain).
2. **Inference phase (live API):** During checkout or CRM login at **400 RPS** peak, the model artifact occupies **14 MB** in RAM and computes a tree traversal in **1.2 ms per request** on CPU (`400 * 0.0012 = 0.48` core-seconds/sec), comfortably served by `3` stateless `2 vCPU / 512 MiB` pods. Provisioning a `USD 3.06/hr` NVIDIA A100 GPU pod here would deliver zero benefit and burn `USD 2,200/month` unnecessarily.

## 4. Minimal Code / Config Pattern

The minimal Python pattern below trains a scikit-learn classifier with explicit artifact serialization and single-row inference validation (`ast.parse`-clean):

```python
import json
from pathlib import Path
from sklearn.linear_model import LogisticRegression
import joblib

# Sample training batch: [tickets_30d, logins_7d] -> churned (0 or 1)
X_train = [[0, 6], [1, 5], [4, 0], [5, 1]]
y_train = [0, 0, 1, 1]

# Hyperparameters (C=1.0, max_iter=200) govern training; coef_ are learned weights
model = LogisticRegression(C=1.0, max_iter=200, random_state=42)
model.fit(X_train, y_train)

out_dir = Path("artifacts")
out_dir.mkdir(exist_ok=True)
joblib.dump(model, out_dir / "churn_model.joblib")
(out_dir / "schema.json").write_text(
    json.dumps({"features": ["tickets_30d", "logins_7d"]})
)

# Live inference: label is unknown; return probability estimate
loaded = joblib.load(out_dir / "churn_model.joblib")
prob = float(loaded.predict_proba([[4, 0]])[0][1])
```

## 5. Failure Modes, Edge Cases & Reality

| Failure Mode | Symptom | Root Cause | Fix |
|---|---|---|---|
| **Train/Serve compute conflation** | GPU OOM in web pods or 80% idle A100 utilization | Same cluster pool used for offline batch training and online serving | Isolate training to autoscaled batch Jobs and serving to right-sized HTTP Deployments |
| **Missing feature schema contract** | Silent wrong probabilities or `ValueError` after deploy | Serving caller passes columns in wrong order or units | Bundle input schema alongside weights; enforce validation at inference entrypoint |
| **Premature ML over rules** | Months spent building pipeline outperformed by 3 rules | Problem has stable deterministic logic and low labeled volume | Ship rules first; capture clean logs so ML becomes viable later |
| **Notebook-only training** | Cannot re-run last month's production model | Random seed, data snapshot, or package versions unrecorded | Move training into scripted containers with deterministic seeds |

*What breaks first in practice:* Teams expose a raw Flask endpoint calling `model.predict()` directly from a data scientist's notebook export with unpinned NumPy/scikit-learn versions, causing deserialization crashes or subtle schema misalignment on deploy.

## 6. Interview Angles

- **[Easy]** How do you explain what an ML model is and why training differs from inference to a non-ML SRE?
  - *Answer:* A model is a compiled artifact (weights plus preprocessing) derived by running an optimizer over historical data instead of human `if/else` code. Training is the offline `docker build` step (throughput-heavy, occasional, batch/GPU), while inference is running that container to serve live traffic (millisecond latency SLA, stateless horizontal scaling).
- **[Medium]** A team asks for multi-GPU pods to serve a 20 MB tabular model at 300 QPS. How do you push back with data?
  - *Answer:* Tree-based or linear models under 100 MB compute a forward pass in ~1–2 ms on CPU and spend most wall time in JSON parsing and online feature fetching. GPU H2D memory transfers often add latency overhead on small single-row payloads. Benchmark CPU pods first and reserve GPUs for deep neural networks, vision, or LLM generation.
- **[Hard]** Why can an ML service stay `100% HTTP 200` at 15 ms p99 latency while causing a severe business incident?
  - *Answer:* Unlike a syntax bug that raises an HTTP `500`, corrupted upstream features (e.g., nulls coerced to `0`, swapped units, drifted customer distributions) still yield valid floating-point probabilities inside the expected schema. Infra health checks only verify process liveness, not predictive calibration.
- **Cross-questions to expect:** How do you version datasets alongside code? How do you know predictions worsened if labels arrive 30 days late?
- **Trap:** Confusing **parameters** (learned weights saved inside the artifact) with **hyperparameters** (build-time configuration flags set before training starts).

## 7. Takeaways & Connections

- Treat the trained model as a first-class build artifact whose inputs include code, configuration, and training data.
- Decouple batch training compute (fault-tolerant, GPU/Spot-friendly) from low-latency inference infrastructure (stable, horizontally autoscaled).
- Never deploy ML when deterministic heuristics meet the accuracy bar — simplicity wins on operational cost and auditability.
- **Next:** Continue to [02 — ML Lifecycle & Artifacts](02_ml-lifecycle-and-artifacts.md) for three-artifact provenance and MLOps maturity levels.
