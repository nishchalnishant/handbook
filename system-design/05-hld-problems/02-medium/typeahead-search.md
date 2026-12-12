---
module: "System Design / HLD Problems"
topic: "Design Typeahead Search at Search-Engine Scale"
subtopic: "Ranking, personalization, position bias, trending overlay, sharding and typo tolerance"
prerequisites: ["../01-easy/autocomplete.md", "../../02-building-blocks/02-performance/01-caching-layer.md"]
difficulty: "advanced"
tags: ["hld", "typeahead", "search", "ranking", "personalization", "trending", "flink", "elasticsearch"]
status: "unread"
---

# Design Typeahead Search (Google Search Bar)

```mermaid
flowchart TD
    B["Browser (debounce 80ms, local cache)"] --> CDN["CDN PoP (short prefixes, TTL 30s)"]
    CDN -->|"miss"| LB["Load Balancer"]
    LB --> TS["Typeahead Service (stateless)"]
    TS --> TRIE["In-memory Trie (top-K per node)"]
    TS --> TR["Redis Trending (ZSET per prefix)"]
    TS --> UH["Redis User History (hash per user)"]
    TS --> RR["Merge + Re-rank (global + trending + personal)"]
    LOGS["Search Logs"] --> K["Kafka"]
    K --> FL["Flink (5-min sliding window)"]
    FL -->|"every 30s"| TR
    K --> SP["Spark (hourly aggregate)"]
    SP -->|"build and hot swap"| TRIE
```

**Asked at:** Google, Amazon, LinkedIn, Microsoft. Difficulty: Medium.

This lesson assumes the basics from [Autocomplete](../01-easy/autocomplete.md): a trie with top-K cached at every node, a hybrid batch plus streaming refresh, and CDN plus replication. Here we focus on what changes at search-engine scale: ranking quality, personalization, freshness guardrails, sharding, and typo tolerance.

## 1. The Problem & Intuition

As a user types, the search bar must show ranked completions within 50 ms end to end. At internet scale, the hard questions are no longer "how do I find completions for a prefix" but "which completions, for whom, and how fresh".

### Requirements

**Functional**
1. Top-5 completions per keystroke.
2. Rank by global frequency, recency, and user-specific history.
3. New trending queries visible within minutes.
4. Location and context awareness ("pizza" favors nearby results).
5. Multiple languages, non-Latin scripts, diacritics.

**Non-functional**
- Scale: 5B searches/day, each producing about 5 typeahead requests.
- Latency: under 50 ms P99 from keystroke to rendered suggestions (about 10 ms network via CDN/anycast, about 40 ms for everything else).
- Availability: 99.99%; degrade to cached or stale suggestions rather than none.
- Freshness: trending within 5 minutes.
- Storage: top 5M queries x about 50 B is about 250 MB of raw text.

### Why the naive design breaks

Three things fail as you scale and personalize:
1. Rebuilding the trie faster to get freshness is expensive and global; a full rebuild takes minutes.
2. Ranking by observed clickthrough creates a feedback loop: whatever is #1 gets more clicks because it is #1.
3. A single global ordering ignores the user, language, and region, so the same list serves everyone poorly.

The design layers a slow authoritative base (the trie), a fast volatile overlay (trending), and a per-request personal re-rank, and it corrects its own training data for position bias.

## 2. First-Principles Mechanics

### Trie versus Elasticsearch

Precomputing top-K at every node makes the trie lookup O(prefix length) instead of O(subtree size), trading write amplification (a frequency change would propagate up ancestors, so we rebuild offline in batch) for read latency. Reads outnumber updates by orders of magnitude and the budget is 50 ms, so the trie owns the hot path. Elasticsearch with an edge n-gram analyzer (`"system"` becomes `s, sy, sys, ...`) costs about 20 ms plus network, too slow for the hot path, but it handles fuzzy matching and richer ranking, so it is the fallback for typo correction. A Patricia (radix) trie compresses single-child chains and cuts node count 3-5x. See [Index Structures](../../04-advanced-topics/03-internals/01-index-structures.md) and [Elasticsearch Internals](../../04-advanced-topics/03-internals/09-elasticsearch-internals.md).

### Ranking

Base score is recency-weighted so a rising query beats a chronically popular but flat one:

```text
base_score = a * freq_1h + b * freq_24h + c * freq_7d        (for example a=4, b=2, c=1)
personal_boost = sum over matching history entries of  count * exp(-lambda * days_since_last_search)
final_score = base_score + personal_boost
```

User history is a Redis hash (`user_history:{user_id}`, top-50 recent queries). On each request the service filters that history by prefix, scores matches, and merges with the global list. This is a small in-memory merge, not an extra database trip per keystroke.

**Position bias.** The suggestion at position 1 gets roughly 3x the clicks of position 3 regardless of quality. If you train on raw CTR, the current ordering reinforces itself and a better suggestion at position 3 can never overtake. Log the served rank with every click and apply inverse-propensity weighting so the model learns click-given-seen rather than click-given-position.

### Freshness overlay

Do not make the trie rebuild faster; add a separate tier. At 290K requests/s the candidate set is small but the counting is not: keeping an exact counter per (prefix, query) is memory-heavy, so the Flink job can use a Count-Min Sketch plus a heap of heavy hitters per window (see [Top-K Heavy Hitters](top-k-heavy-hitters.md)). A Flink job counts (prefix, query) in 5-minute sliding windows and computes velocity (`count_this_window / count_prev_window`). If count exceeds a floor (for example 10,000) and velocity exceeds a threshold (for example 5.0), it writes `ZADD trending:{prefix} score query` with an expiry of 15 minutes. At serve time `ZREVRANGE trending:{prefix} 0 2` supplies up to 3 trending items merged into the trie list. Add a 10-minute minimum residence (cooldown) to stop badge flicker, and a blocklist plus a manual suppression endpoint (effective within about 60 s) because near-real-time promotion of user-generated text is an abuse surface.

### Typos, locale, sharding

- Typo tolerance: if the prefix finds few or no trie matches, fall back to a fuzzy lookup (edit distance 1-2, or Elasticsearch fuzzy match) so "sytem" still yields "system design".
- Locale: build a trie per (language, region) rather than one giant multilingual trie; normalize Unicode (NFKC) and fold diacritics for matching while keeping display forms.
- Sharding: at 250 MB raw (a few GB with node overhead), replicate the full trie on every server; any server can answer any request, with no routing or cross-shard fan-out. Shard by prefix range only if the multilingual, multi-region corpus outgrows RAM, and prefer sharding by (language, region) first. See [Sharding](../../02-building-blocks/03-data-partitioning/01-sharding.md).

| Layer | Update cadence | Role | Cost |
|---|---|---|---|
| Trie (top-K per node) | Hourly build, hot swap every ~15 min | Authoritative global ranking | Rebuild compute |
| Trending overlay (Redis ZSET) | Every ~30 s | Last 5 minutes of change | Abuse surface, needs blocklist |
| Personal history (Redis hash) | Per search | User-specific boost | Per-request merge, privacy |
| CDN / client cache | TTL 30 s to minutes | Absorb hot short prefixes | Staleness |
| Elasticsearch fallback | Near real time | Fuzzy and complex ranking | Higher latency |

## 3. Worked Numerical / Trace Example

**Request rate**
- 5B / 86,400 = about 57,870, call it 58K searches/s.
- x 5 requests per search = about 289K, call it 290K typeahead requests/s. Peak 2x = about 580K/s.

**Trie memory**
- Raw text: 5M x 50 B = 250 MB.
- Node-level upper bound: 5M queries x 20 chars = 100M nodes before prefix sharing; at 50 B per node that is 5 GB. Prefix sharing and Patricia compression (3-5x fewer nodes) bring this down to roughly 1-2 GB, and storing suggestion IDs instead of strings keeps top-10 lists to about 40 B per node. Either way one server holds a full copy.

**Server count**
- Per server 50K requests/s (conservative). Without CDN: 580K / 50K = 11.6, so 12 servers.
- If the CDN absorbs the top prefixes (about 30% of requests, since the top ~1,000 prefixes like "th", "wh", "how to" dominate): 580K x 0.7 = 406K/s, so 406K / 50K = 8.1, so 9 servers. In practice this is also a latency win.
- Replicated memory: 12 x 250 MB = 3 GB at raw size (or 12 x 5 GB = 60 GB at the node-level upper bound), still trivial.

**Rebuild economics**
- A 2-minute build every 5 minutes would spend 2 / 5 = 40% of capacity just building, which is why freshness uses the overlay, not faster rebuilds.

**Logs**
- 5B x 100 B = 500 GB/day of query logs, aggregated into S3 for the hourly Spark job.

**Trace: "sys" at 9:03 PM.**
1. Browser debounces 80 ms, checks local cache (miss), CDN (miss).
2. Typeahead server: trie node "sys" returns top-10 `[system design, system, syscall, ...]`.
3. Redis `trending:sys` returns `system restore` (velocity 7.2).
4. User history has `system design interview` (searched yesterday), so it gets a boost.
5. Merge, re-rank, return 5, flagging the trending item. Server time under 10 ms.

## 4. Minimal Code / Config / Execution Pattern

### API

```http
GET /api/v1/suggestions?q=sys&limit=5&lang=en&region=us&user_id=u123
  200 { "suggestions": [
          { "text": "system design interview", "type": "personal" },
          { "text": "system design", "type": "popular" },
          { "text": "syscall", "type": "popular" },
          { "text": "system restore", "type": "trending" } ] }
```

Client behavior: debounce (about 80 ms), keep the last 10 prefixes in a local cache, and let arrow keys navigate without new requests.

### Trie with top-K and blended re-rank (sketch)

```python
import heapq
import math
import time

K = 10

class Node:
    __slots__ = ("children", "top")
    def __init__(self):
        self.children = {}
        self.top = []  # list of (score, query), kept as min-heap of size K

def insert(root, query, score):
    node = root
    for ch in query:
        node = node.children.setdefault(ch, Node())
        if len(node.top) < K:
            heapq.heappush(node.top, (score, query))
        elif score > node.top[0][0]:
            heapq.heapreplace(node.top, (score, query))

def lookup(root, prefix):
    node = root
    for ch in prefix:
        node = node.children.get(ch)
        if node is None:
            return []
    return sorted(node.top, reverse=True)

def personal_boost(history, prefix, lam=0.05, now=None):
    now = now or time.time()
    out = {}
    for q, (count, last_ts) in history.items():
        if q.startswith(prefix):
            days = (now - last_ts) / 86400.0
            out[q] = count * math.exp(-lam * days)
    return out

def rerank(base, trending, boost, limit=5):
    scores = {q: s for s, q in base}
    for q in trending:
        scores[q] = scores.get(q, 0) + 1e6  # trending floats to top within cap
    for q, b in boost.items():
        scores[q] = scores.get(q, 0) + b
    return [q for q, _ in sorted(scores.items(), key=lambda kv: -kv[1])][:limit]
```

### Flink-style trending rule and Redis write

```text
every 30 s, per (prefix, query) in the last 5-min sliding window:
  velocity = count_this_window / max(count_prev_window, 1)
  if count_this_window > 10000 and velocity > 5.0 and query not in blocklist:
      ZADD trending:{prefix} <velocity * log(count)> <query>
      EXPIRE trending:{prefix} 900
```

### Click log for unbiased ranking

```sql
CREATE TABLE suggestion_clicks (
  ts          TIMESTAMPTZ NOT NULL,
  user_id     BIGINT,
  prefix      TEXT NOT NULL,
  query       TEXT NOT NULL,
  served_rank SMALLINT NOT NULL,   -- needed for position-bias correction
  clicked     BOOLEAN NOT NULL
);
CREATE INDEX idx_clicks_prefix_ts ON suggestion_clicks (prefix, ts);
```

## 5. Failure Modes, Tradeoffs & Reality

| Failure Mode | Symptom | Root Cause | Fix |
|---|---|---|---|
| Rich-get-richer ranking | Suggestions never change; new good queries ignored | Training on CTR without position correction | Log served rank, inverse-propensity weighting, exploration slots |
| Trending abuse | Offensive or manipulated query shown | Near-real-time promotion of user text | Blocklist, unique-user thresholds, 60 s manual suppression |
| Badge flicker | Trending items appear and vanish | Velocity oscillates around threshold | 10-minute minimum residence |
| Stale trie | Breaking news missing | Only hourly rebuild | Trending overlay in Redis |
| Cache poisoning of personal results | One user's suggestions served to another | Personalized response cached at CDN | CDN caches only non-personalized prefix list; personalize after |
| Hot swap pause | Latency spike during trie reload | Loading a new trie in-process | Build off-heap or swap by pointer; stagger replicas |
| Typo dead-end | Empty suggestions for misspelled prefix | Exact-prefix only | Fuzzy fallback path |
| Privacy leak | Sensitive history shown or logged | Personal history in shared caches | Per-user keys, opt-out, retention limits |

**What breaks first in practice:** the quality loop, not the latency. The system will hit 50 ms easily with a precomputed trie; what degrades over months is ranking, because the model trains on its own clicks, and the trending overlay, because it is the part attackers try to game. Instrument suggestion acceptance rate, keystrokes saved, and zero-result rate, and A/B test ranking changes against those rather than raw CTR.

## 6. Interview Angles

**[Easy] Why debounce on the client, and what delay?**
Without debouncing every keystroke becomes a request; waiting about 80 ms after the last keystroke cuts requests sharply with little perceptible delay. Combine with a small client cache of recent prefixes.
**Cross-questions to expect:** What about cancelling in-flight requests? Why not a longer delay?
**Trap:** Debouncing so long that the UI feels laggy.

**[Medium] How do you personalize without a per-user database lookup on every keystroke?**
Keep the user's top-50 recent queries in a Redis hash (or even ship them to the client), filter by prefix and apply a recency-decayed boost, then merge with the global top-K from the trie. Cache only non-personalized results at the CDN so personal data never leaks across users.
**Cross-questions to expect:** How large can history get? Privacy and opt-out? Cold-start users?
**Trap:** Putting personalized responses behind a shared CDN key.

**[Hard] Detect trending queries and surface them within 5 minutes.**
Stream searches through Kafka into Flink, count in 5-minute sliding windows, compute velocity versus the previous window, and write qualifying queries into per-prefix Redis ZSETs with a TTL, merged at serve time. Add cooldown, blocklist, and manual suppression. Keep the trie hourly; the overlay carries the delta.
**Cross-questions to expect:** Sliding versus tumbling windows? How do you avoid popular-but-flat queries dominating? Approximate counting with Count-Min Sketch?
**Trap:** Ranking by raw count instead of velocity, or rebuilding the trie every 5 minutes (40% of capacity in builds).

**[Hard] How do you measure and improve typeahead ranking quality?**
Offline: log served rank, clicked, and final query; compute MRR and keystrokes saved with position-bias-corrected labels. Online: A/B test on acceptance rate, time-to-search, and zero-result rate. Protect against feedback loops with exploration (occasionally promote lower-ranked candidates).
**Cross-questions to expect:** Why is CTR misleading here? How do you pick exploration rate?
**Trap:** Optimizing CTR alone.

## 7. Takeaways & Connections

- Precompute top-K per node so lookups are O(prefix length); justify it by the read/write ratio.
- Layer a slow authoritative base, a fast trending overlay, and a per-request personal re-rank.
- Name position bias and fix it with logged rank and inverse-propensity weighting.
- Replicate the trie before sharding; shard by language and region before prefix.
- Any near-real-time promotion of user text needs abuse controls.

Related: [Top-K Heavy Hitters](top-k-heavy-hitters.md) (how to find the trending queries in a stream with bounded memory), [Probabilistic Structures lab](../../labs/05_probabilistic_structures.py), [Autocomplete](../01-easy/autocomplete.md), [Elasticsearch Internals](../../04-advanced-topics/03-internals/09-elasticsearch-internals.md), [Index Structures](../../04-advanced-topics/03-internals/01-index-structures.md), [Caching Layer](../../02-building-blocks/02-performance/01-caching-layer.md), [Bloom Filter](../../02-building-blocks/02-performance/04-bloom-filter.md), [Stream Processing](../../04-advanced-topics/01-distributed-architecture/05-stream-processing.md), [Search System](../03-hard/search-system.md), [Web Crawler](../01-easy/web-crawler.md). Frameworks: [HLD Template](../../07-interview-templates/01-frameworks/01-hld-template.md), [Capacity Estimation](../../07-interview-templates/02-cheat-sheets/02-capacity-estimation.md), [Trade-offs Cheat Sheet](../../07-interview-templates/02-cheat-sheets/01-trade-offs-cheat-sheet.md).
