---
module: "17 — MLOps"
topic: "Platform, GPU Scheduling, and Cost"
subtopic: "Kubernetes GPU device plugin, taints/tolerations, Karpenter scale-to-zero, Spot checkpointing, MIG & parallelism"
prerequisites: ["07_monitoring-and-drift.md"]
difficulty: "advanced"
tags: ["mlops", "kubernetes", "gpu", "karpenter", "spot-instances", "finops", "mig"]
status: "unread"
---

# 08 — Platform, GPU Scheduling, and Cost

Running ML workloads on Kubernetes reuses 90% of standard cluster engineering — nodes, autoscalers, Spot pools, and bin-packing — with one costly wrinkle: GPUs cost 10–50x more per hour than general-purpose CPUs and often hit regional cloud quotas before budget limits.

```mermaid
flowchart TD
    JOB["Training Pod (requests nvidia.com/gpu: 1 + toleration)"] -->|"Pending"| KARP["Karpenter / Cluster Autoscaler"]
    KARP -->|"Provisions Spot GPU Instance"| POOL["Tainted GPU Node Pool (nvidia.com/gpu=true:NoSchedule)"]
    POOL -->|"NVIDIA Device Plugin exposes GPU"| RUN["Trainer Runs + Checkpoints Every 500 Steps"]
    RUN -->|"Preemption Signal or Completion"| S3["Object Storage Checkpoint (S3 / GCS)"]
    POOL -->|"Idle TTL Expired"| ZERO["Scale Pool Back to Zero"]
```

## 1. The Problem & Intuition

Unconstrained Kubernetes clusters treat expensive GPU VMs like ordinary CPU capacity: a stray log collector or stateless web pod slips onto a `USD 4/hr` GPU node unless prevented, or an idle dev notebook keeps an `8xA100` instance pinned at `USD 30+/hr` all weekend (`USD 5,000+` wasted before Monday standup). Platform teams control AI compute burn through four mechanisms: **isolation**, **autoscaling to zero**, **interruptible checkpointed training**, and **fractional GPU sharing**.

## 2. First-Principles Mechanics

### Kubernetes GPU Scheduling Building Blocks

- **NVIDIA Device Plugin (DaemonSet):** Probes physical PCIe/NVLink GPUs on each node and advertises `nvidia.com/gpu` as an extended resource to `kube-scheduler` (strictly integer counts unless fractional tooling is installed).
- **Taints & Tolerations:** GPU node pools carry `nvidia.com/gpu=true:NoSchedule` so ordinary pods cannot consume precious GPU hosts; only pods declaring matching `tolerations` + `nvidia.com/gpu` limits schedule there.
- **Scale-to-Zero Autoscaling (`Karpenter` / `Cluster Autoscaler`):** Provisions GPU instances dynamically when training jobs enter `Pending` and terminates them cleanly within minutes of completion (`ttlAfterEmpty`).

### Training vs. Inference Compute Rules

- **Spot / Preemptible Training with Checkpointing:** Batch training tolerates interruption cleanly if weights and optimizer state flush periodically (`every N steps`) to S3/GCS. Spot discounts cut compute spend by **60–90%**.
- **Stable On-Demand / Savings-Plan Inference:** Latency-sensitive serving pods belong on non-Spot instances (or multi-family Spot + On-Demand fallback) because preemptions drop live HTTP connections during cold starts.
- **NVIDIA MIG (Multi-Instance GPU):** Hardware partitions one physical `80 GB` A100 into up to `7` fault- and memory-isolated slices (`1g.10gb`, `3g.40gb`), packing multiple small models cleanly without cross-tenant interference. Unlike software time-slicing, MIG isolates memory bandwidth and L2 cache deterministically.

### Distributed Training Parallelism (Operational Framing)

When models or batches exceed single-GPU HBM (`80 GB` H100/A100), clusters combine:
- **Data Parallelism (DDP):** Each GPU holds a full model replica on a shard of the batch and synchronizes gradients over NVLink/InfiniBand.
- **Model / Tensor Parallelism & FSDP / DeepSpeed ZeRO:** Shards model parameters, gradients, and optimizer states across GPUs when weights alone exceed one device's VRAM. Standard `10 Gbps` Ethernet bottlenecks gradient `all-reduce`; clusters above single-node scale rely on **NVLink** intra-node and **InfiniBand / RoCE** inter-node (`400+ Gbps`). See [GPU Hardware & Parallelism](../../ai-engineering/11-inference-serving-and-ai-infra/05-gpu-hardware-interconnects-and-parallelism.md) for full interconnect physics.

## 3. Worked Numerical / Trace Example

Compute exact **training cost savings vs checkpoint overhead** for a `24-GPU-hour` fine-tuning job (`4 x A10G` node at `USD 4.00/hr` on-demand vs `USD 1.35/hr` Spot):
- **On-Demand continuous run (6 hours):** $6 \times 4.00 = \mathbf{\text{USD } 24.00}$.
- **Spot run with 30-minute S3 checkpoints (`1.5 min` save time every 30 min = `5%` overhead) and 2 random preemptions (losing average `15 min` = `0.5h` rework total):**
  - Total runtime: $6 \times 1.05 + 0.5 = 6.8\text{ hours}$.
  - Spot cost: $6.8 \times 1.35 = \mathbf{\text{USD } 9.18}$ (**62% cost savings**, zero manual babysitting!).

## 4. Minimal Code / Config Pattern

Kubernetes GPU Job toleration + Spot targeting (`Node` pool tainted `nvidia.com/gpu=true:NoSchedule`):

```yaml
apiVersion: batch/v1
kind: Job
metadata:
  name: train-churn-model
  namespace: ml-training
spec:
  backoffLimit: 4   # Resume cleanly from last S3 checkpoint after Spot preemption
  template:
    spec:
      restartPolicy: OnFailure
      tolerations:
        - key: "nvidia.com/gpu"
          operator: "Exists"
          effect: "NoSchedule"
      nodeSelector:
        karpenter.sh/capacity-type: spot
        accelerator: nvidia-a10g
      containers:
        - name: trainer
          image: registry.internal/ml/trainer:v3.2
          resources:
            limits:
              nvidia.com/gpu: "1"
```

Checkpointing pseudocode inside training loop (`ast.parse`-clean):

```python
def train_with_checkpoints(loader, model, save_fn, resume_step: int = 0) -> None:
    for step, batch in enumerate(loader):
        if step < resume_step:
            continue
        loss = model.train_step(batch)
        if step > 0 and step % 500 == 0:
            save_fn(step, loss, f"s3://ml-checkpoints/run-42/step-{step}.pt")
```

## 5. Failure Modes, Edge Cases & Reality

| Failure Mode | Symptom | Root Cause | Fix |
|---|---|---|---|
| **GPU Pods stuck forever in `Pending`** | Autoscaler fails or pods sit `0/1 nvidia.com/gpu` | Missing **NVIDIA Device Plugin**, missing toleration, or hit regional cloud vCPU/GPU quota | Check `kubectl describe pod`, device-plugin DaemonSet, and cloud GPU service quotas |
| **GPU underutilization on small models** | `nvidia-smi` reports 8% SM util, 4 GB VRAM used on 80 GB card | Whole GPU allocated exclusively to small inference server | Partition hardware via **NVIDIA MIG** or move small tabular models to CPU pods |
| **Multi-node distributed train crawls** | Scaling 1 $\to$ 4 nodes yields 1.2x speedup instead of 3.5x | Training saturated low-bandwidth Ethernet during `all-reduce` | Require EFA / InfiniBand / RoCE GPU instance families and NCCL tuning |
| **Orphaned dev Jupyter pods burning GPUs** | Monthly bill shows steady 24/7 GPU spend | Engineers keep interactive GPU notebooks open overnight | Enforce idle notebook culling hooks + scale-to-zero Karpenter TTL |

*What breaks first in practice:* Regional cloud **GPU vCPU quotas** — autoscalers request fresh A100/H100 instances cleanly, only to get rejected synchronously by the cloud API because the account limit was never pre-approved.

## 6. Interview Angles

- **[Easy]** Why do Kubernetes GPU node pools always pair `taints` with pod `tolerations` instead of relying only on `nodeSelector`?
  - *Answer:* `nodeSelector` attracts pods *to* GPU nodes, whereas `taints` (`NoSchedule`) *repel* ordinary non-GPU workloads (web APIs, cron jobs, daemon utilities that don't tolerate GPUs) from accidentally occupying scarce, expensive GPU instances.
- **[Medium]** Why are Spot/Preemptible instances ideal for model training yet dangerous as the sole pool for online serving?
  - *Answer:* Training jobs persist intermediate checkpoints to object storage so a 2-minute interruption merely re-runs minutes of batch work at a 60–90% discount. Online inference has live millisecond SLAs and large multi-GB model cold-start times, so abrupt terminations drop customer requests.
- **[Hard]** A training pod stays `Pending` indefinitely on EKS with Karpenter configured. Walk through your exact troubleshooting order.
  - *Answer:* (1) `kubectl describe pod` to separate insufficient resources vs taint/affinity mismatch vs PVC zone pinning; (2) check Karpenter controller logs for **EC2 quota exhaustion** or Spot stockouts across AZs; (3) verify whether existing GPU nodes show `nvidia.com/gpu` in `Allocatable` (`NVIDIA Device Plugin` DaemonSet crash or incompatible AMI); (4) confirm `nvidia.com/gpu` requests/limits specify integer counts (Kubernetes forbids `0.5` native GPU without MIG/time-slicing).
- **Cross-questions to expect:** Compare NVIDIA MIG vs GPU time-slicing (isolation vs oversubscription). How does Spot checkpoint frequency balance S3 write overhead against preemption rework?
- **Trap:** Requesting fractional CPU-style GPU limits (`nvidia.com/gpu: 500m`) on standard Kubernetes nodes, which fails validation because Kubernetes treats extended device-plugin resources as indivisible integers unless partitioned by MIG profiles.

## 7. Takeaways & Connections

- Protect GPU pools with **taints**, expose GPUs with the **NVIDIA Device Plugin**, and pair **Karpenter scale-to-zero** with **idle culling** so unused GPUs cost zero.
- Use **Spot + frequent S3/GCS checkpoints** for fault-tolerant training; reserve **MIG** for isolated multi-tenant small-model serving.
- **Next:** Extend this operational toolkit into generative AI in [09 — LLMOps & GenAI](09_llmops-and-genai.md), and inspect deeper serving physics in [AI Engineering Serving Economics](../../ai-engineering/11-inference-serving-and-ai-infra/07-serving-economics-and-capacity-planning.md).
