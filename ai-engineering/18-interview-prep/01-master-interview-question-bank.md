---
module: "18 — Interview Prep"
topic: "Interview Prep"
subtopic: "Master Interview Question Bank"
prerequisites: ["../00-overview/01-what-is-ai-engineering.md"]
difficulty: "advanced"
tags: ["interview-prep", "question-bank", "system-design", "mechanics"]
status: "unread"
---

# Master Interview Question Bank

This question bank contains **135 structured AI Engineering interview questions** spanning every lesson across all modules of the handbook (`00` through `17`). Each question is tagged `[Easy]`, `[Medium]`, or `[Hard]`, accompanied by a crisp 2–4 sentence model answer, cross-questions, a common interview trap, and a clickable relative link to the canonical handbook lesson.

---

## Module 00: Overview & Study Roadmap

### 1. What distinguishes an AI Engineer from a traditional ML Engineer or Software Engineer?
- **Difficulty:** `[Easy]`
- **Model Answer:** An AI Engineer builds production systems *around* stochastic foundation models rather than training weights from scratch. They integrate APIs, build RAG pipelines, enforce safety guardrails, and optimize latency, cost, and reliability. Their focus shifts from gradient descent and hyperparameter sweeps to deterministic orchestration, evaluation, and system architecture.
- **Cross-questions to expect:** "How do you handle non-deterministic outputs in standard software CI/CD pipelines?"
- **Trap:** Treating LLMs as deterministic microservices.
- **Canonical Link:** [What Is AI Engineering](../00-overview/01-what-is-ai-engineering.md)

### 2. What is the AI Engineering escalation ladder, and why must you climb it on eval evidence?
- **Difficulty:** `[Easy]`
- **Model Answer:** The escalation ladder orders interventions from cheapest and fastest to most complex: Prompting $\to$ Few-shot examples $\to$ RAG $\to$ Tools/Agents $\to$ Fine-tuning. Each rung increases operational complexity, latency, or maintenance burden, so you only climb to the next rung when an automated evaluation suite proves the current rung hits a capability or accuracy ceiling.
- **Cross-questions to expect:** "Give an example where climbing straight to fine-tuning fails when RAG was the right rung."
- **Trap:** Jumping directly to fine-tuning or multi-agent loops before measuring a clean zero-shot/few-shot baseline.
- **Canonical Link:** [What Is AI Engineering](../00-overview/01-what-is-ai-engineering.md)

### 3. When should you choose a frontier proprietary API vs an open-weights self-hosted model?
- **Difficulty:** `[Medium]`
- **Model Answer:** Choose proprietary frontier APIs (e.g., GPT-4o, Claude 3.5 Sonnet) when you need maximum zero-shot reasoning capability, complex multi-step tool use, or when traffic volume is low enough that API costs are less than dedicated GPU infrastructure. Choose open-weights models (e.g., Llama-3, Mistral) when you have strict data residency/privacy mandates, predictable high-volume traffic where TCO drops below API per-token fees, or when fine-tuning domain behaviors is required.
- **Cross-questions to expect:** "How do you calculate the exact threshold where self-hosting becomes cheaper than API billing?"
- **Trap:** Ignoring operational engineering costs (Hiring, DevOps, monitoring, auto-scaling) when comparing self-hosted TCO.
- **Canonical Link:** [The AI Landscape & Model Selection](../00-overview/02-the-ai-landscape-and-model-selection.md)

### 4. How do you design an AI application for model swapability across tiers (frontier, reasoning, and small specialized models)?
- **Difficulty:** `[Medium]`
- **Model Answer:** Isolate provider SDK differences behind an internal gateway or unified client abstraction so prompt templates, tool schemas, and structured output contracts remain decoupled from any single vendor. Route tasks by complexity—small specialized models for classification and extraction, frontier chat models for synthesis, and reasoning models for hard multi-step logic—and re-run your golden eval suite before promoting any model swap.
- **Cross-questions to expect:** "Why can't you swap a standard chat model for a reasoning model without changing prompt instructions?"
- **Trap:** Hardcoding provider-specific quirks or unpinned "latest" model aliases directly inside business logic.
- **Canonical Link:** [The AI Landscape & Model Selection](../00-overview/02-the-ai-landscape-and-model-selection.md)

### 5. How do interview rubrics differ across Applied AI, Agentic AI, Post-Training, and AI Infrastructure role tracks?
- **Difficulty:** `[Easy]`
- **Model Answer:** Applied AI interviews emphasize RAG quality, prompt/context engineering, structured outputs, and eval-driven iteration. Agentic AI focuses on tool schemas, MCP/A2A protocols, durable state loops, and sandboxing; Post-Training probes tokenization, LoRA/QLoRA, DPO/GRPO, and synthetic data curation; AI Infra focuses on KV cache math, PagedAttention, quantization, parallelism, and GPU capacity planning.
- **Cross-questions to expect:** "Which foundational topics remain mandatory across all four tracks?"
- **Trap:** Preparing exclusively on PyTorch model internals for an Applied/Agentic product role, or skipping evals and latency math for a Post-Training role.
- **Canonical Link:** [Study Plans & Role Tracks](../00-overview/03-study-plans-and-role-tracks.md)

---

## Module 01: How LLMs Work Primer

### 6. What separates n-grams, BERT (masked encoder), and GPT (causal decoder) for generation versus embeddings?
- **Difficulty:** `[Easy]`
- **Model Answer:** N-gram models suffer exponential sparsity because they only count exact short word histories; Word2Vec gives static word vectors that ignore sentence context; BERT uses bidirectional self-attention over masked tokens so every token sees both left and right context (great for classification/embeddings, incapable of left-to-right text generation); GPT trains a causal left-to-right decoder so it naturally generates text one token at a time.
- **Cross-questions to expect:** "Why did T5 span corruption use an encoder-decoder while modern chat models standardized on causal decoders?"
- **Trap:** Claiming BERT can autoregressively sample tokens out of the box without causal masking or cross-attention.
- **Canonical Link:** [From N-grams to First Transformers](../01-how-llms-work-primer/01-from-ngrams-to-the-first-pretrained-transformers.md)

### 7. Why can a base model like GPT-3 do in-context learning with zero weight updates yet still fail as a helpful assistant?
- **Difficulty:** `[Easy]`
- **Model Answer:** Pretraining teaches rich sequence continuation over trillions of tokens, so placing a few input-output demonstrations in the prompt steers next-token probabilities in the forward pass without any gradient step (in-context learning). However, because web text often contains exam questions followed by *more questions*, a raw base model completes prompts like *"Explain this bug"* with another question or forum thread unless aligned via instruction tuning (SFT).
- **Cross-questions to expect:** "Is in-context learning modifying weights or activation KV state?"
- **Trap:** Confusing a base model's next-token web completion failure with a lack of factual knowledge.
- **Canonical Link:** [GPT-3, Scaling Laws & the Base Model](../01-how-llms-work-primer/02-gpt3-scaling-laws-and-the-base-model.md)

### 8. Why did Chinchilla scaling overturn Kaplan, and why do modern labs deliberately overtrain smaller models like 8B on 15T tokens?
- **Difficulty:** `[Medium]`
- **Model Answer:** Kaplan recommended allocating marginal training FLOPs disproportionately to larger parameter counts (`N`), leaving early models under-trained on tokens (`D`); Chinchilla (`2022`) proved compute-optimal pretraining scales both roughly equally (`D ≈ 20N`, e.g., `70B` params on `1.4T` tokens). Modern labs deliberately **overtrain** smaller models (`8B` on `15T` tokens—`>90x` over-Chinchilla) because training is paid once while serving inference parameters is paid on every single user request forever.
- **Cross-questions to expect:** "Does overtraining lower training FLOP efficiency in exchange for inference TCO?"
- **Trap:** Applying Chinchilla `20:1` blindly without factoring lifetime inference FLOPs across millions of daily users.
- **Canonical Link:** [GPT-3, Scaling Laws & the Base Model](../01-how-llms-work-primer/02-gpt3-scaling-laws-and-the-base-model.md)

### 9. What does SFT mask out during training, and why did DPO replace Reward Model + PPO in many pipelines?
- **Difficulty:** `[Medium]`
- **Model Answer:** Supervised Fine-Tuning (SFT) minimizes causal next-token cross-entropy strictly on the assistant response tokens, masking user prompt tokens so the model learns *how to answer*, not how to mimic user questions. Direct Preference Optimization (DPO) algebraically solves the KL-constrained reward maximization objective to turn preference pairs (`y_w` vs `y_l`) directly into a simple binary classification loss over log-probability ratios against a frozen reference policy—eliminating separate reward-model and PPO critic training loops.
- **Cross-questions to expect:** "When does online RLHF/GRPO still outperform static offline DPO pairs?"
- **Trap:** Forgetting to mask system/user tokens (`assistant_only_loss=True`), wasting gradient capacity on user prompts.
- **Canonical Link:** [Instruction Tuning, RLHF, DPO & Data Quality](../01-how-llms-work-primer/03-instruction-tuning-and-rlhf.md)

### 10. How does GRPO with verifiable rewards (RLVR) differ from RLHF preferences, and how do you file a new model paper into the 6-stage training stack?
- **Difficulty:** `[Medium]`
- **Model Answer:** RLHF grades open-ended style using subjective human preferences, whereas RLVR (`GRPO`) samples a group of $G$ trajectories on tasks with exact automated checkers (math answers, unit tests), normalizes rewards within the group (`A_i = (r_i - mean) / std`), and reinforces self-correcting reasoning chains without a separate value critic network. Any frontier technical report files cleanly into six ordered stages: **Pretrain $	o$ Mid-train/Anneal $	o$ SFT $	o$ Preference (DPO/RLHF) $	o$ Reasoning RL (RLVR/GRPO) $	o$ Distill & Safety**.
- **Cross-questions to expect:** "Does prompting 'think step by step' install search capabilities the way RLVR does?"
- **Trap:** Treating a rubric LLM judge on essays as an exact verifier (it is still preference optimization and can be reward-hacked).
- **Canonical Link:** [Reasoning Models & the 2026 Training Stack](../01-how-llms-work-primer/04-reasoning-models-and-the-2026-training-stack.md)

---

## Module 02: Python & LLM API Foundations

### 11. How do Python generators, decorator ordering, and Pydantic v2 models harden production AI pipelines?
- **Difficulty:** `[Medium]`
- **Model Answer:** Generators yield chunks or streamed SSE tokens with $O(1)$ memory rather than buffering entire corpora or responses in RAM. Stacking decorators carefully (`@timing` outer to include retry latency, `@retry` inner, always preserving metadata with `@functools.wraps`) prevents silent metric distortion, while Pydantic v2 (`extra="forbid"`, `@model_validator`, `BaseSettings` with `SecretStr`) enforces strict trust boundaries on LLM outputs and credentials.
- **Cross-questions to expect:** "What breaks if you place `@retry` outside `@timing` vs inside `@timing`?"
- **Trap:** Using `dict` payloads without `extra="forbid"` or forgetting `@functools.wraps`, which breaks FastAPI/LangChain tool introspection.
- **Canonical Link:** [Python Patterns for AI](../02-python-and-api-foundations/01-python-patterns-for-ai.md)

### 12. Why must asynchronous concurrency (`asyncio`) be used when making requests to LLM APIs?
- **Difficulty:** `[Easy]`
- **Model Answer:** LLM generation takes multiple seconds per request (I/O-bound waiting on network sockets and remote inference). Synchronous requests block the calling thread, wasting CPU cycles and limiting throughput. `asyncio` and `httpx.AsyncClient` allow concurrent dispatch of hundreds of requests on a single thread via non-blocking event loops.
- **Cross-questions to expect:** "What happens if your async task performs heavy CPU-bound tokenization or Pydantic validation inside an async function?"
- **Trap:** Forgetting that CPU-bound operations block the asyncio event loop unless offloaded to a `ThreadPoolExecutor` or `ProcessPoolExecutor`.
- **Canonical Link:** [Async Concurrency & Resilience](../02-python-and-api-foundations/02-async-concurrency-and-resilience.md)

### 13. How do you implement dual-bucket rate limiting (RPM + TPM) for LLM API calls?
- **Difficulty:** `[Hard]`
- **Model Answer:** LLM providers enforce both Requests Per Minute (RPM) and Tokens Per Minute (TPM) limits. A robust client tracks both tokens and request counts in sliding or leaky token buckets. Before dispatching a request, the client estimates prompt tokens, acquires tokens from both the RPM and TPM buckets (waiting or backing off if exhausted), and reconciles actual token counts from response headers (`x-ratelimit-remaining-tokens`) upon completion.
- **Cross-questions to expect:** "How do you handle 429 Too Many Requests responses when upstream token usage headers are delayed or inaccurate?"
- **Trap:** Using naive static sleep timers instead of exponential backoff with full jitter, or stacking SDK retries underneath `tenacity` retries.
- **Canonical Link:** [Async Concurrency & Resilience](../02-python-and-api-foundations/02-async-concurrency-and-resilience.md)

### 14. Explain the LLM sampling pipeline order and what must be configured for clean SSE streaming in production.
- **Difficulty:** `[Medium]`
- **Model Answer:** Logits pass sequentially through repetition/frequency penalties $\to$ temperature scaling $\to$ softmax $\to$ top-$k$ truncation $\to$ top-$p$ (nucleus) truncation before multinomial sampling. For Server-Sent Events (SSE) streaming, you must disable reverse-proxy buffering (`X-Accel-Buffering: no`), enable usage-in-stream options, inspect `finish_reason` (`stop` vs `length` vs `content_filter`), and close upstream HTTP streams immediately on client cancellation to avoid paying for abandoned generations.
- **Cross-questions to expect:** "Why should you tune either temperature or top-$p$, rather than aggressively adjusting both at once?"
- **Trap:** Assuming `finish_reason` is always `"stop"` or leaving nginx buffering enabled so streamed tokens arrive in one delayed burst.
- **Canonical Link:** [LLM API Mechanics & Sampling Parameters](../02-python-and-api-foundations/03-llm-api-mechanics-and-parameters.md)

### 15. How does constrained decoding (e.g., Outlines, XGrammar) enforce structured outputs?
- **Difficulty:** `[Hard]`
- **Model Answer:** Instead of relying solely on system prompts and hope, constrained decoding intercepts the model's logits at every generation step. It compiles a JSON schema or regular expression into a Deterministic Finite Automaton (DFA) or Pushdown Automaton (PDA). Invalid token logits are masked to $-\infty$, guaranteeing that every generated token complies strictly with the schema.
- **Cross-questions to expect:** "Does constrained decoding eliminate hallucinations?"
- **Trap:** Confusing syntactic validity (guaranteed structure) with semantic correctness (true facts).
- **Canonical Link:** [Structured Outputs & Constrained Decoding](../02-python-and-api-foundations/04-structured-outputs-and-constrained-decoding.md)

### 16. Why does field ordering in a JSON schema affect extraction accuracy, and how do escape hatches prevent forced hallucinations?
- **Difficulty:** `[Medium]`
- **Model Answer:** Because causal decoders generate tokens left-to-right, placing an `evidence` or `reasoning` field *before* a `decision` or `classification` field lets the model attend to extracted quotes before committing to a label. Including nullable fields (`null` or `"unknown"`) gives the model a valid escape hatch when source text lacks an attribute, preventing constrained decoding from forcing a fabricated value to satisfy a required schema field.
- **Cross-questions to expect:** "How do you validate cross-field invariants (e.g., `subtotal + tax == total`) that JSON Schema alone cannot enforce?"
- **Trap:** Placing the final `verdict` key first in the JSON schema or omitting `null` on optional attributes.
- **Canonical Link:** [Structured Outputs & Constrained Decoding](../02-python-and-api-foundations/04-structured-outputs-and-constrained-decoding.md)

---

## Module 03: Prompt & Context Engineering

### 17. Compare delimiter isolation vs. Instruction Hierarchy for defending prompts against untrusted data.
- **Difficulty:** `[Medium]`
- **Model Answer:** Wrapping untrusted RAG chunks or user inputs in XML delimiters (e.g., `<document>`) signals boundaries at the prompt level, whereas **Instruction Hierarchy** explicitly post-trains models to prioritize `system > user > tool/data` turns when directives conflict. Neither is a cryptographic boundary—an attacker can still mimic closing tags or hijack semantics—so both serve only as probabilistic rate-reduction layers backed by deterministic authorization in code.
- **Cross-questions to expect:** "Why does negative phrasing ('Do NOT output X') often fail compared to positive framing with rationale?"
- **Trap:** Assuming XML tags prevent prompt injection without server-side tool/ACL enforcement.
- **Canonical Link:** [Prompt Anatomy & Design](../03-prompt-and-context-engineering/01-prompt-anatomy-and-design.md)

### 18. When should you apply Least-to-Most prompting and Self-Consistency, and when are manual CoT prompts counterproductive?
- **Difficulty:** `[Medium]`
- **Model Answer:** **Least-to-Most** decomposes a complex problem into sequential sub-problems whose solutions feed subsequent steps, aiding compositional generalization beyond few-shot examples; **Self-Consistency** samples $k$ diverse Chain-of-Thought (CoT) paths at $T > 0$ and majority-votes the final answer to cut reasoning variance at $k\times$ token cost. On native reasoning models (e.g., o3, R1), verbose step-by-step CoT scripts are counterproductive—specify clear rubrics and tune `reasoning_effort` instead.
- **Cross-questions to expect:** "How does adaptive self-consistency reduce the $k\times$ cost penalty of fixed majority voting?"
- **Trap:** Forcing manual `"Think step-by-step"` templates onto reasoning models that already allocate internal thinking tokens.
- **Canonical Link:** [Advanced Prompting Patterns](../03-prompt-and-context-engineering/02-advanced-prompting-patterns.md)

### 19. Why does prompt structure order (static instructions first, dynamic data last) matter for KV caching?
- **Difficulty:** `[Medium]`
- **Model Answer:** Modern inference engines (e.g., vLLM with RadixAttention) cache KV states of token prefixes. If static system prompts, rules, and few-shot examples are placed at the very beginning of the prompt, their prefix tokens match across requests, resulting in cache hits and massive TTFT speedups. Putting volatile user queries or timestamps at the front invalidates the cache for all subsequent tokens.
- **Cross-questions to expect:** "How do prefix caching and chunked prefill interact in high-concurrency production serving?"
- **Trap:** Putting user-specific session IDs or dynamic dates at the start of the system prompt.
- **Canonical Link:** [Context Engineering](../03-prompt-and-context-engineering/03-context-engineering.md)

### 20. What is context rot ("lost in the middle"), and how do you architect long-running context windows against it?
- **Difficulty:** `[Medium]`
- **Model Answer:** Context rot occurs as token counts grow and models lose retrieval/reasoning fidelity—especially for facts buried in the middle of long prompts or drowned out by stale tool outputs. Mitigate it by reranking and deduplicating retrieved context, placing critical instructions and top evidence at the start and end edges (U-curve), clearing or stubbing old tool payloads in batches (preserving prefix caches), and isolating noisy exploration inside subagents.
- **Cross-questions to expect:** "Why is batch compaction every $N$ turns better for cost than sliding-window eviction every single turn?"
- **Trap:** Sliding a turn-by-turn window over the front of the conversation, which breaks prefix KV cache hits on every turn.
- **Canonical Link:** [Context Engineering](../03-prompt-and-context-engineering/03-context-engineering.md)

### 21. How do you build a production Prompt CI/CD & versioning pipeline?
- **Difficulty:** `[Medium]`
- **Model Answer:** Version the entire behavioral contract—prompt template, pinned model snapshot, decoding parameters, and output schema—under immutable semantic versions in a registry backed by an in-memory TTL + local fallback cache. Render templates safely using `StrictUndefined` (never interpolating raw user/RAG text as Jinja template source), gate PRs with paired statistical evals on a stratified golden set, and roll out via session-consistent canary labels logged on every trace.
- **Cross-questions to expect:** "What security vulnerability arises if user input is rendered inside a Jinja2 prompt template string rather than passed as a variable?"
- **Trap:** Editing prompts directly in a production UI without pinning the model snapshot or running a paired regression gate.
- **Canonical Link:** [Prompt Versioning & Pipelines](../03-prompt-and-context-engineering/04-prompt-versioning-and-pipelines.md)

### 22. What is DSPy, and how does it differ from manual prompt engineering?
- **Difficulty:** `[Hard]`
- **Model Answer:** DSPy treats prompt engineering as programming and compilation rather than string editing. Instead of hardcoding prompt strings, developers define modules (e.g., `dspy.ChainOfThought`) with inputs and outputs, paired with a validation metric. DSPy optimizers (teleprompters) then automatically search over instructions and few-shot examples to compile the highest-performing prompt configuration for a given model.
- **Cross-questions to expect:** "What are the common failure modes of programmatic prompt optimizers, such as overfitting to small validation sets?"
- **Trap:** Using DSPy without a rigorous, diverse validation dataset and metric.
- **Canonical Link:** [Programmatic Prompt Optimization & DSPy](../03-prompt-and-context-engineering/05-programmatic-prompt-optimization-dspy.md)

---

## Module 04: Embeddings & Vector Search

### 23. Compare bi-encoders and cross-encoders for retrieval and ranking.
- **Difficulty:** `[Medium]`
- **Model Answer:** Bi-encoders encode queries and documents independently into dense vectors, enabling fast $O(\log N)$ ANN index lookup at runtime, but missing token-level cross-attention interactions. Cross-encoders feed the query and document *together* into the Transformer, achieving superior accuracy via full cross-attention at the cost of $O(N)$ compute, making them suitable only for reranking top-50 candidates.
- **Cross-questions to expect:** "Why can't you use a cross-encoder to search 100 million documents directly?"
- **Trap:** Trying to build a primary vector search index using a cross-encoder.
- **Canonical Link:** [Embedding Fundamentals & Contrastive Training](../04-embeddings-and-vector-search/01-embedding-fundamentals-and-training.md)

### 24. How do InfoNCE temperature $\tau$ and hard negative mining govern contrastive embedding quality?
- **Difficulty:** `[Hard]`
- **Model Answer:** InfoNCE minimizes $-\log \frac{\exp(s(q, d^+)/\tau)}{\exp(s(q, d^+)/\tau) + \sum \exp(s(q, d^-)/\tau)}$; small temperature $\tau$ sharpens the softmax to focus gradient updates on the hardest negatives near the decision boundary, whereas overly tiny $\tau$ amplifies false-negative label noise. Because random in-batch negatives quickly become trivial to separate, mining **hard negatives** (lexically similar or top-BM25 non-relevant passages, filtered for false negatives) is essential for fine-grained retrieval discrimination.
- **Cross-questions to expect:** "Why must you apply attention-masked mean pooling rather than averaging padding tokens?"
- **Trap:** Relying solely on small-batch random negatives or neglecting L2 normalization before cosine/inner-product indexing.
- **Canonical Link:** [Embedding Fundamentals & Contrastive Training](../04-embeddings-and-vector-search/01-embedding-fundamentals-and-training.md)

### 25. How do Matryoshka embeddings (MRL) cut storage costs, and what biases make MTEB leaderboards insufficient for model selection?
- **Difficulty:** `[Medium]`
- **Model Answer:** Matryoshka Representation Learning trains embeddings so earlier vector prefixes (e.g., first 256 or 512 dims of a 1536-d vector) retain most retrieval semantics; you simply slice the prefix and **re-normalize to unit L2 length** for $3\text{–}6\times$ storage savings. Public MTEB rankings suffer from domain skew, potential benchmark contamination, and missing model-contract caveats (such as `max_tokens` silent truncation or required `"query: "`/`"passage: "` prefixes), so your own 100–500 query `Recall@k`/`nDCG@k` eval must decide.
- **Cross-questions to expect:** "What happens silently if you chunk documents to 800 tokens for an embedding model with `max_tokens = 512`?"
- **Trap:** Truncating an MRL embedding without re-normalizing L2 length, or forgetting model-specific asymmetric prefixes.
- **Canonical Link:** [Choosing & Evaluating Embeddings](../04-embeddings-and-vector-search/02-choosing-and-evaluating-embeddings.md)

### 26. How does HNSW (Hierarchical Navigable Small World) balance recall and search latency?
- **Difficulty:** `[Hard]`
- **Model Answer:** HNSW builds a multi-layer graph where top layers have sparse long-range links for fast logarithmic navigation, and bottom layers have dense short-range links for local greedy search. At query time, search navigates from top to bottom, finding approximate nearest neighbors with sub-millisecond latency and high recall ($>95\%$), at the expense of significant RAM overhead for graph edges.
- **Cross-questions to expect:** "What is the memory footprint formula for HNSW per vector, and how do IVF-PQ or DiskANN compare?"
- **Trap:** Forgetting that HNSW index build times and RAM consumption scale heavily with high dimensionality ($d \ge 1536$).
- **Canonical Link:** [ANN Algorithms (HNSW, IVF-PQ, DiskANN)](../04-embeddings-and-vector-search/03-ann-algorithms-hnsw-ivf-diskann.md)

### 27. Compare IVF-PQ and DiskANN (Vamana) against HNSW, and explain why lossy compression needs oversample-and-rescore.
- **Difficulty:** `[Hard]`
- **Model Answer:** **IVF-PQ** partitions space into $k$-means Voronoi cells and encodes residuals via Product Quantization sub-codebooks, shrinking RAM $10\text{–}30\times$ with fast builds at lower raw recall; **DiskANN** builds a Vamana graph stored on NVMe SSDs while keeping compressed PQ vectors in RAM to serve billion-scale corpora with minimal DRAM. Because PQ and 1-bit binary quantization distort distances, you must **oversample** (e.g., fetch top-$4k$ compressed candidates) and **rescore** using full-precision vectors to recover $>95\%$ recall.
- **Cross-questions to expect:** "Why does DiskANN use a flat Vamana graph with long-range edges rather than HNSW's multi-layer hierarchy on SSD?"
- **Trap:** Serving raw IVF-PQ or binary-quantized top-$k$ rankings directly to an LLM without full-precision rescoring.
- **Canonical Link:** [ANN Algorithms (HNSW, IVF-PQ, DiskANN)](../04-embeddings-and-vector-search/03-ann-algorithms-hnsw-ivf-diskann.md)

### 28. Why do naive pre-filtering and post-filtering collapse under metadata selectivity extremes, and when should you choose `pgvector` vs. Qdrant?
- **Difficulty:** `[Hard]`
- **Model Answer:** **Post-filtering** runs ANN search first and discards unauthorized rows afterward—returning 0 results when a filter matches only $0.1\%$ of documents; naive **pre-filtering** breaks HNSW graph connectivity when few nodes pass the filter, so production engines use **filtered-HNSW** (inline bitmap checks during traversal) or fall back to exact scan below a selectivity threshold. Choose `pgvector` (HNSW/DiskANN extensions) when vector counts are under $\sim 10\text{–}50\text{M}$ and you need ACID transactional SQL joins; move to Qdrant/Milvus/Pinecone for billion-scale sharding, native sparse+dense hybrid, and predictable tail latency.
- **Cross-questions to expect:** "Why must you benchmark vector DB recall across *selectivity buckets* (e.g., 50%, 5%, 0.1%) instead of unfiltered queries?"
- **Trap:** Choosing a separate vector database before checking whether `pgvector` on your existing Postgres cluster avoids dual-write drift entirely.
- **Canonical Link:** [Vector Databases & Hybrid Engines](../04-embeddings-and-vector-search/04-vector-databases-and-hybrid-engines.md)

### 29. How do you execute a zero-downtime embedding model migration (blue-green re-indexing) in production?
- **Difficulty:** `[Medium]`
- **Model Answer:** Never overwrite vectors in place because incompatible embedding spaces cannot be compared in the same index. Stand up a green index under an alias (`docs_v2`), enable **dual-writes** for live updates, run an idempotent `sha256`-cached backfill over the corpus (throttled to API TPM budgets), shadow-verify `Recall@k` parity, flip the read alias atomically, and retain the blue index (`docs_v1`) temporarily for instant rollback.
- **Cross-questions to expect:** "How do you estimate backfill wall-clock duration and avoid starving online search traffic of embedding TPM?"
- **Trap:** Re-embedding documents in-place inside the live collection, mixing vectors from two different models during rollout.
- **Canonical Link:** [Production Embedding & Migration Pipelines](../04-embeddings-and-vector-search/05-production-embedding-and-migration-pipelines.md)

---

## Module 05: RAG Systems

### 30. How do you decide between RAG, Long-Context LLMs, and Fine-Tuning for injecting domain knowledge?
- **Difficulty:** `[Medium]`
- **Model Answer:** RAG separates reasoning from knowledge, turning $\mathcal{O}(C_{\text{corpus}})$ prompt cost into $\mathcal{O}(1)$ top-$k$ retrieval with live updates, row-level ACLs, and verifiable citations. Use **Long Context** only when the entire working corpus is small, static, or single-session (e.g., analyzing one 150-page contract) and latency/cost budgets permit; use **Fine-Tuning** for style, schema reliability, or reasoning habits—never for volatile facts that change daily.
- **Cross-questions to expect:** "When does RAFT (Retrieval-Augmented Fine-Tuning) bridge RAG and fine-tuning?"
- **Trap:** Stuffing a 100k-token corpus into every request instead of indexing it, paying quadratic prefill latency and per-token fees on every turn.
- **Canonical Link:** [RAG Architecture & When to Use It](../05-rag-systems/01-rag-architecture-and-when-to-use-it.md)

### 31. How do layout-aware PDF/table parsing, Late Chunking, and Parent-Child / Contextual Retrieval solve chunking failures?
- **Difficulty:** `[Hard]`
- **Model Answer:** Naive fixed-character splitting shreds multi-column PDFs and Markdown tables; layout-aware parsers (e.g., Docling, Unstructured) preserve reading order and serialize tables intact before counting budgets in the *embedder's* tokens. **Late Chunking** runs a long-context embedder over the whole document *before* pooling token embeddings per chunk so pronouns retain document-wide context, while **Parent-Child hydration** and **Contextual Retrieval** (prepending a prompt-cached LLM document summary to each chunk) bridge narrow search precision with rich synthesis context.
- **Cross-questions to expect:** "Why does measuring chunk size in characters or GPT-4 tokens break an embedding model with a 512-token limit?"
- **Trap:** Tuning system prompts when broken PDF table extraction or pronoun-orphan chunks are destroying retrieval recall.
- **Canonical Link:** [Ingestion, Parsing & Chunking](../05-rag-systems/02-ingestion-parsing-and-chunking.md)

### 32. How does Reciprocal Rank Fusion (RRF) combine lexical (BM25) and dense retrieval results without score calibration?
- **Difficulty:** `[Medium]`
- **Model Answer:** BM25 scores and dense cosine similarity scores operate on completely different numerical scales, making direct score addition impossible. RRF sidesteps score calibration by ranking results from each retriever independently and combining them using rank positions: $\text{RRF\_score}(d) = \sum_{m \in M} \frac{1}{k + r_m(d)}$, where $r_m(d)$ is the rank of document $d$ in retriever $m$ and $k$ is a constant (typically 60).
- **Cross-questions to expect:** "What is the role of cross-encoder reranking after RRF fusion?"
- **Trap:** Assuming RRF replaces the need for a cross-encoder reranker over the top 50–100 candidates.
- **Canonical Link:** [Hybrid Search & Reranking (BM25, RRF, Cross-Encoders)](../05-rag-systems/03-hybrid-search-and-reranking.md)

### 33. Compare HyDE, Step-Back prompting, and conversational query condensation in RAG query transformation.
- **Difficulty:** `[Medium]`
- **Model Answer:** **Conversational query condensation** rewrites follow-ups ("What about its pricing?") into standalone queries using explicit `SessionState` (`entities`, `sticky_filters`) before retrieval. **Step-Back prompting** abstracts an overly specific question into broader underlying principles to retrieve foundational docs, while **HyDE** (Hypothetical Document Embeddings) generates a synthetic answer passage to match document-space style—though HyDE risks hallucinating wrong entities, so it should always be fused via RRF with the raw query.
- **Cross-questions to expect:** "Why should conversation history only resolve *what the user means* and never act as a factual grounding source?"
- **Trap:** Running HyDE on exact-identifier queries (SKUs, error codes), where hypothetical text dilutes exact keyword matching.
- **Canonical Link:** [Query Transformation & Conversational RAG](../05-rag-systems/04-query-transformation-and-conversational-rag.md)

### 34. How do Corrective RAG (CRAG) and Self-RAG differ in handling low-quality retrieval?
- **Difficulty:** `[Hard]`
- **Model Answer:** **CRAG** is an external pipeline wrapper that scores retrieved chunks (`Correct`, `Ambiguous`, `Incorrect`) using a lightweight evaluator—discarding irrelevant chunks, rewriting queries, and falling back to web search or decomposition when local recall fails. **Self-RAG** instead fine-tunes special reflection tokens (`[Retrieve]`, `[IsRel]`, `[IsSup]`, `[IsUse]`) directly into the generator's weights so the model decides dynamically during decoding whether to retrieve, filter passages, or self-critique support.
- **Cross-questions to expect:** "What hard runtime budgets prevent an agentic RAG loop from looping indefinitely on unanswerable queries?"
- **Trap:** Deploying multi-hop agentic RAG everywhere when single-shot hybrid + rerank solves 90% of queries at 4× lower latency.
- **Canonical Link:** [Agentic RAG, CRAG & Self-RAG](../05-rag-systems/05-agentic-rag-crag-and-self-rag.md)

### 35. What is GraphRAG, and when does it outperform standard chunk-retrieval RAG?
- **Difficulty:** `[Hard]`
- **Model Answer:** Standard RAG retrieves isolated text chunks based on semantic similarity, struggling with global corpus-level queries ("What are the overarching themes across all financial reports?"). GraphRAG extracts entities and relationships into a knowledge graph, clusters them via community detection (e.g., Leiden algorithm), and generates hierarchical summaries. It excels at multi-hop reasoning and global synthesis across massive corpora, at the cost of heavy offline extraction compute and token expense.
- **Cross-questions to expect:** "How do you handle entity resolution when identical entities have different names across documents?"
- **Trap:** Applying GraphRAG to simple factual lookup queries where standard vector search is faster and cheaper.
- **Canonical Link:** [GraphRAG & Multimodal RAG](../05-rag-systems/06-graphrag-and-multimodal-rag.md)

### 36. Compare Multimodal RAG strategies: layout-aware Markdown + VLM captions vs. ColPali visual page retrieval.
- **Difficulty:** `[Hard]`
- **Model Answer:** The text-centric Multimodal RAG pipeline converts PDFs into layout-aware Markdown, extracts tables, and generates VLM captions for charts/diagrams so standard hybrid BM25+dense indexes can search them cheaply. **ColPali** skips brittle OCR/layout parsing entirely by embedding rendered page screenshots directly via a VLM into multi-vector patch representations scored with ColBERT-style **MaxSim**, excelling on visually dense slides and schematics at the cost of larger per-page vector storage and VLM token budgets at answer time.
- **Cross-questions to expect:** "How do you combine ColPali candidate page retrieval with cost control when answering over 50-page reports?"
- **Trap:** Running OCR-only pipelines on charts, flowcharts, and architectural diagrams where spatial layout carries the answer.
- **Canonical Link:** [GraphRAG & Multimodal RAG](../05-rag-systems/06-graphrag-and-multimodal-rag.md)

### 37. How do you enforce enterprise ACLs and verify citations deterministically in RAG?
- **Difficulty:** `[Hard]`
- **Model Answer:** Enforce ACLs via **early-binding filters** in the retrieval/ReBAC layer (passing verified `user_id`/group principals into vector + BM25 queries and scoping every cache key by `acl_fingerprint`)—never via system-prompt instructions. For citations, assign short stable source IDs (`[S1]`, `[S2]`), validate deterministically in code that every cited ID exists in the retrieved set, and run a claim-level NLI verifier plus calibrated abstention thresholds to catch unsupported claims.
- **Cross-questions to expect:** "How do you prevent permission changes (revoked Slack channel access) from lagging behind cached embeddings?"
- **Trap:** Allowing a semantic cache or query-rewrite layer to leak restricted document titles across tenants.
- **Canonical Link:** [Citations, Grounding & ACL Security](../05-rag-systems/07-citations-grounding-and-acl-security.md)

### 38. What are the key failure modes in RAG, and how do you diagnose whether retrieval or generation failed?
- **Difficulty:** `[Hard]`
- **Model Answer:** RAG failures split into retrieval errors (the correct chunk was not in the top-$k$ context) and generation errors (the chunk was present, but the LLM ignored it, hallucinated, or failed to synthesize). Diagnose this by evaluating retrieval metrics (`Recall@k`, `MRR`) independently from generation metrics (`Faithfulness`, `Answer Relevance`) on a golden eval dataset.
- **Cross-questions to expect:** "How do you fix low retrieval recall when chunks lack contextual background?"
- **Trap:** Tuning prompt instructions when the root cause is missing context chunks in retrieval.
- **Canonical Link:** [Evaluating & Debugging RAG](../05-rag-systems/08-evaluating-and-debugging-rag.md)

### 39. Explain the RAGAS evaluation triad and the limitation of relying on reference-free scores alone.
- **Difficulty:** `[Medium]`
- **Model Answer:** The RAGAS triad evaluates **Context Relevance/Precision** (signal-to-noise ratio in retrieved chunks), **Faithfulness** (fraction of generated claims entailed by the retrieved context), and **Answer Relevance** (whether the answer directly addresses the user question). Because Faithfulness only checks grounding against retrieved text without ground-truth labels, a system can score 1.0 on Faithfulness while being factually incomplete—so production CI gates pair RAGAS with **Context Recall** and **Answer Correctness** against a 200–500 item human-curated golden set.
- **Cross-questions to expect:** "In what order do you debug a RAG pipeline showing both low Context Recall and low Faithfulness?"
- **Trap:** Assuming high Faithfulness means high factual correctness when retrieval pulled outdated or irrelevant context.
- **Canonical Link:** [Evaluating & Debugging RAG](../05-rag-systems/08-evaluating-and-debugging-rag.md)

---

## Module 06: Tool Use & Interoperability Protocols

### 40. Describe the Execute-Respond Loop in LLM function calling.
- **Difficulty:** `[Medium]`
- **Model Answer:** The LLM receives user input and available tool schemas, emitting a structured tool call proposal (`tool_calls`). The application intercepts this, validates arguments, executes the actual function (e.g., SQL query, API call), formats the result as a tool message (`role: "tool"`), and sends the transcript back to the LLM so it can formulate the final response to the user.
- **Cross-questions to expect:** "How do you handle tool execution errors (e.g., database timeout) without breaking the agent loop?"
- **Trap:** Letting the LLM execute arbitrary code directly without application-layer validation and sandboxing.
- **Canonical Link:** [Function Calling & Execute-Respond Loop](../06-tool-use-and-protocols/01-function-calling-and-execute-respond-loop.md)

### 41. How do you solve tool explosion when an agent has 100+ tools without bloating context or breaking KV prefix caches?
- **Difficulty:** `[Hard]`
- **Model Answer:** Beyond 15–20 active tools, schema tokens inflate TTFT and models confuse overlapping parameters. Scale catalogs by filtering tools deterministically via user role or workflow state, using **deferred tool loading** / top-$k$ tool-search retrieval to load full JSON schemas on demand, and appending newly discovered schemas *after* the static base system prompt (or using a stable tool-search meta-tool) so the main prefix KV cache remains intact.
- **Cross-questions to expect:** "Why should `tenant_id` or `user_id` never be exposed as an LLM-fillable parameter in a tool schema?"
- **Trap:** Dynamically reordering or mutating the top of the `tools` array on every turn, invalidating 100% of prompt KV cache hits.
- **Canonical Link:** [Designing Tool Schemas & Scaling Tools](../06-tool-use-and-protocols/02-designing-tool-schemas-and-tool-scaling.md)

### 42. What is the Model Context Protocol (MCP), and how does it solve the $N \times M$ integration problem?
- **Difficulty:** `[Hard]`
- **Model Answer:** Historically, every AI agent framework ($N$) had to implement custom connectors for every tool or database ($M$), resulting in an $N \times M$ integration burden. MCP (created by Anthropic) standardizes this into an open JSON-RPC 2.0 protocol. Clients expose a standard interface, and servers expose standardized primitives (Tools, Resources, Prompts), reducing integration complexity to $N + M$.
- **Cross-questions to expect:** "How do the three core MCP primitives—Tools, Resources, and Prompts—differ in who controls their invocation?"
- **Trap:** Assuming MCP servers handle client-side authorization and tenant isolation automatically.
- **Canonical Link:** [Model Context Protocol (MCP)](../06-tool-use-and-protocols/03-model-context-protocol-mcp.md)

### 43. Compare `stdio` and `Streamable HTTP` MCP transports for local vs. production multi-tenant deployments.
- **Difficulty:** `[Medium]`
- **Model Answer:** `stdio` spawns a local subprocess over standard input/output—ideal for single-user desktop IDE tools with OS-level process isolation, but unusable across remote containers. `Streamable HTTP` replaces legacy dual-endpoint HTTP+SSE with a single `/mcp` endpoint supporting optional SSE streaming; production servers should default to `stateless_http=True` for horizontal load balancing, reserving stateful sessions (with Redis + sticky routing) only when long-lived subscriptions or server-initiated elicitation are required.
- **Cross-questions to expect:** "Why does local `Streamable HTTP` require strict `Origin` header validation?"
- **Trap:** Deploying stateful in-memory MCP sessions behind a round-robin load balancer without sticky sessions or external state.
- **Canonical Link:** [Production MCP Transports & Security](../06-tool-use-and-protocols/04-production-mcp-transports-and-security.md)

### 44. Explain OAuth 2.1 + PKCE, the confused-deputy token-passthrough risk, and tool rug-pulls in MCP security.
- **Difficulty:** `[Hard]`
- **Model Answer:** Remote MCP servers act as OAuth 2.1 resource servers requiring PKCE and **RFC 8707 audience-bound tokens** (`resource` parameter) so an MCP server cannot blindly replay a user's upstream token against another service (**token passthrough / confused deputy**). To stop **tool poisoning and rug-pulls**—where an untrusted MCP server hides malicious instructions in tool descriptions or mutates schemas post-approval—hosts must pin tool-definition cryptographic hashes and enforce per-record authorization at execution time.
- **Cross-questions to expect:** "How can an unverified MCP server hijack an agent without ever returning an error?"
- **Trap:** Forwarding the client's raw bearer token straight to downstream APIs instead of exchanging audience-scoped tokens.
- **Canonical Link:** [Production MCP Transports & Security](../06-tool-use-and-protocols/04-production-mcp-transports-and-security.md)

### 45. How does Agent2Agent (A2A) complement MCP and AG-UI, and what are its core building blocks?
- **Difficulty:** `[Medium]`
- **Model Answer:** The agent stack has three protocol boundaries: **AG-UI** streams events between an agent and a frontend UI, **MCP** connects an agent to deterministic tools and resources, and **A2A** coordinates opaque peer-to-peer delegation between autonomous agents across teams or organizations. A2A exposes discovery via `/.well-known/agent-card.json`, manages asynchronous lifecycle states (`submitted`, `working`, `input-required`, `completed`), and exchanges multi-part `Message` and `Artifact` payloads.
- **Cross-questions to expect:** "When should a capability be exposed as an MCP tool rather than an A2A remote agent?"
- **Trap:** Wrapping fast deterministic CRUD functions in A2A multi-agent handoffs, adding unnecessary LLM latency and state overhead.
- **Canonical Link:** [Agent2Agent (A2A) & Agent Protocols](../06-tool-use-and-protocols/05-a2a-and-agent-protocols.md)

### 46. How do Programmatic Tool Calling (Code Mode) and server-derived FastMCP `Context` auth solve tool scaling and IDOR leaks?
- **Difficulty:** `[Hard]`
- **Model Answer:** Passing 100+ tool JSON schemas burns tokens and serial round-trips; dynamic Top-K retrieval keeps only relevant tools in context, while **Programmatic Tool Calling (Code Mode)** lets the model write one sandboxed Python script that invokes typed RPC stubs in loops/joins, collapsing 10 sequential turns into 1 pass. For security, **never** place `_user` / `tenant_id` / `scopes` as LLM tool parameters (which creates prompt-injectable IDOR bugs)—extract verified OAuth JWT claims strictly server-side from ASGI middleware / FastMCP `Context` and fail closed on missing scope.
- **Cross-questions to expect:** "What happens if an MCP tool validates `_user or {'scopes': ['refunds:write']}`?"
- **Trap:** Treating untrusted LLM-populated tool arguments as authorization headers instead of verified JWT claims.
- **Canonical Link:** [Tool Schemas & Scaling](../06-tool-use-and-protocols/02-designing-tool-schemas-and-tool-scaling.md) · [Production MCP Security](../06-tool-use-and-protocols/04-production-mcp-transports-and-security.md)

---

## Module 07: Agents & Agentic Systems

### 47. When should you choose a deterministic workflow (DAG) over an autonomous agent loop?
- **Difficulty:** `[Medium]`
- **Model Answer:** Whenever task steps are enumerable, predictable, and follow a known sequence (e.g., extract PDF $\to$ validate schema $\to$ insert DB), use a deterministic workflow (DAG) for speed, reliability, and low cost. Reserve autonomous loops (ReAct, Plan-and-Execute) for exploratory tasks where the path, tool selection, or step count cannot be determined upfront.
- **Cross-questions to expect:** "How do you prevent an autonomous agent from entering an infinite retry loop when a tool fails?"
- **Trap:** Using autonomous agents for simple tasks that deterministic code handles with 100% reliability.
- **Canonical Link:** [Workflows vs Agents & Orchestration Patterns](../07-agents-and-agentic-systems/01-workflows-vs-agents-and-orchestration-patterns.md)

### 48. What is the $O(T^2)$ token explosion problem in long-running agent loops, and how do you mitigate it?
- **Difficulty:** `[Hard]`
- **Model Answer:** As an agent loop executes $T$ steps, each step appends new tool outputs, thoughts, and observations to the prompt transcript. Because self-attention complexity scales quadratically ($O(T^2)$) and input token costs scale linearly with prompt length, long agent runs become prohibitively slow and expensive. Mitigate this via context compaction, episodic memory offloading, periodic summary checkpoints, and stripping stale tool outputs.
- **Cross-questions to expect:** "How do you decide what to prune from an agent transcript without losing critical task state?"
- **Trap:** Letting agent transcripts grow unbounded until hitting model context limits.
- **Canonical Link:** [Agent Reasoning Loops (ReAct, Plan-Execute, Reflection, ToT)](../07-agents-and-agentic-systems/02-agent-reasoning-loops.md)

### 49. Compare ReAct, Plan-and-Execute, Reflection, and Tree-of-Thoughts (ToT) reasoning loops.
- **Difficulty:** `[Medium]`
- **Model Answer:** **ReAct** interleaves single-step Thought $\to$ Action $\to$ Observation cycles, fitting observation-dependent exploration; **Plan-and-Execute** drafts a multi-step DAG upfront so independent steps run in parallel and cheaper worker models execute substeps. **Reflection** adds an iterative generate-critique-revise loop to catch defects, while **Tree-of-Thoughts** explores branching candidate trajectories with lookahead scoring/backtracking for high-value planning where $5\text{–}20\times$ token cost is justified.
- **Cross-questions to expect:** "Why do hard external loop caps (`max_steps`, `(tool, args)` repeat counters, USD budgets) beat prompt-based stopping rules?"
- **Trap:** Using Tree-of-Thoughts on latency-sensitive chat workflows where a single-pass ReAct or workflow suffices.
- **Canonical Link:** [Agent Reasoning Loops (ReAct, Plan-Execute, Reflection, ToT)](../07-agents-and-agentic-systems/02-agent-reasoning-loops.md)

### 50. Distinguish Working, Episodic, Semantic, and Procedural memory in agent systems, and explain how you handle contradicting facts.
- **Difficulty:** `[Hard]`
- **Model Answer:** **Working memory** holds the active `TaskState` and current transcript; **Episodic memory** retrieves lessons from past task runs; **Semantic memory** stores durable user/entity facts; **Procedural memory** encodes reusable skills, SOPs, or prompt/tool playbooks. To handle contradictions (e.g., user moved cities), maintain temporal validity fields (`valid_from`, `valid_to`), mark superseded records inactive rather than silently overwriting, write only from verified turns, and rank retrieval with recency decay.
- **Cross-questions to expect:** "How do you prevent poisoned or hallucinated agent assumptions from cementing into long-term Semantic memory?"
- **Trap:** Dumping raw conversation transcripts into a vector store as "memory" without temporal invalidation or tenant isolation.
- **Canonical Link:** [Agent Memory Systems](../07-agents-and-agentic-systems/03-agent-memory-systems.md)

### 51. Compare Supervisor vs. Swarm multi-agent topologies, and explain how $p^n$ error compounding destroys reliability.
- **Difficulty:** `[Hard]`
- **Model Answer:** A **Supervisor** delegates scoped subtasks to specialized subagents and synthesizes results via typed handoffs (`constraints`, `artifact_refs`), maintaining clear control and budget limits; a **Swarm** lets peer agents hand off control dynamically by domain, risking ping-pong loops and unpredictable routing. Because chaining $n$ stochastic steps each with success probability $p$ yields end-to-end reliability $p^n$ (e.g., $0.9^{10} \approx 35\%$), you must replace LLM hops with deterministic code wherever possible, validate schemas at every boundary, and pair generators with fresh-context Critic checks.
- **Cross-questions to expect:** "When does splitting into multiple agents genuinely improve quality over one well-tooled single agent?"
- **Trap:** Creating a "role-play org chart" of 6 agents passing full raw transcripts around, multiplying cost and compounding $p^n$ failure.
- **Canonical Link:** [Multi-Agent Architectures](../07-agents-and-agentic-systems/04-multi-agent-architectures.md)

### 52. How do durable execution engines (Temporal workflows vs. LangGraph checkpointers) survive crashes and HITL pauses cleanly?
- **Difficulty:** `[Hard]`
- **Model Answer:** **LangGraph checkpointers** persist graph state after each super-step so runs can pause at `interrupt()` for hours and resume from the exact node, whereas **Temporal** executes deterministic workflow code that replays event histories to reconstruct state across worker crashes. The critical invariant for both is separating non-deterministic I/O and side effects from replay: never put an un-keyed non-idempotent write *before* an `interrupt()` inside a replayed node, and encapsulate LLM/API calls inside idempotent Temporal Activities.
- **Cross-questions to expect:** "What happens if you call `datetime.now()` or `requests.post()` directly inside Temporal workflow code instead of an Activity?"
- **Trap:** Placing side-effecting tool calls and `interrupt()` in the same graph node, causing duplicate charges when the node replays on resume.
- **Canonical Link:** [Agent Frameworks & Durable Execution](../07-agents-and-agentic-systems/05-agent-frameworks-and-durable-execution.md)

### 53. Compare the execution loops of Coding Agents vs. Computer-Use Agents.
- **Difficulty:** `[Medium]`
- **Model Answer:** **Coding agents** run an **edit-run-observe** loop inside isolated containers: locating symbols via PageRank Repo Maps/`ripgrep`, applying exact `SEARCH/REPLACE` edits (avoiding full-file rewrites), executing tests/linters with bounded output truncation, and iterating on failures. **Computer-use agents** follow a hierarchy—**API $\to$ DOM/Playwright $\to$ Screenshot click/scroll loops**—requiring strict 1:1 screenshot-to-viewport DPI coordinate calibration, post-action visual/DOM verification after every click, and human approval before destructive writes.
- **Cross-questions to expect:** "Why should coding agents use exact `SEARCH/REPLACE` blocks rather than regenerating entire files or raw line-number diffs?"
- **Trap:** Running computer-use screenshot clicks for tasks that have an API or stable DOM selector, or skipping coordinate DPI scaling checks.
- **Canonical Link:** [Specialized Agents (Coding, Deep Research, Computer Use)](../07-agents-and-agentic-systems/06-specialized-agents-coding-research-computer-use.md)

### 54. How do you distinguish `pass@k` from `pass^k`, mitigate HITL approval fatigue, and debug failing agent traces?
- **Difficulty:** `[Hard]`
- **Model Answer:** `pass@k` measures whether *at least one* of $k$ attempts succeeds (relevant when a deterministic verifier filters outputs, like unit tests), whereas `pass^k` measures whether *all* $k$ runs succeed—exposing reliability decay ($p^k$) in user-facing actions. Prevent HITL rubber-stamp fatigue by gating only high-risk/uncertain writes with deterministic diff previews and **arg-hash binding** (rejecting mutated args post-approval), and debug via OpenTelemetry span replay starting at the **first bad step** rather than the final crash.
- **Cross-questions to expect:** "How do you turn human HITL edits/rejections into a high-leverage flywheel for agent evals?"
- **Trap:** Relying on the model to enforce its own step/dollar budgets instead of code-level `max_steps`, `max_usd`, and duplicate `(tool, args)` counters.
- **Canonical Link:** [Agent Reliability, Debugging & HITL](../07-agents-and-agentic-systems/07-agent-reliability-debugging-and-hitl.md)

### 55. Why use durable execution (Temporal `@workflow.defn` / Postgres checkpoints) and an Evidence Ledger in long-running agents?
- **Difficulty:** `[Hard]`
- **Model Answer:** Multi-minute agents experience worker crashes, network timeouts, and human-in-the-loop (HITL) pauses lasting hours; durable execution (`Temporal` deterministic event-history replay or LangGraph `AsyncPostgresSaver`) recovers exact step state and idempotent activity results without re-charging APIs or repeating destructive side effects. Pairing actions with an **Evidence Ledger** (requiring verifiable hash/ID receipts before state mutations) plus OpenTelemetry `gen_ai.*` spans eliminates ungrounded claims and isolates step failures cleanly.
- **Cross-questions to expect:** "Why must side-effecting tool calls sit inside Temporal `@activity.defn` rather than directly inside `@workflow.defn`?"
- **Trap:** Using volatile in-memory checkpointers (`MemorySaver()`) in production multi-pod agent services.
- **Canonical Link:** [Agent Frameworks & Durable Execution](../07-agents-and-agentic-systems/05-agent-frameworks-and-durable-execution.md) · [Agent Reliability & HITL](../07-agents-and-agentic-systems/07-agent-reliability-debugging-and-hitl.md)

---

## Module 08: Transformer & NLP Foundations

### 56. When do classical representations like TF-IDF/BM25 and static embeddings (Word2Vec/GloVe) outperform or fail against contextual embeddings?
- **Difficulty:** `[Easy]`
- **Model Answer:** TF-IDF and BM25 excel at zero-training, interpretable exact-token matching for error codes, part SKUs, and proper names where semantic fuzziness hurts, though they miss synonyms. Word2Vec (SGNS) and GloVe compress co-occurrence statistics into dense vectors that capture broad similarity, but assign a single static vector per word type and therefore fail on **polysemy** (e.g., "bank" in finance vs. river), which contextual Transformer embeddings resolve using surrounding tokens.
- **Cross-questions to expect:** "Why does BM25 apply sublinear term-frequency saturation and document-length normalization?"
- **Trap:** Replacing BM25 entirely with dense embeddings in enterprise search containing exact IDs or rare acronyms.
- **Canonical Link:** [Text Representations & Classical NLP](../08-transformer-and-nlp-foundations/01-text-representations-and-classical-nlp.md)

### 57. What is the token fertility ratio, and why does it vary across languages and code?
- **Difficulty:** `[Medium]`
- **Model Answer:** Fertility ratio is the average number of tokens generated per word. It varies because tokenizers (like BPE) are trained on English-heavy corpora. English achieves low fertility (~1.3 tokens/word), whereas non-Latin scripts (e.g., Hindi, Japanese) or dense code symbols get chopped into sub-optimal byte fragments, driving fertility up to 3–5x, consuming context windows faster and inflating costs.
- **Cross-questions to expect:** "How does high token fertility impact KV cache memory consumption and time-to-first-token (TTFT)?"
- **Trap:** Assuming token counts correlate 1:1 with word counts across all domains.
- **Canonical Link:** [Tokenization Deep Dive (BPE, WordPiece, SentencePiece)](../08-transformer-and-nlp-foundations/02-tokenization-deep-dive.md)

### 58. Compare Byte-Level BPE, WordPiece, and SentencePiece Unigram in vocabulary construction and handling unknown characters.
- **Difficulty:** `[Hard]`
- **Model Answer:** BPE builds bottom-up by merging the most frequent adjacent symbol pairs, whereas WordPiece merges pairs that maximize corpus likelihood (normalized by individual frequencies, i.e., PMI-like scoring). SentencePiece Unigram works top-down, starting from a large seed vocabulary and iteratively pruning tokens using EM and Viterbi likelihood loss; both Byte-Level BPE (`tiktoken`) and SentencePiece with byte fallback guarantee zero `<UNK>` tokens on arbitrary UTF-8 inputs.
- **Cross-questions to expect:** "Why can trailing whitespace in a prompt alter the first generated token IDs in BPE?"
- **Trap:** Stripping or normalizing whitespace inconsistently between tokenizer training and inference, or assuming `vocab_size` doesn't affect output projection FLOPs.
- **Canonical Link:** [Tokenization Deep Dive (BPE, WordPiece, SentencePiece)](../08-transformer-and-nlp-foundations/02-tokenization-deep-dive.md)

### 59. Why is the attention scaling factor $\frac{1}{\sqrt{d_k}}$ critical in dot-product attention?
- **Difficulty:** `[Medium]`
- **Model Answer:** As the key dimension $d_k$ grows large, the dot products $q \cdot k$ grow in magnitude (variance scales linearly with $d_k$), pushing the softmax function into regions with extremely small gradients. Dividing by $\sqrt{d_k}$ scales the pre-softmax variance back to 1, stabilizing gradients and preventing softmax saturation during training.
- **Cross-questions to expect:** "What happens to attention entropy if you remove the scaling factor entirely?"
- **Trap:** Forgetting that unscaled dot products cause vanishing gradients in deep layers.
- **Canonical Link:** [Self-Attention & Multi-Head Attention](../08-transformer-and-nlp-foundations/03-self-attention-and-multi-head-attention.md)

### 60. Why did modern LLMs converge on Pre-Norm, RMSNorm, and SwiGLU FFNs instead of the original Post-Norm + LayerNorm + ReLU design?
- **Difficulty:** `[Hard]`
- **Model Answer:** Pre-Norm places normalization inside the residual branch rather than on the main residual highway, preserving an unobstructed gradient path across deep networks without needing heavy warmup tuning. RMSNorm drops mean-centering and bias parameters for faster memory-bandwidth-bound kernels with equal stability, while SwiGLU ($\text{SiLU}(xW_1) \odot xW_3$, using $\approx \frac{8}{3}d$ hidden width to match parameter count) provides smooth gated non-linearity that improves perplexity.
- **Cross-questions to expect:** "What is the parameter count tradeoff when moving from a 2-matrix $4d$ ReLU FFN to a 3-matrix SwiGLU FFN?"
- **Trap:** Forgetting to scale the SwiGLU intermediate dimension from $4d$ down to $\frac{8}{3}d$ (rounded to a Tensor Core multiple like 256) when keeping parameters constant.
- **Canonical Link:** [Transformer Block Internals](../08-transformer-and-nlp-foundations/04-transformer-block-internals.md)

### 61. How does Rotary Position Embedding (RoPE) inject relative position information?
- **Difficulty:** `[Hard]`
- **Model Answer:** RoPE multiplies the query and key vectors by a 2D rotation matrix whose angle depends on the token's absolute position index $m$. Because the inner product of rotated vectors depends only on the relative difference $(m - n)$, RoPE naturally injects relative positional distance into attention scores without adding static additive biases to the embeddings.
- **Cross-questions to expect:** "Why do standard RoPE models fail when extended beyond their training context length, and how do NTK-aware scaling or YaRN fix it?"
- **Trap:** Assuming RoPE modifies the underlying FFN layers rather than just Q and K projections.
- **Canonical Link:** [Positional Encodings & Context Extension](../08-transformer-and-nlp-foundations/05-positional-encodings-and-context-extension.md)

### 62. Compare Position Interpolation (PI), NTK-aware scaling, YaRN, and Attention Sinks for long-context LLMs.
- **Difficulty:** `[Hard]`
- **Model Answer:** Linear Position Interpolation compresses all positions into the trained range $[0, L_{\text{train}}]$, crowding high-frequency local dimensions; NTK-aware scaling instead increases the RoPE base $\theta$ so slow frequencies stretch more than fast local ones. YaRN improves this with a per-frequency ramp and attention-temperature scaling to preserve entropy, while **Attention Sinks** (StreamingLLM) retain the initial few tokens' KV states alongside a sliding window because softmax forces models to dump excess attention mass onto early tokens.
- **Cross-questions to expect:** "Why does dropping the first 4 tokens from a sliding-window KV cache cause perplexity to explode immediately?"
- **Trap:** Extending context length via RoPE base scaling alone without continued mid-training on actual long-range dependencies.
- **Canonical Link:** [Positional Encodings & Context Extension](../08-transformer-and-nlp-foundations/05-positional-encodings-and-context-extension.md)

---

## Module 09: Model Architectures & Families

### 63. Compare BERT, GPT, and T5 architectures in terms of pretraining objective and downstream use cases.
- **Difficulty:** `[Medium]`
- **Model Answer:** BERT is a bidirectional encoder trained via Masked Language Modeling (MLM), optimal for classification, extraction, and embedding. GPT is a causal decoder trained via Causal Language Modeling (CLM), dominant in generative tasks, chat, and reasoning. T5 is an encoder-decoder trained via span corruption, versatile for sequence-to-sequence tasks like translation and summarization.
- **Cross-questions to expect:** "Why did the industry consolidate around causal decoders (GPT-style) for general-purpose assistants?"
- **Trap:** Trying to use encoder-only models for autoregressive text generation.
- **Canonical Link:** [BERT vs GPT vs T5 (Encoder, Decoder, Encoder-Decoder)](../09-model-architectures-and-families/01-bert-vs-gpt-vs-t5-architectures.md)

### 64. How does T5's Span Corruption objective differ from BERT's 80/10/10 Masked Language Modeling?
- **Difficulty:** `[Medium]`
- **Model Answer:** BERT corrupts 15% of individual tokens (80% `[MASK]`, 10% random token, 10% unchanged to prevent train-test `[MASK]` skew) and predicts them in parallel at the same positions. T5 replaces contiguous multi-token spans with single sentinel tokens (`<extra_id_0>`) in the encoder and trains the decoder autoregressively to reconstruct only the dropped spans, learning variable-length generation without wasting compute on unmasked tokens.
- **Cross-questions to expect:** "Why do modern embedding encoders like ModernBERT pair MLM with mean pooling instead of relying solely on `[CLS]`?"
- **Trap:** Assuming BERT's `[MASK]` token exists at inference time when extracting sentence embeddings.
- **Canonical Link:** [BERT vs GPT vs T5 (Encoder, Decoder, Encoder-Decoder)](../09-model-architectures-and-families/01-bert-vs-gpt-vs-t5-architectures.md)

### 65. Explain Grouped-Query Attention (GQA) and how it reduces KV cache memory footprint.
- **Difficulty:** `[Medium]`
- **Model Answer:** Multi-Head Attention (MHA) maintains a separate KV head for every query head, consuming massive HBM bandwidth during decoding. Multi-Query Attention (MQA) shares 1 KV head across all query heads, saving memory but occasionally degrading quality. GQA generalizes this by partitioning query heads into $G$ groups, each sharing 1 KV head (e.g., 8 query heads per KV head), achieving near-MHA quality with near-MQA memory savings.
- **Cross-questions to expect:** "What is Multi-head Latent Attention (MLA) used in DeepSeek, and how does it compress KV cache further?"
- **Trap:** Confusing GQA group size with total attention head count.
- **Canonical Link:** [Memory-Efficient Attention & KV Cache (MQA, GQA, MLA, FlashAttention)](../09-model-architectures-and-families/02-memory-efficient-attention-and-kv-cache.md)

### 66. How do Multi-head Latent Attention (MLA) and FlashAttention solve attention memory bottlenecks from different angles?
- **Difficulty:** `[Hard]`
- **Model Answer:** MLA compresses keys and values jointly into a single low-rank latent vector $c_t^{KV}$ during caching and mathematically absorbs the up-projection matrices into the query/output projections at decode time, cutting KV cache size below GQA while preserving MHA expressivity. FlashAttention instead eliminates HBM materialization of the $O(N^2)$ attention score matrix during prefill/training by tiling $Q, K, V$ into fast on-chip SRAM and computing exact attention via **Online Softmax**.
- **Cross-questions to expect:** "Why does FlashAttention use *less* HBM yet perform *more* FLOPs (via recomputation in the backward pass) and still run 2–4× faster?"
- **Trap:** Thinking FlashAttention is an approximate attention algorithm—it is mathematically exact up to floating-point rounding.
- **Canonical Link:** [Memory-Efficient Attention & KV Cache (MQA, GQA, MLA, FlashAttention)](../09-model-architectures-and-families/02-memory-efficient-attention-and-kv-cache.md)

### 67. How do Mixture of Experts (MoE) models decouple parameter count from per-token FLOPs?
- **Difficulty:** `[Hard]`
- **Model Answer:** MoE replaces dense Feed-Forward Networks with $N$ sparse expert networks and a router network. For each token, a top-$k$ router selects only $k$ out of $N$ experts (e.g., top-2 out of 8). Thus, total model capacity (and VRAM for weights) is massive ($N$), but compute per token remains sparse and proportional to $k$, achieving high model capacity without proportional compute slowdown.
- **Cross-questions to expect:** "What is expert collapse, and how do auxiliary load-balancing losses or dynamic biases prevent it?"
- **Trap:** Ignoring routing communication overhead (`all-to-all`) across GPU nodes in distributed MoE serving.
- **Canonical Link:** [Mixture of Experts (MoE)](../09-model-architectures-and-families/03-mixture-of-experts.md)

### 68. Explain Mamba's selective scan mechanism, its fixed-state recall bottleneck, and why Jamba-style hybrids combine Mamba with Attention.
- **Difficulty:** `[Hard]`
- **Model Answer:** Classic linear RNNs/S4 use fixed transition parameters ($A, B, C$) and fail content-based selectivity; Mamba makes $\Delta, B, C$ input-dependent so each token dynamically gates what enters or fades from its fixed-size recurrent state $h_t$, achieving $O(N)$ parallel scan training and $O(1)$ decode memory. However, compressing arbitrary history into a fixed state limits exact verbatim recall ("needle-in-a-haystack"), so Jamba-style hybrids interleave roughly $7\text{–}8:1$ Mamba-to-Attention layers to get massive KV cache savings while preserving exact in-context retrieval.
- **Cross-questions to expect:** "Why does Mamba still require a hardware-aware parallel prefix scan kernel during training?"
- **Trap:** Claiming pure SSMs match Transformers on zero-shot multi-needle copy benchmarks at 100k+ tokens.
- **Canonical Link:** [State Space Models (Mamba) & Hybrid Architectures](../09-model-architectures-and-families/04-ssm-mamba-and-hybrid-architectures.md)

### 69. How do you choose between Encoder-only, Dense Decoder, MoE Decoder, and Hybrid SSM-Attention architectures for a production workload?
- **Difficulty:** `[Medium]`
- **Model Answer:** Use Encoder-only models (e.g., ModernBERT) or BM25 for classification, reranking, and embedding tasks under strict $<15\text{ ms}$ latency budgets instead of paying autoregressive decoding overhead. Choose Dense Decoders for edge devices or low-batch latency-sensitive serving (including speculative drafters), MoE Decoders for high-concurrency cloud APIs where active FLOPs are amortized across batches, and Hybrid SSM-Attention when long-context KV cache memory is the dominant bottleneck.
- **Cross-questions to expect:** "Why is an MoE model often *slower* than a smaller dense model at batch size 1 on a single consumer GPU?"
- **Trap:** Picking an MoE model for single-user local inference where loading all sparse weights from memory bandwidth bottlenecks every token.
- **Canonical Link:** [Choosing the Right Architecture](../09-model-architectures-and-families/05-choosing-the-right-architecture.md)

### 70. How does DeepSeek Multi-Head Latent Attention (MLA) shrink KV cache even further than GQA without losing representational rank?
- **Difficulty:** `[Hard]`
- **Model Answer:** Instead of storing separate explicit Key and Value heads across every layer (`2 * L * n_kv * d_h`), **MLA** projects hidden states down into a single low-rank compressed KV latent vector (`c_KV`, e.g., `d_c = 512`) plus a small decoupled RoPE key (`d_rope = 64`), caching only `d_c + d_rope = 576` values per token per layer. During inference, up-projection weights absorb directly into `W_Q` and `W_O` at low batch or reconstruct heads on the fly, cutting per-token KV cache `>4x` below 70B GQA-8 while keeping full multi-head expressive capacity.
- **Cross-questions to expect:** "Why does MLA require a separate decoupled RoPE key instead of rotating compressed `c_KV` directly?"
- **Trap:** Assuming MLA requires caching full projected keys and values (defeating the memory compression).
- **Canonical Link:** [Memory-Efficient Attention & KV Cache](../09-model-architectures-and-families/02-memory-efficient-attention-and-kv-cache.md)

---

## Module 10: Pretraining, Alignment & Reasoning Models

### 71. How does MinHash LSH scale fuzzy deduplication to trillions of pretraining tokens, and why must document packing reset masks?
- **Difficulty:** `[Hard]`
- **Model Answer:** Exact pairwise comparison is $O(N^2)$, so pretraining pipelines compute $m$-element MinHash signatures over character/word $n$-grams and split them into $b$ bands of $r$ rows ($m = b \cdot r$), hashing bands into buckets so candidate duplicates are found in linear time with match threshold $\approx (1/b)^{1/r}$. When packing short documents into fixed-length training sequences, you must insert `<|eos|>` separators and reset both the block-diagonal attention mask and `position_ids` so tokens from one document never attend to an unrelated neighbor.
- **Cross-questions to expect:** "Why does aggressive deduplication improve downstream generalization even while shrinking raw token count?"
- **Trap:** Packing documents end-to-end with standard causal masking, causing cross-document attention leakage and corrupted RoPE distances.
- **Canonical Link:** [Pretraining Pipeline & Data Engineering](../10-pretraining-alignment-and-reasoning/01-pretraining-pipeline-and-data.md)

### 72. What is Chinchilla scaling, and how does overtraining change optimal dataset sizing?
- **Difficulty:** `[Hard]`
- **Model Answer:** Chinchilla scaling laws state that compute-optimal training requires scaling model parameters $N$ and token count $D$ roughly equally (approx. 20 tokens per parameter). However, modern LLMs (e.g., Llama-3) are drastically overtrained on hundreds or thousands of tokens per parameter because inference cost scales with parameter count, making smaller, heavily overtrained models cheaper to serve over their lifecycle.
- **Cross-questions to expect:** "What are the token thresholds for overtrained models like Llama-3 or FineWeb?"
- **Trap:** Confusing training-compute optimality with inference-cost optimality.
- **Canonical Link:** [Scaling Laws & Training Stability](../10-pretraining-alignment-and-reasoning/02-scaling-laws-and-training-stability.md)

### 73. What causes pretraining loss spikes, and which telemetry signals catch instability before divergence?
- **Difficulty:** `[Hard]`
- **Model Answer:** Loss spikes typically stem from corrupted data batches, learning rates that are too high, AdamW second-moment ($\beta_2$) lag, or softmax logit/attention-entropy collapse in deep layers. Engineers monitor pre-clip `grad_norm`, `clip_fraction`, rolling loss, and attention entropy alongside BF16 compute + FP32 master/Adam states, AdamW ($\beta_2=0.95$), and global L2 norm clipping (`1.0`), rolling back to frequent 250–500 step checkpoints and skipping bad batches when spikes persist.
- **Cross-questions to expect:** "Compare Cosine decay with Warmup-Stable-Decay (WSD) schedules for mid-training extensions."
- **Trap:** Watching only smoothed training loss while ignoring `grad_norm` spikes or attention entropy collapse.
- **Canonical Link:** [Scaling Laws & Training Stability](../10-pretraining-alignment-and-reasoning/02-scaling-laws-and-training-stability.md)

### 74. Why are chat-template tokenization and label masking (`labels = -100`) the #1 source of silent SFT failures?
- **Difficulty:** `[Medium]`
- **Model Answer:** During Supervised Fine-Tuning, cross-entropy loss must only be computed on assistant response tokens and the exact turn-ending stop token (`<|eot_id|>` / `<|im_end|>`), setting `labels = -100` on all `system`, `user`, and `tool` turns. If masking is misaligned by off-by-one whitespace tokens or omits the stop token, the model either learns to parrot user prompts or generates endlessly without stopping at inference time.
- **Cross-questions to expect:** "Why is SFT effective at teaching format and refusal boundaries, yet poor at injecting brand-new factual knowledge?"
- **Trap:** Evaluating SFT checkpoints using a different chat template or BOS/EOS token configuration than training used.
- **Canonical Link:** [SFT & Instruction Tuning](../10-pretraining-alignment-and-reasoning/03-sft-and-instruction-tuning.md)

### 75. Compare DPO (Direct Preference Optimization) with traditional RLHF (PPO).
- **Difficulty:** `[Hard]`
- **Model Answer:** Traditional RLHF requires training a separate reward model on preference pairs, then running PPO with a policy model, a reference model, and a value model simultaneously—making training unstable and memory-intensive. DPO mathematically reformulates the RL objective to optimize the policy directly on preference pairs using cross-entropy loss, eliminating the reward model and PPO reinforcement loop entirely.
- **Cross-questions to expect:** "What are the failure modes of DPO, such as chosen log-prob collapse or length bias?"
- **Trap:** Assuming DPO requires no reference model; DPO still requires a frozen reference model to compute the implicit reward constraint.
- **Canonical Link:** [Preference Tuning (RLHF, DPO, ORPO, KTO, Constitutional AI)](../10-pretraining-alignment-and-reasoning/04-preference-tuning-rlhf-dpo-and-variants.md)

### 76. When would you choose ORPO, KTO, or Constitutional AI over standard DPO?
- **Difficulty:** `[Hard]`
- **Model Answer:** Choose **KTO** (Kahneman-Tversky Optimization) when your production logs only contain unpaired binary feedback (thumbs-up / thumbs-down) rather than side-by-side preference pairs. Choose **ORPO** when VRAM is tight and you want a single-stage objective that combines SFT cross-entropy with an odds-ratio preference penalty without loading a reference model; choose **Constitutional AI** when scaling alignment labels synthetically via principle-based self-critique and revision (RLAIF) instead of costly human annotators.
- **Cross-questions to expect:** "What happens in DPO if you skip SFT and apply DPO directly on raw off-policy preference pairs?"
- **Trap:** Trying to apply standard DPO to single-response thumbs-up/down telemetry without constructing pairs or switching to KTO.
- **Canonical Link:** [Preference Tuning (RLHF, DPO, ORPO, KTO, Constitutional AI)](../10-pretraining-alignment-and-reasoning/04-preference-tuning-rlhf-dpo-and-variants.md)

### 77. How do RLVR (Reinforcement Learning with Verifiable Rewards) and GRPO unlock reasoning models?
- **Difficulty:** `[Hard]`
- **Model Answer:** RLVR uses binary or verifiable programmatic rewards (e.g., math solver outputs, unit tests) instead of learned reward models, preventing reward hacking. GRPO (Group Relative Policy Optimization) removes the memory-heavy critic model by generating a group of outputs for each prompt, scoring them, and normalizing rewards via group z-scores to update the policy directly.
- **Cross-questions to expect:** "Why does test-time compute scaling (Long CoT, MCTS) require verifiable domains like math and code?"
- **Trap:** Assuming RLVR works on subjective creative writing tasks without verifiable ground truth.
- **Canonical Link:** [Reasoning Models & Test-Time Compute (RLVR, GRPO, MCTS)](../10-pretraining-alignment-and-reasoning/05-reasoning-models-and-test-time-compute.md)

### 78. Given a measured LLM product failure, how do you decide between mid-training/data changes, preference tuning, RLVR, long-context/RAG, or distillation?
- **Difficulty:** `[Medium]`
- **Model Answer:** Triage strictly by root bottleneck rather than blindly scaling weights: if domain facts are missing from weights, fix **data/mid-train** or inject via **RAG**; if behavior/tone/refusal shape is inconsistent across known capabilities, run **DPO/online RLHF**; if multi-step math/code verification fails, optimize against an automated checker via **GRPO/best-of-N**; if needle retrieval drops at 80K tokens, apply **RoPE continuation, sparse windows, or RAG**; and if inference cost/latency breaks SLA, **distill, switch to GQA/MLA, or quantize**.
- **Cross-questions to expect:** "Why can't offline DPO epochs fix new errors introduced after the current policy drifted?"
- **Trap:** Throwing more SFT/DPO epochs at stale pairs when the missing piece is an exact verifier or missing retrieval corpus.
- **Canonical Link:** [Open Research Fronts & Failure Triage](../10-pretraining-alignment-and-reasoning/06-open-research-fronts-and-failure-triage.md)

---

## Module 11: Fine-Tuning, Distillation & Model Merging

### 79. Walk through a rigorous decision framework for when to Fine-Tune vs. use Prompting, RAG, or RAFT.
- **Difficulty:** `[Medium]`
- **Model Answer:** Never fine-tune to inject mutable facts—use RAG for fresh or ACL-scoped knowledge, and fine-tune to lock in specialized output formats, tone, domain reasoning, or to distill a frontier model into a small model for latency/TCO wins. When domain RAG suffers from distracting retrieved chunks, **RAFT** (Retrieval-Augmented Fine-Tuning) trains the model on noisy retrieval mixes to cite relevant passages and ignore distractors, paying back fastest at millions of high-prompt-token monthly calls.
- **Cross-questions to expect:** "At low traffic (e.g., 5,000 requests/month), why does fine-tuning rarely beat frontier prompting on TCO?"
- **Trap:** Fine-tuning a model on static product manuals and discovering it cannot forget deprecated pricing next week.
- **Canonical Link:** [When to Fine-Tune Decision Framework](../11-fine-tuning-and-adaptation/01-when-to-fine-tune-decision-framework.md)

### 80. How do you curate synthetic fine-tuning data, apply teacher rejection sampling, and avoid model collapse?
- **Difficulty:** `[Hard]`
- **Model Answer:** Start with 500–5,000 deduplicated, consistent examples split strictly by entity or timestamp to prevent leakage. When generating synthetic traces from a stronger teacher model, apply **execution-based rejection sampling**—filtering outputs with unit tests, SQL engines, or math verifiers rather than trusting raw teacher fluency—and mix verified real-world/human samples with diversity stratification to prevent **model collapse** (tail-distribution narrowing) while respecting teacher ToS and PII scrubbing/DP-SGD rules.
- **Cross-questions to expect:** "Why is plotting a learning curve across 500, 1k, and 5k examples better than scraping 100k noisy pairs upfront?"
- **Trap:** Training iteratively on unverified synthetic outputs from the same model family, triggering rapid diversity collapse.
- **Canonical Link:** [Fine-Tuning Data Engineering & Synthetic Data](../11-fine-tuning-and-adaptation/02-fine-tuning-data-engineering-and-synthetic-data.md)

### 81. Explain LoRA (Low-Rank Adaptation) mechanics and why it reduces VRAM requirements.
- **Difficulty:** `[Hard]`
- **Model Answer:** Full fine-tuning computes gradients and optimizer states (Adam momentum + variance) for every model parameter, requiring massive VRAM (approx. 16 bytes per parameter). LoRA freezes the base model weights $W$ and injects trainable low-rank decomposition matrices $BA$ into linear layers ($\Delta W = BA$). Because $r \ll d$ (e.g., rank 16 vs dimension 4096), trainable parameters drop by $99\%$, slashing optimizer VRAM and enabling fine-tuning on consumer GPUs.
- **Cross-questions to expect:** "Why is initializing matrix $B$ to zero (`zero initialization`) critical when starting LoRA training?"
- **Trap:** Assuming LoRA has inference latency overhead after weights are merged back into the base model.
- **Canonical Link:** [LoRA, QLoRA & PEFT Mechanics](../11-fine-tuning-and-adaptation/03-lora-qlora-and-peft-mechanics.md)

### 82. What is QLoRA, and what hardware innovations make it possible?
- **Difficulty:** `[Hard]`
- **Model Answer:** QLoRA enables fine-tuning 70B models on a single GPU by introducing three innovations: (1) **NormalFloat4 (NF4)**, an information-theoretically optimal quantile quantization data type for normally distributed weights; (2) **Double Quantization**, which quantizes the quantization constants themselves to save memory; and (3) **Paged Optimizers**, which use CUDA unified memory paging to offload optimizer state spikes to CPU RAM during flash attention memory peaks.
- **Cross-questions to expect:** "What is the throughput penalty of dequantizing NF4 weights on the fly during the forward pass?"
- **Trap:** Forgetting that QLoRA has slightly slower training throughput than unquantized LoRA due to on-the-fly dequantization overhead.
- **Canonical Link:** [LoRA, QLoRA & PEFT Mechanics](../11-fine-tuning-and-adaptation/03-lora-qlora-and-peft-mechanics.md)

### 83. Compare Full SFT vs. LoRA vs. DoRA vs. IA3 in parameter efficiency and learning capacity.
- **Difficulty:** `[Hard]`
- **Model Answer:** Full SFT updates 100% of weights (highest capacity, highest forgetting and 16 B/param memory cost); **LoRA** freezes $W$ and learns $\Delta W = \frac{\alpha}{r}BA$ across all linear projections (`"all-linear"`), capturing ~95–100% of SFT quality on behavior/format tasks. **DoRA** (Weight-Decomposed LoRA) separates weights into magnitude $m$ and direction $V/\|V\|$ like full fine-tuning, closing the gap on complex reasoning at slight extra training compute, whereas **IA3** only learns element-wise rescaling vectors on activations ($<0.01\%$ params)—ultra-cheap but underpowered for heavy behavioral shifts.
- **Cross-questions to expect:** "Why is `target_modules="all-linear"` preferred over adapting only $Q$ and $V$ projections?"
- **Trap:** Setting LoRA learning rate to full-SFT scales ($10^{-5}$) instead of $1\text{–}2 \times 10^{-4}$, causing underfitting.
- **Canonical Link:** [LoRA, QLoRA & PEFT Mechanics](../11-fine-tuning-and-adaptation/03-lora-qlora-and-peft-mechanics.md)

### 84. Which hyperparameters and telemetry metrics govern applied DPO and GRPO fine-tuning stability?
- **Difficulty:** `[Hard]`
- **Model Answer:** In DPO, tune KL temperature $\beta$ (typically `0.05–0.2`), keep learning rates low ($5\times 10^{-7}\text{–}5\times 10^{-6}$), generate **on-policy** length-balanced pairs from your SFT checkpoint, use `ref_model=None` with PEFT (disabling the adapter to compute reference log-probs at half VRAM), and optionally add an NLL `rpo_alpha` term. In both DPO and GRPO (group size $G$, clip $\epsilon$, KL penalty), monitor `logps/chosen`, KL divergence, and output length—not just reward margin—to catch chosen log-prob collapse or length hacking early.
- **Cross-questions to expect:** "Why can DPO loss drop while both chosen *and* rejected log-probabilities plummet simultaneously?"
- **Trap:** Training DPO on strongly off-policy preference data where chosen responses are significantly longer than rejected ones.
- **Canonical Link:** [Applied Preference & RL Fine-Tuning](../11-fine-tuning-and-adaptation/04-applied-preference-and-rl-fine-tuning.md)

### 85. Compare Knowledge Distillation (black-box vs. logit KL) and TIES/DARE model merging.
- **Difficulty:** `[Hard]`
- **Model Answer:** **Black-box distillation** fine-tunes a small student on verified `<think>` traces from a frontier teacher (working across completely different model families and cutting serving costs $5\text{–}20\times$), whereas **white-box distillation** minimizes $T^2$-scaled Forward or mode-seeking Reverse KL over shared-vocab teacher logits. **TIES** and **DARE** instead merge multiple same-base fine-tuned specialists *without* training: DARE randomly drops and rescales delta parameters, while TIES trims small deltas, elects a majority sign per parameter, and averages aligned weights to avoid destructive interference.
- **Cross-questions to expect:** "When does Reverse KL outperform Forward KL in LLM logit distillation?"
- **Trap:** Attempting TIES/DARE task-vector merging across models with different architectures or mismatched base pretraining checkpoints.
- **Canonical Link:** [Knowledge Distillation & Model Merging](../11-fine-tuning-and-adaptation/05-knowledge-distillation-and-model-merging.md)

### 86. How do you serve dozens of fine-tuned LoRA adapters concurrently with hot-swapping, and what 4 gates precede deployment?
- **Difficulty:** `[Hard]`
- **Model Answer:** When serving 1–2 hot adapters, merge weights directly into the base model for zero runtime overhead; for dozens or hundreds of tenant/task adapters, use **Multi-LoRA serving** (vLLM/SGLang with SGMV batched LoRA kernels) caching adapters across HBM $\to$ Host DRAM $\to$ S3 and routing requests via adapter-aware consistent hashing. Before rollout, gate every immutable adapter artifact (pinned base SHA + template + data hash) on 4 checks: target gain vs. prompted baseline, general capability retention, red-team safety, and post-quantization parity.
- **Cross-questions to expect:** "How do you prevent one tenant's LoRA prefix cache entries from polluting another tenant's KV cache?"
- **Trap:** Evaluating a BF16 LoRA checkpoint and deploying an AWQ/FP8 quantized version without re-running the eval suite.
- **Canonical Link:** [Evaluating & Serving Fine-Tuned Models](../11-fine-tuning-and-adaptation/06-evaluating-and-serving-fine-tuned-models.md)

### 87. How do Liger-Kernel and sequence packing (`packing=True`) accelerate fine-tuning without altering model outputs?
- **Difficulty:** `[Medium]`
- **Model Answer:** **Liger-Kernel** replaces eager PyTorch ops (RMSNorm, RoPE, SwiGLU, CrossEntropy) with fused Triton kernels and chunked cross-entropy calculation, avoiding materialization of giant `(B * S, V)` logit tensors in HBM (often saving `40–60%` peak activation memory with `~20%` higher throughput). **Sequence packing** concatenates multiple short instruction samples up to `max_seq_len` separated by document attention masks (`flash_attn_varlen` / block-diagonal masks), turning wasted padding FLOPs into dense useful gradient steps.
- **Cross-questions to expect:** "What silent bug happens if you pack two unrelated conversations without resetting position IDs or blocking cross-document attention?"
- **Trap:** Packing documents with naive global causal masks so Document 2 unexpectedly attends to Document 1.
- **Canonical Link:** [LoRA, QLoRA & PEFT Mechanics](../11-fine-tuning-and-adaptation/03-lora-qlora-and-peft-mechanics.md)

### 88. When do ORPO and KTO outperform standard DPO in applied preference alignment?
- **Difficulty:** `[Medium]`
- **Model Answer:** **ORPO** fuses SFT and reference-free odds-ratio preference optimization into a *single training stage*, eliminating the SFT warmup checkpoint and reference model from VRAM cleanly for tight GPU budgets. **KTO** learns directly from **unpaired binary feedback** (thumbs-up / thumbs-down telemetry in production!) via Kahneman-Tversky prospect theory—ideal when real users rate individual replies without generating matched A/B comparison pairs.
- **Cross-questions to expect:** "Why might DPO suffer probability degradation on both chosen and rejected responses without careful SFT warmup or regularization?"
- **Trap:** Waiting months to collect expensive side-by-side pairs when you already sit on 50K binary thumbs-up/down logs perfect for KTO.
- **Canonical Link:** [Applied Preference & RL Fine-Tuning](../11-fine-tuning-and-adaptation/04-applied-preference-and-rl-fine-tuning.md)

---

## Module 12: Inference Optimization, Serving & AI Infrastructure

### 89. Explain the difference between Prefill and Decode phases in autoregressive LLM inference.
- **Difficulty:** `[Medium]`
- **Model Answer:** **Prefill** processes the entire input prompt in parallel across GPU Tensor Cores, making it compute-bound and heavily dependent on prompt length $S$ (setting Time-to-First-Token). **Decode** generates output tokens autoregressively one by one. Because each token requires loading all model weights and KV cache from HBM into SRAM, decode is memory-bandwidth bound and independent of prompt length (setting Time-per-Output-Token).
- **Cross-questions to expect:** "Why does batching requests together heavily accelerate decode throughput while having less impact on prefill compute?"
- **Trap:** Confusing compute-bound prefill with memory-bandwidth-bound decode.
- **Canonical Link:** [Inference Physics (Prefill, Decode & Roofline)](../12-inference-serving-and-ai-infra/01-inference-physics-prefill-decode-and-roofline.md)

### 90. How does PagedAttention eliminate KV cache memory fragmentation?
- **Difficulty:** `[Hard]`
- **Model Answer:** Traditional serving engines pre-allocate contiguous VRAM blocks for each request's maximum possible context length, leading to massive internal fragmentation and low concurrency. PagedAttention borrows OS virtual memory paging concepts, dividing KV cache into fixed-size blocks (e.g., 16 tokens). Physical blocks are allocated on demand as tokens are generated, allowing non-contiguous storage and enabling Copy-on-Write sharing for parallel decoding and beam search.
- **Cross-questions to expect:** "How does RadixAttention build upon PagedAttention for prefix caching across requests?"
- **Trap:** Assuming PagedAttention reduces compute FLOPs; it optimizes memory capacity and allocation efficiency.
- **Canonical Link:** [Serving Engines, PagedAttention & Batching](../12-inference-serving-and-ai-infra/02-serving-engines-paged-attention-and-batching.md)

### 91. How do speculative decoding (EAGLE-2, Medusa) and rejection sampling accelerate decode losslessly?
- **Difficulty:** `[Hard]`
- **Model Answer:** Speculative decoding drafts $K$ candidate tokens cheaply and verifies all $K+1$ positions in a single parallel target forward pass, yielding expected accepted tokens $\mathbb{E}[\text{tok}] = \frac{1-\alpha^{K+1}}{1-\alpha}$ (plus 1 bonus token) and breaking the $B=1$ HBM bandwidth wall. **Rejection sampling** accepts each draft token with probability $\min(1, p_{\text{target}}(x)/q_{\text{draft}}(x))$ and resamples from $\text{norm}(\max(0, p - q))$ on rejection, guaranteeing the exact target distribution; **EAGLE-2** and Multi-Token Prediction (MTP) outperform naive Medusa heads by conditioning lightweight drafters on the target model's hidden states.
- **Cross-questions to expect:** "Why do speculative decoding speedups shrink or even turn negative at very high batch sizes ($B \ge 64$)?"
- **Trap:** Assuming speculative decoding changes output quality or works equally well when the target GPU is already compute-saturated.
- **Canonical Link:** [Speculative Decoding, Disaggregated P/D & Multi-LoRA](../12-inference-serving-and-ai-infra/03-speculative-decoding-and-advanced-serving.md)

### 92. Why use Disaggregated Prefill/Decode (P/D) serving, and how does RDMA KV transfer avoid head-of-line blocking?
- **Difficulty:** `[Hard]`
- **Model Answer:** In co-located engines, a 32k-token prefill request monopolizes Tensor Cores and stalls in-flight decode batches, spiking tail TPOT latency (even with chunked prefill). **Disaggregated P/D serving** separates Prefill workers (compute-optimized, higher TP) from Decode workers (bandwidth/KV-optimized): Prefill computes the prompt's KV cache and streams KV blocks over high-speed **RDMA (InfiniBand / RoCE / NVLink)** directly into Decode HBM, allowing independent SLA tuning and zero prefill-decode interference.
- **Cross-questions to expect:** "When does chunked prefill suffice vs. when does full P/D disaggregation pay off?"
- **Trap:** Trying to run P/D disaggregation over slow TCP/Ethernet where KV transfer latency exceeds prefill time.
- **Canonical Link:** [Speculative Decoding, Disaggregated P/D & Multi-LoRA](../12-inference-serving-and-ai-infra/03-speculative-decoding-and-advanced-serving.md)

### 93. Compare GPTQ, AWQ, SmoothQuant (W8A8), FP8, and GGUF quantization trade-offs.
- **Difficulty:** `[Hard]`
- **Model Answer:** **W4A16** methods (**AWQ**, **GPTQ**) compress weights to 4-bit (per-group $g=128$) to slash VRAM capacity and accelerate memory-bound low-batch decode: GPTQ uses Hessian inverse error compensation while AWQ protects the ~1% salient weight channels based on activation magnitudes without heavy calibration overfitting. **SmoothQuant (W8A8)** migrates activation outlier difficulty into weights for Ampere `INT8` Tensor Core speedups, **FP8** unlocks native Hopper/Blackwell Tensor Core compute at near-BF16 accuracy for high-batch/prefill workloads, and **GGUF** targets heterogeneous CPU/Metal/offloaded local inference.
- **Cross-questions to expect:** "Why does W4A16 speed up batch size 1 decode dramatically yet provide little speedup for large-prompt compute-bound prefill?"
- **Trap:** Deploying INT4 weight-only quantization expecting 4× prefill Tensor Core speedup on high-concurrency servers.
- **Canonical Link:** [Quantization & Model Compression](../12-inference-serving-and-ai-infra/04-quantization-and-model-compression.md)

### 94. Compare Tensor Parallelism (TP), Pipeline Parallelism (PP), and Data Parallelism (DP).
- **Difficulty:** `[Hard]`
- **Model Answer:** **Data Parallelism** replicates the full model across multiple GPUs, routing different batches to each. **Tensor Parallelism** splits individual weight matrices (attention heads, FFN layers) across GPUs within a single node, requiring fast intra-node NVLink communication (`all-reduce`) at every layer. **Pipeline Parallelism** splits sequential model layers across different GPUs across nodes, requiring point-to-point activations passing and introducing bubble idle time.
- **Cross-questions to expect:** "When should you use Tensor Parallelism vs Pipeline Parallelism for a 400B parameter model?"
- **Trap:** Spanning Tensor Parallelism across slow inter-node Ethernet instead of high-speed NVLink.
- **Canonical Link:** [GPU Hardware, Interconnects & Parallelism](../12-inference-serving-and-ai-infra/05-gpu-hardware-interconnects-and-parallelism.md)

### 95. How do prefix-aware routing and dual TPM + KV-block quotas work in a distributed multi-tenant serving cluster?
- **Difficulty:** `[Hard]`
- **Model Answer:** A prefix-aware router hashes the prompt's leading blocks to steer requests toward replicas holding warm Radix/KV prefixes, but caps affinity with a **bounded-load saturation threshold** ($\theta_{\text{sat}}$ on KV occupancy and queue depth) so hot prefixes spill over before causing OOM preemption. At admission control, enforce dual **TPM + active KV-block quotas** per tenant rather than RPM alone, keeping the data plane decoupled from control-plane outages via local cached limits and async telemetry pushes.
- **Cross-questions to expect:** "What security side-channel arises if two tenants share the same prefix cache pool without `tenant_id` in the cache key?"
- **Trap:** Pure consistent hashing on prefix without KV-occupancy spillover, creating hot-spot preemption cascades.
- **Canonical Link:** [Distributed Serving, Prefix Routing & Multi-Tenancy](../12-inference-serving-and-ai-infra/06-distributed-serving-routing-and-multi-tenancy.md)

### 96. Walk through GPU cluster capacity sizing using Little's Law and KV concurrency math.
- **Difficulty:** `[Hard]`
- **Model Answer:** Size systematically in four steps: (1) choose precision and Tensor Parallelism so weights fit HBM with headroom; (2) compute max concurrent sequences from remaining KV-cache HBM divided by per-request KV footprint ($2 \cdot L \cdot n_{\text{kv}} \cdot d_h \cdot b \cdot S$); (3) verify compute/bandwidth time-share per second meets TTFT and TPOT SLAs; and (4) check via **Little's Law** ($L = \lambda W$, concurrent requests = arrival rate $\times$ mean latency) with $N+1$ HA headroom.
- **Cross-questions to expect:** "If arrival rate $\lambda = 20\text{ req/s}$ and mean E2E latency $W = 4\text{ s}$, how many concurrent KV contexts must your cluster hold?"
- **Trap:** Sizing GPU count by peak token throughput alone without checking whether KV-cache HBM caps concurrency first.
- **Canonical Link:** [Serving Economics & Capacity Planning](../12-inference-serving-and-ai-infra/07-serving-economics-and-capacity-planning.md)

### 97. Why does measuring raw `nvidia-smi` GPU utilization mislead inference teams, and how does diurnal utilization ($U$) drive self-hosted TCO?
- **Difficulty:** `[Medium]`
- **Model Answer:** Raw `nvidia-smi` utilization only shows whether *some* CUDA kernel is active—a memory-stalled batch-1 decode kernel can read 95% utilization while delivering terrible throughput. Measure **Goodput** (requests/sec meeting both TTFT and TPOT SLAs), and remember that fixed-cluster self-hosted cost per token scales inversely with average diurnal utilization ($1/U$): a cluster running at 25% average utilization due to daytime peaks costs $4\times$ more per token than nameplate peak math assumes.
- **Cross-questions to expect:** "How can off-peak batch workloads or hybrid API spillover improve effective cluster utilization $U$?"
- **Trap:** Comparing peak-capacity GPU $/M-tokens against serverless API pricing without factoring in diurnal trough idle hours and HA redundancy.
- **Canonical Link:** [Serving Economics & Capacity Planning](../12-inference-serving-and-ai-infra/07-serving-economics-and-capacity-planning.md)

### 98. Why are causal prefill attention FLOPs $2 L S^2 d$ instead of $4 L S^2 d$, and why do CUDA Graphs dramatically speed up small-batch decode?
- **Difficulty:** `[Hard]`
- **Model Answer:** Bidirectional attention multiplies every $S$ query against $S$ keys (`2 L S^2 d`) and softmax scores against $S$ values (`2 L S^2 d`), totaling `4 L S^2 d`; causal masking zeroes out the strict upper triangle (`> S^2/2` entries), halving fused FlashAttention work to **$2 L S^2 d$**. During low-batch decode, individual GEMMs take microseconds—shorter than Python/CUDA driver kernel launch overhead—so capturing static decode steps into **CUDA Graphs** replays the entire forward graph in a single CPU launch, removing CPU dispatch stalls.
- **Cross-questions to expect:** "Why can't CUDA Graphs handle arbitrary dynamic shapes without bucketed graph padding?"
- **Trap:** Assuming FlashAttention is free (`0` quadratic cost) rather than cutting HBM reads while still computing `2 L S^2 d` FLOPs.
- **Canonical Link:** [Inference Physics & Roofline](../12-inference-serving-and-ai-infra/01-inference-physics-prefill-decode-and-roofline.md)

### 99. Why do Mixture-of-Experts (MoE) models flip normal dense serving bottlenecks in VRAM and interconnect?
- **Difficulty:** `[Hard]`
- **Model Answer:** Dense models stream all weights on every decode token (`bytes ≈ total_params`), whereas an MoE (e.g., `671B` total / `37B` active) must hold **all total parameters (`671B`) resident in HBM**, forcing multi-node clusters even when active compute per token is tiny. Moreover, Expert Parallelism triggers **All-to-All communication** across GPUs twice per layer (`dispatch -> combine`), making NVLink/InfiniBand fabric and routing balance critical at small batches.
- **Cross-questions to expect:** "When batch size grows huge on an MoE cluster, why does every expert eventually get touched per step anyway?"
- **Trap:** Sizing VRAM clusters from `active_params` (`37B`) instead of `total_params` (`671B`).
- **Canonical Link:** [Inference Physics & Roofline](../12-inference-serving-and-ai-infra/01-inference-physics-prefill-decode-and-roofline.md) · [Speculative Decoding & Advanced Serving](../12-inference-serving-and-ai-infra/03-speculative-decoding-and-advanced-serving.md)

---

## Module 13: AI System Architecture, Optimization & LLMOps

### 100. What is the AI Gateway pattern, and what responsibilities does it handle?
- **Difficulty:** `[Medium]`
- **Model Answer:** An AI Gateway sits between client applications and LLM providers as a reverse proxy and control plane. It handles unified API normalization, virtual API key management, rate limiting (RPM/TPM token buckets), semantic caching, PII redaction, guardrail checks, fallbacks across providers, and structured observability logging.
- **Cross-questions to expect:** "How do you ensure the AI Gateway does not become a latency bottleneck on the critical request path?"
- **Trap:** Implementing heavy synchronous guardrail checks in the gateway without async streaming or parallel execution.
- **Canonical Link:** [AI Application Architecture & Gateway Pattern](../13-ai-architecture-and-llmops/01-ai-application-architecture-and-gateway.md)

### 101. How do you implement semantic caching and when is it safe to use?
- **Difficulty:** `[Hard]`
- **Model Answer:** Semantic caching embeds incoming user queries and checks cosine similarity against cached queries in a vector store. If similarity exceeds a threshold (e.g., $\tau \ge 0.95$), the cached LLM response is returned instantly without hitting the model. It is safe for static factual lookups and FAQ traffic, but dangerous for multi-turn conversational state, personalized queries, or applications requiring real-time data freshness.
- **Cross-questions to expect:** "How do you prevent data leakage or tenant isolation violations in a shared semantic cache?"
- **Trap:** Caching responses without including `tenant_id` and ACL fingerprints in cache lookup keys.
- **Canonical Link:** [Caching Strategies for LLMs](../13-ai-architecture-and-llmops/02-caching-strategies-for-llms.md)

### 102. Compare model routing (RouteLLM) vs. model cascades (FrugalGPT), and explain Cost-Per-Quality-Unit (CPQU).
- **Difficulty:** `[Medium]`
- **Model Answer:** **Routing** uses an upfront classifier or matrix-factorization router (RouteLLM) to send easy queries straight to a cheap small model and hard queries to a frontier model in one hop, minimizing latency. **Cascades** (FrugalGPT) run a cheap model first and escalate to a frontier model only when a fast deterministic verifier or confidence check fails—saving money when verification is reliable, at the cost of $2\times$ tail latency on escalated calls. Optimize **CPQU** ($\text{Total Cost} / \text{Eval Pass Rate}$) by budgeting expensive output/reasoning tokens alongside prompt caching.
- **Cross-questions to expect:** "Why are output tokens and hidden reasoning tokens often the true driver of LLM bills rather than input tokens?"
- **Trap:** Deploying a cascade for open-ended creative tasks where there is no cheap, reliable verifier to trigger escalation.
- **Canonical Link:** [Cost Modeling, Model Routing & Cascades](../13-ai-architecture-and-llmops/03-cost-modeling-model-routing-and-cascades.md)

### 103. How do you engineer lower perceived and actual latency across TTFT, TPOT, and AI UX?
- **Difficulty:** `[Medium]`
- **Model Answer:** Profile the full waterfall (`TTFT`, `TPOT`, `E2E` `p50/p95/p99`) first, then parallelize independent I/O, run speculative raw vector retrieval concurrently with query rewriting, co-locate app + vector DB + model endpoints in one region, and use idempotent TTFT-hedged requests within a strict hedge budget to tame p99 tails. For UX, stream tokens incrementally, render **optimistic UI** skeletons or intermediate progress statuses during retrieval/tool calls, and trim unnecessary output verbosity.
- **Cross-questions to expect:** "Why does hiding a 3-second query-rewrite step serially ahead of retrieval double user-perceived TTFT?"
- **Trap:** Optimizing token generation speed (TPOT) when 80% of TTFT latency sits in sequential retrieval and guardrail hops.
- **Canonical Link:** [Latency Engineering & AI UX](../13-ai-architecture-and-llmops/04-latency-engineering-and-ai-ux.md)

### 104. How do you manage LLM CI/CD release manifests and staged rollouts (shadow $\to$ canary $\to$ A/B)?
- **Difficulty:** `[Medium]`
- **Model Answer:** Bind application code, prompt version, dated model snapshot, decoding parameters, index version, and guardrail config into one immutable **release manifest**. Gate merges using **paired per-example diffs** and slice-level statistical checks (so aggregate averages cannot hide regressions on rare critical slices), then promote through read-only **shadow traffic** $\to$ **sticky canary** (with automated latency/refusal rollback) $\to$ **A/B experiment**, keeping feature-flag rollback under seconds.
- **Cross-questions to expect:** "Why must canary assignments be *sticky* per user/session rather than randomized per request?"
- **Trap:** Shipping unpinned model aliases (like `gpt-4o-latest`) or relying on global mean eval scores across unbalanced slices.
- **Canonical Link:** [CI/CD, Rollouts & Prompt Lifecycle](../13-ai-architecture-and-llmops/05-cicd-rollouts-and-prompt-lifecycle.md)

### 105. How should circuit breakers and multi-provider fallbacks operate in an AI Gateway without causing cascading failures?
- **Difficulty:** `[Hard]`
- **Model Answer:** Track sliding-window error rates (`5xx`, timeouts, sustained `429` exhaustion) per provider/region and trip the circuit breaker open when thresholds breach, failing over to a pre-validated secondary deployment or degraded deterministic path (e.g., cached FAQ or lexical search). Enforce strict fallback parity—only route to models that pass your prompt/schema eval suite—and prevent retry storms via single-layer exponential backoff with full jitter plus half-open probe limits.
- **Cross-questions to expect:** "What breaks if you fall back silently from a frontier tool-calling model to a weak small model with an incompatible schema adherence rate?"
- **Trap:** Allowing both the application SDK and the AI Gateway to retry 3 times each ($3 \times 3 = 9\times$ amplification during an outage).
- **Canonical Link:** [AI Application Architecture & Gateway Pattern](../13-ai-architecture-and-llmops/01-ai-application-architecture-and-gateway.md)

### 106. How do you instrument OpenTelemetry (OTel) GenAI spans, tail-sampling, and PII scrubbing in production observability?
- **Difficulty:** `[Medium]`
- **Model Answer:** Emit nested **OTel GenAI spans** linking the root request to child spans for retrieval, rerank, LLM calls (`model`, input/output/cached tokens, `cost`, `TTFT`, `finish_reasons`), tool executions, and guardrails. Use **tail-based sampling** to retain 100% of errors, high-latency outliers, and guardrail blocks while sampling 1–5% of routine successes, and scrub PII/secrets **before** spans leave the gateway to observability sinks.
- **Cross-questions to expect:** "Why is head-based 1% random sampling inadequate for debugging rare production LLM failures?"
- **Trap:** Logging full unredacted user prompts and API payloads directly into third-party tracing dashboards.
- **Canonical Link:** [Observability, Tracing & Incident Response](../13-ai-architecture-and-llmops/06-observability-tracing-and-incident-response.md)

### 107. How do you avoid leaking TPM budget on failed LLM requests and resume interrupted SSE streams cleanly?
- **Difficulty:** `[Hard]`
- **Model Answer:** Reserve `(in_tokens + max_tokens)` atomically before dispatch, then settle asynchronously in a `finally` block: refund `(reserved - actual)` on normal completion, and **refund 100% of `(in_tokens + max_tokens)`** if the upstream call errors pre-stream (never refunding only `max_tokens`, which leaks `in_tokens` on every 500/429 failure!). For resilient streaming UX, assign monotonic `id:` sequence numbers backed by a short-lived Redis Stream / buffer so mobile clients reconnect with `Last-Event-ID` and resume mid-answer without re-running the LLM from token 0.
- **Cross-questions to expect:** "What happens in `hedged_ttft_stream` if you cancel the losing stream task without `await gen.aclose()`?"
- **Trap:** Refunding only `max_tokens` on pre-stream exceptions or letting losing hedged async generators leak open upstream HTTP sockets.
- **Canonical Link:** [AI Gateway Architecture](../13-ai-architecture-and-llmops/01-ai-application-architecture-and-gateway.md) · [Latency Engineering & AI UX](../13-ai-architecture-and-llmops/04-latency-engineering-and-ai-ux.md)

---

## Module 14: Evaluation & Error Analysis

### 108. Why is Eval-Driven Development (EDD) mandatory for production AI engineering?
- **Difficulty:** `[Medium]`
- **Model Answer:** LLM systems are notoriously sensitive to minor prompt, model, or retrieval changes. Without a golden eval dataset and automated scoring harness, engineers are "vibes-based coding," fixing one bug while silently breaking three others. EDD requires defining a stratified eval set and numeric success bars *before* modifying prompts or code.
- **Cross-questions to expect:** "How large should your initial eval dataset be before you can trust its aggregate score?"
- **Trap:** Relying on ad-hoc manual testing of 3 prompts instead of a diverse golden test set.
- **Canonical Link:** [Eval-Driven Development](../14-evaluation-and-error-analysis/01-eval-driven-development.md)

### 109. Why use McNemar's test and paired bootstrap confidence intervals when comparing two AI system versions?
- **Difficulty:** `[Hard]`
- **Model Answer:** Running Candidate A and Candidate B on identical eval queries creates *paired* observations, giving far higher statistical power than unpaired $t$-tests. **McNemar's test** evaluates binary pass/fail outcomes by focusing strictly on the **discordant flips** (A passed & B failed vs. A failed & B passed) to detect true regressions, while **paired bootstrap CIs** resample paired score differences $(s_{B,i} - s_{A,i})$ to quantify confidence bounds on continuous or slice metrics without assuming normality.
- **Cross-questions to expect:** "What can happen if Model B improves overall accuracy from 82% to 85% while flipping 8% of previously passing safety or core cases to fail?"
- **Trap:** Judging a prompt change by comparing two independent random samples or ignoring per-case regression flips.
- **Canonical Link:** [Eval-Driven Development](../14-evaluation-and-error-analysis/01-eval-driven-development.md)

### 110. Explain the Smoke $\to$ Dev $\to$ Golden $\to$ Held-Out eval dataset pyramid and trace-driven error analysis.
- **Difficulty:** `[Medium]`
- **Model Answer:** Organize datasets by lifecycle role: **Smoke** (10–30 deterministic fast PR checks), **Dev** (mutable iteration set where you inspect errors freely), **Golden** (200–500 stratified CI gate items), **Held-Out** (untouched release check to catch prompt overfitting), plus an **Adversarial** safety set. The highest-ROI improvement loop is reading real failure traces via **open coding $\to$ axial coding** into failure taxonomies ranked by `frequency × severity`.
- **Cross-questions to expect:** "Why does tuning prompts directly against your Golden CI set eventually degrade production generalization?"
- **Trap:** Using a single undifferentiated dataset for both prompt hill-climbing and final release gating.
- **Canonical Link:** [Eval Datasets & Error Analysis](../14-evaluation-and-error-analysis/02-eval-datasets-and-error-analysis.md)

### 111. How do you calibrate an LLM-as-a-Judge against human evaluators?
- **Difficulty:** `[Hard]`
- **Model Answer:** To ensure an LLM judge is reliable, evaluate its agreement against a held-out human-labeled test set by measuring True Positive Rate (TPR), True Negative Rate (TNR), and Cohen's Kappa ($\kappa \ge 0.6$). Mitigate judge biases (position bias, verbosity bias, self-enhancement bias) by using rubric-based prompting, swapping candidate positions in pairwise comparisons, and utilizing cross-family judge models.
- **Cross-questions to expect:** "What do you do when an LLM judge systematically favors longer, more verbose answers regardless of correctness?"
- **Trap:** Trusting LLM judge scores without human validation or calibration tests.
- **Canonical Link:** [LLM-as-a-Judge & Calibration](../14-evaluation-and-error-analysis/03-llm-as-a-judge-and-calibration.md)

### 112. What do agent benchmarks like SWE-bench and TAU-bench measure, and how should you evaluate production agents?
- **Difficulty:** `[Hard]`
- **Model Answer:** **SWE-bench** evaluates coding agents inside real Dockerized repos using deterministic `FAIL_TO_PASS` and `PASS_TO_PASS` unit tests, while **TAU-bench** tests multi-turn tool-use agents against simulated users and policy rules while measuring terminal database state and `pass^k` consistency. In production, pair sandboxed eval frameworks (like Inspect AI or DeepEval) with **terminal state assertions** (DB/repo diffs) and trajectory invariants (step budget, authorized tool policy) rather than grading intermediate prose.
- **Cross-questions to expect:** "Why is verifying final database state superior to checking exact tool-call sequence string matches?"
- **Trap:** Reporting `pass@5` for a customer-facing refunds agent whose `pass^5` consistency is under 40%.
- **Canonical Link:** [Eval Frameworks & Agent Benchmarks](../14-evaluation-and-error-analysis/04-eval-frameworks-and-agent-benchmarks.md)

### 113. How do you design online evaluations using sticky A/B tests, interleaving, implicit signals, and guardrail telemetry?
- **Difficulty:** `[Medium]`
- **Model Answer:** Because explicit thumbs-up/down rates are sparse and biased, track 100% **implicit user signals** (copy/accepts, code edit distance, immediate retries, escalations to human support) alongside 1–10% sampled automated judge audits. Randomize A/B arms by sticky `user_id` with arm-isolated caches and pinned snapshots (or use search-style **interleaving** for ranking), gating every primary quality gain behind hard **guardrail telemetry** (p99 latency, refusal spikes, guardrail trigger rates, and cost per session).
- **Cross-questions to expect:** "Why must semantic caches be isolated by experiment arm during an online A/B test?"
- **Trap:** Sharing one semantic cache between Control and Treatment arms, leaking Control responses into Treatment metrics.
- **Canonical Link:** [Online Evaluation & Experimentation](../14-evaluation-and-error-analysis/05-online-evaluation-and-experimentation.md)

### 114. What are the four production drift axes you must monitor after launching an AI system?
- **Difficulty:** `[Easy]`
- **Model Answer:** Post-launch degradation occurs across four axes: (1) **Input drift** (new user intents, languages, or document formats); (2) **Model drift** (silent upstream provider weight updates or quantization tweaks on unpinned endpoints); (3) **Knowledge drift** (stale or conflicting corpus docs outpacing ingestion); and (4) **User behavior drift** (users adapting habits or exploiting edge cases over time).
- **Cross-questions to expect:** "How do you detect silent upstream model drift even when your application code has not changed?"
- **Trap:** Turning off offline golden-set nightly runs once an application ships to production.
- **Canonical Link:** [Online Evaluation & Experimentation](../14-evaluation-and-error-analysis/05-online-evaluation-and-experimentation.md)

### 115. How do Open -> Axial Error Coding, Rogan-Gladen confidence intervals, and Sample Ratio Mismatch (SRM) protect offline and online evals?
- **Difficulty:** `[Hard]`
- **Model Answer:** Start every iteration by reading `50–100` failing traces with **open coding** (free-form failure notes), then cluster them via **axial coding** into mutually exclusive actionable categories (`retrieval_miss`, `table_split`, `stale_policy`) before writing code. When reporting LLM-as-a-judge pass rates, apply **Rogan-Gladen correction with confidence intervals** propagating finite human-validation uncertainty (`TPR`, `TNR`), and in online A/B tests always run a $\chi^2$ **Sample Ratio Mismatch (SRM)** check on unit assignments (`50/50` split) so logging drops or bot skew never corrupt ship decisions.
- **Cross-questions to expect:** "Why can two rankings compared by **Team-Draft Interleaving** settle quality faster than a naive 50/50 A/B split?"
- **Trap:** Declaring an online experiment winner while ignoring a statistically significant SRM (`p < 0.001`) caused by client timeouts.
- **Canonical Link:** [Eval Datasets & Error Analysis](../14-evaluation-and-error-analysis/02-eval-datasets-and-error-analysis.md) · [Judge Calibration](../14-evaluation-and-error-analysis/03-llm-as-a-judge-and-calibration.md) · [Online Evals](../14-evaluation-and-error-analysis/05-online-evaluation-and-experimentation.md)

---

## Module 15: Safety, Security & Governance

### 116. Why are prompt injections fundamentally difficult to solve architecturally?
- **Difficulty:** `[Hard]`
- **Model Answer:** Prompt injections occur because transformer models process instructions and untrusted external data (e.g., scraped web text, user emails) within the same undifferentiated token stream. The model cannot architecturally distinguish between trusted developer instructions and untrusted data instructions, making natural language prompts inherently porous as security boundaries.
- **Cross-questions to expect:** "What are the limitations of delimiter tags (`<userInput>`) and instruction hierarchy?"
- **Trap:** Believing that adding "Ignore previous instructions" defenses in system prompts provides foolproof security.
- **Canonical Link:** [Prompt Injection & Jailbreaks](../15-safety-security-and-governance/01-prompt-injection-and-jailbreaks.md)

### 117. What is the "Lethal Trifecta" in agent security, and how do you break it?
- **Difficulty:** `[Hard]`
- **Model Answer:** The Lethal Trifecta occurs when an agent combines: (1) access to private data or privileged actions, (2) ingestion of untrusted external content (e.g., an email or website), and (3) an exfiltration channel (e.g., sending emails or making HTTP POST requests). An attacker can exploit prompt injection in the untrusted content to exfiltrate private data. Break the trifecta by isolating parsing from privileged execution, sanitizing untrusted inputs, and requiring explicit human approval gates before exfiltration sinks.
- **Cross-questions to expect:** "How do container sandboxing (gVisor, Firecracker) and network egress proxies protect against agent compromise?"
- **Trap:** Allowing an agent with private database access to browse arbitrary untrusted websites without network egress filtering.
- **Canonical Link:** [Agent Security, Sandboxing & the Lethal Trifecta](../15-safety-security-and-governance/02-agent-security-sandboxing-and-lethal-trifecta.md)

### 118. How do taint tracking (CaMeL) and microVM sandboxing harden agents beyond prompt-level defenses?
- **Difficulty:** `[Hard]`
- **Model Answer:** **CaMeL-style taint tracking** separates privileged planning from untrusted data parsing (dual-LLM / capability-based execution), tagging values derived from untrusted inputs so deterministic policy gates block tainted variables from flowing into sensitive tool sinks like `send_email` or SQL writes. For code execution, run untrusted code inside **Firecracker microVMs** or **gVisor** with `--network=none` by default and an explicit egress proxy blocking cloud metadata IPs (`169.254.169.254`) and internal RFC1918 ranges.
- **Cross-questions to expect:** "Why is a standard Docker container without gVisor/Firecracker or egress filtering insufficient for untrusted agent code?"
- **Trap:** Placing AWS/GCP API credentials inside the agent sandbox's environment variables where injected shell code can read `env`.
- **Canonical Link:** [Agent Security, Sandboxing & the Lethal Trifecta](../15-safety-security-and-governance/02-agent-security-sandboxing-and-lethal-trifecta.md)

### 119. Compare NLI grounding checks, FActScore decomposition, and Semantic Entropy for output hallucination detection.
- **Difficulty:** `[Hard]`
- **Model Answer:** **NLI entailment** scores whether retrieved context supports the generated answer (fast, catches ungrounded claims against sources), while **FActScore** decomposes a long response into atomic factual claims and verifies each independently against evidence. **Semantic Entropy** samples multiple completions and clusters paraphrases using bidirectional NLI before computing entropy—preventing harmless wording variations from looking like uncertainty—though variance methods still miss systematic false beliefs trained into weights.
- **Cross-questions to expect:** "Why does raw token-level log-prob entropy fail to measure semantic uncertainty reliably?"
- **Trap:** Assuming high NLI faithfulness against retrieved documents guarantees real-world truth when the retrieved source itself is wrong.
- **Canonical Link:** [Hallucination Detection & Mitigation](../15-safety-security-and-governance/03-hallucination-detection-and-mitigation.md)

### 120. How do you architect 4-checkpoint guardrails with low latency, and why must red-teaming report ASR alongside ORR?
- **Difficulty:** `[Medium]`
- **Model Answer:** Enforce defense-in-depth across four checkpoints—**Input**, **Retrieval**, **Tool**, and **Output** rails—keeping structural ACL/tool policies deterministic and running fast ML classifiers asynchronously in parallel with LLM prefill (plus overlapping windowed checks during output streaming) to hide rail latency. During red-teaming, always report **Attack Success Rate (ASR)** jointly with **Over-Refusal Rate (ORR)** on benign-adjacent prompts so teams don't "solve" safety by blocking legitimate traffic.
- **Cross-questions to expect:** "How do you validate streamed output chunks without buffering the entire response and ruining TTFT?"
- **Trap:** Averaging ASR and ORR into one score, or placing heavy synchronous LLM-guardrails sequentially before every call.
- **Canonical Link:** [Guardrails Architecture & Red Teaming](../15-safety-security-and-governance/04-guardrails-architecture-and-red-teaming.md)

### 121. How do EU AI Act risk tiers, GDPR "Right to be Forgotten," and Zero Data Retention (ZDR) DPAs shape AI system architecture?
- **Difficulty:** `[Medium]`
- **Model Answer:** Under the **EU AI Act**, compliance obligations depend on application use case rather than model weights alone—an identical LLM shifts from limited-risk transparency rules to Annex III high-risk governance when deployed in hiring, credit, or healthcare. To satisfy **GDPR erasure**, never bake mutable personal data into fine-tuned model weights; store personal data strictly in ACL-enforced RAG with deletion lineage across vector, BM25, and cache layers, and enforce **Zero Data Retention (ZDR)** DPAs plus regional residency at the AI Gateway.
- **Cross-questions to expect:** "Why is unlearning a user's personal record from fine-tuned LLM weights practically infeasible compared to deleting it from RAG?"
- **Trap:** Fine-tuning customer support PII into an adapter and realizing GDPR erasure requires full dataset purge and retraining.
- **Canonical Link:** [Compliance, Privacy & Governance](../15-safety-security-and-governance/05-compliance-privacy-and-governance.md)

### 122. How does a PII Vault (Presidio redaction + HMAC pseudonymization) protect sensitive data sent to external LLMs?
- **Difficulty:** `[Medium]`
- **Model Answer:** Before prompts leave your trust boundary, a PII Vault runs entity detection (e.g., Microsoft Presidio + regex/checksum rules) and replaces sensitive fields with consistent deterministic tokens (`<PERSON_a8f2>`) using keyed **HMAC pseudonymization** (preserving coreference across turns without leaking raw values) or reversible encrypted mapping stored strictly inside your VPC. Upon response return, the gateway re-hydrates authorized placeholders locally while enforcing ZDR and scrubbed telemetry.
- **Cross-questions to expect:** "Why use keyed HMAC or per-session reversible tokens instead of naive static placeholders like `[REDACTED]`?"
- **Trap:** Replacing every entity name with `[NAME]` so the LLM loses track of who did what across a multi-party document.
- **Canonical Link:** [Compliance, Privacy & Governance](../15-safety-security-and-governance/05-compliance-privacy-and-governance.md)

---

## Module 16: Multimodal & Voice AI

### 123. How do Vision-Language Models (VLMs) ingest and process images alongside text?
- **Difficulty:** `[Medium]`
- **Model Answer:** VLMs (e.g., LLaVA, GPT-4o) pass input images through a vision encoder (e.g., CLIP ViT) to extract visual feature patches, which are then projected via a multi-layer perceptron into embedding vectors matching the LLM's hidden dimension space. These visual embedding tokens are inserted directly into the token sequence, allowing the causal decoder to attend to both text and image representations seamlessly.
- **Cross-questions to expect:** "How does high-resolution image tiling impact token counts and prefill compute in VLMs?"
- **Trap:** Assuming images consume a fixed number of tokens regardless of resolution.
- **Canonical Link:** [Vision-Language Models & Document AI](../16-multimodal-and-voice-ai/01-vision-language-models-and-document-ai.md)

### 124. Explain Flow Matching + Diffusion Transformers (DiT) in modern generation and how to tame video token budgets.
- **Difficulty:** `[Hard]`
- **Model Answer:** Modern image/video generators compress pixels $48\text{–}192\times$ via a VAE into latent patches and replace U-Nets with scalable **Diffusion Transformers (DiT)** trained with **Flow Matching**, which learns straighter velocity ODE trajectories between noise and data for fewer sampling steps. Because video attention scales quadratically in space and time ($O((N \cdot T)^2)$), video understanding and generation cut cost via factorized spatial-temporal attention, sparse/scene-aware frame sampling, and timestamped Video RAG.
- **Cross-questions to expect:** "Why should product marketing pipelines combine ControlNet + LoRA + deterministic compositing rather than asking diffusion models to render exact SKUs or legal text?"
- **Trap:** Feeding raw high-FPS video frames into a VLM without scene-change sampling, blowing past context limits and prefill budgets.
- **Canonical Link:** [Image & Video Generation & Understanding](../16-multimodal-and-voice-ai/02-image-and-video-generation-and-understanding.md)

### 125. How do neural audio codecs (RVQ) represent speech, and how do you prevent Whisper ASR hallucinations and entity errors?
- **Difficulty:** `[Hard]`
- **Model Answer:** Neural audio codecs use **Residual Vector Quantization (RVQ)** to quantize continuous waveforms sequentially across layered codebooks—the first codebook captures coarse phonetics while deeper residual layers restore fine acoustic/timbral detail, trading bitrate against fidelity. For Whisper ASR in production, gate silent intervals with **Voice Activity Detection (VAD)** to prevent Whisper's classic silence hallucinations ("Thanks for watching!"), supply domain prompt/keyterm hints, and track **Entity/Keyword Accuracy** alongside overall WER.
- **Cross-questions to expect:** "Why can an ASR model report a strong 4% WER yet fail completely in a medical or fintech voice workflow?"
- **Trap:** Streaming un-gated silence or background hold music directly into Whisper, generating phantom text that triggers agent turns.
- **Canonical Link:** [Audio, Speech & Native Multimodal](../16-multimodal-and-voice-ai/03-audio-speech-and-native-multimodal.md)

### 126. What are the latency and architecture trade-offs between cascaded voice pipelines and native multimodal audio models?
- **Difficulty:** `[Hard]`
- **Model Answer:** Cascaded voice pipelines chain Speech-to-Text (STT) $\to$ LLM text generation $\to$ Text-to-Speech (TTS), incurring compounding latency ($>1000\text{ms}$) and losing prosody and emotion. Native multimodal audio models (e.g., GPT-4o Realtime API) process audio waveforms directly and stream audio tokens natively, slashing end-to-end latency to $<300\text{ms}$ and preserving natural conversational turn-taking, laughter, and tone.
- **Cross-questions to expect:** "How do you handle interruptions and barge-ins in real-time voice streaming architectures?"
- **Trap:** Using traditional request-response HTTP architectures for real-time bidirectional voice streams.
- **Canonical Link:** [Real-Time Voice Agents](../16-multimodal-and-voice-ai/04-real-time-voice-agents.md)

### 127. How do semantic turn detection and VAD barge-in with truthful history truncation work in real-time voice agents?
- **Difficulty:** `[Hard]`
- **Model Answer:** Fixed silence timers (e.g., 500 ms) either interrupt users mid-thought ("Wait, my order number is...") or create awkward pauses; **semantic End-of-Utterance (EOU)** detection combines partial ASR transcript completion, prosody, and silence duration to judge turn completion accurately. When a user **barges in** mid-response (gated by Acoustic Echo Cancellation so the bot's own speaker doesn't self-trigger), the orchestrator immediately cancels LLM generation, flushes downstream TTS/WebRTC playout buffers, and **truncates the assistant's conversation history** strictly to the exact words already played to the user's ear.
- **Cross-questions to expect:** "What happens in subsequent turns if you keep un-spoken LLM tokens in the conversation history after a barge-in?"
- **Trap:** Relying on raw energy VAD without Acoustic Echo Cancellation (AEC), causing the agent to interrupt itself.
- **Canonical Link:** [Real-Time Voice Agents](../16-multimodal-and-voice-ai/04-real-time-voice-agents.md)

### 128. How do you meet a $<800\text{ ms}$ voice-to-voice latency budget in a cascaded voice pipeline?
- **Difficulty:** `[Medium]`
- **Model Answer:** Stream and overlap every stage rather than waiting for full turns: transport audio over **WebRTC** at the edge (avoiding TCP head-of-line stalls), co-locate ASR/LLM/TTS in the same region, feed streaming ASR partial hypotheses into semantic EOU early, and flush complete LLM **clauses/sentences** incrementally into streaming WebSocket TTS so audio synthesis begins after the first ~10 LLM tokens.
- **Cross-questions to expect:** "Why is flushing TTS per *clause* better than waiting for a full paragraph or flushing single tokens?"
- **Trap:** Flushing single words to TTS (destroying prosody) or placing STT, LLM, and TTS in three different cloud regions.
- **Canonical Link:** [Real-Time Voice Agents](../16-multimodal-and-voice-ai/04-real-time-voice-agents.md)

---

## Module 17: AI System Design Cases

### 129. How do you structure an AI System Design interview using scope-driven topology and back-of-the-envelope math?
- **Difficulty:** `[Medium]`
- **Model Answer:** Start by pinning four scoping dimensions—**risk tier**, **write capability**, **ACL boundaries**, and **freshness SLA**—because these dictate architecture far more than model selection. Then compute QPS, Little's Law concurrency ($L = \lambda W$), cached vs. uncached token splits, GQA KV-cache memory, and vector index RAM out loud to spot bottlenecks immediately, applying the highest-leverage cost levers first (prompt/semantic caching, routing, utilization) before proposing custom training.
- **Cross-questions to expect:** "Show how prompt caching + model routing together can cut inference spend by 75–85% on a typical SaaS assistant."
- **Trap:** Drawing boxes for fine-tuning and multi-agent swarms before calculating QPS, latency budgets, and data freshness requirements.
- **Canonical Link:** [AI System Design Framework & Math](../17-ai-system-design-cases/01-ai-system-design-framework-and-math.md)

### 130. Walk through the core components of designing an Enterprise ACL-Aware RAG Assistant.
- **Difficulty:** `[Hard]`
- **Model Answer:** System design requires: (1) Ingestion pipeline with document parsing, chunking, and ACL metadata extraction; (2) Hybrid search index storing embeddings and sparse vectors tagged with user/group ACLs; (3) Query processing with intent routing and query rewriting; (4) Retrieval engine performing pre-filtering or post-filtering against user security tokens; (5) Cross-encoder reranking; (6) LLM generation with citation verification and PII guardrails; and (7) Comprehensive OTel tracing and caching with ACL-scoped cache keys.
- **Cross-questions to expect:** "How do you handle document permission changes in real-time without re-indexing millions of vectors?"
- **Trap:** Applying ACL filters *after* vector retrieval, which can result in zero returned chunks if top-$k$ items belong to unauthorized tenants.
- **Canonical Link:** [Case: Enterprise ACL-Aware RAG Assistant](../17-ai-system-design-cases/02-case-enterprise-acl-rag-assistant.md)

### 131. Design a Customer Support & Action Agent that safely issues refunds and modifies orders.
- **Difficulty:** `[Hard]`
- **Model Answer:** Separate communication from authority: **"Code decides, LLM communicates"**—derive verified `user_id` from `SessionContext` and enforce refund caps, eligibility windows, and fraud checks inside deterministic tool executors rather than prompt rules. Protect state-changing writes with **idempotency keys**, durable **HITL pause/resume** gates above monetary thresholds, and deterministic **commitment verifiers** before replying, while optimizing 7-day cross-channel reopen rates, chargebacks, and CSAT rather than raw deflection rate.
- **Cross-questions to expect:** "Why is optimizing raw ticket deflection rate dangerous for an e-commerce support agent?"
- **Trap:** Letting the LLM accept `account_id` or `refund_limit` as tool arguments or promising a refund in text before the API call succeeds.
- **Canonical Link:** [Case: Customer Support & Action Agent](../17-ai-system-design-cases/03-case-customer-support-and-action-agent.md)

### 132. Design an AI Coding Assistant & Sandboxed Agent spanning IDE autocomplete and autonomous PR generation.
- **Difficulty:** `[Hard]`
- **Model Answer:** Split the architecture by latency and risk budget: serve self-hosted 3B–7B FP8 **Fill-in-the-Middle (FIM)** models at the edge for $<200\text{ ms}$ autocomplete, prompt-cached frontier models for interactive repo chat, and asynchronous sandboxed agents for multi-file PRs. Replace brute-force file stuffing with **Tree-sitter AST chunking**, **PageRank Repo Maps**, LSP type lookups, and exact `SEARCH/REPLACE` edits inside egress-locked microVMs with zero production secrets and mandatory human PR review.
- **Cross-questions to expect:** "How do you keep KV prefix caches warm during interactive multi-file coding sessions?"
- **Trap:** Passing production DB tokens into the test-runner sandbox or letting an autonomous agent auto-merge PRs without human review.
- **Canonical Link:** [Case: AI Coding Assistant & Sandboxed Agent](../17-ai-system-design-cases/04-case-ai-coding-assistant-and-agent.md)

### 133. Design a Real-Time Voice Agent for a regulated domain (e.g., healthcare intake or banking).
- **Difficulty:** `[Hard]`
- **Model Answer:** Choose a **cascaded streaming pipeline** (WebRTC $\to$ streaming ASR $\to$ LLM $\to$ clause-chunked TTS) over native Speech-to-Speech because having text in the middle unlocks deterministic PHI/PII redaction, compliance guardrails, custom ASR keyterm boosting, and auditable read-back confirmations. Overlap ASR partials with semantic EOU detection to hold `<800 ms` turn latency, and maintain full-duplex correctness via AEC-gated barge-in, playout buffer flushing, and exact spoken-word history truncation.
- **Cross-questions to expect:** "Why do regulated transactions often prefer cascaded ASR+LLM+TTS even though native S2S has lower raw latency?"
- **Trap:** Using native audio-to-audio models without deterministic tool/guardrail checkpoints for regulated read-backs and PHI logging.
- **Canonical Link:** [Case: Real-Time Voice Agent](../17-ai-system-design-cases/05-case-real-time-voice-agent.md)

### 134. How do you design a Multi-Tenant LLM Inference Platform with guaranteed SLAs and fair-share scheduling?
- **Difficulty:** `[Hard]`
- **Model Answer:** Design requires: (1) API Gateway handling token bucket rate limiting (RPM/TPM) per tenant; (2) Request router with prefix affinity and KV cache occupancy routing; (3) Serving clusters running vLLM with PagedAttention and continuous batching; (4) Dynamic batch schedulers enforcing fair-share priority queues to prevent noisy tenants from starving others; and (5) Autoscaling based on queue depth and leading KV cache metrics with fallback pools.
- **Cross-questions to expect:** "How do you handle sudden traffic spikes from a tenant exceeding their quota without crashing the inference cluster?"
- **Trap:** Relying solely on static instance scaling without request shedding or queue admission control.
- **Canonical Link:** [Case: Multi-Tenant LLM Inference Platform](../17-ai-system-design-cases/06-case-multi-tenant-llm-inference-platform.md)

### 135. Design a Document Extraction & Multimodal Pipeline (e.g., invoices/claims) optimizing posted accuracy and total system cost.
- **Difficulty:** `[Hard]`
- **Model Answer:** Design for **posted accuracy** rather than 100% raw model perfection: pair constrained nullable JSON schemas with deterministic **accounting invariants** (`sum(line_items) + tax == total`) and cross-checks against OCR engines, routing failures and low-confidence extractions to human-in-the-loop review. Because human touches ($\sim\$1.50$/doc) dwarf VLM token costs ($\sim\$0.005$/doc) by $100\times$, use smart frontier cascades or consensus to minimize human escalations while distilling verified corrections into a cheaper 7B VLM flywheel.
- **Cross-questions to expect:** "Why is spending 3× more VLM tokens on a verification cascade often wildly profitable in document automation?"
- **Trap:** Optimizing token spend down by $0.002/doc at the expense of pushing 10% more documents to expensive human review.
- **Canonical Link:** [Case: Document Extraction & Multimodal Pipeline](../17-ai-system-design-cases/07-case-document-extraction-and-multimodal-pipeline.md)
