---
module: "05 — Deep Learning Core"
topic: "Interview Questions Bank"
subtopic: "Calibrated Easy, Medium, and Hard Questions Across Lessons 01–10"
prerequisites: ["README.md"]
difficulty: "intermediate"
tags: ["deep-learning", "interview-questions", "pytorch", "revision"]
status: "unread"
---

# Deep Learning Core — Interview Questions

Rapid cross-lesson question bank indexed to the 10 core lessons in [README.md](README.md). Architectural sequence/serving deep-dives live in [../06-architectures/README.md](../06-architectures/README.md), [../10-systems-and-scale/README.md](../10-systems-and-scale/README.md), and [`ai-engineering/`](../../ai-engineering/README.md).

---

## Easy

### Q1: Walk through the PyTorch training step in exact order and explain what `model.eval()` + `torch.inference_mode()` do.
1. `optimizer.zero_grad(set_to_none=True)` clears stale `.grad` buffers (because `.backward()` accumulates by default).
2. `logits = model(x)` executes the forward graph.
3. `loss = criterion(logits, y)` computes a scalar loss.
4. `loss.backward()` runs reverse-mode autodiff to populate `.grad`.
5. `clip_grad_norm_(model.parameters(), 1.0)` caps exploding norms before `optimizer.step()`.

`model.eval()` switches `Dropout` to identity and `BatchNorm` to stored running buffers, but does **not** stop graph tracking — wrap validation/serving in `torch.inference_mode()` (or `torch.no_grad()`) to avoid caching activations. See [09-pytorch-fundamentals.md](09-pytorch-fundamentals.md).

### Q2: Why can't you initialize all weights to zero, and how do Xavier and He initialization differ?
Zero/constant weights keep every neuron in a layer computing identical outputs and receiving identical gradients forever (**symmetry collapse**). Random initialization breaks symmetry, and variance scaling keeps signal variance $\approx 1$ across depth: Xavier uses $\operatorname{Var}(w) = \frac{2}{n_{\text{in}} + n_{\text{out}}}$ for linear/Tanh layers, while He/Kaiming doubles forward variance to $\frac{2}{n_{\text{in}}}$ to compensate for ReLU zeroing half of symmetric pre-activations. See [03-weight-initialization.md](03-weight-initialization.md).

### Q3: Compare MSE, MAE, and Huber loss for regression.
MSE ($\frac{1}{2}e^2$, Gaussian MLE) gives smooth gradients proportional to error ($-e$) toward the conditional mean, but amplifies outliers quadratically. MAE ($|e|$, Laplace MLE) resists outliers and targets the conditional median, but its constant $\pm 1$ gradient oscillates near the optimum. Huber uses $\frac{1}{2}e^2$ inside $|e| \le \delta$ and $\delta(|e| - \frac{1}{2}\delta)$ outside $\delta$, combining smooth convergence with linear outlier robustness. See [05-loss-functions.md](05-loss-functions.md).

### Q4: How do `.view()` and `.reshape()` differ?
`.view()` returns a zero-copy view and raises `RuntimeError` if tensor strides are non-contiguous (e.g., right after `.transpose()`). `.reshape()` returns a view when strides allow and allocates a `.contiguous()` copy otherwise. See [09-pytorch-fundamentals.md](09-pytorch-fundamentals.md).

---

## Medium

### Q5: Derive the connection between Cross-Entropy and KL Divergence, and explain why `CrossEntropyLoss` expects raw logits.
$$D_{\mathrm{KL}}(p \| q) = \sum_x p(x) \log \frac{p(x)}{q(x)} = -\sum_x p(x) \log q(x) - \left(-\sum_x p(x)\log p(x)\right) = H(p, q) - H(p) \ge 0$$
So $H(p, q) = H(p) + D_{\mathrm{KL}}(p \| q)$. When $p$ is fixed (hard labels or frozen teacher), minimizing cross-entropy minimizes $D_{\mathrm{KL}}(p \| q)$. PyTorch's `CrossEntropyLoss` takes raw logits so it can fuse `LogSoftmax` via the Log-Sum-Exp shift ($m = \max_j z_j$), preventing `exp()` overflow and collapsing the backward gradient cleanly to $\hat{\mathbf{p}} - \mathbf{p}$. See [05-loss-functions.md](05-loss-functions.md).

### Q6: Why does AdamW outperform Adam + L2 weight decay, and which parameters should be excluded from decay?
Adding L2 to the loss in vanilla Adam pushes $\lambda \theta$ into the adaptive gradient, dividing it by $\sqrt{\hat{v}_t}$ so parameters with large gradient histories receive weaker regularization. AdamW decouples decay directly onto the weights ($-\eta \lambda \theta_{t-1}$), shrinking all decayed parameters uniformly. Exclude 1D biases and normalization scale/shift weights (`LayerNorm`/`RMSNorm` $\gamma$) from weight decay. See [06-optimisers.md](06-optimisers.md).

### Q7: When do you use BatchNorm vs. LayerNorm vs. RMSNorm vs. GroupNorm?
BatchNorm averages across the batch per channel (great for large-batch CNNs, fails at small batch sizes $< 8$ or variable padded sequences). GroupNorm averages channel groups per sample (batch-independent, ideal for small-batch object detection). LayerNorm averages across features per token (batch-independent, Transformer standard), and RMSNorm drops mean subtraction and $\beta$ to cut HBM traffic for a $\sim 10$–$15\%$ speedup in modern LLMs. See [07-normalization.md](07-normalization.md).

### Q8: Why did GELU and SwiGLU replace ReLU in Transformers?
ReLU is a discontinuous hard gate at $0$ that can permanently kill neurons with negative pre-activations. GELU ($z \cdot \Phi(z)$) provides smooth probabilistic gating and non-zero negative curvature; SwiGLU pairs two parallel projections via multiplicative gating $\big(\operatorname{SiLU}(x W_{\text{gate}}) \odot (x W_{\text{up}})\big) W_{\text{down}}$ with $d_{\text{ff}} = \frac{8}{3}d$ to hold the $8d^2$ FFN parameter budget fixed while improving convergence. See [02-activation-functions.md](02-activation-functions.md).

### Q9: What is the degradation problem in deep networks, and how do residual skip connections solve it?
Deep plain networks ($>20$ layers) exhibit higher **training** error than shallower counterparts because optimizing stacked nonlinearities to approximate an identity map is hard and Jacobian products attenuate early gradients. Adding skip connections ($\mathbf{y} = \mathbf{x} + \mathcal{F}(\mathbf{x})$) starts blocks near identity and creates an additive $+I$ term in $\partial \mathcal{L}/\partial \mathbf{x}$, letting gradients reach layer 1 unobstructed. See [04-hidden-layers-and-skip-connections.md](04-hidden-layers-and-skip-connections.md).

### Q10: Why does standard Dropout fail on CNN feature maps, and how does DropBlock2D fix it?
Adjacent pixels in Conv2d feature maps are spatially correlated, so dropping isolated activations lets surrounding pixels leak the same feature through. `DropBlock2D` zeroes contiguous $B \times B$ blocks; to hit the target drop rate $p$ unbiasedly, seeds are sampled inside the valid $(H - B + 1) \times (W - B + 1)$ inner region with $\gamma = \frac{p}{B^2}\frac{HW}{(H-B+1)(W-B+1)}$ and normalized by the realized keep ratio. See [08-regularization.md](08-regularization.md).

---

## Hard

### Q11: Why does `float16` mixed precision require `GradScaler` while `bfloat16` does not, and how do `GradScaler`, gradient clipping, and gradient accumulation interact?
`float16` has only $5$ exponent bits (max $65{,}504$, min normal $6.1\times 10^{-5}$), causing small gradients to underflow to `0.0`. `GradScaler` multiplies loss before `.backward()` to keep gradients representable, then requires `scaler.unscale_(optimizer)` **before** `clip_grad_norm_` so clipping operates on true gradient norms. `bfloat16` retains all $8$ exponent bits of `fp32` (range $\approx \pm 3.4\times 10^{38}$), eliminating exponent underflow so `GradScaler` should be disabled. With gradient accumulation across $k$ micro-batches, divide each micro-batch loss by $k$, call `.backward()` on each micro-batch, and run `unscale_` / `clip_grad_norm_` / `step` / `update` once every $k$ steps. See [06-optimisers.md](06-optimisers.md).

### Q12: How does gradient checkpointing reduce VRAM, and how does Pre-LN + $1/\sqrt{2N}$ scaling stabilize deep Transformers?
Autograd normally caches all inner activations ($O(L)$ memory) for backward VJPs; checkpointing retains only segment boundaries and recomputes inner forward passes during backward, trading $\sim +33\%$ FLOPs for $O(\sqrt{L})$ memory ([01-backpropagation.md](01-backpropagation.md)). Meanwhile, Pre-LN ($x + F(\operatorname{Norm}(x))$) keeps the residual gradient highway unobstructed while requiring a Final Norm ([07-normalization.md](07-normalization.md)), and GPT-2's $1/\sqrt{2N}$ output-projection scaling prevents the variance of $2N$ additive residual branches from growing linearly with depth ([03-weight-initialization.md](03-weight-initialization.md)).

### Q13: Compare SimCLR vs. MAE self-supervised pretraining, and explain the hidden BatchNorm trap when freezing a transfer-learning backbone.
SimCLR uses contrastive InfoNCE across augmented views (strong on global classification/retrieval, needs large negative batches), while MAE reconstructs $75\%$ masked patches from visible context (strong on dense spatial detection/segmentation without negatives). When freezing a CNN backbone for linear probing, setting `requires_grad=False` stops gradient updates to weights $\gamma, \beta$, **but BatchNorm `running_mean` and `running_var` are buffers** that keep mutating during `model.train()` — you must also set frozen BatchNorm modules to `.eval()`. For modern LLM PEFT/LoRA mechanics, see [10-transfer-learning.md](10-transfer-learning.md) and [../../ai-engineering/11-fine-tuning-and-adaptation/03-lora-qlora-and-peft-mechanics.md](../../ai-engineering/11-fine-tuning-and-adaptation/03-lora-qlora-and-peft-mechanics.md).
