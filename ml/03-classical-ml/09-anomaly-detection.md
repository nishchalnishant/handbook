---
module: "03 — Classical ML"
topic: "Anomaly Detection"
subtopic: "Isolation Forest Path-Length Expectation c(n), Local Outlier Factor (LOF) Reachability Density, One-Class SVM, Elliptic Envelope Mahalanobis Distance, and Alert-Budget Thresholding"
prerequisites:
  - "05-clustering-and-unsupervised.md"
difficulty: "intermediate"
tags:
  - "anomaly-detection"
  - "isolation-forest"
  - "lof"
  - "one-class-svm"
  - "mahalanobis"
  - "precision-at-k"
status: "unread"
---
# Anomaly Detection

```mermaid
flowchart LR
    START["Rare Event Detection"] --> LBL{"Plentiful Reliable Labels & Known Signatures?"}
    LBL -->|"Yes"| SUP["Supervised Classifier (XGBoost + scale_pos_weight + PR-AUC)"]
    LBL -->|"No (Scarce Labels / Novel Threats)"| GEOM{"Data Geometry & Scale?"}
    GEOM -->|"High-Dim Tabular, Fast Default"| IF["Isolation Forest (Path Length c(n))"]
    GEOM -->|"Varying Cluster Densities (Local Pockets)"| LOF["Local Outlier Factor (lrd Ratio)"]
    GEOM -->|"Unimodal Gaussian Ellipsoid"| MCD["Elliptic Envelope (Robust MCD Mahalanobis)"]
    GEOM -->|"Smooth Non-Linear Boundary, N < 20k"| OCSVM["One-Class SVM (RBF nu Margin)"]
    GEOM -->|"Images / Sequences / Telemetry"| AE["Autoencoder Reconstruction Error"]
```

## 1. The Problem & Intuition

Flagging fraud, hardware failures, or account takeovers looks like binary classification until you try training a classifier on real production logs. Two structural obstacles break standard supervised framing:
1. **Severe label scarcity & selection bias:** Positives might be `0.1%` of events, and your confirmed positives are only the attacks you *already caught*. Uncaught fraud sits inside the "normal" negative class, biasing supervised training.
2. **Novelty blindness:** A supervised model trained on last quarter's credential-stuffing signature gets high recall on that pattern and near-zero recall on a brand-new exploit.

**Unsupervised anomaly detection inverts the objective:** learn what **normal** looks like, then flag deviations. Every detector operationalizes "unusual" through one of four geometric mechanisms:
- **Isolation** (`Isolation Forest`): Easy to slice away from the bulk via few random axis splits.
- **Local density** (`LOF`): Sits in a markedly sparser neighborhood than its $k$ nearest neighbors.
- **Boundary / Margin** (`One-Class SVM`, `Elliptic Envelope`): Falls outside the learned normal support or ellipsoid.
- **Reconstruction** (`Autoencoder`): Fails to compress cleanly through a learned low-dimensional bottleneck.

> **Decision gate first:** If you already have thousands of clean positive labels and future anomalies resemble past ones, **use a supervised classifier with class weights**—it will beat unsupervised detectors decisively. Use unsupervised anomaly detection when labels are missing, delayed, or skewed toward yesterday's attacks—or run **both in a hybrid queue**.

## 2. First-Principles Mechanics

### Isolation Forest: Path Length Without Distance

**Isolation Forest** builds `n_estimators` random binary partition trees (`iTrees`), each grown on a small random subsample of size $\psi = 256$ (`max_samples=256`). At each internal node, pick a feature uniformly at random and split at a uniformly random threshold between the feature's current min and max.

Because anomalies are **few and different**, they sit in sparse edge regions and isolate in very few splits (`h(x)` small), while dense normal points require many splits (`h(x)` large). To make path length invariant to subsample size $\psi$, normalize average path length $\mathbb{E}[h(x)]$ by the average unsuccessful Binary Search Tree search depth $c(\psi)$:
$$c(\psi) = 2H(\psi - 1) - \frac{2(\psi - 1)}{\psi}, \qquad H(k) = \sum_{i=1}^k \frac{1}{i} \approx \ln k + 0.5772$$
The anomaly score is:
$$s(x, \psi) = 2^{-\frac{\mathbb{E}[h(x)]}{c(\psi)}} \in (0, 1]$$
- **$s \to 1$** ($\mathbb{E}[h(x)] \ll c(\psi)$): Strong anomaly.
- **$s \approx 0.5$** ($\mathbb{E}[h(x)] \approx c(\psi)$): Normal bulk point.
- **$s < 0.5$** ($\mathbb{E}[h(x)] > c(\psi)$): Deep inside a dense core.

Crucially, Isolation Forest **computes zero pairwise distances**, keeping complexity $O(T \psi \log \psi)$ at training and $O(T \log \psi)$ per scored row—fast and scale-invariant on tabular data even at $d = 50$–$200$ (provided columns aren't dominated by pure noise).

### Local Outlier Factor (LOF): Relative Reachability Density

Global detectors miss **local anomalies**—points that sit within normal global ranges yet violate a tight local cluster (e.g., a `200`-ms query inside a `10`-ms cache cluster while batch jobs regularly take `2,000` ms). **LOF** compares each point's local density to its $k$ neighbors:
1. Define symmetric-smoothed **reachability distance** $\text{reach-dist}_k(A, B) = \max\{k\text{-dist}(B),\, d(A, B)\}$ (preventing statistical jitter when neighbors sit very close).
2. Define **local reachability density**: $\text{lrd}_k(A) = \left(\frac{\sum_{B \in N_k(A)} \text{reach-dist}_k(A, B)}{|N_k(A)|}\right)^{-1}$.
3. Compute the density ratio:
$$\text{LOF}_k(A) = \frac{1}{|N_k(A)|} \sum_{B \in N_k(A)} \frac{\text{lrd}_k(B)}{\text{lrd}_k(A)}$$
$\text{LOF} \approx 1$ indicates density matching neighbors; $\text{LOF} \gg 1$ flags a local sparse outlier. Note `scikit-learn`'s mode distinction: `novelty=False` (`fit_predict` only on static data) vs. `novelty=True` (`fit` on clean baseline, then `predict` unseen production points).

### Boundary & Parametric Detectors: One-Class SVM & Elliptic Envelope

- **One-Class SVM (Schölkopf):** Maps scaled features via an RBF kernel and learns the maximum-margin hyperplane separating normal data from the origin. Parameter $\nu \in (0, 1]$ acts simultaneously as an **upper bound on the training outlier fraction** and a **lower bound on the fraction of support vectors**. Flexible for smooth non-linear boundaries, but $O(n^2)$–$O(n^3)$ Gram matrix scaling restricts use past $n \approx 20{,}000$.
- **Elliptic Envelope (Robust Mahalanobis):** Standard Mahalanobis distance $D_M(x) = \sqrt{(x - \mu)^\top \Sigma^{-1} (x - \mu)}$ accounts for feature correlations, **but naive sample $\mu, \Sigma$ get dragged toward extreme outliers** ("masking effect"). Elliptic Envelope fits $\mu, \Sigma$ via **Minimum Covariance Determinant (MCD)**—finding the purest core subset (e.g., `75%` of points) with smallest covariance determinant so outliers cannot disguise themselves. Strong when normal data is unimodal Gaussian; invalid on multimodal clusters.

| Method | Mechanism | Handles Varying Density? | Scaling Limit | Feature Scaling Required? |
|---|---|---|---|---|
| **Isolation Forest** | Random split path length $c(\psi)$ | Weak (global splits miss local pockets) | $O(n \log \psi)$ — scales to millions | No (rank/interval invariant) |
| **LOF** | Neighbor local reachability ratio | **Yes** (relative density) | $O(n^2)$ or k-d tree $O(n \log n)$ at low $d$ | **Yes** (Euclidean distance) |
| **One-Class SVM** | Kernel margin from origin ($\nu$) | Moderate (via RBF $\gamma$) | $O(n^2)$–$O(n^3)$ — cap at $n \lesssim 20\text{k}$ | **Yes** |
| **Elliptic Envelope** | Robust MCD Mahalanobis distance | No (single unimodal ellipsoid) | $O(n d^2 + d^3)$ — moderate $d$ | Invariant to linear scaling, breaks on non-Gaussian |
| **Autoencoder** | Bottleneck reconstruction MSE | Depends on bottleneck capacity | Neural GPU / batch training | **Yes** |

## 3. Worked Numerical / Trace Example

### Part A — Isolation Forest $c(n)$ & Score Separation Without Distances

Consider $n = 6$ 1D latency values in milliseconds: `{2, 3, 4, 5, 6, 30}`. Clearly `30` is anomalous.
1. **Normalize constant $c(6)$:**
   $$H(5) = 1 + \frac{1}{2} + \frac{1}{3} + \frac{1}{4} + \frac{1}{5} = \mathbf{2.2833}$$
   $$c(6) = 2(2.2833) - \frac{2(5)}{6} = 4.5667 - 1.6667 = \mathbf{2.900}$$
2. **Expected isolation path lengths:**
   - **Point `30`:** On the root split over `[2, 30]`, any random threshold in `(6, 30]` isolates `30` immediately—probability $\frac{30 - 6}{28} = \mathbf{85.7\%}$ of isolating in **1 split** ($\mathbb{E}[h(30)] \approx 1.2$, say `h = 1` in a typical tree).
   - **Point `4` (bulk center):** Root split at `15` $\to$ `{2,3,4,5,6}`; split at `3.5` $\to$ `{4,5,6}`; split at `5.5` $\to$ `{4,5}`; split at `4.5` $\to$ `{4}` isolated at **depth `4`**.
3. **Normalized scores:**
   $$s(30, 6) = 2^{-1.0 / 2.900} = 2^{-0.345} = \mathbf{0.787} \quad (\text{anomaly})$$
   $$s(4, 6) = 2^{-4.0 / 2.900} = 2^{-1.379} = \mathbf{0.384} \quad (\text{dense core})$$
Notice that `30` was separated purely because its wide gap `(6, 30]` absorbs random cuts—**zero distances computed**.

### Part B — Why Robust MCD Beats Naive Mahalanobis (Masking Effect)

Suppose `5` clean transactions are `{10, 11, 12, 13, 14}` and `1` fraudulent transaction is `50`:
- **Naive sample mean & std** (corrupted by `50`): $\hat{\mu} = \frac{110}{6} = 18.33$, $\hat{s} = \mathbf{15.56}$. Under a naive $3\sigma$ rule, the fraud's z-score is $\frac{50 - 18.33}{15.56} = \mathbf{2.03\sigma < 3\sigma}$—the outlier **masks itself** by inflating variance!
- **Robust MCD core** (selecting tightest core subset `{10, 11, 12, 13, 14}`): $\mu_{\text{MCD}} = 12.0$, $\sigma_{\text{MCD}} = 1.58$. Now `50` scores $\frac{50 - 12.0}{1.58} = \mathbf{24.0\sigma}$—impossible to mask.

## 4. Minimal Production / Reference Pattern

```python
from __future__ import annotations

import numpy as np
from sklearn.datasets import make_blobs
from sklearn.ensemble import IsolationForest
from sklearn.metrics import average_precision_score
from sklearn.neighbors import LocalOutlierFactor
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import StandardScaler


def evaluate_anomaly_detectors(alert_budget_k: int = 15) -> dict[str, dict[str, float]]:
    """Rank anomalies with Isolation Forest and LOF, evaluating PR-AUC and Precision@k."""
    rng = np.random.default_rng(42)

    # Clean training baseline (unlabeled normal regime)
    X_train_normal, _ = make_blobs(
        n_samples=600, centers=[[0.0, 0.0], [5.0, 5.0]], cluster_std=[0.6, 1.4], random_state=42
    )

    # Evaluation stream: 400 normal points + 15 injected anomalies (global + local)
    X_test_normal, _ = make_blobs(
        n_samples=400, centers=[[0.0, 0.0], [5.0, 5.0]], cluster_std=[0.6, 1.4], random_state=99
    )
    X_anomalies = np.vstack(
        [
            rng.uniform(low=-6.0, high=-3.0, size=(10, 2)),  # global outliers
            np.array([[2.2, 2.2], [2.4, 2.0], [1.9, 2.3], [2.1, 1.8], [2.3, 2.4]]),  # local pocket
        ]
    )
    X_eval = np.vstack([X_test_normal, X_anomalies])
    y_eval = np.hstack([np.zeros(len(X_test_normal), dtype=int), np.ones(len(X_anomalies), dtype=int)])

    detectors = {
        # Note: threshold using continuous scores + alert_budget_k, not blind contamination guesses
        "isolation_forest": IsolationForest(n_estimators=200, max_samples=256, random_state=42),
        "lof_novelty": Pipeline(
            [
                ("scale", StandardScaler()),
                ("lof", LocalOutlierFactor(n_neighbors=20, novelty=True)),
            ]
        ),
    }

    report: dict[str, dict[str, float]] = {}
    for name, model in detectors.items():
        model.fit(X_train_normal)
        # score_samples returns higher=normal in sklearn; negate so higher=more anomalous
        anomaly_scores = -model.score_samples(X_eval)
        top_k_idx = np.argsort(anomaly_scores)[-alert_budget_k:]
        precision_at_k = float(y_eval[top_k_idx].mean())
        pr_auc = float(average_precision_score(y_eval, anomaly_scores))
        report[name] = {
            f"precision_at_{alert_budget_k}": round(precision_at_k, 4),
            "pr_auc": round(pr_auc, 4),
        }
    return report


if __name__ == "__main__":
    print(evaluate_anomaly_detectors())
```

## 5. Failure Modes, Tradeoffs & Reality

| Failure Mode | Symptom | Root Cause | Fix |
|---|---|---|---|
| **Misreading `contamination` as model tuning** | `contamination=0.05` floods analysts with `50x` false alerts when base rate is `0.1%` | `contamination` only sets the score percentile cutoff, not tree/density learning | Threshold `-score_samples(X)` by true base rate or analyst **alert budget $k$** |
| **Contaminated retraining loop** | Detector silently stops catching ongoing attacks after 6 months | Retraining on unfiltered traffic teaches the model that current attacks are normal | Exclude flagged/confirmed anomalies and compare against a clean reference set |
| **Global detector missing local anomalies** | Isolation Forest scores `0.48` on suspicious point wedged near tight cluster | Global random cuts miss density contrast between unequal clusters | Switch to **LOF** (`novelty=True`) or fit per-segment Isolation Forests |
| **Seasonality flagged every weekend** | Pager fires every Sunday 3 AM despite normal weekly traffic drop | Raw metrics lack temporal context | Deseasonalize residuals first or add cyclical hour/day features |
| **Evaluating with accuracy or ROC-AUC** | `99.9%` accuracy and `0.97` ROC-AUC while precision at top alerts is `4%` | Vast true-negative pool inflates accuracy and masks FPs in ROC-AUC | Evaluate strictly with **Precision@k**, **Recall@alert-budget**, and **PR-AUC** |

**What breaks first in practice:** **Thresholding by guessed `contamination`, uncleaned retraining, and alert storms.** In production, an incident causes `5,000` correlated rows to breach threshold simultaneously—deduplicate/group alerts by entity/incident window, rank alerts by score so analysts work the top-$k$ queue, and feed confirmed hits into a companion supervised classifier.

## 6. Interview Angles

### [Easy] Why not just train a standard XGBoost classifier on your labeled fraud or outage logs?
- **Answer:** When you have thousands of reliable, representative positive labels and attacks repeat familiar patterns, a supervised classifier with `scale_pos_weight` **should** be your primary detector because it directly learns precision boundaries. However, real rare-event logs suffer from **selection bias** (labels only reflect anomalies you caught) and **novelty blindness** (new attack vectors look nothing like historical positives). Unsupervised detection models *normal* behavior and flags deviations, providing zero-day coverage that complements supervised models in a hybrid queue.
- **Cross-questions to expect:**
  - *If unsupervised training needs no labels, do you need labels at all?* → Yes, for **evaluation and thresholding**: without a small labeled audit set (e.g., analyst reviews of top-$k$ alerts), you cannot measure Precision@k or detect silent model staleness.
  - *How do supervised and unsupervised models work together in production?* → Union top-ranked alerts from a supervised classifier (high precision on known signatures) and an unsupervised detector (recall on novel patterns), logging confirmed unsupervised hits to grow future supervised training data.
- **Trap:** Claiming unsupervised anomaly detection beats supervised XGBoost when clean positive labels already exist—it almost never does on known patterns.

### [Medium] Explain how Isolation Forest assigns anomaly scores without computing any distance metric, and when it still fails.
- **Answer:** Each tree in Isolation Forest draws a subsample ($\psi = 256$) and recursively picks a random feature and random split value until every point is isolated in its own leaf. Anomalies are sparse and distinct, so random splits isolate them in short paths $h(x)$, whereas dense-bulk points need deep trees. Averaging path lengths across trees and normalizing by $c(\psi) = 2H(\psi-1) - 2(\psi-1)/\psi$ yields $s(x, \psi) = 2^{-\mathbb{E}[h(x)]/c(\psi)} \in (0, 1]$, where $s \to 1$ indicates an anomaly. Because no pairwise distances are computed, it scales in $O(n \log \psi)$ and resists moderate high dimensionality. It fails on **local density anomalies** (where a point sits near a tight cluster in globally normal ranges—use **LOF**) and when hundreds of **pure noise / one-hot columns** dilute random feature selection.
- **Cross-questions to expect:**
  - *Why is `max_samples=256` kept small instead of using all $10^6$ rows per tree?* → Large subsamples cause **swamping** (normal points crowding near anomalies) and **masking** (dense anomaly clusters hiding each other), increasing tree depth unnecessarily; $\psi = 256$ isolates global structure cleanly and fast.
  - *Why normalize by $c(\psi)$?* → Raw path length grows logarithmically with subsample size $\psi$; dividing by the theoretical BST average $c(\psi)$ maps scores onto a consistent `[0, 1]` scale across sample sizes.
- **Trap:** Saying "Isolation Forest flags points that are far away in Euclidean space"—distance is never calculated; the mechanism is **ease of partition**.

### [Medium] Your anomaly detector flags 5% of transactions when true fraud is 0.1%. What went wrong?
- **Answer:** `contamination=0.05` was left at a guessed placeholder. In `scikit-learn`, `contamination` does **not** alter how trees or densities are learned—it simply sets the score cutoff at the top `5%` quantile of training scores. When real fraud is `0.1%`, forcing `5%` flags caps theoretical precision at `0.1% / 5% = 2%`, burying analysts under `49` false alarms per true hit. Fix by ignoring `contamination` (`"auto"` or unused), taking continuous `-score_samples(X)`, and thresholding directly by **analyst review capacity** (e.g., top `300` scores/day) or a calibrated Precision@k target.
- **Cross-questions to expect:**
  - *What if the score distribution has no clean bimodal gap between normal and anomalous?* → Normal in practice; ship a **ranked queue** sorted by anomaly score rather than a brittle binary rule.
  - *How do you evaluate two detectors if you can only afford 200 analyst reviews per week?* → Measure **Precision@200** (and Recall@200 on injected/audited positives) rather than ROC-AUC, which averages across irrelevant low-score thresholds.
- **Trap:** Tuning `contamination` as if it improves the underlying ranking—it only slides the threshold along the precision-recall tradeoff.

### [Hard] An Isolation Forest ran reliably for 6 months, then confirmed fraud hits plummeted to zero—yet daily alert volume stayed completely flat. Diagnose why.
- **Answer:** Flat alert volume is the smoking gun: with a fixed `contamination` quantile cutoff, the detector emits a constant fraction of alerts by construction regardless of whether real attacks are rising or the model is broken. Four root causes, ranked by likelihood: (1) **Contaminated retraining**—a scheduled pipeline retrained on recent production traffic containing unflagged attacks, absorbing them as "normal"; (2) **Adversarial adaptation**—attackers paced transaction amounts/velocities below detection splits; (3) **Upstream feature breakage**—a key feature silently became null/constant (`0`), flattening scores into random tie-breaking; (4) **Normal covariate drift**—legitimate user traffic shifted (new product launch), pushing normal spikes above old fraud scores. First diagnostic: score a frozen **6-month-old labeled benchmark** with the live model—if old attacks pass too, the model/pipeline degraded (causes 1 or 3); if old attacks still trigger high scores, attackers shifted (cause 2) or normal traffic moved (cause 4).
- **Cross-questions to expect:**
  - *How do you prevent contaminated retraining permanently?* → Exclude all flagged/confirmed-positive rows and unreviewed dispute windows from retraining snapshots, maintain a clean golden validation set, and gate promotion on Precision@k over that golden set.
  - *What monitoring alert catches this within 24 hours instead of 6 months?* → Track **confirmed-hit rate (Precision@k)**, **score distribution PSI**, and per-feature null/constant rates—never alert volume alone.
- **Trap:** Immediately clicking "retrain on last month's data"—retraining on contaminated logs is the most common cause of the failure.

## 7. Takeaways & Connections

- **Choose unsupervised detection only when labels fail you:** Use supervised GBDTs when clean representative labels exist; pair both in a hybrid queue for novel threat coverage.
- **Match detector to anomaly geometry:** Isolation Forest for fast global tabular isolation, LOF for local multi-density pockets, Elliptic Envelope (MCD) for Gaussian ellipsoids, and Autoencoders for complex sequential/image signals.
- **Treat threshold as an operational alert budget:** Never evaluate with accuracy or tune `contamination` blindly—rank by continuous score and track Precision@k and PR-AUC.
- **Previous / Next:** [Hyperparameter Optimization](08-hyperparameter-optimization.md) covers tuning budgets; [Clustering & Unsupervised Learning](05-clustering-and-unsupervised.md) connects DBSCAN `-1` noise and GMM tails to outlier scoring.
- **Related:** [Imbalanced Data](../02-data/06-imbalanced-data.md) and [ML Evaluation Metrics](../04-evaluation/01-classification-regression-ranking-metrics.md) cover supervised extreme-imbalance handling and PR-AUC; [Autoencoders & VAEs](../08-generative/01-autoencoders-and-vaes.md) and [Time Series](../07-domains/06-time-series-anomaly-and-drift.md) cover reconstruction-based and temporal anomaly detectors; [Fraud Detection Case Study](../13-system-design/cases/05-fraud-detection.md) and [Real-Time Anomaly Detection (EA)](../15-interview-prep/ea/sde2-handbook/condensed/16-anomaly-detection.md) design end-to-end streaming pipelines.
