---
module: "System Design / HLD Problems"
topic: "Content Delivery Network (CDN)"
subtopic: "Anycast routing, tiered edge caches, request coalescing, origin shield, purge propagation"
prerequisites: ["../../02-building-blocks/01-networking/05-cdn.md", "../../02-building-blocks/02-performance/01-caching-layer.md"]
difficulty: "advanced"
tags: ["hld", "cdn", "edge-caching", "anycast", "origin-shield", "cache-invalidation"]
status: "unread"
---

# Design a Content Delivery Network (CDN)

```mermaid
flowchart LR
    U["User (Tokyo)"] -->|"Anycast IP via BGP"| E["Edge PoP: L1 RAM + SSD"]
    E -->|"miss"| R["Regional L2 cache"]
    R -->|"miss"| S["Origin shield (per region)"]
    S -->|"global miss, coalesced"| O["Customer origin"]
    C["Purge API"] --> K["Purge coordinator + Kafka"]
    K -->|"purge events"| E
```

This lesson designs the CDN itself. For what a CDN is and how customers use one, read [CDN basics](../../02-building-blocks/01-networking/05-cdn.md) first.

## 1. The Problem & Intuition

A user in Tokyo fetching an image from an origin in Virginia pays 150-250 ms of round trip, repeated for every asset, and the origin must serve every user on earth. A CDN places caches within 5-30 ms of users so that about 99.9% of requests never leave the region. The requirements: cache static content (images, JS, CSS, video segments), pull from origin on a miss, terminate TLS at the edge, accelerate uncacheable dynamic requests over a private backbone, apply per-customer rules, purge globally within 60 seconds, and stay up at 99.999%.

Naive "put a Varnish box in each city" breaks in four predictable ways. (1) Users must find the nearest box without the CDN knowing their location. (2) When a hot object expires, thousands of edge requests miss simultaneously and hammer the origin, a self-inflicted DDoS. (3) 200 PoPs each independently fetching the same cold object multiplies origin load by 200. (4) A deploy at 12:00 must not serve the old `app.js` for hours. The design below is the answer to those four problems, in that order: Anycast, request coalescing, origin shield, and purge propagation.

## 2. First-Principles Mechanics

### Entities and API

| Entity | Key fields |
|---|---|
| `CachedObject` | cache_key (URL + Vary), bytes, content_type, etag, expires_at |
| `Customer` | customer_id, domains[], origin_url, cache_rules[], tls_certificate |
| `PoP` | pop_id, region, anycast_ip, capacity_gbps, is_healthy |
| `PurgeRequest` | purge_id, customer_id, url_pattern, status |

End users make no explicit API call: `GET https://cdn.customer.com/images/logo.png` returns headers like `X-Cache: HIT`, `Age: 3600`, `Cache-Control: max-age=86400`. The management API is `POST /api/v1/purge` (202 with `purge_id`), `GET /api/v1/purge/{id}/status`, and `PUT /api/v1/customers/{id}/cache-rules`.

### Anycast routing

Every PoP announces the same prefix (for example `104.16.0.0/12`) over BGP, and the internet's routing picks the topologically nearest announcer. No application logic selects the PoP, and failover is automatic: a PoP that fails its health check (3 failures in 30 s) withdraws its announcement. The cost is that BGP is connectionless and convergence takes 30-90 s, so in-flight TCP/TLS sessions to a dying PoP break and a slice of traffic errors until reconvergence. Anycast therefore suits short stateless HTTP GETs and is wrong for long-lived stateful connections (see [WebSockets and SSE](../../02-building-blocks/01-networking/06-websockets-sse.md)). GeoDNS is the alternative: finer routing control, but it keys on the resolver's location, not the user's, and DNS TTL caching makes failover lag minutes. A secondary anycast tier with a slightly longer BGP path can serve as fallback. Cross-region placement concepts are in [Global Distribution](../../03-scaling/04-global-distribution.md).

### Cache hierarchy and keys

- **L1 (per edge server):** RAM plus local SSD, LRU eviction, hottest objects.
- **L2 (per-PoP or regional SSD cluster):** hash-sharded across nodes (consistent hashing, see [Consistent Hashing](../../02-building-blocks/03-data-partitioning/03-consistent-hashing.md)), LRFU eviction so a periodically popular object survives a quiet spell. Different tiers see different access distributions, hence different policies. Sharding L2 by consistent hash of the cache key means each object lives on one node per PoP instead of being copied on every server, which multiplies effective capacity by the node count at the price of one intra-PoP hop.
- **Cache key:** `hash(URL + sorted(selected Vary headers))`. `Vary: Accept-Encoding` caches gzip and identity separately; `Vary: Cookie` would shatter the cache, so CDNs strip cookies from cacheable requests.
- **TTL strategy:** static assets with content-hashed URLs get a 1-year TTL; HTML gets about 5 minutes or none; `/api/*` rules set `ttl: 0`.

### Request coalescing and origin shield

The dangerous moment is a miss on a hot object: one expired 4K segment can trigger thousands of simultaneous origin fetches. **Request coalescing** lets the first miss fetch while all concurrent requests for the same key wait on it, capping origin load at O(unique objects) instead of O(requests). It adds a per-key lock and puts first-fetch latency on all waiters, an acceptable cost. The **origin shield** adds one more tier: a designated cache per region that is the only thing talking to origin, so the same cold object missed at 200 PoPs becomes one origin fetch per shield (or one globally), not 200.

### Purge propagation: soft vs hard

A purge request goes to a coordinator, which publishes to a Kafka topic (see [Kafka Internals](../../04-advanced-topics/03-internals/03-kafka-internals.md)) consumed by an agent in every PoP. Each agent deletes from L1/L2 and ACKs; the coordinator marks the purge complete when all ACK. Typical latency is under 1 s (about 100 ms global replication plus about 50 ms PoP processing), with a 5-10 s tail. Surrogate keys (tags such as `product-42` attached via a response header) let one purge call invalidate every URL that embeds that product without enumerating URLs, which is how Fastly and Cloudflare handle catalog changes. Wildcard purges (`/images/*`) use a URL-prefix trie per PoP and are rate-limited (10/min per customer) because they are expensive.

| Purge | Behavior | Risk |
|---|---|---|
| Hard | Delete immediately | Hot object then misses everywhere: herd on origin |
| Soft | Mark stale, serve old bytes, revalidate async with `If-None-Match` (304 refreshes TTL, 200 replaces) | Brief stale serving |

The same machinery gives `stale-if-error`: if origin returns 5xx or times out, keep serving the stale copy for a bounded period (say 24 h) instead of propagating the outage. For many sites this is the single biggest availability win the CDN provides.

Purge is best-effort eventual consistency; synchronous global invalidation would block a deploy on the slowest PoP on earth. The primary invalidation mechanism should be content-addressed URLs (`app.a1b2c3.js`): new deploy, new key, old entries age out. Purge is the escape hatch.

### Security and TLS

TLS terminates at the edge (certificates for thousands of customer domains are provisioned via ACME and distributed through the control plane; SNI selects the cert). The edge absorbs volumetric DDoS because attack traffic is spread over all Anycast PoPs, plus per-PoP rate limiting and challenge-response for bot traffic.

## 3. Worked Numerical / Trace Example

Inputs: 10M requests/s peak globally, 200 PoPs, average response 100 KB, 99.9% hit rate, 10 PB catalog.

**Per PoP.** Average 10M / 200 = 50K req/s. Top PoPs (NA, EU) at 3x = 150K req/s. Bandwidth: 150K x 100 KB = 15 GB/s = 120 Gbps. One 100 GbE NIC is 12.5 GB/s, so a top PoP needs at least 2 NICs aggregated, and across servers with N+1 headroom, say 4 x 100 GbE. Global: 10M x 100 KB = 1 TB/s = 8 Tbps average-peak.

**Cache sizing.** Storing the top 10% of 10 PB (1 PB) per PoP is infeasible. Regional popularity is Zipf-skewed (top 1% of content serves about 50% of requests, top 10% serves about 80%), so about 50 TB of NVMe per PoP is enough to hold the regional working set and reach about 99.9%. At roughly \$100/TB that is about \$5K of SSD per PoP. Going to 500 TB would move hit rate from 99.9% to about 99.99%, saving about 900 origin requests/s globally for 10x the hardware: diminishing returns.

**Miss traffic.** 0.1% of 10M = 10K misses/s globally, which is 50 misses/s per average PoP. At 50 ms per origin fetch, concurrency is 10K x 0.05 = 500 in-flight fetches, so the origin needs capacity for about 500 concurrent requests.

**Origin shield effect (cold start).** Suppose a new viral object is requested at all 200 PoPs within one second. Without a shield, origin sees 200 fetches for that object (and 200 x 1,000 objects in a launch). With 20 regional shields, origin sees 20; with a single global shield tier, 1. Coalescing inside each PoP makes it exactly one fetch per tier regardless of how many users asked. Shield hit rate also rises as it warms, further cutting origin load.

**Failover.** A top PoP at 50K req/s fails; its BGP route is withdrawn within 30-90 s. If its traffic spreads over 10 neighbors, each absorbs 5K req/s extra, which must fit in their headroom.

**Purge trace.** `POST /purge app.js` at t=0, Kafka replicates by about 100 ms, 250 agents delete by about 150 ms, ACKs return by about 1 s, purge marked complete; worst-case straggler PoP at about 8 s.

## 4. Minimal Code / Config / Execution Pattern

```sql
-- Control plane config
CREATE TABLE customer_cache_rule (
  customer_id  BIGINT       NOT NULL,
  path_pattern VARCHAR(256) NOT NULL,
  ttl_seconds  INT          NOT NULL,
  vary_headers VARCHAR(128) NOT NULL DEFAULT 'Accept-Encoding',
  PRIMARY KEY (customer_id, path_pattern)
);

CREATE TABLE purge_request (
  purge_id     BIGINT PRIMARY KEY,
  customer_id  BIGINT       NOT NULL,
  url_pattern  VARCHAR(512) NOT NULL,
  mode         VARCHAR(8)   NOT NULL,   -- 'soft' | 'hard'
  status       VARCHAR(16)  NOT NULL,   -- 'propagating' | 'complete'
  created_at   TIMESTAMP    NOT NULL DEFAULT CURRENT_TIMESTAMP
);
CREATE INDEX idx_purge_customer ON purge_request (customer_id, created_at);
```

```python
import threading
import time


class EdgeCache:
    """L1 cache with request coalescing and soft-purge (stale-while-revalidate)."""

    def __init__(self, fetch_origin):
        self.store = {}            # key -> (body, expires_at, stale)
        self.inflight = {}         # key -> threading.Event
        self.lock = threading.Lock()
        self.fetch_origin = fetch_origin

    def get(self, key, ttl=300):
        entry = self.store.get(key)
        now = time.time()
        if entry and entry[1] > now and not entry[2]:
            return entry[0]
        if entry and entry[2]:
            threading.Thread(target=self._refresh, args=(key, ttl)).start()
            return entry[0]                        # serve stale, revalidate async
        return self._refresh(key, ttl, wait=True)

    def _refresh(self, key, ttl, wait=False):
        with self.lock:
            ev = self.inflight.get(key)
            leader = ev is None
            if leader:
                ev = self.inflight[key] = threading.Event()
        if leader:
            try:
                body = self.fetch_origin(key)      # one fetch for all waiters
                self.store[key] = (body, time.time() + ttl, False)
            finally:                               # never leave waiters hanging on origin error
                with self.lock:
                    del self.inflight[key]
                ev.set()
        elif wait:
            ev.wait()
        return self.store.get(key, (None,))[0]

    def soft_purge(self, key):
        if key in self.store:
            body, exp, _ = self.store[key]
            self.store[key] = (body, exp, True)
```

## 5. Failure Modes, Tradeoffs & Reality

| Failure Mode | Symptom | Root Cause | Fix |
|---|---|---|---|
| Thundering herd | Origin CPU spike when hot object expires | Concurrent misses each fetch | Request coalescing, soft purge, stale-while-revalidate |
| PoP outage | Errors for 30-90 s, dropped sessions | BGP convergence is slow | Health-based withdrawal, secondary anycast tier, client retries |
| Stale content after deploy | Old JS served | Long TTL with mutable URL | Content-hashed URLs; soft purge as fallback |
| Cache fragmentation | Hit rate collapses | `Vary: Cookie` or high-cardinality query strings | Strip cookies, normalize and whitelist query params |
| Purge lag | Some PoPs serve old object | Slow agent, Kafka partition lag | Per-PoP ACK tracking, retry, alert on stragglers |
| Origin overload | 5xx from origin on launch | 200 PoPs fetch the same cold object | Origin shield, coalescing, pre-warming |
| Wildcard purge storm | PoP CPU saturation | Trie scans on huge caches | Rate-limit, prefix index, prefer versioned URLs |

**What breaks first in practice:** origin protection on cold or just-purged hot content, not steady-state serving. The 99.9% hit rate hides the fact that origin load is entirely concentrated in the moments caches are cold.

## 6. Interview Angles

**[Easy] What does a CDN do on a cache miss, and what does `Cache-Control: max-age=86400` mean?**
The PoP checks L1, then L2, then the shield, then origin; it stores the response and serves it. `max-age=86400` lets any cache serve the object for 24 h without revalidation.
**Cross-questions to expect:** What is `Age`? What is `ETag` for? What does `s-maxage` change?
**Trap:** Forgetting that private/user-specific responses must not be shared-cached.

**[Medium] How does a request reach the nearest PoP, and what does that cost you?**
Anycast: all PoPs announce the same prefix; BGP picks the nearest. Failover is a route withdrawal. The costs are 30-90 s convergence, broken in-flight connections, and unsuitability for long-lived stateful connections. GeoDNS gives more control but resolves by resolver location with TTL-delayed failover.
**Cross-questions to expect:** How do you drain a PoP for maintenance? How do you handle TCP session breaks on route flaps?
**Trap:** Saying Anycast is "DNS load balancing".

**[Hard] Design global purge in under 60 seconds across 250 PoPs without hurting origin.**
Coordinator publishes to Kafka, per-PoP agents delete and ACK, coordinator tracks ACKs (typically about 1 s, 5-10 s tail). Prefer soft purge to avoid creating the herd you built coalescing to prevent. Wildcards via per-PoP prefix tries, rate-limited. Make versioned URLs the primary strategy so purge is rare. Accept eventual consistency; report per-PoP status.
**Cross-questions to expect:** What if a PoP is partitioned during purge? How do you purge by surrogate key/tag? How do you guarantee a purged object is not re-populated from a stale L2 or shield?
**Trap:** Proposing synchronous purge that blocks on all PoPs, or forgetting the shield/L2 tiers also hold the object.

**[Hard] Cache stampede and origin shield: quantify the benefit.**
With P PoPs missing the same object, no shield yields P origin fetches; one shield tier yields 1 (plus coalescing within each tier). Origin load becomes O(unique objects) rather than O(PoPs x objects). The cost is one extra hop (about 20-50 ms) on shield-bound misses and the shield becoming a failure domain, so deploy it per region with fallback to direct origin.
**Cross-questions to expect:** How big should the shield be? What if the shield is down?
**Trap:** Claiming the shield reduces steady-state origin traffic for already-cached content.

## 7. Takeaways & Connections

- Anycast moves "nearest edge" into the network layer; know its convergence and statefulness costs.
- The miss on a hot object is the real threat: coalesce, shield, soft purge.
- Version URLs instead of purging; purge is eventual, fan-out with ACK tracking.
- Size the cache to the regional Zipf working set; returns diminish after about 99.9%.

Related: [Overload Control](../../03-scaling/06-overload-control-and-timeouts.md) · [Cache stampede lab](../../labs/03_cache_policies_and_stampede.py) · [CDN basics](../../02-building-blocks/01-networking/05-cdn.md) · [Caching Layer](../../02-building-blocks/02-performance/01-caching-layer.md) · [Global Distribution](../../03-scaling/04-global-distribution.md) · [Consistent Hashing](../../02-building-blocks/03-data-partitioning/03-consistent-hashing.md) · [Distributed Cache](distributed-cache.md) · [YouTube](../02-medium/youtube.md) · [HLD Template](../../07-interview-templates/01-frameworks/01-hld-template.md) · [Capacity Estimation](../../07-interview-templates/02-cheat-sheets/02-capacity-estimation.md)
