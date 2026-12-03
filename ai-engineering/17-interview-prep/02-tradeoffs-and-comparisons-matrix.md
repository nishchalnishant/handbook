---
module: "AI Engineering"
topic: "Interview Prep"
subtopic: "Tradeoffs and Comparisons Matrix"
prerequisites: ["../00-overview/01-what-is-ai-engineering.md"]
difficulty: "advanced"
tags: ["interview-prep", "tradeoffs", "comparisons", "architecture"]
status: "unread"
---

# Tradeoffs & Comparisons Matrix

This matrix provides dense, structured comparisons for 12 major AI engineering design decisions. Each table breaks down options across axes, performance/cost profiles, failure modes, and canonical handbook lesson links.

---

## 1. Architecture: BERT vs GPT vs T5 vs Mamba

| Dimension | BERT (Encoder) | GPT (Decoder-only) | T5 (Encoder-Decoder) | Mamba (SSM / Hybrid) |
|---|---|---|---|---|
| **Architecture** | Bidirectional Transformer | Causal Decoder (Autoregressive) | Bi-directional Encoder + Causal Decoder | State Space Model (Selective SSM) |
| **Pretraining Objective** | MLM (Masked Language Modeling) | CLM (Causal Language Modeling) | Span Corruption / Seq2Seq | State Space Selective Recurrence |
| **Compute Complexity** | $O(N^2)$ training / inference | $O(N^2)$ training / $O(N)$ decode | $O(N^2)$ encoder + decoder | $O(N)$ training / $O(1)$ state decode |
| **When to pick** | Classification, embedding, token extraction | Generative chat, reasoning, tool use, coding | Translation, structured text transformation | Long-context linear scaling, edge/streaming |
| **Latency / Cost** | Low training cost; fast inference | Moderate prefill; expensive KV-cache decode | High parameter overhead | Lowest decode latency; zero KV cache |
| **Failure mode** | Cannot generate text autoregressively | Expensive long-context scaling | Harder to scale for general chat | Weaker verbatim needle-in-haystack recall |
| **Canonical Link** | [BERT vs GPT vs T5](../03-model-architectures-and-families/01-bert-vs-gpt-vs-t5-architectures.md) | [Choosing the Right Architecture](../03-model-architectures-and-families/05-choosing-the-right-architecture.md) | [BERT vs GPT vs T5](../03-model-architectures-and-families/01-bert-vs-gpt-vs-t5-architectures.md) | [SSM Mamba](../03-model-architectures-and-families/04-ssm-mamba-and-hybrid-architectures.md) |

---

## 2. Positional Encodings: RoPE vs ALiBi vs YaRN

| Dimension | RoPE (Rotary Position Embedding) | ALiBi (Attention with Linear Biases) | YaRN (Yet another RoPE extensioN) |
|---|---|---|---|
| **Mechanism** | Rotates Q and K vectors in 2D planes | Adds static linear penalty slope to attention scores | Modulates RoPE base frequency + attention entropy |
| **Extrapolation** | Fails beyond train length without scaling | Excellent zero-shot length extrapolation | Extends context up to $16\times\text{--}64\times$ seamlessly |
| **When to pick** | Standard LLMs up to training context limit | Long-context models where training length is fixed | Extending pre-trained models to massive context windows |
| **Latency / Cost** | Zero runtime overhead | Zero compute overhead | Minimal interpolation overhead |
| **Failure mode** | Attention entropy collapse beyond train limit | Suboptimal performance on short-range reasoning | Requires fine-tuning / calibration on long corpus |
| **Canonical Link** | [Positional Encodings](../02-transformer-and-nlp-foundations/05-positional-encodings-and-context-extension.md) | [Positional Encodings](../02-transformer-and-nlp-foundations/05-positional-encodings-and-context-extension.md) | [Positional Encodings](../02-transformer-and-nlp-foundations/05-positional-encodings-and-context-extension.md) |

---

## 3. Attention Mechanics: MHA vs MQA vs GQA vs MLA

| Dimension | MHA (Multi-Head Attention) | MQA (Multi-Query Attention) | GQA (Grouped-Query Attention) | MLA (Multi-head Latent Attention) |
|---|---|---|---|---|
| **KV Head Ratio** | $1:1$ with query heads | $1:N$ (all query heads share 1 KV head) | $G:N$ (grouped query heads share KV heads) | Low-rank joint KV compression (DeepSeek) |
| **KV Cache Size** | Maximum ($2 \cdot B \cdot S \cdot L \cdot h \cdot d_h$) | Minimum ($1/h$ of MHA) | Balanced ($1/4$ to $1/8$ of MHA) | Extreme compression with zero quality loss |
| **When to pick** | Small models or when VRAM is unlimited | Maximum concurrency and throughput focus | Industry standard balance (Llama-3, Mistral) | Massive scale state-of-the-art architectures |
| **Latency / Cost** | High memory bandwidth bottleneck in decode | Fastest decode throughput | Optimal sweet spot for throughput & quality | Lowest VRAM bandwidth footprint at scale |
| **Failure mode** | High VRAM consumption limits batch size | Slight quality degradation on complex reasoning | Requires re-training or careful grouping | Complex implementation and weight projection |
| **Canonical Link** | [Memory-Efficient Attention](../03-model-architectures-and-families/02-memory-efficient-attention-and-kv-cache.md) | [Memory-Efficient Attention](../03-model-architectures-and-families/02-memory-efficient-attention-and-kv-cache.md) | [Memory-Efficient Attention](../03-model-architectures-and-families/02-memory-efficient-attention-and-kv-cache.md) | [Memory-Efficient Attention](../03-model-architectures-and-families/02-memory-efficient-attention-and-kv-cache.md) |

---

## 4. Scaling Capabilities: Prompt vs RAG vs Fine-Tuning vs Agents

| Dimension | Prompt Engineering | RAG (Retrieval-Augmented Generation) | Fine-Tuning (SFT / PEFT) | Agentic Systems |
|---|---|---|---|---|
| **Primary Goal** | Format instructions and shape zero-shot behavior | Inject external, private, or fresh knowledge | Adapt tone, style, output schema, or domain behavior | Execute multi-step tasks requiring tool use & planning |
| **Cost & Latency** | Lowest cost; lowest latency | Moderate latency (retrieval + rerank overhead) | High upfront training cost; fast inference | Highest latency, highest token cost, failure-prone |
| **When to pick** | First line of defense for any task | Private knowledge bases, enterprise docs, live search | Enforcing strict JSON schemas, tone, or rare jargon | Complex multi-turn workflows requiring external tools |
| **Failure mode** | Context window exhaustion / instruction drift | Retrieval miss / chunk boundary fragmentation | Hallucination of memorized false facts / overfitting | Infinite loops / token explosion / tool misuse |
| **Canonical Link** | [Prompt Anatomy](../05-prompt-and-context-engineering/01-prompt-anatomy-and-design.md) | [RAG Architecture](../07-rag-systems/01-rag-architecture-and-when-to-use-it.md) | [When to Fine-Tune](../10-fine-tuning-and-adaptation/01-when-to-fine-tune-decision-framework.md) | [Workflows vs Agents](../09-agents-and-agentic-systems/01-workflows-vs-agents-and-orchestration-patterns.md) |

---

## 5. Retrieval Strategies: BM25 vs Hybrid + Rerank vs GraphRAG vs Long-Context

| Dimension | BM25 (Lexical) | Hybrid (BM25 + Dense + RRF) | GraphRAG | Long-Context Window |
|---|---|---|---|---|
| **Matching Type** | Exact keyword / token term matching | Combines semantic vector + exact keyword match | Multi-hop graph relationship traversal | Full raw corpus in attention window |
| **Compute / Cost** | Extremely fast CPU execution | Moderate (vector search + lexical lookup) | High offline extraction; moderate query cost | Massive prefill compute and HBM KV memory |
| **When to pick** | SKUs, error codes, exact identifiers | General-purpose RAG (best default practice) | Global corpus themes and multi-hop questions | Small static corpora (<100k tokens) |
| **Failure mode** | Fails on synonyms and paraphrasing | Requires tuning weights or RRF constants $k$ | Expensive entity resolution and graph building | Slow TTFT, "lost-in-the-middle" attention decay |
| **Canonical Link** | [Text Representations](../02-transformer-and-nlp-foundations/01-text-representations-and-classical-nlp.md) | [Hybrid Search](../07-rag-systems/03-hybrid-search-and-reranking.md) | [GraphRAG](../07-rag-systems/06-graphrag-and-multimodal-rag.md) | [Context Engineering](../05-prompt-and-context-engineering/03-context-engineering.md) |

---

## 6. Vector Indexing: HNSW vs IVF-PQ vs DiskANN vs Flat

| Dimension | Exact Flat Search | HNSW (Graph-based) | IVF-PQ (Inverted File + Product Quantization) | DiskANN (Vamana Graph on SSD) |
|---|---|---|---|---|
| **Recall** | $100\%$ exact | $>95\text{--}99\%$ | $85\text{--}95\%$ (lossy compression) | $>95\%$ at billion scale |
| **RAM Footprint** | Low ($N \cdot d \cdot 4$ bytes) | High (stores graph edges in RAM) | Low (quantized vectors in RAM) | Lowest RAM (graph on NVMe SSD) |
| **When to pick** | $<100\text{K}$ vectors or evaluation baseline | Standard production vector DB ($<10\text{M}$ vectors) | Memory-constrained environments | Billion-scale vector search ($100\text{M+}$ vectors) |
| **Latency / Cost** | Slow $O(ND)$ linear scan | Sub-millisecond ANN search | Fast search with quantization overhead | Fast SSD disk I/O search |
| **Failure mode** | Unusable at scale due to linear latency | High RAM consumption per vector | Lower recall on out-of-distribution queries | Requires high-speed NVMe SSD hardware |
| **Canonical Link** | [ANN Algorithms](../06-embeddings-and-vector-search/03-ann-algorithms-hnsw-ivf-diskann.md) | [ANN Algorithms](../06-embeddings-and-vector-search/03-ann-algorithms-hnsw-ivf-diskann.md) | [ANN Algorithms](../06-embeddings-and-vector-search/03-ann-algorithms-hnsw-ivf-diskann.md) | [ANN Algorithms](../06-embeddings-and-vector-search/03-ann-algorithms-hnsw-ivf-diskann.md) |

---

## 7. Adaptation Methods: Full Fine-Tune vs LoRA vs QLoRA vs DoRA

| Dimension | Full Fine-Tuning | LoRA (Low-Rank Adaptation) | QLoRA (Quantized LoRA) | DoRA (Weight-Decomposed LoRA) |
|---|---|---|---|---|
| **Trainable Params** | $100\%$ of model weights | $<1\%$ via low-rank matrices $BA$ | $<1\%$ with quantized base model | Low-rank direction + magnitude decomposition |
| **VRAM Requirement** | Extreme (Weights + Gradients + Optimizer states) | Low (Freezes base, trains adapters) | Minimal (NF4 quantized base + FP16 adapters) | Similar to LoRA with slight compute overhead |
| **When to pick** | Massive domain shift with unlimited compute | Standard adaptation and task tuning | Training large models (70B+) on limited GPUs | When direction and magnitude adaptation are needed |
| **Latency / Cost** | Prohibitive GPU cluster cost | Zero inference latency overhead (post-merge) | Slight training throughput penalty | Minimal inference overhead after merge |
| **Failure mode** | Catastrophic forgetting / overfitting | Suboptimal rank selection ($r$ too small) | Dequantization overhead slows training | Hyperparameter sensitivity |
| **Canonical Link** | [LoRA, QLoRA & PEFT](../10-fine-tuning-and-adaptation/03-lora-qlora-and-peft-mechanics.md) | [LoRA, QLoRA & PEFT](../10-fine-tuning-and-adaptation/03-lora-qlora-and-peft-mechanics.md) | [LoRA, QLoRA & PEFT](../10-fine-tuning-and-adaptation/03-lora-qlora-and-peft-mechanics.md) | [LoRA, QLoRA & PEFT](../10-fine-tuning-and-adaptation/03-lora-qlora-and-peft-mechanics.md) |

---

## 8. Alignment Paradigms: SFT vs RLHF-PPO vs DPO vs GRPO

| Dimension | SFT (Supervised Fine-Tuning) | RLHF-PPO | DPO (Direct Preference Optimization) | GRPO (Group Relative Policy Opt) |
|---|---|---|---|---|
| **Data Required** | Instruction-response demonstration pairs | Preference pairs + separate Reward Model | Preference pairs (Chosen vs Rejected) | Verifiable outcome rewards or prompt groups |
| **Training Complexity** | Low (standard cross-entropy loss) | Extreme (Policy + Ref + Critic + Reward models) | Moderate (closed-form preference loss) | Low critic-free reinforcement learning |
| **When to pick** | Initial behavioral shaping and formatting | Complex reward shaping and alignment | Standard preference tuning on pairs | Reasoning models with verifiable answers |
| **Failure mode** | Memorization of superficial style / refusal drift | Instability, reward hacking, hyperparameter fragility | Chosen log-prob collapse / length bias | Requires verifiable reward functions |
| **Canonical Link** | [SFT & Instruction Tuning](../04-pretraining-alignment-and-reasoning/03-sft-and-instruction-tuning.md) | [Preference Tuning](../04-pretraining-alignment-and-reasoning/04-preference-tuning-rlhf-dpo-and-variants.md) | [Preference Tuning](../04-pretraining-alignment-and-reasoning/04-preference-tuning-rlhf-dpo-and-variants.md) | [Reasoning Models](../04-pretraining-alignment-and-reasoning/05-reasoning-models-and-test-time-compute.md) |

---

## 9. Serving Engines: vLLM vs SGLang vs TensorRT-LLM

| Dimension | vLLM (PagedAttention) | SGLang (RadixAttention) | TensorRT-LLM |
|---|---|---|---|
| **Memory Management** | PagedAttention (16-token blocks) | RadixAttention (Automatic prefix caching tree) | Cuda Graph optimization + custom kernels |
| **Batching Strategy** | Continuous Batching + Chunked Prefill | Radix-aware scheduling + continuous batching | Static/Dynamic batching compiled to TensorRT |
| **When to pick** | General-purpose high-throughput serving | Complex agent workflows with shared prompt prefixes | Maximum raw inference speed on NVIDIA GPUs |
| **Latency / Cost** | Excellent throughput and memory efficiency | Lowest TTFT for multi-turn chat / agent trees | Fastest tokens-per-second execution |
| **Failure mode** | Prefill latency spikes on huge prompt batches | Tree memory fragmentation under heavy churn | Harder compilation pipeline and deployment |
| **Canonical Link** | [Serving Engines](../11-inference-serving-and-ai-infra/02-serving-engines-paged-attention-and-batching.md) | [Serving Engines](../11-inference-serving-and-ai-infra/02-serving-engines-paged-attention-and-batching.md) | [Serving Engines](../11-inference-serving-and-ai-infra/02-serving-engines-paged-attention-and-batching.md) |

---

## 10. Quantization: GPTQ vs AWQ vs FP8 vs SmoothQuant

| Dimension | GPTQ (Post-Training) | AWQ (Activation-aware) | FP8 (Native Hardware) | SmoothQuant (W8A8) |
|---|---|---|---|---|
| **Precision** | W4A16 (4-bit weights, 16-bit activations) | W4A16 (Protects salient weight channels) | FP8 compute (Hopper/Blackwell native) | W8A8 (Int8 weights and activations) |
| **VRAM Savings** | $4\times$ weight compression | $4\times$ weight compression | $2\times$ memory reduction | $2\times$ memory reduction |
| **When to pick** | VRAM capacity limits for large models | Maintaining high accuracy at 4-bit quantization | Modern GPU inference (H100/L40S) | Ampere GPUs requiring int8 acceleration |
| **Latency / Cost** | Fast decode VRAM fit | Minimal accuracy drop at 4-bit | Maximum Tensor Core compute speedup | Accelerates memory-bound decode |
| **Failure mode** | Accuracy drop on outlier activations | Calibration dataset dependency | Requires Hopper+ architecture | Complex offline smoothing transformation |
| **Canonical Link** | [Quantization](../11-inference-serving-and-ai-infra/04-quantization-and-model-compression.md) | [Quantization](../11-inference-serving-and-ai-infra/04-quantization-and-model-compression.md) | [Quantization](../11-inference-serving-and-ai-infra/04-quantization-and-model-compression.md) | [Quantization](../11-inference-serving-and-ai-infra/04-quantization-and-model-compression.md) |

---

## 11. Orchestration: Workflow vs Single Agent vs Multi-Agent

| Dimension | Deterministic Workflow (DAG) | Single Agent (ReAct Loop) | Multi-Agent Architecture |
|---|---|---|---|
| **Autonomy** | Zero autonomy (fixed sequence) | Autonomous loop with tool selection | Distributed autonomous collaboration |
| **Reliability** | High (100% predictable path) | Moderate (prone to loops or early stopping) | Low (multi-agent error propagation $p^n$) |
| **When to pick** | Enforceable step-by-step processes | Exploratory tasks with dynamic tool use | Context isolation, parallel fan-out, role separation |
| **Latency / Cost** | Fast and cost-effective | High token usage and latency | Highest latency and runaway token expense |
| **Failure mode** | Inflexible when unexpected inputs arrive | Infinite tool call loops / prompt drift | Inter-agent miscommunication / cascading failure |
| **Canonical Link** | [Workflows vs Agents](../09-agents-and-agentic-systems/01-workflows-vs-agents-and-orchestration-patterns.md) | [Agent Reasoning Loops](../09-agents-and-agentic-systems/02-agent-reasoning-loops.md) | [Multi-Agent Architectures](../09-agents-and-agentic-systems/04-multi-agent-architectures.md) |

---

## 12. Protocol: Function Calling vs MCP vs A2A

| Dimension | Native Function Calling | Model Context Protocol (MCP) | Agent2Agent (A2A) |
|---|---|---|---|
| **Scope** | Model $\leftrightarrow$ Tool execution | Standardized client $\leftrightarrow$ server protocol | Agent $\leftrightarrow$ Agent delegation |
| **Standardization** | Provider-specific JSON schemas | Open JSON-RPC 2.0 standard | Agent Cards + Task state machines |
| **When to pick** | Simple built-in API calls | Reusable external tools, DBs, and resources | Cross-organization or autonomous agent teams |
| **Latency / Cost** | Low overhead | Minimal protocol overhead | High multi-turn negotiation overhead |
| **Failure mode** | Vendor lock-in on schema formats | Security vulnerabilities in transport / server | Coordination failure / infinite handoff loops |
| **Canonical Link** | [Function Calling](../08-tool-use-and-protocols/01-function-calling-and-execute-respond-loop.md) | [Model Context Protocol](../08-tool-use-and-protocols/03-model-context-protocol-mcp.md) | [A2A Protocols](../08-tool-use-and-protocols/05-a2a-and-agent-protocols.md) |
