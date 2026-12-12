---
module: "AI Engineering"
topic: "Prompt and Context Engineering"
subtopic: "Module overview"
prerequisites: ["../02-python-and-api-foundations/README.md"]
difficulty: "intermediate"
tags: ["module-overview", "prompt-engineering", "context-engineering", "dspy", "versioning"]
status: "unread"
---
# Module 03: Prompt and Context Engineering

This module covers how to shape what a model sees and how it is asked to respond. It starts with prompt structure: the parts of a prompt, delimiters that separate instructions from data, and the constraints that make behavior testable. It then covers reasoning patterns such as few-shot selection, chain of thought, self-consistency, decomposition, and reflection, including how reasoning models change the recipe. The context lesson addresses what goes into the window across a long session: token budgets, prefix caching, compaction, clearing stale tool results, and sub-agents. The final two lessons treat prompts as versioned artifacts with regression gates, and then as objects optimized programmatically with DSPy. The unifying idea is that a prompt is a hypothesis about behavior, and every change should be measured against a fixed evaluation set.

Work through the lessons in order. The prompt anatomy lesson defines the vocabulary the rest of the module uses, and the context lesson assumes the budget and caching ideas from the patterns lesson. The versioning lesson turns those artifacts into something a team can ship safely, and the DSPy lesson assumes both the evaluation discipline and the versioning process.

| Lesson | What it covers | Difficulty |
|---|---|---|
| [01 - Prompt Anatomy and Design](01-prompt-anatomy-and-design.md) | Prompt parts and order, XML delimiters, instruction hierarchy, positive versus negative constraints, output contracts | intermediate |
| [02 - Advanced Prompting Patterns](02-advanced-prompting-patterns.md) | Dynamic few-shot selection, chain of thought, self-consistency, least-to-most, prompt chaining, reflection, reasoning models | intermediate |
| [03 - Context Engineering](03-context-engineering.md) | Token budgets, static-first ordering and prefix caching, retrieval selection, compaction, tool-result clearing, context rot, sub-agents | intermediate |
| [04 - Prompt Versioning and Pipelines](04-prompt-versioning-and-pipelines.md) | Templates and variable binding, registries, evaluation sets, CI regression gating, multi-provider portability | intermediate |
| [05 - Programmatic Prompt Optimization and DSPy](05-programmatic-prompt-optimization-dspy.md) | DSPy signatures and modules, BootstrapFewShot, MIPROv2, GEPA, BootstrapFinetune, APE, OPRO, TextGrad, overfitting | advanced |

**Prerequisites:** [02 - Python and API Foundations](../02-python-and-api-foundations/README.md), particularly the sampling parameters, structured outputs, and async batching lessons.

**Libraries used:** the standard library, the official provider SDK you choose, and `dspy` for the final lesson. Pin the DSPy version in your project, since optimizer names and arguments have changed across releases.

**Previous module:** [02 - Python and API Foundations](../02-python-and-api-foundations/README.md).

**Next module:** [04 - Embeddings and Vector Search](../04-embeddings-and-vector-search/README.md), which covers contrastive embeddings, ANN indexing, and hybrid vector engines (leading into [05 - RAG Systems](../05-rag-systems/README.md)).
