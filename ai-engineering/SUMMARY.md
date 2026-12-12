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

## 01 — Python & LLM API Foundations

* [Python Patterns for AI](01-python-and-api-foundations/01-python-patterns-for-ai.md)
* [Async Concurrency & Resilience](01-python-and-api-foundations/02-async-concurrency-and-resilience.md)
* [LLM API Mechanics & Sampling Parameters](01-python-and-api-foundations/03-llm-api-mechanics-and-parameters.md)
* [Structured Outputs & Constrained Decoding](01-python-and-api-foundations/04-structured-outputs-and-constrained-decoding.md)

## 02 — Transformer & NLP Foundations

* [Text Representations & Classical NLP](02-transformer-and-nlp-foundations/01-text-representations-and-classical-nlp.md)
* [Tokenization Deep Dive (BPE, WordPiece, SentencePiece)](02-transformer-and-nlp-foundations/02-tokenization-deep-dive.md)
* [Self-Attention & Multi-Head Attention](02-transformer-and-nlp-foundations/03-self-attention-and-multi-head-attention.md)
* [Transformer Block Internals](02-transformer-and-nlp-foundations/04-transformer-block-internals.md)
* [Positional Encodings & Context Extension](02-transformer-and-nlp-foundations/05-positional-encodings-and-context-extension.md)

## 03 — Model Architectures & Families

* [BERT vs GPT vs T5 (Encoder, Decoder, Encoder-Decoder)](03-model-architectures-and-families/01-bert-vs-gpt-vs-t5-architectures.md)
* [Memory-Efficient Attention & KV Cache (MQA, GQA, MLA, FlashAttention)](03-model-architectures-and-families/02-memory-efficient-attention-and-kv-cache.md)
* [Mixture of Experts (MoE)](03-model-architectures-and-families/03-mixture-of-experts.md)
* [State Space Models (Mamba) & Hybrid Architectures](03-model-architectures-and-families/04-ssm-mamba-and-hybrid-architectures.md)
* [Choosing the Right Architecture](03-model-architectures-and-families/05-choosing-the-right-architecture.md)

## 04 — Pretraining, Alignment & Reasoning Models

* [Pretraining Pipeline & Data Engineering](04-pretraining-alignment-and-reasoning/01-pretraining-pipeline-and-data.md)
* [Scaling Laws & Training Stability](04-pretraining-alignment-and-reasoning/02-scaling-laws-and-training-stability.md)
* [SFT & Instruction Tuning](04-pretraining-alignment-and-reasoning/03-sft-and-instruction-tuning.md)
* [Preference Tuning (RLHF, DPO, ORPO, KTO, Constitutional AI)](04-pretraining-alignment-and-reasoning/04-preference-tuning-rlhf-dpo-and-variants.md)
* [Reasoning Models & Test-Time Compute (RLVR, GRPO, MCTS)](04-pretraining-alignment-and-reasoning/05-reasoning-models-and-test-time-compute.md)

## 05 — Prompt & Context Engineering

* [Prompt Anatomy & Design](05-prompt-and-context-engineering/01-prompt-anatomy-and-design.md)
* [Advanced Prompting Patterns](05-prompt-and-context-engineering/02-advanced-prompting-patterns.md)
* [Context Engineering](05-prompt-and-context-engineering/03-context-engineering.md)
* [Prompt Versioning & Pipelines](05-prompt-and-context-engineering/04-prompt-versioning-and-pipelines.md)
* [Programmatic Prompt Optimization & DSPy](05-prompt-and-context-engineering/05-programmatic-prompt-optimization-dspy.md)

## 06 — Embeddings & Vector Search

* [Embedding Fundamentals & Contrastive Training](06-embeddings-and-vector-search/01-embedding-fundamentals-and-training.md)
* [Choosing & Evaluating Embeddings](06-embeddings-and-vector-search/02-choosing-and-evaluating-embeddings.md)
* [ANN Algorithms (HNSW, IVF-PQ, DiskANN)](06-embeddings-and-vector-search/03-ann-algorithms-hnsw-ivf-diskann.md)
* [Vector Databases & Hybrid Engines](06-embeddings-and-vector-search/04-vector-databases-and-hybrid-engines.md)
* [Production Embedding & Migration Pipelines](06-embeddings-and-vector-search/05-production-embedding-and-migration-pipelines.md)

## 07 — RAG Systems

* [RAG Architecture & When to Use It](07-rag-systems/01-rag-architecture-and-when-to-use-it.md)
* [Ingestion, Parsing & Chunking](07-rag-systems/02-ingestion-parsing-and-chunking.md)
* [Hybrid Search & Reranking (BM25, RRF, Cross-Encoders)](07-rag-systems/03-hybrid-search-and-reranking.md)
* [Query Transformation & Conversational RAG](07-rag-systems/04-query-transformation-and-conversational-rag.md)
* [Agentic RAG, CRAG & Self-RAG](07-rag-systems/05-agentic-rag-crag-and-self-rag.md)
* [GraphRAG & Multimodal RAG](07-rag-systems/06-graphrag-and-multimodal-rag.md)
* [Citations, Grounding & ACL Security](07-rag-systems/07-citations-grounding-and-acl-security.md)
* [Evaluating & Debugging RAG](07-rag-systems/08-evaluating-and-debugging-rag.md)

## 08 — Tool Use & Interoperability Protocols

* [Function Calling & Execute-Respond Loop](08-tool-use-and-protocols/01-function-calling-and-execute-respond-loop.md)
* [Designing Tool Schemas & Scaling Tools](08-tool-use-and-protocols/02-designing-tool-schemas-and-tool-scaling.md)
* [Model Context Protocol (MCP)](08-tool-use-and-protocols/03-model-context-protocol-mcp.md)
* [Production MCP Transports & Security](08-tool-use-and-protocols/04-production-mcp-transports-and-security.md)
* [Agent2Agent (A2A) & Agent Protocols](08-tool-use-and-protocols/05-a2a-and-agent-protocols.md)

## 09 — Agents & Agentic Systems

* [Workflows vs Agents & Orchestration Patterns](09-agents-and-agentic-systems/01-workflows-vs-agents-and-orchestration-patterns.md)
* [Agent Reasoning Loops (ReAct, Plan-Execute, Reflection, ToT)](09-agents-and-agentic-systems/02-agent-reasoning-loops.md)
* [Agent Memory Systems](09-agents-and-agentic-systems/03-agent-memory-systems.md)
* [Multi-Agent Architectures](09-agents-and-agentic-systems/04-multi-agent-architectures.md)
* [Agent Frameworks & Durable Execution](09-agents-and-agentic-systems/05-agent-frameworks-and-durable-execution.md)
* [Specialized Agents (Coding, Deep Research, Computer Use)](09-agents-and-agentic-systems/06-specialized-agents-coding-research-computer-use.md)
* [Agent Reliability, Debugging & HITL](09-agents-and-agentic-systems/07-agent-reliability-debugging-and-hitl.md)

## 10 — Fine-Tuning, Distillation & Model Merging

* [When to Fine-Tune Decision Framework](10-fine-tuning-and-adaptation/01-when-to-fine-tune-decision-framework.md)
* [Fine-Tuning Data Engineering & Synthetic Data](10-fine-tuning-and-adaptation/02-fine-tuning-data-engineering-and-synthetic-data.md)
* [LoRA, QLoRA & PEFT Mechanics](10-fine-tuning-and-adaptation/03-lora-qlora-and-peft-mechanics.md)
* [Applied Preference & RL Fine-Tuning](10-fine-tuning-and-adaptation/04-applied-preference-and-rl-fine-tuning.md)
* [Knowledge Distillation & Model Merging](10-fine-tuning-and-adaptation/05-knowledge-distillation-and-model-merging.md)
* [Evaluating & Serving Fine-Tuned Models](10-fine-tuning-and-adaptation/06-evaluating-and-serving-fine-tuned-models.md)

## 11 — Inference Optimization, Serving & AI Infrastructure

* [Inference Physics (Prefill, Decode & Roofline)](11-inference-serving-and-ai-infra/01-inference-physics-prefill-decode-and-roofline.md)
* [Serving Engines, PagedAttention & Batching](11-inference-serving-and-ai-infra/02-serving-engines-paged-attention-and-batching.md)
* [Speculative Decoding, Disaggregated P/D & Multi-LoRA](11-inference-serving-and-ai-infra/03-speculative-decoding-and-advanced-serving.md)
* [Quantization & Model Compression](11-inference-serving-and-ai-infra/04-quantization-and-model-compression.md)
* [GPU Hardware, Interconnects & Parallelism](11-inference-serving-and-ai-infra/05-gpu-hardware-interconnects-and-parallelism.md)
* [Distributed Serving, Prefix Routing & Multi-Tenancy](11-inference-serving-and-ai-infra/06-distributed-serving-routing-and-multi-tenancy.md)
* [Serving Economics & Capacity Planning](11-inference-serving-and-ai-infra/07-serving-economics-and-capacity-planning.md)

## 12 — AI System Architecture, Optimization & LLMOps

* [AI Application Architecture & Gateway Pattern](12-ai-architecture-and-llmops/01-ai-application-architecture-and-gateway.md)
* [Caching Strategies for LLMs](12-ai-architecture-and-llmops/02-caching-strategies-for-llms.md)
* [Cost Modeling, Model Routing & Cascades](12-ai-architecture-and-llmops/03-cost-modeling-model-routing-and-cascades.md)
* [Latency Engineering & AI UX](12-ai-architecture-and-llmops/04-latency-engineering-and-ai-ux.md)
* [CI/CD, Rollouts & Prompt Lifecycle](12-ai-architecture-and-llmops/05-cicd-rollouts-and-prompt-lifecycle.md)
* [Observability, Tracing & Incident Response](12-ai-architecture-and-llmops/06-observability-tracing-and-incident-response.md)
* [Full-Stack AI App: Streaming API & React UI](12-ai-architecture-and-llmops/07-full-stack-ai-app-streaming-and-react-ui.md)

## 13 — Evaluation & Error Analysis

* [Eval-Driven Development](13-evaluation-and-error-analysis/01-eval-driven-development.md)
* [Eval Datasets & Error Analysis](13-evaluation-and-error-analysis/02-eval-datasets-and-error-analysis.md)
* [LLM-as-a-Judge & Calibration](13-evaluation-and-error-analysis/03-llm-as-a-judge-and-calibration.md)
* [Eval Frameworks & Agent Benchmarks](13-evaluation-and-error-analysis/04-eval-frameworks-and-agent-benchmarks.md)
* [Online Evaluation & Experimentation](13-evaluation-and-error-analysis/05-online-evaluation-and-experimentation.md)

## 14 — Safety, Security & Governance

* [Prompt Injection & Jailbreaks](14-safety-security-and-governance/01-prompt-injection-and-jailbreaks.md)
* [Agent Security, Sandboxing & the Lethal Trifecta](14-safety-security-and-governance/02-agent-security-sandboxing-and-lethal-trifecta.md)
* [Hallucination Detection & Mitigation](14-safety-security-and-governance/03-hallucination-detection-and-mitigation.md)
* [Guardrails Architecture & Red Teaming](14-safety-security-and-governance/04-guardrails-architecture-and-red-teaming.md)
* [Compliance, Privacy & Governance](14-safety-security-and-governance/05-compliance-privacy-and-governance.md)

## 15 — Multimodal & Voice AI

* [Vision-Language Models & Document AI](15-multimodal-and-voice-ai/01-vision-language-models-and-document-ai.md)
* [Image & Video Generation & Understanding](15-multimodal-and-voice-ai/02-image-and-video-generation-and-understanding.md)
* [Audio, Speech & Native Multimodal](15-multimodal-and-voice-ai/03-audio-speech-and-native-multimodal.md)
* [Real-Time Voice Agents](15-multimodal-and-voice-ai/04-real-time-voice-agents.md)

## 16 — AI System Design Cases

* [AI System Design Framework & Math](16-ai-system-design-cases/01-ai-system-design-framework-and-math.md)
* [Case: Enterprise ACL-Aware RAG Assistant](16-ai-system-design-cases/02-case-enterprise-acl-rag-assistant.md)
* [Case: Customer Support & Action Agent](16-ai-system-design-cases/03-case-customer-support-and-action-agent.md)
* [Case: AI Coding Assistant & Sandboxed Agent](16-ai-system-design-cases/04-case-ai-coding-assistant-and-agent.md)
* [Case: Real-Time Voice Agent](16-ai-system-design-cases/05-case-real-time-voice-agent.md)
* [Case: Multi-Tenant LLM Inference Platform](16-ai-system-design-cases/06-case-multi-tenant-llm-inference-platform.md)
* [Case: Document Extraction & Multimodal Pipeline](16-ai-system-design-cases/07-case-document-extraction-and-multimodal-pipeline.md)

## 17 — Interview Prep Battle Pack

* [Master Interview Question Bank](17-interview-prep/01-master-interview-question-bank.md)
* [Tradeoffs & Comparisons Matrix](17-interview-prep/02-tradeoffs-and-comparisons-matrix.md)
* [Coding Interview Patterns](17-interview-prep/03-coding-interview-patterns.md)
* [Behavioral & Project Storytelling](17-interview-prep/04-behavioral-and-project-storytelling.md)
* [Pre-Interview Checklist](17-interview-prep/05-pre-interview-checklist.md)
* [Hiring-Manager Round & Resume Defense](17-interview-prep/06-hiring-manager-round-and-resume-defense.md)
* [Senior AI Engineer Coverage Map](17-interview-prep/07-senior-ai-engineer-coverage-map.md)
* [Revision Question Bank](17-interview-prep/question-bank/README.md)
  * [1. DSA & Coding](17-interview-prep/question-bank/01-dsa-and-coding.md)
  * [2. Python & Backend](17-interview-prep/question-bank/02-python-and-backend.md)
  * [3. ML Fundamentals](17-interview-prep/question-bank/03-ml-fundamentals.md)
  * [4. Deep Learning](17-interview-prep/question-bank/04-deep-learning.md)
  * [5. LLMs](17-interview-prep/question-bank/05-llms.md)
  * [6. RAG & Agents](17-interview-prep/question-bank/06-rag-and-agents.md)
  * [7. MLOps & LLMOps](17-interview-prep/question-bank/07-mlops-and-llmops.md)
  * [8. ML & LLM System Design](17-interview-prep/question-bank/08-system-design.md)
  * [9. Behavioural](17-interview-prep/question-bank/09-behavioural.md)

## 18 — How LLMs Are Trained

* [How LLMs Are Trained](18-how-llms-are-trained/README.md)
* [From N-grams to the First Pretrained Transformers](18-how-llms-are-trained/01-from-ngrams-to-the-first-pretrained-transformers.md)
* [GPT-3, Scaling Laws, and the Base Model](18-how-llms-are-trained/02-gpt3-scaling-laws-and-the-base-model.md)
* [Instruction Tuning and RLHF](18-how-llms-are-trained/03-instruction-tuning-and-rlhf.md)
* [Open Recipes, DPO, and Data Quality](18-how-llms-are-trained/04-open-recipes-dpo-and-data-quality.md)
* [Reasoning RL and Distillation](18-how-llms-are-trained/05-reasoning-rl-and-distillation.md)
* [The Training Stack through 2026](18-how-llms-are-trained/06-the-training-stack-through-2026.md)
* [From the 2017 Transformer to the First LLM Blocks](18-how-llms-are-trained/07-from-the-2017-transformer-to-the-first-blocks.md)
* [The Modern Dense Decoder](18-how-llms-are-trained/08-the-modern-dense-decoder.md)
* [Attention, MoE, and Hybrid Blocks](18-how-llms-are-trained/09-attention-moe-and-hybrid-blocks.md)
* [Where Model Performance Can Still Improve](18-how-llms-are-trained/10-where-performance-can-still-improve.md)

## Labs — Runnable Coding From Scratch

* [Labs Overview](labs/README.md)
