---
module: "03 — Classical ML"
topic: "Classical ML Interview Questions"
subtopic: "Tiered Easy, Medium, and Hard Q&A Across Supervised, Unsupervised, HPO, and Anomaly Detection"
status: "unread"
tags:
  - "classical-ml"
  - "ml"
  - "interview-questions"
---
# Classical ML — Interview Questions

**For:** ML Engineer / Applied Scientist / SDE-2 AI interviews — calibrated to Round 1 fundamentals, Round 2 debugging & tradeoffs, and Round 3 system-level diagnostics.

**Lesson References:** [01 Linear & Logistic](01-linear-and-logistic-regression.md) · [02 SVM, k-NN & NB](02-svm-knn-and-naive-bayes.md) · [03 Decision Trees](03-decision-trees.md) · [04 Ensembles](04-ensemble-methods.md) · [05 Clustering](05-clustering-and-unsupervised.md) · [06 Dimensionality Reduction](06-dimensionality-reduction.md) · [07 When Classical ML Wins](07-when-classical-ml-wins.md) · [08 HPO](08-hyperparameter-optimization.md) · [09 Anomaly Detection](09-anomaly-detection.md)

---

## Easy (Round 1 Fundamentals)

### Q: How does a decision tree choose a split?
At each node the tree evaluates candidate `(feature, threshold)` splits and picks the one maximizing **impurity reduction** (information gain). Two common criteria: **Gini** $= 1 - \sum p_k^2$ (faster, no logarithm, `scikit-learn` default) and **Entropy** $= -\sum p_k \log_2 p_k$. Both equal `0` for pure nodes and agree on `>95%` of splits—overfitting is controlled primarily by `max_depth`, `min_samples_leaf`, and `ccp_alpha` ([03-decision-trees.md](03-decision-trees.md)).

### Q: Explain L1 vs. L2 regularization. Why does L1 induce exact sparsity?
Both penalize weight magnitude to trade variance for bias. **L2 (Ridge)** adds $\lambda \sum w_j^2$, shrinking weights smoothly toward zero without zeroing them out and splitting credit across correlated features. **L1 (Lasso)** adds $\lambda \sum |w_j|$, whose diamond-shaped $L_1$ constraint ball has sharp corners directly on the coordinate axes—convex loss contours typically intersect a corner first, driving weak coefficients to exact zero. **ElasticNet** blends both for sparse selection under collinearity ([01-linear-and-logistic-regression.md](01-linear-and-logistic-regression.md)).

### Q: What is the bias-variance tradeoff, and how does k-NN illustrate it?
Expected squared error decomposes into $\text{Bias}^2 + \text{Variance} + \sigma^2$. In **k-NN**, $k=1$ gives near-zero bias and extreme variance (memorizing every noisy label); increasing $k$ averages wider neighborhoods, smoothing the boundary (lowering variance, raising bias); at $k=n$, the model predicts a global constant (maximum bias, zero variance). Beyond $d > 20$, distance concentration breaks k-NN's neighborhood assumption regardless of $k$ ([02-svm-knn-and-naive-bayes.md](02-svm-knn-and-naive-bayes.md)).

### Q: What is the curse of dimensionality, and why does it break distance-based algorithms?
As feature count $d$ grows at fixed sample size $n$, volume expands exponentially ($n^d$ points needed for fixed density) and pairwise distances concentrate: $\frac{d_{\max} - d_{\min}}{d_{\min}} \to 0$. Nearest and farthest neighbors become nearly equidistant, breaking k-NN, K-Means, DBSCAN, and RBF kernels silently. Mitigate with standardization + **PCA/UMAP** compression, cosine similarity on normalized vectors, or scale-invariant tree ensembles ([06-dimensionality-reduction.md](06-dimensionality-reduction.md)).

### Q: Why can't accuracy evaluate imbalanced classification, and what replaces it?
On a `99:1` fraud dataset, predicting all negatives hits `99%` accuracy with `0%` recall. Replace accuracy with **PR-AUC** (precision directly reflects false positives against rare positives, unlike ROC-AUC), **F1 / $F_\beta$**, **MCC** (uses all four confusion-matrix quadrants), and **Precision@k** when analysts work a capped daily review queue ([ML Evaluation Metrics](../04-evaluation/01-classification-regression-ranking-metrics.md), [09-anomaly-detection.md](09-anomaly-detection.md)).

### Q: Why does Random Search usually outperform Grid Search at the same budget?
Most HPO objectives have **low effective dimensionality** (`1`–`2` dominant knobs like `learning_rate` and regularization). With budget $B$ over $K$ knobs, Grid tests only $B^{1/K}$ unique values per knob, wasting runs on redundant coordinates. Random Search tests **$B$ distinct values** along every axis independently (always sampling `lr`/`C` in log-uniform space), covering narrow high-performing bands with much higher probability ([08-hyperparameter-optimization.md](08-hyperparameter-optimization.md)).

---

## Medium (Applied Tradeoffs & Debugging)

### Q: When do you pick SVM vs. Logistic Regression?
Choose **Logistic Regression** when you need natively calibrated probabilities (`predict_proba` minimizes log-loss directly), linear interpretability via log-odds, or fast training at massive $n$. Choose **SVM** in high-dimensional moderate-$n$ regimes (`LinearSVC` on sparse TF-IDF) or when non-linear margins via an RBF kernel help at $n \lesssim 50\text{k}$—remembering to scale features and calibrate raw SVM margins via `CalibratedClassifierCV` before treating them as probabilities ([02-svm-knn-and-naive-bayes.md](02-svm-knn-and-naive-bayes.md)).

### Q: Compare Random Forest and Gradient Boosting (XGBoost / LightGBM / CatBoost).
**Random Forest** bags deep, decorrelated (`max_features`) trees in parallel to cut variance ($\rho \sigma^2 + \frac{1-\rho}{B}\sigma^2$); it rarely overfits as $B$ grows and offers free OOB validation. **GBDTs** grow shallow trees sequentially via 2nd-order Newton descent on residuals to cut bias, winning ~`90%` of tabular benchmarks—at the cost of sequential training and overfitting risk without small `learning_rate` and early stopping. **XGBoost** grows level-wise; **LightGBM** grows leaf-wise with histogram binning + GOSS + EFB (fastest on large $n$, careful with `num_leaves` on small $n$); **CatBoost** uses symmetric oblivious trees + ordered target statistics for high-cardinality categoricals ([04-ensemble-methods.md](04-ensemble-methods.md)).

### Q: What is K-Means' core assumption, and why isn't DBSCAN a universal fix?
K-Means draws Euclidean Voronoi boundaries, assuming convex spherical clusters of comparable size and variance. **DBSCAN** handles arbitrary non-convex shapes and isolates `-1` noise without pre-specifying $K$, **but trades $K$ for global (`eps`, `min_samples`)**—when a tight dense cluster sits next to a sparse loose cluster, no single `eps` recovers both. Use **HDBSCAN** for varying densities or **GMM** (`covariance_type="full"`, selected via BIC) for elliptical soft clusters ([05-clustering-and-unsupervised.md](05-clustering-and-unsupervised.md)).

### Q: Why do GBDTs beat MLPs on tabular data, and how do you handle mixed tabular + text tables?
Tabular features lack spatial/sequential locality, exhibit sharp threshold boundaries, and include uninformative columns—matching axis-aligned trees rather than rotation-invariant MLPs (`Grinsztajn et al.`). When a table also contains rich text or images, encode them with a frozen pretrained backbone, compress the `768`-dim embedding via fold-fit **PCA/SVD** down to `8`–`16` components (or an out-of-fold probability meta-feature) so it doesn't starve structured KPIs, and join into LightGBM/CatBoost ([07-when-classical-ml-wins.md](07-when-classical-ml-wins.md)).

### Q: Explain how Isolation Forest scores anomalies without computing distances, and the `contamination` trap.
Isolation Forest recursively partitions random subsamples (`max_samples=256`) using random features and random thresholds. Anomalies are sparse and distinct, isolating in short paths $h(x)$ normalized by average unsuccessful BST depth $c(\psi)$ via $s(x,\psi) = 2^{-\mathbb{E}[h(x)]/c(\psi)} \to 1$. In `scikit-learn`, `contamination` does **not** alter tree learning—it merely sets a score quantile cutoff. Guessing `contamination=0.05` on `0.1%` fraud forces `49` false alarms per true hit; instead, rank `-score_samples(X)` and threshold by analyst **alert budget** ([09-anomaly-detection.md](09-anomaly-detection.md)).

### Q: List the major types of data leakage and how Nested CV prevents HPO leakage.
1. **Target leakage:** Features recorded after the outcome (`days_since_cancellation`).
2. **Preprocessing leakage:** Fitting scalers, target encoders, or PCA on full data before splitting—fix inside `Pipeline`.
3. **Temporal / Group leakage:** Random K-fold on time series or multi-row users—use `TimeSeriesSplit(gap=...)` or `GroupKFold`.
4. **HPO meta-overfitting:** Reporting inner CV `best_score_` after `200` Optuna trials leaks validation-noise selection; wrap HPO inside an **outer CV loop (Nested CV)** to measure unbiased pipeline generalization ([08-hyperparameter-optimization.md](08-hyperparameter-optimization.md), [Cross-Validation](../04-evaluation/03-cross-validation.md)).

---

## Hard (Production Diagnostics & Math Traps)

### Q: Why must a Stacking meta-learner train on out-of-fold (OOF) predictions, and what breaks in soft voting without calibration?
If a deep Random Forest or tuned GBDT generates predictions on its own training fold, in-sample scores reflect memorization (`~0.99` AUC), so the Level-1 meta-learner assigns near-`1.0` weight to the hardest overfitter and collapses on test data. Always feed `cross_val_predict` OOF probabilities into a simple regularized Level-1 model (`LogisticRegression`/`Ridge`). Similarly, averaging raw `predict_proba` from Logistic Regression (natively calibrated), Random Forest (S-shaped miscalibration), and SVM (uncalibrated margins) combines incompatible scales—apply `CalibratedClassifierCV` per base model first ([04-ensemble-methods.md](04-ensemble-methods.md)).

### Q: A colleague presents a t-SNE plot with three wide-apart blobs and trains a classifier on those 2D coordinates. What do you push back on?
Three defects: (1) **Distance and size distortion:** adaptive per-point $\sigma_i$ and Cauchy repulsion normalize local density and manufacture gaps, so inter-cluster spacing and blob area carry zero metric meaning; (2) **Perplexity sensitivity:** changing `perplexity` can split or merge blobs; (3) **No out-of-sample `transform()`:** vanilla t-SNE cannot embed live test rows without refitting and shifting all coordinates. Validate real separability in original space and use **PCA** or **LDA** (noting LDA's $C-1$ rank cap and $d > n$ singularity fix) for downstream preprocessing ([06-dimensionality-reduction.md](06-dimensionality-reduction.md)).

### Q: Your Isolation Forest worked for 6 months, then confirmed fraud hits dropped to zero while daily alert volume stayed flat. Diagnose it.
Fixed `contamination` keeps alert volume constant by construction regardless of true fraud rate. Top causes: (1) **Contaminated retraining** on unflagged live traffic absorbed the new attack into "normal"; (2) **Adversarial pacing** shifted attack features below split thresholds; (3) **Silent feature nulling/breakage**; (4) **Normal covariate drift** pushing legitimate spikes ahead of attacks in the fixed top-$k$ quota. Score a frozen 6-month-old labeled audit set first to separate model degradation (`1, 3`) from traffic/adversarial shift (`2, 4`) ([09-anomaly-detection.md](09-anomaly-detection.md)).

---

## Summary Quick Reference

| Concept | Key Invariant / Formula | Canonical Lesson |
|---|---|---|
| Ridge vs. Lasso | $L_2$ shrinks collinear weights; $L_1$ hits axis corners $\implies$ exact `0` | [01-linear-and-logistic-regression.md](01-linear-and-logistic-regression.md) |
| RBF Kernel & SVM `C` | $K(x,z)=\exp(-\gamma\|x-z\|^2)$; larger `C` = weaker regularization | [02-svm-knn-and-naive-bayes.md](02-svm-knn-and-naive-bayes.md) |
| Post-pruning (`ccp_alpha`) | $R_\alpha(T)=R(T)+\alpha\|T\|$ avoids greedy XOR horizon effect | [03-decision-trees.md](03-decision-trees.md) |
| Bagging vs. Boosting | Bagging cuts $\frac{1-\rho}{B}\sigma^2$ down to $\rho\sigma^2$; GBDT fits Newton $g_i, h_i$ | [04-ensemble-methods.md](04-ensemble-methods.md) |
| K-Means vs. HDBSCAN | Lloyd's hits local min; HDBSCAN handles varying density via MST | [05-clustering-and-unsupervised.md](05-clustering-and-unsupervised.md) |
| PCA vs. LDA | SVD avoids $O(d^3)$ $\kappa^2$; LDA produces $\le C-1$ supervised axes | [06-dimensionality-reduction.md](06-dimensionality-reduction.md) |
| Tabular vs. Neural | GBDT wins ~`90%` tabular + exact TreeSHAP; compress embeddings for hybrids | [07-when-classical-ml-wins.md](07-when-classical-ml-wins.md) |
| Random / TPE / Nested CV | Log-uniform priors; TPE maximizes $l(\lambda)/g(\lambda)$; outer CV stops leakage | [08-hyperparameter-optimization.md](08-hyperparameter-optimization.md) |
| Isolation Forest | $s(x,\psi) = 2^{-\mathbb{E}[h(x)]/c(\psi)}$; threshold by alert budget, evaluate Precision@k | [09-anomaly-detection.md](09-anomaly-detection.md) |
