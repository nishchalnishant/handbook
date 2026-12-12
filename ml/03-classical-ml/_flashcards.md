---
module: "03 — Classical ML"
topic: "Classical ML Flashcards"
subtopic: "Active-Recall Flashcards Indexed to Lessons 01–09 and Evaluation/Data Companions"
status: "unread"
tags:
  - "classical-ml"
  - "flashcards"
  - "active-recall"
---
# Classical ML Flashcards

Active-recall flashcards for spaced repetition, linked to the core lessons ([01](01-linear-and-logistic-regression.md)–[09](09-anomaly-detection.md)) and adjacent [Data](../02-data/02-eda-cleaning-and-preprocessing.md) / [Evaluation](../04-evaluation/01-classification-regression-ranking-metrics.md) / [Time Series](../07-domains/06-time-series-anomaly-and-drift.md) modules.

## Supervised Learning & Algorithm Selection ([01](01-linear-and-logistic-regression.md), [02](02-svm-knn-and-naive-bayes.md), [03](03-decision-trees.md))

- **Gini Importance (MDI)?**: Total reduction of Gini impurity provided by a feature across all trees. Fast but biased toward high-cardinality features. #flashcard
- **Permutation Importance?**: Validation score drop when a feature's values are randomly shuffled. Slower than MDI but unbiased and model-agnostic. #flashcard
- **SHAP values (TreeSHAP vs. KernelSHAP)?**: Game-theoretic Shapley attributions; TreeSHAP is exact in $O(TLD^2)$ for trees, KernelSHAP approximates for any model. #flashcard
- **Default choice: CSV, unknown shape, 1 hour?**: Standardized Logistic/Ridge baseline → gradient boosting (LightGBM/XGBoost/CatBoost) with CV. #flashcard
- **Default choice: Text, fast inference?**: Multinomial Naive Bayes or `LinearSVC` / Logistic Regression with TF-IDF. #flashcard
- **Default choice: High-dim, small N, clear margin?**: Linear or RBF SVM (inside `StandardScaler` pipeline). #flashcard
- **Default choice: Simulatable interpretability required?**: Shallow decision tree (`depth <= 5`) or Logistic Regression. #flashcard
- **Default choice: Best accuracy on tabular?**: XGBoost / LightGBM / CatBoost. #flashcard
- **`LogisticRegression(C=...)` vs. `Ridge(alpha=...)`?**: `C = 1/lambda` (smaller `C` = stronger regularization), whereas `alpha = lambda` (larger `alpha` = stronger regularization). #flashcard

## Ensemble Methods ([04](04-ensemble-methods.md))

- **Bagging vs. boosting vs. stacking?**: Bagging reduces variance ($\rho\sigma^2 + \frac{1-\rho}{B}\sigma^2$, parallel); boosting reduces bias (sequential residuals/gradients); stacking learns a meta-model over diverse OOF base predictions. #flashcard
- **Voting `hard` vs. `soft`?**: `hard` = majority class vote; `soft` = average calibrated probabilities (almost always better once base models are calibrated). #flashcard
- **Random Forest vs. plain Bagging?**: Random Forest adds random `max_features` subsampling per split to lower tree correlation $\rho$. #flashcard
- **OOB score?**: Out-of-bag evaluation on the $(1 - 1/n)^n \approx 36.8\%$ rows excluded from each bootstrap tree—free validation without a separate holdout. #flashcard
- **Why must Stacking use OOF predictions?**: Training the Level-1 meta-learner on in-sample Level-0 predictions leaks base-model memorization. #flashcard
- **XGBoost vs. LightGBM vs. CatBoost tree growth?**: XGBoost = level-wise; LightGBM = leaf-wise (+ GOSS/EFB); CatBoost = symmetric/oblivious trees (+ ordered target stats). #flashcard

## Unsupervised Learning & Clustering ([05](05-clustering-and-unsupervised.md))

- **DBSCAN `eps` and `min_samples`?**: `eps` is neighborhood radius; `min_samples` is minimum points within `eps` to qualify as a core point. #flashcard
- **DBSCAN Core vs. Border vs. Noise?**: Core has $\ge \text{MinPts}$ neighbors in `eps`; Border has $< \text{MinPts}$ but touches a Core; Noise (`-1`) is neither. #flashcard
- **Why HDBSCAN over DBSCAN?**: DBSCAN breaks on varying cluster densities; HDBSCAN builds a mutual-reachability MST across density scales. #flashcard
- **GMM E-step vs. M-step?**: E-step computes soft responsibilities $\gamma_{ik} = P(z_k \mid x_i)$; M-step updates $\pi_k, \mu_k, \Sigma_k$ via weighted MLE. #flashcard
- **K-Means++ initialization?**: Picks each next centroid with probability $\propto D(x)^2$ from nearest chosen centroid, yielding an $O(\log K)$ approximation bound. #flashcard
- **Silhouette Coefficient?**: $s(i) = \frac{b(i) - a(i)}{\max(a(i), b(i))} \in [-1, 1]$; higher = tighter and better separated, but biased toward convex spheres. #flashcard
- **Ward's Hierarchical linkage?**: Merges the pair minimizing total within-cluster variance increase $\Delta = \frac{n_A n_B}{n_A + n_B}\|\mu_A - \mu_B\|_2^2$. #flashcard

## Dimensionality Reduction ([06](06-dimensionality-reduction.md))

- **Why PCA via SVD instead of $X^\top X$?**: Forming $X^\top X$ costs $O(nd^2+d^3)$ and squares condition number $\kappa^2$; truncated SVD runs in $O(ndk)$ with superior stability. #flashcard
- **PCA Explained Variance Ratio ($\text{EVR}_k$)?**: Fraction of total variance $\frac{\sum_{i=1}^k \lambda_i}{\sum_{i=1}^d \lambda_i}$ captured by top $k$ orthogonal components. #flashcard
- **LDA component cap & $d > n$ failure?**: $\text{rank}(S_B) \le C - 1$ caps LDA at $C - 1$ axes; when $d > n$, $S_W$ is singular—fix with `shrinkage="auto"` or PCA first. #flashcard
- **t-SNE crowding problem fix?**: Low-D space uses heavy-tailed Student-$t$ ($\text{df}=1$) affinities so moderate high-D neighbors spread out without collapsing. #flashcard
- **t-SNE pitfalls?**: Inter-cluster distance and blob size are meaningless; perplexity alters cluster count; no out-of-sample `transform()`. #flashcard
- **UMAP `n_neighbors` vs. `min_dist`?**: Small `n_neighbors` emphasizes local detail; `min_dist` controls cluster packing tightness; supports `.transform()`. #flashcard

## When Classical ML Wins & HPO ([07](07-when-classical-ml-wins.md), [08](08-hyperparameter-optimization.md))

- **Why do GBDTs beat MLPs on tabular data?**: Axis-aligned splits fit irregular thresholds and ignore uninformative columns (`Grinsztajn et al.`), whereas MLPs are rotation-invariant. #flashcard
- **Hybrid tabular + text/image pattern?**: Freeze pretrained encoder → fold-fit PCA/SVD (`8`–`24` dims) or OOF prob → join with tabular ratios into LightGBM/CatBoost. #flashcard
- **Bergstra–Bengio Random Search theorem?**: At equal budget $B$, Random Search tests $B$ unique values per axis vs. $B^{1/K}$ for Grid Search, winning under low effective dimensionality. #flashcard
- **Optuna TPE density ratio?**: Models good trials $l(\lambda)$ and bad trials $g(\lambda)$ and maximizes $l(\lambda)/g(\lambda)$ in $O(T \log T)$, handling conditionals natively. #flashcard
- **ASHA vs. Hyperband?**: ASHA promotes surviving trials asynchronously across rungs without straggler synchronization barriers. #flashcard
- **Nested CV purpose?**: Separates inner HPO selection from outer test evaluation to eliminate winner's-curse optimism bias. #flashcard

## Anomaly Detection ([09](09-anomaly-detection.md))

- **Isolation Forest score $s(x, \psi)$?**: $2^{-\mathbb{E}[h(x)] / c(\psi)}$ where $c(\psi) = 2H(\psi-1) - 2(\psi-1)/\psi$; short paths ($s \to 1$) isolate anomalies with zero distance computations. #flashcard
- **Local Outlier Factor (LOF)?**: Ratio of neighbor local reachability density to point density; catches local pockets inside varying-density clusters missed by Isolation Forest. #flashcard
- **Elliptic Envelope (MCD)?**: Fits robust Minimum Covariance Determinant core so extreme outliers don't inflate $\Sigma$ and mask themselves. #flashcard
- **`contamination` parameter trap?**: Sets only the score quantile cutoff, not model learning; threshold continuous `-score_samples` by analyst alert budget and track **Precision@k**. #flashcard

## Companion Topics ([Data](../02-data/02-eda-cleaning-and-preprocessing.md), [Evaluation](../04-evaluation/01-classification-regression-ranking-metrics.md), [Time Series](../07-domains/06-time-series-anomaly-and-drift.md))

- **Target vs. Train/Test vs. Temporal leakage?**: Post-outcome features, full-dataset preprocessing before CV split, or random K-fold on time series—fix inside `Pipeline` + `TimeSeriesSplit`. #flashcard
- **Covariate shift vs. Concept drift?**: Covariate shift = $P(X)$ moves (measured by PSI: `<0.1` stable, `>0.25` major); Concept drift = $P(Y \mid X)$ changes. #flashcard
- **Platt scaling vs. Isotonic regression vs. Temperature scaling?**: Platt = 2-param sigmoid (small cal sets `<1k`); Isotonic = non-parametric monotone (`>1k`); Temperature = 1 scalar $T$ on NN logits. #flashcard
- **Brier score & MCC?**: Brier = proper scoring MSE on probabilities; MCC $\in [-1, 1]$ uses all 4 confusion cells and scores `0` for all-majority predictions. #flashcard
