---
module: "12 — Inference Serving & AI Infra"
topic: "Serving Engines"
subtopic: "PagedAttention, RadixAttention & Continuous Batching"
prerequisites: ["Inference Physics (Prefill, Decode & Roofline)"]
difficulty: "intermediate"
tags: ["vllm", "paged-attention", "sglang", "radix-attention", "tensorrt-llm", "triton", "continuous-batching", "chunked-prefill"]
status: "unread"
---
# Serving Engines, PagedAttention & Batching

```mermaid
flowchart TD
    WAIT["Waiting Request Queue"] --> SCHED["Iteration-Level Scheduler"]
    SCHED -->|"Admit / Chunk Prefill / Preempt"| BM["Block Manager - Page Table & Prefix Tree"]
    BM -->|"Free Physical Blocks?"| EXEC["GPU Forward Step - FlashAttention + Paged KV"]
    BM -->|"OOM Risk: Preempt Victim"| PREEMPT["Recompute KV or Swap to CPU RAM"]
    PREEMPT --> WAIT
    EXEC -->|"Token Emitted"| CHECK{"EOS or Max Tokens?"}
    CHECK -->|"Done"| FREE["Free Unique Blocks & Release Slot"]
    CHECK -->|"Continue"| SCHED
    FREE --> WAIT
```

## 1. The Problem & Intuition

Running raw HuggingFace `model.generate()` in production leaves **10–100× throughput on the table** because three distinct bottlenecks choke GPU capacity and utilization:

1. **Contiguous KV Fragmentation:** Naive servers pre-allocate a contiguous tensor of size `max_model_len` per request. Because actual generation lengths are unpredictable and typically far shorter than `max_model_len`, **internal fragmentation** (unused trailing reservation), **reservation waste** (reserved future slots), and **external fragmentation** (non-reusable gaps between allocations) waste **40–80% of HBM**—cutting maximum concurrency by 3–5×.
2. **Static Batching Head-of-Line Blocking:** Grouping $B$ requests together until *all* $B$ finish leaves early-finishing slots padded and idle while the longest sequence grinds to completion.
3. **Prefill-Decode Interference:** Even with dynamic batching, admitting a single 32K-token prompt runs one huge prefill pass that hijacks Tensor Cores for hundreds of milliseconds, stalling inter-token latency (TPOT) for every streaming decode user in flight.

Modern inference engines—**vLLM**, **SGLang**, and **TensorRT-LLM**—converge on kernels (FlashAttention-2/3) and tensor-parallel executors, differentiating primarily in **memory management** and **iteration-level scheduling**.

---

## 2. First-Principles Mechanics & Math

### The Four Subsystems of an Engine
Every single-node engine owns four layers:
1. **Memory Manager:** Allocates KV cache pages, tracks reference counts, manages prefix reuse, and handles eviction/preemption.
2. **Scheduler:** Forms the exact batch of prefill tokens + decode tokens for the very next GPU forward step.
3. **Kernels:** Paged FlashAttention, fused RMSNorm/RoPE/SwiGLU, quantized GEMMs (FP8/AWQ/GPTQ).
4. **Model Executor:** Shards layers across local GPUs and drives NCCL collectives.

### vLLM & PagedAttention

Inspired by OS virtual memory paging, **PagedAttention** (Kwon et al., 2023) decouples *logical* token positions from *physical* GPU HBM addresses:

- Physical KV memory is partitioned into fixed-size **KV blocks** holding $B_{\text{tok}}$ tokens (typically $B_{\text{tok}} = 16$):
  $$M_{\text{block}} = B_{\text{tok}} \times 2 \times L \times H_{kv} \times d_k \times b_{kv}$$
- Each sequence holds a lightweight **Block Table** mapping logical block index $i \mapsto \text{physical\_block\_id}$.
- Physical blocks are allocated **on demand** only as tokens are prefilled or decoded. Internal fragmentation is strictly bounded to at most $B_{\text{tok}} - 1$ unused slots in the sequence's final block ($<4\%$ average waste).
- **Copy-on-Write (CoW) Sharing:** Each physical block tracks a `ref_count`. Requests sharing an identical prefix (system prompts, few-shot examples) or diverging branches (beam search, `best_of=N` parallel sampling) map their logical blocks to the same physical blocks (`ref_count > 1`). Only when a sequence appends a token into a shared partially full block (or mutates a shared slot) does the allocator copy that single block and decrement the old `ref_count`.
- **Automatic Prefix Caching (APC):** vLLM hashes full $B_{\text{tok}}$-token prefix blocks (chained with parent block hashes) into an LRU block pool so identical prefixes across different requests skip prefill compute.

#### The Preemption Failure Mode (Overcommitment Hazard)
Contiguous pre-allocation rejects excess requests upfront. Lazy on-demand paging enables **overcommitment**: 100 admitted short requests can all grow simultaneously into long generations until `free_blocks == 0` mid-generation. When KV blocks exhaust, the scheduler must **preempt** one or more running requests (typically LIFO—the most recently admitted):
- **Recomputation:** Free the victim's KV blocks, move it back to `waiting`, and re-prefill its prompt + already-generated tokens when space returns. Cost: $T_{\text{recompute}} \approx \frac{2 P S_{\text{curr}}}{\text{Peak FLOPs} \cdot \text{MFU}}$.
- **Swapping:** Copy the victim's KV blocks over PCIe to CPU pinned RAM and swap back later. Cost: $T_{\text{swap}} \approx \frac{2 \cdot M_{\text{KV}}(S_{\text{curr}})}{\text{BW}_{\text{PCIe}}}$.
Because PCIe transfers contend with host/driver queues and modern Hopper prefill is extremely fast, **recomputation** is usually faster and safer for moderate contexts, whereas **swapping** wins only at very long contexts with ample host RAM and fast PCIe Gen5 links. Under sustained overload without admission control, engines enter **preemption thrashing**—repeatedly evicting and recomputing the same requests with zero forward progress.

### SGLang & RadixAttention

vLLM's flat block-hash cache matches full-block prefixes efficiently, whereas **SGLang** (Zheng et al., 2024) stores KV cache prefixes in a **Radix Tree** (compressed prefix trie) across token sequences, managed via LRU eviction:

- Edges hold variable-length token subsequences pointing to cached KV blocks; leaves or shared internal nodes keep `ref_count` protection while active, then become LRU-evictable when idle.
- Matches the **longest common prefix** across *arbitrary* branching trajectories—ideal for multi-turn chat (turn $n$ extends turn $n-1$), agent tool-use loops (fixed system + tool schemas + divergent rollouts), tree-of-thought search, and shared few-shot stems.
- **Compressed FSM Structured Decoding:** Compiles JSON schemas/regexes into a finite-state machine that **jumps forward** across deterministic multi-token syntax strings (like `{"status": "`) in a single step rather than running $k$ sequential LLM passes.

### Continuous Batching & Chunked Prefill

- **Continuous Batching (Iteration-Level Scheduling, Orca):** Re-forms the active batch at *every* forward pass. As soon as a sequence hits EOS, its KV blocks are freed and a queued request enters immediately—lifting GPU utilization from $\sim 20\text{–}30\%$ (static batching) to $>80\%$.
- **Chunked Prefill & the Fairness Tradeoff (Sarathi-Serve / vLLM V1):**
  Instead of running a 16K-token prefill in one monolithic pass (stalling decodes for 500+ ms), the scheduler enforces a per-iteration token budget $T_{\text{budget}}$ (e.g., `max_num_batched_tokens = 512` or `2048`):
  1. Allocate 1 token slot per active decode request ($B_{\text{dec}}$ tokens).
  2. Fill remaining $T_{\text{budget}} - B_{\text{dec}}$ slots with the next chunk of a pending prefill request.
  3. Execute **one unified forward pass** (weights loaded once from HBM, shared across both prefill chunk and active decodes!).

  **The Fairness Tradeoff:** Chunked prefill is a **latency reallocation** mechanism, not a free lunch:
  - *Gain:* Eliminates multi-second decode stalls (P99 TPOT jitter drops drastically) and piggybacks bandwidth-bound decodes onto compute-bound prefill chunks.
  - *Cost:* A $S$-token prompt split into $C = \lceil S / T_{\text{chunk}} \rceil$ chunks reads cached prefix KV blocks repeatedly across $C$ chunks (raising attention HBM reads by $O(C \cdot S)$) and steals Tensor Core time from active decodes, slightly elevating *mean* TPOT and slightly increasing total TTFT for the long prompt.

### TensorRT-LLM & Triton Inference Server

- **TensorRT-LLM:** NVIDIA's ahead-of-time (AOT) compiler. Traces the model into an optimized TensorRT engine plan tuned for a specific GPU family (e.g., H100 vs L40S), precision (FP8/FP4), TP size, and maximum shape bounds, fusing kernels aggressively (e.g., QKV + RoPE + KV-append + quantized GEMM). Delivers **10–30% peak throughput edge** on stable homogeneous NVIDIA fleets, at the cost of **20–60 minute build times**, non-portability across GPU generations, and rigid model-update workflows.
- **Triton Inference Server:** The model-serving host shell providing HTTP/gRPC endpoints, dynamic batching, model versioning/hot-reload, metrics, and multi-stage **ensemble pipelines** (e.g., CPU preprocessing -> Embedding model -> TensorRT-LLM / vLLM backend).

---

## 3. Worked Numerical Example

### Example 1: Contiguous Reservation vs. PagedAttention Capacity
Serve **Llama-3 8B (BF16)** ($16\text{ GB}$ weights, KV $= 128\text{ KiB/tok}$) on **1× A100 80GB** leaving **$52\text{ GB}$ ($48.4\text{ GiB}$)** for KV cache, configured with `max_model_len = 8,192`. Assume real traffic averages $600$ prompt tokens + $200$ output tokens ($800$ tokens total).

- **Contiguous Pre-Allocation:** Reserves `max_model_len` per request upfront:
  $$8,192 \times 128\text{ KiB} = 1\text{ GiB/req} \implies B_{\max} = \left\lfloor \frac{48.4\text{ GiB}}{1\text{ GiB}} \right\rfloor = \mathbf{48\text{ requests}}$$
  Active KV utilized $= 48 \times 800 \times 128\text{ KiB} = 4.69\text{ GiB}$ (**90.3% of KV HBM sits empty**!).
- **PagedAttention ($B_{\text{tok}} = 16$ tokens/block):**
  - Block size $= 16 \times 128\text{ KiB} = \mathbf{2\text{ MiB/block}}$. Total free pool $= \frac{48.4 \times 1024}{2} = 24,780\text{ blocks}$.
  - Each 800-token request needs $\lceil 800 / 16 \rceil = 50\text{ blocks} = 100\text{ MiB}$ (at peak 800 tokens; even less mid-generation, average waste $\le 7.5\text{ tokens} \approx 0.94\%$!).
  - Maximum concurrent requests:
    $$B_{\max} = \left\lfloor \frac{24,780}{50} \right\rfloor = \mathbf{495\text{ requests}} \quad (\mathbf{10.3\times\text{ higher concurrency}})$$

### Example 2: Chunked Prefill Stalls vs. Smooth TPOT
Suppose **Llama-3 70B (BF16, TP=4 H100)** has 32 active decode sequences ($\text{TPOT} = 16.6\text{ ms}$) when a **16,384-token** RAG prompt arrives (full prefill compute time $\approx 950\text{ ms}$):
- **Without Chunked Prefill:** All 32 streaming users freeze for **$950\text{ ms}$** (nearly 1 full second stall—P99 TPOT jumps $57\times$ from $16.6\text{ ms}$ to $966\text{ ms}$!).
- **With Chunked Prefill (`max_num_batched_tokens = 2,048`):**
  - $32$ tokens reserved for decodes; $2,016$ tokens/step for prefill ($\lceil 16,384 / 2,016 \rceil = 9$ steps).
  - Each chunk of $2,016$ tokens executes in $\sim 115\text{ ms}$ alongside the 32 decode tokens.
  - Decode TPOT during prefill stays bounded at $\sim 115\text{ ms}$ instead of $950\text{ ms}$, while total prefill completion rises slightly from $950\text{ ms}$ to $9 \times 115 = 1,035\text{ ms}$ ($+9\%$ TTFT cost for $8.3\times$ smoother tail TPOT).
  - Smaller chunk budget (`max_num_batched_tokens = 512`, reserving 32 slots for decodes $\implies 480$ prefill tokens/step, $\lceil 16,384 / 480 \rceil = \mathbf{35\text{ chunks}}$) lowers max TPOT spike further to $\sim 34\text{ ms}$, at higher cumulative KV re-read overhead ($\sim 35 \times 34 \approx \mathbf{1,190\text{ ms}}$ TTFT).

---

## 4. Minimal Code Pattern

```python
from __future__ import annotations

from collections import deque
from dataclasses import dataclass, field
import math


@dataclass
class SequenceState:
    req_id: str
    prompt_len: int
    max_output_len: int
    prefilled: int = 0
    decoded: int = 0
    kv_tokens: int = 0  # exact number of tokens materialized in KV blocks
    block_ids: list[int] = field(default_factory=list)

    @property
    def is_prefill_done(self) -> bool:
        return self.prefilled >= self.prompt_len

    @property
    def is_finished(self) -> bool:
        return self.decoded >= self.max_output_len


class PagedBlockManager:
    """Block allocator with reference counts for Copy-on-Write sharing."""
    def __init__(self, num_blocks: int, block_size: int = 16):
        self.block_size = block_size
        self.free_blocks: deque[int] = deque(range(num_blocks))
        self.ref_counts: dict[int, int] = {}

    def free_count(self) -> int:
        return len(self.free_blocks)

    def blocks_needed_for_append(self, seq: SequenceState, new_kv_tokens: int) -> int:
        cur_blocks = len(seq.block_ids)
        next_blocks = math.ceil((seq.kv_tokens + new_kv_tokens) / self.block_size)
        # If writing into a shared partially full tail block, copy it first (CoW)
        cow_extra = (
            1 if (seq.block_ids and self.ref_counts[seq.block_ids[-1]] > 1
                  and seq.kv_tokens % self.block_size != 0) else 0
        )
        return max(0, next_blocks - cur_blocks) + cow_extra

    def allocate_append(self, seq: SequenceState, new_kv_tokens: int) -> bool:
        needed = self.blocks_needed_for_append(seq, new_kv_tokens)
        if needed > self.free_count():
            return False
        # Perform CoW if tail block is shared and partially full
        if seq.block_ids and self.ref_counts[seq.block_ids[-1]] > 1 and seq.kv_tokens % self.block_size != 0:
            old_blk = seq.block_ids.pop()
            self.ref_counts[old_blk] -= 1
            new_blk = self.free_blocks.popleft()
            self.ref_counts[new_blk] = 1
            seq.block_ids.append(new_blk)
            needed -= 1
        for _ in range(needed):
            blk = self.free_blocks.popleft()
            self.ref_counts[blk] = 1
            seq.block_ids.append(blk)
        return True

    def fork_cow(self, parent: SequenceState, child_id: str) -> SequenceState:
        for blk in parent.block_ids:
            self.ref_counts[blk] += 1
        return SequenceState(
            req_id=child_id, prompt_len=parent.prompt_len,
            max_output_len=parent.max_output_len, prefilled=parent.prefilled,
            decoded=parent.decoded, kv_tokens=parent.kv_tokens,
            block_ids=list(parent.block_ids),
        )

    def free_sequence(self, seq: SequenceState) -> None:
        for blk in seq.block_ids:
            self.ref_counts[blk] -= 1
            if self.ref_counts[blk] == 0:
                del self.ref_counts[blk]
                self.free_blocks.append(blk)
        seq.block_ids.clear()


class ChunkedContinuousScheduler:
    """Iteration-level scheduler combining continuous batching, chunked prefill, and preemption."""
    def __init__(self, block_mgr: PagedBlockManager, max_batched_tokens: int = 512):
        self.bm = block_mgr
        self.max_batched_tokens = max_batched_tokens
        self.running: list[SequenceState] = []
        self.waiting: deque[SequenceState] = deque()

    def step(self) -> list[tuple[str, int]]:
        scheduled: list[tuple[SequenceState, int]] = []
        budget = self.max_batched_tokens

        # 1. Schedule active decode requests (1 new KV token each); preempt LIFO if KV full
        i = 0
        while i < len(self.running) and budget > 0:
            seq = self.running[i]
            if not seq.is_prefill_done:
                i += 1
                continue
            if self.bm.allocate_append(seq, 1):
                scheduled.append((seq, 1))
                budget -= 1
                i += 1
            else:
                victim = self.running.pop()  # LIFO preemption by recomputation
                self.bm.free_sequence(victim)
                victim.prefilled, victim.decoded, victim.kv_tokens = 0, 0, 0
                self.waiting.appendleft(victim)

        # 2. Fill remaining token budget with chunked prefills
        candidates = [s for s in self.running if not s.is_prefill_done] + list(self.waiting)
        for seq in candidates:
            if budget <= 0:
                break
            chunk = min(budget, seq.prompt_len - seq.prefilled)
            if chunk > 0 and self.bm.allocate_append(seq, chunk):
                if seq in self.waiting:
                    self.waiting.remove(seq)
                    self.running.append(seq)
                scheduled.append((seq, chunk))
                budget -= chunk

        # 3. Advance state (1-to-1 KV block invariant) & evict completed requests immediately
        done: list[SequenceState] = []
        for seq, toks in scheduled:
            seq.kv_tokens += toks
            if not seq.is_prefill_done:
                seq.prefilled += toks
                if seq.is_prefill_done:
                    seq.decoded += 1  # token 1 sampled from prefill logits; its KV enters next step
            else:
                seq.decoded += 1
            assert len(seq.block_ids) == math.ceil(seq.kv_tokens / self.bm.block_size)
            if seq.is_finished:
                done.append(seq)

        for seq in done:
            self.running.remove(seq)
            self.bm.free_sequence(seq)
        return [(seq.req_id, toks) for seq, toks in scheduled]


if __name__ == "__main__":
    bm = PagedBlockManager(num_blocks=16, block_size=16)
    sched = ChunkedContinuousScheduler(bm, max_batched_tokens=20)
    sched.waiting.append(SequenceState("r1", prompt_len=16, max_output_len=4))
    sched.waiting.append(SequenceState("r2", prompt_len=20, max_output_len=3))
    while sched.waiting or sched.running:
        sched.step()
    assert bm.free_count() == 16  # all KV blocks cleanly freed
```

---

## 5. Failure Modes, Tradeoffs & Production Reality

### Serving Engine Comparison
| Engine | Memory & Prefix Design | Scheduling Strength | Peak Throughput | Deployment Friction | Best Fit |
|---|---|---|---|---|---|
| **vLLM** | PagedAttention + chained block-hash APC + CoW | Continuous batching, chunked prefill, widest model & LoRA support | High | Low (`pip install`, fast startup) | Default general-purpose multi-tenant API serving |
| **SGLang** | Paged KV + **RadixAttention** (radix prefix tree + LRU) | Zero-overhead prefix reuse + **compressed FSM** structured output | High (leads on high prefix reuse) | Low–Moderate | Agentic loops, multi-turn chat, tree search, JSON/grammar APIs |
| **TensorRT-LLM (+ Triton)** | Paged KV + AOT compiled static/dynamic profiles | In-flight batching, aggressive kernel fusion, earliest FP8/FP4 | **Highest** (+10–30% on NVIDIA) | High (20–60 min build per GPU/model/TP) | Stable models on homogeneous NVIDIA H100/H200/B200 clusters |
| **llama.cpp / Modular MAX** | GGUF block quants (CPU/Metal) / Mojo portable kernels | Lightweight single-node / vendor-neutral kernels | Low–Med (llama.cpp CPU) / High (MAX GPU) | Low (llama.cpp) / Emerging (MAX) | Local/edge (llama.cpp); avoiding CUDA lock-in (MAX) |

### What Breaks First in Production
- **Preemption Thrashing Spiral:** Admitting bursts of long-generation requests fills 100% of KV blocks; the scheduler enters a loop preempting and recomputing sequences repeatedly, driving goodput toward zero. *Fix:* Cap `--max-num-seqs`, tune KV headroom (`--gpu-memory-utilization`), and enforce upstream admission control.
- **Wrong Block Size ($B_{\text{tok}}$):** Too small ($B_{\text{tok}} = 4$) bloats block-table metadata and lowers attention kernel vectorization; too large ($B_{\text{tok}} = 64\text{–}128$) reintroduces internal fragmentation on short requests and lowers prefix-cache hit granularity. Standard sweet spot is **$16$** (or **$32$** for very long contexts).
- **Aggressive Prefix Caching Squeezing Live Concurrency:** Keeping stale cached prefix blocks pinned or consuming HBM limits active batch capacity if eviction lags; additionally, a single changed timestamp token at index 5 invalidates the entire downstream prefix!
- **TensorRT-LLM Engine Mismatch:** An engine compiled for H100 TP=4 (`max_batch=64, max_seq=8192`) refuses to boot on A100 or serve a 16K prompt without a full rebuild.

---

## 6. Interview Angles

### Q1 (Easy): How does continuous batching differ from static batching, and why did it need PagedAttention to work cleanly?
**Answer:**
Static batching groups $B$ requests, pads them to the longest sequence, and holds all slots until the slowest sequence emits EOS—causing GPU bubble waste whenever short responses finish early. **Continuous batching** schedules at the *iteration* (single forward-step) level: finished sequences are evicted after any step and queued requests immediately occupy their slots, lifting utilization from ~25–30% to >80%. Without **PagedAttention**, mixing requests at arbitrary offsets and unpredictable output lengths caused massive contiguous KV fragmentation and copy-resizing stalls; PagedAttention lets sequences allocate non-contiguous 16-token blocks incrementally so slots can enter and exit every step with $<4\%$ memory waste.

**Cross-questions to expect:**
- *Continuous batching admits new requests mid-generation. What downside does that impose on already-streaming requests?* -> Admitting a newcomer mid-flight increases active batch size (raising HBM KV traffic) and injects prefill compute into shared steps, causing **TPOT jitter** for users already streaming.
- *What happens if a request is scheduled for decode and there are zero free KV blocks?* -> The scheduler must **preempt** another sequence (via recomputation or CPU swap), converting silent fragmentation into tail-latency preemption spikes.

**Trap:** Claiming continuous batching improves single-user latency ($B=1$). At $B=1$, there is no batch; continuous batching boosts **fleet throughput and queueing wait**, often at a slight *cost* to individual decode smoothness under high load.

---

### Q2 (Medium): Explain vLLM PagedAttention's Copy-on-Write and preemption failure mode. When do you choose recomputation vs. CPU swapping?
**Answer:**
PagedAttention divides physical KV memory into fixed 16-token blocks with reference counts and per-request block tables. When multiple sequences share a prefix (system prompt, beam search, `best_of=N`), they point to the same physical blocks (`ref_count > 1`). Copy-on-Write defers duplication until a child sequence diverges and mutates a partially filled block, saving memory and prefill compute.
However, lazy on-demand allocation allows the engine to **overcommit** HBM: if all admitted sequences grow simultaneously, free blocks hit zero mid-generation. The scheduler then preempts a victim sequence:
- **Recomputation** drops its KV blocks and re-prefills prompt + generated tokens later. It avoids host PCIe bottlenecks and dominates for **short-to-medium contexts** (<4K–8K) on fast Hopper/Blackwell Tensor Cores.
- **CPU Swapping** copies KV blocks over PCIe to pinned host DRAM, avoiding re-prefill compute when contexts are **very long** (>16K–32K) and PCIe Gen5 bandwidth is uncontended.

**Cross-questions to expect:**
- *Why does LIFO preemption outperform FIFO preemption under transient bursts?* -> Preempting the most recently admitted sequence discards the least already-invested KV work while letting older, near-completion requests finish and permanently free large pools of blocks.
- *Why doesn't contiguous pre-allocation experience preemption?* -> Contiguous allocation denies admission upfront whenever `max_model_len` doesn't fit—trading low utilization (40–80% waste) for zero mid-generation preemption risk.

**Trap:** Treating PagedAttention as zero-downside free memory. PagedAttention trades static fragmentation waste for **dynamic overcommitment and preemption risk**, requiring tuning of `--max-num-seqs`, admission limits, and preemption mode.

---

### Q3 (Hard): Compare vLLM's flat prefix caching with SGLang's RadixAttention, and explain how chunked prefill interacts with both under mixed short/long prompts.
**Answer:**
vLLM's Automatic Prefix Caching hashes complete $B_{\text{tok}}$-token blocks chained sequentially into a flat hash table, hitting on exact block-aligned prefix matches. **SGLang's RadixAttention** indexes variable-length cached KV prefixes in a **Radix Tree** managed by LRU eviction, matching arbitrary longest common prefixes across dynamically branching workloads—multi-turn conversations, tree-of-thought branches, and agent tool trajectories where prefixes grow incrementally and diverge at varying token offsets. On single-turn requests with unique prompts, both degrade to no cache hits; on multi-turn/agentic traffic, RadixAttention yields substantially higher hit rates.
When mixing long (16K+) cold prefills with active decodes, **chunked prefill** splits the prefill across steps using a token budget (`max_num_batched_tokens`), interleaving active decodes into the same fused forward pass. Crucially, chunked prefill **reduces cache misses' blast radius on TPOT** (bounding stalls to one chunk duration rather than the full 16K prompt), while trading slightly higher mean TPOT and repeated KV cache reads across chunks.

**Cross-questions to expect:**
- *If your workload has 50K-token documents with a tiny 200-token system prompt at the start and variable user queries at the end, does RadixAttention beat flat block hashing?* -> If each document is queried repeatedly across users (RAG over hot corpora), both hit on the shared document prefix; if every request sends a unique 50K document, neither prefix cache saves much—chunked prefill or disaggregated prefill/decode is what protects TPOT.
- *What happens if a dynamic timestamp like `Current time: 12:04:01` is injected at the start of every system prompt?* -> It destroys **100%** of prefix cache hits in both vLLM and RadixAttention because prefix trees require an *exact token prefix match from index 0*. Always push volatile fields to the **end** of the prompt.

**Trap:** Claiming chunked prefill reduces total compute or strictly improves all latencies. Chunked prefill is a **scheduling fairness knob**: it trades a slight overhead in cumulative KV reads and average TPOT/TTFT to slash **tail TPOT jitter** caused by head-of-line prefill blocking.

---

## 7. Takeaways & Connections

- **Key Takeaways:**
  - Serving engines differentiate on **Memory Management** (PagedAttention, RadixAttention) and **Scheduling** (continuous batching, chunked prefill), while sharing similar kernel foundations (FlashAttention).
  - PagedAttention eliminates up to 80% of contiguous reservation waste via 16-token blocks and CoW sharing, introducing dynamic **preemption** under overcommitment.
  - Chunked prefill is a fairness mechanism that protects decode smoothness (TPOT) from long-prompt head-of-line blocking at a small cost to prefill overhead.
- **Connections:**
  - Roofline physics driving why batching and chunking behave this way -> [Inference Physics (Prefill, Decode & Roofline)](./01-inference-physics-prefill-decode-and-roofline.md)
  - Breaking co-located prefill/decode coupling altogether -> [Speculative Decoding, Disaggregated P/D & Multi-LoRA](./03-speculative-decoding-and-advanced-serving.md)
  - Constrained decoding FSM theory -> [Structured Outputs & Constrained Decoding](../02-python-and-api-foundations/04-structured-outputs-and-constrained-decoding.md)
  - Cluster-level prefix routing across replicas -> [Distributed Serving, Prefix Routing & Multi-Tenancy](./06-distributed-serving-routing-and-multi-tenancy.md)
  - Application-layer prompt & semantic caching -> [Caching Strategies for LLMs](../13-ai-architecture-and-llmops/02-caching-strategies-for-llms.md)
