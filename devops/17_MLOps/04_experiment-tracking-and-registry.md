---
module: "17 — MLOps"
topic: "Experiment Tracking and Model Registry"
subtopic: "Run lineage, MLflow/W&B tracking, registry lifecycle stages, and model cards"
prerequisites: ["03_data-and-feature-management.md"]
difficulty: "intermediate"
tags: ["mlops", "mlflow", "experiment-tracking", "model-registry", "governance"]
status: "unread"
---

# 04 — Experiment Tracking and Model Registry

Running `python train.py` forty times with tweaked hyperparameters without structured tracking creates the ML equivalent of SSH-ing into servers to edit nginx configs by hand: nobody knows which combination produced the artifact running in production.

```mermaid
flowchart LR
    EXP["Experiment Tracker (All 40 Runs Logged)"] -->|"top candidate passes gate"| REG["Model Registry: None / Candidate"]
    REG -->|"shadow validation"| STG["Stage: Staging"]
    STG -->|"canary + approval"| PRD["Stage: Production"]
    PRD -->|"superseded"| ARC["Stage: Archived"]
```

## 1. The Problem & Intuition

In regular CI, one commit produces one deterministic build artifact (`app:a1b2c3`). In ML development, one Git commit can spawn 50 experiments varying `learning_rate`, `max_depth`, loss weights, and training epochs. Most of those 50 runs fail or underperform. Only one or two deserve deployment. You need two distinct systems matching two distinct concerns:
1. An **Experiment Tracker** (CI build logs for *every* attempt — exploratory, broken, or strong).
2. A **Model Registry** (immutable OCI container registry with environment promotion aliases like `Staging` $\to$ `Production` for blessed release candidates).

## 2. First-Principles Mechanics

### Experiment Tracking vs. Model Registry

| Dimension | Experiment Tracker (e.g., MLflow Tracking, W&B) | Model Registry (e.g., MLflow Registry, Vertex/SageMaker) |
|---|---|---|
| **Scope** | Every experimental run (`100s–1,000s` per month) | Curated release candidates (`10s` of versioned artifacts) |
| **Captured Inputs** | Git SHA, dataset hash, hyperparameters, seed | Run link, input/output signature schema, data provenance |
| **Captured Outputs** | Loss curves, metrics, confusion matrices, raw files | Immutable artifact URI, lifecycle alias/stage, owner |
| **Governance** | Searchable & comparable across teams | RBAC approval rules, promotion audit trail, model cards |

### Lifecycle Aliases & Deployment Decoupling

Notice the modern MLflow best practice: **alias-based promotion** (`@champion`, `@challenger`) complements or supersedes rigid stage strings (`None` $\to$ `Staging` $\to$ `Production` $\to$ `Archived`). Serving infrastructure pulls `models:/fraud-detector@champion` so rolling back to `version=11` simply reassigns the pointer alias without rewriting model code.

### Model Cards

A **Model Card** ships alongside every registered model version like an API contract + security datasheet: intended scope, out-of-scope warnings (e.g., `"not calibrated for commercial loans"`), training window, subgroup fairness slices, and latency benchmarks. Essential for compliance in finance, healthcare, and regulated hiring.

## 3. Worked Numerical / Trace Example

Walk through a concrete hyperparameter sweep across **12 runs** logged to MLflow:
- Baseline champion (`v3`): `Validation PR-AUC = 0.742`, `p99 inference = 4.2 ms`, size = `18 MB`.
- Sweep Run `#08` (`max_depth=16, n_estimators=800`): `PR-AUC = 0.748` (`+0.006`), **`p99 inference = 38.0 ms`** (breaches `15 ms` SLA!), size = `410 MB`.
- Sweep Run `#11` (`max_depth=6, n_estimators=250`): `PR-AUC = 0.747` (`+0.005`), **`p99 inference = 3.9 ms`**, size = `22 MB`.

**Registry decision trace:** Filtering tracked runs by `metrics.pr_auc > 0.745 AND metrics.p99_ms < 15` automatically rejects Run `#08` despite its highest raw AUC and promotes Run `#11` to `v4` with alias `@challenger` for shadow rollout.

## 4. Minimal Code / Config Pattern

Minimal MLflow tracking + signature logging + alias registration (`ast.parse`-clean):

```python
import mlflow
from mlflow.tracking import MlflowClient
from sklearn.ensemble import RandomForestClassifier

def log_and_register(X_train, y_train, X_val, y_val) -> str:
    mlflow.set_experiment("fraud-detection")
    with mlflow.start_run(run_name="rf-depth6") as run:
        params = {"n_estimators": 200, "max_depth": 6, "random_state": 42}
        mlflow.log_params(params)

        clf = RandomForestClassifier(**params).fit(X_train, y_train)
        val_acc = float(clf.score(X_val, y_val))
        mlflow.log_metric("val_accuracy", val_acc)

        sig = mlflow.models.infer_signature(X_train, clf.predict(X_train))
        mlflow.sklearn.log_model(clf, "model", signature=sig)

        model_uri = f"runs:/{run.info.run_id}/model"
        mv = mlflow.register_model(model_uri, "fraud-detector")
        client = MlflowClient()
        client.set_registered_model_alias("fraud-detector", "challenger", mv.version)
        return mv.version
```

## 5. Failure Modes, Edge Cases & Reality

| Failure Mode | Symptom | Root Cause | Fix |
|---|---|---|---|
| **SQLite / local tracking server in prod** | Concurrent pipelines lock DB or lose artifacts | Default `mlflow.db` SQLite backend used across CI workers | Back MLflow server with PostgreSQL metadata DB + S3/GCS artifact store |
| **Missing model signature** | Silent schema mismatch crashes KServe workers | Logged model lacks input dtype/shape specification | Always attach `infer_signature()` and fail CI registration if omitted |
| **Unbounded artifact bucket bloat** | Object storage bill balloons silently | Deleted experiment runs still leave terabytes of checkpoints on S3 | Run periodic `mlflow gc` lifecycle sweeps on soft-deleted runs |
| **Staging overwritten without audit** | Unclear who promoted bad model | Manual UI promotion without RBAC/CI workflow | Restrict `@champion` alias mutations exclusively to CI/CD service principals |

*What breaks first in practice:* Teams run MLflow Tracking with local disk or SQLite storage, then hit database-lock errors and missing artifact paths the moment two Kubeflow pods attempt parallel hyperparameter sweeps.

## 6. Interview Angles

- **[Easy]** What distinguishes an Experiment Tracker from a Model Registry?
  - *Answer:* An experiment tracker records raw lineage (`parameters`, `metrics`, `loss curves`) for all exploratory runs — including failed experiments. A model registry manages only curated, promoted versions with lifecycle aliases (`@challenger` $\to$ `@champion`), model signatures, approval state, and rollback history.
- **[Medium]** Explain parameters vs hyperparameters and why both matter in MLOps tooling.
  - *Answer:* Hyperparameters (`learning_rate`, `max_depth`) are build-time inputs configured before training starts and logged alongside the Git SHA so engineers can understand tuning choices. Parameters (`weights`) are outputs learned by the optimizer and serialized inside the immutable model artifact pushed to the registry.
- **[Hard]** Design a multi-environment CI/CD promotion flow connecting MLflow Model Registry with GitOps (ArgoCD).
  - *Answer:* Keep training out of ArgoCD: CT pipelines log runs to MLflow and register a candidate (`v14`) with immutable digest + `@challenger` alias once evaluation gates pass. A CI webhook opens a PR against the GitOps inference repo updating `modelVersion: "14"` (or digest URI) in `values-staging.yaml`. After shadow/canary validation passes, another PR merges to `values-prod.yaml` and flips `@champion`, letting ArgoCD handle deterministic Kubernetes rollout and Git-revert rollback.
- **Cross-questions to expect:** How do you prevent sensitive training data or PII from leaking into logged sample inputs in MLflow? How do you handle garbage collection of stale experiment runs?
- **Trap:** Referencing mutable paths like `s3://models/fraud/latest/` in production manifests instead of immutable registered version IDs or SHA digests.

## 7. Takeaways & Connections

- Separate noisy **experiment tracking** (every trial) from strict **model registry governance** (promoted, schema-signed artifacts).
- Always back tracking servers with managed Postgres + object storage and bind serving to immutable versions/aliases.
- **Next:** Wire tracking and registry into automated loops in [05 — Pipelines: CI, CT, CD, and CM](05_pipelines-ci-ct-cd-cm.md).
