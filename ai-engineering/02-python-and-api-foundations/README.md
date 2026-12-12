---
module: "02 — Python and API Foundations"
topic: "Python and API Foundations"
subtopic: "Module overview"
prerequisites: ["../01-how-llms-work-primer/README.md"]
difficulty: "intermediate"
tags: ["module-overview", "python", "async", "llm-api", "structured-outputs"]
status: "unread"
---
# 02 - Python and API Foundations

This module gives you the engineering base that every later AI system depends on. It covers the Python patterns that make LLM code correct under streaming and retries, the async concurrency and resilience controls that keep batch jobs fast without overloading a provider, the parameters an LLM API actually applies at each decoding step, and the mechanisms for getting typed output from a model. The lessons use the same running theme: a model call is a network request whose output is a probability distribution, and your code is responsible for the boundaries around it.

Work through the lessons in order. Each one assumes the previous one. The Python patterns lesson supplies the generator, decorator, and Pydantic tools that the async lesson uses. The API mechanics lesson explains the sampling behavior that the structured output lesson constrains.

| Lesson | What it covers | Difficulty |
|---|---|---|
| [01 - Python Patterns for AI](01-python-patterns-for-ai.md) | Generators for streaming, decorators for timing and retries, dataclasses, Pydantic v2 validation at the model boundary | intermediate |
| [02 - Async Concurrency and Resilience](02-async-concurrency-and-resilience.md) | `asyncio.gather`, semaphores, token-bucket rate limiting, timeouts, pooling, jittered retries, checkpointing, throughput math | intermediate |
| [03 - LLM API Mechanics and Parameters](03-llm-api-mechanics-and-parameters.md) | Softmax with temperature and top-p worked numerically, stop reasons, logprobs, SSE streaming, stateless conversation | intermediate |
| [04 - Structured Outputs and Constrained Decoding](04-structured-outputs-and-constrained-decoding.md) | Prompt-and-retry, native JSON Schema, forced tool calls, FSM-based token masking, and its failure modes | intermediate |

**Prerequisites:** [00 - Overview](../00-overview/README.md), [01 - How LLMs Work Primer](../01-how-llms-work-primer/README.md), and working Python with functions, classes, and exceptions. Familiarity with `async` syntax helps but is not required; lesson 02 introduces it.

**Libraries used:** the standard library, `pydantic` (v2), `httpx`, `tenacity`, and the official provider SDK you choose. Install the versions your project pins; the examples avoid version-specific features where possible (Python 3.9+ compatible).

**Previous module:** [01 - How LLMs Work Primer](../01-how-llms-work-primer/README.md).

**Next module:** [03 - Prompt and Context Engineering](../03-prompt-and-context-engineering/README.md), which uses these API controls to design prompts and manage the context window.
