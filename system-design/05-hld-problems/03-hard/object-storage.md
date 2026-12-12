---
module: "System Design / HLD Problems"
topic: "Design an Object Storage Service (S3)"
subtopic: "Metadata vs data plane, erasure coding, durability nines, multipart upload, consistency"
prerequisites: ["../../02-building-blocks/03-data-partitioning/02-replication.md", "../../02-building-blocks/03-data-partitioning/03-consistent-hashing.md"]
difficulty: "advanced"
tags: ["hld", "object-storage", "s3", "erasure-coding", "durability", "multipart-upload", "metadata", "consistency"]
status: "unread"
---

# Design an Object Storage Service (S3)

```mermaid
flowchart LR
    CL["Client (PUT / GET / multipart)"] --> FE["API front end (auth, routing)"]
    FE --> MD["Metadata service (bucket, key, version, chunk map)"]
    FE --> PL["Placement service"]
    PL --> DN1["Data node group A"]
    PL --> DN2["Data node group B"]
    FE --> DN1
    FE --> DN2
    MD --> MS["Sharded metadata store (LSM / Paxos-replicated)"]
    DN1 --> DISK["Disks (HDD, erasure-coded shards)"]
    BG["Background: repair, scrub, rebalance, GC"] --> DN1
    BG --> MD
    LC["Lifecycle + replication workers"] --> MD
```

## 1. The Problem & Intuition

The [Dropbox sync](dropbox-sync.md) and [Google Drive](google-drive.md) designs assume a place to put the bytes. This lesson designs that place: a service storing trillions of immutable objects from 1 KB to 5 TB, durable enough that you never lose one in a decade, cheap enough to compete on cents per GB-month, and available to millions of concurrent clients. A filesystem fails here because directory trees and POSIX semantics cannot scale to a trillion entries; object storage drops hierarchy (a flat `bucket/key` namespace with prefix listing) and drops in-place edits (objects are replaced whole). Those two simplifications are what make the scale possible.

**Requirements.** PUT, GET (with ranges), DELETE, LIST by prefix, versioning, multipart upload for large objects, lifecycle policies. Targets: 11 nines (99.999999999%) durability, 99.99% availability, strong read-after-write consistency, 100 PB stored, 1 trillion objects, 1M requests/s.

## 2. First-Principles Mechanics

### Metadata plane versus data plane

Two separable problems with different shapes. The **data plane** moves large byte streams and stores them on disks: bandwidth-bound, scales by adding nodes. The **metadata plane** maps `(bucket, key, version)` to the object's size, checksum, ACL and the list of chunk locations: small records (about 500 B), but trillions of them, with high request rates and requiring ordered prefix scans for LIST. Keep them independent so each scales on its own. Metadata lives in a sharded, replicated store (range-partitioned by `bucket + key` to support LIST; internally S3 uses a Paxos-style replicated store); data nodes know nothing about keys, only chunk ids.

Range partitioning by key creates hot partitions for sequential keys (timestamps as key prefix). Mitigations: split hot ranges automatically, and advise clients to randomize prefixes.

### Write path

1. Front end authenticates and authorizes, then asks placement for a set of nodes (spread across failure domains: rack, AZ).
2. The front end streams the body, splitting into chunks (for example 64 MB), computes checksums, and writes to the data nodes (replicas or erasure-coded shards).
3. After a write quorum acknowledges durably, the front end commits the metadata record (chunk map, checksum, version) in one transaction. Commit order matters: data first, metadata second. A crash between the two leaves orphan chunks that garbage collection removes; the reverse would leave a visible key pointing at nothing.
4. Return 200 only after the metadata commit, which gives read-after-write consistency: any later GET reads the same metadata store. S3 became strongly consistent for all operations in December 2020 using a consistent metadata layer with a witness/cache coherence mechanism.

### Replication versus erasure coding

Three-way replication stores 3 copies: overhead 3x (200% extra), tolerates 2 losses, and reads are simple. **Erasure coding (EC)** splits data into `k` data shards plus `m` parity shards (Reed-Solomon) such that any `k` of the `k+m` shards reconstruct the object. Storage overhead is `(k+m)/k`. With 8+4: 1.5x overhead, tolerates any 4 simultaneous losses. Half the space of replication and a better fault tolerance. Costs: reconstruction reads `k` shards (network and CPU), small objects waste space and IOPS when split (so pack small objects together or replicate them), and writes are encoded. Practical systems: hot or small data replicated, cold or large data erasure coded; spread shards across AZs (for 8+4 across 3 AZs, 4 shards per AZ means an AZ loss costs 4 shards, which is exactly the tolerance, leaving no margin; many designs use wider schemes such as 10+6 or 12+4 with LRC local parity).

### Durability nines

Durability is probability of not losing an object in a year. It depends on failure rate and repair speed. Model: with annual disk failure rate 2% and repair time 6 hours, replication factor 3 loses data if two more copies fail during the repair window of the first. Probability a given disk fails in a 6-hour window: `0.02 x 6/8760 = 1.4e-5`. For 3x: need the other two to fail within the window: `(1.4e-5)^2 = 2e-10` per first failure, times 2% annual, about `4e-12` per object per year, roughly 11 nines, assuming independent failures and fast repair. Real durability is bounded by correlated failures (a bad firmware batch, rack power), which is why placement spreads across fault domains and why repair speed is the real lever: faster rebuild shrinks the window quadratically. Continuous scrubbing (reading and checksumming data every few weeks) catches silent corruption (bit rot) before a second failure.

### Multipart upload

For objects over 100 MB, the client initiates an upload (`uploadId`), uploads parts 1 to 10,000 in parallel (5 MB to 5 GB each), each retried independently with its own checksum, then calls complete with the list of part numbers and ETags. The service assembles a manifest in metadata without copying bytes: the object is a chunk map pointing at the part data. This gives parallel throughput, resumability, and bounded retry cost. Abort or expiry deletes parts; a lifecycle rule must clean incomplete uploads, which otherwise cost money invisibly.

### Reads, listing and other features

GET with `Range` header fetches specific byte ranges; with EC the front end reads the needed shards only. LIST uses the ordered metadata store: `prefix`, `delimiter` for simulated folders, continuation tokens. Versioning stores each PUT as a new version id with delete markers. Lifecycle workers scan metadata to transition tiers or expire. Cross-region replication consumes a change log from metadata.

### Garbage collection and repair

Deletes mark metadata immediately and background GC reclaims chunks later (a mark-and-sweep against metadata to avoid deleting live data). A repair service detects dead disks or missing shards, reads survivors, reconstructs and writes to new nodes under rate limits so it doesn't starve foreground traffic.

## 3. Worked Numerical / Trace Example

**Capacity.** 100 PB logical data. Replication x3: 300 PB raw. EC 8+4: 150 PB raw. Savings 150 PB. At 18 TB disks, 150 PB needs 8,333 disks versus 16,667 for replication. At \$15/TB raw cost, saving 150 PB is \$2.25M in disks alone, ignoring power and racks.

**Metadata.** 1 trillion objects x 500 B = 500 TB of metadata. Average object size is 100 PB / 1T = 100 KB, so metadata is 500 TB against 100 PB of data, about 0.5%. Sharded into 5,000 partitions of 100 GB each, replicated 3x, 15,000 partition replicas. Request rate 1M/s over 5,000 partitions is 200 req/s per partition on average; hot partitions need splitting.

**Throughput.** A 1 GB upload as 100 MB parts, 10 in parallel on 10 Gbps: about 1 s transfer plus overhead versus 8 s single stream at 1 Gbps per connection.

**EC trace.** PUT 64 MB chunk with 8+4: split into 8 data shards of 8 MB, compute 4 parity shards of 8 MB, write 12 shards to 12 nodes in 3 AZs (4 per AZ), total 96 MB written, 1.5x. GET reads any 8 shards (the 8 fastest respond; the slowest of 12 is ignored, which cuts tail latency). If a node dies, repair reads 8 shards (64 MB), reconstructs the 8 MB lost shard and writes it: repair traffic is 8x the lost data, versus 1x for replication, a real cost of EC.

**Durability check for 8+4.** Data lost only if 5 of 12 shards fail within a repair window. Probability a shard disk fails in 6 h is 1.4e-5; probability of 4 more failures among the other 11 in window about `C(11,4) x (1.4e-5)^4 = 330 x 3.8e-20 = 1.3e-17`, far below replication's `2e-10` figure; EC is more durable at lower cost, assuming independent failures.

## 4. Minimal Code / Config / Execution Pattern

```python
import hashlib
from math import comb

def ec_overhead(k, m):
    return (k + m) / k

def p_loss_replication(r, p_window):
    """P(all other r-1 copies fail inside one repair window), per first failure."""
    return p_window ** (r - 1)

def p_loss_ec(k, m, p_window):
    n = k + m
    return sum(comb(n - 1, j) * p_window ** j * (1 - p_window) ** (n - 1 - j)
               for j in range(m, n))

def multipart_etag(part_md5_hex_list):
    """S3-style multipart ETag: md5 of concatenated binary part md5s, plus -N."""
    h = hashlib.md5()
    for hx in part_md5_hex_list:
        h.update(bytes.fromhex(hx))
    return f"{h.hexdigest()}-{len(part_md5_hex_list)}"

p = 0.02 * 6 / 8760
print(ec_overhead(8, 4), p_loss_replication(3, p), p_loss_ec(8, 4, p))
```

```sql
CREATE TABLE object_meta (
  bucket     TEXT NOT NULL,
  obj_key    TEXT NOT NULL,
  version_id BIGINT NOT NULL,
  size_bytes BIGINT NOT NULL,
  etag       TEXT NOT NULL,
  chunk_map  JSONB NOT NULL,   -- [{chunk_id, shards:[node:disk,...]}]
  is_delete_marker BOOLEAN NOT NULL DEFAULT FALSE,
  PRIMARY KEY (bucket, obj_key, version_id DESC)
);
```

## 5. Failure Modes, Tradeoffs & Reality

| Failure Mode | Symptom | Root Cause | Fix |
|---|---|---|---|
| Orphan chunks | Storage grows with no objects | Crash after data write, before metadata commit | Mark-and-sweep GC with grace period |
| Bit rot | Checksum mismatch on read | Silent disk corruption | End-to-end checksums, background scrub, repair from other shards |
| Correlated failure | Multiple shards lost together | Same rack, firmware, power | Spread across rack/AZ; heterogeneous hardware batches |
| Repair storm | Foreground latency spikes after node loss | Rebuild traffic competes | Rate-limit, prioritize degraded objects, pace by risk |
| Hot metadata partition | 503 SlowDown on a prefix | Sequential keys | Auto-split ranges, hashed key prefixes |
| Small-object overhead | EC wastes space/IOPS | Many tiny shards | Replicate or pack small objects into blobs |
| Incomplete multipart uploads | Hidden cost | Clients abandon uploads | Lifecycle rule to abort after N days |
| Listing inconsistency | Missing keys in LIST | Eventual index | Strongly consistent metadata, ordered scan |

What breaks first at scale is metadata: data nodes scale linearly with disks, but trillions of keys with strict consistency and ordered listing are the hard distributed-systems part.

## 6. Interview Angles

**[Easy] Why is object storage different from a file system?**
Flat namespace, immutable objects, HTTP API. Dropping hierarchy and in-place updates removes the need for directory locking and block-level consistency, so metadata shards by key and data nodes store opaque chunks. Cross-questions to expect: how folders appear in the console. Trap: designing inodes and directories.

**[Medium] Compare 3x replication to 8+4 erasure coding.**
Overhead 3x versus 1.5x; EC tolerates 4 failures versus 2. Costs: reconstruction reads 8 shards, CPU for encoding, poor fit for tiny objects, and repair traffic 8x the lost data. So use replication for hot and small objects, EC for large and cold, and spread shards across fault domains. Cross-questions to expect: LRC, geo-distributed EC, tail-latency trick of reading extra shards. Trap: ignoring repair bandwidth.

**[Hard] How do you get 11 nines of durability and explain what the number means?**
It is a modeled annual probability of losing an object. Levers: redundancy (EC with enough parity), independent failure domains, fast automated repair (loss needs overlapping failures within the repair window, so halving repair time lowers risk more than linearly), end-to-end checksums with scrubbing, and protection against human error (versioning, delete protection, MFA delete). The model assumes independent failures, so say what breaks that: correlated hardware batches, software bugs that delete data, operator errors. Cross-questions to expect: availability vs durability. Trap: claiming nines come from replication alone.

## 7. Takeaways & Connections

- Split metadata (small, ordered, consistent) from data (large, bulk, erasure coded).
- Write data first, commit metadata second; GC the orphans.
- EC cuts overhead from 3x to 1.5x at the price of repair bandwidth and small-object handling.
- Durability is driven by repair speed and failure-domain placement.

Related: [replication](../../02-building-blocks/03-data-partitioning/02-replication.md), [consistent hashing](../../02-building-blocks/03-data-partitioning/03-consistent-hashing.md), [Dropbox sync](dropbox-sync.md), [Google Drive](google-drive.md), [CDN design](cdn-design.md), [distributed message queue](distributed-message-queue.md).
