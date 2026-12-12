---
module: "02 — Data"
topic: "Imbalanced Data"
subtopic: "PR-AUC vs ROC-AUC, MCC & F-Beta, SMOTE/ADASYN/Tomek Inside imblearn Pipelines, Cost-Sensitive Weights, Focal Loss, and Prior-Shift Calibration"
prerequisites:
  - "02-eda-cleaning-and-preprocessing.md"
difficulty: "intermediate"
tags:
  - "imbalanced-data"
  - "pr-auc"
  - "smote"
  - "class-weight"
  - "threshold-tuning"
  - "focal-loss"
status: "unread"
---
# Imbalanced Data

```mermaid
flowchart LR
    DATA["Skewed Data (e.g. 99:1 Neg:Pos)"] --> SPLIT["Stratified Split (Keep Val/Test Untouched!)"]
    SPLIT -->|"Train Fold Only"| MET["Right Metric: PR-AUC, MCC, Cost Matrix"]
    SPLIT -->|"Train Fold Only"| RES["Resample (SMOTE / Undersample inside imblearn Pipeline)"]
    SPLIT -->|"Train Fold Only"| COST["OR Loss Weights (class_weight / scale_pos_weight / Focal)"]
    RES --> CAL["Calibrate Prior Shift Before Serving"]
    COST --> THR["Tune Decision Threshold on Val PR Curve"]
    CAL --> THR
```

## 1. The Problem & Intuition

On a fraud dataset with `99%` legitimate transactions and `1%` fraud, a constant model that predicts `"not fraud"` for every transaction achieves **`99%` accuracy** while catching **zero fraud**. Two distinct failures create this outcome:
1. **Metric blindness:** Accuracy treats all errors symmetrically and ignores the confusion matrix structure; even ROC-AUC can look deceptively high (`>0.95`) when true negatives outnumber positives `99:1`.
2. **Gradient dominance:** In standard cross-entropy or tree impurity loss, `99%` of gradient pull comes from majority negatives. Unless you reweight the loss, resample the training fold, or move the post-hoc decision threshold, predictions stay clustered near the `1%` base rate—far below a naive `0.5` cutoff.

The golden rule of imbalanced ML: **you may alter the training distribution or loss weights, but you must NEVER resample or re-balance the validation or test set.** Evaluation must reflect real-world deployment priors.

## 2. First-Principles Mechanics

### Metrics That Do Not Lie Under Skew

- **Precision, Recall, and $F_\beta$:**
  $$\text{Precision} = \frac{TP}{TP + FP}, \qquad \text{Recall} = \frac{TP}{TP + FN}, \qquad F_\beta = (1 + \beta^2) \frac{P \cdot R}{\beta^2 P + R}$$
  Set $\beta > 1$ (e.g., $F_2$) when missing a positive (medical screening, fraud) is far costlier than a false alarm; $\beta < 1$ ($F_{0.5}$) when false alerts block real users.
- **Why PR-AUC beats ROC-AUC under imbalance:** ROC plots $\text{TPR} = \frac{TP}{P}$ against $\text{FPR} = \frac{FP}{N}$. When $N$ (negatives) is `99x` larger than $P$, generating `99` false positives alongside `90` true positives gives $\text{FPR} = 99/9900 = 0.01$ (`99%` specificity—ROC looks great!), yet **Precision is only $90 / (90 + 99) = 47.6\%$** (over half your alerts are false!). Precision-Recall AUC (`average_precision_score`) removes $TN$ from the denominator completely.
- **Matthews Correlation Coefficient (MCC):** Uses all four confusion matrix quadrants ($TP, TN, FP, FN$) in $[-1, +1]$; a trivial majority predictor scores `0.0`.

### Data-Level Resampling (Inside Training Folds Only!)

| Method | Mechanism | Failure Mode / Guardrail |
|---|---|---|
| **Random Oversampling / Undersampling** | Duplicate minority rows or drop majority rows | Duplication overfits exact minority points; undersampling discards signal on small datasets |
| **SMOTE** | Pick minority $x$, random neighbor $x_{nn}$; synthesize $x_{\text{new}} = x + \lambda(x_{nn} - x)$, $\lambda \sim U(0,1)$ | Generates synthetic positives inside majority territory if classes overlap; requires `SMOTE-NC` for categoricals |
| **ADASYN** | Generates more synthetic samples near minority points surrounded by majority neighbors | Amplifies noisy minority outliers right on the decision boundary |
| **SMOTETomek / SMOTEENN** | Oversample via SMOTE, then strip Tomek-link boundary majority points or ENN-misclassified points | Can over-prune very small datasets |

**Pipeline safety rule:** Applying `SMOTE` before `cross_val_score` synthesizes training rows from validation rows—leaking validation geometry into training. Always use `imblearn.pipeline.Pipeline` (not `sklearn.pipeline.Pipeline`), which invokes `fit_resample` *only* inside each training fold and passes validation folds through untouched.

### Cost-Sensitive Learning, Focal Loss, and Threshold Moving

- **Class / Sample Weights (`class_weight="balanced"`):** Scikit-learn sets $w_j = \frac{N}{K \cdot N_j}$. In XGBoost, `scale_pos_weight = count(neg) / count(pos)` scales minority gradients directly with zero synthetic artifacts.
- **Focal Loss (Deep Learning / Dense Detection):** Down-weights easy, confident examples dynamically:
  $$FL(p_t) = -\alpha_t (1 - p_t)^\gamma \log(p_t)$$
  When $\gamma = 2$ and an easy background pixel/sample has $p_t = 0.9$, $(1 - 0.9)^2 = 0.01$ suppresses its gradient `100x` so hard boundary examples drive optimization. Try `class_weight` first on tabular tasks.
- **Threshold Moving & Cost Matrix Optimization:** Leave model probabilities calibrated to the true prior, then sweep threshold $t \in (0, 1)$ on a **validation split** to maximize $F_\beta$ or minimize expected business cost $C_{\text{FP}} \cdot \text{FP}(t) + C_{\text{FN}} \cdot \text{FN}(t)$ (or match analyst review capacity, e.g., top $k$ alerts/day).
- **Prior-Shift Calibration Trap:** Resampling to `50/50` or using aggressive `class_weight` shifts the model's log-odds prior from $\pi = 0.01$ to $\pi' = 0.50$! If downstream systems need calibrated probabilities (e.g., expected loss $= \hat{p} \cdot \text{amount}$), apply post-hoc calibration on the true-distribution validation set or apply Bayes log-odds correction:
  $$\text{logit}(p_{\text{true}}) = \text{logit}(p_{\text{resampled}}) - \ln\!\left(\frac{\pi' (1 - \pi)}{(1 - \pi') \pi}\right)$$

## 3. Worked Numerical / Trace Example

Consider a held-out fraud validation set of $N = 10{,}000$ transactions with $1\%$ fraud ($P = 100$ positives, $N_{\text{neg}} = 9{,}900$ negatives).

### Part A — ROC vs. Precision Trap at `80%` Recall ($TP = 80, FN = 20$)

Compare two classifiers hitting identical `80%` recall:
- **Model A** flags $FP = 80$ false positives:
  - $\text{TPR} = \frac{80}{100} = 0.80$, $\text{FPR} = \frac{80}{9900} = \mathbf{0.0081}$ (`0.81%`).
  - $\text{Precision} = \frac{80}{80 + 80} = \mathbf{50.0\%}$ (1 real fraud per 2 alerts).
- **Model B** flags $FP = 396$ false positives (`5x` more analyst wasted work!):
  - $\text{TPR} = 0.80$, $\text{FPR} = \frac{396}{9900} = \mathbf{0.0400}$ (`4.0%`—still looks tiny on a `[0, 1]` ROC plot!).
  - $\text{Precision} = \frac{80}{80 + 396} = \frac{80}{476} = \mathbf{16.8\%}$ (more than 5 false alarms for every real fraud!).

ROC shifts by only `0.032` on the x-axis while operational Precision collapses from `50.0%` to `16.8%`—exactly why PR-AUC and Precision@k govern imbalanced evaluation.

### Part B — Balanced Weights & Prior-Odds Correction

1. **`class_weight="balanced"` calculation on $10{,}000$ training rows ($100$ pos, $9{,}900$ neg, $K=2$ classes):**
   $$w_1 = \frac{10000}{2 \times 100} = \mathbf{50.0}, \qquad w_0 = \frac{10000}{2 \times 9900} \approx \mathbf{0.5051}$$
   Each minority error contributes $50.0 / 0.5051 \approx 99\times$ more gradient than a majority error, equalizing total class loss contribution ($100 \times 50 = 9900 \times 0.5051 = 5000$).
2. **Prior correction after `50/50` resampling ($\pi' = 0.50$, true $\pi = 0.01$):**
   Suppose the resampled model outputs $\hat{p}_{\text{res}} = 0.80$ ($\text{logit} = \ln(0.80/0.20) = \ln(4) = 1.3863$).
   - Prior offset: $\ln\!\left(\frac{0.50 \times 0.99}{0.50 \times 0.01}\right) = \ln(99) = 4.5951$.
   - Corrected logit: $1.3863 - 4.5951 = -3.2088 \implies \hat{p}_{\text{true}} = \sigma(-3.2088) = \mathbf{0.0388}$ (`3.88%`, not `80%`!).

## 4. Minimal Production / Reference Pattern

```python
from __future__ import annotations

import numpy as np
from imblearn.over_sampling import SMOTE
from imblearn.pipeline import Pipeline as ImbPipeline
from sklearn.datasets import make_classification
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import average_precision_score, precision_recall_curve
from sklearn.model_selection import StratifiedKFold, cross_val_score, train_test_split
from sklearn.preprocessing import StandardScaler


def evaluate_imbalanced_pipeline(X: np.ndarray, y: np.ndarray) -> dict[str, float]:
    """Run fold-isolated SMOTE inside imblearn Pipeline and pick cost-optimal threshold."""
    X_tr, X_val, y_tr, y_val = train_test_split(
        X, y, test_size=0.25, stratify=y, random_state=42
    )
    pipe = ImbPipeline(
        steps=[
            ("scale", StandardScaler()),
            ("smote", SMOTE(sampling_strategy=0.25, random_state=42)),
            ("clf", LogisticRegression(max_iter=1000, random_state=42)),
        ]
    )
    cv = StratifiedKFold(n_splits=5, shuffle=True, random_state=42)
    cv_pr_auc = cross_val_score(pipe, X_tr, y_tr, cv=cv, scoring="average_precision").mean()

    pipe.fit(X_tr, y_tr)
    # Note: y_val stays strictly untouched at the real deployment class ratio
    val_scores = pipe.predict_proba(X_val)[:, 1]
    val_pr_auc = average_precision_score(y_val, val_scores)

    # Cost-sensitive threshold tuning (FN costs 20x FP) on validation probabilities
    prec, rec, thresholds = precision_recall_curve(y_val, val_scores)
    best_thresh = 0.5
    best_cost = float("inf")
    for thresh in thresholds:
        preds = (val_scores >= thresh).astype(int)
        fp = int(((preds == 1) & (y_val == 0)).sum())
        fn = int(((preds == 0) & (y_val == 1)).sum())
        cost = 1.0 * fp + 20.0 * fn
        if cost < best_cost:
            best_cost = cost
            best_thresh = float(thresh)

    return {
        "cv_pr_auc": round(float(cv_pr_auc), 4),
        "val_pr_auc": round(float(val_pr_auc), 4),
        "best_threshold": round(best_thresh, 4),
        "min_val_cost": round(best_cost, 1),
        "f1_proxy_peak": round(float(np.max(2 * prec * rec / np.maximum(prec + rec, 1e-9))), 4),
    }


if __name__ == "__main__":
    X_imb, y_imb = make_classification(
        n_samples=2000,
        n_features=12,
        weights=[0.97, 0.03],
        flip_y=0.01,
        random_state=42,
    )
    print(evaluate_imbalanced_pipeline(X_imb, y_imb))
```

## 5. Failure Modes, Tradeoffs & Reality

| Failure Mode | Symptom | Root Cause | Fix |
|---|---|---|---|
| **SMOTE before CV split** | Validation PR-AUC `0.95` collapses to `0.45` in test | Synthetic minority neighbors generated from val points | Use `imblearn.pipeline.Pipeline` so SMOTE runs inside each train fold |
| **Test set resampled** | Offline precision/F1 wildly optimistic | Evaluated on `50/50` resampled test data | Keep validation and test strictly at real deployment prior |
| **Uncalibrated cost thresholding** | Expected-loss pricing (`p * amount`) off by `10x`–`50x` | Training with SMOTE or `class_weight` shifted predicted odds | Apply Bayes log-odds correction or calibrate on untouched val split |
| **Blind accuracy / ROC-AUC reporting** | Model looks great (`0.96` ROC-AUC) while review queue is `90%` false alarms | Huge $TN$ pool suppresses FPR despite high absolute $FP$ | Track PR-AUC, MCC, and Precision at operational alert budget ($k$) |
| **SMOTE on multimodal / overlapping data** | Precision drops sharply after oversampling | Linear interpolation bridges across majority-class regions | Prefer `class_weight` / `scale_pos_weight` first, or `SMOTETomek` |

**What breaks first in practice:** **Threshold drift + prior shift.** Teams train with `SMOTE` or `scale_pos_weight`, deploy with the default `0.5` threshold, or skip calibration while multiplying predicted probabilities by dollar exposure. Always start with `class_weight` + untouched validation PR-AUC + explicit threshold/calibration on the true distribution before reaching for synthetic oversampling.

## 6. Interview Angles

### [Easy] Why is ROC-AUC misleading on a `99:1` imbalanced dataset, and why is PR-AUC preferred?
- **Answer:** ROC-AUC plots $\text{TPR} = TP / P$ against $\text{FPR} = FP / N$. When negatives $N$ outnumber positives $P$ by `99:1`, hundreds of false positives barely move $\text{FPR}$ because $N$ sits in the denominator—masking terrible alert quality. PR-AUC plots Precision $= TP / (TP + FP)$ against Recall; because Precision ignores $TN$ entirely and compares $FP$ directly to $TP$, it immediately exposes false-alarm overload.
- **Cross-questions to expect:**
  - *What is the random-classifier baseline for ROC-AUC vs. PR-AUC?* → ROC-AUC baseline is always `0.50`; PR-AUC baseline equals the positive class prevalence $\pi$ (so `0.01` on a `1%` dataset—making `0.35` PR-AUC a `35x` lift over random!).
  - *When is ROC-AUC still useful?* → When comparing ranking quality across datasets with differing class priors or when you care symmetrically about both classes.
- **Trap:** Reporting `0.97` ROC-AUC on a `0.1%` positive problem as proof that the detector is production-ready without checking Precision at your review queue capacity.

### [Medium] Compare SMOTE against `class_weight="balanced"` (or XGBoost `scale_pos_weight`). When does SMOTE hurt performance?
- **Answer:** `class_weight="balanced"` reweights the loss function analytically without fabricating data points—fast, deterministic, zero synthetic artifacts, and preserves original feature support. SMOTE interpolates linearly between a minority sample and its $k$ nearest minority neighbors. SMOTE hurts when (1) minority clusters are multimodal or separated by majority regions (interpolation drops synthetic positives right inside the majority class), (2) features are high-dimensional or categorical (Euclidean neighbors lose meaning), or (3) SMOTE is accidentally run *before* cross-validation, leaking validation fold geometry.
- **Cross-questions to expect:**
  - *If `class_weight="balanced"` and threshold moving both adjust class tradeoffs, do you even need `class_weight` for Logistic Regression?* → For a well-specified model with infinite data optimizing proper log-loss, ranking barely changes—you could just lower the threshold! In finite-sample trees or regularized models, however, `class_weight` forces tree splits and regularization budgets to prioritize minority regions during training.
  - *How do you use SMOTE safely inside `scikit-learn` cross-validation?* → Use `imblearn.pipeline.Pipeline`, never standard `sklearn.pipeline.Pipeline` (which cannot wrap samplers with `fit_resample`).
- **Trap:** Treating SMOTE as a mandatory step for every imbalanced dataset—on tabular data $>50\text{k}$ rows, `scale_pos_weight` + threshold tuning usually matches or beats SMOTE with far less risk.

### [Hard] You train a logistic regression or GBDT on `50/50` undersampled training data when the true production fraud rate is `0.5%`. Your ranking AUC is strong, but your expected-loss formula `score * txn_amount` overestimates fraud losses by `40x`. Explain the math and the exact fix.
- **Answer:** Undersampling majority negatives from `99.5%` down to `50%` shifts the training log-prior from $\ln\frac{0.005}{0.995} = -5.293$ to $\ln\frac{0.5}{0.5} = 0$. By Bayes' rule, $\text{logit}(P(Y=1 \mid x)) = \ln\frac{p(x \mid Y=1)}{p(x \mid Y=0)} + \ln\frac{\pi}{1-\pi}$—so the model's predicted log-odds are shifted upward by $+5.293$ across the board, inflating low-risk probabilities (e.g., `0.5%` becomes `~50%`). Ranking (AUC) is preserved because the shift is strictly monotonic, but probability calibration is destroyed. Fix it either by subtracting the prior log-odds offset $\ln\frac{\pi_{\text{train}}(1-\pi_{\text{true}})}{(1-\pi_{\text{train}})\pi_{\text{true}}}$ from predicted logits, or by fitting isotonic/Platt calibration on an untouched validation set drawn at the true `0.5%` rate.
- **Cross-questions to expect:**
  - *Does `scale_pos_weight` cause the same log-odds shift?* → Yes! Multiplying positive loss by $w$ shifts the optimal log-odds by $+\ln(w)$, which requires the exact same prior offset or post-hoc calibration if raw probabilities are consumed downstream.
  - *Why not just skip resampling/weights and calibrate directly?* → When positives are ultra-rare (`<0.1%`), downsampling or weighting can stabilize mini-batch gradients and tree split finding, after which analytic log-odds recalibration restores true probabilities for free.
- **Trap:** Fitting `CalibratedClassifierCV` on the *resampled* training set—that locks in the `50/50` distorted prior instead of restoring the `0.5%` production prior.

## 7. Takeaways & Connections

- **Fix the metric before the model:** Use PR-AUC, MCC, $F_\beta$, and Precision@k rather than accuracy or raw ROC-AUC under severe skew.
- **Keep validation untouched:** Resample or reweight strictly inside training folds (`imblearn.pipeline.Pipeline`), and always evaluate on the real deployment class ratio.
- **Separate ranking from decisions and probabilities:** Tune thresholds on validation cost/capacity curves, and apply log-odds prior correction or post-hoc calibration whenever training priors are altered.
- **Next:** [Data Engineering for ML](07-data-engineering.md) ensures the imbalanced features and labels you train on respect point-in-time joins and train-serve parity.
- **Related:** [Model Evaluation & Calibration](../04-evaluation/README.md) deepens proper scoring rules, Platt/isotonic calibration, and ECE; [Fraud Detection Case Study](../13-system-design/cases/05-fraud-detection.md) applies these levers in an end-to-end serving architecture.
