---
module: "AI Engineering"
topic: "RAG Systems"
subtopic: "Module overview"
prerequisites: ["../04-embeddings-and-vector-search/README.md"]
difficulty: "intermediate"
tags: [rag, retrieval, module-index]
status: unread
---
# Module 05: RAG Systems

Retrieval-augmented generation is the most common way to make an LLM answer from data it was never trained on. It is also the place where most "the demo worked, production did not" stories happen, because a RAG system is really two systems (an offline ingestion pipeline and an online query pipeline) with an LLM bolted to the end. This module teaches you to build, secure, and debug both halves.

## Lessons

| # | Lesson | You will learn |
|---|---|---|
| 01 | [RAG architecture and when to use it](01-rag-architecture-and-when-to-use-it.md) | Offline vs online paths; RAG vs fine-tuning vs long context with cost math |
| 02 | [Ingestion, parsing and chunking](02-ingestion-parsing-and-chunking.md) | Connectors, CDC, idempotent upserts, layout-aware parsing, chunking strategies |
| 03 | [Hybrid search and reranking](03-hybrid-search-and-reranking.md) | BM25 by hand, RRF, cross-encoders, ColBERT, latency budgets |
| 04 | [Query transformation and conversational RAG](04-query-transformation-and-conversational-rag.md) | Routing, rewriting, multi-query, HyDE, step-back, condensation |
| 05 | [Agentic RAG, CRAG and Self-RAG](05-agentic-rag-crag-and-self-rag.md) | Adaptive & corrective RAG routing, CRAG, Self-RAG, bounded multi-hop loops |
| 06 | [GraphRAG and multimodal RAG](06-graphrag-and-multimodal-rag.md) | Knowledge graphs, community summaries, tables, charts, ColPali |
| 07 | [Citations, grounding and ACL security](07-citations-grounding-and-acl-security.md) | Context assembly, verifiable citations, abstention, permission filtering |
| 08 | [Evaluating and debugging RAG](08-evaluating-and-debugging-rag.md) | RAGAS metrics, component evals, a failure-triage playbook |

## How to read this module

Read 01 to 03 in order: they are the spine of every RAG system. Lessons 04 to 06 are techniques you add when measurements show a specific failure. Lesson 07 is mandatory before anything touches real user data. Lesson 08 is the loop that tells you which of the others you need.

Hands-on: [labs/04_hybrid_bm25_rrf_rag.py](../labs/04_hybrid_bm25_rrf_rag.py) builds a hybrid retriever with BM25, dense search, RRF, and citations from scratch, and [labs/06_eval_harness.py](../labs/06_eval_harness.py) implements decoupled retrieval and judge-calibration metrics.

## Prerequisites

- **Previous module:** [Module 04: Embeddings and Vector Search](../04-embeddings-and-vector-search/README.md) (you should know what an embedding is, how ANN indexes trade recall for speed, and how a vector database filters), building on [Module 03: Prompt and Context Engineering](../03-prompt-and-context-engineering/README.md).

## Where to next

- **Next module:** [Module 06: Tool Use and Protocols](../06-tool-use-and-protocols/README.md) turns retrieval and APIs into validated tool contracts and MCP servers, leading into [Module 07: Agents and Agentic Systems](../07-agents-and-agentic-systems/README.md).
- **Further ahead:** Systematic evaluation beyond RAG lives in [Module 14: Evaluation and Error Analysis](../14-evaluation-and-error-analysis/README.md), and production security and guardrails live in [Module 15: Safety, Security and Governance](../15-safety-security-and-governance/README.md).

The lesson sequence in this module is the maintained RAG treatment.
