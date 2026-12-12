---
module: "12 — Inference Serving & AI Infra"
topic: "Inference Serving and AI Infrastructure"
subtopic: "Module overview"
prerequisites: ["../09-model-architectures-and-families/02-memory-efficient-attention-and-kv-cache.md", "../11-fine-tuning-and-adaptation/README.md"]
difficulty: "advanced"
tags: [inference, serving, gpu, quantization, vllm, capacity-planning]
status: unread
---
# Module 12: Inference Serving and AI Infrastructure

Training a model is a one-off bill; serving it is a bill that arrives every second. This module is about the physics and economics of that second bill: why decoding is limited by memory bandwidth rather than FLOPs, how modern engines keep GPUs busy with paged KV caches and continuous batching, and how quantization, speculative decoding, and parallelism trade quality, latency, and cost against each other.

It then scales out from one GPU to a fleet: routing, admission control, autoscaling, and tenant isolation, ending in the arithmetic that decides whether you should self-host at all. Across the lessons, worked calculations anchor on concrete production setups—dense **70B** models in **BF16 and FP8** across **1×–8× H100 80GB SXM** (alongside **A100 80GB** and **L40S** comparisons), **8B** single-GPU baselines, and **sparse MoE + MLA** cluster sizing (such as DeepSeek-style 671B total / 37B active architectures)—so physical token-bytes and roofline ceilings carry cleanly from Lesson 1 to multi-AZ fleet sizing in Lesson 7.

## What you'll learn

- Why prefill is compute-bound and decode is bandwidth-bound, and how to read a roofline.
- How PagedAttention, continuous batching and chunked prefill raise throughput.
- When speculative decoding helps and how to compute its speedup.
- How quantisation (FP8, GPTQ, AWQ, KV-cache) works and where quality breaks.
- How GPU memory, NVLink and collectives set the limits of tensor, pipeline and expert parallelism.
- How to route, shed load and autoscale an LLM fleet.
- How to compute break-even versus an API and size a fleet for a QPS and latency SLO.

## Lessons

| Lesson | Covers | Difficulty |
|---|---|---|
| [01 Inference physics](01-inference-physics-prefill-decode-and-roofline.md) | Prefill vs decode, arithmetic intensity, roofline, KV bytes per token | Intermediate |
| [02 Serving engines](02-serving-engines-paged-attention-and-batching.md) | PagedAttention, continuous batching, chunked prefill, prefix caching | Advanced |
| [03 Speculative decoding](03-speculative-decoding-and-advanced-serving.md) | Draft models, acceptance rate, speedup math, advanced serving techniques | Advanced |
| [04 Quantisation](04-quantization-and-model-compression.md) | Affine quantisation, PTQ vs QAT, GPTQ, AWQ, FP8, KV quantisation | Advanced |
| [05 GPU hardware and parallelism](05-gpu-hardware-interconnects-and-parallelism.md) | GPU specs, NVLink, collectives, ZeRO, tensor, pipeline and expert parallelism | Advanced |
| [06 Distributed serving](06-distributed-serving-routing-and-multi-tenancy.md) | Prefix-affinity routing, admission control, autoscaling, SLO tiers | Advanced |
| [07 Economics and capacity planning](07-serving-economics-and-capacity-planning.md) | Break-even vs API, spot vs reserved, cost per success, 70B fleet sizing | Advanced |

## Prerequisites, Lab & Next

- **Prerequisites:** [Memory-efficient attention and the KV cache](../09-model-architectures-and-families/02-memory-efficient-attention-and-kv-cache.md) and comfort with transformer shapes.
- **Hands-on lab:** [Lab 07: Async Rate Limiting, SSE Parsing & KV/Roofline Simulator](../labs/07_async_rate_limit_and_kv_sim.py) (implements causal prefill FLOPs, GQA vs. DeepSeek MLA KV sizing, and roofline ceilings).
- **Previous module:** [Module 11: Fine-Tuning and Adaptation](../11-fine-tuning-and-adaptation/README.md).
- **Next module:** [Module 13: AI Architecture and LLMOps](../13-ai-architecture-and-llmops/README.md).
