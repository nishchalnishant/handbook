---
module: "02 — Data"
topic: "Feature Selection"
subtopic: "Filter (Variance, Correlation, MI, Chi2, ANOVA), Wrapper (RFE/SFS), Embedded (Lasso, ElasticNet, MDI vs Permutation vs TreeSHAP), and Pipeline Isolation"
prerequisites:
  - "03-feature-engineering-and-leakage.md"
difficulty: "intermediate"
tags:
  - "feature-selection"
  - "mutual-information"
  - "lasso"
  - "rfe"
  - "permutation-importance"
  - "shap"
status: "unread"
---
# Feature Selection

```mermaid
flowchart LR
    ALL["500 Raw + Engineered Features"] -->|"1. Filter (In-Fold)"| FILT["Prune Zero-Var, Collinear Pairs, Zero-MI (~80 Features)"]
    FILT -->|"2. Embedded (Single Fit)"| EMB["Lasso / ElasticNet / TreeSHAP (~20-30 Features)"]
    EMB -->|"3. Optional Wrapper (Small Budget)"| WRAP["RFECV / Sequential Selection"]
    WRAP --> PIPE["Final Pipeline Fit Inside CV"]
```

## 1. The Problem & Intuition

Adding more features does not monotonically improve a model. Given 500 columns where only 25 carry true signal, the remaining 475 create three distinct failure modes: (1) trees waste splits on spurious noise correlations, (2) linear models suffer multicollinearity and inflated coefficient variance, and (3) k-NN/SVM drown in the curse of dimensionality while training/serving latency balloons.

Feature selection keeps a **subset of original interpretable columns** (unlike [Dimensionality Reduction](../03-classical-ml/06-dimensionality-reduction.md), which projects columns into opaque linear or nonlinear combinations). The three selection families trade statistical interaction awareness against compute cost:
- **Filter methods** score each feature independently of any downstream estimator ($O(d)$ passes, zero model fits)—fast first-pass pruning, blind to feature interactions.
- **Wrapper methods** evaluate subsets by repeatedly training the actual estimator via cross-validation—captures interactions, computationally expensive ($O(d^2)$ fits).
- **Embedded methods** perform selection directly during a single model fit (L1/Lasso sparsity, tree importance, `SelectFromModel`).

## 2. First-Principles Mechanics

### Filter Methods: Fast Univariate & Redundancy Pruning

| Filter Method | What It Measures | Constraint / Blind Spot |
|---|---|---|
| **Variance Threshold** | $\text{Var}(X_j)$ across training rows | Drops low-variance rare binary flags ($p = 0.01 \implies \text{Var} = 0.0099$) even if highly predictive |
| **Pairwise Correlation** | Pearson $|r_{ij}|$ among features | Detects linear redundancy only ($x$ vs $x^2$ has $r = 0$) |
| **ANOVA F-test** (`f_classif`) | Between-class vs within-class variance | Linear class-mean separation only; misses U-shaped nonlinear signals |
| **Chi-Squared** (`chi2`) | Independence deviation on contingency counts | Requires non-negative discrete/count features; classification only |
| **Mutual Information** (`mutual_info_*`) | $I(X_j; Y) = \iint p(x_j, y) \log \frac{p(x_j, y)}{p(x_j)p(y)}\,dx_j\,dy$ via k-NN density | Captures arbitrary nonlinear dependence, but higher finite-sample variance and blind to 2-way interactions (XOR) |

### Wrapper Methods: RFE and Sequential Feature Selection

When two features are individually useless ($I(X_1; Y) = I(X_2; Y) = 0$) yet jointly predictive ($Y = X_1 \oplus X_2$), filters discard both. Wrappers evaluate subsets directly using cross-validated model scores:
- **Recursive Feature Elimination (RFE / RFECV):** Fits an estimator with `.coef_` or `.feature_importances_`, drops the weakest feature(s), and refits iteratively so remaining weights re-calibrate without collinear clutter. Costs $O(d)$ fits (or $O(k_{\text{cv}} \cdot d)$ for `RFECV`).
- **Sequential Feature Selection (SFS):** Greedy forward addition or backward removal scoring every candidate addition/removal with CV. Forward selecting $k$ features out of $d$ requires $\sum_{i=0}^{k-1} (d - i) \approx k \cdot d$ cross-validated fits—infeasible for $d > 100$ with slow estimators.

### Embedded Methods: L1 Geometry & Tree Importance Biases

- **L1 (Lasso) & ElasticNet:** Adding $\lambda \|w\|_1$ creates a diamond constraint region whose corners sit on coordinate axes, driving weak weights to **exact zero** during optimization. However, when two features $X_1, X_2$ are strongly correlated, pure Lasso arbitrarily keeps one and zeros the other depending on tiny data perturbations. **ElasticNet** ($\lambda_1 \|w\|_1 + \lambda_2 \|w\|_2^2$) stabilizes correlated groups by selecting or shrinking them together.
- **MDI (Gini) Importance vs. Permutation Importance vs. TreeSHAP:**
  - **Mean Decrease Impurity (MDI):** Sums weighted impurity reductions on training data. Severely biased toward **high-cardinality continuous or multi-level features** because they offer more candidate split thresholds to overfit noise.
  - **Permutation Importance:** Shuffles one feature column on held-out **validation** data and measures metric drop. Unbiased by cardinality, though **correlated twins mask each other** (shuffling $X_1$ drops score minimally because $X_2$ preserves the signal).
  - **TreeSHAP:** Exact polynomial-time Shapley attribution ($O(TLD^2)$) measuring marginal contribution across feature coalitions. Consistent and local/global, though correlated features still split credit between themselves.

### The Pipeline Leakage Rule

Fitting *any* supervised selector (`SelectKBest`, `f_classif`, `LassoCV`, `RFECV`) on the full dataset `(X, y)` before cross-validation leaks test labels into feature selection and systematically inflates CV scores. Always wrap selectors inside `sklearn.pipeline.Pipeline` so each fold selects features strictly from its training partition.

## 3. Worked Numerical / Trace Example

### Part A — Filter-Before-Wrapper Compute Budget

Suppose you have $N = 1{,}000$ rows and $d = 50$ candidate features, where only $5$ carry real signal.
- Exhaustive pairwise wrapper search checks $\binom{50}{2} = \frac{50 \times 49}{2} = 1{,}225$ subsets (and exhaustive 5-feature search checks $\binom{50}{5} = 2{,}118{,}760$ subsets!). Even greedy forward SFS for $k=5$ with 5-fold CV runs $(50 + 49 + 48 + 47 + 46) \times 5 = 1{,}200$ model fits. At `2s` per fit, that takes `40 minutes`.
- Running an in-fold filter (`VarianceThreshold` + `mutual_info_classif` top $12$) takes `<0.1s` and narrows the pool to $d' = 12$. Running greedy forward SFS ($k=5$, 5-fold CV) on $12$ features takes $(12 + 11 + 10 + 9 + 8) \times 5 = 250$ fits (`~8 minutes`, or `<20s` with a fast linear base estimator)—a **$4.8\times$–$120\times$ speedup**.

### Part B — MDI Cardinality Bias vs. Permutation Importance Trace

Suppose a dataset has $N = 100$ balanced samples (`50` class 0, `50` class 1; root Gini $= 0.50$) and three features:
1. `true_signal`: binary feature catching `40/50` positives and `10/50` negatives ($\text{Gini}_{\text{left}} = 1 - 0.8^2 - 0.2^2 = 0.32$, $\text{Gini}_{\text{right}} = 0.32$; weighted impurity drop $= 0.50 - 0.32 = \mathbf{0.18}$).
2. `noise_id`: random integer `0..99` (100 unique values, zero real signal). Across a deep tree, splits on `noise_id` keep slicing small subsets (e.g., 20 splits each yielding $\Delta \text{Gini} \approx 0.015$, summing to $\mathbf{0.30}$ total MDI!).
3. On a held-out validation fold (`0.82` baseline AUC): permuting `true_signal` drops AUC to `0.58` ($\Delta = \mathbf{0.24}$), whereas permuting `noise_id` yields `0.83` ($\Delta = \mathbf{-0.01}$). MDI ranks `noise_id` #1 (`0.30 > 0.18`), while held-out Permutation Importance immediately exposes `noise_id` as pure noise.

## 4. Minimal Production / Reference Pattern

```python
from __future__ import annotations

import numpy as np
from sklearn.datasets import make_classification
from sklearn.ensemble import RandomForestClassifier
from sklearn.feature_selection import SelectFromModel, SelectKBest, mutual_info_classif
from sklearn.inspection import permutation_importance
from sklearn.linear_model import LogisticRegression
from sklearn.model_selection import StratifiedKFold, cross_val_score, train_test_split
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import StandardScaler


def build_leakage_safe_selection_pipeline(k_filter: int = 15) -> Pipeline:
    """Two-stage filter + L1 embedded feature selection safely inside a CV Pipeline."""
    return Pipeline(
        steps=[
            ("scale", StandardScaler()),
            ("filter_mi", SelectKBest(score_func=mutual_info_classif, k=k_filter)),
            (
                "embed_l1",
                SelectFromModel(
                    LogisticRegression(penalty="l1", solver="liblinear", C=0.2, random_state=42),
                    threshold="1e-5",
                ),
            ),
            ("clf", RandomForestClassifier(n_estimators=150, random_state=42)),
        ]
    )


def rank_by_heldout_permutation(
    X: np.ndarray,
    y: np.ndarray,
    feature_names: list[str],
) -> list[tuple[str, float]]:
    """Measure unbiased importance on a held-out validation split."""
    X_tr, X_val, y_tr, y_val = train_test_split(
        X, y, test_size=0.25, stratify=y, random_state=42
    )
    pipe = build_leakage_safe_selection_pipeline(k_filter=min(15, X.shape[1]))
    pipe.fit(X_tr, y_tr)
    perm = permutation_importance(
        pipe, X_val, y_val, n_repeats=10, scoring="roc_auc", random_state=42
    )
    ranked = sorted(
        zip(feature_names, perm.importances_mean),
        key=lambda item: item[1],
        reverse=True,
    )
    return [(name, round(float(score), 4)) for name, score in ranked]


if __name__ == "__main__":
    X_syn, y_syn = make_classification(
        n_samples=600, n_features=25, n_informative=5, n_redundant=5, random_state=42
    )
    names = [f"f_{i}" for i in range(X_syn.shape[1])]
    cv = StratifiedKFold(n_splits=5, shuffle=True, random_state=42)
    cv_auc = cross_val_score(
        build_leakage_safe_selection_pipeline(), X_syn, y_syn, cv=cv, scoring="roc_auc"
    )
    print(f"5-Fold CV AUC: {cv_auc.mean():.4f} +/- {cv_auc.std():.4f}")
    print("Top 5 permutation features:", rank_by_heldout_permutation(X_syn, y_syn, names)[:5])
```

## 5. Failure Modes, Tradeoffs & Reality

| Failure Mode | Symptom | Root Cause | Fix |
|---|---|---|---|
| **Pre-CV supervised selection** | CV AUC artificially high, drops on unseen test split | `SelectKBest` / `RFECV` saw validation fold labels | Wrap selection step inside `Pipeline` before `cross_val_score` |
| **MDI high-cardinality bias** | User ID / timestamp ranks top importance despite zero signal | Impurity gain favors features with many split points | Rank using held-out `permutation_importance` or TreeSHAP |
| **Correlated-twin masking** | Two redundant features both appear unimportant under permutation | Shuffling $X_1$ leaves $X_2$ intact to carry the signal | Cluster correlated features first (hierarchical clustering on Spearman $|r|$) before permuting |
| **Lasso instability on collinear groups** | Selected feature subset flips across random seeds | Pure $L_1$ picks one arbitrary representative per correlated group | Switch to `ElasticNet` or drop $|r| > 0.95$ duplicates first |
| **Filter drops XOR interactions** | Model accuracy drops after pruning "zero-MI" columns | Features are informative only jointly ($X_1 \times X_2$) | Add explicit interaction crosses first or check TreeSHAP/wrapper importance |

**What breaks first in practice:** **Pre-split feature selection** and **MDI-driven pruning**. Teams run `SelectKBest` once on the whole CSV in a notebook, export 30 columns, and report optimistic 5-fold CV numbers; then high-cardinality IDs survive MDI ranking while useful sparse binary flags get pruned by naive variance thresholds.

## 6. Interview Angles

### [Easy] Compare filter, wrapper, and embedded feature selection methods—when do you combine them?
- **Answer:** **Filters** (variance, correlation, mutual information) rank features statistically without fitting a model—fastest ($O(d)$) and model-agnostic, but blind to feature interactions. **Wrappers** (RFE, sequential selection) evaluate subsets directly via cross-validated model fits—capture interactions and model-specific biases, but cost $O(d)$ to $O(k \cdot d)$ fits. **Embedded** methods (L1/Lasso, tree regularization) select during a single training pass. In practice, combine them sequentially inside a CV pipeline: run a fast filter to drop near-constant and $|r| > 0.95$ duplicates, then apply an embedded selector (ElasticNet or TreeSHAP/permutation pruning).
- **Cross-questions to expect:**
  - *Why can't `chi2` run after `StandardScaler`?* → `chi2` requires non-negative values; z-scoring produces negatives and raises a `ValueError`.
  - *What happens if you set `VarianceThreshold(0.05)` on a `0.5%` rare fraud flag?* → A binary indicator with $p=0.005$ has variance $0.005 \times 0.995 \approx 0.005 < 0.05$, so it gets deleted even if it catches half the fraud!
- **Trap:** Treating feature selection as interchangeable with PCA—PCA creates linear combinations of all features and destroys original feature names needed for regulatory explainability.

### [Medium] Why does Random Forest MDI (Gini) importance favor high-cardinality features, and what trap remains even when you switch to Permutation Importance?
- **Answer:** MDI sums training impurity reductions across all splits. A continuous or high-cardinality feature offers up to $N-1$ candidate thresholds per node, giving the greedy splitter far more chances to stumble onto a spurious noise reduction than a binary feature with 1 split point. Held-out **Permutation Importance** eliminates this bias by measuring validation score drop when values are shuffled—**but** if two features $A$ and $B$ are strongly correlated (`r = 0.96`), shuffling $A$ alone causes almost zero performance drop because $B$ supplies the same information. Both can score artificially low and get pruned simultaneously if you drop everything below a threshold at once!
- **Cross-questions to expect:**
  - *How do you fix permutation masking under multicollinearity?* → Cluster correlated features (e.g., Ward clustering on $|r|$ or Spearman rank correlation), pick one representative per cluster before running permutation importance, or permute correlated groups together.
  - *Why must permutation importance run on held-out validation data rather than training data?* → On training data, memorized noise features still look useful when shuffled; only validation performance separates generalization signal from memorization.
- **Trap:** Dropping the bottom 50% of features via `SelectFromModel(..., threshold="median")` blindly—half the features might all be genuinely useful or 90% might be noise.

### [Hard] Why does pure $L_1$ (Lasso) produce unstable feature sets under collinearity, and how does ElasticNet resolve it?
- **Answer:** Suppose $X_1$ and $X_2$ are nearly identical ($X_1 \approx X_2$) and truly predictive with combined weight $w_1 + w_2 = c$. Because the $L_1$ penalty $|w_1| + |w_2| = c$ is identical anywhere along the line segment $w_1 + w_2 = c$ ($w_1, w_2 \ge 0$), the objective has no strict convexity along that direction—any tiny sample perturbation flips between $(c, 0)$ and $(0, c)$. Adding an $L_2$ term $\lambda_2(w_1^2 + w_2^2)$ makes the penalty **strictly convex**: by Jensen's inequality / Cauchy-Schwarz, $w_1^2 + w_2^2$ is uniquely minimized at $w_1 = w_2 = c/2$, forcing ElasticNet to retain correlated groups together with equalized weights while the $L_1$ term still zeros out truly irrelevant features.
- **Cross-questions to expect:**
  - *What happens if you use `LogisticRegression(penalty="l1")` without scaling features first?* → Features with huge numeric scales need tiny weights $w_j$ to affect logits, so $L_1$ leaves unscaled large-range noise alive while unfairly zeroing out small-range useful features.
  - *Does `RFECV` avoid collinearity instability?* → Partly, because removing one duplicate concentrates all remaining weight onto its twin in the next refit, though early elimination order between twins remains arbitrary.
- **Trap:** Reporting Lasso-selected features as "causal drivers" when correlated predictors were discarded arbitrarily by the optimizer.

## 7. Takeaways & Connections

- **Pipeline isolation is mandatory:** Any supervised feature selector (`SelectKBest`, `LassoCV`, `RFECV`) must fit inside each training fold, never before `train_test_split` or `cross_val_score`.
- **Audit importance with held-out data:** Distrust training MDI on high-cardinality columns; use held-out permutation importance or TreeSHAP, and group correlated features so twins do not mask each other.
- **Choose the cheapest tool that sees the signal:** Prune dead weight with filters (`VarianceThreshold`, correlation, `mutual_info_*`), stabilize correlated sparsity with ElasticNet, and reserve wrappers for small, curated candidate sets.
- **Next:** [Imbalanced Data](06-imbalanced-data.md) addresses rare-event targets where accuracy lies and majority gradients drown minority signal.
- **Related:** [Dimensionality Reduction](../03-classical-ml/06-dimensionality-reduction.md) contrasts feature selection against PCA/LDA/UMAP projection; [Model Interpretation](../04-evaluation/README.md) deepens SHAP, ALE, and permutation diagnostics.
