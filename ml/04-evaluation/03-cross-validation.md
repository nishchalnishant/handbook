---
module: "04 — Evaluation"
topic: "Cross-Validation & Leakage-Free Splitting"
subtopic: "K-Fold, StratifiedGroupKFold, Purged TimeSeriesSplit & Nested CV"
prerequisites: ["01-classification-regression-ranking-metrics.md"]
difficulty: "intermediate"
tags: ["cross-validation", "leakage", "stratified-group-kfold", "time-series-split", "purging", "nested-cv"]
status: "unread"
---

# Cross-Validation & Leakage-Free Splitting

```mermaid
flowchart TD
    D["Dataset to Validate"] --> T{"Ordered in time?"}
    T -->|"Yes"| TS["TimeSeriesSplit (Expanding or Sliding)"]
    TS --> GAP["Add Purge + Embargo Gap >= Label Horizon"]
    T -->|"No"| G{"Repeated entities (user / patient / session)?"}
    G -->|"Yes"| C1{"Imbalanced target?"}
    C1 -->|"Yes"| SGK["StratifiedGroupKFold"]
    C1 -->|"No"| GK["GroupKFold"]
    G -->|"No"| C2{"Classification / Skewed target?"}
    C2 -->|"Yes"| SK["StratifiedKFold"]
    C2 -->|"No"| KF["KFold (Shuffled)"]
    SGK --> PIPE["Wrap All Fit Steps in Pipeline"]
    GK --> PIPE
    SK --> PIPE
    KF --> PIPE
    GAP --> PIPE
    PIPE --> HPO{"Tuning Hyperparameters & Reporting Generalization?"}
    HPO -->|"Yes"| NEST["Nested CV (Inner HPO, Outer Eval)"]
    HPO -->|"No"| SCORE["Report Mean +/- Std Across Folds"]
```

## 1. The Problem & Intuition

Suppose you hold out a single 20% validation split on a $1{,}000$-row clinical dataset and obtain $0.87$ ROC-AUC. If you re-run the exact same split with a different random seed, the score jumps to $0.81$. Neither model changed; your validation estimate simply had high **split variance** because a handful of borderline patients landed in one partition or the other.

Cross-validation solves that split variance by rotating which fold is held out and averaging across $K$ non-overlapping validation partitions. Yet rotating folds creates a far subtler failure mode: **splitting blindly violates independence**. If five visits from the same patient span both train and validation, the model memorizes patient biomarkers rather than disease signal. If March transactions sit in training while January sits in validation, the model reads the future to predict the past. If you fit a `StandardScaler`, SMOTE oversampler, or target encoder *before* splitting, validation statistics leak into every training fold. And if you pick the best of $50$ hyperparameter configs via $5$-fold CV and report that winning CV score as unbiased accuracy, you have overfit the validation folds via selection bias.

## 2. First-Principles Mechanics

### K-Fold, Leave-One-Out (LOOCV), and Repeated K-Fold

In $K$-fold CV, training data is partitioned into $K$ disjoint folds $F_1, \dots, F_K$. Round $k$ trains on $\bigcup_{j \neq k} F_j$ (fraction $\frac{K-1}{K}$) and evaluates on $F_k$, producing:

$$\widehat{\text{Err}}_{\text{CV}} = \frac{1}{K}\sum_{k=1}^{K} \mathcal{L}(f^{(-k)}, F_k)$$

Why not always push $K$ to the limit $K = n$ (**Leave-One-Out CV**)?
- **Bias:** LOOCV trains on $n-1$ samples, so its bias toward overestimating error is nearly zero.
- **Variance & Overlap:** Each pair of LOOCV training sets shares $n-2$ identical rows ($\frac{n-2}{n} \approx 99\%$ overlap), making the fitted models and fold errors heavily positively correlated—plus the average of correlated high-variance 1-point evaluations actually yields *higher* variance than $K=5$ or $K=10$, at $n\times$ compute cost.
- **Repeated K-Fold:** On small datasets ($n < 2{,}000$), running $R$ independent random shuffles of $K$-fold (`RepeatedStratifiedKFold`) stabilizes the point estimate against split-seed luck. Remember that fold scores across repeats share samples and are *not* independent, so treat the standard deviation across $R \times K$ folds as a diagnostic spread rather than a valid textbook confidence interval.

### Stratified K-Fold vs. GroupKFold vs. StratifiedGroupKFold

| Splitter | Preserves Class Ratio? | Keeps Entities Together? | Fails When |
|---|---|---|---|
| `KFold` | No | No | Skewed labels or multi-row entities |
| `StratifiedKFold` | Yes | No | $K > n_{\text{minority}}$, or multi-row users/patients |
| `GroupKFold` | No | Yes | Group sizes or group positive rates vary wildly |
| `StratifiedGroupKFold` | Approximate | Yes | Very few groups exist ($n_{\text{groups}} < K$) |

Why does `StratifiedGroupKFold` matter in real tabular and healthcare ML? With `GroupKFold` alone, if 20% of patients carry 80% of positive events, one fold can accidentally collect almost no positives—making fold-level ROC-AUC undefined or noisy. `StratifiedGroupKFold` assigns whole groups greedily to folds to simultaneously keep every entity intact *and* match the global class distribution as closely as group boundaries allow.

### Time-Series Splitting: Expanding, Sliding, Purging & Embargo

Temporal observations violate exchangeability: autocorrelation, concept drift, and label horizons flow strictly forward in time. Shuffling leaks future regime dynamics (macro shocks, seasonal spikes, updated product behavior) into past predictions.

Two valid temporal topologies exist:
- **Expanding Window (`TimeSeriesSplit`):** Fold $k$ trains on $[0, t_k]$ and validates on $(t_k, t_{k+1}]$. Maximizes historical sample size when the underlying relationship is stationary.
- **Sliding (Rolling) Window:** Fold $k$ trains on $[t_k - W, t_k]$ with fixed window $W$. Preferred under non-stationarity when ancient history harms current fit, and mirrors periodic fixed-lookback retraining in production.

However, **chronological ordering alone is not enough when features or labels span a time window**:
1. **Feature-Window Bleed:** If a feature at timestamp $t$ uses a trailing rolling window, or worse, an incorrectly centered/future-aligned join, adjacent train/val timestamps correlate.
2. **Label-Horizon Overlap (Purging):** Suppose you predict 14-day default or 30-day churn: row $i$ at $t_{\text{train}}$ has label $y_i$ computed over $[t_{\text{train}}, t_{\text{train}} + H]$. Any training row whose label horizon $t + H$ crosses $t_{\text{val\_start}}$ embeds future information from the validation period! **Purging** drops every training row whose label interval overlaps $[t_{\text{val\_start}}, t_{\text{val\_end}}]$, enforced in `TimeSeriesSplit(..., gap=H)`.
3. **Embargo:** When using blocked or combinatorial purged CV (e.g., in finance where a post-validation training fold follows a validation block), add an **embargo buffer** immediately after $t_{\text{val\_end}}$ so serial autocorrelation from validation outcomes does not bleed into subsequent training folds.

### Preprocessing Inside the Pipeline & Nested Cross-Validation

Any transformation that estimates parameters from data—imputers, `StandardScaler`, PCA, `SelectFromModel`, target encoders, SMOTE—must run **strictly inside each training fold**. Wrapping steps in `sklearn.pipeline.Pipeline` guarantees `fit_transform` runs on $K-1$ training folds while `transform` alone runs on the held-out validation fold.

Separately, **hyperparameter optimization (HPO) introduces optimization bias**: if you evaluate $M = 30$ hyperparameter configurations via 5-fold CV and report `max(cv_score)`, the winner benefited from random favorable noise on those exact folds. **Nested CV** cleanly decouples selection from estimation:
- **Outer loop ($K_{\text{outer}}$ folds):** Estimates unbiased generalization performance of the *entire modeling + HPO procedure*.
- **Inner loop ($K_{\text{inner}}$ folds):** Runs on each outer training split to pick the winning hyperparameters for that outer fold.
- **Final deployment model:** Run HPO once on the full training dataset (outside nested CV) to select the production configuration and retrain on 100% of training data. Nested CV only gives the honest error bar; it does not produce a single deployed model.

## 3. Worked Numerical / Trace Example

### Part A: Quantifying Entity & Temporal Purge Leakage

Consider a clinical readmission dataset with $10$ patients, $5$ visits each ($50$ rows total), where $2$ sick patients account for all $10$ readmissions ($20\%$ positive rate):
- **Random 5-Fold CV:** Each patient's 5 visits scatter across folds. For sick Patient #1, 4 positive visits sit in training and 1 in validation; the model learns `patient_id` proxy features (baseline blood pressure + age + clinic code) and scores **0.94 CV AUC**, yet collapses to **0.66 AUC** on unseen hospital patients.
- **`GroupKFold(n_splits=5)` vs. `StratifiedGroupKFold(n_splits=5)`:** With only 2 positive patients, plain `GroupKFold` can place both positive patients into Fold 1 (leaving Folds 2–5 with zero positives, where ROC-AUC is undefined!). `StratifiedGroupKFold` separates the 2 positive patients across two distinct folds (at least enabling valid per-fold evaluation across those folds, or with 10+ positive patients, balancing positives cleanly across all 5 folds).

Now consider a daily churn model indexed $t = 1, \dots, 100$ predicting **7-day forward churn** ($y_t$ depends on user activity in $[t+1, t+7]$):
- Suppose validation begins at $t_{\text{val\_start}} = 81$ and ends at $t_{\text{val\_end}} = 100$.
- Look at training row $t = 78$: its label $y_{78}$ observes activity through $78 + 7 = 85$, directly inside the validation window $[81, 100]$!
- **Purging (`gap = 7`):** Remove rows $t \in [74, 80]$ whose $[t+1, t+7]$ label horizon touches $t \ge 81$. Training ends cleanly at $t = 73$ ($73 + 7 = 80 < 81$), restoring strict temporal separation between every training target and validation period.

### Part B: Nested CV Compute Budget Trace

Suppose you compare $M = 20$ hyperparameter combinations using `outer_cv = 5` and `inner_cv = 3`:
- Per outer fold: $20 \times 3 = 60$ inner fits to pick best config, plus $1$ refit of the winning config on the full outer-train split ($4/5$ of data) $= 61$ fits.
- Across all $5$ outer folds: $5 \times 61 = \mathbf{305}$ model fits (plus $1$ final non-nested HPO + refit if deploying, or $60 + 1 = 61$ extra fits). Recognizing this $K_{\text{outer}} \cdot K_{\text{inner}} \cdot M$ scaling tells you immediately when to swap grid search for randomized search or fixed train/val/test splits on massive neural nets.

## 4. Minimal Production / Reference Pattern

```python
from __future__ import annotations

import numpy as np
from sklearn.base import clone
from sklearn.datasets import make_classification
from sklearn.ensemble import RandomForestClassifier
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import roc_auc_score
from sklearn.model_selection import (
    GridSearchCV,
    StratifiedGroupKFold,
    TimeSeriesSplit,
    cross_val_score,
)
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import StandardScaler


def evaluate_grouped_pipeline(
    X: np.ndarray,
    y: np.ndarray,
    groups: np.ndarray,
    n_splits: int = 5,
) -> tuple[float, float]:
    """Leakage-free pipeline evaluation preserving both entity groups and class balance."""
    pipe = Pipeline([
        ("scaler", StandardScaler()),
        ("clf", LogisticRegression(max_iter=1000)),
    ])
    sgkf = StratifiedGroupKFold(n_splits=n_splits)
    scores = cross_val_score(pipe, X, y, cv=sgkf, groups=groups, scoring="roc_auc")
    return float(scores.mean()), float(scores.std(ddof=1))


def evaluate_purged_timeseries(
    X: np.ndarray,
    y: np.ndarray,
    label_horizon_steps: int,
    n_splits: int = 4,
) -> list[float]:
    """Expanding-window temporal CV with mandatory purge gap >= label horizon."""
    tscv = TimeSeriesSplit(n_splits=n_splits, gap=label_horizon_steps)
    base_model = LogisticRegression(max_iter=1000)
    fold_aucs: list[float] = []

    for train_idx, val_idx in tscv.split(X):
        assert train_idx.max() + label_horizon_steps < val_idx.min(), "Horizon leakage!"
        model = clone(base_model).fit(X[train_idx], y[train_idx])
        probs = model.predict_proba(X[val_idx])[:, 1]
        fold_aucs.append(float(roc_auc_score(y[val_idx], probs)))

    return fold_aucs


def nested_cv_auc(X: np.ndarray, y: np.ndarray, groups: np.ndarray) -> tuple[float, float]:
    """Unbiased outer generalization estimate of a hyperparameter-tuned classifier."""
    outer_cv = StratifiedGroupKFold(n_splits=4)
    inner_cv = StratifiedGroupKFold(n_splits=3)

    search = GridSearchCV(
        estimator=RandomForestClassifier(random_state=42),
        param_grid={"n_estimators": [50, 100], "max_depth": [3, 6]},
        cv=inner_cv,
        scoring="roc_auc",
    )
    outer_scores = cross_val_score(search, X, y, cv=outer_cv, groups=groups, scoring="roc_auc")
    return float(outer_scores.mean()), float(outer_scores.std(ddof=1))


if __name__ == "__main__":
    X_sim, y_sim = make_classification(n_samples=240, n_features=8, random_state=42)
    patient_ids = np.repeat(np.arange(48), 5)
    mean_auc, std_auc = evaluate_grouped_pipeline(X_sim, y_sim, patient_ids, n_splits=4)
    ts_aucs = evaluate_purged_timeseries(X_sim, y_sim, label_horizon_steps=7, n_splits=3)
    print(f"StratifiedGroupKFold AUC: {mean_auc:.3f} +/- {std_auc:.3f}")
    print(f"Purged TimeSeries AUCs:   {[round(s, 3) for s in ts_aucs]}")
```

## 5. Failure Modes, Tradeoffs & Reality

| Failure Mode | Symptom | Root Cause | Fix |
|---|---|---|---|
| **Pre-CV scaling / SMOTE** | Validation score beats production by $5\text{--}15\%$ | Global mean/std or synthetic minority neighbors leaked across folds | Put every stateful transform and sampler inside an `imblearn`/`sklearn` `Pipeline` |
| **Entity / user leakage** | CV AUC $0.95$, unseen user AUC $0.68$ | Same user/patient/document split across train and validation | Use `StratifiedGroupKFold` keyed by root entity ID |
| **Horizon bleed in `TimeSeriesSplit`** | Accuracy spikes mysteriously on recent folds | `gap=0` allows $t_{\text{train}}$ labels extending past $t_{\text{val\_start}}$ | Set `gap >= max(feature_lag, label_horizon)` and assert index spacing |
| **Optimization bias (HPO leak)** | Selected config drops sharply on locked test set | Reporting `GridSearchCV.best_score_` as unbiased generalization | Estimate unbiased performance with **Nested CV** or a locked final test set |
| **Tiny fold size in `TimeSeriesSplit`** | Fold 1 fails or wildly swings | Default `TimeSeriesSplit` starts with small initial train window | Set `max_train_size` or ensure minimum warm-up history before Fold 1 |
| **Misusing `RepeatedKFold` std** | Confidence intervals look unrealistically narrow | Repeated fold scores overlap heavily and aren't independent | Report range/mean as diagnostic; use nested/corrected tests for CIs |

**What breaks first in practice:** Feature pipelines built in SQL or Spark upstream of training silently aggregate user-lifetime stats (`user_total_spend`, `patient_max_creatinine`, `global_idf`) across the full historical table *before* splitting folds. Even a flawless `StratifiedGroupKFold` script cannot rescue features that were already computed using future outcomes upstream. Always audit point-in-time feature generation before trusting CV numbers.

## 6. Interview Angles

- **Q1 [Easy]: Why isn't Leave-One-Out CV ($K=n$) strictly better than $5$-fold or $10$-fold CV?**
  - **Answer:** LOOCV trains on $n-1$ points so it has minimal bias, *and* requires $n$ model fits, *yet* suffers from higher variance of the CV estimator on unstable models (trees, unregularized nets) because all $n$ training folds share $n-2$ points and produce strongly positively correlated error estimates. $K=5$ or $10$ balances bias, variance, and compute.
  - **Cross-questions to expect:** *Is there any setting where LOOCV is cheap?* (Ridge regression / hat-matrix shortcut allows exact LOOCV in a single closed-form matrix pass via $e_i / (1 - H_{ii})$.)
  - **Trap:** Claiming "higher $K$ always lowers variance." Variance of individual fold models drops slightly, but positive correlation between overlapping folds causes variance of the *overall CV estimator* to plateau or increase at $K=n$.

- **Q2 [Medium]: You are building a credit-card fraud model where each card has multiple transactions and chargebacks arrive up to 14 days later. How do you design your CV split?**
  - **Answer:** Never use random `StratifiedKFold`. You have **both** entity correlation (multiple txns per card) and temporal dependency + a 14-day label horizon. Use **chronological time-based splits** (expanding or rolling window) combined with: (1) a **14-day purge gap** before each validation start so no training transaction whose chargeback window overlaps validation gets included, and (2) **group isolation or entity-disjoint checks** if testing cold-start cards, while keeping returning-card history strictly causal (`t_feature <= t_txn`).
  - **Cross-questions to expect:** *What if you evaluate on a 30-day window and immediately push the model to prod on day 31—what happens to recent fraudulent labels?* (The last 14 days of training have immature/censored labels—either exclude the 14-day immature tail from training or weight by label maturity!)
  - **Trap:** Using `GroupKFold` alone on fraud data—that still mixes 2025 fraud rings into training for 2024 validation folds.

- **Q3 [Medium]: Explain why fitting `StandardScaler` or `SelectKBest` before `cross_val_score` corrupts evaluation.**
  - **Answer:** The scaler's $\mu, \sigma$ or feature-selection $p$-values were computed using rows inside the validation fold. In high-dimensional small-$n$ settings ($p \gg n$, e.g. genomics with $10{,}000$ features and $100$ rows), selecting the top $20$ correlated features on the full dataset before CV can produce $0.90$ CV AUC on pure Gaussian noise! Wrapping `StandardScaler` and feature selection inside `Pipeline` forces every fold to learn statistics solely from $K-1$ training folds.
  - **Cross-questions to expect:** *Does fitting `StandardScaler` before CV always cause massive bias?* (On large IID tabular sets, scaling bias is tiny—on $n=100, p=10{,}000$ supervised feature selection or target encoding, leakage bias is catastrophic.)
  - **Trap:** Focusing only on `StandardScaler` and forgetting `TargetEncoder` or `SMOTE`, which leak far more aggressively when fit outside CV.

- **Q4 [Hard]: Nested CV reports 0.81 AUC, whereas your single 5-fold `GridSearchCV.best_score_` reports 0.85 AUC. Which number do you share, and which model do you deploy?**
  - **Answer:** Share **0.81 AUC** as the honest generalization estimate—the $+0.04$ gap is optimization (winner's curse) bias from selecting among many hyperparameter configs on the same 5 folds. Crucially, **Nested CV produces $K_{\text{outer}}$ different winning configs, not one deployable model**. To deploy, run the same `GridSearchCV` pipeline once on 100% of the training data to pick the winning config and refit on all training data (optionally sanity-checking on a pristine final holdout set if available).
  - **Cross-questions to expect:** *When is Nested CV overkill?* (When training takes hours per fit and you have $n > 100{,}000$—a clean temporal/grouped train-val-test split gives low-variance validation with $1\times$ HPO cost instead of $K_{\text{outer}}\times$.)
  - **Trap:** Picking the hyperparameter config from one random outer fold of Nested CV instead of re-running HPO on the full training set.

## 7. Takeaways & Connections

- **Match the split to the data-generating process:** IID $\to$ `StratifiedKFold`; repeated entities $\to$ `StratifiedGroupKFold`; ordered time $\to$ `TimeSeriesSplit` with `gap >= label_horizon`.
- **Zero outside-the-loop state:** Wrap scalers, encoders, selectors, and resamplers in `Pipeline` so validation folds remain unseen.
- **Separate HPO from estimation:** Use Nested CV (or a locked holdout) whenever reporting tuned performance.

**Next & Related:**
- [Error Analysis & The Offline–Online Gap](02-error-analysis-and-offline-online-gap.md) — slicing and golden-set testing after CV splits are sound.
- [Calibration & Uncertainty Quantification](04-calibration-and-uncertainty.md) — why calibration must also be fit out-of-fold or on a held-out calibration split.
- [Hyperparameter Optimization](../03-classical-ml/08-hyperparameter-optimization.md) — inner-loop search strategies (Bayesian, Hyperband) inside CV.
- [Classical & Feature-Based Time Series](../07-domains/04-time-series-classical-and-features.md) — stationarity, rolling features, and temporal evaluation horizons.
