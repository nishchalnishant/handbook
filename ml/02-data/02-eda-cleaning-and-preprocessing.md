---
module: "02 — Data"
topic: "EDA, Cleaning & Preprocessing"
subtopic: "Iterative EDA, MCAR/MAR/MNAR Missingness, Outliers & Winsorization, Scaling, and ColumnTransformer Pipelines"
prerequisites:
  - "01-python-data-tooling.md"
difficulty: "beginner"
tags:
  - "eda"
  - "missing-data"
  - "outliers"
  - "scaling"
  - "pipelines"
  - "columntransformer"
status: "unread"
---
# EDA, Cleaning & Preprocessing

```mermaid
flowchart LR
    RAW["Raw Table"] --> SPLIT["Split First (Train / Val / Test)"]
    SPLIT --> EDA["EDA on Train Only (Distributions, Missingness, Outliers)"]
    EDA --> CT["ColumnTransformer (Fit on Train Only)"]
    CT -->|"Numeric: Impute + Indicator + Scale"| MAT["Model-Ready Matrix"]
    CT -->|"Categorical: Impute + Encode (handle_unknown='ignore')"| MAT
    MAT --> MODEL["Model + Cross-Validation"]
```

## 1. The Problem & Intuition

Most production ML failures happen between the raw table and `model.fit()`, not inside the optimizer. A single `NaN` silently dropped with a biased rule, a `\$-9999` sentinel value treated as a real price, an unscaled income feature drowning out age in k-NN, or a `StandardScaler` fit before `train_test_split` will either crash serving or produce glowing validation metrics that collapse on day one in production.

Exploratory Data Analysis (EDA) and preprocessing are not two separate checklists—they form a **diagnostic loop** executed strictly on the training split:
1. **Inspect shape, types, duplicates, and target balance** so you choose the right loss and split strategy before modeling.
2. **Diagnose why values are missing and why extremes exist** before choosing imputation or clipping, because blind cleaning destroys real signal (e.g., high-value fraud transactions or informative non-responses).
3. **Encapsulate every stateful transformation** (imputers, scalers, encoders) inside a `ColumnTransformer` + `Pipeline` fit strictly inside each training fold so training and serving run the exact same contract.

## 2. First-Principles Mechanics

### The Exploratory Data Analysis (EDA) Pass

EDA answers four structural questions before you commit a model family:
- **Integrity & cardinality:** Are there exact duplicates (`df.duplicated()`), constant columns (`nunique == 1`), or ID columns masquerading as numeric features?
- **Univariate shape & skew:** Heavily right-skewed positive features (income, session duration, transaction amount) inflate squared-error gradients and break normality assumptions. `np.log1p(x)` (inverted via `np.expm1` when applied to a regression target) compresses the tail safely for $x \ge 0$; **Yeo-Johnson** handles zero and negative values.
- **Multivariate collinearity:** High pairwise feature correlation ($|r| > 0.9$) destabilizes linear/logistic regression weights (large Variance Inflation Factor) while barely affecting tree splits.
- **Target behavior:** Check class imbalance (a 99:1 split renders accuracy useless) and target outliers (extreme prices dominate MSE unless log-transformed or trained with Huber loss).

### Missingness Mechanisms: MCAR, MAR, and MNAR

Never choose an imputer without diagnosing *why* data is missing:

| Mechanism | Definition | Example | Safe Imputation Strategy |
|---|---|---|---|
| **MCAR** (Missing Completely at Random) | Missingness independent of all observed and unobserved data | Telemetry packet randomly dropped (`0.5%` rate) | Drop rows if tiny, or simple median/mode imputation |
| **MAR** (Missing At Random) | Missingness depends only on *other observed* features | Younger users skip reporting `annual_income` (`age` is observed) | Conditional / model-based imputation (`KNNImputer`, `IterativeImputer`) + indicator |
| **MNAR** (Missing Not at Random) | Missingness depends on the *unobserved missing value itself* | Very high earners or delinquent borrowers leave `income` blank | **Do not rely on imputed value alone** — always add a binary `missing_indicator` (`SimpleImputer(add_indicator=True)`) |

Mean/median imputation shrinks feature variance and attenuates correlations toward zero. Adding a binary missingness indicator lets both linear models and trees separate "value when observed" from "the fact that the user omitted it."

### Outliers: Data Errors vs. Extreme Signal

An outlier is a statistical observation far from the bulk (e.g., outside IQR fences $[Q_1 - 1.5 \cdot \text{IQR},\; Q_3 + 1.5 \cdot \text{IQR}]$ or $|z| > 3$), **not** automatically a bad row. Ask: *"Is this value physically impossible, or just rare?"*
- **Impossible / sentinel errors** (e.g., `age = -5`, `age = 200`, sensor code `-9999`): replace with `NaN` so imputation + indicator handles them cleanly.
- **Genuine extremes** (e.g., a `\$250,000` wire transfer in fraud detection): dropping these rows deletes your positive class! Instead, preserve the row and either **winsorize** (clip to training quantiles like `[p01, p99]`) or use `RobustScaler` / `log1p`.

### Feature Scaling & Algorithm Sensitivity

Scaling transforms feature magnitudes without changing rank order within a feature:

| Scaler | Formula | Sensitivity to Outliers | When to Use |
|---|---|---|---|
| **StandardScaler** | $z = \frac{x - \mu}{\sigma}$ | High ($\mu, \sigma$ explode under extremes) | Linear/Logistic Regression, SVM, PCA, Neural Nets on roughly symmetric features |
| **MinMaxScaler** | $z = \frac{x - x_{\min}}{x_{\max} - x_{\min}}$ | Very high ($x_{\max}$ squashes bulk to $[0, 0.01]$) | Known bounded ranges (e.g., pixels $[0, 255] \to [0, 1]$) |
| **RobustScaler** | $z = \frac{x - \text{median}}{\text{IQR}}$ | Low (25th/75th percentiles ignore tail extremes) | Heavy-tailed / outlier-rich numeric features |
| **No scaling** | $x$ unchanged | Invariant to monotonic feature transforms | Decision Trees, Random Forests, XGBoost, LightGBM, CatBoost |

**Why trees do not need scaling:** Every tree split searches for a threshold $x_j \le t$ maximizing impurity reduction. Since any strictly increasing transform $g(x_j)$ preserves rank order, the optimal split partitions the exact same samples. By contrast, k-NN, RBF SVMs, $L_1$/$L_2$ regularized linear models, and gradient descent depend directly on Euclidean norms or weight magnitudes—an unscaled `[0, 500000]` feature overwhelms a `[0, 1]` feature.

### Leakage-Safe `ColumnTransformer` & `Pipeline`

Fitting a scaler, imputer, or quantile clipper on the full dataset before splitting leaks validation statistics ($\mu_{\text{val}}, \sigma_{\text{val}}$) into training transforms. Wrapping heterogeneous column transforms inside a `ColumnTransformer` and chaining it with the estimator inside a `sklearn.pipeline.Pipeline` guarantees two invariants:
1. Inside `cross_val_score` or `GridSearchCV`, every preprocessor is refit *strictly* on each training fold and applied via `.transform()` to the validation fold.
2. Saving the single `Pipeline` artifact (`joblib.dump`) ships the exact fitted medians, means, scales, and category mappings alongside the model weights—eliminating train-serve preprocessing skew. Always set `OneHotEncoder(handle_unknown="ignore")` so unseen production categories map to an all-zero vector rather than raising a runtime `ValueError`.

## 3. Worked Numerical / Trace Example

Suppose a training feature `txn_amount` has 5 observations: `[10, 20, 30, 40, 1000]`, where `1000` is a legitimate large transaction. Compare `StandardScaler`, `MinMaxScaler`, and `RobustScaler`:

1. **StandardScaler:**
   - Mean: $\mu = \frac{10 + 20 + 30 + 40 + 1000}{5} = \frac{1100}{5} = 220.0$.
   - Population std: $\sigma = \sqrt{\frac{(-210)^2 + (-200)^2 + (-190)^2 + (-180)^2 + (780)^2}{5}} = \sqrt{\frac{44100 + 40000 + 36100 + 32400 + 608400}{5}} = \sqrt{152200} \approx 390.13$.
   - Scaled values: `10 -> -0.538`, `40 -> -0.461`, `1000 -> +1.999`. Notice the gap between `10` and `40` (`4x` larger!) is compressed to just `0.077` standard units because the outlier inflated $\sigma$.
2. **MinMaxScaler:**
   - Range: $1000 - 10 = 990$.
   - Scaled values: `10 -> 0.000`, `20 -> 0.010`, `30 -> 0.020`, `40 -> 0.030`, `1000 -> 1.000`. Ninety-seven percent of the $[0, 1]$ interval is empty, crushing normal variance into $[0.00, 0.03]$.
3. **RobustScaler:**
   - Median $= 30.0$. Using linear-interpolated quartiles on `[10, 20, 30, 40, 1000]`: $Q_1 = 20.0$, $Q_3 = 40.0$, so $\text{IQR} = 40.0 - 20.0 = 20.0$.
   - Scaled values: `10 -> -1.0`, `20 -> -0.5`, `30 -> 0.0`, `40 -> +0.5`, `1000 -> +48.5`. Normal values stay cleanly separated on an $O(1)$ scale, while the extreme point remains visible at `+48.5` (or can be winsorized first to a cap like `p99` fit on train).

## 4. Minimal Production / Reference Pattern

```python
from __future__ import annotations

import numpy as np
import pandas as pd
from sklearn.compose import ColumnTransformer
from sklearn.impute import SimpleImputer
from sklearn.linear_model import LogisticRegression
from sklearn.model_selection import StratifiedKFold, cross_val_score
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import OneHotEncoder, RobustScaler


def build_tabular_pipeline(
    numeric_cols: list[str],
    categorical_cols: list[str],
) -> Pipeline:
    """Build a leakage-safe preprocessing + linear classifier pipeline."""
    numeric_pipe = Pipeline(
        steps=[
            ("impute", SimpleImputer(strategy="median", add_indicator=True)),
            ("scale", RobustScaler()),
        ]
    )
    categorical_pipe = Pipeline(
        steps=[
            ("impute", SimpleImputer(strategy="constant", fill_value="__missing__")),
            ("onehot", OneHotEncoder(handle_unknown="ignore", drop="if_binary")),
        ]
    )
    preprocessor = ColumnTransformer(
        transformers=[
            ("num", numeric_pipe, numeric_cols),
            ("cat", categorical_pipe, categorical_cols),
        ],
        remainder="drop",
    )
    return Pipeline(
        steps=[
            ("preprocess", preprocessor),
            ("model", LogisticRegression(max_iter=1000, class_weight="balanced")),
        ]
    )


if __name__ == "__main__":
    df = pd.DataFrame(
        {
            "income": [45000.0, 52000.0, np.nan, 1_200_000.0, 48000.0, 61000.0],
            "age": [25, 31, 45, 52, 29, 38],
            "city": ["BLR", "DEL", "BLR", "MUM", "DEL", "BLR"],
            "default": [0, 0, 1, 0, 1, 0],
        }
    )
    X = df[["income", "age", "city"]]
    y = df["default"]
    pipe = build_tabular_pipeline(["income", "age"], ["city"])
    cv = StratifiedKFold(n_splits=2, shuffle=True, random_state=42)
    scores = cross_val_score(pipe, X, y, cv=cv, scoring="roc_auc")
    print(f"Mean CV ROC-AUC: {scores.mean():.3f}")
```

## 5. Failure Modes, Tradeoffs & Reality

| Failure Mode | Symptom | Root Cause | Fix |
|---|---|---|---|
| **Scaler fit before split** | CV score beats production significantly | `fit_transform(X)` used val/test mean & variance | Split first; put scalers/imputers inside `Pipeline` |
| **MNAR imputed without flag** | Model misses high-risk non-responders | Imputing median hides that a user refused to disclose income | Enable `SimpleImputer(add_indicator=True)` |
| **Blind IQR row deletion** | Recall on fraud / rare events collapses | Legitimate tail positives (`\$100k` transfer) deleted as outliers | Audit domain validity; winsorize or use `RobustScaler` / `log1p` |
| **Unseen category crash** | Serving throws `ValueError: Found unknown categories` | Default `OneHotEncoder(handle_unknown="error")` in production | Set `handle_unknown="ignore"` and impute missing strings explicitly |
| **Target log inverse forgotten** | Regression RMSE explodes or predictions look tiny | Model predicts $\log(1+y)$ while evaluator expects $y$ | Wrap target transforms in `TransformedTargetRegressor(func=np.log1p, inverse_func=np.expm1)` |

**What breaks first in practice:** Sentinel values (`-999`, `9999`, `"N/A"`, `1970-01-01`) disguised as valid data silently corrupt means, scalers, and linear coefficients without raising any null errors. Always inspect `min`/`max`/quantiles and top string frequencies in EDA before wiring `SimpleImputer`.

## 6. Interview Angles

### [Easy] Why do tree-based models not require feature scaling, whereas linear models, SVMs, and k-NN do?
- **Answer:** Decision trees partition data using axis-aligned thresholds ($x_j \le t$), which depend solely on the rank order of values within each feature. Any monotonic scaling preserves rank order, leaving tree splits identical. By contrast, k-NN and RBF SVMs compute Euclidean distances across features, and regularized linear models penalize weight magnitudes $\|w\|_2^2$ or $\|w\|_1$ uniformly—so a feature spanning `[0, 500000]` dominates distances and shrinks its paired coefficient artificially unless features share comparable scales.
- **Cross-questions to expect:**
  - *Does a target transform (like `log1p(y)`) change tree predictions?* → Yes! Unlike feature scaling, transforming the *target* $y$ changes the MSE/residual objective, reducing the leverage of extreme target outliers.
  - *Can scaling ever hurt a linear model?* → Yes, if a noisy binary or rare indicator column gets scaled up to unit variance (`std=0.05` amplified `20x`), giving a rare noisy flag disproportionate gradient influence under $L_2$ regularization.
- **Trap:** Saying trees are invariant to *all* transformations—they are invariant to monotonic *single-feature* transforms, not linear combinations (rotations like PCA) or target transforms.

### [Medium] Explain the difference between MCAR, MAR, and MNAR missingness, and why mean imputation can actively hurt an MNAR feature.
- **Answer:** MCAR missingness is independent of all variables; MAR depends only on *other observed* variables (so conditional imputation like `IterativeImputer` can recover the conditional expectation); MNAR depends on the *unobserved value itself* (e.g., high-income applicants or risky borrowers leaving `income` blank). Under MNAR, filling missing rows with the observed training median assigns an average value to an extreme tail subgroup, biasing the conditional distribution $P(Y \mid X)$ and destroying the signal carried by the missingness event itself. The fix is pairing imputation with a binary `is_missing` indicator column.
- **Cross-questions to expect:**
  - *If missingness is informative, why impute at all instead of leaving `NaN` for XGBoost?* → Native tree splitters like XGBoost/LightGBM learn a default branch for `NaN`, which works well for trees—but linear models, neural networks, and `StandardScaler` reject `NaN`, so `SimpleImputer(..., add_indicator=True)` keeps pipelines model-agnostic.
  - *How do you check whether missingness is MCAR vs. MAR/MNAR?* → Correlate `df[col].isna()` against other observed columns and against the target $y$ on the training split; strong correlation rules out MCAR immediately.
- **Trap:** Dropping rows with missing values without checking target correlation—if positive labels have `4x` higher missingness, `dropna()` silently biases your training prior.

### [Hard] You inherit a credit-risk pipeline with `0.94` CV ROC-AUC that drops to `0.78` in staging. You verify there is no label leakage in the raw columns. What preprocessing bugs could cause that gap?
- **Answer:** Three preprocessing leaks inflate CV without touching raw target columns: (1) fitting `StandardScaler`, `RobustScaler`, `IterativeImputer`, or quantile winsorization on the full dataset before splitting/CV so fold statistics peek at validation distributions; (2) computing duplicate/outlier removal or `SMOTE` resampling before cross-validation; or (3) using `GroupKFold`-violating random splits when multiple loan applications share the same applicant ID, letting memorized entity statistics cross the train/val boundary. Additionally, in staging, **train-serve skew** (e.g., training used `median` from an offline warehouse while serving sends sentinel `-1` for missing fields) mimics severe model degradation.
- **Cross-questions to expect:**
  - *How do you prove whether the gap is preprocessing leakage vs. train-serve skew?* → Run the exact serialized `Pipeline` on a frozen pre-split staging batch and check `ColumnTransformer` feature distributions (`KS` / `PSI`) against training outputs.
  - *Why does `TransformedTargetRegressor` matter when log-transforming skewed targets?* → Naive `np.expm1(y_pred_log)` gives the conditional *median* rather than the conditional *mean* under log-normal noise ($\mathbb{E}[e^Z] = e^{\mu + \sigma^2/2}$), systematically underpredicting total dollar volume unless bias-corrected.
- **Trap:** Blaming model hyperparameters (`max_depth` or `C`) before auditing where `.fit()` was called relative to `train_test_split` / CV fold boundaries.

## 7. Takeaways & Connections

- **Audit before transforming:** Check duplicates, sentinel codes (`-999`), missingness correlation (MCAR/MAR/MNAR), and target skew on the training split only.
- **Preserve extremes when they are signal:** Use `RobustScaler`, `log1p`, or quantile winsorization rather than deleting valid tail observations; always pair MNAR imputation with a missingness indicator.
- **Make leakage structurally impossible:** Put every stateful transform inside `ColumnTransformer` + `Pipeline` so CV and production serving execute identical code paths.
- **Next:** [Feature Engineering & Leakage](03-feature-engineering-and-leakage.md) covers crafting high-signal features (out-of-fold target encoding, lags, cyclical encodings) and auditing the full leakage taxonomy.
- **Related:** [Python & Data Tooling](01-python-data-tooling.md) provides the vectorized NumPy/Polars substrate; [Imbalanced Data](06-imbalanced-data.md) handles rare-class resampling inside pipelines.
