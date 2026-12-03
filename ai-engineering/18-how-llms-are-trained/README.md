---
module: "AI Engineering"
topic: "How LLMs Are Trained"
subtopic: "Module overview"
prerequisites: ["../02-transformer-and-nlp-foundations/04-transformer-block-internals.md"]
difficulty: "intermediate"
tags: [llm-training, history, pretraining, rlhf, dpo, grpo]
status: unread
---
# How LLMs Are Trained

A language model is still trained to predict the next token. Almost everything that changed between a 2003 neural net and a 2026 reasoning model is what text you predict, how you score a finished answer, and which extra stage you run after the base model exists. This module is the chronology. [Module 04](../04-pretraining-alignment-and-reasoning/README.md) is the same pipeline with the equations written out for a modern run.

Read this module when a new technical report lands and you need to know which stage it actually changed. A paper that says "we scaled" is still pretraining. A paper that says "we dropped the reward model" is still preference tuning. A paper that says "the grader is a unit test" is reasoning RL.

## What you'll learn

- Why n-grams, word vectors, and masked BERT were each a real training advance, and which of them can generate text.
- Why GPT-3 made the pretrained base model the product, and why Chinchilla then changed the token budget.
- Why instruction tuning and RLHF were required before a base model would behave like an assistant.
- Why 2023–2024 replaced a lot of PPO with DPO, and replaced "more tokens" with "cleaner tokens."
- Why verifiable rewards and group-relative policy gradients became the public reasoning recipe.
- The ordered stack a frontier run uses now, and how to file the next paper into that stack.
- How the block itself changed: the 2017 Transformer, the LLaMA-style dense decoder, then GQA, MoE, and hybrids.
- Where that stack is still weak, what people already do about each weakness, and which alternatives are the live research problems.

## Lessons

| Lesson | What it covers | Difficulty |
|---|---|---|
| [01 Before GPT-3](01-from-ngrams-to-the-first-pretrained-transformers.md) | N-grams, NNLM, word2vec, ELMo, GPT, BERT, GPT-2, T5 | Intermediate |
| [02 The base-model recipe](02-gpt3-scaling-laws-and-the-base-model.md) | Few-shot GPT-3, Kaplan, Chinchilla, overtraining | Advanced |
| [03 Assistants](03-instruction-tuning-and-rlhf.md) | FLAN, InstructGPT's three stages, the KL penalty | Advanced |
| [04 Open post-training](04-open-recipes-dpo-and-data-quality.md) | LLaMA, synthetic SFT, DPO, FineWeb, annealing | Advanced |
| [05 Reasoning](05-reasoning-rl-and-distillation.md) | o1, R1, GRPO, verifiable rewards, distillation | Advanced |
| [06 The stack through 2026](06-the-training-stack-through-2026.md) | Ordered stages, what is settled, how to read a new report | Intermediate |
| [07 The 2017 block](07-from-the-2017-transformer-to-the-first-blocks.md) | Post-norm, absolute positions, ReLU FFN, GPT versus BERT | Intermediate |
| [08 The dense decoder](08-the-modern-dense-decoder.md) | RMSNorm, SwiGLU, RoPE, the LLaMA block | Advanced |
| [09 Cache, experts, hybrids](09-attention-moe-and-hybrid-blocks.md) | MQA, GQA, MLA, sliding windows, MoE, Mamba | Advanced |
| [10 Open fronts](10-where-performance-can-still-improve.md) | Existing fix versus the alternatives, for data, cache, preferences, reasoning, facts, and cost | Advanced |

## Prerequisites and next

- Prerequisite: [Transformer block internals](../02-transformer-and-nlp-foundations/04-transformer-block-internals.md). You need to know a decoder predicts the next token. You do not need to have run a pretraining job.
- Equations for the modern data pipeline, SFT loss masking, DPO, and GRPO: [module 04](../04-pretraining-alignment-and-reasoning/README.md).
- Doing this on your own data with LoRA: [module 10](../10-fine-tuning-and-adaptation/README.md).
- The block those runs use, from 2017 through GQA and MoE: lessons [07](07-from-the-2017-transformer-to-the-first-blocks.md) through [09](09-attention-moe-and-hybrid-blocks.md). The equations live in [module 03](../03-model-architectures-and-families/README.md).
