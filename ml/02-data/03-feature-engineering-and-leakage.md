---
module: "02 — Data"
topic: "Feature Engineering & Leakage"
subtopic: "Out-of-Fold Target Encoding, Temporal/Lag/Rolling Features, Cyclical & Ratio Encodings, Hashing, and Leakage Taxonomy"
prerequisites:
  - "02-eda-cleaning-and-preprocessing.md"
difficulty: "intermediate"
tags:
  - "feature-engineering"
  - "target-encoding"
  - "data-leakage"
  - "time-series-features"
  - "feature-hashing"
status: "unread"
---
# Feature Engineering & Leakage

```mermaid
flowchart LR
    RAW["Raw Events + Entities"] --> SPLIT["Time / Group / Stratified Split"]
    SPLIT --> FE["Causal Feature Engineering"]
    FE -->|"Numeric"| RAT["Ratios, Interactions, Cyclical sin/cos"]
    FE -->|"Temporal"| LAG["Strictly Past Lags & Rolling Windows (shift(1))"]
    FE -->|"High-Card Categorical"| TE["Out-of-Fold Smoothed Target Encoding / Hashing"]
    RAT --> CHECK{"Zero Future / Target / Group Leak?"}
    LAG --> CHECK
    TE --> CHECK
    CHECK -->|"Yes"| TRAIN["Leakage-Free Model Fit"]
```

## 1. The Problem & Intuition

Raw columns rarely match the geometry a model needs. A linear classifier given `amount` and `account_balance` cannot learn that spending `95%` of your balance in one transaction signals fraud, because additive weights cannot multiply or divide two columns. Similarly, a raw Unix timestamp integer tells a gradient-boosted tree almost nothing about `3:00 AM` circadian behavior, and one-hot encoding `50,000` merchant IDs blows up memory and fragments splits across sparse indicator columns.

Feature engineering translates domain structure into compact numeric signals—**but it is also where the most catastrophic ML bug enters pipelines: data leakage**. Any feature that accidentally incorporates future timestamps, post-outcome events, or in-fold target labels produces an offline model with `0.98` AUC that collapses to random guessing the afternoon it ships.

## 2. First-Principles Mechanics

### Domain Ratios, Crosses, and Spatial / Cyclical Features

- **Ratio and interaction features:** Ratios (`amount / balance`, `clicks / impressions`, `debt / income`) normalize scale differences and encode multiplicative interactions directly so linear models learn them in one weight and trees capture them in a single split instead of a staircase of nested thresholds. Guard denominators with `np.maximum(denom, eps)` or a small smoothing constant.
- **Polynomial & feature crosses:** For linear/logistic models that cannot learn nonlinear boundaries, explicit crosses (`is_late_night * amount`, binned `age x region`) provide nonlinear expressiveness while retaining coefficient interpretability.
- **Cyclical temporal encoding:** Encoding `hour` (`0..23`) or `day_of_week` (`0..6`) as raw integers implies `23` and `0` are maximally far apart (`|23 - 0| = 23` instead of `1` hour). Projecting onto the unit circle preserves wrap-around continuity:
  $$\sin\!\left(\frac{2\pi \cdot t}{P}\right), \quad \cos\!\left(\frac{2\pi \cdot t}{P}\right)$$
  where $P = 24$ for hour or $P = 7$ for day of week. Use both `sin` and `cos` together—a single trig component maps two distinct times (e.g., `06:00` and `18:00` for `cos`) to the same number.
- **Spatial / geo features:** Raw `(lat, lon)` coordinates perform poorly in linear models and require deep trees to carve out circles. Engineer **Haversine distance** to hubs/centroids, bearing angle, or hierarchical spatial bins (Geohash / H3 hex indexes encoded via frequency or OOF target statistics).

### Temporal Lag and Rolling Window Features

For sequential or event data (demand forecasting, churn, fraud velocity), a model predicts at decision timestamp $t$:
- **Lags (`shift(k)`):** Value at $t - 1, t - 7, t - 30$. Always shift *before* rolling if predicting step $t$ from strictly prior history: `series.shift(1).rolling(window=7).mean()`.
- **Velocity / EWMA:** Exponentially weighted moving averages and ratios like `spend_last_1h / (spend_last_30d_hourly_avg + 1e-3)` detect sudden behavioral spikes cleanly.
- **Causal boundary rule:** Never compute centered rolling windows (`center=True`), global group averages across all dates, or unshifted rolling aggregations that include the label window itself.

### High-Cardinality Categoricals: Target Encoding, Frequency, and Hashing

When cardinality $K$ reaches $10^3$–$10^6$ (zip codes, user IDs, SKUs), one-hot encoding creates severe sparsity and curse-of-dimensionality issues:

| Strategy | Formula / Mechanism | Pros | Cons / Guardrails |
|---|---|---|---|
| **Frequency Encoding** | Replace $c$ with training count $n_c$ or fraction $n_c / N$ | Zero target leakage risk; fast; preserves popularity | Collides distinct categories that happen to share the same count |
| **Feature Hashing** | $h(c) \bmod B$ (signed hash trick into $B$ buckets) | Fixed memory $O(B)$, stateless, handles unseen categories natively | Hash collisions blur rare categories; cannot invert weights easily |
| **Smoothed OOF Target Encoding** | $\hat{\mu}_c = \frac{n_c \bar{y}_c + m \bar{y}_{\text{global}}}{n_c + m}$ computed out-of-fold | Compresses $K$ levels into 1 dense predictive feature | **Catastrophic target leakage** if computed in-fold or without smoothing $m$ |

**Why Bayesian/additive smoothing ($m$) and Out-of-Fold (OOF) computation are mandatory:**
1. If category `"zip_99999"` appears once with $y = 1$, naive target encoding maps it to `1.0`—the tree splits on `enc == 1.0` and achieves zero training error on singletons while memorizing noise. Smoothing shrinks rare categories toward the global prior $\bar{y}_{\text{global}}$ weighted by smoothing strength $m$ (`TargetEncoder` in `scikit-learn >= 1.3` sets `smooth="auto"` via empirical Bayes, and runs OOF internally via `cv=5`).
2. Even with smoothing, computing $\bar{y}_c$ using row $i$'s own label lets the feature encode $y_i$ directly. Training rows must be encoded using **only the other $K-1$ folds** (`OOF`), while validation/test rows receive encodings fit on the entire training split. Unseen categories at inference default to $\bar{y}_{\text{global}}$.

### Data Leakage Taxonomy & Validation Alignment

| Leakage Type | Root Mechanism | Concrete Example | Structural Prevention |
|---|---|---|---|
| **Target / Post-Outcome** | Feature is caused by or populated after the label | `ticket_resolution_time` or `account_closed_flag` predicting churn | Audit timestamp of every column: must exist strictly *before* prediction trigger $t$ |
| **In-Fold Target Encoding** | Row's own $y_i$ used to compute its categorical mean | `df.groupby("city")["y"].transform("mean")` before splitting | Use `sklearn.preprocessing.TargetEncoder(cv=5)` inside `Pipeline` |
| **Temporal Leakage** | Future rows used in scaling, lag stats, or random CV folds | Random K-Fold on daily sales or `rolling()` including $t+1$ | Use `TimeSeriesSplit(gap=...)` and shift all aggregations by $\ge 1$ step |
| **Group / Entity Leakage** | Same user/patient/device appears in both train and validation | Multiple medical visits per `patient_id` split randomly | Use `GroupKFold` / `StratifiedGroupKFold` keyed on `patient_id` |
| **Duplicate / Near-Duplicate** | Exact or augmented copies span train/test boundary | Resampled or repeated telemetry rows before split | Deduplicate on entity/hash *before* splitting |

## 3. Worked Numerical / Trace Example

Suppose we predict loan default ($y \in \{0, 1\}$) using a high-cardinality `city` column on a 6-row training set split into 2 folds (Fold A: rows 1–3, Fold B: rows 4–6):

| Row | Fold | `city` | $y$ |
|---|---|---|---|
| 1 | A | `"BLR"` | 0 |
| 2 | A | `"BLR"` | 0 |
| 3 | A | `"GOA"` | 1 |
| 4 | B | `"BLR"` | 1 |
| 5 | B | `"BLR"` | 0 |
| 6 | B | `"MUM"` | 0 |

Global mean across all 6 rows is $\bar{y}_{\text{global}} = \frac{0+0+1+1+0+0}{6} = \frac{2}{6} = 0.333$. Let smoothing $m = 2.0$.

1. **Naive (Leaked) Encoding on Full Train:**
   - Row 3 (`"GOA"`, $n=1, \sum y = 1$): $\hat{\mu}_{\text{GOA}} = \frac{1(1) + 2(0.333)}{1 + 2} = \frac{1.667}{3} = 0.556$.
   - Row 6 (`"MUM"`, $n=1, \sum y = 0$): $\hat{\mu}_{\text{MUM}} = \frac{1(0) + 2(0.333)}{1 + 2} = 0.222$.
   - Notice: every singleton row with $y=1$ gets `0.556` and every singleton with $y=0$ gets `0.222`! The model learns a trivial rule `enc > 0.4 -> predict 1` that achieves 100% accuracy on rare training cities and **fails completely on unseen test cities**.

2. **Out-of-Fold (OOF) Smoothed Encoding:**
   - **Encoding Fold A using Fold B only** (Fold B rows: `4(BLR,1), 5(BLR,0), 6(MUM,0)`; Fold B global prior $\bar{y}_B = \frac{1}{3} = 0.333$):
     - Row 1 & 2 (`"BLR"`): in Fold B, `"BLR"` appears $n_c = 2$ times with 1 positive ($\bar{y}_c = 0.50$).
       $$\hat{\mu}_{\text{BLR}}^{(A)} = \frac{2(0.50) + 2(0.333)}{2 + 2} = \frac{1.667}{4} = 0.417$$
     - Row 3 (`"GOA"`): appears $n_c = 0$ times in Fold B! Shrinks cleanly to Fold B's prior:
       $$\hat{\mu}_{\text{GOA}}^{(A)} = \frac{0 + 2(0.333)}{0 + 2} = 0.333$$
   - **Encoding Fold B using Fold A only** (Fold A rows: `1(BLR,0), 2(BLR,0), 3(GOA,1)`; Fold A global prior $\bar{y}_A = \frac{1}{3} = 0.333$):
     - Row 4 & 5 (`"BLR"`): in Fold A, $n_c = 2$, 0 positives ($\bar{y}_c = 0.0$).
       $$\hat{\mu}_{\text{BLR}}^{(B)} = \frac{2(0.0) + 2(0.333)}{2 + 2} = \frac{0.667}{4} = 0.167$$
     - Row 6 (`"MUM"`): $n_c = 0$ in Fold A $\implies \hat{\mu}_{\text{MUM}}^{(B)} = 0.333$.

Row 3 (`"GOA"`) and Row 6 (`"MUM"`) both receive the uninformative prior `0.333` during training—eliminating singleton label memorization—while `"BLR"` still reflects out-of-fold category risk without seeing its own row's label.

## 4. Minimal Production / Reference Pattern

```python
from __future__ import annotations

import numpy as np
import pandas as pd
from sklearn.compose import ColumnTransformer
from sklearn.ensemble import HistGradientBoostingClassifier
from sklearn.feature_extraction import FeatureHasher
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import TargetEncoder


def add_causal_features(df: pd.DataFrame) -> pd.DataFrame:
    """Create cyclical time, ratio, and strictly causal rolling features per user."""
    out = df.sort_values(["user_id", "ts"]).copy()
    hour = out["ts"].dt.hour.to_numpy(dtype=np.float32)
    out["hour_sin"] = np.sin(2.0 * np.pi * hour / 24.0)
    out["hour_cos"] = np.cos(2.0 * np.pi * hour / 24.0)
    out["amt_to_bal_ratio"] = out["amount"] / np.maximum(out["balance"], 1.0)
    # Shift by 1 so the current transaction never leaks into its own rolling baseline
    out["prev_3txn_mean_amt"] = (
        out.groupby("user_id")["amount"]
        .transform(lambda s: s.shift(1).rolling(window=3, min_periods=1).mean())
        .fillna(0.0)
    )
    return out


def build_feature_pipeline(
    num_cols: list[str],
    high_card_cols: list[str],
) -> Pipeline:
    """Leakage-free pipeline using sklearn's built-in OOF smoothed TargetEncoder."""
    pre = ColumnTransformer(
        transformers=[
            ("num", "passthrough", num_cols),
            ("te", TargetEncoder(cv=5, smooth="auto", random_state=42), high_card_cols),
        ]
    )
    return Pipeline(
        steps=[
            ("features", pre),
            ("clf", HistGradientBoostingClassifier(max_depth=4, random_state=42)),
        ]
    )


def hash_sparse_tags(records: list[list[str]], n_features: int = 16) -> np.ndarray:
    """Stateless feature hashing for ultra-high-cardinality string lists."""
    hasher = FeatureHasher(n_features=n_features, input_type="string")
    return hasher.transform(records).toarray()


if __name__ == "__main__":
    raw = pd.DataFrame(
        {
            "user_id": [1, 1, 1, 2, 2, 2],
            "ts": pd.date_range("2025-01-01", periods=6, freq="6h"),
            "amount": [20.0, 25.0, 900.0, 10.0, 12.0, 15.0],
            "balance": [1000.0, 980.0, 955.0, 500.0, 490.0, 478.0],
            "merchant": ["A", "A", "B", "A", "C", "B"],
            "is_fraud": [0, 0, 1, 0, 0, 0],
        }
    )
    feat_df = add_causal_features(raw)
    pipe = build_feature_pipeline(
        ["hour_sin", "hour_cos", "amt_to_bal_ratio", "prev_3txn_mean_amt"],
        ["merchant"],
    )
    pipe.fit(feat_df, feat_df["is_fraud"])
    print("Pred probs:", np.round(pipe.predict_proba(feat_df)[:, 1], 3))
    print("Hashed shape:", hash_sparse_tags([["coffee", "pos"], ["wire", "intl"]]).shape)
```

## 5. Failure Modes, Tradeoffs & Reality

| Failure Mode | Symptom | Root Cause | Fix |
|---|---|---|---|
| **In-fold target encoding** | Train/CV AUC `0.99`, test AUC `0.62` | Category mean computed using row's own target | Use OOF `TargetEncoder(cv=5)` + smoothing $m$ |
| **Unshifted rolling window** | Model predicts spikes perfectly offline, misses online | `.rolling()` included current label row $t$ | Always chain `.shift(1).rolling(...)` |
| **Single trig encoding (`sin` only)** | Model confuses `06:00` and `18:00` or `00:00` and `12:00` | Periodic wave is non-injective on one axis | Always pass `(sin, cos)` pair for each cycle |
| **Random CV on grouped rows** | Validation score far exceeds production on new users | User/patient ID appears in both train and validation | Split with `GroupKFold` / `StratifiedGroupKFold` |
| **Warehouse vs. Redis definition drift** | Online feature distribution diverges from offline training | Offline SQL computes exact 30-day window; Redis updates every 6h | Define one causal lag spec (see [Data Engineering](07-data-engineering.md)) |

**What breaks first in practice:** **Post-outcome proxy leakage**—a column populated *because* the event happened (e.g., `refund_issued_flag`, `last_support_close_ts`, or `collection_agency_assigned`) lands in the feature table with a `0.95` correlation to churn or default. Before celebrating any high-performing baseline, inspect top feature importances and verify the exact production write timestamp of the top 10 columns.

## 6. Interview Angles

### [Easy] Why do we encode cyclical time features (like hour of day) with both `sin` and `cos` rather than a single integer `0..23` or just `sin`?
- **Answer:** An integer treats `23` and `0` as maximally separated (`23` units apart instead of `1` hour), forcing linear models to fail across midnight and requiring extra tree splits. Mapping $t$ onto $(\sin(2\pi t/P), \cos(2\pi t/P))$ places `23:00` right next to `00:00` on the unit circle. Both `sin` and `cos` are required because any single component is two-to-one (e.g., $\sin(2\pi \cdot 3/24) = \sin(2\pi \cdot 9/24)$), whereas the pair uniquely identifies every point on the cycle.
- **Cross-questions to expect:**
  - *Do gradient-boosted trees need `sin`/`cos` as badly as linear models?* → Less so for isolated thresholds, because trees can split `hour >= 22 OR hour <= 4` in two cuts—though `sin`/`cos` still helps smooth periodic trends in linear/MLP models and reduces split count.
  - *What if you have multiple periodicities (hour of day + day of week)?* → Add separate `(sin, cos)` pairs for each period ($P=24$ and $P=7$).
- **Trap:** Dropping `cos` to "save one column"—that silently collapses distinct times of day onto identical feature values.

### [Medium] How does smoothed out-of-fold target encoding work, and why does naive target encoding collapse in production?
- **Answer:** Naive target encoding replaces category $c$ with its global sample mean $\bar{y}_c$ computed over the entire training set. Two errors occur simultaneously: (1) row $i$'s own label contributes to its encoded feature (direct target leakage), and (2) rare categories with $n_c = 1$ or $2$ collapse to `0.0` or `1.0`, letting the model memorize rare-category labels. Out-of-fold target encoding computes fold $k$'s encodings strictly from the other $K-1$ folds and shrinks estimates toward the global mean via $\hat{\mu}_c = \frac{n_c \bar{y}_c + m \bar{y}_{\text{global}}}{n_c + m}$.
- **Cross-questions to expect:**
  - *What value do you assign to an unseen category at inference time?* → The training global prior $\bar{y}_{\text{global}}$.
  - *How does CatBoost solve this without manual K-fold encoding?* → CatBoost applies **ordered target statistics** over random permutations of the training data, computing each row's encoding strictly from rows preceding it in the permutation.
- **Trap:** Computing OOF target encoding on `X_train` *before* passing it into `cross_val_score`—the outer CV validation fold would still use encodings computed with its own labels! Put `TargetEncoder` inside the `Pipeline` so each CV fold fits it cleanly.

### [Hard] Your churn model jumps from `0.81` to `0.96` ROC-AUC after adding 15 user-history features, then degrades back to `0.79` in production shadow mode. Walk through a systematic audit to find the root cause.
- **Answer:** A sharp offline-only jump followed by shadow collapse indicates **leakage** or **train-serve skew** in the 15 new features. Audit in four ordered checks: (1) **Importance & correlation audit:** rank the 15 new features by permutation importance/SHAP; isolate whichever feature drives the jump; (2) **Point-in-time causality check:** verify whether the winning feature's SQL join uses `event_ts <= label_ts` or relies on an `updated_at` timestamp overwritten *after* churn; (3) **Leakage via aggregation/CV boundary:** verify rolling windows use `shift(1)` and no group-level target stats or user IDs span train/validation (`GroupKFold`); (4) **Shadow parity diff:** log exact feature vectors emitted in production shadow mode vs. offline training rows for the same `user_id, ts` pairs to expose missing-cache lag or batch-vs-stream skew.
- **Cross-questions to expect:**
  - *Why check permutation importance on a time-split validation set rather than MDI on train?* → MDI can highlight high-cardinality noise, whereas evaluating feature drop on a strict future holdout immediately exposes features that correlate spuriously or rely on leaked future windows.
  - *How do you handle a legitimate feature that has a 2-hour warehouse ETL lag in production?* → Either upgrade the online path to streaming or align training joins to `event_ts <= label_ts - 2h` so training matches serving staleness.
- **Trap:** Retraining with heavier regularization (`reg_lambda`, smaller `max_depth`) to "fix" a `0.96 -> 0.79` gap—regularization cannot cure a leaked or skewed feature.

## 7. Takeaways & Connections

- **Engineer domain geometry explicitly:** Ratios normalize scale, `(sin, cos)` repairs periodic wrap-around, and strictly causal `shift(1)` lags capture temporal velocity.
- **Tame high cardinality safely:** Prefer frequency encoding or feature hashing when zero leakage risk/statelessness matters, and OOF Bayesian-smoothed target encoding inside a `Pipeline` when target signal is strong.
- **Treat `0.98` AUC jumps with suspicion:** Verify event-time causality, fold isolation (`GroupKFold` / `TimeSeriesSplit`), and train-serve parity before trusting any new feature.
- **Next:** [SQL for Interviews](04-sql-for-interviews.md) teaches how to express joins, windows, and causal point-in-time aggregations accurately at the warehouse layer.
- **Related:** [Feature Selection](05-feature-selection.md) prunes noisy engineered features; [Data Engineering for ML](07-data-engineering.md) enforces point-in-time contracts and train-serve parity in production.
