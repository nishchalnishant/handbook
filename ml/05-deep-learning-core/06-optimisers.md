---
module: "05 — Deep Learning Core"
topic: "Optimisers & Mixed Precision"
subtopic: "SGD+Momentum, Nesterov, RMSProp, Adam/AdamW Decoupled Decay, Cosine Warmup, and torch.amp"
prerequisites: ["01-backpropagation.md", "05-loss-functions.md", "../01-math-foundations/04-optimization-and-loss-landscapes.md"]
difficulty: "intermediate"
tags: ["optimizers", "adamw", "sgd-momentum", "cosine-annealing", "amp", "grad-scaler", "gradient-clipping"]
status: "unread"
---

# Optimisers & Mixed Precision

```mermaid
flowchart LR
    F["Forward in torch.amp.autocast<br/>(bf16 or fp16 Tensor Cores)"] --> L["Scalar Loss (fp32)"]
    L -->|"bf16: loss.backward()<br/>fp16: scaler.scale(loss).backward()"| G["Gradients in .grad"]
    G -->|"fp16 only: scaler.unscale_(opt)"| C["clip_grad_norm_(params, 1.0)"]
    C -->|"AdamW: Adaptive Step +<br/>Decoupled Weight Decay"| U["Update fp32 Master Weights"]
    U --> S["LR Scheduler Step<br/>(Warmup + Cosine Decay)"]
```

## 1. The Problem & Intuition

Vanilla stochastic gradient descent ($\theta \leftarrow \theta - \eta g_t$) has two structural weaknesses on real neural loss landscapes:

1. **Ill-conditioned ravines:** Loss surfaces have steep curvature along some parameter axes and nearly flat valleys along others. A learning rate $\eta$ large enough to make progress along the flat valley oscillates violently across the steep walls; an $\eta$ small enough not to diverge crawls along the valley.
2. **Heterogeneous parameter scales:** Rare word embeddings receive gradients infrequently with small magnitudes, while LayerNorm or dense projections receive dense, large gradients. One global step size $\eta$ is simultaneously too big for some weights and too small for others.

Modern optimizers fix both issues by adding **momentum** (smoothing oscillatory directions) and **per-parameter adaptive scaling** (normalizing step sizes by recent gradient RMS), paired with **decoupled weight decay**, **warmup + cosine schedules**, and **mixed-precision (`torch.amp`) execution**.

---

## 2. First-Principles Mechanics

### SGD, Momentum, and Nesterov Lookahead

- **SGD + Classical Momentum:** Accumulates an exponential velocity $v_t = \beta v_{t-1} + g_t$ (or damped EMA $(1-\beta)g_t$, with typical $\beta = 0.9$), then steps $\theta_t = \theta_{t-1} - \eta v_t$. Consistent slopes amplify velocity by $\frac{1}{1-\beta} = 10\times$, while oscillating orthogonal gradients cancel out.
- **Nesterov Accelerated Gradient (NAG):** Evaluates the gradient *after* applying the momentum jump ($\theta_{t-1} - \eta \beta v_{t-1}$), giving a lookahead correction that brakes earlier before overshooting sharp turns.

### RMSProp, Adam, and Bias Correction

- **RMSProp** tracks an EMA of squared gradients $v_t = \rho v_{t-1} + (1 - \rho) g_t^2$ ($\rho = 0.99$) and divides the step by $\sqrt{v_t + \epsilon}$. It lacks momentum and bias correction, so early steps when $v_t \approx 0$ can jump excessively.
- **Adam** combines momentum ($m_t$) and adaptive second-moment scaling ($v_t$):

$$m_t = \beta_1 m_{t-1} + (1 - \beta_1) g_t, \qquad v_t = \beta_2 v_{t-1} + (1 - \beta_2) g_t^2$$

Because $m_0 = v_0 = 0$ and $\beta_2 = 0.999$ decays slowly, $v_1 = 0.001 g_1^2$ is severely biased toward zero early in training. **Bias correction** cancels that initialization bias analytically:

$$\hat{m}_t = \frac{m_t}{1 - \beta_1^t}, \qquad \hat{v}_t = \frac{v_t}{1 - \beta_2^t}, \qquad \theta_t = \theta_{t-1} - \eta \frac{\hat{m}_t}{\sqrt{\hat{v}_t} + \epsilon}$$

*(Note: $\epsilon$, typically $10^{-8}$ or $10^{-6}$ in large-batch LLM training, caps the maximum step at $\eta / \epsilon$ when gradients are tiny — it is a smoothness floor, not just a zero-division guard.)*

### AdamW: Why Decoupled Weight Decay Matters

In plain SGD, adding an L2 penalty $\frac{\lambda}{2}\|\theta\|^2$ to the loss adds $\lambda \theta$ to the gradient, decaying every weight uniformly by $(1 - \eta \lambda)$. In vanilla **Adam**, adding $\lambda \theta$ to $g_t$ pushes the decay term *inside* $m_t$ and divides it by $\sqrt{\hat{v}_t}$! Parameters with large historical gradients get **less** regularization than intended.

**AdamW** (Loshchilov & Hutter, 2019) decouples weight decay from the adaptive gradient step:

$$\theta_t = \theta_{t-1} - \eta \left( \frac{\hat{m}_t}{\sqrt{\hat{v}_t} + \epsilon} + \lambda \theta_{t-1} \right)$$

Every decayed weight shrinks proportionally by $\eta \lambda$ regardless of gradient history. **Always exclude 1D biases and normalization gains (`LayerNorm`/`RMSNorm` $\gamma$)** from weight decay so norm scales are not forced toward zero.

- **Lion & Optimizer Memory:** AdamW stores `fp32` master weights (or mixed copies) plus `fp32` $m_t$ and $v_t$ ($8$ bytes/param of optimizer state; $12\text{--}16$ bytes/param total with weights+grads). **Lion** drops $v_t$, stepping by $\text{sign}(\text{momentum})$ with decoupled decay and $3\text{--}10\times$ smaller LR to save state memory.
- **When SGD+Momentum still wins:** On well-tuned CNN vision benchmarks with cosine schedules, SGD+Momentum uses zero extra adaptive state and often lands in flatter minima with slightly better generalization than untuned Adam. For Transformers and LLMs — where embedding, attention, and norm gradients span orders of magnitude — **AdamW is mandatory**.

### Learning Rate Schedules, Accumulation & Gradient Clipping

- **Linear Warmup + Cosine Annealing (Modern Default):** Early random weights produce noisy gradients and tiny Adam $v_t$; ramping $\eta$ linearly from $0 \to \eta_{\max}$ over $T_w$ steps ($1$–$5\%$ of training) stabilizes moments before decaying smoothly along $\eta_{\min} + \frac{1}{2}(\eta_{\max} - \eta_{\min})\left(1 + \cos\frac{\pi (t - T_w)}{T - T_w}\right)$. Alternatives include `OneCycleLR` (fast CNN convergence), `StepLR`, and `ReduceLROnPlateau`.
- **Gradient Accumulation:** Summing gradients across $k$ micro-batches before calling `optimizer.step()` simulates batch size $k \cdot B_{\text{micro}}$. **Always divide `loss / k` before `.backward()`** so the accumulated sum matches the mean gradient of the larger batch.
- **Global Norm Clipping:** Run `clip_grad_norm_(params, max_norm)` *after* `backward()` (and after unscaling if using `fp16`) and *before* `optimizer.step()`.

### Mixed Precision (`torch.amp`): Why `fp16` Needs `GradScaler` and `bf16` Does Not

| Precision | Exponent / Mantissa | Representable Range | Underflow / Overflow Risk | `GradScaler` Needed? |
| :--- | :--- | :--- | :--- | :--- |
| **`fp32`** | $8$ exp / $23$ mantissa | $\pm 3.4 \times 10^{38}$ | Baseline | No |
| **`fp16`** | $5$ exp / $10$ mantissa | Max $65{,}504$; min normal $6.1 \times 10^{-5}$ | **Severe:** small gradients underflow to `0.0` | **Yes (`float16` ONLY)** |
| **`bf16`** | $8$ exp / $7$ mantissa | Same exponent range as `fp32` ($\pm 3.4 \times 10^{38}$) | None for gradient range | **No** (disable scaler!) |

Use the unified PyTorch 2.x API **`torch.amp.autocast("cuda", dtype=...)`** and **`torch.amp.GradScaler("cuda")`** (replacing the deprecated `torch.cuda.amp.*` module). Because `bfloat16` shares `fp32`'s 8-bit exponent, gradients never underflow to zero — `GradScaler` is strictly for `torch.float16` and adds pointless `inf`-check overhead if enabled on `bfloat16`.

---

## 3. Worked Numerical / Trace Example

### Part A: Adam + L2 vs. AdamW Step 1 ($\theta_0 = 2.0$, $g_1 = 0.5$)

Let $\beta_1 = 0.9$, $\beta_2 = 0.999$, $\eta = 0.1$, $\lambda = 0.1$, $\epsilon = 10^{-8}$, $t = 1$:

1. **Vanilla Adam + L2 in gradient:**
   - Coupled gradient: $g_1^{\text{L2}} = 0.5 + 0.1(2.0) = \mathbf{0.7000}$
   - Moments: $m_1 = 0.1(0.7) = 0.07 \implies \hat{m}_1 = 0.07 / 0.1 = 0.7$; $v_1 = 0.001(0.49) = 0.00049 \implies \hat{v}_1 = 0.00049 / 0.001 = 0.49$
   - Update: $\theta_1 = 2.0 - 0.1 \cdot \frac{0.7}{\sqrt{0.49}} = 2.0 - 0.1(1.0) = \mathbf{1.9000}$
   *(Notice $\sqrt{\hat{v}_1}$ canceled out the weight penalty's relative scale!)*

2. **AdamW (Decoupled Weight Decay):**
   - Gradient stays $g_1 = 0.5$: $\hat{m}_1 = 0.5$, $\hat{v}_1 = 0.25 \implies \sqrt{\hat{v}_1} = 0.5$
   - Adaptive gradient step: $0.1 \cdot \frac{0.5}{0.5} = \mathbf{0.1000}$
   - Decoupled weight decay step: $\eta \lambda \theta_0 = 0.1 \times 0.1 \times 2.0 = \mathbf{0.0200}$
   - Update: $\theta_1 = 2.0 - 0.1000 - 0.0200 = \mathbf{1.8800}$ (exact $1\%$ decay applied independently of gradient magnitude).

### Part B: Cosine Warmup LR Schedule

Given $\eta_{\max} = 3\times 10^{-4}$, $\eta_{\min} = 3\times 10^{-5}$, $T_w = 100$, $T = 1000$:
- At step $t = 50$ (warmup): $\eta = 3\times 10^{-4} \cdot \frac{50}{100} = \mathbf{1.5 \times 10^{-4}}$.
- At step $t = 550$ (decay midpoint, ratio $= \frac{550 - 100}{1000 - 100} = 0.5$): $\eta = 3\times 10^{-5} + \frac{1}{2}(3\times 10^{-4} - 3\times 10^{-5})(1 + \cos(0.5\pi)) = \mathbf{1.65 \times 10^{-4}}$.

---

## 4. Minimal Production / Reference Pattern

```python
from __future__ import annotations

import math
import torch
import torch.nn as nn


def build_adamw(model: nn.Module, lr: float = 3e-4, weight_decay: float = 0.1) -> torch.optim.AdamW:
    """Exclude 1D biases and normalization gains from weight decay."""
    decay, no_decay = [], []
    for _, param in model.named_parameters():
        if not param.requires_grad:
            continue
        if param.ndim < 2:
            no_decay.append(param)
        else:
            decay.append(param)
    return torch.optim.AdamW(
        [{"params": decay, "weight_decay": weight_decay}, {"params": no_decay, "weight_decay": 0.0}],
        lr=lr,
        betas=(0.9, 0.95),
    )


def cosine_with_warmup_lr(step: int, warmup_steps: int, max_steps: int, max_lr: float, min_lr: float) -> float:
    if step < warmup_steps:
        return max_lr * max(1, step) / max(1, warmup_steps)
    if step >= max_steps:
        return min_lr
    ratio = (step - warmup_steps) / (max_steps - warmup_steps)
    return min_lr + 0.5 * (max_lr - min_lr) * (1.0 + math.cos(math.pi * ratio))


def amp_train_step(
    model: nn.Module,
    batch_iter,
    optimizer: torch.optim.Optimizer,
    dtype: torch.dtype = torch.bfloat16,
    accum_steps: int = 4,
    max_norm: float = 1.0,
) -> float:
    """Modern torch.amp loop: GradScaler enabled ONLY for float16, disabled for bfloat16."""
    use_scaler = dtype == torch.float16
    scaler = torch.amp.GradScaler("cuda", enabled=use_scaler)
    optimizer.zero_grad(set_to_none=True)
    total_loss = 0.0

    for idx, (x, y) in enumerate(batch_iter):
        with torch.amp.autocast("cuda", dtype=dtype):
            loss = torch.nn.functional.cross_entropy(model(x), y) / accum_steps

        scaler.scale(loss).backward()
        total_loss += float(loss.detach())

        if (idx + 1) % accum_steps == 0:
            scaler.unscale_(optimizer)  # Must precede clip_grad_norm_ when use_scaler=True
            torch.nn.utils.clip_grad_norm_(model.parameters(), max_norm=max_norm)
            scaler.step(optimizer)
            scaler.update()
            optimizer.zero_grad(set_to_none=True)

    return total_loss
```

---

## 5. Failure Modes, Tradeoffs & Reality

| Failure Mode | Symptom | Root Cause | Fix |
| :--- | :--- | :--- | :--- |
| **Using `GradScaler` with `bf16` or deprecated `torch.cuda.amp`** | Deprecation warnings; wasted `inf` scans or double overhead | `bf16` has 8 exponent bits (same range as `fp32`) so scaling is unnecessary | Use `torch.amp.autocast("cuda", dtype=torch.bfloat16)` with `GradScaler(..., enabled=False)` |
| **Clipping before `scaler.unscale_()`** | Gradients get clipped far below true norm in `fp16` | Gradients are inflated by loss scale ($2^{15}$–$2^{16}$) until unscaled | Always call `scaler.unscale_(optimizer)` before `clip_grad_norm_` |
| **Decaying biases & norm gains** | Subtly degraded validation loss in deep Transformers | Passing `weight_decay=0.1` across all params shrinks LayerNorm $\gamma \to 0$ | Split into decay (`ndim >= 2`) and no-decay (`ndim < 2`) param groups |
| **Forgetting `loss / accum_steps`** | Effective LR increases by $k\times$, causing divergence | `.backward()` sums gradients across micro-batches instead of averaging | Divide micro-batch loss by `accum_steps` before `.backward()` |
| **Porting Adam $\lambda$ to AdamW unchanged** | Severe underfitting or over-decay | AdamW's decoupled decay multiplies directly by $\eta \lambda$ rather than scaling with $\sqrt{v_t}$ | Re-tune $\lambda$ (typically $0.01$–$0.1$ for AdamW) |

### What Breaks First in Practice

When switching a training script from `fp32` to `fp16` on older T4/V100 GPUs without `GradScaler`, loss stalls or spikes to `NaN` within dozens of steps because tiny early gradients underflow to exact zero while large losses overflow $65{,}504$. On A100/H100 GPUs, switching directly to **`bfloat16`** eliminates `GradScaler` tuning completely while delivering the same $2\text{--}4\times$ Tensor Core speedup.

---

## 6. Interview Angles

### Q: Why does AdamW outperform Adam + L2 weight decay in modern architectures? [Easy]

In vanilla Adam, adding $\frac{\lambda}{2}\|\theta\|^2$ to the loss injects $\lambda \theta$ into the gradient before adaptive normalization, so the decay term gets divided by $\sqrt{\hat{v}_t}$. Parameters with historically large gradients get decayed much less than parameters with small gradients. AdamW decouples weight decay from the gradient and applies $-\eta \lambda \theta_{t-1}$ directly to the weights after the adaptive step, enforcing uniform fractional decay across all parameter scales.

**Cross-questions to expect:**
- *"Which parameters should have `weight_decay=0.0` in AdamW?"* — 1D biases and normalization scale/shift parameters (`LayerNorm`, `RMSNorm`, `BatchNorm` $\gamma, \beta$).
- *"Do optimal $\lambda$ values transfer between Adam and AdamW?"* — No; they sit on different scales and must be re-tuned alongside LR.

**Trap:** Saying "Adam doesn't support weight decay." Passing `weight_decay` to `torch.optim.Adam` works — it just implements coupled L2 regularization rather than decoupled weight decay.

### Q: Why does Adam require bias correction, and what happens without it? [Medium]

Adam initializes $m_0 = 0$ and $v_0 = 0$. With $\beta_2 = 0.999$, after step 1 $v_1 = 0.001 g_1^2$ — $1000\times$ smaller than the true gradient squared magnitude — so without dividing by $1 - \beta_2^t$, $\sqrt{v_1}$ is $\sqrt{1000} \approx 31.6\times$ too small, inflating early steps dramatically (or warping the $m_t / \sqrt{v_t}$ ratio when $\beta_1 \ne \beta_2$). Bias correction $\hat{m}_t = m_t/(1-\beta_1^t)$ and $\hat{v}_t = v_t/(1-\beta_2^t)$ restores unbiased expectations from step $t = 1$ onward.

**Cross-questions to expect:**
- *"What role does $\epsilon$ play beyond preventing zero division?"* — It sets a floor on the denominator, capping the maximum update at $\eta / \epsilon$ when gradients are tiny; raising $\epsilon$ from $10^{-8}$ to $10^{-6}$ often stabilizes noisy large-batch training.
- *"Why do LLM configs still use LR warmup even with Adam bias correction?"* — At step 1, $\hat{v}_1 = g_1^2$ is estimated from a single noisy mini-batch, and early weights sit in high-curvature regions; warmup gives $v_t$ time to average across batches before taking full steps.

**Trap:** Calling $v_t$ an estimate of the Hessian or curvature. It is the **uncentered second moment** of gradients (scaling by gradient magnitude, not second-order curvature).

### Q: Why is `GradScaler` mandatory for `float16` mixed precision and unnecessary for `bfloat16`? [Hard]

`float16` allocates only $5$ exponent bits, limiting representable values to $\sim [6.1\times 10^{-5}, 65{,}504]$. Deep network gradients routinely fall below $10^{-5}$ and underflow to `0.0` in `fp16`; `GradScaler` multiplies the loss by a dynamic scale factor (e.g., $65{,}536$) before `.backward()` to shift gradients into `fp16`'s representable range, unscales them via `scaler.unscale_(optimizer)` before clipping, and skips the step if `inf`/`NaN` occurred. `bfloat16` keeps all **$8$ exponent bits of `float32`** (max $\approx 3.4 \times 10^{38}$) at the expense of fewer mantissa bits ($7$ vs $10$), so gradients never underflow due to exponent limits and `GradScaler` is not needed.

**Cross-questions to expect:**
- *"Where do `fp32` master weights still live during `bf16` training?"* — Inside the optimizer states (`AdamW` updates `fp32` weights + `fp32` $m_t, v_t$) because small updates $\eta \cdot 10^{-4}$ would round to zero in `bf16`'s 7-bit mantissa!
- *"How does `GradScaler` interact with gradient accumulation?"* — Call `scaler.scale(loss).backward()` on every micro-batch, but call `scaler.unscale_`, `clip_grad_norm_`, `scaler.step`, and `scaler.update` only once per accumulation cycle.

**Trap:** Leaving `GradScaler` enabled when training with `dtype=torch.bfloat16`, or calling `clip_grad_norm_` before `scaler.unscale_(optimizer)`.

---

## 7. Takeaways & Connections

- Momentum dampens high-curvature oscillation; AdamW adds per-parameter adaptive scaling plus **decoupled** weight decay (always exclude biases/norms).
- Linear warmup + cosine decay prevents early adaptive-moment instability and anneals cleanly into flat minima; always normalize accumulated micro-batch losses by `1 / accum_steps`.
- Use `torch.amp.autocast("cuda", dtype=torch.bfloat16)` on Ampere+ GPUs with **no `GradScaler`** (`GradScaler` is strictly for `torch.float16`).
- **Next:** See how normalization reshapes the loss landscape these optimizers traverse in [07-normalization.md](07-normalization.md), how PyTorch executes training loops cleanly in [09-pytorch-fundamentals.md](09-pytorch-fundamentals.md), and how multi-GPU optimizer sharding (ZeRO/FSDP) works in [../10-systems-and-scale/README.md](../10-systems-and-scale/README.md) and [../../ai-engineering/10-pretraining-alignment-and-reasoning/02-scaling-laws-and-training-stability.md](../../ai-engineering/10-pretraining-alignment-and-reasoning/02-scaling-laws-and-training-stability.md).
