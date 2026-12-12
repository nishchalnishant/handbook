---
module: "05 — Deep Learning Core"
topic: "Module Overview"
subtopic: "10 Foundational Lessons, Cross-Module Links, and Study Aids"
prerequisites: ["../01-math-foundations/README.md"]
difficulty: "intermediate"
tags: ["deep-learning", "pytorch", "backpropagation", "optimizers", "normalization"]
status: "unread"
---

# Deep Learning Core

This module covers the fundamental training mechanics and building blocks from which every modern deep-learning architecture is assembled: reverse-mode autodiff, activations, variance-preserving initialization, residual skip connections, loss objectives, adaptive optimizers and mixed precision, normalization, regularization, PyTorch internals, and transfer learning.

Sequence and vision architectures live in [06 — Architectures](../06-architectures/README.md), distributed scale and quantization live in [10 — Systems and Scale](../10-systems-and-scale/README.md), and production LLM/RAG/Agent/vLLM systems live in [`ai-engineering/`](../../ai-engineering/README.md).

---

## Lessons (`01`–`10`)

| Lesson | Core Mechanisms Covered |
| :--- | :--- |
| [01-backpropagation.md](01-backpropagation.md) | Computational graphs, reverse-mode VJPs, activation memory vs. gradient checkpointing, vanishing/exploding gradients |
| [02-activation-functions.md](02-activation-functions.md) | Sigmoid/Tanh saturation ($\le 0.25$), dying ReLU, LeakyReLU/ELU, GELU, SiLU, SwiGLU ($\frac{8}{3}d$), Log-Sum-Exp Softmax |
| [03-weight-initialization.md](03-weight-initialization.md) | Forward/backward variance propagation proof, Xavier/Glorot vs. Kaiming/He ($\sqrt{2/n}$), orthogonal init, GPT-2 $1/\sqrt{2N}$ residual scaling |
| [04-hidden-layers-and-skip-connections.md](04-hidden-layers-and-skip-connections.md) | Universal Approximation vs. depth efficiency, parameter sharing, residual identity highway (`y = x + F(x)`), bottlenecks |
| [05-loss-functions.md](05-loss-functions.md) | Log-Sum-Exp cross-entropy, `KL(p||q) = H(p, q) - H(p)`, label smoothing, focal loss, Huber/Smooth L1, InfoNCE |
| [06-optimisers.md](06-optimisers.md) | SGD+Momentum, Nesterov, RMSProp, Adam bias correction, AdamW decoupled decay, cosine warmup, norm clipping, `torch.amp` (`fp16` vs `bf16`) |
| [07-normalization.md](07-normalization.md) | BatchNorm train/eval skew, LayerNorm vs. RMSNorm, GroupNorm, InstanceNorm, Pre-LN vs. Post-LN, QK-Norm |
| [08-regularization.md](08-regularization.md) | Inverted dropout, border-corrected `DropBlock2D`, `DropPath`, L1/L2 weight decay, MixUp/CutMix, early stopping |
| [09-pytorch-fundamentals.md](09-pytorch-fundamentals.md) | Tensor strides/views/`contiguous()`, autograd `_version` & `inference_mode()`, `DataLoader` throughput, `torch.compile`, DDP |
| [10-transfer-learning.md](10-transfer-learning.md) | Linear probing vs. full fine-tuning, discriminative LR, LoRA intuition, covariate/label/concept shift, SimCLR vs. MAE SSL |

---

## Companion Study Aids & Cross-Module Links

- **Module Study Aids:** [_cheatsheet.md](_cheatsheet.md) · [_comparison.md](_comparison.md) · [_interview-questions.md](_interview-questions.md)
- **Next in `ml/`:**
  - [06 — Architectures](../06-architectures/README.md) (RNN/LSTM/GRU, Attention, Transformers, CNNs, GNNs)
  - [07 — Domains](../07-domains/README.md) (NLP, Computer Vision, Time Series)
  - [08 — Generative](../08-generative/README.md) (Autoencoders/VAEs, GANs, Diffusion, Flows)
  - [10 — Systems and Scale](../10-systems-and-scale/README.md) (Quantization, Pruning, Distributed Training)
- **Modern LLM Deep-Dives (`ai-engineering/`):**
  - [Transformer Block Internals](../../ai-engineering/08-transformer-and-nlp-foundations/04-transformer-block-internals.md)
  - [Scaling Laws & Training Stability](../../ai-engineering/10-pretraining-alignment-and-reasoning/02-scaling-laws-and-training-stability.md)
  - [LoRA, QLoRA, and PEFT Mechanics](../../ai-engineering/11-fine-tuning-and-adaptation/03-lora-qlora-and-peft-mechanics.md)
  - [Inference Serving & AI Infra](../../ai-engineering/12-inference-serving-and-ai-infra/README.md)

---

## Recommended Reading Path

1. Start with gradient flow and nonlinearities: [01-backpropagation.md](01-backpropagation.md) $\to$ [02-activation-functions.md](02-activation-functions.md) $\to$ [03-weight-initialization.md](03-weight-initialization.md).
2. Add architectural highways and training objectives: [04-hidden-layers-and-skip-connections.md](04-hidden-layers-and-skip-connections.md) $\to$ [05-loss-functions.md](05-loss-functions.md) $\to$ [06-optimisers.md](06-optimisers.md).
3. Stabilize, regularize, and scale in PyTorch: [07-normalization.md](07-normalization.md) $\to$ [08-regularization.md](08-regularization.md) $\to$ [09-pytorch-fundamentals.md](09-pytorch-fundamentals.md) $\to$ [10-transfer-learning.md](10-transfer-learning.md).
