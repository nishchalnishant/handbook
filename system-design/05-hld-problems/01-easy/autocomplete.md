---
module: "System Design / HLD Problems"
topic: "Autocomplete / Typeahead Search"
subtopic: "Trie with cached top-K, hybrid batch plus streaming freshness, CDN and replica scaling"
prerequisites: ["../../02-building-blocks/02-performance/01-caching-layer.md"]
difficulty: "beginner"
tags: ["hld", "autocomplete", "trie", "typeahead", "ranking", "caching"]
status: "unread"
---

# Design Autocomplete / Typeahead Search

```mermaid
flowchart LR
    U["Browser (debounced 150ms)"] -->|"GET /autocomplete?q=sys"| CDN["CDN (TTL 60s)"]
    CDN -->|"miss"| LB["Load Balancer"]
    LB --> S["Autocomplete Service"]
    S -->|"hit"| R["Redis (prefix to top-10)"]
    S -->|"miss"| T["In-memory Trie (top-K per node)"]
    L["Search Logs"] --> K["Kafka"]
    K --> A["Aggregator (hourly counts)"]
    A --> B["Trie Builder"]
    B -->|"hot swap snapshot"| T
    K --> F["Flink (5-min window)"]
    F -->|"trending"| R
```

## 1. The Problem & Intuition

The [caching layer](../../02-building-blocks/02-performance/01-caching-layer.md) idea (answer repeated reads from memory) is the starting point here, but a cache of whole answers is not enough: the key space is every prefix anyone might type, so the real question is what to precompute. A user types "sys" into a search box and expects "system design", "system error", "syscall" to appear before their next keystroke. Asked at Amazon, Google, LinkedIn and Twitter; difficulty easy, but the interviewer is testing whether you can turn a ranking problem into an O(prefix length) read.

**Functional requirements**

1. Given a prefix, return the top 5-10 completions ranked by popularity.
2. Trending queries (breaking news) show up within minutes, not at the next nightly rebuild.
3. Optionally boost the user's own history (personalization).
4. Support Unicode and non-ASCII prefixes.

**Non-functional requirements**

- Scale: 10M users, 1B searches/day, roughly 5 autocomplete requests per search (one per keystroke after debouncing).
- Latency: under 50 ms P99; it must feel instant.
- Freshness: a new trending query visible within 5 minutes.
- Storage: the top 1M suggested queries at about 100 bytes each is 100 MB of raw text.

**Why the naive design breaks.** The obvious approach is `SELECT query FROM queries WHERE query LIKE 'sys%' ORDER BY freq DESC LIMIT 10`. A prefix scan plus a sort over every match runs on every keystroke, and short prefixes like "s" match millions of rows. Even with a B-tree on `query`, ranking by frequency forces you to touch the entire matching range. A plain trie fixes the prefix lookup, but finding the top 10 under node "s" still means walking its whole subtree. The design hinges on removing that subtree walk from the read path.

**Scope decisions to state aloud.** Suggestions come from past query logs (not document titles), so this is a ranking problem over a small, slowly changing corpus. Matching is prefix-only; typo tolerance and infix matching are follow-ups (see the Hard question below). Results are filtered through a blocklist before they are ever shown.

## 2. First-Principles Mechanics

### Trie with precomputed top-K per node

A trie has one character per node; the path from the root spells a prefix. The key move is to store the top-10 suggestions at every node, computed at build time:

```text
Node "s":    top10 = ["system design", "search", "sports", ...]
Node "sy":   top10 = ["system design", "syscall", "syntax error", ...]
Node "sys":  top10 = ["system design", "syscall", "sys info", ...]
```

A lookup walks the trie to the prefix node and returns its cached list: O(prefix length), independent of how many queries share the prefix. You are trading build-time work and extra memory for a bounded, sub-millisecond read, which is the right trade because reads outnumber trie rebuilds by millions to one. A candidate who describes a trie but still ranks at query time has the data structure without the insight.

**Size.** 1M queries at an average of 20 characters is up to 20M nodes. At about 50 bytes per node (char, children map, score) that is roughly 1 GB, which fits on one modern server. **Compression** merges chains of single-child nodes ("sys" followed only by "t" becomes "syst"), cutting memory 2-5x. **Serialization** is a flat DFS pre-order byte array, loaded from S3 or Redis on startup; servers pick up a new snapshot every 5 minutes and hot-swap it without downtime.

### Freshness: two paths with different cost profiles

A trie rebuilt every 15 minutes cannot show a query that started trending 90 seconds ago. Options:

| Approach | Freshness | Cost / risk |
|---|---|---|
| Batch rebuild every 5 min (Kafka to aggregator to trie builder) | about 5 min lag | Rebuild and swap on every server; simple |
| Streaming (Kafka to Flink, 5-min sliding window, push to Redis hot tier) | seconds to 30 s | Streaming infra; only covers spikes |
| **Hybrid (recommended)** | trie 15 min, hot tier 30 s | Merge, dedupe and re-rank at read time |

In the hybrid, the stable long tail comes from the trie and a Redis hot tier overlays currently trending queries; the service merges both. Ranking uses a decayed score so spikes rise fast and stale queries fall off:

```text
score = freq_last_1h * 4 + freq_last_24h * 2 + freq_last_week * 1
```

### Scaling: replicate first, shard reluctantly

Because the trie is only about 1 GB, every server holds all of it and you scale by adding identical replicas, with no cross-shard fan-out. Shard by prefix range (a-f, g-m, ...) only when the trie outgrows RAM. First-character sharding hot-spots on popular letters such as "s" and "t", so shard on a hash of a longer prefix instead (see [sharding](../../02-building-blocks/03-data-partitioning/01-sharding.md)).

**CDN and client caching.** About 80% of requests are common prefixes ("the", "how", "sys"). A CDN caches `GET /autocomplete?q=sys` for 60 s, cutting origin load about 5x. The client debounces 150 ms after the last keystroke and keeps the last 5 prefixes in memory, so deleting a character serves the shorter prefix instantly.

**Personalization.** Blend after the base lookup: `personalized = global * 0.7 + user_affinity * 0.3`, with affinity from the user's recent queries held in session cache. It adds under 1 ms and avoids a per-user database call on the hot path.

## 3. Worked Numerical / Trace Example

```text
Searches:        1B / day
Avg search QPS:  1e9 / 86,400            = ~11.6K  -> ~12K/s
Autocomplete:    12K * 5 keystrokes      = 60K QPS average
Peak (3x):                               = ~180K QPS
CDN hit 80%:     180K * 0.2              = 36K QPS reach origin
Server capacity: < 1 ms per lookup       = ~5K QPS/server (conservative)
Origin servers:  36K / 5K                = ~8 (use 12-15 for headroom and N+2)
Without CDN:     180K / 5K               = 36 servers
Trie memory:     1M queries * 20 chars   = 20M nodes * 50 B = 1 GB per replica
Raw text:        1M * 100 B              = 100 MB
Response size:   10 suggestions * ~30 B  = ~300 B -> 36K * 300 B = ~11 MB/s origin egress
```

Trace for "sys": the CDN misses, the service checks Redis (`prefix:sys`), misses, walks s then y then s in the trie, returns the cached top-10 from node "sys", merges any trending entries from the hot tier, applies the personalization boost, and writes the result back to Redis with a 60 s TTL.

## 4. Minimal Code / Config / Execution Pattern

```http
GET /api/v1/autocomplete?q=sys&limit=5&user_id=u123
200 OK
{
  "suggestions": [
    { "text": "system design", "score": 98250 },
    { "text": "system error",  "score": 45100 },
    { "text": "syscall",       "score": 12300 }
  ]
}
```

`q` is the typed prefix, `limit` defaults to 5, `user_id` is optional and enables personalization.

```python
import heapq


class TrieNode:
    __slots__ = ("children", "top")

    def __init__(self):
        self.children = {}
        self.top = []  # list of (score, query), best first, length <= K


class Trie:
    def __init__(self, k=10):
        self.root = TrieNode()
        self.k = k

    def insert(self, query, score):
        node = self.root
        for ch in query:
            node = node.children.setdefault(ch, TrieNode())
            # maintain top-K at every node on the path
            node.top.append((score, query))
            node.top = heapq.nlargest(self.k, node.top)

    def suggest(self, prefix):
        node = self.root
        for ch in prefix:
            node = node.children.get(ch)
            if node is None:
                return []
        return [q for _, q in node.top]


def merge_hot(trie_results, hot_results, limit=10):
    seen, out = set(), []
    for q in hot_results + trie_results:  # trending first
        if q not in seen:
            seen.add(q)
            out.append(q)
    return out[:limit]
```

Insertion is O(L * K log K) per query, paid at build time; `suggest` is O(L). In production the builder does not insert one query at a time: it sorts the aggregated counts once, inserts in descending score order, and each node simply stops accepting entries after K, which removes the heap work.

## 5. Failure Modes, Tradeoffs & Reality

| Failure Mode | Symptom | Root Cause | Fix |
|---|---|---|---|
| Stale suggestions | Breaking news absent for 15+ min | Trie only rebuilt on batch schedule | Redis hot tier fed by Flink, merged at read |
| Trie too big for RAM | OOM on load, slow swaps | Long-tail queries kept forever | Prune to top-N, compress chains, then shard by prefix hash |
| Shard hot-spot | One server saturated | Sharding by first letter | Hash-based or finer-grained prefix shards |
| Cache stampede on trend | Origin spike when CDN TTL expires | Many clients miss on the same popular prefix | Request coalescing, jittered TTL (see [lab 03](../../labs/03_cache_policies_and_stampede.py)) |
| Offensive or spam suggestions | Bad autocomplete shown | Ranked purely on frequency | Blocklist filter at build and at read |
| Prefix-poisoning spam | A spam phrase ranks for common prefixes | Bots issue one query millions of times | Count unique users per query (not raw hits), cap per-user contribution, review queue for fast risers |
| Bad hot swap | Latency spikes at snapshot load | Loading while serving | Load into a new object, atomic pointer swap |

**What breaks first in practice:** freshness and abuse, not QPS. A 1 GB read-only replica serving a CDN-fronted 60 s cache is nearly free to scale; the pain is a stale trie during a news event and a coordinated query-spam campaign gaming the frequency counts.

## 6. Interview Angles

**[Easy] Why cache top-K at each trie node instead of searching the subtree?**
Without it, a lookup walks and ranks every query under the prefix (O(subtree), and "s" covers a huge subtree). Precomputing top-K at build time makes reads O(prefix length) at the cost of build time and memory.
**Cross-questions to expect:** What does it cost to update one query's score? (Re-propagate to every ancestor, O(L).) Why debounce on the client?
**Trap:** Describing a trie but ranking at query time.

**[Medium] How do you surface trending queries that are not in the trie yet?**
Hybrid freshness: the trie rebuilds every 15 min for the stable tail, while a Flink job counts queries in a 5-min sliding window and pushes spikes to a Redis hot tier every 30 s. The service merges, dedupes and re-ranks, using a decayed score.
**Cross-questions to expect:** How do you pick the spike threshold? How do you stop spam from trending?
**Trap:** Choosing only batch (stale) or only streaming (loses the cheap O(L) read for the long tail).

**[Hard] How would you serve personalized suggestions at 60K QPS and shard the trie when it outgrows memory?**
Keep personalization to an in-memory re-rank of the 10 cached candidates using a small per-user affinity map from session cache (under 1 ms), never a DB call. Replicate the trie first; only when it exceeds RAM shard by hash of a prefix of length 2-3, with the router mapping prefix to shard, so letters like "s" do not hot-spot. Fuzzy matching adds an edit-distance fallback only on empty or low-quality results.
**Cross-questions to expect:** How does fuzzy matching work for misspellings? How do you handle Chinese or Arabic (tokenize by character or word, normalize Unicode)?
**Trap:** Sharding by first letter, or adding a per-user lookup on the critical path.

## 7. Takeaways & Connections

- Precompute top-K per trie node: it converts ranking from O(subtree) into an O(prefix) read.
- The trie is replicated first, sharded only when it exceeds RAM, and then by hash, not first letter.
- Freshness needs two paths (batch trie plus streaming hot tier) merged at read time.
- CDN, Redis and client debounce absorb most traffic before the trie is touched.

Related: [Caching layer](../../02-building-blocks/02-performance/01-caching-layer.md), [Bloom filter](../../02-building-blocks/02-performance/04-bloom-filter.md), [Overload control](../../03-scaling/06-overload-control-and-timeouts.md), [Index structures](../../04-advanced-topics/03-internals/01-index-structures.md), [Elasticsearch internals](../../04-advanced-topics/03-internals/09-elasticsearch-internals.md), [Leaderboard](leaderboard.md), [Typeahead Search (medium)](../02-medium/typeahead-search.md). Frameworks: [HLD template](../../07-interview-templates/01-frameworks/01-hld-template.md), [Capacity estimation](../../07-interview-templates/02-cheat-sheets/02-capacity-estimation.md), [Trade-offs cheat sheet](../../07-interview-templates/02-cheat-sheets/01-trade-offs-cheat-sheet.md).
