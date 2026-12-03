---
module: "AI Engineering"
topic: "Cheatsheet"
subtopic: "Formulas, Numbers, Defaults & Checklists"
prerequisites: []
difficulty: intermediate
tags: ["cheatsheet", "formulas", "defaults", "ai-engineering"]
status: unread
---

# AI Engineering Cheatsheet: Formulas, Numbers & Production Defaults

High-density 1-stop formulas, numbers, defaults & checklists across the full AI Engineering stack.

---

## 1. Attention, Positional Encoding & Parameter Formulas

- **Scaled Dot-Product Attention:**
  $$\text{Attention}(Q, K, V) = \text{softmax}\left(\frac{QK^T}{\sqrt{d_k}}\right)V$$
- **Parameter Count Estimation (Decoder Transformer):**
  - Per Transformer Layer: $12 \times d_{\text{model}}^2$ (approx. for standard attention + MLP with SwiGLU where MLP hidden $\approx 8/3 d_{\text{model}}$).
  - Total Weights: $\approx N_{\text{layers}} \times 12 d_{\text{model}}^2 + V \times d_{\text{model}}$ (where $V$ is vocabulary size).
- **FLOPs per Token:**
  - Training: $\approx 6 \times N_{\text{params}}$ FLOPs per token (Chinchilla optimal: $D \approx 20 N$).
  - Inference: $\approx 2 \times N_{\text{params}}$ FLOPs per generated token (forward pass).
- **KV Cache Memory Footprint:**
  $$\text{Bytes} = 2 \times n_{\text{layers}} \times n_{\text{kv\_heads}} \times d_{\text{head}} \times \text{precision\_bytes} \times \text{sequence\_length}$$
  - *Example (Llama-3 8B, 32 layers, 8 GQA KV heads, $d_h=128$, FP16, `128 KiB/tok`):* at $\text{Seq}=4096$, $536.9\text{ MB}$ (`512 MiB`) per request; at $\text{Seq}=8192$, $1.07\text{ GB}$ (`1 GiB`).
  - *Llama-3 70B (80 layers, 8 GQA KV heads, $d_h=128$, FP16, `320 KiB/tok`):* at $\text{Seq}=8192$, $2.68\text{ GB}$ (`2.5 GiB`) per request.

*References:* [Self-Attention](02-transformer-and-nlp-foundations/03-self-attention-and-multi-head-attention.md) · [Transformer Block](02-transformer-and-nlp-foundations/04-transformer-block-internals.md) · [Memory-Efficient Attention & KV Cache](03-model-architectures-and-families/02-memory-efficient-attention-and-kv-cache.md)

---

## 2. Hardware Roofline, Serving & Throughput

- **Roofline Arithmetic Intensity (FLOPs/Byte):**
  - H100 SXM5 (FP16 Tensor Core): $\approx 989 \text{ TFLOPS}$ dense ($\approx 1,979 \text{ TFLOPS}$ FP8), HBM3 Bandwidth: $3.35 \text{ TB/s}$.
  - Ridge Point (FP16): $\frac{989,000 \text{ GFLOPS}}{3,350 \text{ GB/s}} \approx 295.2 \text{ FLOPs/Byte}$ (FP8: $\approx 590.7 \text{ FLOPs/Byte}$).
  - Decode (Memory-Bound at small batch $B$): $\text{AI} \approx \frac{2B}{b_w}$ FLOPs/byte ($\approx 1$ in FP16 or $\approx 2$ in FP8 at $B=1$) $\ll 295$, so single-sequence token generation is strictly HBM-bandwidth limited. Prefill reaches compute-bound saturation when batch/prompt tokens $B_{\text{tok}} > 295$ (FP16).
- **Little's Law for Serving:**
  $$\text{Concurrency } (N) = \text{RPS} \times \text{E2E Latency } (S)$$
- **vLLM Production Defaults:**
  - `gpu_memory_utilization`: `0.90` (reserves ~10% for PyTorch/CUDA activation buffers and fragmentation slack).
  - `max_model_len`: Cap explicitly below architecture max (e.g., `8192` or `32768`) to avoid wasting KV pool reservations.
  - `block_size`: `16` (PagedAttention memory block size), paired with `enable_prefix_caching=True` and chunked prefill.

*References:* [Inference Physics & Roofline](11-inference-serving-and-ai-infra/01-inference-physics-prefill-decode-and-roofline.md) · [Serving Engines & PagedAttention](11-inference-serving-and-ai-infra/02-serving-engines-paged-attention-and-batching.md) · [Capacity Planning](11-inference-serving-and-ai-infra/07-serving-economics-and-capacity-planning.md)

---

## 3. LoRA, QLoRA & Training Math

- **LoRA Parameter Ratio:**
  $$\text{Trainable Params} = 2 \times d_{\text{model}} \times r \times n_{\text{layers}} \quad (\text{for } A \text{ and } B \text{ matrices})$$
  - *Example (Llama-3 8B, $d=4096, r=16, 32 \text{ layers}$):* $2 \times 4096 \times 16 \times 32 = 4.19 \text{ million params}$ ($\sim 0.05\%$ of 8B).
- **QLoRA Memory Requirements (70B Model):**
  - Base Model (NF4): $70 \text{B} \times 0.5 \text{ bytes} \approx 35 \text{ GB}$ (plus ~1–2 GB double-quant metadata).
  - LoRA Adapters, Activations & Gradients (BF16/FP16 + Paged Optimizer): $\sim 8\text{--}13 \text{ GB}$.
  - Total VRAM: $\sim 44\text{--}48 \text{ GB}$ (fits on a single A6000 48GB, A100 80GB, or H100).

*References:* [LoRA, QLoRA & PEFT Mechanics](10-fine-tuning-and-adaptation/03-lora-qlora-and-peft-mechanics.md) · [Lab 03: LoRA from Scratch](labs/03_lora_from_scratch.py)

---

## 4. RAG, Retrieval & Vector Search Math

- **BM25 Scoring Formula:**
  $$\text{Score}(D, Q) = \sum_{i=1}^{n} IDF(q_i) \cdot \frac{f(q_i, D) \cdot (k_1 + 1)}{f(q_i, D) + k_1 \cdot \left(1 - b + b \cdot \frac{|D|}{\text{avgdl}}\right)}$$
  *(Default tuning: $k_1 = 1.2$, $b = 0.75$).*
- **Reciprocal Rank Fusion (RRF):**
  $$\text{RRF}(d \in D) = \sum_{m \in M} \frac{1}{k + r_m(d)}$$
  *(Standard constant $k = 60$).*
- **HNSW RAM Estimator:**
  - Index Memory $\approx N \times (d \times \text{bytes\_per\_dim} + M \times 2 \times 8 \text{ bytes} + \text{overhead})$.
  - *Example (1M vectors, 1536 dims, FP32, $M=16$):* $6.14 \text{ GB}$ raw vectors + $\sim 0.26\text{--}0.3 \text{ GB}$ graph links $\approx 6.45 \text{ GB}$.

*References:* [ANN Algorithms](06-embeddings-and-vector-search/03-ann-algorithms-hnsw-ivf-diskann.md) · [Hybrid Search & Reranking](07-rag-systems/03-hybrid-search-and-reranking.md) · [Lab 04: Hybrid BM25 + RRF RAG](labs/04_hybrid_bm25_rrf_rag.py)

---

## 5. Alignment, DPO vs GRPO Objectives

- **Direct Preference Optimization (DPO):**
  $$\mathcal{L}_{\text{DPO}}(\pi_\theta; \pi_{\text{ref}}) = -\mathbb{E}_{(x, y_w, y_l)} \left[ \log \sigma \left( \beta \log \frac{\pi_\theta(y_w|x)}{\pi_{\text{ref}}(y_w|x)} - \beta \log \frac{\pi_\theta(y_l|x)}{\pi_{\text{ref}}(y_l|x)} \right) \right]$$
- **Group Relative Policy Optimization (GRPO):**
  - Generates a group of $G$ outputs $\{y_1, \dots, y_G\}$ for prompt $x$, normalizes rewards within the group, and updates policy without a separate critic value network.

*References:* [Preference Tuning (RLHF/DPO)](04-pretraining-alignment-and-reasoning/04-preference-tuning-rlhf-dpo-and-variants.md) · [Reasoning Models & GRPO](04-pretraining-alignment-and-reasoning/05-reasoning-models-and-test-time-compute.md)

---

## 6. Evaluation Metric Formulas

- **Recall@$k$:**
  $$\text{Recall@}k = \frac{|\text{Relevant docs} \cap \text{Retrieved top-}k|}{|\text{Total relevant docs}|}$$
- **Mean Reciprocal Rank (MRR):**
  $$\text{MRR} = \frac{1}{|Q|} \sum_{i=1}^{|Q|} \frac{1}{\text{rank}_i}$$
- **Normalized Discounted Cumulative Gain (nDCG@$k$):**
  $$\text{DCG}@k = \sum_{i=1}^{k} \frac{\text{rel}_i}{\log_2(i + 1)}, \quad \text{nDCG}@k = \frac{\text{DCG}@k}{\text{IDCG}@k}$$
- **RAGAS Core Triad:**
  - *Context Precision*, *Context Recall*, *Faithfulness* (Answer relevance).

*References:* [Evaluating & Debugging RAG](07-rag-systems/08-evaluating-and-debugging-rag.md) · [Eval-Driven Development](13-evaluation-and-error-analysis/01-eval-driven-development.md) · [Lab 06: Eval Harness](labs/06_eval_harness.py)

---

## 7. Production Checklists & Red-Flag Traps

### Production Checklist
- [ ] **Timeouts & Retries:** Set API timeouts (connect=5s, read=30s) with exponential backoff and full jitter.
- [ ] **Guardrails:** Input PII redaction + prompt-injection & output groundedness checks + deterministic ACL pre-filtering.
- [ ] **KV Caching:** Prefix caching enabled in vLLM (`enable_prefix_caching=True`) with static system prompt first.
- [ ] **Rate Limiting:** Dual RPM + TPM token-bucket limiter per tenant/user ID.
- [ ] **Tracing:** OpenTelemetry GenAI spans hooked into retrieval, reranking, tool calls, and generation steps.

### Red-Flag Traps to Avoid
- ❌ **Trap 1:** Using Euclidean distance ($L_2$) on non-normalized embeddings when cosine similarity was intended.
- ❌ **Trap 2:** Hardcoding chunk size to 512 tokens without considering semantic table boundaries or header breadcrumbs.
- ❌ **Trap 3:** Running agent loops without step budgets (`max_steps`), timeout caps, or idempotency keys.
- ❌ **Trap 4:** Forgetting to apply chat templates (`tokenizer.apply_chat_template`) or loss masking during SFT.

*References:* [App Architecture & Gateway](12-ai-architecture-and-llmops/01-ai-application-architecture-and-gateway.md) · [Guardrails & Red Teaming](14-safety-security-and-governance/04-guardrails-architecture-and-red-teaming.md) · [Pre-Interview Checklist](17-interview-prep/05-pre-interview-checklist.md)
