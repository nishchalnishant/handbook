---
module: "10 — Pretraining, Alignment & Reasoning"
topic: "Scaling Laws & Training Stability"
subtopic: "Compute-Optimal vs Overtraining, AdamW, BF16, Norm Clipping & Spike Recovery"
prerequisites:
  - "10-pretraining-alignment-and-reasoning/01-pretraining-pipeline-and-data.md"
  - "08-transformer-and-nlp-foundations/04-transformer-block-internals.md"
difficulty: advanced
tags:
  - scaling-laws
  - chinchilla
  - adamw
  - bf16
  - gradient-clipping
  - training-stability
  - loss-spikes
status: unread
---

# Scaling Laws & Training Stability

```mermaid
flowchart LR
    BUDGET["Compute Budget C ≈ 6ND"] --> ALLOC{"Optimization Target?"}
    ALLOC -->|"Min Train Loss (Chinchilla)"| CHIN["20 tokens / param<br/>(N ∝ C^0.5, D ∝ C^0.5)"]
    ALLOC -->|"Min Serving Cost (Inference-Opt)"| OVER["Smaller N, 200-1800+ tok/param<br/>(e.g., Llama-3 8B on 15T)"]
    CHIN & OVER --> STACK["Stable Training Stack<br/>BF16 + AdamW (beta2=0.95) +<br/>Warmup/Cosine LR + Clip Norm 1.0"]
    STACK --> MON["Telemetry Monitor<br/>(Rolling loss, pre-clip norm, attn entropy)"]
    MON -->|"Spike > 3x or NaN"| REC["Rollback 100-500 steps<br/>Drop LR 20% & Quarantine Shard"]
    MON -->|"Healthy"| CKPT["Checkpoint Averaging<br/>(Flat basin generalization)"]
```

## 1. The Problem & Intuition

Training a frontier LLM involves two high-stakes engineering problems that happen on opposite sides of the same cluster bill:

1. **Allocation before launch:** If you have $10^{23}$ FLOPs ($\sim\$5\text{M}$ of GPU time), should you train a 175B model on 100B tokens, a 30B model on 550B tokens, or an 8B model on 2T tokens? Picking the wrong $(N, D)$ ratio leaves massive capability—or massive ongoing inference cost—on the table.
2. **Survival during execution:** A training run looks completely healthy for six days—loss dropping smoothly, gradient norms hovering near $0.4$—when suddenly at step $50{,}147$ the loss jumps from $2.1$ to $47.3$ or hits `NaN`, or worse, silently collapses into repetitive gibberish while training loss drops.

Every component in the modern pretraining recipe—AdamW with $\beta_2 = 0.95$, linear warmup + cosine/WSD decay, BF16 mixed precision, norm-based gradient clipping, and checkpoint rollback—exists as an engineering fix to a specific failure mode of large-scale transformer optimization.

---

## 2. First-Principles Mechanics & Math

### 2.1 Derivation of $C \approx 6ND$

Consider a dense transformer with $N$ non-embedding parameters trained on $D$ tokens. Every token passes through linear projections $Y = X W^\top$ where $X \in \mathbb{R}^{B T \times d_{\text{in}}}$ and $W \in \mathbb{R}^{d_{\text{out}} \times d_{\text{in}}}$ ($p = d_{\text{in}} d_{\text{out}}$ parameters):

1. **Forward pass ($2N$ FLOPs/token):** Each matrix multiply performs one multiply and one accumulate per parameter per token ($2 \cdot d_{\text{in}} d_{\text{out}}$ FLOPs/token). Summing across all layers gives $\approx 2N$ FLOPs/token.
2. **Backward pass ($4N$ FLOPs/token):** By the chain rule, every linear layer computes two GEMMs of identical size:
   - Activation gradient for the previous layer: $\nabla_X \mathcal{L} = (\nabla_Y \mathcal{L}) W \implies 2p$ FLOPs/token.
   - Weight gradient for parameter updates: $\nabla_W \mathcal{L} = (\nabla_Y \mathcal{L})^\top X \implies 2p$ FLOPs/token.
3. **Total compute:** Summing forward and backward passes across $D$ tokens gives the canonical compute approximation:

$$C \approx (2N + 4N) D = 6ND$$

*(Refinements: with activation/gradient checkpointing enabled, activations are recomputed during backward, raising compute to $\approx 8ND$; for long sequences where $T \gg 6d$, the quadratic self-attention term $12 L d T^2$ becomes non-negligible and must be added.)*

### 2.2 Kaplan vs. Chinchilla vs. Inference-Optimal Overtraining

Test cross-entropy loss follows an empirical power law in parameters $N$ and dataset tokens $D$:

$$L(N, D) = E + \frac{A}{N^\alpha} + \frac{B}{D^\beta}$$

where $E \approx 1.69$ is the irreducible entropy of natural language, with Hoffmann et al. (Chinchilla, 2022) fitting $\alpha \approx 0.34, \beta \approx 0.28$. Minimizing $L(N, D)$ subject to fixed FLOP budget $C = 6ND$ via Lagrange multipliers yields:

$$N_{\text{opt}} \propto C^{\frac{\beta}{\alpha+\beta}} \approx C^{0.45\text{--}0.50}, \qquad D_{\text{opt}} \propto C^{\frac{\alpha}{\alpha+\beta}} \approx C^{0.50\text{--}0.55}$$

**Why Kaplan (2020) got it wrong:** Kaplan et al. predicted $N_{\text{opt}} \propto C^{0.73}, D_{\text{opt}} \propto C^{0.27}$—leading OpenAI to train GPT-3 ($175\text{B}$ params on only $300\text{B}$ tokens, $\sim 1.7$ tok/param). Kaplan held a single cosine LR schedule fixed across run lengths instead of tuning LR decay to match each token horizon, making larger models look artificially superior to longer training. Chinchilla proved that a **70B model trained on 1.4T tokens ($\approx 20$ tokens/parameter)** matches or beats a 280B Gopher model trained on 300B tokens at identical training FLOPs.

**Why production teams deliberately overtrain beyond Chinchilla:** Chinchilla minimizes loss at fixed **training** compute $C_{\text{train}}$. Product deployments minimize **total lifecycle compute** across $Q$ inference tokens:

$$C_{\text{total}} = 6 N D + 2 N Q$$

Because serving a 70B model costs $\sim 10\times$ more per generated token than serving an 8B model, teams pay training compute *once* to train smaller models far past Chinchilla's $20\times$ ratio so inference is cheap billions of times over:

| Model | Parameters ($N$) | Tokens ($D$) | Ratio ($D/N$) | Regime |
| :--- | :--- | :--- | :--- | :--- |
| GPT-3 | 175B | 300B | 1.7 | Severely undertrained (Kaplan era) |
| Chinchilla | 70B | 1.4T | 20 | Training-compute optimal |
| LLaMA 2 7B | 7B | 2.0T | 286 | Overtrained for serving |
| Llama 3 70B | 70B | 15.0T | 214 | Inference-optimized |
| Llama 3 8B | 8B | 15.0T | 1,875 | Heavily overtrained (edge/high-QPS) |

### 2.3 AdamW ($\beta_2=0.95$) & Learning Rate Warmup

Transformers exhibit vastly different gradient scales across embedding tables (sparse, infrequent updates) and dense attention/MLP projections. AdamW adapts per-parameter step sizes using running gradient mean ($m_t$) and uncentered variance ($v_t$) while **decoupling** weight decay $\lambda \theta_{t-1}$ from the adaptive denominator (unlike standard Adam, which adds $\lambda \theta$ inside $g_t$, accidentally weakening regularization on high-variance weights):

$$m_t = \beta_1 m_{t-1} + (1 - \beta_1) g_t, \qquad v_t = \beta_2 v_{t-1} + (1 - \beta_2) g_t^2$$

$$\hat{m}_t = \frac{m_t}{1 - \beta_1^t}, \qquad \hat{v}_t = \frac{v_t}{1 - \beta_2^t}$$

$$\theta_t = \theta_{t-1} - \eta_t \left(\frac{\hat{m}_t}{\sqrt{\hat{v}_t} + \epsilon} + \lambda \theta_{t-1}\right)$$

**Canonical LLM defaults:** $\beta_1 = 0.9$, $\beta_2 = 0.95$, $\epsilon = 10^{-8}$, $\lambda = 0.1$.

- **Why $\beta_2 = 0.95$ instead of $0.999$?** The exponential decay half-life of $v_t$ is $\tau_{1/2} = \frac{\ln 0.5}{\ln \beta_2}$. At $\beta_2 = 0.999$, $\tau_{1/2} \approx 693$ steps—meaning stale variance from earlier volatile gradients lingers for thousands of steps and destabilizes sudden curvature changes or loss spikes. At $\beta_2 = 0.95$, $\tau_{1/2} \approx 13.5$ steps, letting AdamW adapt rapidly to local gradient shifts.
- **Why linear warmup is non-optional:** At $t=0$, $v_0 = 0$. Even with bias correction, $\hat{v}_1 = g_1^2$ estimates variance from a single noisy batch, creating wildly miscalibrated effective learning rates in the first ~100–500 steps. Linearly ramping $\eta_t$ from $0 \to \eta_{\max}$ over ~2,000 steps lets $m_t$ and $v_t$ stabilize before full-speed updates begin.
- **Cosine vs WSD (Warmup-Stable-Decay):** Classic runs use cosine decay down to $\eta_{\min} \approx 0.1\,\eta_{\max}$. Modern runs increasingly use **WSD**: linear warmup -> constant plateau LR -> fast final decay (10–20% of steps), allowing teams to branch off intermediate checkpoints and extend training without committing to $T_{\max}$ upfront.

### 2.4 Numerical Precision: BF16 vs. FP16

| Format | Sign | Exponent Bits | Mantissa Bits | Max Value | Min Normal Positive | Loss Scaling Needed? |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| **FP32** | 1 | 8 | 23 | $3.4 \times 10^{38}$ | $1.18 \times 10^{-38}$ | No |
| **FP16** | 1 | 5 | 10 | $65{,}504$ | $6.10 \times 10^{-5}$ ($\sim 6 \times 10^{-8}$ subnormal) | **Yes (`GradScaler`)** |
| **BF16** | 1 | 8 | 7 | $3.4 \times 10^{38}$ | $1.18 \times 10^{-38}$ | **No** |

**The FP16 trap:** Large transformer activations easily overflow $65{,}504 \to \text{NaN}$, while normal backprop gradients frequently fall below $6 \times 10^{-8}$ and **silently underflow to $0.0$**—freezing weights without raising any error. FP16 requires dynamic loss scaling (multiply loss by $S = 2^{16}$, unscale gradients before clipping, backoff $S$ on `Inf/NaN`). **BF16** preserves FP32's full 8-bit exponent dynamic range at the cost of 3 mantissa bits (minor rounding noise, which acts harmlessly alongside SGD noise), eliminating overflow/underflow completely on Ampere+ GPUs (A100/H100). Note that master weights and Adam moments ($m_t, v_t$) are still kept in **FP32** to avoid catastrophic cancellation when adding small updates ($\sim 10^{-5}$) to larger weights ($\sim 1.0$).

### 2.5 Gradient Clipping by Global Norm

When a bad batch or sharp loss valley hits, gradients can jump $100\times$. Component-wise value clipping ($g_i \leftarrow \text{clip}(g_i, -c, c)$) clips large entries unevenly and **rotates the gradient vector's direction** toward small-gradient coordinates. **Global norm clipping** scales the entire concatenated gradient vector uniformly so its direction is strictly preserved:

$$g \leftarrow g \cdot \frac{\min(c, \|g\|_2)}{\|g\|_2}, \qquad \|g\|_2 = \sqrt{\sum_{p \in \theta} \|\nabla_p \mathcal{L}\|_2^2}$$

The universal default threshold is $c = 1.0$: healthy pretraining gradient norms stay in $0.2\text{--}0.7$, so $c=1.0$ acts strictly as an emergency circuit breaker.

---

## 3. Worked Numerical Example

### Part A: Sizing a $10^{23}$-FLOP Pretraining Run

1. **Chinchilla Compute-Optimal Sizing ($D = 20N$):**
   $$C = 6 N D = 6 N (20 N) = 120 N^2 = 10^{23}$$
   $$N_{\text{opt}} = \sqrt{\frac{10^{23}}{120}} = \sqrt{8.333 \times 10^{20}} \approx 2.89 \times 10^{10} \text{ (28.9B params)}$$
   $$D_{\text{opt}} = 20 \times 28.9\text{B} \approx 578\text{B tokens}$$
2. **Wall-Clock Time on NVIDIA H100 GPUs:**
   H100 SXM peak BF16 Tensor Core throughput is $989\text{ TFLOPS}$. At a realistic $45\%$ Model FLOPs Utilization (MFU):
   $$\text{Effective FLOP/s/GPU} = 0.45 \times 989 \times 10^{12} \approx 4.45 \times 10^{14}$$
   $$\text{Total H100-hours} = \frac{10^{23}}{4.45 \times 10^{14} \times 3600} \approx 62{,}422\text{ H100-hours}$$
   On a cluster of $512$ H100s, this run finishes in $\frac{62{,}422}{512} \approx 122\text{ hours} \approx 5.1\text{ days}$.

### Part B: Norm Clipping vs. Value Clipping Geometry

Suppose a 2-parameter model has gradient vector $g = [3.0, 4.0]^\top$ and threshold $c = 1.0$:

- **True gradient direction:** angle $\theta = \arctan(4/3) = 53.13^\circ$, norm $\|g\|_2 = \sqrt{3^2 + 4^2} = 5.0$.
- **Global Norm Clipping ($c = 1.0$):**
  $$g_{\text{norm}} = [3.0, 4.0]^\top \cdot \frac{1.0}{5.0} = [0.6, 0.8]^\top$$
  Norm is $1.0$ and direction is $\arctan(0.8/0.6) = 53.13^\circ$ (exact match!).
- **Element-wise Value Clipping ($[-1, 1]$):**
  $$g_{\text{val}} = [1.0, 1.0]^\top$$
  Norm is $\sqrt{2} \approx 1.414 > 1.0$, and direction rotated to $\arctan(1/1) = 45.0^\circ$—an $8.13^\circ$ error off the true steepest-descent path!

---

## 4. Minimal Code Pattern

```python
from __future__ import annotations

import math
import torch
from torch.nn.utils import clip_grad_norm_


def wsd_or_cosine_lr(
    step: int,
    warmup_steps: int,
    total_steps: int,
    max_lr: float = 3e-4,
    min_lr: float = 3e-5,
    schedule: str = "wsd",
    decay_steps: int | None = None,
) -> float:
    """Compute Warmup-Stable-Decay (WSD) or Cosine learning rate for step >= 0."""
    if step < warmup_steps:
        return max_lr * (step + 1) / max(1, warmup_steps)

    if schedule == "wsd":
        # Default cooldown occupies final 15% of total_steps, bounded by remaining post-warmup steps
        eff_decay = decay_steps if decay_steps is not None else max(1, int(0.15 * total_steps))
        eff_decay = min(max(1, eff_decay), max(1, total_steps - warmup_steps))
        decay_start = total_steps - eff_decay
        if step < decay_start:
            return max_lr  # Flat plateau phase
        progress = min(1.0, (step - decay_start + 1) / eff_decay)
        return max_lr - (max_lr - min_lr) * progress

    if schedule == "cosine":
        progress = min(1.0, (step - warmup_steps) / max(1, total_steps - warmup_steps))
        return min_lr + 0.5 * (max_lr - min_lr) * (1.0 + math.cos(math.pi * progress))

    raise ValueError(f"Unknown schedule: {schedule!r}")


def pretrain_step(
    model: torch.nn.Module,
    optimizer: torch.optim.Optimizer,
    batch: dict[str, torch.Tensor],
    step: int,
    rolling_loss: float,
    max_norm: float = 1.0,
) -> tuple[float, float, bool]:
    """BF16 step with pre-clip grad norm logging & spike detection."""
    lr = wsd_or_cosine_lr(step, warmup_steps=2000, total_steps=500_000)
    for pg in optimizer.param_groups:
        pg["lr"] = lr

    optimizer.zero_grad(set_to_none=True)
    with torch.autocast(device_type="cuda", dtype=torch.bfloat16):
        out = model(input_ids=batch["input_ids"], labels=batch["labels"])
        loss = out.loss

    # Detect NaN/Inf or >3x sudden loss jump before committing optimizer update
    loss_val = float(loss.detach())
    is_spike = (not math.isfinite(loss_val)) or (step > 100 and loss_val > 3.0 * rolling_loss)

    loss.backward()
    # clip_grad_norm_ returns the PRE-CLIP total L2 norm
    pre_clip_norm = float(clip_grad_norm_(model.parameters(), max_norm=max_norm))
    if math.isfinite(pre_clip_norm) and not is_spike:
        optimizer.step()
    else:
        optimizer.zero_grad(set_to_none=True)  # Skip corrupted gradient step

    return loss_val, pre_clip_norm, is_spike

# AdamW setup: AdamW(model.parameters(), lr=3e-4, betas=(0.9, 0.95), weight_decay=0.1)
```

---

## 5. Failure Modes, Tradeoffs & Production Reality

| Symptom / Metric Signal | Underlying Cause | Immediate Diagnosis | Fix / Recovery |
| :--- | :--- | :--- | :--- |
| **Sudden spike at step 50k ($2.1 \to 47.3$)** | Bad data batch (HTML/UTF-8 junk, extreme sequence) or sharp curvature valley | Check if `grad_norm` jumped $10\times$ simultaneously; inspect offending shard | Wait 100–200 steps; if unrecovered, roll back **100–500 steps** (not 5,000), drop LR 10–30% for 500 steps, reshuffle/quarantine shard |
| **`clip_fraction > 50%` sustained** | Base LR too high or systematic data outliers | Clipping is firing on normal steps, throttling optimization | Cut peak LR by $2\times$ or fix data normalization; never raise `max_norm` to mask LR bugs |
| **Loss drops, output collapses to repetition** | **Token collapse / Mode collapse** | Attention entropy crashes; 4-gram repetition rises $>15\%$; vocab usage $<5\%$ | Roll back to pre-collapse checkpoint immediately (cannot train out of collapse), lower LR, diversify batch mix |
| **Gradual loss slowdown in FP16** | Silent gradient underflow ($< 6\times 10^{-8} \to 0$) | Layers stop receiving updates despite finite loss | Switch to **BF16** (with FP32 master weights & moments) or tune dynamic `GradScaler` |
| **Attention logit explosion at $>30\text{B}$ scale** | Unbounded $Q K^\top / \sqrt{d_k}$ dot products saturating softmax | Layer activation norms diverge prior to NaN | Add **QK-Norm** (RMSNorm on $Q$ and $K$ before attention) and router/output **z-loss** ($10^{-4} \log^2 Z$) |

**What breaks first when scaling up:** Communication stalls and activation spikes before pure compute. At 70B+ scale, full parameters + gradients + FP32 Adam moments take $16\text{ bytes/param} \approx 1.12\text{ TB}$, requiring **ZeRO-3 / FSDP + Tensor Parallelism** across NVLink. Furthermore, saving checkpoints every 250–500 steps asynchronously to host memory / parallel storage prevents losing days of compute during routine GPU ECC errors or loss spikes.

---

## 6. Interview Angles

### Q1 (Easy): Derive $C \approx 6ND$ and explain why modern open-weights models like Llama 3 8B (15T tokens) violate Chinchilla's 20 tokens-per-parameter rule.
**Answer:** Each linear parameter participates in 2 FLOPs per token during forward pass (multiply-add) and 4 FLOPs per token during backward pass (2 FLOPs for activation gradients $\nabla_X \mathcal{L}$ + 2 FLOPs for weight gradients $\nabla_W \mathcal{L}$), yielding $C \approx 6ND$. Chinchilla (Hoffmann et al., 2022) showed that minimizing training loss for a *fixed training compute budget* requires $N \propto C^{0.5}, D \propto C^{0.5}$, which empirically translates to $\sim 20$ tokens per parameter (e.g., 70B params on 1.4T tokens).

However, Chinchilla ignores **inference compute**. Once deployed, an LLM serves billions of requests at $2N$ FLOPs/token. Overtraining a smaller 8B model on 15T tokens ($\sim 1{,}875$ tok/param) costs more upfront once during training, but yields a model that serves $\sim 9\times$ cheaper per token than a 70B model while punching far above a Chinchilla-optimal 8B (160B tokens).

**Cross-questions to expect:**
- *When does $C \approx 6ND$ break down?* -> (1) Activation checkpointing adds a partial forward recompute ($\to \approx 8ND$); (2) Ultra-long context ($T > 6d$) makes quadratic attention FLOPs significant; (3) Sparse MoE models count *active* parameters $N_{\text{active}}$ per token rather than total parameters.
- *Why did Kaplan et al. (2020) overestimate optimal $N$?* -> They didn't adjust learning-rate decay horizons for each token budget and excluded embedding/overhead compute, biasing fits toward larger models on fewer tokens.

**Trap:** Calling Llama 3 "inefficient" because it trains past $D/N = 20$. It is suboptimal only for *one-off training loss minimization*, and strictly optimal for *total lifetime training + serving cost*.

---

### Q2 (Medium): Why do large LLM pretraining runs prefer BF16 + AdamW ($\beta_2 = 0.95$) + norm clipping (`max_norm=1.0`) over FP16 + standard Adam ($\beta_2=0.999$) + value clipping?
**Answer:**
1. **BF16 vs FP16:** FP16 has 5 exponent bits (max $65{,}504$, min subnormal $\sim 6\times 10^{-8}$), causing both NaN overflows on activation spikes and *silent underflow* to zero on small gradients without `GradScaler`. BF16 keeps FP32's 8 exponent bits (range up to $3.4\times 10^{38}$), eliminating overflow/underflow completely while trading 3 mantissa bits that don't harm stochastic gradient optimization.
2. **AdamW & $\beta_2=0.95$:** AdamW decouples weight decay from the adaptive $1/\sqrt{\hat{v}_t}$ denominator so every parameter gets uniform regularization. Lowering $\beta_2$ from $0.999$ (half-life $\sim 693$ steps) to $0.95$ (half-life $\sim 13.5$ steps) lets the second-moment estimate rapidly adjust to sudden curvature changes in transformer loss landscapes instead of carrying stale early variance.
3. **Norm clipping vs value clipping:** Value clipping clips coordinates independently, rotating the update vector toward smaller parameters. Global L2 norm clipping scales the entire vector uniformly, bounding step size while preserving exact steepest-descent direction. Setting `max_norm=1.0` sits comfortably above healthy norms ($0.2\text{--}0.7$) so it acts purely as an emergency guard.

**Cross-questions to expect:**
- *If BF16 is so safe, why do we still store master weights and optimizer states in FP32?* -> Adding an update of $\sim 10^{-5}$ to a weight of $1.0$ in BF16 (only 7 mantissa bits $\approx 0.78\%$ relative precision!) rounds the update straight to zero!
- *Why is linear LR warmup mandatory even with Adam's bias correction?* -> At $t=1$, $v_1$ reflects a single noisy batch, making $1/\sqrt{\hat{v}_1}$ hyper-sensitive; warmup prevents massive destructive early steps before statistics stabilize.

**Trap:** Saying BF16 is "more accurate" than FP16. FP16 actually has *higher* mantissa precision (10 bits vs 7 bits)—BF16 wins on *dynamic range* (8 exponent bits vs 5).

---

### Q3 (Hard): At step 50,000 of a 70B pretraining run, your monitoring alerts. How do you distinguish a recoverable batch loss spike from irreversible token collapse, and what exact recovery sequence do you run?
**Answer:** First, inspect **three signals together** rather than loss alone: (a) raw batch loss vs 100-step rolling average, (b) pre-clip `grad_norm`, and (c) **attention entropy / n-gram repetition rate** on validation generations.
- **Batch/Curvature Loss Spike:** Sudden sharp jump ($>3\times$ rolling loss) paired with a $10\times$ `grad_norm` spike. Wait 100–200 steps: if loss recovers cleanly onto the trendline, continue and audit the triggering shard post-hoc. If it stays elevated or hits `NaN`, **roll back 100–500 steps** (not 5,000, which discards days of valid progress; rolling back <100 steps risks re-hitting the same data order if unshuffled), **reduce LR by 10–30%** for a short 500-step re-warmup, and inspect/quarantine the offending data shard for corrupted encodings or extreme sequence lengths.
- **Token/Mode Collapse:** Training loss may remain low or even *drop*, while generated sample diversity crashes (vocab usage $<5\%$, 4-gram repetition $>15\%$, attention entropy plunging). You **cannot** train out of collapse because gradients reinforce the degenerate narrow mode. Immediately roll back to the last pre-collapse checkpoint (verified by attention entropy and validation generations), audit data diversity/mixing, and reduce peak LR.

**Cross-questions to expect:**
- *If loss drops smoothly during collapse, how do you catch it before wasting days of GPUs?* -> Automated periodic validation decoding every 1,000 steps tracking token entropy, n-gram repetition, and held-out validation perplexity—never rely on training loss alone.
- *Why does checkpoint averaging near the end of training reliably improve validation loss?* -> Weights near the end oscillate around a wide basin; uniform or EMA averaging moves the point geometrically closer to the flat minimum center, improving generalization for free.

**Trap:** Raising `clip_grad_norm_` or rolling back 5,000 steps blindly without checking attention entropy or isolating the bad shard (which may trigger the exact same spike again on resume).

---

## 7. Takeaways & Connections

- **Compute sizing:** $C \approx 6ND$; Chinchilla ($\sim 20$ tok/param) optimizes training compute, whereas overtraining ($200\text{--}1800+$ tok/param) optimizes lifetime serving economics.
- **Numerical stability:** Use BF16 compute + FP32 master/Adam states, AdamW ($\beta_2=0.95$), linear warmup, cosine/WSD decay, and global L2 norm clipping (`1.0`).
- **Observability:** Track pre-clip `grad_norm`, `clip_fraction`, rolling loss, and attention entropy—and keep checkpoints every 250–500 steps for fast rollback.

**Connected Modules:**
- Previous: [Pretraining Pipeline & Data Engineering](01-pretraining-pipeline-and-data.md).
- Next: [SFT & Instruction Tuning](03-sft-and-instruction-tuning.md).
- Architectures & Infra: [Mixture of Experts (MoE)](../09-model-architectures-and-families/03-mixture-of-experts.md), [GPU Hardware, Interconnects & Parallelism](../12-inference-serving-and-ai-infra/05-gpu-hardware-interconnects-and-parallelism.md), [Serving Economics & Capacity Planning](../12-inference-serving-and-ai-infra/07-serving-economics-and-capacity-planning.md).
