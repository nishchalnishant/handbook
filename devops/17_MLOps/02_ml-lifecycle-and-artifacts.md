---
module: "17 — MLOps"
topic: "ML Lifecycle and Artifacts"
subtopic: "Three-artifact provenance, reproducibility checklist, MLOps levels 0-2, and champion/challenger"
prerequisites: ["01_ml-basics-for-devops.md"]
difficulty: "intermediate"
tags: ["mlops", "lifecycle", "reproducibility", "artifacts", "champion-challenger"]
status: "unread"
---

# 02 — ML Lifecycle and the Three Artifacts

In conventional software, checking out a Git SHA rebuilds a predictable binary. In ML, identical code compiled against yesterday's table produces a completely different model than identical code compiled against today's table. Reproducibility therefore requires tracking three coupled artifacts across an iterative feedback loop.

```mermaid
flowchart TD
    D["1. Data Validation"] --> F["2. Feature Pipeline"]
    F --> T["3. Training Run"]
    T --> E["4. Champion vs Challenger Eval"]
    E -->|"pass gates"| R["5. Model Registry"]
    R --> S["6. Serving Layer"]
    S --> M["7. Drift & Quality Monitoring"]
    M -->|"drift or KPI drop triggers retrain"| D
```

## 1. The Problem & Intuition

Imagine an audit or outage where production fraud precision plunged last Tuesday. Your SRE checks Git (`no code deployed all week`). Why did behavior change? Either someone retrained on a bad data snapshot, a dependency upgrade subtly altered floating-point preprocessing, or real-world traffic shifted beyond the training window. Without linked lineage tying **Code + Data + Model**, you cannot even reconstruct the failing artifact to debug it locally.

## 2. First-Principles Mechanics

Traditional DevOps versions one mutable primary source (`Code`). MLOps must snapshot and correlate three artifacts:

| Artifact Dimension | Traditional Software | ML System |
|---|---|---|
| **1. Code** | App logic, Dockerfiles, tests | Training script, feature definitions, serving runtime |
| **2. Data** | Test fixtures only | Immutable training/validation snapshots (DVC pointers or Lakehouse table versions) |
| **3. Model** | Compiled binary / container image | Learned weights + preprocessing pipeline + signature metadata |

### Five-Point Reproducibility Contract

Every production training run must capture five immutable facts inside the experiment/registry metadata store:
1. **Environment lockfile:** Exact container digest or lockfile (`uv.lock` / pinned `requirements.txt` + CUDA version).
2. **Dataset snapshot ID:** DVC `.dvc` pointer commit or Delta Lake / Apache Iceberg snapshot timestamp.
3. **Code provenance:** Exact Git commit SHA (clean working tree enforced in CI).
4. **Configuration & randomness:** Hyperparameters plus fixed random seeds (`random_state=42`, `torch.manual_seed`).
5. **Evaluation evidence:** Validation metrics computed on a frozen holdout split before registration.

### MLOps Maturity Levels (Google Framework)

Interviewers use these three levels to gauge how much operational toil your platform automates:

| Maturity Level | What Is Automated | Who Triggers Retrain & Deploy | Where It Fits in Production |
|---|---|---|---|
| **Level 0 (Manual)** | Nothing; notebooks exported by hand | Data scientist runs manually & hands pickle file to Ops | Early prototypes only; fails past 1–2 models |
| **Level 1 (Pipeline Automation)** | Data prep $\to$ train $\to$ eval $\to$ register DAG | Human triggers or schedules retrain & approves deploy | **Most production ML systems** — balances control with repeatability |
| **Level 2 (Full CI/CD/CT)** | Code CI + automated Continuous Training + auto-promotion | Monitoring / drift triggers retrain $\to$ gates pass $\to$ auto-rollout | High-velocity domains (ads, real-time fraud, dynamic pricing) |

### Champion vs. Challenger Framing

At Step 4 (`Evaluation`), every new candidate (**challenger**) is benchmarked side-by-side on identical frozen holdout data against the live production model (**champion**). Promotion happens only if the challenger beats or matches primary metrics without regressing safety, bias, or latency budgets.

## 3. Worked Numerical / Trace Example

Trace a real debugging audit across **Code + Data + Model** for a credit model (`v14`):
- On `2026-10-01`, `v12` achieved `AUC = 0.884` (`Git: 3a91c2`, `Iceberg snapshot: 410982`, `seed: 42`).
- On `2026-10-15`, scheduled retrain `v14` ran with **the exact same Git SHA (`3a91c2`)**, yet AUC jumped abnormally to `0.971` offline and failed in production (`0.612` live).
- Pulling `Iceberg snapshot: 410982` vs `411450` reveals an upstream ETL change between those snapshots added a post-approval column containing future default status (`label leakage`). Because snapshot ID, Git SHA, and metrics were recorded together in the registry, pinpointing the bad snapshot takes 5 minutes instead of weeks of guesswork.

## 4. Minimal Code / Config Pattern

Minimal provenance capture in Python logging Git SHA, dataset version tag, seed, and evaluation score to one manifest alongside the model artifact (`ast.parse`-clean):

```python
import hashlib
import json
from pathlib import Path

def record_model_provenance(
    git_sha: str,
    dataset_snapshot_id: str,
    seed: int,
    metrics: dict[str, float],
    model_bytes: bytes,
    out_path: Path,
) -> None:
    artifact_sha256 = hashlib.sha256(model_bytes).hexdigest()
    manifest = {
        "git_sha": git_sha,
        "dataset_snapshot_id": dataset_snapshot_id,
        "random_seed": seed,
        "metrics": metrics,
        "model_sha256": artifact_sha256,
    }
    out_path.write_text(json.dumps(manifest, indent=2))
```

## 5. Failure Modes, Edge Cases & Reality

| Failure Mode | Symptom | Root Cause | Fix |
|---|---|---|---|
| **Mutable dataset overwrite** | Retraining last month's SHA gives new numbers | Training script reads `s3://bucket/latest.parquet` directly | Read immutable timestamped snapshots or DVC/Iceberg IDs |
| **Preprocessing drift** | Accuracy drops sharply on serving | Normalization/scaler fitted in notebook but not bundled inside model pipeline | Bundle preprocessing inside exported pipeline artifact (e.g., sklearn `Pipeline`) |
| **Stale champion comparison** | New model promoted despite being worse on recent traffic | Challenger compared against old training metrics instead of current holdout slice | Evaluate both champion and challenger simultaneously on the same fresh holdout set |
| **Premature Level 2 adoption** | Broken models auto-ship to users | Auto-promotion enabled before robust data/fairness gates exist | Stay at Level 1 with automated training + human promotion approval for high-stakes models |

*What breaks first in practice:* Reading from an unversioned `latest.csv` or unpartitioned warehouse table. Two runs 10 minutes apart train on slightly different rows, destroying reproducibility and making challenger-vs-champion comparisons invalid.

## 6. Interview Angles

- **[Easy]** Why is `git checkout <tag>` insufficient to reproduce an ML model compared to a microservice binary?
  - *Answer:* A microservice depends strictly on source code and pinned libraries. An ML model's weights also depend on the exact training dataset snapshot, feature transformation logic, hyperparameters, and nondeterministic execution order (seeds/GPU reductions). All three artifacts — code, data snapshot, and model metadata — must be jointly versioned.
- **[Medium]** Explain MLOps Maturity Level 1 vs Level 2, and why most companies stop at Level 1 for critical models.
  - *Answer:* Level 1 automates the end-to-end training pipeline so retraining is repeatable, but humans trigger runs or approve promotion. Level 2 adds Continuous Training triggered by drift plus automated gate-based promotion to production. For regulated or high-blast-radius domains (lending, healthcare, pricing), teams intentionally retain a human approval gate at promotion rather than risking silent auto-degradation.
- **[Hard]** A challenger model scores higher overall accuracy than the champion offline (`0.93` vs `0.91`). Should your pipeline promote it automatically?
  - *Answer:* Never on aggregate accuracy alone. First verify both ran on the exact same post-cutoff holdout window (temporal split, no leakage). Second, inspect subgroup slices (fraud tier, geography, rare classes — aggregate accuracy hides catastrophic failure on a `2%` minority class under class imbalance). Third, check p99 inference latency and memory budget, then gate promotion through shadow and canary traffic.
- **Cross-questions to expect:** How do DVC or Apache Iceberg make snapshot pinning practical at terabyte scale? What belongs in a Model Registry vs an Experiment Tracker?
- **Trap:** Benchmarking the challenger against *historical metrics recorded when the champion was originally trained* months ago rather than re-scoring the champion on the **exact same new evaluation dataset**.

## 7. Takeaways & Connections

- Reproducibility in MLOps means pinning **Code SHA + Container Digest + Immutable Data Snapshot + Seed**.
- Evaluate **Champion vs Challenger** on an identical fresh holdout window before registry promotion.
- **Next:** Read [03 — Data & Feature Management](03_data-and-feature-management.md) to eliminate the two deadliest silent ML bugs: training-serving skew and label leakage.
