---
module: "System Design / Building Blocks"
topic: "Probabilistic Data Structures"
subtopic: "Count-Min Sketch, HyperLogLog, Cuckoo filter, t-digest, MinHash: sizing and error bounds"
prerequisites: ["04-bloom-filter.md"]
difficulty: "intermediate"
tags: ["count-min-sketch", "hyperloglog", "cuckoo-filter", "t-digest", "minhash", "probabilistic-data-structures", "sketches"]
status: "unread"
---

# Probabilistic Data Structures

```mermaid
flowchart TD
    Q["What question are you asking?"] --> M["Is x in the set?"]
    Q --> F["How many times did x occur?"]
    Q --> C["How many distinct items?"]
    Q --> P["What is the p99 of a stream?"]
    Q --> S["How similar are two sets?"]
    M --> BF["Bloom or Cuckoo filter"]
    F --> CMS["Count-Min Sketch"]
    C --> HLL["HyperLogLog"]
    P --> TD["t-digest"]
    S --> MH["MinHash"]
```

## 1. The Problem & Intuition

Exact answers cost memory proportional to the data. Counting distinct visitors across 1 billion events with a hash set of 8-byte ids needs 8 GB per metric per day; per-key counts for 100M keys need gigabytes; exact percentiles need every sample retained. Most dashboards, abuse detectors and dedup pipelines do not need exactness, they need an answer within a known error in fixed memory. Sketches trade a small, bounded, quantifiable error for memory that is constant or logarithmic in the stream size, and most can be merged across shards, which is what makes them fit distributed systems.

[Bloom filters](04-bloom-filter.md) answer membership. This lesson covers the other four questions: frequency, cardinality, quantiles and similarity, plus the Cuckoo filter as a membership variant that supports deletes.

## 2. First-Principles Mechanics

### Count-Min Sketch (frequency)

A `d x w` matrix of counters and `d` independent hash functions. Update: for each row `i`, increment `table[i][h_i(x)]`. Query: return `min_i table[i][h_i(x)]`. Collisions only add, so every row overestimates and the minimum is the least-contaminated estimate. Guarantee: the estimate is at most `N x eps` above the true count with probability `1 - delta`, where `N` is total stream count, when `w = ceil(e / eps)` and `d = ceil(ln(1/delta))`. Error is relative to total volume, so it is accurate for heavy hitters and useless for rare keys. Sketches add cell-wise, so shards merge by summation.

### HyperLogLog (cardinality)

Hash each item to a uniform bit string. Use the first `p` bits to pick one of `m = 2^p` registers, and in the remaining bits find the position of the leftmost 1 (the run of leading zeros plus 1). Each register keeps the maximum seen. Intuition: seeing a hash with `k` leading zeros suggests about `2^k` distinct items were needed, like needing about `2^k` coin flips to get `k` heads in a row. One register is noisy; averaging (harmonic mean) across `m` registers reduces the standard error to about `1.04 / sqrt(m)`. Redis uses `m = 16,384` registers, giving 0.81% error in 12 KB, for any cardinality up to billions. Merge is register-wise max, so unions are free; intersections are not directly supported (inclusion-exclusion amplifies error).

### Cuckoo filter (membership with deletes)

Stores a short fingerprint of each item in a table of buckets, with two candidate buckets per item: `i1 = hash(x)` and `i2 = i1 XOR hash(fingerprint)`. Insert places the fingerprint in either bucket; if both are full, evict an occupant to its alternate bucket, repeating up to a limit. Because the alternate bucket is computable from the fingerprint alone, entries can move and be deleted without the original key. At false-positive rate below about 3%, it uses less space than a Bloom filter, and supports delete, at the cost of insertion that can fail near 95% load and of the rule that you may delete only items you actually inserted (deleting a never-inserted item that collides removes another's fingerprint, causing false negatives).

### t-digest (quantiles)

Keeps a sorted list of centroids (mean, count) where centroid size is limited by a scale function that allows many small centroids near the tails (q near 0 or 1) and few large ones near the median. That gives high relative accuracy exactly where p99 and p99.9 matter. Digests merge by combining centroids and re-compressing, so per-shard digests combine into a global one. Typical size: a few hundred centroids, a few KB. Note that averaging per-instance p99 values is wrong; you must merge digests (or histograms) and then read the quantile.

### MinHash (set similarity)

Jaccard similarity `J(A,B) = |A and B| / |A or B|`. For a random hash function, the probability that `min(h(A)) = min(h(B))` equals `J(A,B)`. Using `k` hash functions, the fraction of matching minima estimates `J` with standard error about `sqrt(J(1-J)/k)`. Each set becomes a signature of `k` integers. To find near-duplicates among millions without comparing all pairs, split the signature into `b` bands of `r` rows (LSH): two sets become candidates if they match in any band, a collision probability of `1 - (1 - J^r)^b`, an S-curve tuned to a threshold.

| Structure | Question | Memory | Error | Mergeable |
|---|---|---|---|---|
| Bloom | membership | about 9.6 bits per item at 1% FP | one-sided FP | OR |
| Cuckoo | membership + delete | about 12 bits per item at 1% FP | one-sided FP | not cleanly |
| Count-Min | frequency | `w x d` counters | overestimate up to `eps N` | sum |
| HyperLogLog | distinct count | 12 KB (Redis) | about 0.81% | register max |
| t-digest | quantiles | few KB | relative, best at tails | combine centroids |
| MinHash | Jaccard similarity | `k` ints per set | `sqrt(J(1-J)/k)` | per-element min |

## 3. Worked Numerical / Trace Example

**Count-Min sizing.** eps = 0.1%, delta = 1%: `w = e / 0.001 = 2,719`, `d = ln(100) = 4.6, so 5`. 13,595 counters x 4 B = 54 KB. Over a stream of N = 1 billion events, overcount is at most 1M with 99% probability. A key with 5M true hits is estimated within 20% error; a key with 1,000 hits is unreliable (error could exceed its own count), so use CMS only for heavy hitters.

**HLL error.** `p = 14`, `m = 16,384`, error `1.04 / 128 = 0.81%`. Counting 100M uniques: answer within about 810,000 at one sigma, in 12 KB, versus 800 MB for an exact set of 8-byte ids (65,000x smaller). Daily sketches merge: weekly uniques is the max-merge of 7 daily sketches.

**HLL intuition trace.** With `m = 4` registers, items hash to (register, leading-zeros+1): (0,3), (2,1), (0,5), (1,2), (3,1). Registers become [5, 2, 1, 1]. Register 0 saw a run suggesting about `2^5 = 32` items per register, but others are small; the harmonic mean damps the outlier. That is why raw max-of-one estimates are noisy and averaging is needed.

**Cuckoo sizing.** 100M items, 12-bit fingerprints, 4 slots per bucket, load 0.95: slots needed `100M / 0.95 = 105M`, at 12 bits = 158 MB. A Bloom filter at 1% FP needs 9.6 bits x 100M = 120 MB, but cannot delete. At 0.1% FP Bloom needs 14.4 bits (180 MB) versus Cuckoo's 15-bit fingerprints at about 197 MB, so the gap closes; pick Cuckoo only when you need deletes.

**MinHash.** Two documents with 1,000-word shingle sets sharing 600 words, union 1,400: `J = 600/1400 = 0.43`. With `k = 128` hashes, standard error `sqrt(0.43 x 0.57 / 128) = 0.044`. LSH with `b = 32, r = 4` has threshold near `(1/b)^(1/r) = 0.42`: pair collision probability at J=0.43 is `1 - (1 - 0.43^4)^32 = 1 - (0.966)^32 = 0.67`; at J=0.8 it is `1 - (1 - 0.41)^32 = 1.0`; at J=0.1 it is `1 - (1 - 0.0001)^32 = 0.003`. The S-curve separates near-duplicates from unrelated documents.

## 4. Minimal Code / Config / Execution Pattern

```python
import hashlib
import math

def _h(x, seed):
    d = hashlib.blake2b(f"{seed}:{x}".encode(), digest_size=8).digest()
    return int.from_bytes(d, "big")

class CountMin:
    def __init__(self, eps=0.001, delta=0.01):
        self.w = math.ceil(math.e / eps)
        self.d = math.ceil(math.log(1 / delta))
        self.t = [[0] * self.w for _ in range(self.d)]

    def add(self, x, c=1):
        for i in range(self.d):
            self.t[i][_h(x, i) % self.w] += c

    def count(self, x):
        return min(self.t[i][_h(x, i) % self.w] for i in range(self.d))

class HLL:
    def __init__(self, p=14):
        self.p, self.m = p, 1 << p
        self.reg = [0] * self.m

    def add(self, x):
        v = _h(x, 0)
        idx = v >> (64 - self.p)
        rest = v & ((1 << (64 - self.p)) - 1)
        rank = (64 - self.p) - rest.bit_length() + 1
        self.reg[idx] = max(self.reg[idx], rank)

    def count(self):
        alpha = 0.7213 / (1 + 1.079 / self.m)
        z = 1.0 / sum(2.0 ** -r for r in self.reg)
        est = alpha * self.m * self.m * z
        zeros = self.reg.count(0)
        if est <= 2.5 * self.m and zeros:
            return self.m * math.log(self.m / zeros)  # small-range correction
        return est

    def merge(self, other):
        self.reg = [max(a, b) for a, b in zip(self.reg, other.reg)]

def minhash_sig(items, k=128):
    return [min(_h(it, s) for it in items) for s in range(k)]

def jaccard_est(a, b):
    return sum(x == y for x, y in zip(a, b)) / len(a)

if __name__ == "__main__":
    h = HLL()
    for i in range(100_000):
        h.add(i)
    print(round(h.count()))
```

```bash
# Redis built-ins
PFADD uv:2026-12-12 user1 user2 user3
PFCOUNT uv:2026-12-12
PFMERGE uv:week uv:2026-12-06 uv:2026-12-07
CMS.INITBYPROB hits 0.001 0.01      # RedisBloom
CMS.INCRBY hits /home 1
TDIGEST.CREATE latency COMPRESSION 100
TDIGEST.ADD latency 12.5 13.1 250.0
TDIGEST.QUANTILE latency 0.99
CF.RESERVE seen 100000000           # Cuckoo filter
CF.ADD seen user1
CF.DEL seen user1
```

## 5. Failure Modes, Tradeoffs & Reality

| Failure Mode | Symptom | Root Cause | Fix |
|---|---|---|---|
| CMS on a long tail | Rare keys wildly overcounted | Error is `eps x N`, independent of key | Use only for top-K; add Space-Saving or a heap |
| CMS saturation | Estimates grow forever | No decay on unbounded stream | Rotate windows or use decayed counters |
| HLL for small sets | Biased estimate | Raw formula wrong at low cardinality | Linear-counting correction (as in code); sparse mode |
| HLL intersection | Huge error | Inclusion-exclusion amplifies error | Use MinHash, or exact sets for small cohorts |
| Averaged percentiles | Dashboard p99 too low | Mean of per-host p99 is not the global p99 | Merge t-digests or histograms |
| Cuckoo delete of unknown item | False negatives appear | Removes another item's fingerprint | Only delete confirmed inserts; keep a source of truth |
| Cuckoo insert failure | Insert returns full near 95% load | Eviction chain too long | Size for 85 to 90% load, resize and rebuild |
| Hash seed drift | Merged sketches give garbage | Shards used different hash functions | Fix algorithm and seeds as part of the schema |
| Privacy | Sketch still reveals membership | Fingerprints/registers are derived from ids | Treat as personal data when ids are |

What breaks first in practice is people using a sketch outside its guarantee: reading rare-key counts from a CMS, intersecting HLLs, or averaging quantiles. State the guarantee and the merge rule whenever you propose one.

## 6. Interview Angles

**[Easy] How would you count unique visitors per day for a site with a billion events?**
HyperLogLog: 12 KB per day with about 0.8% error versus gigabytes for a set. Daily sketches merge by register max, so weekly and monthly uniques come free. Cross-questions to expect: how the error is bounded, how you get uniques across a filtered segment. Trap: proposing a hash set or a Bloom filter (membership, not counting).

**[Medium] Explain Count-Min Sketch and how to size it.**
`d` rows by `w` columns; add increments one cell per row; query takes the minimum, since collisions only inflate. `w = e/eps`, `d = ln(1/delta)`; error at most `eps x N` with probability `1-delta`. For eps 0.1% and delta 1% that is 54 KB. Pair with a small min-heap to track the top-K. Cross-questions to expect: why not average rows, conservative update, merging shards. Trap: claiming it is accurate for all keys.

**[Hard] You must report fleet-wide p99 latency from 10,000 hosts every minute. How?**
Each host keeps a t-digest (or fixed-bucket histogram) per minute; ship digests (a few KB) to an aggregator which merges them and reads the 0.99 quantile. Averaging host p99s or p99 of p50s is mathematically wrong and understates tail latency. Fixed log-scale histograms (as in Prometheus or HDR) are simpler and exactly mergeable but have bucket-width error; t-digest has better tail accuracy but is approximate in merge. Cross-questions to expect: accuracy at p99.99, memory per series, cardinality of label sets. Trap: averaging percentiles.

**[Medium] Bloom versus Cuckoo filter?**
Both give one-sided false positives. Cuckoo supports deletion and, at low FP targets, is space competitive, but inserts can fail at high load and delete is safe only for items known to be present. Bloom is simpler, merges by OR, and has no insert failure. Trap: deleting from a standard Bloom filter.

## 7. Takeaways & Connections

- Pick the structure by question: membership, frequency, cardinality, quantile, similarity.
- Every sketch has a stated error and a merge rule; know both.
- Fixed memory and mergeability are why sketches show up in streaming and metrics pipelines.
- Use CMS only for heavy hitters, HLL for counts but not intersections, t-digest for tails, MinHash plus LSH for near-duplicates.

Related: [Bloom filter](04-bloom-filter.md), [caching layer](01-caching-layer.md), [top-K heavy hitters](../../05-hld-problems/02-medium/top-k-heavy-hitters.md), [metrics and monitoring system](../../05-hld-problems/03-hard/metrics-monitoring-system.md), runnable lab [probabilistic structures](../../labs/05_probabilistic_structures.py).
