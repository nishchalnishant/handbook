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

Welcome to the **AI Engineering Handbook** — an authoritative, rigorous, end-to-end technical curriculum designed to take engineers from zero to clearing Junior, Mid-Level, Senior, and Staff AI Engineering interviews with absolute confidence and zero blind spots.

> [!NOTE]
> This handbook upgrades and synthesizes foundational machine learning principles from [../ml/README.md](../ml/README.md) and [../system-design/llm-system-design/book-notes/00-Start-Here/README.md](../system-design/llm-system-design/book-notes/00-Start-Here/README.md), establishing an implementation-first, production-grade standard for modern LLM applications, agentic systems, and AI infrastructure.

---

## 1. How to Use This Handbook

Every module and lesson follows our rigorous **7-Section Mastery Template** to ensure deep first-principles understanding:

1. **The Problem & Intuition:** Real-world production pain points and conceptual mental models.
2. **First-Principles Mechanics & Math:** Underlying equations (LaTeX), tensor shapes, compute/memory complexity formulas.
3. **Worked Numerical Example:** Concrete arithmetic worked step-by-step with real numbers.
4. **Minimal Code Pattern:** Clean, robust Python, PyTorch, or SDK snippets implementing the concept.
5. **Failure Modes, Tradeoffs & Production Reality:** Tables and diagnostics detailing what breaks first under load.
6. **Interview Angles:** High-signal Q&As spanning Easy, Medium, and Hard tiers, complete with **Cross-questions to expect:** and **Trap:** warnings.
7. **Takeaways & Connections:** Core synthesis and valid relative markdown links to adjacent lessons.

---

## 2. Curriculum Architecture & Learning Path

```mermaid
flowchart TD
    A["00 Overview & Study Plans"] --> B["01 Python & LLM APIs"]
    B --> C["02 Transformer & NLP Foundations"]
    C --> D["03 Model Architectures (BERT, GQA, MoE, Mamba)"]
    D --> E["04 Pretraining, SFT, DPO & Reasoning Models"]
    E --> E2["18 How LLM Training Evolved"]
    E --> F["05 Prompt Engineering & DSPy"]
    F --> G["06 Embeddings & Vector Search (HNSW, ANN)"]
    G --> H["07 RAG Systems & GraphRAG"]
    H --> I["08 Tool Use, MCP & A2A Protocols"]
    I --> J["09 Agents & Durable Execution"]
    J --> K["10 Fine-Tuning, LoRA & QLoRA"]
    K --> L["11 Inference, Serving & AI Infrastructure"]
    L --> M["12 AI Architecture, Routing & LLMOps"]
    M --> N["13 Evaluation & Error Analysis"]
    N --> O["14 Safety, Security & Governance"]
    O --> P["15 Multimodal & Voice AI"]
    P --> Q["16 AI System Design Cases"]
    Q --> R["17 Interview Prep Battle Pack"]
```

---

## 3. Complete Curriculum Map

| Module | Topic / Domain | Key Lessons & Artifacts |
| :--- | :--- | :--- |
| **[00](00-overview/01-what-is-ai-engineering.md)** | **Overview & Study Roadmap** | [What Is AI Engineering](00-overview/01-what-is-ai-engineering.md), [The AI Landscape](00-overview/02-the-ai-landscape-and-model-selection.md), [Study Plans & Role Tracks](00-overview/03-study-plans-and-role-tracks.md) |
| **[01](01-python-and-api-foundations/01-python-patterns-for-ai.md)** | **Python & LLM API Foundations** | [Python Patterns](01-python-and-api-foundations/01-python-patterns-for-ai.md), [Async Concurrency](01-python-and-api-foundations/02-async-concurrency-and-resilience.md), [API Mechanics](01-python-and-api-foundations/03-llm-api-mechanics-and-parameters.md), [Structured Outputs](01-python-and-api-foundations/04-structured-outputs-and-constrained-decoding.md) |
| **[02](02-transformer-and-nlp-foundations/01-text-representations-and-classical-nlp.md)** | **Transformer & NLP Foundations** | [Text Representations](02-transformer-and-nlp-foundations/01-text-representations-and-classical-nlp.md), [Tokenization Deep Dive](02-transformer-and-nlp-foundations/02-tokenization-deep-dive.md), [Self-Attention](02-transformer-and-nlp-foundations/03-self-attention-and-multi-head-attention.md), [Transformer Blocks](02-transformer-and-nlp-foundations/04-transformer-block-internals.md), [Positional Encodings](02-transformer-and-nlp-foundations/05-positional-encodings-and-context-extension.md) |
| **[03](03-model-architectures-and-families/01-bert-vs-gpt-vs-t5-architectures.md)** | **Model Architectures & Families** | [BERT vs GPT vs T5](03-model-architectures-and-families/01-bert-vs-gpt-vs-t5-architectures.md), [KV Cache & GQA/MLA](03-model-architectures-and-families/02-memory-efficient-attention-and-kv-cache.md), [MoE](03-model-architectures-and-families/03-mixture-of-experts.md), [Mamba & SSMs](03-model-architectures-and-families/04-ssm-mamba-and-hybrid-architectures.md), [Choosing Architecture](03-model-architectures-and-families/05-choosing-the-right-architecture.md) |
| **[04](04-pretraining-alignment-and-reasoning/01-pretraining-pipeline-and-data.md)** | **Pretraining, Alignment & Reasoning** | [Pretraining Pipeline](04-pretraining-alignment-and-reasoning/01-pretraining-pipeline-and-data.md), [Scaling Laws](04-pretraining-alignment-and-reasoning/02-scaling-laws-and-training-stability.md), [SFT](04-pretraining-alignment-and-reasoning/03-sft-and-instruction-tuning.md), [Preference Tuning (DPO/RLHF)](04-pretraining-alignment-and-reasoning/04-preference-tuning-rlhf-dpo-and-variants.md), [Reasoning & GRPO](04-pretraining-alignment-and-reasoning/05-reasoning-models-and-test-time-compute.md) |
| **[18](18-how-llms-are-trained/README.md)** | **How LLMs Are Trained** | [N-grams to GPT-2](18-how-llms-are-trained/01-from-ngrams-to-the-first-pretrained-transformers.md), [GPT-3 and Chinchilla](18-how-llms-are-trained/02-gpt3-scaling-laws-and-the-base-model.md), [Instruction Tuning and RLHF](18-how-llms-are-trained/03-instruction-tuning-and-rlhf.md), [DPO and Data Quality](18-how-llms-are-trained/04-open-recipes-dpo-and-data-quality.md), [Reasoning RL](18-how-llms-are-trained/05-reasoning-rl-and-distillation.md), [Stack through 2026](18-how-llms-are-trained/06-the-training-stack-through-2026.md), [2017 block](18-how-llms-are-trained/07-from-the-2017-transformer-to-the-first-blocks.md), [Dense decoder](18-how-llms-are-trained/08-the-modern-dense-decoder.md), [GQA, MoE, hybrids](18-how-llms-are-trained/09-attention-moe-and-hybrid-blocks.md), [Open fronts](18-how-llms-are-trained/10-where-performance-can-still-improve.md) |
| **[05](05-prompt-and-context-engineering/01-prompt-anatomy-and-design.md)** | **Prompt & Context Engineering** | [Prompt Anatomy](05-prompt-and-context-engineering/01-prompt-anatomy-and-design.md), [Advanced Patterns](05-prompt-and-context-engineering/02-advanced-prompting-patterns.md), [Context Engineering](05-prompt-and-context-engineering/03-context-engineering.md), [Versioning](05-prompt-and-context-engineering/04-prompt-versioning-and-pipelines.md), [DSPy](05-prompt-and-context-engineering/05-programmatic-prompt-optimization-dspy.md) |
| **[06](06-embeddings-and-vector-search/01-embedding-fundamentals-and-training.md)** | **Embeddings & Vector Search** | [Fundamentals](06-embeddings-and-vector-search/01-embedding-fundamentals-and-training.md), [Evaluation](06-embeddings-and-vector-search/02-choosing-and-evaluating-embeddings.md), [ANN (HNSW/DiskANN)](06-embeddings-and-vector-search/03-ann-algorithms-hnsw-ivf-diskann.md), [Vector DBs](06-embeddings-and-vector-search/04-vector-databases-and-hybrid-engines.md), [Migration](06-embeddings-and-vector-search/05-production-embedding-and-migration-pipelines.md) |
| **[07](07-rag-systems/01-rag-architecture-and-when-to-use-it.md)** | **RAG Systems** | [Architecture](07-rag-systems/01-rag-architecture-and-when-to-use-it.md), [Chunking](07-rag-systems/02-ingestion-parsing-and-chunking.md), [Hybrid Search & Reranking](07-rag-systems/03-hybrid-search-and-reranking.md), [Query Transformation](07-rag-systems/04-query-transformation-and-conversational-rag.md), [Agentic RAG](07-rag-systems/05-agentic-rag-crag-and-self-rag.md), [GraphRAG](07-rag-systems/06-graphrag-and-multimodal-rag.md), [Citations & ACL](07-rag-systems/07-citations-grounding-and-acl-security.md), [Eval & Debugging](07-rag-systems/08-evaluating-and-debugging-rag.md) |
| **[08](08-tool-use-and-protocols/01-function-calling-and-execute-respond-loop.md)** | **Tool Use & Protocols** | [Function Calling](08-tool-use-and-protocols/01-function-calling-and-execute-respond-loop.md), [Schema Scaling](08-tool-use-and-protocols/02-designing-tool-schemas-and-tool-scaling.md), [MCP](08-tool-use-and-protocols/03-model-context-protocol-mcp.md), [MCP Security](08-tool-use-and-protocols/04-production-mcp-transports-and-security.md), [A2A Protocols](08-tool-use-and-protocols/05-a2a-and-agent-protocols.md) |
| **[09](09-agents-and-agentic-systems/01-workflows-vs-agents-and-orchestration-patterns.md)** | **Agents & Agentic Systems** | [Workflows vs Agents](09-agents-and-agentic-systems/01-workflows-vs-agents-and-orchestration-patterns.md), [Reasoning Loops](09-agents-and-agentic-systems/02-agent-reasoning-loops.md), [Memory](09-agents-and-agentic-systems/03-agent-memory-systems.md), [Multi-Agent](09-agents-and-agentic-systems/04-multi-agent-architectures.md), [Frameworks](09-agents-and-agentic-systems/05-agent-frameworks-and-durable-execution.md), [Specialized Agents](09-agents-and-agentic-systems/06-specialized-agents-coding-research-computer-use.md), [Reliability & HITL](09-agents-and-agentic-systems/07-agent-reliability-debugging-and-hitl.md) |
| **[10](10-fine-tuning-and-adaptation/01-when-to-fine-tune-decision-framework.md)** | **Fine-Tuning & PEFT** | [When to Fine-Tune](10-fine-tuning-and-adaptation/01-when-to-fine-tune-decision-framework.md), [Data Engineering](10-fine-tuning-and-adaptation/02-fine-tuning-data-engineering-and-synthetic-data.md), [LoRA & QLoRA](10-fine-tuning-and-adaptation/03-lora-qlora-and-peft-mechanics.md), [Preference RL](10-fine-tuning-and-adaptation/04-applied-preference-and-rl-fine-tuning.md), [Distillation & Merging](10-fine-tuning-and-adaptation/05-knowledge-distillation-and-model-merging.md), [Serving FT](10-fine-tuning-and-adaptation/06-evaluating-and-serving-fine-tuned-models.md) |
| **[11](11-inference-serving-and-ai-infra/01-inference-physics-prefill-decode-and-roofline.md)** | **Inference, Serving & AI Infrastructure** | [Inference Physics](11-inference-serving-and-ai-infra/01-inference-physics-prefill-decode-and-roofline.md), [Serving Engines & PagedAttention](11-inference-serving-and-ai-infra/02-serving-engines-paged-attention-and-batching.md), [Speculative Decoding & Disaggregated P/D](11-inference-serving-and-ai-infra/03-speculative-decoding-and-advanced-serving.md), [Quantization](11-inference-serving-and-ai-infra/04-quantization-and-model-compression.md), [Hardware & Parallelism](11-inference-serving-and-ai-infra/05-gpu-hardware-interconnects-and-parallelism.md), [Distributed Routing](11-inference-serving-and-ai-infra/06-distributed-serving-routing-and-multi-tenancy.md), [Capacity & Economics](11-inference-serving-and-ai-infra/07-serving-economics-and-capacity-planning.md) |
| **[12](12-ai-architecture-and-llmops/01-ai-application-architecture-and-gateway.md)** | **AI Architecture & LLMOps** | [App Architecture & Gateway](12-ai-architecture-and-llmops/01-ai-application-architecture-and-gateway.md), [Caching Strategies](12-ai-architecture-and-llmops/02-caching-strategies-for-llms.md), [Cost, Routing & Cascades](12-ai-architecture-and-llmops/03-cost-modeling-model-routing-and-cascades.md), [Latency & UX](12-ai-architecture-and-llmops/04-latency-engineering-and-ai-ux.md), [CI/CD & Rollouts](12-ai-architecture-and-llmops/05-cicd-rollouts-and-prompt-lifecycle.md), [Observability & Incidents](12-ai-architecture-and-llmops/06-observability-tracing-and-incident-response.md), [Full-Stack Streaming App](12-ai-architecture-and-llmops/07-full-stack-ai-app-streaming-and-react-ui.md) |
| **[13](13-evaluation-and-error-analysis/01-eval-driven-development.md)** | **Evaluation & Error Analysis** | [Eval-Driven Dev](13-evaluation-and-error-analysis/01-eval-driven-development.md), [Datasets & Error Analysis](13-evaluation-and-error-analysis/02-eval-datasets-and-error-analysis.md), [LLM-as-a-Judge](13-evaluation-and-error-analysis/03-llm-as-a-judge-and-calibration.md), [Frameworks & Benchmarks](13-evaluation-and-error-analysis/04-eval-frameworks-and-agent-benchmarks.md), [Online Evaluation](13-evaluation-and-error-analysis/05-online-evaluation-and-experimentation.md) |
| **[14](14-safety-security-and-governance/01-prompt-injection-and-jailbreaks.md)** | **Safety, Security & Governance** | [Prompt Injection](14-safety-security-and-governance/01-prompt-injection-and-jailbreaks.md), [Agent Security & Trifecta](14-safety-security-and-governance/02-agent-security-sandboxing-and-lethal-trifecta.md), [Hallucination Mitigation](14-safety-security-and-governance/03-hallucination-detection-and-mitigation.md), [Guardrails & Red Teaming](14-safety-security-and-governance/04-guardrails-architecture-and-red-teaming.md), [Compliance & Privacy](14-safety-security-and-governance/05-compliance-privacy-and-governance.md) |
| **[15](15-multimodal-and-voice-ai/01-vision-language-models-and-document-ai.md)** | **Multimodal & Voice AI** | [Vision-Language Models](15-multimodal-and-voice-ai/01-vision-language-models-and-document-ai.md), [Image & Video Gen/Und](15-multimodal-and-voice-ai/02-image-and-video-generation-and-understanding.md), [Audio & Native Multimodal](15-multimodal-and-voice-ai/03-audio-speech-and-native-multimodal.md), [Real-Time Voice Agents](15-multimodal-and-voice-ai/04-real-time-voice-agents.md) |
| **[16](16-ai-system-design-cases/01-ai-system-design-framework-and-math.md)** | **AI System Design Cases** | [Design Framework](16-ai-system-design-cases/01-ai-system-design-framework-and-math.md), [ACL-Aware RAG](16-ai-system-design-cases/02-case-enterprise-acl-rag-assistant.md), [Support Agent](16-ai-system-design-cases/03-case-customer-support-and-action-agent.md), [Coding Agent](16-ai-system-design-cases/04-case-ai-coding-assistant-and-agent.md), [Voice Agent](16-ai-system-design-cases/05-case-real-time-voice-agent.md), [Multi-Tenant Platform](16-ai-system-design-cases/06-case-multi-tenant-llm-inference-platform.md), [Document Extraction](16-ai-system-design-cases/07-case-document-extraction-and-multimodal-pipeline.md) |
| **[17](17-interview-prep/01-master-interview-question-bank.md)** | **Interview Prep Battle Pack** | [Master Q&A Bank](17-interview-prep/01-master-interview-question-bank.md), [Tradeoffs Matrix](17-interview-prep/02-tradeoffs-and-comparisons-matrix.md), [Coding Patterns](17-interview-prep/03-coding-interview-patterns.md), [Behavioral & STAR+L](17-interview-prep/04-behavioral-and-project-storytelling.md), [Pre-Interview Checklist](17-interview-prep/05-pre-interview-checklist.md) |

---

## 4. Quick Links & Resources

- [Hands-On Labs Directory](labs/README.md)
- [Cheatsheet (Formulas, Numbers & Defaults)](CHEATSHEET.md)
- [Flowcharts (Decision & Debugging Trees)](FLOWCHARTS.md)
- [Flashcards (Active Recall)](FLASHCARDS.md)
- [A–Z Glossary](GLOSSARY.md)
- [7-Day Sprint & 30-Day Roadmap Tracks](00-overview/03-study-plans-and-role-tracks.md)
