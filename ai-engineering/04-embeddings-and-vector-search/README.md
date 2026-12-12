---
module: "AI Engineering"
topic: "Embeddings and Vector Search"
subtopic: "Module overview"
prerequisites: ["../08-transformer-and-nlp-foundations/02-tokenization-deep-dive.md", "../08-transformer-and-nlp-foundations/03-self-attention-and-multi-head-attention.md"]
difficulty: "intermediate"
tags: ["module-overview", "embeddings", "ann", "hnsw", "vector-databases"]
status: "unread"
---
# Module 04: Embeddings and Vector Search

Every retrieval system you will build in this handbook rests on one trick: turn text into a point in space so that "similar meaning" becomes "small distance". This module teaches that trick from the loss function that creates the space, through the index structures that search it in milliseconds, to the operational work of keeping a billion-vector index alive when the embedding model changes.

You will learn how contrastive training shapes an embedding model, how to pick and evaluate one without trusting a leaderboard blindly, how HNSW, IVF-PQ and DiskANN trade recall for latency and RAM, how the major vector databases differ (and where filtering silently breaks recall), and how to run re-embedding migrations with zero downtime.

| Lesson | What it covers | Difficulty |
|---|---|---|
| [01 Embedding fundamentals and training](01-embedding-fundamentals-and-training.md) | Contrastive learning, InfoNCE and temperature, negatives, pooling, Matryoshka, cosine vs dot vs L2 | intermediate |
| [02 Choosing and evaluating embeddings](02-choosing-and-evaluating-embeddings.md) | Four-axis selection, prefixes and instructions, MTEB caveats, Recall@k, MRR, nDCG | intermediate |
| [03 ANN algorithms: HNSW, IVF, DiskANN](03-ann-algorithms-hnsw-ivf-diskann.md) | Why exact search stops scaling, graph and cluster indexes, PQ compression math, tradeoff table | advanced |
| [04 Vector databases and hybrid engines](04-vector-databases-and-hybrid-engines.md) | pgvector, Qdrant, Weaviate, Milvus, Pinecone, Chroma, FAISS, OpenSearch; filtering; quantization and rescoring | intermediate |
| [05 Production embedding and migration pipelines](05-production-embedding-and-migration-pipelines.md) | Storage math, batching, cache keys, blue/green re-indexing | advanced |

## Prerequisites and next module

- **Previous module:** [03 - Prompt and Context Engineering](../03-prompt-and-context-engineering/README.md) (see also [Tokenization](../08-transformer-and-nlp-foundations/02-tokenization-deep-dive.md) and [Self-Attention](../08-transformer-and-nlp-foundations/03-self-attention-and-multi-head-attention.md) for encoder internals).
- **Next module:** [05 - RAG Systems](../05-rag-systems/README.md), which uses everything here as its retrieval layer.
