---
module: "17 — MLOps"
topic: "Pipelines: CI, CT, CD, and CM"
subtopic: "Continuous Training triggers, pipeline orchestrators, data linting, and evaluation gates"
prerequisites: ["04_experiment-tracking-and-registry.md"]
difficulty: "intermediate"
tags: ["mlops", "continuous-training", "kubeflow", "airflow", "evaluation-gates", "great-expectations"]
status: "unread"
---

# 05 — Pipelines: CI, CT, CD, and CM

Traditional DevOps stops at `CI -> CD -> Monitor` because compiled code does not decay on its own. An ML pipeline adds **CT (Continuous Training)** and **CM (Continuous Monitoring)** because data evolves continuously — closing an automated loop between production drift signals and fresh model builds.

```mermaid
flowchart TD
    TRIG["Trigger: Drift Alert / Schedule / +N New Labels"] --> CI["Data Linting (Great Expectations / TFDV)"]
    CI --> FEAT["Build Features (Feast Offline)"]
    FEAT --> CT["Train Challenger Model (CT Container)"]
    CT --> GATE{"Eval Gates Pass vs Champion?"}
    GATE -->|"Fail"| STOP["Alert Team & Abort Promotion"]
    GATE -->|"Pass"| REG["Register Staging / Challenger"]
    REG --> CD["CD Rollout (Shadow -> Canary -> Prod)"]
    CD --> CM["CM Loop (Latency + Drift Telemetry)"]
    CM -->|"Threshold Breached"| TRIG
```

## 1. The Problem & Intuition

Suppose fraudsters adapt tactics every four weeks. If retraining stays manual, model precision slides silently until chargebacks spike enough to trigger an incident. Conversely, automating `train.py` blindly on a cron schedule *without* data linting and evaluation gates guarantees corrupting production the first time an upstream data feed shifts units or emits nulls. Production MLOps requires **automated pipelines guarded by strict data and metric gates**.

## 2. First-Principles Mechanics

### Mapping DevOps CI/CD to ML CI/CT/CD/CM

| Loop Stage | Conventional Software | ML Engineering Equivalent | Key Tooling |
|---|---|---|---|
| **CI** (Continuous Integration) | Lint source, unit tests, build image | Test feature functions, validate training script, enforce schema contracts | pytest, Ruff, Great Expectations, GitHub Actions |
| **CT** (Continuous Training) | *Does not exist* | Automatically re-execute data prep $\to$ training $\to$ eval DAG on fresh data | Kubeflow Pipelines, Vertex AI, SageMaker, Airflow |
| **CD** (Continuous Delivery) | Deploy container if CI tests pass | Promote challenger from Staging $\to$ Production if evaluation gates pass | ArgoCD + KServe / Triton / Seldon |
| **CM** (Continuous Monitoring) | Uptime, p99 latency, 5xx errors | Infra metrics + input PSI/KS drift + proxy confidence & delayed accuracy | Prometheus + Evidently AI / WhyLabs / Arize |

### What Triggers a CT Pipeline?

1. **Drift Detection:** Input distribution metric (PSI/KS) breaches threshold relative to training baseline.
2. **Schedule:** Predictable cadence (weekly/monthly) matching domain seasonality.
3. **Labeled Data Volume Threshold:** Sufficient verified labels arrived (e.g., `50,000` resolved orders).
4. **Business KPI Decay:** Observed conversion, fraud catch rate, or click-through rate drops below SLO.

### Pipeline Orchestrators & Evaluation Gates

Unlike linear Jenkins bash steps, ML training pipelines form **Directed Acyclic Graphs (DAGs)** that pass multi-GB datasets between isolated containers (`Kubeflow Pipelines`, `Vertex AI Pipelines`, `SageMaker Pipelines`, `Apache Airflow` / `Dagster`). Notice the two mandatory quality gates:
- **Upstream Data Gate ("Data Linting"):** Fails fast *before* burning GPU dollars if required columns become `>5%` null, row count drops `>50%`, or enum sets gain broken categories.
- **Downstream Evaluation Gate ("ML Integration Test"):** Blocks registry promotion unless the challenger outperforms (or stays within tolerance of) the live champion on overall score, **minority subgroup fairness**, and **latency/size budget**.

## 3. Worked Numerical / Trace Example

Trace an automated CT run triggered on Sunday (`new labels = 85,000`) for a payment fraud model:
1. **Data Linting Gate:** Expected nightly row volume `[80k, 120k]`, null rate `< 0.5%`. Sunday batch passes (`85,120` rows, `0.12%` nulls). Zero GPU compute wasted on bad data.
2. **Training & Champion/Challenger Benchmark:**
   - Champion (`v9` live): `Recall@1%FPR = 0.782`, `Region_EU Recall = 0.710`, `p99 = 6.1 ms`.
   - Challenger (`v10`): `Recall@1%FPR = 0.794` (`+0.012`), **`Region_EU Recall = 0.610` (`-0.100` drop!)**, `p99 = 6.4 ms`.
3. **Gate Verdict:** Although headline global metric improved by `+1.2%`, the slice regression gate (`max_subgroup_drop <= 0.02`) catches the `10%` drop on European transactions (caused by sparse EU sampling in last week's window) and **aborts promotion**, paging the ML owner while keeping `v9` safely online.

## 4. Minimal Code / Config Pattern

Minimal Python evaluation gate checking global regression, subgroup floor, and latency threshold (`ast.parse`-clean):

```python
from dataclasses import dataclass

@dataclass(frozen=True)
class EvalReport:
    overall_auc: float
    min_slice_auc: float
    p99_ms: float

def passes_promotion_gate(
    champion: EvalReport,
    challenger: EvalReport,
    max_regression: float = 0.005,
    max_latency_ms: float = 15.0,
) -> tuple[bool, str]:
    if challenger.overall_auc < champion.overall_auc - max_regression:
        return False, f"Overall AUC regressed: {challenger.overall_auc:.3f}"
    if challenger.min_slice_auc < champion.min_slice_auc - max_regression:
        return False, f"Subgroup slice regressed: {challenger.min_slice_auc:.3f}"
    if challenger.p99_ms > max_latency_ms:
        return False, f"Latency SLA exceeded: {challenger.p99_ms:.1f}ms"
    return True, "Approved for Staging rollout"
```

## 5. Failure Modes, Edge Cases & Reality

| Failure Mode | Symptom | Root Cause | Fix |
|---|---|---|---|
| **Missing data validation before GPU train** | Pipeline burns `$400` in GPU time before producing NaN model | Corrupted upstream ETL feed enters trainer unchecked | Put Great Expectations / Pandera gate strictly *before* GPU step |
| **Circular drift-retrain storm** | Model retrains daily on corrupted traffic, degrading rapidly | Bad model feedback loop alters user behavior $\to$ triggers new drift retrain | Require human sign-off or cooldown windows + feedback de-biasing |
| **Monolithic single-container DAG** | Retuning evaluation metric requires re-running 3h preprocessing | Prep, train, and eval coupled inside one script | Split pipeline into cacheable Kubeflow/Dagster steps passing URIs |
| **Code CI disconnected from CT** | Feature transform bug deployed to prod before model catches up | Feature PR tested with mock dict, not full CT smoke train | Run fast synthetic-data end-to-end CT smoke test on feature PRs |

*What breaks first in practice:* Re-running an entire 4-hour training pipeline only to discover downstream that an upstream column renamed `amount_usd` to `amount_cents` — cured immediately by inserting a 5-second schema validation step at node 1 of the DAG.

## 6. Interview Angles

- **[Easy]** Why does MLOps introduce Continuous Training (CT) when traditional DevOps already has CI and CD?
  - *Answer:* CI validates new code changes and CD deploys builds. CT exists because ML performance decays even with zero code edits as real-world data shifts — requiring an automated loop that retrains on fresh snapshots, checks metrics against the champion, and produces a new candidate artifact.
- **[Medium]** How do evaluation gates differ from standard unit/integration tests in CI?
  - *Answer:* Software tests are binary pass/fail assertions on deterministic code behavior. ML evaluation gates are relative statistical comparisons (`challenger >= champion - epsilon`) spanning headline quality, slice-level fairness, calibration, and serving latency — and must block automated promotion whenever any critical slice regresses.
- **[Hard]** You enable automated CT on a credit-risk model. Two months later, approval rates spiral downward even though validation AUC looks healthy. What happened?
  - *Answer:* **Feedback loop / selection bias:** Once the model rejects applicants, you never observe ground-truth repayment for rejected applicants (`censored labels`). Retraining strictly on approved/paid outcomes narrows the training population slice-by-slice, creating self-reinforcing drift. Mitigate via controlled exploration buckets, periodic human audits, and Level 1 promotion review.
- **Cross-questions to expect:** When would you pick Airflow vs Kubeflow Pipelines? How do you avoid running expensive multi-hour CT on every Git PR?
- **Trap:** Putting `great_expectations` validation **after** training or relying solely on aggregate validation accuracy without slice checks.

## 7. Takeaways & Connections

- Put cheap **data linting (`CI for data`) first** in every DAG so bad snapshots fail in seconds, never after GPU hours.
- Gate every **CT $\to$ Registry promotion** on relative Champion-vs-Challenger quality, slice safety, and serving latency bounds.
- **Next:** Ship passing candidates safely to live traffic in [06 — Deployment & Serving](06_deployment-and-serving.md).
