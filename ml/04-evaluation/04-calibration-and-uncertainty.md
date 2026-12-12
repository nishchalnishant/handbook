---
module: "04 — Evaluation"
topic: "Calibration & Uncertainty Quantification"
subtopic: "ECE/MCE, Platt Scaling, Isotonic Regression, Temperature Scaling & Split Conformal Prediction"
prerequisites: ["01-classification-regression-ranking-metrics.md", "03-cross-validation.md"]
difficulty: "intermediate"
tags: ["calibration", "ece", "platt-scaling", "isotonic-regression", "temperature-scaling", "conformal-prediction", "uncertainty"]
status: "unread"
---

# Calibration & Uncertainty Quantification

```mermaid
flowchart TD
    M["Raw Model Scores or Logits"] --> D["Diagnose Calibration (Reliability Diagram, ECE, MCE, Brier)"]
    D -->|"ECE acceptable (< 0.02)"| USE["Use Probabilities in Cost / Risk Decisions"]
    D -->|"Miscalibrated"| TYPE{"Model & Calibration Set Size?"}
    TYPE -->|"Multiclass Neural Net"| TS["Temperature Scaling (1 Scalar T on Logits)"]
    TYPE -->|"Binary / SVM, n_cal < 1000"| PL["Platt Scaling (Logistic Fit a*z + b)"]
    TYPE -->|"Binary, n_cal > 1000, non-sigmoid"| ISO["Isotonic Regression (PAVA Step Function)"]
    USE --> GUAR{"Need Distribution-Free Coverage Guarantee?"}
    GUAR -->|"Yes"| CP["Split Conformal Prediction (q_hat Quantile)"]
    GUAR -->|"Need OOD / Review Routing"| UNC["Epistemic vs. Aleatoric Decomposition"]
```

## 1. The Problem & Intuition

Suppose a credit default model achieves $0.94$ ROC-AUC, and for a cohort of loan applicants it outputs $\hat{p} = 0.80$. When you check outcomes six months later, only $42\%$ of those applicants actually defaulted. The model ranked risky borrowers above safe ones accurately, yet its numbers are **not probabilities**—they are uncalibrated scores. Any pricing rule, expected-loss reserve, or automated approval threshold built on $\hat{p} \times \text{LoanAmount}$ will systematically misprice risk by nearly $2\times$.

Why do high-accuracy models miscalibrate? SVMs optimize hinge margins, not likelihood. Random Forests average noisy tree leaf proportions, pulling probabilities away from $0$ and $1$ into an S-curve. Deep neural networks trained with cross-entropy overfit negative log-likelihood after classification accuracy saturates, pushing logits aggressively outward into extreme **overconfidence** (Guo et al., 2017). Even when probabilities *are* calibrated marginally, critical applications often need more: separating irreducible label noise (**aleatoric uncertainty**) from unfamiliar inputs (**epistemic uncertainty**), or wrapping predictions in sets/intervals backed by a finite-sample coverage guarantee (**conformal prediction**).

## 2. First-Principles Mechanics

### Reliability Diagrams, ECE, and MCE

A classifier is **calibrated** if among all instances assigned probability $p$, the empirical fraction of positives equals $p$:

$$P(Y = 1 \mid \hat{p}(X) = p) = p \qquad \forall p \in [0, 1]$$

To inspect calibration visually, partition $[0, 1]$ into $M$ bins $B_1, \dots, B_M$ (equal-width `'uniform'` or equal-count `'quantile'`), plot bin mean confidence $\text{conf}(B_m) = \frac{1}{|B_m|}\sum_{i \in B_m} \hat{p}_i$ on the x-axis against empirical positive fraction $\text{acc}(B_m) = \frac{1}{|B_m|}\sum_{i \in B_m} y_i$ on the y-axis:
- **Below diagonal ($\text{acc} < \text{conf}$):** Overconfident.
- **Above diagonal ($\text{acc} > \text{conf}$):** Underconfident.

Two scalar summaries compress the reliability diagram:

$$\text{ECE} = \sum_{m=1}^{M} \frac{|B_m|}{n} \left|\text{acc}(B_m) - \text{conf}(B_m)\right|, \qquad \text{MCE} = \max_{m=1,\dots,M} \left|\text{acc}(B_m) - \text{conf}(B_m)\right|$$

**Boundary & binning subtleties:** A standard implementation pitfall uses half-open intervals `[bins[i], bins[i+1])` for *every* bin—silently dropping predictions equal to `1.0`! The final bin $m = M$ must be closed on the right (`[bins[M-1], 1.0]`). In addition, ECE depends on $M$: always compare models using identical bin counts and binning strategy, and pair ECE with Brier/Log-Loss so a trivial model predicting the constant base rate $\hat{p} = \pi$ (which achieves $\text{ECE} = 0$!) isn't mistaken for a useful classifier.

### Post-Hoc Calibration: Platt Scaling, Isotonic Regression, Temperature Scaling

Post-hoc calibration learns a lightweight monotonic mapping from raw scores/logits to calibrated probabilities **on a held-out calibration split** (or out-of-fold predictions via `CalibratedClassifierCV`)—never on the training set.

| Method | Formulation | Parameters | Data Requirement | Strengths & Failure Modes |
|---|---|---|---|---|
| **Platt Scaling** | $\hat{p} = \sigma(a z + b)$ | $2$ ($a, b$) | Works with $< 1{,}000$ samples | Smooth, low-variance; fails when distortion is non-sigmoidal (e.g., S-shaped RF) |
| **Isotonic Regression** | Non-decreasing piecewise step function via PAVA | Up to $O(n_{\text{cal}})$ steps | Needs $> 1{,}000$ samples | Fixes arbitrary monotonic distortion; **overfits severely on $< 1{,}000$ samples** into jagged plateaus |
| **Temperature Scaling** | $\hat{p} = \text{softmax}(z / T)$ fit via NLL | $1$ ($T > 0$) | Works with hundreds of samples | Multiclass-native, preserves `argmax` accuracy exactly; cannot fix class- or subgroup-specific miscalibration |

Notice why **Temperature Scaling** is the default for deep neural networks: dividing logits $z \in \mathbb{R}^K$ by $T > 1$ softens overconfident peaks uniformly without altering rank order among classes ($z_a > z_b \iff z_a/T > z_b/T$), keeping top-1 accuracy untouched while minimizing calibration NLL.

### Aleatoric vs. Epistemic Uncertainty

By the Law of Total Variance across posterior model weights $\theta$:

$$\text{Var}(Y \mid X=x) = \underbrace{\mathbb{E}_\theta\left[\text{Var}(Y \mid X=x, \theta)\right]}_{\text{Aleatoric (Data Noise)}} + \underbrace{\text{Var}_\theta\left[\mathbb{E}(Y \mid X=x, \theta)\right]}_{\text{Epistemic (Model Uncertainty)}}$$

- **Aleatoric uncertainty** arises from inherent label ambiguity or sensor noise—collecting more training data will *not* reduce it. Communicate it downstream (e.g., wide prediction interval).
- **Epistemic uncertainty** arises from sparse training coverage—collecting data in that region *will* reduce it. Trigger human review, abstention, or active learning.

In deep learning, **Deep Ensembles** (5+ independently initialized models) estimate epistemic uncertainty via predictive variance/mutual information across members and consistently outperform **MC Dropout** (running $N$ stochastic forward passes with `dropout` enabled at inference time). Still, both measure *model disagreement*, not distance from training support—if all ensemble members extrapolate identically on a novel OOD input, disagreement stays dangerously low.

### Split Conformal Prediction (Finite-Sample Coverage Guarantee)

Calibration makes point probabilities honest; **Conformal Prediction** outputs a *prediction set* $\mathcal{C}(X_{n+1})$ (classification) or *interval* (regression) guaranteed to contain the true label at least $1-\alpha$ of the time **with zero distributional assumptions**, assuming only that calibration and test points are **exchangeable** (a slightly weaker condition than IID).

Given a trained model $\hat{f}$, a fresh calibration set $\{(X_i, Y_i)\}_{i=1}^n$, and a nonconformity score $s_i = S(X_i, Y_i)$ measuring how "surprising" the true label is (e.g., $s_i = 1 - \hat{p}(Y_i \mid X_i)$ for classification, or $s_i = |Y_i - \hat{f}(X_i)|$ for regression):

1. Compute $s_1, \dots, s_n$ on the calibration set.
2. Sort them $s_{(1)} \le s_{(2)} \le \dots \le s_{(n)}$ and take the $k$-th smallest value:
   $$k = \lceil (1 - \alpha)(n + 1) \rceil, \qquad \hat{q} = s_{(k)}$$
3. For a new test input $X_{n+1}$, output $\mathcal{C}(X_{n+1}) = \{y : S(X_{n+1}, y) \le \hat{q}\}$ (for regression, $[\hat{f}(X_{n+1}) - \hat{q},\; \hat{f}(X_{n+1}) + \hat{q}]$).

**Why $\lceil (1-\alpha)(n+1) \rceil$ gives an exact finite-sample proof:** Because $(X_1, Y_1), \dots, (X_n, Y_n), (X_{n+1}, Y_{n+1})$ are exchangeable, the $(n+1)$ scores $(s_1, \dots, s_n, s_{n+1})$ are exchangeable, meaning $s_{n+1}$ is equally likely to occupy any rank $\{1, \dots, n+1\}$ among the combined set (breaking ties conservatively). Therefore, $s_{n+1}$ falls at or below $s_{(k)}$ with probability at least $\frac{k}{n+1}$:

$$P(Y_{n+1} \in \mathcal{C}(X_{n+1})) = P(s_{n+1} \le \hat{q}) \ge \frac{\lceil (1-\alpha)(n+1) \rceil}{n+1} \ge 1 - \alpha$$

The price of this distribution-free theorem is holding out $n$ calibration points and receiving a **marginal** guarantee (averaged over all $X$), not automatic conditional coverage within every demographic subgroup.

## 3. Worked Numerical / Trace Example

### Part A: ECE, MCE & Catching the `y_prob == 1.0` Boundary Bug

Suppose $n = 10$ predictions are evaluated using $M = 2$ equal-width bins (`[0.0, 0.5)` and `[0.5, 1.0]`):
- Bin 1 (`0.0 <= p < 0.5`): $\hat{p} = [0.1, 0.2, 0.2, 0.3]$, true $y = [0, 0, 0, 1]$ ($4$ samples).
  - $\text{conf}(B_1) = (0.1 + 0.2 + 0.2 + 0.3)/4 = 0.200$
  - $\text{acc}(B_1) = 1/4 = 0.250$
  - $|\text{acc} - \text{conf}| = |0.250 - 0.200| = 0.050$
- Bin 2 (`0.5 <= p <= 1.0`): $\hat{p} = [0.8, 0.9, 0.9, 0.9, 1.0, 1.0]$, true $y = [1, 1, 0, 1, 1, 0]$ ($6$ samples).
  - $\text{conf}(B_2) = (0.8 + 0.9 + 0.9 + 0.9 + 1.0 + 1.0)/6 = 5.5/6 = 0.9167$
  - $\text{acc}(B_2) = 4/6 = 0.6667$
  - $|\text{acc} - \text{conf}| = |0.6667 - 0.9167| = 0.2500$

Computing exact scalar metrics:
$$\text{ECE} = \frac{4}{10}(0.0500) + \frac{6}{10}(0.2500) = 0.0200 + 0.1500 = \mathbf{0.1700}, \qquad \text{MCE} = \max(0.0500, 0.2500) = \mathbf{0.2500}$$

Notice what a buggy `(y_prob >= bins[i]) & (y_prob < bins[i+1])` loop does: it silently excludes both `1.0` predictions from Bin 2! That changes Bin 2's count from $6$ to $4$, turns $\text{acc}(B_2)$ into $3/4 = 0.75$ and $\text{conf}(B_2)$ into $0.875$, and returns a bogus $\text{ECE} = \frac{4}{10}(0.05) + \frac{4}{10}(0.125) = 0.0700$—hiding over half the miscalibration!

### Part B: Split Conformal Prediction Quantile Trace

Suppose a house-price regressor is evaluated on $n = 19$ calibration examples, yielding sorted absolute residuals $s_i = |y_i - \hat{y}_i|$ (in USD thousands):
$$s = [2, 4, 5, 7, 8, 9, 11, 12, 14, 15, 17, 19, 21, 22, 25, 28, 31, 35, 42]$$

For target coverage $1 - \alpha = 0.90$ ($\alpha = 0.10$):
1. Compute rank $k = \lceil (1 - 0.10)(19 + 1) \rceil = \lceil 0.90 \times 20 \rceil = \mathbf{18}$.
2. Select the $18$-th sorted calibration residual: $\hat{q} = s_{(18)} = \mathbf{35}$.
   (Compare with a naive $0.90 \times 19 = 17.1$-th quantile $\approx 31.4$, which systematically under-covers on finite calibration sets!)
3. For a new house where the model predicts $\hat{y}_{n+1} = 400$, the conformal prediction interval is $[400 - 35,\; 400 + 35] = \mathbf{[365,\; 435]}$, guaranteed to achieve $\ge \frac{18}{20} = 90\%$ marginal coverage under exchangeability.

## 4. Minimal Production / Reference Pattern

```python
from __future__ import annotations

import numpy as np
from scipy.optimize import minimize_scalar


def compute_ece(y_true: np.ndarray, y_prob: np.ndarray, n_bins: int = 10) -> float:
    """Expected Calibration Error; closed upper bound on final bin retains p == 1.0."""
    y_true = np.asarray(y_true, dtype=float)
    y_prob = np.asarray(y_prob, dtype=float)
    if len(y_true) == 0 or len(y_true) != len(y_prob):
        raise ValueError("y_true and y_prob must be non-empty and equal length")

    bins = np.linspace(0.0, 1.0, n_bins + 1)
    ece = 0.0
    n = len(y_true)
    for i in range(n_bins):
        upper = (y_prob <= bins[i + 1]) if i == n_bins - 1 else (y_prob < bins[i + 1])
        mask = (y_prob >= bins[i]) & upper
        count = int(mask.sum())
        if count == 0:
            continue
        acc = float(y_true[mask].mean())
        conf = float(y_prob[mask].mean())
        ece += (count / n) * abs(acc - conf)
    return ece


def compute_mce(y_true: np.ndarray, y_prob: np.ndarray, n_bins: int = 10) -> float:
    """Maximum Calibration Error across non-empty bins, including p == 1.0."""
    y_true = np.asarray(y_true, dtype=float)
    y_prob = np.asarray(y_prob, dtype=float)
    if len(y_true) == 0 or len(y_true) != len(y_prob):
        raise ValueError("y_true and y_prob must be non-empty and equal length")

    bins = np.linspace(0.0, 1.0, n_bins + 1)
    gaps: list[float] = []
    for i in range(n_bins):
        upper = (y_prob <= bins[i + 1]) if i == n_bins - 1 else (y_prob < bins[i + 1])
        mask = (y_prob >= bins[i]) & upper
        if mask.sum() == 0:
            continue
        gaps.append(abs(float(y_true[mask].mean()) - float(y_prob[mask].mean())))
    return max(gaps) if gaps else 0.0


def fit_temperature_scaling(logits_cal: np.ndarray, y_cal: np.ndarray) -> float:
    """Fit scalar temperature T > 0 on held-out logits by minimizing multiclass NLL."""
    logits_cal = np.asarray(logits_cal, dtype=float)
    y_cal = np.asarray(y_cal, dtype=int)

    def nll(temp: float) -> float:
        scaled = logits_cal / temp
        shifted = scaled - scaled.max(axis=1, keepdims=True)
        log_probs = shifted - np.log(np.exp(shifted).sum(axis=1, keepdims=True))
        return float(-log_probs[np.arange(len(y_cal)), y_cal].mean())

    res = minimize_scalar(nll, bounds=(0.05, 10.0), method="bounded")
    return float(res.x)


def split_conformal_quantile(nonconformity_scores: np.ndarray, alpha: float = 0.1) -> float:
    """Exact finite-sample conformal quantile ceil((1 - alpha) * (n + 1)) / n."""
    scores = np.sort(np.asarray(nonconformity_scores, dtype=float))
    n = len(scores)
    if n == 0:
        raise ValueError("Calibration set cannot be empty")
    k = int(np.ceil((1.0 - alpha) * (n + 1)))
    if k > n:
        return float("inf")
    return float(scores[max(k - 1, 0)])


if __name__ == "__main__":
    y_ex = np.array([0, 0, 0, 1, 1, 1, 0, 1, 1, 0])
    p_ex = np.array([0.1, 0.2, 0.2, 0.3, 0.8, 0.9, 0.9, 0.9, 1.0, 1.0])
    assert np.isclose(compute_ece(y_ex, p_ex, n_bins=2), 0.17)
    assert np.isclose(compute_mce(y_ex, p_ex, n_bins=2), 0.25)

    cal_res = np.array([2, 4, 5, 7, 8, 9, 11, 12, 14, 15, 17, 19, 21, 22, 25, 28, 31, 35, 42])
    assert split_conformal_quantile(cal_res, alpha=0.10) == 35.0
```

## 5. Failure Modes, Tradeoffs & Reality

| Failure Mode | Symptom | Root Cause | Fix |
|---|---|---|---|
| **Dropping `y_prob == 1.0` in ECE** | Overconfident `1.0` mistakes invisible in ECE | Loop checks `y_prob < bins[i + 1]` on all bins | Include `y_prob <= 1.0` on `i == n_bins - 1` |
| **Calibrating on training data** | Calibration looks perfect offline, breaks on test | Overfitted training predictions have compressed errors | Fit calibrator strictly on held-out calibration split or OOF CV |
| **Isotonic overfitting ($n < 1{,}000$)** | Probability curve becomes jagged stair-steps | Non-parametric PAVA memorizes small bin counts | Use Platt scaling ($2$ params) or temperature scaling ($1$ param) |
| **Subgroup-skewed calibration** | Global ECE $< 0.02$, yet key segment is off by $0.20$ | Temperature scaling only shifts global sharpness | Audit per-slice reliability diagrams; calibrate per subgroup or use multi-calibration |
| **Conformal under-coverage in prod** | 90% intervals cover only 75% of live points | Distribution shift breaks exchangeability assumption | Use weighted/adaptive conformal prediction (ACI) or recalibrate on sliding recent window |
| **Ensemble blind spots on OOD** | Low ensemble variance on completely novel input | Members trained on same data extrapolate identically | Add density/distance OOD detector alongside predictive variance |

**What breaks first in practice:** Base-rate drift after deployment. A fraud or churn calibrator trained during a $1\%$ prevalence month becomes miscalibrated the moment holiday traffic shifts prevalence to $2.5\%$—even if the underlying ranking features didn't change. Monitor rolling ECE alongside predicted probability mean vs. realized label rate, and schedule lightweight recalibration (refitting just the scalar $T$ or logistic prior offset) before full model retraining.

## 6. Interview Angles

- **Q1 [Easy]: Your classifier has 0.93 ROC-AUC, yet the downstream pricing team loses money using its probabilities. What's wrong and how do you fix it?**
  - **Answer:** ROC-AUC measures rank ordering, not probability calibration. A model can score all positives at $0.52$ and negatives at $0.48$ ($1.0$ AUC, severe miscalibration). Inspect a reliability diagram and ECE/Brier score on a validation split, then apply post-hoc calibration (Platt scaling for $<1\text{k}$ samples or sigmoidal distortion, Isotonic for $>1\text{k}$ non-sigmoidal distortions, Temperature Scaling for multiclass neural nets) on a held-out calibration split.
  - **Cross-questions to expect:** *Does Platt scaling or Temperature Scaling change ROC-AUC?* (No—strictly monotonic transforms preserve exact rank order, leaving ROC-AUC unchanged while improving Log-Loss, Brier, and ECE.)
  - **Trap:** Claiming "retrain with cross-entropy so it's calibrated"—deep nets trained with cross-entropy still become strongly overconfident in practice.

- **Q2 [Medium]: Compare Platt scaling, Isotonic regression, and Temperature scaling. When does each fail?**
  - **Answer:** **Platt scaling** fits a 2-parameter sigmoid $\sigma(az+b)$, resisting overfitting on small data ($<1\text{k}$) but failing if miscalibration is non-sigmoidal (e.g., S-shaped random forest bias). **Isotonic regression** fits a free-form monotonic step function via PAVA, capturing complex shapes when $n_{\text{cal}} > 1{,}000$–$2{,}000$, yet severely overfitting small calibration sets into step plateaus. **Temperature scaling** optimizes one scalar $T$ across all class logits, preserving multiclass argmax accuracy and avoiding overfitting, yet cannot fix per-class or subgroup-specific miscalibration.
  - **Cross-questions to expect:** *What is a quick sign Isotonic regression overfit?* (Flat horizontal jumps assigning identical calibrated probabilities across wide score bands, plus degraded Brier/Log-Loss on an outer test fold compared to Platt.)
  - **Trap:** Using Isotonic regression on 200 calibration rows because "non-parametric is more flexible."

- **Q3 [Medium]: How do you distinguish aleatoric from epistemic uncertainty, and why does routing high-uncertainty inputs to humans sometimes waste review budget?**
  - **Answer:** **Aleatoric uncertainty** is irreducible data/label noise (e.g., blurred image, genuinely ambiguous credit file), measured via average predictive entropy; **epistemic uncertainty** is parameter/knowledge uncertainty from sparse training coverage, measured via variance across a Deep Ensemble or MC Dropout passes. Routing *total* uncertainty to humans floods reviewers with inherently ambiguous aleatoric cases that no human or extra data can clarify—you want to route high *epistemic* cases for active labeling while communicating *aleatoric* bounds to the decision engine.
  - **Cross-questions to expect:** *Why can a Deep Ensemble show tiny epistemic variance on an out-of-distribution input?* (Members share architecture, inductive bias, and training support, so they can agree confidently in unseen extrapolation regions.)
  - **Trap:** Treating aleatoric vs. epistemic as intrinsic constants of the dataset—what looks aleatoric to a linear model can become predictable once you add a missing feature.

- **Q4 [Hard]: Explain how Split Conformal Prediction achieves a finite-sample coverage guarantee without distributional assumptions, and what breaks that guarantee in production.**
  - **Answer:** Given exchangeable calibration and test points, the $(n+1)$ nonconformity scores $(s_1, \dots, s_n, s_{n+1})$ are equally likely to take any rank $1 \dots n+1$. Setting threshold $\hat{q} = s_{(\lceil(1-\alpha)(n+1)\rceil)}$ guarantees $P(s_{n+1} \le \hat{q}) \ge \frac{\lceil(1-\alpha)(n+1)\rceil}{n+1} \ge 1 - \alpha$ with zero Gaussian or asymptotic assumptions. Two things break it in production: (1) **distribution/concept shift**, which breaks exchangeability between calibration and live traffic (mitigated by weighted conformal prediction or Adaptive Conformal Inference updating $\alpha_t$ online), and (2) **conditional subgroup under-coverage**, since the guarantee is marginal across the population—a 90% overall band can still cover only 65% of a minority slice unless stratified/Mondrian conformal calibration is used.
  - **Cross-questions to expect:** *Why not just use the $(1-\alpha)$ quantile of $n$ calibration scores instead of $(1-\alpha)(n+1)/n$?* (Without the $(n+1)/n$ finite-sample shift, small $n$ like $n=9, \alpha=0.1$ gives $90\%$ of $9$ instead of rank $9$, under-covering.)
  - **Trap:** Confusing marginal $90\%$ coverage with per-group conditional $90\%$ coverage.

## 7. Takeaways & Connections

- **Ranking $\neq$ Calibration:** Always check reliability diagrams and ECE/Brier whenever downstream math consumes probabilities directly.
- **Keep calibration out-of-sample & bug-free:** Fit Platt/Isotonic/Temperature scaling on a separate calibration split, and include `p == 1.0` in the final ECE bin.
- **Wrap point predictions with guarantees:** Use Split Conformal Prediction for finite-sample coverage under exchangeability, and separate epistemic routing from aleatoric risk.

**Next & Related:**
- [Classification, Regression & Ranking Metrics](01-classification-regression-ranking-metrics.md) — Log-Loss, Brier Murphy decomposition, and Pinball quantile loss.
- [Cross-Validation & Leakage-Free Splitting](03-cross-validation.md) — generating leak-free out-of-fold scores for `CalibratedClassifierCV`.
- [Error Analysis & The Offline–Online Gap](02-error-analysis-and-offline-online-gap.md) — cost thresholding on calibrated probabilities and slice calibration audits.
- [LLM-as-a-Judge & Calibration](../../ai-engineering/14-evaluation-and-error-analysis/03-llm-as-a-judge-and-calibration.md) — judge bias correction and agreement calibration in LLM systems.
