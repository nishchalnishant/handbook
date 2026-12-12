---
module: "Interview Prep"
topic: "Inference Data Plane"
subtopic: "Role prep mapped to AI infrastructure, serving engines, and Go practice"
prerequisites: ["../README.md", "../../../ai-engineering/12-inference-serving-and-ai-infra/README.md"]
difficulty: "advanced"
tags: ["interview", "ai-infrastructure", "inference", "jd-mapped"]
status: "unread"
---

# Inference Data Plane — Role Prep

Targeted prep for AI-infrastructure roles: building the distributed systems that host generative models at scale. Written against the shape of JDs like *Senior Software Engineer — AI Inference Data Plane*, which recur across inference clouds (DigitalOcean, Together, Fireworks, Baseten, Modal, AWS/GCP/Azure inference teams).

The core curriculum now lives in [`../../../ai-engineering/12-inference-serving-and-ai-infra/`](../../../ai-engineering/12-inference-serving-and-ai-infra/README.md), paired with hands-on Go exercises in [`../practice/go-inference/`](../practice/go-inference/README.md). This file maps JD requirements to those modules and sets expectations about what prep can and cannot cover.

---

## 1. The Role's Actual Shape

**This is a distributed-systems role that happens to serve LLMs.** That framing matters for how you prepare. You are not being hired to train or evaluate models. You are being hired to build proxies, routers, schedulers, and controllers, and to keep GPUs inside an SLO under multi-tenant load.

Consequences:

- Deep ML theory is *not* the bar. You need enough to reason about why decode is bandwidth-bound and what the KV cache costs — not backprop derivations or loss-function design.
- Distributed systems fundamentals **are** the bar: consistency, failure domains, backpressure, queueing, rollout safety.
- Coding rounds are systems coding — concurrency, streaming, data structures — not ML.

The most common failure mode for ML-background candidates is answering platform questions in ML terms. If asked to fix p99, the answer involves queueing and placement, not model architecture.

---

## 2. Requirement → Content Map

| JD requirement | Where |
|---|---|
| Hosting LLMs with **vLLM / SGLang / TensorRT-LLM** | [Serving Engines, PagedAttention & Batching](../../../ai-engineering/12-inference-serving-and-ai-infra/02-serving-engines-paged-attention-and-batching.md) |
| **Inference physics, prefill vs decode, roofline** | [Inference Physics, Prefill/Decode & Roofline](../../../ai-engineering/12-inference-serving-and-ai-infra/01-inference-physics-prefill-decode-and-roofline.md) |
| GPU optimization, **NVLink / XGMI / RoCE**, **TP/PP/DP** | [GPU Hardware, Interconnects & Parallelism](../../../ai-engineering/12-inference-serving-and-ai-infra/05-gpu-hardware-interconnects-and-parallelism.md) |
| **KV cache optimizations** | [Memory-Efficient Attention & KV Cache](../../../ai-engineering/09-model-architectures-and-families/02-memory-efficient-attention-and-kv-cache.md) |
| **Smart routing, disaggregated serving, multi-tenancy** | [Distributed Serving, Routing & Multi-Tenancy](../../../ai-engineering/12-inference-serving-and-ai-infra/06-distributed-serving-routing-and-multi-tenancy.md) |
| **Continuous batching & speculative decoding** | [Serving Engines](../../../ai-engineering/12-inference-serving-and-ai-infra/02-serving-engines-paged-attention-and-batching.md), [Speculative Decoding](../../../ai-engineering/12-inference-serving-and-ai-infra/03-speculative-decoding-and-advanced-serving.md) |
| **Quantization** | [Quantization & Compression](../../../ai-engineering/12-inference-serving-and-ai-infra/04-quantization-and-model-compression.md), [Quantization & Pruning](../../10-systems-and-scale/02-quantization-and-pruning.md) |
| **LLM architectures** | [Model Architectures & Families](../../../ai-engineering/09-model-architectures-and-families/README.md) |
| **Observability, defining SLOs** | [Observability, Tracing & Incident Response](../../../ai-engineering/13-ai-architecture-and-llmops/06-observability-tracing-and-incident-response.md) |
| **gRPC, concurrency, backpressure, Go** | [Go Inference Practice Track](../practice/go-inference/README.md) |
| Availability / resiliency | [Distributed Training & Reliability](../../10-systems-and-scale/04-distributed-training-and-reliability.md) |
| Cost / serving economics at scale | [Serving Economics & Capacity Planning](../../../ai-engineering/12-inference-serving-and-ai-infra/07-serving-economics-and-capacity-planning.md), [Cost Optimization & FinOps](../../10-systems-and-scale/03-cost-optimization-and-finops.md) |
| System design practice | [Multi-Tenant LLM Inference Platform Case](../../../ai-engineering/17-ai-system-design-cases/06-case-multi-tenant-llm-inference-platform.md), [LLM Serving Mocks](../practice/system-design/02-llm-serving-mocks.md) |

---

## 3. Gaps This Repo Does Not Close

Stated plainly so you can plan around them rather than discover them in the interview.

**Golang.** The [Go Inference Practice Track](../practice/go-inference/README.md) covers bounded worker pools, backpressure, gRPC streaming, context cancellation, and graceful shutdown through 8 progressive drills. It will not make you fluent overnight. If the JD says "expert in Golang or Python" and your Go is thin, either **choose Python as your stated language** — the JDs almost always allow it — or write real Go before the loop.

**Hands-on operation.** Reading about NCCL topology debugging is not the same as having done it. If you can, run vLLM locally, serve a small model, load-test it, and watch the metrics. One afternoon of this produces concrete detail that reading cannot, and these interviews reward specificity heavily.

**Kubernetes depth.** The repo touches K8s but does not teach operator patterns, CRDs, or scheduler extension, which matter for a llm-d-style stack.

**Vendor currency.** llm-d, Dynamo, and SGLang move fast. The content is written on durable architecture; verify specific feature claims against current docs before an interview that names one.

---

## 4. Preparation Sequence

**If you have a week:**

1. [Inference Physics](../../../ai-engineering/12-inference-serving-and-ai-infra/01-inference-physics-prefill-decode-and-roofline.md) & [Hardware/Parallelism](../../../ai-engineering/12-inference-serving-and-ai-infra/05-gpu-hardware-interconnects-and-parallelism.md) — hardware and placement constrain everything and supply concrete, credible numbers.
2. [Serving Engines](../../../ai-engineering/12-inference-serving-and-ai-infra/02-serving-engines-paged-attention-and-batching.md) & [Speculative Decoding](../../../ai-engineering/12-inference-serving-and-ai-infra/03-speculative-decoding-and-advanced-serving.md) — know what each mechanism optimizes for and when you would switch.
3. [Distributed Serving, Routing & Multi-Tenancy](../../../ai-engineering/12-inference-serving-and-ai-infra/06-distributed-serving-routing-and-multi-tenancy.md) & [Serving Economics](../../../ai-engineering/12-inference-serving-and-ai-infra/07-serving-economics-and-capacity-planning.md) — routing, tenancy, SLOs, and cost math are where senior signal is easiest to show.
4. [Multi-Tenant Inference Case](../../../ai-engineering/17-ai-system-design-cases/06-case-multi-tenant-llm-inference-platform.md) & [LLM Serving Mocks](../practice/system-design/02-llm-serving-mocks.md) — timed, out loud.
5. [Go Inference Track](../practice/go-inference/README.md) plus real coding practice in your chosen language.

**If you have a day:** start with the [inference-serving overview](../../../ai-engineering/12-inference-serving-and-ai-infra/README.md) and [LLM serving mocks](../practice/system-design/02-llm-serving-mocks.md), then read only the sections that expose a gap.

---

## 5. Questions to Ask Them

These signal that you understand the domain, and they surface whether the role is what the JD claims:

- Where is the boundary between your control plane and data plane, and what happens to serving when the control plane is down?
- Do you run disaggregated prefill/decode, and what did the KV transfer cost you?
- What are your actual SLIs — is TTFT scoped by prompt length?
- How is tenant isolation enforced: quota, MIG, dedicated capacity, or a mix?
- Do you route on prefix-cache affinity, and how do you balance affinity against load?
- Which engine, and what would make you switch?
- What is on call like, and what is the most common incident class?

---

## Where to Next

- [Inference Serving & AI Infra](../../../ai-engineering/12-inference-serving-and-ai-infra/README.md) — canonical curriculum
- [LLM Serving Mocks](../practice/system-design/02-llm-serving-mocks.md) — start here to find gaps
- [Go Inference Practice](../practice/go-inference/README.md) — 8 progressive systems drills
- [Communication Framework](../01-communication-framework.md) — how to structure the answers
