---
module: "System Design / HLD Problems"
topic: "Distributed Web Crawler"
subtopic: "Two-level politeness frontier, Bloom filter + Redis URL deduplication, SimHash content dedup, and change-rate recrawling"
prerequisites: ["../../02-building-blocks/02-performance/04-bloom-filter.md", "../../02-building-blocks/04-coordination/01-message-brokers.md"]
difficulty: "easy"
tags: ["hld", "web-crawler", "bfs", "politeness", "bloom-filter", "simhash", "kafka"]
status: "unread"
---

# Design a Web Crawler

```mermaid
flowchart LR
    SEEDS["Seed URLs"] --> FRONT["Front Queues (Priority by authority & change rate)"]
    FRONT -->|"route by hash(domain)"| BACK["Back Queues (1 queue per domain)"]
    BACK -->|"1 req/s/domain"| FETCH["Fetcher Pool (1,000 Async Workers)"]
    FETCH <-->|"check & cache 24h"| ROB["Redis (robots.txt + last_crawled_at)"]
    FETCH -->|"store gzip HTML"| S3[("Object Storage (S3)")]
    FETCH -->|"emit page event"| K["Kafka (crawled-pages)"]
    K --> LE["Link Extractor + URL Normalizer"]
    LE -->|"1. Bloom Filter -> 2. Redis SET"| DEDUP["URL & SimHash Dedup"]
    DEDUP -->|"unseen URLs"| FRONT
    K --> IDX["Content Indexer (Search Engine)"]
```

## 1. The Problem & Intuition

Asked at Amazon, Google, and Microsoft. Two earlier building blocks carry most of the weight: the [Bloom filter](../../02-building-blocks/02-performance/04-bloom-filter.md) for cheap membership tests and the [message broker](../../02-building-blocks/04-coordination/01-message-brokers.md) for decoupling fetch from processing. A distributed web crawler starts from seed URLs, systematically fetches pages, extracts outlinks (breadth-first search), and feeds fresh content into a search index without overwhelming target websites or crawling the same content endlessly.

**Clarifying scope and functional requirements:** fetch pages from seed URLs, extract and normalize outlinks, obey `robots.txt` and `Crawl-delay`, avoid fetching duplicate URLs or indexing duplicate content, schedule periodic recrawls, and enforce domain/type scope filters.

**Non-functional requirements:**

- Corpus scale: 1 billion pages (within a ~5B indexed web).
- Throughput: 1,000 pages/s (~86.4M pages/day).
- Storage: ~500 TB raw HTML (~100 TB gzip-compressed in object storage).
- Politeness: at most 1 request/s per domain (unless `robots.txt` specifies slower).
- Freshness: high-change pages recrawled within 24 hours; static long-tail pages every 30 days.

**Why the naive design breaks.** Pushing all discovered URLs into one shared priority queue lets a single large site with millions of queued links monopolize all 1,000 fetchers—hammering that domain with 1,000 req/s and getting your crawler IP banned. Politeness also caps parallelism in a way that surprises people: at 1 request/s per domain, 1,000 pages/s needs at least 1,000 distinct domains in flight at all times, and a single 1M-page site takes 11.6 days to crawl alone. Using DFS falls straight into infinite calendar or pagination traps. Checking an external SQL database for every extracted link (tens of thousands of links/s) saturates disk lookups before pages are even fetched.

## 2. First-Principles Mechanics

### Two-level URL frontier: priority vs politeness

Politeness is a per-domain invariant that fights global throughput. A Mercator-style **two-level frontier** decouples them:

1. **Front queues (priority):** Multiple FIFO/priority queues scored by domain authority (PageRank), inlink count, user search demand, and historical change frequency.
2. **Router + Back queues (politeness):** A consistent-hashing router maps each URL's hostname to one dedicated per-domain queue, and maps each queue to a specific fetcher thread/worker pool. Only one request per domain can be in flight or within `crawl_delay` (`now - last_crawled_at >= crawl_delay`).

On startup or first visit to a domain, the fetcher retrieves `https://domain.com/robots.txt`, parses `Disallow` and `Crawl-delay` rules, and caches them in Redis for 24 hours. A `404` on `robots.txt` means everything is allowed, but a `5xx` or timeout should be treated as temporarily disallow-all, since crawling through a broken robots file is how crawlers get banned. On `429 Too Many Requests`, `503`, or rising response latency, the domain queue applies exponential backoff proactively.

### Two-stage deduplication and normalization

Because an average page contains 40–100 links, URL discovery far exceeds fetch throughput. Normalize every URL before checking seen state: lowercase scheme and host, strip default ports (`:80`, `:443`), remove `#fragment` anchors, and sort query parameters (`?b=2&a=1` -> `?a=1&b=2`).

| Stage | Structure | Error Direction | Cost at 1B URLs | Role |
|---|---|---|---|---|
| 1. Pre-filter | Bloom filter | ~1% false positive, **0% false negative** | ~1.25–5 GB RAM | "Definitely new" short-circuits; "maybe seen" is treated as seen |
| 2. Exact URL store | Sharded Redis `SET` / RocksDB | Exact | ~100 GB (8-byte URL hashes + metadata) | Per-URL state (last crawl, change rate); optional exact check on Bloom "maybe" |
| 3. Content dedup | SHA-256 + 64-bit SimHash | Near-duplicate tolerance | 8 bytes/page | Skips mirror sites & boilerplate clones |

A Bloom filter has an asymmetric error mode: **zero false negatives** means a URL it calls new really is new, while a 1% false positive means about 1 in 100 genuinely new URLs is wrongly treated as seen and skipped. At web scale that loss is acceptable (the page is likely reachable through other links), so many crawlers use the Bloom filter as the seen-set and keep the exact store only for per-URL metadata. If you cannot tolerate any loss, send every "maybe seen" answer to the exact store; you pay one lookup per repeated link instead of one per link. Near-duplicate lookup is not a linear scan: with 64-bit SimHash and Hamming distance <= 3, split the fingerprint into 4 blocks of 16 bits and keep permuted tables so any near-duplicate must match exactly on at least one block (Manku et al.), turning the search into a handful of hash lookups. Separating **URL dedup** from **content dedup** (SimHash Hamming distance <= 3) prevents indexing identical pages served under different URLs or tracking parameters.

### Recrawl scheduling within a fixed crawl budget

At 1,000 pages/s, crawling 1 billion pages once takes ~11.6 days. You cannot crawl everything daily; you allocate crawl budget where content changes:

```text
next_crawl_at = last_crawl_at + (1 / change_rate) * freshness_target
```

Track how often a page's content hash mutates (`change_rate = changes / days`). News homepages converge to hourly/daily recrawls; unchanged documentation drifts to 30-day intervals. Storing scheduled URLs in a Redis `ZSET` scored by `next_crawl_at` lets workers claim ready tasks in `O(log N)` via `ZPOPMIN`.

### Crawl traps and JavaScript-rendered pages

Infinite URL spaces (calendars with `/calendar/2099/12`, session IDs in query strings, faceted e-commerce filters) can trap a crawler forever. Defend with max URL depth/length caps, query-parameter cardinality limits per domain, and regex pattern detectors. For single-page apps (SPAs) returning empty HTML shells, route only detected JS-dependent domains to a small headless Chromium worker pool—browser rendering consumes 10–50x the CPU/RAM of async HTTP (`asyncio` / Go goroutines), so it must never be the default fetcher.

## 3. Worked Numerical / Trace Example

```text
Throughput:         1,000 pages/s * 86,400 s = 86.4M pages/day -> 1B pages in ~11.6 days
Raw HTML storage:   1B pages * 500 KB avg    = 500 TB raw -> ~100 TB gzipped in S3
Network egress/in:  1,000 pages/s * 500 KB   = 500 MB/s (~4 Gbps sustained download)
Bloom filter (1B):  10 bits/URL (1% FP)      = 1.25 GB RAM (40 bits/URL for ultra-low FP = 5 GB)
Exact hash index:   1B * 8-byte URL hash     = ~100 GB in sharded Redis / RocksDB with metadata
Domain metadata:    10M domains * 2 KB       = ~20 GB in Redis (robots.txt + last_crawled_at)
```

**Step-by-step crawl trace:**

1. Link Extractor parses a fetched page and extracts `https://Example.COM:443/news?b=2&a=1#comments`.
2. Normalizer canonicalizes it to `https://example.com/news?a=1&b=2`.
3. Bloom filter reports the URL as definitely unseen; the crawler adds it to the filter and records the 8-byte hash and metadata in the exact store.
4. Front queue scores the URL using `example.com` authority and routes it to the back queue owned by fetcher shard `hash("example.com")`.
5. Shard checks Redis `robots:example.com` (cached 24h TTL): `/news` is allowed and `Crawl-delay: 1`. Because `now - last_crawled_at >= 1.0 s`, an async worker executes `HTTP GET`.
6. Response `200 OK` arrives (280 KB HTML). Worker computes 64-bit SimHash (`0x9a3f...`), confirms it is not a near-duplicate, writes gzipped bytes to S3, publishes metadata to Kafka `crawled-pages`, and schedules `next_crawl_at` into the frontier `ZSET`.

## 4. Minimal Code / Schema / Execution Pattern

```http
POST /admin/seeds
Body: { "urls": ["https://example.com", "https://news.ycombinator.com"] }

GET /admin/stats
Response 200: { "pages_crawled": 1234567, "queue_depth": 50000, "pages_per_sec": 980 }

PUT /admin/config
Body: { "max_depth": 5, "allowed_domains": ["*.com", "*.org"], "concurrency": 1000 }
```

```python
import hashlib
import time
from typing import Optional
from urllib.parse import parse_qsl, urlencode, urlparse, urlunparse


def normalize_url(raw_url: str) -> str:
    parsed = urlparse(raw_url.strip())
    scheme = (parsed.scheme or "http").lower()
    host = (parsed.hostname or "").lower()
    port = parsed.port
    if (scheme == "http" and port == 80) or (scheme == "https" and port == 443):
        port = None
    netloc = f"{host}:{port}" if port else host
    path = parsed.path or "/"
    sorted_query = urlencode(sorted(parse_qsl(parsed.query, keep_blank_values=True)))
    return urlunparse((scheme, netloc, path, "", sorted_query, ""))


class SimpleBloomFilter:
    """Fixed-size bitarray pre-filter with zero false negatives."""

    def __init__(self, bit_count: int = 1 << 20, num_hashes: int = 7) -> None:
        self.bit_count = bit_count
        self.num_hashes = num_hashes
        self.bits = bytearray((bit_count + 7) // 8)

    def _positions(self, item: str) -> list[int]:
        digest = hashlib.sha256(item.encode("utf-8")).digest()
        h1 = int.from_bytes(digest[:8], "big")
        h2 = int.from_bytes(digest[8:16], "big")
        return [(h1 + i * h2) % self.bit_count for i in range(self.num_hashes)]

    def might_contain(self, item: str) -> bool:
        return all((self.bits[pos >> 3] >> (pos & 7)) & 1 for pos in self._positions(item))

    def add(self, item: str) -> None:
        for pos in self._positions(item):
            self.bits[pos >> 3] |= 1 << (pos & 7)


class DomainPolitenessGate:
    """Tracks per-domain crawl-delay to prevent target server DoS."""

    def __init__(self, default_delay_s: float = 1.0) -> None:
        self.default_delay_s = default_delay_s
        self.last_crawled: dict[str, float] = {}

    def next_allowed_time(self, domain: str, delay_s: Optional[float] = None) -> float:
        gap = delay_s if delay_s is not None else self.default_delay_s
        prev = self.last_crawled.get(domain, 0.0)
        return max(time.time(), prev + gap)

    def mark_crawled(self, domain: str, ts: Optional[float] = None) -> None:
        self.last_crawled[domain] = ts if ts is not None else time.time()
```

## 5. Failure Modes, Tradeoffs & Production Reality

| Failure Mode | Symptom | Root Cause | Fix |
|---|---|---|---|
| Domain DoS / IP ban | Spike in `429`/`403` and connection resets | Single global priority queue bursts one host | Two-level frontier with 1 back queue/domain + exponential backoff |
| Infinite crawl trap | Queue depth explodes on one site without new value | Dynamic calendars, session IDs, faceted filter URLs | Depth caps, per-domain URL limits, query-param/regex filters |
| DNS lookup bottleneck | Fetcher workers stall at 10% CPU | Blocking OS `getaddrinfo()` on every fetch | Dedicated async DNS resolver + local/Redis DNS cache |
| Bloom filter saturation | False positive rate jumps above 10%, dropping new links | Inserting beyond designed `n` capacity | Size bits for target capacity (`~10 bits/item` per 1% FP) or scalable/rotating filters |
| Mirror content bloat | Index filled with duplicate pages under different URLs | Only deduplicating exact URL strings | Normalize URLs + SHA-256 & 64-bit SimHash content dedup |
| Fetcher state loss | Crash drops thousands of queued domain URLs | Back queues held purely in process RAM | Persist frontier back queues on disk (RocksDB) or Kafka partitions |
| Blank SPA captures | Indexed pages contain only `<div id="root"></div>` | HTTP GET skips client-side JS execution | Route JS-heavy domains selectively to headless browser pool |

**What breaks first in practice:** synchronous DNS resolution stalls and infinite calendar/parameter crawl traps—followed closely by politeness violations when multiple workers independently resolve the same domain. Raw S3 write bandwidth and Kafka throughput rarely saturate first.

## 6. Interview Angles

**[Easy] Why BFS instead of DFS, how do you respect `robots.txt`, and why normalize URLs?**
BFS discovers high-level important pages across many domains early and avoids diving endlessly down deep link chains (DFS). Fetch and cache `robots.txt` per domain (24h TTL) to honor `Disallow` paths and `Crawl-delay`. Normalize URLs (lowercase host, sort query params, strip `#fragments` and default ports) so cosmetic URL variants do not trigger redundant fetches.
**Cross-questions to expect:** Where do you store downloaded HTML (S3 vs database)? Why decouple fetching and indexing via Kafka?
**Trap:** Storing raw 500 KB HTML payloads inside a relational table or indexing synchronously inside the fetcher thread.

**[Medium] How do you enforce 1 req/s per domain across 1,000 parallel workers, and how does the Bloom filter tradeoff work?**
Use a two-level frontier where front queues rank priority and consistent hashing routes each domain into its own back queue owned by one worker/scheduler enforcing `crawl_delay`. A Bloom filter offers O(1) lookup with zero false negatives in ~1.25–5 GB of RAM, so a URL it calls new really is new; its ~1% false positive rate wrongly skips a small fraction of new URLs, which is acceptable at web scale, or you route every "maybe seen" to an exact Redis/RocksDB check if you cannot lose any.
**Cross-questions to expect:** How do you detect and stop crawl traps? What happens when a site returns `429` or slows down?
**Trap:** Putting a global distributed lock around every domain on every worker pop instead of sharding domains to back queues.

**[Hard] Scale the frontier to 10B URLs, design adaptive recrawling, handle SPAs, and distribute multi-DC crawling.**
At 10B URLs, pure in-RAM Redis (`~1 TB` for exact hashes + queues) is too expensive: partition the frontier across disk-backed RocksDB/SSD queues (keeping only the active head window in memory) and shard Bloom/exact-seen sets by `hash(url)`. Score recrawls by `change_rate` and search demand so news pages refresh hourly while static pages decay to 30 days. Detect empty-shell SPAs and dispatch only those to a rate-capped headless Chromium pool. Partition multi-datacenter crawlers by consistent-hashing the **domain** (not the full URL) to a home DC so each domain's `robots.txt`, DNS cache, and politeness clock stay local with zero cross-DC duplicate fetches.
**Cross-questions to expect:** How do you handle `example.com` resolving to different regional CDN IPs? How does SimHash detect near-duplicates in O(1) hamming checks?
**Trap:** Sharding multi-DC crawlers by URL instead of domain—two datacenters end up crawling the same host independently and doubling its request rate.

## 7. Takeaways & Connections

- Separate **what is important** (front priority queues) from **who can be hit right now** (per-domain back queues).
- Use a two-stage dedup pipeline: Bloom filter (zero false negatives) before exact hash lookup, plus SimHash for near-duplicate content.
- Normalize URLs and cap depth/parameters early so crawl traps cannot exhaust your 1,000 pages/s budget.
- Allocate recrawl frequency dynamically via `change_rate` so fixed throughput tracks moving content.

Run it: [Lab 05: probabilistic structures](../../labs/05_probabilistic_structures.py) builds a Bloom filter and measures its false-positive rate, and [Lab 01](../../labs/01_consistent_hashing.py) shows the domain-to-worker mapping. Related: [Bloom Filter](../../02-building-blocks/02-performance/04-bloom-filter.md), [Message Brokers](../../02-building-blocks/04-coordination/01-message-brokers.md), [Rate Limiting](../../02-building-blocks/02-performance/02-rate-limiting.md), [Consistent Hashing](../../02-building-blocks/03-data-partitioning/03-consistent-hashing.md), [Overload control and timeouts](../../03-scaling/06-overload-control-and-timeouts.md), [Typeahead Search](../02-medium/typeahead-search.md), [GitHub Code Repo](../03-hard/github-code-repo.md). Frameworks: [HLD Template](../../07-interview-templates/01-frameworks/01-hld-template.md), [Capacity Estimation](../../07-interview-templates/02-cheat-sheets/02-capacity-estimation.md), [Trade-offs Cheat Sheet](../../07-interview-templates/02-cheat-sheets/01-trade-offs-cheat-sheet.md).
