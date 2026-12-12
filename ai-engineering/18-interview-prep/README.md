---
module: "18 — Interview Prep"
topic: "Interview Prep"
subtopic: "Module overview"
prerequisites: ["../17-ai-system-design-cases/README.md"]
difficulty: "advanced"
tags: ["module-overview", "interview-prep", "question-bank", "tradeoffs", "coding-patterns", "behavioral"]
status: "unread"
---
# 18. Interview Prep

Interviews for AI engineering roles test three things at once: whether you understand the mechanisms, whether you have shipped something that broke and got fixed, and whether you can make a decision under constraints and defend it. This final module turns the entire handbook (`00`–`17` plus the seven runnable labs) into interview execution material: a module-indexed question bank, a 15-decision comparison matrix, 10 runnable live-coding patterns, a Senior/Staff STAR+L storytelling playbook, and a last-week checklist synced to our system design math.

Use this module after working through the lessons it points to, not before. A question bank is a diagnostic mirror, not a substitute for first principles: whenever a crisp answer below feels shaky, click the linked canonical lesson and rebuild the mental model.

## What you will learn

- How to answer 135+ questions spanning Foundations, Applied SWE (`02`–`07`), Deep Internals & Serving (`08`–`12`), Production Ops & Safety (`13`–`16`), and System Cases (`17`) in two to four tight, quantified sentences.
- How to state trade-offs out loud across 15 recurring "X vs. Y" comparisons (architectures, attention variants, vector indexes, LoRA/DPO/GRPO, serving engines, P/D disaggregation, voice transports, and eval metrics).
- How to type 10 bug-free Python/PyTorch patterns cold under screen pressure: BPE `train/encode/decode`, RoPE + GQA + causal KV cache, sampling + KV math, hybrid BM25+cosine+RRF, LoRA merge, async RPM/TPM token bucket + jitter retry, SSE stream + tool-delta parser, idempotent `LoopGuard` agent, retrieval/calibration metrics, and speculative verification.
- How to frame 8 Senior/Staff STAR+L stories covering disagreements, production postmortems, project kills, and cross-team eval governance.
- How to run a calm T-7 days to T-1 hour taper anchored on the exact 45-minute system design clock and the 25 core numbers.

## Lessons

| Lesson | What it covers | Difficulty |
|---|---|---|
| [01-master-interview-question-bank.md](01-master-interview-question-bank.md) | 135+ questions across Modules `00`–`17`, each with a quantified model answer and canonical lesson link | intermediate to advanced |
| [02-tradeoffs-and-comparisons-matrix.md](02-tradeoffs-and-comparisons-matrix.md) | 15 structured trade-off tables comparing 3–4 options per design decision | intermediate to advanced |
| [03-coding-interview-patterns.md](03-coding-interview-patterns.md) | 10 complete, runnable Python/PyTorch live-coding patterns synced to `../labs/` | intermediate to advanced |
| [04-behavioral-and-project-storytelling.md](04-behavioral-and-project-storytelling.md) | Senior/Staff STAR+L framework, 8 reusable stories (incidents, kills, tradeoffs), and defense matrix | intermediate to advanced |
| [05-pre-interview-checklist.md](05-pre-interview-checklist.md) | T-7d/24h/1h battle plan, 25 back-of-the-envelope numbers, 45-min whiteboard pacing, red-flag self-audit | beginner |
| [06-hiring-manager-round-and-resume-defense.md](06-hiring-manager-round-and-resume-defense.md) | The deep-dive ladder, honest ownership verbs, numbers that survive cross-examination | intermediate |
| [07-senior-ai-engineer-coverage-map.md](07-senior-ai-engineer-coverage-map.md) | What senior AI engineer postings ask for, mapped to handbook files, plus an 11-week plan and remaining gaps | intermediate |

## Suggested order

Read `02` and `01` first to spot weak modules fast. Code through `03` with all seven scripts in [../labs/README.md](../labs/README.md) passing `pytest`, since interview coding rounds grade boundary bugs (`past_kv` with `S > 1`, `idempotency_key=None`, SSE splits) ruthlessly. Customize 3–4 personal stories using `04`, then taper with `05` and [../CHEATSHEET.md](../CHEATSHEET.md).

## Prerequisites and next steps

- Most load-bearing modules to revisit on any weak flag: [../01-how-llms-work-primer/README.md](../01-how-llms-work-primer/README.md), [../05-rag-systems/README.md](../05-rag-systems/README.md), [../07-agents-and-agentic-systems/README.md](../07-agents-and-agentic-systems/README.md), [../08-transformer-and-nlp-foundations/README.md](../08-transformer-and-nlp-foundations/README.md), [../12-inference-serving-and-ai-infra/README.md](../12-inference-serving-and-ai-infra/README.md), [../14-evaluation-and-error-analysis/README.md](../14-evaluation-and-error-analysis/README.md), and [../17-ai-system-design-cases/README.md](../17-ai-system-design-cases/README.md).
- This is the final module (`18`) of the curriculum. Further classical ML and math depth lives in [../../ml/README.md](../../ml/README.md).
