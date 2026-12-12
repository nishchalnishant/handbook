---
module: "05 — Deep Learning Core"
topic: "Weight Initialization"
subtopic: "Variance Propagation Proof, Xavier/Glorot, Kaiming/He, Orthogonal, and Residual 1/sqrt(2N) Scaling"
prerequisites: ["01-backpropagation.md", "02-activation-functions.md"]
difficulty: "intermediate"
tags: ["weight-initialization", "xavier", "glorot", "kaiming", "he-init", "residual-scaling"]
status: "unread"
---

# Weight Initialization

```mermaid
flowchart LR
    X["Input x<br/>Var(x) = 1.0"] -->|"Naive Small (sigma=0.01)"| V1["Layer 10: Var -> 10^-20<br/>(Signal Vanishes)"]
    X -->|"Naive Large (sigma=0.5)"| V2["Layer 10: Var -> 10^18<br/>(Explodes / Saturates)"]
    X -->|"Xavier (1/n) or He (2/n)"| V3["Layer 10: Var ~ 1.0<br/>(Stable Forward & Backward)"]
```

## 1. The Problem & Intuition

Before step 1 of gradient descent can run, every weight matrix must hold starting values. Two naive instincts both break training on the very first batch:

1. **Set all weights to zero (or the same constant):** Every neuron in a hidden layer receives the exact same weighted input, computes the exact same activation, and receives the exact same gradient. After every update, all neurons remain clones of each other — a $4096$-wide layer collapses to the expressive power of a single neuron (**the symmetry problem**).
2. **Sample weights from a fixed Gaussian $\mathcal{N}(0, \sigma^2)$:** Because each neuron sums $n_{\text{in}}$ weighted inputs, output variance scales linearly with layer width $n_{\text{in}}$. A $\sigma$ that works for width $10$ explodes at width $4096$, while a tiny $\sigma = 0.001$ shrinks activations exponentially across depth until gradients underflow to zero.

Good initialization solves both problems simultaneously: random sampling breaks neuron symmetry, and **width-aware variance scaling** guarantees that both forward activations and backward gradients keep variance $\approx 1$ across arbitrarily many layers.

---

## 2. First-Principles Mechanics

### Forward & Backward Variance Propagation Proof

Consider a linear layer without bias: $y_j = \sum_{i=1}^{n_{\text{in}}} w_{ji} x_i$. Assume inputs $x_i$ and weights $w_{ji}$ are independent, zero-mean random variables ($\mathbb{E}[x_i] = \mathbb{E}[w_{ji}] = 0$), and independent across indices. Since $\mathbb{E}[w_{ji} x_i] = 0$, the variance of the product equals the product of the variances:

$$\operatorname{Var}(w_{ji} x_i) = \mathbb{E}[w_{ji}^2 x_i^2] - 0 = \mathbb{E}[w_{ji}^2]\,\mathbb{E}[x_i^2] = \operatorname{Var}(w)\,\operatorname{Var}(x)$$

Summing $n_{\text{in}}$ independent terms gives the core signal-propagation identity:

$$\operatorname{Var}(y_j) = \sum_{i=1}^{n_{\text{in}}} \operatorname{Var}(w_{ji} x_i) = n_{\text{in}} \cdot \operatorname{Var}(w) \cdot \operatorname{Var}(x)$$

To preserve activation variance across every layer ($\operatorname{Var}(y) = \operatorname{Var}(x)$), we need $n_{\text{in}} \cdot \operatorname{Var}(w) = 1$, i.e. $\operatorname{Var}(w) = \frac{1}{n_{\text{in}}}$.

Running the exact same derivation in reverse for the backward VJP $\delta_{\text{in}, i} = \sum_{j=1}^{n_{\text{out}}} w_{ji} \delta_{\text{out}, j}$ requires preserving gradient variance across $n_{\text{out}}$ outputs:

$$\operatorname{Var}(\delta_{\text{in}}) = n_{\text{out}} \cdot \operatorname{Var}(w) \cdot \operatorname{Var}(\delta_{\text{out}}) \implies \operatorname{Var}(w) = \frac{1}{n_{\text{out}}}$$

### Xavier / Glorot Initialization (Linear, Tanh, Sigmoid)

When $n_{\text{in}} \ne n_{\text{out}}$, we cannot satisfy $\operatorname{Var}(w) = 1/n_{\text{in}}$ and $1/n_{\text{out}}$ simultaneously. Glorot & Bengio (2010) compromise using their harmonic average:

$$\operatorname{Var}(w) = \frac{2}{n_{\text{in}} + n_{\text{out}}}$$

- **Normal form:** $W \sim \mathcal{N}\!\left(0,\; \frac{2}{n_{\text{in}} + n_{\text{out}}}\right)$
- **Uniform form** (matching $\operatorname{Var}(\mathcal{U}[-a, a]) = a^2 / 3$): $W \sim \mathcal{U}\!\left[-\sqrt{\frac{6}{n_{\text{in}} + n_{\text{out}}}},\; \sqrt{\frac{6}{n_{\text{in}} + n_{\text{out}}}}\right]$

Xavier assumes the activation sits in its approximately linear regime ($f'(0) \approx 1$, valid for `Tanh` near zero or linear layers).

### Kaiming / He Initialization (ReLU & LeakyReLU)

What happens when you pair Xavier with **ReLU**? For a zero-mean symmetric pre-activation $z$, ReLU zeroes out the entire negative half ($z < 0$), cutting the second moment in half:

$$\mathbb{E}\big[\operatorname{ReLU}(z)^2\big] = \frac{1}{2}\mathbb{E}[z^2] = \frac{1}{2}\operatorname{Var}(z)$$

Plugging this into our variance equation gives $\operatorname{Var}(a) = \frac{1}{2} n_{\text{in}} \operatorname{Var}(w) \operatorname{Var}(x)$. To keep $\operatorname{Var}(a) = \operatorname{Var}(x)$, He et al. (2015) **double** the weight variance:

$$\operatorname{Var}(w) = \frac{2}{n_{\text{in}}} \quad (\text{mode=\texttt{fan\_in}}) \qquad \text{or} \qquad \operatorname{Var}(w) = \frac{2}{n_{\text{out}}} \quad (\text{mode=\texttt{fan\_out}})$$

More generally, for **LeakyReLU** with negative slope $\alpha$, $\mathbb{E}[f(z)^2] = \frac{1 + \alpha^2}{2}\operatorname{Var}(z)$, giving:

$$\operatorname{Var}(w) = \frac{2}{(1 + \alpha^2)\, n_{\text{in}}}$$

Notice how $\alpha = 0$ recovers He initialization ($2/n_{\text{in}}$) and $\alpha = 1$ (identity) recovers Xavier's forward condition ($1/n_{\text{in}}$). PyTorch initializes `nn.Linear` and `nn.Conv2d` with Kaiming Uniform (`a=sqrt(5)` legacy or explicit `kaiming_normal_`) by default.

### Orthogonal Initialization & LSTM Forget-Gate Bias

In RNNs, the hidden transition matrix $W_{hh}$ multiplies the state $T$ times in sequence ($\mathbf{h}_t = \tanh(W_{hh}\mathbf{h}_{t-1} + \dots)$). If $W_{hh}$'s singular values deviate from $1$, gradients decay or blow up exponentially with $T$. Initializing $W_{hh}$ as an **orthogonal matrix** ($W_{hh}^\top W_{hh} = I$) preserves vector norms exactly across linear transitions. Additionally, setting the LSTM **forget-gate bias to $1.0$** ($\sigma(1) \approx 0.73$) biases cell states toward retaining memory at step 0 instead of forgetting early context.

### GPT-2 / LLM Residual Projection Scaling ($1/\sqrt{2N}$)

Modern Transformers use $N$ residual blocks, and each block has **two** residual-writing branches (Attention output projection $W_O$ and FFN down-projection $W_2 / W_{\text{down}}$):

$$\mathbf{x}_N = \mathbf{x}_0 + \sum_{n=1}^{N} \big(\text{Attn}_n(\text{Norm}(\mathbf{x}_{n-1})) + \text{FFN}_n(\dots)\big)$$

If each of the $2N$ branches contributes variance $\sigma^2$, the residual stream variance grows linearly as $\operatorname{Var}(\mathbf{x}_N) = \operatorname{Var}(\mathbf{x}_0) + 2N\sigma^2$. In a $96$-layer GPT-3, unscaled residual streams blow up logit magnitudes before step 1. GPT-2/LLaMA initialize most matrices from $\mathcal{N}(0, 0.02^2)$ (or $1/\sqrt{d}$), and scale the **residual output projections** ($W_O$ and $W_{\text{down}}$) by $\frac{1}{\sqrt{2N}}$ so total added variance stays $2N \cdot \frac{\sigma^2}{2N} = O(1)$ regardless of depth $N$.

| Scheme | Variance $\operatorname{Var}(w)$ | Assumes | Best For |
| :--- | :--- | :--- | :--- |
| **Zero / Constant** | $0$ | Never for weights (biases only) | Breaking nothing — symmetry trap! |
| **Xavier / Glorot** | $\frac{2}{n_{\text{in}} + n_{\text{out}}}$ | Linear / symmetric activation | Tanh, Sigmoid, Linear projections |
| **Kaiming / He** | $\frac{2}{(1 + \alpha^2) n_{\text{in}}}$ | ReLU ($\alpha=0$) / LeakyReLU | CNNs, ReLU/LeakyReLU MLPs |
| **Orthogonal** | $W^\top W = I$ | Norm preservation under repeated products | RNN / LSTM $W_{hh}$, deep linear layers |
| **GPT Residual Scale** | $\sigma_0 / \sqrt{2N}$ (std) | $2N$ additive residual sublayers | Deep Transformer $W_O$, $W_{\text{down}}$ |

---

## 3. Worked Numerical / Trace Example

Trace forward activation variance across a **$10$-layer ReLU MLP** of width $n_{\text{in}} = n_{\text{out}} = 256$ starting from normalized inputs $\operatorname{Var}(x_0) = 1.0$:

1. **Naive Gaussian $\mathcal{N}(0, 0.1^2)$** ($\operatorname{Var}(w) = 0.01$):
   - Layer 1 pre-activation: $\operatorname{Var}(z_1) = 256 \times 0.01 \times 1.0 = 2.56 \xrightarrow{\text{ReLU } (\times 0.5)} \operatorname{Var}(a_1) = \mathbf{1.28}$
   - Layer 10: $\operatorname{Var}(a_{10}) = 1.28^{10} = \mathbf{11.81}$ (or $2.56^{10} = \mathbf{12{,}089}$ without ReLU half-zeroing!). Width $1024$ explodes to $(1024 \times 0.01 \times 0.5)^{10} = 5.12^{10} \approx \mathbf{1.24 \times 10^7}$.

2. **Xavier on ReLU** ($\operatorname{Var}(w) = \frac{2}{256 + 256} = \frac{1}{256} = 0.003906$, $\sigma = 0.0625$):
   - Layer 1: $\operatorname{Var}(z_1) = 256 \times \frac{1}{256} \times 1.0 = 1.0 \xrightarrow{\text{ReLU } (\times 0.5)} \operatorname{Var}(a_1) = \mathbf{0.50}$
   - Layer 10: $\operatorname{Var}(a_{10}) = 0.5^{10} = \frac{1}{1024} \approx \mathbf{9.77 \times 10^{-4}}$ ($1024\times$ signal collapse!).

3. **He / Kaiming on ReLU** ($\operatorname{Var}(w) = \frac{2}{256} = 0.0078125$, $\sigma = \sqrt{2/256} \approx \mathbf{0.0884}$):
   - Layer 1: $\operatorname{Var}(z_1) = 256 \times \frac{2}{256} \times 1.0 = 2.0 \xrightarrow{\text{ReLU } (\times 0.5)} \operatorname{Var}(a_1) = \mathbf{1.00}$
   - Layer 10: $\operatorname{Var}(a_{10}) = 1.0^{10} = \mathbf{1.00}$ (exact unit variance preserved!).

4. **GPT-2 Residual Output Scaling ($N = 48$ Transformer blocks):**
   - Base weight std $\sigma_0 = 0.02$.
   - Total residual branches $= 2N = 96$.
   - Scaled std for `W_O` and `W_down`: $0.02 / \sqrt{96} = 0.02 / 9.798 = \mathbf{0.002041}$.

---

## 4. Minimal Production / Reference Pattern

```python
from __future__ import annotations

import math
import torch.nn as nn


def init_cnn_or_mlp(module: nn.Module, activation: str = "relu") -> None:
    """Apply Kaiming/Xavier initialization cleanly across standard layers."""
    for m in module.modules():
        if isinstance(m, (nn.Linear, nn.Conv2d)):
            if activation in ("relu", "leaky_relu"):
                nn.init.kaiming_normal_(m.weight, mode="fan_in", nonlinearity=activation)
            else:
                nn.init.xavier_normal_(m.weight)
            if m.bias is not None:
                nn.init.zeros_(m.bias)
        elif isinstance(m, (nn.BatchNorm2d, nn.LayerNorm)):
            if m.weight is not None:
                nn.init.ones_(m.weight)
            if m.bias is not None:
                nn.init.zeros_(m.bias)


def init_transformer_weights(module: nn.Module, n_layers: int, base_std: float = 0.02) -> None:
    """GPT-style initialization with 1/sqrt(2*n_layers) residual projection scaling."""
    residual_std = base_std / math.sqrt(2 * n_layers)
    for name, m in module.named_modules():
        if isinstance(m, nn.Linear):
            std = residual_std if name.endswith(("w_down", "out_proj")) else base_std
            nn.init.normal_(m.weight, mean=0.0, std=std)
            if m.bias is not None:
                nn.init.zeros_(m.bias)
        elif isinstance(m, nn.Embedding):
            nn.init.normal_(m.weight, mean=0.0, std=base_std)
```

---

## 5. Failure Modes, Tradeoffs & Reality

| Failure Mode | Symptom | Root Cause | Fix |
| :--- | :--- | :--- | :--- |
| **Zero weight initialization** | All neurons in a layer learn identical weights forever | No symmetry breaking; identical inputs produce identical gradients | Initialize weights randomly; keep zeros for biases only |
| **Xavier paired with ReLU** | Deep network activations shrink by $2^{-L}$ | Xavier assumes linear unit, ignoring ReLU's half-zeroing | Use `kaiming_normal_` / `kaiming_uniform_` |
| **Unscaled Transformer residual projections** | Early-step loss spikes or NaNs in $40+$ layer models | Residual stream variance grows linearly as $2N\sigma^2$ | Scale `out_proj` / `w_down` std by $1/\sqrt{2N}$ + use Pre-LN |
| **Unnormalized / correlated features** | Layer-1 activations explode despite He/Xavier init | Proof assumes zero-mean, uncorrelated unit-variance inputs | Standardize inputs (`mean=0, std=1`) before layer 1 |
| **Zero-initializing Norm gain $\gamma$** | Model outputs zero identically (`grad = 0`) | Norm layer multiplies normalized vector by $\gamma$ | Initialize Norm gains (`weight`) to `1.0` and bias to `0.0` |

### What Breaks First in Practice

In modern architectures with `BatchNorm` or `LayerNorm`, per-layer scale errors are immediately re-normalized after step 1 — which leads many engineers to think initialization no longer matters. What still breaks first is **(1) unscaled residual output projections** in deep Transformers (because Pre-LN keeps the residual stream *unnormalized* across depth) and **(2) dead ReLU / saturated output logits** on the very first forward pass before normalization or optimizer steps can compensate (e.g., an unscaled classifier head outputting logits of magnitude $\pm 30$ triggers immediate cross-entropy loss spikes).

---

## 6. Interview Angles

### Q: Why can't you initialize all weights to zero, even though biases are routinely initialized to zero? [Easy]

Zeroing all weights creates the **symmetry problem**: every neuron in layer $l$ computes the exact same pre-activation ($0$), outputs the exact same value, and receives the exact same gradient during backprop, so all neurons remain identical forever regardless of width. Biases only shift each neuron linearly after the random weight matrix has already broken symmetry across input connections, so zero biases are harmless.

**Cross-questions to expect:**
- *"What if you initialize all weights to a nonzero constant like `0.5`?"* — Identical failure: every neuron still receives the same input sum and identical gradient, preserving symmetry.
- *"When do you intentionally initialize a weight matrix to zero?"* — On the final projection of a residual branch (e.g., LoRA's `B` matrix, or ControlNet zero-convolutions) *after* earlier layers have nonzero weights, so the added residual branch starts as an exact no-op without breaking symmetry.

**Trap:** Thinking "zero weights cause zero gradients everywhere." Actually, in a softmax/MSE output layer, output weights *can* receive nonzero gradients from target residuals — the real killer is that all hidden units receive *identical* gradients and collapse to rank 1.

### Q: Derive Xavier initialization and explain why He initialization doubles the variance for ReLU. [Medium]

For $y_j = \sum_{i=1}^{n_{\text{in}}} w_{ji} x_i$ with independent zero-mean inputs and weights, $\operatorname{Var}(y_j) = n_{\text{in}} \operatorname{Var}(w)\operatorname{Var}(x)$. Preserving forward variance requires $\operatorname{Var}(w) = 1/n_{\text{in}}$, and preserving backward gradient variance requires $1/n_{\text{out}}$; Xavier compromises with $\operatorname{Var}(w) = 2/(n_{\text{in}} + n_{\text{out}})$. ReLU zeroes out the negative half of symmetric pre-activations, cutting $\mathbb{E}[\operatorname{ReLU}(z)^2] = \frac{1}{2}\operatorname{Var}(z)$, so Xavier shrinks variance by $0.5$ per layer ($0.5^{10} \approx 10^{-3}$); He initialization doubles variance to $\operatorname{Var}(w) = 2/n_{\text{in}}$ to cancel the halving.

**Cross-questions to expect:**
- *"What is the formula for LeakyReLU with slope $\alpha$?"* — $\operatorname{Var}(w) = \frac{2}{(1+\alpha^2)n_{\text{in}}}$.
- *"Should you choose `mode='fan_in'` or `mode='fan_out'`?"* — Usually `fan_in` (preserves forward signal); He et al. showed both behave similarly on ResNets because preserving either forward or backward variance keeps the other bounded by a constant width ratio.

**Trap:** Saying "Xavier is for tanh, He is for ReLU" without deriving the factor of $2$ from ReLU's halved second moment.

### Q: Why do GPT-2 and deep Transformers scale residual output projections by $1/\sqrt{2N}$? [Hard]

An $N$-block Transformer adds $2N$ sublayer outputs (Attention and FFN) onto the residual stream: $\mathbf{x}_N = \mathbf{x}_0 + \sum_{k=1}^{2N} \delta_k$. If each branch output has independent variance $\sigma^2$, the residual stream variance grows linearly as $\operatorname{Var}(\mathbf{x}_0) + 2N\sigma^2$, blowing up activation and logit magnitudes in deep models ($N = 48$–$96$). Scaling the final projection of each residual branch by $1/\sqrt{2N}$ reduces each branch's initial variance contribution by $1/(2N)$, keeping total residual variance $O(1)$ regardless of depth.

**Cross-questions to expect:**
- *"Why $2N$ instead of $N$?"* — Because every Transformer block contains two residual additions: one after Multi-Head Attention and one after the FFN.
- *"How does this interact with Pre-LN and learning-rate warmup?"* — All three attack early-step instability from complementary angles: Pre-LN creates an unobstructed identity gradient highway, $1/\sqrt{2N}$ keeps residual blocks near-zero at init, and warmup prevents huge Adam updates before second-moment estimates stabilize.

**Trap:** Describing $1/\sqrt{2N}$ as a standard per-layer fan-in rule. It is a *depth-dependent* variance control across additive residual branches, not a width rule.

---

## 7. Takeaways & Connections

- Random initialization breaks neuron symmetry; variance scaling ($n_{\text{in}} \cdot \operatorname{Var}(w) = 1$ for linear, $2/n_{\text{in}}$ for ReLU) prevents exponential explosion or collapse across depth.
- Residual networks accumulate variance across $2N$ branches; GPT-style $1/\sqrt{2N}$ output projection scaling keeps deep residual streams bounded at step 0.
- **Next:** See how residual skip paths protect gradients across depth in [04-hidden-layers-and-skip-connections.md](04-hidden-layers-and-skip-connections.md), how normalization stabilizes activation scales mid-training in [07-normalization.md](07-normalization.md), and how training stability scales to massive LLMs in [../../ai-engineering/10-pretraining-alignment-and-reasoning/02-scaling-laws-and-training-stability.md](../../ai-engineering/10-pretraining-alignment-and-reasoning/02-scaling-laws-and-training-stability.md).
