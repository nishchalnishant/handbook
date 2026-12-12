---
module: "System Design / HLD Problems"
topic: "URL Shortener (Bitly)"
subtopic: "Base62 counter encoding, batched ticket servers, write-through cache warming, 301 vs 302, and async analytics"
prerequisites: ["../../02-building-blocks/02-performance/01-caching-layer.md", "../../02-building-blocks/03-data-partitioning/01-sharding.md"]
difficulty: "easy"
tags: ["hld", "url-shortener", "base62", "redis", "caching", "302-redirect", "kafka"]
status: "unread"
---

# Design a URL Shortener (Bitly)

```mermaid
flowchart LR
    C["Client"] -->|"GET /abc1234"| CDN["CDN Edge (CloudFront / Fastly)"]
    CDN -->|"hit (95%)"| R302["302 Found -> Location: long_url"]
    CDN -->|"miss"| LB["Load Balancer"]
    LB --> APP["App Servers (Stateless)"]
    APP -->|"batch IDs"| ID["Ticket Server / Snowflake"]
    APP <-->|"write-through + read-through"| REDIS["Redis Cluster (Hot working set)"]
    APP -->|"shard by hash(short_code)"| DB[("PostgreSQL Shards + Read Replicas")]
    APP -.->|"async click event"| K["Kafka"]
    K --> CH[("ClickHouse (Analytics)")]
```

## 1. The Problem & Intuition

Asked at Amazon, Google, Meta, and Microsoft. The [caching lesson](../../02-building-blocks/02-performance/01-caching-layer.md) and the [sharding lesson](../../02-building-blocks/03-data-partitioning/01-sharding.md) supply the two big levers here: a read-heavy path served from cache, and a keyspace partitioned by the lookup key. A user submits an arbitrary long URL and receives a short alias (such as `https://short.ly/abc1234`); every visitor hitting that short code is redirected to the original target while clicks are counted accurately.

**Clarifying scope and functional requirements:** shorten long URLs into unique short codes, redirect `GET /{short_code}` via HTTP 302, support optional custom aliases (`short.ly/mycompany`), track per-link click counts and metadata analytics, and honor optional TTL expiration.

**Non-functional requirements:**

- Scale: 100M new URLs/month (~40 writes/s) and 10B redirects/month (~4,000 reads/s average, ~12,000 reads/s peak; 100:1 read-to-write ratio).
- Latency: P99 redirect under 10 ms (cached); URL creation under 100 ms.
- Availability: 99.99% uptime with no single point of failure.
- Durability and retention: short codes must never be lost or reassigned; ~15 TB total storage over 5 years.

**Why the naive design breaks.** Hashing the long URL with MD5 or SHA-256 and taking the first 7 characters fails early: under the birthday paradox, a 7-character Base62 space collides around `sqrt(62^7) ~ 1.87M` links, forcing read-before-write retry loops. Lazy cache population fails on viral links—a link shared immediately after creation triggers a cold-cache stampede onto the database. Updating `click_count = click_count + 1` synchronously inside PostgreSQL turns a viral redirect into row-lock contention.

## 2. First-Principles Mechanics

### Short-code generation: counter + Base62 vs hashing

Base62 uses `0-9`, `a-z`, and `A-Z` (62 characters). Seven characters provide `62^7 = 3.52 trillion` unique codes, enough for nearly 3,000 years at 100M URLs/month.

| Approach | Uniqueness Guarantee | Network Cost per Write | Tradeoff |
|---|---|---|---|
| MD5/SHA-256 prefix (7 chars) | Must query DB + retry with salt on collision | 1+ DB lookup | Non-deterministic latency; same URL collides across users |
| Redis `INCR` | Atomic single-threaded increment | 1 Redis RTT | ~100K ops/s; needs Cluster/Sentinel HA |
| Batched Ticket Server | DB `AUTO_INCREMENT` range lease (e.g., 1,000 IDs) | 1 DB RTT per 1,000 writes | Server crash burns at most 1,000 IDs out of 3.5T; trivial ops |
| Snowflake + Base62 | Coordination-free 64-bit ID | 0 network RTT | ~11 Base62 chars unless bit-trimmed; k-sortable |

At 40 writes/s, a **batched ticket server** (trading gapless contiguity for a 1,000x reduction in network round-trips) is simpler than distributed Snowflake and plenty fast: losing an in-flight batch on server crash wastes a few thousand IDs from a 3.5-trillion namespace. Note that sequential counters can be predicted by scraping; XORing or shuffling bits with a secret Feistel permutation keeps codes 1-to-1 collision-free while looking random.

### Redirect semantics: 301 vs 302

| Status Code | Meaning | Browser Caching | Analytics & Expiration |
|---|---|---|---|
| `301 Moved Permanently` | Destination is permanent | Browser caches locally and skips your server forever | Kills click tracking; cannot revoke or update expired links |
| `302 Found` | Temporary redirect | Browser re-requests (unless CDN/Cache-Control permits) | Server/CDN sees every click; TTL and delete take effect |

`307` and `308` are the method-preserving variants of `302` and `301`; for a GET-only redirect service the distinction does not matter. Choose **302** so analytics remain intact and deleted/expired links stop redirecting promptly. To protect the origin from latency, let the CDN edge cache the `302` with `Cache-Control: public, max-age=min(3600, remaining_ttl)` and emit edge logs or hit-beacons asynchronously.

### Multi-tier read acceleration and cache warming

A URL shortener's access pattern is bimodal and front-loaded: a creator shortens a link and posts it seconds later, creating an immediate read spike on a brand-new key.

1. **Write-through cache warming:** Synchronously write `url:{short_code} -> {long_url, expires_at}` to Redis during `POST /api/v1/urls`. This collapses the cold-miss thundering herd on viral links to zero.
2. **CDN edge layer:** CloudFront/Fastly PoPs serve ~95% of globally hot `GET /{short_code}` redirects directly from the nearest edge (< 10 ms P99).
3. **Redis + Sharded PostgreSQL:** Redis caches the working set of recently active links (about 12M URLs in the estimate below, a tiny slice of 6B stored rows) that drives most origin traffic. Misses hit PostgreSQL sharded by `hash(short_code)` (4 shards x ~4 TB each for 5-year storage) with regional read replicas performing O(log N) primary-key lookups.

### Custom aliases and single-namespace correctness

Custom aliases (e.g., `short.ly/amazon`) share the exact namespace as generated codes. Checking "does `amazon` exist?" and then inserting is a classic TOCTOU race under concurrent requests. Instead, keep all short codes in one `urls` table with a `UNIQUE(short_code)` constraint: let PostgreSQL be the atomic concurrency arbiter. Validate format (`3-20` alphanumeric + hyphens), check `reserved_aliases` for brand reservations, attempt `INSERT`, and map a unique-violation error directly to HTTP `409 Conflict`. Rate-limit custom aliases (e.g., 10/user/day) to block namespace squatting.

### Negative caching and unknown codes

Scanners and typos generate a steady stream of lookups for codes that do not exist, and each one misses Redis and hits PostgreSQL. Cache the miss too: store a short-lived tombstone (`url:{code} -> NOT_FOUND`, TTL 30-60 s) so repeated lookups for a bad code never reach the database, and return `404` for never-existed codes and `410 Gone` for expired or deleted ones. Add jitter to cache TTLs on hot entries so a batch of links created together does not expire together and refill the cache in one burst. For concurrent misses on the same key, coalesce them in-process (singleflight) so one request reloads and the rest wait. The mechanics of each are in [Lab 03: cache policies and stampede](../../labs/03_cache_policies_and_stampede.py).

### Asynchronous click analytics

Never increment counters synchronously on the redirect path. Emit `{short_code, clicked_at, ip_hash, country, referrer}` to Kafka asynchronously, aggregate in stream windows (or buffer in Redis), and batch-flush into ClickHouse (and periodically sync summary counts to PostgreSQL).

## 3. Worked Numerical / Trace Example

```text
Write rate:       100M URLs/month / 2.592M s  = ~38.6 writes/s (round to 40/s; peak 120/s)
Read rate:        10B clicks/month / 2.592M s = ~3,858 reads/s (round to 4,000/s; peak 12,000/s)
Read:Write ratio: 100:1
5-year records:   100M * 12 * 5               = 6B URLs
5-year storage:   6B * 2.5 KB avg row/index   = 15 TB -> 4 PostgreSQL shards (~3.75 TB each)
Redis hot cache:  Top 12M active URLs * 2.5 KB = ~30 GB (fits comfortably in one 32-64 GB shard pair)
Base62 capacity:  62^7 = 3,521,614,606,208 codes (~586x larger than 5-year 6B need)
```

**End-to-end trace:**

1. App server 2's local batch (`1,000,000..1,000,999`) issues ID `1,000,000`.
2. Base62 encoding `1,000,000`: `1000000 = 4*62^3 + 12*62^2 + 9*62 + 2` -> digits `4, c, 9, 2`; the encoder left-pads with `0` to give `"0004c92"`. Zero-padding makes early codes look uniform but trivially guessable, which is why the permutation in section 4 is applied to the counter first.
3. App server hashes `short_code` -> routes `INSERT` to PostgreSQL shard 1 -> writes `url:{code}` to Redis immediately with `EX` matching `ttl_days`.
4. Seconds later, 50,000 users click the link: CDN caches the `302 Location: <long_url>` after the first miss, Redis serves remaining regional misses in < 1 ms, and Kafka absorbs 50,000 click events with zero database lock contention.

## 4. Minimal Code / Schema / Execution Pattern

```http
POST /api/v1/urls
Body: { "long_url": "https://example.com/very/long/path", "custom_alias": "launch26", "ttl_days": 365 }
Response 201: { "short_url": "https://short.ly/launch26", "short_code": "launch26" }

GET /{short_code}
Response 302: Location: https://example.com/very/long/path   (or 404/410 if missing or expired)

GET /api/v1/urls/{short_code}/stats
Response 200: { "click_count": 12345, "created_at": "2026-01-01T00:00:00Z", "expires_at": "2027-01-01T00:00:00Z" }

DELETE /api/v1/urls/{short_code}
Response 204
```

```sql
CREATE TABLE urls (
    short_code  VARCHAR(20) PRIMARY KEY,
    long_url    TEXT NOT NULL,
    user_id     BIGINT NOT NULL,
    created_at  TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    expires_at  TIMESTAMPTZ,
    click_count BIGINT NOT NULL DEFAULT 0
);

CREATE TABLE reserved_aliases (
    alias       VARCHAR(20) PRIMARY KEY,
    owner_org   VARCHAR(128) NOT NULL
);
```

```python
import threading

ALPHABET = "0123456789abcdefghijklmnopqrstuvwxyzABCDEFGHIJKLMNOPQRSTUVWXYZ"
BASE = len(ALPHABET)


def encode_base62(num: int, min_length: int = 7) -> str:
    if num < 0:
        raise ValueError("num must be non-negative")
    chars: list[str] = []
    while num > 0:
        num, rem = divmod(num, BASE)
        chars.append(ALPHABET[rem])
    while len(chars) < min_length:
        chars.append(ALPHABET[0])
    return "".join(reversed(chars))


def decode_base62(code: str) -> int:
    value = 0
    for ch in code:
        idx = ALPHABET.find(ch)
        if idx == -1:
            raise ValueError(f"Invalid Base62 character: {ch!r}")
        value = value * BASE + idx
    return value


class BatchTicketAllocator:
    """Allocates contiguous ID blocks locally to amortize DB round-trips."""

    def __init__(self, fetch_next_block, block_size: int = 1000) -> None:
        self._fetch_next_block = fetch_next_block
        self._block_size = block_size
        self._lock = threading.Lock()
        self._current = 0
        self._end = -1

    def next_code(self) -> str:
        with self._lock:
            if self._current > self._end:
                start = self._fetch_next_block(self._block_size)
                self._current = start
                self._end = start + self._block_size - 1
            num = self._current
            self._current += 1
        return encode_base62(num)
```

Sequential counters are enumerable, so permute the counter before encoding. A small Feistel network over 40 bits is a bijection (no collisions, reversible), and 2^40 is below 62^7, so every output still fits in 7 characters:

```python
def feistel40(n: int, keys=(0x9E37, 0x79B9, 0x7F4A, 0x7C15)) -> int:
    """Bijective scramble of a 40-bit counter (n < 2**40)."""
    left, right = n >> 20, n & 0xFFFFF
    for k in keys:
        round_fn = ((right * 2654435761 + k) >> 7) & 0xFFFFF
        left, right = right, left ^ round_fn
    return (left << 20) | right


def short_code(counter: int) -> str:
    return encode_base62(feistel40(counter))
```

Keep the keys secret. 2^40 is about 1.1 trillion codes, still 180 times the 6B five-year need. This is obfuscation, not cryptography: it stops casual enumeration, and abuse protection still needs rate limits.

## 5. Failure Modes, Tradeoffs & Production Reality

| Failure Mode | Symptom | Root Cause | Fix |
|---|---|---|---|
| Cold-cache viral stampede | Sudden DB CPU spike on newly created links | Lazy cache-aside misses first wave of clicks | Write-through warm Redis on `POST /api/v1/urls` + singleflight coalescing |
| Custom alias TOCTOU race | 500 error or silent overwrite on concurrent alias create | App runs `SELECT` then `INSERT` without unique guard | Enforce `UNIQUE(short_code)` in DB and map conflict to `409` |
| Hot-row DB lock contention | Redirect P99 spikes from 5 ms to seconds | Synchronous `UPDATE click_count = click_count + 1` | Emit click events to Kafka and batch-aggregate into ClickHouse/DB |
| Expired/deleted link still works | Users redirected after `DELETE` or `expires_at` | CDN `max-age` exceeds TTL or browser cached `301` | Use `302`, cap `max-age` at `min(3600, ttl_left)`, purge CDN/Redis on delete |
| Bot lookups of nonexistent codes | DB load from `404` traffic | Every miss falls through the cache | Negative-cache tombstones, per-IP rate limit on redirects |
| Redis outage | Redirect latency jumps from 3 ms to 50+ ms | All reads fall through to DB replicas simultaneously | Keep regional read replicas sized for burst + CDN edge layer absorbs 95% |
| Predictable sequential codes | Competitors enumerate all newly shortened URLs | Raw monotonic counter exposed in Base62 | Apply format-preserving Feistel/XOR permutation before Base62 encoding |
| Phishing/malware abuse | Domain blocklisted by Safe Browsing / ISPs | Unchecked destination URLs redirected transparently | Check Safe Browsing APIs on write + async scanning to quarantine bad links |

**What breaks first in practice:** synchronous click-count writes on a single viral row and stale CDN `302` responses after deletion or expiration—long before Base62 generation or 40 writes/s storage becomes a bottleneck.

## 6. Interview Angles

**[Easy] How does Base62 encoding work, why 7 characters, and why 302 instead of 301?**
Base62 maps integers onto `0-9`, `a-z`, `A-Z`; 7 characters yield `62^7 = 3.52 trillion` combinations, covering decades at 100M/month while staying short enough to paste. Use HTTP `302` instead of `301` because `301` instructs browsers to cache the redirect permanently, bypassing your servers for analytics and preventing link deletion or TTL expiration.
**Cross-questions to expect:** What do you return for an unknown or expired code (`404` vs `410`)? Can two users shorten the same URL to the same code?
**Trap:** Using `301` for "better caching" and destroying click analytics.

**[Medium] Walk through write-through caching, sharding by `short_code`, and surviving a Redis outage.**
On creation, fetch a pre-allocated ID (or Snowflake), Base62 encode, insert into the PostgreSQL shard selected by `hash(short_code)`, and immediately write to Redis (cache warming). On `DELETE` or expiration, delete from DB, delete the Redis key, and purge the CDN path. If Redis goes down, CDN edge caches absorb ~95% of hot reads while PostgreSQL read replicas serve misses via O(log N) PK lookups.
**Cross-questions to expect:** Why shard by `short_code` instead of `long_url` or `user_id`? How do you prevent race conditions on custom aliases?
**Trap:** Sharding by `long_url` (which forces scatter-gather across every shard on every `GET /{short_code}` redirect).

**[Hard] Multi-region short-code uniqueness, CDN expiration drift, 10B/month analytics, and phishing protection.**
Give each region disjoint ticket ranges (or embed a 2-bit region prefix inside the ID before Base62 encoding) so writes stay active-active locally with zero cross-region locks. Prevent CDN expiry drift by setting `Cache-Control: max-age=min(3600, expires_at - now)` and calling the CDN purge API on explicit deletes. Route clicks through Kafka into Flink/ClickHouse so redirects stay non-blocking, and screen destinations synchronously against threat feeds plus asynchronous crawlers to disable malicious links without taking down legitimate traffic.
**Cross-questions to expect:** How do you support a Fortune 500 vanity-URL launch with guaranteed zero downtime? Why might you choose `long_url -> short_code` dedup vs unique codes per user?
**Trap:** Letting a central global ticket server sit across regions on the write path, turning cross-region network blips into write outages.

## 7. Takeaways & Connections

- A 100:1 read-heavy ratio makes the redirect path (CDN + write-through warmed Redis + sharded replicas) the centerpiece, not the 40 writes/s ingest.
- Batched ticket servers cut ID-generation network round-trips by 1,000x while harmlessly trading unused IDs on crash.
- A single `UNIQUE(short_code)` constraint solves custom-alias vs generated-code races atomically without app-level locks.
- Decouple click analytics via Kafka so viral links never lock database rows.

Run it: [Lab 03](../../labs/03_cache_policies_and_stampede.py) and [Lab 09](../../labs/09_id_generation.py) cover stampede handling and Base62. Related: [Caching Layer](../../02-building-blocks/02-performance/01-caching-layer.md), [Sharding](../../02-building-blocks/03-data-partitioning/01-sharding.md), [Consistent Hashing](../../02-building-blocks/03-data-partitioning/03-consistent-hashing.md), [CDN](../../02-building-blocks/01-networking/05-cdn.md), [Pastebin](pastebin.md), [DynamoDB Internals](../../04-advanced-topics/03-internals/08-dynamodb-internals.md), [Database Selection Tree](../../07-interview-templates/02-cheat-sheets/03-database-selection-tree.md), [Unique ID Generator](unique-id-generator.md), [Key-Value Store](key-value-store.md). Frameworks: [HLD Template](../../07-interview-templates/01-frameworks/01-hld-template.md), [Capacity Estimation](../../07-interview-templates/02-cheat-sheets/02-capacity-estimation.md), [Trade-offs Cheat Sheet](../../07-interview-templates/02-cheat-sheets/01-trade-offs-cheat-sheet.md).
