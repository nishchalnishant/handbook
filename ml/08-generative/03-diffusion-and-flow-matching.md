---
module: "08 — Generative Models"
topic: "Diffusion Models & Flow Matching"
subtopic: "DDPM, DDIM, Score Matching, Classifier-Free Guidance, Rectified Flow, Consistency Models, Latent Diffusion & DiT"
prerequisites: ["01-autoencoders-and-vaes.md", "02-gans.md"]
difficulty: "intermediate"
tags: ["diffusion", "ddpm", "ddim", "flow-matching", "rectified-flow", "cfg", "latent-diffusion", "dit", "consistency-models"]
status: "unread"
---

# Diffusion Models & Flow Matching

```mermaid
flowchart LR
    X0["Clean Latent z_0 (VAE Compressed)"] -->|"Forward Path: Noising / Linear Interp"| ZT["Noisy State z_t"]
    ZT --> DEN["Denoiser Backbone (U-Net or DiT)"]
    COND["Text / Control Conditioning"] -->|"Dropout p=0.1"| DEN
    DEN -->|"CFG: eps_u + s*(eps_c - eps_u)"| STEP["DDIM / Euler ODE Step (or Consistency Shortcut)"]
    STEP -->|"Iterative Refine"| Z0HAT["Clean Latent z_0_hat"]
    Z0HAT --> VAE["VAE Decoder (z -> Pixels)"]
```

## 1. The Problem & Intuition

GANs produce crisp images in a single forward pass, yet minimax instability and mode collapse break down as soon as you ask one model to cover billions of diverse text-to-image concepts. **Diffusion models** solve the stability problem by eliminating the adversary altogether: corrupt clean data gradually with Gaussian noise until only pure noise remains, then train a neural network via plain $L_2$ regression to reverse one step at a time.

Early pixel-space DDPMs solved training stability and mode coverage, yet introduced two severe engineering bottlenecks:

1. **Pixel-space compute explosion:** Denoising a $1024 \times 1024 \times 3$ image directly wastes FLOPs modeling imperceptible high-frequency pixel noise across $1{,}000$ sequential steps.
2. **Curved reverse ODE trajectories:** Variance-preserving DDPM schedules bend the denoising trajectory from noise back to data, forcing numerical solvers to take 20–50 small steps even under deterministic DDIM sampling.

Modern frontier generators (Stable Diffusion 3, FLUX, Sora/Veo-class models) resolve both bottlenecks through four stacked ideas: **Latent Diffusion** (compressing pixels with a perceptual VAE first), **Flow Matching / Rectified Flow** (straightening the ODE path so solvers converge in 15–28 steps, or 1–4 steps after **Consistency Distillation**), **Classifier-Free Guidance (CFG)** for sharp prompt adherence, and **Diffusion Transformers (DiT)** replacing convolutional U-Nets for predictable scaling laws.

---

## 2. First-Principles Mechanics

### Closed-Form Forward Noising & DDPM Objective

Define a fixed Markov chain $q(x_t \mid x_{t-1}) = \mathcal{N}\big(\sqrt{1 - \beta_t}\, x_{t-1},\; \beta_t I\big)$ over $t = 1, \dots, T$ with variance schedule $\{\beta_t\}$. Because independent Gaussians are closed under convolution, setting $\alpha_t = 1 - \beta_t$ and $\bar{\alpha}_t = \prod_{s=1}^t \alpha_s$ gives an exact closed-form marginal at any timestep $t$ in $O(1)$ without simulating steps $1 \dots t-1$:

$$q(x_t \mid x_0) = \mathcal{N}\!\left(\sqrt{\bar{\alpha}_t}\, x_0,\; (1 - \bar{\alpha}_t) I\right) \implies x_t = \sqrt{\bar{\alpha}_t}\, x_0 + \sqrt{1 - \bar{\alpha}_t}\, \epsilon, \quad \epsilon \sim \mathcal{N}(0, I)$$

This asymmetry explains why diffusion training is cheap while inference is iterative: during training, you sample a random $t \sim \text{Uniform}\{1, \dots, T\}$, jump directly to $x_t$ in one operation, and train a denoiser $\epsilon_\theta(x_t, t)$ via Ho et al.'s simplified regression objective:

$$\mathcal{L}_{\text{simple}}(\theta) = \mathbb{E}_{t,\, x_0,\, \epsilon}\!\left[\left\| \epsilon - \epsilon_\theta\!\left(\sqrt{\bar{\alpha}_t}\, x_0 + \sqrt{1 - \bar{\alpha}_t}\, \epsilon,\; t\right) \right\|_2^2\right]$$

Notice the deep link to **score matching**: Tweedie's formula connects the optimal noise predictor to the score function (gradient of log-density) of the noisy marginal:

$$\nabla_{x_t} \log p(x_t) = -\frac{\epsilon_\theta(x_t, t)}{\sqrt{1 - \bar{\alpha}_t}}$$

Predicting noise is mathematically identical to learning a rescaled score field that points uphill toward the data manifold—without ever computing an intractable normalizing constant $Z$.

### DDPM vs. DDIM Deterministic ODE Sampling

A trained $\epsilon_\theta$ predicts $\hat{x}_0 = \frac{x_t - \sqrt{1 - \bar{\alpha}_t}\,\epsilon_\theta(x_t, t)}{\sqrt{\bar{\alpha}_t}}$. **DDPM** reverses the Markov chain stochastically, injecting fresh Gaussian noise at every step and typically requiring $T = 1{,}000$ small steps to match the reverse variance.

**DDIM (Denoising Diffusion Implicit Models)** observes that $\mathcal{L}_{\text{simple}}$ depends only on the marginals $q(x_t \mid x_0)$, not the Markov transition path. Setting the injected noise variance $\sigma_t = 0$ defines a **deterministic non-Markovian probability-flow ODE** sharing the exact same marginals:

$$x_{t-1} = \sqrt{\bar{\alpha}_{t-1}}\, \hat{x}_0 + \sqrt{1 - \bar{\alpha}_{t-1}}\, \epsilon_\theta(x_t, t)$$

Without retraining a single weight, DDIM cuts sampling from $1{,}000$ steps down to **20–50 steps** and makes the mapping $x_T \leftrightarrow x_0$ deterministic and invertible (enabling smooth latent interpolation and real-image editing).

### Classifier-Free Guidance (CFG)

Unconditional or weakly conditioned models often ignore subtle prompt constraints. Rather than training a separate noisy-image classifier (**classifier guidance**, now obsolete), **Classifier-Free Guidance (CFG)** randomly drops the conditioning vector $c \to \varnothing$ around $10\%$ of the time during training so one model learns both conditional and unconditional predictions. At inference, it extrapolates away from $\varnothing$ toward $c$ with guidance scale $s > 1$:

$$\hat{\epsilon}_\theta(x_t, c) = \epsilon_\theta(x_t, \varnothing) + s \Big(\epsilon_\theta(x_t, c) - \epsilon_\theta(x_t, \varnothing)\Big)$$

Notice the compute cost: every denoising step requires **two forward passes** ($\varnothing$ and $c$, usually batched as `[2B, ...]`), making CFG a **$2\times$ NFE multiplier** unless guidance is explicitly distilled into the student weights.

### Rectified Flow / Flow Matching & Consistency Models

DDPM's variance-preserving schedule ($\sqrt{\bar{\alpha}_t}, \sqrt{1 - \bar{\alpha}_t}$) curves ODE trajectories in space-time, forcing solvers to take small steps to control discretization error. **Flow Matching / Rectified Flow** starts directly from the ODE instead of a discrete Markov chain. Given clean data $x_0 \sim p_{\text{data}}$ and noise $x_1 \sim \mathcal{N}(0, I)$, define the straight linear interpolation path for $t \in [0, 1]$:

$$x_t = (1 - t) x_0 + t\, x_1$$

Differentiating with respect to $t$ gives a constant target velocity $v_t = \frac{dx_t}{dt} = x_1 - x_0$, yielding an even simpler regression loss with no $\bar{\alpha}_t$ schedule:

$$\mathcal{L}_{\text{FM}}(\theta) = \mathbb{E}_{t,\, x_0,\, x_1}\!\left[\left\| v_\theta(x_t, t) - (x_1 - x_0) \right\|_2^2\right]$$

Straighter paths integrate accurately in 15–28 Euler steps (and **Reflow**—retraining on generated $(x_0, x_1)$ pairs—uncrosses trajectories further). To reach **1–4 steps**, **Consistency Models** train a shortcut network $f_\theta(x_t, t)$ enforcing self-consistency along the same ODE trajectory ($f_\theta(x_t, t) = f_\theta(x_{t'}, t') = x_0$ with boundary $f_\theta(x_0, 0) = x_0$), either by **consistency distillation** from a pretrained teacher or teacher-free **consistency training**.

### Latent Diffusion & Diffusion Transformers (DiT)

Instead of running $\epsilon_\theta$ or $v_\theta$ in RGB pixel space, **Latent Diffusion** freezes a perceptual VAE (with spatial downsample $f=8$, $C_z=4\text{ or }16$ channels) so a $1024 \times 1024 \times 3$ image becomes a $128 \times 128 \times C_z$ latent tensor—cutting spatial elements by $64\times$. **DiT** replaces convolutional U-Nets by splitting the latent into $p \times p$ patches, processing tokens with standard Transformer blocks (or joint multimodal text-image **MM-DiT** attention in SD3/FLUX), and injecting timestep/text vectors via **adaLN-Zero** (zero-initialized adaptive LayerNorm scale/shift parameters). For video, DiT adds temporal patches and factorized or 3D spacetime attention across frames.

| Paradigm | Forward Path | Prediction Target | Typical Steps (NFEs w/ CFG) | Key Tradeoff |
| :--- | :--- | :--- | :--- | :--- |
| **DDPM** | Curved VP Gaussian Markov chain | Noise $\epsilon$ (or $v$-pred) | 200–1,000 ($2\times$ w/ CFG) | Exact ancestral diversity; far too slow |
| **DDIM** | Same VP path, deterministic ODE | Noise $\epsilon$ | 20–50 ($2\times$ w/ CFG) | Zero retraining; curved path limits $<10$ steps |
| **Flow Matching** | Straight linear interpolation | Velocity $v = x_1 - x_0$ | 15–28 ($2\times$ w/ CFG) | Straighter ODE; cleaner high-res scaling w/ DiT |
| **Consistency / Distilled** | Trajectory shortcut $f_\theta(x_t, t) \to x_0$ | Clean origin $x_0$ | 1–4 ($1\times$ if CFG-distilled) | Interactive speed; mild fine-texture/diversity drop at 1 step |

---

## 3. Worked Numerical / Trace Example

Trace a 2D latent vector $x_0 = [2.0, -1.0]$ across DDIM, Classifier-Free Guidance, and Rectified Flow.

### Part A — Closed-Form Noising & One DDIM Step

Let $\bar{\alpha}_t = 0.64$ ($\sqrt{\bar{\alpha}_t} = 0.8$, $\sqrt{1 - \bar{\alpha}_t} = 0.6$) and draw $\epsilon = [-0.5, 1.0]$:
1. **Closed-form forward jump:**
   $$x_t = 0.8[2.0, -1.0] + 0.6[-0.5, 1.0] = [1.6 - 0.3,\; -0.8 + 0.6] = \mathbf{[1.3, -0.2]}$$
2. **Denoiser prediction & $\hat{x}_0$ estimate:** Suppose the network predicts $\epsilon_\theta(x_t, t) = [-0.4, 0.9]$:
   $$\hat{x}_0 = \frac{x_t - 0.6\,\epsilon_\theta}{0.8} = \frac{[1.3 - (-0.24),\; -0.2 - 0.54]}{0.8} = \frac{[1.54, -0.74]}{0.8} = \mathbf{[1.925, -0.925]}$$
3. **Deterministic DDIM step to $\bar{\alpha}_{t-1} = 0.81$** ($\sqrt{\bar{\alpha}_{t-1}} = 0.9$, $\sqrt{1 - \bar{\alpha}_{t-1}} = \sqrt{0.19} \approx 0.4359$):
   $$x_{t-1} = 0.9[1.925, -0.925] + 0.4359[-0.4, 0.9] = [1.7325 - 0.1744,\; -0.8325 + 0.3923] = \mathbf{[1.5581, -0.4402]}$$

### Part B — Classifier-Free Guidance Extrapolation

Suppose at step $t$, the unconditional pass gives $\epsilon_u = [0.1, -0.2]$, the conditional pass gives $\epsilon_c = [0.5, 0.6]$, and guidance scale is $s = 5.0$:
$$\hat{\epsilon} = [0.1, -0.2] + 5.0\big([0.5, 0.6] - [0.1, -0.2]\big) = [0.1, -0.2] + 5.0[0.4, 0.8] = \mathbf{[2.1, 3.8]}$$
Notice how CFG amplifies the prompt direction $\epsilon_c - \epsilon_u$ by $5\times$, trading off sample variance for strict alignment with $c$.

### Part C — Rectified Flow Linear Interpolation & Euler Step

With the same $x_0 = [2.0, -1.0]$ and noise $x_1 = [0.0, 1.0]$ at midpoint $t = 0.5$:
- Linear state: $x_{0.5} = (1 - 0.5)[2.0, -1.0] + 0.5[0.0, 1.0] = \mathbf{[1.0, 0.0]}$.
- Target velocity: $v^* = x_1 - x_0 = [0.0 - 2.0,\; 1.0 - (-1.0)] = \mathbf{[-2.0, 2.0]}$.
- Suppose $v_\theta(x_{0.5}, 0.5) = [-1.8, 2.2]$. Taking one backward Euler step $\Delta t = -0.5$ from $t=0.5 \to 0$:
  $$\hat{x}_0 = x_{0.5} - 0.5\, v_\theta = [1.0, 0.0] - 0.5[-1.8, 2.2] = \mathbf{[1.9, -1.1]}$$

---

## 4. Minimal Production / Reference Pattern

```python
from __future__ import annotations

import torch
import torch.nn as nn
import torch.nn.functional as F


def linear_alpha_bar(num_steps: int = 1000, beta_start: float = 1e-4, beta_end: float = 0.02) -> torch.Tensor:
    """Precompute cumulative signal retention alpha_bar_t for DDPM/DDIM."""
    betas = torch.linspace(beta_start, beta_end, num_steps)
    alphas = 1.0 - betas
    return torch.cumprod(alphas, dim=0)


def q_sample(x0: torch.Tensor, t: torch.Tensor, alpha_bar: torch.Tensor, noise: torch.Tensor) -> torch.Tensor:
    """Closed-form forward DDPM noising in O(1) regardless of timestep t."""
    ab_t = alpha_bar[t].view(-1, *([1] * (x0.ndim - 1)))
    return torch.sqrt(ab_t) * x0 + torch.sqrt(1.0 - ab_t) * noise


def flow_matching_loss(velocity_net: nn.Module, x0: torch.Tensor, cond: torch.Tensor | None = None) -> torch.Tensor:
    """Rectified Flow / Flow Matching training loss along straight linear paths."""
    b = x0.size(0)
    t = torch.rand(b, device=x0.device)
    t_view = t.view(b, *([1] * (x0.ndim - 1)))
    x1 = torch.randn_like(x0)  # t=1 is Gaussian noise, t=0 is clean data
    xt = (1.0 - t_view) * x0 + t_view * x1
    target_v = x1 - x0
    pred_v = velocity_net(xt, t, cond)
    return F.mse_loss(pred_v, target_v)


@torch.no_grad()
def euler_flow_sample_cfg(
    velocity_net: nn.Module,
    shape: tuple[int, ...],
    cond: torch.Tensor,
    uncond: torch.Tensor,
    steps: int = 20,
    cfg_scale: float = 5.0,
    device: str = "cpu",
) -> torch.Tensor:
    """Sample from noise (t=1) to data (t=0) via Euler ODE integration with CFG."""
    x = torch.randn(shape, device=device)
    dt = 1.0 / steps
    for i in range(steps):
        t_val = 1.0 - i * dt
        t = torch.full((shape[0],), t_val, device=device)
        # Batched 2x pass for Classifier-Free Guidance
        v_cond = velocity_net(x, t, cond)
        v_uncond = velocity_net(x, t, uncond)
        v_guided = v_uncond + cfg_scale * (v_cond - v_uncond)
        x = x - dt * v_guided
    return x


class ToyVelocityMLP(nn.Module):
    def __init__(self, dim: int = 4) -> None:
        super().__init__()
        self.net = nn.Sequential(nn.Linear(dim + 2, 32), nn.SiLU(), nn.Linear(32, dim))

    def forward(self, x: torch.Tensor, t: torch.Tensor, cond: torch.Tensor | None) -> torch.Tensor:
        c = torch.zeros(x.size(0), 1, device=x.device) if cond is None else cond
        return self.net(torch.cat([x, t.unsqueeze(-1), c], dim=-1))


if __name__ == "__main__":
    ab = linear_alpha_bar(100)
    x0 = torch.randn(4, 4)
    xt = q_sample(x0, torch.tensor([0, 25, 50, 99]), ab, torch.randn_like(x0))
    net = ToyVelocityMLP(dim=4)
    loss = flow_matching_loss(net, x0, torch.ones(4, 1))
    loss.backward()
    samples = euler_flow_sample_cfg(net, (2, 4), torch.ones(2, 1), torch.zeros(2, 1), steps=10)
    assert xt.shape == (4, 4) and samples.shape == (2, 4)
```

---

## 5. Failure Modes, Tradeoffs & Reality

| Failure Mode | Symptom | Root Cause | Fix |
| :--- | :--- | :--- | :--- |
| **CFG Oversaturation** | Neon colors, fried textures, distorted anatomy at $s > 10$ | Large extrapolation pushes latents off the natural data manifold | Keep $s \in [3.5, 7.5]$, use CFG rescaling, or guidance-distilled weights |
| **Non-Zero Terminal SNR Trap** | Model cannot generate pure dark/bright images; outputs hover around gray | Linear/cosine schedules leave $\bar{\alpha}_T > 0$, leaking data mean at $t=T$ | Enforce **Zero Terminal SNR** (rescale $\bar{\alpha}_T = 0$) + $v$-prediction |
| **VAE Bottle-Neck Blur ($C_z=4$)** | Tiny typography, faces, and fine textures smear on decode | 4-channel VAE lacks capacity for dense high-frequency pixels | Upgrade to 16-channel VAEs (SD3 / FLUX) |
| **Video Temporal Flicker** | Object identities morph between frames | Per-frame spatial denoising samples independent noise trajectories | Add 3D spacetime patches + temporal attention + causal video VAE |
| **High Serving Latency** | 28 steps $\times$ 2 CFG passes = 56 heavy forward passes per image | Sequential ODE integration + unbatched CFG doubling | Distill guidance & trajectory (Consistency / FLUX-schnell 4 steps) |

**What breaks first in practice:** Almost every production text-to-image latency audit reveals the exact same bottleneck: teams shrink the backbone or quantize aggressively while leaving **CFG enabled at $2\times$ NFE** across 30+ DDIM steps. Distilling guidance and switching to straight-path Flow Matching / Consistency Models yields a $10\text{–}15\times$ speedup before touching backbone width. Meanwhile, if an image generator mysteriously fails to render solid black night scenes or white backgrounds, check the noise schedule: a non-zero terminal $\bar{\alpha}_T$ leaks the training set's mean brightness into $x_T$, whereas at inference $x_T \sim \mathcal{N}(0, I)$ always has zero mean.

---

## 6. Interview Angles

### Q1 [Easy]: Why does DDPM's closed-form forward process make training fast, yet inference slow?
Because Gaussian noise is closed under addition, $x_t = \sqrt{\bar{\alpha}_t} x_0 + \sqrt{1 - \bar{\alpha}_t}\epsilon$ lets training jump directly to any random timestep $t$ in $O(1)$ without running $t$ sequential steps. In contrast, the reverse distribution $p(x_{t-1} \mid x_t)$ depends on the intractable multi-modal data distribution $p(x_0)$ and is only approximately Gaussian when step sizes are small—forcing inference to walk sequentially from $x_T$ back to $x_0$.

**Cross-questions to expect:**
- *"What happens if you swap DDPM for DDIM at inference without retraining?"* — DDIM uses the identical trained $\epsilon_\theta$ weights via a deterministic probability-flow ODE, cutting steps from 1,000 to 20–50.
- *"Why does DDPM use Gaussian noise specifically?"* — Gaussians are closed under linear combinations and have simple closed-form KL divergences and score functions.

**Trap:** Describing the closed-form forward equation as an inference optimization. It accelerates *training* only; inference still requires iterative denoising.

### Q2 [Medium]: How does Flow Matching (Rectified Flow) differ from DDPM mathematically, and why did frontier models combine it with DiT?
DDPM uses a curved variance-preserving stochastic schedule ($\sqrt{\bar{\alpha}_t}, \sqrt{1-\bar{\alpha}_t}$) and regresses added noise $\epsilon$, which implies a curved reverse ODE path. **Flow Matching** defines a direct linear interpolation $x_t = (1-t)x_0 + t x_1$ and regresses the constant velocity field $v_\theta(x_t, t) \approx x_1 - x_0$. Straight trajectories suffer far less ODE discretization error, allowing sharp synthesis in 15–28 steps (and 1–4 steps after reflow/distillation).

Combining Flow Matching with **DiT (Diffusion Transformers)** replaces convolutional U-Nets—whose skip-connected multi-scale CNNs plateau unpredictably—with patchified isotropic Transformer blocks conditioned via adaLN-Zero. That lets image and video generators inherit predictable Transformer scaling laws, FlashAttention, and joint multimodal text-image attention (MM-DiT).

**Cross-questions to expect:**
- *"Is Flow Matching a completely separate model family from diffusion?"* — No. Both learn time-dependent vector fields transporting noise to data; DDPM's forward SDE corresponds to one specific curved probability path, while Flow Matching generalizes the path choice.
- *"How do Consistency Models push steps all the way down to 1–4?"* — By training $f_\theta(x_t, t)$ so every point along an ODE trajectory maps directly to its clean origin $x_0$ in one evaluation, either via distillation from a teacher ODE or self-consistency training.

**Trap:** Saying "Flow Matching is just Normalizing Flows." Normalizing flows require invertible architectures with tractable Jacobian determinants; Rectified Flow uses arbitrary unconstrained DiT/U-Net backbones trained via simulation-free regression.

### Q3 [Hard]: Your Latent Diffusion service takes 4.5 seconds per $1024 \times 1024$ image and occasionally ignores spatial layout constraints in prompts. Walk through how you optimize latency and fix layout adherence.
Break down per-image latency strictly as: $\text{Steps} \times \text{CFG Multiplier} \times \text{Pass Cost} + \text{VAE Decode}$:
1. **Eliminate the $2\times$ CFG multiplier & cut steps:** Apply **guidance distillation + trajectory/consistency distillation** (e.g., Rectified Flow distilled to 4–8 steps, CFG baked into conditioning), reducing NFEs from $\sim 56$ ($28 \times 2$) down to $4\text{–}8$ ($7\text{–}14\times$ faster).
2. **Optimize per-pass & VAE cost:** Compile the DiT with `torch.compile` + FP8/BF16 FlashAttention, and batch requests cleanly (unlike autoregressive LLMs, every image in a batch runs identical step counts).
3. **Fix spatial layout without raising CFG blindly:** Text cross-attention alone struggles with strict geometry/counts. Attach a **ControlNet** (zero-initialized encoder clones for Canny edges, depth maps, or pose skeletons) or regional attention masking; never rely on raising $s > 10$, which causes color clipping without fixing geometry.

**Cross-questions to expect:**
- *"Why does ControlNet initialize its connector layers (`zero_conv`) to exact zeros?"* — So at training step 0 it adds zero perturbation to the frozen pretrained DiT/U-Net, preserving generation quality while gradients warm up smoothly.
- *"Why can't FID detect whether your distilled 4-step model broke prompt adherence?"* — FID compares marginal feature distributions without conditioning on prompts; pair FID with CLIPScore / VQA-based compositional benchmarks and human side-by-side evals.

**Trap:** Reaching for a smaller backbone before checking step count and the $2\times$ CFG multiplier—the sampler configuration usually hides an order of magnitude more latency.

---

## 7. Takeaways & Connections

- Diffusion replaces fragile adversarial training with stable $L_2$ regression enabled by the **closed-form Gaussian forward process**.
- **DDIM** reframes reverse sampling as a deterministic ODE (20–50 steps); **Flow Matching / Rectified Flow** straightens the interpolation path ($x_t = (1-t)x_0 + t x_1$) so solvers converge even faster; **Consistency Models** shortcut trajectories to 1–4 steps.
- Modern frontier pipelines pair **Latent Diffusion** (perceptual VAE compression) with **DiT** backbones and **Classifier-Free Guidance** ($2\times$ NFE cost unless distilled).
- **Production Multimodal Deep-Dive:** See [Image & Video Generation & Understanding](../../ai-engineering/16-multimodal-and-voice-ai/02-image-and-video-generation-and-understanding.md) for ControlNet/LoRA recipes, video spacetime attention math, and C2PA/SynthID provenance.
- **Adjacent Modules:** [01 — Autoencoders & VAEs](01-autoencoders-and-vaes.md) · [02 — GANs](02-gans.md) · [04 — Normalizing Flows & Autoregressive Models](04-normalizing-flows-and-autoregressive.md) · [Architecture Selection](../06-architectures/04-gnn-and-architecture-selection.md).
