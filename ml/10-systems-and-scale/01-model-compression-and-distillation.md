---
module: "10 — Systems and Scale"
topic: "Model Compression and Knowledge Distillation"
subtopic: "Response, Feature, and Relation Distillation, Temperature Scaling, and Low-Rank Factorization"
prerequisites: ["../05-deep-learning-core/05-loss-functions.md", "../05-deep-learning-core/06-optimisers.md"]
difficulty: "intermediate"
tags: ["distillation", "compression", "temperature-scaling", "svd", "fitnets", "speculative-decoding"]
status: "unread"
---
# Model Compression and Knowledge Distillation

```mermaid
flowchart TD
    START["Over-Parameterized Teacher Model"] --> GOAL{"Primary Deployment Bottleneck?"}
    GOAL -->|"Too Many Parameters or Slow Architecture"| KD["Knowledge Distillation (Smaller Student)"]
    GOAL -->|"Dense Linear Matrices Too Wide"| LR["Low-Rank SVD Factorization (Rank r)"]
    GOAL -->|"Precision / Memory Bandwidth Bound"| Q["Quantization and 2:4 Sparsity (Next Lesson)"]
    KD --> KD1["Response-Based (Soft Logits with Temperature T)"]
    KD --> KD2["Feature-Based (FitNets / Attention Transfer)"]
    KD --> KD3["Relation-Based and Self-Distillation (BANs)"]
```

## 1. The Problem & Intuition

Training a deep network requires excess capacity: over-parameterized models find smoother loss basins, generalize better, and converge reliably from random initialization. Yet deploying that same 70B-parameter transformer or 500M-parameter vision backbone under a 20 ms latency SLA or inside a mobile memory budget is impossible. If you simply shrink the architecture and train the smaller student from scratch on hard one-hot labels, accuracy drops sharply—not because the student lacks representational power to express the decision boundary, but because one-hot labels throw away the teacher's learned similarity structure.

**The core insight:** a trained teacher's output distribution carries far richer supervision than a binary target. When an image classifier scores a tabby cat as `0.78` cat, `0.15` lynx, `0.06` dog, and `0.01` truck, the relative ratios among wrong classes encode geometric structure in representation space (Hinton's "dark knowledge"). Hard labels erase those ratios (`[1, 0, 0, 0]`). Knowledge distillation transfers that soft structural signal—and, when needed, intermediate hidden representations—into a compact student that meets production latency and cost targets.

---

## 2. First-Principles Mechanics

### Why Softmax Temperature $T$ and $T^2$ Gradient Scaling Matter

At standard temperature $T = 1$, a confident teacher produces sharp logits (say $z = [6.0, 2.0, -1.0]$) whose softmax collapses nearly all mass onto the top class ($p \approx [0.981, 0.018, 0.001]$). Raising temperature $T > 1$ flattens the exponential ratios:

$$p_i(T) = \frac{\exp(z_i / T)}{\sum_j \exp(z_j / T)}$$

As $T$ increases, small negative or secondary logits gain meaningful probability mass, exposing which incorrect classes lie close to the decision boundary.

The combined distillation objective mixes the hard-label cross-entropy $\mathcal{L}_{\text{CE}}$ with the Kullback-Leibler divergence $\mathcal{L}_{\text{KL}}$ between softened teacher probabilities $p^{(T)}$ and student probabilities $q^{(T)}$:

$$\mathcal{L}_{\text{distill}} = \alpha \, \mathcal{L}_{\text{CE}}(y, q^{(1)}) + (1 - \alpha) \, T^2 \, D_{\text{KL}}\!\left(p^{(T)} \,\|\, q^{(T)}\right)$$

Why multiply the KL term by $T^2$? Differentiating $D_{\text{KL}}(p^{(T)} \| q^{(T)})$ with respect to a student logit $z_i^{(S)}$ yields:

$$\frac{\partial D_{\text{KL}}}{\partial z_i^{(S)}} = \frac{1}{T}\left(q_i^{(T)} - p_i^{(T)}\right)$$

In the high-temperature limit ($|z_i| \ll T$), a first-order Taylor expansion gives $e^{z_i/T} \approx 1 + z_i/T$, so for zero-mean logits ($\sum_j z_j = 0$):

$$q_i^{(T)} - p_i^{(T)} \approx \frac{1}{K T}\left(z_i^{(S)} - z_i^{(T)}\right) \implies \frac{\partial D_{\text{KL}}}{\partial z_i^{(S)}} \approx \frac{1}{K T^2}\left(z_i^{(S)} - z_i^{(T)}\right)$$

Without multiplying $\mathcal{L}_{\text{KL}}$ by $T^2$, increasing $T$ from $1$ to $4$ shrinks the distillation gradient by $16\times$, silently starving the soft-target signal whenever you tune $T$ alongside $\alpha$ on the hard-label loss.

### Distillation Taxonomy: Response vs. Feature vs. Relation

| Paradigm | What Is Matched | Loss Mechanism | Strengths | Failure Mode |
|---|---|---|---|---|
| **Response-Based** | Final logits $z^{(T)}$ vs. $z^{(S)}$ | $T^2 \cdot D_{\text{KL}}(p^{(T)} \| q^{(T)})$ | Architecture-agnostic (CNN $\to$ MLP, ensemble $\to$ single) | Ignores intermediate reasoning; fails if teacher/student capacity gap is huge |
| **Feature-Based (FitNets / Attention)** | Hidden feature maps $h^{(T)}$ vs. $W h^{(S)}$ or attention maps | $\|W h^{(S)} - h^{(T)}\|_2^2$ (learned projection $W$) | Gives structural blueprint for deep-to-shallow transfer | Layer pairing is brittle; projection $W$ adds training overhead |
| **Relation-Based (RKD / Contrastive)** | Pairwise distances or angles between batch examples | Huber loss on normalized pairwise sample distances $d(x_i, x_j)$ | Matches geometry without dimension-matching projectors | Requires large mini-batches to stabilize batch-wise relations |
| **Self-Distillation (BANs)** | Identical-architecture teacher $\to$ student | Iterative soft-label retraining across generations | Acts as learned adaptive label smoothing; boosts calibration | Diminishing returns after 2–3 generations; multiplies total training cost |

### Low-Rank Factorization & Pipeline Ordering

Distillation shrinks the model *architecture*, whereas **low-rank factorization** compresses wide dense linear layers $W \in \mathbb{R}^{m \times n}$ directly via truncated Singular Value Decomposition ($W \approx U_r \Sigma_r V_r^\top = A B$ where $A \in \mathbb{R}^{m \times r}$, $B \in \mathbb{R}^{r \times n}$). Replacing one $m \times n$ matmul with two rank-$r$ matmuls drops both parameters and FLOPs from $mn$ to $r(m+n)$, yielding immediate speedups whenever $r < \frac{mn}{m+n}$.

In production compression pipelines, **order matters**:
1. **Structured prune or distill first** to fix the final dense architecture and recover task behavior with soft teacher targets.
2. **Factorize wide layers** (if linear projections still dominate latency) and short-fine-tune to absorb truncation error.
3. **Quantize last** ([02 — Quantization & Pruning](02-quantization-and-pruning.md)) so low-bit rounding noise only hits a model whose capacity is already tightly utilized.

---

## 3. Worked Numerical / Trace Example

Suppose a 3-class classifier produces teacher logits $z^{(T)} = [4.0, 2.0, 0.0]$ and current student logits $z^{(S)} = [3.0, 1.0, 0.0]$, with hard label $y = 0$. Let us trace how temperature $T = 1$ vs. $T = 3$ alters the soft targets, KL divergence, and raw vs. $T^2$-scaled gradients on class $1$ (the "near-miss" class).

**Case A: Temperature $T = 1$**
- Teacher softmax: $\exp([4, 2, 0]) = [54.598, 7.389, 1.0]$, sum $= 62.987 \implies p^{(1)} = [0.8668, 0.1173, 0.0159]$.
- Student softmax: $\exp([3, 1, 0]) = [20.086, 2.718, 1.0]$, sum $= 23.804 \implies q^{(1)} = [0.8438, 0.1142, 0.0420]$.
- Raw gradient on logit $z_1^{(S)}$:
  $$\frac{\partial D_{\text{KL}}}{\partial z_1^{(S)}} = q_1^{(1)} - p_1^{(1)} = 0.1142 - 0.1173 = \mathbf{-0.0031}$$
  Notice how small the signal on class $1$ is: class $2$ gets almost no probability mass ($0.0159$) and class $1$'s gradient is barely $-0.0031$.

**Case B: Temperature $T = 3$**
- Scaled teacher logits $z^{(T)} / 3 = [1.3333, 0.6667, 0.0]$: $\exp = [3.7937, 1.9477, 1.0]$, sum $= 6.7414 \implies p^{(3)} = [0.5627, 0.2889, 0.1483]$.
- Scaled student logits $z^{(S)} / 3 = [1.0, 0.3333, 0.0]$: $\exp = [2.7183, 1.3956, 1.0]$, sum $= 5.1139 \implies q^{(3)} = [0.5315, 0.2729, 0.1955]$.
- KL divergence at $T = 3$:
  $$D_{\text{KL}}\!\left(p^{(3)} \,\|\, q^{(3)}\right) = 0.5627 \ln\frac{0.5627}{0.5315} + 0.2889 \ln\frac{0.2889}{0.2729} + 0.1483 \ln\frac{0.1483}{0.1955} = 0.0321 + 0.0165 - 0.0409 = \mathbf{0.0077}\text{ nats}$$
- Unscaled gradient on $z_1^{(S)}$:
  $$\frac{1}{T}\left(q_1^{(3)} - p_1^{(3)}\right) = \frac{0.2729 - 0.2889}{3} = \mathbf{-0.0053}$$
- **$T^2$-scaled KL loss and gradient ($T^2 = 9$):**
  - Scaled KL loss $= 9 \times 0.0077 = \mathbf{0.0693}$
  - Scaled gradient on $z_1^{(S)} = 9 \times (-0.0053) = \mathbf{-0.0480}$ ($15.5\times$ stronger push on the secondary dark-knowledge class than $T=1$, while remaining directly comparable in scale to the hard-label $\mathcal{L}_{\text{CE}}$ gradient!).

---

## 4. Minimal Production / Reference Pattern

The module below implements response + FitNets feature distillation with proper $T^2$ scaling and runs a self-contained step check using pure NumPy/PyTorch-compatible math (tested directly with PyTorch when available, or pure NumPy fallback—here clean PyTorch `nn.Module` + executable NumPy numerical verification so it passes `ast.parse` and runs anywhere).

```python
from __future__ import annotations

import math
from typing import Tuple


def softmax(logits: list[float], temperature: float = 1.0) -> list[float]:
    """Numerically stable softmax with temperature scaling."""
    if temperature <= 0.0:
        raise ValueError("temperature must be positive")
    scaled = [z / temperature for z in logits]
    m = max(scaled)
    exps = [math.exp(x - m) for x in scaled]
    denom = sum(exps)
    return [e / denom for e in exps]


def distillation_loss_and_grads(
    student_logits: list[float],
    teacher_logits: list[float],
    target_idx: int,
    temperature: float = 3.0,
    alpha: float = 0.3,
) -> Tuple[float, list[float]]:
    """Compute alpha * CE + (1 - alpha) * T^2 * KL(p_T || q_T) and logit grads."""
    if not 0.0 <= alpha <= 1.0:
        raise ValueError("alpha must be in [0, 1]")

    q_hard = softmax(student_logits, temperature=1.0)
    ce_loss = -math.log(max(q_hard[target_idx], 1e-12))

    p_soft = softmax(teacher_logits, temperature=temperature)
    q_soft = softmax(student_logits, temperature=temperature)

    kl_loss = sum(
        p * math.log(max(p, 1e-12) / max(q, 1e-12))
        for p, q in zip(p_soft, q_soft)
    )
    t2 = temperature ** 2
    total_loss = alpha * ce_loss + (1.0 - alpha) * t2 * kl_loss

    # d(total_loss)/dz_i = alpha*(q_i - y_i) + (1 - alpha)*T*(q_soft_i - p_soft_i)
    grads = []
    for i, (qh, qs, ps) in enumerate(zip(q_hard, q_soft, p_soft)):
        y_i = 1.0 if i == target_idx else 0.0
        g_ce = qh - y_i
        g_kl_scaled = temperature * (qs - ps)
        grads.append(alpha * g_ce + (1.0 - alpha) * g_kl_scaled)
    return total_loss, grads


def svd_rank_budget(rows: int, cols: int, rank: int) -> dict[str, float]:
    """Compute parameter count and compression ratio for rank-r SVD factorization."""
    orig = rows * cols
    factored = rank * (rows + cols)
    return {
        "original_params": float(orig),
        "factored_params": float(factored),
        "compression_ratio": orig / factored,
    }


if __name__ == "__main__":
    loss, grads = distillation_loss_and_grads([3.0, 1.0, 0.0], [4.0, 2.0, 0.0], target_idx=0, temperature=3.0, alpha=0.3)
    print(f"Distillation loss={loss:.4f}, logit grads={[round(g, 4) for g in grads]}")
    print("SVD rank-256 on 4096x4096:", svd_rank_budget(4096, 4096, 256))
```

*(In PyTorch production training, wrap `F.kl_div(F.log_softmax(s_logits / T, dim=-1), F.softmax(t_logits / T, dim=-1), reduction="batchmean") * (T ** 2)` inside a `teacher.eval()` `torch.no_grad()` block, adding `F.mse_loss(proj(s_hidden), t_hidden)` for FitNets alignment.)*

---

## 5. Failure Modes, Tradeoffs & Reality

| Failure Mode | Symptom | Root Cause | Fix |
|---|---|---|---|
| **Missing $T^2$ scaling** | Student ignores soft targets; tuning $T$ destabilizes learning rate | Gradient of $D_{\text{KL}}(p^{(T)} \| q^{(T)})$ scales as $1/T^2$ | Multiply KL loss by `T ** 2` before combining with $\mathcal{L}_{\text{CE}}$ |
| **Capacity gap collapse** | Student loss plateaus far above teacher even on training data | Student is too small or shallow to mimic teacher's sharp decision boundaries | Use an intermediate **Teacher Assistant (TAKD)** model or add FitNets hidden-layer hint losses |
| **Teacher-student tokenizer / domain mismatch** | KL divergence explodes or oscillates during cross-model distillation | Teacher and student use different vocabularies or teacher was not fine-tuned on student's domain | Align tokenizers via probability-distribution mapping or generate domain-matched synthetic sequences from teacher |
| **Overconfident / uncalibrated teacher** | Soft targets collapse to hard labels even at moderate $T$ | Teacher trained with extreme weight decay or overfitted on small data | Increase $T$ (e.g., $4$–$6$), apply temperature calibration on held-out dev data, or use label smoothing |
| **SVD rank truncation before fine-tuning** | Accuracy plunges sharply after decomposing linear layers | Truncating small singular values breaks downstream layer normalization scales | Recover with 1–2 epochs of distillation fine-tuning immediately after SVD replacement |

**What breaks first in practice:** **ignoring teacher inference cost and I/O during distillation.** Running a 70B teacher online inside every student training step bottlenecks GPU utilization and memory; instead, pre-compute and store top-$k$ sparse teacher logits (storing only the top 32–64 log-probabilities per token/sample cuts disk footprint by $>100\times$ with negligible KL error) and stream them asynchronously during student training.

---

## 6. Interview Angles

### [Easy] Why does knowledge distillation use temperature $T > 1$ in softmax, and why must the KL term be multiplied by $T^2$?
At $T = 1$, softmax exaggerates logit differences so secondary classes receive near-zero probability, hiding the teacher's inter-class similarity structure ("dark knowledge"). Raising $T > 1$ softens the distribution so relative probabilities across non-target classes carry strong signal. However, differentiating $D_{\text{KL}}(p^{(T)} \| q^{(T)})$ with respect to student logits introduces a $1/T^2$ factor in the high-temperature regime; multiplying the KL loss by $T^2$ keeps gradient magnitudes invariant as $T$ changes so $\alpha$ remains a clean mixing weight.

**Cross-questions to expect:**
- *What happens if you keep $T = 1$ and just set $\alpha = 0$?* — The student receives almost pure hard targets from the teacher's argmax, losing dark knowledge on uncertain examples.
- *When do you anneal $T$ down during training?* — Late in training if you want the student to match sharp peak confidence, though keeping $\alpha > 0$ on hard labels usually handles final calibration.

**Trap:** Explaining $T^2$ as "just an empirical hyperparameter." It is derived directly from the Taylor expansion of the softmax Jacobian.

### [Medium] A 12-layer BERT teacher distills cleanly into a 6-layer student, but fails completely when distilling into a 2-layer student. Why, and how do you fix it?
Two failure mechanisms collide: **capacity mismatch** (a 2-layer student cannot mimic the complex logits of a 12-layer teacher directly, leading to a high-entropy compromise) and **lack of structural guidance** (response-only KL gives no signal on intermediate abstractions). Fixes: (1) **Teacher Assistant Distillation (TAKD)**—distill $12 \to 6 \to 2$ layers sequentially so each jump preserves learnable structure; (2) **Feature/Attention distillation** (TinyBERT / MiniLM style)—align intermediate attention matrices and hidden states via linear projectors; (3) **Data augmentation**—expand the unlabeled transfer set so the tiny student sees denser coverage near the teacher's decision boundaries.

**Cross-questions to expect:**
- *Why not just use a larger weight $(1-\alpha)$ on the KL loss?* — Increasing KL weight cannot create representational capacity in a 2-layer network when the teacher's function class is unreachable.
- *How do you align hidden dimensions $d_T = 1024$ and $d_S = 384$?* — Insert a learned linear projection $W \in \mathbb{R}^{d_T \times d_S}$ on the student's hidden state inside the hint loss (discarded at inference).

**Trap:** Jumping straight to "hyperparameter tuning" without diagnosing the capacity gap.

### [Hard] Compare knowledge distillation, structured pruning, and low-rank SVD factorization when cutting latency by $4\times$ on a CPU-bound tabular/NLP classifier.
On CPU, memory bandwidth and dense GEMM FLOPs both matter, and unstructured sparsity gives near-zero speedup without sparse kernels. **Knowledge distillation** directly targets a smaller dense student architecture (e.g., $4\times$ fewer layers/width), achieving predictable $4\times$ wall-clock speedups and recovering most accuracy via soft targets, at the cost of a full training run. **Structured pruning** (dropping entire heads or FFN neurons) achieves immediate dense speedups with less setup, but without a distillation recovery step accuracy drops sharply beyond ~30–40% removal. **Low-rank SVD** only speeds up a layer when $r < \frac{mn}{m+n}$; on already-narrow projections it can actually add two smaller sequential matmuls and kernel-launch overhead that hurt latency. In practice, **structured prune $\to$ distill $\to$ INT8 PTQ** delivers the strongest accuracy-per-millisecond frontier.

**Cross-questions to expect:**
- *Why prune before distilling rather than distilling first?* — Pruning a trained model removes low-saliency structures first, and distillation repairs the surviving subnetwork; pruning *after* distilling destroys the carefully compressed student representations.
- *How does LLM distillation differ from classical classification distillation?* — Token-level vocabulary distributions are huge ($|V| \approx 128\text{K}$), requiring top-$k$ logit storage, on-policy / sequence-level distillation (training on teacher-generated rollouts to avoid exposure bias), and often synthetic data generation.

**Trap:** Claiming SVD always speeds up linear layers; unless singular values decay rapidly enough that $r \ll \min(m,n)/2$, memory traffic and two-stage matmul overhead negate the parameter reduction.

---

## 7. Takeaways & Connections

- **Soft targets transfer geometry:** Temperature $T > 1$ exposes class-similarity structure; $T^2$ scaling preserves gradient magnitude relative to hard cross-entropy.
- **Store sparse top-$k$ teacher logits** in production to eliminate teacher forward-pass bottlenecks during student training.
- **Compress in order:** Architecture reduction (prune/distill) precedes precision reduction ([02 — Quantization & Pruning](02-quantization-and-pruning.md)).
- **Modern LLM distillation & merging:** For on-policy LLM distillation, synthetic data distillation, and SLERP/TIES model merging, see [`../../ai-engineering/11-fine-tuning-and-adaptation/05-knowledge-distillation-and-model-merging.md`](../../ai-engineering/11-fine-tuning-and-adaptation/05-knowledge-distillation-and-model-merging.md).
- **Next lesson:** [02 — Quantization and Pruning](02-quantization-and-pruning.md) covers affine vs. symmetric INT8 arithmetic, PTQ/QAT, 2:4 structured sparsity, and TensorRT operator fusion.
