---
module: "AI Engineering"
topic: "Glossary"
subtopic: "A-Z Technical AI Engineering Glossary"
prerequisites: []
difficulty: "beginner"
tags: ["glossary", "definitions", "ai-engineering"]
status: "unread"
---

# AI Engineering Glossary: A–Z Comprehensive Reference

Comprehensive A–Z AI Engineering glossary covering 110 essential interview and production terms with definitions, key intuition/formulas, and verified relative lesson links.

---

## A

### A2A (Agent2Agent)
- **Definition:** An open protocol enabling autonomous AI agents across different frameworks or organizations to discover capabilities via Agent Cards (`/.well-known/agent-card.json`), exchange multi-part messages, and delegate stateful asynchronous tasks (`submitted`, `working`, `input-required`, `completed`).
- 🔗 *Related Lesson:* [Agent2Agent (A2A) & Agent Protocols](06-tool-use-and-protocols/05-a2a-and-agent-protocols.md)

### ACL Filtering
- **Definition:** Access Control List enforcement applied deterministically inside the retrieval/ReBAC layer (early-binding index filters and cache-key isolation) rather than in prompts, ensuring users only retrieve and ground answers on authorized documents.
- 🔗 *Related Lesson:* [Citations, Grounding & ACL Security](05-rag-systems/07-citations-grounding-and-acl-security.md)

### ALiBi (Attention with Linear Biases)
- **Definition:** A positional bias method that adds a static, head-specific linear penalty $-m \cdot |i - j|$ directly to $QK^T$ attention logits, avoiding positional embeddings while enabling zero-shot length extrapolation.
- 🔗 *Related Lesson:* [Positional Encodings & Context Extension](08-transformer-and-nlp-foundations/05-positional-encodings-and-context-extension.md)

### Arithmetic Intensity
- **Definition:** The ratio of floating-point operations performed per byte of memory transferred ($\text{FLOPs}/\text{Byte}$), which determines whether an inference stage is compute-bound (prefill) or HBM-bandwidth-bound (low-batch decode).
- 🔗 *Related Lesson:* [Inference Physics (Prefill, Decode & Roofline)](12-inference-serving-and-ai-infra/01-inference-physics-prefill-decode-and-roofline.md)

### Attention Sink
- **Definition:** The empirical phenomenon where initial sequence tokens (e.g., `<|bos|>`) absorb a disproportionate share of softmax attention probability mass so heads have a "no-op" sink; preserving those initial KV tokens stabilizes sliding-window streaming attention.
- 🔗 *Related Lesson:* [Positional Encodings & Context Extension](08-transformer-and-nlp-foundations/05-positional-encodings-and-context-extension.md)

### AWQ (Activation-aware Weight Quantization)
- **Definition:** A 4-bit weight-only (W4A16) quantization method that scales up the ~1% most salient weight channels—identified from activation magnitudes rather than weights alone—to protect them from quantization error without mixed-precision hardware overhead.
- 🔗 *Related Lesson:* [Quantization & Model Compression](12-inference-serving-and-ai-infra/04-quantization-and-model-compression.md)

---

## B

### Barge-in / VAD
- **Definition:** Full-duplex voice interaction mechanics where Acoustic Echo Cancellation (AEC) and Voice Activity Detection (VAD) detect user speech mid-utterance, immediately canceling downstream LLM/TTS streams, flushing playout buffers, and truncating conversation history to what was actually heard.
- 🔗 *Related Lesson:* [Real-Time Voice Agents](16-multimodal-and-voice-ai/04-real-time-voice-agents.md)

### Beam Search
- **Definition:** A deterministic-leaning decoding algorithm that retains the top-$B$ highest-scoring token sequences at each step; useful for structured translation/ASR, though greedy or nucleus/top-$p$ sampling dominates open-ended LLM generation.
- 🔗 *Related Lesson:* [LLM API Mechanics & Sampling Parameters](02-python-and-api-foundations/03-llm-api-mechanics-and-parameters.md)

### Bi-Encoder
- **Definition:** A dual-tower embedding architecture that encodes queries and documents independently into fixed vectors, enabling offline document precomputation and sub-10 ms ANN search at the cost of missing fine-grained token-level cross-attention.
- 🔗 *Related Lesson:* [Embedding Fundamentals & Training](04-embeddings-and-vector-search/01-embedding-fundamentals-and-training.md)

### Block Size
- **Definition:** The fixed number of token KV entries (typically 16 tokens in vLLM PagedAttention) allocated per non-contiguous physical VRAM page, trading tiny last-block internal waste against page-table metadata overhead.
- 🔗 *Related Lesson:* [Serving Engines, PagedAttention & Batching](12-inference-serving-and-ai-infra/02-serving-engines-paged-attention-and-batching.md)

### BM25
- **Definition:** A classic probabilistic sparse retrieval scoring function combining saturated Term Frequency (TF), Inverse Document Frequency (IDF), and document-length normalization—still essential alongside dense vectors for exact SKUs, error codes, and proper nouns.
- 🔗 *Related Lesson:* [Hybrid Search & Reranking (BM25, RRF, Cross-Encoders)](05-rag-systems/03-hybrid-search-and-reranking.md)

### BPE (Byte-Pair Encoding)
- **Definition:** A bottom-up subword tokenization algorithm that iteratively merges the most frequent adjacent byte or character pairs into a vocabulary; Byte-Level BPE (`tiktoken`) eliminates `&lt;UNK&gt;` tokens on arbitrary UTF-8.
- 🔗 *Related Lesson:* [Tokenization Deep Dive (BPE, WordPiece, SentencePiece)](08-transformer-and-nlp-foundations/02-tokenization-deep-dive.md)

---

## C

### Calibration (ECE / Kappa)
- **Definition:** Measuring how well a model's or LLM-judge's confidence/verdicts match ground truth—using Expected Calibration Error (ECE) for probability calibration and TPR, TNR ($\ge 0.85$), and Cohen's $\kappa$ ($\ge 0.6$) against human labels for judges.
- 🔗 *Related Lesson:* [LLM-as-a-Judge & Calibration](14-evaluation-and-error-analysis/03-llm-as-a-judge-and-calibration.md)

### Causal Language Modeling (CLM)
- **Definition:** Autoregressive next-token prediction training objective using a lower-triangular causal attention mask so token $t$ only attends to positions $\le t$, enabling KV-cached generation.
- 🔗 *Related Lesson:* [BERT vs GPT vs T5 (Encoder, Decoder, Encoder-Decoder)](09-model-architectures-and-families/01-bert-vs-gpt-vs-t5-architectures.md)

### Chinchilla Scaling
- **Definition:** Compute-optimal pretraining scaling laws ($C \approx 6ND$) showing that parameters $N$ and training tokens $D$ should scale roughly equally ($D \approx 20N$) to minimize pretraining loss for a fixed training FLOP budget.
- 🔗 *Related Lesson:* [Scaling Laws & Training Stability](10-pretraining-alignment-and-reasoning/02-scaling-laws-and-training-stability.md)

### Chunked Prefill
- **Definition:** A serving scheduler optimization that slices long prompt prefills into bounded token chunks (e.g., 512 tokens) and batches them alongside active decode steps so a single 32k prompt does not stall interactive TPOT latency.
- 🔗 *Related Lesson:* [Serving Engines, PagedAttention & Batching](12-inference-serving-and-ai-infra/02-serving-engines-paged-attention-and-batching.md)

### Circuit Breaker
- **Definition:** A resilience pattern (`closed` &rarr; `open` &rarr; `half-open`) that trips after consecutive upstream LLM provider failures/timeouts, failing fast or routing to fallback models instead of piling up retry queues.
- 🔗 *Related Lesson:* [Async Concurrency & Resilience](02-python-and-api-foundations/02-async-concurrency-and-resilience.md)

### Classifier-Free Guidance / Flow Matching
- **Definition:** Core modern generative diffusion mechanisms: Flow Matching learns straight ODE velocity fields in compressed VAE latent space for fast sampling, while Classifier-Free Guidance (CFG) extrapolates conditional vs. unconditional predictions to sharpen prompt adherence.
- 🔗 *Related Lesson:* [Image & Video Generation & Understanding](16-multimodal-and-voice-ai/02-image-and-video-generation-and-understanding.md)

### CLM vs MLM
- **Definition:** The split between Causal Language Modeling (unidirectional next-token prediction used by GPT/Llama decoders) and Masked Language Modeling (bidirectional `[MASK]` reconstruction with 80/10/10 corruption used by BERT encoders).
- 🔗 *Related Lesson:* [BERT vs GPT vs T5 (Encoder, Decoder, Encoder-Decoder)](09-model-architectures-and-families/01-bert-vs-gpt-vs-t5-architectures.md)

### Confused Deputy
- **Definition:** A privilege-escalation vulnerability where an AI agent or MCP server holding high-privilege credentials is tricked by untrusted user/document input into performing unauthorized actions on a third party's behalf (mitigated via RFC 8707 audience-bound tokens and no token passthrough).
- 🔗 *Related Lesson:* [Production MCP Transports & Security](06-tool-use-and-protocols/04-production-mcp-transports-and-security.md)

### Constrained Decoding
- **Definition:** Logit-masking during generation to guarantee outputs strictly conform to a JSON Schema, regex, or context-free grammar—guaranteeing structural validity (`shape`) without guaranteeing semantic truth.
- 🔗 *Related Lesson:* [Structured Outputs & Constrained Decoding](02-python-and-api-foundations/04-structured-outputs-and-constrained-decoding.md)

### Constitutional AI
- **Definition:** An alignment pipeline (RLAIF) where a model critiques and revises its own responses against an explicit written set of principles ("constitution"), generating synthetic preference pairs used for preference tuning.
- 🔗 *Related Lesson:* [Preference Tuning (RLHF, DPO, ORPO, KTO, Constitutional AI)](10-pretraining-alignment-and-reasoning/04-preference-tuning-rlhf-dpo-and-variants.md)

### Context Compaction
- **Definition:** Periodically summarizing older conversation turns and stubbing out stale bulky tool outputs once context hits 70–80% budget, freeing headroom while preserving KV prefix-cache stability between compaction checkpoints.
- 🔗 *Related Lesson:* [Context Engineering](03-prompt-and-context-engineering/03-context-engineering.md)

### Context Parallelism
- **Definition:** Distributed parallelism (e.g., Ring Attention) that shards ultra-long token sequences across multiple GPUs so activation and KV memory scale linearly across devices rather than overflowing one GPU.
- 🔗 *Related Lesson:* [GPU Hardware, Interconnects & Parallelism](12-inference-serving-and-ai-infra/05-gpu-hardware-interconnects-and-parallelism.md)

### Context Rot
- **Definition:** Degradation in LLM retrieval, instruction adherence, and reasoning accuracy as contexts grow crowded or noisy—most famously exhibited as the "Lost in the Middle" U-shaped recall curve.
- 🔗 *Related Lesson:* [Context Engineering](03-prompt-and-context-engineering/03-context-engineering.md)

### Continuous Batching
- **Definition:** Iteration-level inference scheduling that inserts newly arrived requests and evicts finished sequences at every decode step rather than waiting for an entire static batch to finish, boosting GPU throughput $2\text{–}4\times$.
- 🔗 *Related Lesson:* [Serving Engines, PagedAttention & Batching](12-inference-serving-and-ai-infra/02-serving-engines-paged-attention-and-batching.md)

### Contrastive Loss / InfoNCE
- **Definition:** Temperature-scaled cross-entropy objective $\mathcal{L} = -\log \frac{\exp(\text{sim}(q, d^+)/\tau)}{\exp(\text{sim}(q, d^+)/\tau) + \sum \exp(\text{sim}(q, d^-)/\tau)}$ that trains bi-encoders to pull positive pairs together and push mined hard negatives apart.
- 🔗 *Related Lesson:* [Embedding Fundamentals & Training](04-embeddings-and-vector-search/01-embedding-fundamentals-and-training.md)

### Copy-on-Write (CoW)
- **Definition:** PagedAttention virtual-memory technique allowing parallel beams or shared prompt prefixes to reference the same physical KV cache blocks read-only, copying a page only when a sequence diverges on write.
- 🔗 *Related Lesson:* [Serving Engines, PagedAttention & Batching](12-inference-serving-and-ai-infra/02-serving-engines-paged-attention-and-batching.md)

### Cosine vs Dot Product
- **Definition:** Cosine similarity measures angle ($\frac{u \cdot v}{\|u\|\|v\|}$), ignoring magnitude; dot product preserves vector norms. Once vectors are L2-normalized ($\|u\|=\|v\|=1$), cosine similarity and dot product are mathematically identical and dot product avoids division at search time.
- 🔗 *Related Lesson:* [Embedding Fundamentals & Training](04-embeddings-and-vector-search/01-embedding-fundamentals-and-training.md)

### Cross-Encoder
- **Definition:** A transformer encoder that concatenates `[CLS] query [SEP] doc [SEP]` to compute full token-to-token cross-attention, yielding superior relevance accuracy for reranking the top 50–100 candidates retrieved by bi-encoders/BM25.
- 🔗 *Related Lesson:* [Hybrid Search & Reranking (BM25, RRF, Cross-Encoders)](05-rag-systems/03-hybrid-search-and-reranking.md)

---

## D

### DARE / TIES Merging
- **Definition:** Training-free model-merging techniques over task vectors ($\theta_i - \theta_0$): **DARE** randomly drops redundant delta weights and rescales survivors by $1/(1-p)$; **TIES** trims tiny magnitudes, resolves sign conflicts by majority election, and averages aligned parameters.
- 🔗 *Related Lesson:* [Knowledge Distillation & Model Merging](11-fine-tuning-and-adaptation/05-knowledge-distillation-and-model-merging.md)

### Diarization
- **Definition:** Partitioning an audio stream into homogeneous segments labeled by speaker identity ("who spoke when"), critical for multi-party meeting transcription, clinical notes, and support-call analytics.
- 🔗 *Related Lesson:* [Audio, Speech & Native Multimodal](16-multimodal-and-voice-ai/03-audio-speech-and-native-multimodal.md)

### Disaggregated Prefill/Decode
- **Definition:** Splitting LLM serving into dedicated prefill pools (compute-bound, optimizing TTFT) and decode pools (bandwidth-bound, optimizing TPOT) that transfer computed KV caches over NVLink/RDMA so long prefills never stall active decode streams.
- 🔗 *Related Lesson:* [Speculative Decoding, Disaggregated P/D & Multi-LoRA](12-inference-serving-and-ai-infra/03-speculative-decoding-and-advanced-serving.md)

### DiskANN
- **Definition:** A billion-scale ANN algorithm built on the Vamana graph that keeps compressed PQ vectors in RAM and full-precision vectors plus adjacency lists on NVMe SSDs, achieving low-latency high-recall search with minimal DRAM.
- 🔗 *Related Lesson:* [ANN Algorithms (HNSW, IVF-PQ, DiskANN)](04-embeddings-and-vector-search/03-ann-algorithms-hnsw-ivf-diskann.md)

### DPO (Direct Preference Optimization)
- **Definition:** A preference-tuning loss that re-parameterizes the RLHF reward directly in terms of policy vs. reference log-ratios, optimizing directly on $(x, y_w, y_l)$ pairs without a separate reward model or PPO rollout loop.
- 🔗 *Related Lesson:* [Preference Tuning (RLHF, DPO, ORPO, KTO, Constitutional AI)](10-pretraining-alignment-and-reasoning/04-preference-tuning-rlhf-dpo-and-variants.md)

### DSPy
- **Definition:** A programmatic framework that replaces brittle hand-written prompt strings with typed `Signature`s and composable modules, using optimizers (teleprompters) to compile instructions, few-shot demos, or weights against an evaluation metric.
- 🔗 *Related Lesson:* [Programmatic Prompt Optimization & DSPy](03-prompt-and-context-engineering/05-programmatic-prompt-optimization-dspy.md)

### Dual Token Bucket
- **Definition:** Rate-limiting pattern enforcing both Requests Per Minute (RPM) and Tokens Per Minute (TPM) budgets simultaneously (often with reserve-and-settle accounting) to prevent HTTP 429 bursts on high-token LLM APIs.
- 🔗 *Related Lesson:* [Async Concurrency & Resilience](02-python-and-api-foundations/02-async-concurrency-and-resilience.md)

### Durable Execution
- **Definition:** Persisting every workflow step, tool outcome, and HITL pause (`interrupt()`) to durable checkpoints (e.g., Temporal or LangGraph checkpointers) so long-running agents recover seamlessly from crashes without duplicating non-idempotent side effects.
- 🔗 *Related Lesson:* [Agent Frameworks & Durable Execution](07-agents-and-agentic-systems/05-agent-frameworks-and-durable-execution.md)

---

## E

### EAGLE
- **Definition:** A lossless speculative decoding architecture that feeds the target model's hidden features plus sampled tokens into a lightweight autoregressive draft head, achieving higher draft acceptance rates than external small models or independent Medusa heads.
- 🔗 *Related Lesson:* [Speculative Decoding, Disaggregated P/D & Multi-LoRA](12-inference-serving-and-ai-infra/03-speculative-decoding-and-advanced-serving.md)

### Entity Resolution
- **Definition:** Deduplicating and canonicalizing surface aliases (e.g., "Alphabet Inc.", "Google", "GOOGL") into a single canonical graph node during GraphRAG construction to prevent fragmented neighborhoods and missed multi-hop links.
- 🔗 *Related Lesson:* [GraphRAG & Multimodal RAG](05-rag-systems/06-graphrag-and-multimodal-rag.md)

### Episodic vs Semantic Memory
- **Definition:** Two distinct long-term agent memory tiers: **Episodic memory** stores time-stamped past runs, failures, and trajectories, whereas **Semantic memory** stores durable consolidated facts and user preferences (with `valid_to` superseding for updates).
- 🔗 *Related Lesson:* [Agent Memory Systems](07-agents-and-agentic-systems/03-agent-memory-systems.md)

### Eval-Driven Development (EDD)
- **Definition:** Engineering workflow analogous to TDD where teams define hard constraints, stratified golden datasets, and paired statistical ship bars *before* iterating on prompts, retrieval, or fine-tuning.
- 🔗 *Related Lesson:* [Eval-Driven Development](14-evaluation-and-error-analysis/01-eval-driven-development.md)

### Expert Parallelism
- **Definition:** Distributed parallelism for Mixture-of-Experts (MoE) layers that places different subsets of experts on different GPUs and routes tokens across devices via `all-to-all` collectives.
- 🔗 *Related Lesson:* [GPU Hardware, Interconnects & Parallelism](12-inference-serving-and-ai-infra/05-gpu-hardware-interconnects-and-parallelism.md)

---

## F

### Fair-Share Scheduling
- **Definition:** Multi-tenant inference queue scheduling (e.g., weighted deficit round-robin / per-tenant token quotas) ensuring a noisy tenant sending massive batch prompts cannot starve interactive latency for other tenants.
- 🔗 *Related Lesson:* [Distributed Serving, Prefix Routing & Multi-Tenancy](12-inference-serving-and-ai-infra/06-distributed-serving-routing-and-multi-tenancy.md)

### Faithfulness
- **Definition:** Groundedness metric measuring whether every factual claim in a generated RAG response is strictly entailed by the retrieved source passages rather than fabricated or extrapolated from parametric memory.
- 🔗 *Related Lesson:* [Evaluating & Debugging RAG](05-rag-systems/08-evaluating-and-debugging-rag.md)

### Fertility Ratio
- **Definition:** Average number of subword tokens produced per word (or unit of text) by a tokenizer; elevated fertility in non-English scripts or code increases sequence length, prefill FLOPs, and API cost.
- 🔗 *Related Lesson:* [Tokenization Deep Dive (BPE, WordPiece, SentencePiece)](08-transformer-and-nlp-foundations/02-tokenization-deep-dive.md)

### FlashAttention
- **Definition:** An IO-aware exact attention kernel that tiles $Q, K, V$ into fast GPU SRAM and computes Online Softmax in a fused pass, avoiding $O(N^2)$ HBM materialization and yielding $2\text{–}4\times$ wall-clock speedups with $O(N)$ memory.
- 🔗 *Related Lesson:* [Memory-Efficient Attention & KV Cache (MQA, GQA, MLA, FlashAttention)](09-model-architectures-and-families/02-memory-efficient-attention-and-kv-cache.md)

### FSM / XGrammar
- **Definition:** Constrained-decoding engines: Outlines precompiles regex/JSON schemas into Finite State Machine (DFA) token bitmasks, while XGrammar uses a Pushdown Automaton (PDA) with context-independent token caching for $O(1)$ amortized per-step masking of full CFGs.
- 🔗 *Related Lesson:* [Structured Outputs & Constrained Decoding](02-python-and-api-foundations/04-structured-outputs-and-constrained-decoding.md)

---

## G

### GGUF / K-Quants
- **Definition:** `llama.cpp`'s single-file binary model format pairing metadata + tensors with mixed-precision K-quantization recipes (e.g., `Q4_K_M`, `Q5_K_M`) that keep sensitive attention/output layers at higher bitwidth for edge CPU/Apple Silicon/consumer GPU inference.
- 🔗 *Related Lesson:* [Quantization & Model Compression](12-inference-serving-and-ai-infra/04-quantization-and-model-compression.md)

### GQA (Grouped-Query Attention)
- **Definition:** Attention variant where groups of $G$ query heads share a single Key-Value head ($1 < n_{\text{kv}} < n_q$), shrinking KV cache footprint and decode memory-bandwidth traffic by $4\text{–}8\times$ with near-MHA quality.
- 🔗 *Related Lesson:* [Memory-Efficient Attention & KV Cache (MQA, GQA, MLA, FlashAttention)](09-model-architectures-and-families/02-memory-efficient-attention-and-kv-cache.md)

### GPTQ
- **Definition:** Post-training 4-bit weight quantization algorithm derived from Optimal Brain Quantization that uses second-order inverse-Hessian information on a calibration set to quantize weights layer-by-layer while adjusting remaining unquantized weights to compensate error.
- 🔗 *Related Lesson:* [Quantization & Model Compression](12-inference-serving-and-ai-infra/04-quantization-and-model-compression.md)

### GraphRAG
- **Definition:** Knowledge-graph RAG pattern that extracts entities and relationships, clusters them hierarchically (via Leiden), and pre-summarizes communities to answer both multi-hop entity queries (Local) and corpus-wide thematic questions (Global).
- 🔗 *Related Lesson:* [GraphRAG & Multimodal RAG](05-rag-systems/06-graphrag-and-multimodal-rag.md)

### GRPO (Group Relative Policy Optimization)
- **Definition:** Critic-free RL alignment algorithm (used in DeepSeek-R1) that samples a group of $G$ completions per prompt, computes verifiable rewards, and normalizes advantages relative to the group mean and standard deviation—halving RL memory vs PPO.
- 🔗 *Related Lesson:* [Reasoning Models & Test-Time Compute (RLVR, GRPO, MCTS)](10-pretraining-alignment-and-reasoning/05-reasoning-models-and-test-time-compute.md)

---

## H

### Hallucination Taxonomy
- **Definition:** Categorizing ungrounded outputs into **Intrinsic hallucinations** (directly contradicting provided context), **Extrinsic hallucinations** (unverifiable claims added beyond context), and **Parametric/Factual errors** (wrong world knowledge), each requiring different mitigations (NLI grounding vs retrieval vs abstention).
- 🔗 *Related Lesson:* [Hallucination Detection & Mitigation](15-safety-security-and-governance/03-hallucination-detection-and-mitigation.md)

### HNSW (Hierarchical Navigable Small World)
- **Definition:** An in-memory graph-based ANN index resembling a multi-layer skip list; greedy search descends from sparse long-range top layers to dense bottom layers, delivering $O(\log N)$ latency and top recall at the cost of high graph RAM overhead.
- 🔗 *Related Lesson:* [ANN Algorithms (HNSW, IVF-PQ, DiskANN)](04-embeddings-and-vector-search/03-ann-algorithms-hnsw-ivf-diskann.md)

### Hybrid Search
- **Definition:** Combining sparse lexical retrieval (BM25) and dense semantic vector retrieval into a single candidate pool—typically fused via Reciprocal Rank Fusion (RRF)—so queries catch both exact identifiers and conceptual paraphrases.
- 🔗 *Related Lesson:* [Hybrid Search & Reranking (BM25, RRF, Cross-Encoders)](05-rag-systems/03-hybrid-search-and-reranking.md)

### HyDE (Hypothetical Document Embeddings)
- **Definition:** Query transformation technique that prompts an LLM to draft a hypothetical answer passage and searches the vector index with that passage's embedding (ideally fused with the raw query via RRF to hedge hallucinated entity drift).
- 🔗 *Related Lesson:* [Query Transformation & Conversational RAG](05-rag-systems/04-query-transformation-and-conversational-rag.md)

---

## I

### Idempotency Key
- **Definition:** A deterministic unique key attached to mutating tool calls or API writes (e.g., `refund:<ticket_id>:<step>`) so network retries, durable-execution replays, or duplicate agent loops execute the side effect at most once.
- 🔗 *Related Lesson:* [Agent Frameworks & Durable Execution](07-agents-and-agentic-systems/05-agent-frameworks-and-durable-execution.md)

### Instruction Hierarchy
- **Definition:** Explicit trust precedence in prompts—System instructions &gt; Developer rules &gt; Authenticated User turn &gt; Delimited untrusted RAG/tool data—used to reduce indirect prompt injection compliance (while keeping hard enforcement in code).
- 🔗 *Related Lesson:* [Prompt Anatomy & Design](03-prompt-and-context-engineering/01-prompt-anatomy-and-design.md)

### IVF-PQ
- **Definition:** An ANN index combining Inverted File coarse k-means clustering (`nlist`/`nprobe` search pruning) with Product Quantization (splitting vectors into sub-vectors encoded as codebook centroids) for $10\text{–}30\times$ RAM reduction, paired with full-precision rescoring.
- 🔗 *Related Lesson:* [ANN Algorithms (HNSW, IVF-PQ, DiskANN)](04-embeddings-and-vector-search/03-ann-algorithms-hnsw-ivf-diskann.md)

---

## J

### JSON-RPC 2.0
- **Definition:** The lightweight stateless remote-procedure-call wire format (`method`, `params`, `id`, `result`/`error`) underlying the Model Context Protocol (MCP) across `stdio` and Streamable HTTP transports.
- 🔗 *Related Lesson:* [Model Context Protocol (MCP)](06-tool-use-and-protocols/03-model-context-protocol-mcp.md)

---

## K

### KTO (Kahneman-Tversky Optimization)
- **Definition:** A prospect-theory-inspired preference alignment loss that trains directly on unpaired binary feedback (thumbs-up / thumbs-down) rather than requiring matched `(chosen, rejected)` pairs for the same prompt.
- 🔗 *Related Lesson:* [Preference Tuning (RLHF, DPO, ORPO, KTO, Constitutional AI)](10-pretraining-alignment-and-reasoning/04-preference-tuning-rlhf-dpo-and-variants.md)

### KV Cache (Key-Value Cache)
- **Definition:** Storing previously computed Key and Value attention tensors ($2 \cdot B \cdot S \cdot L \cdot n_{\text{kv}} \cdot d_h \cdot b$ bytes) across autoregressive decode steps so each new token avoids recomputing the entire prefix, turning decode into a memory-bandwidth-bound loop.
- 🔗 *Related Lesson:* [Memory-Efficient Attention & KV Cache (MQA, GQA, MLA, FlashAttention)](09-model-architectures-and-families/02-memory-efficient-attention-and-kv-cache.md)

---

## L

### Late Chunking
- **Definition:** Running a long-context embedding encoder over an entire document *first* so every token representation absorbs full-document context, and pooling token embeddings into chunks *afterward*—preserving anaphora/pronoun context across chunk boundaries.
- 🔗 *Related Lesson:* [Ingestion, Parsing & Chunking](05-rag-systems/02-ingestion-parsing-and-chunking.md)

### Leiden Clustering
- **Definition:** An improved community-detection graph algorithm (refining Louvain) used in GraphRAG to partition entity-relation graphs into well-connected hierarchical communities for multi-level global summarization.
- 🔗 *Related Lesson:* [GraphRAG & Multimodal RAG](05-rag-systems/06-graphrag-and-multimodal-rag.md)

### Lethal Trifecta
- **Definition:** The dangerous security intersection where an agent simultaneously possesses (1) access to private data, (2) exposure to untrusted external content, and (3) an exfiltration sink—allowing indirect prompt injection to steal confidential data unless broken by capability/taint isolation.
- 🔗 *Related Lesson:* [Agent Security, Sandboxing & the Lethal Trifecta](15-safety-security-and-governance/02-agent-security-sandboxing-and-lethal-trifecta.md)

### Liger-Kernel
- **Definition:** A collection of fused Triton training kernels (RMSNorm, RoPE, SwiGLU, Chunked Cross-Entropy) that bypasses materializing giant `(B * S, V)` logit tensors in HBM, cutting fine-tuning activation memory 40%–60% without altering mathematical gradients.
- 🔗 *Related Lesson:* [LoRA, QLoRA & PEFT Mechanics](11-fine-tuning-and-adaptation/03-lora-qlora-and-peft-mechanics.md)

### Little's Law
- **Definition:** Fundamental queueing theorem $L = \lambda W$ linking average concurrent in-flight requests ($L$), arrival rate ($\lambda$), and mean end-to-end latency ($W$)—governing async LLM client concurrency limits and inference GPU KV-slot capacity sizing.
- 🔗 *Related Lesson:* [Async Concurrency & Resilience](02-python-and-api-foundations/02-async-concurrency-and-resilience.md)

### LLM-as-a-Judge
- **Definition:** Using an LLM with a tight single-criterion binary rubric (`reasoning` before `verdict`) to score open-ended outputs at scale, mitigated for position/verbosity/self-preference biases and calibrated against human labels ($\kappa \ge 0.6$).
- 🔗 *Related Lesson:* [LLM-as-a-Judge & Calibration](14-evaluation-and-error-analysis/03-llm-as-a-judge-and-calibration.md)

### LoRA (Low-Rank Adaptation)
- **Definition:** A PEFT technique freezing pretrained weights $W_0$ and injecting trainable low-rank adapters $\Delta W = \frac{\alpha}{r}BA$ ($r \ll d$), slashing optimizer VRAM by $10\text{–}100\times$ and allowing zero-overhead merging or Multi-LoRA serving.
- 🔗 *Related Lesson:* [LoRA, QLoRA & PEFT Mechanics](11-fine-tuning-and-adaptation/03-lora-qlora-and-peft-mechanics.md)

---

## M

### Mamba / Selective SSM
- **Definition:** State Space Model architecture that makes discretization parameters ($\Delta, B, C$) input-dependent so the hidden state selectively remembers or forgets tokens, achieving $O(N)$ parallel-scan training and $O(1)$ per-token decode.
- 🔗 *Related Lesson:* [State Space Models (Mamba) & Hybrid Architectures](09-model-architectures-and-families/04-ssm-mamba-and-hybrid-architectures.md)

### Matryoshka Embeddings (MRL)
- **Definition:** Contrastive embeddings trained simultaneously at nested prefix widths (e.g., 64, 256, 512, 1536), allowing vectors to be truncated and re-normalized to cut vector DB RAM and search latency with minimal recall drop.
- 🔗 *Related Lesson:* [Embedding Fundamentals & Training](04-embeddings-and-vector-search/01-embedding-fundamentals-and-training.md)

### McNemar Test
- **Definition:** A paired non-parametric significance test comparing binary PASS/FAIL outcomes of two models/prompts evaluated on the *same* test set by analyzing discordant flips ($b$ where A passes/B fails vs $c$ where A fails/B passes).
- 🔗 *Related Lesson:* [Eval-Driven Development](14-evaluation-and-error-analysis/01-eval-driven-development.md)

### MCP (Model Context Protocol)
- **Definition:** An open JSON-RPC 2.0 protocol standardizing how AI host applications connect to reusable external servers exposing model-controlled **Tools**, host-controlled **Resources**, and user-controlled **Prompts**.
- 🔗 *Related Lesson:* [Model Context Protocol (MCP)](06-tool-use-and-protocols/03-model-context-protocol-mcp.md)

### Medusa
- **Definition:** A speculative decoding method adding multiple parallel lightweight FFN decoding heads on top of the frozen target model's last hidden layer to propose tree-structured multi-token candidates verified in one pass without a separate draft model.
- 🔗 *Related Lesson:* [Speculative Decoding, Disaggregated P/D & Multi-LoRA](12-inference-serving-and-ai-infra/03-speculative-decoding-and-advanced-serving.md)

### MinHash LSH
- **Definition:** Probabilistic near-duplicate detection algorithm pairing MinHash $n$-gram Jaccard signatures with Locality-Sensitive Hashing bands ($m = b \cdot r$) to deduplicate trillion-token pretraining corpora in $O(N)$ linear time.
- 🔗 *Related Lesson:* [Pretraining Pipeline & Data Engineering](10-pretraining-alignment-and-reasoning/01-pretraining-pipeline-and-data.md)

### MLA (Multi-head Latent Attention)
- **Definition:** DeepSeek's attention compression design projecting keys and values into a single compact low-rank latent vector $c_{KV}$ cached in VRAM and absorbed into $W_Q$ / $W_O$ projections at decode time, cutting KV memory far below GQA.
- 🔗 *Related Lesson:* [Memory-Efficient Attention & KV Cache (MQA, GQA, MLA, FlashAttention)](09-model-architectures-and-families/02-memory-efficient-attention-and-kv-cache.md)

### MLM (Masked Language Modeling)
- **Definition:** Bidirectional encoder pretraining objective (BERT/ModernBERT) that corrupts ~15% of tokens (80% `[MASK]`, 10% random, 10% unchanged to limit train-test skew) and predicts the original tokens from both left and right context.
- 🔗 *Related Lesson:* [BERT vs GPT vs T5 (Encoder, Decoder, Encoder-Decoder)](09-model-architectures-and-families/01-bert-vs-gpt-vs-t5-architectures.md)

### MoE (Mixture of Experts)
- **Definition:** Sparse neural layer replacing dense FFNs with $N$ expert MLPs and a learned top-$k$ router, decoupling total parameter capacity ($N$) from active per-token compute ($k$) while keeping all experts resident in VRAM.
- 🔗 *Related Lesson:* [Mixture of Experts (MoE)](09-model-architectures-and-families/03-mixture-of-experts.md)

### MQA (Multi-Query Attention)
- **Definition:** Extreme KV-sharing attention design where *all* query heads share a single Key head and single Value head ($n_{\text{kv}} = 1$), minimizing KV cache size at a slight quality tradeoff often bridged by GQA.
- 🔗 *Related Lesson:* [Memory-Efficient Attention & KV Cache (MQA, GQA, MLA, FlashAttention)](09-model-architectures-and-families/02-memory-efficient-attention-and-kv-cache.md)

### MRR (Mean Reciprocal Rank)
- **Definition:** Information retrieval metric averaging $1 / \text{rank}_1$ (reciprocal of the rank of the first relevant result) across queries—ideal for single-answer lookup tasks where first-hit placement dominates.
- 🔗 *Related Lesson:* [Choosing & Evaluating Embeddings](04-embeddings-and-vector-search/02-choosing-and-evaluating-embeddings.md)

---

## N

### nDCG (Normalized Discounted Cumulative Gain)
- **Definition:** Graded ranking metric summing relevance gains discounted logarithmically by rank ($\sum \frac{2^{\text{rel}_i} - 1}{\log_2(i+1)}$) normalized by the ideal ranking—measuring multi-document retrieval and reranker ordering quality.
- 🔗 *Related Lesson:* [Evaluating & Debugging RAG](05-rag-systems/08-evaluating-and-debugging-rag.md)

### NF4 / Double Quantization
- **Definition:** QLoRA's twin storage innovations: **NormalFloat4** places 4-bit quantization bins at equal-probability quantiles of a normal distribution, and **Double Quantization** quantizes the blockwise FP32 scaling constants down to ~0.127 bits/param.
- 🔗 *Related Lesson:* [LoRA, QLoRA & PEFT Mechanics](11-fine-tuning-and-adaptation/03-lora-qlora-and-peft-mechanics.md)

### NTK-Aware Scaling
- **Definition:** A RoPE context-extension technique that scales the rotary base frequency $\theta$ non-linearly so slow-rotating low-frequency dimensions stretch to longer contexts while high-frequency local positional resolution stays intact.
- 🔗 *Related Lesson:* [Positional Encodings & Context Extension](08-transformer-and-nlp-foundations/05-positional-encodings-and-context-extension.md)

---

## O

### ORPO (Odds Ratio Preference Optimization)
- **Definition:** A monolithic single-stage alignment objective combining standard supervised fine-tuning NLL loss with an odds-ratio preference penalty between chosen and rejected outputs, removing both the SFT-then-DPO split and the reference model.
- 🔗 *Related Lesson:* [Preference Tuning (RLHF, DPO, ORPO, KTO, Constitutional AI)](10-pretraining-alignment-and-reasoning/04-preference-tuning-rlhf-dpo-and-variants.md)

---

## P

### PagedAttention
- **Definition:** vLLM's OS-virtual-memory-inspired KV cache allocator that partitions KV tensors into fixed non-contiguous blocks mapped via per-sequence block tables, eliminating ~80% fragmentation waste and enabling dynamic preemption and prefix sharing.
- 🔗 *Related Lesson:* [Serving Engines, PagedAttention & Batching](12-inference-serving-and-ai-infra/02-serving-engines-paged-attention-and-batching.md)

### Paired Bootstrap
- **Definition:** A resampling significance test that draws thousands of paired bootstrap samples (with replacement) over identical test inputs to compute confidence intervals on score deltas ($\Delta = \text{Score}_B - \text{Score}_A$) without Gaussian assumptions.
- 🔗 *Related Lesson:* [Eval-Driven Development](14-evaluation-and-error-analysis/01-eval-driven-development.md)

### Prefix Caching / RadixAttention
- **Definition:** Indexing computed KV cache pages of shared prompt prefixes (system instructions, tool schemas, multi-turn history) in a radix tree (SGLang) or hash table (vLLM APC) so incoming requests reuse prefill compute instantly and slash TTFT.
- 🔗 *Related Lesson:* [Caching Strategies for LLMs](13-ai-architecture-and-llmops/02-caching-strategies-for-llms.md)

### Pre-Norm vs RMSNorm
- **Definition:** Modern Transformer normalization baseline: **Pre-Norm** applies normalization *before* Attention/FFN sublayers to preserve an unattenuated residual gradient highway, while **RMSNorm** normalizes solely by root-mean-square ($x / \text{RMS}(x) \odot \gamma$) without mean subtraction for faster GPU kernels.
- 🔗 *Related Lesson:* [Transformer Block Internals](08-transformer-and-nlp-foundations/04-transformer-block-internals.md)

### Prompt Injection
- **Definition:** Adversarial inputs—either **direct** (user jailbreak) or **indirect** (malicious instructions hidden inside retrieved documents, emails, or tool outputs)—that hijack the model's instruction stream because LLMs process code and data in one flat token sequence.
- 🔗 *Related Lesson:* [Prompt Injection & Jailbreaks](15-safety-security-and-governance/01-prompt-injection-and-jailbreaks.md)

---

## Q

### QLoRA (Quantized Low-Rank Adaptation)
- **Definition:** Fine-tuning paradigm freezing a 4-bit NF4 double-quantized base model (~0.52 bytes/param) while training BF16 LoRA adapters using paged optimizers, enabling 70B fine-tuning on a single 48 GB GPU.
- 🔗 *Related Lesson:* [LoRA, QLoRA & PEFT Mechanics](11-fine-tuning-and-adaptation/03-lora-qlora-and-peft-mechanics.md)

---

## R

### RAGAS
- **Definition:** An automated RAG evaluation toolkit measuring retrieval and generation independently via metrics like **Context Precision**, **Context Recall**, **Faithfulness**, and **Answer Relevance**.
- 🔗 *Related Lesson:* [Eval Frameworks & Agent Benchmarks](14-evaluation-and-error-analysis/04-eval-frameworks-and-agent-benchmarks.md)

### ReAct Loop
- **Definition:** An agent execution cycle interleaving **Reasoning** (thought), **Acting** (tool call), and **Observing** (tool output) until termination or a deterministic `max_steps` / budget ceiling is reached.
- 🔗 *Related Lesson:* [Agent Reasoning Loops (ReAct, Plan-Execute, Reflection, ToT)](07-agents-and-agentic-systems/02-agent-reasoning-loops.md)

### Rejection Sampling (Speculative)
- **Definition:** Exact verification step in speculative decoding that accepts draft token $x_t$ with probability $\min(1, p(x_t)/q(x_t))$ and otherwise resamples from $\text{norm}(\max(0, p - q))$, mathematically guaranteeing zero deviation from target model probabilities.
- 🔗 *Related Lesson:* [Speculative Decoding, Disaggregated P/D & Multi-LoRA](12-inference-serving-and-ai-infra/03-speculative-decoding-and-advanced-serving.md)

### Roofline Ridge Point
- **Definition:** The hardware crossover threshold $\frac{\text{Peak FLOP/s}}{\text{Peak HBM Bandwidth (Bytes/s)}}$ (e.g., ~295 FLOPs/byte for H100 FP16 Tensor Cores); kernels below it are memory-bandwidth-bound while kernels above it are compute-bound.
- 🔗 *Related Lesson:* [Inference Physics (Prefill, Decode & Roofline)](12-inference-serving-and-ai-infra/01-inference-physics-prefill-decode-and-roofline.md)

### RLVR (Reinforcement Learning with Verifiable Rewards)
- **Definition:** Post-training paradigm optimizing reasoning models (such as o1 and DeepSeek-R1) against deterministic programmatic checkers (exact math answers, passing unit tests) via critic-free group advantage estimation (GRPO) rather than subjective human preference models.
- 🔗 *Related Lesson:* [Reasoning Models & the 2026 Training Stack](01-how-llms-work-primer/04-reasoning-models-and-the-2026-training-stack.md)

### RoPE (Rotary Position Embedding)
- **Definition:** Positional encoding rotating 2D pairs of $Q$ and $K$ vectors by position-dependent angles $m\theta_i$, making $q_m^T k_n$ naturally depend only on relative distance $(m - n)$ without corrupting residual embeddings.
- 🔗 *Related Lesson:* [Positional Encodings & Context Extension](08-transformer-and-nlp-foundations/05-positional-encodings-and-context-extension.md)

### Routing Collapse
- **Definition:** MoE training failure mode where the gating router disproportionately routes almost all tokens to a handful of experts, starving remaining experts of gradients and collapsing sparse model capacity.
- 🔗 *Related Lesson:* [Mixture of Experts (MoE)](09-model-architectures-and-families/03-mixture-of-experts.md)

### RRF (Reciprocal Rank Fusion)
- **Definition:** Parameter-light rank aggregation formula $\text{RRF}(d) = \sum_{r} \frac{1}{k + \text{rank}_r(d)}$ (commonly $k=60$) that fuses heterogeneous ranked lists like BM25 and dense cosine search without brittle score calibration.
- 🔗 *Related Lesson:* [Hybrid Search & Reranking (BM25, RRF, Cross-Encoders)](05-rag-systems/03-hybrid-search-and-reranking.md)

---

## S

### Semantic Caching
- **Definition:** L2 response cache that embeds incoming queries and returns a cached completion when cosine similarity exceeds a strict threshold ($\tau \ge 0.92\text{–}0.95$) *and* security metadata filters (`tenant_id`, `acl_fingerprint`, `kb_version`, `prompt_version`) match exactly.
- 🔗 *Related Lesson:* [Caching Strategies for LLMs](13-ai-architecture-and-llmops/02-caching-strategies-for-llms.md)

### SentencePiece / Unigram
- **Definition:** Whitespace-preserving tokenizer framework treating raw text (including spaces as `▁`) uniformly; its Unigram LM mode prunes an oversized initial seed vocabulary top-down via EM and Viterbi segmentation, supporting subword regularization.
- 🔗 *Related Lesson:* [Tokenization Deep Dive (BPE, WordPiece, SentencePiece)](08-transformer-and-nlp-foundations/02-tokenization-deep-dive.md)

### Span Corruption (T5)
- **Definition:** Encoder-decoder pretraining objective where contiguous variable-length token spans in the input are replaced by single sentinel tokens (`<extra_id_0>`), and the decoder autoregressively reconstructs the dropped spans.
- 🔗 *Related Lesson:* [BERT vs GPT vs T5 (Encoder, Decoder, Encoder-Decoder)](09-model-architectures-and-families/01-bert-vs-gpt-vs-t5-architectures.md)

### Speculative Decoding
- **Definition:** Lossless inference acceleration where a fast drafter (small model, EAGLE head, or Medusa) generates $K$ candidate tokens verified in parallel by the large target model in one forward pass, yielding $\mathbb{E}[\text{tok}] = \frac{1-\alpha^{K+1}}{1-\alpha}$ tokens per step.
- 🔗 *Related Lesson:* [Speculative Decoding, Disaggregated P/D & Multi-LoRA](12-inference-serving-and-ai-infra/03-speculative-decoding-and-advanced-serving.md)

### Steered / Semantic Router
- **Definition:** Pre-generation cost/latency optimizer (e.g., RouteLLM) that classifies query difficulty/intent upfront and dispatches simple queries to cheap small models while routing complex queries directly to frontier models without cascade double-latency.
- 🔗 *Related Lesson:* [Cost Modeling, Model Routing & Cascades](13-ai-architecture-and-llmops/03-cost-modeling-model-routing-and-cascades.md)

### SwiGLU
- **Definition:** Gated linear unit FFN activation $\text{SwiGLU}(x) = (\text{SiLU}(xW_1) \odot xW_2)W_3$ adopted across Llama/Mistral/PaLM architectures (typically with intermediate size $\approx \frac{8}{3}d$ rounded to multiples of 64/256) for superior empirical perplexity.
- 🔗 *Related Lesson:* [Transformer Block Internals](08-transformer-and-nlp-foundations/04-transformer-block-internals.md)

---

## T

### TAU-bench
- **Definition:** A benchmark evaluating tool-using agents in realistic multi-turn simulated user environments (airline, retail) against terminal database state and policy rules, popularizing the `pass^k` consistency metric.
- 🔗 *Related Lesson:* [Eval Frameworks & Agent Benchmarks](14-evaluation-and-error-analysis/04-eval-frameworks-and-agent-benchmarks.md)

### Tensor Parallelism vs Pipeline Parallelism
- **Definition:** **TP** splits individual layer matrices across GPUs within a fast NVLink node, cutting single-request latency at the cost of two `all-reduce` syncs per layer; **PP** assigns contiguous layer blocks across nodes with point-to-point activation transfers, scaling model capacity across slower interconnects at the cost of pipeline bubbles.
- 🔗 *Related Lesson:* [GPU Hardware, Interconnects & Parallelism](12-inference-serving-and-ai-infra/05-gpu-hardware-interconnects-and-parallelism.md)

### Test-Time Compute
- **Definition:** Allocating extra inference compute per query—via RL-trained long Chain-of-Thought, Self-Consistency voting, Best-of-$N$ verifier reranking, or MCTS—to trade latency and output tokens for higher accuracy on verifiable reasoning tasks.
- 🔗 *Related Lesson:* [Reasoning Models & Test-Time Compute (RLVR, GRPO, MCTS)](10-pretraining-alignment-and-reasoning/05-reasoning-models-and-test-time-compute.md)

### TPOT / ITL
- **Definition:** **Time Per Output Token** (or **Inter-Token Latency**): average time elapsed between consecutive generated tokens during the HBM-bandwidth-bound decode phase, directly governing streaming reading speed.
- 🔗 *Related Lesson:* [Inference Physics (Prefill, Decode & Roofline)](12-inference-serving-and-ai-infra/01-inference-physics-prefill-decode-and-roofline.md)

### TTFT (Time to First Token)
- **Definition:** Latency from request arrival until the first output token is emitted—governed by queueing delay, network overhead, and compute-bound prompt prefill (accelerated dramatically by prefix caching).
- 🔗 *Related Lesson:* [Inference Physics (Prefill, Decode & Roofline)](12-inference-serving-and-ai-infra/01-inference-physics-prefill-decode-and-roofline.md)

---

## Y

### YaRN
- **Definition:** Yet another RoPE extensioN method combining NTK-by-parts frequency-band interpolation (leaving high frequencies unscaled while interpolating low frequencies) with attention-logit temperature scaling ($\sqrt{1/t}$) to extend context windows to 128k+ tokens cleanly.
- 🔗 *Related Lesson:* [Positional Encodings & Context Extension](08-transformer-and-nlp-foundations/05-positional-encodings-and-context-extension.md)

---

## Z

### ZeRO / FSDP
- **Definition:** Distributed training memory optimizations (DeepSpeed ZeRO Stages 1/2/3 and PyTorch FSDP) that shard optimizer states, gradients, and model parameters across data-parallel GPUs and all-gather weights on demand to remove redundant 16 bytes/param replication.
- 🔗 *Related Lesson:* [GPU Hardware, Interconnects & Parallelism](12-inference-serving-and-ai-infra/05-gpu-hardware-interconnects-and-parallelism.md)
