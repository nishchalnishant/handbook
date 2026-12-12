---
module: "13 — ML System Design"
topic: "Customer LTV Prediction"
subtopic: "Right-Censoring, BG/NBD + Gamma-Gamma, Segment Calibration & Acquisition Bidding"
prerequisites: ["../01-ml-system-design-framework.md", "../02-ml-engineering-and-patterns.md"]
difficulty: "intermediate"
tags: ["system-design", "ltv", "survival-analysis", "bg-nbd", "calibration", "bidding"]
status: "unread"
---
# Customer Lifetime Value (LTV) Prediction System Design

```mermaid
flowchart LR
    EVT["Touchpoints & Orders<br/>(Kafka / Kinesis)"] --> RT["Streaming Features<br/>(Flink)"]
    EVT --> BAT["Batch RFM & Cohorts<br/>(Spark / dbt)"]
    RT --> FS["Feature Store<br/>(Redis + Cold-Start Priors)"]
    BAT --> FS
    FS -->|"Sparse <5 Orders"| PROB["BG/NBD + Gamma-Gamma<br/>(Survival + AOV)"]
    FS -->|"Rich >=10 Orders"| ML["Two-Stage / Tweedie GBM<br/>P(convert) * E[LTV | convert]"]
    PROB --> CAL["Segment Isotonic Calibrator<br/>(Channel x Geo x Device)"]
    ML --> CAL
    CAL -->|"Real-Time <200 ms"| BID["Value-Based Bidding<br/>Max CPA = Margin / Target ROAS"]
    CAL -->|"Nightly Batch"| CRM["CRM / Retention / Finance"]
    BID -->|"Delayed 90d Revenue"| CAL
```

## 1. The Problem & Intuition

Predicting Customer Lifetime Value (LTV) answers a deceptively simple question: *how much net contribution margin will a customer generate over the next $H$ days?* At `100M+` customers, LTV powers two distinct loops: **real-time acquisition bidding** (`<200 ms` on signup/purchase pixel fire to pass conversion value to Google/Meta Ads) and **nightly CRM/finance scoring** (churn win-backs, discount gating, cohort revenue forecasting).

Two statistical traps break naive regression immediately:
1. **Right-censoring:** A user acquired yesterday has `USD 20` of observed spend only because one day has elapsed—not because their true LTV is `USD 20`. Regressing directly on realized revenue-to-date teaches the model that *"new user = low LTV,"* starving acquisition of your best new cohorts.
2. **Unit & calibration mismatch:** Acquisition bidding converts predicted LTV into a **Max CPA bid** or **Net LTV** check:
   $$\text{Net LTV} = \mathbb{E}[\text{LTV} \mid x] \times m - \text{CAC}, \qquad \text{Max CPA} = \frac{\mathbb{E}[\text{LTV} \mid x] \times m}{\text{target\_ROAS}}$$
   where $m \in (0, 1]$ is gross margin rate (dollars per dollar of revenue) and $\text{target\_ROAS}$ is a dimensionless target return ratio (e.g., `2.0x`). Notice the dimensional consistency: dividing dollars of expected margin by a dimensionless ratio yields dollars of Max CPA—never subtract a dimensionless ratio like `target_ROAS` from dollars! And because LTV is heavily right-skewed (Pareto tail), segment-level mean calibration matters far more than individual RMSE.

---

## 2. First-Principles Mechanics

### Contractual vs. Non-Contractual Settings & Metric Choice

| Dimension | Contractual (SaaS, Subscriptions) | Non-Contractual (E-Commerce, Marketplaces) |
|---|---|---|
| **Churn signal** | Explicit cancellation event | Latent—customer silently stops buying |
| **Core model** | Survival hazard (`Weibull AFT` / `Cox PH`) + expansion MRR | `BG/NBD` (Buy-Till-You-Die) + `Gamma-Gamma`, or time-cutoff GBM |
| **Key pitfall** | Constant `MRR / churn_rate` ignores tenure-decaying hazard & seat upgrades | Short-gap vs. dead ambiguity (`6`-month silence could be active seasonal buyer) |

| Downstream Consumer | Required Property | Recommended Evaluation Metric |
|---|---|---|
| **Acquisition bidding** | Unbiased dollar expectation per `channel x cohort` | Segment calibration ratio ($\sum \hat{y} / \sum y \in [0.95, 1.05]$) |
| **Retention / win-back** | Relative customer ordering | Spearman rank correlation, top-decile revenue capture |
| **Finance forecasting** | Aggregate cohort curve accuracy | Cohort-level MAPE across 30/90/365d horizons |

### Probabilistic Models (`BG/NBD` + `Gamma-Gamma`) vs. ML (`GBM` / `Tweedie` / `Two-Stage`)

For sparse users (`<5` purchases), tree models overfit noise; **BG/NBD** imposes two clean population priors using only Recency ($t_x$), Frequency ($x$), and Tenure ($T$):
1. **Transaction rate** while alive: Poisson($\lambda$) with population heterogeneity $\lambda \sim \text{Gamma}(r, \alpha)$.
2. **Post-purchase dropout:** Geometric coin flip with probability $p$ after each order, $p \sim \text{Beta}(a, b)$.

Pairing `BG/NBD` with **Gamma-Gamma** (modeling average order value independently of purchase frequency) outputs a full predictive distribution from just RFM counts. For rich behavioral histories (`>=10` events: browse-to-buy ratio, return rate, coupon dependency, app vs. web mix), switch to a **two-stage model** (`P(converts) * E[LTV | converts]`) or **Tweedie / log1p GBM** trained across **multiple fixed historical cutoff dates** $t_c$ (keeping only cohorts acquired $\ge H$ days before $t_c$ so the $H$-day forward label is 100% uncensored).

### Segment-Level Calibration & Uncertainty Discounting

A global model can have `1.00` overall calibration while overpredicting paid social by `+40%` and underpredicting organic search by `-30%`. Fit post-hoc **Isotonic Regression** per `channel` (falling back to global calibrator for rare sources), and apply a sample-size confidence discount when bidding on sparse cold-start segments (`predicted_ltv - z * std_error`).

---

## 3. Worked Numerical / Trace Example

Suppose an e-commerce growth team evaluates two acquisition channels (`FB_Prospecting` and `Paid_Search`) using a 90-day horizon, gross margin rate $m = 0.35$, and required return on ad spend $\text{target\_ROAS} = 2.0$:

1. **Two-stage prediction (`FB_Prospecting` new signup):**
   - Conversion classifier predicts $P(\text{purchase in 90d}) = 0.25$.
   - Conditional 90-day revenue model predicts $\mathbb{E}[\text{Revenue} \mid \text{converts}] = \text{USD } 180.00$.
   - Unconditional expected 90d LTV:
     $$\mathbb{E}[\text{LTV}_{90}] = 0.25 \times 180.00 = \text{USD } 45.00$$
2. **Expected Margin, Max CPA, and Net LTV:**
   - Expected gross margin:
     $$\mathbb{E}[\text{Margin}_{90}] = 45.00 \times 0.35 = \text{USD } 15.75$$
   - Maximum allowable acquisition bid at $\text{target\_ROAS} = 2.0$ (on gross margin):
     $$\text{Max CPA} = \frac{45.00 \times 0.35}{2.0} = \frac{15.75}{2.0} = \text{USD } 7.88$$
   - If the actual paid `CAC = USD 6.50`, expected unit contribution is:
     $$\text{Net LTV} = 15.75 - 6.50 = +\text{USD } 9.25$$
3. **Why calibration failure destroys margin:** Suppose `FB_Prospecting` lacks segment calibration and overpredicts $\mathbb{E}[\text{LTV}_{90}]$ by `40%` (`USD 63.00` instead of `USD 45.00`). Max CPA jumps to $(63.00 \times 0.35)/2.0 = \text{USD } 11.03$, causing the ad platform to buy clicks up to `USD 11.03` for customers generating only `USD 15.75` gross margin (`1.43x` realized ROAS, violating the `2.0x` floor!).

---

## 4. Minimal Production / Reference Pattern

```python
from __future__ import annotations

import math
from dataclasses import dataclass


@dataclass(frozen=True)
class AcquisitionEconomics:
    gross_margin_rate: float = 0.35
    target_roas: float = 2.0

    def expected_margin(self, expected_ltv_usd: float) -> float:
        return expected_ltv_usd * self.gross_margin_rate

    def max_cpa_usd(self, expected_ltv_usd: float) -> float:
        if self.target_roas <= 0:
            raise ValueError("target_roas must be positive.")
        return self.expected_margin(expected_ltv_usd) / self.target_roas

    def net_ltv_usd(self, expected_ltv_usd: float, cac_usd: float) -> float:
        return self.expected_margin(expected_ltv_usd) - cac_usd


def two_stage_conservative_ltv(
    p_convert: float,
    cond_ltv_usd: float,
    cond_std_usd: float,
    segment_sample_n: int,
    channel_cal_multiplier: float = 1.0,
) -> float:
    """Two-stage E[LTV] with segment calibration and small-N uncertainty discount."""
    raw_ltv = p_convert * cond_ltv_usd * channel_cal_multiplier
    if segment_sample_n <= 0:
        return 0.0
    # Shrink bid slightly when segment sample size is small (cold-start protection)
    uncertainty_haircut = min(0.30, 2.0 / math.sqrt(segment_sample_n))
    return max(0.0, raw_ltv - 0.5 * p_convert * cond_std_usd * uncertainty_haircut)


def cohort_calibration_ratio(actuals: list[float], preds: list[float]) -> float:
    """Segment calibration ratio; 1.0 = unbiased, >1.0 = underpredicting."""
    pred_sum = sum(preds)
    if pred_sum <= 0 or len(actuals) != len(preds):
        raise ValueError("Invalid actual/pred vectors for calibration ratio.")
    return sum(actuals) / pred_sum


if __name__ == "__main__":
    econ = AcquisitionEconomics(gross_margin_rate=0.35, target_roas=2.0)
    expected_ltv = 0.25 * 180.0
    max_cpa = econ.max_cpa_usd(expected_ltv)
    net_ltv = econ.net_ltv_usd(expected_ltv, cac_usd=6.50)

    assert abs(expected_ltv - 45.0) < 1e-9
    assert abs(max_cpa - 7.875) < 1e-9
    assert abs(net_ltv - 9.25) < 1e-9

    safe_ltv = two_stage_conservative_ltv(
        p_convert=0.25, cond_ltv_usd=180.0, cond_std_usd=60.0, segment_sample_n=100
    )
    ratio = cohort_calibration_ratio([44.0, 46.0], [45.0, 45.0])
    print(f"Max CPA: USD {max_cpa:.2f} | Net LTV: USD {net_ltv:.2f} | Conservative LTV: USD {safe_ltv:.2f} | Cal ratio: {ratio:.3f}")
```

---

## 5. Failure Modes, Tradeoffs & Reality

| Failure Mode | Symptom | Root Cause | Fix |
|---|---|---|---|
| **Right-Censoring / Simpson's Paradox** | New cohorts appear worse than old cohorts | Trained on cumulative revenue-to-date rather than fixed $H$-day window | Use fixed historical cutoff dates with $\ge H$ maturity + `tenure` feature |
| **Selection Bias (Purchasers-Only)** | Overbids wildly on new non-converting signups | Trained only on repeat buyers; scored on all signups | Two-stage framing: `P(converts) * E[LTV | converts]` |
| **Acquisition Feedback Loop** | Offline calibration looks crisp while incremental ROAS drops | Model only sees users won under previous high-LTV bids | Reserve `2%–5%` channel holdouts / exploration spend + IPS reweighting |
| **Macro Regime / Whale Outliers** | Single whale flips RMSE or A/B test p-value; post-holiday drift | Pareto tail variance and stale training vintage | Winsorize labels (`P99`), time-decay weights, short-window early-revenue trackers |
| **Customer Win-Back Gaming** | High-LTV users pause activity to trigger promo coupons | Exposure of internal LTV tiers in consumer-facing discount rules | Decouple external acquisition LTV from consumer promo triggers |

**What breaks first in practice:** **90-day feedback delay** during shifting channel mixes. Teams wait three months to discover a paid-social campaign brought low-retention coupon hunters, bleeding acquisition budget in the meantime. Pair your 90-day model with **7-day and 14-day leading trajectory checks** (early repeat rate, return rate, and channel calibration ratio) that trigger fast calibration updates.

---

## 6. Interview Angles

### [Easy] Why can't you train a regression model directly on each customer's historical revenue-to-date?
Historical revenue-to-date is **right-censored**: customers acquired 10 days ago have observed far less revenue than customers acquired 2 years ago purely due to observation length, not lower underlying value. A model trained on raw cumulative revenue learns `tenure` as the dominant proxy and systematically underpredicts newly acquired cohorts. Fix via fixed cutoff windows (`t_c` to `t_c + 90d` for mature cohorts) or survival/BG-NBD modeling.

**Cross-questions to expect:**
- *Isn't censoring just missing data that we can drop?* -> No—dropping recent/active users throws away your newest acquisition regimes and biases training toward long-churned users.

**Trap:** Imputing censored rows with the global mean, which compresses variance across channels and destroys bidding differentiation.

### [Medium] Product wants 90-day realized LTV as the primary A/B test metric. What are the risks?
Three bottlenecks: (1) **iteration speed**—waiting 90 days freezes product launches; (2) **Pareto variance**—a tiny fraction of whale orders dominates standard errors, shrinking statistical power; and (3) **predicted-LTV blindness**—if you substitute predicted LTV from a pre-experiment model, the model may be insensitive to the UI/UX change being tested, biasing results toward a false null. Use validated short-horizon surrogates (e.g., 14d net revenue + retention) verified against historical 90d experiment lifts, and report both Winsorized (`P99`) and uncapped revenue.

**Cross-questions to expect:**
- *How do you validate a 14-day surrogate?* -> Measure treatment-effect correlation across *past* A/B tests, not cross-sectional correlation on observational users.

**Trap:** Blindly swapping realized LTV for predicted LTV in experiments testing new product surfaces.

### [Hard] BG/NBD assumes purchase frequency and churn dropout are independent, yet high-frequency buyers clearly churn less. Why keep using it—and how do you fix the gap?
For coarse decisions (decile CRM tiers, sparse `<3`-order cohorts, budget planning), rank ordering survives independence violations remarkably well, and `BG/NBD` fits in seconds without MCMC latency. When rich behavioral covariates exist (`>=10` events, support tickets, returns, app engagement) or acquisition bidding requires sharp channel calibration, layer a **two-stage GBM/survival model** on top with `BG/NBD` `P(alive)` as an input feature and fit per-channel isotonic calibrators.

**Cross-questions to expect:**
- *How do acquisition bids create a feedback loop, and how do you measure it?* -> High bids win more from favored channels, collapsing training diversity. Measure incremental lift via **geo/channel holdouts** and retain a small randomized exploration slice.

**Trap:** Listing textbook BG/NBD assumptions without tying whether the violation alters the downstream bidding or CRM decision.

---

## 7. Takeaways & Connections

- Always formulate LTV around **censoring-free horizons** (fixed historical cutoffs or `BG/NBD` + survival curves) and **dimensional consistency** (`Max CPA = E[Margin] / target_ROAS`, `Net LTV = E[Margin] - CAC`).
- Use **two-stage prediction** (`P(converts) * E[LTV | converts]`) whenever scoring all signups rather than repeat buyers only, and calibrate per acquisition channel.
- **Previous case:** [Ad CTR Prediction](01-ad-ctr-prediction.md) | **Next case:** [ETA & Surge Pricing](03-eta-and-surge-pricing.md).
- **Related foundations:** [Calibration & Uncertainty](../../04-evaluation/04-calibration-and-uncertainty.md), [A/B Testing & Experimentation](../../04-evaluation/06-ab-testing-experimentation.md), and [Feature Store Architecture](../../11-production-ml/06-feature-store-architecture.md).
