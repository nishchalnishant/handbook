---
module: "04 — Embeddings & Vector Search"
topic: "ANN Algorithms (HNSW, IVF-PQ, DiskANN)"
subtopic: "Exact kNN Limits, HNSW Graphs, IVF-PQ Compression, and SSD-Backed Vamana"
prerequisites:
  - "01-embedding-fundamentals-and-training.md"
  - "02-choosing-and-evaluating-embeddings.md"
difficulty: "advanced"
tags:
  - "ann"
  - "hnsw"
  - "ivf-pq"
  - "product-quantization"
  - "diskann"
  - "vamana"
status: "unread"
---
# ANN Algorithms (HNSW, IVF-PQ, DiskANN)

```mermaid
flowchart TB
    Q["Query Vector q (d-dim)"] --> C{"Corpus Size & RAM Budget?"}
    C -->|"N < 100K (Fits L3/RAM)"| FLAT["Exact kNN (Flat Scan, 100% Recall, O(ND))"]
    C -->|"100K - 100M (Fits RAM)"| HNSW["HNSW Multi-Layer Graph (O(log N), 95-99% Recall)"]
    C -->|"100M - 1B+ (RAM-Constrained)"| IVFPQ["IVF-PQ (Voronoi Cells + Subspace Codes, 10-50x Compression)"]
    C -->|"100M - 10B (NVMe SSD-Backed)"| DISK["DiskANN / Vamana (PQ in RAM + Graph/Full Vecs on SSD)"]
    IVFPQ --> RES["Optional Full-Precision Rescore"]
    DISK --> RES
```

## 1. The Problem & Intuition

Exact $k$-nearest neighbor search (brute-force `Flat`) computes similarity between the query $q \in \mathbb{R}^d$ and every stored vector $x_i \in \mathbb{R}^d$. That costs $\mathcal{O}(Nd)$ floating-point operations per query. At $N = 100{,}000$ vectors of $d = 768$, brute force takes a couple of milliseconds on one CPU core and is completely fine. At $N = 100{,}000{,}000$ ($100\text{M}$), exact search requires $1.5 \times 10^{11}$ FLOPs per query and ~300 GB of RAM—taking seconds per query and collapsing under even modest QPS.

Relational B-trees cannot rescue us because high-dimensional nearest-neighbor search has no total ordering along a single axis. **Approximate Nearest Neighbor (ANN)** algorithms solve this by trading a small, controllable drop in recall (typically 1–5%) for $100\text{–}1000\times$ lower latency and up to $32\text{–}64\times$ lower memory. Three families dominate production systems: **HNSW** (in-memory navigable graphs), **IVF / IVF-PQ** (clustering + product quantization), and **DiskANN / Vamana** (SSD-backed graphs).

## 2. First-Principles Mechanics & Math

Before diving into equations, build the physical picture of how ANN indexes dodge the brute-force wall. Imagine finding one specific coffee shop across a continent: exact search knocks on every door in every city (`Flat` scan). **HNSW** builds an **express highway + local street network**—you take sparse interstate hops across the continent to land near the right metro area, drop down to arterial roads, and walk dense residential blocks to the exact storefront. **IVF-PQ** instead partitions the continent into postal zip codes (`nlist` clusters) and stores compact shorthand codes (`PQ`) inside each zip code, scanning only the closest handful of neighborhoods.

### Exact $O(ND)$ Limit & Memory Wall

For $N$ FP32 vectors of dimension $d$:
- **Raw Vector RAM:** $\text{Bytes}_{\text{vec}} = 4Nd$
- **Compute per Query (Dot Product):** $1\text{ multiply} + 1\text{ add} = 2Nd\text{ FLOPs}$, reading $4Nd$ bytes from DRAM (memory-bandwidth bound: e.g., $100\text{ GB/s}$ DRAM bandwidth takes $3\text{ s}$ just to stream $300\text{ GB}$!).

### HNSW (Hierarchical Navigable Small World)

HNSW organizes vectors into a multi-layer proximity graph inspired by skip lists:
- **Layer 0** contains *all* $N$ vectors, each linked to up to $2M$ (often $M_{\max 0} = 2M$) neighbors.
- **Layer $\ell > 0$** contains a random subset of nodes whose max level is drawn from an exponentially decaying distribution:
  $$\ell_{\max} = \lfloor -\ln(\text{uniform}(0, 1)) \cdot m_L \rfloor, \quad m_L = \frac{1}{\ln(M)}$$
  So higher layers are exponentially sparser with long-range edges; lower layers provide dense local routing.

**Query Traversal:** Start at the single entry point on the top layer. Greedily walk to neighbors closer to $q$ until reaching a local minimum, then drop to $\ell - 1$ using that node as the new entry point. At Layer 0, run a best-first beam search with priority-queue frontier size `ef_search` ($\ge k$). Expected query time scales roughly as $\mathcal{O}(M \cdot \text{ef\_search} \cdot \log N)$.

**HNSW Memory & Knobs:**
$$\text{RAM}_{\text{HNSW}} \approx 4Nd + N \cdot \left(M_{\text{avg}} \cdot 4\text{ B}\right) + \text{overhead}$$
In practice with $M = 16\text{–}32$ (where Layer 0 allows up to $2M$ links per node, $4\text{ B}$ per `int32` node ID), graph links add $N \cdot 2M \cdot 4\text{ B} \approx 128N\text{–}256N$ bytes (~1.1–1.5$\times$ vector memory for $d=768\text{–}1536$).
- `M` ($16\text{–}64$): max bidirectional links per node. Higher $M \implies$ better recall (especially in high $d$), higher RAM, slower build.
- `ef_construction` ($100\text{–}400$): beam width during index insertion. Higher $\implies$ better graph navigability, slower build, zero query-time memory penalty.
- `ef_search` ($k\text{–}500$): query-time beam width. Tuned per query or per SLA to trade latency for recall.
- **Deletes:** Removing a node breaks graph paths, so engines mark nodes as **tombstones** (soft-delete) and filter them during traversal, requiring periodic segment compaction/rebuilds.

### IVF & IVF-PQ (Inverted File + Product Quantization)

**IVF (Inverted File Index)** partitions $\mathbb{R}^d$ into $n_{\text{list}}$ Voronoi cells via $k$-means clustering ($n_{\text{list}} \approx \sqrt{N} \text{ to } 4\sqrt{N}$). At query time, compare $q$ to all $n_{\text{list}}$ centroids and scan only the `nprobe` closest cells:
$$\text{Compute}_{\text{IVF}} \approx 2 \cdot n_{\text{list}} \cdot d + 2 \cdot \left(\frac{\text{nprobe}}{n_{\text{list}}}\right) N d \text{ FLOPs}$$
With $N = 10\text{M}$, $n_{\text{list}} = 4096$, $\text{nprobe} = 64$, you scan only $64/4096 = 1.56\%$ of vectors ($64\times$ speedup), while storing no graph edges.

**Product Quantization (PQ)** compresses the vectors inside each cell (or residual vectors $r = x - c_{\text{cell}}$ in `IVF-PQ`):
1. Split each $d$-dim vector into $m$ disjoint sub-vectors of dimension $d_{\text{sub}} = d / m$.
2. Run $k$-means per subspace to learn $k^* = 256$ centroids ($\log_2 256 = 8\text{ bits} = 1\text{ byte}$ per sub-vector).
3. Replace each vector with an $m$-byte code: compression ratio $= \frac{4d}{m}$.
4. **Asymmetric Distance Computation (ADC):** At query time, precompute a small $m \times 256$ lookup table $T[j, c] = \|q^{(j)} - \mu_{j,c}\|_2^2$ (costing only $256d$ ops, negligible). Then approximate the distance to *any* database code $(c_1, \dots, c_m)$ with just **$m$ table lookups and additions**:
   $$\|q - \tilde{x}\|_2^2 \approx \sum_{j=1}^{m} T[j, c_j]$$

### DiskANN / Vamana (SSD-Backed Graphs)

When $N = 1\text{B}$ vectors exceed cluster RAM budgets, **DiskANN** (built on the **Vamana** single-layer graph) moves the full vectors and adjacency lists onto NVMe SSD while keeping only **PQ-compressed codes in RAM**:
1. Unlike HNSW's multiple layers, Vamana uses a **single flat graph** with parameter $\alpha > 1$ (e.g., $\alpha = 1.2$) that prunes redundant short edges while keeping diverse long-range shortcut edges—yielding low graph diameter in one layer.
2. Each SSD page (e.g., 4 KB) co-locates a node's **full FP32/FP16 vector + its neighbor ID list** so one random SSD read fetches both.
3. During beam search, candidate distances to neighbors are approximated instantly from **in-RAM PQ codes**, and SSD reads are batched in parallel (beam width $W$ reads in flight) only for the winning hop nodes, followed by exact full-precision reranking of visited nodes—achieving $<5\text{–}10\text{ ms}$ p95 latency at 95%+ recall with $10\times$ lower RAM cost.

## 3. Worked Numerical Example

Consider **$N = 100{,}000{,}000$ ($100\text{M}$) embeddings** at **$d = 768$** (FP32):

1. **Exact Flat Scan:**
   - Memory: $10^8 \times 768 \times 4\text{ B} = 307.2 \times 10^9\text{ B} \approx \mathbf{286.1\text{ GiB}}$ ($307.2\text{ GB}$ decimal).
   - Compute per query: $2 \times 10^8 \times 768 = \mathbf{1.536 \times 10^{11}\text{ FLOPs}}$ (153.6 GFLOPs). Reading 307 GB at 100 GB/s DRAM bandwidth takes **3.07 seconds per query**.

2. **HNSW ($M = 32$, Layer-0 max $2M = 64$ links, `int32` IDs):**
   - Vector RAM: $307.2\text{ GB}$.
   - Graph link RAM (worst-case Layer 0 + upper layers $\approx 1.06\times$): $10^8 \times 64 \times 4\text{ B} \times 1.06 \approx \mathbf{27.1\text{ GB}}$.
   - Total RAM: $\approx \mathbf{334.3\text{ GB}}$ (still requires multi-node RAM sharding or quantization).
   - Distance computations at `ef_search = 100`: roughly $300$ upper-layer routing hops plus $100 \text{ visited nodes} \times 30 \text{ neighbor checks} = \mathbf{3{,}300\text{ distance evaluations}}$ ($\approx 3{,}300 \times 1{,}536 = \mathbf{5.07\text{ MFLOPs}}$), a **~30,000$\times$ FLOP reduction** ($<5\text{ ms}$).

3. **IVF-PQ ($n_{\text{list}} = 16{,}384$, $\text{nprobe} = 64$, $m = 96$ sub-vectors, $k^* = 256 \implies 1\text{ byte/sub-vector}$):**
   - Subspace dimension: $d_{\text{sub}} = 768 / 96 = 8$ floats per sub-vector.
   - Code size per vector: $96\text{ bytes}$ (vs $3{,}072\text{ B}$ FP32) $\implies$ **32$\times$ compression**!
   - Total index RAM: $10^8 \times 96\text{ B} = \mathbf{9.6\text{ GB}}$ (+ 4B IDs + centroids $\approx \mathbf{10.1\text{ GB}}$—fits on a single cheap server!).
   - Query ADC lookup table cost: $256 \times 768 \times 2 \approx 0.39\text{ MFLOPs}$.
   - Cells scanned: $\frac{64}{16{,}384} \times 10^8 \approx 390{,}625$ PQ codes $\times 96$ table additions $\approx 37.5\text{ M}$ integer adds (<10 ms).

4. **DiskANN ($m = 96$ PQ in RAM, full FP16 vectors + $R=64$ graph on NVMe SSD):**
   - RAM: $10^8 \times 96\text{ B} \approx \mathbf{9.6\text{ GB}}$.
   - NVMe SSD size per node: $768 \times 2\text{ B (FP16)} + 64 \times 4\text{ B (links)} = 1{,}792\text{ B} \implies 10^8 \times 1.792\text{ KB} \approx \mathbf{179.2\text{ GB}}$ on SSD.

## 4. Minimal Code Pattern

```python
import faiss
import numpy as np

d = 768
rng = np.random.default_rng(42)
xb = rng.standard_normal((100_000, d), dtype=np.float32)
xb /= np.linalg.norm(xb, axis=1, keepdims=True)
xq = xb[:5]

# 1. Exact baseline (100% recall reference for tuning ANN)
flat = faiss.IndexFlatIP(d)
flat.add(xb)
_, gold_ids = flat.search(xq, 10)

# 2. HNSW: lowest latency when vectors fit in RAM
hnsw = faiss.IndexHNSWFlat(d, 32, faiss.METRIC_INNER_PRODUCT)
hnsw.hnsw.efConstruction = 200
hnsw.add(xb)
hnsw.hnsw.efSearch = 64  # tune along recall-latency curve
_, hnsw_ids = hnsw.search(xq, 10)

# 3. IVF-PQ: memory-compressed index (768-d FP32 -> 96 bytes = 32x smaller)
nlist, m_sub, nbits = 512, 96, 8
quantizer = faiss.IndexFlatIP(d)
ivfpq = faiss.IndexIVFPQ(quantizer, d, nlist, m_sub, nbits, faiss.METRIC_INNER_PRODUCT)
ivfpq.train(xb[:50_000])  # train k-means centroids + PQ codebooks BEFORE wrapping/adding
ivfpq.nprobe = 32

# Wrap with IndexRefineFlat BEFORE .add(xb) so both PQ codes and exact FP32 vectors populate once
ivfpq_refine = faiss.IndexRefineFlat(ivfpq)
ivfpq_refine.k_factor = 4.0  # oversample 4x from PQ, then rescore with exact FP32
ivfpq_refine.add(xb)
_, pq_ids = ivfpq_refine.search(xq, 10)

recall_hnsw = np.mean([len(set(g) & set(h)) / 10 for g, h in zip(gold_ids, hnsw_ids)])
recall_pq = np.mean([len(set(g) & set(p)) / 10 for g, p in zip(gold_ids, pq_ids)])
print(f"Recall@10 -> HNSW: {recall_hnsw:.3f}, IVF-PQ+Refine: {recall_pq:.3f}")
```

## 5. Failure Modes, Tradeoffs & Production Reality

| Index | Build Time | Query Latency | Memory Footprint | Recall@10 | What Breaks First in Production |
|---|---|---|---|---|---|
| **Flat (Exact)** | Instant | $O(ND)$ (slow $>1\text{M}$) | $4Nd$ | 100% | DRAM bandwidth saturation and CPU/GPU timeouts as $N$ grows |
| **HNSW** | Slow (hours at 100M) | Fastest ($<5\text{ ms}$) | $4Nd + \text{graph}$ (1.1–1.5$\times$) | 95–99% | RAM OOM + **tombstone rot** under heavy updates/deletes + slow CPU rebuilds |
| **IVF-Flat** | Fast (minutes) | Medium ($5\text{–}20\text{ ms}$) | $4Nd$ + cell lists | 95–99% | **Cluster skew**: imbalanced data makes one cell hold $10\times$ vectors; stale centroids after distribution drift |
| **IVF-PQ** | Moderate–Slow | Fast | $N \cdot m$ (10–50$\times$ smaller) | 85–95% (95%+ w/ rescore) | Quantization error kills recall unless oversampled + rescored against full vectors |
| **DiskANN / Vamana** | Slow | $5\text{–}15\text{ ms}$ (NVMe) | $N \cdot m$ in RAM + full on SSD | 95–98% | Random IOPS saturation on slow EBS/network disks (requires local NVMe SSD) |

**What breaks first in practice:**
1. **HNSW memory & build cliff:** Teams benchmark HNSW at 1M vectors and hit a wall at 100M when RAM explodes and single-threaded/CPU index builds take half a day (mitigated by bulk-loading before index build, int8 quantization, or GPU graph builders like NVIDIA cuVS CAGRA).
2. **IVF centroid drift:** An IVF index trained on 2024 product categories silently loses recall when 2026 documents arrive in an unrepresented region of space; cells must be periodically retrained.

## 6. Interview Angles

### Q1 (Easy): Explain how HNSW achieves sub-linear query time and what `M`, `ef_construction`, and `ef_search` control.
- **Answer:** HNSW builds a hierarchy of proximity graphs analogous to a 1D skip list. Upper layers contain exponentially fewer nodes connected by long-range edges, allowing greedy traversal to jump across the vector space into the right neighborhood in $\mathcal{O}(\log N)$ steps. Layer 0 contains all $N$ vectors with dense local links, where a beam search refines the top-$k$ candidates. `M` sets max connections per node (trading RAM and build time for recall), `ef_construction` sets the beam size while building the graph (build time vs graph quality), and `ef_search` sets the beam size at query time (latency vs recall).
- **Cross-questions to expect:**
  - *Why are deletes expensive in HNSW?* → Removing a node directly can disconnect paths for other nodes. Instead, engines mark deleted vectors with tombstones (soft deletes) and skip them in results—which slows traversal and degrades recall until periodic background compaction/rebuilds occur.
  - *Can you adjust `M` or `ef_construction` without rebuilding the index?* → No; those are structural build-time parameters. Only `ef_search` can be tuned per query at runtime.
- **Trap:** Claiming HNSW guarantees finding the exact nearest neighbor, or forgetting that `M` multiplies RAM usage across all $N$ nodes.

### Q2 (Medium): How does Product Quantization (PQ) compress vectors by 32x, and how can search compute distances without decompressing every vector?
- **Answer:** PQ splits each $d$-dimensional vector into $m$ sub-vectors of size $d/m$ and runs $k$-means independently on each subspace to learn $k^* = 256$ centroids. Each vector is replaced by $m$ 1-byte centroid IDs (e.g., $768\text{ FP32} = 3{,}072\text{ B} \to 96\text{ B}$, a $32\times$ reduction). At query time, **Asymmetric Distance Computation (ADC)** splits the unquantized query into $m$ sub-vectors and precomputes an $m \times 256$ lookup table of squared distances to every sub-centroid. Scoring each database vector then requires only $m$ table lookups and additions instead of $d$ floating-point multiply-adds.
- **Cross-questions to expect:**
  - *Why is "Asymmetric" distance computation better than quantizing the query too?* → Quantizing the query adds a second quantization error for almost zero compute saving (there is only 1 query vs millions of docs).
  - *How do you recover the 5–10% recall lost to PQ?* → **Oversample and rescore**: fetch $4k\text{–}10k$ candidates with PQ (or IVF-PQ), then fetch their full FP16/FP32 vectors (from SSD or a separate array) to compute exact dot products for the final top-$k$.
- **Trap:** Confusing scalar quantization (quantizing each individual dimension independently from FP32 to INT8 for $4\times$ compression) with Product Quantization (vector-quantizing multi-dimensional subspaces into codebook IDs for $16\text{–}64\times$ compression).

### Q3 (Hard): Why does DiskANN use a single-layer Vamana graph instead of HNSW when moving an index to SSD?
- **Answer:** HNSW's multi-layer hierarchy works well in RAM because pointer hops across layers take nanoseconds. On an SSD, every hop to an unvisited node can trigger a 4 KB random disk read ($\sim 50\text{–}100\;\mu\text{s}$ on NVMe). Traversing $\log N$ upper layers adds extra serial I/O round trips just to reach Layer 0. Vamana builds a single dense-yet-navigable flat graph with diverse long-range edges (controlled by pruning factor $\alpha > 1$) and initiates search from a fixed graph medoid. Combined with storing PQ codes in RAM—so distance estimates to neighbors don't touch the SSD—and co-locating each node's full vector alongside its neighbor IDs in one SSD block, DiskANN resolves queries in far fewer batched NVMe IOPS.
- **Cross-questions to expect:**
  - *Why does DiskANN fail badly if deployed on network-attached block storage (like standard EBS gp3) instead of local NVMe?* → Network block storage adds $\sim 0.5\text{–}2\text{ ms}$ per random read; 20 sequential beam hops turn into 20–40ms+ tail latency and exhaust IOPS quotas under concurrent QPS.
  - *When does IVF-Flat or IVF-PQ beat HNSW even when data fits in RAM?* → When update/rebuild speed matters more than ultra-low latency: IVF trains in minutes and supports cheap appends/deletes inside inverted lists without maintaining complex graph edges.
- **Trap:** Assuming "disk-based ANN" simply means `mmap`-ing a standard HNSW index onto SSD. Naive `mmap` on HNSW triggers unpredictable page faults during random pointer chasing, destroying p99 latency.

## 7. Takeaways & Connections

- **Exact Flat search is $O(ND)$** and memory-bandwidth bound—great under ~100K vectors, unusable at 100M+ real-time QPS.
- **HNSW** wins on recall/latency in RAM, **IVF-PQ** wins on memory compression + fast builds, and **DiskANN/Vamana** unlocks billion-scale search on NVMe SSDs by keeping PQ codes in RAM.
- **Always pair lossy compression (PQ, binary) with oversample + full-precision rescoring**, and measure recall-vs-latency curves against an exact Flat baseline.
- **Next:** [Vector Databases & Hybrid Engines](04-vector-databases-and-hybrid-engines.md) examines how real engines wrap these indexes with metadata filtering, scalar/binary quantization, and persistence.
- **Related:** [Production Embedding & Migration Pipelines](05-production-embedding-and-migration-pipelines.md) covers capacity planning and sharding across nodes.
