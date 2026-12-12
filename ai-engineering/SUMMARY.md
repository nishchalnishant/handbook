# Table of Contents

* [AI Engineering Handbook](README.md)
* [Cheatsheet — Numbers, Defaults & Checklists](CHEATSHEET.md)
* [Flowcharts — Decision & Debugging Trees](FLOWCHARTS.md)
* [Flashcards — Active Recall](FLASHCARDS.md)
* [Glossary](GLOSSARY.md)

## 00 — Overview & Study Roadmap

* [What Is AI Engineering](00-overview/01-what-is-ai-engineering.md)
* [The AI Landscape & Model Selection](00-overview/02-the-ai-landscape-and-model-selection.md)
* [Study Plans & Role Tracks](00-overview/03-study-plans-and-role-tracks.md)

## 01 — How LLMs Work Primer

* [From N-grams to the First Pretrained Transformers](01-how-llms-work-primer/01-from-ngrams-to-the-first-pretrained-transformers.md)
* [GPT-3, Scaling Laws, and the Base Model](01-how-llms-work-primer/02-gpt3-scaling-laws-and-the-base-model.md)
* [Instruction Tuning, RLHF, DPO & Data Quality](01-how-llms-work-primer/03-instruction-tuning-and-rlhf.md)
* [Reasoning Models & the 2026 Training Stack](01-how-llms-work-primer/04-reasoning-models-and-the-2026-training-stack.md)

## 02 — Python & LLM API Foundations

* [Python Patterns for AI](02-python-and-api-foundations/01-python-patterns-for-ai.md)
* [Async Concurrency & Resilience](02-python-and-api-foundations/02-async-concurrency-and-resilience.md)
* [LLM API Mechanics & Sampling Parameters](02-python-and-api-foundations/03-llm-api-mechanics-and-parameters.md)
* [Structured Outputs & Constrained Decoding](02-python-and-api-foundations/04-structured-outputs-and-constrained-decoding.md)

## 03 — Prompt & Context Engineering

* [Prompt Anatomy & Design](03-prompt-and-context-engineering/01-prompt-anatomy-and-design.md)
* [Advanced Prompting Patterns](03-prompt-and-context-engineering/02-advanced-prompting-patterns.md)
* [Context Engineering](03-prompt-and-context-engineering/03-context-engineering.md)
* [Prompt Versioning & Pipelines](03-prompt-and-context-engineering/04-prompt-versioning-and-pipelines.md)
* [Programmatic Prompt Optimization & DSPy](03-prompt-and-context-engineering/05-programmatic-prompt-optimization-dspy.md)

## 04 — Embeddings & Vector Search

* [Embedding Fundamentals & Contrastive Training](04-embeddings-and-vector-search/01-embedding-fundamentals-and-training.md)
* [Choosing & Evaluating Embeddings](04-embeddings-and-vector-search/02-choosing-and-evaluating-embeddings.md)
* [ANN Algorithms (HNSW, IVF-PQ, DiskANN)](04-embeddings-and-vector-search/03-ann-algorithms-hnsw-ivf-diskann.md)
* [Vector Databases & Hybrid Engines](04-embeddings-and-vector-search/04-vector-databases-and-hybrid-engines.md)
* [Production Embedding & Migration Pipelines](04-embeddings-and-vector-search/05-production-embedding-and-migration-pipelines.md)

## 05 — RAG Systems

* [RAG Architecture & When to Use It](05-rag-systems/01-rag-architecture-and-when-to-use-it.md)
* [Ingestion, Parsing & Chunking](05-rag-systems/02-ingestion-parsing-and-chunking.md)
* [Hybrid Search & Reranking (BM25, RRF, Cross-Encoders)](05-rag-systems/03-hybrid-search-and-reranking.md)
* [Query Transformation & Conversational RAG](05-rag-systems/04-query-transformation-and-conversational-rag.md)
* [Agentic RAG, CRAG & Self-RAG](05-rag-systems/05-agentic-rag-crag-and-self-rag.md)
* [GraphRAG & Multimodal RAG](05-rag-systems/06-graphrag-and-multimodal-rag.md)
* [Citations, Grounding & ACL Security](05-rag-systems/07-citations-grounding-and-acl-security.md)
* [Evaluating & Debugging RAG](05-rag-systems/08-evaluating-and-debugging-rag.md)

## 06 — Tool Use & Interoperability Protocols

* [Function Calling & Execute-Respond Loop](06-tool-use-and-protocols/01-function-calling-and-execute-respond-loop.md)
* [Designing Tool Schemas & Scaling Tool Catalogs](06-tool-use-and-protocols/02-designing-tool-schemas-and-tool-scaling.md)
* [Model Context Protocol (MCP)](06-tool-use-and-protocols/03-model-context-protocol-mcp.md)
* [Production MCP Transports & Security](06-tool-use-and-protocols/04-production-mcp-transports-and-security.md)
* [Agent2Agent (A2A) & Agent Protocols](06-tool-use-and-protocols/05-a2a-and-agent-protocols.md)

## 07 — Agents & Agentic Systems

* [Workflows vs. Agents and Orchestration Patterns](07-agents-and-agentic-systems/01-workflows-vs-agents-and-orchestration-patterns.md)
* [Agent Reasoning Loops](07-agents-and-agentic-systems/02-agent-reasoning-loops.md)
* [Agent Memory Systems](07-agents-and-agentic-systems/03-agent-memory-systems.md)
* [Multi-Agent Architectures](07-agents-and-agentic-systems/04-multi-agent-architectures.md)
* [Agent Frameworks and Durable Execution](07-agents-and-agentic-systems/05-agent-frameworks-and-durable-execution.md)
* [Specialized Agents (Coding, Deep Research, Computer Use)](07-agents-and-agentic-systems/06-specialized-agents-coding-research-computer-use.md)
* [Agent Reliability, Debugging, and HITL](07-agents-and-agentic-systems/07-agent-reliability-debugging-and-hitl.md)

## 08 — Transformer & NLP Foundations

* [Text Representations & Classical NLP](08-transformer-and-nlp-foundations/01-text-representations-and-classical-nlp.md)
* [Tokenization Deep Dive (BPE, WordPiece, SentencePiece)](08-transformer-and-nlp-foundations/02-tokenization-deep-dive.md)
* [Self-Attention & Multi-Head Attention](08-transformer-and-nlp-foundations/03-self-attention-and-multi-head-attention.md)
* [Transformer Block Internals](08-transformer-and-nlp-foundations/04-transformer-block-internals.md)
* [Positional Encodings & Context Extension](08-transformer-and-nlp-foundations/05-positional-encodings-and-context-extension.md)

## 09 — Model Architectures & Families

* [BERT vs GPT vs T5 (Encoder, Decoder, Encoder-Decoder)](09-model-architectures-and-families/01-bert-vs-gpt-vs-t5-architectures.md)
* [Memory-Efficient Attention & KV Cache (MQA, GQA, MLA, FlashAttention)](09-model-architectures-and-families/02-memory-efficient-attention-and-kv-cache.md)
* [Mixture of Experts (MoE)](09-model-architectures-and-families/03-mixture-of-experts.md)
* [State Space Models (Mamba) & Hybrid Architectures](09-model-architectures-and-families/04-ssm-mamba-and-hybrid-architectures.md)
* [Choosing the Right Architecture](09-model-architectures-and-families/05-choosing-the-right-architecture.md)

## 10 — Pretraining, Alignment & Reasoning Models

* [Pretraining Pipeline & Data Engineering](10-pretraining-alignment-and-reasoning/01-pretraining-pipeline-and-data.md)
* [Scaling Laws & Training Stability](10-pretraining-alignment-and-reasoning/02-scaling-laws-and-training-stability.md)
* [SFT & Instruction Tuning](10-pretraining-alignment-and-reasoning/03-sft-and-instruction-tuning.md)
* [Preference Tuning (RLHF, DPO, ORPO, KTO, Constitutional AI)](10-pretraining-alignment-and-reasoning/04-preference-tuning-rlhf-dpo-and-variants.md)
* [Reasoning Models & Test-Time Compute (RLVR, GRPO, MCTS)](10-pretraining-alignment-and-reasoning/05-reasoning-models-and-test-time-compute.md)
* [Open Research Fronts & Failure Triage](10-pretraining-alignment-and-reasoning/06-open-research-fronts-and-failure-triage.md)

## 11 — Fine-Tuning, Distillation & Model Merging

* [When to Fine-Tune Decision Framework](11-fine-tuning-and-adaptation/01-when-to-fine-tune-decision-framework.md)
* [Fine-Tuning Data Engineering & Synthetic Data](11-fine-tuning-and-adaptation/02-fine-tuning-data-engineering-and-synthetic-data.md)
* [LoRA, QLoRA & PEFT Mechanics](11-fine-tuning-and-adaptation/03-lora-qlora-and-peft-mechanics.md)
* [Applied Preference & RL Fine-Tuning](11-fine-tuning-and-adaptation/04-applied-preference-and-rl-fine-tuning.md)
* [Knowledge Distillation & Model Merging](11-fine-tuning-and-adaptation/05-knowledge-distillation-and-model-merging.md)
* [Evaluating & Serving Fine-Tuned Models](11-fine-tuning-and-adaptation/06-evaluating-and-serving-fine-tuned-models.md)

## 12 — Inference Optimization, Serving & AI Infrastructure

* [Inference Physics (Prefill, Decode & Roofline)](12-inference-serving-and-ai-infra/01-inference-physics-prefill-decode-and-roofline.md)
* [Serving Engines, PagedAttention & Batching](12-inference-serving-and-ai-infra/02-serving-engines-paged-attention-and-batching.md)
* [Speculative Decoding, Disaggregated P/D & Multi-LoRA](12-inference-serving-and-ai-infra/03-speculative-decoding-and-advanced-serving.md)
* [Quantization & Model Compression](12-inference-serving-and-ai-infra/04-quantization-and-model-compression.md)
* [GPU Hardware, Interconnects & Parallelism](12-inference-serving-and-ai-infra/05-gpu-hardware-interconnects-and-parallelism.md)
* [Distributed Serving, Prefix Routing & Multi-Tenancy](12-inference-serving-and-ai-infra/06-distributed-serving-routing-and-multi-tenancy.md)
* [Serving Economics & Capacity Planning](12-inference-serving-and-ai-infra/07-serving-economics-and-capacity-planning.md)

## 13 — AI System Architecture, Optimization & LLMOps

* [AI Application Architecture & Gateway Pattern](13-ai-architecture-and-llmops/01-ai-application-architecture-and-gateway.md)
* [Caching Strategies for LLMs](13-ai-architecture-and-llmops/02-caching-strategies-for-llms.md)
* [Cost Modeling, Model Routing & Cascades](13-ai-architecture-and-llmops/03-cost-modeling-model-routing-and-cascades.md)
* [Latency Engineering & AI UX](13-ai-architecture-and-llmops/04-latency-engineering-and-ai-ux.md)
* [CI/CD, Rollouts & Prompt Lifecycle](13-ai-architecture-and-llmops/05-cicd-rollouts-and-prompt-lifecycle.md)
* [Observability, Tracing & Incident Response](13-ai-architecture-and-llmops/06-observability-tracing-and-incident-response.md)
* [Full-Stack AI App: Streaming API & React UI](13-ai-architecture-and-llmops/07-full-stack-ai-app-streaming-and-react-ui.md)

## 14 — Evaluation & Error Analysis

* [Eval-Driven Development](14-evaluation-and-error-analysis/01-eval-driven-development.md)
* [Eval Datasets & Error Analysis](14-evaluation-and-error-analysis/02-eval-datasets-and-error-analysis.md)
* [LLM-as-a-Judge & Calibration](14-evaluation-and-error-analysis/03-llm-as-a-judge-and-calibration.md)
* [Eval Frameworks & Agent Benchmarks](14-evaluation-and-error-analysis/04-eval-frameworks-and-agent-benchmarks.md)
* [Online Evaluation & Experimentation](14-evaluation-and-error-analysis/05-online-evaluation-and-experimentation.md)

## 15 — Safety, Security & Governance

* [Prompt Injection & Jailbreaks](15-safety-security-and-governance/01-prompt-injection-and-jailbreaks.md)
* [Agent Security, Sandboxing & the Lethal Trifecta](15-safety-security-and-governance/02-agent-security-sandboxing-and-lethal-trifecta.md)
* [Hallucination Detection & Mitigation](15-safety-security-and-governance/03-hallucination-detection-and-mitigation.md)
* [Guardrails Architecture & Red Teaming](15-safety-security-and-governance/04-guardrails-architecture-and-red-teaming.md)
* [Compliance, Privacy & Governance](15-safety-security-and-governance/05-compliance-privacy-and-governance.md)

## 16 — Multimodal & Voice AI

* [Vision-Language Models & Document AI](16-multimodal-and-voice-ai/01-vision-language-models-and-document-ai.md)
* [Image & Video Generation & Understanding](16-multimodal-and-voice-ai/02-image-and-video-generation-and-understanding.md)
* [Audio, Speech & Native Multimodal](16-multimodal-and-voice-ai/03-audio-speech-and-native-multimodal.md)
* [Real-Time Voice Agents](16-multimodal-and-voice-ai/04-real-time-voice-agents.md)

## 17 — AI System Design Cases

* [AI System Design Framework & Math](17-ai-system-design-cases/01-ai-system-design-framework-and-math.md)
* [Case: Enterprise ACL-Aware RAG Assistant](17-ai-system-design-cases/02-case-enterprise-acl-rag-assistant.md)
* [Case: Customer Support & Action Agent](17-ai-system-design-cases/03-case-customer-support-and-action-agent.md)
* [Case: AI Coding Assistant & Sandboxed Agent](17-ai-system-design-cases/04-case-ai-coding-assistant-and-agent.md)
* [Case: Real-Time Voice Agent](17-ai-system-design-cases/05-case-real-time-voice-agent.md)
* [Case: Multi-Tenant LLM Inference Platform](17-ai-system-design-cases/06-case-multi-tenant-llm-inference-platform.md)
* [Case: Document Extraction & Multimodal Pipeline](17-ai-system-design-cases/07-case-document-extraction-and-multimodal-pipeline.md)

## 18 — Interview Prep Battle Pack

* [Master Interview Question Bank](18-interview-prep/01-master-interview-question-bank.md)
* [Tradeoffs & Comparisons Matrix](18-interview-prep/02-tradeoffs-and-comparisons-matrix.md)
* [Coding Interview Patterns](18-interview-prep/03-coding-interview-patterns.md)
* [Behavioral & Project Storytelling](18-interview-prep/04-behavioral-and-project-storytelling.md)
* [Pre-Interview Checklist](18-interview-prep/05-pre-interview-checklist.md)
* [Hiring-Manager Round & Resume Defense](18-interview-prep/06-hiring-manager-round-and-resume-defense.md)
* [Senior AI Engineer Coverage Map](18-interview-prep/07-senior-ai-engineer-coverage-map.md)

## Labs — Runnable Coding From Scratch

* [Labs Overview](labs/README.md)
