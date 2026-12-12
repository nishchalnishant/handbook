---
module: "11 — Production ML"
topic: "MLOps Lifecycle and Monitoring"
subtopic: "CT/CD Loops, Reproducibility Pillars, Data/Concept/Prediction Drift, and Modern Drift Monitoring"
prerequisites: ["../04-evaluation/02-error-analysis-and-offline-online-gap.md"]
difficulty: "intermediate"
tags: ["mlops", "monitoring", "data-drift", "concept-drift", "evidently", "reproducibility", "dvc", "mlflow"]
status: "unread"
---
# MLOps Lifecycle and Monitoring

```mermaid
flowchart LR
    DATA["Versioned Data Snapshot (DVC / Lakehouse)"] --> VAL["Data Contract & Schema Gate"]
    VAL --> TRAIN["Reproducible Training (Git + Env + Seed)"]
    TRAIN --> EVAL["Offline Gate (Slice Metrics + Champion Compare)"]
    EVAL -->|"Pass"| REG["Model Registry (Staging -> Canary -> Prod)"]
    EVAL -->|"Fail"| DATA
    REG --> MON["Production Telemetry (Features + Scores + Latency)"]
    MON -->|"Drift / Label Decay"| RETRAIN["CT Trigger (Automated Retrain)"]
    RETRAIN --> VAL
```

## 1. The Problem & Intuition

Classical software only changes behavior when engineers deploy new code. Production ML models degrade silently with **zero code changes**: user demographics shift, upstream ETL teams rename or null out a column, seasonal demand changes, or fraudsters adapt to your threshold. If a model lives as an ad-hoc notebook artifact without pinned data snapshots, preprocessing parity, and continuous telemetry, teams hit two compounding failures: nobody can reproduce "the model from last Tuesday," and accuracy erodes for weeks before delayed labels reveal the loss.

**The core insight:** MLOps extends DevOps CI/CD with **Continuous Training (CT)** and **three-layer ML observability**—treating `code + data + environment + feature transforms` as a single versioned release unit, and monitoring inputs, predictions, and delayed ground truth independently so silent decay surfaces in hours rather than months.

---

## 2. First-Principles Mechanics

### DevOps vs. MLOps & The Four Reproducibility Pillars

| Dimension | Classical DevOps | Production MLOps |
|---|---|---|
| **Versioned Release Unit** | Code + binary + container | **Code (Git) + Data Snapshot (DVC/Iceberg) + Model Artifact + Environment (Docker SHA)** |
| **Automated Testing** | Unit & integration tests | Unit tests + **data schema/distribution gates** + **slice-level model validation** |
| **Release Gate** | Tests pass $\to$ deploy | Offline champion/challenger gate $\to$ shadow $\to$ canary $\to$ progressive rollout |
| **Post-Deploy Failure** | 5xx errors, latency spikes, crashes | **Silent `200 OK` accuracy decay** caused by data, prediction, or concept drift |

Setting random seeds alone does not guarantee reproducibility: identical seeds on a mutated table or upgraded `scikit-learn`/`numpy` wheel yield different models. Pin all four pillars inside every experiment run (MLflow or Weights & Biases).

### MLOps Maturity Levels (0 $\to$ 3)

- **Level 0 (Manual):** Notebook training, manual pickle/artifact handoffs, zero drift telemetry.
- **Level 1 (CT Pipeline Automation):** Automated reproducible training DAGs (Airflow/Kubeflow/Vertex/SageMaker) triggered on schedule or new data; manual deployment.
- **Level 2 (Full ML CI/CD/CT):** PRs run unit + data + model validation gates; registry stages automate canary/rollback; monitoring triggers CT pipelines.
- **Level 3 (Closed-Loop Observability & Governance):** Feature store parity, sliced fairness/calibration monitoring, automated triage rules (distinguishing pipeline bugs from drift before retraining), and audit-ready lineage.

### Three-Layer ML Monitoring: Data vs. Prediction vs. Concept Drift

Because ground-truth labels often arrive days or months late (30-day churn, 90-day credit default), production monitoring must separate three distinct signals:

| Layer | What Shifts | Labels Needed? | Detection Delay | Statistical Signals & Thresholds |
|---|---|---|---|---|
| **Data (Covariate) Drift** | Input feature distribution $P(X)$ | No | Hours | **PSI** ($<0.1$ stable, $0.1\text{–}0.25$ monitor, $>0.25$ shift), **KS statistic $D$** (effect size, not raw p-value at scale) |
| **Prediction Drift** | Output score distribution $P(\hat{Y})$ | No | Minutes–Hours | PSI / JS-divergence on model scores, class positive-rate shift, null/fallback rate |
| **Concept Drift** | Conditional relationship $P(Y \mid X)$ | **Yes** | Label lag (days–months) | Delayed-label AUC/PR-AUC/ECE, residual KS shift, online **ADWIN** / DDM when labels stream |

*(Note on tooling: Evidently removed its legacy `Dashboard` / `DataDriftTab` API in v0.4+. Modern Evidently uses `evidently.report.Report([DataDriftPreset()])`, shown alongside standalone drift math in Section 4.)*

---

## 3. Worked Numerical / Trace Example

Suppose a credit-scoring feature `debt_to_income` has reference training bin proportions $E = [0.25, 0.35, 0.25, 0.15]$ across four fixed quartiles. In production this week, a new acquisition channel shifts live bin proportions to $A = [0.10, 0.25, 0.35, 0.30]$. Let us compute **Population Stability Index (PSI)** step by step:

$$\text{PSI} = \sum_{i=1}^{B} (A_i - E_i) \ln\!\left(\frac{A_i}{E_i}\right)$$

1. Bin 1: $(0.10 - 0.25) \ln(0.10 / 0.25) = (-0.15)(-0.9163) = \mathbf{+0.1374}$
2. Bin 2: $(0.25 - 0.35) \ln(0.25 / 0.35) = (-0.10)(-0.3365) = \mathbf{+0.0336}$
3. Bin 3: $(0.35 - 0.25) \ln(0.35 / 0.25) = (+0.10)(+0.3365) = \mathbf{+0.0336}$
4. Bin 4: $(0.30 - 0.15) \ln(0.30 / 0.15) = (+0.15)(+0.6931) = \mathbf{+0.1040}$

$$\text{PSI} = 0.1374 + 0.0336 + 0.0336 + 0.1040 = \mathbf{0.3086}$$

Since $\text{PSI} = 0.3086 > 0.25$, the distribution shifted significantly toward higher `debt_to_income` ratios—alerting engineering **before** 90-day default labels arrive so the team can inspect whether the shift reflects an upstream ETL unit change (e.g., percentage vs. decimal!) or genuine applicant-mix shift requiring calibration/retraining.

---

## 4. Minimal Production / Reference Pattern

```python
from __future__ import annotations

from typing import Dict, Tuple
import numpy as np


def compute_psi_with_reference_edges(
    reference: np.ndarray,
    current: np.ndarray,
    n_bins: int = 10,
    eps: float = 1e-6,
) -> Tuple[float, np.ndarray]:
    """Compute PSI using fixed quantile bin edges derived strictly from reference data."""
    ref = reference[~np.isnan(reference)]
    cur = current[~np.isnan(current)]
    if ref.size == 0 or cur.size == 0:
        raise ValueError("reference and current arrays must contain non-NaN values")

    quantiles = np.linspace(0.0, 1.0, n_bins + 1)
    edges = np.unique(np.quantile(ref, quantiles))
    if edges.size < 2:
        return 0.0, edges
    edges[0] = -np.inf
    edges[-1] = np.inf

    ref_counts, _ = np.histogram(ref, bins=edges)
    cur_counts, _ = np.histogram(cur, bins=edges)

    ref_pct = np.clip(ref_counts / float(ref.size), eps, None)
    cur_pct = np.clip(cur_counts / float(cur.size), eps, None)
    psi = float(np.sum((cur_pct - ref_pct) * np.log(cur_pct / ref_pct)))
    return psi, edges


def ks_effect_size(reference: np.ndarray, current: np.ndarray) -> float:
    """Two-sample Kolmogorov-Smirnov distance D in [0, 1] without sample-size p-value inflation."""
    ref_sorted = np.sort(reference[~np.isnan(reference)])
    cur_sorted = np.sort(current[~np.isnan(current)])
    grid = np.sort(np.concatenate([ref_sorted, cur_sorted]))
    cdf_ref = np.searchsorted(ref_sorted, grid, side="right") / float(ref_sorted.size)
    cdf_cur = np.searchsorted(cur_sorted, grid, side="right") / float(cur_sorted.size)
    return float(np.max(np.abs(cdf_ref - cdf_cur)))


def monitor_feature_drift(
    reference_batch: Dict[str, np.ndarray],
    current_batch: Dict[str, np.ndarray],
    psi_threshold: float = 0.25,
    ks_threshold: float = 0.15,
) -> Dict[str, Dict[str, float | bool]]:
    """Evaluate PSI and KS distance per feature for scheduled CT/monitoring alerts."""
    report: Dict[str, Dict[str, float | bool]] = {}
    for feat, ref_vals in reference_batch.items():
        cur_vals = current_batch[feat]
        psi_val, _ = compute_psi_with_reference_edges(ref_vals, cur_vals)
        ks_val = ks_effect_size(ref_vals, cur_vals)
        report[feat] = {
            "psi": round(psi_val, 4),
            "ks_d": round(ks_val, 4),
            "alert": (psi_val > psi_threshold) or (ks_val > ks_threshold),
        }
    return report


def run_evidently_drift_report(reference_df, current_df, output_html: str = "drift_report.html") -> None:
    """Modern Evidently v0.4+ / v0.7+ Report API (replaces removed Dashboard/DataDriftTab)."""
    from evidently.report import Report  # type: ignore
    from evidently.metric_preset import DataDriftPreset  # type: ignore

    report = Report(metrics=[DataDriftPreset()])
    report.run(reference_data=reference_df, current_data=current_df)
    report.save_html(output_html)


if __name__ == "__main__":
    rng = np.random.default_rng(42)
    ref = {"income": rng.normal(60_000, 12_000, 2000), "age": rng.normal(38, 9, 2000)}
    cur = {"income": rng.normal(72_000, 14_000, 2000), "age": rng.normal(38, 9, 2000)}
    print("Drift summary:", monitor_feature_drift(ref, cur))
```

---

## 5. Failure Modes, Tradeoffs & Reality

| Failure Mode | Symptom | Root Cause | Fix |
|---|---|---|---|
| **Blind automated retraining** | Retrained model performs worse than yesterday's champion | Upstream ETL bug injected nulls/bad units, triggering CT on corrupt data | Gate every CT pipeline on **data contracts & schema checks** before `train()` runs |
| **KS p-value alert fatigue** | Pager fires every hour on $0.001$ mean shifts | At $N = 10^6$ rows, `ks_2samp` p-value $\to 0$ for trivial differences | Alert on **effect size** ($D > 0.15$ or $\text{PSI} > 0.25$), never raw p-values at scale |
| **Container/preprocessing split** | Serving scores differ from offline evaluation despite same model weights | Feature transforms live in separate Python/Java code outside model container | Package preprocessing + weights together (ONNX / `sklearn.Pipeline`) inside one immutable image |
| **Unbounded label-delay blindness** | Model drifts for 3 months before accuracy dashboard moves | 90-day ground truth lag with no leading indicators | Monitor input PSI, prediction score histogram, and short-horizon proxy signals |
| **Legacy Evidently API crash** | `ImportError: cannot import name 'Dashboard'` in modern Python | Tutorial copied deprecated Evidently `<0.4` `Dashboard`/`DataDriftTab` code | Use `evidently.report.Report([DataDriftPreset()])` |

**What breaks first in practice:** **retraining on corrupted upstream data or missing segment slices.** Teams automate nightly retraining without validating input freshness and null rates—so one bad upstream ingestion silently overwrites a healthy production champion with a broken model, and aggregate metrics look fine while one region or mobile client breaks completely.

---

## 6. Interview Angles

### [Easy] How does MLOps differ from traditional software DevOps?
DevOps automates deterministic code builds, unit/integration tests, and deployments; MLOps must additionally version **datasets** and **model artifacts**, run **statistical validation gates** (schema, distribution bounds, slice performance), and monitor for **silent behavioral decay** when real-world data shifts without any code change. Furthermore, ML deployments require gradual traffic strategies (shadow, canary) tied to prediction and business guardrails rather than just HTTP error rates.

**Cross-questions to expect:**
- *What are the four things you must pin to guarantee reproducibility of a 6-month-old model?* — Code commit (Git SHA), exact training data snapshot (DVC hash or Delta/Iceberg snapshot ID), environment (Docker digest / lockfile), and hyperparameters + random seeds.
- *Why isn't setting `np.random.seed(42)` enough?* — Mutable upstream tables or upgraded package versions produce completely different models from the same code and seed.

**Trap:** Defining MLOps as "using MLflow and Kubernetes"—tools do not eliminate silent skew or unvalidated retraining.

### [Medium] Labels for your loan-default model take 90 days to mature. How do you detect degradation within 24 hours of deployment?
Relying on 90-day delayed accuracy creates a three-month blind spot. Monitor three fast layers in order: (1) **Operational & pipeline integrity** (feature null rate, schema violations, fallback/default rate, latency p99—seconds to minutes); (2) **Input & prediction drift** (feature-level PSI/KS distance vs. training baseline and predicted probability histogram shifts—hours); and (3) **Short-horizon proxy labels** (30-day early delinquency, payment bounce rates, or manual underwriting override rates—days to weeks). When input PSI spikes on a single feature, verify pipeline correctness before retraining.

**Cross-questions to expect:**
- *If input PSI exceeds 0.25, should you immediately trigger automated retraining?* — No! First inspect whether prediction scores shifted or whether an upstream ETL unit bug (e.g., cents vs. dollars) occurred; retraining on buggy ETL data bakes corruption into the weights.
- *What if inputs and prediction histograms are stable, yet default losses still jump at day 90?* — That is **concept drift** ($P(Y \mid X)$ shifted, e.g., macro recession): retrain with recent labeled windows or recency-weighted samples once sufficient labels mature.

**Trap:** Claiming "we use KS p-value < 0.05 to trigger alerts"—at production traffic volume, tiny meaningless shifts trigger constant false alarms.

### [Hard] Design a Continuous Training (CT) pipeline that prevents a broken upstream feed from auto-promoting a worse model.
Enforce a gated DAG (Airflow/Kubeflow/Vertex):
1. **Ingestion & Freshness Gate:** Verify expected partition row counts ($\pm 3\sigma$), null rates, and schema contract (Great Expectations/Deequ); **abort immediately** on failure without touching training.
2. **Point-in-Time Snapshot & Reproducible Train:** Materialize an immutable dataset snapshot hash (DVC/Iceberg), train inside a pinned container, and log lineage + slice metrics.
3. **Dual Evaluation Gate:** Challenger must beat a minimum absolute floor AND show no statistically significant regression against the **current Production champion** across critical demographic/device slices and calibration (ECE).
4. **Staged Promotion:** Register to `Staging` $\to$ run isolated **Shadow** check (verify latency + score agreement) $\to$ **Canary** (5% $\to$ 25% $\to$ 100%) with debounced automated rollback if business/error guardrails breach.

**Cross-questions to expect:**
- *If your automated CT pipeline rolls back twice in a row, what happens?* — Add a rollback circuit breaker: after 1–2 automated rollbacks, freeze auto-promotion and require human root-cause approval to prevent deploy-rollback thrashing.
- *How do you keep preprocessing in sync between the CT trainer and the serving container?* — Fit preprocessing inside a single serialized pipeline (`sklearn.Pipeline` / ONNX graph) or shared Feature Store definition so training and serving execute identical transforms.

**Trap:** Checking only `train.py` exit code 0 before registering a model as `Production`.

---

## 7. Takeaways & Connections

- **Pin all four reproducibility pillars:** Code, immutable data snapshot, environment digest, and hyperparameters/seeds.
- **Monitor in three label-lag-aware layers:** Pipeline/schema health (minutes), feature/score PSI & KS effect size (hours), and delayed-label concept drift (weeks).
- **Gate CT before training, not just before deploy:** Schema and freshness contracts stop corrupt data from poisoning automated retrains.
- **Next lesson:** [02 — Deployment Patterns](02-deployment-patterns.md) covers shadow, canary, blue-green, A/B power, and safe quantile-binned drift/rollback automation.
