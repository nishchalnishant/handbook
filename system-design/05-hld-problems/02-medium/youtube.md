---
module: "System Design / HLD Problems"
topic: "YouTube (Video Upload, Transcoding & Streaming)"
subtopic: "GOP-aligned parallel transcoding, HLS/DASH adaptive bitrate, tiered CDN caching, and buffered view counters"
prerequisites: ["../../02-building-blocks/01-networking/05-cdn.md", "../../04-advanced-topics/01-distributed-architecture/05-stream-processing.md"]
difficulty: "medium"
tags: ["hld", "youtube", "video-streaming", "hls", "abr", "cdn", "transcoding", "ffmpeg", "kafka"]
status: "unread"
---

# Design YouTube

```mermaid
flowchart LR
    UP["Creator Client"] -->|"presigned multipart upload"| S3RAW[("S3 Raw Storage")]
    S3RAW -->|"upload event"| K1["Kafka (transcode-jobs)"]
    K1 --> TF["GPU/CPU Transcoding Farm (GOP Splits + FFmpeg)"]
    TF -->|"HLS .ts + manifest.m3u8"| S3OUT[("S3 Renditions (4K-360p)")]
    TF -->|"status: PUBLISHED"| PG[("PostgreSQL (Video Metadata)")]
    TF -->|"index metadata"| ES[("Elasticsearch (Search)")]
    S3OUT -->|"~4% origin miss"| MID["Regional Mid-Tier Cache"]
    MID --> EDGE["CDN Edge PoPs (Static Segments)"]
    EDGE -->|"HLS HTTP GET"| VP["ABR Player (EWMA + 30s Buffer)"]
    VP -.->|"view-events"| K2["Kafka + Flink (5s Window)"]
    K2 -->|"batch += delta"| PG
```

## 1. The Problem & Intuition

Asked at Google, Netflix, TikTok, and Twitch. A global video platform has two radically different workloads: heavy asynchronous write/compute pipelines that ingest and transcode huge creator uploads, and ultra-high-bandwidth, low-latency read delivery serving billions of hours of video every day.

**Clarifying scope and functional requirements:** resumable uploads up to 12 hours (~50 GB raw), transcoding into multiple resolutions (4K, 1080p, 720p, 480p, 360p), adaptive bitrate (ABR) playback, full-text search by title/description/tags, personalized recommendations, and engagement (likes, comments, subscriptions, watch progress).

**Non-functional requirements:**

- Scale: 500M DAU, 500 hours of video uploaded/minute, 1B hours watched/day.
- Bandwidth: ~42 GB/s compressed ingest (1.5 PB/h raw); 23 Tbps peak streaming tier (up to ~83 Tbps global aggregate at 2 Mbps avg).
- Latency: video playback start under 2 s; search under 200 ms.
- Availability: 99.99% for playback; 99.9% for upload (clients can retry resumable chunks).

**Why the naive design breaks.** Blocking the upload HTTP call until FFmpeg finishes transcoding ties up connections for minutes or hours, while serial transcoding of a 1-hour 4K file takes ~50 minutes. Streaming directly out of S3 at 23+ Tbps saturates regional origin egress. Updating `view_count = view_count + 1` in PostgreSQL on every view locks a single row at 1M writes/s during viral premieres.

## 2. First-Principles Mechanics

### Presigned upload and GOP-aligned parallel transcoding

Creators upload 50 GB files directly to S3 via **presigned multipart URLs** in chunks (e.g., 10–50 MB per part), bypassing app servers completely and resuming cleanly on mobile drops. Once S3 emits a `video-uploaded` event to Kafka, a DAG worker splits the video along **Group of Pictures (GOP) keyframe boundaries** into 2-minute chunks:

- Why GOP boundaries matter: cutting mid-GOP breaks inter-frame compression references so a chunk cannot decode standalone. Splitting on keyframes makes every segment **independently decodable**, which gives three wins from one decomposition: embarrassingly parallel FFmpeg transcoding across stateless GPU/CPU workers, static CDN segment caching, and mid-playback ABR quality switches without decoder glitches.
- Queue-driven autoscaling: 1 hour of video becomes 30 segments x 5 resolutions = 150 stateless tasks in Kafka `transcode-jobs`. Fifty GPU workers (~10 s/task) finish a 1-hour video in ~30 seconds.

### Client-driven Adaptive Bitrate (ABR) over HLS/DASH

Instead of stateful server-pushed media streams, HLS/DASH stores every rendition as static 2-second `.ts`/`.m4s` files plus a `manifest.m3u8` index. Because `1080p/seg042.ts` is identical bytes for every viewer, the origin stays a dumb static store and CDN edge caches hit at maximum efficiency.

The player owns the adaptation loop because only the client knows its real-time buffer depth and measured throughput. It tracks download rate via an **Exponentially Weighted Moving Average (EWMA)**:

```text
estimated_bw = 0.8 * prev_bw + 0.2 * current_bw
selected_bitrate <= 0.8 * estimated_bw   (20% safety margin)
```

Smoothing prevents a single slow segment from thrashing resolution down, while a ~30-second client pre-buffer absorbs transient network dips (trading slightly higher mobile data prefetch for < 1% rebuffering).

### Tiered CDN architecture

Serving 23 Tbps from a central origin is physically impossible. A three-tier hierarchy exploits Zipfian popularity (top 1% of videos drive ~50% of watch-hours):

| Tier | Storage Footprint | Hit Rate | Role |
|---|---|---|---|
| Edge PoPs (200 sites) | ~10 TB NVMe/SSD each (2 PB total) | ~60% overall (top 0.2–1% hot videos) | Sub-10 ms local delivery; caps PoP egress |
| Regional Mid-Tier Cache | Regional SSD/HDD clusters | ~90% of edge misses | Absorbs long-tail regional catalog |
| Origin (S3) | ~1-2.6 EB/year across all renditions | Serves ~4% of total requests | Durable source of truth (~920 Gbps vs 23 Tbps) |

### Seeking, cold content, and live

Seeking needs no server state: the playlist maps time to segment numbers, so a jump to minute 45 requests `seg1350.ts` (45 x 60 / 2) directly, which is a cache miss only if nobody has watched that part of the video recently, in which case the mid-tier fetches that one object from S3 and later seekers hit it. Long-tail videos therefore cost one origin fetch per segment per region, not per viewer. Live streaming keeps the same segment model but with 1-2 s segments (or chunked CMAF, or WebRTC below one second), a rolling playlist that the CDN must cache for under a segment duration, and a transcoder that runs in real time rather than in parallel over a finished file.

### Metadata, comments, search, and buffered counters

Split storage by access pattern: PostgreSQL stores video metadata (`video_id`, `status`, `uploader_id`), Elasticsearch indexes titles/tags/descriptions, and Cassandra stores append-only comments (`PRIMARY KEY ((video_id), created_at)` descending).

For viral engagement (`view_count`, `like_count`), recognize that display counters are **lossy-tolerant**: streaming `view-events` through Kafka into a 5-second Flink tumbling window (or Redis `INCR` with periodic flush) collapses 1M writes/s on one primary key into a single `SET view_count = view_count + 50000` every 5 seconds. Do **not** reuse this approximate path for creator monetization watch-time—ad payout pipelines run a separate exact, deduplicated, anti-fraud stream.

## 3. Worked Numerical / Trace Example

```text
Upload volume:       500 h/min * 60 = 30,000 h/hour uploaded
                     Raw (50 GB/h): 1.5 PB/h | H.264 ingest (5 GB/h): 150 TB/h (~42 GB/s)
Transcode compute:   30,000 h/h * 5 renditions = 150,000 CPU-h/h at 1x -> 15,000 cores at 10x
Transcoded storage:  30,000 h/h * 10 GB (full 5-rung ladder) = 300 TB/h -> ~7.2 PB/day -> ~2.6 EB/year
                     (upper bound: most uploads are not 4K, so real ladders are smaller; assume 2-3x less)
Global streaming:    1B h/day * 3,600 s * 2 Mbps = 7.2e18 bits/day / 86,400 s = ~83 Tbps aggregate
                     Peak serving tier constraint: 23 Tbps across 200 PoPs
                     -> 115 Gbps avg/PoP (345 Gbps peak at 3x -> multiple 100 GbE NICs/PoP)
Tiered origin load:  23 Tbps * 0.40 (edge miss) * 0.10 (mid-tier miss) = ~920 Gbps at S3 origin
```

**Playback & view-counting trace:**

1. Viewer opens video `v123` (`GET /api/v1/videos/v123`) and receives `https://cdn.youtube.com/v123/manifest.m3u8`.
2. Player downloads `manifest.m3u8` listing `360p` (800 Kbps), `720p` (3 Mbps), `1080p` (5 Mbps), and `4K` (15 Mbps).
3. Initial segment `seg000.ts` fetches at 6.0 Mbps; previous EWMA was 5.5 Mbps -> `estimated_bw = 0.8 * 5.5 + 0.2 * 6.0 = 5.6 Mbps`. With the 0.8 safety margin (`0.8 * 5.6 = 4.48 Mbps`), the player picks **720p (3 Mbps)** rather than risking rebuffering on 1080p (5 Mbps).
4. Edge PoP serves `720p/seg042.ts` in < 10 ms; meanwhile, the player emits a `view-event` to Kafka, where Flink batches 50,000 views over 5 seconds into one PostgreSQL increment.

## 4. Minimal Code / Schema / Execution Pattern

```http
POST /api/v1/videos/upload-url
Body: { "title": "Distributed Consensus", "filesize": 5000000000 }
Response 200: { "video_id": "v123", "upload_url": "https://s3.../...", "parts": [...] }

POST /api/v1/videos/{video_id}/publish
Body: { "title": "Distributed Consensus", "description": "...", "tags": ["systems"] }
Response 200: { "status": "PROCESSING" }

GET /api/v1/videos/{video_id}
Response 200: {
  "video_id": "v123",
  "manifest_url": "https://cdn.youtube.com/v123/manifest.m3u8",
  "thumbnail_url": "https://cdn.youtube.com/v123/thumb.jpg",
  "view_count": 1420000
}

GET /api/v1/search?q=distributed+consensus&sort=relevance&page=1
POST /api/v1/videos/{video_id}/progress
Body: { "progress_seconds": 342 }
```

```text
v123/
  manifest.m3u8        # master playlist listing 4K/1080p/720p/480p/360p bitrates
  1080p/playlist.m3u8  # segment index
  1080p/seg000.ts      # 2-second GOP-aligned segment
  720p/playlist.m3u8
  720p/seg000.ts
```

```python
from collections import defaultdict
from typing import Optional


class AbrController:
    """Client-side EWMA bandwidth estimator with safety margin."""

    def __init__(self, renditions_bps: dict[str, int], alpha: float = 0.2, safety: float = 0.8) -> None:
        self.renditions = sorted(renditions_bps.items(), key=lambda kv: kv[1])
        self.alpha = alpha
        self.safety = safety
        self.estimated_bw: Optional[float] = None

    def record_segment(self, bytes_downloaded: int, duration_s: float) -> str:
        sample_bps = (bytes_downloaded * 8.0) / max(duration_s, 1e-6)
        if self.estimated_bw is None:
            self.estimated_bw = sample_bps
        else:
            self.estimated_bw = (1.0 - self.alpha) * self.estimated_bw + self.alpha * sample_bps

        budget = self.estimated_bw * self.safety
        chosen = self.renditions[0][0]
        for label, bitrate in self.renditions:
            if bitrate <= budget:
                chosen = label
        return chosen


class ViewWindowAggregator:
    """Collapses high-QPS view events into periodic batch increments."""

    def __init__(self) -> None:
        self.counts: dict[str, int] = defaultdict(int)

    def ingest(self, video_id: str) -> None:
        self.counts[video_id] += 1

    def flush_batches(self) -> dict[str, int]:
        batch = dict(self.counts)
        self.counts.clear()
        return batch
```

## 5. Failure Modes, Tradeoffs & Production Reality

| Failure Mode | Symptom | Root Cause | Fix |
|---|---|---|---|
| `view_count` DB lock storm | Video page API times out during viral premiere | Synchronous `UPDATE` per view on one PK row | Stream to Kafka + 5 s Flink/Redis window batch updates |
| Playback artifacts on switch | Visual glitches or stalled decoder at bitrate jump | Splitting transcode chunks mid-GOP instead of keyframes | Align all segment splits strictly on GOP keyframe boundaries |
| ABR quality thrashing | Player oscillates rapidly between 1080p and 360p | Choosing rendition from raw last-segment speed | Use EWMA smoothing + 0.8 safety margin + 30 s client buffer |
| Origin egress overload | S3 throttles or regional links saturate | Edge PoPs miss directly to S3 on long-tail traffic | Insert regional mid-tier caches (~90% miss absorption) |
| Transcoding queue starvation | New live/short uploads stuck behind 12h 4K files | Single FIFO Kafka queue without priority tiers | Separate Kafka priority topics (`high` vs `bulk`) + lag-based K8s autoscaling |
| Monetization payout drift | Ad revenue diverges from approximate view counters | Using lossy/buffered display counter for billing | Run separate exact, deduplicated, fraud-filtered watch-time pipeline |
| Failed 50 GB uploads | Creators lose hours of upload progress on Wi-Fi drop | Single monolithic HTTP `POST` through app server | Direct-to-S3 presigned multipart upload with per-part ETag retries |

**What breaks first in practice:** `videos.view_count` database row contention if any write path bypasses buffering, mid-tier/origin egress spikes when a long-tail catalog suddenly trends, and transcoding backlog if massive 12-hour batch uploads starve smaller time-sensitive videos in the same queue.

## 6. Interview Angles

**[Easy] What is adaptive bitrate streaming, why store video in S3 instead of a DB, and what happens after upload?**
ABR dynamically matches video bitrate to the viewer's changing network speed by fetching short static segments from an HLS manifest, preventing stalls. Object storage (S3) handles multi-GB immutable blobs cheaply with built-in durability and CDN origin integration, whereas relational DBs bloat and choke on large BLOBs. After upload, an S3 event triggers async Kafka-backed FFmpeg transcoding into multiple resolutions before publishing metadata and search indexes.
**Cross-questions to expect:** Why 2-second segments instead of 60-second segments? Why presigned upload URLs instead of streaming through the API server?
**Trap:** Returning `PUBLISHED` synchronously from the upload endpoint before transcoding completes, or routing 50 GB uploads through backend app servers.

**[Medium] How does `manifest.m3u8` enable client-side ABR, how do you scale 500 hours/minute of transcoding, and how do CDN tiers cooperate?**
The manifest lists all available renditions and bitrates; the client measures recent segment throughput with EWMA, applies a 0.8 safety factor, and switches segment URLs on the next 2-second boundary without server state. To keep up with 500 h/min, split uploads on GOP keyframes into stateless segment x resolution jobs consumed from Kafka by autoscaled GPU workers. Edge PoPs cache the hottest ~0.2–1% of videos (~60% hit rate), regional mid-tier caches absorb ~90% of edge misses, and S3 serves only ~4% of total traffic.
**Cross-questions to expect:** Why must segment splits be GOP-aligned? How does the CDN cache behave when someone seeks to minute 45 of a popular video?
**Trap:** Putting personalization tokens inside segment URLs, which fragments the CDN cache key and destroys edge hit rates.

**[Hard] Transcode a 1-hour 4K video in under 2 minutes, count 1M concurrent viewers safely, and design Content ID + recommendations.**
Parallelizing a 1-hour video into 30 GOP-aligned 2-minute segments across 5 resolutions produces 150 independent FFmpeg jobs; across 50 GPU workers at ~10 s/job, it finishes in ~30 seconds (plus muxing/thumbnail overhead). Count display views via Kafka + 5-second Flink windows (collapsing 1M/s into 1 DB update per 5 s), while isolating billing/monetization into a fraud-checked exact pipeline. Recommendations run as a two-stage funnel: offline/nearline two-tower / collaborative filtering candidate generation from watch-history embeddings into a vector/feature store, followed by real-time ranking. Content ID extracts compact audio/video perceptual fingerprints per segment during the transcode DAG and matches them against a sharded reference fingerprint index at upload time before publishing.
**Cross-questions to expect:** How do you prevent a single 10-hour upload from blocking urgent short uploads? How do you handle live streaming (low-latency HLS / WebRTC) vs VOD?
**Trap:** Using approximate buffered counters for creator payouts or running Content ID only after a viral copyrighted video has already accumulated millions of views.

## 7. Takeaways & Connections

- Decouple the **write/compute path** (presigned multipart upload -> Kafka -> GOP-parallel FFmpeg) from the **read/streaming path** (tiered CDN + static HLS segments).
- Keyframe (GOP) boundaries are the single structural primitive enabling parallel transcoding, static CDN caching, and client-side ABR switching simultaneously.
- Client-driven EWMA ABR keeps origins stateless and maximally cacheable.
- Separate lossy-tolerant display counters (Kafka + Flink 5 s windows) from exact monetization/fraud pipelines.

Related: [CDN](../../02-building-blocks/01-networking/05-cdn.md), [Message Brokers](../../02-building-blocks/04-coordination/01-message-brokers.md), [Storage Fundamentals](../../01-foundations/02-hardware-and-networking/01-storage-fundamentals.md), [Sharding](../../02-building-blocks/03-data-partitioning/01-sharding.md), [Stream Processing](../../04-advanced-topics/01-distributed-architecture/05-stream-processing.md), [Elasticsearch Internals](../../04-advanced-topics/03-internals/09-elasticsearch-internals.md), [Instagram](instagram.md), [Top-K Heavy Hitters](top-k-heavy-hitters.md) for trending videos, [Cache policies and stampede lab](../../labs/03_cache_policies_and_stampede.py), [CDN Design](../03-hard/cdn-design.md). Frameworks: [HLD Template](../../07-interview-templates/01-frameworks/01-hld-template.md), [Capacity Estimation](../../07-interview-templates/02-cheat-sheets/02-capacity-estimation.md), [Trade-offs Cheat Sheet](../../07-interview-templates/02-cheat-sheets/01-trade-offs-cheat-sheet.md).
