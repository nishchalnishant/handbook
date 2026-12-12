---
module: "System Design / Advanced Topics"
topic: "Apache Kafka Internals"
subtopic: "Append-only log, partitions, ISR replication, acks, leader election, compaction, exactly-once"
prerequisites: ["../../02-building-blocks/04-coordination/01-message-brokers.md", "../../02-building-blocks/03-data-partitioning/02-replication.md"]
difficulty: "advanced"
tags: ["kafka", "message-broker", "replication", "isr", "exactly-once", "internals"]
status: "unread"
---

# Apache Kafka Internals

```mermaid
sequenceDiagram
    participant P as "Producer"
    participant L as "Leader (Broker 1)"
    participant F2 as "Follower (Broker 2)"
    participant F3 as "Follower (Broker 3)"
    P->>L: "produce(batch, acks=all)"
    L->>L: "append to active segment (page cache)"
    F2->>L: "fetch"
    F3->>L: "fetch"
    L-->>P: "ack once ISR size >= min.insync.replicas and high watermark advances"
```

## 1. The Problem & Intuition

The [message brokers](../../02-building-blocks/04-coordination/01-message-brokers.md) lesson treats a broker as a black box that decouples producers from consumers; here we open the box for Kafka, whose central trick is to be a replicated, partitioned commit log rather than a queue.

A traditional database handles an update by finding the row and rewriting a page in place: random I/O that tops out at a few hundred operations per second on spinning disks. A broker that must absorb millions of events per second, keep them for days, and let many independent consumers replay them cannot work that way. Kafka's answer is to give up random access entirely. Each partition is an **append-only log**: new messages go at the end, old messages are never modified, and consumers are just integer offsets into the log. Sequential appends reach 100 to 150 MB/s per spindle (far more on SSD), the OS page cache absorbs bursts and serves recent reads, and `sendfile()` zero-copy moves bytes from page cache to the socket without passing through user space. Kafka deliberately caches in the OS page cache rather than the JVM heap, which avoids garbage-collection pauses and keeps the cache warm across broker restarts; producers add batching and batch-level compression to cut network bytes further.

The same log abstraction explains the standard use cases: event streaming and activity tracking (clicks, views, searches), log and metrics aggregation, event sourcing, stream processing (Kafka Streams, ksqlDB), CDC fan-out, and plain async messaging, with Kafka Connect supplying source and sink connectors. Pulsar is the closest alternative: it also offers a replayable log with native multi-tenancy and built-in geo-replication (Kafka uses MirrorMaker), and supports queue-style consumption, whereas RabbitMQ deletes messages after consumption and has no replay.

That design makes throughput cheap, but it moves the hard questions elsewhere: how is the log copied across brokers without losing acknowledged writes, who becomes leader when a broker dies, and how do retries avoid duplicates? Those are what interviews probe.

## 2. First-Principles Mechanics

### Topics, partitions, segments, offsets

A **topic** is split into **partitions**, each an ordered, immutable log on one leader broker with replicas elsewhere. A partition is stored as **segment files** (`00000000000000000000.log` named by base offset) with sparse `.index` (offset to file position) and `.timeindex` files, so a seek is a binary search on the index followed by a short scan. Retention deletes whole segments, which is cheap. Ordering is guaranteed **only within a partition**.

With a message key the producer routes by `hash(key) % num_partitions`, so all events for one key share a partition and keep strict order. Changing the partition count later remaps keys, so size partitions up front.

Defaults worth knowing: `log.segment.bytes` is 1 GiB, so a segment rolls at 1 GiB or `log.roll.hours` (7 days), whichever first; the sparse index adds one entry roughly every `index.interval.bytes` (4 KiB) of log. The active segment is never deleted or compacted, which is why a low-traffic topic with `retention.ms` of one hour can still hold old data until the segment rolls. Brokers do not fsync per message: `log.flush.interval.messages` and `log.flush.interval.ms` are effectively unset, so the OS flushes dirty pages and replication provides durability. Each leader also stamps records with a **leader epoch**, and a follower that restarts truncates its log to the epoch boundary the new leader reports, which prevents divergent logs after fail-over.

On the producer side, throughput comes from batching: records accumulate per partition up to `batch.size` (16 KiB default) or `linger.ms` (0 by default, so raise it to 5 to 20 ms to get real batches), then go out compressed (lz4 or zstd typically cut bytes 3 to 5x on JSON). The broker stores the compressed batch as is, and consumers decompress.

### Consumer groups

Each partition is assigned to exactly one consumer in a group. With `N` partitions, up to `N` consumers work in parallel; extra consumers sit idle. Consumers commit offsets (to the internal `__consumer_offsets` topic) and resume from the committed offset after a restart. Different groups read the same log independently, which is what makes Kafka a replayable log rather than a queue. A **group coordinator** broker tracks membership through heartbeats (`session.timeout.ms`, 45 s by default in recent clients); when members join or leave, partitions are reassigned in a **rebalance**. The classic eager protocol stops every consumer while it happens, cooperative-sticky assignment moves only the affected partitions, and the newer KIP-848 protocol (Kafka 4.0) moves the assignment logic to the broker.

### Replication, ISR and the high watermark

Each partition has one leader and followers that **fetch** from it like consumers. The **ISR** (in-sync replica set) contains replicas caught up within `replica.lag.time.max.ms` (default 30 s in recent versions; older docs say 10 s). Lagging followers leave the ISR and rejoin after catching up. The **high watermark** is the highest offset replicated to all ISR members; consumers only see messages up to it, so a leader crash never exposes data that a new leader lacks.

### acks and min.insync.replicas

| `acks` | Meaning | Durability | Latency |
|---|---|---|---|
| `0` | Fire and forget | Lowest | Lowest |
| `1` | Leader wrote to its local log | Medium (lost if leader dies before followers fetch) | Medium |
| `all` / `-1` | All current ISR members have the message | Highest | Highest |

`acks=all` alone is not enough: if the ISR has shrunk to just the leader, it is equivalent to `acks=1`. `min.insync.replicas` sets the floor; if the ISR is smaller, an `acks=all` produce fails with `NotEnoughReplicasException`, which is deliberate: fail loudly instead of pretending to be durable. Production pattern: `replication.factor=3`, `min.insync.replicas=2`, `acks=all`. One broker can die and writes continue; two dying makes writes fail rather than lose data.

### Leader election and KRaft

Previously a ZooKeeper-elected **controller** picked a new leader from the ISR on broker failure and wrote it to ZooKeeper. In **KRaft** mode a Raft quorum of controller nodes stores cluster metadata (topics, partitions, ISR state) in an internal log, removing ZooKeeper and cutting failover from tens of seconds to a few. The Raft mechanics are covered in [Consensus algorithms](../../01-foundations/05-advanced-distributed-theory/02-consensus-algorithms.md). With `unclean.leader.election.enable=false` (default) only ISR members can lead; setting it to `true` lets a lagging replica win, restoring availability but silently losing the messages it never fetched. Reserve it for metrics-style pipelines.

### Log compaction and tiered storage

Retention is either time/size based (delete old segments) or **compacted**: the cleaner keeps only the latest record per key, and a null value (**tombstone**) deletes the key. Reading a compacted topic from offset 0 rebuilds current state, which is how changelog and CDC topics work ([Change data capture](../../01-foundations/05-advanced-distributed-theory/03-change-data-capture.md)). **Tiered storage** (early access in Kafka 3.6, production-ready from 3.9) offloads older segments to S3/GCS, decoupling retention from broker disk.

### Delivery guarantees and exactly-once

By default delivery is at-least-once: a producer retry after a timeout may write twice. The **idempotent producer** (`enable.idempotence=true`) attaches a producer ID and a per-partition sequence number; the broker drops duplicates of `(PID, partition, sequence)`. This is exactly-once per partition per producer session. The **transactional API** (stable `transactional.id`) makes a write to several partitions plus an offset commit atomic; consumers set `isolation.level=read_committed` to hide aborted or in-flight data.

| Guarantee | Configuration |
|---|---|
| At-most-once | `acks=0`, no retries, or commit offset before processing |
| At-least-once | `acks=all`, retries, commit offset after processing |
| Exactly-once | idempotence + transactions + `read_committed` |

## 3. Worked Numerical / Trace Example

### Partition sizing and storage

Requirement: 100,000 messages/s at 1 KB each, 7-day retention, replication factor 3.

```text
Ingest rate           : 100,000 x 1 KB                = 100 MB/s
Per-partition budget  : ~10 MB/s producer (rule of thumb, measure your own)
Partitions (produce)  : 100 / 10                      = 10
Consumer side         : if one consumer handles 5 MB/s -> 100 / 5 = 20 partitions
Choose                : max(10, 20) = 20, which also leaves 2x headroom on produce

Replication traffic   : leader receives 100 MB/s; 2 followers fetch -> 200 MB/s extra egress
Cluster disk writes   : 100 x 3                       = 300 MB/s
Storage for 7 days    : 100 MB/s x 86,400 x 7         = 60,480,000 MB = 60.48 TB
With RF=3             : 60.48 x 3                     = 181.4 TB
On 6 brokers          : 181.4 / 6                     = 30.2 TB each (plan for 70% fill -> ~43 TB disks)
```

Partitions: 20 partitions x RF 3 = 60 replicas, 10 per broker on 6 brokers.

### Acknowledgement trace with `acks=all`, `min.insync.replicas=2`

```text
t0  ISR = {B1(leader), B2, B3}. Producer sends batch -> B1 appends at offsets 100-109.
t1  B2 fetches, now has up to 109. B3 is slow.
t2  High watermark = min(LEO of ISR) = 99 until B3 catches up.
t3  B3 exceeds replica.lag.time.max.ms -> ISR = {B1, B2}. HW advances to 109. Producer acked.
t4  B2 dies. ISR = {B1}, size 1 < min.insync.replicas 2 -> new produce fails with
    NotEnoughReplicasException. No silent loss; consumers still read up to HW 109.
t5  B1 dies (ISR was {B1}). With unclean election off, partition is OFFLINE until B1 returns.
    With unclean on, B3 (missing 100-109) becomes leader and those 10 messages are lost.
```

## 4. Minimal Code / Config / Execution Pattern

```bash
# Durable topic: 20 partitions, RF 3, no unclean election, 7-day retention
kafka-topics.sh --bootstrap-server broker1:9092 --create --topic payments \
  --partitions 20 --replication-factor 3 \
  --config min.insync.replicas=2 \
  --config unclean.leader.election.enable=false \
  --config retention.ms=604800000

# Compacted changelog topic
kafka-topics.sh --bootstrap-server broker1:9092 --create --topic user-state \
  --partitions 6 --replication-factor 3 --config cleanup.policy=compact
```

Transactional consume-transform-produce loop with `confluent_kafka`:

```python
from confluent_kafka import Consumer, Producer, TopicPartition

consumer = Consumer({
    "bootstrap.servers": "broker1:9092",
    "group.id": "enricher",
    "enable.auto.commit": False,
    "isolation.level": "read_committed",
})
consumer.subscribe(["input"])

producer = Producer({
    "bootstrap.servers": "broker1:9092",
    "transactional.id": "enricher-1",   # stable across restarts
    "enable.idempotence": True,
    "acks": "all",
})
producer.init_transactions()

while True:
    msg = consumer.poll(1.0)
    if msg is None or msg.error():
        continue
    producer.begin_transaction()
    try:
        producer.produce("output", key=msg.key(), value=msg.value())
        offsets = [TopicPartition(msg.topic(), msg.partition(), msg.offset() + 1)]
        producer.send_offsets_to_transaction(offsets, consumer.consumer_group_metadata())
        producer.commit_transaction()
    except Exception:
        producer.abort_transaction()
```

## 5. Failure Modes, Tradeoffs & Reality

| Failure Mode | Symptom | Root Cause | Fix |
|---|---|---|---|
| Acked data lost | Messages missing after leader crash | `acks=1`, or `acks=all` with `min.insync.replicas=1`, or unclean election | `acks=all`, `min.insync.replicas=2`, unclean election off |
| Producer errors during broker loss | `NotEnoughReplicasException` | ISR below `min.insync.replicas` | Intended: restore brokers; retry with backoff |
| Idle consumers | Group throughput flat after scaling out | Consumers exceed partition count | Add partitions (plan key remapping) |
| Hot partition | One consumer lags, others idle | Skewed key distribution | Salt or composite keys, better partitioner |
| Rebalance storms | Pauses, duplicate processing | Slow `poll`, session timeouts | Cooperative rebalancing, tune `max.poll.interval.ms`, static membership |
| Duplicates downstream | Same event processed twice | At-least-once retry or crash before offset commit | Idempotent producer, transactions, idempotent consumers |
| Order broken | Events for one entity processed out of order | Multiple partitions, or retries with `max.in.flight` greater than 5 without idempotence | Key by entity, enable idempotence |

What breaks first in practice is rarely the broker disk; it is consumer lag from skewed keys or slow processing, followed by rebalance storms, and, for durability, misconfigured `acks`/`min.insync.replicas`. Under-replicated partitions and ISR shrink/expand churn are the early-warning metrics.

## 6. Interview Angles

**[Easy] Why is Kafka fast?**
Sequential appends to a partition log, page-cache buffering with batched flushes, zero-copy `sendfile()` to consumers, batching and compression on the producer, and partitioning for horizontal parallelism.
**Cross-questions to expect:** Why does sequential I/O matter on SSD? What is the page cache's role in durability?
**Trap:** Saying Kafka fsyncs every message; it relies on replication for durability, not per-message fsync.

**[Medium] A producer uses `acks=all`. Is data guaranteed not to be lost?**
No. `acks=all` waits for the current ISR; if `min.insync.replicas` is 1 and the ISR shrank to just the leader, it equals `acks=1`. You need `acks=all`, `min.insync.replicas>=2`, replication factor 3, and unclean election disabled.
**Cross-questions to expect:** What happens when ISR < min.insync.replicas? What is the high watermark?
**Trap:** Believing `acks=all` means all replicas rather than all in-sync replicas.

**[Hard] Design 1M events/s where all events for a user are processed in order; how do you get exactly-once?**
Partition by `user_id` so a user maps to one partition (order is per partition), size partitions from per-partition throughput (about 1 GB/s / 10 MB/s = 100, then headroom), one consumer per partition. For exactly-once in a consume-transform-produce pipeline use idempotent producers plus transactions that commit output and offsets atomically, with `read_committed` consumers. Side effects outside Kafka still need idempotent keys.
**Cross-questions to expect:** What if one user is hot? What happens on a zombie producer (fencing via epoch on `transactional.id`)? What does adding partitions do to ordering?
**Trap:** Claiming exactly-once extends to external databases without idempotency or an outbox ([Outbox pattern](../../09-patterns/README.md)).

**[Medium] How long does leader failover take, and what are the trade-offs?**
With ZooKeeper, tens of seconds (controller election plus metadata propagation); with KRaft, a few seconds. Unclean election shortens unavailability at the cost of data loss; the default only elects ISR members.
**Cross-questions to expect:** Where is ISR state stored? How does KRaft use Raft?
**Trap:** Quoting failover times as constants; they depend on cluster size and timeouts.

## 7. Takeaways & Connections

- The log is the abstraction: append-only partitions, offsets as consumer state, retention by segment deletion.
- Durability is a triple: `acks=all` + `min.insync.replicas=2` + RF 3 (plus unclean election off).
- Ordering is per partition; partition count is a throughput and parallelism ceiling.
- Exactly-once = idempotent producer + transactions + `read_committed`; it stops at Kafka's boundary.
- Sizing: ingest rate / per-partition budget for partitions; rate x retention x RF for disk.

Related: [Message brokers](../../02-building-blocks/04-coordination/01-message-brokers.md), [Replication](../../02-building-blocks/03-data-partitioning/02-replication.md), [Consensus algorithms](../../01-foundations/05-advanced-distributed-theory/02-consensus-algorithms.md), [Change data capture](../../01-foundations/05-advanced-distributed-theory/03-change-data-capture.md), [Stream vs batch](12-stream-vs-batch.md), [ZooKeeper internals](10-zookeeper-internals.md).

Applied in: [Ad click aggregator](../../05-hld-problems/03-hard/ad-click-aggregator.md), [Distributed message queue](../../05-hld-problems/03-hard/distributed-message-queue.md).
