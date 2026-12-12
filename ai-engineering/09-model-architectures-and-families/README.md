---
module: "09 — Model Architectures & Families"
topic: "Model Architectures and Families"
subtopic: "Module overview"
prerequisites: ["../08-transformer-and-nlp-foundations/README.md"]
difficulty: "intermediate"
tags: [module-overview, architectures, bert, gpt, t5, kv-cache, moe, mamba]
status: unread
---
# Module 09: Model Architectures and Families

The Transformer is one block; the industry ships a zoo built from it. This module explains why encoders, decoders and encoder-decoders exist, how memory-efficient attention and the KV cache set serving cost, why mixture-of-experts decouples quality from compute, what state space models offer as an alternative, and how to pick among them for a real task.

## What you'll learn

- Why BERT, GPT and T5 differ in objective, masking and use, and which tasks each fits.
- How to compute KV cache size and cut it with GQA, MQA, MLA and FlashAttention.
- How MoE routing, load balancing and expert parallelism work, and why total versus active parameters matters.
- How linear attention, SSMs, Mamba and hybrids trade recall for constant memory.
- How to select and route among model families using cost, latency and quality evidence.

## Lessons

| Lesson | Covers | Difficulty |
|---|---|---|
| [BERT vs GPT vs T5](01-bert-vs-gpt-vs-t5-architectures.md) | Encoder, decoder and enc-dec families, MLM, span corruption, bi- vs cross-encoders | Intermediate |
| [Memory-efficient attention and KV cache](02-memory-efficient-attention-and-kv-cache.md) | KV cache math, GQA/MQA/MLA, FlashAttention, flash-decoding | Advanced |
| [Mixture of experts](03-mixture-of-experts.md) | Routing, load-balancing loss, capacity, DeepSeek-style experts, expert parallelism | Advanced |
| [SSMs, Mamba and hybrids](04-ssm-mamba-and-hybrid-architectures.md) | Linear attention, S4, selective scan, Mamba-2, Jamba-style hybrids | Advanced |
| [Choosing the right architecture](05-choosing-the-right-architecture.md) | Decision matrix, routing, eight worked scenarios | Intermediate |

## Prerequisites and next

- **Previous module:** Finish [08 — Transformer and NLP Foundations](../08-transformer-and-nlp-foundations/README.md) first, especially [Transformer block internals](../08-transformer-and-nlp-foundations/04-transformer-block-internals.md) (for the 2017 $\to$ GPT-2 $\to$ modern dense decoder block evolution) and [Positional encodings and context extension](../08-transformer-and-nlp-foundations/05-positional-encodings-and-context-extension.md).
- **Next module:** Continue to [10 — Pretraining, Alignment and Reasoning](../10-pretraining-alignment-and-reasoning/README.md) to see how data, scaling laws, SFT, RLHF/DPO, and GRPO turn these architectures into aligned reasoners. (For the beginner conceptual warm-up, see [01 — How LLMs Work Primer](../01-how-llms-work-primer/README.md).)
