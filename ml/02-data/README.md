---
module: "02 — Data"
topic: "Overview"
subtopic: "From Raw Arrays and SQL Tables to Leakage-Free Model-Ready Matrices"
prerequisites:
  - "../01-math-foundations/README.md"
difficulty: "beginner"
tags:
  - "data"
  - "eda"
  - "feature-engineering"
  - "sql"
  - "imbalanced-data"
  - "data-engineering"
status: "unread"
---
# 02 — Data

Everything between raw event logs/tables and a model-ready feature matrix. In interviews and production systems alike, accuracy is won or lost here: fitting a scaler before splitting, ignoring MNAR missingness, aggregating across an uncollapsed one-to-many join, or leaking 6 hours of future events via a batch snapshot will break any downstream model regardless of architecture.

```mermaid
flowchart LR
    T["01. Python & Tooling"] --> EDA["02. EDA, Cleaning & Pipelines"]
    SQL["04. SQL Extraction & Windows"] --> EDA
    EDA --> FE["03. Feature Engineering & Leakage"]
    FE --> FS["05. Feature Selection"]
    FE --> IMB["06. Imbalanced Data"]
    FS --> DE["07. Data Engineering Parity"]
    IMB --> DE
```

## Module Lessons

| Lesson | Core Focus | Key Invariants & Takeaways |
|---|---|---|
| [01 — Python & Data Tooling](01-python-data-tooling.md) | NumPy, Pandas, Polars/Arrow, SciPy Sparse | Strides/views vs copies, broadcasting alignment, `float32`/`category`/CSR memory savings, lazy pushdown |
| [02 — EDA, Cleaning & Preprocessing](02-eda-cleaning-and-preprocessing.md) | EDA, Missingness, Outliers, Scaling, `ColumnTransformer` | MCAR/MAR/MNAR indicators, winsorizing signal extremes, fold-isolated scaling & encoding |
| [03 — Feature Engineering & Leakage](03-feature-engineering-and-leakage.md) | Domain Ratios, Lags, Cyclical, OOF Target Encoding, Leakage | `shift(1)` causal lags, `(sin, cos)` cycles, OOF Bayesian smoothing, full leakage taxonomy |
| [04 — SQL for Interviews](04-sql-for-interviews.md) | Joins, Window Functions, CTEs, Cohorts, Optimization | Execution order, fan-out prevention, `DENSE_RANK` vs `RANK`, gaps-and-islands, sargable indexes |
| [05 — Feature Selection](05-feature-selection.md) | Filter, Wrapper (RFE/SFS), Embedded (Lasso/ElasticNet/SHAP) | In-fold selection, MDI cardinality bias vs held-out permutation importance, correlated-twin masking |
| [06 — Imbalanced Data](06-imbalanced-data.md) | PR-AUC, MCC, SMOTE/ADASYN, Cost Weights, Focal Loss | Keep val/test untouched, `imblearn` Pipeline isolation, log-odds prior correction, cost thresholds |
| [07 — Data Engineering for ML](07-data-engineering.md) | Point-in-Time Joins, Train-Serve Parity, Idempotence | `event_ts <= label_ts`, SCD Type 2 history, bounded lateness, feature store buy-vs-skip |

## Next Module

Once your feature matrix is leakage-free and balanced, proceed to [03 — Classical Machine Learning](../03-classical-ml/README.md).
