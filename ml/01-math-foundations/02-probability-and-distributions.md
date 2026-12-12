---
module: "01 — Math Foundations"
topic: "Probability and Distributions"
subtopic: "Bayes, MLE/MAP, Conjugates, LLN/CLT, Variance Decomposition & Information Theory"
prerequisites: ["01-linear-algebra-and-matrix-calculus.md"]
difficulty: "intermediate"
tags: ["probability", "bayes", "mle-map", "clt", "kl-divergence", "information-theory"]
status: "unread"
---
# Probability and Distributions

```mermaid
flowchart LR
    GEN["Generative Process (Counts, Rates, Sums)"] --> DIST["Distribution Choice (Bernoulli, Poisson, Beta, Normal)"]
    DIST -->|"Max likelihood"| MLE["MLE: argmax log P(D | theta)"]
    DIST -->|"+ Prior P(theta)"| MAP["MAP: MLE + Regularizer (L2 / L1)"]
    DIST -->|"Compare P vs Q"| INFO["Cross-Entropy H(p, q) = H(p) + D_KL(p || q)"]
```

## 1. The Problem & Intuition

Every machine learning output is a probabilistic claim under finite, noisy data. Yet teams repeatedly fall into three avoidable errors because they treat numbers as deterministic:
1. **Base-rate neglect:** Deploying a $98\%$-specific fraud detector onto traffic with $0.2\%$ prevalence and panicking when over $90\%$ of flagged alerts turn out to be legitimate customers.
2. **Distributional mismatch:** Modeling skewed server arrival counts with a Gaussian (predicting negative arrivals and underestimating tail spikes) or trusting small-sample MLE ($\hat{p} = 3/3 = 1.0$) with no shrinkage prior.
3. **Confusing loss functions:** Treating MSE, binary cross-entropy, and KL penalties in VAEs or DPO/RLHF as unrelated formulas instead of manifestations of maximum likelihood and information divergence.

Probability provides the calculus for belief updating under uncertainty, while information theory supplies the exact cost functions for learning distributions.

## 2. First-Principles Mechanics

### Probability Rules and Conditional Independence

Two foundational identities govern every probabilistic model: the **multiplication rule** $P(A \cap B) = P(A \mid B)P(B)$ and the **law of total probability** $P(B) = \sum_i P(B \mid A_i) P(A_i)$. Combining them produces **Bayes' theorem**:

$$P(\theta \mid D) = \frac{P(D \mid \theta) \, P(\theta)}{P(D)}$$

Notice a subtle distinction that breaks many feature-selection intuitions: **marginal independence does not imply conditional independence** (and vice versa). Two independent causes—say, battery failure and starter failure—become negatively correlated once you condition on their common effect ("car won't start"), a phenomenon called **explaining away** or **Berkson's collider bias**. Conversely, Naive Bayes assumes features are conditionally independent given the label $Y$: $P(Y \mid \mathbf{x}) \propto P(Y)\prod_i P(x_i \mid Y)$. Even when features correlate, Naive Bayes often ranks classes accurately because classification only needs the right $\arg\max$, not calibrated probabilities.

### Core Distributions by Generative Process

Match the generative mechanism before writing down a likelihood:

| Distribution | Support & Parameters | Mean | Variance | Generative Process & ML Role |
|---|---|---|---|---|
| **Bernoulli($p$)** | $\{0, 1\},\; p \in [0,1]$ | $p$ | $p(1-p)$ | Single binary outcome; logistic regression models $p = \sigma(w^T x)$ |
| **Binomial($n, p$)** | $\{0,\dots,n\}$ | $np$ | $np(1-p)$ | Successes in $n$ independent trials; test-set error count (Gaussian approx when $np, n(1-p) \ge 5$) |
| **Poisson($\lambda$)** | $\{0, 1, 2, \dots\},\; \lambda > 0$ | $\lambda$ | $\lambda$ | Rare independent arrivals per fixed interval; mean = variance (overdispersion $\implies$ Negative Binomial) |
| **Exponential($\lambda$)** | $[0, \infty),\; \lambda > 0$ | $1/\lambda$ | $1/\lambda^2$ | Waiting time between Poisson events; memoryless $P(X > s+t \mid X > s) = P(X > t)$ |
| **Beta($\alpha, \beta$)** | $[0, 1],\; \alpha, \beta > 0$ | $\frac{\alpha}{\alpha+\beta}$ | $\frac{\alpha\beta}{(\alpha+\beta)^2(\alpha+\beta+1)}$ | Distribution over probabilities/CTR; **conjugate prior** to Bernoulli/Binomial ($\alpha \leftarrow \alpha + k,\; \beta \leftarrow \beta + n - k$) |
| **Normal($\mu, \sigma^2$)** | $\mathbb{R},\; \sigma > 0$ | $\mu$ | $\sigma^2$ | Sum of many independent small shocks (CLT); Gaussian noise $\iff$ MSE likelihood |

### Covariance, Total Variance, LLN, and CLT

For random variables $X, Y$: $\mathbb{E}[aX + bY] = a\mathbb{E}[X] + b\mathbb{E}[Y]$ holds **even when $X$ and $Y$ are dependent**, whereas $\operatorname{Var}(X + Y) = \operatorname{Var}(X) + \operatorname{Var}(Y) + 2\operatorname{Cov}(X, Y)$. Pearson correlation $r = \operatorname{Cov}(X,Y)/(\sigma_X \sigma_Y) \in [-1, 1]$ captures **linear** co-movement only ($Y = X^2$ for symmetric $X$ has $r = 0$ despite deterministic dependence). Conditioning on another variable $X$ splits total variance cleanly via the **Law of Total Variance** (Eve's law):

$$\operatorname{Var}(Y) = \underbrace{\mathbb{E}[\operatorname{Var}(Y \mid X)]}_{\text{unexplained (within-group)}} + \underbrace{\operatorname{Var}(\mathbb{E}[Y \mid X])}_{\text{explained by } X}$$

As sample size $n$ grows, two theorems anchor all statistical evaluation:
- **Law of Large Numbers (LLN):** Sample averages converge in probability to the true expectation ($\bar{X}_n \xrightarrow{p} \mu$), ensuring empirical metrics stabilize with larger validation sets.
- **Central Limit Theorem (CLT):** Regardless of the underlying distribution's shape (provided finite variance $\sigma^2$ and independence), the standardized sample mean converges to a standard Normal:
  $$\frac{\bar{X}_n - \mu}{\sigma / \sqrt{n}} \xrightarrow{d} \mathcal{N}(0, 1)$$
  That $\sqrt{n}$ denominator explains why cutting confidence-interval width in half requires **$4\times$ the data**.

### MLE vs. MAP and Regularization as a Prior

**Maximum Likelihood Estimation (MLE)** chooses $\hat{\theta}_{\text{MLE}} = \arg\max_\theta \sum_i \log P(x_i \mid \theta)$. With small $n$, MLE overfits extreme observations. **Maximum A Posteriori (MAP)** adds a log-prior $\log P(\theta)$:

$$\hat{\theta}_{\text{MAP}} = \arg\max_\theta \left[\sum_{i=1}^n \log P(x_i \mid \theta) + \log P(\theta)\right]$$

- Assuming Gaussian noise $y_i \sim \mathcal{N}(w^T x_i, \sigma^2)$ makes negative log-likelihood proportional to **MSE**; assuming a zero-mean Gaussian weight prior $w_j \sim \mathcal{N}(0, \tau^2)$ adds $\frac{\lambda}{2}\|\mathbf{w}\|_2^2$ (**$L_2$ / Ridge**).
- Assuming a zero-mean **Laplace prior** $P(w_j) \propto \exp(-|w_j|/b)$ adds $\lambda \|\mathbf{w}\|_1$ (**$L_1$ / Lasso**), whose sharp peak at zero drives sparse solutions. As $n \to \infty$, the likelihood term scales as $O(n)$ while the prior stays $O(1)$, so MAP converges to MLE.

### Information Theory: Entropy, Cross-Entropy, Mutual Information, and KL Asymmetry

Given discrete true distribution $p$ and model distribution $q$:
- **Entropy** $H(p) = -\sum_x p(x) \log p(x)$: minimum average code length (expected surprise) in $p$. Uniform distribution maximizes entropy ($\log K$); deterministic one-hot has $H = 0$.
- **Cross-Entropy** $H(p, q) = -\sum_x p(x) \log q(x)$: expected code length using code $q$ when reality follows $p$.
- **KL Divergence** $D_{\text{KL}}(p \| q) = \sum_x p(x) \log \frac{p(x)}{q(x)} = H(p, q) - H(p) \ge 0$: excess bits lost by approximating $p$ with $q$. Since $H(p)$ is constant wrt model weights, **minimizing cross-entropy loss is identical to minimizing $D_{\text{KL}}(p_{\text{data}} \| q_\theta)$**.
- **Mutual Information** $I(X; Y) = D_{\text{KL}}(P(X,Y) \| P(X)P(Y)) = H(X) - H(X \mid Y)$: general (non-linear!) dependence measure; $I(X;Y) = 0 \iff X \perp Y$.

KL divergence is **asymmetric** ($D_{\text{KL}}(p \| q) \neq D_{\text{KL}}(q \| p)$) and is *not* a metric:
- **Forward KL ($D_{\text{KL}}(p \| q)$ — Zero-Avoiding / Mode-Covering):** Whenever $p(x) > 0$, $q(x)$ must be $> 0$ or penalty $\to \infty$. Thus $q$ spreads out to cover all modes of $p$ (used in MLE, cross-entropy, distillation).
- **Reverse KL ($D_{\text{KL}}(q \| p)$ — Zero-Forcing / Mode-Seeking):** Whenever $p(x) = 0$, $q(x)$ must be $0$. Thus $q$ locks onto one high-probability mode of $p$ and ignores others (used in variational inference and RLHF policy regularization $D_{\text{KL}}(\pi_\theta \| \pi_{\text{ref}})$).

## 3. Worked Numerical / Trace Example

**Part A — Base-Rate Neglect in Fraud Detection:**
Suppose transaction fraud prevalence is $P(F) = 0.002$ ($0.2\%$). A classifier achieves $95\%$ sensitivity ($P(+ \mid F) = 0.95$) and $2\%$ false-positive rate ($P(+ \mid \neg F) = 0.02$). Out of $100{,}000$ transactions:
- Expected true fraud alerts: $100{,}000 \times 0.002 \times 0.95 = 190$.
- Expected false alarms: $100{,}000 \times 0.998 \times 0.02 = 1{,}996$.
- Total positive flags: $190 + 1{,}996 = 2{,}186$.
- Posterior probability a flagged transaction is actually fraud (Precision / PPV):
  $$P(F \mid +) = \frac{0.95 \times 0.002}{0.95 \times 0.002 + 0.02 \times 0.998} = \frac{0.0019}{0.02186} \approx 8.69\%$$
Over $91\%$ of flagged transactions are false positives—not because the detector is broken, but because the $0.2\%$ base rate dominates.

**Part B — Beta-Binomial Conjugate Shrinkage vs. MLE:**
An ad slot has prior $\text{Beta}(\alpha_0=2, \beta_0=18)$ (prior mean CTR $= 2/20 = 10\%$). A new creative gets $k = 7$ clicks in $n = 30$ impressions:
- Naive MLE: $\hat{p}_{\text{MLE}} = 7/30 = 23.33\%$.
- Conjugate Posterior: $\text{Beta}(2 + 7,\; 18 + 23) = \text{Beta}(9, 41)$.
- Posterior Mean: $9 / (9 + 41) = 9 / 50 = 18.00\%$ (shrinks small-sample spike toward the $10\%$ prior).

**Part C — Cross-Entropy = Entropy + KL Identity:**
For soft target $p = [0.7, 0.2, 0.1]$ and model prediction $q = [0.5, 0.3, 0.2]$ (natural log, nats):
- $H(p) = -(0.7 \ln 0.7 + 0.2 \ln 0.2 + 0.1 \ln 0.1) = 0.24967 + 0.32189 + 0.23026 = 0.80182\text{ nats}$.
- $D_{\text{KL}}(p \| q) = 0.7\ln(0.7/0.5) + 0.2\ln(0.2/0.3) + 0.1\ln(0.1/0.2) = 0.23553 - 0.08109 - 0.06931 = 0.08512\text{ nats}$.
- $H(p, q) = -(0.7 \ln 0.5 + 0.2 \ln 0.3 + 0.1 \ln 0.2) = 0.48520 + 0.24079 + 0.16094 = 0.88694\text{ nats} = 0.80182 + 0.08512$ (exact match up to rounding).

## 4. Minimal Production / Reference Pattern

```python
from __future__ import annotations

import math


def bayes_ppv(prevalence: float, sensitivity: float, fpr: float) -> float:
    """Posterior P(positive_class | positive_flag) via Bayes' theorem."""
    tp_mass = sensitivity * prevalence
    fp_mass = fpr * (1.0 - prevalence)
    return tp_mass / (tp_mass + fp_mass)


def beta_binomial_update(alpha_0: float, beta_0: float, successes: int, trials: int) -> tuple[float, float, float]:
    """Update Beta(alpha, beta) conjugate prior and return (alpha_n, beta_n, posterior_mean)."""
    alpha_n = alpha_0 + successes
    beta_n = beta_0 + (trials - successes)
    return alpha_n, beta_n, alpha_n / (alpha_n + beta_n)


def info_decomposition(p: list[float], q: list[float], eps: float = 1e-12) -> dict[str, float]:
    """Compute H(p), H(p, q), and D_KL(p || q) with safe clipping."""
    p_safe = [max(x, eps) for x in p]
    q_safe = [max(x, eps) for x in q]
    entropy = -sum(pi * math.log(pi) for pi in p_safe)
    cross_entropy = -sum(pi * math.log(qi) for pi, qi in zip(p_safe, q_safe))
    kl_div = sum(pi * math.log(pi / qi) for pi, qi in zip(p_safe, q_safe))
    return {"entropy": round(entropy, 5), "cross_entropy": round(cross_entropy, 5), "kl_div": round(kl_div, 5)}


if __name__ == "__main__":
    print("Fraud PPV:", round(bayes_ppv(0.002, 0.95, 0.02), 4))
    print("Beta posterior:", beta_binomial_update(2.0, 18.0, successes=7, trials=30))
    print("Info metrics:", info_decomposition([0.7, 0.2, 0.1], [0.5, 0.3, 0.2]))
```

## 5. Failure Modes, Tradeoffs & Reality

| Failure Mode | Symptom | Root Cause | Fix |
|---|---|---|---|
| **Base-Rate Blindness** | High-AUC classifier floods ops team with false positives | Judging classifier solely by sensitivity/specificity without multiplying by prior $P(Y=1)$ | Compute PPV across realistic priors; use PR-AUC and cost-aware thresholding |
| **Gaussian Assumption on Counts/Tails** | Model predicts negative counts or underestimates extreme tail outages | Fitting Normal likelihood to Poisson/heavy-tailed data | Use Poisson/Negative Binomial GLMs for counts; log-transform or Student-t losses for heavy tails |
| **Overdispersed Poisson Counts** | Poisson deviance explodes; prediction intervals far too narrow | Observed variance $\gg$ mean due to unobserved heterogeneity | Switch to Negative Binomial (adds dispersion parameter) or zero-inflated model |
| **CLT Applied to Correlated Series** | Confidence intervals on daily time-series metrics are artificially narrow | Standard error $\sigma/\sqrt{n}$ assumes independent samples, violated by autocorrelation | Compute cluster-robust SEs, block bootstrap, or Newey–West HAC variance |
| **Log(0) in Cross-Entropy / KL** | `NaN` loss during early training or zero-probability predictions | Computing $\log q_i$ directly instead of `log_softmax` on raw logits | Always apply log-sum-exp trick (`F.cross_entropy` on logits) |

**What breaks first in practice:** **Violation of independence and base-rate shifts.** Teams compute $\bar{x} \pm 1.96 s/\sqrt{n}$ over click logs at the event level instead of clustering by `user_id`, artificially inflating $n$ by $20\times$ and declaring statistical significance on pure noise.

## 6. Interview Angles

### [Easy] Why does adding $L_2$ regularization correspond to MAP estimation with a Gaussian prior?

Maximizing log-posterior $\log P(D \mid \mathbf{w}) + \log P(\mathbf{w})$ with an isotropic Gaussian prior $w_j \sim \mathcal{N}(0, \tau^2)$ adds $-\frac{1}{2\tau^2}\|\mathbf{w}\|_2^2$ (plus a constant) to the log-likelihood. Flipping the sign to minimize negative log-likelihood gives $\text{NLL}(\mathbf{w}) + \frac{\lambda}{2}\|\mathbf{w}\|_2^2$ with $\lambda = 1/\tau^2$—tighter prior variance means stronger regularization.

**Cross-questions to expect:** Why does MAP converge to MLE as $n \to \infty$? What prior yields $L_1$ regularization?

**Trap:** Saying "$L_2$ prevents overfitting" without connecting regularization strength $\lambda$ to inverse prior variance $1/\tau^2$.

### [Medium] Explain the practical difference between minimizing forward KL $D_{\text{KL}}(P \| Q)$ and reverse KL $D_{\text{KL}}(Q \| P)$.

Forward KL weights errors by $P(x)$, heavily penalizing $Q(x) \to 0$ wherever $P(x) > 0$; this forces $Q$ to spread across all modes of $P$ (**mode-covering / zero-avoiding**). Reverse KL weights by $Q(x)$, heavily penalizing placing mass where $P(x) \approx 0$; this causes $Q$ to collapse onto a single high-density mode (**mode-seeking / zero-forcing**), which is desirable when aligning an RLHF policy to stay inside safe regions of the reference policy.

**Cross-questions to expect:** Which direction does standard cross-entropy training minimize? (Forward KL $D_{\text{KL}}(P_{\text{data}} \| Q_\theta)$.)

**Trap:** Calling KL divergence a distance metric—it violates both symmetry and the triangle inequality.

### [Hard] In a multi-class classifier with $K$ classes, why does minimizing cross-entropy never drive the loss to zero on real datasets, and how do you separate model error from irreducible label ambiguity?

Cross-entropy decomposes as $H(p_{\text{true}}, q_\theta) = H(p_{\text{true}}) + D_{\text{KL}}(p_{\text{true}} \| q_\theta)$. The label entropy $H(p_{\text{true}})$—caused by ambiguous inputs or inter-annotator disagreement—is an irreducible floor independent of $\theta$. You estimate that floor via multi-annotator agreement entropy or human Bayes-error audits; any remaining gap $H(p_{\text{true}}, q_\theta) - H(p_{\text{true}})$ is reducible KL divergence from capacity or calibration error.

**Cross-questions to expect:** How does label smoothing affect $H(p_{\text{true}})$ and model calibration?

**Trap:** Assuming `cross_entropy -> 0` is always achievable or desirable (on noisy labels, driving loss to $0$ guarantees memorization).

## 7. Takeaways & Connections

- **Check the generative process first:** Bernoulli/Binomial for trials, Poisson/Negative Binomial for counts, Beta for probabilities/rates, Normal for sums/residuals.
- **Bayes governs rare-event precision:** High classifier sensitivity/specificity still yields low PPV when base rate $P(Y=1)$ is tiny.
- **Information theory unifies losses:** Cross-entropy = true label entropy + forward KL divergence; MAP = MLE + log-prior regularization.
- **Next Lesson:** [03 — Hypothesis Testing and Stats Traps](03-hypothesis-testing-and-stats-traps.md) applies CLT and distributions to A/B power, multiple testing, and causal pitfalls.
- **Related Modules:** [04 — Evaluation](../04-evaluation/README.md) (calibration & uncertainty) · [08 — Generative Models](../08-generative/README.md) (VAEs & ELBO) · [Alignment & RLHF KL Penalties](../../ai-engineering/10-pretraining-alignment-and-reasoning/04-preference-tuning-rlhf-dpo-and-variants.md).
