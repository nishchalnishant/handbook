---
module: "System Design / HLD Problems"
topic: "Design a Collaborative Editor (Google Docs)"
subtopic: "Operational transform vs CRDT, presence, WebSocket session routing, snapshots plus operation log"
prerequisites: ["chat-system.md", "google-drive.md"]
difficulty: "advanced"
tags: ["hld", "collaborative-editor", "google-docs", "ot", "crdt", "websocket", "presence", "op-log"]
status: "unread"
---

# Design a Collaborative Editor (Google Docs)

```mermaid
flowchart LR
    C1["Client A (local doc replica)"] <-->|"WebSocket"| GW["WebSocket gateway"]
    C2["Client B"] <-->|"WebSocket"| GW
    GW --> RT["Session router (doc_id to owner)"]
    RT --> DS["Document server (owner of doc_id)"]
    DS --> OPL["Op log (Kafka / append-only store)"]
    DS --> SNAP["Snapshot store (S3 / blob)"]
    DS --> PRES["Presence (Redis pub/sub, TTL)"]
    OPL --> COMP["Compactor (periodic snapshot)"]
    COMP --> SNAP
    DS --> META["Metadata DB (ACLs, versions)"]
```

## 1. The Problem & Intuition

The sync problem in [Google Drive](google-drive.md) is coarse: whole files, conflict copies. A document editor needs character-level merging with sub-100 ms feedback, because two people typing in the same paragraph must both see their keystrokes land and converge on the same text. The [chat system](chat-system.md) already handles WebSocket routing, but chat messages commute (append-only); document edits do not. Consider "ABC". User 1 inserts `X` at position 1 while user 2 concurrently deletes the character at position 1 ("B"). Applying both in different orders yields different strings unless the system transforms one operation against the other.

**Requirements.** Up to 100 concurrent editors per doc (typical 2 to 5), local edits applied instantly (optimistic), convergence (all replicas reach the same text), preserved intent, presence (cursors, who is online), offline edits that merge on reconnect, version history, and access control. Scale: 100M docs opened per day, 10M concurrent open docs at peak, each active editing session producing about 3 ops/s per active typist.

## 2. First-Principles Mechanics

### OT versus CRDT

**Operational Transformation (OT)** keeps operations as `insert(pos, char)` or `delete(pos)`. When a client's op was generated against revision `r` but the server is at `r+k`, the server transforms the incoming op against the `k` intervening ops so it applies correctly at the head. In the example, if the server applied "insert X at 1" first, user 2's "delete at 2" is transformed to "delete at 3". Google Docs uses OT with a central server serializing ops, which makes it simple: clients send one op at a time and wait for an ack, and the server is the single source of order. The cost is the transformation functions, which are famously error-prone (the TP2 property for decentralized OT is hard to get right), so central ordering is the pragmatic route.

**CRDTs** give every character a unique, ordered identity so operations commute without a central transformer. Sequence CRDTs: RGA (each element references the id of its left neighbor), Logoot/LSEQ (fractional position identifiers between neighbors), and Yjs/Automerge variants with run-length encoding. An insert says "place after element (client, counter)"; a delete marks the element as a tombstone. Convergence holds for any delivery order, making peer-to-peer and offline-first straightforward. Costs: metadata overhead per character (16 to 30 bytes naively, reduced to under 2x with run-length blocks in Yjs), tombstone growth requiring garbage collection once all peers have seen the delete, and weaker control over intent preservation in some interleaving cases. For the convergence machinery and vector clocks see [the CRDT and vector clock lab](../../labs/08_crdt_and_vector_clocks.py).

| | OT (central server) | CRDT |
|---|---|---|
| Ordering | Server serializes | Commutative, no coordinator needed |
| Per-op logic | Transform functions, O(k) vs concurrent ops | Id-based placement, O(log n) or O(1) |
| Metadata | Small, plus server revision | Ids and tombstones per char |
| Offline / P2P | Hard | Natural |
| Used by | Google Docs, Etherpad | Figma (CRDT-inspired), Yjs, Automerge |

An interview-ready position: choose OT with a central document server if you control the backend and want a compact history; choose a CRDT if offline editing and multi-region active-active writes matter more.

### Session routing

All edits for one document must funnel through one logical owner to get a total order (OT) or at least one fan-out hub (CRDT). A router maps `doc_id` to a document server using consistent hashing with a short lease (stored in etcd or Redis); WebSocket gateways connect clients and forward frames to the owner. When the owner dies, a lease expiry lets another node load the latest snapshot plus the log tail and take over; clients reconnect and resend unacked ops with their last known revision. See [consistent hashing](../../02-building-blocks/03-data-partitioning/03-consistent-hashing.md) for ownership and rebalancing.

### Storage: snapshot plus operation log

The op log is the source of truth: append-only ops with `(doc_id, revision, user, op)` stored in a log store (Kafka, Cassandra or a sharded SQL table). Replaying a million ops to open a document is too slow, so a compactor writes a **snapshot** every N ops (say 500) or T seconds, storing the document text at revision R. Loading: fetch the latest snapshot at revision R, then replay the ops after R. Version history is "snapshot at R plus ops to R2". Old ops beyond retention can be folded into snapshots.

### Presence and cursors

Cursor positions and selections are ephemeral and high-frequency; do not write them to the op log. Keep them in memory on the document server and broadcast over the same WebSocket, throttled to about 10 updates/s per user, with a TTL (a missing heartbeat for 30 seconds removes the user). Presence for 100 users per doc is the cheap path; cross-document presence (who is online in a workspace) uses Redis pub/sub or sets with expiry. Cursor positions must be transformed by incoming ops, otherwise a remote cursor drifts as text is inserted before it.

### Client protocol (OT)

The client keeps three states: acknowledged revision, an in-flight op awaiting ack, and a buffer of ops generated since. Incoming remote ops are transformed against both the in-flight op and the buffer before being applied locally. This single in-flight rule means the server never sees concurrent ops from the same client.

## 3. Worked Numerical / Trace Example

**Concurrent edit trace (OT).** Document "ABC" at revision 5. Alice and Bob both start from rev 5.
- Alice: `insert(1, "X")` (to "AXBC"). Bob: `delete(1)` removing "B" (to "AC").
- Server receives Alice first, applies at rev 6: "AXBC".
- Bob's op arrives at base rev 5; transform against Alice's insert: insert at position 1 at or before delete position 1, so the delete shifts to position 2. Apply `delete(2)` at rev 7: "AXC".
- Bob's client receives Alice's op, transforms it against his own in-flight delete: insert(1) stays at 1 (delete is at 1, but insert occurs before the deleted char), applying to "AC" gives "AXC". Both converge to "AXC".

**Capacity.** 10M concurrent open docs; assume 10% are actively edited by one or more typists: 1M docs x 2 typists. Clients batch keystrokes into one op every 100 ms, so a typist emits up to 10 ops/s, but is actually typing only about 30% of the time: `1M x 2 x 10 x 0.3 = 6M ops/s` worst case, closer to 3M in practice. Use a doc-sharded fleet: each document server handles about 20k ops/s (in memory transforms are microseconds, limit is network and log write), so 150 to 300 servers. Each op is about 100 bytes: 3M x 100 = 300 MB/s into the log, 26 TB/day. This is why compaction and retention matter: keep recent ops (30 days) and rely on snapshots, cutting retained size by 10x or more.

**Snapshot arithmetic.** Average doc 50 KB, 500-op snapshot interval. Opening a doc with 400 ops since last snapshot: fetch 50 KB plus 400 x 100 B = 40 KB, replay in under 5 ms. With no snapshots, a doc with 2M ops would require 200 MB of replay.

**CRDT overhead.** A 100k-character doc with 16 B per char of identity: 1.6 MB versus 100 KB plain. With run-length blocks (typing runs share one id): about 150 to 250 KB.

## 4. Minimal Code / Config / Execution Pattern

```python
def transform_insert_against_insert(op_pos, op_site, other_pos, other_site):
    """Return new position for op after `other` insert has been applied. Ties broken by site id."""
    if other_pos < op_pos or (other_pos == op_pos and other_site < op_site):
        return op_pos + 1
    return op_pos

def transform_delete_against_insert(del_pos, ins_pos):
    return del_pos + 1 if ins_pos <= del_pos else del_pos

def transform_insert_against_delete(ins_pos, del_pos):
    return ins_pos - 1 if del_pos < ins_pos else ins_pos

def apply(doc, op):
    kind, pos, *rest = op
    if kind == "ins":
        return doc[:pos] + rest[0] + doc[pos:]
    return doc[:pos] + doc[pos + 1:]

doc = "ABC"
alice = ("ins", 1, "X")
bob = ("del", 1)
# server order: alice then bob (transformed)
server_doc = apply(apply(doc, alice), ("del", transform_delete_against_insert(1, 1)))
# bob's client: bob then alice (transformed against delete)
bob_doc = apply(apply(doc, bob), ("ins", transform_insert_against_delete(1, 1), "X"))
print(server_doc, bob_doc)  # both AXC
```

```sql
CREATE TABLE doc_ops (
  doc_id    BIGINT NOT NULL,
  revision  BIGINT NOT NULL,
  user_id   BIGINT NOT NULL,
  op        JSONB  NOT NULL,
  created   TIMESTAMP NOT NULL DEFAULT now(),
  PRIMARY KEY (doc_id, revision)
);
CREATE TABLE doc_snapshots (
  doc_id BIGINT NOT NULL, revision BIGINT NOT NULL, blob_uri TEXT NOT NULL,
  PRIMARY KEY (doc_id, revision)
);
```

## 5. Failure Modes, Tradeoffs & Reality

| Failure Mode | Symptom | Root Cause | Fix |
|---|---|---|---|
| Divergence | Two users see different text | Transform bug or non-commutative op ordering | Central ordering, property-based tests with random op sequences, periodic checksum compare |
| Document owner crash | Edits stall | Single owner per doc | Lease expiry, replay from snapshot and log, client resends unacked ops |
| Duplicate ops after reconnect | Doubled text | Client resends without idempotency | Op ids (client id, sequence); server dedups |
| Tombstone bloat (CRDT) | Doc size grows forever | Deleted chars retained | Garbage-collect after all peers' causal stability, or periodic re-snapshot |
| Presence storm | Gateway CPU high | Cursor update on every move | Throttle to 10/s, coalesce, don't persist |
| Hot document | One server saturated by 1000 editors | Single-owner design | Cap editors with read-only viewers fed by fan-out, shard viewers separately |
| Large paste | Latency spike | Op is an entire 1 MB string | Chunk into multiple ops, limit size |
| Permission change | Revoked user keeps editing | Auth only at connect | Re-validate on ACL change event, close sockets |

What breaks first in practice is the owner of a very hot document, and the usual answer is to separate a small editor set from a large viewer audience.

## 6. Interview Angles

**[Easy] Why can't you just send full document state on every keystroke or use last-writer-wins?**
Whole-state overwrite loses concurrent edits: two people typing in different paragraphs would clobber each other, and bandwidth scales with document size. Sending operations keeps messages small and allows merging. Cross-questions to expect: how to batch keystrokes. Trap: proposing locks per paragraph as the main design.

**[Medium] Compare OT and CRDT and pick one.**
OT transforms concurrent operations against each other and relies on a central server for total order; compact but transform functions are complex. CRDTs give each character an identity so ops commute and merge in any order, enabling offline and peer-to-peer at the cost of metadata and tombstones. For a server-centric product I would use OT or a server-ordered CRDT like Yjs; for offline-first and multi-region active-active, CRDT. Cross-questions to expect: intent preservation, garbage collection of tombstones. Trap: claiming CRDTs have no tradeoffs.

**[Hard] The document server for a hot doc dies mid-session. How does the system recover without losing or duplicating edits?**
Ops are acknowledged only after being appended to the durable log, so any acked op survives. The router's lease expires; a new owner loads the latest snapshot and replays the log tail to reconstruct the head revision. Clients reconnect, report their last acked revision, and resend the in-flight op with its client op id; the server dedups by (client, seq) and transforms against anything newer. Presence is lost and rebuilt from heartbeats. Cross-questions to expect: split brain during lease expiry (fencing token on log appends), cost of replay. Trap: acking before durable write.

## 7. Takeaways & Connections

- Central ordering with OT is the simplest scalable path; CRDTs trade metadata for offline and decentralization.
- Source of truth is an op log; snapshots make reads fast and history cheap.
- Route each doc to one owner with leases and fencing.
- Keep presence ephemeral and throttled; transform cursors with ops.

Related: [Google Drive](google-drive.md), [chat system](chat-system.md), [Dropbox sync](dropbox-sync.md), [consistent hashing](../../02-building-blocks/03-data-partitioning/03-consistent-hashing.md), [distributed locks and fencing](../../02-building-blocks/04-coordination/02-distributed-locks.md), [CRDT and vector clock lab](../../labs/08_crdt_and_vector_clocks.py).
