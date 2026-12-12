---
module: "AI Engineering"
topic: "Interview Prep"
subtopic: "Senior AI Engineer Coverage Map (Job Requirements to Handbook)"
prerequisites: ["README.md"]
difficulty: "intermediate"
tags: ["interview-prep", "coverage-map", "study-plan", "gap-analysis"]
status: "unread"
---

# Senior AI Engineer Coverage Map

This page maps what senior AI engineer and LLM platform roles asked for in December 2026 postings (product companies and funded AI startups in Bengaluru and remote India) onto the files in this handbook. Use it to decide what to read next, and to see where the handbook is still thin.

How to read it: **Strong** means the handbook already has a dedicated lesson at interview depth. **Thin** means the topic appears but without a lesson you could rely on. **Gap** means nothing usable yet.

## 1. What the postings ask for, and where it lives

| Requirement seen in postings | Coverage | Read first |
|---|---|---|
| Production LLM or agent system you built and run | Strong | [Workflows vs agents](../07-agents-and-agentic-systems/01-workflows-vs-agents-and-orchestration-patterns.md), [agent reliability](../07-agents-and-agentic-systems/07-agent-reliability-debugging-and-hitl.md), [frameworks and durable execution](../07-agents-and-agentic-systems/05-agent-frameworks-and-durable-execution.md) |
| RAG at scale: chunking, hybrid search, reranking, evals | Strong | [RAG module 07](../05-rag-systems/README.md), [RAG case](../17-ai-system-design-cases/02-case-enterprise-acl-rag-assistant.md) |
| LLM evaluation and tracing (LangSmith, DeepEval, Promptfoo) | Strong | [Eval-driven development](../14-evaluation-and-error-analysis/01-eval-driven-development.md), [eval frameworks](../14-evaluation-and-error-analysis/04-eval-frameworks-and-agent-benchmarks.md), [observability](../13-ai-architecture-and-llmops/06-observability-tracing-and-incident-response.md) |
| LLM gateway, failover, rate limits, cost control | Strong | [Gateway](../13-ai-architecture-and-llmops/01-ai-application-architecture-and-gateway.md), [caching](../13-ai-architecture-and-llmops/02-caching-strategies-for-llms.md), [cost and routing](../13-ai-architecture-and-llmops/03-cost-modeling-model-routing-and-cascades.md) |
| Inference depth: KV cache, batching, vLLM, quantisation | Strong | [Inference module 11](../12-inference-serving-and-ai-infra/README.md) |
| Fine-tuning: LoRA, when to fine-tune vs RAG | Strong | [When to fine-tune](../11-fine-tuning-and-adaptation/01-when-to-fine-tune-decision-framework.md), [LoRA and QLoRA](../11-fine-tuning-and-adaptation/03-lora-qlora-and-peft-mechanics.md) |
| Transformer internals | Strong | [Self-attention](../08-transformer-and-nlp-foundations/03-self-attention-and-multi-head-attention.md), [block internals](../08-transformer-and-nlp-foundations/04-transformer-block-internals.md) |
| MCP and tool use | Strong | [MCP](../06-tool-use-and-protocols/03-model-context-protocol-mcp.md), [MCP security](../06-tool-use-and-protocols/04-production-mcp-transports-and-security.md) |
| Guardrails, prompt injection | Strong | [Prompt injection](../15-safety-security-and-governance/01-prompt-injection-and-jailbreaks.md), [guardrails](../15-safety-security-and-governance/04-guardrails-architecture-and-red-teaming.md) |
| Strong Python backend (async, FastAPI) | Strong | [Async and resilience](../02-python-and-api-foundations/02-async-concurrency-and-resilience.md) |
| React or Next.js front end for AI apps | Was a gap; now covered | [Full-stack AI app: streaming API and React UI](../13-ai-architecture-and-llmops/07-full-stack-ai-app-streaming-and-react-ui.md) |
| Hands-on PyTorch training | Strong (classic DL) | [PyTorch fundamentals](../../ml/05-deep-learning-core/09-pytorch-fundamentals.md), [LoRA from scratch lab](../labs/README.md) |
| Classic ML production (feature stores, deployment, drift) | Strong | [Feature store architecture](../../ml/11-production-ml/06-feature-store-architecture.md), [deployment patterns](../../ml/11-production-ml/02-deployment-patterns.md), [MLOps track](../../devops/17_MLOps/README.md) |
| Synthetic tabular data (CTGAN) | Was a gap; now covered | [Synthetic tabular data and CTGAN](../../ml/08-generative/06-synthetic-tabular-data-ctgan.md) |
| Distributed systems and SLOs | Strong | [System design templates](../../system-design/07-interview-templates/README.md), [observability and SRE](../../devops/15_Observability_and_SRE/README.md) |
| DSA coding rounds | Strong | [DSA roadmap](../../dsa/00-start-here/01-roadmap.md) |
| LLD in code (LRU, rate limiter, parking lot) | Strong | [LRU cache](../../system-design/06-lld/06-problems/02-frequent-problems/13-design-lru-cache.md), [rate limiter](../../system-design/06-lld/06-problems/01-core-problems/02-design-rate-limiter.md), [parking lot](../../system-design/06-lld/06-problems/01-core-problems/01-design-parking-lot.md) |
| Hiring-manager round: defending your own projects | Was a gap; now covered | [Hiring-manager round and resume defense](06-hiring-manager-round-and-resume-defense.md) |

## 2. Eleven-week prep plan, mapped to files

| Week | Focus | Files |
|---|---|---|
| 1 | Resume and "current work" pitch; DSA arrays, hashing, two pointers | [06 HM round](06-hiring-manager-round-and-resume-defense.md), [04 storytelling](04-behavioral-and-project-storytelling.md), [arrays](../../dsa/02-data-structures/01-array.md), [hashing](../../dsa/02-data-structures/02-hashing.md), [two pointers](../../dsa/03-algorithms/02-two-pointers.md) |
| 2 | Harden one side project with evals, tracing, cost dashboard; sliding window, stacks, binary search | [eval-driven development](../14-evaluation-and-error-analysis/01-eval-driven-development.md), [observability](../13-ai-architecture-and-llmops/06-observability-tracing-and-incident-response.md), [sliding window](../../dsa/03-algorithms/03-sliding-window.md), [stack](../../dsa/02-data-structures/05-stack.md), [binary search](../../dsa/03-algorithms/04-binary-search.md) |
| 3 | LLM system design 1 (RAG at scale); trees | [AI system design framework](../17-ai-system-design-cases/01-ai-system-design-framework-and-math.md), [RAG case](../17-ai-system-design-cases/02-case-enterprise-acl-rag-assistant.md), [RAG HLD](../../system-design/05-hld-problems/03-hard/rag-system.md), [trees](../../dsa/02-data-structures/08-tree.md) |
| 4 | Inference depth; graphs | [inference physics](../12-inference-serving-and-ai-infra/01-inference-physics-prefill-decode-and-roofline.md), [serving engines](../12-inference-serving-and-ai-infra/02-serving-engines-paged-attention-and-batching.md), [quantisation](../12-inference-serving-and-ai-infra/04-quantization-and-model-compression.md), [graphs](../../dsa/02-data-structures/11-graphs.md), [graph algorithms](../../dsa/03-algorithms/11-graph-algorithms.md) |
| 5 | Classic HLD (rate limiter, chat, notifications); agent design; heaps | [rate limiter](../../system-design/05-hld-problems/01-easy/rate-limiter.md), [chat system](../../system-design/05-hld-problems/03-hard/chat-system.md), [notifications](../../system-design/05-hld-problems/02-medium/notification-service.md), [support agent case](../17-ai-system-design-cases/03-case-customer-support-and-action-agent.md), [heap](../../dsa/02-data-structures/10-heap.md) |
| 6 | ML depth: transformers, LoRA, eval metrics, drift; DP 1 | [transformer block](../08-transformer-and-nlp-foundations/04-transformer-block-internals.md), [LoRA](../11-fine-tuning-and-adaptation/03-lora-qlora-and-peft-mechanics.md), [monitoring and drift](../../devops/17_MLOps/07_monitoring-and-drift.md), [dynamic programming](../../dsa/03-algorithms/08-dynamic-programming.md) |
| 7 | LLD in code; DP 2 | [LRU cache](../../system-design/06-lld/06-problems/02-frequent-problems/13-design-lru-cache.md), [LLD rate limiter](../../system-design/06-lld/06-problems/01-core-problems/02-design-rate-limiter.md), [recursion to DP](../../dsa/03-algorithms/07-recursion-to-dp.md) |
| 8 | Full mock loop; behavioural | [question bank](01-master-interview-question-bank.md), [trade-offs matrix](02-tradeoffs-and-comparisons-matrix.md), [coding patterns](03-coding-interview-patterns.md) |
| 9 to 11 | Live interviews, company-specific prep | [pre-interview checklist](05-pre-interview-checklist.md) |

## 3. Remaining thin spots (next additions)

These came up in postings but the handbook only touches them in passing. Add a lesson when one of them shows up in a real interview.

- **Secrets and identity for AI platforms:** service-principal secret rotation, managed identities, workload identity federation, Key Vault references. Today only glossary and flashcard mentions in `devops/`.
- **Natural-language-to-infrastructure agents:** safe patterns for agents that generate Terraform (plan-only, schema validation, human approval).
- **Multi-region LLM failover in depth:** the gateway lesson covers circuit breakers; data-residency-aware region ordering and mid-stream failover deserve their own worked example.
- **Offer negotiation for India product companies:** notice-period buyouts, how to state expected CTC, competing offers.
