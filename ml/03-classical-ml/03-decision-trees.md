---
module: "03 — Classical ML"
topic: "Decision Trees"
subtopic: "Gini vs Entropy vs MSE Splits, Pre/Post-Pruning (ccp_alpha), Axis-Aligned Limitations, Surrogate Splits, and Feature Importance Biases"
prerequisites:
  - "01-linear-and-logistic-regression.md"
difficulty: "beginner"
tags:
  - "decision-trees"
  - "gini"
  - "entropy"
  - "pruning"
  - "ccp-alpha"
  - "feature-importance"
status: "unread"
---
# Decision Trees

```mermaid
flowchart TD
    NODE["Node (n Samples, Impurity I_parent)"] --> SCAN["Scan All Features j and Sorted Thresholds t"]
    SCAN --> GAIN["Maximize Gain = I_parent - (n_L/n)*I_L - (n_R/n)*I_R"]
    GAIN -->|"Gain > 0 and Within Depth/Leaf Constraints"| SPLIT["Split x_j <= t"]
    SPLIT --> L["Left Child"]
    SPLIT --> R["Right Child"]
    GAIN -->|"Stopping Met or Pruned by ccp_alpha"| LEAF["Leaf Prediction (Class Prob or Mean y)"]
```

## 1. The Problem & Intuition

Linear models struggle whenever relationships change direction across thresholds (e.g., credit risk drops as income rises up to `\$80k`, then flattens, or `age < 25 AND balance < 500` forms a high-risk rectangle). A decision tree solves this by **recursively bisecting the feature space with axis-aligned yes/no questions** (`x_j <= t`) until each region is pure enough to predict a constant class distribution or mean target.

Because every split depends solely on rank ordering within a single column, decision trees handle mixed numeric/skewed scales natively with **zero feature scaling**. Their fatal flaw is the flip side of their flexibility: grown unchecked, a tree splits until every leaf holds one point (`0%` training error), memorizing noise and suffering **extreme variance**—changing 5% of rows can flip the root split and rewrite the entire tree.

## 2. First-Principles Mechanics

### Splitting Criteria: Gini, Entropy, and Regression MSE

At node $t$ with $n$ samples and class proportions $p_1, \dots, p_K$, CART evaluates candidate `(feature j, threshold t)` splits minimizing weighted child impurity:
$$\text{Gain} = I(t) - \left(\frac{n_L}{n} I(t_L) + \frac{n_R}{n} I(t_R)\right)$$

| Task | Criterion | Formula | Practical Behavior |
|---|---|---|---|
| **Classification** | **Gini Impurity** (default) | $1 - \sum_{k=1}^K p_k^2$ | Faster (no $\log$); slightly favors isolating the most frequent class first |
| **Classification** | **Entropy** | $-\sum_{k=1}^K p_k \log_2 p_k$ | Agrees with Gini on `>95%` of splits; slightly favors balanced splits |
| **Regression** | **MSE / Variance Reduction** | $\frac{1}{n}\sum_{i \in t} (y_i - \bar{y}_t)^2$ | Predicts leaf mean $\bar{y}_t$; sensitive to extreme target outliers (use `absolute_error` for median leaves) |

Finding the exact globally optimal tree is NP-complete, so CART performs **greedy top-down binary splitting**, sorting each continuous feature once ($O(d \cdot n \log n)$ per level, or $O(n \cdot d \cdot \text{depth})$ with pre-sorting/histograms).

### Pre-Pruning vs. Cost-Complexity Post-Pruning (`ccp_alpha`)

To prevent memorizing training noise, trees restrict growth via two complementary strategies:
- **Pre-pruning (early stopping):** `max_depth`, `min_samples_split`, `min_samples_leaf`, `max_leaf_nodes`. Fast, **but suffers from the horizon effect**: a seemingly weak first split (`Gain ~ 0` on XOR-like features) might unlock a powerful second split, yet pre-pruning stops before seeing it.
- **Post-pruning (Minimal Cost-Complexity Pruning):** Grow a full (or deep) tree $T_0$ first so synergistic splits are discovered, then prune weak subtrees bottom-up by minimizing:
  $$R_\alpha(T) = R(T) + \alpha |T|$$
  where $R(T)$ is total leaf impurity (weighted misclassification/MSE), $|T|$ is the number of leaves, and $\alpha \ge 0$ (`ccp_alpha` in `scikit-learn`) is the per-leaf complexity penalty. A subtree $T_t$ rooted at internal node $t$ collapses into a single leaf once $\alpha \ge \alpha_{\text{eff}}(t) = \frac{R(t) - R(T_t)}{|T_t| - 1}$. Select optimal `ccp_alpha` via cross-validation (`cost_complexity_pruning_path`).

### Structural Limitations, Missing Values, and Importance Biases

1. **Axis-aligned staircase boundaries:** A simple diagonal rule $x_1 + x_2 > 1$ requires dozens of orthogonal stair-step splits in a tree, wasting sample complexity—unless you engineer $x_1 + x_2$ directly or use a linear model.
2. **Zero extrapolation:** Every leaf predicts a constant bounded inside $[\min(y_{\text{train}}), \max(y_{\text{train}})]$. A tree trained on `2020–2024` rising housing prices cannot extrapolate upward in `2025` without detrending or linear leaf models.
3. **Missing values:** Classic CART uses **surrogate splits** (storing backup split rules on correlated features when the primary split feature is `NaN`). Modern `HistGradientBoostingClassifier`, XGBoost, and LightGBM instead learn the optimal **default branch direction** (`left` or `right`) for `NaN` at every split node during training.
4. **Feature importance bias:** Training MDI (`feature_importances_`) systematically inflates high-cardinality continuous features and ID-like columns because they have up to $n-1$ split candidates per node. Always audit with held-out Permutation Importance or TreeSHAP.

## 3. Worked Numerical / Trace Example

### Part A — Gini & Entropy Split Gain

Consider a root node of $n = 10$ customers: **`6` churn (`+`) and `4` stay (`-`)**.
- Root Gini: $G(\text{root}) = 1 - (0.6^2 + 0.4^2) = 1 - (0.36 + 0.16) = \mathbf{0.480}$.
- Root Entropy: $H(\text{root}) = -(0.6 \log_2 0.6 + 0.4 \log_2 0.4) = -(-0.4422 - 0.5288) = \mathbf{0.9710}$.

Candidate split on `monthly_spend < 50`:
- **Left (`spend < 50`, $n_L = 6$):** `5` churn, `1` stay ($p_+ = 5/6, p_- = 1/6$).
  - $G(L) = 1 - \left(\frac{25}{36} + \frac{1}{36}\right) = \frac{10}{36} = \mathbf{0.2778}$.
  - $H(L) = -\left(\frac{5}{6}\log_2\frac{5}{6} + \frac{1}{6}\log_2\frac{1}{6}\right) = \mathbf{0.6500}$.
- **Right (`spend >= 50`, $n_R = 4$):** `1` churn, `3` stay ($p_+ = 1/4, p_- = 3/4$).
  - $G(R) = 1 - (0.25^2 + 0.75^2) = 1 - 0.625 = \mathbf{0.3750}$.
  - $H(R) = -(0.25\log_2 0.25 + 0.75\log_2 0.75) = \mathbf{0.8113}$.

Weighted impurity reduction:
- **Gini Gain:** $0.4800 - \left(\frac{6}{10}(0.2778) + \frac{4}{10}(0.3750)\right) = 0.4800 - (0.1667 + 0.1500) = \mathbf{0.1633}$.
- **Information Gain (Entropy):** $0.9710 - \left(\frac{6}{10}(0.6500) + \frac{4}{10}(0.8113)\right) = 0.9710 - (0.3900 + 0.3245) = \mathbf{0.2565}$.

### Part B — Cost-Complexity Pruning Threshold (`ccp_alpha`)

Suppose a subtree $T_t$ rooted at internal node $t$ has $|T_t| = 3$ leaves with combined weighted impurity $R(T_t) = 0.04$, while collapsing $t$ into a single leaf gives weighted impurity $R(t) = 0.12$:
$$\alpha_{\text{eff}}(t) = \frac{R(t) - R(T_t)}{|T_t| - 1} = \frac{0.12 - 0.04}{3 - 1} = \frac{0.08}{2} = \mathbf{0.04}$$
For any `ccp_alpha < 0.04`, keeping the 3-leaf subtree wins ($0.04 + 3\alpha < 0.12 + \alpha$); as soon as `ccp_alpha >= 0.04`, the penalty of `2` extra leaves outweighs the `0.08` impurity improvement and the subtree collapses cleanly into one leaf.

## 4. Minimal Production / Reference Pattern

```python
from __future__ import annotations

import numpy as np
from sklearn.datasets import make_classification
from sklearn.model_selection import StratifiedKFold, cross_val_score, train_test_split
from sklearn.tree import DecisionTreeClassifier


def select_best_pruned_tree(X: np.ndarray, y: np.ndarray) -> dict[str, float]:
    """Tune cost-complexity pruning alpha (ccp_alpha) via cross-validation."""
    X_tr, X_test, y_tr, y_test = train_test_split(
        X, y, test_size=0.25, stratify=y, random_state=42
    )
    unpruned = DecisionTreeClassifier(random_state=42)
    path = unpruned.cost_complexity_pruning_path(X_tr, y_tr)
    # Subsample candidate alphas for fast CV selection (skip trivial max alpha)
    alphas = np.unique(np.round(path.ccp_alphas[:-1], 5))
    if len(alphas) > 12:
        alphas = alphas[np.linspace(0, len(alphas) - 1, 12, dtype=int)]

    cv = StratifiedKFold(n_splits=5, shuffle=True, random_state=42)
    best_alpha = 0.0
    best_cv_auc = -1.0
    for alpha in alphas:
        clf = DecisionTreeClassifier(ccp_alpha=float(alpha), random_state=42)
        auc = float(cross_val_score(clf, X_tr, y_tr, cv=cv, scoring="roc_auc").mean())
        if auc > best_cv_auc:
            best_cv_auc = auc
            best_alpha = float(alpha)

    final_tree = DecisionTreeClassifier(ccp_alpha=best_alpha, random_state=42).fit(X_tr, y_tr)
    unpruned.fit(X_tr, y_tr)
    return {
        "best_ccp_alpha": round(best_alpha, 5),
        "best_cv_auc": round(best_cv_auc, 4),
        "unpruned_leaves": int(unpruned.get_n_leaves()),
        "pruned_leaves": int(final_tree.get_n_leaves()),
        "test_acc_unpruned": round(float(unpruned.score(X_test, y_test)), 4),
        "test_acc_pruned": round(float(final_tree.score(X_test, y_test)), 4),
    }


if __name__ == "__main__":
    X_syn, y_syn = make_classification(
        n_samples=600, n_features=14, n_informative=4, flip_y=0.1, random_state=42
    )
    print(select_best_pruned_tree(X_syn, y_syn))
```

## 5. Failure Modes, Tradeoffs & Reality

| Failure Mode | Symptom | Root Cause | Fix |
|---|---|---|---|
| **Unpruned memorization** | `100%` train accuracy, `70%` validation accuracy | Tree splits down to `1` sample per leaf | Set `min_samples_leaf`, `max_depth`, or tune `ccp_alpha` |
| **Extreme instability (high variance)** | Adding/dropping 5 rows changes root feature and predictions | Greedy single-feature splits react sharply to tied top gains | Bagging / Random Forest (see [Ensemble Methods](04-ensemble-methods.md)) |
| **Diagonal boundary inefficiency** | Deep staircase tree underperforms Logistic Regression on `x1 + x2 > 0` | Splits are strictly axis-aligned ($x_j \le t$) | Engineer linear/ratio features or compare against linear/oblique models |
| **Horizon effect in pre-pruning** | Shallow tree misses XOR interaction `x1 * x2` | `min_impurity_decrease` stops before second synergistic split | Grow deeper and prune bottom-up with `ccp_alpha` |
| **Extrapolation failure** | Time/price forecasts hit a flat ceiling outside training range | Leaves output constant training means | Detrend target or use linear-leaf / hybrid trend + tree models |

**What breaks first in practice:** **Single-tree variance and silent extrapolation cliffs.** A standalone decision tree is wonderful for a `depth <= 4` regulatory rule audit, but almost never ships solo for predictive accuracy—small shifts in training data produce completely different splits, and out-of-range numeric inputs clamp permanently to the outermost leaf mean.

## 6. Interview Angles

### [Easy] Compare Gini Impurity and Entropy as splitting criteria. Does choosing one over the other dramatically change your model?
- **Answer:** Both measure node impurity (`0` when pure, maximal at uniform class mix): Gini is $1 - \sum p_k^2$ and Entropy is $-\sum p_k \log_2 p_k$. Both agree on optimal splits more than `95%` of the time; Gini is the `scikit-learn` default simply because it avoids computing logarithms at every candidate threshold. Controlling `max_depth`, `min_samples_leaf`, and `ccp_alpha` matters far more than Gini vs. Entropy.
- **Cross-questions to expect:**
  - *What criterion does a regression tree use?* → MSE (variance reduction) by default, predicting the leaf sample mean; or MAE (`absolute_error`), predicting the leaf median when target outliers shouldn't dominate.
  - *Do trees require standardization or log transforms on features?* → No; splits depend only on rank order within each feature, so monotonic feature transforms leave splits unchanged (though log-transforming a skewed *regression target* $y$ still changes MSE!).
- **Trap:** Confusing the **splitting criterion** (Gini/Entropy—*which* split to pick) with the **stopping criterion** (`max_depth`/`min_samples_leaf`—*when* to stop splitting).

### [Medium] Why is post-pruning (`ccp_alpha`) theoretically better than greedy pre-pruning (`max_depth`), and how does it work?
- **Answer:** Pre-pruning suffers from the **horizon effect**: if a root split yields zero immediate impurity reduction (e.g., an XOR pattern where splitting on $x_1$ alone still leaves `50/50` labels in both children until a second split on $x_2$), pre-pruning with an aggressive `min_impurity_decrease` halts prematurely. Minimal Cost-Complexity Post-Pruning grows the deep tree first, then collapses weak subtrees bottom-up by minimizing $R_\alpha(T) = R(T) + \alpha |T|$, pruning any subtree $T_t$ whose impurity gain per added leaf $\frac{R(t) - R(T_t)}{|T_t| - 1}$ falls below $\alpha$.
- **Cross-questions to expect:**
  - *How do you pick `ccp_alpha` without overfitting the test set?* → Extract candidate thresholds via `cost_complexity_pruning_path` on the training set and pick the `ccp_alpha` maximizing cross-validation score.
  - *How do decision trees handle missing values without imputation?* → Classical CART computes **surrogate splits** on correlated backup columns; modern GBDTs (XGBoost/LightGBM/`HistGradientBoosting`) learn a default left/right branch direction for `NaN` during training.
- **Trap:** Assuming setting `max_depth=5` guarantees a tree cannot overfit—a depth-5 binary tree can still have $2^5 = 32$ leaves, some containing only 1–2 noisy points unless `min_samples_leaf` or `ccp_alpha` constrains leaf support.

### [Hard] Explain why a decision tree beats an MLP on axis-aligned tabular rules yet struggles to learn $y = x_1 + x_2$, and why it fails on time-series trend extrapolation.
- **Answer:** A tree partitions $\mathbb{R}^d$ into hyper-rectangles parallel to coordinate axes. Sharp threshold rules (`income < 40k AND delinquencies >= 2`) match that inductive bias in two splits, whereas smooth MLPs spend many parameters approximating step functions. Conversely, a smooth diagonal sum $y = x_1 + x_2$ cuts diagonally across coordinate axes; approximating it with axis-aligned constants requires an exponential staircase of splits in $d$ dimensions. Similarly, because every leaf outputs a constant weighted average of training targets falling in that box, any test point beyond `[min(x_train), max(x_train)]` drops into the outermost box and predicts a flat constant—making standalone trees unable to extrapolate upward trends.
- **Cross-questions to expect:**
  - *How do you cure the diagonal-split problem while keeping tree ensembles?* → Engineer key domain sums/ratios/differences (`x1 + x2`, `debt / income`) explicitly, or use a linear model / residual stacking.
  - *How do you cure tree extrapolation limits on trending time series?* → Predict first differences $\Delta y_t$, detrend linearly first and fit trees on residuals, or switch to linear-leaf trees (Model Trees).
- **Trap:** Training an un-detrended tree/XGBoost regressor on 3 years of growing demand and expecting it to forecast next quarter's all-time-high sales volume.

## 7. Takeaways & Connections

- **Trees are greedy, scale-invariant rule learners:** Great for mixed tabular features and nonlinear thresholds, weak on smooth diagonal boundaries and out-of-range extrapolation.
- **Prune to control variance:** Tune `min_samples_leaf` and cost-complexity `ccp_alpha` via CV; beware of pre-pruning stopping early on XOR-like interactions.
- **Never trust raw training MDI importance:** Audit with held-out Permutation Importance or TreeSHAP.
- **Next:** [Ensemble Methods](04-ensemble-methods.md) shows how bagging (Random Forests) cures single-tree variance and gradient boosting (XGBoost/LightGBM/CatBoost) cures shallow-tree bias.
- **Related:** [Feature Selection](../02-data/05-feature-selection.md) contrasts MDI bias against permutation importance; [When Classical ML Wins](07-when-classical-ml-wins.md) explores tabular inductive bias and depth-bounded simulatability.
