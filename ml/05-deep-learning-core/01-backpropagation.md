---
module: "05 — Deep Learning Core"
topic: "Backpropagation & Autodiff"
subtopic: "Computational Graphs, Reverse-Mode Autodiff, VJPs, and Activation Checkpointing"
prerequisites: ["../01-math-foundations/01-linear-algebra-and-matrix-calculus.md"]
difficulty: "intermediate"
tags: ["backpropagation", "autograd", "chain-rule", "gradient-checkpointing", "vanishing-gradients"]
status: "unread"
---

# Backpropagation & Autodiff

```mermaid
flowchart LR
    X["Input x<br/>(Cached)"] -->|"Forward W_1"| Z1["z_1 = x W_1 + b_1<br/>(Cached)"]
    Z1 -->|"Activation f"| A1["a_1 = f(z_1)<br/>(Cached)"]
    A1 -->|"Forward W_2"| L["Scalar Loss L"]
    L -->|"Backward VJP: dL/da_1"| G1["dL/dz_1 = dL/da_1 * f'(z_1)"]
    G1 -->|"Weight Grad"| GW["dL/dW_1 = x^T dL/dz_1"]
    G1 -->|"Upstream"| GX["dL/dx = dL/dz_1 W_1^T"]
```

## 1. The Problem & Intuition

Suppose a neural network has $P = 10^8$ parameters and produces a single scalar training loss $\mathcal{L}$. To take one gradient descent step, you need $\partial \mathcal{L} / \partial \theta_i$ for every single parameter $\theta_i$. Computing those partial derivatives naively with finite differences — perturbing one parameter by $\epsilon$ and re-running the forward pass — requires $P + 1 \approx 10^8$ forward passes per batch. Training would take centuries instead of hours.

The bottleneck is that finite differences throw away all shared intermediate work. Changing a weight in layer 1 alters layer 1's activations, which alters layer 2, layer 3, and finally $\mathcal{L}$. **Backpropagation** (reverse-mode automatic differentiation) flips the direction of evaluation: it runs **one** forward pass to compute and cache intermediate activations, then traverses the computational graph backward from $\mathcal{L}$ to the inputs using the chain rule. Because every node's upstream derivative is computed once and reused by all downstream consumers, the entire vector of $10^8$ gradients is produced in a single backward pass costing roughly $2\times$ the compute of one forward pass.

> **Do not confuse backpropagation with gradient descent.** Backpropagation computes the gradient $\nabla_\theta \mathcal{L}$; the optimizer (`SGD`, `AdamW`) decides how to step $\theta$ using that gradient. They are separate stages.

---

## 2. First-Principles Mechanics

### Forward-Mode vs. Reverse-Mode Autodiff

Every neural network forward pass builds a Directed Acyclic Graph (**DAG**) of primitive tensor operations (`matmul`, `add`, `relu`, `exp`). Each intermediate tensor stores a pointer (`grad_fn`) to the operation that created it and references to the tensors needed for its local derivative.

| Mode | Evaluates Chain Rule From | Cost for $f: \mathbb{R}^P \to \mathbb{R}^M$ | When to Use |
| :--- | :--- | :--- | :--- |
| **Forward-mode (JVP)** | Inputs $\to$ Outputs | $O(P)$ passes | Few inputs, many outputs ($P \ll M$) |
| **Reverse-mode (VJP)** | Outputs $\to$ Inputs | $O(M)$ passes ($1$ pass for scalar loss!) | Many parameters, $1$ scalar loss ($P \gg M = 1$) |

Deep learning almost always has $P \in [10^6, 10^{12}]$ parameters and $M = 1$ scalar loss, which is why **reverse-mode autodiff** is universal.

### Vector-Jacobian Products (VJPs)

Reverse-mode autodiff never materializes giant $d_{\text{out}} \times d_{\text{in}}$ Jacobian matrices explicitly. Instead, each operation implements a **Vector-Jacobian Product (VJP)**: given the upstream gradient $\delta = \partial \mathcal{L} / \partial \mathbf{y}$ arriving from later layers, compute $\mathbf{v}^\top J$ directly.

For a batched linear layer $\mathbf{Z} = \mathbf{X}\mathbf{W} + \mathbf{b}$ with $\mathbf{X} \in \mathbb{R}^{B \times d_{\text{in}}}$, $\mathbf{W} \in \mathbb{R}^{d_{\text{in}} \times d_{\text{out}}}$, and upstream gradient $\delta = \partial \mathcal{L} / \partial \mathbf{Z} \in \mathbb{R}^{B \times d_{\text{out}}}$:

$$\frac{\partial \mathcal{L}}{\partial \mathbf{W}} = \mathbf{X}^\top \delta, \qquad \frac{\partial \mathcal{L}}{\partial \mathbf{b}} = \sum_{b=1}^{B} \delta_{b,:}, \qquad \frac{\partial \mathcal{L}}{\partial \mathbf{X}} = \delta \mathbf{W}^\top$$

Notice the symmetry: the forward pass performs one matrix multiply ($\mathbf{X}\mathbf{W}$), and the backward pass performs two matrix multiplies ($\mathbf{X}^\top \delta$ for the weights, $\delta \mathbf{W}^\top$ for the inputs) — roughly $2\times$ forward FLOPs regardless of width or parameter count. For an element-wise nonlinearity $\mathbf{a} = f(\mathbf{z})$, the Jacobian is diagonal, so the VJP collapses to element-wise multiplication:

$$\frac{\partial \mathcal{L}}{\partial \mathbf{z}} = \delta \odot f'(\mathbf{z})$$

### Vanishing & Exploding Gradients Across Depth

Unrolling the chain rule across $L$ layers turns the gradient into a product of $L - l$ layer Jacobians:

$$\frac{\partial \mathcal{L}}{\partial \mathbf{a}_l} = \frac{\partial \mathcal{L}}{\partial \mathbf{a}_L} \prod_{k=l}^{L-1} \frac{\partial \mathbf{a}_{k+1}}{\partial \mathbf{a}_k} = \frac{\partial \mathcal{L}}{\partial \mathbf{a}_L} \prod_{k=l}^{L-1} \operatorname{diag}\big(f'(\mathbf{z}_{k+1})\big) \mathbf{W}_{k+1}^\top$$

Two failure regimes emerge immediately from this product:

1. **Vanishing gradients:** If the singular values of each layer Jacobian satisfy $\sigma_{\max}(J_k) < 1$ (e.g., sigmoid saturates with $f'(z) \le 0.25$), the product decays exponentially as $0.25^L$. Early layers receive gradient $\approx 0$ and stop learning. Fixes are **architectural**: non-saturating activations (`ReLU`/`GELU`), residual skip connections ($I + J_F$), normalization, and variance-preserving initialization.
2. **Exploding gradients:** If $\sigma_{\max}(J_k) > 1$ consistently (common in unrolled RNNs or unnormalized deep stacks), the product grows exponentially until weights jump to `NaN`. The standard stabilizer is **global gradient norm clipping**, which scales the entire gradient vector $\mathbf{g}$ down whenever $\|\mathbf{g}\|_2 > \tau$:

$$\mathbf{g} \leftarrow \mathbf{g} \cdot \frac{\tau}{\|\mathbf{g}\|_2} \quad (\text{preserving gradient direction})$$

### Activation Memory vs. Gradient Checkpointing

Look back at the linear VJP: $\partial \mathcal{L} / \partial \mathbf{W} = \mathbf{X}^\top \delta$, and activation VJP: $\delta \odot f'(\mathbf{z})$. Both formulas require the **forward activations** $\mathbf{X}$ and $\mathbf{z}$ to still exist in GPU HBM when the backward pass returns. In a $36$-layer Transformer with long sequence lengths, saved activations easily dwarf weight memory and trigger Out-Of-Memory (OOM) crashes.

**Gradient checkpointing** (activation checkpointing) trades compute for memory: during the forward pass, keep only the boundary input tensor at every $k$-th block (every $1$ block, or optimal $\sqrt{L}$ blocks) and **discard** intermediate activations inside the block. During the backward pass, re-run that block's forward pass on the fly to regenerate its intermediates right before computing its VJPs. Checkpointing every block reduces activation memory from $O(L)$ to $O(1)$ per-block peak (plus $O(L)$ tiny boundary tensors) at the cost of **one extra forward pass** ($\approx +33\%$ total step FLOPs since forward $\approx 1/3$ of forward+backward FLOPs).

---

## 3. Worked Numerical / Trace Example

### Part A: Exact Forward & Backward Trace

Consider a 2-layer scalar network with input $x = 1.0$, target $y = 0.0$, weights $w_1 = 0.5$, $b_1 = 0.1$, $w_2 = 0.8$, $b_2 = 0.0$, sigmoid activations $\sigma(z) = 1 / (1 + e^{-z})$, and squared loss $\mathcal{L} = \frac{1}{2}(\hat{y} - y)^2$.

**Forward pass (caching $x, z_1, a_1, z_2, \hat{y}$):**
1. $z_1 = w_1 x + b_1 = 0.5(1.0) + 0.1 = \mathbf{0.6000}$
2. $a_1 = \sigma(0.6000) = \frac{1}{1 + e^{-0.6}} = \mathbf{0.6457}$
3. $z_2 = w_2 a_1 + b_2 = 0.8 \times 0.645656 = \mathbf{0.5165}$
4. $\hat{y} = \sigma(0.516525) = \mathbf{0.6263}$
5. $\mathcal{L} = \frac{1}{2}(0.626336 - 0.0)^2 = \mathbf{0.1961}$

**Backward pass (evaluating VJPs from $\mathcal{L}$ back to $w_1$):**
1. Loss gradient: $\frac{\partial \mathcal{L}}{\partial \hat{y}} = \hat{y} - y = \mathbf{0.6263}$
2. Output sigmoid local derivative: $\sigma'(z_2) = \hat{y}(1 - \hat{y}) = 0.626336 \times 0.373664 = \mathbf{0.2340}$
3. Upstream gradient at $z_2$: $\delta_2 = \frac{\partial \mathcal{L}}{\partial z_2} = 0.626336 \times 0.234039 = \mathbf{0.1466}$
4. Layer-2 weight gradient: $\frac{\partial \mathcal{L}}{\partial w_2} = \delta_2 \cdot a_1 = 0.146587 \times 0.645656 = \mathbf{0.0946}$
5. Pass upstream to $a_1$: $\frac{\partial \mathcal{L}}{\partial a_1} = \delta_2 \cdot w_2 = 0.146587 \times 0.8 = \mathbf{0.1173}$
6. Hidden sigmoid local derivative: $\sigma'(z_1) = a_1(1 - a_1) = 0.645656 \times 0.354344 = \mathbf{0.2288}$
7. Upstream gradient at $z_1$: $\delta_1 = \frac{\partial \mathcal{L}}{\partial z_1} = 0.117270 \times 0.228784 = \mathbf{0.0268}$
8. Layer-1 parameter gradients: $\frac{\partial \mathcal{L}}{\partial w_1} = \delta_1 \cdot x = \mathbf{0.0268}$, $\frac{\partial \mathcal{L}}{\partial b_1} = \delta_1 = \mathbf{0.0268}$

Notice how just two sigmoid layers attenuated the gradient from $\partial \mathcal{L}/\partial \hat{y} = 0.6263$ down to $\delta_1 = 0.0268$ (a $23\times$ shrinkage).

### Part B: Activation Memory vs. Gradient Checkpointing Budget

Suppose a $36$-layer model processes batch $B = 8$, sequence length $T = 2048$, width $d = 4096$ in `bfloat16` ($2$ bytes):
- One residual boundary tensor $(B, T, d)$ costs $8 \times 2048 \times 4096 \times 2 = \mathbf{128\text{ MiB}}$.
- Suppose each layer caches $4\times$ that in inner intermediates (attention projections, softmax/FFN intermediates) $= \mathbf{512\text{ MiB/layer}}$.
- **No checkpointing:** $36 \times 512\text{ MiB} = \mathbf{18.0\text{ GiB}}$ held simultaneously in VRAM.
- **Per-block checkpointing:** Retain $36$ boundary inputs ($36 \times 128\text{ MiB} = 4.5\text{ GiB}$) plus $1$ active recomputed layer ($0.5\text{ GiB}$) $= \mathbf{5.0\text{ GiB}}$ ($3.6\times$ reduction for $+33\%$ compute).
- **Optimal $\sqrt{L} = 6$ segment checkpointing:** Retain $6$ segment boundaries ($0.75\text{ GiB}$) plus $6$ inner layers ($3.0\text{ GiB}$) $= \mathbf{3.75\text{ GiB}}$.

---

## 4. Minimal Production / Reference Pattern

```python
from __future__ import annotations

import torch
import torch.nn as nn
from torch.utils.checkpoint import checkpoint


class CustomLinearFunction(torch.autograd.Function):
    """Explicit VJP implementation for y = x @ W.T + b."""

    @staticmethod
    def forward(ctx, x: torch.Tensor, weight: torch.Tensor, bias: torch.Tensor) -> torch.Tensor:
        ctx.save_for_backward(x, weight)
        return x @ weight.t() + bias

    @staticmethod
    def backward(ctx, grad_output: torch.Tensor):
        x, weight = ctx.saved_tensors
        # Reshape to 2D if inputs carry batch/sequence dimensions
        grad_2d = grad_output.reshape(-1, grad_output.shape[-1])
        x_2d = x.reshape(-1, x.shape[-1])

        grad_x = (grad_2d @ weight).reshape_as(x)
        grad_weight = grad_2d.t() @ x_2d
        grad_bias = grad_2d.sum(dim=0)
        return grad_x, grad_weight, grad_bias


class CheckpointedBlock(nn.Module):
    def __init__(self, dim: int) -> None:
        super().__init__()
        self.net = nn.Sequential(
            nn.Linear(dim, dim * 4),
            nn.GELU(),
            nn.Linear(dim * 4, dim),
        )

    def forward(self, x: torch.Tensor) -> torch.Tensor:
        return x + self.net(x)


def train_step_with_checkpointing(
    blocks: nn.ModuleList,
    x: torch.Tensor,
    target: torch.Tensor,
    optimizer: torch.optim.Optimizer,
    use_ckpt: bool = True,
) -> float:
    optimizer.zero_grad(set_to_none=True)
    h = x
    for block in blocks:
        if use_ckpt and h.requires_grad:
            # use_reentrant=False is safer with torch.compile and DDP/FSDP
            h = checkpoint(block, h, use_reentrant=False)
        else:
            h = block(h)

    loss = torch.nn.functional.mse_loss(h, target)
    loss.backward()
    torch.nn.utils.clip_grad_norm_(blocks.parameters(), max_norm=1.0)
    optimizer.step()
    return float(loss.detach())
```

---

## 5. Failure Modes, Tradeoffs & Reality

| Failure Mode | Symptom | Root Cause | Fix |
| :--- | :--- | :--- | :--- |
| **Forgotten `zero_grad()`** | Loss oscillates or diverges after step 2 | PyTorch sums new gradients into existing `.grad` buffers | Call `optimizer.zero_grad(set_to_none=True)` before each update cycle |
| **Graph retention memory leak** | VRAM climbs steadily every batch until OOM | Accumulating `total_loss += loss` keeps every batch's autograd graph alive | Log `loss.item()` or `loss.detach()` |
| **In-place mutation error** | `RuntimeError: one of the variables needed for gradient... modified` | In-place op (`x += 1`, `relu_(x)`) overwrote an activation saved by `ctx` | Replace in-place op with out-of-place op (`x = x + 1`) |
| **Using clipping for vanishing gradients** | Early layers remain frozen despite `clip_grad_norm_` | Norm clipping only shrinks gradients $> \tau$; it never amplifies tiny gradients | Switch to ReLU/GELU, add residual skips, normalize, or fix init |
| **Legacy `checkpoint` deadlock** | Crashes with `use_reentrant=True` under DDP or frozen inputs | Reentrant checkpointing fails when inputs have `requires_grad=False` | Pass `use_reentrant=False` (PyTorch 2.x default recommendation) |

### What Breaks First in Practice

When scaling a model from a toy prototype to long sequences or high-resolution images, **activation memory** almost always breaks before parameter memory. Engineers routinely count weights ($12\text{ GB}$ for a 3B model in `bf16`) and wonder why a $40\text{ GB}$ GPU OOMs on batch size 4: the hidden activations cached by autograd for `backward()` take $3\times$–$10\times$ the weight footprint. Enabling `checkpoint(..., use_reentrant=False)` on Transformer/ResNet blocks is the first high-leverage fix before shrinking batch size.

---

## 6. Interview Angles

### Q: Why does backpropagation cost roughly the same regardless of whether a layer has 100 weights or 100 million weights, while finite differences does not? [Easy]

Finite differences perturbs one parameter at a time and re-evaluates the entire network, costing $O(P)$ forward passes for $P$ parameters. Reverse-mode backpropagation caches intermediate activations during a single forward pass and propagates one upstream gradient backward via Vector-Jacobian Products, computing all $P$ weight gradients simultaneously via $\mathbf{X}^\top \delta$ in $O(1)$ backward passes ($\approx 2\times$ forward FLOPs).

**Cross-questions to expect:**
- *"When would forward-mode autodiff beat reverse-mode?"* — When the function maps a tiny number of inputs to many outputs ($f: \mathbb{R}^2 \to \mathbb{R}^{10^6}$), such as computing exact Jacobian-vector products (JVPs) for curvature checks or Physics-Informed Neural Networks.
- *"What happens if you call `.detach()` on an intermediate activation?"* — The backward traversal stops at that node; upstream parameters receive zero gradient.

**Trap:** Conflating backpropagation with optimization. Backprop only evaluates $\nabla_\theta \mathcal{L}$; it does not take steps or apply weight decay.

### Q: Why can gradient clipping fix exploding gradients, while it is useless for vanishing gradients? [Medium]

Exploding gradients occur when repeated Jacobian multiplication pushes $\|\mathbf{g}\|_2 \gg 1$; norm clipping rescales $\mathbf{g} \leftarrow \mathbf{g} \cdot \tau / \|\mathbf{g}\|_2$ whenever $\|\mathbf{g}\|_2 > \tau$, bounding step size without altering direction. Vanishing gradients occur when $\|\mathbf{g}\|_2 \to 0$ (e.g., $10^{-10}$) due to saturating activations or missing skip paths — since $\|\mathbf{g}\|_2 < \tau$, clipping never triggers, and even rescaling tiny float32 underflow noise would only amplify numerical rounding error.

**Cross-questions to expect:**
- *"Why prefer `clip_grad_norm_` over `clip_grad_value_`?"* — Value clipping clamps coordinates independently to $[-\tau, \tau]$, warping the gradient direction; norm clipping scales uniformly and preserves the descent direction.
- *"In mixed precision (`fp16`), when must clipping happen?"* — After `scaler.unscale_(optimizer)` and before `scaler.step(optimizer)`, otherwise `max_norm` is compared against artificially scaled gradients.

**Trap:** Setting `max_norm=1.0` blindly without logging pre-clip gradient norms. If clipping fires on 100% of steps, your learning rate is too high or initialization is broken.

### Q: How does gradient checkpointing reduce memory, and what is the exact compute penalty? [Hard]

Autograd normally retains all intermediate activations from every layer $1 \dots L$ until the backward pass reaches that layer, consuming $O(L)$ memory. Gradient checkpointing saves only the boundary inputs of each checkpointed segment during the forward pass and frees inner intermediates; during `backward()`, each segment's forward pass is recomputed on demand immediately before its backward VJP runs. Recomputing the forward pass once adds $\approx 1$ forward pass to the original $1\text{ forward} + 2\text{ backward}$ FLOPs, increasing step time by roughly $33\%$ while cutting activation memory from $O(L)$ to $O(\sqrt{L})$ (for $\sqrt{L}$ segments) or $O(1)$ inner state per block.

**Cross-questions to expect:**
- *"How do Dropout or BatchNorm interact with recomputation?"* — PyTorch's checkpointing saves the RNG state at segment entry so Dropout generates the exact same mask on recomputation; BatchNorm running stats would update twice unless `track_running_stats` handling or careful placement is used.
- *"Does checkpointing reduce weight or optimizer memory?"* — No, only activation memory; parameter/optimizer sharding requires ZeRO/FSDP.

**Trap:** Claiming gradient checkpointing makes training "$2\times$ slower." Because the backward pass itself costs $\approx 2\times$ the forward pass, re-running forward adds $\approx 1/(1+2) \approx 33\%$ compute, not $100\%$.

---

## 7. Takeaways & Connections

- Reverse-mode autodiff computes all $P$ parameter gradients in one backward pass by caching forward activations and chaining Vector-Jacobian Products ($\mathbf{X}^\top \delta$, $\delta \mathbf{W}^\top$).
- Layer Jacobian products explain both vanishing gradients (fixed architecturally by non-saturating activations, skip connections, and normalization) and exploding gradients (capped by global norm clipping).
- Activation memory scales with batch $\times$ sequence $\times$ depth; gradient checkpointing trades $+33\%$ FLOPs for $O(\sqrt{L})$ activation memory.
- **Next:** See how activation derivatives govern gradient survival in [02-activation-functions.md](02-activation-functions.md), how variance-preserving init keeps initial Jacobians near $1$ in [03-weight-initialization.md](03-weight-initialization.md), and how autograd graph semantics behave in [09-pytorch-fundamentals.md](09-pytorch-fundamentals.md). For matrix calculus foundations, review [../01-math-foundations/01-linear-algebra-and-matrix-calculus.md](../01-math-foundations/01-linear-algebra-and-matrix-calculus.md).
