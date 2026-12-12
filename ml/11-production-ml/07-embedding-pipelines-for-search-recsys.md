---
module: "11 — Production ML"
topic: "Embedding Pipelines for Search and RecSys"
subtopic: "Batched Encoding, PCA Re-Normalization, Fixed INT8/UINT8 Scalar Quantization, FAISS IndexIDMap2 Delta Updates, and Sharding"
prerequisites: ["06-feature-store-architecture.md"]
difficulty: "intermediate"
tags: ["embeddings", "ann", "faiss", "hnsw", "ivf-pq", "scann", "scalar-quantization", "indexidmap2", "search", "recsys"]
status: "unread"
---
# Embedding Pipelines for Search and RecSys

```mermaid
flowchart LR
    CAT["Item Catalog + Text/Image Encoders"] --> ENC["Batched FP16 / ONNX / TensorRT Encoder"]
    ENC --> NORM["L2 Normalize + Optional PCA + Re-Normalize"]
    NORM --> QUANT["Scalar Quantize (INT8 [-127,127] / UINT8 [0,255]) or IVF-PQ"]
    QUANT --> BASE["Sharded Base Index (IndexIDMap2 over HNSW / IVF)"]
    NEW["New / Updated Items"] --> DELTA["Delta Index (IndexIDMap2 FlatIP + Tombstones)"]
    Q["Live Query"] --> QENC["Query Encoder (<5ms)"]
    QENC --> SEARCH["Scatter-Gather Shards + Delta Merge -> Top-K External IDs"]
    BASE --> SEARCH
    DELTA --> SEARCH
```

## 1. The Problem & Intuition

Two-tower retrieval models for search, ads, and recommendations must retrieve the top-100 matching items from 100M+ candidates in $<10\text{ ms}$. Exact brute-force dot product over 100M 768-dim FP32 vectors scans $307\text{ GB}$ of embeddings per query—impossible at high QPS. Approximate Nearest Neighbor (ANN) indices (IVF-Flat, HNSW, IVF-PQ, ScaNN) cut search by $100\text{–}1000\times$, yet production pipelines routinely fail on four subtle engineering bugs:
1. **Forgotten post-PCA re-normalization:** PCA projection changes vector lengths, silently breaking cosine-via-inner-product equivalence.
2. **Signed `int8` overflow in scalar quantization:** Mapping `[min, max]` onto `0..255` and casting to signed `np.int8` wraps values $\ge 128$ into negative integers `-128..-1`, destroying nearest-neighbor geometry!
3. **Colliding sequential FAISS IDs in delta indices:** Calling `delta_index.add(vecs)` while ignoring external `item_ids` assigns sequential `0, 1, 2, ...` IDs that collide with base-index IDs and break updates/deletes; you must wrap indices in `faiss.IndexIDMap2` with `add_with_ids` (or maintain an explicit external ID map).
4. **Silent shard failures:** Dropping 1 of 8 ANN shards returns fewer candidates with HTTP 200 OK instead of failing loudly.

**The core insight:** production retrieval accuracy depends as much on **exact vector invariants** (L2 normalization, signed/unsigned quantization bounds, persistent external ID mapping, and tombstone deduplication across delta merges) as on the encoder model itself.

---

## 2. First-Principles Mechanics

### Index Taxonomy: Memory, Latency & Recall Tradeoffs

| Index Type | Build Cost | Query Complexity | Memory ($N = 100\text{M}, d = 768$) | Recall@100 | Operational Sweet Spot |
|---|---|---|---|---|---|
| **Flat IP (Exact)** | $O(1)$ | $O(N \cdot d)$ | $307\text{ GB}$ (FP32) | $100\%$ | Baselines, delta indices ($<100\text{K}$ items) |
| **IVF-Flat** | Minutes | $O(\frac{n_{\text{probe}}}{n_{\text{list}}} N d)$ | $307\text{ GB}$ + centroids | $95\text{–}99\%$ | Large $N$, fast nightly rebuilds ($n_{\text{list}} \approx 4\sqrt{N}$) |
| **HNSW** | Hours | $O(\log N)$ | $307\text{ GB}$ + graph links ($\sim 25\text{–}60\text{ GB}$) | $97\text{–}99\%$ | Lowest p99 latency when vectors fit in RAM |
| **IVF-PQ ($M=96, 8\text{b}$)** | Hours | Fast | **$9.6\text{ GB}$** ($32\times$ smaller) | $90\text{–}97\%$ | Billion-scale memory-bound serving (pair with FP16 re-score) |
| **ScaNN** | Hours | Fastest (SIMD + anisotropic loss) | Medium | $95\text{–}99\%$ | High-QPS inner-product serving on x86 AVX-512 |

### Scalar Quantization: Symmetric `int8` vs. Affine `uint8`

- **Symmetric Signed `int8` (`[-127, 127]`):** Set $s = \max(|X|) / 127.0$, $q = \text{clip}(\text{round}(X / s), -127, 127).\text{astype}(\text{int8})$. Reconstruct as $\hat{X} = q \cdot s$. Zero-point is $0$, preserving dot-product sign symmetry.
- **Affine Unsigned `uint8` (`[0, 255]`):** Set $s = (x_{\max} - x_{\min}) / 255.0$, $q = \text{clip}(\text{round}((X - x_{\min}) / s), 0, 255).\text{astype}(\text{uint8})$. Reconstruct as $\hat{X} = q \cdot s + x_{\min}$. Never cast `[0, 255]` into `np.int8`!

### Delta Indexing with Persistent External IDs (`IndexIDMap2`)

Rebuilding a 100M-item HNSW or IVF-PQ index takes hours and $2\times$ RAM. Instead, serve a **Base Index + Delta Index** pair:
- Wrap both base and delta indices in `faiss.IndexIDMap2` (which stores an explicit external `int64` `item_id` $\leftrightarrow$ internal offset map and supports `remove_ids` + `reconstruct`).
- On new/updated item arrival, call `delta.remove_ids(ids)` (or mark `item_id` in a **tombstone set** so stale vectors in `base` are filtered out during merge/search!), then `delta.add_with_ids(vecs, np.asarray(item_ids, dtype=np.int64))`.
- Periodically merge `delta` into `base` (or swap in an offline-rebuilt base index atomically) once `delta.ntotal >= threshold`.

---

## 3. Worked Numerical / Trace Example

Let us trace **two bugs fixed**: (A) FP32 $\to$ `int8` vs. `uint8` quantization on an embedding vector, and (B) **delta-index ID collision** when an item is updated.

**Part A — Why `.astype(np.int8)` with `/ 255.0` silently corrupts embeddings:**
Suppose a 3-dim normalized embedding has range $x_{\min} = -0.60$, $x_{\max} = +0.80$, and element $v = +0.75$.
- **Buggy code (`scale = (0.80 - (-0.60)) / 255 = 0.00549`, cast to `int8`):**
  - $(0.75 - (-0.60)) / 0.00549 = 245.9 \implies$ truncated integer `245`.
  - Casting `245` to signed 8-bit `int8` wraps $245 - 256 = \mathbf{-11}$!
  - Dequantizing: $-11 \times 0.00549 + (-0.60) = \mathbf{-0.660}$ instead of $+0.750$—flipping a positive coordinate completely negative!
- **Fixed Symmetric `int8` (`[-127, 127]`):**
  - $\max(|X|) = 0.80 \implies s = 0.80 / 127 = 0.006299$.
  - $q = \text{round}(0.75 / 0.006299) = \mathbf{119} \in [-127, 127] \implies \hat{v} = 119 \times 0.006299 = \mathbf{+0.7496}$ (error $0.0004$).
- **Fixed Affine `uint8` (`[0, 255]`):**
  - $s = 1.40 / 255 = 0.005490$, $q = \text{round}((0.75 + 0.60) / 0.005490) = \mathbf{246} \in [0, 255] \implies \hat{v} = 246 \times 0.005490 - 0.60 = \mathbf{+0.7506}$ (error $0.0006$).

**Part B — Memory Compression Check (100M items, $d = 768$):**
- FP32: $10^8 \times 768 \times 4\text{ B} = \mathbf{307.2\text{ GB}}$
- Symmetric `int8` (per-vector/global): $10^8 \times 768 \times 1\text{ B} = \mathbf{76.8\text{ GB}}$ ($4\times$ smaller)
- PCA $768 \to 128$ + `int8`: $10^8 \times 128 \times 1\text{ B} = \mathbf{12.8\text{ GB}}$ ($24\times$ smaller, fits on a single server!).

---

## 4. Minimal Production / Reference Pattern

```python
from __future__ import annotations

from typing import Dict, List, Set, Tuple
import numpy as np


def l2_normalize(vectors: np.ndarray) -> np.ndarray:
    """Normalize rows to unit L2 norm so inner product equals cosine similarity."""
    norms = np.linalg.norm(vectors, axis=-1, keepdims=True)
    return vectors / np.maximum(norms, 1e-12)


def quantize_embeddings_symmetric_int8(embeddings: np.ndarray) -> Tuple[np.ndarray, float]:
    """Fixed symmetric INT8 quantization on [-127, 127] (no signed wraparound overflow)."""
    arr = embeddings.astype(np.float32)
    max_abs = max(float(np.abs(arr).max()), 1e-8)
    scale = max_abs / 127.0
    q = np.clip(np.round(arr / scale), -127, 127).astype(np.int8)
    return q, scale


def dequantize_symmetric_int8(quantized: np.ndarray, scale: float) -> np.ndarray:
    return quantized.astype(np.float32) * scale


def quantize_embeddings_affine_uint8(embeddings: np.ndarray) -> Tuple[np.ndarray, float, float]:
    """Fixed affine UINT8 quantization on [0, 255] using unsigned uint8 dtype."""
    arr = embeddings.astype(np.float32)
    min_val = float(arr.min())
    max_val = float(arr.max())
    scale = max(max_val - min_val, 1e-8) / 255.0
    q = np.clip(np.round((arr - min_val) / scale), 0, 255).astype(np.uint8)
    return q, min_val, scale


class DeltaAwareVectorIndex:
    """Base + Delta index preserving external item_ids and tombstones (mirrors faiss.IndexIDMap2)."""

    def __init__(self, dim: int, merge_threshold: int = 10_000) -> None:
        self.dim = dim
        self.merge_threshold = merge_threshold
        self.base_vecs = np.empty((0, dim), dtype=np.float32)
        self.base_ids = np.empty((0,), dtype=np.int64)
        self.delta_vecs: Dict[int, np.ndarray] = {}
        self.tombstones: Set[int] = set()

    def upsert_items(self, embeddings: np.ndarray, item_ids: List[int]) -> None:
        """Upsert items using explicit external item_ids (never sequential 0..N collision)."""
        if embeddings.shape[0] != len(item_ids):
            raise ValueError("embeddings rows must match len(item_ids)")
        normed = l2_normalize(embeddings.astype(np.float32))
        for vec, item_id in zip(normed, item_ids):
            self.tombstones.add(int(item_id))  # invalidate any stale copy in base_vecs
            self.delta_vecs[int(item_id)] = vec
        if len(self.delta_vecs) >= self.merge_threshold:
            self.merge_delta_into_base()

    def merge_delta_into_base(self) -> None:
        """Compact tombstones and merge delta vectors into base index with IDs preserved."""
        keep_mask = np.array([int(iid) not in self.tombstones for iid in self.base_ids], dtype=bool)
        kept_vecs = self.base_vecs[keep_mask] if self.base_ids.size else np.empty((0, self.dim), dtype=np.float32)
        kept_ids = self.base_ids[keep_mask] if self.base_ids.size else np.empty((0,), dtype=np.int64)

        if self.delta_vecs:
            d_ids = np.array(list(self.delta_vecs.keys()), dtype=np.int64)
            d_vecs = np.vstack(list(self.delta_vecs.values())).astype(np.float32)
            self.base_vecs = np.vstack([kept_vecs, d_vecs]) if kept_vecs.size else d_vecs
            self.base_ids = np.concatenate([kept_ids, d_ids]) if kept_ids.size else d_ids
        else:
            self.base_vecs, self.base_ids = kept_vecs, kept_ids

        self.delta_vecs.clear()
        self.tombstones.clear()

    def search(self, query: np.ndarray, k: int) -> Tuple[np.ndarray, np.ndarray]:
        q = l2_normalize(query.astype(np.float32).reshape(1, self.dim))[0]
        scores_list: List[np.ndarray] = []
        ids_list: List[np.ndarray] = []

        if self.base_ids.size:
            valid = np.array([int(iid) not in self.tombstones for iid in self.base_ids], dtype=bool)
            if np.any(valid):
                scores_list.append(self.base_vecs[valid] @ q)
                ids_list.append(self.base_ids[valid])

        if self.delta_vecs:
            d_ids = np.array(list(self.delta_vecs.keys()), dtype=np.int64)
            d_vecs = np.vstack(list(self.delta_vecs.values()))
            scores_list.append(d_vecs @ q)
            ids_list.append(d_ids)

        if not scores_list:
            return np.empty((0,), dtype=np.float32), np.empty((0,), dtype=np.int64)

        all_scores = np.concatenate(scores_list)
        all_ids = np.concatenate(ids_list)
        top_idx = np.argsort(-all_scores)[:k]
        return all_scores[top_idx], all_ids[top_idx]


def faiss_idmap_upsert_pattern(embeddings: np.ndarray, item_ids: np.ndarray):
    """Reference FAISS pattern: wrap base/delta indices in IndexIDMap2 and call add_with_ids."""
    import faiss  # type: ignore

    dim = embeddings.shape[1]
    base = faiss.IndexIDMap2(faiss.IndexFlatIP(dim))
    ext_ids = np.asarray(item_ids, dtype=np.int64)
    base.remove_ids(ext_ids)
    base.add_with_ids(l2_normalize(embeddings.astype(np.float32)), ext_ids)
    return base


if __name__ == "__main__":
    embs = l2_normalize(np.array([[0.8, 0.2, -0.6], [-0.4, 0.9, 0.1]], dtype=np.float32))
    q_s, sc = quantize_embeddings_symmetric_int8(embs)
    max_err = float(np.max(np.abs(embs - dequantize_symmetric_int8(q_s, sc))))
    print("Max symmetric INT8 error:", round(max_err, 5))

    idx = DeltaAwareVectorIndex(dim=3, merge_threshold=5)
    idx.upsert_items(embs, [1001, 2005])
    idx.upsert_items(np.array([[0.1, 0.99, 0.0]], dtype=np.float32), [1001])  # update item 1001 cleanly
    scores, ids = idx.search(np.array([0.1, 0.99, 0.0], dtype=np.float32), k=2)
    print("Search top external IDs:", ids.tolist(), "scores:", [round(float(s), 4) for s in scores])
```

---

## 5. Failure Modes, Tradeoffs & Reality

| Failure Mode | Symptom | Root Cause | Fix |
|---|---|---|---|
| **Scalar `int8` overflow bug** | Recall collapses when quantized embeddings turn negative | Divided `[min, max]` by `255.0` then cast to signed `np.int8` (`[-128, 127]`) | Use symmetric `[-127, 127]` `int8` or affine `[0, 255]` `uint8` |
| **Delta-index ID collision** | Search returns wrong product metadata or duplicate IDs after updates | `delta_index.add()` ignored external `item_ids`, assigning sequential `0..k` | Wrap with `faiss.IndexIDMap2`, use `add_with_ids`, and tombstone stale IDs |
| **Missing post-PCA normalization** | Cosine search quality drops after PCA 768 $\to$ 128 compression | PCA projection breaks unit L2 norm while `IndexFlatIP` assumes unit vectors | Always L2-normalize vectors immediately after PCA (`x / norm(x)`) |
| **Silent partial-shard dropout** | Recall drops $12.5\%$ silently with zero 5xx errors | 1 of 8 ANN shards timed out or crashed; scatter-gather merged remaining 7 | Monitor per-shard completeness, route to warm replicas, alert on missing shard ACKs |
| **HNSW tombstone rot** | Latency and recall degrade steadily after weeks of deletes/updates | HNSW soft-deletes leave unreachable/dead graph nodes behind | Periodically rebuild HNSW cleanly offline and atomically hot-swap shard snapshots |

**What breaks first in practice:** **external ID alignment and embedding model version drift.** Calling an updated encoder `v2` on new items while 90M old items in the index remain encoded by `v1` silently mixes incompatible vector spaces—every embedding vector and index shard must be tagged with `encoder_version` and migrated atomically via blue-green index swaps.

---

## 6. Interview Angles

### [Easy] Why do production retrieval systems use ANN (HNSW / IVF-PQ) instead of exact brute-force KNN, and why must you L2-normalize after PCA?
Exact KNN computes $O(N \cdot d)$ inner products per query; at 100M 768-dim vectors that consumes $\sim 307\text{ GB}$ of memory bandwidth per query, failing $<10\text{ ms}$ latency SLAs at high QPS. ANN indices pre-structure the space via Voronoi clustering (IVF) or navigable small-world graphs (HNSW) and optionally compress vectors via Product Quantization (IVF-PQ), trading 1–5% recall for $100\text{–}1000\times$ speedup. If you compress dimensions with PCA, the projection alters vector norms—so if your index uses `METRIC_INNER_PRODUCT` as a fast proxy for cosine similarity, skipping L2 re-normalization makes high-norm items dominate results artificially.

**Cross-questions to expect:**
- *When do you pick HNSW vs. IVF-PQ?* — Pick **HNSW** when vectors + graph fit comfortably in RAM and you need the lowest p99 latency + high recall; pick **IVF-PQ** (with optional FP16 re-ranking of top-500 candidates) when $N$ is hundreds of millions to billions and RAM cost is the binding constraint.
- *When is exact brute-force KNN actually better?* — When the candidate pool after metadata pre-filtering is small ($<10{,}000$ items) or in offline nightly batch similarity jobs.

**Trap:** Using `pgvector` or unindexed SQL vector scans blindly at 50M+ items without sizing RAM residency for the HNSW graph.

### [Medium] How do you handle continuous item additions, updates, and deletions in a 100M-item FAISS index without taking downtime?
Maintain a **Base + Delta** architecture wrapped in **`faiss.IndexIDMap2`** so every vector carries its authoritative external `int64` `item_id` rather than fragile sequential offsets:
1. New or updated items go into a small exact `IndexFlatIP` delta index via `add_with_ids`, while their external `item_id` is added to an in-memory **tombstone bitmap/set** so stale copies in `base` are masked out at search time.
2. Every query searches both `base` and `delta` in parallel and merges top-$K$ scores.
3. Periodically (hourly/nightly), a background worker rebuilds a clean compacted index (dropping tombstoned/deleted nodes—essential for HNSW graph health) and atomically hot-swaps the index shard.

**Cross-questions to expect:**
- *What happens if a deleted item isn't tombstoned before the nightly rebuild?* — It stays searchable as a ghost item until the rebuild finishes, or worse, collides if another vector updates that ID in `delta`.
- *Why keep `delta` as `IndexFlatIP` instead of `IVF` or `HNSW`?* — `delta` holds $<100\text{K}$ items, where exact brute-force scan takes $<0.5\text{ ms}$ with instant zero-build-cost insertions.

**Trap:** Calling `index.add(vecs)` directly on `IndexIVFFlat`/`IndexFlatIP` when supporting updates/deletes—sequential internal IDs silently misalign across merges.

### [Hard] You upgrade your two-tower item encoder from `v1` to `v2`, improving offline Recall@100 by +6%. How do you re-index 100M items and roll out without breaking live search?
Vectors from `v1` and `v2` live in incompatible geometric spaces—you can **never** query a `v2` index with a `v1` query encoder or mix `v1`/`v2` item vectors in one shard. Execute a zero-downtime **shadow + blue-green index migration**:
1. **Batch-encode the 100M catalog offline** using `v2` (FP16/TensorRT on GPU Spark workers) into versioned Parquet (`s3://embeddings/v2/`).
2. **Build `v2` ANN shards offline** (tuning `nlist`/`nprobe` or `efSearch` against your latency budget) and stand up a **Blue-Green `v2` serving fleet** alongside `v1`.
3. **Shadow-test first:** Tee live queries to the `v2` query encoder + `v2` shards asynchronously to verify p99 latency and top-$K$ sanity, then shift traffic via deterministic user-hashed canary ($5\% \to 25\% \to 100\%$) before decommissioning `v1` shards.

**Cross-questions to expect:**
- *What about new items published during the 4-hour `v2` backfill window?* — Dual-publish streaming item events from the backfill watermark timestamp forward into `v2`'s delta queue before cutting traffic over.
- *How do you handle cold-start new items before they even hit the nightly batch?* — Encode item text/image metadata immediately via the content tower on creation and insert via `delta` (`add_with_ids`), blending in interaction/collaborative signals once clicks accumulate.

**Trap:** Upgrading the query encoder independently of the item index—even a backward-compatible fine-tune shifts inner-product alignment and craters live retrieval.

---

## 7. Takeaways & Connections

- **Protect numerical invariants:** L2-normalize after PCA; use symmetric `[-127, 127]` `int8` or unsigned `[0, 255]` `uint8` (never cast `0..255` into `int8`).
- **Preserve external IDs across delta updates:** Wrap FAISS indices with `IndexIDMap2` + `add_with_ids` + tombstone sets, and compact HNSW periodically to clear tombstone rot.
- **Version encoders and indices together:** Never mix embeddings from two model checkpoints; migrate via blue-green index swaps.
- **RAG & LLM embedding migration pipelines:** For chunking, hybrid BM25+dense retrieval, HNSW/DiskANN deep-dives, and zero-downtime LLM vector DB migrations, see [`../../ai-engineering/04-embeddings-and-vector-search/05-production-embedding-and-migration-pipelines.md`](../../ai-engineering/04-embeddings-and-vector-search/05-production-embedding-and-migration-pipelines.md).
- **Previous / Next:** [06 — Feature Store Architecture](06-feature-store-architecture.md) · [08 — Model Registry & Versioning](08-model-registry-and-versioning.md).
