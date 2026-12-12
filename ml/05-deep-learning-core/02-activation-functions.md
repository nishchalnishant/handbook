---
module: "05 — Deep Learning Core"
topic: "Activation Functions"
subtopic: "Saturation, Dying ReLU, GELU/SiLU Variance & Smoothness, and SwiGLU Gating"
prerequisites: ["01-backpropagation.md"]
difficulty: "beginner"
tags: ["activation-functions", "relu", "gelu", "swiglu", "sigmoid", "softmax"]
status: "unread"
---

# Activation Functions

```mermaid
flowchart TD
    Z["Pre-activation z = Wx + b"] --> Q{"Hidden Layer or Output?"}
    Q -->|"Hidden: CNN / MLP"| R["ReLU / LeakyReLU<br/>(Cheap, Sparse, f'(z)=1 for z>0)"]
    Q -->|"Hidden: Transformer"| G{"Standard or LLM FFN?"}
    G -->|"Encoder / ViT"| GE["GELU: z * Phi(z)<br/>(Smooth Gaussian Gate)"]
    G -->|"Modern LLM (LLaMA/Qwen)"| SW["SwiGLU: SiLU(xW_g) * (xW_u)<br/>(Multiplicative Gate, 8/3 d)"]
    Q -->|"Output Layer"| O["Binary: Sigmoid<br/>Multiclass: Softmax (Log-Sum-Exp)"]
```

## 1. The Problem & Intuition

Stacking $50$ linear layers without nonlinearities buys zero expressive power: $W_L \cdots W_2 W_1 \mathbf{x} = W_{\text{eff}} \mathbf{x}$ collapses algebraically into a single matrix multiply capable of only linear hyperplanes. To learn curved decision boundaries and hierarchical features, every layer needs a nonlinear activation function $f(z)$.

Historically, early networks used smooth biological "soft switches" like **Sigmoid** and **Tanh**. They failed as soon as networks grew deeper than $4$–$5$ layers because their derivatives vanish toward zero at large $|z|$ — and for Sigmoid, the derivative never exceeds $0.25$ anywhere. Modern deep learning succeeded by replacing saturating squashing functions with **unbounded positive-regime activations** (`ReLU`, `GELU`, `SiLU`) and **multiplicative gates** (`SwiGLU`), reserving Sigmoid and Softmax strictly for output probabilities and gating masks.

---

## 2. First-Principles Mechanics

### Saturating Activations: Sigmoid & Tanh

- **Sigmoid:** $\sigma(z) = \frac{1}{1 + e^{-z}} \in (0, 1)$, with derivative $\sigma'(z) = \sigma(z)(1 - \sigma(z))$. Notice two fatal flaws in hidden layers:
  1. **Maximum derivative is $0.25$** (achieved only at $z = 0$); even for moderate $z = 4$, $\sigma'(4) \approx 0.0177$. Across $L$ layers, gradients decay faster than $0.25^L$.
  2. **Non-zero-centered outputs:** Since $\sigma(z) > 0$ always, every input to the next layer has the same sign, forcing weights in the next layer to update in inefficient zig-zag steps.
  Use Sigmoid only for **binary classification outputs**, **multi-label independent probabilities**, and **bounded $[0,1]$ gates** (LSTM/GRU).

- **Tanh:** $\tanh(z) = \frac{e^z - e^{-z}}{e^z + e^{-z}} = 2\sigma(2z) - 1 \in (-1, 1)$, with $\tanh'(z) = 1 - \tanh^2(z)$. Tanh fixes zero-centering and raises peak derivative to $1.0$ at $z = 0$, making it strictly better than Sigmoid for RNN hidden states. However, it still **saturates** ($\tanh'(z) \to 0$ as $|z| > 3$), so deep feedforward stacks still suffer vanishing gradients.

### Piecewise-Linear Activations: ReLU, LeakyReLU, ELU

- **ReLU:** $\operatorname{ReLU}(z) = \max(0, z)$. Its derivative is $1$ for all $z > 0$ and $0$ for $z < 0$. No saturation on the positive side meant gradients could suddenly cross $20+$ layers intact. Because it zeroes roughly half of zero-mean inputs, it introduces cheap **dynamic sparsity** and halves forward variance (requiring [He initialization](03-weight-initialization.md)).
  - **What breaks (Dying ReLU):** If a large learning rate or negative bias pushes a neuron's pre-activations $z < 0$ across *every* training sample, its derivative is permanently $0$. It never receives a gradient update again and stays dead forever.
- **LeakyReLU & PReLU:** $\operatorname{LeakyReLU}(z) = \max(\alpha z, z)$ with fixed $\alpha \approx 0.01$ (or learned per-channel $\alpha$ in PReLU). Keeping a small slope $\alpha$ in the negative tail guarantees non-zero gradients so neurons can recover.
- **ELU:** $\operatorname{ELU}(z) = z$ for $z > 0$ and $\alpha(e^z - 1)$ for $z \le 0$. Smooth at zero and pushes negative activations toward $-\alpha$ so mean activations sit closer to zero (reducing bias shift), at the cost of computing `exp(z)`.

### Smooth Self-Gated Activations: GELU, SiLU (Swish), and SwiGLU

ReLU's derivative jumps discontinuously at $z = 0$, and hard-zeroing negative values removes small informative signals near zero. Modern Transformers replace ReLU with smooth, slightly non-monotonic curves:

- **GELU (Gaussian Error Linear Unit):**
  $$\operatorname{GELU}(z) = z \cdot \Phi(z) \approx 0.5\,z\left(1 + \tanh\!\left[\sqrt{\frac{2}{\pi}}\left(z + 0.044715\,z^3\right)\right]\right)$$
  where $\Phi(z)$ is the standard normal CDF. Conceptually, GELU multiplies $z$ by the probability that a random draw $\epsilon \sim \mathcal{N}(0, 1)$ is smaller than $z$ — a smooth deterministic expectation of stochastic dropout-gating.
- **SiLU / Swish:** $\operatorname{SiLU}(z) = z \cdot \sigma(z)$. Nearly identical shape to GELU (dipping slightly to $\approx -0.278$ near $z \approx -1.28$ before approaching $0$), computed directly via Sigmoid without error functions.
- **SwiGLU (Swish-Gated Linear Unit):** Used in LLaMA, Qwen, Mistral, and Gemma FFNs. Instead of applying one activation after one up-projection, SwiGLU uses **multiplicative gating** between two parallel projections:
  $$\operatorname{SwiGLU}(\mathbf{x}) = \big(\operatorname{SiLU}(\mathbf{x} W_{\text{gate}}) \odot (\mathbf{x} W_{\text{up}})\big) W_{\text{down}}$$
  Because there are **three** weight matrices ($W_{\text{gate}}, W_{\text{up}}, W_{\text{down}}$) instead of two ($W_1, W_2$ with width $4d$), keeping the parameter and FLOP budget equal to $8d^2$ requires setting the intermediate dimension to:
  $$3 \cdot d \cdot d_{\text{ff}} = 2 \cdot d \cdot (4d) \implies d_{\text{ff}} = \frac{8}{3} d \approx 2.67 d$$

### Softmax & Output Activations

$$\operatorname{softmax}(z_i) = \frac{e^{z_i - m}}{\sum_j e^{z_j - m}}, \qquad m = \max_j z_j$$

Subtracting $m = \max_j z_j$ leaves the probabilities mathematically unchanged while guaranteeing every exponent is $\le 0$ ($e^{z_i - m} \in (0, 1]$), eliminating `float32`/`float16` overflow (`inf / inf = NaN`).

| Activation | Range | Derivative Behavior | Dead Neurons | Primary Role |
| :--- | :--- | :--- | :--- | :--- |
| **Sigmoid** | $(0, 1)$ | Peak $0.25$ at $0$; saturates fast | No | Binary / multi-label output, LSTM gates |
| **Tanh** | $(-1, 1)$ | Peak $1.0$ at $0$; saturates at $|z|>3$ | No | RNN hidden states |
| **ReLU** | $[0, \infty)$ | $1$ if $z > 0$, $0$ if $z < 0$ | Yes | CNNs, fast MLPs |
| **LeakyReLU** | $(-\infty, \infty)$ | $1$ if $z > 0$, $\alpha$ if $z < 0$ | No | CNNs experiencing dying ReLU |
| **GELU** | $[-0.17, \infty)$ | Smooth everywhere, slight dip $<0$ | Rare | BERT, ViT, GPT-2 |
| **SiLU (Swish)** | $[-0.28, \infty)$ | Smooth self-gate $z\sigma(z)$ | No | Modern CNNs (EfficientNet), inside SwiGLU |
| **SwiGLU** | Unbounded | Smooth multiplicative gate | No | Modern LLM FFNs ($d_{\text{ff}} \approx \frac{8}{3}d$) |

---

## 3. Worked Numerical / Trace Example

### Part A: 3-Layer Gradient Survival (Sigmoid vs. ReLU vs. SiLU)

Trace a 3-layer scalar chain with input $x = 2.0$, weights $w_1 = w_2 = w_3 = 1.0$, biases $0.0$, and upstream output gradient $\partial \mathcal{L} / \partial a_3 = 1.0$:

1. **Sigmoid stack:**
   - Layer 1: $z_1 = 2.0 \implies a_1 = \sigma(2.0) = 0.8808$, $\sigma'(z_1) = 0.8808(1 - 0.8808) = \mathbf{0.1050}$
   - Layer 2: $z_2 = 0.8808 \implies a_2 = \sigma(0.8808) = 0.7070$, $\sigma'(z_2) = 0.7070(1 - 0.7070) = \mathbf{0.2072}$
   - Layer 3: $z_3 = 0.7070 \implies a_3 = \sigma(0.7070) = 0.6697$, $\sigma'(z_3) = 0.6697(1 - 0.6697) = \mathbf{0.2212}$
   - Total gradient reaching $z_1$: $1.0 \times 0.2212 \times 0.2072 \times 0.1050 = \mathbf{0.00481}$ (shrunk **$208\times$** in just 3 layers).

2. **ReLU stack:**
   - Active path ($x = 2.0$): $z_1 = z_2 = z_3 = 2.0$, $f'(z_k) = 1.0$ at every layer $\implies$ gradient at $z_1$ is $1.0 \times 1 \times 1 \times 1 = \mathbf{1.000}$ (zero attenuation).
   - Dead path (if $w_1 = -1.0$): $z_1 = -2.0 \implies a_1 = 0.0, f'(z_1) = \mathbf{0.0}$ (gradient completely blocked).

3. **SiLU behavior at negative pre-activation $z = -2.0$:**
   - $\sigma(-2.0) = 0.1192 \implies \operatorname{SiLU}(-2.0) = -2.0 \times 0.1192 = \mathbf{-0.2384}$.
   - Derivative: $\operatorname{SiLU}'(z) = \sigma(z)\big(1 + z(1 - \sigma(z))\big) = 0.1192 \times (1 - 2.0 \times 0.8808) = \mathbf{-0.0908}$ (small but nonzero gradient keeps recovery possible).

### Part B: SwiGLU Dimension Parity ($d = 4096$)

- Standard 2-matrix FFN ($4d = 16{,}384$): $2 \times 4096 \times 16{,}384 = \mathbf{134{,}217{,}728}$ params/layer.
- SwiGLU 3-matrix FFN: $\frac{8}{3} \times 4096 = 10{,}922.7$, rounded up to a Tensor-Core multiple of $256 \to \mathbf{11{,}008}$ (Llama 2 7B's exact config): $3 \times 4096 \times 11{,}008 = \mathbf{135{,}266{,}304}$ params/layer ($0.78\%$ parity!).

---

## 4. Minimal Production / Reference Pattern

```python
from __future__ import annotations

import torch
import torch.nn as nn
import torch.nn.functional as F


def stable_softmax(logits: torch.Tensor, dim: int = -1) -> torch.Tensor:
    """Numerically stable softmax via max-subtraction."""
    shifted = logits - logits.max(dim=dim, keepdim=True).values
    exp_scores = torch.exp(shifted)
    return exp_scores / exp_scores.sum(dim=dim, keepdim=True)


class SwiGLUFFN(nn.Module):
    """Modern LLM feed-forward block matching 8*d^2 parameter budget."""

    def __init__(self, d_model: int, multiple_of: int = 256) -> None:
        super().__init__()
        raw_hidden = int(8 * d_model / 3)
        d_ff = multiple_of * ((raw_hidden + multiple_of - 1) // multiple_of)
        self.w_gate = nn.Linear(d_model, d_ff, bias=False)
        self.w_up = nn.Linear(d_model, d_ff, bias=False)
        self.w_down = nn.Linear(d_ff, d_model, bias=False)

    def forward(self, x: torch.Tensor) -> torch.Tensor:
        return self.w_down(F.silu(self.w_gate(x)) * self.w_up(x))


def dead_relu_fraction(activations: torch.Tensor) -> float:
    """Track fraction of units strictly zero across the whole batch."""
    # activations shape: (batch, ..., features)
    flat = activations.reshape(-1, activations.shape[-1])
    always_zero = (flat <= 0).all(dim=0)
    return float(always_zero.float().mean().item())
```

---

## 5. Failure Modes, Tradeoffs & Reality

| Failure Mode | Symptom | Root Cause | Fix |
| :--- | :--- | :--- | :--- |
| **Sigmoid in deep hidden layers** | Loss plateaus early; early-layer grad norms $\approx 10^{-8}$ | $\sigma'(z) \le 0.25$ compounds exponentially across depth | Replace hidden activations with `ReLU`, `GELU`, or `SiLU` |
| **Dying ReLU collapse** | High fraction of neurons output `0` on every batch | Oversized LR or negative bias pushed $z < 0$ everywhere | Lower LR, add warmup, or switch to `LeakyReLU` / `GELU` |
| **Softmax before `CrossEntropyLoss`** | Slow training, accuracy capped well below expected | `nn.CrossEntropyLoss` expects raw logits and applies `LogSoftmax` internally | Remove trailing `Softmax` from `model.forward()` |
| **Softmax on multi-label tasks** | Model cannot predict two co-occurring labels together | Softmax enforces $\sum_c p_c = 1$, forcing false competition | Use independent per-class `Sigmoid` (`BCEWithLogitsLoss`) |
| **Naive `exp(z)` overflow** | `NaN` probabilities when logits exceed $\sim 88.7$ (`fp32`) or $11.0$ (`fp16`) | Unshifted exponentiation overflows floating-point max | Always subtract `logits.max()` before `exp()` |

### What Breaks First in Practice

The two most frequent activation bugs in production codebases are **(1) passing Softmax probabilities into `nn.CrossEntropyLoss`** (which silently applies `log_softmax` a second time, squashing gradients without raising an exception) and **(2) assuming dying ReLUs need an activation swap** when the true culprit is an un-warmed learning rate spiking weights into the negative half-plane on step 1.

---

## 6. Interview Angles

### Q: Why did Sigmoid fail in deep hidden layers while ReLU succeeded, and why isn't ReLU free of failures? [Easy]

Sigmoid compresses inputs into $(0, 1)$ and has a maximum derivative of $0.25$ (dropping near $0$ whenever $|z| > 4$). Over $L$ layers, multiplying derivatives $\le 0.25$ shrinks gradients exponentially ($0.25^{10} \approx 10^{-6}$), while non-zero-centered outputs induce zig-zag updates. ReLU fixes saturation for $z > 0$ with exact derivative $1$, allowing gradients to traverse deep stacks, but introduces **dying ReLU**: any neuron pushed into $z < 0$ for all training inputs gets zero gradient permanently and can never recover.

**Cross-questions to expect:**
- *"How do you distinguish healthy ReLU sparsity from dead neurons?"* — Healthy sparsity varies per input (different units fire for different samples); a dead neuron outputs `0` for *every* sample across an entire epoch.
- *"Why is Tanh better than Sigmoid in RNNs yet still bad for 30-layer MLPs?"* — Tanh is zero-centered with peak derivative $1.0$, fixing zig-zag updates, but it still saturates toward $0$ derivative for large $|z|$.

**Trap:** Saying "use LeakyReLU to prevent dying ReLUs" without checking the learning rate. Dying ReLUs are usually a symptom of an oversized initial LR or missing normalization, not an activation defect.

### Q: What is GELU actually computing, and why did Transformers adopt it over ReLU? [Medium]

GELU computes $z \cdot \Phi(z)$, weighting the input $z$ by the probability that a standard normal variable is less than $z$. Unlike ReLU's discontinuous hard gate at $0$, GELU implements smooth stochastic-style gating that is infinitely differentiable everywhere and allows a small negative excursion around $z \approx -0.17$. Smooth derivatives stabilize second-moment curvature estimates in adaptive optimizers (`Adam`/`AdamW`), and near-zero negative signals avoid abrupt gradient cutoffs.

**Cross-questions to expect:**
- *"Is the `tanh` approximation in BERT/GPT-2 still necessary?"* — No; modern CUDA/PyTorch kernels compute exact `erf`-based GELU at full speed. `approximate="tanh"` remains mainly for bit-level checkpoint compatibility.
- *"Does GELU completely eliminate dead neurons?"* — No; for $z \ll -3$, $\Phi(z)$ and its derivative are astronomically small, so recovery is extremely slow rather than impossible.

**Trap:** Describing GELU merely as "a smooth ReLU." Its formulation comes from multiplying an input by a stochastic Bernoulli/Gaussian retention probability (bridging activations and dropout).

### Q: Explain SwiGLU and derive why modern LLMs set $d_{\text{ff}} \approx \frac{8}{3} d$. [Hard]

SwiGLU replaces the standard 2-matrix FFN ($\phi(x W_1) W_2$) with a 3-matrix gated block: $(\operatorname{SiLU}(x W_{\text{gate}}) \odot (x W_{\text{up}})) W_{\text{down}}$. Element-wise multiplication between two learned linear projections adds second-order multiplicative feature selection, which empirically improves perplexity at matched compute. Because a standard $4d$ FFN has $2 \cdot d \cdot (4d) = 8d^2$ parameters, matching that budget with three matrices requires $3 \cdot d \cdot d_{\text{ff}} = 8d^2 \implies d_{\text{ff}} = \frac{8}{3}d$ (typically rounded up to a multiple of $64$ or $256$ for Tensor Core alignment).

**Cross-questions to expect:**
- *"Does SwiGLU have zero inference overhead relative to GELU at matched parameter count?"* — Parameter count and FLOPs match, but executing three projections plus an element-wise gate increases memory-bandwidth traffic and limits certain kernel fusions unless explicitly fused.
- *"Why round $\frac{8}{3}d$ to a multiple of $256$?"* — GPU Tensor Cores execute tiled matrix multiplications (e.g., $16\times 16$ or $128\times 256$ tiles); misaligned shapes leave cores idle and lose throughput.

**Trap:** Claiming SwiGLU wins because "three matrices give it 50% more parameters." Shrinking $d_{\text{ff}}$ from $4d$ to $\frac{8}{3}d$ specifically holds total parameters constant so the improvement comes purely from gating.

---

## 7. Takeaways & Connections

- Nonlinearities exist to prevent linear layer collapse; hidden layers require non-saturating derivatives (`ReLU`, `GELU`, `SiLU`/`SwiGLU`), while `Sigmoid` and `Softmax` belong at output probabilities and gates.
- Always pair `Softmax` / `CrossEntropyLoss` directly on raw logits so the log-sum-exp trick prevents overflow and double-squashing.
- SwiGLU's $\frac{8}{3}d$ width preserves the $8d^2$ FFN parameter budget while adding multiplicative gating.
- **Next:** See how activation variance determines initialization scaling in [03-weight-initialization.md](03-weight-initialization.md), how logits connect to loss objectives in [05-loss-functions.md](05-loss-functions.md), and how SwiGLU integrates into modern LLM blocks in [../../ai-engineering/08-transformer-and-nlp-foundations/04-transformer-block-internals.md](../../ai-engineering/08-transformer-and-nlp-foundations/04-transformer-block-internals.md).
