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

In a cluster of 50 brokers or workers, someone must be the leader, everyone must agree on the current configuration, and the death of a member must be noticed. If nodes decide independently, two of them can believe they are leader and the cluster corrupts itself. Building that agreement into every application is error-prone, so systems like Kafka (historically), Hadoop, and HBase delegate it to a small, strict coordination service.

ZooKeeper is that service: a tiny replicated tree of small files that offers ordered, atomic updates, liveness-bound nodes, and change notifications. It is not a datastore. Its value is the guarantee that a handful of coordination facts, "who is leader" and "what is the config", are consistent across the cluster.

## 2. First-Principles Mechanics

### Data model

State is a tree of **znodes**, each holding up to about 1MB of data, though in practice a few bytes to KBs. Types:

- **Persistent**: lives until explicitly deleted.
- **Ephemeral**: tied to the creator's *session*; removed when the session ends. Cannot have children.
- **Sequential**: ZooKeeper appends a monotonically increasing counter to the name.

A client holds a **session** with a timeout. Heartbeats keep it alive; if none arrive within the timeout, the ensemble expires the session and deletes its ephemeral nodes. That is the failure detector.

### Replication: ZAB

The ensemble (typically 3 or 5 servers) runs ZAB (ZooKeeper Atomic Broadcast), a leader-based consensus protocol in the same family as Raft; see [consensus algorithms](../../01-foundations/05-advanced-distributed-theory/02-consensus-algorithms.md). All writes go to the leader, which assigns each a monotonically increasing **zxid** and broadcasts it; a write commits when a majority acks. With `2f+1` servers the ensemble tolerates `f` failures.

Reads are served by whichever server the client is connected to, possibly a lagging follower. So writes are linearizable, while reads give sequential consistency (a client sees its own writes and ordered history) but not necessarily the latest global write. Call `sync` before a read when freshness matters. This is how a "CP" system still scales reads. Writes do not scale horizontally, since all pass through the leader and a quorum.

### Watches

A client can set a **watch** on a znode or its children. It fires once, as an edge-triggered notification, then must be re-registered. State may change again between notification and re-read, so always re-read after a watch fires.

### Election and locks without a herd

Naive election has all candidates race to create `/leader` and all watch it, so when the leader dies, N-1 clients stampede (the herd effect). The recipe uses sequential ephemerals: each candidate creates `/election/n_`, the lowest sequence is leader, and each other candidate watches only its immediate predecessor. A death wakes exactly one node. The same pattern builds fair distributed locks; see [distributed locks](../../02-building-blocks/04-coordination/02-distributed-locks.md).

### Sessions and the false-failure trap

Ephemeral nodes vanish on *session* expiry, not on TCP disconnect. A GC pause or partition longer than the timeout expires the session while the client still believes it leads. The cluster elects a new leader, producing two. The protected resource must therefore check a **fencing token**; the zxid of the election node, or the sequence number, works as a monotonic token.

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
**Cross-questions to expect:** How do you avoid the herd? Why did Kafka move to KRaft? ZooKeeper vs etcd?
**Trap:** Believing leader election alone gives mutual exclusion.

## 7. Takeaways & Connections

- ZooKeeper is a coordination kernel: small data, ordered writes via ZAB, liveness through sessions and ephemeral nodes.
- Reads are fast but sequentially consistent; use `sync` when you need the latest.
- Use sequential ephemerals with predecessor watches; always add fencing.
- Alternatives are etcd (Raft, leases) and Kafka KRaft, which folds metadata consensus into the brokers.
- Related: [consensus algorithms](../../01-foundations/05-advanced-distributed-theory/02-consensus-algorithms.md), [distributed locks](../../02-building-blocks/04-coordination/02-distributed-locks.md), [Kafka internals](03-kafka-internals.md), [unique ID generator](../../05-hld-problems/01-easy/unique-id-generator.md), [chat system](../../05-hld-problems/03-hard/chat-system.md), [distributed job scheduler](../../05-hld-problems/03-hard/distributed-job-scheduler.md).
