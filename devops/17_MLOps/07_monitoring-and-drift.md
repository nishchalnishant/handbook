---
module: "17 — MLOps"
topic: "Model Monitoring and Drift"
subtopic: "Infra vs model monitoring, data drift vs concept drift, PSI/KS tests, and delayed-label proxies"
prerequisites: ["06_deployment-and-serving.md"]
difficulty: "intermediate"
tags: ["mlops", "monitoring", "data-drift", "concept-drift", "psi", "evidently"]
status: "unread"
---

# 07 — Monitoring and Drift

Standard observability proves your service container is alive; it reveals almost nothing about whether predictions remain calibrated. Closing the MLOps loop requires layering distribution drift telemetry and proxy confidence monitoring on top of Prometheus and OpenTelemetry.

```mermaid
flowchart LR
    API["Serving Pods (Log Inputs + Probabilities)"] --> INF["Infra Telemetry (Prometheus: Latency, 5xx, GPU Mem)"]
    API --> MOD["Drift Engine (Evidently / WhyLabs: Compare Ref vs Live)"]
    MOD -->|"PSI > 0.25 or KS p < 0.01"| ALERT["Alertmanager / PagerDuty"]
    ALERT --> CT["Trigger Continuous Training (Lesson 05)"]
    GT["Delayed Ground Truth Arrives"] --> MOD
```

## 1. The Problem & Intuition

Suppose a checkout fraud classifier maintains `99.99%` availability and `12 ms` p99 latency all quarter. Meanwhile, high inflation shifts average basket size upward and fraudsters switch to stolen virtual cards. Nobody modified code and Prometheus stays completely green, yet false declines double. Traditional infrastructure telemetry watches *whether the pipe flows*; ML monitoring watches *whether the meaning inside the pipe shifted*.

## 2. First-Principles Mechanics

### Data Drift vs. Concept Drift

- **Data Drift (Covariate Shift):** The statistical distribution of input features $P(X)$ changes while the true relationship $P(Y \mid X)$ stays intact. *Example:* Inflation shifts average applicant income up by 15%, moving live rows into sparse regions of the training curve.
- **Concept Drift:** The underlying input-to-output rule $P(Y \mid X)$ itself changes even when inputs look numerically unchanged. *Example:* Remote-work adoption changes `"login from two cities in 24h"` from strong fraud signal to normal travel/VPN behavior.

> **Mnemonic:** **Data drift** = the questions changed (`P(X)` shifted). **Concept drift** = the answer key changed (`P(Y|X)` shifted). Simply oversampling old-label data cannot cure concept drift — fresh ground-truth labels are required.

### Core Drift Statistics & Thresholds

| Metric / Test | Best Feature Type | Standard Interpretation / Alert Threshold |
|---|---|---|
| **PSI (Population Stability Index)** | Numeric (binned) or Categorical | `< 0.10`: stable · `0.10 – 0.25`: moderate watch · `> 0.25`: **significant shift, investigate / retrain** |
| **KS Test (Kolmogorov–Smirnov)** | Continuous Numeric | Measures max gap between empirical CDFs; reject same-distribution if `p < 0.01` on capped sample size |
| **Chi-Squared ($\chi^2$) Test** | Discrete / Categorical | Flags emerging unknown categories or sudden share shifts across enums |
| **Jensen–Shannon Divergence** | Numeric or Categorical | Symmetric, bounded `[0, 1]` entropy distance popular in automated monitors |

### Handling the Delayed-Label Problem

True outcomes frequently lag predictions by weeks or months (90-day credit default, annual subscription churn). Because real accuracy cannot be plotted in real time, monitor four **leading proxy signals**:
1. **Prediction probability distribution:** Sudden pile-up near `0.5` signals collapsing confidence.
2. **Input feature drift (PSI):** Breaks immediately when upstream feeds break or populations shift.
3. **Null / out-of-range rate:** Catches broken ETL schema migrations instantaneously before statistics run.
4. **Immediate proxy KPIs:** Click-through rate, user abandonment, or manual review queue spike.

## 3. Worked Numerical / Trace Example

Compute **PSI** step by step for an `order_amount` feature binned into 3 buckets (`Ref` = training baseline, `Cur` = this week's live traffic):
Recall $\text{PSI} = \sum_{i} (C_i - R_i) \ln(C_i / R_i)$:
- Bucket Low (`<$50`): Ref $R_1 = 0.50$, Cur $C_1 = 0.25 \implies (0.25 - 0.50)\ln(0.25 / 0.50) = (-0.25)(-0.693) = \mathbf{0.173}$.
- Bucket Mid (`$50–$200`): Ref $R_2 = 0.35$, Cur $C_2 = 0.35 \implies (0.35 - 0.35)\ln(1) = \mathbf{0.000}$.
- Bucket High (`>$200`): Ref $R_3 = 0.15$, Cur $C_3 = 0.40 \implies (0.40 - 0.15)\ln(0.40 / 0.15) = (0.25)(0.981) = \mathbf{0.245}$.

**Total $\text{PSI} = 0.173 + 0.000 + 0.245 = 0.418 > 0.25$!** Even though zero errors occurred, PSI immediately fires a major drift warning weeks before delayed chargeback labels arrive.

## 4. Minimal Code / Config Pattern

Minimal zero-dependency Python PSI calculator (`ast.parse`-clean) safe to embed in scheduled monitoring jobs:

```python
import math

def calculate_psi(ref_shares: list[float], cur_shares: list[float], eps: float = 1e-6) -> float:
    total = 0.0
    for r, c in zip(ref_shares, cur_shares):
        r_safe = max(r, eps)
        c_safe = max(c, eps)
        total += (c_safe - r_safe) * math.log(c_safe / r_safe)
    return round(total, 4)

# Example: high-ticket order surge triggers > 0.25 alert
psi_value = calculate_psi([0.50, 0.35, 0.15], [0.25, 0.35, 0.40])
```

## 5. Failure Modes, Edge Cases & Reality

| Failure Mode | Symptom | Root Cause | Fix |
|---|---|---|---|
| **KS test false alarms at high N** | Alerts page hourly on trivial distribution noise | With 1M live rows, two-sample KS detects tiny irrelevant shifts (`p < 0.001`) | Prefer bounded distance metrics (**PSI / JS divergence**) or cap KS sample window to ~5k rows |
| **Monitoring all 200 raw features equally** | Alert fatigue ignores critical failures | Low-importance column drifts noisily and pages on-call | Weight drift alerts by feature importance / track top-10 SHAP contributors closely |
| **Silent schema coercion masking drift** | PSI reads `0.0` while predictions degrade | Serving middleware turns new unknown categories into `0` before logging | Validate raw un-imputed API payloads alongside transformed feature vectors |
| **Retrain triggered without new labels** | Retrained model performs equally badly | Concept drift struck, yet pipeline re-fit on stale historical labels | Wait for minimum verified post-shift labels or fall back to rules temporarily |

*What breaks first in practice:* Using statistical p-values (like raw KS `p < 0.05`) on massive production traffic streams — large $N$ turns tiny 0.2% fluctuations into constant false pages, causing engineers to mute the monitoring channel entirely.

## 6. Interview Angles

- **[Easy]** Why isn't uptime, CPU, and p99 latency monitoring enough for an ML endpoint?
  - *Answer:* Infrastructure checks confirm the process answers requests cleanly, not that features match training assumptions or predicted probabilities remain calibrated. Data corruption and real-world shifts silently degrade business outcomes under green `HTTP 200` dashboards.
- **[Medium]** Distinguish Data Drift from Concept Drift with a concrete production mitigation for each.
  - *Answer:* Data drift shifts input feature distribution $P(X)$ (detected immediately via PSI/JS divergence; mitigated by recalibration, broader sampling, or weighting recent data). Concept drift alters the ground-truth relationship $P(Y \mid X)$ (detected via delayed-label error rate or proxy KPI drops; mitigated only by gathering newly labeled post-shift data and sliding out pre-shift historical labels).
- **[Hard]** Production model precision drops `12%` overnight with zero code deployments. Walk through your triage sequence.
  - *Answer:* (1) Verify service liveness/latency and serving image/model digest in Kubernetes to confirm no silent deployment occurred; (2) inspect raw incoming payload null-rates and schema logs (`training-serving skew` from an upstream producer edit); (3) run PSI across top model features against training baseline (`data drift`); (4) verify online feature store freshness timestamps; (5) check recent labeled outcomes for external behavior shifts (`concept drift`).
- **Cross-questions to expect:** Why does KS break at high sample counts compared to PSI? How do you monitor models whose ground truth takes 6 months to arrive?
- **Trap:** Feeding imputed/clamped values (`fillna(0)`) into the drift logger instead of logging raw inputs — hiding an upstream schema break completely.

## 7. Takeaways & Connections

- Layer **Model Monitoring** (schema nulls, PSI/JS input drift, confidence shifts, delayed accuracy) cleanly atop **Infra Monitoring**.
- Use bounded magnitude metrics (**PSI / JS**) rather than raw p-values at high traffic, and prioritize drift alerts by feature importance.
- **Next:** Configure the underlying compute and GPU cluster infrastructure efficiently in [08 — Platform, GPU & Cost](08_platform-gpu-and-cost.md).
