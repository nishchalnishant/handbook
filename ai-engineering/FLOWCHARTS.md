---
module: "AI Engineering"
topic: "Flowcharts"
subtopic: "Decision Trees and Debugging Guides"
prerequisites: []
difficulty: intermediate
tags: ["flowcharts", "decision-trees", "debugging", "ai-engineering"]
status: unread
---

# AI Engineering Flowcharts: Decision & Debugging Trees

12 practical Mermaid decision & debugging trees aligned to Modules `00`–`18` for architecture selection, training triage, serving bottlenecks, and production debugging.

---

## 1. Prompt vs RAG vs Fine-Tuning Decision Tree

```mermaid
flowchart TD
    Start["New LLM Capability Need"] --> Q1{"Is prompt engineering & few-shot examples sufficient?"}
    Q1 -->|Yes| Prompt["Use Prompt Engineering & DSPy Optimization (Mod 03)"]
    Q1 -->|No| Q2{"Does task require proprietary/dynamic external knowledge?"}
    Q2 -->|Yes| RAG["Implement RAG System with Hybrid Search & Reranking (Mod 05)"]
    Q2 -->|No| Q3{"Does task require strict formatting, tone, style, or low latency on small models?"}
    Q3 -->|Yes| FT["Fine-Tune Model using LoRA / QLoRA / SFT (Mod 11)"]
    Q3 -->|No| Hybrid["Combine RAG + Fine-Tuned Model + Prompt Templates"]
```

---

## 2. BERT vs GPT vs T5 vs MoE vs Mamba Architecture Selection

```mermaid
flowchart TD
    Start["Model Architecture Selection"] --> Q1{"Primary Use Case?"}
    Q1 -->|Classification, Extraction, Embedding| BERT["BERT / Encoder Models (Mod 09)"]
    Q1 -->|Autoregressive Generation, Chat, Agents| Q2{"Context Length & Efficiency Needs?"}
    Q1 -->|Seq2Seq, Translation, Structured Extraction| T5["T5 / Encoder-Decoder Models (Mod 09)"]

    Q2 -->|Massive Scale & Sparse Compute| MoE["Mixture of Experts (MoE) e.g., DeepSeek / Mixtral (Mod 09)"]
    Q2 -->|Ultra-Long Context Linear Scaling| Mamba["State Space Models / Mamba / Hybrid (Mod 09)"]
    Q2 -->|Standard Dense Scaling & Ecosystem Maturity| GPT["Dense Decoder Transformers (Llama-3, Qwen) (Mod 09)"]
```

---

## 3. SFT vs DPO vs KTO/ORPO vs GRPO Alignment Strategy

```mermaid
flowchart TD
    Start["Model Alignment & RL Strategy"] --> Q1{"Do you have instruction-response demonstration pairs?"}
    Q1 -->|Yes| SFT["Supervised Fine-Tuning (SFT, assistant_only_loss) (Mod 10)"]
    Q1 -->|No| Q2{"Are you optimizing reasoning with exact verifiable checks?"}
    Q2 -->|Yes| GRPO["Group Relative Policy Optimization (GRPO / RLVR) (Mod 10)"]
    Q2 -->|No| Q3{"What feedback format exists?"}
    Q3 -->|"Chosen vs Rejected Pairs + Separate Budget"| DPO["DPO (or Online PPO/RLHF) (Mod 10 / 11)"]
    Q3 -->|"Unpaired Binary Thumbs Up/Down Logs"| KTO["KTO (Prospect Theory) (Mod 11)"]
    Q3 -->|"Tight VRAM Single-Stage SFT + Preference"| ORPO["ORPO (Reference-Free Odds Ratio) (Mod 11)"]
```

---

## 4. RAG Retrieval Debugging Tree

```mermaid
flowchart TD
    Start["RAG Retrieval Failure (Low Relevant Context)"] --> Q1{"Are top chunks semantically relevant to query?"}
    Q1 -->|No| Q2{"Is user query vague or multi-hop?"}
    Q2 -->|Yes| Trans["Implement Query Transformation / HyDE / GraphRAG (Mod 05)"]
    Q2 -->|No| Embed["Upgrade Embedding Model or Tune Chunk Size/Breadcrumb (Mod 04 / 05)"]

    Q1 -->|Yes| Q3{"Are relevant chunks present in top-k but ranked too low?"}
    Q3 -->|Yes| Rerank["Implement Hybrid BM25 + Dense (RRF) & Cross-Encoder Reranker + U-Order (Mod 05)"]
    Q3 -->|No| Chunk["Inspect Parser, PDF OCR, Table Splits & ACL Pre-Filters (Mod 05)"]
```

---

## 5. Hallucination vs Retrieval Failure Triage

```mermaid
flowchart TD
    Start["LLM Produces Hallucination in RAG App"] --> Q1{"Was correct reference text present in prompt context?"}
    Q1 -->|No| RetFail["Retrieval Failure: Fix Vector Search, BM25, or Chunking (Mod 05)"]
    Q1 -->|Yes| GenFail{"Did model ignore context or misinterpret instructions?"}
    GenFail -->|Ignored Context| PromptFix["Strengthen System Prompt Grounding, U-Ordering & Citations (Mod 03 / 05)"]
    GenFail -->|Misinterpreted/Complex| ModelUpgrade["Add Corrective RAG / Self-RAG Gate or Upgrade Model Tier (Mod 05 / 15)"]
```

---

## 6. Workflow vs Single Agent vs Multi-Agent Orchestration

```mermaid
flowchart TD
    Start["Task Automation & Tool Use"] --> Q1{"Are the workflow steps deterministic and predictable?"}
    Q1 -->|Yes| Workflow["Use Fixed DAG / Prompt Chaining / Routing Workflows (Mod 07)"]
    Q1 -->|No| Q2{"Does dynamic execution require multi-step adaptation?"}
    Q2 -->|Yes| Q3{"Does task require isolated context or parallel sub-agents?"}
    Q3 -->|Yes| MultiAgent["Use Multi-Agent Orchestrator with Temporal / Postgres Checkpoints (Mod 07)"]
    Q3 -->|No| SimpleAgent["Bounded Single ReAct Agent with LoopGuard & MCP Tools (Mod 06 / 07)"]
    Q2 -->|No| CodeMode["Structured Function Calling or Sandboxed Code Mode (Mod 06)"]
```

---

## 7. Serving Bottleneck Triage: Compute vs Memory vs Network

```mermaid
flowchart TD
    Start["LLM Serving Latency Bottleneck"] --> Q1{"Decompose queue_ms vs TTFT vs TPOT / ITL"}
    Q1 -->|"High TTFT (Time to First Token)"| Q2{"Is Prefill Phase congested?"}
    Q2 -->|Yes| Prefill["Chunked Prefill, Tensor Parallelism, or P/D Disaggregation (Mod 12)"]
    Q2 -->|No| Cache["Enable Prefix-Cache Affinity Routing & RadixAttention (Mod 12 / 13)"]

    Q1 -->|"High TPOT (Inter-Token Latency)"| Q3{"Batch small or long-context KV starved?"}
    Q3 -->|"Small Batch / Kernel Launch Bound"| CUDA["Capture CUDA Graphs + Speculative Decoding (Mod 12)"]
    Q3 -->|"HBM Bandwidth Bound"| GenBottleneck["Apply FP8 / AWQ INT4 Weights, GQA/MLA & FP8 KV Cache (Mod 12)"]
```

---

## 8. Quantization & Compression Selection Tree

```mermaid
flowchart TD
    Start["Model Quantization & Compression"] --> Q1{"What is the deployment priority?"}
    Q1 -->|"Minimal Accuracy Loss on H100/Ada"| Q2["Native FP8 Tensor Core PTQ or W4A16 AWQ (Mod 12)"]
    Q1 -->|"Extreme Low VRAM & Single-GPU / Edge"| Q3["W4A16 GPTQ or GGUF 4-bit / 3-bit Offloading (Mod 12)"]
    Q1 -->|"Shrink Parameter Count & Serving TCO"| Q4["Logit/Trace Distillation + TIES/DARE Model Merging (Mod 11)"]
```

---

## 9. Evaluation & Regression Triage

```mermaid
flowchart TD
    Start["Evaluation Score Drop / Regression Detected"] --> Q1{"Did Offline CI, Calibrated Judge, or Online A/B Fire?"}
    Q1 -->|"Prompt / Schema Regression"| PromptEval["Run Deterministic Pydantic + DSPy Golden Suite (Mod 03 / 14)"]
    Q1 -->|"Noisy Judge Drift"| ModelEval["Apply Rogan-Gladen TPR/TNR + CI & Paired Bootstrap (Mod 14)"]
    Q1 -->|"Online Split Anomaly"| OnlineEval["Check Sample Ratio Mismatch (SRM) or Switch to Interleaving (Mod 14)"]
    Q1 -->|"Data/Index Update"| RagEval["Run RAGAS Quartet (Precision, Recall, Faithfulness, Relevancy) (Mod 05 / 14)"]
```

---

## 10. Multi-Tenant & Cost Optimization Tree

```mermaid
flowchart TD
    Start["High LLM API Spend / Multi-Tenant Scaling"] --> Q1{"Are canonical intents repeated identically?"}
    Q1 -->|Yes| Cache["Add Semantic Cache (ACL-keyed) + Static-First Prefix Caching (Mod 13)"]
    Q1 -->|No| Q2{"Can 60-80% of traffic resolve on a small model?"}
    Q2 -->|Yes| Router["Deploy Cascade Router + Strict max_tokens Budget (Mod 13)"]
    Q2 -->|No| Optimize["Self-Host vLLM PagedAttention + Multi-LoRA + RPM/TPM Gateway (Mod 12 / 13)"]
```

---

## 11. Model Performance Failure Triage (`Mod 01 / 10`)

```mermaid
flowchart TD
    Start["Measured LLM Quality or Behavior Gap"] --> Q1{"Is domain knowledge missing or is behavior wrong?"}
    Q1 -->|"Facts missing from weights"| Data["Use ACL RAG (Mod 05) or Mid-Train Data Cure (Mod 10)"]
    Q1 -->|"Format/style/refusal mismatch"| Post["Run SFT (masked) + DPO/KTO/Online RLHF (Mod 10 / 11)"]
    Q1 -->|"Fails multi-step math/code reasoning"| Verifier{"Exact program grader available?"}
    Verifier -->|Yes| RLVR["Train GRPO / RLVR or Best-of-N Verifier (Mod 10)"]
    Verifier -->|No| Judge["Build Stratified Axial Rubric (avoid gaming proxy) (Mod 14)"]
```

---

## 12. Real-Time Voice & Multimodal Pipeline Selection (`Mod 16 / 17`)

```mermaid
flowchart TD
    Start["Voice or Multimodal System Design"] --> Q1{"Regulated tools, PII/PHI audit, or custom proper nouns required?"}
    Q1 -->|Yes| Cascaded["Cascaded WebRTC SFU -> VAD/Semantic EOU -> Streaming ASR -> LLM -> Clause TTS (<800ms p50) (Mod 16)"]
    Q1 -->|No| NativeS2S["Native Speech-to-Speech Realtime API (~300-500ms onset) (Mod 16)"]
    Start --> Q2{"Structured Docs/PDFs?"}
    Q2 -->|"Complex Tables/Layout Scans"| ColPali["Visual Page Retrieval (ColPali) + VLM Schema + Human Escalation Consensus (Mod 16 / 17)"]
    Q2 -->|"Dense Text Contracts"| TextRAG["Layout-Aware Parser + Hybrid BM25/Dense RRF (Mod 05)"]
```
