---
module: "04 — Embeddings & Vector Search"
topic: "Vector Databases & Hybrid Engines"
subtopic: "Engine Tradeoffs, Pre- vs Post-Filtering Selectivity Traps, and Scalar/Binary Quantization"
prerequisites:
  - "03-ann-algorithms-hnsw-ivf-diskann.md"
difficulty: "intermediate"
tags:
  - "vector-databases"
  - "pgvector"
  - "qdrant"
  - "metadata-filtering"
  - "quantization"
  - "hybrid-search"
status: "unread"
---
# Vector Databases & Hybrid Engines

```mermaid
flowchart LR
    Q["Query + Filter (tenant=acme, year>=2025)"] --> P{"Filter Strategy?"}
    P -->|"Post-Filter"| PF1["ANN Top-K"] --> PF2["Drop Non-Matching -> < K Results (Trap)"]
    P -->|"Pre-Filter (Small Subset)"| PR1["Bitmap via Payload Index"] --> PR2["Exact Scan on Matching IDs"]
    P -->|"In-Graph Filtered HNSW"| IG1["Traverse Graph Skipping Filtered Nodes"] --> IG2["Oversample Quantized (int8/1-bit) -> Full Rescore -> Top-K"]
```

## 1. The Problem & Intuition

An in-memory ANN library like FAISS gives you fast nearest-neighbor search, not a production database. Real AI systems also require **ACID persistence, concurrent reads and writes, deletes, hybrid lexical + dense scoring, multi-tenant isolation, backups, and structured metadata filtering** (`WHERE tenant_id = 'acme' AND doc_type = 'policy' AND updated_at >= '2025-01-01'`).

Two mechanics separate toy vector setups from reliable production engines:
1. **Filtered ANN execution:** Combining graph/cluster vector search with arbitrary boolean predicates without silently returning zero results (the post-filtering trap) or collapsing graph connectivity (the high-selectivity trap).
2. **Inline quantization + rescoring:** Compressing vectors $4\times$ (`int8`) or $32\times$ (`1-bit` binary) to keep the hot index in RAM while rescoring top candidates at full precision to preserve recall.

## 2. First-Principles Mechanics & Math

### Landscape of Vector Databases & Hybrid Engines

| Engine | Architecture / Deployment | Native Hybrid (Sparse + Dense) | Sweet Spot & Tradeoffs |
|---|---|---|---|
| **pgvector (+ pgvectorscale)** | PostgreSQL extension (HNSW, IVFFlat, DiskANN via pgvectorscale) | SQL `tsvector` + RRF | **Best default under ~10–50M vectors** if you already run Postgres; ACID transactions, joins, zero new infra; hits vertical scaling limits first |
| **Qdrant** | Dedicated Rust engine; HNSW + payload indexes; self-host or Cloud | Sparse vectors (BM25/SPLADE) + RRF/DBSF | Excellent filtered HNSW traversal, fine-grained `int8`/binary quantization + rescore, tenant-aware shard routing |
| **Weaviate** | Dedicated Go engine; HNSW + inverted index | Native BM25F + dense (`alpha` blend / RRF) | Out-of-the-box hybrid search and multi-tenancy; heavier memory profile per object |
| **Milvus / Zilliz** | Cloud-native distributed (separated compute/storage, segments) | Sparse BM25 + dense + multi-vector | **Billion-scale** horizontal scale-out, GPU indexes (CAGRA), DiskANN; higher operational complexity self-hosted |
| **Pinecone** | Managed serverless / pod cloud | Sparse-dense hybrid vectors | Zero-ops, namespace-per-tenant isolation, spiky serverless scaling; vendor lock-in & data leaves VPC |
| **Chroma** | Embedded / lightweight OSS server | Basic keyword/metadata | Rapid local prototyping; not built for high-QPS billion-scale clusters |
| **FAISS / ScaNN** | C++ / Python in-memory library | None natively | Batch/offline clustering, research, custom C++ serving; no WAL, CRUD, or filtering DB layer |

### The Pre- vs. Post-Filtering Selectivity Trap

Imagine searching a 10M-chunk knowledge base for `"PTO carryover rules"` scoped to a single small tenant (`tenant_id = 'acme'`, holding only 5,000 docs). If your engine searches the global top-10 vectors first and filters afterward, all 10 hits likely belong to huge enterprise tenants—returning **zero** results for Acme even though 50 relevant Acme chunks exist. Let selectivity $s \in (0, 1]$ be the fraction of documents in the index that satisfy metadata filter $F$.

1. **Post-Filtering (`ANN top-k` $\to$ apply $F$):**
   You fetch $k$ nearest neighbors globally and discard non-matching ones. Expected surviving count is $s \cdot k$. If $k = 10$ and $s = 0.05$ ($5\%$ of docs match), you return **$0.5$ results on average** (often zero!). Even oversampling $10k$ fails at $s = 0.001$.
2. **Pre-Filtering ($F$ via inverted/bitmap index $\to$ scan matching vectors):**
   First compute the matching ID bitmap $B_F$ of size $M = s \cdot N$.
   - When $M$ is small (e.g., $M \le 5{,}000$), **exact brute-force scan over $B_F$ is faster and gives 100% recall!**
   - When $M$ is large (e.g., $s = 0.50 \implies M = 50\text{M}$), brute force times out, yet you cannot reuse a global HNSW graph without checking filter bits during traversal.
3. **In-Graph Filtered HNSW (and Iterative Scans):**
   During HNSW beam search, non-matching nodes are skipped from the result list—or better, **two-hop / ACORN-style expansion** traverses through non-matching nodes as "bridges" without emitting them.
   - **The selectivity trap:** If an engine naively stops expanding from filtered-out nodes, or if $s < 0.01$ makes matching nodes disconnected islands in Layer 0, graph search dead-ends and recall collapses. Production engines (Qdrant, Milvus, Weaviate, pgvector 0.8+ `hnsw.iterative_scan`) dynamically expand `ef_search` or fall back to an exact bitmap scan below a selectivity threshold.

### Scalar (`int8`) and Binary (`1-bit`) Quantization + Rescoring

- **Scalar Quantization (`FP32` $\to$ `INT8`):** Maps each coordinate $x_j \in [v_{\min}, v_{\max}]$ linearly to $\{-128, \dots, 127\}$ (or $\{0, \dots, 255\}$):
  $$q_j = \text{round}\!\left(\frac{x_j - v_{\min}}{\Delta}\right), \quad \Delta = \frac{v_{\max} - v_{\min}}{255}$$
  Achieves **$4\times$ memory compression** (4 bytes $\to$ 1 byte per dim) with typically $<1\%$ recall loss after rescoring. Can be computed per-vector or per-dimension across a sample (using e.g. 99th-percentile clipping to suppress outliers).

- **Binary Quantization (`FP32` $\to$ `1-bit`):** Maps every coordinate to its sign bit (assuming zero-centered embeddings):
  $$b_j = \mathbb{I}[x_j > 0] \in \{0, 1\}$$
  Achieves **$32\times$ memory compression** (32 floats pack into one `uint32`). Cosine similarity is approximated by **Hamming distance** via hardware `POPCNT(a XOR b)` instructions in a single CPU cycle per 64 dims:
  $$\tilde{s}(q, x) = d - 2 \cdot \text{popcount}(b_q \oplus b_x)$$
  Because sign-only bits discard all magnitude nuance, standalone binary quantization loses substantial recall—especially on low-dimensional ($d \le 384$) models. It works reliably **only when paired with oversample + full-precision rescore** (fetch $k_{\text{cand}} = 4k\text{–}10k$ using fast binary search in RAM, then compute exact FP32/FP16 dot products on those $k_{\text{cand}}$ vectors fetched from disk/RAM) and performs best on high-dimensional models ($d \ge 1024$) trained for binary robustness.

## 3. Worked Numerical Example

**Part A — Post-Filter Collapse vs. Pre-Filter Exact Fallback:**
Suppose an index holds $N = 10{,}000{,}000$ chunks ($d = 1024$), and a user runs a filtered search with `top_k = 10` for `project_id = "apollo"`, which contains $5{,}000$ chunks ($s = \frac{5{,}000}{10{,}000{,}000} = 0.0005 = 0.05\%$).
- **Post-filtering (`k=10`):** Expected surviving results $= 10 \times 0.0005 = 0.005$ (virtually always **0 results**). Even oversampling `k=500` yields $500 \times 0.0005 = 0.25$ expected hits!
- **Pre-filtering + exact scan:** Look up `project_id = "apollo"` in a B-tree/inverted payload index (<0.5 ms) $\to$ get 5,000 IDs. Compute exact dot products over $5{,}000 \times 1024$:
  $$5{,}000 \times 1{,}024 \times 2 = 10.24\text{ MFLOPs} \approx \mathbf{0.5\text{ ms}}$$
  Result: **100% recall, 10 guaranteed hits, <1 ms.**

**Part B — Scalar `int8` & Binary Quantization Memory + Hamming Math:**
For $N = 10\text{M}$ vectors at $d = 1536$:
- **FP32 raw:** $10^7 \times 1536 \times 4\text{ B} = \mathbf{61.44\text{ GB}}$.
- **`int8` scalar quantization:** $10^7 \times 1536 \times 1\text{ B} = \mathbf{15.36\text{ GB}}$ ($4\times$ smaller; quantization error bounded by $\pm \Delta/2$).
- **Binary quantization:** $10^7 \times (1536 / 8)\text{ B} = 10^7 \times 192\text{ B} = \mathbf{1.92\text{ GB}}$ ($32\times$ smaller).
  Suppose 8-dim query $q = [0.4, -0.2, 0.7, 0.1, -0.5, 0.3, -0.8, 0.2] \implies b_q = \texttt{10110101}$.
  Doc $x$ has $b_x = \texttt{10100111}$.
  Bitwise XOR: $\texttt{10110101} \oplus \texttt{10100111} = \texttt{00010010} \implies \text{popcount} = 2$ differing bits out of 8.
  Hamming similarity score: $8 - 2(2) = +4$ (equivalent to $6/8 = 75\%$ sign agreement). We pull the top $40$ binary candidates and compute exact FP32 dot products on just those 40 vectors to return the final top $10$.

## 4. Minimal Code Pattern

```sql
-- Pattern 1: pgvector (halfvec HNSW + iterative_scan) + BM25-style tsvector + RRF CTE
CREATE EXTENSION IF NOT EXISTS vector;

CREATE TABLE chunks (
    id bigserial PRIMARY KEY,
    tenant_id text NOT NULL,
    body text NOT NULL,
    embedding halfvec(1024) NOT NULL,  -- float16 halves vector index RAM
    tsv tsvector GENERATED ALWAYS AS (to_tsvector('english', body)) STORED
);
CREATE INDEX ON chunks (tenant_id);
CREATE INDEX ON chunks USING hnsw (embedding halfvec_ip_ops) WITH (m = 16, ef_construction = 200);
CREATE INDEX ON chunks USING gin (tsv);

BEGIN;
SET LOCAL hnsw.ef_search = 80;
SET LOCAL hnsw.iterative_scan = strict_order; -- pgvector 0.8+: avoids empty results under filters

WITH semantic AS (
    SELECT id, ROW_NUMBER() OVER (ORDER BY embedding <#> $1) AS rank
    FROM chunks
    WHERE tenant_id = $2
    ORDER BY embedding <#> $1
    LIMIT 50
),
lexical AS (
    SELECT id,
           ROW_NUMBER() OVER (
               ORDER BY ts_rank_cd(tsv, websearch_to_tsquery('english', $3)) DESC
           ) AS rank
    FROM chunks
    WHERE tenant_id = $2
      AND tsv @@ websearch_to_tsquery('english', $3)
    ORDER BY ts_rank_cd(tsv, websearch_to_tsquery('english', $3)) DESC
    LIMIT 50
)
SELECT c.id, c.body,
       COALESCE(1.0 / (60 + s.rank), 0.0) + COALESCE(1.0 / (60 + l.rank), 0.0) AS rrf_score
FROM semantic s
FULL OUTER JOIN lexical l ON s.id = l.id
JOIN chunks c ON c.id = COALESCE(s.id, l.id)
ORDER BY rrf_score DESC
LIMIT 10;
COMMIT;
```

```python
from __future__ import annotations

# Pattern 2: Qdrant with int8 scalar quantization + oversample rescoring + payload index
from qdrant_client import QdrantClient, models

def setup_and_search_qdrant(client: QdrantClient, query_vec: list[float], tenant_id: str):
    if not client.collection_exists("kb_chunks"):
        client.create_collection(
            collection_name="kb_chunks",
            vectors_config=models.VectorParams(
                size=1024, distance=models.Distance.DOT, on_disk=True  # full vectors on disk
            ),
            quantization_config=models.ScalarQuantization(
                scalar=models.ScalarQuantizationConfig(type=models.ScalarType.INT8, always_ram=True)
            ),
        )
        client.create_payload_index("kb_chunks", field_name="tenant_id", field_schema="keyword")

    return client.query_points(
        collection_name="kb_chunks",
        query=query_vec,
        query_filter=models.Filter(
            must=[models.FieldCondition(key="tenant_id", match=models.MatchValue(value=tenant_id))]
        ),
        search_params=models.SearchParams(
            quantization=models.QuantizationSearchParams(rescore=True, oversampling=3.0)
        ),
        limit=10,
    )
```

## 5. Failure Modes, Tradeoffs & Production Reality

| Failure Mode | What Breaks First | Root Cause | Production Fix |
|---|---|---|---|
| **Missing payload index on filter columns** | Filtered queries spike from 5ms to 2,000ms | Engine scans unindexed JSON payloads per candidate | Explicitly create keyword/integer payload indexes on every filterable field (`tenant_id`, `acl`, `date`) |
| **Post-filtering on selective predicates** | Query returns 0–2 docs instead of `top_k=10` | Filter applied *after* global top-$k$ ANN | Use engines with pre-filter bitmap fallback + in-graph filtered HNSW (`iterative_scan`) |
| **Binary quantization without rescoring** | Recall@10 drops 10–25% on nuanced queries | Sign bits lose magnitude information, especially at $d < 1024$ | Always enable `oversampling=3..10x` + full-precision rescore from disk/RAM |
| **Multi-tenancy via shared table without server-side filter** | Cross-tenant data leak (security breach) | Trusting LLM/prompt or client-supplied filter args | Inject `tenant_id` and `acl` deterministically inside the server-side retrieval gateway |
| **Premature distributed cluster** | Paying ops tax for Milvus/multi-node cluster for 2M chunks | Over-engineering before hitting single-node limits | Start with `pgvector` (or single-node Qdrant) until $>10\text{–}50\text{M}$ vectors or strict SLA demands split |

**What breaks first in practice:** Filtered recall silently collapses in production. Teams benchmark Recall@10 on *unfiltered* queries in staging (0.96!), ship to multi-tenant prod where every query carries `tenant_id` ($s = 0.5\%$) and `acl_groups` ($s = 10\%$), and never realize HNSW traversal is hitting dead ends or post-filter truncation. Always benchmark recall **bucketed by filter selectivity**.

## 6. Interview Angles

### Q1 (Easy): Why can't a standard PostgreSQL B-tree index accelerate vector similarity search, and when should you choose `pgvector` vs. a dedicated vector DB like Qdrant or Milvus?
- **Answer:** A B-tree indexes 1D totally ordered keys for exact match or range queries (`WHERE price < 50`). High-dimensional embeddings ($d = 768\text{–}1536$) have no 1D ordering that preserves neighborhood distance in $\mathbb{R}^d$. `pgvector` solves this by adding HNSW/IVFFlat index access methods inside Postgres. **Choose `pgvector`** when you have $<10\text{–}50\text{M}$ vectors, want ACID consistency and relational joins with existing business tables, and want zero extra infrastructure. **Move to Qdrant/Weaviate/Milvus** when you exceed single-node RAM/write throughput, need billion-scale horizontal sharding, advanced multi-vector/sparse hybrid scoring, or fine-grained disk/quantization tiering.
- **Cross-questions to expect:**
  - *What operational pain appears first if you put 50M vectors in a single primary Postgres instance?* → HNSW index builds consume massive maintenance memory and CPU, vacuum/WAL traffic spikes on updates, and vector reads contend with OLTP buffer-pool cache.
  - *What does `halfvec` in pgvector buy you?* → Stores FP16 instead of FP32, instantly cutting vector table and HNSW index size by $2\times$ with virtually zero recall impact.
- **Trap:** Claiming `pgvector` cannot scale past 100K vectors (modern pgvector with HNSW + `halfvec`/binary + `pgvectorscale` handles tens of millions cleanly) or, conversely, proposing Postgres for 1B vectors at 2,000 QPS.

### Q2 (Medium): Explain the pre-filtering vs. post-filtering selectivity trap. How do modern vector databases solve it?
- **Answer:** **Post-filtering** runs ANN top-$k$ globally and filters afterwards; if a filter matches only $1\%$ of records, top-10 returns $\sim 0.1$ results. **Pre-filtering** resolves the filter bitmap first: if few records match (say $<5{,}000$), an exact scan over the matching IDs is both faster and 100% accurate; if millions match, exact scan is too slow. Modern engines use **hybrid query planners + filter-aware graph traversal**: they keep inverted/bitmap indexes on metadata, run an exact scan when selectivity is very low, and otherwise traverse HNSW while checking the filter bitmap—using iterative/two-hop expansion (like ACORN or pgvector `iterative_scan`) so disconnected subgraphs don't stall traversal.
- **Cross-questions to expect:**
  - *What happens to HNSW graph connectivity at $0.2\%$ selectivity if you simply forbid stepping on non-matching nodes?* → Matching nodes may have zero edges to other matching nodes, trapping greedy search in a tiny local component. Two-hop/bridging traversal allows walking *through* non-matching nodes without returning them.
  - *When is physical partitioning (shard/namespace per tenant) better than metadata filtering?* → When tenants are large and strict isolation/deletion (GDPR right-to-be-forgotten) is needed—dropping a namespace is $O(1)$ without leaving HNSW tombstones.
- **Trap:** Assuming "pre-filtering" always means brute-forcing the filtered set, or forgetting that `k=10` with a post-filter returns fewer than 10 items.

### Q3 (Hard): Compare scalar quantization (`int8`) and binary quantization (`1-bit`) in a vector DB. How do you deploy binary quantization without losing 15% recall?
- **Answer:** `int8` linearly maps each FP32 coordinate to 8 bits ($4\times$ memory savings) and preserves relative magnitudes, typically losing $<1\%$ recall. Binary quantization reduces each coordinate to its sign bit ($32\times$ memory savings) and scores via `XOR + POPCNT` Hamming distance. Because discarding magnitude hurts precision—especially near decision boundaries or on short vectors ($d < 1024$)—you deploy binary quantization using an **asymmetric oversample-and-rescore pipeline**: keep the 1-bit binary HNSW graph pinned in RAM, retrieve $4\times\text{–}10\times$ candidates (e.g., top-100 for `k=10`), fetch their full FP16/FP32 vectors from NVMe SSD (or separate memory tier), and rescore with exact dot product before returning top-10.
- **Cross-questions to expect:**
  - *Why does binary quantization work much better at $d=1536$ or $3072$ than at $d=384$?* → By concentration of measure / Johnson-Lindenstrauss intuition, Hamming angle estimation error shrinks with $\sim 1/\sqrt{d}$; 384 bits simply don't carry enough degrees of freedom to preserve fine rankings.
  - *Why should you center embeddings (mean subtraction) before binary quantization if the model isn't zero-centered?* → If a dimension has a non-zero mean (e.g. always positive), the sign bit is always `1` and carries zero bits of information.
- **Trap:** Enabling binary quantization without `always_ram` separation + full-precision `rescore=True`, or expecting `int8` to give $32\times$ compression.

## 7. Takeaways & Connections

- **Choose the simplest engine that meets your scale and filter needs:** `pgvector` for $<10\text{–}50\text{M}$ with SQL joins; Qdrant/Weaviate/Milvus/Pinecone for native hybrid, heavy filtering, or billion-scale sharding.
- **Test recall with real metadata filters bucketed by selectivity**, never just unfiltered benchmarks.
- **Default to `int8` ($4\times$) or `float16` ($2\times$) first**; reserve `1-bit` binary ($32\times$) for $d \ge 1024$ paired with oversample + full-precision rescore.
- **Next:** [Production Embedding & Migration Pipelines](05-production-embedding-and-migration-pipelines.md) covers capacity math, rate-limited batching, caching, and zero-downtime re-indexing migrations.
- **Related:** [Hybrid Search & Reranking](../05-rag-systems/03-hybrid-search-and-reranking.md) details sparse BM25 + dense RRF fusion inside these engines.
