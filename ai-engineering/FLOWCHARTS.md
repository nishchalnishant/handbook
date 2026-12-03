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

10+ practical Mermaid decision & debugging trees for architecture selection, pipeline triage, and production troubleshooting.

---

## 1. Prompt vs RAG vs Fine-Tuning Decision Tree

```mermaid
flowchart TD
    Start["New LLM Capability Need"] --> Q1{"Is prompt engineering & few-shot examples sufficient?"}
    Q1 -->|Yes| Prompt["Use Prompt Engineering & DSPy Optimization (Mod 05)"]
    Q1 -->|No| Q2{"Does task require proprietary/dynamic external knowledge?"}
    Q2 -->|Yes| RAG["Implement RAG System with Hybrid Search & Reranking (Mod 07)"]
    Q2 -->|No| Q3{"Does task require strict formatting, tone, style, or low latency on small models?"}
    Q3 -->|Yes| FT["Fine-Tune Model using LoRA / QLoRA / SFT (Mod 10)"]
    Q3 -->|No| Hybrid["Combine RAG + Fine-Tuned Model + Prompt Templates"]
```

---

## 2. BERT vs GPT vs T5 vs MoE vs Mamba Architecture Selection

```mermaid
flowchart TD
    Start["Model Architecture Selection"] --> Q1{"Primary Use Case?"}
    Q1 -->|Classification, Extraction, Embedding| BERT["BERT / Encoder Models (Mod 03)"]
    Q1 -->|Autoregressive Generation, Chat, Agents| Q2{"Context Length & Efficiency Needs?"}
    Q1 -->|Seq2Seq, Translation, Structured Extraction| T5["T5 / Encoder-Decoder Models (Mod 03)"]
    
    Q2 -->|Massive Scale & Sparse Compute| MoE["Mixture of Experts (MoE) e.g., Mixtral / Llama-3-MoE (Mod 03)"]
    Q2 -->|Infinite / Ultra-Long Context Linear Scaling| Mamba["State Space Models / Mamba / Hybrid (Mod 03)"]
    Q2 -->|Standard Dense Scaling & Ecosystem Maturity| GPT["Dense Decoder Transformers (Llama-3, Mistral) (Mod 03)"]
```

---

## 3. SFT vs DPO vs GRPO vs PPO Alignment Strategy

```mermaid
flowchart TD
    Start["Model Alignment & RL Strategy"] --> Q1{"Do you have instruction-response demonstration pairs?"}
    Q1 -->|Yes| SFT["Supervised Fine-Tuning (SFT) (Mod 04 / 10)"]
    Q1 -->|No| Q2{"Do you have pairwise preference data (chosen vs rejected)?"}
    Q2 -->|Yes| DPO["Direct Preference Optimization (DPO) / ORPO (Mod 04)"]
    Q2 -->|No| Q3{"Are you training a reasoning model with verifiable rewards (math, code)?"}
    Q3 -->|Yes| GRPO["Group Relative Policy Optimization (GRPO) (Mod 04)"]
    Q3 -->|No| PPO["Proximal Policy Optimization (PPO) with Critic Model (Mod 04)"]
    SftNext["After SFT"] --> Q2
```

---

## 4. RAG Retrieval Debugging Tree

```mermaid
flowchart TD
    Start["RAG Retrieval Failure (Low Relevant Context)"] --> Q1{"Are top chunks semantically relevant to query?"}
    Q1 -->|No| Q2{"Is user query vague or complex?"}
    Q2 -->|Yes| Trans["Implement Query Transformation / HyDE (Mod 07)"]
    Q2 -->|No| Embed["Upgrade Embedding Model or Tune Chunk Size/Overlap (Mod 06 / 07)"]
    
    Q1 -->|Yes| Q3{"Are relevant chunks present in top-k but ranked too low?"}
    Q3 -->|Yes| Rerank["Implement Cross-Encoder Reranker & Hybrid BM25 (Mod 07)"]
    Q3 -->|No| Chunk["Inspect Parser, PDF OCR, and Semantic Chunking Strategy (Mod 07)"]
```

---

## 5. Hallucination vs Retrieval Failure Triage

```mermaid
flowchart TD
    Start["LLM Produces Hallucination in RAG App"] --> Q1{"Was correct reference text present in prompt context?"}
    Q1 -->|No| RetFail["Retrieval Failure: Fix Vector Search, BM25, or Chunking (Mod 07)"]
    Q1 -->|Yes| GenFail{"Did model ignore context or misinterpret instructions?"}
    GenFail -->|Ignored Context| PromptFix["Strengthen System Prompt Grounding Instructions & Citations (Mod 05 / 07)"]
    GenFail -->|Misinterpreted/Complex| ModelUpgrade["Upgrade Model Capacity or Add Chain-of-Thought / Self-RAG (Mod 04 / 07)"]
```

---

## 6. Workflow vs Single Agent vs Multi-Agent Architecture

```mermaid
flowchart TD
    Start["Agentic System Design"] --> Q1{"Is execution flow static and deterministic (DAG)?"}
    Q1 -->|Yes| Workflow["Use Prompt Chaining / Orchestration Workflows (LangGraph DAG) (Mod 09)"]
    Q1 -->|No| Q2{"Does task require dynamic tool selection and reflection loops?"}
    Q2 -->|Yes| SingleAgent["Use Single ReAct Agent with Memory & Guardrails (Mod 09)"]
    Q2 -->|No| Q3{"Does task require specialized roles, debate, or parallel sub-agents?"}
    Q3 -->|Yes| MultiAgent["Use Multi-Agent Network / Hierarchical Swarm (Mod 09)"]
    Q3 -->|No| SimpleApp["Standard LLM Call with Tool Calling (Mod 08)"]
```

---

## 7. Serving Bottleneck Triage: Compute vs Memory vs Network

```mermaid
flowchart TD
    Start["LLM Serving Latency Bottleneck"] --> Q1{"Measure TTFT vs TPOT / ITL"}
    Q1 -->|"High TTFT (Time to First Token)"| Q2{"Is Prefill Phase congested?"}
    Q2 -->|Yes| Prefill["Batching queue too large / GPU Compute bound: Add Tensor Parallelism or Chunked Prefill (Mod 11)"]
    Q2 -->|No| Cache["Enable Prefix Caching & RadixAttention (Mod 11 / 12)"]
    
    Q1 -->|"High TPOT (Inter-Token Latency)"| Q3{"Is Generation Phase slow?"}
    Q3 -->|Yes| GenBottleneck["Memory Bandwidth Bound: Apply KV Cache Quantization FP8/INT8 or Speculative Decoding (Mod 11)"]
```

---

## 8. Quantization & Compression Selection Tree

```mermaid
flowchart TD
    Start["Model Quantization & Compression"] --> Q1{"What is the deployment priority?"}
    Q1 -->|"Zero Accuracy Loss & Easy Integration"| Q2["Post-Training Quantization PTQ FP8 / INT4 AWQ or GPTQ (Mod 11)"]
    Q1 -->|"Extreme Low VRAM & Edge Deployment"| Q3["GGUF 4-bit / 3-bit CPU+GPU Offloading (Mod 11)"]
    Q1 -->|"Architecture Customization & Target Domain"| Q4["Knowledge Distillation + LoRA Merging (Mod 10)"]
```

---

## 9. Evaluation & Regression Triage

```mermaid
flowchart TD
    Start["Evaluation Score Drop / Regression Detected"] --> Q1{"Is change due to Prompt, Model Version, or Data/Index update?"}
    Q1 -->|"Prompt Change"| PromptEval["Run DSPy / Prompt Regression Suite against Golden Dataset (Mod 05 / 13)"]
    Q1 -->|"Model Version Change"| ModelEval["Run Calibrated LLM-as-a-Judge & Paired Bootstrap Eval (Mod 13)"]
    Q1 -->|"Data/Index Update"| RagEval["Run RAGAS Triad - Context Precision, Recall, Faithfulness (Mod 07 / 13)"]
```

---

## 10. Multi-Tenant & Cost Optimization Tree

```mermaid
flowchart TD
    Start["High LLM API Costs / Multi-Tenant Scaling"] --> Q1{"Are queries repetitive or similar?"}
    Q1 -->|Yes| Cache["Implement Semantic Caching with ACL Keys (Mod 12)"]
    Q1 -->|No| Q2{"Can simple queries be routed to smaller/cheaper models?"}
    Q2 -->|Yes| Router["Implement LLM Router / Cascade Gateway (Mod 12 / 16)"]
    Q2 -->|No| Optimize["Apply vLLM Continuous Batching, PagedAttention, and Rate Limiting (Mod 11 / 12)"]
```
