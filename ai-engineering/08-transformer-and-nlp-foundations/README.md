---
module: "08 — Transformer & NLP Foundations"
topic: "Transformer and NLP Foundations"
subtopic: "Module overview"
prerequisites: ["../07-agents-and-agentic-systems/README.md", "../01-how-llms-work-primer/README.md"]
difficulty: "intermediate"
tags: ["module-overview", "transformers", "tokenization", "self-attention", "rope"]
status: "unread"
---
# Module 08: Transformer and NLP Foundations

> **Curriculum Transition — Applied SWE On-Ramp (`00`–`07`) $\to$ Deep Internals (`08`–`18`):** Modules `02`–`07` focused on building production applications *around* model APIs (clients, prompts, RAG, tools, and agents). Starting here in Module `08`, we open the black box and derive the mechanics, tensor shapes, memory math, and architectural trade-offs *inside* the models themselves. (If you want a high-level chronological warm-up before the equations, read [01 — How LLMs Work Primer](../01-how-llms-work-primer/README.md) first.)

Every modern LLM is a stack of the same few ideas: text becomes tokens, tokens become vectors, attention mixes the vectors, and a feed-forward layer processes them. This module builds that stack from the bottom, starting with how classical NLP represented text and why it hit a ceiling, then moving through tokenization, self-attention, the full Transformer block and positional encodings.

The goal is not to memorise the architecture diagram. It is to be able to derive the numbers an interviewer asks about: why attention divides by the square root of the key dimension, how many parameters a Llama-7B layer holds, why RoPE breaks past its training length, and what a tokenizer does to your bill.

## What you'll learn

- How bag-of-words, TF-IDF and word embeddings represent text, and where static vectors fail.
- How BPE, WordPiece, Unigram and SentencePiece build vocabularies, and the production consequences of tokenization.
- Scaled dot-product attention, masking, multi-head attention and its shape and memory costs.
- What lives inside a Transformer block: normalisation, residuals, SwiGLU, and where the parameters go.
- How position is injected (sinusoidal, learned, RoPE, ALiBi) and how context windows are extended.

## Lessons

| Lesson | Covers | Difficulty |
|---|---|---|
| [Text representations and classical NLP](01-text-representations-and-classical-nlp.md) | BoW, TF-IDF, word2vec, GloVe, the polysemy ceiling | beginner |
| [Tokenization deep dive](02-tokenization-deep-dive.md) | BPE trace, WordPiece, Unigram, SentencePiece, token tax | intermediate |
| [Self-attention and multi-head attention](03-self-attention-and-multi-head-attention.md) | Scaling derivation, masks, cross-attention, MHA shapes | intermediate |
| [Transformer block internals](04-transformer-block-internals.md) | Pre-norm, RMSNorm, SwiGLU, parameter counting | intermediate |
| [Positional encodings and context extension](05-positional-encodings-and-context-extension.md) | RoPE proof, ALiBi, PI, NTK, YaRN, attention sinks | advanced |

Hands-on companions: [BPE tokenizer lab](../labs/01_bpe_tokenizer.py) and [attention, RoPE, GQA lab](../labs/02_attention_rope_gqa_kv_bert_gpt.py).

## Prerequisites and next

Comfortable Python and basic linear algebra are enough.
- **Previous module:** [07 — Agents and Agentic Systems](../07-agents-and-agentic-systems/README.md) (finishing the Applied SWE On-Ramp). For a visual intuition warm-up on training and scaling, also see [01 — How LLMs Work Primer](../01-how-llms-work-primer/README.md); if the API layer is new, start with [Python patterns for AI](../02-python-and-api-foundations/01-python-patterns-for-ai.md).
- **Next module:** [09 — Model Architectures and Families](../09-model-architectures-and-families/README.md), where these blocks are assembled into encoder, decoder, MoE, and state-space models.
