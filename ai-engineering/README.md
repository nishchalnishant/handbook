---
module: "AI Engineering"
topic: "Overview & Handbook Home"
subtopic: "AI Engineering Handbook Architecture & Syllabus"
prerequisites: []
difficulty: beginner
tags: ["handbook", "ai-engineering", "curriculum", "syllabus"]
status: unread
---

# AI Engineering Handbook: From Scratch to Staff

Welcome to the **AI Engineering Handbook** — a continuous, intuition-first curriculum taking software and ML engineers cleanly from day-one LLM mental models and API engineering all the way through deep transformer/serving physics, production reliability, system design cases, and interview readiness.

> [!NOTE]
> This handbook upgrades and synthesizes foundational machine learning principles from [../ml/README.md](../ml/README.md) and [../system-design/08-reference/llm-system-design-cheatsheet.md](../system-design/08-reference/llm-system-design-cheatsheet.md), establishing an implementation-first curriculum across **19 progressive modules (`00`–`18`)** plus **7 runnable labs**.

---

## 1. How to Use This Handbook

Every lesson begins with intuitive mental models and concrete worked traces before scaling into equations and production code, following our **7-Section Mastery Blueprint**:

1. **The Problem & Intuition:** Concrete production pain points and crystal-clear mental models.
2. **First-Principles Mechanics & Math:** Underlying mechanisms, wire/state flows, and equations motivated by intuition first.
3. **Worked Numerical / Wire Trace:** Step-by-step arithmetic or protocol/decision traces with real numbers.
4. **Minimal Code Pattern:** Clean, runnable Python/PyTorch patterns checked against `/usr/bin/python3`.
5. **Failure Modes, Tradeoffs & Production Reality:** Tables and diagnostics detailing what breaks first under load.
6. **Interview Angles:** Easy, Medium, and Hard Q&As complete with **Cross-questions to expect:** and **Trap:** warnings.
7. **Takeaways & Connections:** Core synthesis and verified links forward and backward across the stack.

---

## 2. Curriculum Architecture & Sequential Learning Arc

The curriculum unfolds in four connected acts—start building with LLM APIs right away, then pop the hood on model internals & serving infrastructure, harden production operations, and synthesize on interview cases:

```mermaid
flowchart TD
    subgraph ACT1["Act 1 · Overview & Primer"]
        M00["00 Overview & Tracks"] --> M01["01 How LLMs Work Primer"]
    end

    subgraph ACT2["Act 2 · Applied SWE On-Ramp"]
        M01 --> M02["02 Python & APIs"]
        M02 --> M03["03 Prompt & Context"]
        M03 --> M04["04 Embeddings & ANN"]
        M04 --> M05["05 RAG Systems"]
        M05 --> M06["06 Tools & MCP"]
        M06 --> M07["07 Agents & Loops"]
    end

    subgraph ACT3["Act 3 · Deep Internals, Adaptation & Infra"]
        M07 --> M08["08 Transformers & NLP"]
        M08 --> M09["09 Model Architectures"]
        M09 --> M10["10 Pretraining, RL & Triage"]
        M10 --> M11["11 Fine-Tuning & PEFT"]
        M11 --> M12["12 Inference & AI Infra"]
    end

    subgraph ACT4["Act 4 · Prod Ops, Cases & Interview Prep"]
        M12 --> M13["13 AI Arch & LLMOps"]
        M13 --> M14["14 Evals & Calibration"]
        M14 --> M15["15 Safety & Governance"]
        M15 --> M16["16 Multimodal & Voice"]
        M16 --> M17["17 System Design Cases"]
        M17 --> M18["18 Interview Prep Pack"]
    end
```

---

## 3. Complete Curriculum Map

| Module | Phase | Key Lessons & Artifacts |
|---|---|---|
| **[00 Overview](00-overview/README.md)** | Start Here | [What Is AI Engineering](00-overview/01-what-is-ai-engineering.md), [The AI Landscape](00-overview/02-the-ai-landscape-and-model-selection.md), [Study Plans & Role Tracks](00-overview/03-study-plans-and-role-tracks.md) |
| **[01 How LLMs Work Primer](01-how-llms-work-primer/README.md)** | Primer | [N-grams to First Transformers](01-how-llms-work-primer/01-from-ngrams-to-the-first-pretrained-transformers.md), [GPT-3 & Chinchilla Scaling](01-how-llms-work-primer/02-gpt3-scaling-laws-and-the-base-model.md), [SFT, RLHF & DPO](01-how-llms-work-primer/03-instruction-tuning-and-rlhf.md), [Reasoning RL & 6-Stage Stack](01-how-llms-work-primer/04-reasoning-models-and-the-2026-training-stack.md) |
| **[02 Python & LLM APIs](02-python-and-api-foundations/README.md)** | Applied SWE | [Python Patterns](02-python-and-api-foundations/01-python-patterns-for-ai.md), [Async Concurrency](02-python-and-api-foundations/02-async-concurrency-and-resilience.md), [API Mechanics](02-python-and-api-foundations/03-llm-api-mechanics-and-parameters.md), [Structured Outputs](02-python-and-api-foundations/04-structured-outputs-and-constrained-decoding.md) |
| **[03 Prompt & Context](03-prompt-and-context-engineering/README.md)** | Applied SWE | [Prompt Anatomy](03-prompt-and-context-engineering/01-prompt-anatomy-and-design.md), [Advanced Patterns](03-prompt-and-context-engineering/02-advanced-prompting-patterns.md), [Context Engineering](03-prompt-and-context-engineering/03-context-engineering.md), [Versioning & TTL Cache](03-prompt-and-context-engineering/04-prompt-versioning-and-pipelines.md), [DSPy](03-prompt-and-context-engineering/05-programmatic-prompt-optimization-dspy.md) |
| **[04 Embeddings & ANN](04-embeddings-and-vector-search/README.md)** | Applied SWE | [Fundamentals](04-embeddings-and-vector-search/01-embedding-fundamentals-and-training.md), [Evaluation](04-embeddings-and-vector-search/02-choosing-and-evaluating-embeddings.md), [ANN (HNSW/DiskANN)](04-embeddings-and-vector-search/03-ann-algorithms-hnsw-ivf-diskann.md), [Vector DBs & pgvector](04-embeddings-and-vector-search/04-vector-databases-and-hybrid-engines.md), [Migration Pipelines](04-embeddings-and-vector-search/05-production-embedding-and-migration-pipelines.md) |
| **[05 RAG Systems](05-rag-systems/README.md)** | Applied SWE | [Architecture](05-rag-systems/01-rag-architecture-and-when-to-use-it.md), [Chunking](05-rag-systems/02-ingestion-parsing-and-chunking.md), [Hybrid Search & U-Order](05-rag-systems/03-hybrid-search-and-reranking.md), [Query Transforms](05-rag-systems/04-query-transformation-and-conversational-rag.md), [Corrective RAG](05-rag-systems/05-agentic-rag-crag-and-self-rag.md), [GraphRAG](05-rag-systems/06-graphrag-and-multimodal-rag.md), [Citations & ACL](05-rag-systems/07-citations-grounding-and-acl-security.md), [RAG Eval](05-rag-systems/08-evaluating-and-debugging-rag.md) |
| **[06 Tool Use & Protocols](06-tool-use-and-protocols/README.md)** | Applied SWE | [Function Calling](06-tool-use-and-protocols/01-function-calling-and-execute-respond-loop.md), [Scaling & Code Mode](06-tool-use-and-protocols/02-designing-tool-schemas-and-tool-scaling.md), [MCP Protocol](06-tool-use-and-protocols/03-model-context-protocol-mcp.md), [MCP OAuth Security](06-tool-use-and-protocols/04-production-mcp-transports-and-security.md), [A2A Protocols](06-tool-use-and-protocols/05-a2a-and-agent-protocols.md) |
| **[07 Agents & Loops](07-agents-and-agentic-systems/README.md)** | Applied SWE | [Workflows vs Agents](07-agents-and-agentic-systems/01-workflows-vs-agents-and-orchestration-patterns.md), [LoopGuard & DAGs](07-agents-and-agentic-systems/02-agent-reasoning-loops.md), [Memory](07-agents-and-agentic-systems/03-agent-memory-systems.md), [Multi-Agent](07-agents-and-agentic-systems/04-multi-agent-architectures.md), [Temporal & Durable Exec](07-agents-and-agentic-systems/05-agent-frameworks-and-durable-execution.md), [Specialized Agents](07-agents-and-agentic-systems/06-specialized-agents-coding-research-computer-use.md), [Reliability, Ledger & OTel](07-agents-and-agentic-systems/07-agent-reliability-debugging-and-hitl.md) |
| **[08 Transformers & NLP](08-transformer-and-nlp-foundations/README.md)** | Deep Internals | [Text Representations](08-transformer-and-nlp-foundations/01-text-representations-and-classical-nlp.md), [Tokenization Deep Dive](08-transformer-and-nlp-foundations/02-tokenization-deep-dive.md), [Self-Attention](08-transformer-and-nlp-foundations/03-self-attention-and-multi-head-attention.md), [Transformer Blocks](08-transformer-and-nlp-foundations/04-transformer-block-internals.md), [RoPE & Context](08-transformer-and-nlp-foundations/05-positional-encodings-and-context-extension.md) |
| **[09 Model Architectures](09-model-architectures-and-families/README.md)** | Deep Internals | [BERT vs GPT vs T5](09-model-architectures-and-families/01-bert-vs-gpt-vs-t5-architectures.md), [KV Cache, GQA & MLA](09-model-architectures-and-families/02-memory-efficient-attention-and-kv-cache.md), [Mixture of Experts](09-model-architectures-and-families/03-mixture-of-experts.md), [SSM, Mamba & Hybrids](09-model-architectures-and-families/04-ssm-mamba-and-hybrid-architectures.md), [Architecture Selection](09-model-architectures-and-families/05-choosing-the-right-architecture.md) |
| **[10 Pretraining & Alignment](10-pretraining-alignment-and-reasoning/README.md)** | Deep Internals | [Pretraining Data](10-pretraining-alignment-and-reasoning/01-pretraining-pipeline-and-data.md), [Scaling & WSD](10-pretraining-alignment-and-reasoning/02-scaling-laws-and-training-stability.md), [SFT & Masking](10-pretraining-alignment-and-reasoning/03-sft-and-instruction-tuning.md), [RLHF & DPO](10-pretraining-alignment-and-reasoning/04-preference-tuning-rlhf-dpo-and-variants.md), [Reasoning & GRPO](10-pretraining-alignment-and-reasoning/05-reasoning-models-and-test-time-compute.md), [Open Fronts & Triage](10-pretraining-alignment-and-reasoning/06-open-research-fronts-and-failure-triage.md) |
| **[11 Fine-Tuning & PEFT](11-fine-tuning-and-adaptation/README.md)** | Adaptation | [When to Fine-Tune](11-fine-tuning-and-adaptation/01-when-to-fine-tune-decision-framework.md), [Synthetic Data](11-fine-tuning-and-adaptation/02-fine-tuning-data-engineering-and-synthetic-data.md), [LoRA, QLoRA & Liger](11-fine-tuning-and-adaptation/03-lora-qlora-and-peft-mechanics.md), [DPO, KTO, ORPO & GRPO](11-fine-tuning-and-adaptation/04-applied-preference-and-rl-fine-tuning.md), [Distillation & Merging](11-fine-tuning-and-adaptation/05-knowledge-distillation-and-model-merging.md), [Evaluating & Serving](11-fine-tuning-and-adaptation/06-evaluating-and-serving-fine-tuned-models.md) |
| **[12 Inference & AI Infra](12-inference-serving-and-ai-infra/README.md)** | Serving Infra | [Physics, MoE & MLA](12-inference-serving-and-ai-infra/01-inference-physics-prefill-decode-and-roofline.md), [PagedAttention](12-inference-serving-and-ai-infra/02-serving-engines-paged-attention-and-batching.md), [SpecDec, P/D & Multi-LoRA](12-inference-serving-and-ai-infra/03-speculative-decoding-and-advanced-serving.md), [Quantization](12-inference-serving-and-ai-infra/04-quantization-and-model-compression.md), [GPUs, Ring & 1F1B](12-inference-serving-and-ai-infra/05-gpu-hardware-interconnects-and-parallelism.md), [Distributed Routing](12-inference-serving-and-ai-infra/06-distributed-serving-routing-and-multi-tenancy.md), [Capacity Economics](12-inference-serving-and-ai-infra/07-serving-economics-and-capacity-planning.md) |
| **[13 AI Arch & LLMOps](13-ai-architecture-and-llmops/README.md)** | Production Ops | [Gateway & Token Buckets](13-ai-architecture-and-llmops/01-ai-application-architecture-and-gateway.md), [Caching Strategies](13-ai-architecture-and-llmops/02-caching-strategies-for-llms.md), [Routing & Cascades](13-ai-architecture-and-llmops/03-cost-modeling-model-routing-and-cascades.md), [Latency, SSE & Hedging](13-ai-architecture-and-llmops/04-latency-engineering-and-ai-ux.md), [CI/CD & Rollouts](13-ai-architecture-and-llmops/05-cicd-rollouts-and-prompt-lifecycle.md), [OTel & Incidents](13-ai-architecture-and-llmops/06-observability-tracing-and-incident-response.md) |
| **[14 Evals & Calibration](14-evaluation-and-error-analysis/README.md)** | Production Ops | [Eval-Driven Dev](14-evaluation-and-error-analysis/01-eval-driven-development.md), [Datasets & Error Coding](14-evaluation-and-error-analysis/02-eval-datasets-and-error-analysis.md), [Judge Calibration](14-evaluation-and-error-analysis/03-llm-as-a-judge-and-calibration.md), [Frameworks & pass^k](14-evaluation-and-error-analysis/04-eval-frameworks-and-agent-benchmarks.md), [Online Evals & SRM](14-evaluation-and-error-analysis/05-online-evaluation-and-experimentation.md) |
| **[15 Safety & Governance](15-safety-security-and-governance/README.md)** | Production Ops | [Prompt Injection](15-safety-security-and-governance/01-prompt-injection-and-jailbreaks.md), [Trifecta & OWASP](15-safety-security-and-governance/02-agent-security-sandboxing-and-lethal-trifecta.md), [Hallucination Mitigation](15-safety-security-and-governance/03-hallucination-detection-and-mitigation.md), [Guardrails & Red Team](15-safety-security-and-governance/04-guardrails-architecture-and-red-teaming.md), [Compliance & PII](15-safety-security-and-governance/05-compliance-privacy-and-governance.md) |
| **[16 Multimodal & Voice](16-multimodal-and-voice-ai/README.md)** | Production Ops | [VLMs & Document AI](16-multimodal-and-voice-ai/01-vision-language-models-and-document-ai.md), [Image & Video Gen/Und](16-multimodal-and-voice-ai/02-image-and-video-generation-and-understanding.md), [Audio & Native MM](16-multimodal-and-voice-ai/03-audio-speech-and-native-multimodal.md), [WebRTC Voice Agents](16-multimodal-and-voice-ai/04-real-time-voice-agents.md) |
| **[17 System Design Cases](17-ai-system-design-cases/README.md)** | Synthesis | [45-Min Framework](17-ai-system-design-cases/01-ai-system-design-framework-and-math.md), [ACL RAG](17-ai-system-design-cases/02-case-enterprise-acl-rag-assistant.md), [Support Agent](17-ai-system-design-cases/03-case-customer-support-and-action-agent.md), [Coding Agent](17-ai-system-design-cases/04-case-ai-coding-assistant-and-agent.md), [Voice Agent](17-ai-system-design-cases/05-case-real-time-voice-agent.md), [Multi-Tenant Infra](17-ai-system-design-cases/06-case-multi-tenant-llm-inference-platform.md), [Multimodal Extraction](17-ai-system-design-cases/07-case-document-extraction-and-multimodal-pipeline.md) |
| **[18 Interview Prep Pack](18-interview-prep/README.md)** | Interview Prep | [135 Q&A Bank](18-interview-prep/01-master-interview-question-bank.md), [15 Tradeoff Tables](18-interview-prep/02-tradeoffs-and-comparisons-matrix.md), [10 Coding Patterns](18-interview-prep/03-coding-interview-patterns.md), [STAR+L Storytelling](18-interview-prep/04-behavioral-and-project-storytelling.md), [T-7d Checklist](18-interview-prep/05-pre-interview-checklist.md) |

---

## 4. Quick Links & Resources

- [Hands-On Labs Directory (`01`–`07` + `pytest`)](labs/README.md)
- [Cheatsheet (Formulas, Numbers & Defaults)](CHEATSHEET.md)
- [Flowcharts (12 Decision & Debugging Trees)](FLOWCHARTS.md)
- [Flashcards (110 Active-Recall Cards)](FLASHCARDS.md)
- [A–Z Glossary](GLOSSARY.md)
- [7-Day Sprint & Role-Track Study Plans](00-overview/03-study-plans-and-role-tracks.md)
