---
module: "System Design / HLD Problems"
topic: "Distributed Message Queue (Kafka)"
subtopic: "Append-only partitioned logs, OS page cache + zero-copy, ISR replication, consumer group rebalancing, and EOS boundaries"
prerequisites: ["../../04-advanced-topics/03-internals/03-kafka-internals.md", "../../02-building-blocks/03-data-partitioning/02-replication.md"]
difficulty: "hard"
tags: ["hld", "message-queue", "kafka", "durability", "partitioning", "consumer-groups", "exactly-once"]
status: "unread"
---

# Design a Distributed Message Queue (Kafka)

```mermaid
flowchart LR
    P["Producers (hash(key) % P)"] -->|"acks=all"| L["Partition Leader Broker"]
    L -->|"sequential append"| PC["OS Page Cache + .log/.index Segments"]
    L -->|"pull replicate"| F1["Follower Broker 1 (ISR)"]
    L -->|"pull replicate"| F2["Follower Broker 2 (ISR)"]
    L -->|"sendfile() zero-copy"| CG["Consumer Group (<= P active consumers)"]
    CG -->|"commit offsets"| OFF["__consumer_offsets Topic"]
    KRAFT["KRaft / ZooKeeper (Metadata & Controller)"] -.->|"leader election & ISR"| L
```

## 1. The Problem & Intuition

Asked at LinkedIn, Uber, Confluent, and Amazon. The [Kafka internals](../../04-advanced-topics/03-internals/03-kafka-internals.md) lesson explains how one broker behaves; this lesson asks how to design the whole cluster and defend its guarantees. Event-driven architectures need a durable, replayable, high-throughput pub-sub backbone where producers emit millions of events per second and multiple independent consumer groups read them in order at their own pace.

**Clarifying scope and functional requirements:** producers publish keyed messages to named topics; consumer groups subscribe and maintain independent committed offsets; strict FIFO ordering holds per partition; messages persist durably for configurable retention (7 days default) or log compaction; consumers can replay from past offsets; topics scale horizontally via partitions.

**Non-functional requirements:**

- Throughput: 1M messages/s ingest (1 GB/s); 10M messages/s fan-out read (10 GB/s).
- Latency: under 10 ms P99 end-to-end (produce to consume).
- Durability: zero acknowledged message loss across single-broker failure (`replication_factor=3`).
- Availability: 99.99% uptime across broker restarts and rolling upgrades.
- Scale: petabytes of retention, thousands of topics, and tens of thousands of partitions.

**Why the naive design breaks.** Storing queued events in a general-purpose B-tree database turns 1 GB/s ingest into ~250K random write IOPS, saturating disk seeks immediately. Push-based queues overwhelm slow consumers and force brokers to track per-consumer delivery state for every message. An unpartitioned single-leader queue caps both throughput and ordering at one server's NIC and CPU.

## 2. First-Principles Mechanics

### Append-only partitioned logs, page cache, and zero-copy

Each topic splits into `P` independent append-only logs (partitions) divided into immutable disk segments (`00000000000000000000.log` plus sparse `.index` offset-to-byte maps). Because writes only append sequentially, Kafka bypasses random disk seeks and relies on the **Linux OS page cache** rather than managing an internal JVM heap cache:

1. **Write path:** Producer batches hit the leader's OS page cache at memory speed while the kernel flushes dirty pages sequentially in the background.
2. **Read path:** Healthy consumers trailing by seconds read directly from RAM in the page cache; Kafka uses `sendfile()` zero-copy to stream bytes from page cache to network NIC socket without copying through userspace.
3. **Random offset seek:** Binary-search the sparse `.index` file to locate the nearest file offset, then read forward sequentially in O(1) amortized disk I/O.

### Replication protocol (ISR) and the unclean-election fork

Because durability relies on replication rather than per-message `fsync()` stalls, each partition has one leader and `N-1` followers that *pull* batches from the leader. Followers keeping up within the lag threshold form the **In-Sync Replicas (ISR)** list.

| Setting | Behavior | Tradeoff |
|---|---|---|
| `acks=0` | Producer fires and forgets | Lowest latency; loses data on network/broker drop |
| `acks=1` | Leader writes to local page cache and acks | ~4 ms P99; loses tail if leader dies before followers pull |
| `acks=all` + `min.insync.replicas=2` | Leader waits for all ISR followers (`RF=3`) | Survives any 1 broker crash; adds ~2–4 ms replication RTT |

The critical staff-level fork is **unclean leader election**: if every ISR broker goes offline simultaneously while an out-of-sync replica remains alive, you must choose between availability (`unclean.leader.election.enable=true`, promoting the lagging replica and losing un-replicated writes) or consistency (`false`, blocking writes until an original ISR broker returns).

### Consumer groups, parallelism coupling, and rebalancing

The partition is both the **unit of parallelism** and the **unit of ordering**, and they are the same knob:

- Within a consumer group, each partition is assigned to at most one consumer. With 16 partitions, 16 consumers run in parallel, and a 17th consumer sits idle.
- Partition count must be over-provisioned thoughtfully up front because increasing `P` later changes `hash(key) % P`, breaking historical key-to-partition ordering. Kafka uses a simple modulo here, not consistent hashing, so growing a keyed topic means creating a new topic and migrating (see [Consistent Hashing](../../02-building-blocks/03-data-partitioning/03-consistent-hashing.md) for the alternative).
- Producer throughput comes from batching: `linger.ms` and `batch.size` trade a millisecond of latency for far larger sequential writes, and `compression.type=lz4` or `zstd` compresses a whole batch, which is why compression ratios are better than per-message.

When a consumer misses heartbeats beyond `session.timeout.ms`, the **Group Coordinator** triggers a rebalance (`JoinGroup` -> Group Leader computes assignment -> `SyncGroup`). Classic eager rebalancing is **stop-the-world**, pausing all partitions in the group and spiking consumer lag on every deploy. **Cooperative sticky assignment** minimizes disruption by keeping unchanged partitions attached to their existing owners and moving only the delta.

### High watermark, leader epochs, and tiered storage

Replication has one more subtlety that interviewers probe. The leader only exposes records up to the **high watermark**, the highest offset replicated to every ISR member, so a consumer never reads a record that could vanish in a leader failover. After an election, followers truncate their logs to the new leader's epoch boundary (the **leader epoch** recorded with each batch), which is how divergent tails get repaired without the old high-watermark-only truncation bugs. For long retention, brokers can offload closed segments to object storage (tiered storage, KIP-405) and keep only the hot tail on local disks. That decouples retention from broker count: the 1.8 PB below no longer forces 60 TB of NVMe per broker, and a new broker only has to copy the hot tail during a rebalance. See [Object Storage](object-storage.md) for what sits behind the tier.

Monitor **consumer lag** (`log_end_offset - committed_offset`) as the primary health metric: once lag grows larger than available OS page cache (~100 GB), lagging consumers fall back to physical disk reads, degrading I/O for every other partition sharing that broker.

### Log compaction and the Exactly-Once (EOS) boundary

Log compaction periodically retains only the latest record per key, turning a topic into a durable changelog or state-store source of truth. For processing pipelines, Kafka EOS combines two primitives:

1. **Idempotent producer (`enable.idempotence=true`):** Tags batches with `(producer_id, epoch, sequence_number)` so broker retries discard duplicates in memory.
2. **Transactions (`send_offsets_to_transaction` + `read_committed`):** Atomically commits consumed input offsets and produced output messages across partitions.

Crucially, Kafka's "exactly-once" guarantee holds **only inside the closed Kafka-to-Kafka loop**. The moment a consumer triggers an external side effect (a bank transfer API or PostgreSQL `INSERT`), Kafka cannot coordinate that external commit—you still need downstream idempotency keyed on `message_id` (`ON CONFLICT DO NOTHING`).

## 3. Worked Numerical / Trace Example

```text
Ingest rate:       1M msg/s x 1 KB avg          = 1 GB/s network write
Replication (RF=3):1 GB/s x 3                   = 3 GB/s cluster disk write
Across 10 brokers: 300 MB/s per broker          (fits NVMe ~2 GB/s sequential write)
Fan-out read (10x):10M msg/s x 1 KB             = 10 GB/s cluster read (served from RAM page cache)
Partition floor:   ~100 MB/s single-leader cap  -> 10 GB/s / 100 MB/s = 100 partitions min
Cluster layout:    200 partitions / 10 brokers  = 20 partitions/broker (2 GB/s ceiling/broker)
7-day retention:   1 GB/s x 604,800 s           = ~605 TB raw -> ~1.8 PB RF=3
With LZ4 (~3x):    ~600 TB physical             = ~60 TB per broker
<10 ms P99 budget: 1 ms linger + 1 ms net + 4 ms page-cache/repl + 2 ms ISR ack + 2 ms poll = ~10 ms
```

**End-to-end trace (`order-123` payment event):**

1. Producer hashes `b"order-123" % 200 -> partition 42`, attaches `(producer_id=7, seq=19)`, and sends a batched frame (`linger.ms=1`) to Broker 3 (leader for partition 42).
2. Broker 3 verifies `seq == expected_seq` (deduping any retry), appends to `/data/order-events-42/00000000000001000001.log` in OS page cache, and updates `log_end_offset`.
3. ISR Followers on Broker 5 and Broker 8 pull the new bytes; once `min.insync.replicas=2` have persisted to their page cache, Broker 3 returns ACK to the producer (`acks=all`).
4. A consumer in `fulfillment-service` polls partition 42 via `sendfile()`, executes `INSERT INTO payments ... ON CONFLICT (message_id) DO NOTHING`, and commits offset `1,000,501` to `__consumer_offsets`.

## 4. Minimal Code / Schema / Execution Pattern

```http
POST /api/v1/topics
Body: { "name": "order-events", "partitions": 200, "replication_factor": 3, "min_insync_replicas": 2 }

GET /api/v1/topics/{topic}/offsets?group_id=fulfillment-service
Response 200: { "partitions": [{ "partition": 0, "committed": 54321, "end": 54400, "lag": 79 }] }
```

```python
from dataclasses import dataclass, field


@dataclass
class IdempotentPartitionLog:
    """Models an append-only Kafka partition with producer sequence deduplication."""

    records: list[tuple[int, bytes, bytes]] = field(default_factory=list)
    last_seq_by_producer: dict[int, int] = field(default_factory=dict)

    def append(self, producer_id: int, seq: int, key: bytes, value: bytes) -> int:
        prev_seq = self.last_seq_by_producer.get(producer_id, -1)
        if seq <= prev_seq:
            # Duplicate retry from network timeout: return existing head offset safely
            return len(self.records) - 1
        if seq != prev_seq + 1:
            raise ValueError(f"Out-of-order sequence {seq} for producer {producer_id} (expected {prev_seq + 1})")
        offset = len(self.records)
        self.records.append((offset, key, value))
        self.last_seq_by_producer[producer_id] = seq
        return offset

    def read_from(self, offset: int, max_records: int = 100) -> list[tuple[int, bytes, bytes]]:
        return self.records[offset : offset + max_records]


def transactional_step(partition_log: IdempotentPartitionLog, producer_id: int, seq: int, msg_id: str, processed_ids: set[str]) -> bool:
    """Shows Kafka append + downstream idempotency key working together."""
    partition_log.append(producer_id, seq, msg_id.encode("utf-8"), b"payment-event")
    if msg_id in processed_ids:
        return False  # Downstream ON CONFLICT DO NOTHING equivalent
    processed_ids.add(msg_id)
    return True
```

## 5. Failure Modes, Tradeoffs & Production Reality

| Failure Mode | Symptom | Root Cause | Fix |
|---|---|---|---|
| Page-cache eviction cliff | All consumers on a broker slow down abruptly | One lagging consumer forces disk reads instead of RAM hits | Alert on consumer lag; throttle catch-up reads or isolate backfill groups |
| Rebalance storm | Consumer lag spikes on every rolling deploy | Stop-the-world classic rebalance + tight `session.timeout.ms` | Use cooperative sticky assignor + static group membership (`group.instance.id`) |
| ISR collapse (`NotEnoughReplicas`) | Producers fail with write errors under `acks=all` | Two of three brokers offline with `min.insync.replicas=2` | Spread replicas across AZ racks; pick unclean election policy deliberately |
| Hot partition skew | One broker hits 100% CPU/NIC while others sit at 15% | Skewed partition key (e.g., `merchant_id` of giant tenant) | Salt hot keys (`key:hash(rand)`) or decouple ordering with sub-partitions |
| Duplicate DB/API writes | External payment executes twice despite Kafka EOS | Mistaking Kafka EOS for end-to-end distributed transactions | Add `message_id` idempotency key (`ON CONFLICT DO NOTHING`) downstream |
| Idle consumers | Adding 20 pods does not drain rising lag | Group has 20 consumers on a 10-partition topic | Provision partitions >= peak expected consumer count from day one |
| Poison message | One bad record blocks a partition forever | Consumer throws before commit and retries the same offset | Bounded retries, then publish to a dead-letter topic and commit past it |
| Metadata overload | Slow controller failovers across clusters | Millions of tiny partitions in legacy ZooKeeper | Migrate to KRaft quorum and cap partitions per broker (< ~4,000) |

Overload deserves its own line. A queue absorbs bursts, but a consumer that is permanently slower than the producers just converts latency into an ever-growing backlog; apply backpressure at the producer (quotas per client id) and size consumers from steady-state throughput, as covered in [Queueing & Tail Latency](../../03-scaling/05-queueing-and-tail-latency.md).

**What breaks first in practice:** lagging consumers falling out of the OS page cache (triggering random disk reads that degrade latency for *healthy* real-time consumers on the same broker) and rebalance storms during deploys—not sequential disk write bandwidth.

## 6. Interview Angles

**[Easy] What are topics, partitions, and consumer groups, and what does committing an offset mean?**
A topic splits into ordered, append-only partitions for parallelism. Within a consumer group, each partition maps to one consumer so consumers share work without duplicates; separate groups maintain independent offsets to consume the same stream. Committing an offset records the last processed position in `__consumer_offsets`—commit *after* processing for at-least-once delivery.
**Cross-questions to expect:** Why pull instead of push? What happens if a consumer crashes before committing its offset?
**Trap:** Committing offsets automatically on poll (`enable.auto.commit=true`) before processing completes, silently dropping failed messages.

**[Medium] How do ISR and `acks=all` ensure durability, why is sequential I/O fast, and how do rebalances work?**
`acks=all` with `min.insync.replicas=2` ensures the leader acknowledges a write only after ISR followers copy it, surviving single-broker crashes without synchronous `fsync()` per message. Sequential appends plus Linux OS page cache and `sendfile()` zero-copy eliminate random seeks and userspace buffer copies. Missed heartbeats trigger a Group Coordinator rebalance across partitions; cooperative sticky assignment avoids stop-the-world pauses.
**Cross-questions to expect:** What happens when 100 consumers join a 10-partition topic? Why can't you freely resize partitions for keyed topics?
**Trap:** Assuming Kafka caches messages inside the JVM heap instead of the OS page cache.

**[Hard] Design end-to-end exactly-once payments, handle `acks=all` broker failure mid-write, and architect multi-region Kafka.**
Enable `enable.idempotence=true` and Kafka transactions (`send_offsets_to_transaction` + `read_committed`) for closed-loop Kafka pipelines, **plus** a downstream idempotency table (`ON CONFLICT DO NOTHING` on `message_id`) because Kafka EOS stops at external boundaries. If a follower dies during an `acks=all` write, the leader shrinks ISR and continues as long as `ISR >= min.insync.replicas`; if the leader dies, KRaft elects an ISR survivor (`unclean.leader.election=false` preserves consistency). Across regions, avoid stretching synchronous Raft/ISR over high-RTT WAN links (which ruins tail latency); run independent regional clusters with async MirrorMaker 2 / Cluster Linking replication for DR, or active-active regional topics partitioned by user home region.
**Cross-questions to expect:** When would you intentionally enable `unclean.leader.election`? How do you handle schema evolution safely?
**Trap:** Claiming Kafka transactions make an external REST call or database charge "exactly-once" without a downstream idempotency key.

## 7. Takeaways & Connections

- Sequential append-only logs + OS page cache + `sendfile()` zero-copy convert random-write bottlenecks into memory-speed streaming.
- Partition count simultaneously caps ordering scope and maximum consumer parallelism; size it carefully up front.
- ISR + `acks=all` + `min.insync.replicas` form a tunable durability-vs-availability dial with an explicit unclean-leader-election fork.
- Kafka EOS applies strictly inside the Kafka boundary; external side effects always require downstream idempotency keys.

Related: [Message Brokers](../../02-building-blocks/04-coordination/01-message-brokers.md), [Queueing & Tail Latency](../../03-scaling/05-queueing-and-tail-latency.md), [Object Storage](object-storage.md), [Kafka Internals](../../04-advanced-topics/03-internals/03-kafka-internals.md), [Replication](../../02-building-blocks/03-data-partitioning/02-replication.md), [Consistency & Conflicts](../../01-foundations/05-advanced-distributed-theory/01-consistency-and-conflicts.md), [Consistent Hashing](../../02-building-blocks/03-data-partitioning/03-consistent-hashing.md), [Consensus Algorithms](../../01-foundations/05-advanced-distributed-theory/02-consensus-algorithms.md), [Distributed Job Scheduler](distributed-job-scheduler.md), [Chat System](chat-system.md). Frameworks: [HLD Template](../../07-interview-templates/01-frameworks/01-hld-template.md), [Capacity Estimation](../../07-interview-templates/02-cheat-sheets/02-capacity-estimation.md), [Trade-offs Cheat Sheet](../../07-interview-templates/02-cheat-sheets/01-trade-offs-cheat-sheet.md).
