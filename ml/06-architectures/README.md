---
module: "06 — Architectures"
topic: "Architectures Overview"
subtopic: "CNNs, RNNs/LSTMs/GRUs, Attention & Transformers Bridge, and GNNs"
prerequisites: ["../05-deep-learning-core/README.md", "../01-math-foundations/README.md"]
difficulty: "intermediate"
tags: ["architectures", "cnn", "resnet", "rnn", "lstm", "attention", "transformers", "gnn"]
status: "unread"
---
# Module 06: Model Architectures

While [05 — Deep Learning Core](../05-deep-learning-core/README.md) covers the universal mechanics of *how* neural networks learn (backpropagation, activations, normalization, optimizers, and regularization), this module focuses on **architectural shape and inductive bias**: how spatial grids, temporal sequences, global token sets, and irregular graphs dictate the connectivity of a network.

Every architecture here is a response to a concrete structural bottleneck—parameter explosion on raw pixels, vanishing products across time, fixed-context compression in seq2seq decoding, or non-Euclidean node neighborhoods—followed by the numerical traces and PyTorch invariants needed in production.

## Lessons

| Lesson | Core Focus | Difficulty |
|---|---|---|
| [01 — CNNs and Residual Networks](01-cnn-and-resnet.md) | Spatial equivariance vs. pooling invariance, receptive field & parameter traces, $1\times 1$ bottlenecks, depthwise-separable & ConvNeXt blocks, ResNet identity skips | intermediate |
| [02 — RNN, LSTM, and GRU](02-rnn-lstm-gru.md) | BPTT gradient products, LSTM additive cell highway & 4-gate parameter count, GRU reduction, teacher forcing vs. exposure bias, `pack_padded_sequence`, SSM bridge | intermediate |
| [03 — Attention and Transformers Bridge](03-attention-and-transformers-bridge.md) | Bahdanau vs. QKV scaled dot-product proof & numeric trace, causal/padding masks (`nn.MultiheadAttention` trap), `sdpa_kernel` FlashAttention, Pre-Norm, LLM bridge | intermediate |
| [04 — GNNs and Architecture Selection](04-gnn-and-architecture-selection.md) | Message passing, 4-node GCN & GAT numerical trace, GIN 1-WL expressiveness, over-smoothing, GraphSAGE neighbor sampling, cross-architecture selection matrix | intermediate |

## Related Modules & Cross-Links

- **Generative Architectures (VAE, GAN, Diffusion, Flows):** Covered in [08 — Generative Models](../08-generative/README.md).
- **Deep LLM Internals (RoPE, GQA, SwiGLU, KV-Cache, MoE, Mamba):** Covered in [08 — Transformer & NLP Foundations](../../ai-engineering/08-transformer-and-nlp-foundations/README.md) and [09 — Model Architectures & Families](../../ai-engineering/09-model-architectures-and-families/README.md).
- **Applied Domain Pipelines:** Continue to [07 — Domains](../07-domains/README.md) for NLP, Computer Vision, and Time Series workflows.
