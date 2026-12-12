---
module: "01 — Math Foundations"
topic: "Optimization and Loss Landscapes"
subtopic: "Convexity, Saddle Points, SGD Variance, Momentum/Adam/AdamW, L-BFGS/K-FAC, SAM & Schedules"
prerequisites: ["01-linear-algebra-and-matrix-calculus.md"]
difficulty: "intermediate"
tags: ["optimization", "adamw", "momentum", "saddle-points", "sam", "lr-schedule", "loss-landscape"]
status: "unread"
---
# Optimization and Loss Landscapes

```mermaid
flowchart TD
    L["Loss Surface Geometry"] -->|"Convex (H >= 0)"| CVX["Unique Global Min -> GD / L-BFGS / SVRG"]
    L -->|"Non-Convex Overparameterized"| NCVX["Manifold of Minima + Saddle Points"]
    NCVX -->|"Ill-conditioned valleys"| MOM["Momentum / Nesterov (Smooths oscillation)"]
    NCVX -->|"Unequal gradient scales"| ADAM["Adam / AdamW (Per-param scale + decoupled decay)"]
    NCVX -->|"Large-batch sharp minima"| SAM["SAM / Small-Batch Noise (Flat-basin bias)"]
    ADAM -->|"Early v_t unstable"| WARM["Linear Warmup + Cosine Decay + Norm Clip"]
```

## 1. The Problem & Intuition

Training an ML model means descending a high-dimensional loss surface $L(\theta)$ using only local derivative measurements. That simple setup creates three recurring engineering pathologies:
1. **Ravines and scale mismatch:** In deep networks and unscaled tabular features, one direction curves $1{,}000\times$ steeper than another. A global learning rate small enough to prevent exploding along the steep wall makes virtually zero progress along the flat valley floor.
2. **Saddle points and sharp vs. flat minima:** In $d = 10^8$ dimensions, local maxima almost vanish and **saddle points** dominate critical points—yet overparameterized neural nets still generalize poorly if large-batch training drops into a narrow, high-curvature **sharp minimum** that degrades under distribution shift.
3. **Coupled weight decay and early Adam blow-ups:** Passing $L_2$ penalties through Adam's gradient normalizer silently weakens regularization on high-gradient weights, while Adam's zero-initialized second moment $v_t$ creates erratic early step sizes unless stabilized with warmup.

## 2. First-Principles Mechanics

### Convexity vs. Non-Convex Landscapes

A function $f$ is **convex** iff $f(\lambda x + (1-\lambda)y) \le \lambda f(x) + (1-\lambda)f(y)$ for $\lambda \in [0, 1]$ (equivalently $\nabla^2 f(x) \succeq 0$ everywhere). Linear regression, logistic regression, and SVMs are convex: every local minimum is global. Neural networks are non-convex, yet succeed empirically for three geometric reasons:
- **Overparameterization ($d \gg n$):** Global minima form connected high-dimensional manifolds rather than isolated points.
- **Strict Saddle Escape:** At random critical points in $d$ dimensions, almost all have mixed positive and negative Hessian eigenvalues; SGD noise nudges iterates along negative-curvature escape paths.
- **Mode Connectivity & Basins:** Independently trained checkpoints lie in connected low-loss valleys (and become linearly interpolatable after neuron permutation alignment—the basis for model merging), while finite-width large-LR runs operate in the **feature-learning regime** beyond the linearized infinite-width Neural Tangent Kernel (NTK) approximation.

### First-Order Dynamics: GD, SGD Variance, and SVRG/SAGA

Gradient descent $\theta_{t+1} = \theta_t - \eta \nabla L(\theta_t)$ minimizes a local quadratic upper bound and requires $\eta < 2 / \lambda_{\max}(H)$ for stability on smooth objectives. Mini-batch SGD estimates $\nabla L$ over a batch $\mathcal{B}$ of size $m$, giving an unbiased estimator with variance $\sigma^2 / m$.

- On **strongly convex** problems, SGD's irreducible variance floor forces decaying $\eta$ and limits convergence to $O(1/T)$. Variance-reduction methods (**SVRG** periodic full-gradient snapshots, **SAGA** $O(nd)$ per-sample gradient tables) drive variance to zero and recover linear $O(\rho^T)$ convergence.
- On **deep non-convex networks**, SAGA's $O(nd)$ memory is impossible, linear guarantees vanish, and **small-batch gradient noise acts as an implicit regularizer** biasing SGD away from sharp minima toward flatter basins (Keskar et al., 2017).

### Momentum, Adam, and AdamW Decoupled Weight Decay

| Optimizer | Core Update Mechanics | Key Failure Addressed | Preferred Domain |
|---|---|---|---|
| **SGD + Nesterov** | $v_t = \beta v_{t-1} + \nabla L(\theta_{t-1} - \eta\beta v_{t-1})$ | Cancels across-valley zigzagging; look-ahead reduces overshoot | CNNs / Vision with tuned cosine schedule |
| **Adam** | $m_t = \beta_1 m_{t-1} + (1-\beta_1)g_t$, $v_t = \beta_2 v_{t-1} + (1-\beta_2)g_t^2$, $\hat{m}_t = \frac{m_t}{1-\beta_1^t}$, $\hat{v}_t = \frac{v_t}{1-\beta_2^t}$ | Normalizes unequal per-parameter gradient scales; bias correction fixes zero-init shrinkage | Prototyping (without weight decay) |
| **AdamW** | $\theta_t = (1 - \eta\lambda)\theta_{t-1} - \eta \frac{\hat{m}_t}{\sqrt{\hat{v}_t} + \epsilon}$ | Decouples weight decay $\lambda\theta$ from $1/\sqrt{\hat{v}_t}$ so shrinkage is uniform | **Transformers, NLP, default DL** |

Why **AdamW** matters: standard Adam with coupled $L_2$ adds $\lambda \theta$ into $g_t$, dividing it by $\sqrt{\hat{v}_t}$—so weights with large historical gradients receive *less* weight decay. Decoupling restores uniform $(1-\eta\lambda)$ multiplicative shrinkage.

### Second-Order Curvature, SAM, Schedules, and Clipping

- **Newton & Quasi-Newton:** Newton's step $\theta - H^{-1}g$ gives quadratic convergence locally, but $H \in \mathbb{R}^{d \times d}$ is $O(d^2)$ memory / $O(d^3)$ inverse and fails when $H$ is indefinite at saddles. **L-BFGS** approximates $H^{-1}$ from $k \approx 10$ recent $(s_t, y_t)$ pairs in $O(kd)$ memory (strong in full-batch convex/fine-tuning, fragile under mini-batch noise). **K-FAC** Kronecker-factors the PSD Fisher matrix $F_W \approx A \otimes G$ per layer so inversion drops to $O(d_{\text{in}}^3 + d_{\text{out}}^3)$.
- **Sharpness-Aware Minimization (SAM):** Solves $\min_\theta \max_{\|\epsilon\|_2 \le \rho} L(\theta+\epsilon)$ via a two-pass ascent-perturbation $\hat{\epsilon} = \rho g / \|g\|_2$ followed by descent at $\theta + \hat{\epsilon}$ ($2\times$ compute, recovers flat-minimum generalization for large batches; **ASAM** normalizes perturbation by $|\theta|$ to ensure reparameterization invariance).
- **Warmup + Cosine Decay:** At step $t = 1$ with $\beta_2 = 0.999$, $1 - \beta_2^1 = 0.001$, so Adam's $\hat{v}_1$ rests on a single noisy sample. Linearly warming up $\eta$ over $5\%\text{–}10\%$ of steps prevents destructive early updates while $v_t$ stabilizes, then cosine decay tapers smoothly near minima.
- **Gradient Clipping by Norm:** $g \leftarrow g \cdot \min(1, \tau / \|g\|_2)$ bounds explosive recurrent/spike steps while **preserving update direction** (unlike element-wise value clipping, which rotates the gradient vector).

*(Note: Reduced-precision arithmetic, mixed-precision loss scaling, and INT8/INT4 inference quantization live in [10 — Systems and Scale](../10-systems-and-scale/README.md) and [`12 — Inference Serving & AI Infra`](../../ai-engineering/12-inference-serving-and-ai-infra/04-quantization-and-model-compression.md).)*

## 3. Worked Numerical / Trace Example

Consider an ill-conditioned 2D convex quadratic with Hessian $H = \operatorname{diag}(100, 1)$ ($\kappa = 100$):

$$L(w_1, w_2) = 50 w_1^2 + 0.5 w_2^2, \quad \nabla L(w_1, w_2) = (100 w_1,\; w_2)$$

Start at $(w_1^{(0)}, w_2^{(0)}) = (1.0,\; 1.0)$, initial gradient $g^{(1)} = (100.0,\; 1.0)$.

1. **Plain GD ($\eta = 0.015$, just below critical threshold $2 / \lambda_{\max} = 0.02$):**
   - Step 1: $w_1^{(1)} = 1.0 - 0.015(100) = -0.50$, $w_2^{(1)} = 1.0 - 0.015(1) = 0.985$.
   - Step 2 ($g^{(2)} = (-50, 0.985)$): $w_1^{(2)} = -0.50 - 0.015(-50) = +0.25$, $w_2^{(2)} = 0.985 - 0.015(0.985) = 0.9702$.
   - $w_1$ oscillates wildly across zero while $w_2$ barely moves $3\%$ toward the optimum.

2. **Adam vs. AdamW at Step 1 ($\eta = 0.1$, $\beta_1 = 0.9$, $\beta_2 = 0.999$, $\lambda = 0.1$):**
   - First & second moments from $m_0 = v_0 = 0$:
     $$m_1 = 0.1 \cdot (100, 1) = (10.0, 0.1), \quad v_1 = 0.001 \cdot (10000, 1) = (10.0, 0.001)$$
   - Bias correction divides by $(1 - 0.9^1) = 0.1$ and $(1 - 0.999^1) = 0.001$:
     $$\hat{m}_1 = (100.0,\; 1.0), \quad \hat{v}_1 = (10000.0,\; 1.0) \implies \frac{\hat{m}_1}{\sqrt{\hat{v}_1}} = \left(\frac{100}{100},\; \frac{1}{1}\right) = (1.0,\; 1.0)$$
   - **AdamW** updates both coordinates evenly and applies uniform $1\%$ weight decay ($\eta\lambda = 0.01$):
     $$w_1^{(1)} = (1 - 0.01)(1.0) - 0.1(1.0) = 0.89, \quad w_2^{(1)} = (1 - 0.01)(1.0) - 0.1(1.0) = 0.89$$
   - **Coupled $L_2$ Adam** adds $\lambda w = (0.1, 0.1)$ into $g^{(1)} = (100.1, 1.1)$ before dividing by $\sqrt{\hat{v}_1} \approx (100, 1)$, shrinking $w_1$ by only $0.1 \times (0.1/100) = 0.0001$ ($100\times$ weaker than intended!).

## 4. Minimal Production / Reference Pattern

```python
from __future__ import annotations

import math
import numpy as np


def cosine_warmup_lr(step: int, warmup_steps: int, total_steps: int, max_lr: float, min_lr: float = 0.0) -> float:
    """Linear warmup followed by cosine annealing."""
    if step < warmup_steps:
        return max_lr * (step + 1) / max(1, warmup_steps)
    progress = (step - warmup_steps) / max(1, total_steps - warmup_steps)
    progress = min(max(progress, 0.0), 1.0)
    return min_lr + 0.5 * (max_lr - min_lr) * (1.0 + math.cos(math.pi * progress))


def clip_by_global_norm(grad: np.ndarray, max_norm: float) -> tuple[np.ndarray, float]:
    """Scale gradient vector to preserve direction when L2 norm exceeds max_norm."""
    norm = float(np.linalg.norm(grad))
    if norm <= max_norm or norm == 0.0:
        return grad, norm
    return grad * (max_norm / norm), norm


def run_adamw_on_ill_conditioned_quad(steps: int = 80, lr: float = 0.1, weight_decay: float = 0.01) -> np.ndarray:
    """Minimize L(w) = 50*w1^2 + 0.5*w2^2 with decoupled AdamW."""
    w = np.array([1.0, 1.0], dtype=np.float64)
    m = np.zeros_like(w)
    v = np.zeros_like(w)
    b1, b2, eps = 0.9, 0.999, 1e-8
    for t in range(1, steps + 1):
        grad = np.array([100.0 * w[0], 1.0 * w[1]])
        grad, _ = clip_by_global_norm(grad, max_norm=50.0)
        m = b1 * m + (1.0 - b1) * grad
        v = b2 * v + (1.0 - b2) * (grad ** 2)
        m_hat = m / (1.0 - b1 ** t)
        v_hat = v / (1.0 - b2 ** t)
        w = w * (1.0 - lr * weight_decay) - lr * m_hat / (np.sqrt(v_hat) + eps)
    return w


if __name__ == "__main__":
    final_w = run_adamw_on_ill_conditioned_quad()
    print("Final weights near [0, 0]:", np.round(final_w, 5))
    print("LR at step 5/10/100:", [round(cosine_warmup_lr(s, 10, 100, 3e-4), 6) for s in (5, 10, 100)])
```

## 5. Failure Modes, Tradeoffs & Reality

| Failure Mode | Symptom | Root Cause | Fix |
|---|---|---|---|
| **NaN From Step 1** | Loss immediately turns `NaN` or `Inf` | LR $> 2/\lambda_{\max}$, `log(0)` in custom loss, or unscaled FP16 underflow | Cut LR $10\times$; use `log_softmax`/BF16; verify loss on one batch |
| **Early Adam Loss Spikes** | Loss oscillates wildly in steps `1–500` then settles | $\hat{v}_t$ unstable while $1 - \beta_2^t \ll 1$ ($\beta_2=0.999$) | Add linear warmup ($5\%\text{–}10\%$ of steps) or lower $\beta_2$ to `0.98` |
| **Large-Batch Generalization Gap** | $16\times$ batch size speeds epochs up, validation accuracy drops | Low gradient noise lands in sharp minima ($\lambda_{\max}$ high) | Scale LR + warmup linearly with batch size, or add SAM |
| **Directional Corruption via Value Clip** | Loss stops descending during gradient spikes | Element-wise `clip(-c, c)` rotates steepest descent vector | Always use global L2 norm clipping (`clip_grad_norm_`) |
| **Silent Data/Loss Bug** | Training loss never drops on clean data | Bad labels, wrong loss reduction, detached graph, or frozen params | **Overfit one 8-sample batch first**; log per-layer gradient norms |

**What breaks first in practice:** Almost nobody fails from choosing Nesterov vs. Adam first—what breaks first is **unverified forward/backward plumbing** (not testing whether the model can overfit a single 8-example batch) and **missing LR warmup** on Transformer/AdamW runs.

## 6. Interview Angles

### [Easy] Why does AdamW outperform standard Adam when weight decay is enabled?

Standard Adam adds $\lambda \theta$ directly to the task gradient before dividing by $\sqrt{\hat{v}_t}$, meaning parameters with large historical gradients receive far weaker regularization than parameters with small gradients. AdamW decouples weight decay from the adaptive denominator, shrinking every weight uniformly by $(1 - \eta\lambda)$ per step and matching proper MAP Gaussian-prior semantics.

**Cross-questions to expect:** For plain SGD, is coupled $L_2$ regularization different from weight decay? (No—for fixed scalar $\eta$, they are algebraically identical.)

**Trap:** Claiming AdamW "converges faster because it changes the momentum term"—its difference from Adam is purely decoupled weight decay.

### [Medium] Why do Transformers with AdamW require learning-rate warmup while SGD on ResNets often does not?

With default $\beta_2 = 0.999$, the second-moment EMA $v_t$ averages over roughly $1/(1-\beta_2) = 1{,}000$ steps. In early steps, $1 - \beta_2^t$ is tiny (e.g., $0.001$ at $t=1$), so $\hat{v}_t$ is estimated from only a handful of noisy mini-batches and $\eta / \sqrt{\hat{v}_t}$ fluctuates wildly per parameter. Warmup keeps $\eta$ tiny until $v_t$ stabilizes, preventing early destructive updates into poorly conditioned regions.

**Cross-questions to expect:** What else besides warmup stabilizes early second-moment variance? (Lowering $\beta_2$ to $0.95\text{–}0.98$ or using RMSNorm/Pre-LN residual blocks.)

**Trap:** Saying warmup is just "so the model learns slowly at first" without referencing $v_t$ variance and residual-stream instability.

### [Hard] Why don't we use second-order Newton/L-BFGS or variance-reduced SVRG/SAGA to train large neural networks?

Two orthogonal walls stop them: (1) **Memory and curvature validity**—Newton requires $O(d^2)$ Hessian storage and fails at indefinite saddles; SAGA needs $O(nd)$ per-sample gradient tables; L-BFGS's secant pairs $(s_t, y_t)$ turn noisy under mini-batch stochasticity; (2) **Generalization geometry**—linear convergence of SVRG/SAGA requires strong convexity, and eliminating mini-batch SGD noise removes the implicit perturbation bias that keeps large models out of sharp minima.

**Cross-questions to expect:** Under what specific regime *can* L-BFGS or K-FAC beat Adam? (Full-batch or near-full-batch scientific ML / small fine-tuning where curvature estimates are clean.)

**Trap:** Claiming second-order methods are "always faster per epoch" without comparing wall-clock time per step and generalization sharpness.

## 7. Takeaways & Connections

- **Curvature governs step size:** GD stability requires $\eta < 2/\lambda_{\max}(H)$, and conditioning $\kappa = \lambda_{\max}/\lambda_{\min}$ dictates how badly vanilla GD zigzags.
- **AdamW + Warmup + Cosine + Norm Clip** is the modern workhorse because it stabilizes per-parameter scale, decouples regularization, warms up $v_t$, and preserves gradient direction under spikes.
- **Noise can help generalization:** Small-batch SGD noise and SAM bias optimization toward flatter basins, while variance reduction belongs to convex optimization.
- **Next Lesson:** [05 — Statistical Learning Theory](05-statistical-learning-theory.md) explains *why* flat, low-norm minima found by these optimizers generalize to unseen test data.
- **Related Modules:** [05 — Deep Learning Core](../05-deep-learning-core/README.md) (PyTorch training loops & optimizers) · [10 — Systems and Scale](../10-systems-and-scale/README.md) (quantization & distributed training) · [`12 — Inference Serving & Quantization`](../../ai-engineering/12-inference-serving-and-ai-infra/04-quantization-and-model-compression.md).
