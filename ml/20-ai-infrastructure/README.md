---
module: "AI Infrastructure"
topic: "Inference fleet pointer"
subtopic: "GPUs, routing, and multi-tenant serving"
prerequisites: ["../12-systems-and-scale/README.md"]
difficulty: "advanced"
tags: [inference, gpu, pointer]
status: "unread"
---
# AI Infrastructure

The inference data plane (engines, KV-cache physics, GPU interconnects, parallelism, routing, and multi-tenant isolation) is the inference-serving module of the AI engineering handbook.

| You wanted | Read |
|---|---|
| Prefill, decode, paged attention, quantization | [Inference serving](../../ai-engineering/11-inference-serving-and-ai-infra/README.md) |
| GPUs, NVLink, tensor and pipeline parallelism | [Hardware and parallelism](../../ai-engineering/11-inference-serving-and-ai-infra/05-gpu-hardware-interconnects-and-parallelism.md) |
| Routing, admission control, tenancy | [Distributed serving](../../ai-engineering/11-inference-serving-and-ai-infra/06-distributed-serving-routing-and-multi-tenancy.md) |
| Cost and fleet sizing | [Serving economics](../../ai-engineering/11-inference-serving-and-ai-infra/07-serving-economics-and-capacity-planning.md) |

Training-job reliability and classical compression stay in [systems and scale](../12-systems-and-scale/README.md). Go exercises for the request path stay in [practice](../21-practice/go-inference/README.md).
