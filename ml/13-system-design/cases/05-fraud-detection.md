---
module: "13 — ML System Design"
topic: "Fraud Detection System"
subtopic: "1000:1 Imbalance, Cost-Sensitive Thresholding, Velocity Graphs & 90-Day Label Delay"
prerequisites: ["../01-ml-system-design-framework.md", "../02-ml-engineering-and-patterns.md"]
difficulty: "intermediate"
tags: ["system-design", "fraud-detection", "class-imbalance", "label-delay", "velocity-features", "cost-matrix"]
status: "unread"
---
# Real-Time Payment Fraud Detection System Design

```mermaid
flowchart LR
    TXN["Payment Request<br/>(10K TPS, <100 ms SLA)"] --> FS["Feature Enrichment<br/>(Redis Velocity ZSETs + Device/IP)"]
    FS --> RULES["Stage 1: Hard Rules<br/>(Stolen Card / Sanctions <5 ms)"]
    RULES -->|"Not Blocked"| ML["Stage 2: GBT + Sequence NN<br/>(SHAP + ATO LSTM <40 ms)"]
    RULES -->|"Hard Block"| DEC["Decision Engine<br/>(APPROVE / 3DS / DECLINE)"]
    ML --> DEC
    DEC -->|"1-2% Audit / Holdout"| FB["Async Label Hierarchy<br/>(7d Disputes -> 90d Chargebacks)"]
    FB -->|"As-Of Features + IPS"| RETRAIN["Daily Refresh + Monthly Retrain"]
```

## 1. The Problem & Intuition

Payment fraud detection evaluates `10K+` transactions per second within a `<100 ms` authorization SLA, where legitimate traffic outnumbers fraud by **`~1000:1` (`0.1%` positive rate)**. A classifier predicting `"not fraud"` for every transaction scores `99.9%` accuracy while losing billions in chargebacks. Conversely, a naive false-positive rate of just `0.5%` declines thousands of good customers per hour—whose lost lifetime value often exceeds the transaction amount itself.

Three domain realities distinguish fraud from ordinary binary classification:
1. **Asymmetric dollar cost matrix:** Declining a legitimate payment costs $C_{\text{FP}}$ (`USD 5–50` lost margin, support, and customer churn); approving fraud costs $C_{\text{FN}}$ (`transaction value + USD 25–50 chargeback penalty`). Optimal thresholding minimizes expected dollar loss, not `F1` or `0.50` default cutoff.
2. **Adversarial adaptation & graph attacks:** Fraudsters probe static velocity rules (`$1` card testing followed by `$500` spend, or spreading `$1` tests across 50 cards from one IP/device) and shift vectors weekly.
3. **30–90 day label delay & survivorship bias:** Chargebacks arrive months after authorization, and **declined transactions never produce a fraud/legit label**, creating feedback collapse if unmitigated.

---

## 2. First-Principles Mechanics

### Hybrid Rules + Two-Model Architecture

Production payment stacks pair **deterministic compliance rules** (`<5 ms`: known stolen PANs, sanctioned countries, extreme new-account velocity) with a **calibrated ML tier** (`<40 ms`):
- **Model 1 — Gradient Boosted Trees (XGBoost / LightGBM):** Excels on tabular aggregates, missing values, and non-linear interactions (`transaction_amount`, `txn_count_1h`, `merchant_fraud_rate_30d`, `ip_country_mismatch`), with fast **SHAP** explanations required by regulators and manual reviewers.
- **Model 2 — Sequence / Entity-Graph Encoder:** Captures ordered account-takeover (ATO) trails (`new device -> password reset -> new payee -> high-value transfer`) and shared-entity rings (one device/IP/BIN touching dozens of cards) that single-row tabular trees miss.

### Handling 1000:1 Imbalance & Cost-Sensitive Thresholds

Evaluate ranking via **PR-AUC** (insensitive to true negatives) and **recall at fixed low FPR** (e.g., `0.1% FPR`), weighted by **dollar value saved**. During training, use `scale_pos_weight` / focal loss (`-(1 - p_t)^gamma log(p_t)`) to force gradient signal on hard fraud cases, **recalibrate probabilities** on a clean temporal holdout, and operate three decision bands:
- `p < tau_approve`: **APPROVE**
- `tau_approve <= p < tau_decline`: **STEP-UP / REVIEW** (`3DS` challenge or manual ops queue—dramatically cheaper $C_{\text{FP}}$ than a hard decline!)
- `p >= tau_decline`: **DECLINE**

### Label Hierarchy, Censoring & Survivorship Bias

| Label Tier | Arrival Delay | Quality | Training Role |
|---|---|---|---|
| **L1: Hard rule / confirmed stolen** | Immediate | High | Daily incremental refresh |
| **L2: Manual analyst review** | Hours–2 days | Medium-High | Daily incremental refresh |
| **L3: Customer dispute** | `~7` days | Noisy (includes non-fraud item-not-received) | Separate dispute target or proxy feature; never pollute chargeback ground truth |
| **L4: Confirmed chargeback** | `30–90` days | Ground truth | Monthly full retrain; transactions `<90d` without chargeback are **censored**, not confirmed negative |

To prevent **survivorship bias** (never seeing ground truth on declined traffic), inject a small, value-capped `1%–2%` **randomized approval/3DS exploration slice** near the threshold and apply **Inverse Propensity Scoring (IPS)** weights during retraining.

---

## 3. Worked Numerical / Trace Example

Suppose a card processor scores `1,000,000` transactions per day (`0.1%` true fraud rate = `1,000` fraud cases, `999,000` legitimate), with average fraud loss $C_{\text{FN}} = \text{USD } 220$ (average order `USD 190` + `USD 30` chargeback fee) and false-decline cost $C_{\text{FP}} = \text{USD } 15$ (lost margin + churn risk):

1. **Bayes-Optimal Hard-Decline Threshold:**
   $$\tau^* = \frac{C_{\text{FP}}}{C_{\text{FP}} + C_{\text{FN}}} = \frac{15}{15 + 220} = \frac{15}{235} \approx 0.0638 \text{ (6.4\%)}$$
   Any transaction with calibrated $p(\text{fraud} \mid x) > 0.0638$ has higher expected fraud loss than false-decline cost.
2. **Compare Operating Points (`FPR = 0.1%` vs `FPR = 0.5%`):**
   - **Operating Point A (`FPR = 0.1%`, `Recall = 75%`):**
     - True Positives caught: `0.75 * 1,000 = 750` -> Fraud saved = `750 * 220 = USD 165,000`.
     - False Positives: `0.001 * 999,000 = 999` -> FP cost = `999 * 15 = USD 14,985`.
     - **Net Daily Value:** `165,000 - 14,985 = USD 150,015` (`Precision = 750 / 1,749 = 42.9%`).
   - **Operating Point B (`FPR = 0.5%`, `Recall = 90%`):**
     - True Positives caught: `0.90 * 1,000 = 900` -> Fraud saved = `900 * 220 = USD 198,000` (`+USD 33,000` saved).
     - False Positives: `0.005 * 999,000 = 4,995` -> FP cost = `4,995 * 15 = USD 74,925` (`+USD 59,940` extra FP loss!).
     - **Net Daily Value:** `198,000 - 74,925 = USD 123,075` (**`USD 26,940/day` worse** despite `+15%` higher recall!).
   - **Why `3DS` Step-Up Wins:** Routing the `0.4%` borderline slice (`3,996` txns) to a `USD 1.50` friction `3DS` challenge instead of hard decline cuts marginal FP cost from `USD 59,940` to `USD 5,994`, capturing `+USD 27,006/day` extra net savings!

---

## 4. Minimal Production / Reference Pattern

```python
from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class FraudCostPolicy:
    fp_decline_cost_usd: float = 15.0
    fp_stepup_cost_usd: float = 1.5
    fn_chargeback_cost_usd: float = 220.0

    def optimal_stepup_threshold(self) -> float:
        """Lower cutoff where 3DS friction is cheaper than expected fraud loss."""
        return self.fp_stepup_cost_usd / (self.fp_stepup_cost_usd + self.fn_chargeback_cost_usd)

    def optimal_decline_threshold(self) -> float:
        """Upper cutoff where hard decline beats 3DS failure / residual fraud."""
        return self.fp_decline_cost_usd / (self.fp_decline_cost_usd + self.fn_chargeback_cost_usd)


def decide_transaction(
    p_fraud: float,
    txn_amount_usd: float,
    account_age_days: int,
    ip_country: str,
    card_country: str,
    policy: FraudCostPolicy,
) -> tuple[str, str]:
    """Hybrid deterministic compliance rules + 3-band cost-sensitive ML decision."""
    if txn_amount_usd > 50_000.0 and account_age_days < 7:
        return "DECLINE", "rule_new_account_large_txn"

    # Expected dollar risk scales with transaction amount when amount-specific policy applies
    tau_stepup = policy.optimal_stepup_threshold()
    tau_decline = policy.optimal_decline_threshold()

    if p_fraud >= tau_decline:
        return "DECLINE", "ml_high_risk"
    if p_fraud >= tau_stepup or (ip_country != card_country and p_fraud >= 0.5 * tau_stepup):
        return "STEP_UP_3DS", "ml_borderline_or_geo_mismatch"
    return "APPROVE", "ml_low_risk"


def net_dollar_value(
    y_true: list[int],
    y_prob: list[float],
    threshold: float,
    cost_fp: float = 15.0,
    cost_fn: float = 220.0,
) -> dict[str, float]:
    """Evaluate operating threshold on net fraud value prevented rather than accuracy."""
    tp = sum(1 for yt, yp in zip(y_true, y_prob) if yt == 1 and yp >= threshold)
    fp = sum(1 for yt, yp in zip(y_true, y_prob) if yt == 0 and yp >= threshold)
    fn = sum(1 for yt, yp in zip(y_true, y_prob) if yt == 1 and yp < threshold)
    saved = tp * cost_fn
    fp_loss = fp * cost_fp
    return {
        "tp": float(tp),
        "fp": float(fp),
        "fn": float(fn),
        "net_value_usd": saved - fp_loss,
        "recall": tp / max(tp + fn, 1),
    }


if __name__ == "__main__":
    policy = FraudCostPolicy()
    assert abs(policy.optimal_decline_threshold() - (15.0 / 235.0)) < 1e-6

    action, reason = decide_transaction(0.04, 120.0, 400, "US", "US", policy)
    assert action == "STEP_UP_3DS"

    report = net_dollar_value([0, 0, 1, 0, 1], [0.01, 0.08, 0.25, 0.02, 0.03], threshold=0.064)
    assert report["tp"] == 1.0 and report["fp"] == 1.0
    print(f"Decision: {action} ({reason}) | Report: {report}")
```

---

## 5. Failure Modes, Tradeoffs & Reality

| Failure Mode | Symptom | Root Cause | Fix |
|---|---|---|---|
| **Recent-Window Label Illusion** | Last 2 weeks appear to have near-zero fraud | `30–90d` chargebacks haven't arrived yet; treated as negatives | Mask `<90d` unconfirmed rows as censored/unlabeled; use tiered labels separately |
| **Static-Rule Probing** | Fraudsters stay at `$1.99` or `4 txns/hr` | Hard rules are trivially reverse-engineered via decline responses | Pair rules (for compliance) with adaptive ML + **shared-entity graph** velocity |
| **Survivorship Bias Collapse** | Model loses ability to score borderline patterns | Retraining ignores previously declined traffic (zero counterfactuals) | Maintain a capped `1%–2%` exploration/3DS slice + IPS sample weights |
| **Random-Split Temporal Leakage** | `0.99` offline PR-AUC fails on live card-testing wave | Random split leaks tomorrow's coordinated attack ring into training | Strict chronological train/val/test splits + feature-level KS/PSI monitoring |
| **Velocity Redis Lag** | Batch of 20 rapid card tests slips through in 3 seconds | Async streaming counter lag exceeds authorization SLA | Synchronous Redis `ZCOUNT` sorted-set increment in the hot path (`<2 ms`) |

**What breaks first in practice:** **Contaminating confirmed-chargeback retraining with noisy 7-day disputes** or training on un-matured recent weeks. Teams see a sudden dip in recent fraud rates and retrain on fresh data, accidentally teaching the model that current fraud patterns are safe.

---

## 6. Interview Angles

### [Easy] Your fraud model achieves 99.8% accuracy. Is it ready for production?
No. At `0.1%` fraud prevalence, a trivial constant predictor (`always approve`) gets `99.9%` accuracy while catching zero fraud. Evaluate with **PR-AUC** (unaffected by the `99.9%` true negatives), **recall at a fixed operational FPR** (e.g., `0.1%`), and **dollar-weighted net value** (`TP * avg_fraud_saved - FP * avg_fp_cost`).

**Cross-questions to expect:**
- *Why not use F1-score as the imbalanced fix?* -> F1 weights precision and recall equally (`1:1`), ignoring that missing a `USD 220` chargeback costs `~15x` more than a `USD 15` false decline.

**Trap:** Reporting ROC-AUC alone—huge true-negative counts push FPR close to zero across wildly different false-decline volumes.

### [Medium] A fraudster tests stolen cards with USD 1 authorizations before placing a USD 500 order—or spreads USD 1 tests across 50 different cards. How do you catch both?
For single-card testing, **multi-window velocity features** (`txn_count_1h`, `min_amount_1h`, `time_since_last_txn`) plus sequence models catch the micro-authorization -> spike signature. When an attacker spreads one `$1` test per card across 50 cards, per-card velocity goes blind—you must aggregate velocity over **shared graph entities** (`device_fingerprint`, `IP subnet`, `merchant_id`, `email domain`, `BIN range`) in Redis sorted sets.

**Cross-questions to expect:**
- *What legitimate traffic triggers a strict `$2` + velocity rule?* -> Parents buying multiple small in-app items before a console order, or B2B vendor test authorizations—which is why borderline flags route to `3DS` step-up rather than silent hard declines.

**Trap:** Encoding the pattern as a static threshold rule alone; attackers probe decline codes and step right underneath it.

### [Hard] Chargebacks arrive 30–90 days after the transaction. How do you retrain daily without biasing the model?
Separate **fast, noisy signals** from **slow, confirmed truth**: (1) keep a monthly/weekly anchor model trained strictly on matured `90d+` windows where negative labels are genuinely settled (treating recent `<90d` non-chargebacks as censored, conditioned on amount/merchant delay curves); (2) train a fast daily/hourly residual or proxy model on immediate rule blocks, analyst reviews, and `7d` disputes **as separate heads/targets** (never relabeling noisy buyer's-remorse disputes as confirmed fraud); and (3) monitor **input PSI and score drift** in real time before labels arrive.

**Cross-questions to expect:**
- *Doesn't censoring `<90d` transactions discard 99.9% of your clean negatives?* -> Only the un-matured tail window is masked; settled historical negatives remain intact, and survival weighting handles partial exposure windows.

**Trap:** Training directly on last week's transactions assuming `"no chargeback yet = legitimate."`

---

## 7. Takeaways & Connections

- Always frame fraud decisions around an **explicit cost matrix** (`APPROVE / STEP_UP_3DS / DECLINE`), calibrated probabilities, and **PR-AUC / net dollar value** at fixed FPR.
- Combine synchronous **Redis entity-graph velocity** (`card`, `device`, `IP`) with **tiered label maturity** (`7d` proxy vs `90d` settled chargebacks) and a `1%–2%` exploration budget to break survivorship bias.
- **Previous case:** [Real-Time Bidding](04-real-time-bidding.md) | **Next case:** [Clinical ML System](06-clinical-ml-system.md).
- **Related foundations:** [ML System Design Framework](../01-ml-system-design-framework.md), [Imbalanced Data](../../02-data/06-imbalanced-data.md), and [Interview Prep](../../15-interview-prep/README.md).
