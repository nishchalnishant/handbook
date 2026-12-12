---
module: "05 — Deep Learning Core"
topic: "Normalization"
subtopic: "BatchNorm Train/Eval Skew, LayerNorm vs RMSNorm, GroupNorm, Pre-LN vs Post-LN, and QK-Norm"
prerequisites: ["03-weight-initialization.md", "04-hidden-layers-and-skip-connections.md"]
difficulty: "intermediate"
tags: ["normalization", "batchnorm", "layernorm", "rmsnorm", "groupnorm", "pre-ln", "qk-norm"]
status: "unread"
---

# Normalization

```mermaid
flowchart LR
    T["Activation Tensor<br/>(N, C, H, W) or (B, T, D)"] --> BN["BatchNorm<br/>Norm over (N, H, W) per C<br/>(Needs large N; train/eval differ)"]
    T --> LN["LayerNorm / RMSNorm<br/>Norm over D per token<br/>(Batch-independent; LLM default)"]
    T --> GN["GroupNorm<br/>Norm over (C/G, H, W) per N<br/>(Small-batch vision)"]
    T --> IN["InstanceNorm<br/>Norm over (H, W) per (N, C)<br/>(Style transfer)"]
```

## 1. The Problem & Intuition

Even with perfect initialization at step 0, weights begin drifting immediately once training starts. Deeper layers see activations whose mean and variance fluctuate wildly across steps and across channels, pushing nonlinearities into flat saturation zones or causing gradient norms to vary by orders of magnitude across layers.

The original BatchNorm paper (Ioffe & Szegedy, 2015) framed this as **Internal Covariate Shift (ICS)** — each layer chasing a moving input distribution from layers below. Later experiments (Santurkar et al., 2018) showed that even when covariate shift is deliberately injected *after* normalization, BatchNorm still dramatically accelerates training because **re-normalizing activations smooths the Lipschitz constant of the loss landscape**, making gradients far better conditioned so larger learning rates stay stable. All modern normalization layers share one mathematical core — rescale activations to controlled statistics, then apply learnable parameters — differing purely in **which tensor axes** they average over.

---

## 2. First-Principles Mechanics

### Batch Normalization (Batch-Dependent)

For a mini-batch of $m$ samples (and spatial positions $H \times W$ in `BatchNorm2d`), BatchNorm normalizes **each channel/feature independently across the batch**:

$$\mu_B = \frac{1}{m} \sum_{i=1}^{m} x_i, \qquad \sigma_B^2 = \frac{1}{m} \sum_{i=1}^{m} (x_i - \mu_B)^2, \qquad y_i = \gamma \frac{x_i - \mu_B}{\sqrt{\sigma_B^2 + \epsilon}} + \beta$$

Learnable scale $\gamma$ and shift $\beta$ let the network recover the identity transform if zero-mean unit-variance is suboptimal. During training, BatchNorm maintains exponential moving averages (`running_mean`, `running_var`) as non-learnable **buffers**; at inference (`model.eval()`), it freezes those buffers instead of computing batch stats.

**What breaks with BatchNorm:**
1. **Small batches ($N < 8$):** Batch statistics become noisy; at $N = 1$ in `train()` mode, $\sigma_B^2 = 0$ and every activation collapses to $\beta$!
2. **Gradient accumulation trap:** BatchNorm computes stats per micro-batch forward pass, *not* across accumulated micro-batches.
3. **Variable-length padded sequences:** Padding tokens corrupt batch means and variances, and autoregressive decoding runs at $B = 1$ per step.

### LayerNorm vs. RMSNorm (Batch-Independent)

**LayerNorm** normalizes each token/example $\mathbf{x} \in \mathbb{R}^d$ independently across its $d$ feature dimensions — eliminating all dependence on batch size, sequence length, and train/eval switching:

$$\mu = \frac{1}{d}\sum_{j=1}^d x_j, \qquad \sigma^2 = \frac{1}{d}\sum_{j=1}^d (x_j - \mu)^2, \qquad \operatorname{LN}(\mathbf{x}) = \gamma \odot \frac{\mathbf{x} - \mu}{\sqrt{\sigma^2 + \epsilon}} + \beta$$

**RMSNorm** (Zhang & Sennrich, 2019 — default in LLaMA, Qwen, Mistral, Gemma) observes that LayerNorm's optimization benefit comes from **re-scaling invariance**, not mean re-centering. Dropping $\mu$ and shift $\beta$ saves one full reduction pass across $d$:

$$\operatorname{RMS}(\mathbf{x}) = \sqrt{\frac{1}{d}\sum_{j=1}^d x_j^2 + \epsilon}, \qquad \operatorname{RMSNorm}(\mathbf{x}) = \gamma \odot \frac{\mathbf{x}}{\operatorname{RMS}(\mathbf{x})}$$

Removing one pass over $d$ reduces HBM memory traffic inside the norm kernel, speeding up normalization by **10–15%** with identical or better perplexity.

### GroupNorm & InstanceNorm (Vision Spatial Axes)

- **GroupNorm:** Splits $C$ channels into $G$ groups per sample and normalizes over $(C/G, H, W)$. Notice the unification: **$G = 1$ is LayerNorm** over all channels, **$G = C$ is InstanceNorm**, and $G = 32$ is standard for object detection/segmentation (`Mask R-CNN`) where high-res images force batch sizes of $1$–$2$ per GPU.
- **InstanceNorm / AdaIN:** Normalizes each $(N, C)$ map over $(H, W)$ independently. Used in style transfer because per-channel spatial mean and variance encode image color/texture style.

### Pre-LN vs. Post-LN & QK-Norm in Transformers

- **Post-LN (2017 Transformer, BERT):** $\mathbf{x}_{l+1} = \operatorname{Norm}(\mathbf{x}_l + \operatorname{Sublayer}(\mathbf{x}_l))$. Every backward gradient crosses $2L$ norm Jacobians on the main trunk, causing early training divergence at depth without aggressive warmup.
- **Pre-LN (GPT-2+, LLaMA):** $\mathbf{x}_{l+1} = \mathbf{x}_l + \operatorname{Sublayer}(\operatorname{Norm}(\mathbf{x}_l))$. Leaves the residual highway completely unnormalized so gradients pass cleanly via $+I$, requiring only a **final Norm** right before the LM head so growing residual norms do not explode logits.
- **QK-Norm:** At large scale, attention dot products $\mathbf{q}^\top \mathbf{k} / \sqrt{d_k}$ can grow arbitrarily large as $W_Q, W_K$ norms increase, collapsing attention softmax to near-one-hot entropy collapse. Applying `RMSNorm`/`LayerNorm` directly to $Q$ and $K$ vectors per head before dot products (**QK-Norm**, used in Gemma 2/3, ViT-22B, Qwen3) bounds attention logits cleanly.

| Method | Axes Averaged | Batch-Independent? | Train = Eval? | Primary Use Case |
| :--- | :--- | :--- | :--- | :--- |
| **BatchNorm** | $(N, H, W)$ per $C$ | No | No (running stats) | Large-batch CNNs |
| **LayerNorm** | $D$ per token/sample | Yes | Yes | BERT, GPT-2, ViT |
| **RMSNorm** | $D$ per token (RMS only) | Yes | Yes | Modern LLMs (LLaMA, Qwen, Mistral) |
| **GroupNorm** | $(C/G, H, W)$ per $N$ | Yes | Yes | Small-batch detection / segmentation |
| **InstanceNorm** | $(H, W)$ per $(N, C)$ | Yes | Yes | Style transfer / AdaIN |
| **SpectralNorm** | Weight singular value $\sigma_1(W)$ | Yes | Yes | 1-Lipschitz GAN discriminators |

---

## 3. Worked Numerical / Trace Example

### Part A: LayerNorm vs. RMSNorm on $\mathbf{x} = [2.0, 0.0, -2.0, 4.0]$ ($\gamma = \mathbf{1}, \beta = \mathbf{0}, \epsilon = 0$)

1. **LayerNorm:**
   - Mean: $\mu = \frac{2.0 + 0.0 - 2.0 + 4.0}{4} = \mathbf{1.0}$
   - Centered: $\mathbf{x} - \mu = [1.0, -1.0, -3.0, 3.0]$
   - Variance: $\sigma^2 = \frac{1^2 + (-1)^2 + (-3)^2 + 3^2}{4} = \frac{20}{4} = 5.0 \implies \sigma = \sqrt{5} \approx \mathbf{2.2361}$
   - Output: $\operatorname{LN}(\mathbf{x}) = \frac{[1, -1, -3, 3]}{2.2361} = \mathbf{[0.4472, -0.4472, -1.3416, 1.3416]}$ (exact zero mean, unit variance).

2. **RMSNorm:**
   - Root Mean Square: $\operatorname{RMS}(\mathbf{x}) = \sqrt{\frac{2^2 + 0^2 + (-2)^2 + 4^2}{4}} = \sqrt{\frac{24}{4}} = \sqrt{6} \approx \mathbf{2.4495}$
   - Output: $\operatorname{RMSNorm}(\mathbf{x}) = \frac{[2, 0, -2, 4]}{2.4495} = \mathbf{[0.8165, 0.0000, -0.8165, 1.6330]}$ (mean shifted to $0.408$, unit second moment $\frac{1}{4}\sum y_i^2 = 1.0$).

### Part B: BatchNorm `train()` Skew at $B = 1$ vs. `eval()`

Suppose a trained `BatchNorm1d` feature has `running_mean = 2.0`, `running_var = 4.0`, $\gamma = 1, \beta = 0$. Test input $x = 6.0$ arrives at batch size $1$:
- **Correct (`model.eval()`):** $(6.0 - 2.0) / \sqrt{4.0} = \mathbf{+2.0}$ (preserves signal!).
- **Bug (`model.train()` at $B=1$):** $\mu_B = 6.0, \sigma_B^2 = 0.0 \implies (6.0 - 6.0)/\sqrt{\epsilon} = \mathbf{0.0}$ (every sample outputs identical $\beta = 0$, completely destroying predictions!).

---

## 4. Minimal Production / Reference Pattern

```python
from __future__ import annotations

import torch
import torch.nn as nn


class RMSNorm(nn.Module):
    """Mixed-precision safe RMSNorm: compute variance in fp32, cast back."""

    def __init__(self, dim: int, eps: float = 1e-6) -> None:
        super().__init__()
        self.eps = eps
        self.weight = nn.Parameter(torch.ones(dim))

    def forward(self, x: torch.Tensor) -> torch.Tensor:
        orig_dtype = x.dtype
        x_fp32 = x.float()
        rms_inv = torch.rsqrt(x_fp32.pow(2).mean(dim=-1, keepdim=True) + self.eps)
        return (x_fp32 * rms_inv).to(orig_dtype) * self.weight


class PreNormBlockWithQKNorm(nn.Module):
    """Pre-LN Transformer residual block demonstrating RMSNorm + QK-Norm."""

    def __init__(self, dim: int, num_heads: int) -> None:
        super().__init__()
        assert dim % num_heads == 0
        self.num_heads = num_heads
        self.head_dim = dim // num_heads
        self.attn_norm = RMSNorm(dim)
        self.qkv = nn.Linear(dim, 3 * dim, bias=False)
        self.q_norm = RMSNorm(self.head_dim)
        self.k_norm = RMSNorm(self.head_dim)
        self.out_proj = nn.Linear(dim, dim, bias=False)

    def forward(self, x: torch.Tensor) -> torch.Tensor:
        b, t, d = x.shape
        h = self.attn_norm(x)
        q, k, v = self.qkv(h).view(b, t, 3, self.num_heads, self.head_dim).unbind(dim=2)
        q, k = self.q_norm(q).transpose(1, 2), self.k_norm(k).transpose(1, 2)
        v = v.transpose(1, 2)
        attn_out = torch.nn.functional.scaled_dot_product_attention(q, k, v, is_causal=True)
        return x + self.out_proj(attn_out.transpose(1, 2).reshape(b, t, d))
```

---

## 5. Failure Modes, Tradeoffs & Reality

| Failure Mode | Symptom | Root Cause | Fix |
| :--- | :--- | :--- | :--- |
| **Missing `model.eval()` on BatchNorm** | Wildly erratic or collapsed accuracy at serving ($B=1$) | `BatchNorm` uses batch mean/var (0 variance at $B=1$) instead of running stats | Always call `model.eval()` before validation or serving |
| **Small-batch BatchNorm + Grad Accumulation** | Noisy loss curves even with `accum_steps=16` | `BatchNorm` normalizes each micro-batch independently, ignoring accumulation | Use `SyncBatchNorm` (multi-GPU), `GroupNorm`, or `LayerNorm` |
| **Dropout before BatchNorm** | Train accuracy fine, test accuracy inexplicably lower | Dropout scales training variance differently from inference, skewing BN running stats | Place Dropout *after* BN, or omit Dropout when BN regularizes enough |
| **Missing Final Norm in Pre-LN** | Uncalibrated logits, unstable LM head training | Additive Pre-LN residual norms grow monotonically with depth | Always insert one final `LayerNorm`/`RMSNorm` before the output head |
| **Norm reduction in `fp16` / `bf16`** | Subtle precision drift or overflow in `x^2.mean()` | Squaring large activations in 16-bit precision loses accuracy | Upcast to `.float()` (`fp32`) inside normalization, then cast back |

### What Breaks First in Practice

When fine-tuning a pretrained CNN (e.g., ResNet-50) with a frozen backbone (`requires_grad=False`), engineers frequently forget that **BatchNorm's `running_mean` and `running_var` are buffers, not parameters** — leaving the backbone in `model.train()` mode silently overwrites pretrained running statistics on the tiny target batch! Freezing a BatchNorm backbone requires both `requires_grad = False` and `.eval()` on the frozen norm layers.

---

## 6. Interview Angles

### Q: Why did LayerNorm / RMSNorm replace BatchNorm in Transformers, and why does BatchNorm break at batch size 1 during training? [Easy]

BatchNorm normalizes across the `(batch, spatial/seq)` axes per feature, so it needs large, uniform batches to estimate stable statistics and relies on running EMA buffers at inference. In Transformers, sequences have variable padded lengths (which skew batch averages), micro-batches during large-model training can be $1$–$2$, and autoregressive decoding runs one token at a time. LayerNorm and RMSNorm normalize across the feature dimension *within each token independently*, making behavior identical across batch sizes and between training and inference.

**Cross-questions to expect:**
- *"What happens to BatchNorm at inference with batch size 1?"* — Inference works fine *provided `model.eval()` is set*, because it uses stored running buffers rather than batch stats; the batch-size-1 collapse is a `train()`-mode failure.
- *"Why does `GroupNorm` beat `BatchNorm` in object detection?"* — High-resolution detectors (`1024x1024`) fit only $1$–$2$ images per GPU; GroupNorm normalizes over channel groups per image with zero batch dependency.

**Trap:** Claiming "BatchNorm doesn't work at inference with batch size 1." That confuses `train()`-mode batch statistics with `eval()`-mode running averages.

### Q: Does BatchNorm work by eliminating Internal Covariate Shift? [Medium]

That was the original hypothesis (Ioffe & Szegedy, 2015), and interviewers still reference the term, but Santurkar et al. (2018) disproved it as the primary cause: injecting artificial covariate shift *after* BatchNorm left its speedups intact. The real mechanism is **loss-landscape smoothing** — normalizing layer inputs bounds the Lipschitz constant of the loss and its gradients, stabilizing larger learning rates and accelerating convergence.

**Cross-questions to expect:**
- *"Why keep $\gamma$ and $\beta$ if we just normalized to mean 0, variance 1?"* — Zero mean and unit variance may restrict representational capacity (e.g., pushing activations onto the linear center of `Sigmoid`/`Tanh`); $\gamma$ and $\beta$ let the network recover any scale/shift, including the identity map.
- *"Why does RMSNorm drop $\mu$ and $\beta$?"* — Re-scaling invariance provides virtually all the landscape smoothing; skipping mean subtraction cuts HBM reads/writes in the norm kernel by $\sim 10$–$15\%$.

**Trap:** Presenting "reducing internal covariate shift" as settled scientific fact rather than the historical motivation.

### Q: Compare Pre-LN, Post-LN, and QK-Norm in deep Transformers, and explain the Dropout-before-BatchNorm variance shift. [Hard]

In Post-LN ($x_{l+1} = \operatorname{LN}(x_l + F(x_l))$), every backward gradient crosses $L$ normalization Jacobians along the main trunk, causing early gradient explosion/vanishing without careful LR warmup. Pre-LN ($x_{l+1} = x_l + F(\operatorname{LN}(x_l))$) keeps the residual highway unnormalized ($+I$ gradient path), enabling stable deep training at the cost of requiring a mandatory Final Norm before the unembedding head; **QK-Norm** adds `RMSNorm` onto $Q$ and $K$ heads to prevent attention-logit blowup at massive scale. Separately, placing Dropout *before* BatchNorm creates a **train/eval variance shift** (Li et al., 2019): Dropout scales active units during training, altering the variance recorded in BN's running buffers, which then mis-scale undropped activations at inference.

**Cross-questions to expect:**
- *"Why do Pre-LN models sometimes under-utilize deeper layers compared to Post-LN?"* — Because the residual stream norm $\|x_l\|$ grows monotonically with depth, making later sublayer updates relatively small compared to the stream; Gemma-2 style Sandwich Norm (Pre+Post norm inside the residual branch) mitigates this while keeping the skip clean.
- *"Does Dropout before LayerNorm cause the same running-stat variance shift?"* — No; LayerNorm computes fresh per-token stats at both train and test time with no stored running variance buffers.

**Trap:** Mixing up Post-LN vs Pre-LN placement with Sandwich Norm, or assuming gradient accumulation fixes noisy small-batch BatchNorm stats.

---

## 7. Takeaways & Connections

- Normalization smooths the optimization landscape; the key architectural distinction is **which axes** are averaged (`(N, H, W)` in BatchNorm vs `D` per token in LayerNorm/RMSNorm vs `(C/G, H, W)` in GroupNorm).
- Pre-LN + RMSNorm + Final Norm (+ QK-Norm at scale) is the modern Transformer convergence standard because it preserves an unnormalized identity gradient highway.
- Never forget `model.eval()` for BatchNorm inference or frozen-backbone fine-tuning, and always compute norm reductions in `fp32` inside mixed precision.
- **Next:** See how normalization interacts with Dropout and DropBlock in [08-regularization.md](08-regularization.md), how `nn.Module` buffers work in [09-pytorch-fundamentals.md](09-pytorch-fundamentals.md), and full Transformer block internals in [../../ai-engineering/08-transformer-and-nlp-foundations/04-transformer-block-internals.md](../../ai-engineering/08-transformer-and-nlp-foundations/04-transformer-block-internals.md).
