---
module: "12 — Inference Serving & AI Infra"
topic: "GPU Hardware & Parallelism"
subtopic: "Interconnects, NCCL Collectives & Parallelism Topology"
prerequisites: ["Inference Physics (Prefill, Decode & Roofline)"]
difficulty: "advanced"
tags: ["gpu", "nvlink", "pcie", "infiniband", "roce", "nccl", "tensor-parallelism", "pipeline-parallelism", "fsdp", "zero", "expert-parallelism", "context-parallelism"]
status: "unread"
---
# GPU Hardware, Interconnects & Parallelism

```mermaid
flowchart TB
    subgraph N0["Node 0 - Intra-Node NVLink / NVSwitch Domain (400-1800 GB/s)"]
        G0["GPU 0 - TP Rank 0 / EP 0"] <-->|"NVLink All-Reduce & All-to-All"| G1["GPU 1 - TP Rank 1 / EP 1"]
        G1 <-->|"NVLink"| G2["GPU 2 - TP Rank 2 / EP 2"]
        G2 <-->|"NVLink"| G3["GPU 3 - TP Rank 3 / EP 3"]
    end
    subgraph N1["Node 1 - Intra-Node NVLink / NVSwitch Domain"]
        G4["GPU 4 - TP Rank 0 / PP Stage 1"] <-->|"NVLink"| G5["GPU 5 - TP Rank 1 / PP Stage 1"]
        G5 <-->|"NVLink"| G6["GPU 6 - TP Rank 2 / PP Stage 1"]
        G6 <-->|"NVLink"| G7["GPU 7 - TP Rank 3 / PP Stage 1"]
    end
    N0 -->|"InfiniBand / RoCE GPUDirect RDMA (25-50 GB/s per NIC) - PP Point-to-Point / DP / CP"| N1
```

## 1. The Problem & Intuition

Single-GPU inference breaks down as soon as a model outgrows one device's HBM capacity (a 70B BF16 model needs **140 GB**, exceeding an 80 GB H100), requires lower single-stream latency than one chip's HBM bandwidth can deliver, or trains/serves contexts exceeding local memory. Splitting work across GPUs introduces communication onto the critical path.

Every distributed serving and training bottleneck comes down to **one hardware rule of thumb**: each step down the memory and interconnect hierarchy drops bandwidth by roughly **an order of magnitude** while spiking latency:

| Tier | Fabric / Mechanism | Typical Bandwidth (Order of Magnitude) | Crossed By |
|---|---|---|---|
| **On-chip SRAM** | Registers / Shared Memory | ~10–20 TB/s | Fused kernels (FlashAttention) |
| **Device HBM** | HBM2e / HBM3 / HBM3e | ~2.0–8.0 TB/s | Weight & KV reads every step |
| **Intra-node GPU↔GPU** | NVLink / NVSwitch / AMD xGMI | ~400–1,800 GB/s bidirectional | **Tensor Parallelism (TP)**, **EP** |
| **Intra-node fallback** | PCIe Gen5 (or CPU `SYS` link) | ~64 GB/s (or worse across NUMA) | Misplaced TP — severe bottleneck |
| **Inter-node Fabric** | InfiniBand / RoCE v2 RDMA | ~25–50 GB/s per NIC (400G) | **PP** handoffs, **DP/FSDP**, **CP**, P/D KV transfer |
| **Storage / Object** | NVMe SSD / S3 | ~1–10 GB/s | Model loading, cold KV offload |

**Most distributed serving underperformance is a placement error, not an algorithmic one:** putting high-frequency collectives across slow links kills step time.

---

## 2. First-Principles Mechanics & Math

### GPU Hardware Generations: FLOPs vs. HBM Bandwidth

| Accelerator | HBM Capacity | HBM Bandwidth | Dense BF16 | Dense FP8 | BF16 Ridge ($\text{ops/byte}$) | Intra-Node Fabric |
|---|---|---|---|---|---|---|
| **A100 SXM** | 80 GB HBM2e | 2.04 TB/s | 312 TFLOPS | N/A (624 TOPS INT8) | ~153 | NVLink 3 (600 GB/s) |
| **H100 SXM** | 80 GB HBM3 | 3.35 TB/s | 989 TFLOPS | 1,979 TFLOPS | ~295 | NVLink 4 (900 GB/s) |
| **H200 SXM** | 141 GB HBM3e | 4.80 TB/s | 989 TFLOPS | 1,979 TFLOPS | ~206 | NVLink 4 (900 GB/s) |
| **B200** | 180–192 GB HBM3e | ~8.0 TB/s | ~2,250 TFLOPS | ~4,500 TFLOPS (~9,000 FP4) | ~281 | NVLink 5 (1,800 GB/s) |
| **AMD MI300X** | 192 GB HBM3 | 5.30 TB/s | ~1,307 TFLOPS | ~2,614 TFLOPS | ~247 | xGMI (896 GB/s) |

Notice **H200** keeps H100's compute FLOPs while upgrading HBM to 141 GB @ 4.8 TB/s—lowering the ridge point from 295 to 206 ops/byte and fitting 70B FP8 + huge KV caches on 1–2 GPUs. Similarly, **MI300X**'s 192 GB HBM fits 70B BF16 on one device, avoiding TP collectives entirely, though ROCm/RCCL quantization and kernel support typically lag CUDA.

### Interconnects, Topology & RDMA Fabrics

- **NVLink + NVSwitch:** Point-to-point GPU links paired with a full crossbar switch so every GPU inside an 8-GPU node communicates with every other GPU simultaneously at full NVLink speed without touching PCIe or host CPUs.
- **PCIe & NUMA Traps (`nvidia-smi topo -m`):**
  - `NV#` — Direct NVLink bridges (required for TP/EP).
  - `PIX` / `PXB` — Same PCIe switch/root complex (acceptable for DP, terrible for 70B TP).
  - `SYS` — Crosses CPU sockets over QPI/UPI links (catastrophic latency/bandwidth; never place a TP group across `SYS`).
- **InfiniBand vs. RoCE v2 (GPUDirect RDMA):** GPUDirect RDMA lets the NIC read/write directly into remote GPU HBM bypassing CPU bounces.
  - **InfiniBand:** Dedicated switches with credit-based, hardware-lossless flow control; lowest jitter for training and large-scale P/D clusters.
  - **RoCE v2:** RDMA over converged Ethernet. Lower hardware cost and unified datacenter ops, **but** requires **PFC (Priority Flow Control)** and **ECN** configured cleanly end-to-end; misconfigured PFC triggers packet loss, pathological retransmission storms, and fabric-wide head-of-line blocking under bursts.

### NCCL Collectives & Ring Bandwidth Cost

How do $N$ GPUs sum a tensor of size $S$ without funneling all traffic through one congested master GPU? **Ring `AllReduce`** breaks the operation into two symmetric phases across a logical ring (`GPU 0 -> GPU 1 -> ... -> GPU N-1 -> GPU 0`), each splitting the tensor into $N$ shards of size $S/N$:
1. **Phase 1 — `ReduceScatter` ($N-1$ hops):** Each GPU sends one shard to its clockwise neighbor while receiving and summing an incoming shard from its counter-clockwise neighbor. After $N-1$ hops, each GPU $i$ holds the **exact final sum** for shard $i$ (volume $= S \frac{N-1}{N}$).
2. **Phase 2 — `AllGather` ($N-1$ hops):** Each GPU circulates its completed $1/N$ shard around the ring $N-1$ hops (no addition, just overwrite), leaving every GPU with the complete summed tensor (volume $= S \frac{N-1}{N}$).

```mermaid
flowchart LR
    P0["Split Tensor into N Shards (S/N each)"] -->|"Phase 1: N-1 Ring Hops"| RS["ReduceScatter: GPU i holds Final Sum of Shard i"]
    RS -->|"Phase 2: N-1 Ring Hops"| AG["AllGather: Circulate Completed Shards Around Ring"]
    AG --> DONE["All N GPUs Hold Full Sum (2S*(N-1)/N bytes/GPU)"]
```

| Collective | Semantics | Primary Parallelism User | Ring Bytes Sent per GPU (Payload $S$, $N$ GPUs) |
|---|---|---|---|
| **`all-reduce`** | Reduce (sum) across ranks & broadcast result to all | **TP** (twice per layer), **DDP** | $2 S \frac{N-1}{N} \approx 2 S$ |
| **`reduce-scatter`** | Sum across ranks & shard $1/N$ slice per rank | **ZeRO-2/3**, **FSDP**, TP Sequence Parallel | $S \frac{N-1}{N} \approx S$ |
| **`all-gather`** | Concatenate $1/N$ shards from each rank onto all | **ZeRO-3 / FSDP** weight gather, TP Sequence Parallel | $S \frac{N-1}{N} \approx S$ |
| **`all-to-all`** | Personalized scatter/gather between arbitrary rank pairs | **MoE Expert Parallelism (EP)** | Variable, routing-dependent & bursty |

Note the critical scaling law for ring `all-reduce`: per-GPU **byte volume** ($\approx 2S$) is nearly independent of $N$, whereas **latency** grows linearly with $N$ hops ($\alpha_{\text{lat}} \cdot N$). During small-batch LLM decode, $S$ is tiny (kilobytes to a few megabytes), making TP collectives **latency-bound** rather than bandwidth-bound. Furthermore, collectives act as **hard barriers**: one straggling or degraded GPU stalls the entire group (`NCCL_DEBUG=INFO` reveals chosen trees/rings).

### The Five Parallelism Axes (Serving & Training)

1. **Data Parallelism (DP) & ZeRO-1 / ZeRO-2 / ZeRO-3 (FSDP):**
   - *Inference DP:* Replicate full model across independent GPUs/nodes, split incoming requests. **Zero forward-path collectives** — always the highest throughput per GPU whenever the model + KV cache fits.
   - *Training DP + ZeRO/FSDP:* Standard mixed-precision Adam training on $\Psi$ parameters stores **$16\Psi$ bytes**: $2\Psi$ FP16/BF16 weights, $2\Psi$ FP16/BF16 grads, and $12\Psi$ FP32 optimizer states ($4\Psi$ master weights $+ 4\Psi$ momentum $+ 4\Psi$ variance):
     - **ZeRO-1:** Shards optimizer states across $N$ GPUs $\implies 4\Psi + \frac{12\Psi}{N}$ (same comm volume as DDP).
     - **ZeRO-2:** Shards optimizer + gradients via `reduce-scatter` $\implies 2\Psi + \frac{14\Psi}{N}$ (same comm volume as DDP).
     - **ZeRO-3 / FSDP:** Shards weights, grads, and optimizer $\implies \frac{16\Psi}{N}$ per GPU; issues `all-gather` on weights right before forward/backward of each layer and `reduce-scatter` on grads ($1.5\times$ communication vs. DDP, overlap-hidden when batches are large).

2. **Tensor Parallelism (TP — Megatron Column/Row Split):**
   Shards individual weight matrices across $T$ GPUs within a layer so consecutive pairs require only **one `all-reduce`**:
   - **Column-Parallel Linear ($Y = X W$):** Split $W = [W_1 \mid W_2 \mid \dots \mid W_T]$ along columns $\implies$ each rank computes $Y_i = X W_i$ independently (no comm needed before elementwise GeLU/SwiGLU or softmax!).
   - **Row-Parallel Linear ($Z = Y W'$):** Split $W' = \begin{bmatrix} W'_1 \\ \vdots \\ W'_T \end{bmatrix}$ along rows $\implies$ each rank computes partial sum $Z_i = Y_i W'_i$, summed across ranks via **`all-reduce`**.
   - Applied once to Attention ($W_{QKV}^{\text{col}} \to W_O^{\text{row}}$) and once to FFN ($W_{\text{up/gate}}^{\text{col}} \to W_{\text{down}}^{\text{row}}$): **$2 L$ `all-reduce`s per forward pass** ($160$ barriers for an 80-layer model!).
   - **GQA TP Constraint:** Attention heads shard across TP ranks, so $T$ must divide $H_q$ **and ideally $T \le H_{kv}$**. Setting $T = 16$ on Llama-3 70B ($H_{kv} = 8$) forces replicating KV heads across GPU pairs, sacrificing the KV memory advantage!
   - **Placement Rule:** Keep $T \le$ GPUs per NVLink domain (typically $\le 8$). Never cross nodes.

3. **Pipeline Parallelism (PP — 1F1B & Bubbles):**
   Partitions layers $1 \dots L$ into $S$ sequential stages across nodes. Only small activation tensors ($[B, S_{\text{seq}}, d_{\text{model}}]$) travel point-to-point at stage boundaries, tolerating slower inter-node RDMA links.
   - **Why `1F1B` Beats Naive GPipe:** GPipe pushes *all* $M$ microbatches forward before starting any backward pass, forcing Stage 0 to hold $M$ microbatches' activations in HBM simultaneously ($O(M)$ memory). **`1F1B` (One Forward, One Backward)** starts the backward pass immediately after the pipeline warms up ($S$ forward steps), then strictly alternates **1 Forward, 1 Backward** per stage—capping peak stored activations at **$O(S)$** while keeping the identical pipeline bubble:
     $$\text{Bubble Fraction} = \frac{S - 1}{M + S - 1}$$
     Interleaved `1F1B` ($v$ virtual layer chunks per rank) shrinks the bubble $v\times$ at the cost of $v\times$ point-to-point handoffs.

```mermaid
flowchart LR
    W["Warmup Phase (S-1 Forward Steps)"] --> SS["Steady State (1F1B Alternation: Caps Activations at O(S))"]
    SS --> CD["Cooldown Phase (Drain Remaining Backwards)"]
    W & CD --> BUB["Pipeline Idle Bubble = (S - 1) / (M + S - 1)"]
```

   - **Serving Caveat:** Interactive serving has no backward pass and tiny decode microbatch counts $M$, leaving bubbles exposed and inflating single-request latency. Use PP in serving **only as a capacity fallback when a model cannot fit inside one node**.

4. **Expert Parallelism (EP):**
   Shards MoE experts across devices; routes tokens via **`all-to-all`** dispatch $\to$ expert MLP $\to$ **`all-to-all`** combine. Unlike TP's fixed tensor shapes, `all-to-all` volume depends dynamically on router gating: skewed routing overloads hot experts into **stragglers** that stall the barrier. Mitigate with capacity factors, load-balancing losses, hot-expert replication, and keeping EP inside NVLink domains (or high-radix fabrics).

5. **Context Parallelism (CP):**
   Shards the **sequence dimension** across $C$ GPUs for ultra-long contexts (128K–1M+ tokens) where single-sequence activations or KV cache overflow one TP group. **Ring Attention** rotates $K, V$ blocks sequentially around a ring of GPUs while overlapping communication with local FlashAttention tile compute.

---

## 3. Worked Numerical Example

### Example 1: Why TP Fails Across Nodes (80-Layer 70B Decode)
Serve **Llama-3 70B** ($L = 80$, $d_{\text{model}} = 8,192$) at batch $B = 32$ in BF16 across $T = 8$ GPUs:
- Activation tensor per `all-reduce`: $S = 32 \times 8,192 \times 2\text{ B} = \mathbf{512\text{ KiB}}$.
- Ring `all-reduce` bytes moved per GPU per collective: $2 \times 512\text{ KiB} \times \frac{7}{8} = 896\text{ KiB}$.
- Across $2L = 160$ collectives/token: $160 \times 896\text{ KiB} = \mathbf{140\text{ MiB}}$ moved per GPU per forward pass.
- **Latency comparison (small-message latency dominates):**
  - **Intra-node NVLink 4** ($\sim 6\text{ }\mu\text{s}$ per collective): $160 \times 6\text{ }\mu\text{s} \approx \mathbf{0.96\text{ ms}}$ overhead (easily absorbed alongside $\sim 12\text{ ms}$ HBM read).
  - **PCIe / `SYS` NUMA hop** ($\sim 35\text{ }\mu\text{s}$): $160 \times 35\text{ }\mu\text{s} = \mathbf{5.6\text{ ms}}$ overhead.
  - **Cross-node InfiniBand/Ethernet** ($\sim 120\text{ }\mu\text{s}$): $160 \times 120\text{ }\mu\text{s} = \mathbf{19.2\text{ ms}}$ pure sync overhead—more than doubling token latency!

### Example 2: ZeRO-1/2/3 Training Memory on 64 GPUs (70B Mixed Precision)
Total state $\approx 16 \times 70\text{B} = \mathbf{1,120\text{ GB}}$ (before activations):
- **DDP:** $1,120\text{ GB/GPU}$ (OOM).
- **ZeRO-1:** $280 + 840 / 64 = \mathbf{293.1\text{ GB/GPU}}$ (still OOM on 80 GB).
- **ZeRO-2:** $140 + 980 / 64 = \mathbf{155.3\text{ GB/GPU}}$ (still OOM on 80 GB).
- **ZeRO-3 (FSDP):** $1,120 / 64 = \mathbf{17.5\text{ GB/GPU}}$ for weights+grads+optimizer, leaving $>60\text{ GB/GPU}$ for activations and batches!

### Example 3: PP Bubble Fraction ($S = 4$ Stages)
$$\text{At } M = 4\text{ microbatches: } \frac{4-1}{4+4-1} = \frac{3}{7} = \mathbf{42.9\%\text{ idle!}} \qquad \text{At } M = 32\text{ microbatches: } \frac{3}{32+3} = \mathbf{8.6\%\text{ idle}}$$

---

## 4. Minimal Code Pattern

```python
import torch
import torch.nn as nn
import torch.distributed as dist


class MegatronMLPShard(nn.Module):
    """
    One tensor-parallel MLP block: ColumnParallel (no comm) -> GeLU -> RowParallel (1 all-reduce).
    Avoids intermediate synchronization between the two linear projections.
    """
    def __init__(self, d_model: int, d_ff: int, tp_group: dist.ProcessGroup):
        super().__init__()
        self.tp_group = tp_group
        tp_size = dist.get_world_size(tp_group)
        assert d_ff % tp_size == 0
        shard_ff = d_ff // tp_size

        # Column-split W_in: [d_model, d_ff / tp_size] -> output partitioned along features
        self.w_col = nn.Linear(d_model, shard_ff, bias=False)
        # Row-split W_out: [d_ff / tp_size, d_model] -> partial sums across TP ranks
        self.w_row = nn.Linear(shard_ff, d_model, bias=False)

    def forward(self, x: torch.Tensor) -> torch.Tensor:
        # Elementwise activation executes independently per shard (zero comm)
        h = torch.nn.functional.gelu(self.w_col(x))
        partial_out = self.w_row(h)
        # Reconcile partial sums across all TP ranks with a single all-reduce
        dist.all_reduce(partial_out, op=dist.ReduceOp.SUM, group=self.tp_group)
        return partial_out
```

```bash
# Always verify physical GPU interconnect before launching TP/EP workloads:
nvidia-smi topo -m                 # Confirm TP ranks sit on NV# (NVLink), NEVER SYS or PXB
NCCL_DEBUG=INFO python serve.py    # Inspect chosen NCCL rings/trees and RDMA NIC selection
```

---

## 5. Failure Modes, Tradeoffs & Production Reality

| Axis / Choice | Memory Saved | Comm Pattern | Serving Role | What Breaks First |
|---|---|---|---|---|
| **DP** (Inference) | None ($1\times$ replica) | None in forward path | **Default for throughput** when model fits on 1 GPU | Exceeding single-GPU HBM or TTFT SLA |
| **TP** | Weights & KV $\div T$ | `all-reduce` $\times 2L$ | Fit model on node + cut TTFT/TPOT latency | Crossing NVLink (`SYS`/`PXB`/network) or $T > H_{kv}$ |
| **PP** | Weights & KV $\div S$ | Point-to-point activations | Fit models exceeding **one full node** (e.g., 405B+) | Pipeline bubbles $\frac{S-1}{M+S-1}$ inflating interactive TPOT |
| **EP** | Experts $\div E$ (total RAM unchanged) | `all-to-all` dispatch/combine | Scale sparse MoE models (e.g., DeepSeek/Mixtral) | Hot-expert routing skew creating straggler barriers |
| **CP** | Activations/KV $\div C$ | Ring P2P $K, V$ blocks | Ultra-long contexts (128K–1M+) | Low-compute short sequences failing to hide ring comms |
| **FSDP / ZeRO-3** | Full $16\Psi \div N$ | `all-gather` + `reduce-scatter` | Large-scale training & fine-tuning | Small microbatches failing to hide weight `all-gather` |

**Production reality:** A single degraded GPU link or NIC hangs or throttles every collective barrier across the entire TP/PP/EP group. Meanwhile, on RoCE v2 clusters, misconfigured PFC switches cause tail-latency spikes across seemingly unrelated inference jobs sharing the Ethernet fabric.

---

## 6. Interview Angles

### Q1 (Easy): How do Tensor Parallelism (TP) and Pipeline Parallelism (PP) differ, and why does production serving keep TP intra-node and PP inter-node?
**Answer:**
- **TP** splits weight matrices inside every layer across GPUs using Megatron column/row sharding, shrinking both weights and KV cache per device and cutting single-request latency—at the cost of **two synchronous `all-reduce` barriers per transformer layer** ($160$ syncs/token on an 80-layer model).
- **PP** assigns contiguous blocks of layers to different stages, transferring only small activation tensors point-to-point at stage boundaries.
Because TP pays collective latency 160 times per token on the critical path, it requires intra-node **NVLink/NVSwitch** (400–1,800 GB/s, microsecond hops); crossing inter-node InfiniBand/RoCE crashes throughput. Conversely, PP sends far fewer, point-to-point messages, matching inter-node links—at the cost of pipeline bubbles $\frac{S-1}{M+S-1}$ that hurt interactive decode latency.

**Cross-questions to expect:**
- *If your model fits on 1 GPU (e.g., 8B BF16 on H100) and you have an 8-GPU node, should you run TP=8 or 8× DP replicas?* -> **8× DP replicas** for throughput (zero collectives, 8× independent schedulers), unless you have an ultra-strict single-stream TTFT SLA that justifies sacrificing aggregate throughput for TP=2/4 latency reduction.
- *What breaks if you set TP=16 on Llama-3 70B?* -> Llama-3 70B uses GQA with **$H_{kv} = 8$**. Past TP=8, KV heads cannot be sharded further and must be replicated across ranks, wasting KV HBM and crossing node boundaries simultaneously.

**Trap:** Framing TP vs. PP as a single-choice question. Multi-node models (405B+) combine **both**: TP within each 8-GPU NVLink node, PP across nodes, and DP across multi-node replicas.

---

### Q2 (Medium): Explain ZeRO-1, ZeRO-2, and ZeRO-3 (FSDP) memory scaling and communication tradeoffs compared to DDP.
**Answer:**
Standard mixed-precision Adam training holds $16\Psi$ bytes per GPU ($2\Psi$ FP16 weights $+ 2\Psi$ grads $+ 12\Psi$ FP32 master weights & Adam states). DDP replicates all $16\Psi$ on every GPU and `all-reduce`s gradients once per step ($2\Psi$ comm).
- **ZeRO-1** partitions the $12\Psi$ optimizer states across $N$ ranks ($4\Psi + 12\Psi/N$ memory) by swapping `all-reduce` for `reduce-scatter` + `all-gather` on updated weights—**identical $2\Psi$ communication volume** to DDP.
- **ZeRO-2** additionally shards the $2\Psi$ gradients ($2\Psi + 14\Psi/N$ memory), still at **$2\Psi$ communication volume**.
- **ZeRO-3 / FSDP** shards the $2\Psi$ parameters as well ($\frac{16\Psi}{N}$ memory total), issuing an `all-gather` before each layer's forward and backward passes and `reduce-scatter` on grads—raising communication by **$1.5\times$ ($3\Psi$)**, hidden by prefetching layer $l+1$ while computing layer $l$.

**Cross-questions to expect:**
- *Why don't we use ZeRO-3 / FSDP for real-time interactive LLM inference?* -> Interactive decode at low batch reads weights once per token in a bandwidth-bound pass; executing an inter-GPU `all-gather` of every layer's weights over the network before computing 1 token would turn HBM-bandwidth-bound decode into network-bandwidth-bound collapse!
- *When does FSDP fail to hide its extra `all-gather` latency?* -> Small per-GPU microbatch sizes (insufficient compute duration to overlap prefetch) or slow inter-node PCIe/Ethernet links.

**Trap:** Saying ZeRO-1 and ZeRO-2 add extra network communication compared to DDP. Splitting `all-reduce` into `reduce-scatter` (grads) + `all-gather` (params) transfers the **exact same $2\Psi$ total bytes**! Only ZeRO-3 adds the extra forward `all-gather` ($+1\Psi$).

---

### Q3 (Hard): A 70B TP=4 deployment suddenly drops 3× in throughput on a newly provisioned Kubernetes node with identical H100 GPUs. Walk through your root-cause diagnosis, and contrast TP failures with MoE Expert Parallelism (EP) scaling failures.
**Answer:**
**TP Diagnosis:**
1. Run `nvidia-smi topo -m` inside the container: verify whether the 4 allocated GPUs show `NV#` to each other or `SYS`/`PXB`. Schedulers allocating by GPU count (`nvidia.com/gpu: 4`) without topology awareness frequently assign GPUs straddling PCIe switches or CPU sockets—forcing 160 `all-reduce`s/token across slow `SYS`/PCIe paths.
2. Check `NCCL_DEBUG=INFO` logs to confirm whether NCCL fell back to `SHM`/`Socket` instead of NVLink/P2P, and check `dmesg` / DCGM for NVLink errors or Xid faults.
3. For cross-node P/D or PP links on RoCE, check switch ECN/PFC counters for congestion spreading.

**Contrast with EP (`all-to-all`) failures:** TP issues deterministic, uniform collectives regardless of input tokens. **MoE EP** issues dynamic `all-to-all` dispatch/combine traffic determined by router gating:
- Even on a healthy NVLink topology, **routing skew** sends disproportionate tokens to a few popular experts, overloading those GPUs into **stragglers** while all other devices stall at the `all-to-all` barrier.
- Mitigations require **load-balancing auxiliary losses** during training, **hot-expert replication** across ranks, or **capacity factors** that drop/reroute overflow tokens—none of which apply to TP.

**Cross-questions to expect:**
- *If a single GPU in a TP=8 group suffers an uncorrectable ECC Xid error and hangs, what happens to requests hitting the other 7 GPUs?* -> Every `all-reduce` is a blocking barrier; all 7 healthy GPUs hang indefinitely until NCCL watchdog timeout triggers, requiring full replica termination and Kubernetes pod replacement.
- *Why do MoE models save training/inference FLOPs yet still force multi-GPU deployment?* -> Total memory scales with **all experts** (e.g., 8×22B or 671B total), while active FLOPs scale only with top-$k$ routed experts—trading FLOPs for HBM capacity.

**Trap:** Looking only at GPU count and HBM size in Kubernetes pod specs. Without topology-aware GPU scheduling (`NV#` pinning) and RoCE/IB health verification, identical GPU SKUs deliver wildly different serving throughput.

---

## 7. Takeaways & Connections

- **Key Takeaways:**
  - Respect the **10×-per-tier bandwidth cliff**: keep latency-critical `all-reduce` (TP) and bursty `all-to-all` (EP) inside **NVLink/NVSwitch domains**; reserve **InfiniBand/RoCE RDMA** for PP stage boundaries, DP/FSDP, CP, and disaggregated KV transfers.
  - Pure **DP** maximizes throughput whenever the model fits on 1 GPU; **TP** buys memory headroom + latency up to $T \le H_{kv}$ inside one node; **PP** buys cross-node capacity at the expense of $\frac{S-1}{M+S-1}$ bubbles.
  - Verify topology (`nvidia-smi topo -m`) and collectives (`NCCL_DEBUG=INFO`) before blaming engine kernels.
- **Connections:**
  - Single-GPU physics motivating why TP and HBM bandwidth matter -> [Inference Physics (Prefill, Decode & Roofline)](./01-inference-physics-prefill-decode-and-roofline.md)
  - MoE expert routing mechanics -> [Mixture of Experts (MoE)](../09-model-architectures-and-families/03-mixture-of-experts.md)
  - Disaggregated RDMA KV transfers (NIXL / Mooncake) -> [Speculative Decoding, Disaggregated P/D & Multi-LoRA](./03-speculative-decoding-and-advanced-serving.md)
  - Cluster-level placement & multi-tenancy -> [Distributed Serving, Prefix Routing & Multi-Tenancy](./06-distributed-serving-routing-and-multi-tenancy.md)
  - Translating TP degree into node & HA sizing -> [Serving Economics & Capacity Planning](./07-serving-economics-and-capacity-planning.md)
