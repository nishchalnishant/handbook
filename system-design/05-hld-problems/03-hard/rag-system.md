---
module: "System Design / HLD Problems"
topic: "Design a RAG System"
subtopic: "Ingestion pipeline, tenant-sharded vector indexes, hybrid retrieval funnel, freshness and capacity sizing"
prerequisites: ["../../04-advanced-topics/03-internals/09-elasticsearch-internals.md", "../../02-building-blocks/03-data-partitioning/01-sharding.md"]
difficulty: "advanced"
tags: ["rag", "vector-db", "hnsw", "hybrid-search", "multi-tenant", "hld"]
status: "unread"
---

# Design a RAG System (Retrieval-Augmented Generation)

```mermaid
flowchart LR
    U["User"] -->|"POST /query"| Q["Query Service"]
    Q -->|"embed query"| E["Embedding Service"]
    Q -->|"dense ANN (top 50)"| V["Vector Index (per-tenant shard)"]
    Q -->|"BM25 (top 50)"| S["Search Index (Elasticsearch)"]
    Q -->|"RRF fuse to 20, rerank to 5"| R["Cross-Encoder Reranker"]
    R --> L["LLM Gateway"]
    L -->|"stream answer + citations"| U
    D["Document Upload"] --> K["Queue (Kafka)"]
    K --> W["Ingestion Workers: parse, chunk, embed"]
    W --> V
    W --> S
    W --> M["Metadata Store (PostgreSQL) + Blob Store (S3)"]
```

This lesson treats RAG as a systems problem: pipelines, shards, QPS, and freshness. The RAG internals (chunking theory, reranker training, evaluation, ACL-aware retrieval) are covered in [ai-engineering RAG systems](../../../ai-engineering/05-rag-systems/README.md); the fully worked enterprise case is [Case: Enterprise ACL RAG Assistant](../../../ai-engineering/17-ai-system-design-cases/02-case-enterprise-acl-rag-assistant.md).

## 1. The Problem & Intuition

This lesson reuses two earlier ideas: [sharding](../../02-building-blocks/03-data-partitioning/01-sharding.md) (here by tenant) and the segment-and-merge write path of [Elasticsearch internals](../../04-advanced-topics/03-internals/09-elasticsearch-internals.md). An LLM alone answers from frozen training data. It knows nothing about your Q3 earnings report, cannot cite a source, and will confidently invent an answer when it does not know. RAG fixes this by retrieving relevant passages from a private corpus at query time and placing them in the prompt.

**Functional requirements.** Ingest documents (PDF, Word, HTML, code); retrieve the top-K relevant chunks for a natural-language question; generate an answer with citations; isolate tenants; support delete and update; combine dense (embedding) and sparse (BM25) retrieval; rerank.

**Non-functional requirements.** Per tenant up to 100M chunks; 10M queries/day platform-wide; retrieval under 200 ms, end-to-end (including LLM) under 5 s to first useful answer; a new document searchable within 30 s; cross-tenant leakage is a critical failure, not a bug.

**Why the naive design breaks.** The obvious design is "embed the query, scan all vectors, stuff the top results into the prompt."

- Exact scan of 100M vectors of 1,536 dimensions costs 100M x 1,536 = 153.6 billion multiply-adds per query. At 1,000 retrieval QPS that is impossible, so you need approximate nearest-neighbor (ANN) search.
- One vector per chunk cannot represent a multi-topic chunk. Large chunks give mushy embeddings; small chunks lose context. Retrieval quality is capped by chunking.
- Dense search misses exact tokens (error codes, SKUs); BM25 misses paraphrases. Neither alone is enough.
- A shared index with a tenant filter applied after ANN search both leaks risk and wrecks recall, because the filter removes most of the candidates the graph returned.
- LLM generation (hundreds of ms to seconds) dominates latency, so retrieval must be cheap and the context short.

## 2. First-Principles Mechanics

### Data model and API

| Entity | Key fields |
|---|---|
| `Document` | doc_id, tenant_id, title, source_url, mime_type, content_hash, version, created_at |
| `Chunk` | chunk_id, doc_id, tenant_id, text, chunk_index, token_count, parent_id, embedding_model |
| `Embedding` | chunk_id, vector (float32[1536]), model_version |
| `QueryLog` | query_id, tenant_id, user_id, retrieved_chunk_ids, latency_ms |

The API is asynchronous on write (`POST /documents` returns `202` with a status resource) and synchronous or streamed on read (`POST /query`). Deletion must remove chunks from both the vector and the BM25 index.

### Ingestion pipeline

Upload goes to blob storage and a Kafka topic keyed by `tenant_id`. Workers parse, chunk, embed, and write to the vector index, the BM25 index, and the metadata store. Queue-based ingestion absorbs bursts (a customer bulk-uploading 1M PDFs must not starve queries) and gives replay for re-embedding. Chunking choices, in rising cost and quality:

- Fixed-size with overlap (about 512 tokens, 50 overlap): simple, splits mid-sentence.
- Recursive splitting on paragraph, line, sentence, then word boundaries.
- Semantic chunking: split where cosine similarity between consecutive sentences drops.
- Small-to-big (parent-document): retrieve on small precise units, hand the LLM the larger parent window. This decouples search granularity from reading granularity.
- Metadata enrichment: prepend title and section heading so "it increased 40%" is self-describing.

See [ingestion, parsing and chunking](../../../ai-engineering/05-rag-systems/02-ingestion-parsing-and-chunking.md) for depth.

### Index sharding and ANN

HNSW is a layered proximity graph: enter at the sparse top layer, greedily descend toward the query, return the nearest at layer 0. Three knobs: `M` (edges per node; memory and recall; fixed at build), `ef_construction` (build quality), `ef_search` (per-query recall vs tail latency). HNSW is approximate and mutation-hostile: deletes leave tombstones that degrade the graph, so churny corpora need periodic rebuilds or compaction. Filtering after traversal disconnects the navigable graph, which is why the standard pattern is **one index (or namespace) per tenant**, and for large tenants, a tenant split into N shards queried in parallel with a merge of the top-K from each. Shard-per-tenant is both the security boundary and the way to keep each graph dense. Small tenants are packed many-per-node.

### Retrieval as a cost-ordered funnel

| Stage | Candidates in -> out | Cost per item | Purpose |
|---|---|---|---|
| Dense ANN (HNSW) | 100M -> 50 | microseconds | recall on paraphrase |
| BM25 | 100M -> 50 | microseconds | recall on exact tokens |
| RRF fusion | 100 -> 20 | negligible | combine non-comparable scores by rank |
| Cross-encoder rerank | 20 -> 5 | about 5-50 ms (batched on GPU) | precision via joint query-chunk attention |
| LLM generation | 5 chunks -> answer | hundreds of ms to seconds | grounded answer + citations |

Reciprocal Rank Fusion scores each document as the sum of 1/(k + rank) across retrievers (k = 60). It is used instead of score blending because BM25 scores and cosine similarities live on different scales while ranks are comparable. Details: [hybrid search and reranking](../../../ai-engineering/05-rag-systems/03-hybrid-search-and-reranking.md).

### Freshness and updates

Freshness within 30 s means the write path must be near-real-time: embed in small batches, write to a small mutable "delta" index that is searched alongside the large immutable main index, and periodically merge (the same segment idea as [Elasticsearch internals](../../04-advanced-topics/03-internals/09-elasticsearch-internals.md)). On document edit, hash each chunk's content; re-embed only chunks whose hash changed and tombstone the removed ones. An embedding model upgrade is a full re-index: write to a new versioned index and swap an alias, never mix vectors from two models in one index.

### Caching and overload

Three caches pay for themselves. An embedding cache keyed by normalized query text skips the 5 ms embed call for repeated questions. A retrieval-result cache keyed by (tenant, query hash, index version) skips ANN, BM25 and rerank, and is invalidated for free by bumping the index version on any write. A semantic answer cache (nearest previous query above a similarity threshold) saves LLM cost but is the riskiest: it must be scoped per tenant and per ACL group, or it becomes a leak path. See [Caching Layer](../../02-building-blocks/02-performance/01-caching-layer.md) and [Caching Strategies for LLMs](../../../ai-engineering/13-ai-architecture-and-llmops/02-caching-strategies-for-llms.md). When the reranker or LLM gateway saturates, degrade in order (skip rerank, shrink K, smaller model) before rejecting, following [Overload Control and Timeouts](../../03-scaling/06-overload-control-and-timeouts.md).

### Isolation and access control

Tenant routing happens at the gateway from the authenticated identity, never from a request parameter. Within a tenant, document-level ACLs are enforced as a pre-filter on retrieval metadata, with details in [citations, grounding and ACL security](../../../ai-engineering/05-rag-systems/07-citations-grounding-and-acl-security.md) and the [enterprise ACL case](../../../ai-engineering/17-ai-system-design-cases/02-case-enterprise-acl-rag-assistant.md).

## 3. Worked Numerical / Trace Example

**Platform-level query load.** 10M queries/day / 86,400 s = about 116 QPS average. Peak at 5x = about 580 QPS. The 1,000 retrieval-TPS target leaves headroom for the dense + sparse fan-out (each user query issues 2 retrieval calls, so 580 queries/s is about 1,160 retrieval calls/s at peak).

**Vector storage for one large tenant (100M chunks).**
- Raw float32: 100M x 1,536 x 4 B = 614 GB.
- int8 scalar quantization: 100M x 1,536 x 1 B = 154 GB.
- HNSW graph overhead (M = 32, layer-0 holds up to 2M = 64 links x 4 B = 256 B/node, plus upper layers): about 100M x 300 B = 30 GB. The graph is small relative to the vectors; the vectors dominate memory.
- Total float32 HNSW: about 644 GB, which is 11 nodes of 64 GB RAM, or with int8 about 184 GB across 3-4 nodes (keep full-precision vectors on SSD for rescoring the top candidates).
- Product quantization (e.g. 192 bytes/vector): 100M x 192 B = 19 GB, at a recall cost of a few points; the compressed index fits on one node.

**Medium tenant example (10M documents).** About 2.5 chunks per document = 25M chunks. Raw: 25M x 1,536 x 4 B = 154 GB; int8 = 38 GB, fits on one 64 GB node with room for the graph.

**Initial indexing time.** 25M chunks x 100 tokens = 2.5B tokens. At 10M tokens/min of embedding throughput, that is 250 min. Parallelizing across 10 embedding workers cuts it to 25 min.

**Incremental load.** 1,000 new documents/day x 4 chunks = 4,000 chunks/day. At 100 ms each serial that is 400 s = 6.7 min/day, trivial.

**Latency budget (target under 5 s end to end).**

```text
query embedding (self-hosted)     ~ 5 ms
dense ANN + BM25 in parallel      ~ 20 ms   (slower of the two)
RRF fusion                        ~ 1 ms
cross-encoder rerank (20 pairs)   ~ 50 ms   (one batched GPU call)
prompt build                      ~ 2 ms
LLM time-to-first-token           ~ 400 ms
-----------------------------------------
retrieval portion                 ~ 80 ms   (under 200 ms target)
first token to user               ~ 480 ms; full 300-token answer streams in ~ 3 s
```

Reranking 20 pairs serially at 50 ms each would be 1 s; batching them into one GPU forward pass is what keeps it near 50 ms.

**Context budget.** 5 chunks x 200 tokens = 1,000 retrieved tokens + 500 system prompt + 200 question + 500 response = 2,200 tokens, far below modern context limits, so the real limit on K is answer quality and cost, not window size.

## 4. Minimal Code / Config / Execution Pattern

API schema:

```http
POST /api/v1/documents
{ "title": "Q3 Earnings Report", "content_url": "s3://bucket/q3.pdf", "metadata": {"source": "internal"} }
-> 202 { "doc_id": "d123", "status": "processing" }

GET /api/v1/documents/d123
-> 200 { "doc_id": "d123", "status": "indexed", "chunk_count": 48 }

POST /api/v1/query
{ "question": "What was Q3 revenue growth?", "top_k": 5, "hybrid_weight": 0.7 }
-> 200 { "answer": "Revenue grew 23% YoY...", "citations": [ { "chunk_id": "c456", "doc_title": "Q3 Earnings Report", "page": 4 } ] }

DELETE /api/v1/documents/d123
-> 200 { "deleted_chunks": 48 }
```

Metadata store DDL:

```sql
CREATE TABLE documents (
  doc_id       UUID PRIMARY KEY,
  tenant_id    UUID NOT NULL,
  title        TEXT NOT NULL,
  content_hash CHAR(64) NOT NULL,
  version      INT NOT NULL DEFAULT 1,
  status       TEXT NOT NULL,
  created_at   TIMESTAMPTZ NOT NULL DEFAULT now()
);
CREATE INDEX idx_documents_tenant ON documents (tenant_id, created_at DESC);

CREATE TABLE chunks (
  chunk_id    UUID PRIMARY KEY,
  doc_id      UUID NOT NULL REFERENCES documents(doc_id) ON DELETE CASCADE,
  tenant_id   UUID NOT NULL,
  chunk_index INT NOT NULL,
  text        TEXT NOT NULL,
  text_hash   CHAR(64) NOT NULL,
  parent_id   UUID,
  UNIQUE (doc_id, chunk_index)
);
CREATE INDEX idx_chunks_hash ON chunks (doc_id, text_hash);
```

Core retrieval funnel and incremental re-embedding:

```python
import hashlib
from collections import defaultdict

def rrf_fuse(dense_ids, sparse_ids, k=60, top_n=20):
    scores = defaultdict(float)
    for rank, cid in enumerate(dense_ids):
        scores[cid] += 1.0 / (k + rank + 1)
    for rank, cid in enumerate(sparse_ids):
        scores[cid] += 1.0 / (k + rank + 1)
    return sorted(scores, key=lambda c: -scores[c])[:top_n]

def retrieve(tenant, query, embed, dense_index, sparse_index, reranker, top_k=5):
    qvec = embed(query)
    dense = dense_index[tenant].search(qvec, k=50, ef_search=100)
    sparse = sparse_index.search(tenant, query, k=50)
    candidates = rrf_fuse(dense, sparse, top_n=20)
    return reranker.rerank(query, candidates)[:top_k]

def changed_chunks(old_hashes, new_chunks):
    """Return chunks that must be re-embedded and hashes to tombstone."""
    new_hashes = {hashlib.sha256(t.encode()).hexdigest(): t for t in new_chunks}
    to_embed = [t for h, t in new_hashes.items() if h not in old_hashes]
    to_delete = [h for h in old_hashes if h not in new_hashes]
    return to_embed, to_delete
```

## 5. Failure Modes, Tradeoffs & Reality

| Failure Mode | Symptom | Root Cause | Fix |
|---|---|---|---|
| Cross-tenant leak | Tenant A sees B's passage | Tenant filter applied in app code or after ANN | Per-tenant index/namespace, tenant from auth token, test with canary documents |
| Low recall after filtering | Relevant docs missing for ACL-restricted users | Post-filtering a shared HNSW graph | Pre-filter or per-tenant/ACL-partitioned indexes; raise `ef_search` |
| Stale answers | Edited doc still returns old text | Re-embed lag, no tombstones | Delta index, content-hash diffing, delete from both indexes |
| Graph degradation | Recall slowly drops, latency creeps | Tombstones accumulate under churn | Scheduled compaction/rebuild with alias swap |
| Embedding model mismatch | Garbage retrieval after upgrade | Mixed vectors from two models | Versioned index, full re-embed, atomic alias switch |
| Reranker bottleneck | p99 spikes at peak | Serial cross-encoder calls | Batch pairs, limit candidates to 20, autoscale GPU pool |
| Hallucinated citations | Answer cites unsupported text | LLM not constrained to retrieved chunks | Citation-grounded prompting, verify quotes against chunks |
| Ingestion starvation | Queries slow during bulk upload | Shared embedding capacity | Separate queue/priority and worker pool for bulk vs interactive |

**What breaks first in practice.** Quality, not scale. Teams size the vector store carefully and then discover that bad parsing (tables flattened, scanned PDFs without OCR) and bad chunking cap answer quality long before QPS matters. The second thing is the freshness path: the 30 s SLA breaks when a bulk import floods the embedding workers, which is why interactive and bulk ingestion need separate queues. Evaluation (retrieval hit rate, faithfulness) must be wired in from day one; see [evaluating and debugging RAG](../../../ai-engineering/05-rag-systems/08-evaluating-and-debugging-rag.md).

## 6. Interview Angles

**[Easy] Why chunk documents instead of embedding them whole?**
A single fixed-length vector averages the topics in its text, so a large document matches everything weakly and a query about one paragraph retrieves the whole document. Chunks of a few hundred tokens give precise matches and fit the context budget. Overlap prevents losing facts that straddle a boundary.
**Cross-questions to expect:** How do you pick chunk size? What is small-to-big retrieval?
**Trap:** Saying "bigger chunks give more context so they are always better."

**[Medium] Why hybrid retrieval, and why RRF rather than adding the scores?**
Dense and sparse retrievers fail on disjoint queries (paraphrase versus exact tokens like SKUs), so fusing covers both. BM25 scores and cosine similarities are on incomparable scales, so blending requires fragile normalization; RRF only uses ranks, needs no tuning, and degrades gracefully.
**Cross-questions to expect:** When would a weighted blend win? Where does the reranker fit and what does it cost?
**Trap:** Describing the cross-encoder as a retrieval stage; it is too expensive to run on the corpus and only rescores about 20 survivors.

**[Hard] Design multi-tenant isolation for 10,000 tenants where a few have 100M chunks and most have 10K.**
Route by tenant from the authenticated identity. Large tenants get dedicated HNSW shards queried in parallel with a top-K merge; small tenants are packed into shared nodes but still have separate namespaces or indexes so no query ever traverses another tenant's graph. Avoid a shared graph with a post-filter: it hurts recall and is a leak risk. Within a tenant, apply ACLs as a pre-filter on metadata. Rebalancing moves a tenant's index by snapshot plus alias swap.
**Cross-questions to expect:** How do you handle a tenant that grows 100x? Noisy neighbors on shared nodes? Per-tenant encryption keys? Deleting a tenant (GDPR)?
**Trap:** Proposing a single global index with `WHERE tenant_id = ?` filtering after the ANN search.

**[Hard] A document is edited. How do you keep search fresh without re-embedding everything, and what happens on an embedding-model upgrade?**
Hash each chunk; re-embed only changed chunks, write them to the delta index, tombstone removed chunks in both the vector and BM25 index, and let the background merge fold the delta into main. A model upgrade changes the vector space, so build a fresh versioned index from the stored chunk text, dual-run for evaluation, then atomically switch the alias.
**Cross-questions to expect:** How do you handle a chunk-boundary shift after an insert in the middle? How long can the delta grow before queries slow?
**Trap:** Mixing old and new model vectors in one index.

## 7. Takeaways & Connections

- RAG is a cost-ordered funnel: cheap high-recall ANN + BM25, rank-based fusion, then an expensive cross-encoder on about 20 survivors.
- Vectors, not the HNSW graph, dominate memory; quantization and tiering (int8 in RAM, float32 on SSD) are the main capacity levers.
- Shard by tenant: it is both the security boundary and what keeps each graph dense and fast.
- Freshness comes from a delta index plus content-hash diffing; embedding upgrades are full re-index with alias swap.
- Chunking and parsing quality, not QPS, usually cap answer quality.

Related: [RAG systems module](../../../ai-engineering/05-rag-systems/README.md) · [RAG architecture and when to use it](../../../ai-engineering/05-rag-systems/01-rag-architecture-and-when-to-use-it.md) · [Enterprise ACL RAG case](../../../ai-engineering/17-ai-system-design-cases/02-case-enterprise-acl-rag-assistant.md) · [Elasticsearch internals](../../04-advanced-topics/03-internals/09-elasticsearch-internals.md) · [Index structures](../../04-advanced-topics/03-internals/01-index-structures.md) · [Sharding](../../02-building-blocks/03-data-partitioning/01-sharding.md) · [Caching layer](../../02-building-blocks/02-performance/01-caching-layer.md) · [Message brokers](../../02-building-blocks/04-coordination/01-message-brokers.md) · [LLM chat system](llm-chat-system.md) · [ML System Design Framework](../04-ml-systems/01-ml-system-design-framework.md) · [Overload control](../../03-scaling/06-overload-control-and-timeouts.md) · [Typeahead search](../02-medium/typeahead-search.md) · [HLD template](../../07-interview-templates/01-frameworks/01-hld-template.md) · [Capacity estimation](../../07-interview-templates/02-cheat-sheets/02-capacity-estimation.md)
