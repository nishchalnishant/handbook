---
module: "10 — Systems and Scale"
topic: "Distributed Training and Serving Reliability"
subtopic: "Ring-AllReduce, ZeRO-1/2/3 & FSDP Memory Math, Tensor/Pipeline Parallelism, Elastic Checkpointing, and Failover"
prerequisites: ["03-cost-optimization-and-finops.md", "../05-deep-learning-core/09-pytorch-fundamentals.md"]
difficulty: "advanced"
tags: ["ddp", "fsdp", "zero", "ring-allreduce", "tensor-parallelism", "pipeline-parallelism", "reliability", "circuit-breaker"]
status: "unread"
---
# Distributed Training and Serving Reliability

```mermaid
flowchart TD
    FIT{"Does Model + Optimizer + Activations Fit on 1 GPU?"} -->|"Yes"| DDP["DDP (Replicate Model, Shard Batch, Ring-AllReduce Gradients)"]
    FIT -->|"No (Optimizer/Grads Overflow)"| ZERO2["ZeRO-2 (Shard Optimizer + Grads)"]
    FIT -->|"No (Weights + Activations Overflow)"| FSDP["ZeRO-3 / FSDP + Activation Checkpointing"]
    FSDP -->|"Still Tight or Latency-Bound Step"| MP["3D Parallelism: TP (Intra-Node NVLink) + PP (1F1B) + DP"]
    DDP --> REL["Reliability Layer: Elastic Checkpointing + Active-Active Serving + Circuit Breakers"]
    MP --> REL
```

## 1. The Problem & Intuition

Training a modern multi-billion-parameter model or serving thousands of predictions per second exposes two hard physical walls: **single-GPU memory limits** (80 GB on an A100/H100 cannot even hold mixed-precision AdamW states for a 7B model!) and **hardware unreliability at scale**. If a single GPU fails once every 1,000 hours, a 1,000-GPU training cluster loses a node roughly once every hour—turning a naive non-elastic job into an endless restart loop. Meanwhile, on the serving side, a single unhealthy feature store or regional outage can silently degrade model outputs or cascade into a full product outage unless inference fleets isolate faults with circuit breakers and active-active failover.

**The core insight:** scaling ML reliably is an exercise in **memory accounting, collective communication minimization, and fault isolation**. Knowing exactly how many bytes live on each GPU under DDP vs. ZeRO-1/2/3, how much data moves over NVLink vs. InfiniBand during Ring-AllReduce, and how serving degrades gracefully when dependencies fail separates staff-level systems design from trial-and-error cluster debugging.

---

## 2. First-Principles Mechanics

### Data Parallelism & Ring-AllReduce Bandwidth

In **Distributed Data Parallelism (DDP)**, every GPU holds a full replica of the model and processes $1/N$ of the global batch. After local backward passes compute gradients of total size $M$ bytes, workers must sum and distribute the averaged gradient to all $N$ GPUs.

A naive parameter server sends $M$ bytes from every worker to one master and broadcasts $M$ back—bottlenecking the master's NIC at $O(N \cdot M)$. **Ring-AllReduce** arranges the $N$ GPUs in a logical ring and splits the $M$-byte gradient tensor into $N$ chunks of size $M/N$:
1. **Reduce-Scatter phase ($N - 1$ steps):** Each GPU sends and reduces one $M/N$ chunk to its neighbor; after $N-1$ hops, each GPU holds the fully summed value for *one* unique $M/N$ slice. Bytes sent per GPU $= \frac{N-1}{N} M$.
2. **All-Gather phase ($N - 1$ steps):** Each GPU circulates its completed $M/N$ slice around the ring for $N-1$ hops until all GPUs hold the full summed gradient. Bytes sent per GPU $= \frac{N-1}{N} M$.

Total communication volume sent per GPU per training step:

$$V_{\text{Ring-AllReduce}} = 2 \cdot \frac{N - 1}{N} \cdot M$$

Crucially, as $N$ grows, $2\frac{N-1}{N} \to 2$, so **per-GPU bandwidth required becomes independent of cluster size $N$** (while latency scales linearly with $N$, which is why Tree-AllReduce or hierarchical NVLink+InfiniBand rings are used at massive $N$). PyTorch DDP overlaps these bucketed AllReduces with backward-pass compute so communication hides behind layer computation—provided intra-node NVLink (600–900 GB/s) or fast InfiniBand (200–400 Gb/s) keeps pace with compute.

### ZeRO-1 / ZeRO-2 / ZeRO-3 (PyTorch FSDP) Memory Sharding

Standard **mixed-precision AdamW** training for a model with $\Psi$ parameters stores four tensors per replica:
- **Model parameters (BF16/FP16):** $2\Psi$ bytes
- **Gradients (BF16/FP16):** $2\Psi$ bytes
- **FP32 master weights:** $4\Psi$ bytes
- **FP32 Adam first & second moments ($m, v$):** $4\Psi + 4\Psi = 8\Psi$ bytes

Total static model-state memory $= (2 + 2 + 12)\Psi = \mathbf{16\Psi\text{ bytes}}$ (even before activations!). **ZeRO** eliminates replication redundancy across $N$ data-parallel GPUs:

| Strategy | Sharded Across $N$ GPUs | Static Memory per GPU | Extra Communication vs. DDP |
|---|---|---|---|
| **Baseline DDP** | None (all replicated) | $16\Psi$ | $2\Psi$ (1 AllReduce on BF16 grads) |
| **ZeRO-1** | Optimizer states ($12\Psi / N$) | $4\Psi + \frac{12\Psi}{N}$ | Same $2\Psi$ (Reduce-Scatter grads + All-Gather updated params) |
| **ZeRO-2** | Optimizer + Gradients | $2\Psi + \frac{14\Psi}{N}$ | Same $2\Psi$ (Reduce-Scatter grads, discard non-owned grads) |
| **ZeRO-3 / FSDP** | Optimizer + Gradients + Params | $\frac{16\Psi}{N}$ | $3\Psi$ ($+1\Psi$ extra All-Gather of params during forward/backward) |

If activations still overflow VRAM, **gradient (activation) checkpointing** discards intermediate activations during forward and recomputes them on the fly during backward—trading **~30–33% extra FLOPs** for **~60–80% activation memory reduction**.

### 3D Parallelism: Tensor, Pipeline, and Sequence Parallelism

When a single layer or model outgrows ZeRO-3 communication over slow cross-node links, combine parallelism axes:
- **Tensor Parallelism (TP, Megatron-LM):** Splits individual wide linear/attention matrices column-wise then row-wise across GPUs inside one node, requiring **2 All-Reduces per Transformer layer** in forward+backward. Keep TP strictly **intra-node over NVLink**.
- **Pipeline Parallelism (PP):** Assigns contiguous layer stages to separate GPUs across nodes (lightweight point-to-point activation transfers). Naive GPipe fills all micro-batches $m$ across $p$ stages before flushing, leaving a **bubble fraction** $\frac{p - 1}{m + p - 1}$. Using a **1F1B (one-forward-one-backward)** schedule bounds activation memory to $O(p)$ micro-batches instead of $O(m)$, and interleaved virtual stages cut the bubble by $v\times$.
- **Sequence / Context Parallelism (SP/CP):** Splits the sequence dimension across GPUs for ultra-long contexts (where $O(S^2)$ or long-sequence activations blow up memory) and shares LayerNorm/Dropout activations across TP ranks without duplicating them.

### Elastic Checkpointing & Serving Reliability (Failover & Circuit Breakers)

For training runs spanning days, **elastic frameworks** (TorchElastic / `torchrun` rendezvous) dynamically adjust `WORLD_SIZE` when nodes preempt or fail, restoring from the latest verified asynchronous checkpoint. To prevent a bad storage write from corrupting recovery, always write to a staging path (`ckpt.tmp`), verify checksum, and atomically rename while keeping the last $K \ge 2$ snapshots.

On the **serving plane**, reliability rests on three invariants:
1. **Active-active multi-AZ / multi-region routing** with pre-warmed standby capacity so GPU cold starts (10–60 s weight load) never hit user traffic during zonal failover.
2. **Strict per-dependency timeout budgets** (e.g., 10 ms Redis feature-store timeout inside a 100 ms SLA) wrapped in a **Circuit Breaker** (`CLOSED` $\to$ `OPEN` $\to$ `HALF_OPEN`) that short-circuits failing dependencies to a safe fallback (cached features, lightweight in-process logistic/GBM fallback, or conservative rule).
3. **Health checks that test inference**, not just HTTP `/healthz` 200 OK (verify model weights are loaded in VRAM and a synthetic canary tensor scores within valid bounds).

---

## 3. Worked Numerical / Trace Example

Let us size **7B-parameter Transformer training** ($\Psi = 7 \times 10^9$) using **BF16 mixed-precision AdamW** across **$N = 8$ A100-80GB GPUs** on a single node, then trace **Ring-AllReduce** communication time.

**1. Static Memory Breakdown (before activations):**
- BF16 Parameters: $7 \times 10^9 \times 2\text{ B} = \mathbf{14\text{ GB}}$
- BF16 Gradients: $7 \times 10^9 \times 2\text{ B} = \mathbf{14\text{ GB}}$
- FP32 Master Weights + Adam $m, v$: $7 \times 10^9 \times 12\text{ B} = \mathbf{84\text{ GB}}$
- **Baseline DDP per GPU:** $14 + 14 + 84 = \mathbf{112\text{ GB}}$ $\implies$ **OOM on 80 GB A100!**

**2. Apply ZeRO Stages across $N = 8$ GPUs:**
- **ZeRO-1:** $14 + 14 + \frac{84}{8} = 28 + 10.5 = \mathbf{38.5\text{ GB/GPU}}$ (fits, leaves ~41.5 GB for activations + CUDA workspace).
- **ZeRO-2:** $14 + \frac{14 + 84}{8} = 14 + 12.25 = \mathbf{26.25\text{ GB/GPU}}$ (same communication volume as DDP, ~53.75 GB left for larger micro-batches!).
- **ZeRO-3 (FSDP):** $\frac{14 + 14 + 84}{8} = \mathbf{14.0\text{ GB/GPU}}$ (adds $+1\times$ parameter All-Gather traffic, only needed if activations require >50 GB or model is 30B+).

**3. Ring-AllReduce Communication Trace (DDP / ZeRO-2):**
- Gradient payload $M = 14\text{ GB}$ (BF16).
- Bytes sent per GPU in Ring-AllReduce:
  $$V = 2 \cdot \frac{8 - 1}{8} \cdot 14\text{ GB} = 1.75 \times 14 = \mathbf{24.5\text{ GB/GPU}}$$
- Within one NVLink node (~300 GB/s unidirectional effective ring bandwidth per GPU):
  $$T_{\text{comm, NVLink}} \approx \frac{24.5\text{ GB}}{300\text{ GB/s}} \approx \mathbf{81.7\text{ ms}}$$
- Across nodes over 200 Gb/s InfiniBand (= 25 GB/s unidirectional):
  $$T_{\text{comm, IB}} \approx \frac{24.5\text{ GB}}{25\text{ GB/s}} \approx \mathbf{980\text{ ms}}$$
  Overlapping backward compute with Ring-AllReduce hides 82 ms easily inside a ~400 ms step—but over slow Ethernet (10 Gb/s = 1.25 GB/s), $24.5 / 1.25 = \mathbf{19.6\text{ s}}$ communication stalls the GPUs completely!

**4. Pipeline Bubble Check:**
With $p = 4$ pipeline stages and $m = 16$ micro-batches, the bubble idle fraction is $\frac{4 - 1}{16 + 4 - 1} = \frac{3}{19} \approx \mathbf{15.8\%}$ (vs. $42.9\%$ if $m = 4$).

---

## 4. Minimal Production / Reference Pattern

```python
from __future__ import annotations

import time
from enum import Enum
from typing import Callable, Dict, TypeVar

T = TypeVar("T")


def estimate_zero_memory_gb(params_billions: float, num_gpus: int, zero_stage: int) -> Dict[str, float]:
    """Estimate per-GPU static memory (GB) for mixed-precision AdamW (16 bytes/param total)."""
    if zero_stage not in (0, 1, 2, 3):
        raise ValueError("zero_stage must be 0 (DDP), 1, 2, or 3")
    if num_gpus < 1:
        raise ValueError("num_gpus must be >= 1")

    p_gb = params_billions * 2.0      # BF16 weights
    g_gb = params_billions * 2.0      # BF16 grads
    opt_gb = params_billions * 12.0   # FP32 master + Adam m, v

    if zero_stage == 0:
        total = p_gb + g_gb + opt_gb
    elif zero_stage == 1:
        total = p_gb + g_gb + opt_gb / num_gpus
    elif zero_stage == 2:
        total = p_gb + (g_gb + opt_gb) / num_gpus
    else:
        total = (p_gb + g_gb + opt_gb) / num_gpus

    ring_bytes_gb = 2.0 * ((num_gpus - 1) / num_gpus) * g_gb
    return {"static_mem_gb": round(total, 2), "ring_allreduce_gb_per_gpu": round(ring_bytes_gb, 2)}


class CircuitState(Enum):
    CLOSED = "closed"
    OPEN = "open"
    HALF_OPEN = "half_open"


class ServingCircuitBreaker:
    """Protect inference path from cascading feature-store or downstream timeouts."""

    def __init__(self, failure_threshold: int = 5, recovery_timeout_s: float = 30.0) -> None:
        self.failure_threshold = failure_threshold
        self.recovery_timeout_s = recovery_timeout_s
        self.state = CircuitState.CLOSED
        self.failures = 0
        self.last_failure_ts = 0.0

    def execute(self, primary_fn: Callable[[], T], fallback_fn: Callable[[], T]) -> T:
        now = time.monotonic()
        if self.state == CircuitState.OPEN:
            if (now - self.last_failure_ts) >= self.recovery_timeout_s:
                self.state = CircuitState.HALF_OPEN
            else:
                return fallback_fn()

        try:
            result = primary_fn()
            self.failures = 0
            self.state = CircuitState.CLOSED
            return result
        except Exception:
            self.failures += 1
            self.last_failure_ts = now
            if self.failures >= self.failure_threshold or self.state == CircuitState.HALF_OPEN:
                self.state = CircuitState.OPEN
            return fallback_fn()


if __name__ == "__main__":
    for stage in (0, 1, 2, 3):
        print(f"7B x 8 GPUs ZeRO-{stage}:", estimate_zero_memory_gb(7.0, 8, stage))

    cb = ServingCircuitBreaker(failure_threshold=2, recovery_timeout_s=10.0)
    def flaky_call() -> str:
        raise TimeoutError("feature store timeout")
    print("Call 1:", cb.execute(flaky_call, lambda: "fallback_cached"))
    print("Call 2:", cb.execute(flaky_call, lambda: "fallback_cached"), "state=", cb.state.value)
```

---

## 5. Failure Modes, Tradeoffs & Reality

| Failure Mode | Symptom | Root Cause | Fix |
|---|---|---|---|
| **Straggler stalls in DDP/FSDP** | Cluster GPU utilization drops to 10–20% without errors | One slow GPU, thermal throttling, or uneven batch/sequence length across ranks | Balance token counts per rank, enable NCCL watchdog timeouts, isolate throttled nodes |
| **ZeRO-3 over slow interconnect** | Training throughput drops $3\times$ vs. ZeRO-2 despite plenty of VRAM | Every layer triggers parameter All-Gather across Ethernet/slow links | Drop to ZeRO-2 when model fits, or enable FSDP `HYBRID_SHARD` (shard intra-node only) |
| **Pipeline bubble waste** | GPUs idle $>30\%$ of step time under Pipeline Parallelism | Too few micro-batches ($m \approx p$) or naive GPipe flush | Increase $m \ge 4p$ and switch to **1F1B** or interleaved virtual stages |
| **Silent NaN / corrupted checkpoint** | Resumed job immediately diverges or fails `torch.load` | Preemption killed worker mid-write or unscaled FP16 overflow polluted state | Write atomically via staging file + checksum, keep $N-2$ rollbacks, prefer BF16 |
| **Cold-start thundering herd on autoscale** | p99 serving latency spikes $10\times$ during traffic surges | New pods take 30–60 s to download & load weights while readiness probe fails or leaks traffic | Pre-bake weights in container/NVMe image, keep warm buffer replicas, gate traffic strictly on `/ready` |

**What breaks first in practice:** **ignoring intra-node vs. inter-node topology and silent serving health.** Placing Tensor Parallelism across InfiniBand instead of NVLink kills step time immediately; similarly, serving pods returning HTTP 200 on `/health` before weights finish warming (or while Redis features time out) triggers silent fallback accuracy drops that pass traditional uptime alerts.

---

## 6. Interview Angles

### [Easy] Explain the difference between Data Parallelism (DDP), Tensor Parallelism (TP), and Pipeline Parallelism (PP).
**DDP** replicates the entire model on every GPU, shards the batch, and All-Reduces gradients after backward—ideal whenever the model fits on one GPU. **TP** splits individual layers (attention heads, MLP matrices) across GPUs so one layer runs across multiple devices, requiring 2 All-Reduces per layer and therefore fast intra-node NVLink. **PP** assigns different layers sequentially across GPUs with lightweight point-to-point activation transfers across nodes, introducing pipeline idle "bubbles" that are shrunk via micro-batching and 1F1B scheduling.

**Cross-questions to expect:**
- *Why does adding more GPUs in DDP eventually slow down throughput?* — Global batch size stays bounded (or hurts convergence), so compute time per GPU shrinks while inter-node AllReduce latency grows—dropping the compute-to-communication ratio below efficiency thresholds.
- *Where does FSDP / ZeRO-3 sit relative to DDP and TP?* — FSDP looks like DDP to the user (data-parallel batch sharding), but shards weights/gradients/optimizer states across ranks and All-Gathers parameters layer-by-layer rather than splitting intra-layer GEMMs like TP.

**Trap:** Confusing TP with ZeRO-3: TP splits the matrix *computation* of a single layer across GPUs simultaneously; ZeRO-3 reconstructs the full layer on every GPU right before computing it.

### [Medium] A 7B model OOMs on 8× 80 GB A100s in DDP. Walk through the exact memory math and the fastest way to make it fit.
Under mixed-precision AdamW, static state requires $16\Psi$ bytes: 14 GB BF16 weights + 14 GB BF16 grads + 28 GB FP32 master weights + 56 GB FP32 Adam moments = **112 GB per GPU** before activations—exceeding 80 GB. Switching to **ZeRO-2** across 8 GPUs keeps weights replicated (14 GB) and shards grads + optimizer states ($(14+84)/8 = 12.25$ GB), dropping static memory to **26.25 GB/GPU** with **identical communication volume** to DDP. That leaves >53 GB for activations and batch size scaling; if long sequences still pressure VRAM, enable **activation checkpointing** (recompute activations for ~33% extra FLOPs) before paying ZeRO-3's extra parameter All-Gather cost.

**Cross-questions to expect:**
- *Why prefer ZeRO-2 over ZeRO-3 if both fit?* — ZeRO-2 sends $2\Psi$ bytes per step (same as DDP), whereas ZeRO-3 adds $+1\Psi$ extra parameter All-Gather communication across forward/backward.
- *Why use BF16 over FP16 on A100?* — BF16 shares FP32's 8-bit exponent range, eliminating FP16 gradient underflow and `GradScaler` complexity.

**Trap:** Estimating memory from `7B * 2 bytes = 14 GB` and forgetting FP32 Adam optimizer states ($12\Psi$ bytes), which dominate static training VRAM.

### [Hard] Design the reliability and failover architecture for an online ML inference service with a 99.95% availability and 80 ms p99 latency SLO when its feature store has periodic 500 ms tail spikes.
First, enforce **strict latency budgeting**: cap feature-store client timeout at 10–12 ms (never wait 500 ms inside an 80 ms SLO) and batch multi-entity lookups into a single Redis pipeline call. Second, wrap the feature store inside a **Circuit Breaker** (`CLOSED` $\to$ `OPEN` after e.g. 5 consecutive timeouts or >5% error rate over 10 s, probing via `HALF_OPEN` after 30 s) paired with a **multi-tier fallback ladder**: (1) local in-process LRU feature cache (if tolerable staleness), (2) degraded in-process baseline model using only request-payload features (no external feature store needed), or (3) deterministic safe rule. Third, run **active-active multi-AZ** (or multi-region) deployments with pre-loaded GPU standby capacity and inference-aware readiness probes (`/ready` runs a synthetic forward pass), plus shadow/canary rollback automation so a bad model deploy triggers recovery in <60 s.

**Cross-questions to expect:**
- *What happens if all fallback requests suddenly route to a degraded model—how do you detect that silent accuracy drop?* — Emit a `degraded_fallback_total` metric and alert on fallback ratio $>1\%$; never let a circuit breaker mask an upstream Redis failure silently.
- *Why not just retry the timed-out Redis call 3 times?* — At 80 ms p99, 3 retries with 12 ms timeouts burn 36+ ms and amplify load on an already-struggling Redis cluster (retry storm). Use hedged requests sparingly or fail fast via the circuit breaker.

**Trap:** Relying on Kubernetes liveness/readiness HTTP `200 OK` without testing feature-store timeouts or degraded-mode fallback quality.

---

## 7. Takeaways & Connections

- **Do the memory math before renting GPUs:** Mixed-precision AdamW uses $16\Psi$ static bytes; ZeRO-2 cuts 7B static footprint from 112 GB to 26.25 GB across 8 GPUs without adding communication over DDP.
- **Match parallelism to interconnect speed:** Keep TP inside NVLink nodes; use PP (1F1B) or hybrid-sharded FSDP across InfiniBand nodes; overlap Ring-AllReduce ($2\frac{N-1}{N}M$) with backward compute.
- **Design for partial failure:** Pair elastic Young-Daly checkpointing in training with strict timeout budgets, circuit breakers, and inference-verified readiness probes in serving.
- **Distributed LLM serving & GPU hardware physics:** For NVLink/InfiniBand specs, PagedAttention, continuous batching, and tensor/pipeline parallelism in LLM inference, see [`../../ai-engineering/12-inference-serving-and-ai-infra/05-gpu-hardware-interconnects-and-parallelism.md`](../../ai-engineering/12-inference-serving-and-ai-infra/05-gpu-hardware-interconnects-and-parallelism.md).
- **Previous / Next module:** [03 — Cost Optimization & FinOps](03-cost-optimization-and-finops.md) · [11 — Production ML](../11-production-ml/README.md).
