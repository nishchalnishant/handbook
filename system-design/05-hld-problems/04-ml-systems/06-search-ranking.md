---
module: "System Design / HLD Problems / ML Systems"
topic: "Search Ranking"
subtopic: "Hybrid BM25 plus embedding retrieval, learning to rank, NDCG, query understanding"
prerequisites: ["01-ml-system-design-framework.md", "../03-hard/search-system.md"]
difficulty: "advanced"
tags: ["hld", "ml-systems", "search", "bm25", "hybrid-retrieval", "learning-to-rank", "ndcg"]
status: "unread"
---

# Search Ranking

```mermaid
flowchart LR
    Q["Query"] --> QU["Query understanding (spell, intent, entities, rewrite)"]
    QU --> BM["Lexical retrieval (BM25 inverted index)"]
    QU --> EMB["Dense retrieval (query encoder + ANN)"]
    BM --> FUSE["Fusion (RRF / union)"]
    EMB --> FUSE
    FUSE --> L1["L1 ranker (GBDT, 1000 to 200)"]
    L1 --> L2["L2 ranker (cross-encoder / LambdaMART, 200 to 50)"]
    L2 --> BIZ["Business rules + diversity"]
    BIZ --> RES["Results page"]
    RES --> CLK["Clicks + dwell logs"]
    CLK --> LBL["Relevance labels"]
    LBL --> L1
    LBL --> L2
```

## 1. The Problem & Intuition

The [search system design](../03-hard/search-system.md) shows how a crawler feeds an inverted index and how the index is sharded. Retrieval from that index with BM25 gets documents that contain the query words, but "cheap flights to NYC" and "low-cost airfare New York" share no words. And among 40,000 documents that do match "python tutorial", which ten belong at the top? This lesson covers the learned layers on top of the index: understanding the query, widening recall with embeddings, and ordering by learned relevance.

**Scope.** An e-commerce or document search with 100M documents, 50k QPS peak, p99 under 300 ms, and relevance judged by graded labels (0 to 4). Offline metric NDCG@10; online metrics are click-through on top results, reformulation rate, zero-result rate, and conversion.

## 2. First-Principles Mechanics

### Query understanding

Before retrieval: normalize and tokenize, spell-correct using a noisy-channel model over a query log (candidate edits scored by `P(query | intended) * P(intended)`), classify intent (navigational, informational, transactional, a category), recognize entities (brand, size, color) and rewrite or expand with synonyms. Rewrites are mined from sessions where users reformulate and then click. For long-tail queries, a small seq2seq or LLM rewriter helps, but only behind a cache keyed by normalized query, because a rewrite costs 50 to 200 ms.

### Hybrid retrieval

BM25 scores a document by `sum over query terms of IDF(t) * tf*(k1+1) / (tf + k1*(1 - b + b*len/avglen))`, with `k1` about 1.2 and `b` 0.75. It is exact on rare tokens, product codes and names, but blind to paraphrase. Dense retrieval encodes the query and document into vectors and uses ANN to find neighbors; it captures semantic matches but misses exact identifiers ("SKU 8841-B") and is costlier to index. Run both and fuse. **Reciprocal Rank Fusion** needs no score calibration: `RRF(d) = sum over lists of 1 / (60 + rank_list(d))`. For the encoders, index structures and hybrid engines see [hybrid search and reranking](../../../ai-engineering/05-rag-systems/03-hybrid-search-and-reranking.md) and [vector databases and hybrid engines](../../../ai-engineering/04-embeddings-and-vector-search/04-vector-databases-and-hybrid-engines.md).

### Learning to rank

The ranker learns a function over `(query, document)` features: BM25 score, embedding similarity, document quality (PageRank, freshness, review score), click statistics (CTR for this query-document pair, smoothed), and user or locale. Three families:

| Approach | Loss | Notes |
|---|---|---|
| Pointwise | Regression or classification per document | Simple, ignores list structure |
| Pairwise (RankNet) | Penalize misordered pairs | Better orderings |
| Listwise (LambdaMART) | Gradient weighted by change in NDCG from swapping | Strong GBDT baseline, still widely used |

Cross-encoders (a transformer reading query and document together) are the most accurate and the most expensive: about 5 to 20 ms per pair on GPU batch, so they re-rank only the top 50 to 100.

### Labels and NDCG

Human raters grade a sample (expensive: 1 to 3 dollars per judgment) and clicks provide a cheap noisy signal. Clicks are biased by position, so debias with a position-based click model or randomization on a small slice. NDCG@k is `DCG@k / IDCG@k` with `DCG = sum (2^rel_i - 1) / log2(i + 1)`. Gains reward high-relevance documents at the top; the log discount punishes burying them.

## 3. Worked Numerical / Trace Example

**NDCG@3.** A ranker returns documents with relevance [2, 3, 0], while the ideal is [3, 2, 0].
`DCG = (2^2-1)/log2(2) + (2^3-1)/log2(3) + 0 = 3/1 + 7/1.585 = 3 + 4.416 = 7.416`.
`IDCG = 7/1 + 3/1.585 = 7 + 1.893 = 8.893`. `NDCG = 7.416 / 8.893 = 0.834`.

**RRF.** Doc X is BM25 rank 1 and dense rank 5: `1/61 + 1/65 = 0.01639 + 0.01538 = 0.03177`. Doc Y is BM25 rank 3 and dense rank 1: `1/63 + 1/61 = 0.01587 + 0.01639 = 0.03226`. Y wins on consistent strength in both lists.

**Capacity.** 100M docs x 768 dims x 4 B = 307 GB raw dense vectors; PQ to 64 B gives 6.4 GB plus graph. BM25 index of 100M docs averaging 500 terms is about 100M x 500 x ~1.5 bytes after compression = 75 GB, sharded 10 ways. 50k QPS: each query fans out to 10 shards (1 ms each), BM25 gathers 500 per shard, 5000 total, merged to top 1000; ANN returns 500; fusion yields 1000; L1 GBDT scores 1000 in 5 ms; L2 cross-encoder scores 50 with GPU batching in 40 ms.

**Latency budget (300 ms):** query understanding 20 ms (cached), retrieval 40 ms (parallel lexical and dense), feature fetch 30 ms, L1 15 ms, L2 60 ms, snippets and render 50 ms, slack 85 ms.

## 4. Minimal Code / Config / Execution Pattern

```python
import math

def dcg(rels, k):
    return sum((2 ** r - 1) / math.log2(i + 2) for i, r in enumerate(rels[:k]))

def ndcg(rels, k=10):
    ideal = dcg(sorted(rels, reverse=True), k)
    return dcg(rels, k) / ideal if ideal > 0 else 0.0

def rrf(rank_lists, k=60):
    scores = {}
    for ranking in rank_lists:
        for rank, doc in enumerate(ranking, start=1):
            scores[doc] = scores.get(doc, 0.0) + 1.0 / (k + rank)
    return sorted(scores, key=scores.get, reverse=True)

def bm25(tf, df, n_docs, dl, avgdl, k1=1.2, b=0.75):
    idf = math.log(1 + (n_docs - df + 0.5) / (df + 0.5))
    return idf * tf * (k1 + 1) / (tf + k1 * (1 - b + b * dl / avgdl))

print(round(ndcg([2, 3, 0], 3), 3))
print(rrf([["x", "y", "z"], ["y", "z", "x"]]))
```

```yaml
ranker_training:
  objective: lambdarank
  metric: ndcg@10
  num_leaves: 63
  learning_rate: 0.05
  num_trees: 800
  label_gain: [0, 1, 3, 7, 15]
  group_by: query_id
```

## 5. Failure Modes, Tradeoffs & Reality

| Failure Mode | Symptom | Root Cause | Fix |
|---|---|---|---|
| Zero-result queries | Users bounce | Strict AND matching, misspelling | Spell correction, relaxation to OR, dense fallback |
| Dense retrieval misses exact IDs | SKU queries fail | Embeddings blur identifiers | Hybrid with BM25, route ID-like queries lexically |
| Position-biased labels | Ranker reinforces current order | Training on raw clicks | Click model debiasing, randomized slice |
| Head/tail imbalance | Popular queries great, tail poor | Click stats sparse for tail | Smoothed priors, embeddings for tail, human labels |
| Index/model skew | Relevance drops after reindex | Encoder updated but index not re-embedded | Version-lock encoder and index; shadow reindex |
| Latency tail | p99 over budget | Cross-encoder on too many docs | Cap candidates, early exit, distilled model |

What breaks first is query-log bias: the click data describes only results the old ranker showed, so new retrieval sources or models appear worse offline than they are.

## 6. Interview Angles

**[Easy] Why combine BM25 and dense retrieval?**
They fail differently. BM25 is precise on exact tokens (names, codes) but misses paraphrases; dense retrieval handles semantics but blurs rare identifiers. Union and fuse for recall, then rerank. Cross-questions to expect: how to fuse without comparable scores (RRF). Trap: claiming embeddings make BM25 obsolete.

**[Medium] Explain NDCG and why you would not use accuracy or AUC for ranking.**
NDCG sums graded gains with a logarithmic position discount, normalized by the ideal ordering. It respects that rank 1 matters more than rank 10 and that relevance is graded. AUC treats all pairs equally. Compute the example: relevances [2,3,0] gives 0.834. Cross-questions to expect: choice of k, MRR versus NDCG, handling queries with no relevant docs. Trap: forgetting normalization so queries cannot be compared.

**[Hard] The new ranker has higher offline NDCG but lower online click-through. Why, and what do you do?**
Candidates: labels are biased to the old ranker's shown results; offline set is skewed toward head queries; the new model uses features unavailable or stale online; clicks are not relevance (the new ranker promotes accurate but low-snippet-appeal results). Investigate by comparing served versus offline features, slicing by query frequency, and running interleaving which has far higher sensitivity than A/B for ranking changes. Cross-questions to expect: team-draft interleaving details, how many queries needed. Trap: trusting offline NDCG as ground truth.

## 7. Takeaways & Connections

- Search is a funnel: lexical plus dense retrieval, a light ranker, a heavy re-ranker.
- RRF fuses without score calibration; LambdaMART optimizes NDCG directly.
- Click labels carry position bias; handle it explicitly.
- Version-lock the encoder with its index.

Related: [search system](../03-hard/search-system.md), [typeahead search](../02-medium/typeahead-search.md), [recommendation system](02-recommendation-system.md), [RAG system](../03-hard/rag-system.md), [hybrid search and reranking](../../../ai-engineering/05-rag-systems/03-hybrid-search-and-reranking.md), [ml search ranking case](../../../ml/13-system-design/cases/09-search-ranking.md), [ml ranking metrics](../../../ml/04-evaluation/01-classification-regression-ranking-metrics.md).
