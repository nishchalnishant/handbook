---
module: "18 — Interview Prep"
topic: "Interview Prep"
subtopic: "Pre-Interview Checklist"
prerequisites: ["../00-overview/01-what-is-ai-engineering.md", "../CHEATSHEET.md"]
difficulty: "beginner"
tags: ["interview-prep", "checklist", "cheatsheet", "battle-plan"]
status: "unread"
---

# Pre-Interview Checklist & Battle Plan

This guide gives your T-7 Days to T-1 Hour battle plan, the **25 back-of-the-envelope numbers** synced across Modules `11`–`17`, the **45-minute System Design pacing template** matching [Module 17](../17-ai-system-design-cases/01-ai-system-design-framework-and-math.md), and a final red-flag self-audit.

---

## 1. Timeline Battle Plan

### T-7 Days: Coverage & Gaps
- Scan [Cheatsheet](../CHEATSHEET.md) and [Flowcharts](../FLOWCHARTS.md) to verify module-level structure across Applied (`02`–`07`), Internals & Infra (`08`–`12`), and Production Ops (`13`–`17`).
- Run all seven runnable labs in `../labs/` and verify tests pass cleanly:
  `/usr/bin/python3 -m pytest ai-engineering/labs/tests/test_labs.py -v`
- Revisit weak areas flagged by the [Master Question Bank](01-master-interview-question-bank.md) and [Tradeoffs Matrix](02-tradeoffs-and-comparisons-matrix.md).

### T-24 Hours: Coding & Mechanics Refresh
- Type the core patterns cold from [Coding Interview Patterns](03-coding-interview-patterns.md): BPE `encode/decode`, GQA+RoPE with chunk-safe causal KV cache, Hybrid BM25+RRF, async RPM/TPM reserve-settle bucket, SSE tool-delta stitching, and idempotent `LoopGuard`.
- Rehearse your top 3 STAR+L stories out loud (latency/cost win, incident postmortem, project kill / RAG-vs-finetune pushback) with crisp baseline -> outcome metrics.
- Stop reading brand-new papers; lock down core arithmetic and calm delivery.

### T-1 Hour: Mental Priming
- Keep hardware and latency numbers handy for quick whiteboard arithmetic (`H100`, `GQA KV bytes/tok`, `HNSW RAM`, `800ms` voice vs `800ms` chat TTFT).
- Breathe, test audio/mic, and prepare a blank scratchpad split into: `Clarify -> BotE Math -> Baseline -> Architecture -> Deep Dives & Eval`.

---

## 2. The 25 Back-of-the-Envelope Numbers to Memorize

1. **English Token-to-Word Ratio:** ~1.3 tokens/word in English (`~4` chars/token); 3–5x higher fertility in code or non-Latin scripts.
2. **H100 SXM5 HBM3 Capacity:** `80 GB` per GPU (`80 GiB` whiteboard convention; `8xH100` node = `640 GB`).
3. **H100 HBM3 Memory Bandwidth:** `3.35 TB/s` (`~70%–75%` sustained effective utilization $\approx 2.35\text{--}2.50\text{ TB/s}$).
4. **H100 Tensor Core Compute:** `989 TFLOPS` FP16/BF16 dense, `1,979 TFLOPS` FP8 dense.
5. **A100 SXM4 80GB Specs:** `80 GB` HBM2e, `2.0 TB/s` bandwidth, `312 TFLOPS` BF16 dense.
6. **NVLink 4 Interconnect (H100):** `900 GB/s` bidirectional per GPU (keeps Tensor Parallelism fast inside one node).
7. **PCIe Gen 5 x16 Host Bandwidth:** `~64 GB/s` unidirectional / `~128 GB/s` bidirectional (`~7x` slower than NVLink — avoid cross-node TP).
8. **H100 Roofline Ridge Point:** `~295 FLOPs/byte` in FP16 (`989 / 3.35`); `~590 FLOPs/byte` in FP8 (`1,979 / 3.35`).
9. **Static Weight Footprint:** `2 B/param` (FP16/BF16), `1 B/param` (FP8/INT8), `0.5 B/param` (INT4 — `~0.52–0.55 B/param` with group scales/zeros).
10. **Llama-3-70B Weights Only:** `~140 GB` (BF16, requires `TP >= 2`–`4` on 80GB GPUs) vs `~70 GB` (FP8) vs `~38 GB` (AWQ/INT4).
11. **AdamW + Mixed Precision Training States:** `16–18 B/param` (`2 B` BF16 weights + `2 B` grads + `4 B` FP32 master + `8 B` Adam `m, v`).
12. **All-Linear LoRA (`r=16`, Llama-3-70B, 80 layers):** `~207M` trainable parameters = `~414 MB` in BF16 (`<0.3%` of base model).
13. **Exact KV Cache Formula:** $2 \cdot L \cdot n_{\text{kv}} \cdot d_h \cdot b_{\text{kv}}$ bytes per token (with $b_{\text{kv}} = 2$ BF16, $1$ FP8; DeepSeek MLA replaces $2 n_{\text{kv}} d_h$ with compressed latent $d_c + d_{\text{rope}} \approx 576$).
14. **Llama-3-70B KV Footprint (GQA-8, 80 layers, FP8):** `163,840 B/tok` = `160 KiB/tok` (`437.5 MiB` at `2,800` tokens; `320 KiB/tok` in BF16).
15. **Llama-3-8B KV Footprint (GQA-8, 32 layers, FP16):** `131,072 B/tok` = `128 KiB/tok` (`512 MiB` at `4k` context).
16. **Chat Streaming Latency Targets:** `< 500–800 ms` $p_{50}$ TTFT (`< 1.2s` $p_{95}$); `25–50 ms/tok` ITL/TPOT (`20–40 tok/s`).
17. **Real-Time Voice Latency Budget:** **`< 800 ms` $p_{50}$ voice-to-voice turn latency** (`< 1.5s` $p_{95}$) for cascaded streaming (`VAD+EOU -> ASR -> LLM -> Clause TTS`); `~300–500 ms` audio onset for native speech-to-speech.
18. **Common Embedding Dimensions:** `text-embedding-3-small` (`1536`, MRL-truncatable to `512`/`256`); `text-embedding-3-large` (`3072`); `BGE-M3` (`1024`).
19. **HNSW RAM Rule of Thumb:** $N \cdot (d \cdot b_e + 8 M_{\text{hnsw}} + M_{\text{meta}})$ (`~1.2–2.0x` raw float vectors; `int8` cuts vector RAM `4x`).
20. **Provider Prefix Caching Rules:** OpenAI automatic (`>= 1,024` tokens, `128`-token increments); Anthropic explicit `cache_control` breakpoints (`5m` or `1h` TTL, `~90%` read discount); Gemini explicit Context Cache TTL + implicit reuse.
21. **Two-Stage RAG Pool Sizes:** Retrieve top `50–100` hybrid (`BM25 + dense`, RRF `k=60`) -> Cross-encoder rerank to final `5–10` U-ordered chunks.
22. **Prefill vs Decode FLOPs/Token:** Linear projections `~2 * active_params` FLOPs/token; causal prefill attention adds **$2 \cdot L \cdot S^2 \cdot d$** (`half` of full $4 L S^2 d$ bidirectional).
23. **Pipeline Failure Compounding:** $N$ unverified serial agent steps at `p = 0.90` accuracy yield $0.90^5 \approx 59\%$ end-to-end reliability (`pass^k` drops fast!).
24. **Cross-Region Internet RTT:** `~50–120 ms` — co-locate voice media edge, inference cluster, and tool databases in the same region.
25. **Whiteboard Fleet Sizing Check:** Take $\max(\text{Concurrency KV pool}, \; \text{Prefill TFLOPS}, \; \text{Decode HBM BW}) \times 1.3$ for `N+1` HA headroom.

---

## 3. 45-Minute System Design Pacing Template

Exact 7-step flow matching [AI System Design Framework](../17-ai-system-design-cases/01-ai-system-design-framework-and-math.md):

- **Minutes 0–5 — Clarify Scope:** Stakes of a wrong answer (abstention/HITL?), read-only vs state-mutating actions, corpus freshness (`CDC` vs nightly), multi-tenant ACLs, UX latency mode (`chat` vs `voice` vs `batch`), data residency (`ZDR` vs VPC), traffic burst multiplier.
- **Minutes 5–10 — SLOs & BotE Math:** Compute $\text{QPS}_{\text{avg}}$, $\text{QPS}_{\text{peak}}$, Little's Law concurrency ($L = \text{QPS} \times W$), daily naive vs cached/routed cost, and rough GPU/vector RAM bounds.
- **Minutes 10–13 — Simplest Baseline & Where It Breaks:** Anchor on prompt + single frontier API, then name 3 math/constraint failures (e.g., ACL leaks, stale knowledge, `\$36K/day` cost or `>800ms` latency).
- **Minutes 13–28 — Core Architecture:** Draw Data Plane (`Client -> Gateway -> Retrieval/Agent -> Serving/Tools`) and Async Control Plane (`Ingestion/CDC`, `Eval Pipeline`, `Telemetry`).
- **Minutes 28–38 — Deep Dives & Evals:** Drill into the 2 hardest bottlenecks (e.g., pre-retrieval ACLs + RRF, server-derived JWT authz + idempotent HITL, KV pool + prefix affinity) plus 4-layer eval plan (`Unit -> Offline Golden -> Shadow/Canary -> Online Telemetry`).
- **Minutes 38–42 — Serving & Cost Levers:** Quantify exact savings from prefix caching, small/frontier router cascade, FP8/INT4 quantization, and batching.
- **Minutes 42–45 — Risks & Curveballs:** Defend graceful degradation on vector DB / frontier outage, prompt-injection containment, and zero-downtime rollout / rollback.

---

## 4. Final Red-Flag Self-Audit

Before any interview, verify you never fall into these traps:

1. ❌ **"We fine-tuned the model to teach it internal company docs."** $\to$ Use RAG for volatile facts and attribution; reserve fine-tuning/LoRA for behavior, schema adherence, domain style, or distilling cost.
2. ❌ **"We added BM25 and dense cosine scores directly."** $\to$ They have incompatible scales; fuse via Reciprocal Rank Fusion (`1 / (k + rank)`) followed by a cross-encoder reranker.
3. ❌ **"We passed `user_id` / `tenant_id` in the LLM tool JSON schema."** $\to$ Prompt injection turns user parameters into IDOR exploits; derive identity and scopes strictly server-side from validated OAuth/session `Context`.
4. ❌ **"Our voice agent budget is `<300ms` end-to-end with cascaded ASR -> LLM -> TTS."** $\to$ Serialized cascaded stages budget `< 800 ms` $p_{50}$ turn latency (`~300–500 ms` applies to first-token LLM TTFT or native S2S speech onset).
5. ❌ **"We added an extra GPU replica and round-robin routed requests, yet TTFT stayed high."** $\to$ Round-robin fragments prefix caches and starves SGLang/vLLM RadixAttention reuse; route by consistent prefix-affinity hashing.
