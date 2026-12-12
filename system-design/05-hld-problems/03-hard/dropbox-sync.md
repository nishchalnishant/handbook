---
module: "System Design / HLD Problems"
topic: "Dropbox File Sync"
subtopic: "Content-defined chunking (Rabin fingerprinting), SHA-256 block deduplication, optimistic versioning, and metadata/blob split"
prerequisites: ["../../01-foundations/02-hardware-and-networking/01-storage-fundamentals.md", "../../01-foundations/05-advanced-distributed-theory/01-consistency-and-conflicts.md"]
difficulty: "hard"
tags: ["hld", "dropbox", "file-sync", "delta-sync", "rabin-fingerprinting", "deduplication", "conflict-resolution"]
status: "unread"
---

# Design Dropbox File Sync

```mermaid
flowchart LR
    D1["Device 1 (FS Watcher + SQLite + CDC Chunker)"] -->|"1. Missing block check & upload"| BAPI["Block Service"]
    BAPI <-->|"SHA-256 existence cache"| REDIS["Redis (Block Hash Index)"]
    BAPI -->|"store unique chunks"| S3[("S3 Content-Addressed Blocks")]
    D1 -->|"2. Commit parent_version + block_ids"| MAPI["Metadata Service"]
    MAPI -->|"optimistic CAS"| PG[("PostgreSQL (File Tree & Versions)")]
    MAPI -->|"publish sync event"| K["Kafka (sync-events)"]
    K --> NOTIF["Notification Service (Long-Poll / SSE)"]
    NOTIF -->|"3. Wake up"| D2["Device 2 (Pull /files/delta -> S3)"]
```

## 1. The Problem & Intuition

Asked at Dropbox, Box, Google, and Apple. This lesson is the client-side sync engine: chunking, delta transfer, offline queues, and conflict copies. Its sibling [Google Drive](google-drive.md) covers the server-side concerns Dropbox treats lightly here (inherited permissions, link sharing, real-time co-editing), and the blob tier underneath both is described in [Object Storage](object-storage.md). Starting from the storage model in [Storage Fundamentals](../../01-foundations/02-hardware-and-networking/01-storage-fundamentals.md), a cloud file-sync client watches local directories, uploads only changed file segments, propagates updates to every linked device within seconds, works offline, and preserves concurrent edits without corrupting arbitrary binary formats.

**Clarifying scope and functional requirements:** bi-directional multi-device sync, delta sync (upload only modified bytes), conflict preservation for concurrent offline edits, offline local queue with automatic reconnect replay, shared folders (read/write ACLs), and 30-day version history.

**Non-functional requirements:**

- Scale: 500M users (50M DAU), 1B–10B files, 10M file uploads/day (~115/s avg, 1,150/s peak) and up to 1M sync/check operations/s.
- Latency: file edits visible on peer devices within 5 seconds.
- Bandwidth efficiency: a 1 KB edit inside a 1 GB file uploads only the modified chunk(s), not 1 GB.
- Availability: 99.99% uptime; local offline reads and queued edits never block.
- Storage: 1B files x 1 MB avg = ~1 PB raw (~600 TB unique after 40% dedup; ~3 PB at 10B scale).

**Why the naive design breaks.** Re-uploading full files on every save wastes gigabytes on large documents and videos. Fixed-size 4 MB block chunking collapses on a 1-byte insertion at offset 0: every subsequent block boundary shifts, changing every SHA-256 hash and destroying deduplication. Auto-merging divergent `.docx` or `.psd` edits risks silent binary corruption, while mixing 1.15 GB/s block streams with small transactional metadata queries saturates the metadata database's I/O subsystem.

## 2. First-Principles Mechanics

### Delta sync via Content-Defined Chunking (Rabin fingerprinting)

Fixed-size chunking fails the **boundary-shift problem**: insert 100 bytes near the start of a 1 GB video and all 250 downstream 4 MB chunks shift by 100 bytes, producing 250 brand-new hashes.

**Content-Defined Chunking (CDC)** sets boundaries from local file bytes instead of byte offsets:

1. Slide a 64-byte window across the file and compute a cheap rolling Rabin fingerprint at each byte.
2. Emit a chunk boundary whenever `(rolling_hash & mask) == 0` (e.g., lowest 13 bits zero for ~8 KB avg, or 22 bits for ~4 MB avg), bounded by `min_size` and `max_size` so chunks stay indexable.
3. Inserting 100 bytes in the middle mutates only the 1–2 surrounding chunks; every downstream boundary re-synchronizes automatically and keeps its identical SHA-256 hash.

The tradeoff is CPU cost to roll the hash across bytes and variable-sized chunks, where average chunk size tunes **dedup granularity vs metadata row count** (tiny chunks explode the `file_blocks` table; huge chunks waste delta bandwidth).

### Content-addressed storage and the GC hazard

Keying S3 objects by content hash (`/blocks/{sha256[0:2]}/{sha256[2:4]}/{sha256}`) unifies three capabilities in one mechanism:

- **Global deduplication:** 500M copies of an installer or shared meme converge to a single S3 object (30–50% storage savings).
- **Cryptographic integrity:** the object key *is* the checksum; silent bit-rot or transfer corruption fails hash verification immediately.
- **Zero-copy folder clones & snapshots:** copying a directory or restoring a 30-day version only inserts metadata pointers to existing block hashes.

The sharp operational edge is **garbage collection**: because blocks are shared across users and historical versions, deleting a file cannot delete its S3 blocks immediately. A weekly mark-and-sweep GC (or atomic reference counter) must scan live file versions before reaping unreferenced blocks—getting this wrong either leaks petabytes forever or causes catastrophic data loss. (Note also that cross-tenant client-side dedup creates a minor existence side channel if an attacker probes whether a known hash uploads instantly; high-security tiers scope dedup per tenant or verify possession challenges.)

### Optimistic concurrency and why "preserve both" beats auto-merge

Because Dropbox is file-format-agnostic, it detects conflicts atomically with optimistic concurrency control (`parent_version`) and **refuses to auto-merge**:

```sql
UPDATE files
SET version = version + 1, block_ids = :new_blocks, updated_at = NOW()
WHERE file_id = :file_id AND version = :parent_version
RETURNING version;
```

If two offline devices edit `report.docx` from `version = 4`, the first commit bumps `version` to `5`; the second sees `0 rows updated`, detects a conflict, and saves its payload as `report (Alice's conflicted copy 2026-06-29).docx`. By contrast, Google Docs auto-merges via Operational Transformation (OT) or CRDTs because it restricts the data model to structured text/document operations—paying format rigidity for deterministic collaborative merge (the design Drive adds on top of file sync is in [Google Drive](google-drive.md)).

### Separating block streams from metadata and sync cursors

Keep the 1.15 GB/s write-once/read-many block plane in S3 completely separate from the sharded PostgreSQL metadata plane (file tree, ACLs, versions) and Redis block-existence Bloom/hash cache. Each device tracks a monotonic `sync_cursor` (stored in Cassandra/metadata DB); on commit, Kafka `sync-events` (partitioned by `user_id`) wakes connected peer devices via long-poll or SSE so they fetch `/files/delta?cursor=...` and download only missing blocks. Renames and moves are pure metadata operations: the file keeps its block list and only its path changes, which is why moving a 50 GB folder is instant and why the client must recognize a delete-plus-create with identical hashes as a move rather than a re-upload. Offline edits queue in a local SQLite database and replay sequentially once connectivity returns.

## 3. Worked Numerical / Trace Example

```text
Scale baseline:    500M users (50M DAU), 1B files x 1 MB avg = ~1 PB raw (~3 PB RF=3)
Dedup savings:     40% duplicate blocks -> ~600 TB unique S3 blocks (~20 GB SHA-256 index in RAM)
Upload ingest:     10M uploads/day = ~115/s avg, 1,150/s peak -> 1.15 GB/s raw peak
Delta sync win:    Re-uploading only changed ~4 MB chunks cuts peak ingest ~60% -> ~460 MB/s
Metadata sizing:   1B files x 500 B + 2B chunk refs x 60 B = ~620 GB -> 10 PostgreSQL shards (~62 GB each)
Sync fan-out:      50M DAU x 5 edits/day = 2,900 events/s x 2 devices = ~5,800 notifications/s
Cost impact:       Saving 400 TB on S3 Standard (~USD 23/TB/mo) saves ~USD 9.2K/month
```

**Step-by-step delta sync & conflict trace:**

1. Alice edits 100 bytes inside a 1 GB video (`version = 4`) on Laptop A. `FSEvents` fires; after a 200 ms debounce, the client runs Rabin CDC, producing 250 chunk hashes where only chunks `112` and `113` changed.
2. Laptop A sends `need_blocks = [sha_0..sha_249]` to the Block Service; Redis confirms 248 already exist and returns `missing_blocks = [sha_112, sha_113]`.
3. Laptop A uploads those 2 chunks to S3, then calls `POST /api/v1/files/commit` with `parent_version = 4`. PostgreSQL executes `UPDATE ... WHERE version = 4` -> succeeds (`version = 5`) and emits an event to Kafka `sync-events`.
4. Within 5 seconds, Notification Service pings Laptop B (which calls `GET /files/delta?cursor=880`), downloads only `sha_112` and `sha_113`, and reassembles the 1 GB file locally. If Tablet C had simultaneously edited the file offline with `parent_version = 4`, its commit updates `0` rows and writes `"video (Alice's conflicted copy).mp4"` so zero work is lost.

## 4. Minimal Code / Schema / Execution Pattern

```http
POST /api/v1/files/upload-block
Body: { "block_id": "<sha256>", "data": "<base64>" }
Response 200: { "block_id": "<sha256>", "status": "stored" }

POST /api/v1/files/commit
Body: {
  "path": "/photos/vacation.jpg",
  "block_ids": ["sha256_a", "sha256_b", "sha256_c"],
  "size": 5242880,
  "parent_version": 4
}
Response 200: { "file_id": "f123", "version": 5, "conflict": false }

GET /api/v1/files/delta?cursor=<device_cursor>
Response 200: { "changes": [{ "path": "/photos/vacation.jpg", "type": "update", "version": 5 }], "cursor": "<next>" }
```

```python
import hashlib
from dataclasses import dataclass, field


def cdc_chunk_bytes(data: bytes, window: int = 16, mask: int = 0x3FF, min_size: int = 1024, max_size: int = 8192) -> list[bytes]:
    """Toy Rabin-style rolling hash chunker demonstrating insertion-resilient boundaries."""
    if len(data) <= min_size:
        return [data] if data else []
    chunks: list[bytes] = []
    start = 0
    rolling = 0
    base = 257
    mod = (1 << 31) - 1
    pow_base = pow(base, window - 1, mod)

    for i, byte_val in enumerate(data):
        if i >= start + window:
            out_byte = data[i - window]
            rolling = (rolling - out_byte * pow_base) % mod
        rolling = (rolling * base + byte_val) % mod
        size = i - start + 1
        if size >= min_size and ((rolling & mask) == 0 or size >= max_size):
            chunks.append(data[start : i + 1])
            start = i + 1
            rolling = 0
    if start < len(data):
        chunks.append(data[start:])
    return chunks


@dataclass
class FileRecord:
    version: int
    block_hashes: list[str] = field(default_factory=list)


def commit_with_cas(store: dict[str, FileRecord], path: str, parent_version: int, new_blocks: list[str]) -> tuple[str, int, bool]:
    """Optimistic CAS commit; preserves concurrent edits as a conflicted copy."""
    current = store.get(path)
    if current is None:
        store[path] = FileRecord(version=1, block_hashes=new_blocks)
        return path, 1, False
    if current.version != parent_version:
        conflict_path = f"{path}.conflicted-copy"
        store[conflict_path] = FileRecord(version=1, block_hashes=new_blocks)
        return conflict_path, 1, True
    current.version += 1
    current.block_hashes = new_blocks
    return path, current.version, False


def sha256_hex(chunk: bytes) -> str:
    return hashlib.sha256(chunk).hexdigest()
```

## 5. Failure Modes, Tradeoffs & Production Reality

| Failure Mode | Symptom | Root Cause | Fix |
|---|---|---|---|
| Boundary-shift dedup loss | 100-byte edit re-uploads entire 1 GB file | Fixed-size 4 MB chunking shifts all offsets | Use Rabin-fingerprint Content-Defined Chunking (CDC) |
| Silent lost update | Offline edit from tablet overwrites laptop's work | Last-write-wins without atomic `parent_version` CAS | `UPDATE ... WHERE version = parent_version` + conflicted copy |
| Shared-block data loss | Restoring an old file fails with S3 404 | Naive delete removed SHA-256 block shared by another user | Mark-and-sweep GC over all live versions & shared ACLs |
| Metadata DB starvation | Folder listings time out during peak upload hours | Routing raw block bytes through metadata servers | Isolate S3/Block Service from PostgreSQL metadata tier |
| Sync loop / echo storm | Client re-uploads files it just downloaded | FS watcher treats sync-applied writes as user edits | Tag local sync writes or pause watcher per file during apply |
| Large shared-folder fan-out | Editing 1 file triggers 10K client downloads at once | Shared team folder broadcasts eagerly to all members | Debounce bursts + serve delta metadata pull on reconnect |
| Cross-tenant dedup leak | Probing instant uploads reveals file existence | Global client-side hash check skips upload immediately | Enforce proof-of-ownership challenge or per-tenant dedup scope |

**What breaks first in practice:** local filesystem sync loops/race conditions (e.g., Word/Excel atomic save-via-temp-rename storms thrashing the watcher) and shared-folder notification fan-outs—plus premature garbage collection if block reference sweeps race with in-flight uploads.

## 6. Interview Angles

**[Easy] What is content-addressed storage, how does dedup work, and what happens on offline conflict?**
Content-addressed storage names each block by the SHA-256 hash of its bytes, so identical chunks across versions or users map to one immutable S3 object automatically. When two offline devices edit the same file from the same `parent_version`, the second commit fails optimistic concurrency and is saved alongside the original as a `"conflicted copy"` rather than silently overwriting data.
**Cross-questions to expect:** Why not overwrite with last-write-wins? How does a client detect local file edits quickly?
**Trap:** Deleting an S3 block immediately when one user deletes their copy of a shared file.

**[Medium] Compare fixed-size chunking vs Content-Defined Chunking, and walk through reconnect sync via `sync_cursor`.**
Fixed-size chunking breaks on any byte insertion because every subsequent offset shifts, invalidating all downstream hashes. Rabin CDC determines boundaries from content via a rolling hash, isolating edits to 1–2 chunks. On reconnect after a week offline, the client uploads queued local edits from its SQLite log (detecting conflicts via `parent_version`) and calls `GET /files/delta?cursor=<last_cursor>` to pull only changed metadata events and missing blocks.
**Cross-questions to expect:** Why separate the metadata DB from the block store? How does the chunk-size knob trade off metadata vs bandwidth?
**Trap:** Returning full file contents in `/files/delta` instead of metadata deltas pointing to content-addressed blocks.

**[Hard] Design Rabin CDC for 10 PB across 500M users, support folder recovery, and contrast Dropbox conflicts with Google Docs OT/CRDT.**
Slide a 64-byte Rabin window and cut when `(hash & mask) == 0` within `[min_chunk, max_chunk]`; hash chunks with SHA-256 against a ~20 GB sharded Redis/Bloom block index before S3 `HEAD`/`PUT`. Protect shared blocks via mark-and-sweep GC with a grace window (preventing races with uncommitted uploads), and support instant whole-folder undelete because every historical state is just an immutable `FileVersion` metadata snapshot pointing to retained blocks (restoring takes O(metadata rows), zero bytes moved). Unlike Dropbox—which preserves conflicted copies because arbitrary binary formats cannot safely auto-merge—Google Docs constrains edits to structured text operations so OT/CRDT can merge concurrent edits deterministically.
**Cross-questions to expect:** How do you prevent a weekly GC from deleting a block currently being uploaded by an active session? How does client-side encryption break global cross-user dedup?
**Trap:** Proposing OT/CRDT auto-merge for arbitrary binary files like `.zip`, `.mp4`, or `.docx`.

## 7. Takeaways & Connections

- Content-defined chunking (Rabin rolling hash) beats fixed chunking by isolating insertions/deletions to 1–2 chunks without shifting downstream boundaries.
- Content-addressed S3 blocks (`SHA-256`) deliver global dedup, checksum integrity, and O(1) metadata-only copies/restores—at the cost of careful mark-and-sweep garbage collection.
- Use optimistic `parent_version` CAS and preserve conflicted copies for format-agnostic files; reserve OT/CRDT for constrained collaborative editors.
- Isolate bulk S3 block traffic completely from ACID PostgreSQL metadata shards.

Related: [Storage Fundamentals](../../01-foundations/02-hardware-and-networking/01-storage-fundamentals.md), [Consistency & Conflicts](../../01-foundations/05-advanced-distributed-theory/01-consistency-and-conflicts.md), [Message Brokers](../../02-building-blocks/04-coordination/01-message-brokers.md), [Distributed Message Queue](distributed-message-queue.md), [Object Storage](object-storage.md), [WebSockets & SSE](../../02-building-blocks/01-networking/06-websockets-sse.md), [Sharding](../../02-building-blocks/03-data-partitioning/01-sharding.md), [Google Drive](google-drive.md), [GitHub Code Repo](github-code-repo.md). Frameworks: [HLD Template](../../07-interview-templates/01-frameworks/01-hld-template.md), [Capacity Estimation](../../07-interview-templates/02-cheat-sheets/02-capacity-estimation.md), [Trade-offs Cheat Sheet](../../07-interview-templates/02-cheat-sheets/01-trade-offs-cheat-sheet.md).
