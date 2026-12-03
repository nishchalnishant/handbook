---
module: "AI Engineering"
topic: "Evaluation and Error Analysis"
subtopic: "Module overview"
prerequisites: ["../07-rag-systems/README.md", "../12-ai-architecture-and-llmops/README.md"]
difficulty: "advanced"
tags: [evaluation, error-analysis, llm-as-a-judge, calibration, benchmarks, experimentation, module-index]
status: unread
---
# Module 13: Evaluation and Error Analysis

An LLM feature that has no evaluation is a feature whose quality you are guessing. The guess is usually optimistic, because the cases you tested were the ones you imagined, and the score moved in the direction you wanted. This module teaches the practice that replaces the guess with a measurement: writing evaluations before the feature, building datasets that represent real traffic, reading failures until they have names, scoring with judges you have checked against humans, reading public benchmarks correctly, and running experiments on real users without fooling yourself.

## Lessons

| # | Lesson | You will learn |
|---|---|---|
| 01 | [Eval-driven development](01-eval-driven-development.md) | The EDD loop, assertion to reference metric to judge to human, sample size for comparisons |
| 02 | [Eval datasets and error analysis](02-eval-datasets-and-error-analysis.md) | Sourcing cases, dimensional coverage, split design, open and axial coding of failures |
| 03 | [LLM as a judge and calibration](03-llm-as-a-judge-and-calibration.md) | Judge formats, rubrics, TPR and TNR, Cohen's kappa, prevalence correction, judge biases |
| 04 | [Eval frameworks and agent benchmarks](04-eval-frameworks-and-agent-benchmarks.md) | RAGAS, DeepEval, Promptfoo, Inspect AI, SWE-bench, τ-bench, BFCL, Terminal-Bench, pass@k versus pass^k |
| 05 | [Online evaluation and experimentation](05-online-evaluation-and-experimentation.md) | Sizing tests, hash-based assignment, SRM checks, paired bootstrap, interleaving, peeking |

## How to read this module

Read 01 first, since it sets out the loop and the tiers of checks that the other lessons fill in. Lessons 02 and 03 are the core of offline evaluation: the data you measure on, and the instrument that measures it. Lesson 04 is the tooling and the benchmark literacy that go with them. Lesson 05 takes the same discipline into production traffic, where the statistics are less forgiving.

## Prerequisites

[RAG systems](../07-rag-systems/README.md), particularly the lesson on evaluating and debugging RAG, since many of the examples are retrieval-grounded. [Architecture and LLMOps](../12-ai-architecture-and-llmops/README.md) for the rollout and tracing context that online evaluation depends on. Basic probability and comfort reading a confidence interval.

## Hands-on

[labs/06_eval_harness.py](../labs/06_eval_harness.py) builds a small offline harness with assertions, a gate and run summaries, and its tests live in the labs folder.

## Where to next

Safety and governance evaluations, including red-teaming: [module 14, safety, security and governance](../14-safety-security-and-governance/README.md). Production operations and incident response: [module 12, AI architecture and LLMOps](../12-ai-architecture-and-llmops/README.md). Applying these practices to whole system designs: [module 16, AI system design cases](../16-ai-system-design-cases/README.md).
