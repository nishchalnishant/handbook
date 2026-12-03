---
module: "17 — MLOps"
topic: "LLMOps and GenAI Operations"
subtopic: "Prompt registries, RAG operational pipeline, RAGAS eval gates, vLLM PagedAttention, model routing & semantic caching"
prerequisites: ["08_platform-gpu-and-cost.md"]
difficulty: "advanced"
tags: ["mlops", "llmops", "rag", "vllm", "pagedattention", "ragas", "semantic-cache"]
status: "unread"
---

# 09 — LLMOps and GenAI Operations

Everything in Lessons `01–08` (versioning, registries, CI gates, progressive rollouts, drift telemetry, GPU economics) still applies when serving Large Language Models — except the primary mutable behavior shifts from *training weights* to *prompts, retrieval indexes, and token-level serving efficiency*.

```mermaid
flowchart LR
    U["User Query"] --> SC{"Semantic Cache Hit?"}
    SC -->|"Yes"| OUT["Return Cached Answer (0 Tokens)"]
    SC -->|"No"| RTR["Complexity Router"]
    RTR -->|"Simple"| SM["Small / Cheap Model"]
    RTR -->|"Complex"| RAG["Embed -> Vector DB ANN -> Rerank -> Context"]
    RAG --> VLLM["vLLM Engine (PagedAttention + Continuous Batching)"]
    VLLM --> GEN["Grounded Response + RAGAS Telemetry"]
```

## 1. The Problem & Intuition

In classical ML (`Lesson 01`), your team owns training runs over compact tabular models costing pennies per thousand predictions. With LLMs (7B–400B+ parameters), teams rarely pretrain from scratch: they call external frontier APIs or self-host open-weight models via vLLM. Three new operational pain points dominate instantly:
1. **Unversioned prompt sprawl:** Engineers tweak system instructions directly in code or admin UIs without benchmark regression gates, silently breaking accuracy or JSON output formatting.
2. **Opaque RAG failures:** When a retrieval-augmented answer hallucinates, teams blindly swap LLMs when the actual failure was stale document chunking or missing vector retrieval.
3. **Exploding inference bills & GPU fragmentation:** Naive KV-cache pre-allocation wastes >60% of GPU HBM on padding, capping throughput and inflating cost per token.

> **Cross-Domain Reference:** Because this repository maintains complete deep dives on generative architectures, prompt pipelines, RAG, and vLLM internals in [`../../ai-engineering/`](../../ai-engineering/README.md), this DevOps lesson focuses on the **operational control plane** and links directly to the deep engineering modules below.

## 2. First-Principles Mechanics

### Operational Differences: Classical MLOps vs. LLMOps

| Dimension | Classical MLOps | LLMOps | Deep Dive in AI Engineering |
|---|---|---|---|
| **Primary Mutable Artifact** | Model weights (`v3`) | **Prompts + Retrieval Index + Model Version** | [Prompt Versioning & Pipelines](../../ai-engineering/05-prompt-and-context-engineering/04-prompt-versioning-and-pipelines.md) |
| **Knowledge Injection** | Retrain weights on new dataset | **RAG** (chunk $\to$ embed $\to$ vector ANN $\to$ rerank) | [RAG Architecture](../../ai-engineering/07-rag-systems/01-rag-architecture-and-when-to-use-it.md) |
| **Regression Gate** | Champion vs Challenger AUC / F1 | **RAGAS** (Faithfulness, Relevancy, Context Precision/Recall) + LLM-as-Judge | [Evaluating & Debugging RAG](../../ai-engineering/07-rag-systems/08-evaluating-and-debugging-rag.md) |
| **Serving Bottleneck** | CPU tree traversal / fixed tensor shape | **GPU HBM bandwidth & KV-Cache fragmentation** (`vLLM PagedAttention`) | [Serving Engines & Batching](../../ai-engineering/11-inference-serving-and-ai-infra/02-serving-engines-paged-attention-and-batching.md) |
| **Cost Control Levers** | Spot training + CPU right-sizing | **Model Routing / Cascades + Semantic Caching + Quantization** | [AI Cost Modeling & Caching](../../ai-engineering/12-ai-architecture-and-llmops/02-caching-strategies-for-llms.md) |

### Why vLLM (`PagedAttention` + Continuous Batching) Changed Self-Hosting

During autoregressive decoding, transformers store past key/value attention tensors (**KV cache**) for every token in every active request so prior context is not recomputed per generated token.
- **Naive allocation:** Pre-allocates a contiguous worst-case slice (`max_seq_len`, e.g., `8,192` tokens) per request even if the conversation stops at 400 tokens — wasting up to **60–80% of VRAM**.
- **PagedAttention (`vLLM`):** Borrows OS virtual-memory paging — breaking each request's KV cache into non-contiguous fixed-size blocks (`pages`) mapped via a block table, eliminating internal fragmentation and enabling copy-on-write prefix sharing for shared system prompts.
- **Continuous Batching (Iteration-Level Scheduling):** Evicts finished requests and injects newly arrived prompts *at every single decoding token step* rather than waiting for an entire static batch to finish at the slowest sequence's tail length.

## 3. Worked Numerical / Trace Example

Compute exact **monthly serving savings** combining **Semantic Caching** + **Model Routing** on **10,000,000 queries/month** (`avg 800 input + 200 output tokens`), comparing naive all-frontier calls (`$3.00 / 1M input`, `$15.00 / 1M output` = `$0.0054 / query`) vs routed + cached gateway:
1. **Baseline (no cache, frontier model everywhere):** $10^7 \times 0.0054 = \mathbf{\text{USD } 54,000/\text{month}}$.
2. **Add Semantic Cache (`25%` cosine-similar repeat FAQ hit rate):** `2.5M` queries served from vector cache (`~USD 0` LLM token cost); `7.5M` proceed.
3. **Add Complexity Router (`60%` of misses routed to small fast model at `$0.15/1M in`, `$0.60/1M out` = `$0.00024/query`; `40%` stay on frontier):**
   - Small model (`4.5M` queries): $4.5 \times 10^6 \times 0.00024 = \mathbf{\text{USD } 1,080}$.
   - Frontier (`3.0M` queries): $3.0 \times 10^6 \times 0.0054 = \mathbf{\text{USD } 16,200}$.
   - **New total = USD 17,280/month — a 68% cost cut** while improving p50 latency dramatically!

## 4. Minimal Code / Config Pattern

Minimal conceptual AI Gateway evaluation check enforcing RAGAS quality + latency budgets before promoting a new prompt version (`ast.parse`-clean):

```python
from dataclasses import dataclass

@dataclass(frozen=True)
class RagEvalScores:
    faithfulness: float
    context_recall: float
    p95_ms: float

def prompt_gate_passes(
    baseline: RagEvalScores,
    candidate: RagEvalScores,
    min_faithfulness: float = 0.88,
) -> tuple[bool, str]:
    if candidate.faithfulness < min_faithfulness:
        return False, f"Hallucination risk: faithfulness {candidate.faithfulness:.2f} < {min_faithfulness}"
    if candidate.context_recall < baseline.context_recall - 0.03:
        return False, "Retrieval recall regressed > 3%"
    if candidate.p95_ms > baseline.p95_ms * 1.25:
        return False, f"Latency regressed > 25%: {candidate.p95_ms:.0f}ms"
    return True, "Prompt candidate cleared for canary"
```

## 5. Failure Modes, Edge Cases & Reality

| Failure Mode | Symptom | Root Cause | Fix |
|---|---|---|---|
| **Hallucination blamed on LLM when retrieval broke** | Confident wrong facts on company docs | Chunk overlap bad, embeddings stale, or reranker missing | Separate **Context Precision/Recall** (retrieval) from **Faithfulness** (generation) via RAGAS |
| **Semantic cache cross-tenant leak** | User A sees User B's cached private account answer | Semantic lookup keys on embedding alone without ACL/tenant filter | Mandatory metadata filter (`tenant_id + role`) before vector cache cosine match |
| **Static batching GPU starvation** | p99 jumps 10x when 1 user asks for a 4,000-token essay | Short requests stall waiting for longest sequence in fixed batch | Deploy **vLLM / TGI** with continuous iteration-level batching |
| **Prompt length creep blows token budget** | Monthly API spend doubles quietly | Unbounded retrieved chunks + unpruned chat history stuffed per turn | Enforce strict token budget caps & prefix caching on static system prompts |

*What breaks first in practice:* Tuning system prompts blindly while the vector index silently serves outdated or poorly chunked documents — measuring **context recall** vs **faithfulness** separately immediately isolates which half failed.

## 6. Interview Angles

- **[Easy]** Why does a Prompt Registry mirror the Model Registry in classical MLOps?
  - *Answer:* When serving hosted or frozen foundation models, behavior lives primarily in prompt templates, few-shot examples, and retrieval filters. Versioning prompts cleanly in Git or a registry enables benchmark evaluation gates, canary rollouts, and instant rollbacks identical to model artifacts.
- **[Medium]** Explain PagedAttention and Continuous Batching in plain OS/systems terms.
  - *Answer:* PagedAttention solves GPU KV-cache memory fragmentation using non-contiguous memory pages and block tables just like OS virtual memory paging — fitting far more concurrent sequences into the same VRAM. Continuous batching replaces static batch barriers with iteration-level scheduling: completed requests exit and queued requests enter after every single token step, eliminating idle GPU bubbles.
- **[Hard]** Your enterprise RAG assistant begins hallucinating plausible answers despite retrieving the right source documents. How do you isolate the failure and fix it?
  - *Answer:* Decompose with RAGAS gates: verify `context_precision` and `context_recall` first. High recall/precision + **low faithfulness** proves retrieval succeeded and generation failed — meaning the LLM ignored or extrapolated past the supplied chunks. Fix at the generation/prompt layer (explicit `"answer strictly from cited snippets or say unknown"`, lower temperature, inline citations, structured verification pass) rather than touching chunk sizes or vector indexes.
- **Cross-questions to expect:** How do semantic caching and model routing compose together, and what security hazard must semantic caching enforce in multi-tenant apps?
- **Trap:** Caching semantic responses strictly by vector similarity without enforcing tenant/permission predicates in the cache lookup key — creating an immediate cross-user data breach.

## 7. Takeaways & Connections

- Treat **prompts and retrieval indexes** as versioned artifacts subject to automated evaluation gates (`RAGAS`: faithfulness, relevancy, context precision/recall).
- Self-host open LLMs via **vLLM** (`PagedAttention` + continuous batching) and cut inference spend with **tenant-scoped semantic caching** + **complexity model routing**.
- **Deep Dive in AI Engineering:** Continue directly to [AI System Architecture & Gateway](../../ai-engineering/12-ai-architecture-and-llmops/01-ai-application-architecture-and-gateway.md), [Prompt Pipelines](../../ai-engineering/05-prompt-and-context-engineering/04-prompt-versioning-and-pipelines.md), [RAG Evaluation](../../ai-engineering/07-rag-systems/08-evaluating-and-debugging-rag.md), and [Inference Serving & Capacity](../../ai-engineering/11-inference-serving-and-ai-infra/01-inference-physics-prefill-decode-and-roofline.md).
- **Next:** Drill every concept under interview conditions in [MLOps Interview Q&A](interview.md) or step forward to [18 — Helm Package Management](../18_Helm/README.md).
