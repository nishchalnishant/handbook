---
module: "04 — Embeddings & Vector Search"
topic: "Production Embedding & Migration Pipelines"
subtopic: "Storage Math, TPM-Aware Batching & Checkpointing, Deterministic Cache Keys, and Blue/Green Migrations"
prerequisites:
  - "01-embedding-fundamentals-and-training.md"
  - "04-vector-databases-and-hybrid-engines.md"
difficulty: "advanced"
tags:
  - "capacity-planning"
  - "batching"
  - "caching"
  - "blue-green-migration"
  - "reindexing"
  - "production-ml"
status: "unread"
---
# Production Embedding & Migration Pipelines

```mermaid
flowchart LR
    SRC["Source Corpus (S3 / CDC)"] --> HASH["Content Hash + Cache Lookup"]
    HASH -->|"Cache Hit"| SKIP["Reuse Vector"]
    HASH -->|"Cache Miss"| BATCH["Batcher (128-512 inputs, TPM Rate Limiter, Checkpoint)"]
    BATCH --> ENC["Encoder (API / Self-Hosted TEI)"] --> NORM["L2 Normalize"]
    NORM --> DUAL{"Migration Active?"}
    DUAL -->|"Normal"| BLUE["Write Blue Index (Active Alias)"]
    DUAL -->|"Blue/Green Upgrade"| BOTH["Dual-Write Blue + Backfill Green"]
    BOTH --> EVAL["Shadow Query & Recall Gate"] --> FLIP["Atomic Alias Flip -> Green (Keep Blue for Rollback)"]
```

## 1. The Problem & Intuition

Embedding 10,000 chunks in a notebook takes 5 seconds. Embedding 100 million chunks in production hits four harsh operational walls:
1. **Memory & cost explosion:** Uncompressed FP32 vectors plus HNSW graph links and replication easily cross hundreds of gigabytes of RAM.
2. **Throughput & rate limits:** Embedding APIs enforce strict tokens-per-minute (TPM) and requests-per-minute (RPM) caps. A naive sequential loop takes weeks; an unthrottled async script crashes with `429 Too Many Requests` and loses progress without checkpoints.
3. **Wasted recomputation:** Re-ingesting unchanged documents wastes money unless deterministic cache keys include *every* parameter that alters the output vector.
4. **Coordinate-system drift during upgrades:** Upgrading from `embed-v1` to `embed-v2` (or changing dimensions/chunking) changes the vector space. Updating the query encoder before rebuilding the entire document index silently breaks search overnight.

## 2. First-Principles Mechanics & Math

Before sizing memory and TPM budgets, picture what actually consumes RAM inside a live vector node: the raw vectors are only part of the bill. Each vector also drags HNSW adjacency pointers, metadata payloads, replication copies for high availability, and temporary duplicate segments during background merges—which is why production sizing adds a mandatory `1.3x–1.5x` headroom multiplier on top of raw bytes.

### Capacity, Storage & QPS Math

For $N$ chunks, embedding dimension $d$, HNSW links $M$ (avg $\approx 2M$ `int32` links across layers), bytes-per-coordinate $b \in \{4\text{ (FP32)},\; 2\text{ (FP16)},\; 1\text{ (INT8)},\; 0.125\text{ (1-bit)}\}$, and replication factor $R$:

$$\text{RAM}_{\text{cluster}} \approx R \cdot \left[ N \cdot d \cdot b + N \cdot (2M \cdot 4\text{ B}) + \text{metadata} \right] \cdot \text{headroom}$$
Add a **1.3–1.5$\times$ operational headroom factor** for OS page cache, segment merges/compaction, and in-place blue/green rebuild buffers (an index rebuild temporarily needs up to $2\times$ space!).

For **QPS CPU sizing** across $S$ shards, if one shard takes $t_{\text{shard}}$ CPU-seconds per query:
$$\text{Required Cores} \ge \text{QPS} \cdot S \cdot t_{\text{shard}} \cdot \text{headroom}_{2\text{–}3\times}$$
- **Shard** to split memory and build time when data exceeds one node.
- **Replicate** ($R \ge 2$) for high availability and read QPS throughput.
- Keep per-shard `k_local >= 1.5 * k_global` to avoid losing global top-$k$ items during scatter-gather merge, and bound tail latency ($\max$ over $S$ shards) with hedged requests and timeouts.

### Batching, TPM Rate Limits & Resumable Checkpoints

At an average chunk length of $L_{\text{tok}}$ tokens and API cap $\text{TPM}_{\max}$, maximum sustained ingestion throughput is bounded by:
$$\text{Chunks/sec} = \frac{\text{TPM}_{\max}}{60 \cdot L_{\text{tok}}}, \qquad \text{Total Wall Time} = \frac{N \cdot L_{\text{tok}}}{\text{TPM}_{\max}} \text{ minutes}$$
To saturate throughput safely:
- **Batch size:** 100–512 texts per API call (or 64–256 on GPU TEI/vLLM, sorted by token length to minimize padding waste!).
- **Token-bucket rate limiter:** Track tokens *before* dispatching async requests; back off with exponential jitter on `429`/`5xx`.
- **Checkpointing:** Write completed `(chunk_id, content_hash, vector)` batches to durable storage (Parquet on S3/GCS or Postgres) every $K$ batches so worker crashes resume from the last offset instead of re-paying for millions of tokens.

### Deterministic Cache Keys

A vector is uniquely determined by the tuple:
$$\text{cache\_key} = \text{SHA256}\!\left(\text{model\_id} \;\|\; \text{model\_rev} \;\|\; d \;\|\; \text{norm\_flag} \;\|\; \text{prefix} \;\|\; \text{chunk\_ver} \;\|\; \text{text}\right)$$
Changing *any* of these (e.g., flipping `dims` from 1536 to 512, adding a `"passage: "` prefix, or changing whitespace cleanup) **must** bust the cache key. Store `embedding_model_version` on every vector payload in the DB.
- **Chunk embeddings:** Cache indefinitely by `cache_key` (or skip re-embed via `old_hash == new_hash` on re-ingest).
- **Query embeddings:** Cache in Redis (FP16 bytes halves memory) with a 1–24 hour TTL; typical production workloads see 20–40% query cache hit rates.

### Zero-Downtime Blue/Green Re-Indexing Migrations

Never patch embeddings in place across different models—a half-migrated index mixes two incompatible coordinate spaces! Treat an embedding upgrade like a **database schema migration**:

1. **Provision `green` index** with the new model/dims (`embed-v2`), keeping `blue` (`embed-v1`) serving 100% of production reads via an indirection **alias** (`kb_active -> kb_blue`).
2. **Enable dual-write:** New incoming/updated documents from CDC write to *both* `blue` (using `v1`) and `green` (using `v2`).
3. **Offline backfill:** Batch-embed the historical snapshot into `green` with `v2`, deferring HNSW graph construction until bulk load completes (or building segments offline) to maximize throughput.
4. **Shadow traffic & gate:** Replay a sample of live queries against `green` asynchronously; verify Recall@k, p95 latency, score distributions, and zero-result rates.
5. **Atomic alias flip:** Point `kb_active -> kb_green`. Keep `kb_blue` warm (and dual-written briefly if needed) for a 24–72h instant rollback window before decommissioning.

## 3. Worked Numerical Example

Suppose we are sizing and migrating a **$N = 100{,}000{,}000$ ($100\text{M}$) chunk** knowledge base, average **$300\text{ tokens/chunk}$**, using a **$d = 1024$** embedding model:

1. **Storage & Cluster RAM Sizing:**
   - **FP32 raw vectors:** $10^8 \times 1024 \times 4\text{ B} = \mathbf{409.6\text{ GB}}$.
   - **With `int8` scalar quantization ($4\times$):** $10^8 \times 1024 \times 1\text{ B} = \mathbf{102.4\text{ GB}}$.
   - **HNSW graph ($M = 16$, avg $\sim 32$ `int32` links $\times 4\text{ B} = 128\text{ B/vec}$):** $10^8 \times 128\text{ B} = \mathbf{12.8\text{ GB}}$.
   - **Metadata/IDs (~64 B/chunk in RAM):** $6.4\text{ GB}$.
   - **Per-replica RAM:** $102.4 + 12.8 + 6.4 = 121.6\text{ GB}$.
   - **With Replication Factor $R = 2$ and $1.3\times$ headroom:** $2 \times 121.6 \times 1.3 \approx \mathbf{316\text{ GB RAM}}$ across the cluster (e.g., 8 shards $\times$ 2 replicas = 16 nodes with 24–32 GB RAM each).

2. **QPS CPU Sizing (Target: $400\text{ QPS}$, $8\text{ shards}$, $1.5\text{ ms}$ CPU/query/shard):**
   - Active CPU-seconds/sec $= 400 \times 8 \times 0.0015 = 4.8\text{ CPU-s/s}$.
   - With $3\times$ headroom for p99 spikes: $\mathbf{15\text{ vCPUs}}$ total across the active serving replicas ($\sim 2\text{ vCPUs}$ per shard replica).

3. **Backfill Migration Cost & Wall-Clock Time (API at $\$0.02 / 1\text{M tokens}$, $\text{TPM} = 10\text{M tokens/min}$):**
   - Total tokens $= 10^8 \times 300 = \mathbf{30\text{ billion tokens}}$.
   - API embedding cost $= 30{,}000 \times \$0.02 = \mathbf{\$600}$.
   - Wall-clock time at $10\text{M TPM}$: $\frac{30{,}000\text{M}}{10\text{M/min}} = 3{,}000\text{ minutes} = \mathbf{50\text{ hours}}$ (over 2 days!). Without durable checkpoints, a crash at hour 45 wastes ~$\$540$ and 2 days.

## 4. Minimal Code Pattern

```python
from __future__ import annotations

import asyncio
import hashlib
import json
from pathlib import Path
import numpy as np


def cache_key(text: str, model: str, rev: str, dims: int, prefix: str = "") -> str:
    payload = f"{model}|{rev}|{dims}|l2|{prefix}|{text}".encode("utf-8")
    return hashlib.sha256(payload).hexdigest()


async def embed_with_checkpoint(
    chunks: list[dict],
    embed_fn,
    cache: dict[str, np.ndarray],
    checkpoint_path: str,
    model: str = "text-embedding-3-small",
    dims: int = 1024,
    batch_size: int = 256,
    max_concurrency: int = 8,
) -> dict[str, np.ndarray]:
    """Resumable, cache-aware, rate-limited async embedding batcher."""
    # Construct async primitives INSIDE the running coroutine (never as module-level defaults)
    sem = asyncio.Semaphore(max_concurrency)
    ckpt_lock = asyncio.Lock()
    ckpt_file = Path(checkpoint_path)

    # Resume cleanly from durable checkpoint log on startup
    if ckpt_file.exists():
        with ckpt_file.open("r", encoding="utf-8") as fp:
            for line in fp:
                line = line.strip()
                if not line:
                    continue
                try:
                    rec = json.loads(line)
                    cache[rec["key"]] = np.asarray(rec["vec"], dtype=np.float32)
                except (json.JSONDecodeError, KeyError, ValueError):
                    continue  # ignore truncated trailing line after an unclean crash

    results: dict[str, np.ndarray] = {}
    pending: list[tuple[str, str, str]] = []

    for c in chunks:
        k = cache_key(c["text"], model, "v1", dims, prefix="passage: ")
        if k in cache:
            results[c["id"]] = cache[k]
        else:
            pending.append((c["id"], k, c["text"]))

    async def process_batch(batch: list[tuple[str, str, str]]) -> None:
        async with sem:
            texts = [t for _, _, t in batch]
            for attempt in range(5):
                try:
                    vecs = await embed_fn(texts, model=model, dimensions=dims)
                    break
                except Exception:
                    await asyncio.sleep((2 ** attempt) + 0.1 * attempt)
            else:
                raise RuntimeError("Batch failed after retries")

            lines_to_write: list[str] = []
            for (cid, k, _), vec in zip(batch, vecs):
                arr = np.asarray(vec, dtype=np.float32)
                norm = float(np.linalg.norm(arr))
                if norm <= 1e-12:
                    continue  # guard against zero-norm vectors producing NaNs
                norm_v = arr / norm
                cache[k] = norm_v
                results[cid] = norm_v
                lines_to_write.append(json.dumps({"id": cid, "key": k, "vec": norm_v.tolist()}) + "\n")

            if lines_to_write:
                async with ckpt_lock:
                    with ckpt_file.open("a", encoding="utf-8") as fp:
                        fp.writelines(lines_to_write)

    tasks = [process_batch(pending[i : i + batch_size]) for i in range(0, len(pending), batch_size)]
    await asyncio.gather(*tasks)
    return results
```

## 5. Failure Modes, Tradeoffs & Production Reality

| Failure Mode | What Breaks First | Root Cause | Production Fix |
|---|---|---|---|
| **In-place partial model upgrade** | Recall crashes gradually as old & new vectors mix in one index | Query encoder updated before full corpus re-embed finishes | Use blue/green indexes behind an atomic alias; never mix model spaces |
| **Incomplete cache key** | Stale vectors served after changing `dims`, `prefix`, or chunk cleaning | Hashing only `text` instead of `model + rev + dims + norm + prefix + text` | Include every transform parameter in `sha256` cache key |
| **Unbounded `asyncio.gather` on 10M chunks** | Instant `429` storm + OOM holding all tasks in RAM | Launching all batches concurrently without semaphore/queue | Bound concurrency with a token-bucket + semaphore; stream from disk/queue |
| **Missing shard failover** | Results silently drop by $1/S$ when one shard crashes | Scatter-gather ignores timed-out shards without raising | Deploy $R \ge 2$ replicas per shard, health-check replicas, alert on partial fan-out |
| **2x memory OOM during re-index** | Cluster crashes mid-migration | Running `blue` and `green` simultaneously on fixed RAM nodes | Provision temporary migration capacity or keep full vectors on disk/object store |

**What breaks first in practice:** Teams underestimate **migration duration and memory overlap**. At 10M–100M chunks, TPM limits stretch re-embedding across days, during which live edits keep arriving (requiring dual-writes), and holding two full HNSW indexes in RAM simultaneously forces either temporary node scale-out or tiered/on-disk storage.

## 6. Interview Angles

### Q1 (Easy): How do you calculate the RAM required to host 20M embeddings of dimension 1536 in HNSW, and what are your top three levers if it exceeds your budget?
- **Answer:** Raw FP32 storage is $20 \times 10^6 \times 1536 \times 4\text{ B} = 122.88\text{ GB}$. HNSW links ($M = 16$, roughly $32 \times 4\text{ B} = 128\text{ B}$ per vector) add $2.56\text{ GB}$, plus metadata/IDs ($\sim 1\text{–}2\text{ GB}$) and $1.3\times$ operational headroom $\approx 165\text{ GB}$ per replica ($330\text{ GB}$ at RF=2). Top three levers: (1) **`int8` scalar quantization** ($4\times$ reduction $\to \sim 31\text{ GB}$ raw vectors) or `float16` ($2\times$); (2) **Matryoshka dimension truncation** (e.g., $1536 \to 512$, $3\times$ reduction) if using an MRL model; (3) **Disk-tiered / binary+rescore storage** keeping quantized vectors/graph in RAM and full vectors on NVMe SSD.
- **Cross-questions to expect:**
  - *Why do you multiply by 1.3x–1.5x headroom on top of exact vector + graph math?* → Segment compaction, WAL buffers, OS page cache, and incremental merges temporarily duplicate segments; running at 95% RAM triggers OOM kills during background compaction.
  - *Don't forget replication—does RF=2 double RAM or disk too?* → Both RAM and disk double across replicas, because replicas serve live QPS independently.
- **Trap:** Computing only $N \times d \times 4$ bytes and forgetting HNSW graph overhead, metadata payloads, replication factor, and compaction headroom.

### Q2 (Medium): What must go into an embedding cache key, and why is an incremental index update tricky when documents are edited or deleted?
- **Answer:** A cache key must hash `text` *plus* `model_id`, `model_revision`, `dimensions`, `normalization_flag`, `query_or_doc_prefix`, and `chunking_version`. Changing any of those invalidates the geometric space. For incremental updates, editing a document changes its chunks: you compute stable chunk IDs + content hashes, upsert only changed chunks, and **delete orphaned chunk IDs** (e.g., if a 10-chunk doc shrinks to 7 chunks). In HNSW, deletes leave **tombstones** that slowly inflate latency and erode recall, so you must schedule periodic background compaction/vacuuming.
- **Cross-questions to expect:**
  - *What happens if you hash only `doc_id` instead of chunk content?* → You re-embed unchanged chunks on minor edits, wasting cost; worse, if chunk count shrinks, stale chunks remain searchable forever unless diff-deleted.
  - *How can you avoid HNSW tombstone overhead for rapidly changing append-only corpora?* → Use a **base + delta index** architecture: absorb recent writes in a small flat/HNSW delta index, merge and rebuild cleanly nightly/hourly.
- **Trap:** Caching solely by `hash(text)`—when you flip `dimensions=512` or add `"passage: "`, stale 1536-d vectors silently corrupt the new index.

### Q3 (Hard): Walk through a zero-downtime migration from `embed-v1` (1536-d) to `embed-v2` (1024-d) on a live 50M-chunk production system receiving 500 QPS and continuous document updates.
- **Answer:** Treat it as a blue/green index migration behind a logical read alias (`active -> blue`): (1) Stand up `green` configured for 1024-d `v2` alongside `blue` (1536-d `v1`). (2) Enable **dual-write** in the ingestion pipeline so live CDC updates embed with `v1` into `blue` and `v2` into `green`. (3) Run a **checkpointed, TPM-throttled backfill** of the 50M snapshot into `green` (with HNSW indexing deferred until bulk load finishes to avoid hours of graph lock contention). (4) **Shadow-query** `green` asynchronously with 1–5% of live traffic and run offline Recall@k/nDCG gates to verify quality, latency, and score distribution. (5) Atomically flip `active -> green` (query encoder switches simultaneously with index alias), keeping `blue` warm and dual-written for 24–72h for instant rollback.
- **Cross-questions to expect:**
  - *Why can't you store both `v1` and `v2` vectors in the same HNSW index under a `version` metadata tag?* → Different dimensionalities (`1536` vs `1024`) aren't even schema-compatible in one vector field, and even with matching dims, co-locating two unaligned spaces forces filtered-HNSW traversal through half-invalid nodes, hurting recall and doubling RAM inside one index. (Named multi-vectors per point work only if you keep both permanently.)
  - *What happens to your query-embedding Redis cache at cutover?* → It must be keyed by `model_id` so `v1` cache entries never serve `v2` queries.
- **Trap:** Flipping the query encoder to `v2` first and backfilling the index gradually—even a 1% mismatch degrades search, and a 50-hour rolling backfill leaves the system broken for two days.

## 7. Takeaways & Connections

- **Size with complete math:** $R \cdot [N \cdot d \cdot b + N \cdot 2M \cdot 4\text{ B} + \text{metadata}] \cdot 1.3$ for RAM; factor in TPM wall-clock time before launching 10M+ backfills.
- **Make pipelines idempotent and resumable:** Deterministic `sha256` cache keys + content-hash diffing + batch checkpoints.
- **Migrate embeddings atomically via blue/green aliases:** Dual-write, backfill, shadow-verify, flip, keep old index for rollback.
- **Next:** [RAG Architecture & When to Use It](../05-rag-systems/01-rag-architecture-and-when-to-use-it.md) builds the end-to-end Retrieval-Augmented Generation architecture on top of this vector infrastructure.
- **Related:** [Vector Databases & Hybrid Engines](04-vector-databases-and-hybrid-engines.md) covers quantization and index internals inside each shard.
