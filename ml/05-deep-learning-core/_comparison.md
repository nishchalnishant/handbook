---
module: "05 — Deep Learning Core"
topic: "Comparison Reference"
subtopic: "Side-by-Side Tradeoff Tables for Components, Optimizers, Norms, Losses, and Regularizers"
prerequisites: ["README.md"]
difficulty: "intermediate"
tags: ["deep-learning", "comparison", "cheatsheet"]
status: "unread"
---

# Deep Learning Core — Comparison Reference

Rapid pre-interview decision tables across all core components (`01`–`10`). For full derivations, see the individual lessons in [README.md](README.md); for full LLM/serving systems, see [../06-architectures/README.md](../06-architectures/README.md), [../10-systems-and-scale/README.md](../10-systems-and-scale/README.md), and [../../ai-engineering/12-inference-serving-and-ai-infra/README.md](../../ai-engineering/12-inference-serving-and-ai-infra/README.md).

---

## Activation Functions

| Option | Best For | Avoid When | Key Tradeoff |
| :--- | :--- | :--- | :--- |
| **Sigmoid** | Binary / multi-label output, LSTM/GRU gates | Deep hidden layers | Saturates ($\sigma' \le 0.25$), non-zero-centered |
| **Tanh** | RNN hidden states | Very deep feedforward stacks | Zero-centered, peak derivative $1.0$, still saturates |
| **ReLU** | CNNs, fast MLPs | Severe dying-neuron rate | Cheap, $f'(z)=1$ for $z>0$, permanently dead if $z<0$ always |
| **LeakyReLU / ELU** | Recovering dead ReLU units | Minimal FLOP budget (ELU uses `exp`) | Small negative slope keeps gradient alive |
| **GELU** | Encoders, ViT, GPT-2 | Latency-critical tiny CNNs | Smooth Gaussian gating, slight negative excursion |
| **SwiGLU** | Modern LLM FFNs (LLaMA, Qwen) | Tiny param-starved MLPs | 3 matrices at $d_{\text{ff}} = \frac{8}{3}d$ match $8d^2$ budget with better perplexity |

---

## Weight Initialization

| Option | Formula / Variance | Best For | Avoid When |
| :--- | :--- | :--- | :--- |
| **Zero / Constant** | $w = 0$ | Biases only | **Never for weights** (symmetry collapse) |
| **Xavier / Glorot** | $\frac{2}{n_{\text{in}} + n_{\text{out}}}$ | Linear, Tanh, Sigmoid layers | ReLU networks (causes $2^{-L}$ collapse) |
| **Kaiming / He** | $\frac{2}{(1+\alpha^2)n_{\text{in}}}$ | ReLU ($\alpha=0$), LeakyReLU | Purely linear/Tanh stacks |
| **Orthogonal** | $W^\top W = I$ | RNN/LSTM $W_{hh}$ recurrent weights | Replacing residual scaling in deep Transformers |
| **GPT Residual Scale** | $\sigma_0 / \sqrt{2N}$ | Deep Transformer $W_O, W_{\text{down}}$ | Shallow nets (unnecessary) |

---

## Loss Functions

| Option | Probabilistic / Mathematical Form | Best For | Key Gotcha |
| :--- | :--- | :--- | :--- |
| **BCE (`BCEWithLogitsLoss`)** | Bernoulli NLL per logit | Binary or multi-label classification | Never pass `sigmoid(z)` into logits loss |
| **Cross-Entropy (`CrossEntropyLoss`)** | $H(p, q) = H(p) + D_{\mathrm{KL}}(p \| q)$ | Mutually exclusive multiclass | Pass raw logits (uses Log-Sum-Exp internally) |
| **Focal Loss** | $-\alpha_t (1 - p_t)^\gamma \log(p_t)$ | Extreme class imbalance (detection) | Amplifies mislabeled noisy examples |
| **MSE** | $\frac{1}{2}(y - \hat{y})^2$ (Gaussian NLL) | Clean regression (targets conditional mean) | Quadratic sensitivity to outliers |
| **MAE** | $|y - \hat{y}|$ (Laplace NLL) | Outlier-heavy regression (conditional median) | Constant $\pm 1$ gradient oscillates near minimum |
| **Huber / Smooth L1** | $\frac{1}{2}e^2$ ($\|e\|\le\delta$), $\delta(\|e\|-\frac{1}{2}\delta)$ ($\|e\|>\delta$) | General regression with outliers | Tune $\delta$ to residual scale; `SmoothL1Loss` divides by $\beta$ |
| **InfoNCE** | Batch softmax over cosine sim / $\tau$ | Contrastive SSL (SimCLR, CLIP) | Sensitive to batch size and temperature $\tau$ |

---

## Optimizers & Mixed Precision

| Option | State Memory / Param | Best For | Key Tradeoff |
| :--- | :--- | :--- | :--- |
| **SGD + Momentum** | $4$ bytes (momentum) | Well-tuned CNN vision benchmarks | No adaptive LR; often finds flatter minima on CNNs |
| **Adam** | $8$ bytes ($m_t, v_t$) | Quick prototyping without decay | L2 penalty couples with $\sqrt{\hat{v}_t}$ (uneven decay) |
| **AdamW** | $8$ bytes ($m_t, v_t$) | Transformers, LLMs, general default | True decoupled decay; exclude 1D biases and norm gains |
| **RMSProp** | $4$ bytes ($v_t$) | Legacy RL (DQN/A3C) | No momentum, no bias correction |
| **Lion** | $4$ bytes ($m_t$) | Memory-bound large models | Sign update needs $3\text{--}10\times$ smaller LR |

- **Mixed Precision (`torch.amp`):** Prefer `torch.amp.autocast("cuda", dtype=torch.bfloat16)` on Ampere+ (same exponent range as `fp32`, **no `GradScaler` needed**). Reserve `torch.amp.GradScaler("cuda")` strictly for `torch.float16` (`unscale_` before `clip_grad_norm_`).

---

## Normalization

| Option | Axes Normalized | Batch-Independent? | Best For |
| :--- | :--- | :--- | :--- |
| **BatchNorm** | $(N, H, W)$ per $C$ | No (needs large batch + `eval()`) | Large-batch CNNs |
| **LayerNorm** | Feature dim $D$ per token | Yes | BERT, GPT-2, ViT |
| **RMSNorm** | Feature dim $D$ (RMS only, no $\mu/\beta$) | Yes | Modern LLMs ($\sim 10\text{--}15\%$ faster kernel) |
| **GroupNorm** | $(C/G, H, W)$ per sample | Yes | Small-batch object detection / segmentation |
| **InstanceNorm** | $(H, W)$ per $(N, C)$ | Yes | Style transfer / AdaIN |

---

## Regularization & Transfer Learning

| Technique | Mechanism | When to Pick | Avoid When |
| :--- | :--- | :--- | :--- |
| **Inverted Dropout** | Zero with prob $p$, scale by $1/(1-p)$ | Dense heads, small-data LLM fine-tuning | Large-batch CNN spatial maps; 1-epoch LLM pretraining |
| **DropBlock2D** | Zero contiguous $B \times B$ spatial blocks | Conv feature maps (border-corrected $\gamma$) | First edge-extraction layer or $H < B$ |
| **DropPath** | Drop entire residual branches per sample | Deep ViTs, Swin, ConvNeXt | Shallow networks |
| **MixUp / CutMix** | Interpolate inputs/patches + soft labels | Vision generalization & calibration | Tasks where blended/cropped semantics break labels |
| **Linear Probing** | Freeze backbone (`eval()` BN), train head | $<1\text{K}$ target samples, close domain | Large domain gap |
| **Discriminative LR / Full FT** | Lower LR early, higher LR on head | Medium/large target datasets | Tiny datasets (catastrophic forgetting) |
| **LoRA / QLoRA** | Freeze $W_0$, train low-rank $\Delta W = BA$ | Foundation model adaptation ([PEFT guide](../../ai-engineering/11-fine-tuning-and-adaptation/03-lora-qlora-and-peft-mechanics.md)) | Tiny models where full FT fits trivially |
