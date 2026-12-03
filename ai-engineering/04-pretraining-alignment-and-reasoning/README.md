---
module: "AI Engineering"
topic: "Pretraining, Alignment and Reasoning"
subtopic: "Module overview"
prerequisites: ["../02-transformer-and-nlp-foundations/04-transformer-block-internals.md"]
difficulty: "intermediate"
tags: [pretraining, scaling-laws, sft, rlhf, dpo, grpo, reasoning]
status: unread
---
# Pretraining, Alignment and Reasoning

How a pile of text becomes an assistant, and then a reasoner. This module follows the lifecycle of a frontier model: pretrain on trillions of tokens, teach it to follow instructions, align it to preferences, and finally train it to think before answering. You rarely pretrain a model yourself, but every behaviour you debug in production (refusals, verbosity, sycophancy, long thinking traces) traces back to one of these stages.

## What you'll learn

- How pretraining data is extracted, filtered, deduplicated, decontaminated and mixed.
- What scaling laws predict, why teams overtrain small models, and how runs stay stable.
- How supervised fine-tuning and chat templates shape behaviour, including loss masking.
- The mathematics of RLHF, DPO and their descendants, and how reward hacking shows up.
- How GRPO and verifiable rewards produce reasoning models, and when test-time compute pays off.

## Lessons

| Lesson | What it covers | Difficulty |
|---|---|---|
| [01 Pretraining pipeline and data](01-pretraining-pipeline-and-data.md) | Filtering, MinHash dedup, decontamination, mixtures, annealing | Intermediate |
| [02 Scaling laws and training stability](02-scaling-laws-and-training-stability.md) | C=6ND, Chinchilla, overtraining, AdamW, loss spikes | Advanced |
| [03 SFT and instruction tuning](03-sft-and-instruction-tuning.md) | Chat templates, loss masking, LIMA, tool-call formatting | Intermediate |
| [04 Preference tuning: RLHF, DPO and variants](04-preference-tuning-rlhf-dpo-and-variants.md) | Bradley-Terry, PPO, DPO derivation, IPO, KTO, ORPO, SimPO | Advanced |
| [05 Reasoning models and test-time compute](05-reasoning-models-and-test-time-compute.md) | RLVR, GRPO, PRM vs ORM, best-of-N, budget forcing | Advanced |

## Prerequisites and next

- Prerequisite: [Transformer block internals](../02-transformer-and-nlp-foundations/04-transformer-block-internals.md).
- History of how each stage appeared, and where a new report fits: [How LLMs are trained](../18-how-llms-are-trained/README.md).
- Next: [Fine-tuning and adaptation](../10-fine-tuning-and-adaptation/README.md) to apply these ideas with LoRA, TRL and your own data.
- Also relevant: [Inference serving and AI infra](../11-inference-serving-and-ai-infra/01-inference-physics-prefill-decode-and-roofline.md) for what long reasoning traces cost to serve.
