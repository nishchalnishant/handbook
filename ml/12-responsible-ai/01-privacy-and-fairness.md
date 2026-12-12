---
module: "12 — Responsible AI"
topic: "Privacy and Fairness"
subtopic: "Fairness Impossibility, Differential Privacy, DP-SGD, Machine Unlearning, and Federated SecAgg"
prerequisites: ["../04-evaluation/04-calibration-and-uncertainty.md", "../04-evaluation/05-model-interpretation.md"]
difficulty: "intermediate"
tags: ["fairness", "impossibility-theorem", "differential-privacy", "dp-sgd", "federated-learning", "secagg", "unlearning"]
status: "unread"
---
# Privacy and Fairness in Machine Learning

```mermaid
flowchart TD
    RISK["Responsible AI Risk"] --> AXIS{"Primary Failure Surface?"}
    AXIS -->|"Disparate Harm Across Groups"| FAIR["Fairness Pipeline Audit"]
    AXIS -->|"Training Data Exposure / Erasure"| PRIV["Privacy & Unlearning Controls"]
    FAIR --> F1["Define Harm -> Pick Metric (EO / Calibration / DP)"]
    F1 --> F2["Impossibility Check (Base Rates Differ?)"]
    F2 --> F3["Match Fix to Source: Data / Objective / Threshold"]
    PRIV --> P1["Formal Epsilon-Delta DP (Laplace / DP-SGD)"]
    PRIV --> P2["Federated Learning + Secure Aggregation (SecAgg)"]
    PRIV --> P3["Machine Unlearning (SISA Shards / Influence)"]
```

## 1. The Problem & Intuition

Standard empirical risk minimization (ERM) optimizes average loss over a dataset, which creates two predictable real-world failures even when engineers act in good faith:

1. **Fairness collapse via proxies and underrepresentation:** Removing protected columns (`race`, `gender`) does not remove bias. In segregated cities, ZIP code, school name, and spending behavior correlate strongly with protected attributes, so ERM reconstructs the protected signal through proxies. Simultaneously, optimizing aggregate accuracy allows a model to perform brilliantly on a 90% majority while failing 30%+ of a minority subgroup.
2. **Privacy leakage through memorization and gradients:** Removing names and SSNs does not anonymize data—Latanya Sweeney showed 87% of US residents are uniquely identified by just `{ZIP, DOB, sex}`, and Netflix's "anonymized" ratings were re-identified via IMDb links. Worse, trained ML weights and gradient updates themselves memorize rare training records, exposing individuals to membership inference and training-data extraction attacks.

**The core insight:** both fairness and privacy require **formal mathematical specifications** rather than ad-hoc column deletions. You cannot satisfy every fairness criterion simultaneously when group base rates differ, and you cannot guarantee privacy without bounding single-record sensitivity and adding calibrated noise.

---

## 2. First-Principles Mechanics

### Fairness Metrics & The Kleinberg / Chouldechova Impossibility Theorem

Let $A \in \{0, 1\}$ be a protected attribute, $Y \in \{0, 1\}$ the true outcome, $\hat{Y} \in \{0, 1\}$ the binary decision, and $S \in [0, 1]$ the predicted risk score.

| Criterion | Formal Definition | What It Protects | Blind Spot |
|---|---|---|---|
| **Demographic Parity (DP)** | $P(\hat{Y}=1 \mid A=0) = P(\hat{Y}=1 \mid A=1)$ | Equal selection/approval rate across groups | Ignores true base-rate differences; forces unqualified approvals or qualified denials |
| **Equalized Odds (EO)** | $P(\hat{Y}=1 \mid Y=y, A=0) = P(\hat{Y}=1 \mid Y=y, A=1)$ for $y \in \{0,1\}$ | Equal TPR **and** equal FPR across groups | Incompatible with Calibration when base rates differ |
| **Equal Opportunity** | $P(\hat{Y}=1 \mid Y=1, A=0) = P(\hat{Y}=1 \mid Y=1, A=1)$ | Equal TPR for qualified positives (e.g., medical screening) | Allows unequal FPRs on negatives |
| **Calibration (Predictive Parity)** | $P(Y=1 \mid S=p, A=a) = p$ for all $a, p$ | Score $0.7$ means $70\%$ true positive rate in every group | Allows drastically different FPR/FNR across groups |

**Why three natural criteria cannot coexist (Chouldechova 2017 / Kleinberg et al. 2016):**
For any binary classifier with positive predictive value $\text{PPV} = P(Y=1 \mid \hat{Y}=1)$ and group base rate $p = P(Y=1)$, Bayes' rule links $\text{FPR}$, $\text{FNR}$, $\text{PPV}$, and $p$ through an exact algebraic identity:

$$\text{FPR} = \frac{p}{1 - p} \cdot \frac{1 - \text{PPV}}{\text{PPV}} \cdot (1 - \text{FNR})$$

If a score is **calibrated** ($\text{PPV}_0 = \text{PPV}_1$ at the decision threshold) and error rates are equalized ($\text{FPR}_0 = \text{FPR}_1$ and $\text{FNR}_0 = \text{FNR}_1$), the equation forces $\frac{p_0}{1 - p_0} = \frac{p_1}{1 - p_1} \implies p_0 = p_1$ (unless the classifier is perfect: $\text{FPR} = \text{FNR} = 0$ and $\text{PPV} = 1$). Whenever historical base rates differ, engineering teams must explicitly choose which error parity to enforce—matching mitigation to the harm's origin (**pre-processing** reweighting/label cleaning for biased data, **in-processing** Lagrangian/adversarial penalties for biased objectives, **post-processing** per-group thresholds or reject-option deferral).

### $(\varepsilon, \delta)$-Differential Privacy, Laplace Mechanism & DP-SGD

A randomized mechanism $\mathcal{M}$ satisfies $(\varepsilon, \delta)$-Differential Privacy if for all neighboring datasets $D, D'$ differing in a single record and any measurable output set $\mathcal{S}$:

$$P[\mathcal{M}(D) \in \mathcal{S}] \le e^{\varepsilon} \cdot P[\mathcal{M}(D') \in \mathcal{S}] + \delta$$

For a scalar query $f(D)$ with global $\ell_1$ sensitivity $\Delta f = \max_{D, D'} |f(D) - f(D')|$, the **Laplace mechanism** adds $\text{Lap}(\Delta f / \varepsilon)$ noise (pure $\varepsilon$-DP, $\delta = 0$).

To train neural networks privately, **DP-SGD** (Abadi et al., 2016) modifies every minibatch step $t$ of size $B$:
1. Compute **per-sample gradients** $g_i = \nabla_\theta \ell(\theta, x_i)$ (never averaged first).
2. **Clip** each gradient's $\ell_2$ norm to threshold $C$: $\bar{g}_i = g_i / \max\!\left(1, \frac{\|g_i\|_2}{C}\right)$. This bounds any single record's sensitivity in the sum to $2C$ (or $C$ under replacement).
3. **Add calibrated Gaussian noise** to the summed clipped gradients before dividing by $B$:
   $$\tilde{g} = \frac{1}{B}\left(\sum_{i=1}^B \bar{g}_i + \mathcal{N}\!\left(0,\; \sigma^2 C^2 I\right)\right)$$
4. Track cumulative privacy spend $(\varepsilon, \delta)$ across $T$ steps via **Rényi DP / Moments Accountant** ($\varepsilon$ scales as $O(q \sqrt{T \ln(1/\delta)} / \sigma)$ for sampling ratio $q = B/N$—much tighter than naive $T \cdot \varepsilon_{\text{step}}$ composition). Note: hyperparameter tuning runs also consume privacy budget!

### Machine Unlearning & Federated Learning with SecAgg

- **Machine Unlearning (GDPR Art. 17):** Deleting a user's database row leaves their gradient imprint in model weights. **Exact retraining** is $O(\text{full run})$ per request; **influence-function approximations** give fast unverified weight adjustments; **SISA (Sharded, Isolated, Sliced, and Aggregated)** trains $K$ isolated sub-models on disjoint data shards and averages predictions, cutting exact erasure retrain cost to $1/K$ of the dataset.
- **Federated Learning (FedAvg + SecAgg):** Clients compute $E$ local SGD steps on private data and ship weight deltas $\Delta w_k$ to an aggregator ($w_{t+1} = w_t + \sum_k \frac{n_k}{n} \Delta w_k$). Raw gradients still leak data via gradient-inversion attacks, and non-IID client distributions cause **client drift** (mitigated by **FedProx** proximal penalty $\frac{\mu}{2}\|w - w_t\|^2$ or **SCAFFOLD** control variates). **Secure Aggregation (SecAgg)** pairs clients with canceling cryptographic masks ($r_{ij} = -r_{ji}$) so the server observes *only* $\sum_k \Delta w_k$, never any individual client update, even under client dropouts.

---

## 3. Worked Numerical / Trace Example

### Part A: Chouldechova Impossibility Numerical Trace

Suppose a loan/risk model is **calibrated** at decision threshold $\tau$ so that flagged applicants in both Group A ($p_A = 0.40$ base rate) and Group B ($p_B = 0.20$ base rate) have identical positive predictive value $\text{PPV} = 0.60$, and identical false negative rate $\text{FNR} = 0.25$ ($\text{TPR} = 0.75$). Let us evaluate 1,000 applicants from each group:

- **Group A ($p_A = 0.40$, 400 true positives, 600 true negatives):**
  - $\text{TP}_A = 0.75 \times 400 = 300$, $\text{FN}_A = 100$.
  - Since $\text{PPV}_A = \frac{\text{TP}_A}{\text{TP}_A + \text{FP}_A} = 0.60 \implies \frac{300}{300 + \text{FP}_A} = 0.60 \implies \text{FP}_A = \mathbf{200}$.
  - False Positive Rate: $\text{FPR}_A = \frac{200}{600} = \mathbf{33.3\%}$ (formula check: $\frac{0.4}{0.6}\cdot\frac{0.4}{0.6}\cdot 0.75 = \frac{1}{3}$).

- **Group B ($p_B = 0.20$, 200 true positives, 800 true negatives):**
  - $\text{TP}_B = 0.75 \times 200 = 150$, $\text{FN}_B = 50$.
  - Since $\text{PPV}_B = 0.60 \implies \frac{150}{150 + \text{FP}_B} = 0.60 \implies \text{FP}_B = \mathbf{100}$.
  - False Positive Rate: $\text{FPR}_B = \frac{100}{800} = \mathbf{12.5\%}$ (formula check: $\frac{0.2}{0.8}\cdot\frac{0.4}{0.6}\cdot 0.75 = \frac{1}{8}$).

**Takeaway:** Calibration ($\text{PPV}=0.60$) + Equal Opportunity ($\text{FNR}=0.25$) mathematically **forces** $\text{FPR}_A = 33.3\%$ vs. $\text{FPR}_B = 12.5\%$ ($2.67\times$ higher false-positive rate on Group A)! To equalize $\text{FPR}$ as well, you must break calibration.

### Part B: Laplace DP & DP-SGD Sensitivity Trace

1. **Laplace Income Mean:** $N = 10{,}000$ salaries clipped to $[0, 200{,}000]$. Adding/removing one person changes the mean by at most $\Delta f = \frac{200{,}000}{10{,}000} = \mathbf{20}$. At $\varepsilon = 1.0$, Laplace scale $b = \Delta f / \varepsilon = 20$ ($\text{std} = \sqrt{2}\,b \approx \mathbf{28.3}$)—virtually invisible relative to a USD 70,000 mean while guaranteeing $P[\mathcal{M}(D) \in S] \le e^1 P[\mathcal{M}(D') \in S]$.
2. **DP-SGD Step:** Suppose batch size $B = 256$, clip norm $C = 1.0$, noise multiplier $\sigma = 1.1$, and two per-sample gradients have norms $\|g_1\|_2 = 4.0$ and $\|g_2\|_2 = 0.5$.
   - $g_1$ scales down by $C / \|g_1\|_2 = 1.0 / 4.0 = \mathbf{0.25}$; $g_2$ scales by $\min(1, 1.0 / 0.5) = \mathbf{1.0}$ (unchanged).
   - Gaussian noise standard deviation added to the batch sum per coordinate is $\sigma C = 1.1$, so after dividing by $B = 256$, per-coordinate noise std on the average gradient is $\frac{1.1}{256} \approx \mathbf{0.0043}$. Increasing $B$ shrinks noise std as $1/B$!

---

## 4. Minimal Production / Reference Pattern

```python
from __future__ import annotations

import numpy as np


def group_fairness_metrics(
    y_true: np.ndarray, y_prob: np.ndarray, group: np.ndarray, threshold: float = 0.5
) -> dict[int, dict[str, float]]:
    """Compute selection rate (DP), TPR, FPR, and PPV per binary group."""
    y_pred = (y_prob >= threshold).astype(int)
    report: dict[int, dict[str, float]] = {}
    for g in (0, 1):
        mask = group == g
        yt, yp = y_true[mask], y_pred[mask]
        pos = yt == 1
        neg = yt == 0
        tp = int(np.sum((yp == 1) & pos))
        fp = int(np.sum((yp == 1) & neg))
        report[g] = {
            "base_rate": float(np.mean(yt)),
            "selection_rate": float(np.mean(yp)),
            "tpr": float(tp / max(int(np.sum(pos)), 1)),
            "fpr": float(fp / max(int(np.sum(neg)), 1)),
            "ppv": float(tp / max(tp + fp, 1)),
        }
    return report


def dp_sgd_step(
    per_sample_grads: np.ndarray,
    clip_norm: float,
    noise_multiplier: float,
    rng: np.random.Generator,
) -> np.ndarray:
    """One DP-SGD gradient aggregation step over [B, D] per-sample gradients."""
    batch_size = per_sample_grads.shape[0]
    norms = np.linalg.norm(per_sample_grads, axis=1, keepdims=True)
    scale = np.minimum(1.0, clip_norm / np.maximum(norms, 1e-12))
    clipped_sum = np.sum(per_sample_grads * scale, axis=0)
    noise = rng.normal(loc=0.0, scale=noise_multiplier * clip_norm, size=clipped_sum.shape)
    return (clipped_sum + noise) / float(batch_size)


def laplace_private_mean(values: np.ndarray, lower: float, upper: float, epsilon: float, rng: np.random.Generator) -> float:
    """Release an epsilon-DP bounded sample mean via the Laplace mechanism."""
    if epsilon <= 0.0:
        raise ValueError("epsilon must be positive")
    clipped = np.clip(values, lower, upper)
    sensitivity = (upper - lower) / float(len(clipped))
    noise = float(rng.laplace(loc=0.0, scale=sensitivity / epsilon))
    return float(np.mean(clipped)) + noise


if __name__ == "__main__":
    rng = np.random.default_rng(42)
    # Demonstrate Chouldechova numerical example
    y_t = np.array([1]*400 + [0]*600 + [1]*200 + [0]*800)
    grp = np.array([0]*1000 + [1]*1000)
    y_p = np.array([0.8]*300 + [0.2]*100 + [0.8]*200 + [0.2]*400 + [0.8]*150 + [0.2]*50 + [0.8]*100 + [0.2]*700)
    print("Fairness audit:", group_fairness_metrics(y_t, y_p, grp, threshold=0.5))

    grads = rng.normal(0.0, 2.0, size=(256, 16))
    priv_grad = dp_sgd_step(grads, clip_norm=1.0, noise_multiplier=1.1, rng=rng)
    print("DP-SGD grad L2 norm:", round(float(np.linalg.norm(priv_grad)), 4))
    incomes = rng.uniform(30_000, 120_000, size=10_000)
    print("True mean:", round(float(incomes.mean()), 2), "DP mean:", round(laplace_private_mean(incomes, 0, 200_000, 1.0, rng), 2))
```

---

## 5. Failure Modes, Tradeoffs & Reality

| Failure Mode | Symptom | Root Cause | Fix |
|---|---|---|---|
| **Fairness through unawareness** | Protected column removed, yet approval disparity stays huge | Proxy features (ZIP, college, browser) correlate with protected attributes | Retain protected attributes *in audit sets* to measure subgroup FPR/TPR/calibration directly |
| **Chasing all 3 fairness metrics** | Endless threshold search fails to equalize PPV, FPR, and FNR | Base rates differ across groups (Kleinberg/Chouldechova impossibility) | Pick the criterion matching the domain harm (e.g., Equal Opportunity in screening) and document tradeoff |
| **DP theater ($\varepsilon = 100$ or unclipped)** | Claims "DP-protected" while MIA attack AUC remains $> 0.75$ | $e^{100} \approx 2.7 \times 10^{43}$ offers zero bound, or clipping omitted | Enforce $\varepsilon \in [1, 8]$ with Rényi DP accountant including hyperparameter search runs |
| **Non-IID federated divergence** | Global FedAvg accuracy drops below single-hospital baselines | Client datasets have skewed priors causing local weights to drift apart | Add **FedProx** proximal regularization or **SCAFFOLD** variates; run warm-start pretraining |
| **False GDPR erasure compliance** | Deleting user DB row while model weights still memorize PII | Weights retain training influence; exact retrain is too slow at scale | Use **SISA sharded training** for verifiable bounded-cost erasure + MIA audit verification |

**What breaks first in practice:** **evaluating only aggregate metrics and forgetting feedback loops.** A lending or policing model with 0.92 aggregate AUC can have $3\times$ higher false-positive harm on an underrepresented slice—and once deployed, its predictions alter which future data gets collected, amplifying the skew across retraining cycles unless disaggregated monitoring runs continuously.

---

## 6. Interview Angles

### [Easy] Why doesn't dropping protected attributes like race or gender make a model fair?
Real-world features are correlated with protected attributes through historical segregation and socioeconomic patterns—ZIP code, name distributions, device tiers, and credit history length act as **proxies**. Any flexible model trained to predict an outcome correlated with those signals reconstructs the protected attribute internally. Worse, deleting the protected attribute from evaluation data blinds you to subgroup error disparities. Fairness requires **disaggregated subgroup auditing** and causal/harm-aligned mitigation, not "fairness through unawareness."

**Cross-questions to expect:**
- *If you keep protected attributes to audit fairness, can you legally use them at inference time?* — Often no (e.g., US ECOA credit scoring bars explicit protected inputs), which constrains post-processing group-specific thresholds and favors pre/in-processing or proxy-feature removal.
- *What is the difference between Equal Opportunity and Demographic Parity?* — Equal Opportunity equalizes TPR among truly qualified individuals ($Y=1$); Demographic Parity forces equal overall positive prediction rates regardless of qualifications.

**Trap:** Conflating "removing a column" with removing its mutual information from the feature vector.

### [Medium] Explain the Kleinberg / Chouldechova impossibility theorem and how you navigated a COMPAS-style disagreement in practice.
When two demographic groups have unequal true base rates ($p_0 \neq p_1$) and the classifier is imperfect, Bayes' theorem ($\text{FPR} = \frac{p}{1-p}\frac{1-\text{PPV}}{\text{PPV}}(1-\text{FNR})$) proves you **cannot** simultaneously achieve (1) equal calibration ($\text{PPV}$), (2) equal $\text{FPR}$, and (3) equal $\text{FNR}$. In practice, you cannot ask an optimizer to satisfy all three; you define the **primary harm** with legal/product stakeholders first—e.g., equalizing TPR (Equal Opportunity) in cancer screening where missed positives are fatal, or Equalized Odds in punitive risk tools while documenting calibration tradeoffs—and pair automated decisions with human review on borderline scores.

**Cross-questions to expect:**
- *Could collecting "more unbiased training data" make all three metrics compatible?* — Only if the true underlying base rates become identical or the predictor becomes 100% accurate ($\text{FPR}=\text{FNR}=0$).
- *Where do you intervene if the unfairness comes from biased historical labels vs. small minority sample size?* — Biased labels require **pre-processing** (label auditing/reweighting); underrepresentation/objective skew calls for **in-processing** loss weighting or constrained optimization.

**Trap:** Saying "we used adversarial debiasing to satisfy calibration and equalized odds together"—it is mathematically impossible when base rates differ.

### [Hard] Design a privacy-preserving cross-hospital medical classifier under HIPAA/GDPR that supports both training confidentiality and user erasure requests.
Combine **Federated Learning + DP-SGD + SecAgg + SISA-style clustering**:
1. **No raw data movement:** Keep patient records inside hospital silos; run **FedAvg + FedProx** (handling non-IID hospital cohorts) so only masked model updates leave the premise.
2. **Confidentiality in transit & aggregation:** Wrap client updates in **Secure Aggregation (SecAgg)** so the central coordinator learns only the sum across $\ge K$ hospitals, blocking per-hospital gradient inversion attacks.
3. **Formal memorization bound:** Train locally with **DP-SGD** (per-sample gradient clipping $C$ + Gaussian noise $\sigma C$, tracked via Rényi DP accountant at $\varepsilon \le 3$, $\delta \le 10^{-5}$) and validate with **Membership Inference Attack (MIA)** audits.
4. **Right to erasure (GDPR Art. 17):** Partition hospitals/cohorts into **SISA shards** (ensemble of shard sub-models) so a patient erasure request only triggers retraining on that patient's small shard rather than the entire federation.

**Cross-questions to expect:**
- *Why isn't Federated Learning alone enough for privacy?* — Without SecAgg and DP-SGD, an honest-but-curious server observing raw client gradient updates can run gradient-inversion attacks to reconstruct individual patient images/records.
- *What breaks DP-SGD utility first when training a large model across hospitals?* — Noise scales with parameter dimension $\sqrt{d}$ and shrinks with batch fraction; fine-tuning compact adapters (LoRA) or last layers with DP-SGD preserves far more accuracy than full-parameter DP-SGD.

**Trap:** Claiming "Federated Learning = private" or forgetting that SecAgg alone protects *intermediate gradients* from the server while *DP-SGD* protects the final published weights from MIA.

---

## 7. Takeaways & Connections

- **Fairness is a value choice constrained by algebra:** Define the harm first, measure disaggregated TPR/FPR/PPV, and navigate Kleinberg/Chouldechova impossibility explicitly.
- **Privacy requires formal bounds:** Quasi-identifiers break naive anonymization; DP-SGD bounds single-record influence via per-sample clipping + calibrated noise + Rényi DP accounting.
- **Federated systems need defense-in-depth:** Pair FedProx (non-IID stability) with SecAgg (gradient confidentiality) and SISA (bounded-cost unlearning).
- **Interpretability & proxy auditing:** See [`../04-evaluation/05-model-interpretation.md`](../04-evaluation/05-model-interpretation.md) for SHAP/ALE feature-attribution methods; see [`../11-production-ml/03-model-governance.md`](../11-production-ml/03-model-governance.md) for GDPR Art. 17/22/33 operational workflows.
- **Next lesson:** [02 — Adversarial Robustness](02-adversarial-robustness.md).
