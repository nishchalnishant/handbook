---
module: "System Design / HLD Problems"
topic: "Distributed Unique ID Generator"
subtopic: "Snowflake 64-bit bit layout, UUIDv4 vs UUIDv7 vs ULID, machine ID registration, and clock monotonicity"
prerequisites: ["../../02-building-blocks/04-coordination/02-distributed-locks.md", "../../04-advanced-topics/03-internals/10-zookeeper-internals.md"]
difficulty: "easy"
tags: ["hld", "unique-id-generator", "snowflake", "uuid-v7", "ulid", "distributed-id-generation"]
status: "unread"
---

# Design a Unique ID Generator

```mermaid
flowchart LR
    APP["App Server (Embedded SDK)"] --> CLK["Monotonic Clock (41-bit ms since epoch)"]
    APP --> MID["Node Registry (5-bit DC + 5-bit Machine)"]
    APP --> SEQ["Local Sequence (12-bit, 0-4095/ms)"]
    CLK -->|"wait if seq == 0"| PACK["Pack 64-bit Snowflake ID"]
    CLK -->|"clock < last_ts: reject/wait"| ERR["Refuse Duplicate ID"]
    MID --> PACK
    SEQ --> PACK
    ZK["ZooKeeper / etcd (startup lease)"] -.->|"assign once"| MID
    PACK --> DB[("Target DB (BIGINT PK, right-edge B-tree)")]
```

## 1. The Problem & Intuition

Asked at Amazon, Twitter, Uber, and LinkedIn. Locks and leases (see [Distributed Locks](../../02-building-blocks/04-coordination/02-distributed-locks.md)) coordinate access to shared state, but an ID generator must do the opposite and avoid coordination on the hot path. Distributed databases, event pipelines, and order systems need globally unique primary keys generated across hundreds of application servers without calling a central coordinator on every write.

**Clarifying scope and functional requirements:** generate globally unique 64-bit numeric identifiers (`BIGINT`) that are roughly time-sortable (later IDs sort after earlier IDs), sustain at least 10,000 IDs/s per node, and complete generation in under 1 ms.

**Non-functional requirements:**

- Zero central bottleneck: every node generates IDs locally without a per-ID network lock or RPC.
- High availability: no single point of failure; losing a coordinator does not stop live nodes from issuing IDs.
- K-monotonicity: IDs issued within a single node are strictly increasing; IDs across nodes are approximately time-ordered.
- Compactness: fit inside 64 bits so primary keys and secondary indexes stay half the footprint of 128-bit UUIDs.

**Why the naive design breaks.** Calling `random()` collides under the birthday paradox long before billions of rows. A single database `AUTO_INCREMENT` column serializes all writes through one primary node and leaks business volume to competitors. Random 128-bit UUIDv4 eliminates coordination, but random bits scatter inserts across every leaf page of a clustered B-tree index, causing constant page splits, cache misses, and write amplification while doubling key storage.

## 2. First-Principles Mechanics

### Snowflake bit partitioning and B-tree locality

Twitter Snowflake solves coordination and index locality with a single 64-bit integer layout:

| Bits | Field | Range | Purpose |
|---|---|---|---|
| 1 | Sign bit | `0` | Kept `0` so the value is always a non-negative signed 64-bit integer |
| 41 | Timestamp | 0 to 2^41 - 1 (~69.7 years) | Milliseconds since a custom epoch (e.g., `2024-01-01T00:00:00Z`) |
| 5 | Datacenter ID | 0 to 31 | Isolates up to 32 datacenters |
| 5 | Machine ID | 0 to 31 | Isolates up to 32 workers per datacenter |
| 12 | Sequence | 0 to 4,095 | Differentiates up to 4,096 IDs per ms per machine |

Placing the timestamp in the most significant bits makes Snowflake IDs **k-sortable**: inserts arrive sequentially at the right edge of a B-tree index instead of fragmenting random pages. Placing datacenter and machine IDs in the middle bits guarantees uniqueness across nodes without runtime communication. The 12-bit sequence caps single-node throughput at 4,096 IDs/ms; when it wraps to `0` within the same millisecond, the generator spins until the next millisecond rather than risking a collision.

### Alternatives compared

| Scheme | Width | Coordination | Sortable | B-Tree Impact | Best Use Case |
|---|---|---|---|---|---|
| Snowflake | 64-bit int | Startup lease only | Yes (ms precision) | Append-mostly right edge | Internal PKs, high-throughput OLTP |
| UUIDv4 | 128-bit | None | No (random) | Severe page splits | External correlation/trace tokens |
| UUIDv7 (RFC 9562) | 128-bit | None | Yes (48-bit ms prefix) | Append-mostly right edge | Cross-system keys needing 128-bit portability |
| ULID | 128-bit (Base32) | None | Yes (48-bit ms + monotonic) | Append-mostly | URL-safe, case-insensitive sortable IDs |
| DB `AUTO_INCREMENT` | 64-bit int | Every write (single primary) | Strict | Pure append | Low-scale single-node apps |
| Ticket server | 64-bit int | Batch fetch (e.g., 1,000 IDs) | Approximate | Append-mostly | Simple multi-server apps (40–10K writes/s) |

The modern decision axis is no longer "UUID vs auto-increment": UUIDv7 (RFC 9562) fixes UUIDv4's B-tree fragmentation by placing a 48-bit millisecond timestamp in the high bits. Choose 64-bit Snowflake when you control the schema and want minimal index size, and UUIDv7 when cross-system portability forces 128 bits.

### Machine ID assignment and bit re-partitioning

Nodes register once at startup against ZooKeeper or etcd (using ephemeral sequential nodes or time-bounded leases) to claim a unique `(datacenter_id, machine_id)` pair, and cache it locally. If your topology has 4 datacenters with 256 machines each—or 1,024 containers in one cloud region—simply re-slice the 10 worker bits (e.g., 2 datacenter bits + 8 machine bits, or 10 flat machine bits) because the total `10` worker bits is a deployment constant, not a protocol limit.

### Clock synchronization and monotonicity

Snowflake's uniqueness rests on one invariant: a node's timestamp must never repeat with a reset sequence. Standard wall clocks adjusted via NTP can step backward, creating duplicate IDs silently.

```text
if now < last_timestamp:
    drift = last_timestamp - now
    option 1 (safe):  raise ClockBackwardError / fail fast
    option 2 (small): busy-wait if drift <= 5 ms until now >= last_timestamp
    option 3 (root):  read CLOCK_MONOTONIC (NTP slews rate, never steps back)
```

Read elapsed time from a hardware-backed monotonic clock (`CLOCK_MONOTONIC` via `vDSO` on modern Linux VMs) anchored to wall time at process boot. NTP *slews* a monotonic clock by adjusting tick frequency rather than jumping backward. Backward jumps then only occur on VM live-migration pause/resume, where detecting `now < last_timestamp` and refusing or waiting prevents silent duplicate keys.

Anchoring to a monotonic clock protects a running process, not a restarted one. After a crash, the new process re-reads wall time, which may sit behind the last timestamp the old process issued if the wall clock was stepped back in between. Persist a coarse high-water mark (for example, write `last_timestamp` to local disk or the lease record every second) and, on boot, wait until wall time passes it before issuing anything. Instagram took a different route: each Postgres logical shard generates its own IDs inside the database with a PL/pgSQL function (41 bits of milliseconds, 13 bits of shard ID, 10 bits of a per-table sequence mod 1024), which removes the separate worker-ID registry entirely. Flickr's ticket servers used two MySQL boxes handing out odd and even `AUTO_INCREMENT` values, which is the batch-lease idea in [URL Shortener](url-shortener.md) taken to its simplest form.

The runnable version of all of this (Snowflake with backward-clock handling, UUIDv4/v7, ULID, Base62) is in [Lab 09](../../labs/09_id_generation.py); note the lab uses a flat 10-bit worker field, equivalent to the 5+5 split here.

### Epoch exhaustion (69-year horizon)

A 41-bit millisecond counter spans `2^41 / (1000 * 86400 * 365.25) = 69.73` years from the chosen custom epoch. Before overflow, teams migrate by either reclaiming a reserved bit (reducing sequence or worker bits), encoding an epoch generation tag in metadata, or migrating new tables to 128-bit UUIDv7.

## 3. Worked Numerical / Trace Example

```text
Timestamp field:   41 bits -> 2^41 ms = 2,199,023,255,552 ms = 69.73 years
Cluster ceiling:   32 DCs x 32 machines/DC x 4,096 IDs/ms = 4,194,304 IDs/ms (~4.19B IDs/s)
Per-node ceiling:  4,096 IDs/ms = 4,096,000 IDs/s (about 400x above the 10K/s requirement)
Index savings:     1B rows x 8 bytes (Snowflake) = 8 GB PK vs 16 GB PK (UUIDv4/v7)
                   Plus append-only inserts instead of random-page splits (UUIDv4)
```

**Bitwise trace:** Suppose `EPOCH = 1704067200000` (`2024-01-01T00:00:00Z`), `datacenter_id = 3`, `machine_id = 17`, `sequence = 42`, and `now = 1704067205123` (5,123 ms after epoch).

1. Delta timestamp: `1704067205123 - 1704067200000 = 5123` (`0x1403`).
2. Shift each field into its slot:
   - `(5123 << 22) = 21,487,419,392`
   - `(3 << 17)    = 393,216`
   - `(17 << 12)   = 69,632`
   - `42           = 42`
3. Bitwise OR: `21487419392 | 393216 | 69632 | 42 = 21487882282`.
4. Next request in the exact same millisecond increments `sequence` to `43` -> `21487882283`. If 4,096 requests hit in millisecond `5123`, `sequence` wraps to `0` and the thread blocks until `now` reaches `5124`.
5. Decoding back: `(id >> 22) + EPOCH = 1704067205123`, `(id >> 17) & 0x1F = 3`, `(id >> 12) & 0x1F = 17`, `id & 0xFFF = 42`.

## 4. Minimal Code / Schema / Execution Pattern

Embed Snowflake as an in-process SDK rather than an RPC hop; expose HTTP only if legacy polyglot services cannot import the library.

```http
GET /id
Response 200: { "id": 21487882282 }

GET /ids?count=100
Response 200: { "ids": [21487882282, 21487882283] }
```

```python
import threading
import time


class SnowflakeGenerator:
    EPOCH = 1704067200000  # 2024-01-01T00:00:00Z in ms
    MACHINE_ID_BITS = 5
    DATACENTER_ID_BITS = 5
    SEQUENCE_BITS = 12

    MAX_MACHINE_ID = (1 << MACHINE_ID_BITS) - 1
    MAX_DATACENTER_ID = (1 << DATACENTER_ID_BITS) - 1
    MAX_SEQUENCE = (1 << SEQUENCE_BITS) - 1

    MACHINE_ID_SHIFT = SEQUENCE_BITS
    DATACENTER_ID_SHIFT = SEQUENCE_BITS + MACHINE_ID_BITS
    TIMESTAMP_SHIFT = DATACENTER_ID_SHIFT + DATACENTER_ID_BITS

    def __init__(self, datacenter_id: int, machine_id: int) -> None:
        if not (0 <= datacenter_id <= self.MAX_DATACENTER_ID):
            raise ValueError(f"datacenter_id must be 0..{self.MAX_DATACENTER_ID}")
        if not (0 <= machine_id <= self.MAX_MACHINE_ID):
            raise ValueError(f"machine_id must be 0..{self.MAX_MACHINE_ID}")
        self.datacenter_id = datacenter_id
        self.machine_id = machine_id
        self.sequence = 0
        self.last_timestamp = -1
        self.lock = threading.Lock()
        self._boot_wall_ms = int(time.time() * 1000)
        self._boot_mono_ns = time.monotonic_ns()

    def _current_ms(self) -> int:
        elapsed_ms = (time.monotonic_ns() - self._boot_mono_ns) // 1_000_000
        return self._boot_wall_ms + elapsed_ms

    def _wait_next_ms(self, last_ts: int) -> int:
        now = self._current_ms()
        while now <= last_ts:
            time.sleep(0.0001)
            now = self._current_ms()
        return now

    def next_id(self) -> int:
        with self.lock:
            now = self._current_ms()
            if now < self.last_timestamp:
                drift = self.last_timestamp - now
                raise RuntimeError(f"Clock moved backwards by {drift} ms")

            if now == self.last_timestamp:
                self.sequence = (self.sequence + 1) & self.MAX_SEQUENCE
                if self.sequence == 0:
                    now = self._wait_next_ms(self.last_timestamp)
            else:
                self.sequence = 0

            self.last_timestamp = now
            return (
                ((now - self.EPOCH) << self.TIMESTAMP_SHIFT)
                | (self.datacenter_id << self.DATACENTER_ID_SHIFT)
                | (self.machine_id << self.MACHINE_ID_SHIFT)
                | self.sequence
            )
```

Notice `_current_ms()` anchors `time.time()` once at startup and advances via `time.monotonic_ns()`, preventing NTP backward steps from triggering duplicate IDs mid-process.

## 5. Failure Modes, Tradeoffs & Production Reality

| Failure Mode | Symptom | Root Cause | Fix |
|---|---|---|---|
| Backward clock jump | Duplicate primary key errors or `ClockBackwardError` | Wall clock stepped back by NTP or VM pause/resume | Use `CLOCK_MONOTONIC` anchored at boot; wait <= 5 ms or fail fast |
| Duplicate `machine_id` | Rare collisions under identical millisecond bursts | Two containers assigned same worker ID from static config | Lease worker IDs via ZooKeeper/etcd ephemeral nodes with TTL |
| Sequence exhaustion | Sudden 1 ms latency spikes | > 4,096 IDs/ms requested on one node | Spin-wait to next ms, shard workload across workers, or borrow bit from machine ID |
| B-tree fragmentation | High disk IOPS and bloated indexes | Defaulting to random UUIDv4 as clustered PK | Use 64-bit Snowflake or 128-bit time-prefixed UUIDv7 |
| Worker bit exhaustion | Autoscaling pods fail to register | Fixed 5+5 split allows only 32 machines per DC | Re-slice the 10 worker bits (e.g., 2 DC + 8 machine) or use 128-bit UUIDv7 |
| Restart after clock step-back | Duplicates right after a deploy or crash loop | New process trusts wall time that is behind the last issued timestamp | Persist a timestamp high-water mark, refuse to issue until wall time passes it |
| Business volume leak | Competitors infer daily order counts | Exposing sequential DB `AUTO_INCREMENT` externally | Use Snowflake (masks volume behind ms/worker bits) or encrypt/encode IDs |

**What breaks first in practice:** `machine_id` assignment collisions during rapid container autoscaling and backward clock jumps across VM live migrations—never CPU cost of bitwise packing. If an orchestrator clones pods with overlapping environment-variable worker IDs, two nodes emit identical IDs within milliseconds.

## 6. Interview Angles

**[Easy] Why can't you use `random()` or database `AUTO_INCREMENT`, and why does sortability matter?**
`random()` collides via the birthday paradox and gives no order. `AUTO_INCREMENT` creates a single-primary write bottleneck and leaks business metrics. Unsorted random keys like UUIDv4 scatter inserts across B-tree pages, causing continuous page splits and cache misses; roughly time-sorted keys append to the right edge of the index.
**Cross-questions to expect:** How big is a Snowflake ID vs a UUID? Why is an in-process SDK better than an HTTP ID service?
**Trap:** Claiming UUIDv4 never hurts database performance because it has no coordination cost.

**[Medium] Walk through the Snowflake bit layout, sequence overflow, and coordination-free machine ID assignment.**
64 bits = 1 sign + 41 timestamp ms (69.7 years from custom epoch) + 5 datacenter + 5 machine + 12 sequence, yielding 4,096 IDs/ms/node (~4.19B IDs/s across 1,024 nodes). If sequence hits 4,096 in one millisecond, the node blocks until the next millisecond. Each node claims a unique worker ID once at startup from ZooKeeper/etcd via a lease, so zero coordination happens on the hot path.
**Cross-questions to expect:** How would you support 1,024 machines in one datacenter? What happens if ZooKeeper goes down while nodes are running?
**Trap:** Returning to sequence `0` within the same millisecond on overflow, which immediately generates a duplicate ID.

**[Hard] How do you eliminate backward clock jumps, compare Snowflake vs UUIDv7 vs ULID, and plan for the 69-year epoch rollover?**
Anchor to `CLOCK_MONOTONIC` (which NTP slews in rate rather than stepping backward) and refuse/spin-wait on VM pause-resume drift so duplicates are structurally impossible. Choose Snowflake when you own the key space and want 64-bit B-tree efficiency; choose UUIDv7 (RFC 9562) when cross-system APIs require standard 128-bit UUIDs with B-tree locality; choose ULID for 26-char Base32 URL-friendly sortable strings. For epoch rollover, reserve a version/epoch bit or migrate schemas to UUIDv7 well before year 69.
**Cross-questions to expect:** What happens to JavaScript clients parsing 64-bit integers (`Number.MAX_SAFE_INTEGER` is 53 bits)? How do you prevent a node with a stale lease from colliding after a network partition?
**Trap:** Returning raw 64-bit integers in JSON to browser clients without serializing as strings, silently truncating the low sequence bits in JS.

## 7. Takeaways & Connections

- Bit placement is architectural: timestamp in high bits buys B-tree right-edge locality; worker bits eliminate runtime coordination.
- Clock monotonicity is a correctness invariant, not a minor edge case—use `CLOCK_MONOTONIC` and fail fast on backward drift.
- UUIDv7 solves UUIDv4's random-index pathology when 128-bit portability is required; Snowflake wins when 64-bit compactness matters.
- Machine IDs still need startup/lease coordination (etcd/ZooKeeper) or hardware-derived deterministic slots so autoscaling cannot double-assign a worker ID.

Run it: [Lab 09: ID generation](../../labs/09_id_generation.py). Related: [Consistent Hashing](../../02-building-blocks/03-data-partitioning/03-consistent-hashing.md), [Distributed Locks](../../02-building-blocks/04-coordination/02-distributed-locks.md), [ZooKeeper Internals](../../04-advanced-topics/03-internals/10-zookeeper-internals.md), [Consensus Algorithms](../../01-foundations/05-advanced-distributed-theory/02-consensus-algorithms.md), [Sharding](../../02-building-blocks/03-data-partitioning/01-sharding.md), [URL Shortener](url-shortener.md), [Distributed Job Scheduler](../03-hard/distributed-job-scheduler.md). Frameworks: [HLD Template](../../07-interview-templates/01-frameworks/01-hld-template.md), [Capacity Estimation](../../07-interview-templates/02-cheat-sheets/02-capacity-estimation.md), [Trade-offs Cheat Sheet](../../07-interview-templates/02-cheat-sheets/01-trade-offs-cheat-sheet.md).
