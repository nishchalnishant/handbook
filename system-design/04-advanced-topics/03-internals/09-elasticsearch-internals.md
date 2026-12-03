---
module: "System Design / Advanced Topics"
topic: "Elasticsearch Internals"
subtopic: "Inverted index, analyzers, Lucene segments, refresh/translog, BM25, shard routing and sizing"
prerequisites: ["01-index-structures.md"]
difficulty: "advanced"
tags: ["elasticsearch", "lucene", "inverted-index", "bm25", "sharding", "search"]
status: "unread"
---

# Elasticsearch Internals

```mermaid
flowchart LR
    D["Document"] --> A["Analyzer (tokenize, lowercase, stem)"]
    A --> B["In-memory buffer + translog"]
    B -->|"refresh (1s)"| S["New immutable segment (searchable)"]
    S -->|"merge"| M["Larger segment"]
    Q["Query"] --> CO["Coordinator"]
    CO -->|"scatter"| SH["Shards (primary or replica)"]
    SH -->|"gather top hits"| CO
```

## 1. The Problem & Intuition

A SQL `LIKE '%running%'` cannot use a B-Tree because the prefix is unknown, so the database scans every row and string-matches each one. For a million documents that is slow; for a billion it is unusable. Search also needs ranking, typo and plural tolerance, and combination of many terms, none of which a table scan offers.

Elasticsearch flips the storage direction. Instead of document to words, it stores word to documents, like the glossary at the back of a textbook. A multi-word query becomes a lookup of a few posting lists and an intersection or union. Because one machine cannot hold the whole index, Elasticsearch wraps the single-node Apache Lucene library in a distributed layer that splits the index into shards. The mental model that follows from this: Elasticsearch is a derived, search-optimized read model, not a source of truth.

## 2. First-Principles Mechanics

### Inverted index and analyzers

Indexing `"The foxes are running"` passes through an analyzer: a character filter strips markup, the tokenizer splits on word boundaries, token filters lowercase, drop stop words, and stem (`foxes` to `fox`, `running` to `run`). The root terms go into the index as `term -> [doc ids]`, with frequencies and positions. The query string passes through the same analyzer, so `fox run` matches. A query like `lazy fox` fetches two posting lists and merges them. Postings and scoring structures are covered in [index structures](01-index-structures.md).

### Segments, refresh, translog

A Lucene shard is a set of **immutable segments**. New documents sit in an in-memory buffer and become searchable only when a **refresh** writes a new segment, by default every 1 second. That is why search is near-real-time, not real-time. Immutability has consequences:

- A delete only marks a tombstone, and an update is delete plus re-index. Space returns only when a background **merge** compacts small segments into larger ones, an LSM-like cost (compare [database internals](../../03-scaling/02-database-internals.md)).
- Durability comes from the **translog**, a write-ahead log fsynced before acknowledging. Refresh makes data searchable; **flush** makes it durable in segment files and trims the translog.
- For bulk loads, raise `refresh_interval` (or set `-1`) and refresh once at the end to cut segment churn.

### Scoring

Results are ranked with **BM25**. Score rises with term frequency in the document, falls with how many documents contain the term (IDF), and is normalized by field length, so a hit in a short title outranks one in a long body.

### Shards, replicas, routing

A document goes to shard `hash(routing_key) % number_of_primary_shards`, with `_id` as the default routing key. Because the divisor is baked into routing, the **primary shard count is fixed at index creation**; resharding means reindexing into a new index (or using the split/shrink APIs). **Replicas** are extra copies for read throughput and failover; a search hits one copy of each shard. A query runs scatter-gather: the coordinator asks one copy of every shard for its top `from+size` hits, then merges them.

### Cluster behavior

Master-eligible nodes elect a master by quorum (`2f+1` voting nodes), the same logic as the [consensus algorithms](../../01-foundations/05-advanced-distributed-theory/02-consensus-algorithms.md) lesson. Elasticsearch is a JVM process: keep heap at or below roughly 31GB (compressed object pointers), use `doc_values` for aggregations and sorting, and avoid fielddata on high-cardinality text.

## 3. Worked Numerical / Trace Example

### Shard sizing for log search

Requirement: 100GB/day raw ingest, 30 days retention, 1 replica, daily indices, target shard size about 30GB. Assume the on-disk index is about 1.1 times raw.

```text
indexed per day            = 100GB * 1.1             = 110GB
primaries per daily index  = ceil(110 / 30)          = 4 shards (~27.5GB each)
retained primary data      = 110GB * 30              = 3,300GB = 3.3TB
with 1 replica             = 3.3TB * 2               = 6.6TB
primary shards total       = 4 * 30                  = 120
all shards (with replicas) = 120 * 2                 = 240
```

Disk watermark: plan to use at most 85 percent of each 1TB node.

```text
nodes = ceil(6.6TB / (1TB * 0.85)) = ceil(7.76) = 8 data nodes
shards per node = 240 / 8 = 30   (comfortably below thousands-of-shards territory)
```

Using 5 shards for a 110GB day would give 22GB shards, also fine; using 100 shards per day would give 1.1GB shards and 3,000 primaries in total, the oversharding trap.

### Routing and gather trace

```text
index docs, 5 primaries: hash("order-42") % 5 = 2  -> primary P2, replicate to R2
search "black running shoes" size=10:
  coordinator -> one copy each of P0..P4, each returns top 10 (score, id)
  coordinator merges 50 candidates -> global top 10 -> fetch phase gets _source
deep page from=9990,size=10: every shard returns 10,000 hits -> 50,000 merged
```

## 4. Minimal Code / Config / Execution Pattern

```json
PUT /logs-2026.06.30
{
  "settings": {
    "number_of_shards": 4,
    "number_of_replicas": 1,
    "refresh_interval": "5s"
  },
  "mappings": {
    "properties": {
      "msg":     { "type": "text", "analyzer": "english" },
      "service": { "type": "keyword" },
      "ts":      { "type": "date" }
    }
  }
}
```

```json
GET /logs-*/_search
{
  "size": 20,
  "query": { "bool": {
    "must":   [ { "match": { "msg": "timeout error" } } ],
    "filter": [ { "term": { "service": "checkout" } } ] } },
  "sort": [ { "ts": "desc" }, { "_id": "asc" } ],
  "search_after": [ 1782800000000, "a1b2c3" ]
}
```

## 5. Failure Modes, Tradeoffs & Reality

| Failure Mode | Symptom | Root Cause | Fix |
|---|---|---|---|
| Doc not found right after index | Search misses new doc | Near-real-time refresh interval | Wait ~1s or use `?refresh` in tests |
| Cannot add capacity by shards | Index full, hot shards | Primary count fixed by routing formula | Reindex or split into a larger index |
| Oversharding | Heap pressure, slow cluster state | Thousands of tiny shards, fixed overhead each | Target 10 to 50GB shards, use rollover |
| Space not freed on update | Disk stays high | Immutable segments, delete is a tombstone | Wait for merge, avoid frequent updates |
| Node looks dead | Timeouts, no crash | Long JVM GC from fielddata or big aggregations | Cap heap, use `doc_values` |
| Deep pagination OOM | Slow or failing late pages | Each shard returns `from+size` | `search_after` or scroll |
| Data loss on rebuild | Index lost, no recovery path | Used as source of truth | Feed from DB via [CDC](../../01-foundations/05-advanced-distributed-theory/03-change-data-capture.md), reindex on demand |

What breaks first in practice is shard topology: too many shards from default per-day indices, or too few primaries chosen at creation that later force a reindex under load.

## 6. Interview Angles

**[Easy]** Why Elasticsearch instead of `LIKE '%kw%'`?
A leading-wildcard `LIKE` cannot use a B-Tree and scans every row. An inverted index maps terms to documents, so search is a few posting-list lookups plus intersection, and it adds analysis and ranking.
**Cross-questions to expect:** What does the analyzer do? Why use the same analyzer at query time?
**Trap:** Saying Elasticsearch replaces the primary database.

**[Medium]** You indexed a document and search cannot find it. Is that a bug?
No. Documents become visible on the next refresh (default 1s); the translog protects durability meanwhile. Refresh is about visibility, flush about durability.
**Cross-questions to expect:** What is a segment? How does update work? How tune for bulk load?
**Trap:** Confusing refresh with flush.

**[Hard]** The index is at capacity. Why can you not just add shards?
Routing is `hash % primary_count`; changing the count would misroute existing documents. You reindex into a new index with more primaries, use split/shrink, or design time-based indices with rollover so new capacity arrives with each new index. Size shards 10 to 50GB; avoid oversharding.
**Cross-questions to expect:** How does a search execute across shards? How does BM25 rank? Why deep pagination is costly?
**Trap:** Increasing replicas, which adds read capacity but not write or storage capacity per document.

## 7. Takeaways & Connections

- Inverted index plus analyzer gives fast ranked text search; Lucene segments are immutable, so deletes and updates are deferred to merges.
- Refresh controls visibility (1s), translog and flush control durability.
- Primary shard count is a one-way door; size shards 10 to 50GB and plan retention with rollover.
- Treat it as a derived index fed by CDC; keep the source of truth elsewhere.
- Related: [index structures](01-index-structures.md), [autocomplete](../../05-hld-problems/01-easy/autocomplete.md), [typeahead search](../../05-hld-problems/02-medium/typeahead-search.md), [web search engine](../../05-hld-problems/03-hard/search-system.md), [GitHub design](../../05-hld-problems/03-hard/github-code-repo.md), [RAG system](../../05-hld-problems/03-hard/rag-system.md).
