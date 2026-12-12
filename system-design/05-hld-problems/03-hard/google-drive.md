---
module: "System Design / HLD Problems"
topic: "Design Google Drive"
subtopic: "Resumable chunked upload, content-addressed dedup, OT collaboration, inherited permissions with cached resolution"
prerequisites: ["dropbox-sync.md", "../01-easy/pastebin.md"]
difficulty: "advanced"
tags: ["hld", "google-drive", "file-storage", "collaboration", "ot", "crdt", "permissions", "dedup"]
status: "unread"
---

# Design Google Drive

Asked at Google, Microsoft, Dropbox, and Amazon. This lesson is the server-side view of a document platform: storage, permissions, collaborative editing, and search. The sibling [Dropbox Sync](dropbox-sync.md) is the same problem seen from the client: filesystem watchers, delta sync, and conflicted copies. Chunking and hashing appear in both, so this lesson only summarizes them and spends its depth on the pieces Drive adds: **permissions** and **real-time co-editing**.

```mermaid
flowchart TB
    U["Browser / Mobile"] --> GW["API Gateway + Auth"]
    GW --> FS["File Service"]
    GW --> CS["Collaboration Service (WebSocket + OT)"]
    GW --> SS["Search Service"]
    FS -->|"presigned URL"| BLOB["Blob Store (chunks by SHA-256)"]
    FS --> META["Metadata DB (tree, ACLs, versions)"]
    CS --> OPS["Op Log (Spanner)"]
    FS -->|"file-change-events"| K["Kafka"]
    K --> NS["Notification Service"]
    K --> SS
    SS --> ES["Elasticsearch"]
```

## 1. The Problem & Intuition

Users upload, organize, and share files up to 5 GB, edit Docs and Sheets together in real time, keep 30 days of version history, search by name and content, and work offline. Targets: 1B users with a 15 GB free quota (a 15 EB ceiling, not actual usage), 10 MB uploads under 5 s, document open under 2 s, 99.99% availability, 11-nines durability through geo-redundant storage, and 100 simultaneous editors on a popular doc.

Three naive choices break:

1. **Single-request upload through the app tier.** A 5 GB upload on a mobile link dies on any hiccup and restarts from zero. It also ties up app servers with payload bytes.
2. **Last-write-wins for documents.** If Alice inserts at position 10 while Bob deletes at position 10, one edit overwrites the other and data is lost.
3. **Walk the folder tree for every permission check.** Permissions inherit from folders, so "can Alice open this file" becomes a recursive lookup through N ancestors and group memberships on every open.

The design splits into three planes: a dumb, durable, content-addressed blob plane; a relational metadata plane that owns the tree, versions, and ACLs; and a collaboration plane that ships intent-preserving operations instead of whole documents.

## 2. First-Principles Mechanics

### Entities

| Entity | Key fields |
|---|---|
| `File` | file_id, owner_id, name, mime_type, size, parent_folder_id, created_at, modified_at |
| `FileVersion` | file_id, version, chunk_ids[] (manifest), sha256 |
| `Permission` | file_id, principal_type (user, group, domain, anyone, link), principal_id, role |
| `DocumentRevision` | doc_id, revision_id, ops[] (OT operations for Docs/Sheets) |

### Resumable chunked upload

Resumability works because the **client-supplied byte offset is the progress state**. The client initiates an upload and receives an `upload_id`. It then PUTs chunks with `Content-Range`. After a failure it asks the server how many bytes were received and continues from there. Re-sending a received chunk is a harmless no-op, so the server holds no fragile session. Chunk size is a tradeoff: too small multiplies request and metadata overhead, too large wastes re-upload on failure (5 MB is typical). Large payloads go directly to the blob store via presigned URLs, and the final "compose chunks into one object" step must be atomic, so a reader never sees a half-assembled file.

Every chunk is hashed with SHA-256. If a chunk with that hash already exists, the upload skips it, which gives global deduplication across users. A file version is just a manifest (ordered list of chunk hashes), so a new version stores only new chunks, and 30-day history costs far less than N full copies. Dropbox's sync-specific use of the same idea is covered in [Dropbox Sync](dropbox-sync.md).

### Real-time collaboration with OT

Shipping whole-document edits loses data, so clients ship **operations**: `insert(pos, text)` or `delete(pos, count)`. The server assigns a global sequence number and transforms each incoming op against the ops it did not know about, so both users' intent survives. The correctness bar is **convergence**: the same ops applied in different orders on different replicas must yield the same document. Clients apply their own edits locally and immediately (optimistic), buffer them, and re-transform against server ops as those arrive.

OT needs a central sequencer and is notoriously hard to get right for every op pair. CRDTs avoid the central sequencer by giving every character a unique, ordered identifier, at the cost of per-character metadata and tombstones.

### Permissions: inherit on write, cache on read

Sharing a folder is a single row. Descendants inherit it, so a share is one write rather than a rewrite of every child. The cost lands on the read path: an effective-role check walks ancestors and group memberships. The standard answer is to cache the resolved role per (user, file) in Redis with a short TTL, which moves the hard problem to **invalidation**. Changing a permission high in the tree must invalidate cached descendants. A missed invalidation is a security bug (someone keeps access after removal), not a stale read. "Anyone with the link" is modeled as just another principal type, with the share token stored as `sha256(token)` so a DB leak cannot reconstruct live links.

### Search, trash, and ACL-aware results

Content search flows from `file-change-events` on Kafka into an Elasticsearch index (see [Elasticsearch Internals](../../04-advanced-topics/03-internals/09-elasticsearch-internals.md)), and the index must carry each document's readable-by principals or filter results through the permission service afterwards, otherwise search becomes a side channel that leaks titles of files the caller cannot open. Deletes go to trash first (a metadata flag with a 30-day timer), and only the retention sweeper drops manifests, which is what lets chunk GC stay a background job. Offline mode, as in Dropbox, queues local edits, but for Docs the queue holds OT operations rather than file versions. For the blob tier beneath all of this see [Object Storage](object-storage.md).

| Concern | Naive | Chosen design | Tradeoff |
|---|---|---|---|
| Upload | One request via app | Resumable, offset-based, presigned direct-to-blob | More client logic |
| Storage | File blobs | Content-addressed chunks + manifests | Dedup and cheap versions, GC needed |
| Concurrent edit | Last-write-wins | OT (central) or CRDT | OT: sequencer; CRDT: metadata |
| ACL | Recursive check | Inherit on write, cache resolved role | Invalidation is a security boundary |
| Download | App streams bytes | 302 to presigned URL + CDN | Immutable versions cache well |
| Metadata vs blob | One store | Relational metadata, object-store blobs | Two systems, clean scaling |

## 3. Worked Numerical / Trace Example

Assumptions: 1B users, modeled average usage 1 GB per user (the 15 GB quota is a ceiling and most of it is unused), 500 KB average file, 50M uploads/day, 1B file accesses/day.

**Storage**

- Logical data: 1B x 1 GB = 1 EB. Files: 1 EB / 500 KB = 2 trillion files.
- With 3x replication, physical = 3 EB. With erasure coding at about 1.5x, about 1.5 EB, which is why cold data uses EC.
- Growth: 50M x 500 KB = 25 TB/day, about 9.1 PB/year (roughly 1% of the base per year).

**Upload throughput**

- 50M / 86,400 = about 579 uploads/s average. Peak at 5x = about 2,895/s.
- Average inbound: 579 x 500 KB = about 290 MB/s (equivalently 25 TB / 86,400 s). Peak: 2,895 x 500 KB = about 1.45 GB/s.

**Download and CDN**

- 1B / 86,400 = about 11,574 accesses/s x 500 KB = about 5.8 GB/s outbound.
- Files are immutable per version, so a 95% CDN hit rate leaves origin at 5.8 x 0.05 = about 290 MB/s, a 20x reduction.

**Metadata**

- 2T files x 1 KB = 2 PB. Sharded by `owner_id` so a user's tree stays on one shard: 2,000 shards x 1 TB each.
- ACLs: assume 10% of files are shared, with 5 entries each. That is 200B shared files x 5 = 1T rows x 200 B = 200 TB.

**Thumbnails**

- 30% of 50M uploads = 15M/day / 86,400 = about 174 jobs/s. At 2 jobs/s per worker (about 500 ms each), that is about 87 workers.

**Trace: resume a 5 GB upload.** The client sends 5 MB chunks. After chunk 2 (10,485,760 bytes) the network drops. On reconnect `GET /upload/{id}/status` returns `received_bytes: 10485760`. The client resumes at offset 10,485,760. Total retransmit is at most one in-flight chunk.

**Trace: OT.** Doc is at seq 6 (Bob's `delete(10,1)`). Alice, who only saw seq 4, sends `insert(10,"urgent")`. The server transforms it against ops 5 and 6. Because the delete is at position 10, not before it, the insert keeps position 10 (an insert before a deleted range would shift left by the deleted count). The server assigns seq 7 and broadcasts to all clients. Alice's client re-transforms its buffered local ops against the server's ordering.

## 4. Minimal Code / Config / Execution Pattern

```http
POST /api/v1/files/uploads
{ "name": "video.mp4", "parent_folder_id": "f123", "size": 5368709120 }
-> 201 { "upload_id": "u1", "chunk_size": 5242880 }

PUT /api/v1/files/uploads/u1
Content-Range: bytes 0-5242879/5368709120
-> 200 { "received_bytes": 5242880 }

GET /api/v1/files/uploads/u1/status
-> 200 { "received_bytes": 10485760 }

GET /api/v1/files/{file_id}/download
-> 302 Location: <presigned URL>

POST /api/v1/files/{file_id}/permissions
{ "email": "alice@example.com", "role": "editor" }
```

```sql
CREATE TABLE files (
  file_id          BIGINT PRIMARY KEY,
  owner_id         BIGINT NOT NULL,
  parent_folder_id BIGINT,
  name             TEXT NOT NULL,
  mime_type        TEXT,
  size             BIGINT,
  modified_at      TIMESTAMPTZ NOT NULL DEFAULT now()
);
CREATE INDEX idx_files_parent ON files (owner_id, parent_folder_id, name);

CREATE TABLE file_versions (
  file_id    BIGINT NOT NULL,
  version    INT NOT NULL,
  manifest   BYTEA[] NOT NULL,          -- ordered chunk hashes
  created_at TIMESTAMPTZ NOT NULL DEFAULT now(),
  PRIMARY KEY (file_id, version)
);

CREATE TABLE permissions (
  file_id        BIGINT NOT NULL,
  principal_type TEXT   NOT NULL,       -- user, group, domain, anyone, link
  principal_id   TEXT   NOT NULL,       -- link: sha256(token)
  role           TEXT   NOT NULL,       -- viewer, commenter, editor, owner
  can_share      BOOLEAN NOT NULL DEFAULT false,
  PRIMARY KEY (file_id, principal_type, principal_id)
);
CREATE INDEX idx_perm_principal ON permissions (principal_type, principal_id);
```

```python
ROLE_RANK = {"viewer": 1, "commenter": 2, "editor": 3, "owner": 4}

def effective_role(file_id, user, groups, parent_of, explicit):
    """Walk up the tree; the highest role found on the path wins.
    explicit(file_id) -> list of (principal, role)."""
    principals = {user, *groups}
    best, node = 0, file_id
    while node is not None:
        for principal, role in explicit(node):
            if principal in principals:
                best = max(best, ROLE_RANK[role])
        node = parent_of(node)
    return best

def transform_insert_against_delete(ins_pos, del_pos, del_count):
    """Shift an insert left only if it is after the deleted range."""
    if ins_pos > del_pos:
        return max(del_pos, ins_pos - del_count)
    return ins_pos

assert transform_insert_against_delete(10, 10, 1) == 10
assert transform_insert_against_delete(15, 10, 3) == 12
```

## 5. Failure Modes, Tradeoffs & Reality

| Failure Mode | Symptom | Root Cause | Fix |
|---|---|---|---|
| Stale permission after revoke | User still opens a file after removal | Cached effective role not invalidated for descendants | Version the folder ACL, include version in the cache key, or fan out invalidation; short TTL as a backstop |
| Half-assembled file visible | Corrupt download | Non-atomic compose | Atomic server-side compose, expose version only after commit |
| Divergent document replicas | Users see different text | Transform bug for an op pair | Property-test convergence, server is the sequencer, periodic snapshot checksums |
| Hot shared doc | One doc server saturated | 100 editors on one WebSocket host | Pin doc to one collaboration shard, fan out cursor presence via pub/sub |
| Orphan chunks | Storage never shrinks | Manifests deleted, chunks unreferenced | Reference counts or mark-and-sweep GC with a grace period |
| Dedup side channel | Attacker learns a file exists | "Already uploaded" response leaks | Dedup per-user or require proof of possession before skipping upload |
| Large share-tree writes | Slow permission change | Eager rewrite of descendants | Lazy inheritance, resolve at read time |

**What breaks first in practice:** permission resolution on deep trees with large groups, and invalidation correctness. Upload and storage scale horizontally with object stores. The security-sensitive cache invalidation is where bugs ship.

## 6. Interview Angles

**[Easy] How does a client resume an interrupted 5 GB upload?**
The client uses the server's received-byte count as the offset and resumes from there. Chunks are idempotent: re-sending one is harmless. Payload goes straight to blob storage through presigned URLs, and the server composes chunks atomically at completion.
**Cross-questions to expect:** What chunk size and why? How do you detect a corrupt chunk (per-chunk hash)?
**Trap:** Holding a stateful stream on the app server, which dies with the connection.

**[Medium] How do you check permissions efficiently with inheritance and groups?**
Inherit on write: sharing a folder is one row. At read time, resolve the effective role (max over explicit and inherited, across user and group principals), and cache `(user, file) -> role` in Redis with a short TTL. Invalidate on any ACL change on the file or an ancestor.
**Cross-questions to expect:** How do you invalidate descendants of a moved folder? How do you handle group membership changes?
**Trap:** Treating cache invalidation as a perf concern. A stale grant is a security failure.

**[Hard] Two users edit the same position concurrently. How does the system converge?**
Use OT with a central sequencer. Clients send ops with the base revision, the server transforms each against intervening ops, assigns a global sequence number, and broadcasts. Clients apply locally first and re-transform buffered ops. Convergence is the correctness requirement. A CRDT removes the central sequencer by giving each character a unique ordered ID, but pays in metadata and tombstones.
**Cross-questions to expect:** OT vs CRDT tradeoffs? How do you compact the op log (snapshot plus truncation)? What about offline edits?
**Trap:** "Lock the document" or last-write-wins.

**[Hard] How do you keep 30 days of history for exabytes without tripling storage, and how does this differ from Dropbox?**
Versions are manifests of content-addressed chunks, so only changed chunks cost space. A GC pass removes chunks unreferenced beyond retention. Compared with [Dropbox Sync](dropbox-sync.md), Drive's depth is server-side (ACLs, OT, search), while Dropbox centers the client sync engine, watchers, and conflicted-copy resolution.
**Cross-questions to expect:** How do you GC safely under concurrent uploads? Cross-org sharing?
**Trap:** Storing full copies per version.

## 7. Takeaways & Connections

- Offset-based resumable upload, presigned direct-to-blob transfer, and atomic compose make big uploads reliable.
- Content-addressed chunks plus manifests give dedup and cheap versioning. GC and dedup side channels are the costs.
- Collaboration needs intent-preserving ops that converge (OT with a sequencer, or CRDT).
- Permissions: cheap writes via inheritance, cached reads, and invalidation treated as a security boundary.
- Related: [Dropbox Sync](dropbox-sync.md) (client-side sync), [Object Storage](object-storage.md), [Elasticsearch Internals](../../04-advanced-topics/03-internals/09-elasticsearch-internals.md), [Pastebin](../01-easy/pastebin.md), [Storage Fundamentals](../../01-foundations/02-hardware-and-networking/01-storage-fundamentals.md), [CDN](../../02-building-blocks/01-networking/05-cdn.md), [Sharding](../../02-building-blocks/03-data-partitioning/01-sharding.md), [Consistency & Conflicts](../../01-foundations/05-advanced-distributed-theory/01-consistency-and-conflicts.md).
- Frameworks: [HLD Template](../../07-interview-templates/01-frameworks/01-hld-template.md), [Capacity Estimation](../../07-interview-templates/02-cheat-sheets/02-capacity-estimation.md), [Trade-offs Cheat Sheet](../../07-interview-templates/02-cheat-sheets/01-trade-offs-cheat-sheet.md).
