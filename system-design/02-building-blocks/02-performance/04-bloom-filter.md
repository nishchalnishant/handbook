---
module: "System Design / Building Blocks"
topic: "Bloom Filter"
subtopic: "Probabilistic set membership, sizing math (m, k, p), counting/scalable/cuckoo variants"
prerequisites: ["01-caching-layer.md"]
difficulty: "intermediate"
tags: ["bloom-filter", "probabilistic-data-structures", "false-positive", "cuckoo-filter", "lsm-tree"]
status: "unread"
---

# Bloom Filter

```mermaid
flowchart LR
    Q["Lookup(item)"] --> B["Bloom Filter (RAM bit array)"]
    B -->|"Definitely not"| N["Skip expensive lookup"]
    B -->|"Probably yes"| D["Check DB / disk to confirm"]
```

## 1. The Problem & Intuition

You are building a signup flow and must check whether a username is taken among 1 billion registered names. Querying the database on every keystroke is too slow and too costly. Holding all 1 billion strings in a Redis hash set (about 30 GB of RAM) is expensive. Most lookups are for names that do not exist, so what you really need is a cheap way to say "definitely not here" and only pay the slow path for the rare "maybe".

A Bloom filter is exactly that. It is a probabilistic set that trades a small, tunable chance of a false positive for enormous space savings, and it never produces a false negative. The mental model is a wall of light switches, all off. To add "Alice", hash it to a few switch numbers (say 2 and 5) and flip them on. To add "Bob" (5 and 8), flip 8 as well. To ask about "Charlie" (3 and 7), look at the switches: if any is off, Charlie was definitely never added. To ask about "Dave" (2 and 8), both happen to be on because of Alice and Bob, so the answer is "probably yes", and that is a false positive. The filter stores only bits, never the items, which is why it is so small.

## 2. First-Principles Mechanics

A filter is a bit array of `m` bits plus `k` independent hash functions, sized for `n` expected items.

- **Add:** compute `k` positions and set those bits to 1.
- **Query:** compute the same `k` positions. If any bit is 0, the item is definitely absent. If all are 1, it is probably present.
- **No deletion:** a bit may be shared by many items, so clearing it would erase others.
- **No false negatives:** an added item always has all its bits set; bits are never cleared.

### Sizing math

After inserting `n` items, a given bit is still 0 with probability about `e^(-kn/m)`, so the false-positive probability is:

```text
p ~= (1 - e^(-k*n/m))^k
optimal k = (m/n) * ln 2  ~= 0.693 * (m/n)
bits needed m = -n * ln(p) / (ln 2)^2
bits per element m/n = -ln(p) / (ln 2)^2
```

Memorize these anchors: about 9.6 bits per element for 1% false positives (k=7), 14.4 for 0.1% (k=10), 19.2 for 0.01%. Each extra order of magnitude of accuracy costs only about 4.8 more bits per element: accuracy is logarithmic in space.

The cost of a false positive is not corruption but a wasted fallback (one extra DB query or disk seek), so tune `p` against the fallback cost.

The Bloom filter answers one question (is this item in the set?). Related questions have their own structures: "how many times has this item occurred?" is a count-min sketch, and "how many distinct items have I seen?" is HyperLogLog. Both are covered in [Probabilistic Data Structures](05-probabilistic-data-structures.md).

In practice, `k` hash functions are simulated from two hashes using `h_i = h1 + i * h2` (Kirsch-Mitzenmacher double hashing) with no loss in asymptotic false-positive rate.

### Variants

| Variant | Adds | Use when |
|---|---|---|
| **Counting Bloom filter** | Small counters instead of bits | Deletions needed (about 4x memory) |
| **Scalable Bloom filter** | Chain of filters that grows | `n` unknown or unbounded |
| **Cuckoo filter** | Fingerprints in a cuckoo hash table | Deletions plus better space at low false-positive rates (below roughly 3%) |
| **Quotient filter** | Cache-friendly, mergeable, resizable | Disk/SSD-resident sets |

Use cases: Chrome checks a few-MB local filter of malicious URLs before asking Google's servers; recommendation feeds keep a per-user filter of already-seen articles; Cassandra and RocksDB keep a per-SSTable filter so a read for an absent key skips disk; web crawlers dedupe URLs; and caches use one to stop [penetration](01-caching-layer.md) (queries for nonexistent keys).

## 3. Worked Numerical / Trace Example

### Sizing 1 billion usernames

`n = 1,000,000,000`.

- At `p = 1%`: `ln(0.01) = -4.605`, `(ln 2)^2 = 0.4805`, so `m/n = 4.605 / 0.4805 = 9.585` bits. `m = 9.585e9` bits `= 1.198e9` bytes, about 1.2 GB (versus about 30 GB for the strings). `k = 0.693 x 9.585 = 6.64`, round to 7.
- At `p = 0.1%`: `ln(0.001) = -6.908`, `m/n = 14.38` bits, `m` about 1.8 GB, `k = 9.97`, round to 10.
- Going from 1% to 0.1% costs 1.5x the memory, not 10x.

### Small checked example

`n = 1,000`, `p = 1%`: `m = ceil(1000 x 9.585) = 9,586` bits (about 1.2 KB), `k = 7`. Check the formula: `kn/m = 7000/9586 = 0.730`, `e^-0.730 = 0.482`, `(1 - 0.482)^7 = 0.518^7 = 0.0100`, about 1%. Running the code in section 4 with 1,000 inserted items and 100,000 absent probes measured 0.97% false positives, and every inserted item was found (no false negatives).

### Why the optimum is k = (m/n) ln 2

Each of the `k` hashes is a chance to find a zero bit and prove absence, so more hashes help, but each insert also sets more bits, which raises the fraction of ones. Write the false-positive rate as `p = (1 - e^(-kn/m))^k`; its minimum over `k` is where the fraction of set bits is exactly one half. Check with `m/n = 9.585`: at `k = 7` the rate is 1.00%, at `k = 5` it is `(1 - e^(-0.522))^5 = 0.407^5 = 1.1%`, and at `k = 10` it is `(1 - e^(-1.043))^10 = 0.647^10 = 1.3%`. Both sides of the optimum are worse, but the curve is flat near the minimum, so rounding `k` is harmless.

### Saturation

Insert 10,000 items into that 1,000-item filter (10x over capacity): `kn/m = 70,000/9,586 = 7.3`, `e^-7.3 = 0.0007`, so nearly every bit is 1 and `p` approaches `(0.9993)^7`, about 99.5%. The filter says "probably yes" to everything and saves nothing. Size for peak `n`.

### System-level trade

Cassandra read for a key absent from an SSTable: without a filter, one disk seek per SSTable. With a 1% filter, 99% of those seeks vanish and 1% waste one seek: a large win for roughly 10 bits per key.

## 4. Minimal Code / Config / Execution Pattern

```python
import hashlib
import math


class BloomFilter:
    def __init__(self, n: int, p: float):
        self.m = math.ceil(-n * math.log(p) / (math.log(2) ** 2))
        self.k = max(1, round(self.m / n * math.log(2)))
        self.bits = bytearray((self.m + 7) // 8)

    def _positions(self, item: str):
        d = hashlib.blake2b(item.encode(), digest_size=16).digest()
        h1 = int.from_bytes(d[:8], "big")
        h2 = int.from_bytes(d[8:], "big") | 1
        return [(h1 + i * h2) % self.m for i in range(self.k)]

    def add(self, item: str) -> None:
        for pos in self._positions(item):
            self.bits[pos >> 3] |= 1 << (pos & 7)

    def might_contain(self, item: str) -> bool:
        return all(self.bits[pos >> 3] & (1 << (pos & 7)) for pos in self._positions(item))
```

Typical lookup flow for the username example:

```python
def username_taken(name: str, bloom: BloomFilter, db) -> bool:
    if not bloom.might_contain(name):
        return False                 # definitely not taken: zero DB queries
    return db.exists(name)           # probably taken: confirm with the source of truth
```

A runnable version that measures the false-positive rate empirically is in [Lab 05: Probabilistic Structures](../../labs/05_probabilistic_structures.py).

Redis offers filters natively through the RedisBloom module (`BF.RESERVE users 0.01 1000000000`, `BF.ADD`, `BF.EXISTS`).

## 5. Failure Modes, Tradeoffs & Reality

| Failure Mode | Symptom | Root Cause | Fix |
|---|---|---|---|
| Saturation | False-positive rate creeps toward 100% | More items inserted than the `n` it was sized for | Size for peak `n`; scalable Bloom filter; periodic rebuild |
| Wrong `k` | Higher false positives than predicted | Guessed hash count | Use `k = 0.693 x m/n` |
| Need to delete | Stale entries stay forever | Standard filters cannot remove | Counting Bloom filter or cuckoo filter; or rebuild periodically |
| Trusting "probably yes" | Wrong rejection or action | Skipped the confirmation step | Always verify positives against source of truth |
| Weak hash | Clustering, higher false positives | Correlated hash functions | Use a well-mixed hash with double hashing |
| Lost on restart | Cold filter, wrong answers | In-memory only, not persisted | Persist the bit array, rebuild from the store at startup |

What breaks first in practice: capacity. Growth in `n` quietly degrades the false-positive rate, and nobody notices because correctness is preserved (the fallback still answers) while the savings evaporate. Monitor fill ratio (fraction of bits set; around 50% is the design point) rather than waiting for load to climb.

## 6. Interview Angles

**[Easy] What is a Bloom filter and when do you use it?**
A space-efficient probabilistic set that answers "definitely not" or "probably yes". Use it to cheaply skip expensive lookups against huge datasets when most queries are for absent items.

**Cross-questions to expect:** Can it return false negatives? Where is it used in real systems?

**Trap:** Saying it can be wrong in either direction; it only has false positives.

**[Medium] How would you remove an item?**
You cannot from a standard filter, because bits are shared across items. Use a counting Bloom filter (counters, about 4x memory) or, better at low false-positive rates, a cuckoo filter that stores fingerprints and supports deletion.

**Cross-questions to expect:** What happens if a counter overflows? Why are cuckoo filters smaller?

**Trap:** Suggesting you can just clear the item's bits.

**[Hard] Size a filter for 1B items at 0.1% false positives and explain what happens as it fills.**
`m/n = -ln(0.001)/(ln 2)^2 = 14.4` bits, so about 1.8 GB with `k = 10`. As actual items exceed `n`, bits fill, the false-positive rate climbs toward 100%, and the filter stops saving queries; correctness holds but benefit disappears. Mitigate with a scalable filter chain, rebuilds, or sizing for peak.

**Cross-questions to expect:** How would you shard it across machines? Why double hashing? What is the memory cost of 0.0001%?

**Trap:** Assuming memory scales linearly with accuracy.

**[Medium] Why does Cassandra put a Bloom filter on each SSTable?**
To skip disk reads for SSTables that definitely lack the key; a 1% false positive costs an occasional wasted seek, far cheaper than seeking in every SSTable.

**Cross-questions to expect:** How does compaction affect filters? What false-positive rate would you choose for a very expensive fallback?

**Trap:** Forgetting that a false positive only costs time, not correctness.

## 7. Takeaways & Connections

- Never a false negative; false positives are tunable and only trigger the fallback path.
- `m = -n ln p / (ln 2)^2` and `k = 0.693 m/n`; about 9.6 bits per element at 1%.
- Size for peak `n` and monitor fill ratio; deletions need counting or cuckoo variants.
- Pair with a cache to stop penetration, and with LSM stores to skip disk.

Related lessons: [Caching Layer](01-caching-layer.md), [Probabilistic Data Structures](05-probabilistic-data-structures.md), [Rate Limiting](02-rate-limiting.md), [Sharding](../03-data-partitioning/01-sharding.md), [Numbers to Know](../../08-reference/numbers-to-know.md). Applied in: [Web Crawler](../../05-hld-problems/01-easy/web-crawler.md), [Autocomplete](../../05-hld-problems/01-easy/autocomplete.md), [Typeahead Search](../../05-hld-problems/02-medium/typeahead-search.md), [Ad Click Aggregator](../../05-hld-problems/03-hard/ad-click-aggregator.md), [Web Search Engine](../../05-hld-problems/03-hard/search-system.md).
