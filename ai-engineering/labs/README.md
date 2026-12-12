---
module: "Labs"
topic: "Coding From Scratch"
subtopic: "Overview"
prerequisites: ["../00-overview/03-study-plans-and-role-tracks.md"]
difficulty: "intermediate"
tags: [labs, coding-from-scratch, interview-prep]
status: unread
---
# Labs — Coding From Scratch

Seven small, runnable, zero-download labs. Each rebuilds a core AI engineering mechanism from first principles on CPU, with no network calls and no external API keys, in a single file you can read top to bottom in one sitting. `tests/test_labs.py` pins the mathematical and behavioral invariants so you can refactor fearlessly.

## Quickstart

Run all tests offline using the system Python environment:

```bash
/usr/bin/python3 -m pytest ai-engineering/labs/tests/test_labs.py -v
```

Run any individual lab demo directly:

```bash
/usr/bin/python3 ai-engineering/labs/01_bpe_tokenizer.py
/usr/bin/python3 ai-engineering/labs/02_attention_rope_gqa_kv_bert_gpt.py
/usr/bin/python3 ai-engineering/labs/03_lora_from_scratch.py
/usr/bin/python3 ai-engineering/labs/04_hybrid_bm25_rrf_rag.py
/usr/bin/python3 ai-engineering/labs/05_tool_agent_policy_mcp.py
/usr/bin/python3 ai-engineering/labs/06_eval_harness.py
/usr/bin/python3 ai-engineering/labs/07_async_rate_limit_and_kv_sim.py
```

Or inside a dedicated virtualenv / `uv` environment (optionally adding `mcp>=1.0` for `FastMCP` server wiring in Lab 05):

```bash
cd ai-engineering/labs
python3 -m venv .venv && . .venv/bin/activate && pip install -r requirements.txt
pytest -q tests/
```

## Map of Labs & Interview Coding Rounds

| Lab | What It Implements | Interview Coding Rounds Prepared For | Companion Lessons |
|---|---|---|---|
| `01_bpe_tokenizer.py` | Byte-level `BPETokenizer` (`train`, `encode`, `decode`, `fertility`), greedy pair merges, UTF-8 round-trip, English vs code/rare-word/Hindi fertility | **NLP & LLM Fundamentals**: implement BPE from scratch, debug UTF-8 split bugs, analyze multilingual & code token tax | [Tokenization deep dive](../08-transformer-and-nlp-foundations/02-tokenization-deep-dive.md) |
| `02_attention_rope_gqa_kv_bert_gpt.py` | `scaled_dot_product_attention`, `apply_rope`, `RMSNorm`, `SwiGLU`, `GroupedQueryAttention` with `past_kv`, `MinimalGPTDecoder` (`use_kv_cache`), `MinimalBERTEncoder` (`[CLS]` + mean pooling) | **PyTorch / Transformer & Inference Systems**: write causal/GQA attention cold, prove RoPE relative-position property, implement incremental KV cache & verify logit parity, contrast BERT vs GPT masking | [Self-attention](../08-transformer-and-nlp-foundations/03-self-attention-and-multi-head-attention.md), [Transformer block](../08-transformer-and-nlp-foundations/04-transformer-block-internals.md), [Positional encodings](../08-transformer-and-nlp-foundations/05-positional-encodings-and-context-extension.md), [BERT vs GPT vs T5](../09-model-architectures-and-families/01-bert-vs-gpt-vs-t5-architectures.md), [KV cache](../09-model-architectures-and-families/02-memory-efficient-attention-and-kv-cache.md) |
| `03_lora_from_scratch.py` | `LoRALinear` (`B=0` init, `alpha/r` scaling), recursive `apply_lora(model, target_names, rank, alpha)`, `trainable_parameter_summary`, lossless `merge()`, frozen-base training proof | **Post-Training & Fine-Tuning**: implement LoRA/PEFT layer in pure PyTorch, explain `B=0` & `alpha/r`, selectively target attention projections, prove zero-overhead weight merge | [LoRA, QLoRA and PEFT](../11-fine-tuning-and-adaptation/03-lora-qlora-and-peft-mechanics.md) |
| `04_hybrid_bm25_rrf_rag.py` | `chunk_markdown(max_chars, overlap)`, `BM25Index`, `CharNgramVectorizer` (+ optional SentenceTransformer hook), `reciprocal_rank_fusion`, `keyword_overlap_rerank`, `grounded_answer_and_verify` | **RAG & Search Engineering**: build hybrid lexical + dense retrieval, implement BM25 & RRF from scratch without score calibration, verify grounded `[doc_id]` citations | [Chunking](../05-rag-systems/02-ingestion-parsing-and-chunking.md), [Hybrid search](../05-rag-systems/03-hybrid-search-and-reranking.md), [RAG systems overview](../05-rag-systems/README.md) |
| `05_tool_agent_policy_mcp.py` | Pydantic v2 tool schemas + JSON Schema, `PolicyGate` (user-scoped authz, amount cap, Lethal Trifecta taint tracking), `ToolAgent` (parallel calls, max-steps, error-as-data recovery), `MCPServer` + optional `build_fastmcp_server()` | **Agents, Tool Use & AI Security**: build an execute-respond loop, design IDOR-safe and prompt-injection-resistant policy gates, handle tool validation errors as data, expose MCP tools | [Function calling](../06-tool-use-and-protocols/01-function-calling-and-execute-respond-loop.md), [Tool schemas](../06-tool-use-and-protocols/02-designing-tool-schemas-and-tool-scaling.md), [MCP](../06-tool-use-and-protocols/03-model-context-protocol-mcp.md), [Agent security](../15-safety-security-and-governance/02-agent-security-sandboxing-and-lethal-trifecta.md) |
| `06_eval_harness.py` | `recall_at_k`, `mrr`, `ndcg_at_k`, `cohens_kappa`, `tpr_tnr_prevalence_correct`, `pass_at_k` vs `pass_hat_k`, `paired_bootstrap_ci`, `EvalRunner` slice reports | **Evaluation & Applied Science**: implement IR metrics & paired bootstrap significance tests, unbias noisy LLM judges via Rogan-Gladen, measure agent reliability vs capability, catch slice regressions | [Eval-driven development](../14-evaluation-and-error-analysis/01-eval-driven-development.md), [LLM-as-a-judge](../14-evaluation-and-error-analysis/03-llm-as-a-judge-and-calibration.md), [RAG systems overview](../05-rag-systems/README.md), [Interview prep battle pack](../18-interview-prep/README.md) |
| `07_async_rate_limit_and_kv_sim.py` | `AsyncDualTokenBucket` (RPM+TPM reserve/settle without leak), `iter_sse_frames` + `accumulate_chat_sse` + `resume_frames_after`, `kv_bytes_per_token`, `max_concurrent_seqs`, `simulate_roofline` | **Gateway, Streaming & Inference Systems**: implement leak-free RPM/TPM rate limiting, reassemble fragmented SSE tool calls, compute GQA vs MLA KV-cache limits and prefill/decode roofline bounds | [Async concurrency](../02-python-and-api-foundations/02-async-concurrency-and-resilience.md), [KV cache & MLA](../09-model-architectures-and-families/02-memory-efficient-attention-and-kv-cache.md), [Inference physics](../12-inference-serving-and-ai-infra/01-inference-physics-prefill-decode-and-roofline.md), [Gateway & rate limits](../13-ai-architecture-and-llmops/01-ai-application-architecture-and-gateway.md), [Streaming UX](../13-ai-architecture-and-llmops/04-latency-engineering-and-ai-ux.md) |

## Try This Next

- **01 BPE.** Train on a mixed English + code corpus and watch `CODE_SAMPLE` fertility fall while checking what happened to English. Add special tokens (`<|endoftext|>`) that bypass merge rules.
- **02 Attention.** Set `n_kv_heads=1` (MQA) and verify the KV-cache tensor size drops by `n_heads`x. Add a sliding-window mask and verify tokens outside the window get zero attention weight.
- **03 LoRA.** Sweep `rank` in `{1, 2, 4, 8, 16}` and compare `trainable_parameter_summary` against final MSE loss. Adapt only `wq` vs `wq, wv` vs all linear layers.
- **04 Hybrid RAG.** Add an ACL `tenant_id` field to `Chunk` and filter *before* BM25/dense scoring; write a test proving restricted chunks never leak into fused results.
- **05 Tool Agent.** Add an idempotency key to `refund` so a retried tool call cannot double-refund, and test what happens when `PolicyGate` blocks a tainted session after reading an injected external web doc.
- **06 Evals.** Simulate a judge with `TPR=0.95, TNR=0.60` at 20% vs 80% true prevalence and inspect raw pass rate vs `tpr_tnr_prevalence_correct`. Plot `pass_at_k` vs `pass_hat_k` for `c/n = 0.8` across `k = 1..8`.
- **07 Gateway & Roofline.** Compare `max_concurrent_seqs` at `seq_len=32768` on `2xH100` for GQA-8 vs MLA, and watch `decode_regime` flip from `bw-bound` to `compute-bound` as `batch_size` grows past the hardware ridge point.
