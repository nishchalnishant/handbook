---
module: "08 — Generative Models"
topic: "Normalizing Flows & Autoregressive Models"
subtopic: "Change-of-Variables Jacobian, RealNVP/Glow Coupling, CNFs, Causal Masking, KV-Cached Autoregressive Factorization & Generative Trilemma"
prerequisites: ["01-autoencoders-and-vaes.md", "03-diffusion-and-flow-matching.md"]
difficulty: "intermediate"
tags: ["normalizing-flows", "realnvp", "glow", "cnf", "autoregressive", "pixelcnn", "kv-cache", "exact-likelihood"]
status: "unread"
---

# Normalizing Flows & Autoregressive Models

```mermaid
flowchart TD
    subgraph NF["Normalizing Flow (Invertible Bijection)"]
        Z["Base Prior z ~ N(0, I)"] -->|"f_theta (Affine Coupling / 1x1 Conv)"| X1["Sample x"]
        X1 -->|"f_theta^-1 + log|det J|"| EXACT1["Exact log p(x)"]
    end
    subgraph AR["Autoregressive Model (Chain Rule)"]
        PRE["Prefix x_<i"] -->|"Causal Mask / KV Cache"| DIST["1D Conditional p(x_i | x_<i)"]
        DIST -->|"Product over i=1..d"| EXACT2["Exact log p(x)"]
    end
```

## 1. The Problem & Intuition

VAEs optimize only a lower bound (ELBO) whose tightness you cannot measure; GANs discard density evaluation altogether; diffusion models optimize a reweighted variational bound. Whenever an application demands **exact log-likelihood** $\log p_\theta(x)$—for lossless compression (bits-per-dimension), exact Bayesian posteriors, or likelihood-based model comparison—none of those three families gives it to you.

Two generative families deliver exact likelihoods by exploiting two different mathematical tricks:

1. **Normalizing Flows:** Build an **invertible** bijection $x = f_\theta(z)$ between a simple base density $p_Z(z) = \mathcal{N}(0, I)$ and data $x$, then apply the calculus change-of-variables formula. The engineering bottleneck is computing the $d \times d$ Jacobian determinant, which costs $O(d^3)$ for an arbitrary neural network—forcing architectures like RealNVP and Glow to engineer triangular Jacobians in $O(d)$ time.
2. **Autoregressive Models:** Apply the probability chain rule $p_\theta(x) = \prod_{i=1}^d p_\theta(x_i \mid x_{<i})$ directly, turning a $d$-dimensional density into $d$ tractable 1D conditionals. Training runs in parallel via causal masking; sampling pays an unavoidable $O(d)$ sequential latency cost, mitigated in modern Transformers via **KV caching**.

---

## 2. First-Principles Mechanics

### Normalizing Flows: Change of Variables & Triangular Jacobians

Let $z \sim p_Z(z)$ in $\mathbb{R}^d$ and $x = f_\theta(z)$ be a smooth, invertible map with inverse $z = f_\theta^{-1}(x)$. By conservation of probability mass ($p_X(x)\, dx = p_Z(z)\, dz$), the exact log-density is:

$$\log p_X(x) = \log p_Z\!\big(f_\theta^{-1}(x)\big) + \log \left|\det \frac{\partial f_\theta^{-1}(x)}{\partial x}\right|$$

Notice the two strict constraints on $f_\theta$: it must preserve dimensionality ($d_Z = d_X$, zero bottleneck compression), and the Jacobian determinant must be tractable in $O(d)$, not $O(d^3)$.

- **RealNVP Affine Coupling Layers:** Split input $x \in \mathbb{R}^d$ into $x_{1:k}$ and $x_{k+1:d}$. Pass $x_{1:k}$ unchanged and transform $x_{k+1:d}$ using scale $s(\cdot)$ and shift $t(\cdot)$ networks conditioned *only* on $x_{1:k}$:
  $$y_{1:k} = x_{1:k}, \qquad y_{k+1:d} = x_{k+1:d} \odot \exp\!\big(s(x_{1:k})\big) + t(x_{1:k})$$
  Because $\frac{\partial y_{1:k}}{\partial x_{k+1:d}} = 0$, the Jacobian is **lower-triangular**:
  $$J = \begin{bmatrix} I_k & 0 \\ \frac{\partial y_{k+1:d}}{\partial x_{1:k}} & \text{diag}(\exp(s(x_{1:k}))) \end{bmatrix} \implies \log |\det J| = \sum_{j=1}^{d-k} s(x_{1:k})_j$$
  Crucially, $s$ and $t$ can be arbitrarily deep non-invertible ResNets or attention blocks because inversion never inverts $s$ or $t$:
  $$x_{1:k} = y_{1:k}, \qquad x_{k+1:d} = \big(y_{k+1:d} - t(y_{1:k})\big) \odot \exp\!\big(-s(y_{1:k})\big)$$
  Stacking coupling layers while alternating or permuting which coordinates remain frozen builds full expressiveness.
- **Glow (Invertible $1\times 1$ Convolutions & Actnorm):** Fixed channel splits limit mixing. **Glow** replaces fixed permutations with learned **invertible $1 \times 1$ convolutions** parameterized via LU decomposition $W = P L (U + \text{diag}(s))$, cutting determinant cost from $O(C^3)$ to $O(C)$ while adding **actnorm** (data-dependent per-channel scale/bias initialized to zero mean and unit variance).
- **Continuous Normalizing Flows (CNFs):** Replace discrete layers with an ODE $\frac{dz(t)}{dt} = f_\theta(z(t), t)$. The instantaneous change of variables replaces the determinant with a matrix trace: $\frac{d \log p(z(t))}{dt} = -\text{Tr}\!\left(\frac{\partial f_\theta}{\partial z(t)}\right)$, approximated in $O(d)$ via Hutchinson's trace estimator (FFJORD). Note the historical bridge: CNFs required costly ODE simulation during training; **Flow Matching** (see Lesson 03) eliminated that simulation bottleneck by regressing the velocity field directly.

### Autoregressive Models: Chain Rule, Masked Convolutions & KV-Cached Decoding

Instead of transforming a continuous latent, **autoregressive models** factorize the joint distribution exactly with zero approximation:

$$p_\theta(x) = \prod_{i=1}^{d} p_\theta(x_i \mid x_1, \dots, x_{i-1})$$

- **Masked Convolutions (PixelCNN):** Zero out weights corresponding to future pixels in raster-scan order (`Type A` mask at layer 1 hides the center pixel itself; `Type B` masks at subsequent layers allow the center pixel). Standard causal $3\times 3$ masks suffer a **blind spot** (missing pixels to the upper-right of the current pixel); Gated PixelCNN removes it by splitting into separate vertical and horizontal causal stacks.
- **Causal Transformers & KV Caching:** Modern LLMs and autoregressive token/audio models (and image tokenizers over VQ-VAE codes) compute $p_\theta(x_i \mid x_{<i})$ via a lower-triangular causal attention mask.
  - **Training (Teacher Forcing):** All ground-truth prefix tokens $x_1 \dots x_d$ exist simultaneously, so all $d$ conditional probabilities evaluate in **one parallel forward pass** (compute-bound).
  - **Sampling (Sequential):** $x_{i+1}$ cannot be evaluated until $x_i$ has been sampled, forcing $d$ sequential passes. Storing past keys and values in a **KV cache** avoids recomputing $O(i^2)$ attention from scratch at step $i$, reducing per-step work to $O(i)$ memory-bandwidth-bound vector-matrix reads—yet still requiring $d$ sequential synchronization steps.

### The Generative Modeling Trilemma Matrix

No single generative family dominates every axis simultaneously—producing the classic **Generative Learning Trilemma** (High Sample Quality vs. Fast Sampling vs. Mode Coverage / Exact Likelihood):

| Model Family | Likelihood | Sampling Passes | Mode Coverage | Primary Bottleneck |
| :--- | :--- | :--- | :--- | :--- |
| **VAE** | Lower bound (ELBO) | $1$ pass | High (covers modes) | Mode-averaged blurry reconstructions |
| **GAN** | None (implicit) | $1$ pass | Low–Medium (collapse risk) | Adversarial instability, missing modes |
| **Diffusion / Flow Matching** | Bound / ODE density | $15\text{–}50$ ($1\text{–}4$ distilled) | Very High | Iterative inference latency / CFG $2\times$ cost |
| **Normalizing Flow** | **Exact** | $1$ pass | High | $d_Z = d_X$ (no compression), huge parameter count |
| **Autoregressive (AR)** | **Exact** | $d$ sequential passes | Very High | $O(d)$ sequential sampling latency |

---

## 3. Worked Numerical / Trace Example

Let us compute the exact log-likelihood $\log p_X(x)$ and round-trip inversion for a 2D RealNVP affine coupling layer mapping $x \mapsto z = f^{-1}(x)$ under base prior $z \sim \mathcal{N}(0, I_2)$.

Suppose input $x = [x_1, x_2] = [1.0, 2.5]$, and our coupling networks compute:
$$s(x_1) = 0.5\, x_1 = 0.5, \qquad t(x_1) = -0.3\, x_1 = -0.3$$

**Step 1 — Inverse Transform ($x \to z$):**
- Untouched coordinate: $z_1 = x_1 = \mathbf{1.0}$
- Affine-transformed coordinate:
  $$z_2 = (x_2 - t(x_1)) \cdot \exp(-s(x_1)) = (2.5 - (-0.3)) \cdot e^{-0.5} = 2.8 \times 0.60653 = \mathbf{1.6983}$$

**Step 2 — Log-Determinant of the Inverse Jacobian:**
The inverse Jacobian $\frac{\partial z}{\partial x}$ is lower-triangular with diagonal $[1,\; e^{-s(x_1)}]$:
$$\log \left|\det \frac{\partial z}{\partial x}\right| = \log(1) + \log\!\left(e^{-0.5}\right) = \mathbf{-0.5000}$$

**Step 3 — Exact Log-Likelihood $\log p_X(x)$:**
Evaluate the 2D standard Gaussian base log-density at $z = [1.0, 1.6983]$:
$$\log p_Z(z) = -\ln(2\pi) - \frac{1}{2}(z_1^2 + z_2^2) = -1.8379 - \frac{1}{2}(1.0^2 + 1.6983^2) = -1.8379 - 1.9421 = \mathbf{-3.7800}$$
Add the Jacobian log-determinant volume correction:
$$\log p_X(x) = \log p_Z(z) + \log \left|\det \frac{\partial z}{\partial x}\right| = -3.7800 + (-0.5000) = \mathbf{-4.2800}$$

**Step 4 — Forward Sampling Verification ($z \to x$):**
Feed $z = [1.0, 1.6983]$ back through the forward pass:
- $x_1 = z_1 = 1.0$, giving the *identical* $s(1.0) = 0.5, t(1.0) = -0.3$
- $x_2 = z_2 \cdot e^{0.5} + (-0.3) = 1.6983 \times 1.64872 - 0.3 = 2.8000 - 0.3 = \mathbf{2.5000}$

Exact round-trip inversion holds to floating-point precision without ever inverting the functions $s(\cdot)$ or $t(\cdot)$.

---

## 4. Minimal Production / Reference Pattern

```python
from __future__ import annotations

import math
import torch
import torch.nn as nn


class AffineCouplingLayer(nn.Module):
    """RealNVP-style coupling layer with exact inversion and O(D) log|det J|."""

    def __init__(self, dim: int, hidden_dim: int = 32, flip: bool = False) -> None:
        super().__init__()
        self.k = dim // 2
        self.flip = flip
        in_d = dim - self.k if flip else self.k
        out_d = self.k if flip else dim - self.k
        self.net = nn.Sequential(
            nn.Linear(in_d, hidden_dim),
            nn.SiLU(),
            nn.Linear(hidden_dim, hidden_dim),
            nn.SiLU(),
            nn.Linear(hidden_dim, out_d * 2),
        )
        # Zero-init last layer so coupling starts near identity
        nn.init.zeros_(self.net[-1].weight)
        nn.init.zeros_(self.net[-1].bias)

    def _split(self, x: torch.Tensor) -> tuple[torch.Tensor, torch.Tensor]:
        if self.flip:
            return x[:, self.k :], x[:, : self.k]
        return x[:, : self.k], x[:, self.k :]

    def _merge(self, a: torch.Tensor, b: torch.Tensor) -> torch.Tensor:
        return torch.cat([b, a], dim=-1) if self.flip else torch.cat([a, b], dim=-1)

    def inverse(self, x: torch.Tensor) -> tuple[torch.Tensor, torch.Tensor]:
        """Data x -> latent z, returning (z, log_det_J_inv)."""
        x_id, x_tr = self._split(x)
        s_raw, t = self.net(x_id).chunk(2, dim=-1)
        s = torch.tanh(s_raw) * 2.0  # Bound scale for numerical stability
        z_tr = (x_tr - t) * torch.exp(-s)
        log_det = -s.sum(dim=-1)
        return self._merge(x_id, z_tr), log_det

    def forward(self, z: torch.Tensor) -> torch.Tensor:
        """Latent z -> sample x."""
        z_id, z_tr = self._split(z)
        s_raw, t = self.net(z_id).chunk(2, dim=-1)
        s = torch.tanh(s_raw) * 2.0
        x_tr = z_tr * torch.exp(s) + t
        return self._merge(z_id, x_tr)


def exact_flow_log_prob(layers: nn.ModuleList, x: torch.Tensor) -> torch.Tensor:
    """Compute exact log p(x) under standard Normal prior via stacked coupling layers."""
    z = x
    total_log_det = torch.zeros(x.size(0), device=x.device)
    for layer in layers:
        z, ld = layer.inverse(z)
        total_log_det = total_log_det + ld
    dim = x.size(-1)
    log_pz = -0.5 * (dim * math.log(2.0 * math.pi) + z.pow(2).sum(dim=-1))
    return log_pz + total_log_det


if __name__ == "__main__":
    flow = nn.ModuleList([AffineCouplingLayer(dim=4, flip=(i % 2 == 1)) for i in range(4)])
    x_in = torch.randn(6, 4)
    log_p = exact_flow_log_prob(flow, x_in)
    # Verify exact invertibility x -> z -> x
    z_lat = x_in
    for layer in flow:
        z_lat, _ = layer.inverse(z_lat)
    x_rec = z_lat
    for layer in reversed(flow):
        x_rec = layer(x_rec)
    assert log_p.shape == (6,) and (x_in - x_rec).abs().max().item() < 1e-5
```

---

## 5. Failure Modes, Tradeoffs & Reality

| Failure Mode | Symptom | Root Cause | Fix |
| :--- | :--- | :--- | :--- |
| **OOD Likelihood Paradox** | Flow trained on CIFAR-10 assigns *higher* $\log p(x)$ to SVHN or blank images | Smooth/low-variance inputs exploit Jacobian volume expansion & local pixel correlations | Never threshold raw $\log p(x)$ for OOD; use likelihood ratios $p(x)/p_{\text{bg}}(x)$ or typicality tests |
| **Dimension-Preserving Bloat** | Multi-GB parameter counts and poor scalability at $1024 \times 1024$ | Invertibility requires $d_Z = d_X$; zero bottleneck forces modeling all noise coordinates | Run flows on compressed VAE latents, or switch to Flow Matching + DiT |
| **Unbounded `exp(s)` Explosion** | `NaN` activations during early RealNVP/Glow training | Unconstrained scale network outputs large positive/negative $s$ | Pass $s$ through `tanh` scaling (`2.0 * tanh(s_raw)`) + Actnorm init |
| **Autoregressive Sequential Wall** | Inference latency scales linearly with sequence length $d$ | Chain rule requires sampling $x_i$ before conditioning $x_{i+1}$ | KV caching + speculative decoding / multi-token prediction |
| **PixelCNN Blind Spot** | Missing upper-right receptive field pixels in 2D causal convolution | Single masked $k\times k$ kernel omits upper-right diagonal dependencies | Split into vertical + horizontal causal stacks (Gated PixelCNN) |

**What breaks first in practice:** The most notorious surprise for teams deploying Normalizing Flows or PixelCNNs in production anomaly detection is the **OOD likelihood paradox**: a perfectly converged CIFAR-10 Glow model routinely assigns *higher* exact likelihood to SVHN street numbers—or a flat constant gray image—than to real CIFAR-10 test images! In high dimensions, probability density $p(x)$ is dominated by the local volume change (Jacobian determinant) and simple low-level smoothness rather than semantic typicality. True in-distribution samples live on the **typical set** (a thin shell where $-\log p(x) \approx H[X]$), not at the mode where $p(x)$ is highest.

---

## 6. Interview Angles

### Q1 [Easy]: When would you choose a Normalizing Flow over a VAE, and what architectural price do you pay?
Choose a flow when you require **exact log-likelihood** $\log p_\theta(x)$ (lossless compression, exact density estimation, trustworthy likelihood comparisons) or exact deterministic inversion $x \leftrightarrow z$. A VAE gives only an unknown-gap ELBO lower bound. The price is **dimension preservation**: because $f_\theta$ must be a bijection, latent dimension $d_Z$ must equal data dimension $d_X$—no bottleneck compression is allowed, forcing huge parameter and memory budgets on high-resolution images.

**Cross-questions to expect:**
- *"Why don't RealNVP's $s$ and $t$ networks need to be invertible?"* — Because during both forward and inverse passes, $s$ and $t$ are evaluated *only* on the untouched identity partition ($x_{1:k} = y_{1:k}$), so inversion simply subtracts $t$ and divides by $\exp(s)$.
- *"How did Glow improve on RealNVP's channel mixing?"* — By replacing fixed coordinate permutations with learned invertible $1\times 1$ convolutions parameterized via LU decomposition ($O(C)$ determinant).

**Trap:** Claiming Normalizing Flows produce sharper or better images than VAEs or Diffusion. Flows excel at exact densities, not visual sample quality.

### Q2 [Medium]: Autoregressive models (including LLMs) train in parallel yet sample sequentially. Is that a Transformer limitation, and how does KV caching help vs. not help?
It is inherent to the **chain-rule factorization** $p_\theta(x) = \prod_{i=1}^d p_\theta(x_i \mid x_{<i})$, not to Transformers (RNNs and PixelCNN have the exact same asymmetry). During training, all ground-truth prefix tokens $x_{<i}$ are known simultaneously, so causal masking computes all $d$ next-token losses in one parallel forward pass (compute-bound). During sampling, $x_i$ does not exist until sampled from step $i-1$, forcing $d$ sequential passes.

**KV caching** eliminates redundant $O(i^2)$ prefix recomputation at step $i$, reducing per-step work to reading cached keys/values ($O(i)$ memory-bandwidth-bound). However, it *cannot* eliminate the $d$ sequential synchronization barriers—which is why LLM decode remains memory-bandwidth-bound while prefill/training is compute-bound.

**Cross-questions to expect:**
- *"How can you break the 1-token-per-step barrier without abandoning exact AR distribution?"* — **Speculative decoding**: a fast draft model proposes $k$ tokens in sequence, and the large target AR model verifies all $k+1$ positions in *one parallel forward pass* using rejection sampling to preserve the exact target distribution.
- *"Why did PixelCNN struggle compared to VQ-VAE + Transformer for images?"* — PixelCNN operates over $H \times W \times 3$ sub-pixels ($196{,}608$ sequential steps for $256\times 256$), whereas VQ-VAE compresses images into a compact grid of discrete tokens before autoregressive generation.

**Trap:** Saying "KV caching makes autoregressive generation parallel." KV caching makes each sequential step $O(1)$ in new projections instead of $O(i)$, yet generation stays strictly sequential ($O(d)$ steps).

### Q3 [Hard]: Your team trained a converged Glow normalizing flow on normal industrial sensor spectrograms to detect anomalies, yet it flags complex normal scans as anomalies and assigns near-maximum likelihood to flatlined/corrupted zero-variance scans. Why?
You hit the **OOD likelihood / typicality paradox** in high dimensions. High likelihood $\log p(x)$ measures density per unit volume, not semantic similarity—and in $D$ dimensions, probability mass concentrates on the **typical set** where $\log p(x) \approx -H(X)$, *not* at the density mode. Smooth, constant, or low-entropy corrupted scans sit near high-density regions where the flow's local Lipschitz scale shrinks volume cleanly, receiving artificially high $\log p(x)$, while rich normal scans have higher entropy and lower pointwise density.

**Concrete fixes:**
1. **Likelihood Ratio Method (Ren et al.):** Train a background/generic flow $p_{\text{bg}}(x)$ on perturbed or broad background data and score $\log p_{\text{in}}(x) - \log p_{\text{bg}}(x)$, canceling out low-level smoothness biases.
2. **Typicality Test (Nalisnick et al.):** Flag inputs whose empirical batch/patch log-likelihood deviates significantly from the training set's expected entropy $\big| -\frac{1}{N}\sum \log p(x_i) - \hat{H}(p_{\text{train}}) \big| > \epsilon$ (catching *both* unusually low and unusually high densities).
3. **Switch to reconstruction or isolation:** Use a DAE/VAE reconstruction residual or Isolation Forest when exact density isn't actually required.

**Cross-questions to expect:**
- *"Would training longer or adding more coupling layers fix the CIFAR-10 vs SVHN failure?"* — No. Well-converged exact models exhibit the pathology *more* reliably because they learn the true density sharper, not flatter.
- *"Why does a 1D Gaussian intuition mislead people here?"* — In 1D, the mode holds most probability mass; in $D=1000$ dimensions, volume scales as $r^{D-1}$, pushing almost all probability mass onto a thin spherical shell away from the origin/mode.

**Trap:** Diagnosing the anomaly detector failure as "underfitting" or "insufficient training data." It is a geometric property of high-dimensional densities.

---

## 7. Takeaways & Connections

- **Normalizing Flows** achieve exact likelihood and single-pass sampling via invertible bijections with $O(d)$ triangular Jacobians (RealNVP, Glow), at the cost of no latent compression ($d_Z = d_X$).
- **Autoregressive Models** achieve exact likelihood via the chain rule $p(x) = \prod_i p(x_i \mid x_{<i})$, creating a fundamental parallel-training vs. $O(d)$ sequential-sampling asymmetry shared by every LLM.
- Beware the **OOD likelihood paradox**: high $\log p(x)$ does not guarantee in-distribution typicality in high dimensions.
- **LLM & Serving Bridge:** See [Transformer Block Internals](../../ai-engineering/08-transformer-and-nlp-foundations/04-transformer-block-internals.md) and [Inference Physics: Prefill, Decode & Roofline](../../ai-engineering/12-inference-serving-and-ai-infra/01-inference-physics-prefill-decode-and-roofline.md) for KV-cache memory-bandwidth physics at LLM scale.
- **Adjacent Modules:** [01 — Autoencoders & VAEs](01-autoencoders-and-vaes.md) · [02 — GANs](02-gans.md) · [03 — Diffusion Models & Flow Matching](03-diffusion-and-flow-matching.md) · [Anomaly Detection](../03-classical-ml/09-anomaly-detection.md).
