---
module: "05 — Deep Learning Core"
topic: "Regularization in Deep Networks"
subtopic: "L1/L2 Weight Decay, Inverted Dropout, Border-Corrected DropBlock2D, DropPath, MixUp/CutMix, and Early Stopping"
prerequisites: ["05-loss-functions.md", "06-optimisers.md", "07-normalization.md"]
difficulty: "intermediate"
tags: ["regularization", "dropout", "dropblock", "droppath", "weight-decay", "mixup", "cutmix"]
status: "unread"
---

# Regularization in Deep Networks

```mermaid
flowchart TD
    O["Goal: Close Train-Val Generalization Gap"] --> W["Parameter Penalties<br/>(AdamW Decoupled Decay / L1)"]
    O --> N["Stochastic Perturbation"]
    N -->|"Dense / Transformer FFN"| D["Inverted Dropout (Scale 1/(1-p))"]
    N -->|"Convolutional Feature Maps"| DB["DropBlock2D (Contiguous BxB Blocks<br/>+ Border-Corrected Gamma)"]
    N -->|"Deep Residual Stacks"| DP["DropPath / Stochastic Depth<br/>(Drop Entire Branches)"]
    O --> DM["Data & Target Mixing<br/>(Augmentation / MixUp / CutMix / Label Smoothing)"]
    O --> ES["Early Stopping (Patience on Val + Separate Test Set)"]
```

## 1. The Problem & Intuition

Modern neural networks routinely hold millions or billions of parameters — more than enough capacity to memorize random labels and dataset quirks down to zero training loss. Yet blindly shrinking the network hurts representation power or triggers underfitting, while naively copying classical tricks onto the wrong architecture silently fails:
- Applying **L2 penalty in Adam** scales decay unevenly across weights (requiring [AdamW](06-optimisers.md)).
- Applying **pixel-wise Dropout** to convolutional feature maps achieves almost nothing because neighboring pixels in a feature map are strongly spatially correlated and pass the exact same signal around dropped pixels.
- Sampling **DropBlock** seeds uniformly across all $(H, W)$ without accounting for borders under-drops the true target fraction $p$.

Effective deep-learning regularization matches the **structural redundancy** of the layer you are constraining.

---

## 2. First-Principles Mechanics

### L2 Weight Decay vs. L1 Sparsity

- **L2 / Weight Decay ($\frac{\lambda}{2}\sum w^2$):** Corresponds to a Gaussian prior on weights; gradient $\lambda w$ shrinks large weights faster than small weights ($w \leftarrow w(1 - \eta\lambda) - \eta\nabla\mathcal{L}$). In AdamW, this decay bypasses the adaptive denominator.
- **L1 ($\lambda \sum |w|$):** Corresponds to a Laplace prior; gradient $\lambda\operatorname{sign}(w)$ applies constant push toward zero regardless of magnitude, driving irrelevant weights to exact zero via proximal soft-thresholding (rarely used in dense/attention backbones, common in sparse autoencoders).

### Inverted Dropout

During training, **inverted dropout** zeroes each activation independently with probability $p$ and divides surviving activations by $(1 - p)$:

$$\mathbf{h}' = \frac{\mathbf{h} \odot \mathbf{m}}{1 - p}, \qquad m_i \sim \operatorname{Bernoulli}(1 - p)$$

Because $\mathbb{E}[m_i / (1 - p)] = (1 - p)/(1 - p) = 1$, expected activations during training match inference **without touching weights at test time** (`model.eval()` makes Dropout an identity pass-through). Mechanistically, Dropout prevents **co-adaptation** across neurons and approximates simultaneous training of $2^n$ weight-sharing sub-networks. Typical rates: $p = 0.5$ in wide MLP classifier heads, $0.0\text{--}0.1$ in modern Transformers (large single-epoch LLM pretraining typically uses $0.0$, re-enabling $0.05\text{--}0.1$ during small-dataset fine-tuning).

### DropBlock2D (Fixing Spatial Correlation & Border Bias)

In a Conv2d feature map, adjacent activations share overlapping receptive fields — dropping isolated pixels lets the next convolution immediately reconstruct the missing feature from neighbors. **DropBlock** (Ghiasi et al., 2018) drops contiguous $B \times B$ spatial blocks instead.

Two subtle details make an implementation **mathematically unbiased**:
1. **Valid inner seed region:** A $B \times B$ block centered at $(i, j)$ fits completely inside an $H \times W$ map only when its center sits in the inner $(H - B + 1) \times (W - B + 1)$ subgrid (padding $= \lfloor B/2 \rfloor$ around the border). If you sample seeds with rate $p / B^2$ inside the inner subgrid only, border pixels are dropped less often; to achieve an expected drop rate $p$ across the full $H \times W$ map, you must scale the Bernoulli seed probability $\gamma$ by the area ratio:
   $$\gamma = \frac{p}{B^2} \cdot \frac{H \cdot W}{(H - B + 1)(W - B + 1)}$$
2. **Exact surviving activation normalization:** Overlapping $B \times B$ blocks can intersect, making the realized fraction of kept units slightly higher than $1 - p$. Normalizing each sample (or batch) by the actual ratio `mask.numel() / (mask.sum() + eps)` (or per-sample `valid_area / kept_count`) guarantees $\mathbb{E}[\mathbf{x}_{\text{out}}] = \mathbf{x}$ exactly!

### DropPath (Stochastic Depth)

In very deep residual networks (ViT, Swin, ConvNeXt, EfficientNet), individual neuron dropout leaves redundant blocks intact. **DropPath** randomly drops an entire residual branch $\mathcal{F}_l(\mathbf{x}_l)$ per sample during training while scaling surviving branches by $1 / (1 - p_l)$:

$$\mathbf{x}_{l+1} = \mathbf{x}_l + \frac{b_l}{1 - p_l} \mathcal{F}_l(\mathbf{x}_l), \qquad b_l \sim \operatorname{Bernoulli}(1 - p_l)$$

Because shallow layers extract foundational features, drop probability typically ramps linearly from $0$ at layer $1$ to $p_{\max}$ (e.g., $0.1\text{--}0.3$) at layer $L$.

### Data Augmentation, MixUp, CutMix & Early Stopping

- **Data Augmentation:** Label-preserving transforms (`RandomResizedCrop`, `HorizontalFlip`, `ColorJitter`) teach explicit invariances. Never apply label-breaking transforms (e.g., flipping digits `'6'`/`'9'` or asymmetric medical scans).
- **MixUp:** $\tilde{\mathbf{x}} = \lambda \mathbf{x}_i + (1 - \lambda)\mathbf{x}_j$, $\tilde{\mathbf{y}} = \lambda \mathbf{y}_i + (1 - \lambda)\mathbf{y}_j$ with $\lambda \sim \operatorname{Beta}(\alpha, \alpha)$ smooths decision boundaries and improves calibration.
- **CutMix:** Cuts a rectangular patch of area ratio $1 - \lambda$ from $\mathbf{x}_j$ and pastes it onto $\mathbf{x}_i$, keeping local pixel statistics sharp while mixing labels proportionally.
- **Early Stopping:** Saves the checkpoint at minimum validation loss using a patience window ($k$ non-improving epochs). Remember that stopping on validation couples model selection to that split — report final numbers on a **separate held-out test set**.

---

## 3. Worked Numerical / Trace Example

### Part A: Inverted Dropout Scaling

Given hidden vector $\mathbf{h} = [2.0, 4.0, -1.0, 3.0]$ with drop rate $p = 0.5$ and mask $\mathbf{m} = [1, 0, 1, 0]$:
- **Training (`inverted dropout`):** scale surviving entries by $\frac{1}{1 - 0.5} = 2.0$:
  $$\mathbf{h}' = 2.0 \times [2.0, 0.0, -1.0, 0.0] = \mathbf{[4.0, 0.0, -2.0, 0.0]}$$
  Notice $\mathbb{E}[h'_i] = 0.5(2 h_i) + 0.5(0) = h_i$ matches `model.eval()` output $[2.0, 4.0, -1.0, 3.0]$ identically.

### Part B: DropBlock2D Border-Corrected $\gamma$

Suppose a Conv feature map has $H = W = 14$, block size $B = 5$ (`pad = 2`), and target drop rate $p = 0.1$:
- Valid inner seed grid: $(14 - 5 + 1) \times (14 - 5 + 1) = 10 \times 10 = \mathbf{100}$ valid center positions out of $14 \times 14 = 196$ total pixels.
- **Buggy naive formula** ($\gamma = p / B^2$): $0.1 / 25 = \mathbf{0.0040}$, yielding only $0.004 \times 100 \times 25 / 196 \approx \mathbf{5.1\%}$ dropped area when seeds are restricted cleanly inside the valid inner grid (nearly $2\times$ under-regularized!).
- **Border-corrected $\gamma$:**
  $$\gamma = \frac{0.1}{25} \cdot \frac{196}{100} = 0.004 \times 1.96 = \mathbf{0.00784}$$
  Expected masked area $= 0.00784 \times 100 \times 25 = 19.6$ pixels out of $196 = \mathbf{10.0\%}$ (before minor block-overlap adjustments, which per-sample `mask.numel() / (mask.sum() + 1e-6)` removes exactly!).

### Part C: MixUp Interpolation

Two samples with one-hot labels $\mathbf{y}_1 = [1, 0, 0]$ (cat), $\mathbf{y}_2 = [0, 1, 0]$ (dog), sampled $\lambda = 0.7 \sim \operatorname{Beta}(0.4, 0.4)$:
- Blended input: $\tilde{\mathbf{x}} = 0.7 \mathbf{x}_1 + 0.3 \mathbf{x}_2$.
- Soft target: $\tilde{\mathbf{y}} = \mathbf{[0.7, 0.3, 0.0]}$.

---

## 4. Minimal Production / Reference Pattern

```python
from __future__ import annotations

import torch
import torch.nn as nn
import torch.nn.functional as F


class DropBlock2D(nn.Module):
    """Unbiased DropBlock2D with valid inner seed region & exact mask normalization."""

    def __init__(self, block_size: int = 5, drop_prob: float = 0.1) -> None:
        super().__init__()
        if block_size % 2 == 0:
            raise ValueError("block_size should be odd for symmetric max_pool2d expansion.")
        self.block_size = block_size
        self.drop_prob = drop_prob

    def forward(self, x: torch.Tensor) -> torch.Tensor:
        if not self.training or self.drop_prob == 0.0:
            return x
        b, c, h, w = x.shape
        if h < self.block_size or w < self.block_size:
            return F.dropout2d(x, p=self.drop_prob, training=True)

        valid_h = h - self.block_size + 1
        valid_w = w - self.block_size + 1
        gamma = (self.drop_prob / (self.block_size ** 2)) * ((h * w) / (valid_h * valid_w))
        gamma = min(gamma, 1.0)

        # Sample seeds strictly inside valid (valid_h, valid_w) center region, then pad back to (h, w)
        inner_seeds = (torch.rand((b, c, valid_h, valid_w), device=x.device) < gamma).to(x.dtype)
        pad = self.block_size // 2
        seeds = F.pad(inner_seeds, (pad, pad, pad, pad), value=0.0)

        # Expand each seed into a block_size x block_size dropped region
        block_mask = 1.0 - F.max_pool2d(seeds, kernel_size=self.block_size, stride=1, padding=pad)
        # Normalize per tensor (or per sample) so expected activation magnitude is unbiased
        keep_scale = block_mask.numel() / block_mask.sum().clamp(min=1.0)
        return x * block_mask * keep_scale


class DropPath(nn.Module):
    """Stochastic Depth: drop entire residual branch per batch element with inverted scaling."""

    def __init__(self, drop_prob: float = 0.1) -> None:
        super().__init__()
        self.drop_prob = drop_prob

    def forward(self, x: torch.Tensor) -> torch.Tensor:
        if not self.training or self.drop_prob == 0.0:
            return x
        keep_prob = 1.0 - self.drop_prob
        shape = (x.shape[0],) + (1,) * (x.ndim - 1)
        random_mask = torch.bernoulli(torch.full(shape, keep_prob, device=x.device, dtype=x.dtype))
        return x * (random_mask / keep_prob)
```

---

## 5. Failure Modes, Tradeoffs & Reality

| Failure Mode | Symptom | Root Cause | Fix |
| :--- | :--- | :--- | :--- |
| **Forgotten `model.eval()`** | Noisy, lower validation/prod accuracy | `Dropout` & `DropPath` remain active at inference | Wrap evaluation/serving with `model.eval()` + `torch.inference_mode()` |
| **Pixel Dropout on Conv feature maps** | Little regularization benefit despite high $p$ | Adjacent CNN pixels correlate strongly and leak features around dropped points | Use `DropBlock2D` or `Dropout2d` (channel-wise) instead |
| **Unadjusted DropBlock $\gamma$** | Effective drop rate is half of `p` on small feature maps | Failing to account for valid seed grid $(H-B+1)(W-B+1)$ or mask overlaps | Apply area-ratio $\gamma$ inside valid region + normalize by `numel / sum` |
| **Adding Dropout when underfitting** | Train and val loss both stay high | Misdiagnosing high bias as overfitting | Check train vs val curve first; remove/lower dropout if train loss is high |
| **Early-stopping optimism bias** | Prod score drops below reported val score | Stopping epoch was selected to minimize that exact val split | Evaluate final checkpoint on a separate untouched test split |

### What Breaks First in Practice

Train loss sitting slightly *higher* than validation loss in early epochs fools many engineers into thinking they have a bug or underfitting — when in fact **training-only regularizers (`Dropout`, `MixUp`, heavy `Augmentation`) are active during the training pass and disabled during validation**. Always judge overfitting by watching whether the **validation loss turns upward** while training loss continues falling, not by comparing raw training-pass vs clean-eval numbers at a single epoch.

---

## 6. Interview Angles

### Q: Why does inverted dropout divide by $(1 - p)$ during training, and why can training loss exceed validation loss early on? [Easy]

Inverted dropout scales surviving activations by $1/(1-p)$ during training so their expected magnitude matches inference, allowing `model.eval()` to run as a zero-overhead identity pass-through without weight rescaling. Because Dropout, DropPath, and MixUp/Augmentation inject noise strictly during `model.train()` and turn off during `model.eval()`, early training loss is computed on perturbed inputs/graphs while validation loss is evaluated on the clean deterministic network — making `train_loss > val_loss` normal until memorization sets in.

**Cross-questions to expect:**
- *"What happens if you keep Dropout enabled at test time intentionally?"* — Monte Carlo (MC) Dropout (Gal & Ghahramani, 2016): running $K$ stochastic forward passes yields a predictive mean and epistemic uncertainty estimate.
- *"When does `train_loss < val_loss` NOT mean overfitting?"* — Distribution shift between splits or label leakage on a clean training slice; verify that validation loss is actually rising over epochs.

**Trap:** Blindly applying more dropout or weight decay before confirming whether the model is overfitting (low train loss, rising val loss) vs underfitting (both losses high).

### Q: Why does standard Dropout underperform on CNNs, and how does DropBlock fix it (including the border calculation)? [Medium]

In convolutional feature maps, nearby spatial pixels share overlapping receptive fields and high spatial correlation, so randomly dropping isolated activations fails to block information flow — adjacent activations carry the same edge or pattern onward. `DropBlock2D` zeroes contiguous $B \times B$ spatial blocks instead. To ensure the expected dropped fraction equals $p$ without clipping blocks weirdly at boundaries, seeds are sampled only in the valid inner region $(H - B + 1) \times (W - B + 1)$ with boosted seed probability $\gamma = \frac{p}{B^2}\frac{HW}{(H-B+1)(W-B+1)}$, and the surviving map is normalized by the realized keep ratio `mask.numel() / mask.sum()`.

**Cross-questions to expect:**
- *"What is `SpatialDropout` (`nn.Dropout2d`) vs `DropBlock2D`?"* — `Dropout2d` drops entire channels across all $(H, W)$, which is effective at deep layers with many channels, while `DropBlock2D` drops localized spatial regions within channels.
- *"Why avoid large DropBlock sizes at layer 1?"* — Removing $7\times 7$ patches on raw edge maps destroys local structure before higher layers can learn basic features; ramp DropBlock rate linearly across training or apply it to deeper stages.

**Trap:** Computing `gamma = p / block_size**2` across the full $(H, W)$ grid — border clipping and valid-region shrinkage skew the realized drop probability far below $p$.

### Q: Why do modern LLMs pretrain with `dropout = 0.0` even though Dropout was foundational in 2017 Transformers? [Hard]

Dropout prevents a model from memorizing repeated training examples across multiple epochs. Frontier LLMs train on trillions of tokens in **essentially a single epoch** (`1`–`2` passes over massive corpora), so overfitting to specific tokens is not the binding constraint — throughput, compute efficiency, and clean gradient signals matter far more, and Dropout wastes activation capacity while injecting gradient noise. However, once you fine-tune an LLM on a small curated dataset (`1K`–`50K` examples) over multiple epochs, overfitting returns immediately, and small Dropout (`0.05`–`0.1`) or LoRA dropout becomes helpful again.

**Cross-questions to expect:**
- *"Is the $2^N$ ensemble view of Dropout mathematically exact?"* — Only for a single linear/log-linear softmax layer (geometric mean); for deep nonlinear stacks it is a useful heuristic approximation, not an exact identity.
- *"Why does `DropPath` pair better than `Dropout` with ViTs and deep residual blocks?"* — Residual blocks communicate along a shared stream; dropping entire residual branches at sample granularity acts as stochastic depth regularization without corrupting individual channel statistics inside a block.

**Trap:** Quoting "$p = 0.5$ is the standard dropout rate" for modern models — $0.5$ applies to wide 2014 MLP classifier heads and severely underfits Transformers or modern residual blocks.

---

## 7. Takeaways & Connections

- Match regularizer geometry to layer structure: AdamW decoupled decay for weights, Inverted Dropout for dense/FFN layers, border-corrected `DropBlock2D` for CNN feature maps, and `DropPath` for deep residual stacks.
- MixUp and CutMix regularize decision boundaries by interpolating inputs and targets; Early Stopping couples stopping time to validation, requiring an untouched test split.
- **Next:** See how AdamW implements decoupled weight decay in [06-optimisers.md](06-optimisers.md), how Dropout interacts with BatchNorm in [07-normalization.md](07-normalization.md), and how regularization choices change during fine-tuning in [10-transfer-learning.md](10-transfer-learning.md) and [../01-math-foundations/05-statistical-learning-theory.md](../01-math-foundations/05-statistical-learning-theory.md).
