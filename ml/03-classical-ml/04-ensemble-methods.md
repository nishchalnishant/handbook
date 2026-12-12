---
module: "03 — Classical ML"
topic: "Ensemble Methods"
subtopic: "Bagging vs Boosting Variance/Bias Decomposition, Random Forest OOB, GBDT Function-Space Descent, XGBoost/LightGBM/CatBoost Internals, and OOF Stacking"
prerequisites:
  - "03-decision-trees.md"
difficulty: "intermediate"
tags:
  - "ensemble-methods"
  - "random-forest"
  - "gradient-boosting"
  - "xgboost"
  - "lightgbm"
  - "catboost"
  - "stacking"
status: "unread"
---
# Ensemble Methods

```mermaid
flowchart LR
    ERR["Expected Error = Bias^2 + Variance + Noise"] -->|"High Variance (Deep Trees)"| BAG["Bagging / Random Forest (Parallel Bootstrap + Feature Subsets)"]
    ERR -->|"High Bias (Shallow Trees)"| BOOST["Boosting (Sequential Residual / Gradient Descent)"]
    BOOST -->|"2nd-Order Taylor"| XGB["XGBoost (Level-Wise) / LightGBM (Leaf-Wise + GOSS/EFB) / CatBoost (Oblivious + Ordered)"]
    BAG --> META["Meta-Ensembles: Calibrated Soft Voting & OOF Stacking"]
    BOOST --> META
```

## 1. The Problem & Intuition

A single deep decision tree overfits wildly (high variance), while a single shallow stump misses real nonlinear structure (high bias). Ensembles solve both failure modes by combining multiple predictors—**but only when the errors of individual models are not identical**:
- **Bagging (Bootstrap Aggregating) attacks variance:** Train many high-variance deep trees in parallel on different random bootstrap datasets and average them. Uncorrelated variance errors cancel out; systematic bias stays unchanged.
- **Boosting attacks bias:** Train shallow, high-bias learners *sequentially*, forcing each new tree to correct the mistakes (pseudo-residuals) left by the current ensemble.
- **Voting & Stacking combine heterogeneous families** (e.g., Logistic Regression + Random Forest + LightGBM) so each model covers another's inductive blind spots.

## 2. First-Principles Mechanics

### Variance Reduction Math & Random Forest Decorrelation

For $B$ identically distributed predictors each with variance $\sigma^2$ and pairwise correlation $\rho \in [0, 1]$, the variance of their average is:
$$\text{Var}\!\left(\frac{1}{B}\sum_{b=1}^B T_b(x)\right) = \rho \sigma^2 + \frac{1 - \rho}{B} \sigma^2$$
As $B \to \infty$, the second term vanishes, leaving an irreducible floor $\rho \sigma^2$! Bagging alone still yields high $\rho$ because every tree greedily picks the same dominant split feature at the root. **Random Forest** injects a second randomness source—at each node split, only consider a random subset `max_features` ($\sqrt{p}$ for classification, $p/3$ for regression)—deliberately weakening individual trees to drive $\rho$ down and lower ensemble error.
- **Out-of-Bag (OOB) validation:** Drawing $n$ samples with replacement leaves $(1 - 1/n)^n \approx e^{-1} \approx \mathbf{36.8\%}$ of rows unused per tree. Evaluating each row using only trees that excluded it gives a free cross-validation-like error estimate (`oob_score=True`).

### AdaBoost $\to$ Gradient Boosting (Function-Space Descent)

- **AdaBoost** fits stumps sequentially, reweighting misclassified examples and weighting each stump by $\alpha_m = \frac{1}{2}\ln\frac{1 - \varepsilon_m}{\varepsilon_m}$ (minimizing exponential loss). Because exponential loss explodes on extreme margins, AdaBoost obsessively chases mislabeled outliers.
- **Gradient Boosting (GBDT)** generalizes boosting to *any* differentiable loss $\ell(y_i, F(x_i))$ by running gradient descent in **function space**: at step $m$, compute negative gradients (pseudo-residuals) $r_{im} = -\left[\frac{\partial \ell(y_i, F(x_i))}{\partial F(x_i)}\right]_{F=F_{m-1}}$, fit a shallow tree $h_m(x)$ to $r_{im}$, and update $F_m(x) = F_{m-1}(x) + \eta \cdot h_m(x)$ where shrinkage $\eta$ (`learning_rate`) slows overfitting.

### Modern GBDTs: XGBoost, LightGBM, and CatBoost

All three apply **second-order (Newton) boosting** using both gradient $g_i = \partial_{\hat{y}} \ell$ and Hessian $h_i = \partial_{\hat{y}}^2 \ell$ via a 2nd-order Taylor expansion of the regularized objective:
$$\mathcal{L}^{(m)} \approx \sum_{i=1}^n \left[g_i f_m(x_i) + \frac{1}{2} h_i f_m(x_i)^2\right] + \gamma T + \frac{1}{2}\lambda \sum_{j=1}^T w_j^2$$
Solving analytically for optimal leaf weight $w_j^*$ and split gain yields:
$$w_j^* = -\frac{G_j}{H_j + \lambda}, \qquad \text{Gain} = \frac{1}{2}\left[\frac{G_L^2}{H_L + \lambda} + \frac{G_R^2}{H_R + \lambda} - \frac{(G_L + G_R)^2}{H_L + H_R + \lambda}\right] - \gamma$$
where $G_j = \sum_{i \in I_j} g_i$ and $H_j = \sum_{i \in I_j} h_i$. Note that $\lambda, \alpha$ regularize **leaf output weights**, and $\gamma$ sets the minimum split gain threshold.

| Dimension | XGBoost | LightGBM | CatBoost |
|---|---|---|---|
| **Tree growth** | Level-wise (balanced depth `max_depth`) | Leaf-wise (best-gain leaf `num_leaves`; fast, overfits small $n$ if `min_child_samples` too small) | Symmetric / Oblivious trees (identical feature+threshold per depth $\implies$ ultra-fast branchless inference) |
| **Speedups** | Approximate weighted quantile sketch; sparsity-aware missing branch | **Histogram binning** + **GOSS** (keep large-gradient rows, subsample small-gradient rows) + **EFB** (bundle mutually exclusive sparse features) | GPU/CPU symmetric table lookup |
| **Categoricals** | Needs encoding (or experimental `enable_categorical`) | Native optimal categorical partitioning | **Ordered Target Statistics** + **Ordered Boosting** (permutation-based prefix stats prevent target leakage) |

### Meta-Ensembles: Soft Voting, OOF Stacking, and Blending

- **Soft Voting:** Averages `predict_proba` across diverse models (`LR + RF + LightGBM`). Requires **calibrated** probabilities first (`CalibratedClassifierCV`), because raw RF (S-shaped miscalibration) and SVM margins operate on incompatible scales.
- **OOF Stacking:** Trains a Level-1 meta-learner (typically regularized `LogisticRegression` or `Ridge`) on **out-of-fold (`cross_val_predict`)** predictions from Level-0 models. Feeding *in-sample* training predictions to the meta-learner leaks Level-0 memorization (e.g., an overfit Random Forest looks 100% accurate on train, so the meta-learner assigns weight `1.0` to RF and ignores everything else). **Blending** uses a single static validation holdout instead of K-fold OOF—faster to run, less data-efficient.

## 3. Worked Numerical / Trace Example

### Part A — Bagging Correlation Floor

Suppose single deep trees have variance $\sigma^2 = 0.25$ and pairwise prediction correlation $\rho = 0.20$:
- $B = 1$ tree: $\text{Var} = 0.2500$.
- $B = 10$ trees: $\text{Var} = 0.20(0.25) + \frac{0.80}{10}(0.25) = 0.0500 + 0.0200 = \mathbf{0.0700}$.
- $B = 100$ trees: $\text{Var} = 0.0500 + \frac{0.80}{100}(0.25) = \mathbf{0.0520}$.
- $B = 1{,}000$ trees: $\text{Var} = 0.0500 + 0.0002 = \mathbf{0.0502}$.
Going from `100` to `1,000` trees costs `10x` compute yet cuts variance by only `0.0018`—to beat `0.050`, you must lower $\rho$ via smaller `max_features`, not add more trees!

### Part B — One Step of XGBoost Leaf Weight & Split Gain

Suppose we fit a binary log-loss XGBoost step with $\lambda = 1.0$, $\gamma = 0.1$, and 4 samples currently predicted at $\hat{p} = 0.5$ ($g_i = \hat{p}_i - y_i$, $h_i = \hat{p}_i(1 - \hat{p}_i) = 0.25$):
- Samples: `#1 (y=1): g=-0.5, h=0.25`, `#2 (y=1): g=-0.5, h=0.25`, `#3 (y=0): g=+0.5, h=0.25`, `#4 (y=0): g=+0.5, h=0.25`.
- Parent totals: $G = 0.0$, $H = 1.0 \implies \frac{G^2}{H + \lambda} = 0$.
- Candidate split separates `{#1, #2}` left and `{#3, #4}` right:
  - Left: $G_L = -1.0$, $H_L = 0.5 \implies w_L^* = -\frac{-1.0}{0.5 + 1.0} = \mathbf{+0.667}$, score term $\frac{(-1.0)^2}{1.5} = 0.667$.
  - Right: $G_R = +1.0$, $H_R = 0.5 \implies w_R^* = -\frac{+1.0}{0.5 + 1.0} = \mathbf{-0.667}$, score term $\frac{1.0^2}{1.5} = 0.667$.
- **Split Gain:** $\text{Gain} = \frac{1}{2}[0.667 + 0.667 - 0] - 0.1 = 0.667 - 0.1 = \mathbf{0.567 > 0}$ (split accepted!).

## 4. Minimal Production / Reference Pattern

```python
from __future__ import annotations

import numpy as np
from sklearn.datasets import make_classification
from sklearn.ensemble import (
    HistGradientBoostingClassifier,
    RandomForestClassifier,
    StackingClassifier,
)
from sklearn.linear_model import LogisticRegression
from sklearn.model_selection import StratifiedKFold, cross_val_score
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import StandardScaler


def evaluate_bagging_boosting_stacking() -> dict[str, float]:
    """Compare Random Forest (OOB), HistGradientBoosting, and leakage-free OOF Stacking."""
    X, y = make_classification(
        n_samples=800,
        n_features=20,
        n_informative=8,
        n_redundant=4,
        random_state=42,
    )
    rf = RandomForestClassifier(
        n_estimators=200, max_features="sqrt", oob_score=True, random_state=42, n_jobs=-1
    )
    gbdt = HistGradientBoostingClassifier(
        max_iter=200,
        learning_rate=0.05,
        max_leaf_nodes=31,
        l2_regularization=1.0,
        early_stopping=True,
        random_state=42,
    )
    lr = Pipeline([("scale", StandardScaler()), ("clf", LogisticRegression(max_iter=1000))])

    # StackingClassifier computes OOF Level-0 predictions internally (no train-fold leakage)
    stack = StackingClassifier(
        estimators=[("lr", lr), ("rf", rf), ("gbdt", gbdt)],
        final_estimator=LogisticRegression(C=1.0),
        cv=5,
        stack_method="predict_proba",
    )

    cv = StratifiedKFold(n_splits=5, shuffle=True, random_state=42)
    rf.fit(X, y)
    return {
        "rf_oob_acc": round(float(rf.oob_score_), 4),
        "rf_cv_auc": round(float(cross_val_score(rf, X, y, cv=cv, scoring="roc_auc").mean()), 4),
        "gbdt_cv_auc": round(float(cross_val_score(gbdt, X, y, cv=cv, scoring="roc_auc").mean()), 4),
        "stack_cv_auc": round(float(cross_val_score(stack, X, y, cv=cv, scoring="roc_auc").mean()), 4),
    }


if __name__ == "__main__":
    print(evaluate_bagging_boosting_stacking())
```

## 5. Failure Modes, Tradeoffs & Reality

| Failure Mode | Symptom | Root Cause | Fix |
|---|---|---|---|
| **Bagging applied to high-bias model** | Averaging 100 logistic models or depth-1 stumps stays inaccurate | Averaging only cuts variance, never systematic bias | Switch to boosting (GBDT) or raise base-learner capacity |
| **GBDT overfitting noisy labels** | Train loss nears `0`, validation log-loss climbs after epoch 80 | Sequential trees memorize label noise residuals | Lower `learning_rate` (`0.03`–`0.05`) + early stopping + `subsample`/`colsample` |
| **In-sample stacking leakage** | Meta-learner gives `99%` weight to RF, collapses on test | Meta-learner trained on base predictions from training rows | Always use OOF `cross_val_predict` or `StackingClassifier(cv=5)` |
| **LightGBM overfitting small datasets** | Beats XGBoost on train, trails badly on small validation ($n < 5\text{k}$) | Leaf-wise growth builds deep asymmetric branches on rare noise | Constrain `min_child_samples` (`>=20`) and `num_leaves <= 31`, or cap `max_depth` |
| **Uncalibrated soft voting** | Voting LR + RF + SVM underperforms best single model | Combining uncalibrated margins/votes shifts probability scales | Calibrate base models first via `CalibratedClassifierCV` |

**What breaks first in practice:** **GBDT overfitting without early stopping** and **leaked stacking**. Teams keep boosting with default `learning_rate=0.3` and high depth on noisy tabular data until validation error climbs, or train a meta-learner on `model.predict_proba(X_train)` instead of out-of-fold predictions.

## 6. Interview Angles

### [Easy] Contrast Bagging (Random Forest) and Boosting (GBDT) in terms of the bias-variance decomposition.
- **Answer:** Expected squared error decomposes into $\text{Bias}^2 + \text{Variance} + \sigma^2$. **Bagging** trains high-variance, low-bias learners (deep unpruned trees) independently on bootstrap samples and averages them, driving down variance ($\rho \sigma^2 + \frac{1-\rho}{B}\sigma^2$) via Random Forest's `max_features` decorrelation without reducing bias. **Boosting** trains high-bias, low-variance learners (shallow trees/stumps) sequentially on pseudo-residuals of the current ensemble, systematically reducing bias (and risking variance/overfitting if run too long without shrinkage and early stopping).
- **Cross-questions to expect:**
  - *Can Random Forest overfit by increasing `n_estimators` from 200 to 5,000?* → No; increasing `B` shrinks $\frac{1-\rho}{B}\sigma^2 \to 0$ monotonically without increasing model flexibility—though individual noisy trees can still make the whole forest overfit if `max_depth`/`min_samples_leaf` are unrestricted on noisy labels.
  - *What is the OOB error in Random Forest and why is it ~36.8%?* → Because $\lim_{n\to\infty}(1 - 1/n)^n = 1/e \approx 0.368$ rows are left out of each bootstrap draw and act as a free validation set for that tree.
- **Trap:** Saying "Random Forest reduces bias" or "adding more trees to XGBoost never overfits."

### [Medium] Compare XGBoost, LightGBM, and CatBoost at the algorithmic level—growth strategy, speed optimizations, and categorical handling.
- **Answer:** All three use 2nd-order Taylor boosting with gradient $g_i$ and Hessian $h_i$, but diverge in structure: (1) **Tree growth:** XGBoost grows level-wise (balanced), LightGBM grows leaf-wise (highest-gain leaf first—faster convergence, higher overfitting risk on small $n$), and CatBoost grows symmetric/oblivious trees (same split across an entire depth level, enabling fast branchless lookup and strong regularization). (2) **Speedups:** LightGBM introduces histogram binning + **GOSS** (Gradient-based One-Side Sampling keeps high-gradient rows, subsamples low-gradient rows) + **EFB** (Exclusive Feature Bundling merges sparse mutually exclusive columns). (3) **Categoricals:** CatBoost computes **ordered target statistics** over random row permutations so a row never sees its own target in its category encoding.
- **Cross-questions to expect:**
  - *Why do XGBoost's `reg_lambda` and `reg_alpha` differ from Ridge/Lasso?* → They penalize **leaf output weights** $w_j$, not input feature coefficients—shrinking how far any single tree step pushes predictions in sparse leaves.
  - *Which library wins when latency is `<1ms` on CPU?* → CatBoost's oblivious trees (a depth-6 tree evaluates just 6 comparisons and indexes a 64-entry table) or Treelite-compiled XGBoost.
- **Trap:** Claiming LightGBM is *always* more accurate than XGBoost—on small or noisy datasets (`<10k` rows), unrestricted leaf-wise splits often overfit worse than level-wise or symmetric trees.

### [Hard] Why must a Stacking meta-learner train strictly on out-of-fold (OOF) predictions, and why should the Level-1 meta-learner usually be simple (e.g., regularized Logistic Regression)?
- **Answer:** If a Level-0 base model (like a deep Random Forest or tuned XGBoost) predicts on its own training set, its in-sample accuracy reflects memorization (`~0.999` AUC) rather than true generalization (`0.84` AUC). Training the Level-1 meta-learner on those inflated predictions teaches it to trust whichever base model overfit training hardest, collapsing on unseen test data. Using $K$-fold OOF predictions ensures every meta-feature row reflects honest out-of-sample error correlations across base models. Keeping the meta-learner simple (Ridge / $L_2$ Logistic Regression) prevents Level-1 from overfitting a narrow $N \times M$ matrix of $M \approx 3$–$10$ highly correlated base-model predictions.
- **Cross-questions to expect:**
  - *What happens if you pass `X_test` directly into the meta-learner using one fold's Level-0 model vs. averaging all $K$ fold models?* → Both work, though either refitting each Level-0 model on full `X_train` (standard `StackingClassifier`) or averaging the $K$ fold Level-0 predictions reduces variance on `X_test` cleanly.
  - *What should you do if Level-0 models are Logistic Regression, SVM, and Random Forest before soft voting?* → Calibrate each model (`CalibratedClassifierCV`) on held-out folds so probabilities live on the same well-calibrated scale before averaging.
- **Trap:** Stacking three nearly identical XGBoost models with slightly different seeds—ensemble diversity requires distinct model families or genuinely different feature representations; otherwise you pay `3x` complexity for `0.001` AUC gain.

## 7. Takeaways & Connections

- **Match ensemble to failure mode:** Bagging/Random Forest cuts variance via parallel decorrelated trees; Boosting cuts bias via sequential gradient/Newton updates.
- **Control GBDT overfitting:** Use small learning rates (`0.01`–`0.05`), early stopping, row/column subsampling, and leaf regularization ($\lambda, \gamma$, `min_child_samples`).
- **Protect meta-learners from leakage:** Never feed in-sample base predictions into stacking; always generate OOF predictions via CV and calibrate before soft voting.
- **Next:** [Clustering & Unsupervised Learning](05-clustering-and-unsupervised.md) covers discovering groups without labels via K-Means++, DBSCAN/HDBSCAN, Hierarchical linkage, and GMM/EM.
- **Related:** [When Classical ML Wins](07-when-classical-ml-wins.md) explains why GBDTs dominate tabular benchmarks; [Model Evaluation](../04-evaluation/README.md) deepens TreeSHAP explanations and calibration diagnostics.
