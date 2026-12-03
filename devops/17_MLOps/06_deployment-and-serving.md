---
module: "17 — MLOps"
topic: "Model Deployment and Serving"
subtopic: "Batch vs online vs async serving, KServe/Triton/vLLM, and shadow -> canary -> A/B rollouts"
prerequisites: ["05_pipelines-ci-ct-cd-cm.md"]
difficulty: "intermediate"
tags: ["mlops", "kserve", "triton", "canary", "shadow-deployment", "model-serving"]
status: "unread"
---

# 06 — Deployment and Serving

Passing offline evaluation proves only that a challenger scores well on a frozen file. Because an ML model can serve `HTTP 200` in 15 ms while outputting subtly miscalibrated predictions, deploying a model to users follows a stricter progression than ordinary stateless microservices.

```mermaid
flowchart LR
    SH["Shadow (0% User Traffic, Log Only)"] -->|"latency & schema parity ok"| CA["Canary (~5% Live Traffic)"]
    CA -->|"SLO & prediction distribution healthy"| AB["A/B Experiment (50/50 Statistical Test)"]
    AB -->|"business KPI wins"| BG["Full Rollout (100%, Previous Warm)"]
```

## 1. The Problem & Intuition

Two operational traps bite engineers shipping their first model servers:
1. **Wrapping `model.predict()` inside a naive Flask loop:** Single-threaded request handlers starve under concurrent requests, cannot dynamically micro-batch tensors for GPU efficiency, and lack built-in model hot-swapping or request queuing.
2. **Jumping straight to 100% live traffic after offline green CI:** Offline datasets rarely mirror live feature edge cases (null mobile headers, holiday surges, online store latency). A progressive promotion path catches silent errors before users bear 100% of the blast radius.

## 2. First-Principles Mechanics

### Three Serving Patterns (Latency vs. Throughput Trade-Off)

| Pattern | Execution Shape | Latency Budget | Infrastructure Pattern | Real-World Use Case |
|---|---|---|---|---|
| **Batch Inference** | Scheduled scan over full database/partition | Minutes – Hours | Spark / Ray Data / Kubernetes CronJob | Nightly churn scores for next-day CRM emails |
| **Online (Real-Time) Inference** | Synchronous HTTP/gRPC prediction API | `5 ms – 150 ms` p99 | KServe / Triton Inference Server / vLLM | Fraud blocking during card swipe, live search ranking |
| **Async Inference** | Enqueue job ID, webhook or poll on completion | Seconds – Minutes | Kafka/SQS queue + autoscaled GPU workers | Video moderation, multi-page document OCR, long LLM jobs |

### Production Serving Runtimes

- **KServe (Kubernetes-native):** Standardizes V2 Open Inference Protocol APIs across scikit-learn, XGBoost, PyTorch, and ONNX, adds Knative scale-to-zero, transformer pre/post-processing pods, and canary traffic splitting.
- **NVIDIA Triton Inference Server:** C++ engine supporting dynamic batching (coalescing concurrent requests into one GPU forward pass), concurrent model execution on one GPU, and ensemble graphs.
- **vLLM:** Specialized continuous-batching and PagedAttention runtime covered in [09 — LLMOps & GenAI](09_llmops-and-genai.md) and [Inference Serving Engines](../../ai-engineering/11-inference-serving-and-ai-infra/02-serving-engines-paged-attention-and-batching.md).

### Four-Stage Safe Model Rollout

1. **Shadow (Dark Launch):** Duplicate live requests asynchronously to the challenger while discarding its output from the user response. Validates CPU/GPU footprint, tail latency, and real-world input schema compatibility with **zero user impact**.
2. **Canary (`1–5%`):** Expose a small slice of real traffic to the challenger. Guarded by error-rate, p99 latency, and output score distribution checks.
3. **A/B Testing (`50/50`):** Sticky bucket assignment per user measuring true business lift (conversion rate, fraud catch delta) with statistical hypothesis testing (`p < 0.05`).
4. **Full Cutover / Blue-Green:** Shift `100%` while keeping the prior champion warm briefly for instant traffic rollback (or `git revert` on the GitOps `InferenceService` tag).

## 3. Worked Numerical / Trace Example

Calculate **why dynamic batching in Triton matters** for a GPU vision model at **200 RPS**:
- **Single-request inference (`batch_size = 1`):** `12 ms` per request (`83 RPS` max per T4 GPU). To handle 200 RPS with 30% headroom, you need $\lceil (200 / 83) \times 1.3 \rceil = \mathbf{4}$ GPUs.
- **Dynamic batching (`max_queue_delay = 5 ms`, target batch $\approx 8$):** Matrix math scales sublinearly — processing a batch of `8` takes `22 ms` (`~363 RPS` effective throughput per T4 GPU), keeping tail latency under `5 + 22 = 27 ms` while serving 200 RPS comfortably on **2 T4 GPUs (HA pair)** — a **50% GPU bill reduction**.

## 4. Minimal Code / Config Pattern

KServe `InferenceService` with built-in progressive canary traffic splitting:

```yaml
apiVersion: serving.kserve.io/v1beta1
kind: InferenceService
metadata:
  name: churn-predictor
  namespace: ml-prod
spec:
  predictor:
    canaryTrafficPercent: 10
    minReplicas: 2
    maxReplicas: 12
    model:
      modelFormat:
        name: sklearn
      storageUri: "s3://models/churn-predictor/v4"
      resources:
        requests:
          cpu: "1"
          memory: "1Gi"
        limits:
          cpu: "2"
          memory: "2Gi"
```

Rolling back under GitOps simply reverts `storageUri` (or drops `canaryTrafficPercent: 0` via `kubectl apply` / `git revert`).

## 5. Failure Modes, Edge Cases & Reality

| Failure Mode | Symptom | Root Cause | Fix |
|---|---|---|---|
| **Cold start timeout on scale-from-zero** | `504 Gateway Timeout` on first morning burst | Downloading a 4 GB model weight bundle from S3 takes 35 s during pod startup | Keep `minReplicas >= 1` for latency-SLA services; preload weights onto fast PVCs/init-cache |
| **Shadow traffic overwhelms downstream writes** | Challenger dark launch corrupts DB / doubles Redis writes | Shadow pod executes side-effect mutations instead of dry-run read mode | Enforce read-only IAM / isolated dry-run logging sink on shadow replicas |
| **User flips between A and B variants** | Noisy A/B test results and jarring UX | Traffic routed round-robin per request instead of deterministic `hash(user_id)` | Hash persistent `user_id` or `session_id` at the ingress/gateway layer |
| **Python GIL bottleneck on multi-core CPU pod** | CPU sits at 15% while p99 latency spikes | `uvicorn` launched with 1 worker instead of matching vCPU count | Run multi-worker runtime or compile model to ONNX Runtime C++ workers |

*What breaks first in practice:* Cold starts caused by downloading multi-gigabyte model weights over object-storage HTTP inside a scaling HPA loop — solve with OCI-baked small weights, local NVMe node caching, or `minReplicas` headroom.

## 6. Interview Angles

- **[Easy]** When should an organization choose Batch Inference instead of an Online REST API?
  - *Answer:* Whenever predictions do not have to respond interactively to a live user event — e.g., daily propensity scoring, nightly invoice risk tiers, or catalog tagging. Batch runs pack rows at peak hardware efficiency, never need high-availability multi-AZ GPU replicas idling overnight, and absorb upstream slowdowns cleanly.
- **[Medium]** Explain the difference between Shadow Deployment and Canary Deployment for an ML model.
  - *Answer:* Shadow duplicates live traffic to the challenger and logs predictions asynchronously *without returning them to callers* (validating stability, latency, and input drift risk-free). Canary actually routes `1–5%` of user-visible responses to the challenger so business metrics and live outcomes can be verified on a tight blast radius.
- **[Hard]** Why can A/B testing an ML recommender fail even if HTTP routing splits traffic cleanly 50/50?
  - *Answer:* Two structural traps: (1) **Network interference / cannibalization** (showing User A discounted scarce inventory affects inventory available to User B), and (2) **Non-sticky bucketing** per request rather than per user, mixing both models' state inside one session and erasing statistical power.
- **Cross-questions to expect:** How does Triton dynamic batching balance throughput vs tail latency? How do you roll back cleanly when both model weights and feature schemas changed together?
- **Trap:** Leaving `minReplicas: 0` on a user-facing online endpoint backed by large GPU model downloads — triggering 30–60 second cold-start outages every traffic trough.

## 7. Takeaways & Connections

- Match serving architecture (**Batch**, **Online**, or **Async**) strictly to caller latency SLA rather than defaulting everything to an HTTP pod.
- Gate every live promotion behind **Shadow $\to$ Canary $\to$ A/B $\to$ Full Rollout** so silent model regressions never hit 100% of users simultaneously.
- **Next:** Inspect how deployed models are watched once live in [07 — Monitoring & Drift](07_monitoring-and-drift.md).
