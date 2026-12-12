---
module: "13 — AI Architecture & LLMOps"
topic: "AI Architecture and LLMOps"
subtopic: "Module overview"
prerequisites: ["../05-rag-systems/README.md", "../12-inference-serving-and-ai-infra/README.md"]
difficulty: "advanced"
tags: [gateway, caching, cost, latency, release-engineering, observability, llmops, module-index]
status: unread
---
# Module 13: AI Architecture and LLMOps

A model call is the cheapest part of an AI product to write and the most expensive part to run. Once real users arrive, the questions change: which requests go through which model, what happens when a provider slows down, how much a conversation costs, how a prompt change reaches production without breaking it, and how an engineer finds the one bad step in a twelve-step trace at two in the morning. This module covers the operating layer around a model call, the code and practice that keep an LLM feature cheap, fast, observable and safe to change.

## Lessons

| # | Lesson | You will learn |
|---|---|---|
| 01 | [AI application architecture and gateway](01-ai-application-architecture-and-gateway.md) | Virtual keys, token buckets for RPM and TPM, circuit breakers, reserve-then-settle budgets |
| 02 | [Caching strategies for LLMs](02-caching-strategies-for-llms.md) | Exact and semantic caches, provider prefix caching, single-flight, when each one is wrong |
| 03 | [Cost modeling, model routing and cascades](03-cost-modeling-model-routing-and-cascades.md) | Unit cost, router and cascade expected cost, when a cheaper model is the wrong choice |
| 04 | [Latency engineering and AI UX](04-latency-engineering-and-ai-ux.md) | TTFT and TPOT, streaming with cancellation, parallel tools, hedged requests |
| 05 | [CI/CD, rollouts and prompt lifecycle](05-cicd-rollouts-and-prompt-lifecycle.md) | Immutable prompt versions by content hash, offline gates, shadow, canary, sticky bucketing, rollback |
| 06 | [Observability, tracing and incident response](06-observability-tracing-and-incident-response.md) | OpenTelemetry GenAI spans, PII redaction before export, tail sampling, incident playbooks |
| 07 | [Full-stack AI app: streaming API and React UI](07-full-stack-ai-app-streaming-and-react-ui.md) | SSE event protocol, FastAPI streaming, Next.js BFF, React chat hook, end-to-end cancellation, safe rendering |

## How to read this module

Read 01 first, because it defines the gateway that the other lessons assume. Lessons 02 to 04 are the three levers on cost and speed, and each one is a trade-off with a failure mode, so read them together. Lesson 05 is the discipline that lets you change any of them safely. Lesson 06 is what tells you that something has gone wrong, and what to do next.

## Prerequisites, Lab & Where to Next

- **Prerequisites:** [RAG systems](../05-rag-systems/README.md) for the retrieval pipeline that often sits behind these components, and [Module 12: Inference Serving and AI Infrastructure](../12-inference-serving-and-ai-infra/README.md) for how a model is served. Familiarity with rate limits, HTTP streaming, and basic statistics is assumed.
- **Hands-on lab:** [Lab 07: Async Rate Limiting, SSE Parsing & KV/Roofline Simulator](../labs/07_async_rate_limit_and_kv_sim.py) (implements leak-free async RPM/TPM reserve-settle buckets and chunk-safe SSE frame reassembly/resume).
- **Previous module:** [Module 12: Inference Serving and AI Infrastructure](../12-inference-serving-and-ai-infra/README.md).
- **Next module:** [Module 14: Evaluation and Error Analysis](../14-evaluation-and-error-analysis/README.md).
- **Related downstream modules:** Security controls at the gateway -> [Module 15: Safety, Security and Governance](../15-safety-security-and-governance/README.md); end-to-end design practice -> [Module 17: AI System Design Cases](../17-ai-system-design-cases/README.md).
