---
module: "AI Engineering"
topic: "Interview Prep"
subtopic: "Pre-Interview Checklist"
prerequisites: ["../00-overview/01-what-is-ai-engineering.md", "../CHEATSHEET.md"]
difficulty: "beginner"
tags: ["interview-prep", "checklist", "cheatsheet", "battle-plan"]
status: "unread"
---

# Pre-Interview Checklist & Battle Plan

This guide provides your T-7 Days to T-1 Hour battle plan, the **25 back-of-the-envelope numbers** every AI Engineer must memorize, a 60-minute System Design pacing template, and a final red-flag self-audit.

---

## 1. Timeline Battle Plan

### T-7 Days: Coverage & Gaps
- Review the [Cheatsheet](../CHEATSHEET.md) and [Flowcharts](../FLOWCHARTS.md) for rapid structural recall.
- Skim through any weak modules identified in your practice sessions (focusing heavily on RAG, Transformer internals, Serving/KV cache, and Agents).
- Run and review the 6 runnable labs in `../labs/`.

### T-24 Hours: Coding & Mechanics Refresh
- Practice typing out the core coding patterns cold: BPE tokenizer, GQA attention with KV cache, Reciprocal Rank Fusion, and LoRA linear wrapper.
- Polish your 3 best STAR+L project stories, ensuring concrete metrics ($latency$, $cost$, $faithfulness$) are ready to quote.
- Stop cramming new papers; focus on solidifying first-principles mental models.

### T-1 Hour: Mental Priming
- Review your cheat sheet of key numbers and formulas.
- Drink water, test your microphone and camera setup, and open a scratchpad for whiteboard drawing during system design.
- Remember: interviewers want to see *how* you think under ambiguity, not just whether you memorized a trivia answer.

---

## 2. The 25 Back-of-the-Envelope Numbers to Memorize

1. **Token-to-Word Ratio:** ~1.3 tokens per word in English; 3–5x in non-Latin scripts or code.
2. **H100 SXM5 VRAM:** 80 GB HBM3 memory.
3. **H100 Memory Bandwidth:** ~3.35 TB/s (Terabytes per second).
4. **H100 Compute Performance:** ~989 TFLOPS FP16 (Dense), ~1,979 TFLOPS FP8.
5. **A100 VRAM / Bandwidth:** 80 GB HBM2e, ~2.0 TB/s bandwidth.
6. **NVLink 4 Bandwidth (H100):** 900 GB/s bi-directional per GPU.
7. **PCIe Gen 5 x16 Bandwidth:** ~64 GB/s bi-directional.
8. **Ridge Point (Arithmetic Intensity):** $\sim 295$ FLOPs/byte on H100 (threshold between compute-bound and memory-bound).
9. **Parameter Memory (FP16):** 2 bytes per parameter (e.g., Llama-3 8B weights = 16 GB).
10. **Parameter Memory (INT8):** 1 byte per parameter.
11. **Parameter Memory (NF4 QLoRA):** ~0.5 bytes/param base + double-quant scale overhead (~0.52–0.53 bytes/param total).
12. **Adam Optimizer States:** 8 bytes/param (`m` + `v` in FP32) + 4 bytes FP32 master weights = 12 bytes/param (16–18 bytes/param total static state with BF16 weights & gradients).
13. **KV Cache Size Formula:** $2 \cdot B \cdot S \cdot L \cdot n_{kv} \cdot d_h \cdot \text{bytes}$.
14. **Llama-3 8B KV Cache Footprint (FP16, GQA 8 KV heads, 32 layers):** 128 KiB/token total across all layers (`4 KiB/token/layer`), or ~0.54 GB (`512 MiB`) at 4K context and ~1.07 GB at 8K context.
15. **Typical TTFT SLA:** $< 500\text{--}800\text{ms}$ for chat interfaces.
16. **Typical TPOT SLA:** $30\text{--}50\text{ms}$ per token (approx. 20–30 tokens/sec).
17. **Voice Real-Time Latency Budget:** $< 300\text{--}500\text{ms}$ end-to-end for natural turn-taking.
18. **Embedding Dimensions:** OpenAI `text-embedding-3-small` = 1536 (MRL-truncatable); `text-embedding-3-large` = 3072.
19. **HNSW RAM Overhead:** $\approx 1.2\text{--}2\times$ raw vector size depending on `M` and `efConstruction`.
20. **Context Length Milestones:** 8K $\to$ 32K $\to$ 128K $\to$ 1M+ tokens.
21. **Retrieval Top-K Standard Range:** $k = 5\text{--}20$ chunks for RAG.
22. **Cross-Encoder Rerank Pool:** Rerank top 50–100 candidates down to final top 5–10.
23. **LoRA Rank Standard Range:** $r = 8\text{--}32$, $\alpha = 16\text{--}64$.
24. **Batch Size Sweet Spot:** Maximize GPU utilization without exceeding VRAM or breaking TTFT SLAs.
25. **Network Latency (Cross-Region):** $\sim 50\text{--}100\text{ms}$ trans-continental internet round-trip.

---

## 3. 60-Minute System Design Pacing Template

- **Minutes 0–5: Requirements & Scope**
  - Clarify functional requirements (What is the core task? What are inputs/outputs?).
  - Clarify non-functional requirements (Latency SLAs, throughput QPS, availability, data privacy/residency).
  - Estimate scale (Daily active users, peak QPS, token volume, storage footprint).

- **Minutes 6–15: High-Level Architecture**
  - Draw core blocks: Client $\to$ AI Gateway / Load Balancer $\to$ Retrieval / Vector DB $\to$ Orchestration / Agent Engine $\to$ Inference Serving Cluster (vLLM).
  - Define data flow and ingestion pipelines vs online query paths.

- **Minutes 16–35: Deep Dive into Critical Components**
  - Address the hardest technical challenges (e.g., KV cache memory budgeting, hybrid search + reranking, ACL security filtering, or agent loop guardrails).
  - Justify model and infrastructure choices using trade-off matrices.

- **Minutes 36–45: Scalability, Caching & Resilience**
  - Discuss caching strategies (L1 exact, L2 semantic, prefix caching).
  - Address failure modes: rate limiting (RPM/TPM buckets), fallbacks, graceful degradation, and circuit breakers.

- **Minutes 46–55: Evaluation, Observability & Cost**
  - Explain your eval-driven development strategy (golden test set, LLM-as-a-judge, CI/CD gates).
  - Detail OTel tracing, cost modeling, and SLO monitoring.

- **Minutes 56–60: Q&A and Wrap-Up**
  - Summarize key design decisions and invite interviewer feedback.

---

## 4. Final Red-Flag Self-Audit

Before stepping into any AI engineering interview, verify you never make these common conceptual mistakes:
1. ❌ **"We fine-tuned the model to teach it our internal company docs."** $\to$ *Correction:* We used RAG for volatile factual knowledge and reserved fine-tuning for behavior, formatting, and tone.
2. ❌ **"We added BM25 and dense embedding scores together directly."** $\to$ *Correction:* We used Reciprocal Rank Fusion (RRF) to combine scores without needing numerical score calibration.
3. ❌ **"Our agents run indefinitely until they finish the task."** $\to$ *Correction:* We enforce hard execution boundaries with step budgets (`max_steps`), token limits, and idempotent tool execution.
4. ❌ **"We put ACL security filters in the prompt instructions."** $\to$ *Correction:* ACL filters are enforced deterministically at the retrieval and storage layer, never in prompt text.
