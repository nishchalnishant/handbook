---
module: "03 — Classical ML"
topic: "Hyperparameter Optimization"
subtopic: "Grid vs Random Search Geometry, Gaussian Process & Optuna TPE Surrogates, Successive Halving / Hyperband / ASHA Multi-Fidelity Pruning, and Nested CV Anti-Leakage"
prerequisites:
  - "07-when-classical-ml-wins.md"
difficulty: "intermediate"
tags:
  - "hyperparameter-optimization"
  - "random-search"
  - "bayesian-optimization"
  - "optuna"
  - "tpe"
  - "hyperband"
  - "nested-cv"
status: "unread"
---
# Hyperparameter Optimization

```mermaid
flowchart LR
    HPO["HPO Budget & Search Space"] --> DIM{"Dimensionality & Eval Cost?"}
    DIM -->|"<= 3 Discrete Knobs, Cheap Fit"| GRID["GridSearchCV"]
    DIM -->|"4+ Knobs, Fast/Medium Fit"| RAND["Random Search (Log-Uniform Scales)"]
    DIM -->|"20-200 Expensive Trials"| BO["Bayesian Opt: GP (Continuous) or Optuna TPE (Conditional)"]
    DIM -->|"Iterative Epochs (DL / Large GBDT)"| MF["Multi-Fidelity: ASHA / Hyperband / BOHB"]
    GRID & RAND & BO & MF --> EVAL["Report Generalization via Outer Nested CV"]
```

## 1. The Problem & Intuition

Model parameters (linear weights $w$, tree split thresholds) minimize training loss directly via gradients or greedy impurity reduction. **Hyperparameters** (`learning_rate`, `max_depth`, `C`, `reg_lambda`) govern optimization dynamics and model capacity—and cannot be fitted on the training split without driving complexity to maximum memorization.

That turns tuning into **expensive, noisy black-box optimization** over validation scores with two classic traps:
1. **Wasting 90% of budget on grid symmetry:** Evaluating a `5 x 5 x 5` grid spends `125` runs yet tests only `5` values of the one hyperparameter (`learning_rate`) that actually matters.
2. **Winner's curse (HPO overfitting):** Selecting the luckiest configuration across `200` CV trials and reporting its inner CV score as expected test accuracy leaks validation-noise optimization directly into your headline metric.

## 2. First-Principles Mechanics

### Grid Search vs. Random Search (Bergstra–Bengio Geometry)

Grid search enumerates the Cartesian product $\prod_{j=1}^K |G_j|$—scaling exponentially ($5^5 = 3{,}125$ runs) and repeating the exact same coordinates along every axis. **Bergstra & Bengio (2012)** proved why **Random Search** strictly dominates Grid Search in virtually all real ML spaces: validation performance usually exhibits **low effective dimensionality**, meaning only $1$–$2$ hyperparameters account for most variance while others plateau.
- With fixed budget $B$, a $K$-dimensional grid evaluates only **$B^{1/K}$ unique values** per important axis.
- Independent random draws evaluate **$B$ unique values** along *every* axis simultaneously, exponentially increasing coverage of narrow optimal bands.
- **Scale rule:** Hyperparameters spanning orders of magnitude (`learning_rate` $\in [10^{-4}, 0.3]$, `C` $\in [10^{-3}, 10^3]$, `reg_lambda`) **must be sampled in log-uniform space** (`loguniform` / `suggest_float(..., log=True)`), giving equal probability mass per decade (`[0.001, 0.01]` vs. `[0.01, 0.1]`).

### Sequential Model-Based Optimization: GP vs. Optuna TPE

Random search ignores trial history—trial `100` is as blind as trial `1`. **Bayesian Optimization (BO)** fits a cheap probabilistic surrogate over observed `{config -> val_score}` pairs and selects the next candidate by maximizing an **acquisition function**:
- **Expected Improvement (EI):** $\mathbb{E}[\max(0, f(\lambda) - f(\lambda^+))]$ balances predicted mean gain with posterior uncertainty $\sigma(\lambda)$.
- **Upper Confidence Bound (UCB):** $\mu(\lambda) + \kappa \sigma(\lambda)$ tunes exploration directly via $\kappa$.
- **Thompson Sampling:** Draws a random sample path from the surrogate posterior and maximizes it—naturally parallelizable across workers.

Two surrogate families dominate practice:
1. **Gaussian Process (GP) BO:** Models $p(y \mid \lambda)$ directly with smooth covariance kernels. Accurate on low-dimensional continuous spaces ($K \le 10$), but matrix inversion scales **$O(T^3)$** in trial count $T$ and struggles with categorical/conditional spaces (`if kernel == "rbf": tune gamma`).
2. **Tree-structured Parzen Estimator (TPE — Optuna default):** Inverts Bayes' rule by splitting history at a score quantile $\gamma$ (`top 15%`–`25%`) and modeling two non-parametric KDE densities: $l(\lambda) = p(\lambda \mid y \ge y^*)$ ("good" configs) and $g(\lambda) = p(\lambda \mid y < y^*)$ ("bad" configs). Maximizing EI is algebraically equivalent to **maximizing the density ratio $\frac{l(\lambda)}{g(\lambda)}$**, scaling $O(T \log T)$ and handling conditional/discrete/continuous trees natively.

### Multi-Fidelity Pruning: Successive Halving, Hyperband & ASHA

Training every candidate GBDT or neural network to full convergence wastes compute on obvious duds that diverge by epoch `3`. Multi-fidelity schedulers allocate cheap partial budgets (`epochs`, `n_estimators`, or `subsample` fraction) and promote only winners:
- **Successive Halving (SHA):** Launch $n_0$ configs at minimum budget $b_{\min}$; evaluate, keep the top $1/\eta$ fraction (typically $\eta = 3$), and multiply their budget by $\eta$ until one reaches $b_{\max}$.
- **Hyperband:** SHA still forces a tradeoff—many short trials might kill slow-warmup configs, while fewer long trials under-explore. Hyperband runs multiple SHA **brackets** with varying initial $(n_0, b_{\min})$ schedules simultaneously.
- **ASHA (Asynchronous SHA):** Removes barrier synchronization across workers—as soon as a worker finishes rung $r$ and beats the current top $1/\eta$ percentile at that rung, it promotes immediately without waiting for slow stragglers.
- **BOHB / Optuna Pruners:** Replace Hyperband's random proposals with TPE surrogate proposals (`TPESampler` + `HyperbandPruner`), pairing guided sampling with early stopping.

### Nested Cross-Validation (Preventing HPO Meta-Leakage)

When you tune hyperparameters on a 5-fold CV loop (`inner_cv`) and select $\lambda^*$ maximizing CV score, that score carries **optimism bias** from testing dozens or hundreds of configurations against the same folds. **Nested CV** separates model selection from performance estimation:
- **Outer loop ($K_{\text{out}}$ folds):** Holds out an untouched outer test fold $D_{\text{test}}^{(i)}$.
- **Inner loop ($K_{\text{in}}$ folds on $D_{\text{train}}^{(i)}$):** Runs full HPO (Random / Optuna / Grid) strictly inside $D_{\text{train}}^{(i)}$ to pick $\lambda_i^*$, refits on $D_{\text{train}}^{(i)}$, and scores once on $D_{\text{test}}^{(i)}$.
Notice: Nested CV estimates the unbiased generalization score of **the modeling + tuning pipeline**; for final deployment, run HPO once on the full training dataset to produce the single shipped artifact.

| Method | Search Intelligence | Compute Scaling | Parallelism | Best Regime |
|---|---|---|---|---|
| **Grid Search** | Exhaustive discrete | $O(\prod \|G_j\|)$ (exponential) | Embarrassingly parallel | $\le 3$ discrete knobs, fast fit |
| **Random Search** | Independent coverage | $O(B)$ linear | Embarrassingly parallel | $4$–$15$ knobs, fast/medium fit |
| **GP Bayesian Opt** | Smooth posterior $p(y \mid \lambda)$ | $O(T^3)$ surrogate fit | Sequential (needs batch acq.) | $\le 10$ continuous knobs, costly black-box |
| **Optuna TPE** | Density ratio $l(\lambda) / g(\lambda)$ | $O(T \log T)$ | Async-parallel (stale-tolerant) | Tabular GBDT & conditional spaces |
| **Hyperband / ASHA** | Early-rung pruning | $\sim B \log_\eta B$ total epochs | Asynchronous distributed | Deep learning / iterative GBDT |
| **BOHB** | TPE proposals + Hyperband | $O(T \log T)$ + early stop | Distributed workers | Expensive neural / foundation tuning |

## 3. Worked Numerical / Trace Example

### Part A — Bergstra–Bengio Coverage Math (Budget $B = 81$, $K = 4$ Hyperparameters)

Suppose you tune `4` GBDT knobs (`learning_rate`, `max_depth`, `subsample`, `min_child_samples`) with a hard compute budget of **$B = 81$ evaluations**, and `learning_rate` alone accounts for `85%` of validation variance with a sweet spot covering `10%` of its log-range:
- **Grid Search ($3^4 = 81$):** Evaluates only $81^{1/4} = \mathbf{3}$ unique `learning_rate` values (repeating each `27` times across the less important knobs). If the three grid ticks (`0.001, 0.03, 0.3`) straddle the true `0.06`–`0.09` peak, every single run misses the optimum.
- **Random Search ($81$ i.i.d. log-uniform draws):** Evaluates **$81$ distinct `learning_rate` values**. The probability that at least one draw lands inside the `10%` sweet spot is:
  $$P(\ge 1\text{ hit}) = 1 - (1 - 0.10)^{81} = 1 - 0.90^{81} \approx \mathbf{99.98\%}$$
  Even for a narrow `5%` optimum, coverage is $1 - 0.95^{81} = \mathbf{98.4\%}$—with identical compute!

### Part B — Successive Halving Compute Savings ($n_0 = 27, \eta = 3, b_{\min} = 1, b_{\max} = 27$ epochs)

Trace one SHA bracket with reduction factor $\eta = 3$:
- **Rung 0:** Run `27` configs for `1` epoch each $= \mathbf{27}$ epochs. Keep top $27 / 3 = 9$.
- **Rung 1:** Extend `9` survivors to `3` epochs (`+2` epochs each, or `3` total from checkpoint) $= 9 \times 3 = \mathbf{27}$ epochs (cumulative view). Keep top $3$.
- **Rung 2:** Extend `3` survivors to `9` epochs $= 3 \times 9 = \mathbf{27}$ epochs. Keep top $1$.
- **Rung 3:** Train `1` finalist to `27` epochs $= 1 \times 27 = \mathbf{27}$ epochs.
Total cost counting each rung's budget allocation: $27 + 27 + 27 + 27 = \mathbf{108}$ epoch-equivalents (even less—`81` net epochs if resuming checkpoints!) versus training all `27` configs to full `27` epochs ($27 \times 27 = \mathbf{729}$ epochs): a **`6.75x`–`9.0x` compute reduction**.

## 4. Minimal Production / Reference Pattern

```python
from __future__ import annotations

import numpy as np
from scipy.stats import loguniform, randint, uniform
from sklearn.datasets import make_classification
from sklearn.ensemble import HistGradientBoostingClassifier
from sklearn.model_selection import RandomizedSearchCV, StratifiedKFold, cross_val_score


def run_nested_random_hpo() -> dict[str, float]:
    """Run leakage-free Nested CV using log-uniform Random Search on HistGradientBoosting."""
    X, y = make_classification(
        n_samples=600,
        n_features=16,
        n_informative=8,
        n_redundant=4,
        random_state=42,
    )

    param_dist = {
        "learning_rate": loguniform(1e-3, 0.3),  # log-scale across orders of magnitude
        "max_leaf_nodes": randint(15, 64),
        "min_samples_leaf": randint(10, 60),
        "l2_regularization": loguniform(1e-3, 10.0),
        "max_features": uniform(0.5, 0.5),
    }

    inner_cv = StratifiedKFold(n_splits=3, shuffle=True, random_state=42)
    outer_cv = StratifiedKFold(n_splits=5, shuffle=True, random_state=99)

    base_gbdt = HistGradientBoostingClassifier(max_iter=150, early_stopping=True, random_state=42)
    search = RandomizedSearchCV(
        estimator=base_gbdt,
        param_distributions=param_dist,
        n_iter=20,
        cv=inner_cv,
        scoring="roc_auc",
        random_state=42,
        n_jobs=-1,
    )

    # Outer CV estimates unbiased generalization of the *entire HPO pipeline*
    nested_scores = cross_val_score(search, X, y, cv=outer_cv, scoring="roc_auc")

    # Single-split fit for comparison (optimistically biased if reported alone)
    search.fit(X, y)
    return {
        "optimistic_inner_cv_auc": round(float(search.best_score_), 4),
        "unbiased_nested_cv_auc_mean": round(float(np.mean(nested_scores)), 4),
        "unbiased_nested_cv_auc_std": round(float(np.std(nested_scores)), 4),
    }


if __name__ == "__main__":
    print(run_nested_random_hpo())
```

## 5. Failure Modes, Tradeoffs & Reality

| Failure Mode | Symptom | Root Cause | Fix |
|---|---|---|---|
| **Linear sampling on log-scale knobs** | Random/BO trials cluster at `lr in [0.1, 0.3]` and never test `1e-3` | Uniform distribution puts `90%` of mass in the top decade | Always sample `lr`, `C`, `reg_lambda`, `gamma` with `log=True` / `loguniform` |
| **HPO overfitting (Winner's curse)** | Inner CV reports `0.94` AUC after `300` trials; holdout drops to `0.87` | Selecting max across noisy validation runs fits fold noise | Report **Nested CV** or evaluate the single winner on an untouched test split |
| **Aggressive early pruning kills slow schedules** | ASHA discards cosine-warmup or small-LR runs at epoch `3` | Early validation loss correlates poorly with final converged rank | Set a sufficient `grace_period` before first pruning rung; prune only monotonic curves |
| **Preprocessing outside CV loop** | Tuned `max_features` or `C` looks artificially strong across all trials | Scaler/target encoder fitted on full `X_train` before inner CV splits | Wrap every preprocessor + estimator inside a `Pipeline` before HPO |
| **Evaluating time series with shuffled CV** | HPO picks deep overfit trees (`max_depth=12`) that fail live | Random K-fold leaks future regimes into training folds | Use `TimeSeriesSplit(gap=...)` inside HPO objective |

**What breaks first in practice:** **Searching the wrong parameters on the wrong split.** Teams burn days tuning `n_estimators` and `colsample_bytree` to four decimal places on a shuffled CV split when their dataset is temporal (leaking future days) or when fixing `learning_rate` log-bounds and early stopping would have converged in 20 trials.

## 6. Interview Angles

### [Easy] Why does Random Search usually outperform Grid Search at the same compute budget?
- **Answer:** Real validation objectives typically have **low effective dimensionality**—only `1` or `2` hyperparameters (`learning_rate`, regularization strength) drive most performance while others matter far less. With budget $B$ across $K$ dimensions, Grid Search evaluates only $B^{1/K}$ unique values along each coordinate, repeating redundant combinations. Random Search evaluates **$B$ distinct values** along every axis independently, giving exponentially higher probability of hitting narrow high-performing regions without wasting runs on grid symmetry.
- **Cross-questions to expect:**
  - *When does Grid Search still make sense?* → When tuning `1`–`2` discrete/categorical choices (e.g., `penalty in ["l1", "l2"]` and `4` values of `C`), or when evaluating an exact exhaustive sensitivity curve for documentation.
  - *Why must `learning_rate` and `C` be sampled log-uniformly?* → Because effects scale multiplicatively (`1e-4, 1e-3, 1e-2, 1e-1`); uniform sampling spends `90%` of trials between `0.01` and `0.1` and almost starves smaller decades.
- **Trap:** Assuming Random Search needs more trials than Grid Search to cover a space—at equal budget $B$, Random Search covers strictly *more* unique slices per important hyperparameter.

### [Medium] How does Optuna's TPE differ from Gaussian Process Bayesian Optimization, and why is TPE preferred for GBDT / neural tuning?
- **Answer:** GP Bayesian Optimization models the forward conditional $p(y \mid \lambda)$ using a kernel matrix over configurations, which scales **$O(T^3)$** with trial count and struggles on conditional or discrete-categorical trees (`booster="dart"` enables `rate_drop`, whereas `"gbtree"` does not). **TPE** models two density estimates over past trials—$l(\lambda)$ for top-performing trials and $g(\lambda)$ for the rest—and selects the next configuration maximizing $l(\lambda)/g(\lambda)$ (mathematically proportional to Expected Improvement). TPE scales $O(T \log T)$, handles tree-structured conditional parameters natively, and tolerates asynchronous parallel workers cleanly.
- **Cross-questions to expect:**
  - *What happens if you run 32 parallel workers with Bayesian Optimization?* → Workers start before peer trials finish, making the surrogate temporarily stale and risking duplicate suggestions; mitigate with constant-liar/batch acquisition or asynchronous TPE (`n_startup_trials >= 10` random warmup).
  - *How do you shrink a 12-knob Optuna search space systematically?* → Run `25`–`30` exploratory trials, compute fANOVA parameter importances (`get_param_importances`), freeze low-impact knobs at clean defaults, and focus remaining trials on the top `3`–`4` drivers.
- **Trap:** Launching Bayesian Optimization with `200` trials across `15` unpruned hyperparameters before checking if early stopping + `3` core knobs already saturate validation score.

### [Hard] Your colleague ran 500 Optuna trials on 5-fold CV and got `0.935` ROC-AUC, then trained the winning config on full data—and production / held-out test AUC dropped to `0.885`. Diagnose every cause and fix it.
- **Answer:** A `0.05` AUC collapse points to two distinct failures: (1) **HPO meta-overfitting (winner's curse)**—evaluating `500` configs repeatedly on the same 5 folds optimizes random fold noise (`max` of 500 noisy draws has positive upward bias), so the inner CV score is optimistically biased; (2) **Leakage or split mismatch**—preprocessing (`StandardScaler`, target encoding, SMOTE) may have been applied outside the CV loop, or shuffled CV leaked temporal/group structure (`user_id` appearing in both train and validation folds). Fix by keeping a **strictly untouched outer test set / Nested CV**, wrapping all transforms in a `Pipeline`, switching to `GroupKFold` / `TimeSeriesSplit` if rows are grouped/temporal, and limiting search degrees of freedom (`30`–`80` trials with `l2`/`min_samples_leaf` constraints).
- **Cross-questions to expect:**
  - *When can ASHA / Hyperband early pruning fail on a neural network or GBDT tune?* → When early epochs anti-correlate with final performance—for instance, a small `learning_rate` (`1e-4`) or long cosine warmup trails `lr=1e-2` at epoch `5` before overtaking it at epoch `40`. Use `grace_period` so pruning begins only after warmup finishes.
  - *Does Nested CV give you one final model to deploy?* → No; Nested CV gives an unbiased performance estimate of the *tuning procedure*. After validating via Nested CV, run HPO once on the full training set (or average outer-fold ensembles) to build the production model.
- **Trap:** Reporting `search.best_score_` from `GridSearchCV` / `Optuna` after hundreds of trials as an unbiased estimate of unseen test performance.

## 7. Takeaways & Connections

- **Random + log-scale beats grid:** Always use log-uniform priors on learning rates and regularization strengths; use Random or TPE over Grid beyond `3` knobs.
- **Prune early only when ranks stabilize:** Pair TPE with ASHA/Hyperband (`grace_period` > warmup) for multi-epoch DL or large GBDT runs.
- **Guard against HPO leakage:** Wrap preprocessors in `Pipeline`, use `TimeSeriesSplit`/`GroupKFold` when rows aren't i.i.d., and validate final generalization with Nested CV or a clean holdout test set.
- **Previous / Next:** [When Classical ML Wins](07-when-classical-ml-wins.md) establishes the baselines worth tuning; [Anomaly Detection](09-anomaly-detection.md) explains why `contamination` is a threshold budget rather than an HPO hyperparameter.
- **Related:** [Cross-Validation](../04-evaluation/03-cross-validation.md) covers Nested CV, `GroupKFold`, and `TimeSeriesSplit` mechanics; [LoRA, QLoRA & PEFT](../../ai-engineering/11-fine-tuning-and-adaptation/03-lora-qlora-and-peft-mechanics.md) covers hyperparameter sensitivity (`rank`, `alpha`, `lr`) when fine-tuning LLMs.
