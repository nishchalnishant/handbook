---
module: "System Design / Building Blocks"
topic: "Content Delivery Networks (CDN)"
subtopic: "PoPs, pull vs push, TTL and invalidation, anycast vs DNS routing, dynamic acceleration, origin shield, edge security"
prerequisites: ["02-reverse-proxy.md"]
difficulty: "intermediate"
tags: ["cdn", "caching", "edge", "anycast", "cache-control", "networking"]
status: "unread"
---

# Content Delivery Networks (CDN)

```mermaid
flowchart LR
    U["User (Sydney)"] -->|"anycast / DNS"| E["Edge PoP (Sydney)"]
    E -->|"MISS"| S["Origin Shield (mid-tier PoP)"]
    S -->|"MISS (one fetch)"| O["Origin (S3 / App, us-west)"]
    E -->|"HIT"| U
```

## 1. The Problem & Intuition

A reverse proxy ([Reverse Proxy](02-reverse-proxy.md)) can cache close to your servers, but it cannot shorten the distance to the user. Data cannot beat the speed of light. A round trip from Australia to a California origin is about 150 ms, and a page with 100 assets fetched over a handful of connections quickly costs seconds. A 5 GB video sent from one origin to every continent also saturates the origin's egress. Mailing every cookie from New York to Tokyo is slow and expensive. Fly them to a Tokyo warehouse once and serve locally.

A CDN is that warehouse network: providers (Cloudflare, CloudFront, Akamai, Fastly) operate thousands of edge servers in Points of Presence (PoPs) near users. A user's browser connects to the nearest edge. On a cache hit the edge answers immediately. On a miss it fetches from origin, stores a copy, and serves it. Only static content, which does not vary by logged-in user (images, video, JS, CSS), is safely cacheable by default. A bank balance is dynamic and must come from the database.

Caching creates two hard problems: how a user gets to the nearest edge, and how to update something that is already cached in thousands of places. The rest of the lesson answers those.

## 2. First-Principles Mechanics

### Pull vs push

| | Pull (lazy) | Push (proactive) |
|---|---|---|
| How | Edge fetches from origin on first miss | You upload content to every PoP ahead of time |
| Pros | Automatic, easiest to operate | No cold-start miss; instant availability |
| Cons | First user pays the miss | Harder to operate; storage wasted at PoPs nobody uses |
| Fit | Most websites and APIs | Big launches, large known media files |

### TTL and invalidation

You cannot expect the edge to hold a file forever. A TTL (`Cache-Control: max-age`) bounds staleness: after it expires the edge revalidates or refetches. For earlier updates you can purge explicitly, but purges propagate across thousands of PoPs in seconds to minutes and often cost money. The dependable alternative is versioned URLs (`app.a1b2c3.js`, `logo_v2.png`): a new URL can never serve stale bytes and needs no purge, so you can cache forever with `immutable`.

### Cache key and headers

By default the key is the scheme, host, path and query string. Every extra dimension multiplies the number of stored variants: `?a=1&b=2` and `?b=2&a=1` are two objects unless the CDN sorts parameters, and `Vary: Cookie` or `Vary: User-Agent` gives almost one object per user. Include only dimensions that really change the bytes (`Accept-Encoding`, a normalized device class, language) and exclude tracking params (`utm_*`, `fbclid`) with an allowlist of query parameters, or you shard the cache and destroy the hit ratio. Errors deserve a deliberate policy too: cache `404` and `410` briefly (10 to 60 s) so a scraped list of missing URLs does not reach the origin, and keep `5xx` TTL very short so an incident is not cached for an hour. `stale-while-revalidate` serves the stale copy immediately while refreshing in the background, and `stale-if-error` serves stale when origin is down.

### How a request reaches the nearest PoP

- **Anycast:** every PoP announces the same IP via BGP and the network routes to the topologically nearest. Failover is fast because a dead PoP stops announcing. Routing is by network hops, not strictly geography. Cloudflare uses this.
- **DNS-based (GSLB):** the CDN's authoritative DNS returns a different edge IP based on resolver location, health or load. It gives finer steering and gradual rollouts, but failover is bounded by the DNS TTL.

Anycast gives fast failover, DNS gives fine-grained steering, and large CDNs combine both.

### Purge mechanics

A purge is a control-plane message fanned out to every PoP, so it is eventually consistent: Fastly advertises sub-second soft purges, CloudFront invalidations take typically tens of seconds to minutes. Three scopes matter. Purge by URL is cheap but you must enumerate every variant. Purge by **surrogate key or cache tag** (Fastly `Surrogate-Key`, Cloudflare `Cache-Tag`) lets the origin tag a response with `product-42` and `category-shoes`, and one call evicts every page that rendered that product, which is how you keep dynamic HTML cacheable. Purge everything is the emergency lever and produces a cold-cache origin spike. A **soft purge** marks objects stale instead of deleting them, so the edge serves stale while revalidating, which avoids the stampede a hard purge causes. Signed URLs or cookies (CloudFront signed URLs, token auth on the edge) restrict private media to authorized users while keeping it cacheable by path, with the signature stripped from the cache key.

### Origin shield and request collapsing

Without a shield, a miss at each of 200 PoPs is a separate origin fetch, so a long-tail object requested once per PoP costs 200 origin hits even though the content is identical. A shield region (CloudFront Origin Shield, Fastly shielding, Cloudflare Tiered Cache) places one cache tier between edges and origin, picked near the origin, so edges miss to the shield and only the shield misses to origin. The price is one extra hop on a miss (tens of ms) and the shield being a single regional bottleneck, in exchange for a higher effective hit ratio and a calmer origin. Request collapsing at both tiers means N simultaneous misses for one key become one upstream fetch while the rest wait.

### CDNs help dynamic content too

Even uncacheable responses get faster: TLS and TCP handshakes terminate over the short user-to-edge hop while the edge keeps a warm pooled connection to origin, saving several RTTs. Origin fetches ride the CDN's optimized private backbone (Global Accelerator, Argo) instead of the public internet. Edge compute (Workers, Lambda@Edge) runs auth, A/B routing and personalization at the PoP.

### Security and availability

The CDN's capacity absorbs volumetric DDoS far from origin, and origin's real IP stays hidden. WAF and bot management run at the edge. An **origin shield** is a designated mid-tier PoP that all edges pull through, so a cold global cache produces one origin fetch instead of one per PoP, preventing a thundering herd on expiry.

## 3. Worked Numerical / Trace Example

**Latency.** A page of 100 static assets, 6 parallel connections, origin RTT 150 ms versus edge RTT 15 ms (ignoring bandwidth):

```text
Waves = ceil(100 / 6) = 17 request waves
Origin only: 17 * 150 ms = 2,550 ms (plus the TCP+TLS setup ~3 RTT = 450 ms) ~ 3.0 s
Via edge:    17 * 15 ms  =   255 ms (plus setup ~3 RTT = 45 ms)            ~ 0.30 s
```

HTTP/2 multiplexing reduces the waves, but the 10x RTT ratio remains.

**Origin offload.** 10,000,000 image requests/day at 200 KB average, 95% edge hit ratio:

```text
Total egress    = 10,000,000 * 200 KB = 2,000 GB/day = 2 TB/day
Origin egress   = 5% * 2 TB = 100 GB/day
Peak edge rate (assume 10x average): 10e6/86,400 = 115.7 RPS avg -> ~1,157 RPS peak
Origin peak     = 5% * 1,157 = ~58 RPS instead of ~1,157
```

With a shield, if 200 PoPs each miss a cold object once, origin fetches fall from 200 to 1 (the 199 other misses are served from the shield). Raising the hit ratio from 95% to 99% cuts origin traffic 5x (from 5% to 1% of requests), which is why cache-key hygiene matters more than adding PoPs.

**Stampede trace without a shield:** a viral file expires and 200 PoPs each miss, so 200 simultaneous origin fetches. With an origin shield and request collapsing, the origin sees 1.

## 4. Minimal Code / Config / Execution Pattern

**Cache-Control headers by asset type:**

```text
# Fingerprinted static asset (app.a1b2c3.js): cache forever
Cache-Control: public, max-age=31536000, immutable

# HTML shell: always revalidate at the edge cheaply
Cache-Control: public, max-age=0, s-maxage=60, stale-while-revalidate=30, stale-if-error=600
ETag: "v42"

# Personalized / private response: never at shared caches
Cache-Control: private, no-store

# Vary on compression only
Vary: Accept-Encoding
```

`s-maxage` applies only to shared caches (the CDN) and overrides `max-age` there.

**Nginx origin emitting those headers:**

```nginx
location ~* \.(js|css|woff2|png|jpg)$ {
    add_header Cache-Control "public, max-age=31536000, immutable";
}
location = /index.html {
    add_header Cache-Control "public, max-age=0, s-maxage=60, stale-while-revalidate=30";
}
location /api/ {
    add_header Cache-Control "private, no-store";
}
```

**CloudFront-style invalidation (CLI):**

```bash
aws cloudfront create-invalidation \
  --distribution-id E123EXAMPLE \
  --paths "/index.html" "/img/hero.png"
```

Prefer versioned filenames to invalidating, which also bills per path beyond a free quota.

## 5. Failure Modes, Tradeoffs & Reality

| Failure Mode | Symptom | Root Cause | Fix |
|---|---|---|---|
| Stale content after deploy | Users see old logo or JS | Long TTL, no versioning | Fingerprinted URLs, short TTL on HTML, purge as backup |
| Low hit ratio | High origin load despite CDN | Query params or cookies in the cache key | Normalize keys, strip `utm_*`, avoid `Vary: Cookie` |
| Thundering herd on expiry | Origin spike at TTL boundary | Many PoPs refetch at once | Origin shield, request collapsing, `stale-while-revalidate` |
| Personal data cached | Cross-user leak | Missing `private` or `no-store` | Explicit `Cache-Control`, test with two accounts |
| Bad bundle shipped globally | Site broken everywhere | Cached broken asset | Point HTML to previous version; global purge; `stale-if-error` limits blast radius |
| Origin IP exposed | Attacker bypasses the CDN | Origin reachable directly | Restrict origin to CDN IPs or signed header |
| Slow purge | Stale seen for minutes | Propagation across PoPs | Rely on versioning, not purges |

**What breaks first in practice:** the cache key and invalidation story, not capacity. Hit ratio erodes silently as marketing adds query parameters, and the first bad deploy shows that a purge is not instant.

## 6. Interview Angles

**[Easy] What happens when a user requests an asset that is not in the CDN?**
A cache miss. The edge forwards to the origin (or origin shield), downloads the asset, serves it, and stores a copy per its `Cache-Control` TTL for subsequent users.

**Cross-questions to expect:** What is the difference between pull and push? What about the first user's latency?

**Trap:** Describing a CDN as just "Redis at the edge." It is a geographically distributed HTTP cache with routing.

**[Medium] How do you update a file that is already cached worldwide?**
Prefer versioned or fingerprinted URLs so the new URL is never stale and nothing needs purging. Otherwise wait for TTL or issue a purge, accepting propagation lag of seconds to minutes and possible cost. Use a short TTL on the HTML that references versioned assets.

**Cross-questions to expect:** What is `stale-while-revalidate`? What does `immutable` do? How do you roll back?

**Trap:** Relying on purge for correctness-critical changes.

**[Hard] How does a Sydney user reach the Sydney PoP, and can a CDN help with uncacheable API responses?**
Via anycast (BGP picks the nearest announcer, fast failover) or DNS GSLB (authoritative DNS returns a nearby edge IP, fine steering but TTL-bound). For uncacheable APIs the CDN still cuts RTTs by terminating TLS/TCP at the edge, holding warm pooled connections to origin, using a private backbone, and running edge compute.

**Cross-questions to expect:** What about cold cache after a deploy? (Origin shield plus stale-while-revalidate.) How do you keep origin protected from DDoS?

**Trap:** Saying a CDN is useless for dynamic content.

**[Medium] When would you use push over pull?**
For large, known-in-advance assets such as a launch video, where the first-request miss on a huge file is unacceptable. The cost is storage at PoPs that may never serve it, and more operational work.

**Cross-questions to expect:** How do you pre-warm a pull CDN instead? (Synthetic requests per PoP.)

**Trap:** Choosing push by default.

**[Hard] Your CDN hit ratio dropped from 95% to 70% after a marketing campaign. How do you diagnose and fix it?**
Compare the CDN's cache-status logs (`x-cache`, `cf-cache-status`) by URL pattern to see which keys miss. The usual cause is cache-key explosion: campaign URLs carry `utm_*` or click IDs, each unique value becomes a separate object, and every one misses. Fix it by allowlisting query parameters in the cache key, normalizing parameter order, and removing `Vary: Cookie`. Then check for `Set-Cookie` or `Cache-Control: private` on responses that should be public, and for a TTL shortened in a recent deploy. Add an origin shield so the remaining misses collapse.

**Cross-questions to expect:** How do you track per-campaign attribution if you strip the params? (Log them at the edge, outside the key.) What if the miss is a long tail of unique objects? (Raise the TTL, use a shield, accept the ceiling.)

**Trap:** Buying more PoPs or raising the TTL without checking the key.

## 7. Takeaways & Connections

- A CDN trades origin load and RTT for a cache-consistency problem. Versioned URLs make it tractable.
- Pull by default, push for large predictable launches.
- Anycast for failover, DNS for steering, origin shield for stampede control.
- Cache key hygiene drives hit ratio. Set explicit `Cache-Control` per asset class.

Related: [Reverse Proxy](02-reverse-proxy.md), [Overload Control and Timeouts](../../03-scaling/06-overload-control-and-timeouts.md), [Global Distribution](../../03-scaling/04-global-distribution.md), [Cache policies and stampede lab](../../labs/03_cache_policies_and_stampede.py), [Load Balancers](01-load-balancers.md) (GSLB and anycast), [Caching Layer](../02-performance/01-caching-layer.md), [Numbers to Know](../../08-reference/numbers-to-know.md).

Applied in: [Pastebin](../../05-hld-problems/01-easy/pastebin.md), [Instagram](../../05-hld-problems/02-medium/instagram.md), [YouTube](../../05-hld-problems/02-medium/youtube.md), [CDN design](../../05-hld-problems/03-hard/cdn-design.md), [Google Drive](../../05-hld-problems/03-hard/google-drive.md), [Google Maps](../../05-hld-problems/03-hard/google-maps.md).
