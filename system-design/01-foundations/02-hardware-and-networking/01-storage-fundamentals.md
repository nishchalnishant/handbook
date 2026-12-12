---
module: "System Design / Foundations"
topic: "Storage Fundamentals"
subtopic: "Storage hierarchy, IOPS vs throughput vs latency, HDD vs SSD, block/file/object storage, tiering, write-ahead log"
prerequisites: ["../01-system-design-basics/01-fundamentals.md"]
difficulty: "beginner"
tags: ["system-design", "storage", "iops", "ssd", "hdd", "object-storage", "wal", "tiered-storage"]
status: "unread"
---

# Storage Fundamentals

```mermaid
flowchart TB
    L["L1/L2/L3 cache (KB-MB, ~1-10 ns)"] --> R["RAM (GB-TB, ~100 ns)"]
    R --> N["NVMe SSD (TB, ~100 us)"]
    N --> S["SATA SSD (TB, ~200 us)"]
    S --> H["HDD (TB, 5-10 ms)"]
    H --> O["Object storage (unbounded, 10-100 ms)"]
```

## 1. The Problem & Intuition

A team ships a new app and rents cheap hard disk drives for the database to save money. On launch day 10,000 users update their profiles in the same second, and the app freezes. They blame the code, the network, and the database software for weeks. The real cause is mechanical: an HDD has a moving arm that can service only about 200 random operations per second (200 IOPS). The database needed 10,000. A modern NVMe SSD with no moving parts delivers 500,000 or more. Without a feel for the storage hardware, engineers debug the wrong layer.

The mental model is a kitchen. L1/L2/L3 cache is the cutting board in front of you: tiny and instant. RAM is the counter: gigabytes within arm's reach, but cleared at the end of the day (volatile). An SSD is the fridge across the room: terabytes that persist. An HDD is the pantry in the basement: cheaper per gram, slower to reach. Object storage like S3 is the grocery store: effectively unlimited, but you must drive there. Each step down is roughly 10x slower and roughly 10x cheaper per gigabyte, which is why real systems mix tiers instead of picking one.

## 2. First-Principles Mechanics

### Three metrics, three different bottlenecks

- **Latency**: time for one operation to complete (RAM ~100 ns, NVMe ~100 us, HDD 5-10 ms).
- **IOPS**: small random operations per second. Bound by seek time on an HDD and by controller parallelism on an SSD.
- **Throughput (bandwidth)**: bytes per second for large transfers. Bound by interface and media rate, and mostly sequential.

A database doing tiny random reads is IOPS-bound; a log writer or video streamer is throughput-bound. Confusing them leads to buying the wrong disk.

| Tier | Latency | IOPS (random) | Capacity | Persists across reboot? |
|---|---|---|---|---|
| RAM | 100 ns | 1,000,000+ | 8 GB to 12 TB | No (volatile) |
| NVMe SSD | 100 us | 500,000+ | 1 to 8 TB | Yes |
| SATA SSD | 200 us | ~100,000 | 1 to 4 TB | Yes |
| HDD | 5-10 ms | ~200 | 1 to 20 TB | Yes |
| Cloud object (S3) | 10-100 ms | ~3,500 writes/s per prefix (varies; check current limits) | Unbounded | Yes |

### Why an HDD is slow at random access

An HDD is a record player: a spinning platter and a mechanical head. Reading a movie from start to finish is fast because the head stays put while the platter spins (sequential access). Reading 1,000 profiles scattered over the platter forces the head to swing about 1,000 times, each costing a seek plus rotational delay of roughly 5-10 ms. A single seek is cheap in absolute terms; thousands of them are catastrophic.

An SSD stores charge in flash cells and has no moving parts. Random reads cost about the same as sequential ones at small sizes, so 1,000 scattered reads take a fraction of a second, and many can be in flight at once on different flash channels.

SSDs have their own quirk, the **write cliff**. Flash cannot overwrite in place; it must erase a large block before rewriting it. If you write faster than the drive can garbage-collect and erase, latency collapses. Enterprise SSDs keep spare capacity (over-provisioning) and better controllers to soften this cliff.

### Block, file and object storage

| Type | Model | Examples | Best for | Limitation |
|---|---|---|---|---|
| Block | Raw addressable blocks; the OS builds a filesystem on top | Laptop disk, AWS EBS | Databases, OS volumes | Normally attached to one machine at a time |
| File | Hierarchical folders shared over a network (NFS/SMB) | AWS EFS, Google Filestore | Multiple servers reading the same files | Network and metadata overhead make it slower than block |
| Object | Flat namespace of immutable objects behind a URL/API | Amazon S3, Google Cloud Storage | Images, video, backups, write-once-read-many | No partial update: changing one byte of a 1 GB object means re-uploading the object |

Object storage is the layer system designs lean on most, so its working vocabulary matters. An **object** is data plus key-value metadata (content-type, custom tags) plus a key unique within a **bucket**; the bucket (globally unique name in S3) carries access policy and configuration. The API is HTTP: `PUT`, `GET`, `DELETE`, `HEAD` (metadata only) and `LIST` with prefix filtering; folders are an illusion built from `/` in keys. Compared with file storage (NFS/SMB) and block storage (iSCSI/FC), it has the highest latency (roughly 50-100 ms to first byte) and richest metadata, but effectively unlimited scale. S3 is designed for 11 nines of durability (data replicated across at least three Availability Zones) and about 99.99% availability. Typical fits: user-uploaded media, static assets behind a CDN, backups, data lakes (schema-on-read), append-style logs and ML datasets.

| S3 class | Use | Retrieval | Cost shape |
|---|---|---|---|
| Standard | Frequently accessed | Instant | Highest storage |
| Intelligent-Tiering | Unpredictable access | Instant | Auto-optimized |
| Standard-IA | Infrequent access | Instant | Lower storage, retrieval fee |
| Glacier | Archive | Minutes to hours | Very low |
| Glacier Deep Archive | Long-term archive | 12-48 hours | Lowest |

Four patterns recur in designs. **Pre-signed URLs:** the client asks the server for upload permission, the server returns a time-limited PUT URL scoped to one key and operation, the client uploads straight to the bucket, then tells the server it is done; the app server never carries the bytes. Browser uploads additionally need a CORS configuration. **CDN in front:** edge caches serve hot objects using `Cache-Control` expiry. **Event-driven processing:** an upload event triggers a worker or Lambda that generates thumbnails, transcodes video or extracts metadata, storing each variant as its own object. **Reference pattern (claim check):** never put large blobs in a queue or database row; store the object and pass its key or URL. Name keys like `videos/transcoded/2024/01/user_456/abc123_720p.mp4` but be careful with sequential prefixes (timestamps) at the start. S3 now scales request rates per prefix automatically (thousands of requests per second per prefix), so this is far milder than it once was, yet a hash early in the key is still a cheap guard against hot partitions on S3 and especially on GCS-style or self-hosted stores that range-partition by key. Control access with bucket policies (public-read for static sites), IAM policies for services, and pre-signed URLs for clients.

Cost levers: lifecycle rules (for example Standard for days 0-30, Standard-IA to day 90, Glacier after that, delete at day 365), multipart upload for files over about 100 MB for reliability and parallelism, compression (gzip, zstd) before storing, and hash-based deduplication.

### Memory and storage systems at a glance

Add two tiers to the hierarchy: CPU registers (about 1 ns) at the top and tape (seconds) at the bottom for deep archive. In-memory databases sit in the RAM tier: Redis (rich data structures, optional persistence), Memcached (plain cache, no persistence) and VoltDB (in-memory relational). Distributed storage covers HDFS (batch processing), S3 (serverless, pay-per-use objects) and Ceph (block, file and object in one system). The database storage engine choice moves read and write performance dramatically: B-Tree engines (PostgreSQL, InnoDB) update in place and favor reads, LSM-Tree engines (Cassandra, RocksDB, LevelDB) append and compact in the background and favor writes; see [Databases](../03-database-foundations/01-databases.md).

### Durability on a single box and across boxes

A write is not durable when `write()` returns. The kernel holds it in the **page cache** and flushes later, so a power cut can lose it. Only `fsync` (or opening with `O_SYNC` or `O_DSYNC`) forces it to the device, and even then a drive with a volatile write cache can lie unless it has power-loss protection. Databases that manage their own buffer pool often use `O_DIRECT` to bypass the page cache and avoid caching the same page twice, at the cost of doing their own read-ahead.

Across disks, **RAID** trades capacity for survival. RAID 1 mirrors (50% usable, survives one failure), RAID 5 stripes with one parity block (survives one failure, slow small writes because of read-modify-write), RAID 6 uses two parities, and RAID 10 stripes over mirrors for fast random writes. At data-center scale the same idea becomes **erasure coding**: an `(k, m)` scheme splits an object into `k` data and `m` parity chunks placed on different failure domains and survives any `m` losses. A `(10, 4)` code stores 1.4x the raw bytes and tolerates four lost chunks, against 3x for triple replication, which is how object stores reach 11 nines at a lower cost. The price is higher read and repair cost, since rebuilding one chunk reads `k` others.

### Tiered storage

Match data temperature to hardware. **Hot** data (active sessions, home feed) lives in RAM or NVMe. **Warm** data (a two-week-old post) sits on cheaper SSD. **Cold** data (five-year-old chat logs, raw video) goes to HDD or object storage with archival classes. Caches and CDNs ([Caching layer](../../02-building-blocks/02-performance/01-caching-layer.md), [CDN](../../02-building-blocks/01-networking/05-cdn.md)) are the software that moves data between tiers.

### The write-ahead log trick

Databases update many scattered pages, which an HDD handles badly. The fix is the **write-ahead log (WAL)**: first append a single sequential record ("I am about to update these 10 pages") and `fsync` it, then acknowledge the commit. The scattered page updates happen later in the background. Sequential appends need no head movement, so even an HDD sustains high commit rates, and a crash is recoverable by replaying the log. The same idea (turn random writes into sequential ones) reappears in LSM trees and Kafka; see [Databases](../03-database-foundations/01-databases.md).

### Decision framework

1. Must it survive power loss? No: RAM. Yes: disk.
2. Millions of tiny updates (a database)? Block storage on SSD.
3. Huge, cheap, rarely modified blobs (10 GB videos)? Object storage.
4. Many servers need the same folder simultaneously? File storage (NFS).

## 3. Worked Numerical / Trace Example

### A. Why the profile-update launch froze

Workload: 10,000 random profile updates per second, one random IO each.

```text
HDD   : 200 IOPS per drive    -> 10,000 / 200     = 50 drives just to keep up
SATA  : 100,000 IOPS          -> 10,000 / 100,000 = 10% of one drive
NVMe  : 500,000 IOPS          -> 10,000 / 500,000 = 2% of one drive
```

On the single HDD the arrival rate is 50x its capacity, so queues grow without bound and latency goes from 5 ms to seconds. The CPU shows 10% utilization because it is idle, waiting on I/O. That is the classic **I/O-bound** signature: low CPU, high latency.

### B. 1,000 scattered reads

```text
HDD  : 1,000 x 10 ms  = 10 s        (serial seeks)
NVMe : 1,000 x 100 us = 0.1 s       (and far less with parallel queues)
RAM  : 1,000 x 100 ns = 0.1 ms
```

Spanning 10 s to 0.1 ms is a factor of 100,000, which is why a cache in front of the database is the cheapest speedup available.

### C. Sequential log ingest

A logging service writes 500 MB/s, purely appended. Assume a conservative 150 MB/s sequential write per HDD.

```text
500 MB/s / 150 MB/s = 3.3 -> 4 HDDs (plus 1-2 for replication/headroom)
```

Because the pattern is sequential, HDDs match the SSD throughput requirement at roughly a tenth of the price per terabyte. Daily volume: `500 MB/s x 86,400 s = 43.2 TB/day`, about 15.8 PB/year before compression, so retention policy and tiering matter more than the disk type.

### D. Cold photo archive sizing

Assume 1 billion photos at 2 MB average:

```text
1e9 x 2 MB = 2e9 MB = 2 PB raw
x 3 replicas (or ~1.5x with erasure coding) = 6 PB (or ~3 PB)
```

Photos older than a year are rarely opened, so they belong in an archival object class where retrieval takes minutes to hours and cost per GB is lowest.

## 4. Minimal Code / Config / Execution Pattern

A quick microbenchmark contrasting sequential append with random write plus `fsync`, to see storage behavior on your own machine:

```python
import os
import random
import time

PATH = "bench.bin"
BLOCK = 4096
N = 2000


def sequential_appends() -> float:
    start = time.perf_counter()
    with open(PATH, "wb") as f:
        for _ in range(N):
            f.write(os.urandom(BLOCK))
        f.flush()
        os.fsync(f.fileno())  # one fsync for the whole batch (group commit)
    return time.perf_counter() - start


def random_writes_fsync_each() -> float:
    start = time.perf_counter()
    with open(PATH, "r+b") as f:
        for _ in range(N):
            f.seek(random.randrange(N) * BLOCK)
            f.write(os.urandom(BLOCK))
            f.flush()
            os.fsync(f.fileno())  # durable per write: dominated by device latency
    return time.perf_counter() - start


if __name__ == "__main__":
    print(f"sequential, 1 fsync : {sequential_appends():.3f}s")
    print(f"random, fsync each  : {random_writes_fsync_each():.3f}s")
    os.remove(PATH)
```

Measuring real device behavior with `fio` (Linux):

```bash
# 4 KB random reads, queue depth 32: reports IOPS and latency percentiles
fio --name=randread --rw=randread --bs=4k --iodepth=32 --size=1G --runtime=30 --time_based --direct=1
# 1 MB sequential writes: reports MB/s throughput
fio --name=seqwrite --rw=write --bs=1m --size=2G --direct=1
```

Pre-signed upload with `boto3`, so the app server never touches the bytes:

```python
import boto3

s3 = boto3.client("s3")


def presign_upload(bucket: str, key: str, content_type: str, ttl: int = 900) -> str:
    return s3.generate_presigned_url(
        "put_object",
        Params={"Bucket": bucket, "Key": key, "ContentType": content_type},
        ExpiresIn=ttl,  # 15 minutes, scoped to this key and operation
    )
```

## 5. Failure Modes, Tradeoffs & Reality

| Failure Mode | Symptom | Root Cause | Fix |
|---|---|---|---|
| IOPS starvation on HDD | Low CPU, multi-second query latency | Random workload exceeds ~200 IOPS/drive | Move to SSD, add RAM cache, stripe across drives |
| SSD write cliff | Latency spikes under sustained writes | Garbage collection cannot keep up with erase-before-write | Over-provision, throttle writers, enterprise drives, TRIM |
| Wrong storage type | Cannot share a volume, or a 1 GB blob rewrite per small edit | Block attached to one host; objects are immutable | File storage for shared access; chunk large objects |
| Missing `fsync` | Committed data lost after power failure | Data only in OS page cache | `fsync` the WAL before ack; group-commit to amortize |
| Volatile-only state | Data gone after reboot | RAM-only store with no persistence | Snapshots plus append-only log, or replicate |
| Object-store hot prefix | Throttling (503 SlowDown) | Many requests to one key prefix | Spread keys, cache in front, use a CDN |

**What breaks first in practice:** random I/O on the database volume. Capacity is rarely the constraint; IOPS and `fsync` latency are. Always size by the harder of IOPS and throughput, and check burst credits on cloud volumes (a volume that benchmarks well for ten minutes and then drops to baseline is a standard outage story).

## 6. Interview Angles

**[Easy] Our logging service appends 500 MB/s. SSD or HDD?**
HDD. The access pattern is purely sequential, where HDDs deliver good throughput at about a tenth of the cost per TB. Size by throughput (about four drives at 150 MB/s), then plan retention and tiering to cold storage.
**Cross-questions to expect:** What if logs must be queried by field? (index into a search/columnar store.) What about durability? (replication across drives or nodes.)
**Trap:** Saying "SSD is always better." Cost and access pattern decide.

**[Medium] The database is slow, but CPU is at 10%. What is wrong?**
It is I/O-bound: the CPU waits on disk. Check IOPS and queue depth (`iostat -x`). Fixes in order of cost: add RAM so the working set is cached, move to SSD/NVMe, add an index so fewer pages are read, add read replicas.
**Cross-questions to expect:** How do you distinguish an IOPS limit from a throughput limit? How does a cloud volume's burst credit change the diagnosis?
**Trap:** Scaling out app servers, which only adds more waiting clients.

**[Medium] Design cold storage for 10 years of photos at the lowest cost.**
Object storage with lifecycle rules: hot recent photos on standard class behind a CDN, older ones transitioned to infrequent-access and then archival classes. Use erasure coding for durability, store thumbnails separately so browsing never touches the archive, and keep metadata in a database.
**Cross-questions to expect:** Retrieval latency of the archive tier? Legal deletion requirements?
**Trap:** Forgetting retrieval fees and minimum-storage-duration charges.

**[Hard] How does a database stay durable and fast on a spinning disk?**
Through the WAL: commits become one sequential append plus an `fsync`; random page writes are deferred and batched. Group commit amortizes the 1-10 ms `fsync` over many transactions. Recovery replays the log from the last checkpoint.
**Cross-questions to expect:** What is the durability/latency tradeoff of relaxed `fsync`? What if the disk lies about `fsync` (volatile write cache)?
**Trap:** Claiming the WAL makes writes free. It makes them sequential; the `fsync` still costs latency.

**[Medium] Users upload 500 MB videos. How do you design the upload path?**
Issue a pre-signed URL (or per-part URLs for multipart upload) so the client uploads straight to object storage; the server records the key on completion. An upload event triggers transcoding workers, which write variants back as separate objects, and a queue message carries only the key. Serve through a CDN.
**Cross-questions to expect:** How do you resume a failed upload? How do you stop users from uploading arbitrary content types? What CORS settings are needed?
**Trap:** Proxying the file through the application server or storing it in the database.

## 7. Takeaways & Connections

- Identify the binding metric first: latency, IOPS, or throughput.
- Each tier is about 10x slower and cheaper; use hot/warm/cold tiering and let caches move data between tiers.
- HDD is for sequential and cold data; SSD for random and hot data; object storage for write-once blobs.
- The WAL converts random writes to sequential ones, the core trick behind durable databases.
- Next: [Networking](02-networking.md), [Databases](../03-database-foundations/01-databases.md), [Caching layer](../../02-building-blocks/02-performance/01-caching-layer.md), [Database internals](../../03-scaling/02-database-internals.md), [Numbers to know](../../08-reference/numbers-to-know.md).
- Applied in: [Pastebin](../../05-hld-problems/01-easy/pastebin.md), [Instagram](../../05-hld-problems/02-medium/instagram.md), [YouTube](../../05-hld-problems/02-medium/youtube.md), [Dropbox sync](../../05-hld-problems/03-hard/dropbox-sync.md), [GitHub code hosting](../../05-hld-problems/03-hard/github-code-repo.md), [Google Drive](../../05-hld-problems/03-hard/google-drive.md).
