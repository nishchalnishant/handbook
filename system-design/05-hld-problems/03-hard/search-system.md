---
module: "System Design / HLD Problems"
topic: "Web Search Engine (Google)"
subtopic: "Document-partitioned inverted index, delta-encoded postings with skip pointers, BM25 + PageRank multi-stage ranking, and real-time delta segments"
prerequisites: ["../../04-advanced-topics/03-internals/01-index-structures.md", "../../04-advanced-topics/03-internals/09-elasticsearch-internals.md", "../../02-building-blocks/03-data-partitioning/01-sharding.md"]
difficulty: "advanced"
tags: ["hld", "search-engine", "inverted-index", "bm25", "pagerank", "scatter-gather", "compression"]
status: "unread"
---

# Design a Web Search Engine (Google)

```mermaid
flowchart LR
    CRAWL["Web Crawler Fleet"] -->|"raw HTML"| S3[("Document Store (S3 / HDFS)")]
    CRAWL -->|"crawl-events"| K["Kafka"]
    K -->|"real-time (<1m)"| DELTA["In-Memory Delta Index"]
    S3 -->|"batch tokenize + build"| IDX["Document-Partitioned Index Shards"]
    S3 -->|"link graph (Spark)"| PR["PageRank Authority Store"]
    U["User Query"] --> QP["Query Parser & Spell Correct"]
    QP -->|"scatter-gather fan-out"| IDX
    QP -->|"scatter-gather fan-out"| DELTA
    IDX -->|"local top-K candidates"| MRG["Aggregator & ML Re-Ranker"]
    DELTA --> MRG
    PR -->|"query-independent score"| MRG
    MRG -->|"snippets + top 10"| U
```

## 1. The Problem & Intuition

Search is where the index structures from [Index Structures](../../04-advanced-topics/03-internals/01-index-structures.md) meet a corpus too big for any one machine. A web search engine continuously crawls billions of pages, builds compressed inverted indexes and link-graph authority scores, and returns the top 10 most relevant documents—complete with snippets and spell suggestions—within milliseconds of a query.

**Functional requirements:** crawl and refresh billions of web pages; tokenize, stem, and index page text into an inverted index; return top-10 ranked results for multi-term queries; combine text relevance (BM25) with link authority (PageRank), freshness, and click signals; support sub-minute freshness for breaking news; suggest spell corrections.

**Non-functional requirements:**

- Scale: 10B indexed documents (50 PB raw HTML), 100K queries/second, 10M updated/new pages/day (~115 docs/s). Every query touches every document shard, so the cost model is fan-out times queries per second, not queries per second alone.
- Latency: P99 query latency under 100 ms (target ~20 ms core execution to leave headroom for spell-check, personalization, and network).
- Freshness: breaking/updated pages searchable within 60 seconds of crawl.
- Availability: 99.99% uptime via replicated index shards.

**Why the naive design breaks.** Scanning documents with `LIKE '%term%'` is O(corpus size) and takes hours. Building an inverted index on one machine fails RAM/disk limits, while sharding the inverted index *by term* forces a multi-word `AND` query (`distributed AND systems`) to ship million-entry postings lists across the network and melts whichever shard owns common words like `"the"`. Finally, inserting live updates directly into sorted postings arrays requires O(N) rewrites, breaking both freshness and read latency.

## 2. First-Principles Mechanics

### Core entities

| Entity | Key Fields |
|---|---|
| `Page` | `doc_id`, `url`, `content_hash`, `doc_length`, `pagerank_score`, `crawled_at` |
| `Posting` | `doc_id`, `term_freq`, `positions[]` (stored delta-compressed per `term`) |
| `Link` | `from_doc_id`, `to_doc_id`, `anchor_text` |
| `ForwardSnippet` | `doc_id`, `title`, `url`, `summary_text` (SSD-backed for snippet extraction) |

### Document-partitioned vs term-partitioned sharding

| Sharding Strategy | Multi-Term `AND` Cost | Hot-Term Resilience | Query Fan-Out |
|---|---|---|---|
| Term-partitioned | Ships huge postings lists over the network to intersect | Poor: stopwords/viral terms overload one shard | Hits only `k` shards (1 per query term) |
| Document-partitioned | Local intersection inside each shard; returns only top-K IDs | Even: every shard owns an equal slice of documents | Fans out to all shards (`scatter-gather`) |

Web-scale engines **shard by document** (e.g., `hash(doc_id) % num_shards`) because postings intersection is I/O- and network-bound. Shipping a few hundred bytes of top-K candidates back from each shard is orders of magnitude cheaper than shipping a 10M-entry postings list across the datacenter. The price is that every query fans out to every shard, so each shard is replicated many times to absorb the full query rate, and the slowest shard sets the latency of the whole query.

Two serving-side tricks keep that price tolerable. A **results cache** keyed by normalized query absorbs the head of the query distribution (roughly half of traffic is repeated queries), and a **tiered index** keeps the highest-quality documents in a small first tier that is searched first, falling through to the larger tiers only when the first tier cannot fill the top-K. Index build also deduplicates near-identical pages (SimHash fingerprints over shingles, compared by Hamming distance) so that mirrors and scraped copies do not fill the result page.

### Postings compression, skip pointers, and DAAT intersection

Every postings list is sorted by `doc_id` (or by TF-IDF impact score in tiered/impact-ordered indexes). Because consecutive `doc_id` values increase monotonically, storing **delta gaps** (`101, 103, 303` instead of `101, 204, 507`) shrinks integers to small values that pack into 1–2 bytes via **VByte** or **Roaring bitmaps** (~5x–10x compression). During Document-At-A-Time (DAAT) `AND` intersection, embedded **skip pointers** let the cursor leapfrog blocks of non-matching `doc_id`s whenever one list is far ahead, cutting effective scan work by 10x–100x.

### Multi-stage retrieval funnel: BM25 + PageRank + early termination

You cannot run a heavyweight ML ranker over millions of matching pages in 20 ms. Instead, search uses a **multi-stage funnel**:

1. **Query-independent authority (offline):** Spark runs iterative **PageRank** (`PR(A) = (1 - d)/N + d * sum(PR(B) / OutLinks(B))`, damping factor `d = 0.85` ensuring Markov-chain convergence and escaping rank sinks) across the link graph weekly and stores one float per `doc_id`. At query time, authority is an O(1) lookup.
2. **Stage-1 candidate retrieval (per shard):** Compute **BM25** (`sum_term IDF * (TF * (k1 + 1)) / (TF + k1 * (1 - b + b * |d|/avgdl))` with `k1 = 1.5, b = 0.75`). By ordering high-impact postings first (or maintaining a dynamic WAND/Block-Max threshold), shards **early-terminate** after scoring ~200–1,000 top candidates—trading a negligible sliver of tail recall for a hard latency bound.
3. **Stage-2 re-ranking (aggregator):** Merge top-K from all shards and score only the ~200 survivors with expensive signals: learned ranker (LambdaMART), query-document CTR (de-biased for position), freshness decay, personalization, and Knowledge Graph answer boxes. Extract snippets from the SSD-backed forward index for the final 10 results.

### Real-time freshness via delta segments

Rewriting a sorted multi-gigabyte postings list on every newly crawled page is impossible. Following Lucene's **LSM/segment-merge architecture**, newly crawled documents (~115 docs/s) flow from Kafka into a small **in-memory delta index** (plus write-ahead log) inside each shard, searchable within seconds. Queries read both the immutable main segments and the live delta index, merging results at read time; a background compaction thread periodically merges delta segments into compressed read-only segments every few minutes.

## 3. Worked Numerical / Trace Example

```text
Corpus:             10B docs x ~300 unique terms/doc = ~3T postings (not 100B; each doc appears once per term it contains)
Raw postings size:  3T x 16 B (8 B doc_id + 4 B tf + 4 B pos) = 48 TB
Compressed:         delta + VByte averages ~2 B/posting -> ~6 TB (vs 48 TB raw, about 8x)
Shards:             6 TB / ~30 GB per shard (fits a 64 GB node with OS cache and delta) = ~200 document shards
Query load:         100K QPS, ~50% served by the results cache -> 50K QPS reach the index tier
                    Document partitioning means EVERY shard sees all 50K QPS
Replicas per shard: ~10 ms CPU per shard-query x 16 cores = ~1.6K QPS per node -> 50K / 1.6K = ~32 replicas
Fleet:              200 shards x ~32 replicas = ~6,400 index nodes (this is why hot-tier / tiered indexes exist)
Delta freshness:    115 docs/s x 300 terms x 16 B = ~550 KB/s = ~33 MB/min globally, ~165 KB/min per shard (negligible RAM)
Raw HTML & snippets: 10B x 5 KB = 50 PB raw (~10 PB LZ4 in S3); 10B x 200 B forward summary = 2 TB on fast SSD
Query latency:      5 ms (RAM postings lookup) + 10 ms (DAAT merge + BM25) + 5 ms (fan-out/merge) = ~20 ms (80 ms headroom under 100 ms SLA)
Tail at fan-out:    with 200 shards, P(at least one shard hits its own P99) = 1 - 0.99^200 = 87%, so the user-level P99 is dominated by per-shard P99.9
```

**Trace of `GET /api/v1/search?q=distributed+systems`:**

1. Query parser normalizes, stems (`system`), checks spell correction, and fans out the query in parallel to one replica of each of the 200 document shards (each shard also searches its live delta segment).
2. On Shard 3, `"distributed"` has 200K postings and `"systems"` has 4M postings. DAAT intersection uses skip pointers to leapfrog past non-matching `doc_id`s, reducing 4.2M postings to 1,200 intersections in ~3 ms, scoring BM25 + precomputed PageRank and retaining the local top 20 candidates.
3. The aggregator collects 200 x 20 = 4,000 candidates, keeps the ~200 best by stage-1 score, runs the LambdaMART + freshness + CTR re-ranker, fetches 200-byte forward summaries from SSD for the winning top 10, highlights query terms, and returns JSON in ~22 ms.

## 4. Minimal Code / Schema / Execution Pattern

```http
GET /api/v1/search?q=distributed+systems+interview&page=1&lang=en
Response 200: {
  "query": "distributed systems interview",
  "total_results": 4200000,
  "results": [
    {
      "doc_id": 101,
      "url": "https://example.com/ds-guide",
      "title": "Distributed Systems Interview Guide",
      "snippet": "...a comprehensive guide to distributed systems...",
      "rank_score": 0.94
    }
  ],
  "spell_suggestion": null
}
```

```python
from __future__ import annotations

from dataclasses import dataclass
import math


@dataclass(frozen=True)
class Posting:
    doc_id: int
    tf: int


def intersect_with_skip(
    list_a: list[Posting],
    list_b: list[Posting],
    skip_stride: int = 16,
) -> list[tuple[Posting, Posting]]:
    """DAAT postings intersection using stride-based skip jumps."""
    i, j = 0, 0
    matches: list[tuple[Posting, Posting]] = []
    n_a, n_b = len(list_a), len(list_b)
    while i < n_a and j < n_b:
        doc_a, doc_b = list_a[i].doc_id, list_b[j].doc_id
        if doc_a == doc_b:
            matches.append((list_a[i], list_b[j]))
            i += 1
            j += 1
        elif doc_a < doc_b:
            while i + skip_stride < n_a and list_a[i + skip_stride].doc_id <= doc_b:
                i += skip_stride
            i += 1
        else:
            while j + skip_stride < n_b and list_b[j + skip_stride].doc_id <= doc_a:
                j += skip_stride
            j += 1
    return matches


def bm25_term_score(
    tf: int,
    doc_len: int,
    avgdl: float,
    num_docs: int,
    df: int,
    k1: float = 1.5,
    b: float = 0.75,
) -> float:
    idf = math.log((num_docs - df + 0.5) / (df + 0.5) + 1.0)
    norm = 1.0 - b + b * (doc_len / avgdl)
    return idf * ((tf * (k1 + 1.0)) / (tf + k1 * norm))


def compute_pagerank(
    out_links: dict[int, list[int]],
    num_iters: int = 30,
    damping: float = 0.85,
) -> dict[int, float]:
    """Iterative PageRank handling dangling nodes (rank sinks)."""
    nodes = list(out_links.keys())
    n = len(nodes)
    ranks = {node: 1.0 / n for node in nodes}
    for _ in range(num_iters):
        dangling_sum = sum(ranks[u] for u, outs in out_links.items() if not outs)
        base = (1.0 - damping) / n + damping * (dangling_sum / n)
        next_ranks = {node: base for node in nodes}
        for u, outs in out_links.items():
            if outs:
                share = damping * ranks[u] / len(outs)
                for v in outs:
                    if v in next_ranks:
                        next_ranks[v] += share
        ranks = next_ranks
    return ranks


if __name__ == "__main__":
    p1 = [Posting(1, 2), Posting(5, 4), Posting(10, 1), Posting(42, 3)]
    p2 = [Posting(2, 1), Posting(5, 2), Posting(42, 5)]
    hits = intersect_with_skip(p1, p2, skip_stride=2)
    assert [(a.doc_id, a.tf, b.tf) for a, b in hits] == [(5, 4, 2), (42, 3, 5)]
    pr = compute_pagerank({1: [2, 3], 2: [3], 3: [1]})
    assert abs(sum(pr.values()) - 1.0) < 1e-6
```

## 5. Failure Modes, Tradeoffs & Production Reality

| Failure Mode | Symptom | Root Cause | Fix |
|---|---|---|---|
| Stopword / hot-term meltdown | Queries with `"the"` or `"2026"` spike P99 > 1s | Term-partitioned index concentrates giant postings on 1 host | Document-partitioned sharding + stopword pruning / WAND early termination |
| Unbounded tail latency | 1% of queries stall waiting for slow shard | Fan-out waits on all 200 shards synchronously | Hedged requests (retry slow shard after P95 threshold) + per-shard deadline |
| Stale breaking-news index | Newly published pages invisible for hours | Batch MapReduce rebuilds index only daily | In-memory delta index (~33 MB/min globally) merged continuously via segment compaction |
| Segment merge I/O storm | Query latency jumps every 5 minutes | Background Lucene merge saturates disk/CPU | Rate-limit merge I/O bandwidth and isolate compaction threads |
| Click feedback loop bias | Top result stays #1 regardless of quality | CTR feature rewards position 1 clicks unadjusted | Inverse propensity weighting / explore-exploit randomization in LTR |
| Cache stampede on a trending query | Index tier QPS spikes 10x for one query | Results-cache entry expires while a news event drives millions of identical queries | Single-flight per query key, stale-while-revalidate, short TTL with jitter (see [Caching Layer](../../02-building-blocks/02-performance/01-caching-layer.md)) |
| Dangling-node rank sink | PageRank mass disappears or fails to converge | Pages with zero outlinks trap random surfer weight | Redistribute dangling rank mass evenly and use damping `d = 0.85` |

**What breaks first in practice:** **tail latency on scatter-gather fan-out** and **multi-term intersection I/O on unpruned high-frequency terms**, not raw storage capacity. A single slow shard stalls the entire user response unless deadlines and hedged reads bound the tail.

## 6. Interview Angles

**[Easy] What is an inverted index, how does BM25 differ from raw TF-IDF, and what does PageRank add?**
An inverted index maps each normalized term to a sorted list of `(doc_id, tf, positions)` postings so lookups avoid scanning documents. BM25 improves on raw TF-IDF by saturating term frequency (100 repeats isn't 100x better than 10) and normalizing for document length. PageRank measures link-graph authority independently of the query, preventing keyword-stuffed spam pages from outranking authoritative sources.
**Cross-questions to expect:** Why store term positions inside postings? What do tokenizers and stemmers change about recall vs precision?
**Trap:** Treating PageRank as an online graph traversal at query time instead of a precomputed offline float lookup.

**[Medium] Compare term-partitioned vs document-partitioned sharding, and explain how postings compression speeds up queries.**
Term-partitioning lets a single-word query hit one shard, but multi-word `AND` queries must ship huge postings lists across nodes and common terms hotspot single servers. Document-partitioning fans every query out to all shards, but each shard intersects locally and returns only tiny top-K candidates. Compressing postings with sorted `doc_id` deltas, VByte/Roaring bitmaps, and skip pointers cuts memory 5x–10x and turns intersection into fast sequential/skipping cache reads.
**Cross-questions to expect:** How do you keep the index fresh within 60 seconds without rebuilding sorted arrays? How do you extract snippets without storing raw HTML in RAM?
**Trap:** Claiming term-partitioning is better for web search because "it avoids fan-out," ignoring cross-shard postings shipping and stopword hotspots.

**[Hard] Design multi-stage ranking with early termination, hedged scatter-gather under tail latency, and crawl-trap defense.**
Run a retrieval funnel: stage 1 scans impact-ordered or Block-Max WAND postings per document shard, early-terminating once upper-bound scores guarantee no unseen document can enter the local top-K; stage 2 re-ranks the merged ~200 survivors using LTR (BM25, PageRank, de-biased CTR, freshness). Bound scatter-gather tail latency via hedged shard requests and partial-result deadlines (return best-known results if 198 of 200 shards reply within 40 ms). On the crawler side, enforce per-domain politeness, URL normalization, Bloom-filter/RocksDB seen-set dedup, and depth/pattern caps against infinite calendar/session-ID crawl traps.
**Cross-questions to expect:** How do you prevent position bias when training a learned ranker on CTR? How do you invalidate a deleted or DMCA-removed URL immediately?
**Trap:** Scoring all millions of intersected documents with an ML model instead of bounding stage 1 and re-ranking only the surviving top few hundred.

## 7. Takeaways & Connections

- **Document-partitioning** wins over term-partitioning at web scale because local intersection + returning top-K avoids shipping giant postings lists and eliminates stopword hotspots.
- **Query-independent PageRank** is computed offline in batch so online serving is an O(1) lookup inside a multi-stage BM25 -> LTR funnel.
- **Delta segments + background compaction** deliver sub-minute freshness without mutating compressed read-only postings arrays in place.
- **Delta encoding + VByte/Roaring + skip pointers** shrink the index into RAM and cut intersection I/O by an order of magnitude.

Related: [Elasticsearch Internals](../../04-advanced-topics/03-internals/09-elasticsearch-internals.md), [Index Structures](../../04-advanced-topics/03-internals/01-index-structures.md), [Sharding](../../02-building-blocks/03-data-partitioning/01-sharding.md), [Caching Layer](../../02-building-blocks/02-performance/01-caching-layer.md), [Bloom Filter](../../02-building-blocks/02-performance/04-bloom-filter.md), [Web Crawler](../01-easy/web-crawler.md), [Typeahead Search](../02-medium/typeahead-search.md). Frameworks: [HLD Template](../../07-interview-templates/01-frameworks/01-hld-template.md), [Capacity Estimation](../../07-interview-templates/02-cheat-sheets/02-capacity-estimation.md), [Trade-offs Cheat Sheet](../../07-interview-templates/02-cheat-sheets/01-trade-offs-cheat-sheet.md).
