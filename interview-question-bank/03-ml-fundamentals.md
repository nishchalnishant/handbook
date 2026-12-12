---
module: "Interview Question Bank"
topic: "Revision Questions"
subtopic: "ML fundamentals"
prerequisites: ["README.md"]
difficulty: "intermediate"
tags: ["interview-prep", "ml-fundamentals", "evaluation", "question-bank"]
status: "unread"
---
# 3. ML fundamentals

Expect these in a "fundamentals" round or as warm-ups in system design. ★ = asked very often. Deeper notes: [ML question bank](../ml/15-interview-prep/_interview-questions.md), [evaluation metrics](../ml/04-evaluation/01-classification-regression-ranking-metrics.md), [classical algorithms](../ml/03-classical-ml/README.md).

## A. Core ideas

**Q1 [Easy] ★ Bias-variance trade-off.** Bias: error from wrong assumptions (underfit). Variance: sensitivity to the training sample (overfit). More capacity lowers bias and raises variance; regularisation, more data and ensembling cut variance.

**Q2 [Easy] ★ Overfitting: how do you spot and fix it?** Train loss falls, validation loss rises. Fix: more data, augmentation, regularisation (L1/L2, dropout), simpler model, early stopping, cross-validation.

**Q3 [Medium] ★ L1 vs L2 regularisation.** L1 adds |w|, drives weights to exactly zero (feature selection). L2 adds w², shrinks weights smoothly, handles correlated features better.

**Q4 [Medium] ★ Data leakage, with examples.** Information from the future or the label sneaks into training: scaling before the split, target encoding on full data, duplicate patients across train and test, features computed after the event.

**Q5 [Medium] Train/validation/test and cross-validation.** Validation picks settings; test is touched once. K-fold for small data; stratified for imbalance; time-based splits for time series; group splits when one user/patient has many rows.

**Q6 [Easy] Parametric vs non-parametric.** Fixed number of parameters (logistic regression) vs growing with data (kNN, trees).

## B. Metrics

**Q7 [Easy] ★ Precision, recall, F1.** Precision = TP/(TP+FP): of what I flagged, how much was right. Recall = TP/(TP+FN): of the real positives, how many I caught. F1 = harmonic mean.

**Q8 [Medium] ★ ROC-AUC vs PR-AUC.** ROC-AUC: ranking quality, insensitive to class balance, can look great on rare positives. PR-AUC: focuses on the positive class; better for imbalanced problems like fraud or rare disease.

**Q9 [Medium] ★ How do you handle class imbalance?** Right metric first (PR-AUC, recall at fixed precision), class weights, resampling (SMOTE with care), threshold tuning, collect more positives. Don't resample the test set.

**Q10 [Medium] Choosing a decision threshold.** From business cost of FP vs FN; pick on validation by maximising expected value or hitting a recall target.

**Q11 [Medium] Calibration.** Predicted 0.8 should be right 80% of the time. Check with a reliability curve or Brier score; fix with Platt scaling or isotonic regression. Boosted trees are often miscalibrated.

**Q12 [Easy] Regression metrics.** MAE (robust to outliers), RMSE (punishes big errors), R², MAPE (breaks near zero).

## C. Algorithms

**Q13 [Easy] ★ Logistic regression.** Linear model through a sigmoid, trained with log loss; coefficients are log-odds; needs scaling for regularisation to be fair.

**Q14 [Medium] ★ How does a decision tree split?** Greedily picks the split that most reduces impurity (Gini or entropy for classification, variance for regression).

**Q15 [Medium] ★ Bagging vs boosting; random forest vs gradient boosting.** Bagging (random forest): parallel trees on bootstrap samples, cuts variance. Boosting (XGBoost, LightGBM): sequential trees fit residuals/gradients, cuts bias, needs tuning, often best on tabular data.

**Q16 [Medium] ★ Why does XGBoost usually win on tabular data?** Handles mixed scales and missing values, captures interactions, regularised, fast. Deep nets rarely beat it on small to medium tabular data.

**Q17 [Medium] K-means: how and weaknesses.** Assign to nearest centroid, recompute, repeat. Needs k, assumes round clusters, sensitive to scale and init (use k-means++).

**Q18 [Medium] PCA.** Projects onto directions of maximum variance (eigenvectors of the covariance matrix); scale first; used for compression and visualisation.

**Q19 [Medium] kNN and the curse of dimensionality.** Distances lose meaning in high dimensions; neighbours become equally far.

**Q20 [Medium] Feature importance and explanations.** Gain-based importance is biased; permutation importance is more honest; SHAP gives per-prediction explanations.

## D. Data and statistics

**Q21 [Medium] ★ Missing values.** Understand why they're missing first. Options: drop, simple impute, model-based impute, a missing-indicator feature, or models that handle them natively.

**Q22 [Medium] Categorical encoding.** One-hot (low cardinality), target encoding with out-of-fold to avoid leakage, embeddings for high cardinality.

**Q23 [Medium] ★ A/B testing basics.** Randomise, pick one primary metric, size the sample with power analysis, don't peek without sequential correction, check for sample-ratio mismatch.

**Q24 [Easy] Type I vs Type II error, p-value.** Type I = false positive (α), Type II = false negative (β). p-value = chance of data this extreme if the null is true, not the chance the null is true.

**Q25 [Medium] Bayes' theorem with the base-rate example.** A 99% accurate test for a 1-in-1000 disease: most positives are false positives, because true positives (≈1) are swamped by false positives (≈10).

## E. Production ML questions mixed into fundamentals

**Q26 [Medium] ★ Data drift vs concept drift.** Data drift: input distribution changes (PSI, KS test). Concept drift: the relation between input and label changes; seen only through delayed labels or proxy metrics.

**Q27 [Medium] Batch vs real-time inference.** Batch: cheap, simple, predictions can be stale. Real-time: fresh, needs low latency, feature store, more ops. Choose by how fast the decision needs the prediction.
