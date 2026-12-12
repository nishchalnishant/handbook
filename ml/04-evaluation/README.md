---
module: "04 — Evaluation"
topic: "Overview"
subtopic: "Metrics, Error Analysis, Cross-Validation, Calibration, Interpretability, A/B Testing & Causal Inference"
prerequisites: ["../01-math-foundations/README.md", "../02-data/README.md"]
difficulty: "intermediate"
tags: ["evaluation", "metrics", "cross-validation", "calibration", "shap", "ab-testing", "causal-inference"]
status: "unread"
---
# 04 — Evaluation

A model is only as trustworthy as the validation protocol, metric, and causal check used to judge it. In ML interviews and production rollouts alike, silent failures cluster here: evaluating imbalanced fraud models with ROC-AUC instead of PR-AUC, leaking future targets across random k-fold splits, trusting uncalibrated softmax probabilities for cost-thresholding, shipping through a Sample Ratio Mismatch, or mistaking self-selected correlation for causal lift.

```mermaid
flowchart LR
    M["01. Metrics (PR-AUC, Log-Loss, NDCG)"] --> EA["02. Error Analysis & Offline-Online Gap"]
    M --> CV["03. Cross-Validation & Leakage Control"]
    CV --> CAL["04. Calibration & Uncertainty"]
    CV --> INT["05. Model Interpretation (SHAP / ALE)"]
    EA --> AB["06. A/B Testing & Experimentation"]
    AB --> CI["07. Causal Inference (DAGs, AIPW, DiD, RDD, IV)"]
```

## Module Lessons

| Lesson | Core Focus | Key Invariants & Takeaways |
|---|---|---|
| [01 — Classification, Regression & Ranking Metrics](01-classification-regression-ranking-metrics.md) | PR-AUC, MCC, Log-Loss, WMAPE, NDCG | Skewed-class metric traps, proper scoring rules, position-biased ranking gains |
| [02 — Error Analysis & The Offline–Online Gap](02-error-analysis-and-offline-online-gap.md) | Slice Audits, Shadow Mode, Counterfactuals | Failure clustering, feedback loops, canary guardrails linking offline proxy to business KPI |
| [03 — Cross-Validation & Leakage-Free Splitting](03-cross-validation.md) | Stratified, Group, Time-Series & Nested CV | Group boundaries, walk-forward purge/embargo gaps, zero-leakage preprocessing inside folds |
| [04 — Calibration & Uncertainty Quantification](04-calibration-and-uncertainty.md) | ECE, Brier, Platt, Isotonic, Conformal Prediction | Expected-cost thresholding, distribution-free coverage guarantees, OOD uncertainty |
| [05 — Model Interpretation](05-model-interpretation.md) | Permutation, PDP/ALE, TreeSHAP, LIME | Correlated-feature extrapolation traps in PDP/SHAP vs. ALE local differences |
| [06 — A/B Testing & Experimentation Infrastructure](06-ab-testing-experimentation.md) | Power, Welch $t$-Test, SRM, CUPED, Switchbacks, FDR | Hard SRM stop at $p < 0.01$, pre-experiment CUPED, O'Brien-Fleming/mSPRT, BH FDR |
| [07 — Causal Inference When You Can't Randomize](07-causal-inference.md) | DAGs, IPW/AIPW, DiD, Synthetic Control, RDD, IV, Uplift | Confounder vs. collider DAG rules, doubly robust cross-fitting, staggered TWFE, R-learner |

## Next Modules & Companions

- **LLM & Agent Evaluation Companion:** [14 — Evaluation & Error Analysis (`ai-engineering/`)](../../ai-engineering/14-evaluation-and-error-analysis/README.md) — LLM-as-a-judge calibration, RAG retrieval metrics, and agent benchmarks.
- **Scale gradients into deep learning:** [05 — Deep Learning Core](../05-deep-learning-core/README.md)
- **Connect offline evals to MLOps:** [11 — Production ML](../11-production-ml/README.md)
