---
module: "11 — Fine-Tuning & Adaptation"
topic: "Fine-Tuning & Adaptation"
subtopic: "Module overview"
prerequisites: ["../10-pretraining-alignment-and-reasoning/README.md"]
difficulty: "advanced"
tags: [fine-tuning, lora, qlora, dpo, kto, orpo, grpo, distillation, merging, evaluation]
status: unread
---
# Module 11: Fine-Tuning & Adaptation

Most teams should not fine-tune, and the ones who should need to do it carefully. This module covers the decision, the data, the parameter-efficient mechanics, preference and RL tuning on your own tasks, distillation and merging, and the evaluation and serving work that decides whether a tuned model is worth owning.

## What you'll learn

- When fine-tuning beats prompting, RAG or distillation, and the cost breakeven.
- How to build, filter, decontaminate and synthesize a small high-quality SFT dataset.
- LoRA, QLoRA, DoRA, Liger-Kernel, sequence packing, and MoE LoRA: the math, memory arithmetic and TRL/PEFT workflows.
- Running DPO, KTO, ORPO and GRPO on your own data, and the dashboards that catch failures.
- Logit and output distillation, and merging with TIES, DARE and SLERP.
- Baselines, regression and safety gates, multi-LoRA serving, versioning and rollback.

## Lessons

| Lesson | What it covers | Difficulty |
|---|---|---|
| [01 When to fine-tune: a decision framework](01-when-to-fine-tune-decision-framework.md) | RAG vs fine-tune vs distill, RAFT, TCO breakeven | Intermediate |
| [02 Data engineering and synthetic data](02-fine-tuning-data-engineering-and-synthetic-data.md) | Chat templates, Self-Instruct, rejection sampling, decontamination, PII, DP-SGD | Intermediate |
| [03 LoRA, QLoRA and PEFT mechanics](03-lora-qlora-and-peft-mechanics.md) | Low-rank updates, rsLoRA, DoRA, memory table, NF4, Liger, packing, MoE LoRA | Advanced |
| [04 Applied preference and RL fine-tuning](04-applied-preference-and-rl-fine-tuning.md) | On-policy pairs, DPO, KTO, ORPO, GRPO in TRL, forgetting | Advanced |
| [05 Distillation and model merging](05-knowledge-distillation-and-model-merging.md) | T-squared KL loss, SLERP, task arithmetic, TIES, DARE, MergeKit | Advanced |
| [06 Evaluating and serving fine-tuned models](06-evaluating-and-serving-fine-tuned-models.md) | Baselines, release gates, multi-LoRA, versioning, rollback | Advanced |

## Prerequisites, labs and what comes next

- Prerequisite: [Pretraining, alignment and reasoning](../10-pretraining-alignment-and-reasoning/README.md), especially SFT and preference tuning.
- Hands-on lab: [Lab 03: LoRA from scratch in pure PyTorch](../labs/03_lora_from_scratch.py) (pairs with Lesson 03).
- Next: [Inference serving and AI infrastructure](../12-inference-serving-and-ai-infra/README.md) for quantization and serving engines, then [Evaluation and error analysis](../14-evaluation-and-error-analysis/README.md).
