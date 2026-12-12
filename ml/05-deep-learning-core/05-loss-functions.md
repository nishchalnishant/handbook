---
module: "05 — Deep Learning Core"
topic: "Loss Functions"
subtopic: "Log-Sum-Exp Cross-Entropy, KL = H(p,q) - H(p), Label Smoothing, Focal, Huber, and InfoNCE"
prerequisites: ["01-backpropagation.md", "02-activation-functions.md", "../01-math-foundations/02-probability-and-distributions.md"]
difficulty: "intermediate"
tags: ["loss-functions", "cross-entropy", "kl-divergence", "huber-loss", "focal-loss", "infonce"]
status: "unread"
---

# Loss Functions

```mermaid
flowchart TD
    T{"What Is the Prediction Task?"} -->|"Continuous Target"| REG{"Outlier Profile?"}
    REG -->|"Gaussian Noise (Clean)"| MSE["MSE: 0.5 * (y - y_hat)^2"]
    REG -->|"Heavy Outliers / Median Target"| MAE["MAE: |y - y_hat|"]
    REG -->|"Mixed Noise + Outliers"| HUB["Huber / Smooth L1 (delta threshold)"]
    T -->|"Discrete Classes"| CLS{"Mutually Exclusive?"}
    CLS -->|"Yes (Single Label)"| CE["CrossEntropyLoss (Raw Logits + Log-Sum-Exp)<br/>or Focal Loss (Extreme Imbalance)"]
    CLS -->|"No (Multi-Label / Binary)"| BCE["BCEWithLogitsLoss (Independent Sigmoid)"]
    T -->|"Distributions / Embeddings"| DIST["Distillation / VAE: KL(p || q) = H(p, q) - H(p)<br/>SSL / Retrieval: InfoNCE / Triplet"]
```

## 1. The Problem & Intuition

Gradient descent optimizes **only** the scalar number returned by your loss function. If that scalar does not match the probabilistic structure of your task or overflows in floating-point arithmetic, a perfectly designed architecture trains slowly, calibrates poorly, or collapses to `NaN`.

Every standard loss corresponds to Maximum Likelihood Estimation (MLE) under an explicit noise or label distribution:
- **MSE** is negative log-likelihood (NLL) under **Gaussian** noise ($\hat{y}$ estimates the conditional mean).
- **MAE** is NLL under **Laplace** noise ($\hat{y}$ estimates the conditional median).
- **BCE** is NLL of independent **Bernoulli** coin flips.
- **Cross-Entropy** is NLL of a **Categorical** distribution over mutually exclusive classes.

Picking a loss is choosing the statistical model you want your network's outputs to represent.

---

## 2. First-Principles Mechanics

### Log-Sum-Exp Stability & Cross-Entropy

For raw logits $\mathbf{z} \in \mathbb{R}^K$ and target distribution $\mathbf{p}$ (one-hot at true class $y$), categorical cross-entropy is:

$$\mathcal{L}_{\text{CE}}(\mathbf{z}, y) = -\log \frac{e^{z_y}}{\sum_{j=1}^K e^{z_j}} = \log\!\left(\sum_{j=1}^K e^{z_j}\right) - z_y$$

Computing `torch.log(torch.softmax(z, dim=-1))` separately risks `exp(z_j)` overflowing to `inf` when $z_j > 88.7$ (`float32`) or $11.0$ (`float16`), or underflowing `log(0) = -inf`. Fused `CrossEntropyLoss` applies the **Log-Sum-Exp (LSE)** shift with $m = \max_j z_j$:

$$\operatorname{LSE}(\mathbf{z}) = m + \log\!\left(\sum_{j=1}^K e^{z_j - m}\right)$$

Every exponent satisfies $z_j - m \le 0$, so $e^{z_j - m} \in (0, 1]$, guaranteeing zero overflow and at least one term equal to $1.0$ inside the `log`. Better still, its gradient with respect to the logits collapses cleanly to the residual $\frac{\partial \mathcal{L}_{\text{CE}}}{\partial \mathbf{z}} = \hat{\mathbf{p}} - \mathbf{p}$.

### KL Divergence & Cross-Entropy Identity

Given a target distribution $p$ and model distribution $q$, **Kullback-Leibler (KL) divergence** measures the extra nats/bits required when encoding samples from $p$ using a code optimized for $q$:

$$D_{\mathrm{KL}}(p \| q) = \sum_x p(x) \log \frac{p(x)}{q(x)} = \underbrace{-\sum_x p(x) \log q(x)}_{H(p, q)\text{ (Cross-Entropy)}} - \underbrace{\left(-\sum_x p(x) \log p(x)\right)}_{H(p)\text{ (Entropy of }p\text{)}} = H(p, q) - H(p)$$

By Gibbs' inequality, $D_{\mathrm{KL}}(p \| q) \ge 0$ always (with equality iff $p = q$), so **cross-entropy always satisfies $H(p, q) \ge H(p)$**. Never invert the sign to $H(p) - H(p, q)$ — that produces negative values!

- When $p$ is fixed (e.g., hard labels where $H(p) = 0$, or fixed teacher logits in distillation), $\nabla_\theta H(p) = 0$, so minimizing $H(p, q)$ equals minimizing $D_{\mathrm{KL}}(p \| q)$.
- When $p$ is learned (VAE encoder posterior $q_\phi(z|x)$ vs prior $p(z)$) or varies by sample, $H(p)$ is **not** constant, and the choice between **forward KL** $D_{\mathrm{KL}}(p \| q)$ (mean-seeking / mass-covering) vs **reverse KL** $D_{\mathrm{KL}}(q \| p)$ (mode-seeking) fundamentally changes model behavior.

### Label Smoothing & Focal Loss

- **Label Smoothing:** Hard one-hot targets reward pushing $z_y - z_{j \ne y} \to +\infty$, causing overconfidence. Replacing one-hot $y$ with $y_{\text{smooth}} = (1 - \epsilon) y + \frac{\epsilon}{K}$ bounds the optimal logit gap, improving probability calibration (typical $\epsilon = 0.1$).
- **Focal Loss:** Under extreme class imbalance (e.g., $99.9\%$ easy background anchors in object detection), easy examples dominate gradients even with inverse class frequency weights. Focal loss adds a difficulty-modulating factor $(1 - p_t)^\gamma$:

$$\mathcal{L}_{\text{focal}} = -\alpha_t (1 - p_t)^\gamma \log(p_t)$$

where $p_t$ is the predicted probability on the true class ($\gamma = 2$ typical). Well-classified examples ($p_t \to 1$) have their loss crushed by $(1 - p_t)^2$, focusing gradient capacity on hard mistakes.

### MSE, MAE, and Huber / Smooth L1 Loss

Let $e = y - \hat{y}$. **MSE** ($\frac{1}{2}e^2$) has gradient $-e$, which gives smooth convergence near $0$ but explodes quadratically on outliers. **MAE** ($|e|$) has constant gradient $-\operatorname{sign}(e)$, resisting outliers but oscillating near $0$ because step size never shrinks as error vanishes. **Huber loss** fuses both seamlessly at threshold $\delta > 0$:

$$L_\delta(e) = \begin{cases} \frac{1}{2} e^2 & |e| \le \delta \\ \delta\left(|e| - \frac{1}{2}\delta\right) & |e| > \delta \end{cases}$$

Verify continuity at $|e| = \delta$: $\frac{1}{2}\delta^2 = \delta(\delta - \frac{1}{2}\delta)$, and the derivative $-e$ equals $-\delta\operatorname{sign}(e)$ right at the boundary. *(Implementation detail: PyTorch's `nn.HuberLoss(delta=delta)` matches $L_\delta(e)$ directly, whereas `nn.SmoothL1Loss(beta=delta)` divides by `beta`, equaling $L_\delta(e) / \delta$.)*

### Metric Learning: Triplet Loss & Contrastive InfoNCE

- **Triplet Loss:** $\mathcal{L}_{\text{triplet}} = \max(0,\; d(a, p) - d(a, n) + m)$. Requires **semi-hard or hard negative mining** once easy triplets hit zero gradient.
- **InfoNCE (SimCLR / CLIP):** Given normalized embeddings $\mathbf{z}_i, \mathbf{z}_j$ of a positive pair and $B - 1$ negatives in a batch at temperature $\tau$:

$$\mathcal{L}_{\text{InfoNCE}} = -\log \frac{\exp(\operatorname{sim}(\mathbf{z}_i, \mathbf{z}_j)/\tau)}{\sum_{k \ne i} \exp(\operatorname{sim}(\mathbf{z}_i, \mathbf{z}_k)/\tau)}$$

Notice this is simply $B$-way cross-entropy over cosine similarities scaled by $1/\tau$: small $\tau$ ($\sim 0.05$) sharpens hard negatives; large batches supply diverse negatives without explicit triplet mining.

---

## 3. Worked Numerical / Trace Example

### Part A: Entropy, Cross-Entropy, and Non-Negative KL

Let true distribution $p = [0.7, 0.3]$ and predicted distribution $q = [0.5, 0.5]$:
1. $H(p) = -(0.7 \ln 0.7 + 0.3 \ln 0.3) = -(0.7(-0.3567) + 0.3(-1.2040)) = \mathbf{0.6109\text{ nats}}$
2. $H(p, q) = -(0.7 \ln 0.5 + 0.3 \ln 0.5) = -\ln(0.5) = \mathbf{0.6931\text{ nats}}$
3. $D_{\mathrm{KL}}(p \| q) = H(p, q) - H(p) = 0.6931 - 0.6109 = \mathbf{+0.0823\text{ nats}} > 0$
Direct check: $0.7\ln(0.7/0.5) + 0.3\ln(0.3/0.5) = 0.2355 - 0.1532 = \mathbf{+0.0823\text{ nats}}$.

### Part B: Log-Sum-Exp on Extreme Logits

Logits $\mathbf{z} = [1000.0, 1001.0, 999.0]$, true class $y = 0$:
- Naive `exp(1000)` overflows `float32` to `inf` $\to$ `inf / inf = NaN`.
- Subtract $m = 1001.0$: shifted logits $= [-1.0, 0.0, -2.0]$.
- $\sum e^{z_j - m} = e^{-1} + 1 + e^{-2} = 0.3679 + 1.0 + 0.1353 = 1.5032$.
- $\operatorname{LSE}(\mathbf{z}) = 1001.0 + \ln(1.5032) = 1001.4076$.
- Cross-entropy loss: $1001.4076 - 1000.0 = \mathbf{1.4076\text{ nats}}$ (corresponding to $\hat{p}_0 = e^{-1.4076} = 0.2447$).

### Part C: Huber ($\delta = 1.0$) vs. Focal ($\gamma = 2, \alpha = 1$)

- **Huber ($\delta = 1.0$):**
  - Small residual $e = 0.4 \le 1.0$: $L = \frac{1}{2}(0.4)^2 = \mathbf{0.08}$ (quadratic regime).
  - Outlier residual $e = 3.0 > 1.0$: $L = 1.0(3.0 - 0.5) = \mathbf{2.50}$ (linear regime, vs MSE $\frac{1}{2}(9) = 4.50$).
- **Focal ($\gamma = 2, \alpha = 1$):**
  - Easy example $p_t = 0.9$: CE $= 0.1054$, Focal $= (1 - 0.9)^2 \times 0.1054 = \mathbf{0.00105}$ ($100\times$ smaller!).
  - Hard example $p_t = 0.1$: CE $= 2.3026$, Focal $= (1 - 0.1)^2 \times 2.3026 = \mathbf{1.8651}$ ($1{,}770\times$ larger than the easy example).

---

## 4. Minimal Production / Reference Pattern

```python
from __future__ import annotations

import torch
import torch.nn.functional as F


def huber_loss(pred: torch.Tensor, target: torch.Tensor, delta: float = 1.0) -> torch.Tensor:
    """Exact Huber loss: 0.5*e^2 for |e| <= delta, delta*(|e| - 0.5*delta) otherwise."""
    err = torch.abs(target - pred)
    quadratic = torch.clamp(err, max=delta)
    linear = err - quadratic
    return (0.5 * quadratic.square() + delta * linear).mean()


def binary_focal_loss_with_logits(
    logits: torch.Tensor,
    targets: torch.Tensor,
    alpha: float = 0.25,
    gamma: float = 2.0,
) -> torch.Tensor:
    """Numerically stable binary focal loss built on BCEWithLogits."""
    bce = F.binary_cross_entropy_with_logits(logits, targets.float(), reduction="none")
    probs = torch.sigmoid(logits)
    p_t = probs * targets + (1.0 - probs) * (1.0 - targets)
    alpha_t = alpha * targets + (1.0 - alpha) * (1.0 - targets)
    loss = alpha_t * ((1.0 - p_t) ** gamma) * bce
    return loss.mean()


def info_nce_loss(z_a: torch.Tensor, z_b: torch.Tensor, temperature: float = 0.07) -> torch.Tensor:
    """Symmetric CLIP/SimCLR InfoNCE loss over normalized batch pairs."""
    z_a = F.normalize(z_a, dim=-1)
    z_b = F.normalize(z_b, dim=-1)
    logits = (z_a @ z_b.t()) / temperature
    labels = torch.arange(logits.size(0), device=logits.device)
    return 0.5 * (F.cross_entropy(logits, labels) + F.cross_entropy(logits.t(), labels))
```

---

## 5. Failure Modes, Tradeoffs & Reality

| Failure Mode | Symptom | Root Cause | Fix |
| :--- | :--- | :--- | :--- |
| **Double-softmax into `CrossEntropyLoss`** | Train accuracy stalls low; slow gradients | Passing `F.softmax(logits)` into `CrossEntropyLoss` computes `log(softmax(softmax(z)))` | Pass raw unnormalized logits directly |
| **Softmax on multi-label targets** | Co-occurring classes suppress each other | Softmax forces $\sum_c p_c = 1$, preventing multiple classes $\approx 1$ | Use `BCEWithLogitsLoss` independently per class |
| **Confusing `KLDivLoss` log-input convention** | Negative KL loss or divergence during distillation | PyTorch `F.kl_div(input, target)` expects **log-probabilities** for `input` | Pass `F.log_softmax(student_logits, dim=-1)` and `F.softmax(teacher_logits, dim=-1)` |
| **Focal loss on noisy labels** | Model overfits mislabeled samples violently | $(1 - p_t)^\gamma$ focuses training on highest-error examples | Audit label noise before increasing $\gamma$, or combine with label smoothing |
| **Wrong Huber $\delta$ scale** | Regression acts like pure MAE or pure MSE | $\delta = 1.0$ applied to targets spanning $[10^4, 10^6]$ | Standardize targets or set $\delta$ to a residual quantile (e.g. 90th percentile) |

### What Breaks First in Practice

The sneakiest silent bug in PyTorch is `F.kl_div(student_probs, teacher_probs)` without taking `log_softmax` on the student input — PyTorch computes `target * (log(target) - input)`, happily returning negative numbers and pushing logits downward instead of throwing an error. Always inspect the actual loss value at step 0: for $K$-class uniform random logits, cross-entropy MUST start near $\ln(K)$ (e.g., $\ln(1000) \approx 6.91$ on ImageNet) and KL divergence MUST start $\ge 0$.

---

## 6. Interview Angles

### Q: When should you choose MSE, MAE, or Huber loss for regression? [Easy]

MSE ($\frac{1}{2}e^2$, Gaussian MLE) learns the conditional mean and has smooth gradients proportional to error, making it ideal for clean data where large errors genuinely deserve heavy penalties. MAE ($|e|$, Laplace MLE) learns the conditional median and resists outliers, but its constant $\pm 1$ gradient causes oscillation near the optimum without heavy LR decay. Huber combines both: $\frac{1}{2}e^2$ inside $|e| \le \delta$ for smooth local convergence and $\delta(|e| - \frac{1}{2}\delta)$ outside $\delta$ for linear outlier robustness.

**Cross-questions to expect:**
- *"What happens if a target is heavily right-skewed (like delivery ETA)?"* — MSE predicts the mean (pulled up by extreme delays), whereas MAE predicts the median; pick based on the downstream business cost, not just robustness.
- *"How do you choose $\delta$?"* — Calibrate it to the scale of typical residuals (e.g., the 85th–95th percentile of baseline $|e|$), rather than treating `1.0` as universal.

**Trap:** Writing $\delta^2$ for the quadratic branch of Huber loss — the quadratic branch is $\frac{1}{2}e^2$ (evaluated at $e$, not fixed at $\delta^2$).

### Q: Derive the relationship between Cross-Entropy and KL Divergence, and explain when they differ. [Medium]

By definition, $D_{\mathrm{KL}}(p \| q) = \sum_x p(x)\log\frac{p(x)}{q(x)} = -\sum_x p(x)\log q(x) - \big(-\sum_x p(x)\log p(x)\big) = H(p, q) - H(p)$, so $H(p, q) = H(p) + D_{\mathrm{KL}}(p \| q)$. When $p$ is fixed (one-hot labels where $H(p) = 0$, or fixed teacher targets), $\nabla_\theta H(p) = 0$, making cross-entropy minimization identical to minimizing $D_{\mathrm{KL}}(p \| q)$. When $p$ depends on learned parameters (e.g., VAE posteriors or RL policies), $H(p)$ is non-constant and cannot be ignored.

**Cross-questions to expect:**
- *"What is the difference between forward KL $D_{\mathrm{KL}}(p \| q)$ and reverse KL $D_{\mathrm{KL}}(q \| p)$?"* — Forward KL is **mean-seeking** (mass-covering: $q$ must put mass everywhere $p > 0$ or pay $\infty$ penalty); reverse KL is **mode-seeking** ($q$ concentrates on a single high-probability mode of $p$ where $q > 0$).
- *"Why does `CrossEntropyLoss` fuse `LogSoftmax` and `NLLLoss`?"* — Fusing uses the Log-Sum-Exp shift to prevent `exp` overflow and cancels `log(exp(...))` directly, cutting floating-point error.

**Trap:** Flipping the subtraction to $H(p) - H(p, q)$, which violates Gibbs' inequality ($D_{\mathrm{KL}} \ge 0$) and produces negative KL divergence.

### Q: Explain how InfoNCE temperature $\tau$ and batch size govern contrastive representation learning. [Hard]

InfoNCE normalizes cosine similarities by temperature $\tau$ inside a batch softmax: $\mathcal{L} = -\log \frac{\exp(s_{ii}/\tau)}{\sum_k \exp(s_{ik}/\tau)}$. Lowering $\tau$ sharpens the softmax distribution, concentrating gradients exponentially on the hardest negatives (highest cosine similarity near the positive), whereas too small a $\tau$ over-penalizes false negatives (semantically similar items in the same batch) and harms uniformity. Because negatives come from the rest of the batch (or a momentum queue in MoCo), larger batch sizes tighten the mutual-information lower bound and prevent collapse without needing separate negative mining.

**Cross-questions to expect:**
- *"What happens if you remove L2 normalization on $\mathbf{z}_i$ before InfoNCE?"* — The model can trivially inflate vector norms $\|\mathbf{z}\|$ to mimic $\tau \to 0$ and drive loss down without improving angular separation.
- *"Why do CLIP and SigLIP differ?"* — CLIP uses row+column softmax InfoNCE (requiring global all-gather across GPUs to compute the denominator), while SigLIP replaces softmax with pairwise sigmoid BCE so batches decouple cleanly across devices.

**Trap:** Treating $\tau$ as a harmless output scaling constant — $\tau$ directly controls the hard-negative weighting gradient profile.

---

## 7. Takeaways & Connections

- Every loss encodes a probabilistic assumption: match it to target noise, class exclusivity, and outlier cost, and verify step-0 loss against analytical baselines ($\ln K$).
- Keep exact identities straight: $D_{\mathrm{KL}}(p \| q) = H(p, q) - H(p) \ge 0$, and Huber uses $\frac{1}{2}e^2$ inside $|e| \le \delta$ and $\delta(|e| - \frac{1}{2}\delta)$ outside.
- Always pass raw logits into fused losses (`BCEWithLogitsLoss`, `CrossEntropyLoss`) using Log-Sum-Exp stability.
- **Next:** See how loss gradients drive parameter updates in [06-optimisers.md](06-optimisers.md), how label smoothing and calibration connect to evaluation in [../04-evaluation/04-calibration-and-uncertainty.md](../04-evaluation/04-calibration-and-uncertainty.md), and how KL regularization powers VAEs in [../08-generative/01-autoencoders-and-vaes.md](../08-generative/01-autoencoders-and-vaes.md).
