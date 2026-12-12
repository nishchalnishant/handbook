---
module: "10 — Pretraining, Alignment & Reasoning"
topic: "Pretraining, Alignment & Reasoning"
subtopic: "Module overview"
prerequisites:
  - "../08-transformer-and-nlp-foundations/04-transformer-block-internals.md"
  - "../09-model-architectures-and-families/README.md"
difficulty: "intermediate"
tags: [pretraining, scaling-laws, sft, rlhf, dpo, grpo, reasoning, failure-triage]
status: unread
---
# Module 10: Pretraining, Alignment & Reasoning

How a pile of text becomes an assistant, and then a reasoner. This module follows the lifecycle of a frontier model: pretrain on trillions of tokens, teach it to follow instructions, align it to preferences, train it to think before answering, and triage where model performance can still improve. You rarely pretrain a model yourself, but every behaviour you debug in production (refusals, verbosity, sycophancy, long thinking traces) traces back to one of these stages.

## What you'll learn

- How pretraining data is extracted, filtered, deduplicated, decontaminated and mixed.
- What scaling laws predict, why teams overtrain small models, and how runs stay stable.
- How supervised fine-tuning and chat templates shape behaviour, including assistant-only loss masking.
- The mathematics of RLHF, DPO and their descendants, and how reward hacking shows up.
- How GRPO and verifiable rewards produce reasoning models, and when test-time compute pays off.
- How to triage measured model failures across data, KV cache/context, preferences, and verifiers before reaching for open research.

## Lessons

| Lesson | What it covers | Difficulty |
|---|---|---|
| [01 Pretraining pipeline and data](01-pretraining-pipeline-and-data.md) | Filtering, MinHash dedup, decontamination, mixtures, annealing | Intermediate |
| [02 Scaling laws and training stability](02-scaling-laws-and-training-stability.md) | C=6ND, Chinchilla, overtraining, AdamW, WSD, loss spikes | Advanced |
| [03 SFT and instruction tuning](03-sft-and-instruction-tuning.md) | Chat templates, loss masking, LIMA, tool-call formatting | Intermediate |
| [04 Preference tuning: RLHF, DPO and variants](04-preference-tuning-rlhf-dpo-and-variants.md) | Bradley-Terry, PPO, DPO derivation, IPO, KTO, ORPO, SimPO | Advanced |
| [05 Reasoning models and test-time compute](05-reasoning-models-and-test-time-compute.md) | RLVR, GRPO, PRM vs ORM, best-of-N, budget forcing | Advanced |
| [06 Open research fronts and failure triage](06-open-research-fronts-and-failure-triage.md) | Failure triage across data, context, preferences, verifiers & open fronts | Advanced |

## Prerequisites and next

- Previous: [Model architectures and families](../09-model-architectures-and-families/README.md) and [Transformer block internals](../08-transformer-and-nlp-foundations/04-transformer-block-internals.md).
- Primer history of how each stage evolved: [How LLMs work primer](../01-how-llms-work-primer/README.md).
- Next: [Fine-tuning and adaptation](../11-fine-tuning-and-adaptation/README.md) to apply these ideas with LoRA, TRL and your own data.
- Also relevant: [Inference serving and AI infra](../12-inference-serving-and-ai-infra/01-inference-physics-prefill-decode-and-roofline.md) for what long reasoning traces cost to serve.
