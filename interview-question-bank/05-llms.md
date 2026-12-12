---
module: "Interview Question Bank"
topic: "Revision Questions"
subtopic: "LLMs: transformers, fine-tuning, inference, evaluation"
prerequisites: ["README.md"]
difficulty: "advanced"
tags: ["interview-prep", "llm", "fine-tuning", "inference", "question-bank"]
status: "unread"
---
# 5. LLMs: transformers, fine-tuning, inference and evaluation

This is the core of an AI engineering loop. ★ = asked very often. The handbook is deep here: [master question bank](../ai-engineering/18-interview-prep/01-master-interview-question-bank.md) (120 questions) and [trade-offs matrix](../ai-engineering/18-interview-prep/02-tradeoffs-and-comparisons-matrix.md). This file is the short revision layer on top.

## A. Transformers

**Q1 [Easy] ★ Explain self-attention.** Each token makes a query, key and value. Scores = QKᵀ/√d_k, softmax, then a weighted sum of values. Each token's output mixes information from every other token, weighted by relevance.

**Q2 [Medium] ★ Why divide by √d_k?** Dot products grow with dimension, pushing softmax into saturation and tiny gradients; scaling keeps the variance around 1.

**Q3 [Medium] ★ Why multi-head attention?** Several smaller attention heads learn different relations (syntax, coreference, position) in parallel at similar cost.

**Q4 [Medium] ★ Encoder-only vs decoder-only vs encoder-decoder.** BERT (bidirectional, masked LM) for classification and embeddings; GPT (causal, next-token) for generation; T5 (seq2seq) for translation and summarisation. Most LLMs are decoder-only because one objective scales for everything.

**Q5 [Medium] Positional encoding; what is RoPE?** Attention is order-blind, so position must be added. RoPE rotates Q and K by position-dependent angles, so attention depends on relative distance; it extends to longer contexts with scaling tricks (YaRN).

**Q6 [Medium] ★ Tokenization: BPE and why it matters.** Merges frequent byte pairs into subwords: no unknown tokens, manageable vocabulary. Cost and context limits are counted in tokens; non-English text and code use more tokens per word.

**Q7 [Medium] What's inside a transformer block?** Attention + feed-forward, each with residual connections and normalisation (pre-norm, RMSNorm, SwiGLU in modern LLMs).

**Q8 [Hard] ★ Attention cost and how it's reduced.** O(n²) time and memory in sequence length. FlashAttention (tiled, IO-aware, exact), GQA/MQA (share K and V across heads to shrink the KV cache), sliding-window and sparse attention.

**Q9 [Medium] What is Mixture of Experts?** A router sends each token to a few expert feed-forward blocks; total parameters grow while per-token compute stays small. Costs: memory for all experts, load balancing.

## B. Training and fine-tuning

**Q10 [Easy] ★ Pretraining vs SFT vs RLHF/DPO.** Pretraining: next-token prediction on huge text. SFT: instruction-response pairs. Preference tuning (RLHF with PPO, or DPO directly on preferred vs rejected pairs) aligns style and safety.

**Q11 [Medium] ★ When do you fine-tune vs use RAG vs prompt?** Prompting first. RAG when the model needs fresh or private knowledge with citations. Fine-tuning for behaviour, format, style, a narrow task, or to shrink to a cheaper model. Often RAG plus a light fine-tune.

**Q12 [Medium] ★ How does LoRA work?** Freeze W; learn a low-rank update BA (rank r much smaller than d), so trainable parameters drop by about 100x. Merge BA into W for zero-latency inference or keep adapters separate to hot-swap.

**Q13 [Medium] ★ QLoRA.** Base model frozen in 4-bit NF4, LoRA adapters trained in 16-bit, paged optimisers; fine-tune a 7 to 13B model on one GPU.

**Q14 [Medium] LoRA hyperparameters.** Rank r (8 to 64), alpha (scaling, often 2r), target modules (attention projections, often all linear layers), learning rate higher than full fine-tuning (about 1e-4 to 2e-4).

**Q15 [Medium] ★ How do you build a fine-tuning dataset?** Clean, deduplicated, task-representative examples; a held-out test set from real traffic; synthetic data from a stronger model filtered by checks; correct chat template; mask the prompt tokens from the loss.

**Q16 [Medium] Catastrophic forgetting.** Fine-tuning erases general skills. Mitigate with LoRA, lower learning rate, mixing in general data, fewer epochs, evaluating general benchmarks too.

**Q17 [Medium] Fine-tuning a BERT-style classifier.** Add a classification head on [CLS] or pooled output, fine-tune 2 to 4 epochs at 2e-5 to 5e-5, handle imbalance with class weights, report per-class F1.

## C. Inference and serving

**Q18 [Medium] ★ Prefill vs decode.** Prefill processes the whole prompt in parallel (compute-bound, sets time to first token). Decode makes one token at a time (memory-bandwidth-bound, sets time per output token).

**Q19 [Medium] ★ What is the KV cache?** Stores past keys and values so each new token doesn't recompute them. Its memory grows with layers × heads × head dim × sequence length × batch, and it often limits concurrency more than the weights do.

**Q20 [Medium] ★ Why vLLM? PagedAttention and continuous batching.** PagedAttention stores the KV cache in fixed blocks like OS pages, removing fragmentation. Continuous batching adds and removes requests every step. Together: several times more throughput.

**Q21 [Medium] ★ Quantisation trade-offs.** INT8/FP8 is near-lossless; 4-bit (GPTQ, AWQ) halves memory again with small quality loss. Saves memory and bandwidth, which speeds up decode. Always re-run your evals after quantising.

**Q22 [Medium] Speculative decoding.** A small draft model proposes several tokens; the big model verifies them in one pass; the output distribution is unchanged and you get 2 to 3x on decode.

**Q23 [Medium] ★ Temperature, top-k, top-p.** Temperature scales logits (lower = more deterministic). Top-k keeps the k most likely tokens; top-p keeps the smallest set with cumulative probability p. Use low temperature for extraction, higher for creative text.

**Q24 [Medium] ★ How do you cut LLM latency?** Stream tokens; shorter prompts and outputs; prompt caching (static content first); a smaller or routed model; parallel calls; speculative decoding; serve closer to the user.

**Q25 [Medium] ★ How do you cut LLM cost?** Route easy requests to small models, cache (exact and semantic), trim context, batch offline work, distil or fine-tune a small model, set budgets per user.

**Q26 [Hard] Estimate GPU memory for serving a 7B model.** FP16 weights ≈ 2 bytes × 7B = 14 GB. KV cache per token ≈ 2 (K and V) × layers × hidden size × 2 bytes; for a 32-layer, 4096-dim model that's about 0.5 MB per token, so 4K tokens × 8 requests ≈ 16 GB. Needs one 40 or 80 GB GPU, or quantise.

**Q27 [Medium] Structured output.** JSON mode, function calling, or constrained decoding (grammar-guided) to guarantee valid JSON; still validate with Pydantic and retry on failure.

## D. Evaluation and quality

**Q28 [Medium] ★ How do you evaluate an LLM application?** Build a golden set from real use cases (including edge cases and adversarial ones), define task metrics (exact match, F1, faithfulness, tool-call accuracy), run on every change in CI, track cost and latency, and add online signals (thumbs, edits, escalations).

**Q29 [Medium] ★ LLM-as-a-judge: how do you trust it?** Clear rubric, pairwise or binary judgements, calibrate against 30 to 100 human labels and report agreement, swap answer order to remove position bias, use a different model family than the one being judged.

**Q30 [Medium] ★ What is hallucination and how do you reduce it?** Fluent but unsupported output. Ground with retrieval, ask for citations and verify them, let the model say "I don't know", lower temperature, check faithfulness (NLI or a judge), add human review for high-stakes output.

**Q31 [Medium] Perplexity vs task metrics.** Perplexity measures how well a model predicts text; it doesn't tell you if your app works. Use task-level metrics.

**Q32 [Medium] Prompt injection.** Untrusted text (a document, a web page) carries instructions. Defences: separate data from instructions, least-privilege tools, confirmations for actions that write, output filtering, and never let model output alone authorise a sensitive step.
