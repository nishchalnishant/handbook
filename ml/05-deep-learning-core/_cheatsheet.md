---
module: "05 — Deep Learning Core"
topic: "Revision Cheatsheet"
subtopic: "10-Minute Reference Card Across Lessons 01–10"
prerequisites: ["README.md"]
difficulty: "intermediate"
tags: ["deep-learning", "cheatsheet", "revision"]
status: "unread"
---

# Deep Learning Core — 10-Minute Revision Card

---

## 1. Backpropagation & Gradient Checkpointing

- **Reverse-mode VJP** computes all $P$ weight gradients in $O(1)$ backward pass ($\approx 2\times$ forward FLOPs): for $\mathbf{Z} = \mathbf{X}\mathbf{W} + \mathbf{b}$ with upstream $\delta$, $\nabla_{\mathbf{W}} = \mathbf{X}^\top \delta$, $\nabla_{\mathbf{X}} = \delta \mathbf{W}^\top$.
- **Vanishing vs. Exploding:** Sigmoid derivatives $\le 0.25 \implies 0.25^{10} \approx 10^{-6}$ (fix with ReLU/GELU, residual skips, norm, He init). Exploding Jacobians $> 1$ (fix with `clip_grad_norm_(params, max_norm=1.0)`, preserving direction).
- **Gradient Checkpointing:** Drop inner block activations on forward pass, recompute during backward $\implies O(L) \to O(\sqrt{L})$ activation VRAM for $\approx +33\%$ FLOPs (`use_reentrant=False`).

---

## 2. Activation Functions

| Activation | Formula | Derivative / Property | Use When |
| :--- | :--- | :--- | :--- |
| **Sigmoid** | $1 / (1 + e^{-z})$ | Peak $0.25$; non-zero-centered | Binary / multi-label outputs, LSTM gates |
| **Tanh** | $(e^z - e^{-z})/(e^z + e^{-z})$ | Peak $1.0$; zero-centered, saturates | RNN hidden states |
| **ReLU** | $\max(0, z)$ | $1$ ($z>0$), $0$ ($z<0$); dying ReLU | CNNs, fast MLPs |
| **LeakyReLU / ELU** | $\max(\alpha z, z)$ / $\alpha(e^z-1)$ | Non-zero negative gradient | Mitigating dying ReLU |
| **GELU** | $z \cdot \Phi(z)$ | Smooth stochastic gate | BERT, GPT-2, ViT |
| **SwiGLU** | $(\operatorname{SiLU}(xW_g) \odot xW_u) W_d$ | Multiplicative gate, $d_{\text{ff}} \approx \frac{8}{3}d$ | Modern LLM FFNs |

---

## 3. Weight Initialization & Skip Connections

- **Variance identity:** $\operatorname{Var}(y) = n_{\text{in}} \operatorname{Var}(w)\operatorname{Var}(x)$.
- **Xavier / Glorot** (Tanh/Linear): $\operatorname{Var}(w) = \frac{2}{n_{\text{in}} + n_{\text{out}}}$.
- **Kaiming / He** (ReLU): $\operatorname{Var}(w) = \frac{2}{n_{\text{in}}}$ (factor of $2$ offsets ReLU zeroing half the pre-activations; LeakyReLU uses $\frac{2}{(1+\alpha^2)n_{\text{in}}}$).
- **GPT-2 Residual Scaling:** Scale `W_O` and `W_down` std by $1 / \sqrt{2N}$ for $N$ Transformer blocks ($2N$ additive branches).
- **Residual Highway:** $\mathbf{y} = \mathbf{x} + \mathcal{F}(\mathbf{x}) \implies \frac{\partial \mathcal{L}}{\partial \mathbf{x}} = \frac{\partial \mathcal{L}}{\partial \mathbf{y}}\big(I + \frac{\partial \mathcal{F}}{\partial \mathbf{x}}\big)$ solves deep optimization degradation.

---

## 4. Loss Functions (Exact Identities)

- **Cross-Entropy & KL:** $D_{\mathrm{KL}}(p \| q) = H(p, q) - H(p) \ge 0$. Pass **raw logits** into `nn.CrossEntropyLoss` and `nn.BCEWithLogitsLoss` (fused Log-Sum-Exp stability).
- **Label Smoothing:** $y_{\text{smooth}} = (1 - \epsilon)y + \epsilon / K$ prevents infinite logit gaps and improves calibration.
- **Focal Loss:** $-\alpha_t (1 - p_t)^\gamma \log(p_t)$ down-weights easy samples under extreme class imbalance.
- **Huber Loss ($e = y - \hat{y}$):** $\frac{1}{2}e^2$ when $|e| \le \delta$, and $\delta(|e| - \frac{1}{2}\delta)$ when $|e| > \delta$.
- **InfoNCE:** $-\log \frac{\exp(\operatorname{sim}(z_i, z_j)/\tau)}{\sum_k \exp(\operatorname{sim}(z_i, z_k)/\tau)}$; temperature $\tau$ sharpens hard negatives.

---

## 5. Optimizers & Mixed Precision (`torch.amp`)

- **AdamW:** $\theta_t = \theta_{t-1} - \eta \big(\frac{\hat{m}_t}{\sqrt{\hat{v}_t} + \epsilon} + \lambda \theta_{t-1}\big)$ with $\hat{m}_t = m_t/(1-\beta_1^t)$, $\hat{v}_t = v_t/(1-\beta_2^t)$. Decoupled decay bypasses $\sqrt{\hat{v}_t}$; exclude 1D biases and norm gains.
- **Cosine Warmup:** Linearly ramp LR over first $1$–$5\%$ steps, then decay smoothly via cosine.
- **Mixed Precision:** Always use `torch.amp.autocast("cuda", dtype=...)`.
  - **`bfloat16`** ($8$ exponent bits, same range as `fp32`): **NO `GradScaler` needed**.
  - **`float16`** ($5$ exponent bits, max $65{,}504$): **Requires `torch.amp.GradScaler("cuda")`**; call `scaler.unscale_(optimizer)` *before* `clip_grad_norm_`.

---

## 6. Normalization & Regularization

- **Normalization Axes:** BatchNorm averages `(N, H, W)` per channel (needs large batch + `model.eval()` at inference); LayerNorm/RMSNorm average `D` per token (batch-independent; RMSNorm drops mean/$\beta$ for $\sim 10\text{--}15\%$ speedup).
- **Pre-LN vs. Post-LN:** Pre-LN ($x + F(\operatorname{Norm}(x))$) preserves an unobstructed residual gradient highway and needs a Final Norm before the output head; **QK-Norm** bounds attention logits at scale.
- **Regularizers:** Inverted Dropout scales surviving units by $1/(1-p)$ during `train()`. For CNN spatial feature maps, `DropBlock2D` scales seed rate by $\gamma = \frac{p}{B^2}\frac{HW}{(H-B+1)(W-B+1)}$ inside the valid inner grid and normalizes by realized keep ratio `numel / sum`.

---

## 7. PyTorch Training & Transfer Learning Loop

```python
from __future__ import annotations

import torch


def train_and_eval_skeleton(model, loader, val_loader, optimizer, dtype=torch.bfloat16):
    use_scaler = dtype == torch.float16
    scaler = torch.amp.GradScaler("cuda", enabled=use_scaler)

    model.train()
    for bx, by in loader:
        optimizer.zero_grad(set_to_none=True)
        with torch.amp.autocast("cuda", dtype=dtype):
            loss = torch.nn.functional.cross_entropy(model(bx), by)
        scaler.scale(loss).backward()
        scaler.unscale_(optimizer)
        torch.nn.utils.clip_grad_norm_(model.parameters(), max_norm=1.0)
        scaler.step(optimizer)
        scaler.update()

    model.eval()
    with torch.inference_mode():
        val_losses = [float(torch.nn.functional.cross_entropy(model(vx), vy)) for vx, vy in val_loader]
    return sum(val_losses) / max(1, len(val_losses))
```

- **Transfer Checklist:** Freeze backbone + `.eval()` on BatchNorm buffers for linear probing; use gradual unfreezing + discriminative LRs for medium datasets; use LoRA (`../../ai-engineering/11-fine-tuning-and-adaptation/03-lora-qlora-and-peft-mechanics.md`) for foundation models.
- **Related Cards:** [_comparison.md](_comparison.md) · [_interview-questions.md](_interview-questions.md) · [README.md](README.md)
