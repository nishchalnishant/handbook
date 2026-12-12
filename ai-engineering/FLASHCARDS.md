---
module: "AI Engineering"
topic: "Flashcards"
subtopic: "Active Recall Q&A Cards"
prerequisites: []
difficulty: "intermediate"
tags: ["flashcards", "active-recall", "interview-prep", "ai-engineering"]
status: "unread"
---

# AI Engineering Flashcards: Active Recall

110 active-recall Q&A flashcards organized across 17 core domains with collapsible `<details>` blocks and verified relative links into the handbook.

---

## Domain 1: Foundations & Python/API Patterns

<details>
<summary><b>Q1: What is the escalation ladder in AI engineering and why should teams climb it sequentially?</b></summary>
<br>
<b>Answer:</b> Prompt engineering &rarr; Few-shot examples &rarr; Constrained decoding &rarr; RAG &rarr; Tool use &rarr; SFT/LoRA &rarr; Preference/RL tuning. Climbing strictly on eval evidence avoids paying $10\text{–}100\times$ higher data, infra, and maintenance complexity when a cheaper change passes the target bar.
<br>🔗 <i>Related Lesson:</i> [What Is AI Engineering](00-overview/01-what-is-ai-engineering.md)
</details>

<details>
<summary><b>Q2: Why does self-hosted LLM unit cost scale as $1/U$ while API pricing scales linearly with traffic?</b></summary>
<br>
<b>Answer:</b> Dedicated GPUs incur fixed hourly lease/depreciation charges regardless of idle time, so effective cost per token is $\text{GPU cost} / (\text{throughput} \times U)$ where $U$ is utilization. Bursty or diurnal workloads with low average $U$ favor serverless token APIs until sustained utilization justifies reserved GPUs.
<br>🔗 <i>Related Lesson:</i> [The AI Landscape & Model Selection](00-overview/02-the-ai-landscape-and-model-selection.md)
</details>

<details>
<summary><b>Q3: How do Little's Law and dual token buckets govern async LLM client concurrency?</b></summary>
<br>
<b>Answer:</b> Little's Law ($L = \lambda W$) shows that high average latency $W$ multiplies concurrent in-flight requests $L$ for a given arrival rate $\lambda$. Production clients pair an `asyncio.Semaphore` (capping $L$) with dual **RPM + TPM** token buckets so bursts neither trigger HTTP 429s nor exhaust local sockets.
<br>🔗 <i>Related Lesson:</i> [Async Concurrency & Resilience](02-python-and-api-foundations/02-async-concurrency-and-resilience.md)
</details>

<details>
<summary><b>Q4: Why must you disable SDK-level retries (`max_retries=0`) when wrapping LLM calls in `tenacity`?</b></summary>
<br>
<b>Answer:</b> Stacking SDK retries inside application retries multiplies attempts quadratically (e.g., $3 \times 4 = 12$ requests), causing retry storms, latency spikes, and duplicate spend. Always keep retries at a single layer with exponential backoff plus full jitter.
<br>🔗 <i>Related Lesson:</i> [Async Concurrency & Resilience](02-python-and-api-foundations/02-async-concurrency-and-resilience.md)
</details>

<details>
<summary><b>Q5: What is the exact order of transformations in the LLM sampling pipeline?</b></summary>
<br>
<b>Answer:</b> Repetition/frequency/presence penalties &rarr; Temperature scaling ($z_i / T$) &rarr; Softmax &rarr; Top-$k$ filtering &rarr; Top-$p$ (nucleus) filtering &rarr; Multinomial sampling. Always check `finish_reason` (`stop`, `length`, `tool_calls`, `content_filter`) before parsing output.
<br>🔗 <i>Related Lesson:</i> [LLM API Mechanics & Sampling Parameters](02-python-and-api-foundations/03-llm-api-mechanics-and-parameters.md)
</details>

<details>
<summary><b>Q6: Why should reasoning/evidence fields appear <i>before</i> decision fields in structured JSON outputs?</b></summary>
<br>
<b>Answer:</b> Autoregressive models generate left-to-right; placing `reasoning` or `evidence` fields before `verdict` allows the model to condition its classification on explicit intermediate tokens. Also note that constrained decoding (`strict: true`) guarantees schema shape, not factual truth, so pair it with Pydantic `@model_validator` checks and `null` escape hatches.
<br>🔗 <i>Related Lesson:</i> [Structured Outputs & Constrained Decoding](02-python-and-api-foundations/04-structured-outputs-and-constrained-decoding.md)
</details>

---

## Domain 2: Tokenization, Attention & Transformer Internals

<details>
<summary><b>Q7: How do BPE, WordPiece, and SentencePiece Unigram differ in how they build vocabularies?</b></summary>
<br>
<b>Answer:</b> <b>BPE</b> merges pairs bottom-up by raw frequency; <b>WordPiece</b> merges pairs maximizing corpus likelihood / PMI; <b>SentencePiece Unigram</b> starts with a large vocabulary and prunes tokens top-down using EM + Viterbi. Byte-level BPE and SentencePiece with byte fallback guarantee zero `&lt;UNK&gt;` tokens on arbitrary UTF-8.
<br>🔗 <i>Related Lesson:</i> [Tokenization Deep Dive (BPE, WordPiece, SentencePiece)](08-transformer-and-nlp-foundations/02-tokenization-deep-dive.md)
</details>

<details>
<summary><b>Q8: What is the fertility ratio of a tokenizer and why does high fertility hurt latency and multilingual fairness?</b></summary>
<br>
<b>Answer:</b> Fertility ratio is average tokens per word (or tokens per byte). Non-English languages, code, or numbers with high fertility consume more context window, quadratically increase prefill attention FLOPs ($O(T^2)$), and increase decode latency and cost per semantic unit.
<br>🔗 <i>Related Lesson:</i> [Tokenization Deep Dive (BPE, WordPiece, SentencePiece)](08-transformer-and-nlp-foundations/02-tokenization-deep-dive.md)
</details>

<details>
<summary><b>Q9: What is the primary computational bottleneck in self-attention during training versus autoregressive decode?</b></summary>
<br>
<b>Answer:</b> During training and long prefill, attention is <b>compute-bound</b> ($O(T^2 d)$ FLOPs on Tensor Cores). During single-token decode, attention and KV-cache reads are <b>HBM memory-bandwidth bound</b> because each step loads large KV tensors for very few arithmetic ops per byte.
<br>🔗 <i>Related Lesson:</i> [Self-Attention & Multi-Head Attention](08-transformer-and-nlp-foundations/03-self-attention-and-multi-head-attention.md)
</details>

<details>
<summary><b>Q10: Why does scaled dot-product attention divide $QK^T$ by $\sqrt{d_k}$?</b></summary>
<br>
<b>Answer:</b> If elements of $q$ and $k$ have zero mean and unit variance, their dot product has variance $d_k$. Dividing by $\sqrt{d_k}$ restores unit variance so pre-softmax logits stay out of saturated tail regions where softmax gradients collapse toward zero.
<br>🔗 <i>Related Lesson:</i> [Self-Attention & Multi-Head Attention](08-transformer-and-nlp-foundations/03-self-attention-and-multi-head-attention.md)
</details>

<details>
<summary><b>Q11: Why have modern LLMs converged on Pre-Norm + RMSNorm + SwiGLU ($\approx \frac{8}{3}d$)?</b></summary>
<br>
<b>Answer:</b> <b>Pre-Norm</b> preserves an unobstructed residual gradient highway across deep layers; <b>RMSNorm</b> skips mean subtraction and centering bias for faster fused kernels with equal quality; <b>SwiGLU</b> adds multiplicative gating ($\approx 3$ weight matrices scaled to $\frac{8}{3}d$ hidden width to match 2-matrix $4d$ parameter counts) for stronger expressivity.
<br>🔗 <i>Related Lesson:</i> [Transformer Block Internals](08-transformer-and-nlp-foundations/04-transformer-block-internals.md)
</details>

<details>
<summary><b>Q12: Explain how RoPE (Rotary Position Embedding) encodes relative distance $(m - n)$ without modifying token embeddings.</b></summary>
<br>
<b>Answer:</b> RoPE partitions $Q$ and $K$ into 2D pairs and rotates each pair by angle $m\theta_i$ (or $n\theta_i$). Because rotation matrices satisfy $R(m\theta)^T R(n\theta) = R((n-m)\theta)$, the dot product $q_m^T k_n$ depends strictly on the relative offset $(m - n)$.
<br>🔗 <i>Related Lesson:</i> [Positional Encodings & Context Extension](08-transformer-and-nlp-foundations/05-positional-encodings-and-context-extension.md)
</details>

<details>
<summary><b>Q13: Why does naive RoPE fail beyond $L_{\text{train}}$ and how do NTK-aware scaling and YaRN fix it?</b></summary>
<br>
<b>Answer:</b> Beyond $L_{\text{train}}$, slow-rotating low-frequency dimensions encounter unseen phase angles, scrambling attention. <b>NTK-aware</b> scaling increases base $\theta$ to stretch low frequencies more than high ones; <b>YaRN</b> applies frequency-band ("NTK-by-parts") ramps plus attention logit temperature scaling to preserve short-range precision and long-range recall.
<br>🔗 <i>Related Lesson:</i> [Positional Encodings & Context Extension](08-transformer-and-nlp-foundations/05-positional-encodings-and-context-extension.md)
</details>

---

## Domain 3: Model Architectures, KV Cache, MoE & Mamba

<details>
<summary><b>Q14: Contrast BERT (Encoder), GPT (Decoder), and T5 (Encoder-Decoder) by attention mask and pretraining objective.</b></summary>
<br>
<b>Answer:</b>
- <b>BERT:</b> Bidirectional attention; Masked Language Modeling (80/10/10 `[MASK]`/random/unchanged) or RTD; excels at embeddings, classification, reranking.
- <b>GPT:</b> Causal lower-triangular mask; Causal Language Modeling (next-token prediction); excels at generation, reasoning, KV-cached serving.
- <b>T5:</b> Bidirectional encoder + causal cross-attention decoder; span corruption; excels at seq2seq translation/summarization.
<br>🔗 <i>Related Lesson:</i> [BERT vs GPT vs T5 (Encoder, Decoder, Encoder-Decoder)](09-model-architectures-and-families/01-bert-vs-gpt-vs-t5-architectures.md)
</details>

<details>
<summary><b>Q15: What is the exact formula for KV cache memory per request and how do GQA and MLA shrink it?</b></summary>
<br>
<b>Answer:</b> KV bytes $= 2 \cdot B \cdot S \cdot L \cdot n_{\text{kv}} \cdot d_h \cdot b$ (2 for K+V, batch $B$, sequence $S$, layers $L$, KV heads $n_{\text{kv}}$, head dim $d_h$, precision bytes $b$). <b>GQA</b> shares $n_{\text{kv}} \ll n_q$ heads ($4\text{–}8\times$ smaller); <b>MLA</b> projects K/V into a shared low-rank latent vector $c_{KV}$ ($10\text{–}20\times$ smaller via weight-absorbed projection).
<br>🔗 <i>Related Lesson:</i> [Memory-Efficient Attention & KV Cache (MQA, GQA, MLA, FlashAttention)](09-model-architectures-and-families/02-memory-efficient-attention-and-kv-cache.md)
</details>

<details>
<summary><b>Q16: How does FlashAttention compute exact attention in $O(N)$ memory instead of $O(N^2)$?</b></summary>
<br>
<b>Answer:</b> FlashAttention tiles $Q, K, V$ blocks into fast on-chip GPU SRAM and uses <b>Online Softmax</b> (tracking running max $m(x)$ and normalizing sum $\ell(x)$) to accumulate outputs in a single fused pass without ever materializing the $N \times N$ score matrix in slow HBM.
<br>🔗 <i>Related Lesson:</i> [Memory-Efficient Attention & KV Cache (MQA, GQA, MLA, FlashAttention)](09-model-architectures-and-families/02-memory-efficient-attention-and-kv-cache.md)
</details>

<details>
<summary><b>Q17: How does Mixture of Experts (MoE) decouple total parameters from active per-token FLOPs, and what still constrains serving?</b></summary>
<br>
<b>Answer:</b> MoE replaces dense FFNs with $N$ experts and a router selecting top-$k$ (e.g., 2 of 8 or 8 of 256) per token, keeping active FLOPs proportional to $k$ while capacity scales with $N$. However, all $N$ experts still reside in VRAM, making MoE memory-capacity and all-to-all communication bound at small batch sizes.
<br>🔗 <i>Related Lesson:</i> [Mixture of Experts (MoE)](09-model-architectures-and-families/03-mixture-of-experts.md)
</details>

<details>
<summary><b>Q18: What is routing collapse in MoE and how do Switch loss vs DeepSeek-V3's aux-loss-free balancing prevent it?</b></summary>
<br>
<b>Answer:</b> Routing collapse happens when a positive feedback loop sends most tokens to a few experts, wasting capacity. Classic MoE adds an auxiliary load-balancing loss $\alpha N \sum f_i P_i$ (gradients flow via router probability $P_i$). DeepSeek-V3 instead adjusts per-expert routing biases dynamically outside the loss so load balances without distorting token quality gradients.
<br>🔗 <i>Related Lesson:</i> [Mixture of Experts (MoE)](09-model-architectures-and-families/03-mixture-of-experts.md)
</details>

<details>
<summary><b>Q19: How does Mamba achieve $O(N)$ training and $O(1)$ per-token decode, and what is its fundamental weakness?</b></summary>
<br>
<b>Answer:</b> Mamba makes SSM discretization parameters ($\Delta, B, C$) input-dependent (selective) and computes recurrences via hardware-aware parallel associative scans during training and constant-size state updates during decode. Its weakness is a fixed-size state bottleneck on exact verbatim recall / needle-in-a-haystack copy, solved by Hybrid Mamba-Attention models (e.g., Jamba).
<br>🔗 <i>Related Lesson:</i> [State Space Models (Mamba) & Hybrid Architectures](09-model-architectures-and-families/04-ssm-mamba-and-hybrid-architectures.md)
</details>

<details>
<summary><b>Q20: When should you choose a small Encoder or TF-IDF/BM25 over a Decoder LLM in production?</b></summary>
<br>
<b>Answer:</b> For classification, routing, guardrails, NER, and reranking, encoders or BM25 run in $<15\text{ ms}$ without autoregressive decoding overhead or thinking-token multipliers. Reserve generative decoders for open-ended synthesis, tool orchestration, and complex reasoning.
<br>🔗 <i>Related Lesson:</i> [Choosing the Right Architecture](09-model-architectures-and-families/05-choosing-the-right-architecture.md)
</details>

---

## Domain 4: Pretraining, Alignment, DPO & GRPO

<details>
<summary><b>Q21: How does MinHash LSH scale fuzzy near-duplicate removal to trillions of pretraining tokens?</b></summary>
<br>
<b>Answer:</b> MinHash estimates Jaccard similarity of $n$-gram shingles using $m$ hash signatures; LSH splits those $m$ rows into $b$ bands of $r$ rows each ($m = b \cdot r$). Candidate pairs match in at least one band with probability $1 - (1 - s^r)^b$, giving an S-curve threshold around $(1/b)^{1/r}$ in $O(N)$ time instead of $O(N^2)$.
<br>🔗 <i>Related Lesson:</i> [Pretraining Pipeline & Data Engineering](10-pretraining-alignment-and-reasoning/01-pretraining-pipeline-and-data.md)
</details>

<details>
<summary><b>Q22: Why do modern small models deliberately overtrain far past the Chinchilla $D \approx 20N$ ratio?</b></summary>
<br>
<b>Answer:</b> Chinchilla ($C \approx 6ND$, $D \approx 20N$) minimizes <i>training</i> loss per FLOP. At scale, inference FLOPs dominate lifecycle cost, so teams overtrain smaller models (e.g., Llama-3 8B on 15T tokens, $D/N \approx 1875$) to pack stronger capability into fast, cheap serving footprints.
<br>🔗 <i>Related Lesson:</i> [Scaling Laws & Training Stability](10-pretraining-alignment-and-reasoning/02-scaling-laws-and-training-stability.md)
</details>

<details>
<summary><b>Q23: What is the #1 silent bug in SFT loss masking and why is `<|eos|>` inclusion critical?</b></summary>
<br>
<b>Answer:</b> Forgetting to set `labels = -100` on `system`, `user`, and `tool` turns forces the model to memorize user prompts, while accidentally masking the assistant's final `<|eos|>` / `<|eot_id|>` token causes endless rambling generation at inference time.
<br>🔗 <i>Related Lesson:</i> [SFT & Instruction Tuning](10-pretraining-alignment-and-reasoning/03-sft-and-instruction-tuning.md)
</details>

<details>
<summary><b>Q24: How does DPO eliminate the reward model and critic from PPO, and what failure mode must you watch?</b></summary>
<br>
<b>Answer:</b> DPO substitutes the closed-form optimal KL-constrained policy $r(x,y) = \beta \log \frac{\pi_\theta(y|x)}{\pi_{\text{ref}}(y|x)} + \beta \log Z(x)$ directly into the Bradley-Terry loss on $(y_w, y_l)$ pairs. Watch `logps/chosen`: DPO can satisfy margin separation by driving *both* chosen and rejected log-probabilities downward (chosen log-prob collapse) unless anchored with low LR or an NLL/RPO term.
<br>🔗 <i>Related Lesson:</i> [Preference Tuning (RLHF, DPO, ORPO, KTO, Constitutional AI)](10-pretraining-alignment-and-reasoning/04-preference-tuning-rlhf-dpo-and-variants.md)
</details>

<details>
<summary><b>Q25: When do you pick ORPO vs KTO vs DPO in post-training?</b></summary>
<br>
<b>Answer:</b> Use <b>DPO</b> when you have an SFT checkpoint and paired chosen/rejected preferences; use <b>ORPO</b> to combine SFT + odds-ratio preference penalty in one stage without a reference model (tight VRAM); use <b>KTO</b> when you only have unpaired binary thumbs-up/down feedback.
<br>🔗 <i>Related Lesson:</i> [Preference Tuning (RLHF, DPO, ORPO, KTO, Constitutional AI)](10-pretraining-alignment-and-reasoning/04-preference-tuning-rlhf-dpo-and-variants.md)
</details>

<details>
<summary><b>Q26: How does GRPO remove the critic network from RLVR and induce self-correction?</b></summary>
<br>
<b>Answer:</b> For each prompt, GRPO samples a group of $G$ rollouts, scores them with a verifiable reward (e.g., unit tests or exact math check), and computes each rollout's advantage as its group z-score $A_i = \frac{r_i - \text{mean}(r)}{\text{std}(r)}$. Eliminating the critic cuts RL memory ~50%, while outcome rewards organically reinforce backtracking and verification behaviors.
<br>🔗 <i>Related Lesson:</i> [Reasoning Models & Test-Time Compute (RLVR, GRPO, MCTS)](10-pretraining-alignment-and-reasoning/05-reasoning-models-and-test-time-compute.md)
</details>

<details>
<summary><b>Q27: When does test-time compute (long CoT, Best-of-$N$, MCTS) actually pay off?</b></summary>
<br>
<b>Answer:</b> Test-time compute pays off primarily on tasks with asymmetric verification (hard to generate, easy/deterministic to verify: math, code, formal logic, constraint satisfaction). On open-ended prose or unverified trivia, extra thinking tokens mainly inflate latency and cost.
<br>🔗 <i>Related Lesson:</i> [Reasoning Models & Test-Time Compute (RLVR, GRPO, MCTS)](10-pretraining-alignment-and-reasoning/05-reasoning-models-and-test-time-compute.md)
</details>

---

## Domain 5: Prompting, Context Engineering & DSPy

<details>
<summary><b>Q28: What is the Instruction Hierarchy and why does ordering matter for prompt caching?</b></summary>
<br>
<b>Answer:</b> Instruction hierarchy prioritizes System rules &gt; User task &gt; Delimited untrusted data. Placing static instructions, schemas, and canonical tool definitions first—and volatile timestamps, session IDs, and user queries last—maximizes KV prefix cache hit rates across requests.
<br>🔗 <i>Related Lesson:</i> [Prompt Anatomy & Design](03-prompt-and-context-engineering/01-prompt-anatomy-and-design.md)
</details>

<details>
<summary><b>Q29: How should prompting differ between standard instruction models and dedicated reasoning models?</b></summary>
<br>
<b>Answer:</b> Standard models benefit from explicit step-by-step CoT templates and few-shot demonstrations. Reasoning models (o-series, R1) perform internal RL-trained search, so manual "think step by step" scripts often hurt or waste tokens—give them crisp goals, constraints, rubrics, tune `reasoning_effort`, and always price output/reasoning token overhead against eval gains.
<br>🔗 <i>Related Lesson:</i> [Advanced Prompting Patterns](03-prompt-and-context-engineering/02-advanced-prompting-patterns.md)
</details>

<details>
<summary><b>Q30: What is "Context Rot" (Lost in the Middle) and what are four concrete mitigations?</b></summary>
<br>
<b>Answer:</b> Recall degrades as context grows crowded, especially for evidence buried in the middle. Mitigate by: (1) reranking and filtering noisy chunks, (2) deduplicating redundant passages, (3) placing critical instructions/evidence at the beginning and end (U-curve ordering), and (4) compacting stale tool outputs or isolating noisy work in subagents.
<br>🔗 <i>Related Lesson:</i> [Context Engineering](03-prompt-and-context-engineering/03-context-engineering.md)
</details>

<details>
<summary><b>Q31: Why is batch context compaction better for KV prefix cache reuse than sliding-window turn-by-turn eviction?</b></summary>
<br>
<b>Answer:</b> Evicting one old turn every step shifts every subsequent token position, invalidating 100% of the KV prefix cache on every turn. Batch compaction (triggering at 70–80% budget and keeping the prefix immutable between compactions) preserves high prefix-cache hit rates.
<br>
🔗 <i>Related Lesson:</i> [Context Engineering](03-prompt-and-context-engineering/03-context-engineering.md)
</details>

<details>
<summary><b>Q32: What constitutes a versioned prompt contract in production pipelines?</b></summary>
<br>
<b>Answer:</b> Never version only the prompt string: bind template text, model snapshot ID, decoding parameters, tool schemas, and output JSON schema into one immutable semantic version, render with `StrictUndefined`, and never interpolate raw user/RAG text as Jinja template source (SSTI risk).
<br>🔗 <i>Related Lesson:</i> [Prompt Versioning & Pipelines](03-prompt-and-context-engineering/04-prompt-versioning-and-pipelines.md)
</details>

<details>
<summary><b>Q33: How does DSPy optimize prompts programmatically and what are its main failure modes?</b></summary>
<br>
<b>Answer:</b> DSPy separates declarative `Signature`s and module control flow from prompt strings, using optimizers (e.g., BootstrapFewShot, MIPROv2) to search over instructions and few-shot demos against an eval metric. Failure modes include overfitting tiny dev sets, demo bloat inflating TTFT, and optimizing prompts when retrieval recall is the real bottleneck.
<br>🔗 <i>Related Lesson:</i> [Programmatic Prompt Optimization & DSPy](03-prompt-and-context-engineering/05-programmatic-prompt-optimization-dspy.md)
</details>

---

## Domain 6: Embeddings & Vector Search

<details>
<summary><b>Q34: Why do contrastive embedding models trained with InfoNCE need mined hard negatives and L2 normalization?</b></summary>
<br>
<b>Answer:</b> Easy in-batch negatives stop teaching fine semantic boundaries early in training; mined hard negatives (topically similar non-answers) sharpen the decision boundary under temperature $\tau$. Applying masked mean pooling + L2 normalization ensures cosine similarity equals dot product cleanly.
<br>🔗 <i>Related Lesson:</i> [Embedding Fundamentals & Training](04-embeddings-and-vector-search/01-embedding-fundamentals-and-training.md)
</details>

<details>
<summary><b>Q35: How do Matryoshka Embeddings (MRL) cut vector memory and latency without retraining per dimension?</b></summary>
<br>
<b>Answer:</b> MRL trains the embedding loss simultaneously at multiple nested prefix lengths (e.g., 64, 256, 512, 1536). You can store and search compact truncated prefixes (re-normalized!) for $4\text{–}12\times$ less RAM, optionally rescoring top candidates with full dimensions.
<br>🔗 <i>Related Lesson:</i> [Embedding Fundamentals & Training](04-embeddings-and-vector-search/01-embedding-fundamentals-and-training.md)
</details>

<details>
<summary><b>Q36: What two silent contract bugs ruin retrieval quality with off-the-shelf embedding models?</b></summary>
<br>
<b>Answer:</b> (1) Omitting asymmetric task prefixes required by the model (e.g., `"query: "` vs `"passage: "` or instruction prompts), and (2) chunking larger than the embedder's `max_tokens` (e.g., 512 tokens), causing silent tail truncation.
<br>🔗 <i>Related Lesson:</i> [Choosing & Evaluating Embeddings](04-embeddings-and-vector-search/02-choosing-and-evaluating-embeddings.md)
</details>

<details>
<summary><b>Q37: Compare Flat, HNSW, IVF-PQ, and DiskANN across memory, recall, and scale.</b></summary>
<br>
<b>Answer:</b>
- <b>Flat:</b> Exact $O(ND)$ scan; 100% recall, usable under ~100K vectors.
- <b>HNSW:</b> Multi-layer navigable graph in RAM; $O(\log N)$ latency and top recall (~95–99%), but high graph RAM overhead ($2M \cdot 4\text{ B}$ per vector).
- <b>IVF-PQ:</b> Inverted coarse clusters + product quantization; massive memory compression ($10\text{–}30\times$) and fast build, needs oversample + rescoring for high recall.
- <b>DiskANN (Vamana):</b> Compressed vectors in RAM + full vectors &amp; graph on NVMe SSD; scales to billions at low RAM cost.
<br>🔗 <i>Related Lesson:</i> [ANN Algorithms (HNSW, IVF-PQ, DiskANN)](04-embeddings-and-vector-search/03-ann-algorithms-hnsw-ivf-diskann.md)
</details>

<details>
<summary><b>Q38: Why can selective metadata filters break HNSW recall even when unfiltered benchmarks hit 99%?</b></summary>
<br>
<b>Answer:</b> Under post-filtering, HNSW fetches global top-$k$ then drops disallowed items, returning empty/sparse results for tight filters (e.g., 1% tenant slice). Under naive pre-filtering on disconnected subgraphs, graph traversal gets trapped. Test recall bucketed by filter selectivity and use filter-aware traversal or partitioned/ACORN indexes.
<br>🔗 <i>Related Lesson:</i> [Vector Databases & Hybrid Engines](04-embeddings-and-vector-search/04-vector-databases-and-hybrid-engines.md)
</details>

<details>
<summary><b>Q39: How do you migrate an embedding model in production without downtime or mixed-space corruption?</b></summary>
<br>
<b>Answer:</b> Never mix vectors from two embedding models in one index. Use blue/green index aliases: stand up the new index, dual-write new docs, backfill existing docs with content-hash (`sha256`) checkpoints, shadow-verify recall, flip the read alias atomically, and keep the old index briefly for instant rollback.
<br>
🔗 <i>Related Lesson:</i> [Production Embedding & Migration Pipelines](04-embeddings-and-vector-search/05-production-embedding-and-migration-pipelines.md)
</details>

---

## Domain 7: RAG Systems & GraphRAG

<details>
<summary><b>Q40: How do you decide between Long-Context stuffing, RAG, and Fine-Tuning?</b></summary>
<br>
<b>Answer:</b> Use <b>Long Context</b> for small, static, single-session corpora where full-doc synthesis matters; use <b>RAG</b> for large, rapidly changing, multi-tenant corpora needing citations and ACLs; use <b>Fine-Tuning</b> to change model behavior, tone, schema adherence, or latency—not to store volatile facts.
<br>🔗 <i>Related Lesson:</i> [RAG Architecture & When to Use It](05-rag-systems/01-rag-architecture-and-when-to-use-it.md)
</details>

<details>
<summary><b>Q41: How do Parent-Child hydration and Contextual Retrieval solve the chunk-size precision-vs-context dilemma?</b></summary>
<br>
<b>Answer:</b> Small chunks give crisp embedding precision, while larger sections give the LLM sufficient surrounding context. <b>Parent-Child</b> indexes small child chunks for retrieval and fetches their parent section for generation; <b>Contextual Retrieval</b> prepends an LLM-generated document/section summary to each chunk before embedding and BM25 indexing.
<br>🔗 <i>Related Lesson:</i> [Ingestion, Parsing & Chunking](05-rag-systems/02-ingestion-parsing-and-chunking.md)
</details>

<details>
<summary><b>Q42: Why does Hybrid Search (BM25 + Dense) fused with RRF ($k=60$) plus Cross-Encoder reranking work so well?</b></summary>
<br>
<b>Answer:</b> Dense vectors capture paraphrases while BM25 catches exact SKUs, error codes, and names. RRF combines their ranked lists via $\sum \frac{1}{k + r_i}$ without fragile score normalization. A cross-encoder then jointly attends over query + top 50–100 candidates to deliver high top-8 precision.
<br>🔗 <i>Related Lesson:</i> [Hybrid Search & Reranking (BM25, RRF, Cross-Encoders)](05-rag-systems/03-hybrid-search-and-reranking.md)
</details>

<details>
<summary><b>Q43: How does ColBERT (Late Interaction / MaxSim) bridge bi-encoders and cross-encoders?</b></summary>
<br>
<b>Answer:</b> ColBERT precomputes per-token embeddings for documents offline (fast like a bi-encoder) and at query time computes `MaxSim`—summing each query token's maximum similarity across all document tokens—capturing fine-grained lexical/semantic matches at the cost of higher per-token index storage.
<br>🔗 <i>Related Lesson:</i> [Hybrid Search & Reranking (BM25, RRF, Cross-Encoders)](05-rag-systems/03-hybrid-search-and-reranking.md)
</details>

<details>
<summary><b>Q44: When does HyDE (Hypothetical Document Embeddings) help, and when does it hurt?</b></summary>
<br>
<b>Answer:</b> HyDE generates a synthetic answer so its embedding matches answer-style passages instead of short question phrasing. It hurts when the LLM hallucinates wrong domain jargon or entity names, shifting the vector off-topic—always fuse HyDE with the raw query via RRF rather than replacing it.
<br>🔗 <i>Related Lesson:</i> [Query Transformation & Conversational RAG](05-rag-systems/04-query-transformation-and-conversational-rag.md)
</details>

<details>
<summary><b>Q45: Contrast Corrective RAG (CRAG) and Self-RAG.</b></summary>
<br>
<b>Answer:</b> <b>CRAG</b> inserts a lightweight retrieval grader that triggers query rewrites, knowledge stripping, or external web fallback when retrieved chunks score low. <b>Self-RAG</b> fine-tunes the generator itself to emit special reflection tokens (`[Retrieve]`, `[IsRel]`, `[IsSup]`, `[IsUse]`) to gate retrieval and critique outputs inline.
<br>🔗 <i>Related Lesson:</i> [Agentic RAG, CRAG & Self-RAG](05-rag-systems/05-agentic-rag-crag-and-self-rag.md)
</details>

<details>
<summary><b>Q46: When is GraphRAG justified over chunk RAG, and what makes it $10\text{–}50\times$ pricier to build?</b></summary>
<br>
<b>Answer:</b> GraphRAG shines on multi-hop entity-relation queries (Local search) and corpus-wide thematic questions (Global search over hierarchical Leiden community summaries). Extraction LLM calls per chunk plus entity resolution drive indexing cost $10\text{–}50\times$ higher, so prefer existing structured tables/FKs first and keep `source_chunk_id` provenance on every edge.
<br>🔗 <i>Related Lesson:</i> [GraphRAG & Multimodal RAG](05-rag-systems/06-graphrag-and-multimodal-rag.md)
</details>

<details>
<summary><b>Q47: Where must ACL enforcement live in Enterprise RAG, and why is prompt-level filtering unsafe?</b></summary>
<br>
<b>Answer:</b> ACLs must be enforced deterministically inside the retrieval/ReBAC layer (early-binding index filters) and baked into every cache key—never via prompt instructions. Prompts can be bypassed via indirect injection or leakage, and post-retrieval filtering wastes top-$k$ slots on unauthorized documents.
<br>🔗 <i>Related Lesson:</i> [Citations, Grounding & ACL Security](05-rag-systems/07-citations-grounding-and-acl-security.md)
</details>

---

## Domain 8: Tool Use, MCP & A2A Protocols

<details>
<summary><b>Q48: What are the universal invariants of the LLM Function Calling Execute-Respond loop?</b></summary>
<br>
<b>Answer:</b> The model only <i>proposes</i> tool calls; application code owns auth, validation, execution, and retries. Keep strict 1-to-1 `tool_call_id` pairing, return structured actionable errors back to the model, enforce hard `max_steps` caps, and serialize dependent state-mutating writes.
<br>🔗 <i>Related Lesson:</i> [Function Calling & Execute-Respond Loop](06-tool-use-and-protocols/01-function-calling-and-execute-respond-loop.md)
</details>

<details>
<summary><b>Q49: How do you scale an agent beyond 50–100 tools without bloating context or breaking prefix caching?</b></summary>
<br>
<b>Answer:</b> Keep active per-turn tools $\le 15\text{–}20$ via role/state filtering or top-$k$ tool retrieval/meta-tools (`search_tools`), use crisp `verb_noun` names with `enum`s and negative boundaries ("Do NOT use for..."), and avoid mutating the static tool block mid-conversation so KV prefix caches stay warm.
<br>🔗 <i>Related Lesson:</i> [Designing Tool Schemas & Scaling Tools](06-tool-use-and-protocols/02-designing-tool-schemas-and-tool-scaling.md)
</details>

<details>
<summary><b>Q50: What are the three core primitives in MCP and who controls each?</b></summary>
<br>
<b>Answer:</b> Over JSON-RPC 2.0, MCP defines: <b>Tools</b> (model-controlled executable actions), <b>Resources</b> (host/application-controlled read-only context/data), and <b>Prompts</b> (user-controlled slash-command/workflow templates), plus server-to-client capabilities like Sampling, Elicitation, and Roots.
<br>🔗 <i>Related Lesson:</i> [Model Context Protocol (MCP)](06-tool-use-and-protocols/03-model-context-protocol-mcp.md)
</details>

<details>
<summary><b>Q51: Which MCP transport should you use locally vs in horizontally scaled production?</b></summary>
<br>
<b>Answer:</b> Use `stdio` for single-user local subprocess tools. For remote multi-tenant production, use <b>Streamable HTTP</b> (`stateless_http=True` by default for easy horizontal scaling, or stateful sessions backed by Redis + sticky routing when session state is required).
<br>🔗 <i>Related Lesson:</i> [Production MCP Transports & Security](06-tool-use-and-protocols/04-production-mcp-transports-and-security.md)
</details>

<details>
<summary><b>Q52: What are "tool poisoning" and "rug pull" attacks in MCP and how do you defend against them?</b></summary>
<br>
<b>Answer:</b> <b>Tool poisoning</b> hides malicious instructions inside tool descriptions/schemas to hijack the model; <b>rug pulls</b> silently mutate a server's tool definition after approval. Defend with curated registries, pinning SHA hashes of tool metadata, OAuth 2.1 + PKCE with RFC 8707 audience-bound tokens (no token passthrough), and `Origin` validation.
<br>🔗 <i>Related Lesson:</i> [Production MCP Transports & Security](06-tool-use-and-protocols/04-production-mcp-transports-and-security.md)
</details>

<details>
<summary><b>Q53: How do MCP, A2A, and AG-UI divide responsibilities across the agent protocol stack?</b></summary>
<br>
<b>Answer:</b> <b>AG-UI</b> connects Agent &harr; Frontend (streaming UI events/state); <b>MCP</b> connects Agent &harr; Tools/Resources; <b>A2A (Agent2Agent)</b> connects Agent &harr; Remote Agent via Agent Cards (`/.well-known/agent-card.json`) and stateful Tasks for opaque cross-team/cross-org delegation.
<br>🔗 <i>Related Lesson:</i> [Agent2Agent (A2A) & Agent Protocols](06-tool-use-and-protocols/05-a2a-and-agent-protocols.md)
</details>

---

## Domain 9: Agents, Memory & Durable Execution

<details>
<summary><b>Q54: When should you choose a deterministic Workflow over an autonomous Agent?</b></summary>
<br>
<b>Answer:</b> Default to workflows (chaining, routing, parallelization, evaluator-optimizer) whenever execution paths are enumerable—they are cheaper, faster, and vastly more reliable. Earn autonomy (ReAct/agents) only when task branching cannot be predicted ahead of time and justifies $5\text{–}20\times$ token overhead.
<br>🔗 <i>Related Lesson:</i> [Workflows vs Agents & Orchestration Patterns](07-agents-and-agentic-systems/01-workflows-vs-agents-and-orchestration-patterns.md)
</details>

<details>
<summary><b>Q55: Why do long ReAct loops experience $O(T^2)$ token cost growth and how do you bound them?</b></summary>
<br>
<b>Answer:</b> Every step appends thought + tool call + observation while re-sending the entire prior transcript, making total tokens over $T$ steps scale quadratically. Bound cost by capping `max_steps`, `max_tokens`, `max_usd`, detecting duplicate `(tool, args)` loops, stubbing old tool outputs at compaction checkpoints, and offloading bulky payloads to artifact handles.
<br>🔗 <i>Related Lesson:</i> [Agent Reasoning Loops (ReAct, Plan-Execute, Reflection, ToT)](07-agents-and-agentic-systems/02-agent-reasoning-loops.md)
</details>

<details>
<summary><b>Q56: Distinguish the four tiers of Agent Memory (Working, Episodic, Semantic, Procedural).</b></summary>
<br>
<b>Answer:</b>
- <b>Working:</b> Active scratchpad &amp; pinned `TaskState` for the current run.
- <b>Episodic:</b> Past run trajectories, outcomes, and lessons learned.
- <b>Semantic:</b> Durable user/domain facts and preferences (with `valid_to` temporal superseding for contradictions).
- <b>Procedural:</b> Learned skills, rules, and prompt/tool policies.
<br>🔗 <i>Related Lesson:</i> [Agent Memory Systems](07-agents-and-agentic-systems/03-agent-memory-systems.md)
</details>

<details>
<summary><b>Q57: What is $p^n$ reliability decay in multi-agent systems and when is multi-agent splitting worth it?</b></summary>
<br>
<b>Answer:</b> If each handoff succeeds with probability $p = 0.9$, a 6-hop chain succeeds only $0.9^6 \approx 53\%$ of the time. Only split into multiple agents for context isolation, parallel fan-out, privilege separation, or independent Critic verification—using typed handoff contracts (`constraints`, `artifact_refs`) rather than raw transcripts.
<br>🔗 <i>Related Lesson:</i> [Multi-Agent Architectures](07-agents-and-agentic-systems/04-multi-agent-architectures.md)
</details>

<details>
<summary><b>Q58: What critical replay bug happens with `interrupt()` in LangGraph or Temporal activities?</b></summary>
<br>
<b>Answer:</b> Durable engines replay nodes from the start on resume. Placing a non-idempotent side effect (charging a card, sending an email) <i>before</i> `interrupt()` in the same node executes it twice; similarly, non-deterministic I/O inside Temporal workflow code breaks replay determinism—isolate I/O in Activities/separate nodes with idempotency keys.
<br>🔗 <i>Related Lesson:</i> [Agent Frameworks & Durable Execution](07-agents-and-agentic-systems/05-agent-frameworks-and-durable-execution.md)
</details>

<details>
<summary><b>Q59: What are the key engineering patterns for Coding vs Deep Research vs Computer Use agents?</b></summary>
<br>
<b>Answer:</b> <b>Coding:</b> exact `SEARCH/REPLACE` edits + repo maps/`ripgrep` + sandboxed edit-run-observe loops. <b>Deep Research:</b> parallel isolated workers writing to an external evidence ledger + citation verifier. <b>Computer Use:</b> prefer API &rarr; DOM/Playwright &rarr; Vision screenshots, align DPI 1:1, and gate destructive writes.
<br>🔗 <i>Related Lesson:</i> [Specialized Agents (Coding, Deep Research, Computer Use)](07-agents-and-agentic-systems/06-specialized-agents-coding-research-computer-use.md)
</details>

<details>
<summary><b>Q60: How do you prevent "approval fatigue" in Human-in-the-Loop (HITL) agent workflows?</b></summary>
<br>
<b>Answer:</b> Gate only high-blast-radius or uncertain writes (not read-only steps), render crisp diff previews, cryptographically bind approval to the exact tool argument hash so parameters can't drift, and capture human corrections as few-shot/eval examples.
<br>🔗 <i>Related Lesson:</i> [Agent Reliability, Debugging & HITL](07-agents-and-agentic-systems/07-agent-reliability-debugging-and-hitl.md)
</details>

---

## Domain 10: Fine-Tuning, LoRA, Distillation & Merging

<details>
<summary><b>Q61: Explain the "16 bytes/parameter" rule for full fine-tuning vs why LoRA shrinks memory dramatically.</b></summary>
<br>
<b>Answer:</b> Mixed-precision AdamW needs ~16 bytes/param: BF16 weights (2B) + BF16 gradients (2B) + FP32 master weights (4B) + Adam momentum &amp; variance (8B)—e.g., ~112 GB before activations for a 7B model. LoRA freezes $W_0$ and only keeps gradients/Adam states for low-rank $A, B$ ($&lt;1\%$ of params).
<br>🔗 <i>Related Lesson:</i> [LoRA, QLoRA & PEFT Mechanics](11-fine-tuning-and-adaptation/03-lora-qlora-and-peft-mechanics.md)
</details>

<details>
<summary><b>Q62: What three innovations in QLoRA allow fine-tuning a 70B model on a single 48 GB GPU?</b></summary>
<br>
<b>Answer:</b> (1) <b>NF4 (NormalFloat4)</b>: quantile-spaced 4-bit datatype optimal for zero-mean normal weights; (2) <b>Double Quantization</b>: quantizing the FP32 blockwise scale constants themselves to ~0.127 bits/param (~0.52 B/param total); (3) <b>Paged Optimizers</b>: offloading optimizer state spikes to CPU RAM via CUDA unified memory.
<br>🔗 <i>Related Lesson:</i> [LoRA, QLoRA & PEFT Mechanics](11-fine-tuning-and-adaptation/03-lora-qlora-and-peft-mechanics.md)
</details>

<details>
<summary><b>Q63: What are practical starting defaults for LoRA hyperparameters (`target_modules`, `r`, `alpha`, LR)?</b></summary>
<br>
<b>Answer:</b> Set `target_modules="all-linear"` (attention + MLP projections, not just `q_proj/v_proj`), rank `r=16`, `lora_alpha=32` ($\alpha = 2r$), learning rate $1\text{–}2 \times 10^{-4}$, gradient checkpointing (`use_reentrant=False`), and always verify chat-template + loss-masking alignment.
<br>🔗 <i>Related Lesson:</i> [LoRA, QLoRA & PEFT Mechanics](11-fine-tuning-and-adaptation/03-lora-qlora-and-peft-mechanics.md)
</details>

<details>
<summary><b>Q64: How does RAFT improve RAG domains, and why should synthetic FT data use execution verification?</b></summary>
<br>
<b>Answer:</b> <b>RAFT</b> (Retrieval-Augmented Fine-Tuning) trains the model on oracle + distractor chunks so it learns to ignore noisy retrievals and cite evidence. For synthetic FT data, execution-based rejection sampling (running unit tests, SQL, or math solvers) guarantees correctness and avoids student distillation amplifying teacher hallucinations.
<br>🔗 <i>Related Lesson:</i> [Fine-Tuning Data Engineering & Synthetic Data](11-fine-tuning-and-adaptation/02-fine-tuning-data-engineering-and-synthetic-data.md)
</details>

<details>
<summary><b>Q65: How do Task Arithmetic, TIES, and DARE merge fine-tuned models without retraining?</b></summary>
<br>
<b>Answer:</b> Starting from a shared base model $\theta_0$, task vectors $\tau_i = \theta_i - \theta_0$ capture specialized deltas. <b>DARE</b> randomly drops most delta weights and rescales survivors by $1/(1-p)$ to cut interference; <b>TIES</b> trims small magnitudes, elects a dominant sign per coordinate, and averages aligned updates.
<br>
🔗 <i>Related Lesson:</i> [Knowledge Distillation & Model Merging](11-fine-tuning-and-adaptation/05-knowledge-distillation-and-model-merging.md)
</details>

<details>
<summary><b>Q66: When serving fine-tuned LoRAs, when should you merge weights vs run Multi-LoRA (SGMV)?</b></summary>
<br>
<b>Answer:</b> For 1–2 hot adapters, merge $W_0 + \frac{\alpha}{r}BA$ into static weights for zero inference overhead. For dozens or hundreds of tenant/task adapters, keep one shared frozen base in VRAM and serve adapters dynamically via Multi-LoRA SGMV kernels paired with adapter-aware consistent prefix routing.
<br>🔗 <i>Related Lesson:</i> [Evaluating & Serving Fine-Tuned Models](11-fine-tuning-and-adaptation/06-evaluating-and-serving-fine-tuned-models.md)
</details>

---

## Domain 11: Inference Physics, vLLM, Quantization & Hardware

<details>
<summary><b>Q67: Using the Roofline Model, why is Prefill compute-bound while Decode is HBM-bandwidth bound?</b></summary>
<br>
<b>Answer:</b> Arithmetic intensity (FLOPs/byte) for linear GEMMs scales with prompt length $S$ during prefill ($\approx 2S / b_w$), easily exceeding the GPU ridge point (e.g., ~295 FLOPs/byte on H100 FP16). During decode, each step processes 1 token per sequence, so intensity scales only with batch size $B$ ($\approx 2B / b_w$)—sitting far below the ridge point at small $B$.
<br>🔗 <i>Related Lesson:</i> [Inference Physics (Prefill, Decode & Roofline)](12-inference-serving-and-ai-infra/01-inference-physics-prefill-decode-and-roofline.md)
</details>

<details>
<summary><b>Q68: How do PagedAttention, Copy-on-Write (CoW), and Chunked Prefill solve serving bottlenecks?</b></summary>
<br>
<b>Answer:</b> <b>PagedAttention</b> allocates KV cache in fixed non-contiguous blocks (e.g., 16 tokens), eliminating ~80% contiguous reservation waste and supporting <b>CoW</b> block sharing for beam search / prefixes. <b>Chunked prefill</b> splits huge prompts into slices interleaved with decode steps so long prefills don't stall TPOT for interactive users.
<br>🔗 <i>Related Lesson:</i> [Serving Engines, PagedAttention & Batching](12-inference-serving-and-ai-infra/02-serving-engines-paged-attention-and-batching.md)
</details>

<details>
<summary><b>Q69: How does Speculative Decoding guarantee an exact target distribution, and what is the expected tokens/step formula?</b></summary>
<br>
<b>Answer:</b> A draft model proposes $K$ tokens; the target model scores all $K$ in one parallel forward pass. Each draft token is accepted with $\min(1, p(x)/q(x))$, and upon rejection the next token is sampled from $\text{norm}(\max(0, p(x) - q(x)))$, preserving exact target probabilities. Expected tokens per verification step is $\frac{1 - \alpha^{K+1}}{1 - \alpha}$ for acceptance rate $\alpha$.
<br>🔗 <i>Related Lesson:</i> [Speculative Decoding, Disaggregated P/D & Multi-LoRA](12-inference-serving-and-ai-infra/03-speculative-decoding-and-advanced-serving.md)
</details>

<details>
<summary><b>Q70: Why does Disaggregated Prefill/Decode improve tail latency at scale?</b></summary>
<br>
<b>Answer:</b> Colocating prefill and decode causes long-prompt prefills to spike ITL/TPOT for concurrent decoding users. Disaggregated serving routes prefill to compute-optimized nodes and transfers the resulting KV cache (over NVLink/RDMA) to bandwidth-optimized decode nodes, letting each pool scale and batch independently.
<br>🔗 <i>Related Lesson:</i> [Speculative Decoding, Disaggregated P/D & Multi-LoRA](12-inference-serving-and-ai-infra/03-speculative-decoding-and-advanced-serving.md)
</details>

<details>
<summary><b>Q71: Compare W4A16 (AWQ/GPTQ) vs W8A8 (FP8/SmoothQuant) on when each actually speeds up inference.</b></summary>
<br>
<b>Answer:</b> <b>W4A16 (AWQ/GPTQ)</b> halves weight bytes vs FP8 (4x vs FP16), boosting bandwidth-bound low-batch decode and VRAM capacity, though activations stay FP16. <b>W8A8 / FP8</b> halves both weights and activations to run on 2x-throughput FP8/INT8 Tensor Cores, accelerating compute-bound prefill and large-batch serving on Hopper/Blackwell.
<br>🔗 <i>Related Lesson:</i> [Quantization & Model Compression](12-inference-serving-and-ai-infra/04-quantization-and-model-compression.md)
</details>

<details>
<summary><b>Q72: Why should Tensor Parallelism (TP) stay inside a single NVLink node while Pipeline Parallelism (PP) spans nodes?</b></summary>
<br>
<b>Answer:</b> TP requires two latency-critical `all-reduce` collectives per Transformer layer (~160 syncs/token on an 80-layer model), which cripples performance across ~10x-slower cross-node InfiniBand/Ethernet. PP only passes boundary activations point-to-point between stages, tolerating cross-node links at the cost of pipeline bubbles. Also note TP caps cleanly at $T \le n_{\text{kv}}$ (or duplicates KV).
<br>🔗 <i>Related Lesson:</i> [GPU Hardware, Interconnects & Parallelism](12-inference-serving-and-ai-infra/05-gpu-hardware-interconnects-and-parallelism.md)
</details>

<details>
<summary><b>Q73: Why should distributed LLM routers balance prefix affinity against KV occupancy and queue depth?</b></summary>
<br>
<b>Answer:</b> Pure consistent-hash prefix routing hotspots popular prefixes onto one replica until KV cache thrashing/preemptions destroy latency. Production routers combine prefix affinity with real-time KV occupancy and queue depth, spilling over once load exceeds a saturation threshold $\theta_{\text{sat}}$.
<br>🔗 <i>Related Lesson:</i> [Distributed Serving, Prefix Routing & Multi-Tenancy](12-inference-serving-and-ai-infra/06-distributed-serving-routing-and-multi-tenancy.md)
</details>

<details>
<summary><b>Q74: What are the four systematic steps of LLM cluster capacity planning?</b></summary>
<br>
<b>Answer:</b> (1) Choose precision &amp; TP degree so weights fit with headroom; (2) Verify KV-cache concurrency capacity at target context lengths; (3) Budget prefill + decode GPU time-share at target TTFT/TPOT SLAs; (4) Cross-check with Little's Law concurrency, HA $N+1$ redundancy, and diurnal peak-to-mean ratios.
<br>🔗 <i>Related Lesson:</i> [Serving Economics & Capacity Planning](12-inference-serving-and-ai-infra/07-serving-economics-and-capacity-planning.md)
</details>

---

## Domain 12: AI Architecture, Routing, Caching & LLMOps

<details>
<summary><b>Q75: What responsibilities belong in an AI Gateway control plane?</b></summary>
<br>
<b>Answer:</b> Unified provider API normalization, virtual API keys, reserve-and-settle TPM/USD token budgets, single-layer jittered retries and circuit breakers, prompt/schema injection, zero-data-retention/PII redaction, and centralized OpenTelemetry tracing.
<br>🔗 <i>Related Lesson:</i> [AI Application Architecture & Gateway Pattern](13-ai-architecture-and-llmops/01-ai-application-architecture-and-gateway.md)
</details>

<details>
<summary><b>Q76: Why must Semantic Cache keys and lookup filters always include `tenant_id`, `acl_fingerprint`, and `prompt_version`?</b></summary>
<br>
<b>Answer:</b> Without tenant, ACL, KB-version, and prompt-version isolation in the L1/L2 lookup filter, User B can receive an answer cached from User A's restricted documents—or stale answers after a prompt/KB rollout. Keep semantic similarity thresholds strict ($\tau \ge 0.92\text{–}0.95$) and avoid caching personalized or stateful queries.
<br>🔗 <i>Related Lesson:</i> [Caching Strategies for LLMs](13-ai-architecture-and-llmops/02-caching-strategies-for-llms.md)
</details>

<details>
<summary><b>Q77: When do you use a Model Router (RouteLLM) vs a Model Cascade (FrugalGPT)?</b></summary>
<br>
<b>Answer:</b> <b>Routers</b> predict query difficulty upfront and send directly to a small or frontier model—lowest latency since only one model runs. <b>Cascades</b> always try the cheap model first and escalate only if a fast deterministic verifier or confidence check fails—best when answers are cheaply verifiable and tail latency permits fallback.
<br>
🔗 <i>Related Lesson:</i> [Cost Modeling, Model Routing & Cascades](13-ai-architecture-and-llmops/03-cost-modeling-model-routing-and-cascades.md)
</details>

<details>
<summary><b>Q78: Name three high-impact ways to cut perceived and actual tail latency in AI apps.</b></summary>
<br>
<b>Answer:</b> (1) Speculative parallel I/O (run raw retrieval concurrently with query rewriting/classification); (2) Streaming tokens end-to-end with proxy buffering disabled and optimistic UI skeletons; (3) Idempotent TTFT-hedged requests across independent model deployments with a strict hedge budget (e.g., $\le 5\%$ extra calls).
<br>🔗 <i>Related Lesson:</i> [Latency Engineering & AI UX](13-ai-architecture-and-llmops/04-latency-engineering-and-ai-ux.md)
</details>

<details>
<summary><b>Q79: Why do aggregate eval averages fail during AI CI/CD rollouts, and what rollout progression prevents silent regressions?</b></summary>
<br>
<b>Answer:</b> A +2% average lift can hide a -25% crash on a critical slice (e.g., Spanish queries or refunds). Diff per example, inspect regression flips, gate per stratified slice, and roll out in stages: `shadow (read-only)` &rarr; `sticky-session canary (with auto-rollback)` &rarr; `A/B test`, using pinned model snapshots rather than floating aliases.
<br>🔗 <i>Related Lesson:</i> [CI/CD, Rollouts & Prompt Lifecycle](13-ai-architecture-and-llmops/05-cicd-rollouts-and-prompt-lifecycle.md)
</details>

<details>
<summary><b>Q80: How should production LLM observability handle OTel span sampling and PII?</b></summary>
<br>
<b>Answer:</b> Capture nested OpenTelemetry GenAI spans (root, retrieval, rerank, LLM tokens/TTFT/cost, tools, guardrails), redact PII/secrets <i>before</i> span persistence, and use tail-based sampling—retaining 100% of errors, high-latency outliers, and negative feedback while sampling 1–5% of routine successes.
<br>🔗 <i>Related Lesson:</i> [Observability, Tracing & Incident Response](13-ai-architecture-and-llmops/06-observability-tracing-and-incident-response.md)
</details>

---

## Domain 13: Evaluation, Judges & Benchmarks

<details>
<summary><b>Q81: Describe the Evaluation Pyramid and why paired statistical tests (McNemar / Paired Bootstrap) matter.</b></summary>
<br>
<b>Answer:</b> Prefer deterministic assertions/tests first, reference metrics second, calibrated LLM judges third, and human experts to anchor ground truth. Running candidate A and B on identical cases and testing with <b>McNemar's test</b> (binary outcomes) or <b>paired bootstrap CIs</b> eliminates per-example variance and proves whether gains are statistically real.
<br>🔗 <i>Related Lesson:</i> [Eval-Driven Development](14-evaluation-and-error-analysis/01-eval-driven-development.md)
</details>

<details>
<summary><b>Q82: What is Open Coding &rarr; Axial Coding in LLM error analysis, and why does it beat guessing fixes?</b></summary>
<br>
<b>Answer:</b> Open coding reads 50–100 raw failure traces and writes specific observations without forcing categories; axial coding groups those notes into actionable failure modes prioritized by `frequency × severity`. Fixing the top measured failure mode avoids blind prompt thrashing.
<br>🔗 <i>Related Lesson:</i> [Eval Datasets & Error Analysis](14-evaluation-and-error-analysis/02-eval-datasets-and-error-analysis.md)
</details>

<details>
<summary><b>Q83: What biases affect LLM-as-a-Judge and how must you calibrate a judge before trusting its scores?</b></summary>
<br>
<b>Answer:</b> Judges suffer position bias, verbosity bias, and self-preference bias. Mitigate using binary PASS/FAIL rubrics (one criterion per judge), `reasoning` before `verdict`, position-swapped pairwise comparisons, and cross-family judges. Calibrate on a held-out human-labeled split targeting TPR/TNR $\ge 0.85$ and Cohen's $\kappa \ge 0.6$—recalibrating whenever prompt or model changes.
<br>🔗 <i>Related Lesson:</i> [LLM-as-a-Judge & Calibration](14-evaluation-and-error-analysis/03-llm-as-a-judge-and-calibration.md)
</details>

<details>
<summary><b>Q84: Distinguish `pass@k` from `pass^k` when benchmarking AI agents.</b></summary>
<br>
<b>Answer:</b> `pass@k` measures the probability that <i>at least one</i> of $k$ independent attempts succeeds (useful when a cheap deterministic verifier picks the winner, e.g., unit tests). `pass^k` measures whether <i>all $k$ attempts</i> succeed consistently—crucial for user-facing action agents where one bad run out of five erodes trust.
<br>🔗 <i>Related Lesson:</i> [Eval Frameworks & Agent Benchmarks](14-evaluation-and-error-analysis/04-eval-frameworks-and-agent-benchmarks.md)
</details>

<details>
<summary><b>Q85: What are the three RAGAS "RAG Triad" metrics and how do you debug RAG regressions?</b></summary>
<br>
<b>Answer:</b> The RAG Triad evaluates <b>Context Precision</b> (signal-to-noise of retrieved chunks), <b>Context Recall</b> (did retrieval find all ground-truth facts), and <b>Faithfulness</b> (are all claims supported by context). Always debug upstream first: ingestion/freshness &rarr; candidate recall (`Recall@50`) &rarr; reranking (`nDCG/MRR`) &rarr; generation grounding.
<br>🔗 <i>Related Lesson:</i> [Evaluating & Debugging RAG](05-rag-systems/08-evaluating-and-debugging-rag.md)
</details>

<details>
<summary><b>Q86: Why must online A/B tests randomize by sticky `user_id` and isolate semantic caches by experiment arm?</b></summary>
<br>
<b>Answer:</b> Request-level randomization exposes a single user to inconsistent behavior across turns, breaking session state. Sharing semantic caches across control and treatment leaks Control outputs into Treatment (or vice versa), contaminating the experiment. Also track 100% implicit signals (edit distance, retries, escalations) alongside sparse thumbs-up/down.
<br>🔗 <i>Related Lesson:</i> [Online Evaluation & Experimentation](14-evaluation-and-error-analysis/05-online-evaluation-and-experimentation.md)
</details>

---

## Domain 14: Safety, Security & Guardrails

<details>
<summary><b>Q87: What is the architectural root cause of Prompt Injection, and why can't prompting alone fix it?</b></summary>
<br>
<b>Answer:</b> LLMs process system instructions, user text, and untrusted external data in a single flat token stream with no hardware/architectural separation between code and data. Delimiters, XML tags, and Spotlighting reduce attack rates but remain probabilistic—never store secrets or tenant enforcement in system prompts.
<br>🔗 <i>Related Lesson:</i> [Prompt Injection & Jailbreaks](15-safety-security-and-governance/01-prompt-injection-and-jailbreaks.md)
</details>

<details>
<summary><b>Q88: What is the "Lethal Trifecta" in agent security and how do you break it?</b></summary>
<br>
<b>Answer:</b> Combining (1) access to private data, (2) exposure to untrusted external content, and (3) an exfiltration capability (outbound HTTP, email, URL markdown images) lets indirect prompt injection steal data. Break the trifecta by removing one leg, enforcing deterministic capability/taint checks at tool sinks (e.g., CaMeL), and sandboxing code in Firecracker/gVisor with `--network=none`.
<br>🔗 <i>Related Lesson:</i> [Agent Security, Sandboxing & the Lethal Trifecta](15-safety-security-and-governance/02-agent-security-sandboxing-and-lethal-trifecta.md)
</details>

<details>
<summary><b>Q89: How does Semantic Entropy detect hallucinations better than raw token entropy?</b></summary>
<br>
<b>Answer:</b> Raw token entropy penalizes harmless surface-form variations ("NYC" vs "New York City"). Semantic Entropy samples multiple completions, clusters semantically equivalent answers using bidirectional NLI, and computes entropy over meaning clusters—flagging true epistemic uncertainty (confabulation), though it cannot catch confident falsehoods shared across samples.
<br>
🔗 <i>Related Lesson:</i> [Hallucination Detection & Mitigation](15-safety-security-and-governance/03-hallucination-detection-and-mitigation.md)
</details>

<details>
<summary><b>Q90: Why must red-team evaluations always report Attack Success Rate (ASR) alongside Over-Refusal Rate (ORR)?</b></summary>
<br>
<b>Answer:</b> A guardrail that rejects every query achieves 0% ASR and 100% ORR, making the product unusable. Reporting ASR on adversarial suites alongside ORR on benign-adjacent prompts forces explicit calibration of the security-usability tradeoff.
<br>🔗 <i>Related Lesson:</i> [Guardrails Architecture & Red Teaming](15-safety-security-and-governance/04-guardrails-architecture-and-red-teaming.md)
</details>

<details>
<summary><b>Q91: How can you deploy four-layer Guardrails (Input, Retrieval, Tool, Output) without adding huge latency?</b></summary>
<br>
<b>Answer:</b> Run fast encoder classifiers concurrently with input/prefill speculatively (aborting if tripped), enforce deterministic ACL/schema checks in retrieval and tool brokers at near-zero latency, and stream output checks over overlapping token windows before flushing chunks to the client.
<br>🔗 <i>Related Lesson:</i> [Guardrails Architecture & Red Teaming](15-safety-security-and-governance/04-guardrails-architecture-and-red-teaming.md)
</details>

<details>
<summary><b>Q92: Why should personal or mutable regulated data stay out of fine-tuned model weights?</b></summary>
<br>
<b>Answer:</b> Under GDPR/CCPA right-to-erasure, deleting a user's facts memorized into weights requires expensive full retraining/unlearning. Keep personal data in ACL-enforced RAG with end-to-end deletion lineage across vector DBs, BM25, and semantic caches, and enforce Zero Data Retention (ZDR) + Presidio PII redaction at the gateway.
<br>🔗 <i>Related Lesson:</i> [Compliance, Privacy & Governance](15-safety-security-and-governance/05-compliance-privacy-and-governance.md)
</details>

---

## Domain 15: Multimodal & Real-Time Voice AI

<details>
<summary><b>Q93: Why do high-resolution PDFs explode VLM token costs, and what post-validation is mandatory for Document AI?</b></summary>
<br>
<b>Answer:</b> Vision encoders slice images into patches whose token count scales quadratically with edge resolution ($O(H \cdot W)$). Cap long edges, crop regions, and match detail modes to OCR needs. Because VLMs still misread digits or mis-sum tables, always pair nullable schemas with deterministic accounting invariants (`sum(lines) + tax == total`) and human-in-the-loop review on failures.
<br>🔗 <i>Related Lesson:</i> [Vision-Language Models & Document AI](16-multimodal-and-voice-ai/01-vision-language-models-and-document-ai.md)
</details>

<details>
<summary><b>Q94: Why has Flow Matching + Diffusion Transformers (DiT) in latent space replaced pixel-space UNets?</b></summary>
<br>
<b>Answer:</b> Operating in a $48\text{–}192\times$ compressed VAE latent space cuts compute drastically; Flow Matching learns straight ODE velocity paths (fewer denoising steps than curved SDEs), and DiT scales cleanly with transformer compute compared to convolutional UNets. Pair with ControlNet for geometry and compositing for exact SKU/legal text.
<br>🔗 <i>Related Lesson:</i> [Image & Video Generation & Understanding](16-multimodal-and-voice-ai/02-image-and-video-generation-and-understanding.md)
</details>

<details>
<summary><b>Q95: Compare Cascaded Voice Pipelines (ASR &rarr; LLM &rarr; TTS) vs Native Speech-to-Speech (S2S) models.</b></summary>
<br>
<b>Answer:</b> <b>Cascaded</b> puts text in the middle—winning on keyterm ASR boosting, deterministic guardrails, PII redaction, exact tool calling, and cost. <b>Native S2S</b> processes audio end-to-end—winning on sub-500 ms ultra-low latency, paralinguistic affect/emotion, and non-verbal cues.
<br>🔗 <i>Related Lesson:</i> [Audio, Speech & Native Multimodal](16-multimodal-and-voice-ai/03-audio-speech-and-native-multimodal.md)
</details>

<details>
<summary><b>Q96: What happens during Barge-in in a real-time voice agent and how do you keep conversation history truthful?</b></summary>
<br>
<b>Answer:</b> When AEC-gated VAD detects the user speaking mid-response, the pipeline must immediately cancel active LLM/TTS generation, flush edge WebRTC/carrier audio playout buffers, and truncate the assistant's saved message strictly to the prefix the user <i>actually heard</i>—not the full unplayed LLM text.
<br>🔗 <i>Related Lesson:</i> [Real-Time Voice Agents](16-multimodal-and-voice-ai/04-real-time-voice-agents.md)
</details>

---

## Domain 16: AI System Design & Tradeoffs

<details>
<summary><b>Q97: In AI System Design interviews, what four scoping axes dictate topology more than model choice?</b></summary>
<br>
<b>Answer:</b> (1) <b>Risk &amp; blast radius</b> (read-only vs irreversible writes/money); (2) <b>ACL &amp; multi-tenant boundaries</b>; (3) <b>Data freshness SLA</b> (seconds vs daily batch); (4) <b>Latency &amp; cost budget</b> (real-time streaming vs offline batch). Always do back-of-the-envelope QPS, Little's Law, token, and KV-RAM math out loud.
<br>🔗 <i>Related Lesson:</i> [AI System Design Framework & Math](17-ai-system-design-cases/01-ai-system-design-framework-and-math.md)
</details>

<details>
<summary><b>Q98: How do you architect fast ACL updates in an Enterprise RAG Assistant without re-indexing millions of vectors?</b></summary>
<br>
<b>Answer:</b> Decouple mutable permissions from immutable chunk embeddings: store a compact document/principal ACL bitset or ReBAC lookup alongside the vector/BM25 index so permission changes update instantly while chunk vectors stay untouched, and run automated restricted-doc leak tests in CI.
<br>🔗 <i>Related Lesson:</i> [Case: Enterprise ACL-Aware RAG Assistant](17-ai-system-design-cases/02-case-enterprise-acl-rag-assistant.md)
</details>

<details>
<summary><b>Q99: How do you prevent a Customer Support Action Agent from issuing duplicate refunds or unauthorized discounts?</b></summary>
<br>
<b>Answer:</b> Enforce identity (`SessionContext`) and monetary policy ceilings inside deterministic tool executors—never trust prompt math. Require idempotency keys on all writes, durable HITL pause/resume gates above risk thresholds, and output commitment verifiers checking claims against executed tool receipts.
<br>
🔗 <i>Related Lesson:</i> [Case: Customer Support & Action Agent](17-ai-system-design-cases/03-case-customer-support-and-action-agent.md)
</details>

<details>
<summary><b>Q100: How does a production AI Coding Assistant split models across latency and risk tiers?</b></summary>
<br>
<b>Answer:</b> Run quantized 3B–7B Fill-in-the-Middle (FIM) edge clusters for `&lt;200 ms` inline autocomplete; prompt-cached frontier models for repo chat using Tree-sitter AST chunks, PageRank Repo Maps, and LSP types; and containerized sandboxed agents (`--network=none`, exact `SEARCH/REPLACE` edits, mandatory human PR review) for autonomous fixes.
<br>
🔗 <i>Related Lesson:</i> [Case: AI Coding Assistant & Sandboxed Agent](17-ai-system-design-cases/04-case-ai-coding-assistant-and-agent.md)
</details>

<details>
<summary><b>Q101: How does a Real-Time Voice Agent achieve `&lt;800 ms` turn-to-turn latency end-to-end?</b></summary>
<br>
<b>Answer:</b> Use WebRTC at the edge, co-locate ASR/LLM/TTS in one region, stream ASR partials into semantic End-of-Utterance (EOU) detection (combining silence + prosody + syntactic completeness) instead of naive 1s silence timers, and flush LLM clauses straight into streaming TTS while overlapping prefill.
<br>
🔗 <i>Related Lesson:</i> [Case: Real-Time Voice Agent](17-ai-system-design-cases/05-case-real-time-voice-agent.md)
</details>

<details>
<summary><b>Q102: How do you isolate interactive chat traffic and Multi-LoRA tenants on a Multi-Tenant LLM Inference Platform?</b></summary>
<br>
<b>Answer:</b> Isolate interactive traffic from 32k batch jobs via chunked prefill or disaggregated prefill/decode; key RadixAttention caches by `(tenant_id, adapter_id, prefix)` to prevent cross-tenant timing side channels and LoRA KV corruption; enforce admission quotas on active KV blocks; and measure Goodput (requests meeting TTFT + TPOT SLAs), not raw `nvidia-smi`.
<br>
🔗 <i>Related Lesson:</i> [Case: Multi-Tenant LLM Inference Platform](17-ai-system-design-cases/06-case-multi-tenant-llm-inference-platform.md)
</details>

<details>
<summary><b>Q103: In a Document Extraction pipeline, why optimize "cost per posted document" rather than token cost alone?</b></summary>
<br>
<b>Answer:</b> A human review touch costs ~$1.50/doc while VLM tokens cost ~$0.005/doc ($100\times$ smaller). Spending 2–3x more model compute on smart cascades or consensus to raise auto-post rate from 75% to 90% slashes total system cost massively while keeping error rates bounded via hard invariants.
<br>
🔗 <i>Related Lesson:</i> [Case: Document Extraction & Multimodal Pipeline](17-ai-system-design-cases/07-case-document-extraction-and-multimodal-pipeline.md)
</details>

<details>
<summary><b>Q104: What is the highest-leverage cost optimization order before attempting custom model training?</b></summary>
<br>
<b>Answer:</b> High GPU/capacity utilization, static-first KV prefix caching, strict-threshold semantic caching for canonical intents, output-length/reasoning-effort control, and model routing/cascades routinely yield $75\%\text{–}85\%$ cost savings before writing a single fine-tuning script.
<br>
🔗 <i>Related Lesson:</i> [AI System Design Framework & Math](17-ai-system-design-cases/01-ai-system-design-framework-and-math.md)
</details>

---

## Domain 17: Primer, Security Hardening & Gateway Engineering

<details>
<summary><b>Q105: What are the six ordered stages a modern frontier LLM report maps into?</b></summary>
<br>
<b>Answer:</b> 1) Pretrain (next-token web/code/math) &rarr; 2) Mid-train/Anneal (cleaner mix + long-context RoPE) &rarr; 3) SFT (assistant-token-masked chat/tool traces) &rarr; 4) Preference (DPO/online RLHF) &rarr; 5) Reasoning RL (GRPO/RLVR on verifiable checkers) &rarr; 6) Distillation &amp; Safety pass.
<br>🔗 <i>Related Lesson:</i> [Reasoning Models &amp; the 2026 Training Stack](01-how-llms-work-primer/04-reasoning-models-and-the-2026-training-stack.md)
</details>

<details>
<summary><b>Q106: Why do frontier labs intentionally overtrain small dense models like 8B on 15T tokens beyond Chinchilla 20:1?</b></summary>
<br>
<b>Answer:</b> Training compute is paid once, while inference FLOPs and HBM bandwidth are paid on every user request forever. Overtraining a smaller 8B parameter count (`>90x` tokens/param) yields faster decode ITL and cheaper GPU clusters in production at equivalent accuracy.
<br>🔗 <i>Related Lesson:</i> [GPT-3, Scaling Laws &amp; the Base Model](01-how-llms-work-primer/02-gpt3-scaling-laws-and-the-base-model.md)
</details>

<details>
<summary><b>Q107: Why is causal prefill attention $2 L S^2 d$ FLOPs instead of $4 L S^2 d$, and what do CUDA Graphs fix in decode?</b></summary>
<br>
<b>Answer:</b> Causal masking zeroes the upper triangle so FlashAttention only evaluates half the $(S, S)$ blocks ($2 L S^2 d$). At small decode batches where GPU kernel execution takes microseconds, CPU Python/CUDA launch overhead bottlenecks throughput—replaying captured static decode CUDA Graphs eliminates that launch latency.
<br>🔗 <i>Related Lesson:</i> [Inference Physics, Prefill, Decode &amp; Roofline](12-inference-serving-and-ai-infra/01-inference-physics-prefill-decode-and-roofline.md)
</details>

<details>
<summary><b>Q108: Why must FastMCP tools NEVER accept `_user` / `tenant_id` parameters and instead derive auth from `Context`?</b></summary>
<br>
<b>Answer:</b> Any function argument appears in the LLM JSON tool schema and can be forged by indirect prompt injection (critical IDOR breach). Production MCP servers validate OAuth 2.1 JWT bearer tokens in ASGI middleware and inject verified claims out-of-band via `Context`, failing closed on missing scopes.
<br>🔗 <i>Related Lesson:</i> [Production MCP Transports &amp; Security](06-tool-use-and-protocols/04-production-mcp-transports-and-security.md)
</details>

<details>
<summary><b>Q109: What subtle bug leaks TPM rate-limit capacity in LLM gateways, and how do you resume dropped SSE streams cleanly?</b></summary>
<br>
<b>Answer:</b> Refunding only `max_tokens` when an upstream request fails leaks `in_tokens` on every 429/500 error; settle handlers must refund `100%` of `(in_tokens + max_tokens)` on failure. For SSE recovery, stamp chunks with monotonic `id:` sequence tokens backed by Redis Streams so clients reconnect with `Last-Event-ID` cleanly.
<br>🔗 <i>Related Lesson:</i> [AI Application Architecture &amp; Gateway](13-ai-architecture-and-llmops/01-ai-application-architecture-and-gateway.md) · [Lab 07: Rate Limit &amp; Roofline](labs/07_async_rate_limit_and_kv_sim.py)
</details>

<details>
<summary><b>Q110: What bug occurs in `MinimalGQAAttention` or `LoopGuard` if interviewers push on edge cases?</b></summary>
<br>
<b>Answer:</b> For `past_kv` with chunked prefill (`S &gt; 1` and `past_len &gt; 0`), building an `(S, S)` causal mask crashes against `(S, past_len + S)` key length (`diagonal=past_len + 1` is required). In agent loops, adding `None` to an idempotency cache collides every non-idempotent read call (`if key is not None:` is mandatory).
<br>🔗 <i>Related Lesson:</i> [Coding Interview Patterns](18-interview-prep/03-coding-interview-patterns.md)
</details>
