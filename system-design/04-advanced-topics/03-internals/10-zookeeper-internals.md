---
module: "System Design / Advanced Topics"
topic: "Apache ZooKeeper Internals"
subtopic: "Znodes, sessions, ephemeral nodes, watches, ZAB quorum writes, leader election and fencing"
prerequisites: ["../../01-foundations/05-advanced-distributed-theory/02-consensus-algorithms.md"]
difficulty: "advanced"
tags: ["zookeeper", "zab", "coordination", "leader-election", "ephemeral-nodes", "fencing"]
status: "unread"
---

# Apache ZooKeeper Internals

```mermaid
sequenceDiagram
    participant S as "Server 5"
    participant Z as "ZooKeeper Ensemble"
    participant W as "Watcher (Server 6)"
    S->>Z: "create ephemeral /election/n_ (session s1)"
    Z-->>S: "n_0000000001 (zxid 0x100000a)"
    W->>Z: "exists /election/n_0000000001 (watch)"
    Note over S,Z: "Heartbeats stop (GC pause or crash)"
    Z->>Z: "session s1 expires, delete ephemeral"
    Z-->>W: "NodeDeleted event"
```

## 1. The Problem & Intuition

The consensus lesson showed how a handful of nodes can agree on one value despite failures; ZooKeeper packages that agreement as a service other systems can call. In a cluster of 50 brokers or workers, someone must be the leader, everyone must agree on the current configuration, and the death of a member must be noticed. If nodes decide independently, two of them can believe they are leader and the cluster corrupts itself. Building that agreement into every application is error-prone, so systems like Kafka (historically), Hadoop, and HBase delegate it to a small, strict coordination service.

ZooKeeper is that service: a tiny replicated tree of small files that offers ordered, atomic updates, liveness-bound nodes, and change notifications. It is not a datastore. Its value is the guarantee that a handful of coordination facts, "who is leader" and "what is the config", are consistent across the cluster.

## 2. First-Principles Mechanics

### Data model

State is a tree of **znodes**, each holding up to about 1MB of data, though in practice a few bytes to KBs. Types:

- **Persistent**: lives until explicitly deleted.
- **Ephemeral**: tied to the creator's *session*; removed when the session ends. Cannot have children.
- **Sequential**: ZooKeeper appends a monotonically increasing 10-digit counter, maintained by the parent, to the name.
- **Container** and **TTL** nodes (3.5.3+): a container node is deleted by the server once its last child goes, handy for lock directories; TTL nodes expire without a session.

Every znode carries a stat structure: `czxid` (zxid of creation), `mzxid` (last modification), `version` (data version, used for compare-and-set via `setData(path, data, expected_version)`), and `ephemeralOwner` (session id). The version field makes optimistic concurrency a one-call primitive. The 1MB default limit is `jute.maxbuffer`; large payloads slow every snapshot and every follower sync, so store pointers, not blobs.

A client holds a **session** with a timeout. Heartbeats keep it alive; if none arrive within the timeout, the ensemble expires the session and deletes its ephemeral nodes. That is the failure detector.

### Replication: ZAB

The ensemble (typically 3 or 5 servers) runs ZAB (ZooKeeper Atomic Broadcast), a leader-based consensus protocol in the same family as Raft; see [consensus algorithms](../../01-foundations/05-advanced-distributed-theory/02-consensus-algorithms.md). All writes go to the leader, which assigns each a monotonically increasing 64-bit **zxid** (high 32 bits are the leader epoch, low 32 bits a counter within the epoch) and broadcasts it as a proposal; a write commits when a majority acks, and followers apply commits in zxid order. Each server logs the proposal to a transaction log (fsynced, ideally on a dedicated disk) before acking and periodically writes a snapshot, so recovery is snapshot plus log replay.

ZAB has three phases. During **leader election** servers vote, preferring the one with the highest last zxid. During **discovery and synchronization** the new leader brings followers to its history (sending a diff, truncating, or a full snapshot) and bumps the epoch, which fences stale leaders. Only then does it enter **broadcast**, the steady state. The difference from Raft is mostly in packaging: ZAB is designed for primary-order delivery (state changes derived from the primary's previous state must apply in order), while Raft replicates a log with a term and leader-completeness rule. With `2f+1` servers the ensemble tolerates `f` failures. Adding non-voting **observers** scales reads and cross-datacenter reach without enlarging the quorum, so write latency does not grow.

Reads are served by whichever server the client is connected to, possibly a lagging follower. So writes are linearizable, while reads give sequential consistency (a client sees its own writes and ordered history) but not necessarily the latest global write. Call `sync` before a read when freshness matters. This is how a "CP" system still scales reads. Writes do not scale horizontally, since all pass through the leader and a quorum.

### Watches

A client can set a **watch** on a znode's data, existence, or its children. It fires once, as an edge-triggered notification carrying only the event type and path (not the new value), then must be re-registered. State may change several times between notification and re-read, so a watch tells you "something changed" and you must re-read to learn the current state; you may miss intermediate versions. ZooKeeper does guarantee a client sees a watch event before it sees the new data, and delivers events in order. Version 3.6 added persistent and recursive watches that survive firing, which removes the re-registration race for many use cases.

### Election and locks without a herd

Naive election has all candidates race to create `/leader` and all watch it, so when the leader dies, N-1 clients stampede (the herd effect). The recipe uses sequential ephemerals: each candidate creates `/election/n_`, the lowest sequence is leader, and each other candidate watches only its immediate predecessor. A death wakes exactly one node. The same pattern builds fair distributed locks: create `/lock/n_` sequential ephemeral, hold the lock if you are lowest, otherwise watch the predecessor. A shared read-write lock extends it with `read-` and `write-` prefixes, where a reader waits only on the nearest preceding write node. See [distributed locks](../../02-building-blocks/04-coordination/02-distributed-locks.md) for the general treatment, including why Redis-based locks need fencing too. Other recipes built on the same primitives: group membership (ephemeral children under `/group`, watch children), config distribution (watch a node, re-read on change), and barriers.

### Sessions and the false-failure trap

Ephemeral nodes vanish on *session* expiry, not on TCP disconnect. A GC pause or partition longer than the timeout expires the session while the client still believes it leads. The cluster elects a new leader, producing two. A related edge case is a client that loses its connection but reconnects to another server before the timeout: the session survives and ephemerals remain, and the client library fires `Disconnected` then `SyncConnected`, so application code must treat `Disconnected` as "might lose leadership" and stop acting as leader until reconnected. The session timeout is negotiated into a range of 2x to 20x `tickTime`, so with `tickTime=2000` it cannot go below 4s or above 40s. The protected resource must therefore check a **fencing token**; the zxid of the election node, or the sequence number, works as a monotonic token.

## 3. Worked Numerical / Trace Example

### Quorum arithmetic

```text
ensemble 3: quorum 2, tolerates 1 failure
ensemble 5: quorum 3, tolerates 2 failures
ensemble 4: quorum 3, tolerates 1 failure  (no better than 3, so use odd sizes)
5 servers, 2 down: 3 remain = quorum, writes continue
5 servers, 3 down: 2 remain < 3, ensemble unavailable for writes
```

### Session and election trace

Session timeout 6s (clients heartbeat at about one third of it, every 2s). Three candidates:

```text
t=0.0  A creates /election/n_ -> n_0000000001 (zxid 0x100000a)   leader
t=0.1  B creates              -> n_0000000002 (zxid 0x100000b)   watches ...01
t=0.2  C creates              -> n_0000000003 (zxid 0x100000c)   watches ...02
t=2,4  A heartbeats ok
t=5    A hits a 10s GC pause; last heartbeat was t=4
t=10   session timeout (4 + 6) elapses; ensemble deletes n_0000000001 (zxid 0x100000d)
t=10   B receives NodeDeleted, re-reads children, sees it is lowest -> B is leader
       C is not notified: it watches B, so no herd
t=15   A wakes, believes it leads, sends write with token zxid 0x100000a
       resource has seen B's token 0x100000b -> rejects A (fencing)
```

Without the fencing check, A's write at t=15 would corrupt state.

### ZooKeeper versus etcd

| | ZooKeeper | etcd |
|---|---|---|
| Protocol | ZAB | Raft |
| Data model | Hierarchical znodes | Flat keys with prefix ranges, MVCC revisions |
| Liveness | Session plus ephemeral nodes | Leases attached to keys, keepalive |
| Watch | One-shot (persistent since 3.6), no value in event | Streaming, resumable from a revision, carries the value |
| Reads | Local to server, sequential unless `sync` | Linearizable by default (read-index), serializable optional |
| Transactions | `multi` ops, version check | `Txn` compare-and-swap with multiple conditions |
| Runtime | JVM, GC tuning matters | Go, gRPC API |
| Typical users | Hadoop, HBase, Kafka (before KRaft), Solr | Kubernetes, CoreDNS, cloud-native stacks |

etcd's design is simpler to operate and its watch can replay from a known revision, so a controller never loses an event; ZooKeeper's local reads give higher read throughput. Kafka removed the ZooKeeper dependency with KRaft (production-ready since 3.3, ZooKeeper mode removed in Kafka 4.0), see [Kafka internals](03-kafka-internals.md).

## 4. Minimal Code / Config / Execution Pattern

```python
from kazoo.client import KazooClient

zk = KazooClient(hosts="zk1:2181,zk2:2181,zk3:2181", timeout=6.0)
zk.start()

zk.ensure_path("/election")
me = zk.create("/election/n_", b"server-5", ephemeral=True, sequence=True)

def my_turn() -> bool:
    children = sorted(zk.get_children("/election"))
    mine = me.rsplit("/", 1)[1]
    if children[0] == mine:
        return True
    pred = children[children.index(mine) - 1]
    event = zk.handler.event_object()
    if zk.exists(f"/election/{pred}", watch=lambda _e: event.set()):
        event.wait()
    return my_turn()

if my_turn():
    print("leader, zxid fencing token:", zk.get(me)[1].czxid)
```

A compare-and-set update with the znode version, the building block for safe config changes:

```python
from kazoo.client import KazooClient
from kazoo.exceptions import BadVersionError

zk = KazooClient(hosts="zk1:2181,zk2:2181,zk3:2181")
zk.start()
data, stat = zk.get("/config/rate_limit")
try:
    zk.set("/config/rate_limit", b"200", version=stat.version)
except BadVersionError:
    pass  # someone else changed it first: re-read and retry
```

```text
# zoo.cfg
tickTime=2000
initLimit=10
syncLimit=5
dataDir=/var/lib/zookeeper
server.1=zk1:2888:3888
server.2=zk2:2888:3888
server.3=zk3:2888:3888
```

## 5. Failure Modes, Tradeoffs & Reality

| Failure Mode | Symptom | Root Cause | Fix |
|---|---|---|---|
| Stale read | Client sees old config | Read served by lagging follower | `sync` before read, or read via leader |
| Thundering herd | Spike on ZK when leader dies | All candidates watch one node | Sequential ephemerals, watch predecessor |
| Dual leaders | Two nodes act as leader | GC pause or partition expired session | Fencing tokens (zxid), tuned timeouts |
| Lost notifications | Client stops seeing updates | Watches are one-shot | Re-register and re-read in the handler |
| Write bottleneck | High write latency | Single leader plus quorum | Keep data small and low-volume |
| Ensemble unavailable | No writes | Lost majority | Odd sizes, spread across failure domains |
| Snapshot and disk stalls | Writes time out, followers drop | Txn log shares a disk with other IO, huge snapshots | Dedicated log disk, `autopurge`, small znodes |
| Too many watches or children | Slow `getChildren`, big responses | Hundreds of thousands of children under one node | Shard the path, avoid flat directories |
| Operational burden | Separate cluster to run | Standalone coordination dependency | Use etcd, or KRaft in Kafka |

What breaks first in practice is not ZooKeeper itself but client-side timing: long GC pauses and session timeouts that create false failures and double leaders, followed by herd storms from sloppy recipes.

## 6. Interview Angles

**[Easy]** Persistent vs ephemeral znode?
Persistent nodes live until deleted. Ephemeral nodes are bound to the creating session and vanish when it expires, which makes them a liveness signal.
**Cross-questions to expect:** What is a session? What are sequential nodes?
**Trap:** Saying the node disappears at the instant of TCP disconnect; it waits for session expiry.

**[Medium]** Is a ZooKeeper read guaranteed to be the latest value?
No. Writes are linearizable via the leader and quorum, but a follower may serve a stale read. Reads are sequentially consistent. Use `sync` or read via the leader for freshness.
**Cross-questions to expect:** How does zxid order writes? What is the quorum for 5 servers?
**Trap:** Calling ZooKeeper strictly linearizable for reads.

**[Hard]** A GC pause produced two leaders. Explain and fix.
The paused node's session expired, the ensemble deleted its ephemeral node, and a new leader was elected, but the old node resumed believing it still led. Fix with fencing: pass the election zxid or sequence as a token and have the protected resource reject lower tokens; also tune session timeouts and GC.
**Cross-questions to expect:** How do you avoid the herd? Why did Kafka move to KRaft? ZooKeeper vs etcd? Why must the application stop acting as leader on `Disconnected`?
**Trap:** Believing leader election alone gives mutual exclusion.

## 7. Takeaways & Connections

- ZooKeeper is a coordination kernel: small data, ordered writes via ZAB, liveness through sessions and ephemeral nodes.
- Reads are fast but sequentially consistent; use `sync` when you need the latest.
- Use sequential ephemerals with predecessor watches; always add fencing.
- Znode versions give compare-and-set; zxid epochs fence stale ZAB leaders, and the same idea (a monotonic token) fences stale application leaders.
- Alternatives are etcd (Raft, leases) and Kafka KRaft, which folds metadata consensus into the brokers.
- Related: [consensus algorithms](../../01-foundations/05-advanced-distributed-theory/02-consensus-algorithms.md), [distributed locks](../../02-building-blocks/04-coordination/02-distributed-locks.md), [Kafka internals](03-kafka-internals.md), [unique ID generator](../../05-hld-problems/01-easy/unique-id-generator.md), [chat system](../../05-hld-problems/03-hard/chat-system.md), [distributed job scheduler](../../05-hld-problems/03-hard/distributed-job-scheduler.md).
