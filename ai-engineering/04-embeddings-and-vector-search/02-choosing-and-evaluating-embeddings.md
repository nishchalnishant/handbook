---
module: "04 — Embeddings & Vector Search"
topic: "Choosing & Evaluating Embeddings"
subtopic: "4-Axis Selection Framework, Asymmetric Prefixes, MTEB Caveats, and Retrieval Metrics"
prerequisites:
  - "01-embedding-fundamentals-and-training.md"
difficulty: "intermediate"
tags:
  - "mteb"
  - "embedding-selection"
  - "recall-at-k"
  - "mrr"
  - "ndcg"
  - "prefixes"
status: "unread"
---
# Choosing & Evaluating Embeddings

```mermaid
flowchart LR
    C["Constraints (Privacy, Latency, Budget, Lang)"] --> F["Filter Candidates (4 Axes)"]
    M["MTEB Retrieval Tab (Shortlist 3-4 Only)"] --> F
    F --> P["Apply Model Contract (Prefixes / input_type / Max Tokens)"]
    P --> E["Domain Eval Set (100-500 Query-Doc Pairs + Hard Negatives)"]
    E --> MET["Measure Recall@K, MRR, nDCG@10, p95 Latency, Cost"]
    MET --> D["Lock Decision Record & Version Pin"]
```

## 1. The Problem & Intuition

Picking the #1 model on a public leaderboard and shipping it blindly is one of the fastest ways to build a mediocre search system. Embedding models turn over every few months, leaderboard gaps of 1–2 points often vanish—or invert—on proprietary corpora, and an embedding model is **retrieval infrastructure**, not a swappable config flag. Every vector stored in your database is locked into that model's coordinate system, dimensionality, truncation limit, and query/document formatting rules. Upgrading later forces a full corpus re-embed and re-index.

Instead of chasing leaderboard ranks, treat model selection as a two-step engineering process:
1. **Shortlist 3–4 candidates** using a structured **4-axis selection framework**.
2. **Benchmark empirically** on 100–500 labeled query-document pairs from *your* domain with *your* production chunking and metadata filters.

## 2. First-Principles Mechanics & Math

### The 4-Axis Model Selection Framework

| Axis | Key Engineering Question | Why It Decides Production Viability |
|---|---|---|
| **1. Dimensionality & MRL** | Does $d$ fit RAM/cost at target scale $N$, and does it support Matryoshka truncation? | Storage scales linearly: $\text{Bytes} = N \times d \times 4$ (FP32). Moving $384 \to 3072$ increases index RAM and bandwidth $8\times$. MRL models (`text-embedding-3-*`, `nomic-embed`, BGE/Qwen variants) let you trade recall for $2$–$6\times$ memory savings without retraining. |
| **2. Max Sequence Length** | Is `max_tokens` strictly $\ge$ your largest chunk size + prefix? | **The 512-token trap:** models like `bge-large-en-v1.5` and `e5-large-v2` silently truncate tokens past 512 (~380 words). Any facts in the tail of an 800-token chunk vanish from the vector without raising an error. Long-context models (`bge-m3`, `nomic-embed-text-v1.5` at 8192; `e5-mistral-7b` at 32K) avoid truncation—though chunks should still stay focused (256–512 tokens) to avoid topic dilution. |
| **3. Domain & Language Match** | Does your corpus use specialized jargon, code, or non-English text? | General models conflate domain terms (`"injection"` in SQL vs medicine; `"cell"` in biology vs Excel). Domain encoders (`voyage-code-3`, `voyage-law-2`, `PubMedBERT`/`MedCPT`) or fine-tuned open models routinely beat larger general encoders in-domain. For multilingual corpora, check MMTEB rather than English-only MTEB. |
| **4. License, Privacy & Hosting** | Can text leave your VPC (BAA/DPA/GDPR), and what is your QPS/ops budget? | Hosted APIs (OpenAI, Cohere, Voyage) eliminate GPU ops but add 30–80ms network latency and send text off-premise unless zero-retention/private endpoints are contracted. Self-hosting open-weights (`TEI`, `vLLM`, `Infinity`) keeps data inside your VPC and wins on unit cost at high QPS, at the cost of GPU provisioning. |

### Asymmetric Query/Passage Contracts (Prefixes & `input_type`)

Queries are short, intent-heavy, and underspecified (`"refund window"`), whereas passages are long and declarative (`"Physical goods may be returned within 30 days of delivery..."`). Modern bi-encoders handle this asymmetry explicitly:
- **Text prefixes (open-weight):** E5 requires `"query: "` and `"passage: "`; Nomic requires `"search_query: "` and `"search_document: "`; BGE-v1.5 expects `"Represent this sentence for searching relevant passages: "` on queries only.
- **API `input_type` (hosted):** Cohere (`input_type="search_query"` vs `"search_document"`) and Voyage AI inject task-specific conditioning internally.

Omitting or swapping these prefixes shifts query and document distributions out of alignment—often costing **more** recall than switching between top-tier models.

### The MTEB Overfitting Caveat

**MTEB (Massive Text Embedding Benchmark)** aggregates classification, clustering, pair classification, reranking, retrieval (BEIR), STS, and summarization. Two traps make raw MTEB scores misleading:
1. **Metric aggregation:** Always filter to the **Retrieval** column (not Overall), because clustering/STS tasks correlate poorly with RAG recall.
2. **Benchmark overfitting:** Public BEIR/MTEB splits are widely used during training or hyperparameter tuning. A 1–2 point MTEB delta has almost zero predictive power on private support tickets, legal contracts, or internal codebases.

### Retrieval Evaluation Metrics

Before comparing formulas, match each metric to a user need: **Recall@k** asks *"Did every required clue even make it into the top-$k$ list?"*, **MRR** asks *"How fast did the user hit their first good answer?"*, and **nDCG@k** asks *"Are the best, most relevant answers stacked near position 1?"*

Let $R_q = [d_1, d_2, \dots, d_k]$ be the top-$k$ ranked documents returned for query $q$, and $\text{rel}(d_i) \in \{0, 1, 2, \dots\}$ be the ground-truth relevance grade of $d_i$ (with binary relevance $\text{rel} \in \{0, 1\}$ for Recall and MRR). Let $G_q$ be the set of all relevant documents for $q$.

1. **Recall@k** (the RAG ceiling metric—if the answer isn't in top-$k$, the LLM cannot cite it):
   $$\text{Recall@}k(q) = \frac{|\{d \in R_q : d \in G_q\}|}{|G_q|}$$
   *(Note: When each query has a single gold document $|G_q|=1$, Recall@k equals Hit Rate@k.)*

2. **Mean Reciprocal Rank (MRR)** (rewards placing the *first* relevant hit at rank 1):
   $$\text{MRR} = \frac{1}{|Q|} \sum_{q \in Q} \frac{1}{\text{rank}_q}$$
   where $\text{rank}_q$ is the 1-based position of the first relevant document in $R_q$ (or $0$ contribution if none appears in top-$k$).

3. **Normalized Discounted Cumulative Gain (nDCG@k)** (handles graded relevance and *multiple* relevant docs with logarithmic position decay):
   $$\text{DCG@}k(q) = \sum_{i=1}^{k} \frac{2^{\text{rel}(d_i)} - 1}{\log_2(i + 1)}, \qquad \text{nDCG@}k(q) = \frac{\text{DCG@}k(q)}{\text{IDCG@}k(q)}$$
   where $\text{IDCG@}k(q)$ is the DCG of the ideal descending permutation of true relevance labels.

## 3. Worked Numerical Example

Suppose we evaluate **Model A** and **Model B** at $k = 4$ on **2 queries**.
- **Query 1** has graded ground-truth relevance: `d1` (grade 2, highly relevant) and `d2` (grade 1, partially relevant). Ideal order: `[2, 1, 0, 0]`.
  $$\text{IDCG@4}(q_1) = \frac{2^2 - 1}{\log_2(2)} + \frac{2^1 - 1}{\log_2(3)} = \frac{3}{1.0} + \frac{1}{1.585} = 3.000 + 0.631 = 3.631$$
- **Query 2** has 1 relevant doc: `d5` (grade 2). Ideal order: `[2, 0, 0, 0]`.
  $$\text{IDCG@4}(q_2) = \frac{2^2 - 1}{\log_2(2)} = 3.000$$

Now compare retrieved rankings:
- **Model A:**
  - $q_1$ returns `[d9(0), d1(2), d8(0), d2(1)]`:
    - Recall@4 $= 2/2 = 1.000$; first hit at rank $2 \implies \text{RR} = 1/2 = 0.500$.
    - $\text{DCG@4} = \frac{0}{1} + \frac{3}{\log_2(3)} + \frac{0}{2} + \frac{1}{\log_2(5)} = \frac{3}{1.585} + \frac{1}{2.322} = 1.893 + 0.431 = 2.324$.
    - $\text{nDCG@4}(q_1) = 2.324 / 3.631 = 0.640$.
  - $q_2$ returns `[d5(2), d3(0), d4(0), d7(0)]`:
    - Recall@4 $= 1/1 = 1.000$; first hit at rank $1 \implies \text{RR} = 1.000$; $\text{nDCG@4} = 3.000 / 3.000 = 1.000$.
  - **Model A Averages:** Recall@4 $= \mathbf{1.000}$, MRR $= \frac{0.5 + 1.0}{2} = \mathbf{0.750}$, nDCG@4 $= \frac{0.640 + 1.000}{2} = \mathbf{0.820}$.

- **Model B:**
  - $q_1$ returns `[d1(2), d9(0), d8(0), d7(0)]` (missed `d2`!):
    - Recall@4 $= 1/2 = 0.500$; first hit at rank $1 \implies \text{RR} = 1.000$.
    - $\text{DCG@4} = \frac{3}{1.0} = 3.000 \implies \text{nDCG@4}(q_1) = 3.000 / 3.631 = 0.826$.
  - $q_2$ returns `[d3(0), d4(0), d5(2), d7(0)]`:
    - Recall@4 $= 1/1 = 1.000$; first hit at rank $3 \implies \text{RR} = 1/3 = 0.333$.
    - $\text{DCG@4} = \frac{3}{\log_2(4)} = 1.500 \implies \text{nDCG@4}(q_2) = 1.500 / 3.000 = 0.500$.
  - **Model B Averages:** Recall@4 $= \mathbf{0.750}$, MRR $= \frac{1.0 + 0.333}{2} = \mathbf{0.667}$, nDCG@4 $= \frac{0.826 + 0.500}{2} = \mathbf{0.663}$.

Notice how MRR alone only sees the first hit on $q_1$ (giving Model B 1.0 vs 0.5), whereas **Recall@4** and **nDCG@4** expose that Model B dropped the second supporting document `d2`.

## 4. Minimal Code Pattern

```python
from __future__ import annotations

import math
import numpy as np

def evaluate_retrieval(
    query_vecs: np.ndarray,          # [Q, D], L2-normalized
    doc_vecs: np.ndarray,            # [N, D], L2-normalized
    doc_ids: list[str],
    qrels: list[dict[str, int]],     # per-query {doc_id: graded_relevance >= 1}
    k: int = 10,
) -> dict[str, float]:
    """Compute Recall@k, MRR@k, and nDCG@k for candidate embedding models."""
    scores = query_vecs @ doc_vecs.T  # [Q, N] exact cosine similarity
    recalls, mrrs, ndcgs = [], [], []

    for i, rel_map in enumerate(qrels):
        top_idx = np.argsort(-scores[i])[:k]
        ranked_ids = [doc_ids[idx] for idx in top_idx]

        hits = sum(1 for d in ranked_ids if rel_map.get(d, 0) > 0)
        recalls.append(hits / max(len(rel_map), 1))

        rr = next((1.0 / rank for rank, d in enumerate(ranked_ids, 1) if rel_map.get(d, 0) > 0), 0.0)
        mrrs.append(rr)

        dcg = sum((2 ** rel_map.get(d, 0) - 1) / math.log2(rank + 1) for rank, d in enumerate(ranked_ids, 1))
        ideal = sorted(rel_map.values(), reverse=True)[:k]
        idcg = sum((2 ** r - 1) / math.log2(rank + 1) for rank, r in enumerate(ideal, 1))
        ndcgs.append(dcg / idcg if idcg > 0 else 0.0)

    return {
        f"Recall@{k}": float(np.mean(recalls)),
        f"MRR@{k}": float(np.mean(mrrs)),
        f"nDCG@{k}": float(np.mean(ndcgs)),
    }
```

## 5. Failure Modes, Tradeoffs & Production Reality

| Failure Mode | What Breaks First | Root Cause | Production Fix |
|---|---|---|---|
| **Silent 512-token truncation** | Tail paragraphs/tables inside chunks become invisible to search | Chunk size (e.g., 768 tokens) exceeds model `max_tokens` (512) | Assert `chunk_tokens + prefix_tokens <= model.max_seq_len` at ingest |
| **Missing or swapped prefixes** | Asymmetric retrieval drops 5–15% Recall@10 silently | Query embedded without `"query: "` or with `"passage: "` prefix | Centralize embed calls behind typed `embed_query()` / `embed_docs()` wrappers |
| **MTEB leaderboard chasing** | Higher-ranked MTEB model underperforms smaller domain encoder | MTEB overfitting and domain vocabulary mismatch | Benchmark top 3–4 candidates on 100–500 in-domain pairs before committing |
| **Synthetic-only eval bias** | Offline Recall@10 reads 0.96, production users get poor hits | LLM-generated eval questions copy exact chunk phrasing | Paraphrase synthetic queries, include real query logs, and add hard distractors |
| **Compliance violation (BAA/DPA)** | Security blocks launch after index is built | Text sent to third-party embedding API without approved DPA | Filter by hosting/privacy axis first; self-host TEI/vLLM inside VPC if required |

**What breaks first in practice:** Teams select a model on MTEB Overall score, embed 700-token chunks into a 512-token encoder without prefixes, and only discover months later that the bottom third of every chunk was never embedded. Always write a **Model Decision Record** pinning `model_id`, `version`, `dims`, `normalize`, `distance_metric`, `query_prefix`, `doc_prefix`, and `max_tokens`.

## 6. Interview Angles

### Q1 (Easy): Why shouldn't you choose an embedding model solely from its #1 rank on the MTEB leaderboard?
- **Answer:** First, MTEB's overall score averages non-retrieval tasks (classification, clustering, STS) that do not reflect RAG retrieval quality—you must at least filter to the **Retrieval** column. Second, models are heavily tuned against public BEIR/MTEB splits, so a 1–2 point leaderboard delta rarely transfers to proprietary domains like clinical notes, legal filings, or internal code. Third, MTEB ignores your hard constraints: dimensionality/RAM cost, max token length, latency, and data-residency rules. Use MTEB only to shortlist 3–4 models, then decide using Recall@k and nDCG@k on your own corpus.
- **Cross-questions to expect:**
  - *How large of a domain eval set do you need to compare 3 candidate models reliably?* → 100–500 realistic `(query, relevant_doc_ids)` pairs with hard distractors—sourced from real search logs, click/citation data, or paraphrased synthetic queries—plus production chunking and metadata filters.
  - *What happens if you use a 4096-dim 7B model like `e5-mistral-7b` when a 1024-dim 335M model works?* → $4\times$ higher index RAM/bandwidth and substantially higher GPU inference latency per query for often marginal in-domain gain.
- **Trap:** Picking a model based on MTEB Overall score or assuming a 1-point MTEB gain guarantees better production RAG answers.

### Q2 (Medium): Compare Recall@k, MRR, and nDCG@k. Which matters most for RAG candidate generation vs. direct user-facing search?
- **Answer:** **Recall@k** measures what fraction of relevant documents appear anywhere in the top-$k$—it is the critical metric for first-stage RAG retrieval (`k=20..100` before reranking, or `k=5..10` directly fed to the LLM) because the generator cannot reason over evidence never retrieved. **MRR** averages $1/\text{rank}$ of the *first* relevant hit, making it ideal for single-answer lookup ("I'm feeling lucky") but blind to whether additional supporting docs were found. **nDCG@k** handles graded relevance (0/1/2/3) and rewards ranking *all* relevant docs near the top with logarithmic decay, making it the gold standard for user-facing search and multi-document RAG.
- **Cross-questions to expect:**
  - *Why can't Recall@50 alone evaluate a full RAG retriever?* → Two models with identical Recall@50 (say 0.92) may put the gold doc at rank 2 vs rank 48; if you only pass top-5 to the LLM without a reranker, rank 48 is still a total miss.
  - *How do you compute retrieval metrics when chunk boundaries change between candidate pipelines?* → Evaluate against canonical `doc_id` (or character-span overlap) rather than unstable `chunk_id`s.
- **Trap:** Optimizing MRR when questions require synthesizing 3–4 separate chunks, or quoting Recall@100 as proof that the LLM will see the answer when only 5 chunks fit in the prompt.

### Q3 (Hard): Your team has a proprietary legal corpus where `text-embedding-3-large` has Recall@10 = 0.68. Walk through the exact sequence of interventions before deciding to train a custom encoder from scratch.
- **Answer:** Training from scratch is almost never justified. First, audit **ingestion & contract bugs**: verify chunks aren't truncated past `max_tokens`, test adding document/section headers (`contextual prefixes`), and ensure hybrid BM25 + dense + cross-encoder reranking is enabled (lexical search rescues exact statute numbers and clause IDs). Second, test **existing domain models** (e.g., `voyage-law-2`). Third, **contrastively fine-tune** a strong open bi-encoder (like `bge-large` or `bge-m3`) using `MultipleNegativesRankingLoss` / InfoNCE on 1,000+ `(query, positive, hard_negative)` triples mined from your corpus (using LLM-generated non-lexical queries over clauses + BM25/dense hard negatives filtered by a cross-encoder). Only if all fail do you consider continued pretraining.
- **Cross-questions to expect:**
  - *If you generate synthetic queries with an LLM to build your fine-tuning or eval set, what fails most often?* → **Lexical copying**: the LLM copies rare phrases verbatim from the chunk, creating trivially easy positives that inflate offline scores and fail to train semantic generalization. Prompt the LLM to paraphrase without copying key terms.
  - *What operational step is mandatory right after fine-tuning the embedding model?* → Re-embedding and re-indexing the entire corpus atomically, because the fine-tuned encoder defines a new coordinate system.
- **Trap:** Jumping straight to fine-tuning or custom pretraining before fixing chunking, silent truncation, or adding hybrid BM25 + reranking.

## 7. Takeaways & Connections

- **Select on 4 axes:** Dimensionality/MRL, `max_tokens >= chunk_size`, domain/multilingual fit, and privacy/hosting constraints.
- **Respect the model contract:** Missing query/passage prefixes (`"query: "`/`"passage: "`) or silent 512-token truncation cripple retrieval silently.
- **MTEB shortlists; your data decides:** Measure **Recall@k** (coverage ceiling), **MRR** (first-hit rank), and **nDCG@k** (graded multi-doc ranking) on 100–500 in-domain queries.
- **Next:** [ANN Algorithms (HNSW, IVF-PQ, DiskANN)](03-ann-algorithms-hnsw-ivf-diskann.md) shows how vector indexes search millions of these embeddings in milliseconds.
- **Related:** [Evaluating & Debugging RAG](../05-rag-systems/08-evaluating-and-debugging-rag.md) connects retrieval metrics to downstream RAG faithfulness.
