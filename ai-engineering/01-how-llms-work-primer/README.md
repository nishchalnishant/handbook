---
module: "01 — How LLMs Work Primer"
topic: "How LLMs Work: Visual & Chronological Intuition Primer"
subtopic: "Module overview"
prerequisites: ["../00-overview/README.md"]
difficulty: "beginner"
tags: ["module-overview", "llm-primer", "scaling-laws", "rlhf", "dpo", "grpo", "training-stack"]
status: "unread"
---
# 01 — How LLMs Work Primer

Before writing production LLM clients, RAG pipelines, or agents, you need an accurate mental model of what an LLM actually *is* under the hood—and why a base model, a chat assistant, and a reasoning model behave so differently even though they share the same underlying next-token engine.

This four-lesson chronological primer builds that intuition without drowning you in matrix calculus or policy-gradient derivations. It traces how language modeling evolved from fixed n-gram tables to pretrained Transformers (`01`), why GPT-3 and Chinchilla changed scaling and modern labs deliberately overtrain smaller models (`02`), how SFT, RLHF, DPO, and cleaner data turned document-completers into helpful assistants (`03`), and how verifiable rewards (GRPO) plus the unified 6-stage training stack let you decode any new model release in minutes (`04`).

Read these four lessons sequentially before diving into API engineering. When you are ready for the full equations, tensor shapes, and from-scratch PyTorch labs, jump forward to [08 — Transformer & NLP Foundations](../08-transformer-and-nlp-foundations/README.md), [09 — Model Architectures & Families](../09-model-architectures-and-families/README.md), and [10 — Pretraining, Alignment & Reasoning](../10-pretraining-alignment-and-reasoning/README.md).

| Lesson | What it covers | Difficulty |
|---|---|---|
| [01 — From N-grams to the First Pretrained Transformers](01-from-ngrams-to-the-first-pretrained-transformers.md) | N-grams, Bengio NNLM, Word2Vec, ELMo, GPT vs. BERT vs. T5, bidirectional vs. causal masking | beginner |
| [02 — GPT-3, Scaling Laws, and the Base Model](02-gpt3-scaling-laws-and-the-base-model.md) | In-context learning, base completion vs. chat, Kaplan vs. Chinchilla (`20:1`), overtraining small serving models | beginner |
| [03 — Instruction Tuning and RLHF](03-instruction-tuning-and-rlhf.md) | SFT prompt masking, RLHF (reward model + PPO + KL leash), DPO, RLAIF, FineWeb data quality & annealing | beginner |
| [04 — Reasoning Models and the 2026 Training Stack](04-reasoning-models-and-the-2026-training-stack.md) | Verifiable rewards (RLVR), o1/DeepSeek-R1, GRPO, trace distillation, and the 6-row report-filing stack | beginner |

**Prerequisites:** [00 — Overview & Study Roadmap](../00-overview/README.md). No machine learning or calculus background is required.

**Next module:** [02 — Python and API Foundations](../02-python-and-api-foundations/README.md), where you turn this mental model into resilient async clients, sampling controls, and structured-output pipelines.
