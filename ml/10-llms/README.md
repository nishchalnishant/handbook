---
module: "LLMs"
topic: "LLM core pointer"
subtopic: "Where architecture, training, and adaptation live"
prerequisites: ["../05-deep-learning-core/README.md"]
difficulty: "intermediate"
tags: [llm, pointer]
status: "unread"
---
# LLM Core

Architecture, pretraining, tokenization, scaling, adaptation, and benchmark eval for language models live in the AI engineering handbook. This folder used to carry a second copy. The copy drifted, so the lessons below are the ones to study.

| You wanted | Read |
|---|---|
| What a transformer computes, tokenization, embeddings | [Transformer and NLP foundations](../../ai-engineering/02-transformer-and-nlp-foundations/README.md) |
| BERT vs GPT, KV cache, MoE, SSM | [Model architectures](../../ai-engineering/03-model-architectures-and-families/README.md) |
| Pretraining, alignment, reasoning | [Pretraining and alignment](../../ai-engineering/04-pretraining-alignment-and-reasoning/README.md) |
| When to fine-tune, LoRA, DPO, distillation | [Fine-tuning](../../ai-engineering/10-fine-tuning-and-adaptation/README.md) |
| Benchmarks and error analysis | [Evaluation](../../ai-engineering/13-evaluation-and-error-analysis/README.md) |
| How the training recipe evolved, through 2026 | [How LLMs are trained](../../ai-engineering/18-how-llms-are-trained/README.md) |

Classical modeling, metrics, and deep-learning mechanics stay in this `ml/` tree. Start from [math](../01-math-foundations/README.md) or [deep learning core](../05-deep-learning-core/README.md) when the question is not about a language model.
