---
module: "13 — ML System Design"
topic: "Search Ranking System"
subtopic: "Query Understanding, Hybrid BM25 + Dense RRF, LambdaMART & Position-Bias IPS"
prerequisites: ["../01-ml-system-design-framework.md", "../02-ml-engineering-and-patterns.md"]
difficulty: "intermediate"
tags: ["system-design", "search-ranking", "bm25", "dense-retrieval", "rrf", "lambdamart", "ips"]
status: "unread"
---
# Search Ranking System Design

```mermaid
flowchart LR
    Q["User Query<br/>(1M QPS, <200 ms P99)"] --> QU["Query Understanding<br/>(Spell · Intent · Entities · Synonyms <5 ms)"]
    QU --> BM["Lexical Retrieval<br/>(BM25 Inverted Index <20 ms)"]
    QU --> ANN["Dense Two-Tower Retrieval<br/>(FAISS HNSW <30 ms)"]
    BM --> RRF["Hybrid Fusion (RRF)<br/>(Top 1,000 Candidates <5 ms)"]
    ANN --> RRF
    RRF --> LTR["Stage 2: LambdaMART Ranker<br/>(nDCG@10 Listwise GBDT <50 ms)"]
    LTR --> RERANK["Re-ranking & Policy<br/>(MMR Diversity · Freshness <10 ms)"]
    RERANK -->|"Clicks + Position Logs"| IPS["IPS Debiasing + Editorial Holdout<br/>(Counterfactual Eval)"]
    IPS --> LTR
```

## 1. The Problem & Intuition

At web or e-commerce search scale (`1M QPS`, `10B+` documents, `<200 ms` P99 latency), a single ranking model cannot inspect every document against the query. Yet fast lexical retrieval (`BM25`) fails whenever the user and author use different words (`"cheap flights"` vs. `"affordable airfare"`, or `"heart attack"` vs. `"myocardial infarction"`), while pure dense embeddings struggle on exact SKUs, error codes, and rare proper nouns.

Production search solves both constraints through a **hybrid recall + precision funnel**: query understanding normalizes intent (`<5 ms`), **BM25 + Two-Tower ANN** retrieve complementary lexical and semantic candidates fused via scale-invariant **Reciprocal Rank Fusion (RRF)** (`<55 ms`), **LambdaMART** optimizes graded top-of-page **nDCG** (`<50 ms`), and **Inverse Propensity Scoring (IPS)** prevents click logs from locking yesterday's top results at position 1 forever.

---

## 2. First-Principles Mechanics

### Query Understanding & Hybrid Recall (`BM25` + Two-Tower `RRF`)

Before touching any index, **Query Understanding** cleans noisy user input: edit-distance spell correction (`SymSpell`), intent classification (`navigational`, `informational`, `transactional`), named-entity extraction (`brand`, `location`, `model`), and bounded synonym expansion.

Retrieval then runs two parallel arms over `10B` documents:
1. **BM25 (Lexical Inverted Index):** Saturates term frequency via $k_1 \in [1.2, 2.0]$ (preventing keyword stuffing) and normalizes document length against corpus average `avgdl` via $b = 0.75$:
   $$\text{BM25}(q, d) = \sum_{t \in q} \text{IDF}(t) \cdot \frac{\text{tf}(t, d) \cdot (k_1 + 1)}{\text{tf}(t, d) + k_1 \left(1 - b + b \cdot \frac{|d|}{\text{avgdl}}\right)}$$
2. **Dense Two-Tower ANN (`FAISS` HNSW / IVF):** Independently embeds queries and documents into normalized vectors trained with temperature-scaled in-batch softmax + hard negatives.
3. **Reciprocal Rank Fusion (RRF):** Because BM25 scores (`0–30+`) and cosine similarities (`[-1, 1]`) live on incomparable scales, fuse by rank position ($k = 60$):
   $$\text{RRF}(d) = \sum_{r \in \{\text{BM25}, \text{Dense}\}} \frac{1}{k + \text{rank}_r(d)}$$

### Learning to Rank (`LambdaMART`) & `nDCG@K`

Pointwise BCE/MSE scores documents independently and ignores list order. Search evaluates graded relevance discounted logarithmically by slot position:

$$\text{DCG}_k = \sum_{i=1}^{k} \frac{2^{\text{rel}_i} - 1}{\log_2(i + 1)}, \qquad \text{nDCG}_k = \frac{\text{DCG}_k}{\text{IDCG}_k}$$

Because sorting is non-differentiable, **LambdaMART** computes virtual pairwise gradients scaled by the change in `nDCG` if documents $i$ and $j$ were swapped:

$$\lambda_{ij} = -\frac{|\Delta \text{nDCG}_{ij}|}{1 + e^{s_i - s_j}}$$

Key LTR features span **Query** (length, intent, historical query CTR), **Document** (PageRank, freshness, authority), **Query-Document** (multi-field BM25, embedding cosine, exact title match), and **User-Document** (domain affinity, geo match).

### Position Bias & IPS Correction

Users click position 1 (`~40%` examine rate) far more than position 5 (`~10%` examine rate) regardless of true relevance. Training on raw clicks reinforces existing rankings; training on **skips-above-clicks** `(clicked doc, skipped higher-ranked doc)` plus **IPS weights** ($w = 1 / P(\text{examine} \mid \text{position})$, estimated via small randomized interleaving swaps) recovers unbiased preference signals—evaluated against held-out **editorial human relevance judgments** to avoid circular click evaluation.

---

## 3. Worked Numerical / Trace Example

### Part A: Hybrid RRF Fusion (`k = 60`)

Suppose for query `"affordable airfare to tokyo"`, Document `D1` ranks **#4** in BM25 and **#1** in Dense retrieval, while Document `D2` ranks **#1** in BM25 (keyword match on `"tokyo"`) and **#20** in Dense retrieval:
- $\text{RRF}(D_1) = \frac{1}{60 + 4} + \frac{1}{60 + 1} = \frac{1}{64} + \frac{1}{61} = 0.015625 + 0.016393 = \mathbf{0.032018}$
- $\text{RRF}(D_2) = \frac{1}{60 + 1} + \frac{1}{60 + 20} = \frac{1}{61} + \frac{1}{80} = 0.016393 + 0.012500 = \mathbf{0.028893}$
`D1` wins fused retrieval (`0.0320 > 0.0289`) without needing arbitrary score-normalization constants between BM25 and cosine similarity.

### Part B: `nDCG@3` Calculation by Hand

Suppose ideal graded relevance labels (`0–3` scale) for the top 3 results are `[3, 2, 1]`, while our ranker outputs `[2, 3, 0]`:
1. **Model DCG@3:**
   $$\text{DCG}_3 = \frac{2^2 - 1}{\log_2(2)} + \frac{2^3 - 1}{\log_2(3)} + \frac{2^0 - 1}{\log_2(4)} = \frac{3}{1.0} + \frac{7}{1.58496} + 0 = 3.000 + 4.4165 = 7.4165$$
2. **Ideal IDCG@3 (for `[3, 2, 1]`):**
   $$\text{IDCG}_3 = \frac{2^3 - 1}{\log_2(2)} + \frac{2^2 - 1}{\log_2(3)} + \frac{2^1 - 1}{\log_2(4)} = 7.000 + \frac{3}{1.58496} + \frac{1}{2.0} = 7.000 + 1.8928 + 0.500 = 9.3928$$
3. **Normalized nDCG@3:**
   $$\text{nDCG}_3 = \frac{7.4165}{9.3928} \approx \mathbf{0.7896}$$

---

## 4. Minimal Production / Reference Pattern

```python
from __future__ import annotations

import math
from collections import defaultdict


def bm25_term_score(tf: int, df: int, doc_len: int, avgdl: float, n_docs: int, k1: float = 1.5, b: float = 0.75) -> float:
    """Single-term BM25 contribution with TF saturation and length normalization."""
    idf = math.log((n_docs - df + 0.5) / (df + 0.5) + 1.0)
    norm = 1.0 - b + b * (doc_len / max(avgdl, 1e-6))
    return idf * (tf * (k1 + 1.0)) / (tf + k1 * norm)


def reciprocal_rank_fusion(ranked_lists: list[list[str]], k: int = 60) -> list[tuple[str, float]]:
    """Scale-invariant rank fusion across lexical and dense retrievers."""
    scores: dict[str, float] = defaultdict(float)
    for results in ranked_lists:
        for rank_zero_idx, doc_id in enumerate(results):
            scores[doc_id] += 1.0 / (k + rank_zero_idx + 1)
    return sorted(scores.items(), key=lambda x: x[1], reverse=True)


def ndcg_at_k(relevances: list[int], k: int) -> float:
    """Compute nDCG@K using graded relevance labels."""
    def dcg(rels: list[int]) -> float:
        return sum((2 ** r - 1) / math.log2(idx + 2) for idx, r in enumerate(rels[:k]))

    ideal = dcg(sorted(relevances, reverse=True))
    return dcg(relevances) / ideal if ideal > 0 else 0.0


def ips_weighted_clicks(clicks: list[int], positions: list[int], propensities: dict[int, float], clip_max: float = 10.0) -> list[float]:
    """Clipped Inverse Propensity Scoring to debias click feedback."""
    weights = []
    for c, pos in zip(clicks, positions):
        p = max(propensities.get(pos, 1.0), 1e-4)
        w = min(1.0 / p, clip_max)
        weights.append(c * w)
    return weights


if __name__ == "__main__":
    fused = reciprocal_rank_fusion(
        [["D2", "D3", "D4", "D1"], ["D1"] + [f"X{i}" for i in range(18)] + ["D2"]],
        k=60,
    )
    assert fused[0][0] == "D1" and abs(fused[0][1] - (1 / 64 + 1 / 61)) < 1e-6

    score_ndcg = ndcg_at_k([2, 3, 0], k=3)
    assert abs(score_ndcg - 0.7896) < 1e-3, score_ndcg

    w_clicks = ips_weighted_clicks([1, 1], [1, 5], {1: 0.45, 5: 0.10})
    assert abs(w_clicks[1] - 10.0) < 1e-6
    print(f"RRF top: {fused[0]} | nDCG@3: {score_ndcg:.4f} | IPS weights: {w_clicks}")
```

---

## 5. Failure Modes, Tradeoffs & Reality

| Failure Mode | Symptom | Root Cause | Fix |
|---|---|---|---|
| **Lexical-Semantic Scale Drift** | Weighted `0.5 * BM25 + 0.5 * cosine` collapses on long queries | Raw BM25 grows unboundedly with query length while cosine stays in `[-1, 1]` | Fuse via rank-only **RRF** or learn per-query LTR fusion features |
| **Good-Abandonment Mislabeling** | Helpful answer-box queries lose ranking priority | Treating `"skipped result above lower click"` or zero-click SERPs as hard negatives | Discount skips when snippet/instant-answer satisfies intent; check dwell time |
| **Circular Click Evaluation** | Offline click metric climbs while editorial relevance drops | Evaluating a click-trained ranker on biased click logs | Hold out **editorial human judgments** & run small randomized interleaving checks |
| **Mean nDCG Normalization Masking** | Navigational queries inflate average `nDCG@10` | Per-query `DCG / IDCG` hides weak tail/exploratory queries inside global mean | Slice `nDCG` by query intent (`head`, `torso`, `tail`, `navigational` vs `exploratory`) |
| **ANN Index / Feature Skew** | Head queries fast (`10 ms`), tail queries miss fresh docs | Nightly HNSW rebuild lag; offline feature re-computation diverges from online | Streaming incremental inverted/ANN delta lane + serve-time feature logging |

**What breaks first in practice:** **Query-intent mismatch and stale index freshness**, not LambdaMART tree depth. If a breaking-news query hits an hourly-rebuilt dense index without a real-time lexical delta lane, semantic quality lags reality by hours regardless of ranker sophistication.

---

## 6. Interview Angles

### [Easy] Why is nDCG preferred over Precision@K for evaluating search ranking?
Precision@K treats a hit at slot 1 identically to a hit at slot 10 and forces binary relevance. **nDCG** discounts logarithmically by position (`1.0` at slot 1 vs. `0.29` at slot 10, matching steep scroll drop-off) and handles **graded relevance** (`3/3` beats `1/3`). Always slice nDCG by query class (`navigational` vs `exploratory`), because per-query `IDCG` normalization lets trivial one-answer navigational queries flatter global averages.

**Cross-questions to expect:**
- *Is the $\log_2(i+1)$ discount empirically fitted to user eye-tracking?* -> No—it is a tractable closed form; mobile vs. desktop attention drops even steeper than $\log_2$.

**Trap:** Relying solely on global mean nDCG without slicing head vs. long-tail queries.

### [Medium] How do you eliminate vocabulary mismatch between user queries and documents without breaking exact-match queries?
Combine **BM25** (exact lexical match for SKUs, brand names, and rare terms) with **Two-Tower dense retrieval** (embedding paraphrases like `"cheap flights"` and `"affordable airfare"` into nearby vectors) via **Reciprocal Rank Fusion (RRF)** (`k=60`), augmented by lightweight query spell correction and synonym expansion. For latency-tolerant high-value tail queries, optionally run a cross-encoder re-ranker on the top `20–50` results.

**Cross-questions to expect:**
- *Why use RRF instead of a fixed linear combination of BM25 and cosine scores?* -> BM25 and cosine live on shifting, incomparable scales; rank-based RRF is scale-invariant out of the box.

**Trap:** Replacing BM25 entirely with dense vectors—dense encoders notoriously blur exact part numbers, error codes, and rare entity strings.

### [Hard] How do you train an LTR model purely from noisy click logs without reinforcing position bias?
Log impressions with exact positions and serving features, estimate position examination propensities $P(\text{examine} \mid k)$ via small **randomized pairwise swaps / interleaving** (minimizing live UX degradation) or EM click models, and train **LambdaMART** with **clipped IPS weights** ($1 / \hat{p}_k$) over `(clicked doc, skipped higher doc)` pairs—filtering out `"good abandonment"` skips. Critically, evaluate on **held-out editorial human labels** rather than click logs to prevent circular validation.

**Cross-questions to expect:**
- *Why clip IPS weights?* -> Tiny propensities at position 10+ explode $1/p_k$ and destabilize gradient variance; clipping trades tiny bias for massive variance reduction.

**Trap:** Evaluating a click-trained ranker solely on click metrics, which rewards matching the old ranker's position bias.

---

## 7. Takeaways & Connections

- Production search pairs **Query Understanding -> Hybrid BM25 + Dense RRF -> LambdaMART (`nDCG`) -> MMR Re-ranking** inside a `<200 ms` budget.
- Always debias click logs via **clipped IPS + randomized interleaving** and validate against **editorial human judgments** sliced by query intent.
- **Previous case:** [News Feed Ranking](08-news-feed-ranking.md) | **Next case:** [Personalization System](10-personalization.md).
- **LLM/RAG follow-on:** [Hybrid Search & Reranking](../../../ai-engineering/05-rag-systems/03-hybrid-search-and-reranking.md) and [ML System Design Framework](../01-ml-system-design-framework.md).
