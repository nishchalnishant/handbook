---
module: "System Design / Building Blocks"
topic: "Consistent Hashing"
subtopic: "Hash ring, virtual nodes, key movement, rendezvous hashing"
prerequisites: ["01-sharding.md"]
difficulty: "intermediate"
tags: ["consistent-hashing", "hash-ring", "virtual-nodes", "rendezvous-hashing", "sharding"]
status: "unread"
---

# Consistent Hashing

```mermaid
flowchart LR
    K["Key (hash)"] -->|"clockwise to first node"| R["Hash Ring (0 to 2^64)"]
    R --> N1["Node A (many vnodes)"]
    R --> N2["Node B (many vnodes)"]
    R --> N3["Node C (many vnodes)"]
```

## 1. The Problem & Intuition

With four servers, the obvious placement rule is `server = hash(key) % 4`. It balances well until you add a fifth server. Now the rule is `hash(key) % 5`, and a key keeps its server only if `h % 4 == h % 5`. Across any 20 consecutive hash values only 4 satisfy that, so 80% of keys change servers (in general adding one node to N moves N/(N+1) of keys). For a cache this means a flood of misses that lands on the database (a rehashing storm); for a database it means physically moving most of the data while serving traffic.

Consistent hashing fixes this by making key placement depend only on a key's neighbors, not on the node count. Ideally, adding the Nth+1 node should move only `1/(N+1)` of the keys, and only to the new node.

## 2. First-Principles Mechanics

### The ring

Hash both nodes and keys onto the same circular space (for example 0 to 2^64 - 1). A key is owned by the first node found moving clockwise from its position. Because positions of existing nodes never change, adding a node steals only the arc between it and its predecessor; every other key stays put. Removing a node hands its arc to its successor and moves nothing else. Lookup is a binary search over the sorted node positions: O(log n).

### The skew problem and virtual nodes

With one point per server, arcs are random lengths: one server can own a huge slice and another a sliver, and the new server only takes load from one neighbor. Virtual nodes fix both: each physical server is hashed to many (typically 100 to several hundred) positions on the ring. Arcs average out, and a new server steals many small slices from every existing server, so load spreads evenly. Heterogeneous hardware is handled by assigning more vnodes to bigger machines. Smoothness improves roughly with the square root of vnode count.

### Replication on the ring

To store a key on R replicas, walk clockwise and take the next R distinct physical nodes (skipping vnodes of a node already chosen). This is how Dynamo-style stores place replicas and why it pairs with quorum reads and writes in [replication](02-replication.md).

### Rendezvous (highest random weight) hashing

A ring-free alternative: for a key, hash `key + server` for every server and pick the highest score. Removing a server moves only the keys it had won; adding one moves only keys the newcomer wins.

```python
def pick_server(key, servers):
    return max(servers, key=lambda s: hash(f"{key}:{s}"))
```

| | Consistent hashing (ring) | Rendezvous hashing |
|---|---|---|
| Lookup cost | O(log n) binary search | O(n) hash per server |
| Distribution | Needs vnodes to even out | Even by construction |
| Complexity | Ring + vnode bookkeeping | Few lines, stateless |
| Top-k replicas | Walk clockwise | Take top-k scores |
| Weighted servers | More vnodes | Scale score by weight |
| Best for | Hundreds or thousands of nodes | 10-50 nodes, client-side routing |

### Jump consistent hash and bounded loads

Jump consistent hash (Lamping and Veach, Google, 2014) maps a 64-bit key to a bucket number in `0..N-1` with no memory at all, about 5 lines of code and O(log N) time, and moves exactly `1/(N+1)` of keys when N grows by one. The catch is that buckets must be numbered `0..N-1` and you can only add or remove the last one, so it suits sharded storage with stable, numbered shards (and fails for caches where an arbitrary node may die). It also has no weights.

```python
def jump_hash(key: int, num_buckets: int) -> int:
    b, j = -1, 0
    while j < num_buckets:
        b = j
        key = (key * 2862933555777941757 + 1) & 0xFFFFFFFFFFFFFFFF
        j = int((b + 1) * (1 << 31) / ((key >> 33) + 1))
    return b
```

A different problem is load, not movement. Even a perfect hash puts a Poisson-like spread of keys on nodes, so the busiest node may carry 1.3x to 2x the average, and one popular key makes it worse. **Consistent hashing with bounded loads** (Mirrokni, Thorup and Zadimoghaddam, Google, 2016; used in Vimeo's video serving and in HAProxy's `hash-balance-factor`) caps each node at `ceil(c x average)` for a chosen `c` such as 1.25. A key whose owner is full is passed clockwise to the next node with spare capacity, so no node exceeds 125% of the mean, at the price of a few more keys moving when nodes change. Maglev hashing (Google's load balancer) takes a third route, filling a fixed lookup table so that every backend gets nearly equal table slots and lookups are O(1); it trades a bit of movement for even spread.

Rendezvous is used for client-side cache sharding where every client must agree on placement without coordination (for example Apache Ignite). A related alternative is a fixed number of partitions (for example 256 or 1024) mapped to nodes by a table, as in Cassandra/Redis Cluster-style designs: adding a node reassigns whole partitions. Redis Cluster uses 16,384 hash slots for this reason.

### Where it shows up

DynamoDB and Cassandra place data on a ring of storage nodes; Memcached clients hash keys to cache servers client-side; Redis Cluster uses the fixed-slot variant (16,384 slots); Akamai-style CDNs map content to edge servers; Discord-style routers pin users or guilds to specific servers. The ring and the movement measurements in this lesson are reproducible with [Lab 01: Consistent Hashing](../../labs/01_consistent_hashing.py). Use it whenever you discuss sharding, distributed caching, load balancing or CDN routing.

## 3. Worked Numerical / Trace Example

### Hand trace on a 0-99 ring

Nodes at positions A=0, B=25, C=50, D=75. Each node owns the arc (predecessor, itself], so C owns keys 26-50 and keys beyond 75 wrap to A at 0 (100 equals 0). Add node E at position 35. Only keys in (25, 35] used to walk to C at 50 and now meet E first: 10 of 100 positions, so 10% of keys move, all to E. A, B and D are unchanged. Modulo hashing would have moved about 80% for 4 to 5 nodes.

Skew in the same example: E owns 10 positions, D owns 25 (positions 51-75) and C now owns 15 (36-50). Imbalance motivates vnodes.

### Simulation with 100,000 keys

Using the ring code in section 4 (MD5-based, nodes A-D, then E added; results measured by running it):

| Setup | Load per node before adding E (A-D) | Keys moved when E added | E's share after |
|---|---|---|---|
| 1 vnode per node | 1,332 to 55,405 (very skewed) | 17.3% | 17.3% |
| 100 vnodes per node | 24,281 to 25,720 (about 25,000 each) | 19.6% | 19.6% |
| 200 vnodes per node | 20,530 to 26,701 | 18.9% | 18.9% |
| Modulo `% 4` to `% 5` | even | 80.0% | n/a |

Ideal movement is `1/5 = 20%`; with 100 vnodes the measured 19.6% is within noise of ideal, versus 80% for modulo, a fourfold reduction in data moved. With 1 vnode the average movement can look fine but one node held 55% of the keys, which is the real problem.

## 4. Minimal Code / Config / Execution Pattern

```python
import bisect
import hashlib


def _h(s: str) -> int:
    return int.from_bytes(hashlib.md5(s.encode()).digest()[:8], "big")


class HashRing:
    def __init__(self, vnodes: int = 100):
        self.vnodes = vnodes
        self.hashes = []
        self.owner = {}

    def add(self, node: str):
        for i in range(self.vnodes):
            h = _h(f"{node}#{i}")
            bisect.insort(self.hashes, h)
            self.owner[h] = node

    def remove(self, node: str):
        for i in range(self.vnodes):
            h = _h(f"{node}#{i}")
            self.hashes.remove(h)
            del self.owner[h]

    def get(self, key: str) -> str:
        i = bisect.bisect(self.hashes, _h(key)) % len(self.hashes)
        return self.owner[self.hashes[i]]
```

Usage:

```python
ring = HashRing(vnodes=100)
for node in ["cache-a", "cache-b", "cache-c", "cache-d"]:
    ring.add(node)
owner = ring.get("user:42")
ring.add("cache-e")      # about 1/5 of keys now map to cache-e
```

`bisect.insort` is O(n) per insert, which is fine for a sketch; production rings keep a sorted array rebuilt on membership changes and use a fast non-cryptographic hash (xxHash, MurmurHash3).

## 5. Failure Modes, Tradeoffs & Reality

| Failure Mode | Symptom | Root Cause | Fix |
|---|---|---|---|
| Uneven load | One node holds most keys | Too few vnodes | 100-256+ vnodes per node |
| Hot key | One node saturated despite even ring | Single very popular key | Replicate key, local cache, split key |
| Cascading overload on node loss | Successor gets doubled load and dies | Without vnodes all of an arc goes to one successor | Vnodes spread a failed node's load across all survivors |
| Clients disagree on ring | Duplicate/missing data, stale reads | Membership view out of sync | Gossip or service discovery with versioned membership |
| Data not migrated | Cache misses after add; DB missing rows | Only routing changed, data not moved | Streaming rebalance or accept cold misses for caches |
| Poor hash function | Clusters of keys, imbalance | Weak or correlated hash | Well-mixed hash (Murmur/xxHash) |
| Many-node lookup cost (rendezvous) | CPU grows with cluster size | O(n) per lookup | Use ring or slot table at scale |

What breaks first in practice: membership agreement and data movement, not the hash. During a node change, clients holding different ring views route the same key to different nodes, and the moved 1/N of data must actually be streamed (or lazily refetched, for caches) while the system keeps serving.

## 6. Interview Angles

**[Easy] What problem does consistent hashing solve?**
The rehashing storm: with `hash % N`, changing N remaps most keys (80% going from 4 to 5 servers). Consistent hashing moves only about `K/N` keys when a node joins or leaves.

**Cross-questions to expect:** What fraction moves on add versus remove? Why does it matter for caches?

**Trap:** Saying zero keys move; a minimal but nonzero fraction must.

**[Medium] Why virtual nodes?**
Single points per server give random, uneven arcs, so some servers carry far more load, and a joining server only relieves one neighbor. Many vnodes per server average out the arc sizes, spread a failed node's load across all survivors, and let you weight stronger machines with more vnodes.

**Cross-questions to expect:** How many vnodes? What is the cost in metadata and lookup? How do vnodes affect replication placement?

**Trap:** Forgetting replicas must land on distinct physical nodes.

**[Hard] Consistent hashing or rendezvous hashing for a 30-node client-side cache router?**
Rendezvous: stateless, perfectly even, trivial weights, and O(30) hashes per lookup is cheap. The ring wins at hundreds or thousands of nodes where O(n) per lookup is costly. Both give minimal movement.

**Cross-questions to expect:** How do you pick top-3 replicas? How do you handle weighted servers? What about slot-based designs like Redis Cluster?

**Trap:** Claiming the ring is always superior because it is the famous answer.

**[Medium] A node fails; what happens to its keys?**
They shift to the next nodes clockwise; with vnodes, spread across many survivors. For caches this causes misses; for databases, replicas on the ring already hold the data and take over.

**Cross-questions to expect:** How is the failure detected? Will the overload cascade?

**Trap:** Ignoring that a single-successor takeover can cascade the failure.

## 7. Takeaways & Connections

- Placement depends only on ring neighbors, so a join or leave moves about `1/N` of keys, not `N/(N+1)`.
- Virtual nodes are essential for balance, failure spreading and heterogeneity.
- Rendezvous hashing is the simple, stateless alternative for small to medium client-side routing; fixed partition tables are the third option.
- Hard parts are membership consistency and moving data, not computing the hash.

Related lessons: [Sharding](01-sharding.md), [Probabilistic Data Structures](../02-performance/05-probabilistic-data-structures.md), [Message Brokers](../04-coordination/01-message-brokers.md), [Replication](02-replication.md), [Caching Layer](../02-performance/01-caching-layer.md), [Rate Limiting](../02-performance/02-rate-limiting.md). Applied in: [Distributed Key-Value Store](../../05-hld-problems/01-easy/key-value-store.md), [URL Shortener](../../05-hld-problems/01-easy/url-shortener.md), [Web Crawler](../../05-hld-problems/01-easy/web-crawler.md), [CDN](../../05-hld-problems/03-hard/cdn-design.md), [Distributed Cache](../../05-hld-problems/03-hard/distributed-cache.md), [Distributed Message Queue](../../05-hld-problems/03-hard/distributed-message-queue.md).
