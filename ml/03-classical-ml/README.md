---
module: "03 — Classical ML"
topic: "Classical Machine Learning"
subtopic: "Module Roadmap, Core Lesson Sequence (01–09), Study Aids, and Cross-Module Links"
status: "unread"
tags:
  - "classical-ml"
  - "ml"
  - "roadmap"
---
# Classical Machine Learning

This module covers classical supervised and unsupervised machine learning from first principles—linear models, margins, trees, ensembles, clustering, dimensionality reduction, tabular inductive bias, hyperparameter optimization, and anomaly detection. Every core lesson follows a causal 7-section progression: intuition and failure mode first, mechanics and math, a worked numerical trace, runnable Python code, production failure modes, interview angles, and connections.

## Core Lessons (`01`–`09`)

| # | Lesson | Core Mechanisms & Interview Focus |
|---|---|---|
| `01` | [Linear & Logistic Regression](01-linear-and-logistic-regression.md) | OLS assumptions & collinearity, Ridge/Lasso/ElasticNet geometry, log-odds, cross-entropy, native calibration, softmax |
| `02` | [SVM, k-NN & Naive Bayes](02-svm-knn-and-naive-bayes.md) | Hard/soft margins, RBF/polynomial kernel trick, k-d tree scaling limits, Laplace smoothing & correlated-feature calibration |
| `03` | [Decision Trees](03-decision-trees.md) | Gini vs. Entropy impurity, greedy CART axis-aligned splits, horizon effect, minimal cost-complexity post-pruning (`ccp_alpha`) |
| `04` | [Ensemble Methods](04-ensemble-methods.md) | Bagging variance-correlation floor $\rho\sigma^2$, Random Forest OOB, GBDT 2nd-order Newton gain, XGBoost/LightGBM/CatBoost, OOF stacking |
| `05` | [Clustering & Unsupervised Learning](05-clustering-and-unsupervised.md) | K-Means/k-means++, elbow & Silhouette trace, DBSCAN/HDBSCAN `eps`/`min_samples`, Hierarchical linkage, GMM/EM soft assignments |
| `06` | [Dimensionality Reduction](06-dimensionality-reduction.md) | Curse of dimensionality, PCA covariance/SVD + EVR trace, Kernel PCA, supervised LDA ($C-1$ limit), t-SNE crowding vs. UMAP topology |
| `07` | [When Classical ML Wins](07-when-classical-ml-wins.md) | Tabular inductive bias, sample-efficiency ratios, microsecond CPU SLAs & TreeSHAP compliance, GBDT + neural embedding hybrids |
| `08` | [Hyperparameter Optimization](08-hyperparameter-optimization.md) | Grid vs. Random Bergstra–Bengio geometry, GP & Optuna TPE surrogates, Successive Halving / Hyperband / ASHA, Nested CV anti-leakage |
| `09` | [Anomaly Detection](09-anomaly-detection.md) | Isolation Forest $c(n)$ path length, LOF reachability density, One-Class SVM, robust MCD Mahalanobis, alert-budget thresholding |

## Study Aids in This Folder

| File | Purpose | Format |
|---|---|---|
| [_comparison.md](_comparison.md) | Night-before model selection & tradeoff reference | Side-by-side comparison tables |
| [_interview-questions.md](_interview-questions.md) | Tiered Round 1 / Round 2 / Round 3 interview drill | `[Easy]` / `[Medium]` / `[Hard]` Q&A |
| [_flashcards.md](_flashcards.md) | Spaced-repetition active recall deck | Concise Q → A cards |

## Closely Related Modules

| Topic | Location | What It Covers |
|---|---|---|
| Data Cleaning & Preprocessing | [EDA, Cleaning & Preprocessing](../02-data/02-eda-cleaning-and-preprocessing.md) | Leakage prevention, scaling, missingness (MCAR/MAR/MNAR), categorical encoding, drift |
| Feature Selection | [Feature Selection](../02-data/05-feature-selection.md) | Filter, wrapper (RFE), and embedded (L1 / permutation / SHAP) selection |
| Imbalanced Data | [Imbalanced Data](../02-data/06-imbalanced-data.md) | SMOTE failure modes, `scale_pos_weight`, cost-sensitive thresholding |
| Evaluation & Calibration | [ML Evaluation Metrics](../04-evaluation/01-classification-regression-ranking-metrics.md) | PR-AUC vs. ROC-AUC, MCC, ranking metrics, offline-online alignment |
| Cross-Validation | [Cross-Validation](../04-evaluation/03-cross-validation.md) | Stratified, `GroupKFold`, `TimeSeriesSplit`, and Nested CV |
| Calibration & Uncertainty | [Calibration & Uncertainty](../04-evaluation/04-calibration-and-uncertainty.md) | Reliability diagrams, Platt scaling, isotonic regression, conformal prediction |
| Model Interpretation | [Model Interpretation](../04-evaluation/05-model-interpretation.md) | TreeSHAP, KernelSHAP, LIME, permutation importance, ALE vs. PDP |
| Time Series Forecasting | [Time Series](../07-domains/06-time-series-anomaly-and-drift.md) | ARIMA/SARIMA, Holt-Winters, Prophet, GBDT lag models, foundation forecasters |
| General ML Interview Prep | [Interview Questions](../15-interview-prep/_interview-questions.md) | Cross-domain ML interview question bank |
| Modern LLMs, RAG & Serving | [AI Engineering](../../ai-engineering/README.md) | Embeddings, ANN search (HNSW/IVF), LoRA/QLoRA fine-tuning, vLLM serving |
