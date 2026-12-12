---
module: "System Design / HLD Problems / ML Systems"
topic: "Model Serving Platform"
subtopic: "Online inference infrastructure: dynamic batching, GPU utilization, autoscaling, versioning, shadow and canary"
prerequisites: ["01-ml-system-design-framework.md", "../../03-scaling/05-queueing-and-tail-latency.md"]
difficulty: "advanced"
tags: ["hld", "ml-systems", "model-serving", "gpu", "batching", "autoscaling", "canary", "kubernetes"]
status: "unread"
---

# Model Serving Platform

```mermaid
flowchart LR
    CL["Client services"] --> GW["Inference gateway (auth, routing, quota)"]
    GW --> RT["Router (model + version + traffic split)"]
    RT --> A["Model v41 pool (stable, 95%)"]
    RT --> B["Model v42 pool (canary, 5%)"]
    RT -.->|"mirror"| SH["Shadow pool (v43)"]
    A --> BAT["Dynamic batcher"]
    BAT --> GPU["GPU / CPU workers"]
    FS["Online feature store"] --> GW
    REG["Model registry"] --> LOAD["Model loader (S3 to local cache)"]
    LOAD --> A
    GPU --> OBS["Metrics + prediction log"]
    OBS --> AS["Autoscaler (queue depth, GPU util)"]
    AS --> A
```

## 1. The Problem & Intuition

The [framework lesson](01-ml-system-design-framework.md) treats serving as one box. In a company with 200 models owned by 40 teams, that box is a platform, and naive per-team serving fails in predictable ways. A single request to a GPU wastes the device: an A100 running one image through ResNet-50 sits at 5% utilization because kernel launch and memory-bound layers dominate. Teams over-provision for peak and pay for idle GPUs overnight. A model swap is a deploy with a manual rollback. A feature-store timeout, not the model, causes the p99 breach.

The platform's job: serve many models at predictable latency and low cost, with safe rollout and rollback, so a data scientist ships a model by pushing an artifact and a config.

**Scope.** 200 models, 1M predictions/s aggregate, latencies from 5 ms (GBDT) to 100 ms (deep rankers), mixed CPU/GPU fleet, multi-tenant. LLM serving has its own physics (KV cache, prefill/decode, continuous batching); that is covered in [inference physics](../../../ai-engineering/12-inference-serving-and-ai-infra/01-inference-physics-prefill-decode-and-roofline.md) and [serving engines](../../../ai-engineering/12-inference-serving-and-ai-infra/02-serving-engines-paged-attention-and-batching.md), so this lesson covers conventional models.

## 2. First-Principles Mechanics

### Dynamic batching

GPUs reach throughput by processing many inputs per kernel launch. A server accumulates requests until either `max_batch_size` is reached or `max_wait_ms` expires, then runs one batched forward pass. Throughput rises almost linearly with batch size until compute saturates, while latency rises by the wait plus the larger kernel time. Pick `max_wait` as a fraction (10 to 25%) of the latency budget. Triton Inference Server, TorchServe and Ray Serve implement this. By queueing theory, a batcher adds a deliberate queue, so tail latency depends on arrival variability; see [queueing and tail latency](../../03-scaling/05-queueing-and-tail-latency.md).

### GPU utilization

Raise it by: batching; running several model instances per GPU (concurrent model execution) to overlap host and device work; using FP16/INT8 or TensorRT compilation (2 to 4x faster); and co-locating small models via MIG (A100 partitioned into up to 7 slices) or time-slicing. Report utilization properly: the `nvidia-smi` percentage only says a kernel was running, not that SMs were busy, so track achieved throughput versus the benchmarked ceiling.

### Autoscaling

CPU utilization is a poor signal for GPU servers. Scale on queue depth or in-flight requests per replica, or on request rate against load-tested capacity per replica (`replicas = ceil(QPS / (capacity * 0.6))`). Model load is slow (copying a 5 GB artifact, loading into GPU, warm-up kernels): 30 to 120 seconds, so autoscaling is reactive late; keep a minimum pool and scale on a predictive schedule for known daily peaks. Scale-to-zero suits rare models only if cold-start latency is acceptable, otherwise a shared multi-model server keeps them warm.

### Versioning, shadow and canary

The registry holds immutable versions. The router splits traffic by weight keyed to a stable hash of a request or user id, so one user stays on one version in a given experiment. Rollout stages:

1. **Shadow:** mirror a copy of production traffic to the new version, discard its responses, compare outputs and latency. Zero user risk, but doubles load for the shadow pool and cannot reveal behavior effects.
2. **Canary:** 1 to 5% of real traffic with automated gates on error rate, p99 and score-distribution shift. Roll back automatically if a gate trips.
3. **A/B:** randomized for business metrics.
Rollback is a router weight change, not a redeploy, so it takes seconds. Keep the previous version warm for at least an hour after full promotion.

### Feature fetching latency

Most p99 breaches come from features. A request needing 20 features across 4 stores does 4 parallel calls; the slowest dictates the latency. Mitigate with batched multi-get per store, request hedging after the p95 (send a second call, take the first reply), a local cache for slow-moving features, and default values with a "feature missing" flag when a call exceeds its per-feature deadline. Co-locating features and model in one region avoids cross-AZ hops (1 to 2 ms each).

### Protection

Per-model quotas and priority classes stop one team's traffic spike from starving others; shed load when queue wait would exceed the deadline, as in [overload control](../../03-scaling/06-overload-control-and-timeouts.md). Return a fallback (cached prediction, popularity prior) on timeout.

## 3. Worked Numerical / Trace Example

**Batching math.** A ranker: batch of 1 takes 4 ms on GPU; batch of 32 takes 9 ms (kernel amortization). Throughput: batch 1 gives 250 req/s; batch 32 gives `32 / 0.009 = 3,556 req/s`, a 14x gain. With `max_wait = 5 ms`, worst-case latency is 5 + 9 = 14 ms, within a 50 ms budget. Batch fill depends on per-replica arrivals: at 20k QPS over 10 GPUs each replica sees 2,000 req/s, about 10 requests per 5 ms window, so real batches are near 10 rather than 32 and the sizing below must be re-checked against the throughput measured at that batch size (fewer, busier replicas fill batches better).

**Fleet sizing.** 20k QPS peak / 3,556 = 5.6 GPUs at 100% utilization. Target 60% utilization for headroom: 9.4, so 10 GPUs. Cost at \$3/GPU-hour: \$30/hour, \$720/day. Unbatched: 80 GPUs, \$5,760/day. Batching saves \$5,000 a day on one model.

**Load time.** 5 GB artifact over 10 Gbps = 4 s transfer ideal, in practice 20 s; TensorRT engine build skipped by caching compiled artifacts. Warm-up of 50 requests, 10 s. A new replica becomes ready in about 45 s, so scale-up must anticipate demand by that long.

**Canary trace.** Router hashes `user_id` to bucket 0 to 99; buckets 0 to 4 go to v42. After 30 minutes the gate compares: error rate 0.02% vs 0.02%, p99 41 ms vs 38 ms, mean score 0.112 vs 0.109. All within thresholds, so weight moves to 25%, then 100%.

## 4. Minimal Code / Config / Execution Pattern

```python
import asyncio
import time

class DynamicBatcher:
    def __init__(self, infer_fn, max_batch=32, max_wait_s=0.005):
        self.infer_fn = infer_fn
        self.max_batch = max_batch
        self.max_wait_s = max_wait_s
        self.queue = asyncio.Queue()

    async def submit(self, item):
        fut = asyncio.get_running_loop().create_future()
        await self.queue.put((item, fut))
        return await fut

    async def run(self):
        while True:
            item, fut = await self.queue.get()
            batch, futs = [item], [fut]
            deadline = time.monotonic() + self.max_wait_s
            while len(batch) < self.max_batch:
                timeout = deadline - time.monotonic()
                if timeout <= 0:
                    break
                try:
                    item, fut = await asyncio.wait_for(self.queue.get(), timeout)
                except asyncio.TimeoutError:
                    break
                batch.append(item)
                futs.append(fut)
            outputs = self.infer_fn(batch)
            for f, out in zip(futs, outputs):
                f.set_result(out)

def pick_version(user_id, canary_pct=5):
    return "v42" if (hash(user_id) % 100) < canary_pct else "v41"
```

```yaml
# Triton model config (config.pbtxt equivalent in YAML for readability)
model: ranker
max_batch_size: 64
dynamic_batching:
  preferred_batch_size: [16, 32]
  max_queue_delay_microseconds: 5000
instance_group:
  - count: 2
    kind: KIND_GPU
```

## 5. Failure Modes, Tradeoffs & Reality

| Failure Mode | Symptom | Root Cause | Fix |
|---|---|---|---|
| Idle GPUs | Low throughput per dollar | Batch size 1, one instance per GPU | Dynamic batching, concurrent instances, MIG |
| Cold-start latency | Spike after scale-up | Model load and warm-up | Warm-up requests, readiness gate, min replicas |
| Noisy neighbor | One model's burst starves others | Shared GPU without quotas | Per-model quotas, isolation, priority |
| Feature-fetch p99 | Latency tails not explained by model | Slowest store dominates | Hedging, deadlines, defaults, caching |
| Bad rollout | Silent quality drop | Only latency/error gates | Add score-distribution and business-metric gates |
| Version mismatch | Errors with feature schema | Model expects renamed feature | Schema contract checked at deploy, registry stores feature spec |
| Batcher head-of-line | Large inputs delay small ones | Mixed-size requests in one batch | Bucket by input length, separate queues |

What breaks first is cost: a platform that works on day one runs 5 to 10x over budget six months later because nobody retired the shadow pools and idle replicas.

## 6. Interview Angles

**[Easy] Why use dynamic batching?**
GPUs are throughput devices; a batch of 32 costs about 2x a batch of 1 but delivers 32 results. A batcher trades a small bounded wait for far higher throughput per dollar. Cross-questions to expect: how to choose `max_wait`, effect on tail latency. Trap: increasing batch size without checking latency SLO.

**[Medium] How do you roll out a new model version safely?**
Registry version, shadow to compare outputs and latency without exposure, canary at 1 to 5% with automated gates on errors, p99 and score distribution, then A/B on the business metric, then ramp. Rollback is a routing change with the old version still warm. Cross-questions to expect: sticky assignment, what to compare in shadow if the model is stateful. Trap: relying only on error rate; a model can be fast, error-free and wrong.

**[Hard] p99 latency doubled but the model's inference time is unchanged. Diagnose.**
Look at the stack in order: queue wait at the batcher and gateway (utilization near 1 explodes queueing delay), feature fetch (one slow store; check per-dependency latency histograms), cold replicas after a scale event, GC or CPU throttling from container limits, cross-AZ traffic after a rescheduling, and noisy neighbors on the GPU. Use traces with spans for each stage. Fixes depend on the cause: hedging, headroom, pinning, quotas. Cross-questions to expect: how hedging increases load, how to alert. Trap: tuning the model when the model is not the bottleneck.

## 7. Takeaways & Connections

- Batching and utilization decide serving economics.
- Scale on queue depth and plan for slow model loads.
- Roll out in stages; rollback is a routing change.
- Features, not models, usually own the tail.
- LLM serving is a separate discipline; see the ai-engineering lessons.

Related: [framework](01-ml-system-design-framework.md), [queueing and tail latency](../../03-scaling/05-queueing-and-tail-latency.md), [overload control](../../03-scaling/06-overload-control-and-timeouts.md), [feature store and training pipeline](08-feature-store-and-training-pipeline.md), [LLM chat system](../03-hard/llm-chat-system.md), [serving economics](../../../ai-engineering/12-inference-serving-and-ai-infra/07-serving-economics-and-capacity-planning.md), [ml deployment patterns](../../../ml/11-production-ml/02-deployment-patterns.md).
