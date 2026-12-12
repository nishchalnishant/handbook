---
module: "05 — Deep Learning Core"
topic: "PyTorch Fundamentals"
subtopic: "Tensor Strides & Views, Autograd Graph & Version Counters, DataLoader Throughput, torch.amp, torch.compile, and DDP"
prerequisites: ["01-backpropagation.md", "06-optimisers.md", "07-normalization.md"]
difficulty: "intermediate"
tags: ["pytorch", "tensors", "strides", "autograd", "dataloader", "torch-compile", "amp", "ddp"]
status: "unread"
---

# PyTorch Fundamentals

```mermaid
flowchart LR
    DS["Dataset (__len__, __getitem__)"] -->|"num_workers=4, pin_memory=True"| DL["DataLoader<br/>(Prefetched Pinned Host RAM)"]
    DL -->|"to(device, non_blocking=True)"| GPU["GPU HBM Tensor"]
    GPU -->|"torch.compile + torch.amp.autocast"| FWD["Fused Forward Graph"]
    FWD -->|"backward()"| BWD["Autograd VJP +<br/>DDP Bucket AllReduce"]
    BWD -->|"clip_grad_norm_ + step()"| OPT["AdamW Update +<br/>zero_grad(set_to_none=True)"]
```

## 1. The Problem & Intuition

Writing a neural network that merely runs on a toy tensor is easy; writing a PyTorch pipeline that does not silently leak memory, corrupt gradients, or leave a USD 30,000 GPU sitting idle $80\%$ of the time requires understanding what PyTorch is actually doing beneath Python syntax.

Most production PyTorch bugs fall into three traps:
1. **Storage vs. metadata confusion:** Treating `.transpose()`, `.view()`, `.expand()`, and `torch.from_numpy()` as copies when they mutate or alias underlying memory buffers.
2. **Autograd lifecycle bugs:** Leaving gradients accumulating across batches, retaining graphs via `total_loss += loss`, or mutating tensors in-place so saved forward activations fail version checks during `backward()`.
3. **Host-to-GPU starvation:** Loading data synchronously with `num_workers=0` and pageable memory so the GPU spends most of every step waiting for CPU disk I/O.

---

## 2. First-Principles Mechanics

### Tensor Memory Layout, Strides, Views & `contiguous()`

Every PyTorch tensor consists of a flat 1D **Storage** buffer plus metadata (`shape`, `stride`, `storage_offset`, `dtype`, `device`). `stride[k]` tells PyTorch how many elements to jump in flat storage to move $+1$ step along dimension $k$.

- **Zero-copy view ops:** `.transpose()`, `.permute()`, `.expand()`, `.slice()`, and `.view()` only rewrite `shape` and `stride` metadata in $O(1)$ time with zero data movement.
- **`.view()` vs. `.reshape()`:** `.view()` demands **C-contiguous** memory (`stride` strictly decreasing row-major) and raises `RuntimeError` if a prior `.transpose()` scrambled strides. `.reshape()` returns a view when contiguous, or silently allocates a `.contiguous()` copy when needed.
- **`torch.from_numpy(arr)` vs. `torch.tensor(arr)`:** `from_numpy()` aliases the NumPy array's CPU memory (mutating one mutates the other); `torch.tensor()` copies cleanly.
- **`expand()` vs. `repeat()`:** `expand()` broadcasts size-1 dimensions with `stride = 0` (zero extra RAM); `repeat()` materializes an actual copy.

### Autograd Graph, `no_grad()`, `inference_mode()`, and Version Counters

Setting `requires_grad=True` (automatic on `nn.Parameter`) records every tensor op into a dynamic DAG via `grad_fn`.
- **Gradient Accumulation & `set_to_none=True`:** `.backward()` *adds* gradients into `.grad` (enabling micro-batch accumulation). Use `optimizer.zero_grad(set_to_none=True)` to free `.grad` tensors instead of writing zeros across memory.
- **`.detach()` vs. `torch.no_grad()` vs. `torch.inference_mode()`:**
  - `.detach()` creates a view outside the graph (`grad_fn=None`) while still sharing storage with the original tensor.
  - `torch.no_grad()` disables graph construction across a whole block, saving activation memory during validation.
  - `torch.inference_mode()` goes further by also disabling autograd **version-counter tracking** and view bookkeeping — making it the fastest context for pure inference (tensors created inside cannot participate in autograd later).
- **In-place Version-Counter Errors:** Every tensor tracks a `_version` integer incremented by in-place ops (`x += 1`, `x.relu_()`). If an op saves tensor `a` for `backward()` at `_version = 0` and an in-place op later bumps `a._version = 1`, `backward()` aborts rather than computing wrong derivatives from overwritten data.

### `nn.Module`, Buffers, and Safe Checkpointing

Assigning an `nn.Module` attribute registers its parameters automatically via `__setattr__`. Putting layers in a plain Python `list` hides them from `model.parameters()` and `model.state_dict()` — always wrap dynamic layer lists in **`nn.ModuleList`** or **`nn.ModuleDict`**.
- `model.parameters()` yields learnable weights (`requires_grad=True`).
- `model.state_dict()` includes both parameters *and* non-learnable **buffers** (e.g., `BatchNorm` running mean/var, `register_buffer` RoPE caches).
- Always save `state_dict()` (not `torch.save(model)` which pickles Python class paths) and load with `torch.load(path, map_location=device, weights_only=True)` to prevent arbitrary pickle code execution and GPU-device mismatch crashes.

### `Dataset` / `DataLoader` Throughput & Modern Performance Stack

- **`DataLoader` flags:** Set `num_workers > 0` (typically $2$–$8$ per GPU) to parallelize disk decoding and transforms; `pin_memory=True` allocates page-locked host RAM so `.to(device, non_blocking=True)` uses asynchronous DMA transfers overlapped with GPU compute; `persistent_workers=True` avoids respawning worker processes every epoch.
- **Mixed Precision (`torch.amp`):** Always use the unified `torch.amp.autocast("cuda", dtype=...)` API (`bfloat16` needs **no** `GradScaler`; `float16` requires `torch.amp.GradScaler("cuda")`). See [06-optimisers.md](06-optimisers.md) for the hardware/exponent math.
- **`torch.compile(model)`:** Uses TorchDynamo + TorchInductor to trace Python code into fused Triton GPU kernels — drastically cutting HBM round-trips on element-wise chains (`LayerNorm`, `SiLU`, residual adds) with zero model rewrite.
- **DDP Mental Model:** `DistributedDataParallel` (DDP) places a full model replica on each GPU, splits batches with `DistributedSampler` (must call `sampler.set_epoch(epoch)`!), and buckets gradient `AllReduce` communication asynchronously *during* `backward()` so communication overlaps with layer-by-layer gradient computation.

---

## 3. Worked Numerical / Trace Example

### Part A: Tensor Stride & Contiguity Trace

Consider `x = torch.arange(6).reshape(2, 3)` stored contiguously as `[0, 1, 2, 3, 4, 5]`:
- `x.shape = (2, 3)`, `x.stride() = (3, 1)` (row step $= 3$ elements, column step $= 1$ element).
- Element `x[1, 2]` sits at flat offset `1 * 3 + 2 * 1 = 5` (value `5`).
- Call `y = x.t()`: zero bytes copied! `y.shape = (3, 2)`, **`y.stride() = (1, 3)`**.
- Now `y.is_contiguous()` is **`False`** (column stride $3 >$ row stride $1$). Calling `y.view(6)` fails immediately with `RuntimeError`; calling `y.reshape(6)` copies into a contiguous buffer `[0, 3, 1, 4, 2, 5]`.

### Part B: Autograd Version-Counter Trace

Suppose `w = torch.tensor([2.0], requires_grad=True)`:
1. `a = w * 3.0` $\implies$ `a = [6.0]`, `a._version == 0`.
2. `loss = (a ** 2).sum()` $\implies$ `PowBackward0` saves reference to `a` expecting `_version == 0` (since $\frac{d}{da}(a^2) = 2a$).
3. Execute `a.add_(1.0)` $\implies$ `a` becomes `[7.0]` and `a._version` increments to **`1`**.
4. Call `loss.backward()` $\implies$ PyTorch detects `saved_version (0) != current_version (1)` and raises `RuntimeError` instead of silently returning the corrupted gradient $2(7) \cdot 3 = 42$ instead of $36$.

### Part C: DataLoader GPU Starvation Arithmetic

Suppose 1 training batch takes **$20\text{ ms}$** of CPU image decoding/augmentation and **$5\text{ ms}$** of GPU forward/backward compute:
- **`num_workers=0`:** CPU and GPU run serially: $20 + 5 = 25\text{ ms/step}$. GPU utilization $= 5 / 25 = \mathbf{20\%}$ ($80\%$ idle!).
- **`num_workers=4` + `pin_memory=True`:** $4$ workers produce $4$ batches per $20\text{ ms}$ ($= 1$ batch every $5\text{ ms}$), matching GPU compute rate seamlessly so step time drops from $25\text{ ms}$ to **$\approx 5\text{ ms}$** ($5\times$ throughput!).

---

## 4. Minimal Production / Reference Pattern

```python
from __future__ import annotations

import torch
import torch.nn as nn
from torch.utils.data import DataLoader, TensorDataset


def make_loader(x: torch.Tensor, y: torch.Tensor, batch_size: int, train: bool) -> DataLoader:
    ds = TensorDataset(x, y)
    return DataLoader(
        ds,
        batch_size=batch_size,
        shuffle=train,
        num_workers=4,
        pin_memory=torch.cuda.is_available(),
        persistent_workers=True,
    )


def run_epoch(
    model: nn.Module,
    loader: DataLoader,
    optimizer: torch.optim.Optimizer,
    device: torch.device,
    use_amp: bool = True,
    amp_dtype: torch.dtype = torch.bfloat16,
) -> float:
    model.train()
    use_scaler = use_amp and (amp_dtype == torch.float16) and (device.type == "cuda")
    scaler = torch.amp.GradScaler("cuda", enabled=use_scaler)
    total_loss = 0.0

    for bx, by in loader:
        bx = bx.to(device, non_blocking=True)
        by = by.to(device, non_blocking=True)
        optimizer.zero_grad(set_to_none=True)

        with torch.amp.autocast(device_type=device.type, dtype=amp_dtype, enabled=use_amp):
            logits = model(bx)
            loss = torch.nn.functional.cross_entropy(logits, by)

        scaler.scale(loss).backward()
        scaler.unscale_(optimizer)
        torch.nn.utils.clip_grad_norm_(model.parameters(), max_norm=1.0)
        scaler.step(optimizer)
        scaler.update()

        total_loss += float(loss.detach())  # Never accumulate live graph tensor!

    return total_loss / max(1, len(loader))


@torch.inference_mode()
def evaluate(model: nn.Module, loader: DataLoader, device: torch.device) -> float:
    model.eval()
    correct, total = 0, 0
    for bx, by in loader:
        bx = bx.to(device, non_blocking=True)
        by = by.to(device, non_blocking=True)
        preds = model(bx).argmax(dim=-1)
        correct += int((preds == by).sum().item())
        total += by.size(0)
    return correct / max(1, total)
```

---

## 5. Failure Modes, Tradeoffs & Reality

| Failure Mode | Symptom | Root Cause | Fix |
| :--- | :--- | :--- | :--- |
| **`.view()` after `.transpose()`** | `RuntimeError: view size is not compatible with input tensor's size and stride` | Transposing makes tensor non-contiguous without copying | Use `.reshape(...)` or `.contiguous().view(...)` |
| **Leaking autograd graph per batch** | RAM/VRAM grows monotonically until OOM | `epoch_loss += loss` retains every batch's computation graph | Use `loss.item()` or `float(loss.detach())` |
| **Plain Python `list` of layers** | Weights inside sublayers never update during training | `nn.Module` only registers `nn.ModuleList` / `nn.ModuleDict` | Wrap dynamic layer collections in `nn.ModuleList` |
| **Using `torch.cuda.amp` / unsafe `torch.load`** | Deprecation warnings; pickle execution vulnerability; CPU/GPU load errors | Legacy AMP API and default `weights_only=False` without `map_location` | Use `torch.amp.autocast` and `torch.load(..., map_location=device, weights_only=True)` |
| **Forgetting `sampler.set_epoch(epoch)` in DDP** | Multi-GPU model repeats identical sample ordering every epoch | `DistributedSampler` seeds shuffling deterministically from `epoch` | Call `train_loader.sampler.set_epoch(epoch)` at top of each epoch |

### What Breaks First in Practice

In real GPU clusters, **slow data loading (`num_workers=0`) and synchronous `.item()` / `print()` inside the inner loop** quietly steal more wall-clock speed than optimizer or architecture tweaks. Calling `loss.item()` or `.cpu()` every single step forces a full CUDA synchronization barrier, stalling CPU launch queues and GPU Tensor Cores alike — log metrics every $N$ steps (`if step % 50 == 0:`) and overlap host-to-device copies with `pin_memory=True` + `non_blocking=True`.

---

## 6. Interview Angles

### Q: What is the difference between `.view()` and `.reshape()`, and why does `.transpose()` trigger a `.view()` error? [Easy]

`.view()` returns a zero-copy tensor sharing the same flat storage, which requires the tensor's logical element order to match its physical memory strides (**C-contiguous**). Operations like `.transpose()` or `.permute()` flip strides in $O(1)$ metadata without moving memory, leaving the tensor non-contiguous so `.view()` raises `RuntimeError`. `.reshape()` returns a zero-copy view whenever strides allow it, and transparently allocates a contiguous copy otherwise.

**Cross-questions to expect:**
- *"What is the difference between `expand()` and `repeat()`?"* — `expand()` sets `stride=0` along broadcasted axes (zero extra memory), whereas `repeat()` duplicates data into newly allocated memory.
- *"Why can `torch.from_numpy()` cause subtle bugs?"* — It aliases the NumPy buffer on CPU; mutating either array silently mutates the other.

**Trap:** Saying "`.reshape()` always copies." It only copies when the tensor's strides are incompatible with a zero-copy view.

### Q: Compare `.detach()`, `torch.no_grad()`, and `torch.inference_mode()`. [Medium]

`.detach()` cuts a single tensor out of the autograd graph while still sharing underlying storage (so upstream operations still built graphs up to that point). `torch.no_grad()` is a context manager that disables graph construction for every operation inside its scope, preventing activation caching and saving massive memory during validation. `torch.inference_mode()` is a faster, stricter superset of `no_grad()` that also skips autograd version-counter and view tracking for maximum inference throughput.

**Cross-questions to expect:**
- *"Can you pass a tensor created inside `torch.inference_mode()` into a later `requires_grad=True` training step?"* — No, unless cloned out; inference tensors lack version counters required by autograd's saved-tensor checks.
- *"Why does `total_loss += loss` leak GPU memory even when `loss` is just a scalar?"* — A scalar tensor still carries its `grad_fn` pointer to the entire forward graph of that batch until you call `.item()` or `.detach()`.

**Trap:** Thinking `model.eval()` disables gradient computation. `model.eval()` only toggles Dropout/BatchNorm flags; without `no_grad()` or `inference_mode()`, PyTorch still caches the full forward graph.

### Q: How do `torch.compile` and `DistributedDataParallel` (DDP) speed up PyTorch execution under the hood? [Hard]

Eager PyTorch launches one CUDA kernel per tensor operation (`x * w`, `+ b`, `silu`), forcing intermediate activations out to GPU HBM and back between every tiny op (memory-bandwidth bound). `torch.compile` captures tensor graphs via TorchDynamo and compiles fused Triton kernels via Inductor, keeping intermediates inside fast GPU SRAM registers. Separately, DDP replicates parameters across GPUs, shards batches via `DistributedSampler`, and buckets parameter gradients so `AllReduce` synchronization runs asynchronously on NCCL streams *while* backward passes for earlier layers are still computing.

**Cross-questions to expect:**
- *"What breaks `torch.compile` performance?"* — Frequent **graph breaks** caused by Python data-dependent control flow (`if tensor.item() > 0:`), dynamic shapes without `dynamic=True`, or unsupported third-party C extensions.
- *"When do you outgrow DDP and move to FSDP / ZeRO?"* — When a single GPU cannot hold the model weights + gradients + AdamW states ($\approx 16$ bytes/param in `bf16` mixed precision); FSDP shards states across ranks instead of replicating them.

**Trap:** Calling `model.forward(x)` directly instead of `model(x)`. Skipping `__call__` bypasses forward/backward hooks, DDP gradient bucketing hooks, and `torch.compile` wrappers.

---

## 7. Takeaways & Connections

- PyTorch tensors pair a flat Storage buffer with stride metadata; check contiguity (`view` vs `reshape`), avoid unguarded in-place ops that bump `_version`, and wrap inference in `model.eval()` + `torch.inference_mode()`.
- Keep GPUs fed with `num_workers > 0`, `pin_memory=True`, `persistent_workers=True`, `non_blocking=True`, and `zero_grad(set_to_none=True)`.
- Use `torch.amp.autocast("cuda", dtype=torch.bfloat16)` and `torch.compile` for modern single-node speedups before scaling to DDP/FSDP.
- **Next:** See mixed-precision optimizer details in [06-optimisers.md](06-optimisers.md), multi-GPU DDP/FSDP scaling in [../10-systems-and-scale/04-distributed-training-and-reliability.md](../10-systems-and-scale/04-distributed-training-and-reliability.md), and GPU hardware/interconnect physics in [../../ai-engineering/12-inference-serving-and-ai-infra/05-gpu-hardware-interconnects-and-parallelism.md](../../ai-engineering/12-inference-serving-and-ai-infra/05-gpu-hardware-interconnects-and-parallelism.md).
