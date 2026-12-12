---
module: "04 — Evaluation"
topic: "Classification, Regression & Ranking Metrics"
subtopic: "Skewed Classification, Proper Scoring Rules, Regression Loss Traps & Ranking Traces"
prerequisites: ["../01-math-foundations/02-probability-and-distributions.md"]
difficulty: "intermediate"
tags: ["evaluation", "metrics", "pr-auc", "mcc", "log-loss", "brier-score", "ndcg", "wmape"]
status: "unread"
---

# Classification, Regression & Ranking Metrics

```mermaid
flowchart TD
    Q["Choose Metric by Output & Decision"] --> CLS["Classification (Discrete / Probability)"]
    Q --> REG["Regression (Continuous / Quantile)"]
    Q --> RNK["Ranking & Retrieval (Ordered List)"]

    CLS -->|"Hard decisions, skewed positives"| C1["PR-AUC, F-beta, MCC"]
    CLS -->|"Probabilities consumed downstream"| C2["Log-Loss, Brier Score"]
    CLS -->|"Balanced classes, equal costs"| C3["Accuracy, ROC-AUC"]

    REG -->|"Outliers are measurement noise"| R1["MAE, Huber Loss"]
    REG -->|"Large errors are catastrophic"| R2["RMSE"]
    REG -->|"Volume-weighted / cross-series"| R3["WMAPE, MASE"]
    REG -->|"Asymmetric interval bounds"| R4["Pinball Loss"]

    RNK -->|"Binary relevance, first hit only"| K1["MRR"]
    RNK -->|"Binary relevance, full recall"| K2["MAP, Recall@K"]
    RNK -->|"Graded relevance, top-heavy"| K3["NDCG@K + Diversity (ILD)"]
```

## 1. The Problem & Intuition

Every evaluation metric encodes an implicit contract about what errors cost. When you report "99% accuracy" on a fraud classifier where 99% of transactions are legitimate, the metric is not broken—it is faithfully answering the wrong question ("what fraction of all rows were right?") while assigning equal cost to missing a USD 5,000 fraud and flagging a legitimate USD 20 purchase for a 2-second confirmation.

The same trap repeats across every ML task family. In imbalanced classification, **ROC-AUC** looks reassuringly high because millions of true negatives suppress the false-positive rate denominator, hiding the fact that 9 out of 10 alerts are false alarms. In regression, **MAPE** explodes near zero and silently prioritizes low-volume items over high-revenue ones, while **$R^2$** rises mechanically whenever you add junk features or evaluate over a wider target range. In ranking, treating a list as a bag of binary predictions ignores position decay: burying the best document at rank 8 destroys user engagement even if Precision@10 looks identical. Choosing the right metric starts by matching the formula's penalty geometry to the real decision.

## 2. First-Principles Mechanics

### Confusion Matrix, $F_\beta$, and Matthews Correlation Coefficient (MCC)

Every thresholded binary classifier maps scores $\hat{p}_i \ge t$ to $\hat{y}_i \in \{0, 1\}$, partitioning $n$ examples into four cells:

| | Predicted Positive ($\hat{y}=1$) | Predicted Negative ($\hat{y}=0$) |
|---|---|---|
| **Actual Positive ($y=1$)** | True Positive ($TP$) | False Negative ($FN$) |
| **Actual Negative ($y=0$)** | False Positive ($FP$) | True Negative ($TN$) |

From these four counts:
- **Precision** $= \frac{TP}{TP + FP}$ measures alert purity (cost of false alarms).
- **Recall (TPR / Sensitivity)** $= \frac{TP}{TP + FN}$ measures capture rate (cost of missed positives).
- **Specificity (TNR)** $= \frac{TN}{TN + FP}$ and **False Positive Rate (FPR)** $= 1 - \text{Specificity} = \frac{FP}{FP + TN}$.

Notice why precision and recall cannot be optimized in isolation: predicting $\hat{y}=1$ for one ultra-confident point gives Precision $= 1.0$ and Recall $\approx 0$; predicting $\hat{y}=1$ everywhere gives Recall $= 1.0$ and Precision equal to the prevalence $\pi$. **$F_\beta$** combines them via a weighted harmonic mean so extreme trade-offs are penalized:

$$F_\beta = \frac{(1 + \beta^2) \cdot \text{Precision} \cdot \text{Recall}}{\beta^2 \cdot \text{Precision} + \text{Recall}}$$

Setting $\beta = 1$ gives $F_1$ (equal weight); $\beta > 1$ (e.g., $F_2$) penalizes missed positives more heavily (medical screening); $\beta < 1$ (e.g., $F_{0.5}$) penalizes false alarms more heavily (spam filtering).

Both $F_1$ and Precision/Recall ignore $TN$. When you want a single thresholded score using all four cells—invariant to swapping positive and negative labels—use the **Matthews Correlation Coefficient (MCC)**:

$$\text{MCC} = \frac{TP \cdot TN - FP \cdot FN}{\sqrt{(TP+FP)(TP+FN)(TN+FP)(TN+FN)}}$$

MCC equals the Pearson correlation between $y$ and $\hat{y}$ over $[-1, +1]$: $+1$ is perfect prediction, $0$ is no better than random (and any constant all-0 or all-1 predictor yields $0$ when the denominator is handled safely), and $-1$ is total inversion.

### ROC-AUC vs. PR-AUC Under Extreme Skew

Threshold-free ranking metrics sweep the decision cutoff $t$ from $1$ to $0$:

- **ROC-AUC** plots $\text{TPR}(t)$ against $\text{FPR}(t)$ and equals $\mathbb{P}(\hat{p}(X^+) > \hat{p}(X^-))$—the probability a random positive outranks a random negative. Because $\text{FPR} = \frac{FP}{FP + TN}$ normalizes false positives by $TN$, an enormous negative pool keeps $\text{FPR}$ tiny even when $FP \gg TP$.
- **PR-AUC** (Average Precision) plots $\text{Precision}(t) = \frac{TP}{TP + FP}$ against $\text{Recall}(t)$. Neither axis uses $TN$. A random classifier scores $0.5$ on ROC-AUC regardless of class balance, whereas its PR-AUC baseline equals the positive prevalence $\pi$. Whenever positive prevalence $\pi < 5\text{--}10\%$ and false alarms carry operational cost, PR-AUC exposes precision collapse that ROC-AUC conceals.

| Property | ROC-AUC | PR-AUC |
|---|---|---|
| Horizontal / Vertical axes | $\text{FPR}$ vs. $\text{TPR}$ | $\text{Recall}$ vs. $\text{Precision}$ |
| Random baseline | Always $0.50$ | Prevalence $\pi = P(Y=1)$ |
| Sensitivity to $TN$ inflation | Insensitive (masks false alarms) | Directly exposes $FP$ vs. $TP$ |
| Best use case | Roughly balanced classes; rank ordering | Rare positives; alert-budget constraints |

### Proper Scoring Rules: Log-Loss and Brier Score

When downstream logic multiplies predicted probability by dollar value (ad bidding, credit pricing, risk routing), ranking alone is insufficient—you need calibrated probabilities. A scoring rule $S(\hat{p}, y)$ is **strictly proper** if its expected penalty is uniquely minimized when $\hat{p} = P(Y=1 \mid X)$.

- **Log-Loss (Binary Cross-Entropy):**
  $$\text{LogLoss} = -\frac{1}{n}\sum_{i=1}^n \left[y_i \log \hat{p}_i + (1 - y_i)\log(1 - \hat{p}_i)\right]$$
  Minimizing expected log-loss is equivalent to minimizing $D_{\text{KL}}(P_{\text{true}} \,\|\, P_{\text{model}})$. Its penalty grows unboundedly as a confident prediction is wrong ($-\log(0.01) \approx 4.61$), making it sensitive to extreme miscalibration and outliers.
- **Brier Score:**
  $$\text{Brier} = \frac{1}{n}\sum_{i=1}^n (\hat{p}_i - y_i)^2$$
  Bounded in $[0, 1]$ and less harsh on occasional confident mistakes than log-loss. By **Murphy's decomposition**, Brier score splits cleanly into three interpretable components:
  $$\text{Brier} = \underbrace{\text{Reliability (Calibration Gap)}}_{\text{lower is better}} - \underbrace{\text{Resolution (Sharpness)}}_{\text{higher is better}} + \underbrace{\text{Uncertainty}}_{\pi(1-\pi)}$$
  Notice why a constant predictor $\hat{p} = \pi$ gets $\text{Reliability}=0$ and $\text{Resolution}=0$, leaving $\text{Brier} = \pi(1-\pi)$. You can normalize against this baseline via the **Brier Skill Score** $\text{BSS} = 1 - \text{Brier} / \text{Brier}_{\text{ref}}$.

### Regression Metrics & Their Traps

The loss function dictates *which conditional statistic* a regression model learns:

| Metric | Formula | Target Statistic | Key Trap |
|---|---|---|---|
| **RMSE** | $\sqrt{\frac{1}{n}\sum (y_i - \hat{y}_i)^2}$ | Conditional **mean** $\mathbb{E}[Y\mid X]$ | Squared error lets 1% outliers dominate gradient |
| **MAE** | $\frac{1}{n}\sum \|y_i - \hat{y}_i\|$ | Conditional **median** | Non-smooth at $0$; ignores rare catastrophic tails |
| **Huber ($L_\delta$)** | $\frac{1}{2}a^2$ if $\|a\|\le \delta$ else $\delta(\|a\| - \frac{1}{2}\delta)$ | Mean locally, median in tails | Requires tuning cutoff $\delta$ on residual scale |
| **Pinball ($\rho_\tau$)** | $\max(\tau(y-\hat{q}), (\tau-1)(y-\hat{q}))$ | Conditional **$\tau$-quantile** | Must train separate quantiles or multi-head net |
| **MAPE** | $\frac{100}{n}\sum \left\|\frac{y_i - \hat{y}_i}{y_i}\right\|$ | Asymmetric biased median | Undefined at $y_i=0$; caps under-forecast at 100% while over-forecast is unbounded |
| **WMAPE** | $\frac{\sum \|y_i - \hat{y}_i\|}{\sum \|y_i\|}$ | Volume-weighted MAE | Dominated by high-volume SKUs (usually desired) |
| **$R^2$** | $1 - \frac{\sum (y_i-\hat{y}_i)^2}{\sum (y_i-\bar{y})^2}$ | Variance explained vs. $\bar{y}$ | Rises when adding noise features; inflated by wide target range; can be $< 0$ |

Two regression traps surface constantly in production reviews:
1. **MAPE vs. WMAPE / MASE:** In demand forecasting, a SKU with $y_i = 1$ predicted as $\hat{y}_i = 5$ creates $400\%$ MAPE, whereas missing a $10{,}000$-unit SKU by $500$ units is only $5\%$ MAPE. **WMAPE** weights errors by actual volume, and **MASE** (Mean Absolute Scaled Error) divides MAE by the in-sample naive one-step forecast MAE so it remains scale-free even when $y_i = 0$.
2. **$R^2$ and Adjusted $R^2$:** Adding predictors never reduces training $R^2$. Use $R^2_{\text{adj}} = 1 - (1 - R^2)\frac{n-1}{n-p-1}$ for linear feature selection, and never rely on $R^2$ without inspecting residual plots (Anscombe's quartet has identical $R^2 = 0.67$ across four completely different error structures).

### Ranking Metrics: Precision@K, Recall@K, MAP, MRR, and NDCG@K

Classification metrics treat position 1 and position 20 identically. User attention decays sharply down a ranked list, so ranking metrics weight hits by position:

- **Precision@K** $= \frac{|\text{relevant in top } K|}{K}$ and **Recall@K** $= \frac{|\text{relevant in top } K|}{|\text{all relevant}|}$. Both ignore the ordering *within* the top $K$.
- **MRR (Mean Reciprocal Rank):** $\text{MRR} = \frac{1}{|Q|}\sum_{q=1}^{|Q|} \frac{1}{\text{rank}_q}$, where $\text{rank}_q$ is the position of the *first* relevant item. Ideal when users want one exact answer (navigational search, entity lookup).
- **MAP (Mean Average Precision):** For binary relevance with $R_q$ total relevant items, Average Precision averages precision at every rank $k$ containing a relevant item:
  $$\text{AP}(q) = \frac{1}{R_q}\sum_{k=1}^{n} P@k \cdot \mathbf{1}[\text{rel}_k = 1], \qquad \text{MAP} = \frac{1}{|Q|}\sum_{q=1}^{|Q|} \text{AP}(q)$$
- **NDCG@K (Normalized Discounted Cumulative Gain):** Handles graded relevance $\text{rel}_i \in \{0, 1, 2, 3\}$ and discounts exponentially gained relevance logarithmically by rank:
  $$\text{DCG}@K = \sum_{i=1}^{K} \frac{2^{\text{rel}_i} - 1}{\log_2(i + 1)}, \qquad \text{NDCG}@K = \frac{\text{DCG}@K}{\text{IDCG}@K}$$
  where $\text{IDCG}@K$ is the DCG of sorting all candidate items by true relevance descending (if $\text{IDCG}@K = 0$, define $\text{NDCG}@K = 0$). Because relevance alone can collapse diversity (e.g., 10 near-duplicate videos), pair NDCG@K with **Coverage** (fraction of catalog surfaced) and **Intra-List Diversity (ILD)** (mean pairwise embedding distance within top $K$).

## 3. Worked Numerical / Trace Example

### Part A: Skewed Fraud Classification (Why ROC-AUC Misleads vs. PR-AUC / MCC)

Suppose a validation set has $n = 10{,}000$ transactions with $100$ frauds ($\pi = 0.01$) and $9{,}900$ legitimate payments. A model flags $1{,}090$ transactions and produces:
$$TP = 90, \quad FP = 1{,}000, \quad FN = 10, \quad TN = 8{,}900$$

1. **ROC coordinates:**
   $$\text{TPR (Recall)} = \frac{90}{90 + 10} = 0.900, \qquad \text{FPR} = \frac{1{,}000}{1{,}000 + 8{,}900} = \frac{1{,}000}{9{,}900} = 0.101$$
   A $90\%$ TPR at $10\%$ FPR sounds solid.
2. **Operational reality (Precision, $F_1$, MCC):**
   $$\text{Precision} = \frac{90}{90 + 1{,}000} = \frac{90}{1{,}090} = \mathbf{0.0826} \text{ (8.26\%)}$$
   $$F_1 = \frac{2 \times 0.0826 \times 0.900}{0.0826 + 0.900} = \frac{0.1487}{0.9826} = \mathbf{0.151}$$
   $$\text{MCC} = \frac{90 \cdot 8{,}900 - 1{,}000 \cdot 10}{\sqrt{1{,}090 \cdot 100 \cdot 9{,}900 \cdot 8{,}910}} = \frac{791{,}000}{\sqrt{9.615 \times 10^{12}}} = \frac{791{,}000}{3{,}100{,}800} \approx \mathbf{0.255}$$
   Over $91\%$ of alerts are false alarms—an unworkable queue for investigators—immediately exposed by Precision, $F_1$, PR-AUC, and MCC, while a trivial all-negative baseline scores $99.0\%$ Accuracy and $0.000$ MCC.

### Part B: Exact NDCG@3 Trace

A query has 5 documents with true graded relevance scores $[3, 2, 3, 0, 1]$. Your ranker returns top-3 items with true relevances $[3, 0, 2]$, whereas the ideal top-3 ordering is $[3, 3, 2]$.

| Rank $i$ | Discount $\log_2(i+1)$ | Model $\text{rel}_i$ | Model Gain $2^{\text{rel}_i}-1$ | Model Term | Ideal $\text{rel}_i^*$ | Ideal Term |
|---|---|---|---|---|---|---|
| $1$ | $\log_2(2) = 1.0000$ | $3$ | $7$ | $7 / 1.0000 = 7.0000$ | $3$ | $7 / 1.0000 = 7.0000$ |
| $2$ | $\log_2(3) \approx 1.5850$ | $0$ | $0$ | $0 / 1.5850 = 0.0000$ | $3$ | $7 / 1.5850 = 4.4165$ |
| $3$ | $\log_2(4) = 2.0000$ | $2$ | $3$ | $3 / 2.0000 = 1.5000$ | $2$ | $3 / 2.0000 = 1.5000$ |

Summing across ranks $1\text{--}3$:
$$\text{DCG@3} = 7.0000 + 0.0000 + 1.5000 = \mathbf{8.5000}$$
$$\text{IDCG@3} = 7.0000 + 4.4165 + 1.5000 = \mathbf{12.9165}$$
$$\text{NDCG@3} = \frac{8.5000}{12.9165} = \mathbf{0.6581}$$

Notice why rank 2 matters so much: placing an irrelevant doc (`rel=0`) at position 2 forfeits $4.4165$ discounted gain out of $12.9165$, costing over a third of total achievable NDCG@3.

## 4. Minimal Production / Reference Pattern

```python
from __future__ import annotations

import math
from typing import Sequence


def classification_metrics(
    y_true: Sequence[int],
    y_prob: Sequence[float],
    threshold: float = 0.5,
    beta: float = 1.0,
) -> dict[str, float]:
    """Compute thresholded confusion metrics and strictly proper probability scores."""
    n = len(y_true)
    if n == 0 or n != len(y_prob):
        raise ValueError("y_true and y_prob must be non-empty and equal length")

    tp = fp = fn = tn = 0
    log_loss_sum = 0.0
    brier_sum = 0.0
    eps = 1e-12

    for y, p in zip(y_true, y_prob):
        p_clip = min(max(p, eps), 1.0 - eps)
        log_loss_sum -= y * math.log(p_clip) + (1 - y) * math.log(1.0 - p_clip)
        brier_sum += (p - y) ** 2

        pred = 1 if p >= threshold else 0
        if y == 1 and pred == 1:
            tp += 1
        elif y == 0 and pred == 1:
            fp += 1
        elif y == 1 and pred == 0:
            fn += 1
        else:
            tn += 1

    precision = tp / (tp + fp) if (tp + fp) > 0 else 0.0
    recall = tp / (tp + fn) if (tp + fn) > 0 else 0.0
    b2 = beta * beta
    f_beta = (
        (1.0 + b2) * precision * recall / (b2 * precision + recall)
        if (b2 * precision + recall) > 0
        else 0.0
    )
    denom = math.sqrt((tp + fp) * (tp + fn) * (tn + fp) * (tn + fn))
    mcc = ((tp * tn) - (fp * fn)) / denom if denom > 0 else 0.0

    return {
        "precision": precision,
        "recall": recall,
        "f_beta": f_beta,
        "mcc": mcc,
        "log_loss": log_loss_sum / n,
        "brier": brier_sum / n,
    }


def regression_metrics(
    y_true: Sequence[float],
    y_pred: Sequence[float],
    huber_delta: float = 1.0,
) -> dict[str, float]:
    """Compute RMSE, MAE, Huber, WMAPE, and R^2 with zero-division guards."""
    n = len(y_true)
    if n == 0 or n != len(y_pred):
        raise ValueError("y_true and y_pred must be non-empty and equal length")

    y_mean = sum(y_true) / n
    sq_err = abs_err = huber_sum = ss_tot = sum_abs_y = 0.0

    for y, yhat in zip(y_true, y_pred):
        err = y - yhat
        a = abs(err)
        sq_err += err * err
        abs_err += a
        sum_abs_y += abs(y)
        ss_tot += (y - y_mean) ** 2
        if a <= huber_delta:
            huber_sum += 0.5 * a * a
        else:
            huber_sum += huber_delta * (a - 0.5 * huber_delta)

    return {
        "rmse": math.sqrt(sq_err / n),
        "mae": abs_err / n,
        "huber": huber_sum / n,
        "wmape": abs_err / sum_abs_y if sum_abs_y > 0 else 0.0,
        "r2": 1.0 - (sq_err / ss_tot) if ss_tot > 0 else 0.0,
    }


def ndcg_at_k(relevances: Sequence[float], k: int) -> float:
    """Compute NDCG@k for a ranked list of graded relevance scores."""
    if k <= 0 or not relevances:
        return 0.0

    def dcg(rels: Sequence[float]) -> float:
        return sum(
            (2.0 ** r - 1.0) / math.log2(idx + 2)
            for idx, r in enumerate(rels[:k])
        )

    ideal = sorted(relevances, reverse=True)
    idcg = dcg(ideal)
    return dcg(relevances) / idcg if idcg > 0 else 0.0
```

## 5. Failure Modes, Tradeoffs & Reality

| Failure Mode | Symptom | Root Cause | Fix |
|---|---|---|---|
| **ROC-AUC illusion** | Model reports 0.95 ROC-AUC, yet ops team gets 90% false alerts | Huge $TN$ pool shrinks $\text{FPR} = FP / (FP + TN)$ under extreme class skew | Evaluate PR-AUC, Precision@AlertBudget, and MCC |
| **MAPE explosion / bias** | Forecasts shift upward or infinity error on low-volume SKUs | Dividing by small/zero $y_i$ blows up; under-forecast error is capped at 100% | Switch to **WMAPE** or **MASE** |
| **Inflated $R^2$** | $R^2 = 0.92$ looks great, yet point errors miss SLA | Wide target range or extra noisy predictors inflate $R^2$ without lowering RMSE | Always report RMSE/MAE in business units alongside residual slices |
| **Position-blind ranking eval** | AUC or Precision@10 passes, but user engagement drops | Best items sit at ranks 6–10 instead of 1–3 | Optimize **NDCG@K** or **MRR** and inspect rank-1 hit rate |
| **NDCG filter bubble** | Offline NDCG climbs while user retention falls | Label bias reinforces already-popular items with zero exploration | Track **Coverage** and **Intra-List Diversity (ILD)** alongside NDCG |

**What breaks first in practice:** Teams optimize a threshold-free metric (`ROC-AUC`, `Log-Loss`, or `NDCG@10`) during training, then deploy at a fixed business threshold (`p >= 0.5` or top-3 UI slots) without checking whether the metric gain actually occurred inside the serving operating region. Always verify performance at the exact production threshold or top-$K$ viewport before claiming a win.

## 6. Interview Angles

- **Q1 [Easy]: A colleague celebrates 99.1% accuracy on a 0.9%-positive fraud model. How do you audit it?**
  - **Answer:** A constant negative predictor achieves 99.1% accuracy trivially. Inspect the full confusion matrix first, then report **PR-AUC**, **Precision** and **Recall** at the investigator review budget, **$F_\beta$** weighted by FN vs. FP cost, and **MCC** (which drops to $0$ for any constant predictor).
  - **Cross-questions to expect:** *Why is $F_1$ the harmonic mean instead of the arithmetic mean?* (The harmonic mean $\frac{2PR}{P+R}$ collapses toward $0$ whenever either Precision or Recall is near zero; arithmetic mean gives $P=1.0, R=0.0 \implies 0.50$.)
  - **Trap:** Jumping straight to oversampling/SMOTE before fixing the evaluation metric—resampling training data distorts predicted probabilities without changing the validation prevalence reality.

- **Q2 [Medium]: Why can the same model achieve 0.95 ROC-AUC and 0.22 PR-AUC on an imbalanced dataset?**
  - **Answer:** ROC-AUC plots TPR against $\text{FPR} = FP / (FP + TN)$. With $99{,}900$ negatives and $100$ positives, $1{,}000$ false positives give $\text{FPR} \approx 1\%$ (barely moving the ROC curve left), yet Precision $= 100 / 1{,}100 = 9.1\%$. PR-AUC puts $TP$ in both axes' denominators, directly reflecting false-alarm density relative to true positives.
  - **Cross-questions to expect:** *Does ROC-AUC change if you duplicate every negative row $10\times$?* (No—TPR and FPR are prevalence-invariant, whereas PR-AUC drops sharply because precision depends on the positive-to-negative ratio.)
  - **Trap:** Claiming ROC-AUC is "wrong." ROC-AUC accurately answers "does a random positive rank above a random negative?"—that just happens to be the wrong operational question when positives are rare and alert capacity is capped.

- **Q3 [Medium]: When do you choose NDCG@K over MAP or MRR, and when does NDCG@K itself mislead?**
  - **Answer:** Use **MRR** when only the first relevant answer matters (entity lookup, QA), **MAP** for binary relevance across the full recall profile, and **NDCG@K** when relevance is graded ($0/1/2/3$) and top ranks carry exponentially higher utility via $\frac{2^{\text{rel}_i}-1}{\log_2(i+1)}$. NDCG@K misleads when clicks on logged impressions reflect position bias or popularity feedback loops, or when duplicate items yield high relevance with zero diversity.
  - **Cross-questions to expect:** *What happens to NDCG@K if a query has zero relevant documents in the corpus?* ($\text{IDCG@K} = 0$, making NDCG undefined—you must define a consistent convention, e.g. exclude zero-relevant queries from mean NDCG or score $0$, and never mix conventions across runs.)
  - **Trap:** Using `2^rel - 1` vs linear `rel` gain without documenting which convention your team's pipeline uses (`scikit-learn`'s `ndcg_score` defaults to linear `rel`, whereas standard web-search formulations use $2^{\text{rel}}-1$).

- **Q4 [Hard]: Why is Log-Loss strictly proper while 0-1 accuracy is not, and why might minimizing Log-Loss conflict with maximizing Precision@K?**
  - **Answer:** A strictly proper scoring rule achieves its unique minimum in expectation only at the true conditional probability $\hat{p} = P(Y=1 \mid X)$, because $\mathbb{E}[-Y\log\hat{p} - (1-Y)\log(1-\hat{p})] = H(P) + D_{\text{KL}}(P \,\|\, \hat{p})$. Accuracy assigns flat zero gradient everywhere except the threshold boundary, so an overconfident model can match accuracy while failing probability calibration. However, Log-Loss optimizes global KL divergence across *all* examples—mostly easy negatives under skew—whereas Precision@K depends strictly on ranking order in the top $K$ slice. A model can improve global Log-Loss by refining calibration on $p \in [0.001, 0.01]$ while shuffling the top-100 candidates.
  - **Cross-questions to expect:** *When would you pick Brier score over Log-Loss?* (When rare label errors / mislabeled outliers exist—Log-Loss penalizes confident wrong predictions unboundedly toward $\infty$, whereas Brier caps per-sample error at $1.0$.)
  - **Trap:** Assuming better Log-Loss guarantees better top-$K$ ranking or vice versa—calibration and rank-ordering are distinct axes.

## 7. Takeaways & Connections

- **Metrics encode cost assumptions:** Always inspect the confusion matrix or residual distribution before summarizing into one scalar.
- **Imbalance breaks $TN$-normalized metrics:** Under $<10\%$ prevalence, replace Accuracy and ROC-AUC with PR-AUC, $F_\beta$, and MCC.
- **Strictly proper rules protect probabilities:** Use Log-Loss or Brier score when probabilities feed downstream expected-value math.
- **Ranking requires position-aware + diversity checks:** Combine NDCG@K with Coverage and Intra-List Diversity.

**Next & Related:**
- [Error Analysis & The Offline–Online Gap](02-error-analysis-and-offline-online-gap.md) — slicing, cost thresholding, counterfactual replay, and why offline lifts stall online.
- [Calibration & Uncertainty Quantification](04-calibration-and-uncertainty.md) — reliability diagrams, ECE, post-hoc calibration, and conformal intervals.
- [Cross-Validation & Leakage-Free Splitting](03-cross-validation.md) — ensuring the split behind your metric is leak-free.
- [Eval-Driven Development (LLMs & Agents)](../../ai-engineering/14-evaluation-and-error-analysis/01-eval-driven-development.md) — why BLEU/ROUGE fail for generative AI and how code assertions + calibrated LLM judges replace them.
