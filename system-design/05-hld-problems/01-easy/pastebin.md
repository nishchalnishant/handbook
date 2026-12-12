---
module: "System Design / HLD Problems"
topic: "Pastebin"
subtopic: "Metadata/blob split, object storage and CDN delivery, expiration sweeper, abuse prevention"
prerequisites: ["url-shortener.md", "../../02-building-blocks/01-networking/05-cdn.md"]
difficulty: "beginner"
tags: ["hld", "pastebin", "object-storage", "cdn", "ttl", "abuse-prevention"]
status: "unread"
---

# Design Pastebin

```mermaid
flowchart LR
    C["Client"] --> CDN["CDN (public paste pages)"]
    CDN -->|"miss"| LB["Load Balancer"]
    LB --> A["App Servers (stateless)"]
    A --> P["PostgreSQL (metadata)"]
    A --> S["S3 / GCS (paste content)"]
    A --> R["Redis (hot pastes, rate limits)"]
    SW["Expiry Sweeper (hourly)"] --> P
    SW --> S
```

## 1. The Problem & Intuition

Pastebin reuses the [URL shortener](url-shortener.md) core (short ID maps to stored data) but swaps a 100-byte redirect target for a payload up to 10 MB, which changes where the bytes live. Asked at Amazon, Google and Dropbox. Users paste text (code, logs, notes), get a short URL, and share it publicly, unlisted or privately, with an optional expiry.

**Functional requirements:** create a paste and receive a unique short URL; read by URL; optional TTL (1 hour, 1 day, 1 week, forever); syntax highlighting; private or unlisted visibility (unlisted means the URL is the only access control).

**Non-functional requirements**

- Scale: 1M new pastes/day (12 writes/s) and 10M reads/day (115 reads/s), so roughly 10:1 reads to writes.
- Size: up to 10 MB per paste; most under 10 KB.
- Latency: read P99 under 50 ms (hot pastes at the CDN edge).
- Durability: content must never be lost.
- Availability: 99.9%.

**Why the naive design breaks.** Storing the body in a PostgreSQL TEXT column works for tiny pastes but a 10 MB body bloats backups, inflates replication traffic, slows vacuum, and cannot be served by a CDN without passing through the app server. A second trap: a public paste service is inherently a malware and phishing CDN unless abuse control is a first-class subsystem.

## 2. First-Principles Mechanics

### Split metadata from content

Metadata (`paste_id`, `user_id`, `language`, timestamps, `visibility`, `content_url`) stays in PostgreSQL, small and indexable. The body lives in S3 keyed by `paste_id`, which provides 11 nines durability and geo-replication. Content and metadata have different scaling axes, so they belong in different stores.

### ID generation

Reuse the [URL shortener](url-shortener.md) approach: a distributed counter (or pre-allocated ranges) Base62-encoded into 7 characters; 62^7 is about 3.5 trillion IDs. A random 8-character Base62 string with a uniqueness check on insert is an acceptable alternative at this scale, and it also prevents guessable "unlisted" URLs, which matters because an unlisted paste's URL is its password (use random IDs, not sequential, for unlisted/private pastes).

### Read and write paths

- **Read:** CDN serves cached pages for popular public pastes. On miss the app server reads metadata from PostgreSQL and content from S3 (or the Redis hot cache) and renders. For pastes over 100 KB, return a presigned S3 URL so the body bypasses app-server bandwidth.
- **Write:** generate `paste_id`, upload the blob to S3, then insert the metadata row. Write the blob first so a visible row always has content; if the insert fails, a sweeper removes orphan blobs.
- **Deduplication:** SHA-256 of the content; identical content maps to one S3 object via a `hash -> s3_key` table, saving space on common snippets such as license headers. Dedupe has a catch: several pastes can share one S3 object, so the expiry sweeper must not delete a blob while another live paste references it. Keep a reference count on the `hash -> s3_key` row (decrement on delete, remove the object at zero), or skip dedupe for private pastes, which also avoids leaking through timing whether someone else stored the same content.

### Expiration

| Approach | Behavior | Verdict |
|---|---|---|
| Lazy deletion | Check `expires_at` on read, return 404, delete async | Free, but storage accumulates for unread pastes |
| Scheduled sweeper | Hourly `expires_at < NOW() AND deleted_at IS NULL`; delete from S3, soft-delete row; nightly hard-delete after 7 days | Recommended |
| S3 lifecycle rule | Delete objects tagged with expiry after TTL | Backstop if the sweeper is down |

Use both sweeper and lifecycle rule: a missed delete is silent, unbounded S3 spend. A partial index keeps the sweeper O(expired pastes), not O(all pastes).

### Abuse prevention

Rate limit: 5 pastes/min per IP for anonymous users and 60/min for authenticated (token bucket in Redis; see [rate limiter](rate-limiter.md)). Content: hard 10 MB cap; SHA-256 checked against a local [Bloom filter](../../02-building-blocks/02-performance/04-bloom-filter.md) seeded from known-malware signatures (VirusTotal/ClamAV); URLs checked against Google Safe Browsing; hash-matching (PhotoDNA or equivalent) for image data; an ML spam classifier routes suspect pastes to a review queue. Provide `POST /admin/takedown/{paste_id}` for DMCA and legal requests (soft delete plus reason log). Synchronous scanning adds write latency but keeps bad content unreachable; a review queue trades an exposure window for throughput.

## 3. Worked Numerical / Trace Example

```text
Writes:        1M/day / 86,400            = ~12/s avg; peak 3x = ~36/s
Reads:         10M/day / 86,400           = ~115/s avg; peak 3x = ~350/s
Avg paste:     10 KB (most < 10 KB; tail up to 10 MB)
Content/day:   1M * 10 KB                 = 10 GB/day
Content/yr:    10 GB * 365                = 3.65 TB/yr  (36.5 TB over 10 yrs, before expiry and dedupe)
Metadata/row:  ~200 B -> 1M * 200 B       = 200 MB/day = ~73 GB/yr (single PostgreSQL primary)
Read egress:   115/s * 10 KB              = 1.15 MB/s avg = ~9 Mbps (peak ~28 Mbps) -- trivial, CDN offloads most
Cache (80/20): hot set = 20% of 10M reads/day touches ~2M pastes * 10 KB = 20 GB -> fits in Redis; CDN absorbs the rest
IDs:           10 yrs * 365 * 1M = 3.65B pastes vs 62^7 = 3.5e12 -> 0.1% of the space used
```

Viral paste trace (1M views in 5 minutes, about 3,300/s): first requests miss the CDN and hit one origin; request coalescing at the CDN collapses the thundering herd to one origin fetch; after that, all hits are edge-served, and S3 sees a single GET.

## 4. Minimal Code / Config / Execution Pattern

```http
POST /api/v1/pastes
{ "content": "def hello(): ...", "language": "python", "title": "My code",
  "expires_in": 86400, "visibility": "public" }       // expires_in seconds, null = never; public|private|unlisted
-> 201 { "paste_id": "abc1234", "url": "https://paste.ly/abc1234", "expires_at": "2026-07-01T00:00:00Z" }

GET /api/v1/pastes/{paste_id}  -> 200 { "paste_id": "abc1234", "content": "...", "language": "python", "created_at": "...", "view_count": 42 }
DELETE /api/v1/pastes/{paste_id} -> 204
```

```sql
CREATE TABLE pastes (
  paste_id     VARCHAR(8) PRIMARY KEY,
  user_id      BIGINT,
  title        TEXT,
  language     VARCHAR(32),
  visibility   VARCHAR(10) NOT NULL CHECK (visibility IN ('public','unlisted','private')),
  content_hash CHAR(64) NOT NULL,
  content_url  TEXT NOT NULL,
  size_bytes   INT NOT NULL,
  created_at   TIMESTAMPTZ NOT NULL DEFAULT now(),
  expires_at   TIMESTAMPTZ,
  deleted_at   TIMESTAMPTZ
);

-- partial index: sweeper cost scales with expiring pastes only
CREATE INDEX idx_pastes_expires_at ON pastes (expires_at) WHERE expires_at IS NOT NULL;

-- sweeper query
SELECT paste_id FROM pastes WHERE expires_at < now() AND deleted_at IS NULL LIMIT 1000;
```

```python
import hashlib
import string

ALPHABET = string.digits + string.ascii_lowercase + string.ascii_uppercase


def base62(n, width=7):
    out = []
    while n:
        n, r = divmod(n, 62)
        out.append(ALPHABET[r])
    return "".join(reversed(out)).rjust(width, "0")


def content_key(content: bytes) -> str:
    return hashlib.sha256(content).hexdigest()
```

## 5. Failure Modes, Tradeoffs & Reality

| Failure Mode | Symptom | Root Cause | Fix |
|---|---|---|---|
| Row without blob | 500 on read of a listed paste | Metadata inserted before S3 upload failed | Upload blob first; orphan sweeper |
| Storage leak | S3 bill grows unbounded | Sweeper down, lazy-only expiry | Sweeper plus S3 lifecycle rule |
| Viral paste | Origin saturates on one key | Thundering herd on CDN miss | CDN request coalescing, Redis hot cache, presigned URLs |
| Malware/phishing hosting | Domain blocklisted by browsers | No scanning | Bloom filter, Safe Browsing, rate limits, takedown API |
| Guessable unlisted URLs | Private content scraped | Sequential IDs | Random unguessable IDs for unlisted/private |
| Stale expired content | Expired paste still served | CDN cache outlives TTL | CDN TTL = min(remaining life, 1 h), purge on delete |

**What breaks first in practice:** abuse, not scale. 115 reads/s is trivial; the operational pain is takedowns, blocklisting and storage that never gets reclaimed.

## 6. Interview Angles

**[Easy] Why store content in S3 and not the database?**
It keeps the DB small, avoids blob-heavy backups, replication and vacuum, lets the CDN and presigned URLs serve bodies directly, and gives durable, cheap storage; the DB holds only metadata and `content_url`.
**Cross-questions to expect:** How are IDs generated? How does expiry delete data?
**Trap:** Putting a 10 MB TEXT column in the primary table.

**[Medium] Design the expiration cleanup and its index.**
Hourly sweeper selects expired, non-deleted rows via a partial index on `expires_at`, deletes the S3 object, soft-deletes the row, and a nightly job hard-deletes rows older than 7 days; an S3 lifecycle rule backstops failures. Reads also check `expires_at` and return 404.
**Cross-questions to expect:** How do you handle identical concurrent content? (SHA-256 dedupe with a unique constraint.) What CDN cache headers?
**Trap:** Relying on lazy deletion only.

**[Hard] A paste goes viral (1M views in 5 minutes). Where does it fail, and how do you balance privacy with abuse scanning?**
At roughly 3,300 req/s on one key, the CDN-miss herd hits the origin first; coalescing and Redis hot cache fix it, and presigned URLs shift bytes off app servers. For privacy vs scanning: scan content hashes and URLs automatically, never expose private content to humans except by report, and encrypt private pastes at rest, using hash-based checks on ciphertext-independent hashes where possible.
**Cross-questions to expect:** How would you add versioning or collaborative editing? (Immutable versions plus a `parent_id`; CRDT/OT for real-time edits.)
**Trap:** Ignoring the herd on first miss, or treating abuse as an afterthought.

## 7. Takeaways & Connections

- Pastebin is URL shortener plus object storage: metadata in the DB, bytes in S3, delivery through the CDN.
- Expiration needs two independent deletion paths because a missed delete is silent spend.
- Unlisted means the URL is a secret, so IDs must be unguessable.
- Abuse prevention is an architectural pillar with a latency budget, not an add-on.

Related: [URL shortener](url-shortener.md), [Rate limiter](rate-limiter.md), [CDN](../../02-building-blocks/01-networking/05-cdn.md), [Overload control](../../03-scaling/06-overload-control-and-timeouts.md), [Caching layer](../../02-building-blocks/02-performance/01-caching-layer.md), [Sharding](../../02-building-blocks/03-data-partitioning/01-sharding.md), [Storage fundamentals](../../01-foundations/02-hardware-and-networking/01-storage-fundamentals.md), [Google Drive (hard)](../03-hard/google-drive.md). Frameworks: [HLD template](../../07-interview-templates/01-frameworks/01-hld-template.md), [Capacity estimation](../../07-interview-templates/02-cheat-sheets/02-capacity-estimation.md), [Trade-offs cheat sheet](../../07-interview-templates/02-cheat-sheets/01-trade-offs-cheat-sheet.md).
