---
module: "09 — Model Architectures & Families"
topic: "Choosing the Right Architecture"
subtopic: "Decision Framework Across Classical ML, Encoders, Decoders, MoE, SSM/Hybrid, and Reasoning Models"
prerequisites: ["09-model-architectures-and-families/01-bert-vs-gpt-vs-t5-architectures.md", "09-model-architectures-and-families/03-mixture-of-experts.md", "09-model-architectures-and-families/04-ssm-mamba-and-hybrid-architectures.md"]
difficulty: "intermediate"
tags: ["architecture-selection", "tradeoffs", "classical-ml", "encoders", "moe", "reasoning-models", "cost-latency"]
status: "unread"
---
# Choosing the Right Architecture

```mermaid
flowchart TD
    START["New AI System Requirement"] --> GEN{"Does task require open-ended<br/>text / code generation?"}

    GEN -->|"No (Classify, Search, NER, Guardrail)"| DATA{"Strict <2ms CPU latency<br/>or exact SKU/keyword features?"}
    DATA -->|"Yes"| CLASSICAL["Classical ML / BM25 / TF-IDF + Linear<br/>(<1ms CPU, interpretable, cheap)"]
    DATA -->|"No"| ENC_TYPE{"Need corpus search or<br/>deep pair scoring?"}
    ENC_TYPE -->|"Corpus Retrieval / Fast Classify"| BI["Encoder-Only Bi-Encoder / Classifier<br/>(ModernBERT, BGE, DeBERTa: <10ms GPU)"]
    ENC_TYPE -->|"Top-K Precision Rerank"| CROSS["Encoder Cross-Encoder<br/>(Full cross-attn on Top-20..100)"]

    GEN -->|"Yes"| SEQ{"Fixed source->target<br/>(ASR / narrow MT)?"}
    SEQ -->|"Yes (Speech / narrow Seq2Seq)"| ENCDEC["Encoder-Decoder<br/>(Whisper, T5 / Distilled Seq2Seq)"]
    SEQ -->|"No (General LLM / Agents)"| HARD{"Verifiable multi-step logic<br/>(Math, complex code, planning)?"}
    HARD -->|"Yes (Accuracy > TTFT)"| REASON["Reasoning Model<br/>(o-series, R1, Extended Thinking)"]
    HARD -->|"No (Chat, RAG, Extraction)"| SCALE{"Deployment Profile?"}
    SCALE -->|"Edge / Low-QPS Single GPU"| DENSE["Dense Decoder<br/>(Llama 8B, Qwen 14B-32B)"]
    SCALE -->|"High-QPS Cloud API"| MOE["MoE Decoder<br/>(DeepSeek-V3, Llama 4, Qwen3-MoE)"]
    SCALE -->|"256K+ Streaming / Tight KV RAM"| HYBRID["SSM / Hybrid Model<br/>(Jamba, Hybrid Mamba-Attn)"]
```

## 1. The Problem & Intuition

The fastest way to burn compute budget and blow latency SLAs is defaulting to a frontier reasoning LLM for every problem. Using a 671B thinking model to route support tickets or perform semantic deduplication is like commuting to the grocery store in a rocket: orders of magnitude slower, $100\times$ more expensive, and harder to constrain deterministically.

Architecture selection is a **constrained multi-objective optimization** across six axes:
1. **Task Structure:** Discriminative (classify/score/retrieve) vs. Generative (synthesize/reason/code) vs. Cross-modal transformation (audio $\to$ text).
2. **Latency Budget:** Time-to-First-Token (TTFT) and Inter-Token Latency (ITL) vs. single-pass classification SLA ($<5\text{–}20\text{ ms}$).
3. **Cost & Serving Profile:** Low-QPS edge/single-GPU (weight-VRAM constrained) vs. high-QPS multi-tenant cloud API (batch-amortized FLOPs).
4. **Context & Recall Demands:** Short structured inputs ($<4\text{K}$) vs. 256K+ continuous streams vs. exact multi-needle lookup.
5. **Labeled Data & Control:** Zero-shot rapid prototyping vs. $100\text{K}$ labeled examples for fine-tuning/distillation.
6. **Verifiability & Risk:** Can a user tolerate a 5-second thinking pause to get $95\%$ pass@1 on complex code, or must a guardrail respond in $8\text{ ms}$?

---

## 2. First-Principles Mechanics & Math

### Latency & Cost Scaling Across Archetypes
Understanding why different architectures differ by $10\text{–}1000\times$ in cost comes directly from the forward-pass equations:

1. **Single-Pass Classifier / Bi-Encoder ($N_{\text{enc}} \approx 100\text{M}\text{–}400\text{M}$):**
   Runs **once** across $S_{\text{in}}$ tokens with **zero** autoregressive decode steps:
   $$\text{FLOPs}_{\text{encoder}} \approx 2 N_{\text{enc}} S_{\text{in}} \quad (+ \text{small } O(S_{\text{in}}^2))$$
   Zero KV-cache growth across steps, saturates Tensor Cores in one parallel pass.

2. **Standard Autoregressive Decoder ($N_{\text{active}}$ active params, $N_{\text{total}}$ resident params):**
   - **Prefill (compute-bound):** $\approx 2 N_{\text{active}} S_{\text{in}}$ FLOPs $\to$ sets **TTFT**.
   - **Decode (memory-bandwidth bound):** Generates $S_{\text{out}}$ tokens sequentially, loading active weights ($\text{Bytes}_{\text{active}}$) + batch KV cache ($\text{Bytes}_{\text{KV}}$) from HBM *per output token*:
     $$\text{ITL} \ge \frac{\text{Bytes}_{\text{active}} + B \cdot \text{Bytes}_{\text{KV/req}}}{\text{HBM Bandwidth}}$$
   - **Dense vs. MoE implication:** At $B = 1$, an MoE still reads $N_{\text{active}}$ per token while occupying $N_{\text{total}}$ VRAM across multiple GPUs (adding All-to-All latency!). At $B = 128$, MoE amortizes weight loads and matches dense-$N_{\text{active}}$ throughput with $N_{\text{total}}$ intelligence!

3. **Reasoning / Test-Time Compute Multiplier:**
   Reasoning models (`o3`, `DeepSeek-R1`, `Claude Extended Thinking`) generate $S_{\text{think}}$ hidden chain-of-thought tokens before emitting $S_{\text{vis}}$ visible tokens:
   $$\text{Total Decode Latency \& Output Cost} \propto (S_{\text{think}} + S_{\text{vis}})$$
   If $S_{\text{think}} = 2{,}500$ and $S_{\text{vis}} = 150$, effective output token cost and completion latency jump by **$\sim 17\times$** over non-thinking generation!

### The 7 Architecture Archetypes & When Each Wins

| Archetype | Representative Models | Ideal Workload | Avoid When... |
| :--- | :--- | :--- | :--- |
| **1. Classical ML / BM25** | TF-IDF + LogReg / XGBoost, BM25 | Exact ID/SKU search, tabular+text hybrid, $>10\text{K}$ labels, $<2\text{ ms}$ CPU SLA | Synonyms, sarcasm, unseen zero-shot labels, open-ended text |
| **2. Encoder-Only** | ModernBERT, DeBERTa-v3, BGE, E5 | Bi-encoder search, Cross-encoder rerank, NER, PII/toxicity guardrails, routing | Generating prose/code, multi-step synthesis |
| **3. Encoder-Decoder** | Whisper, T5, BART, mBART | Speech-to-text, narrow high-volume translation, constrained seq2seq distillation | Multi-turn chat, dynamic system/context KV prefix caching |
| **4. Dense Decoder** | Llama 3 8B/70B, Qwen Dense, Gemma 2/3 | Edge/local GPUs, LoRA single-tenant serving, speculative decoding targets, $<30\text{B}$ sweet spot | Frontier breadth without huge FLOPs, $256\text{K}+$ high-batch KV limits |
| **5. MoE Decoder** | DeepSeek-V3, Mixtral, Llama 4, Qwen3-MoE | High-concurrency cloud APIs needing frontier intelligence at low per-token FLOPs | Single-user local laptops / tiny VRAM / batch=1 latency focus |
| **6. SSM / Hybrid** | Mamba-2, Jamba, Nemotron-H | Ultra-long continuous telemetry/genomics/docs ($256\text{K}\text{–}1\text{M}$) under tight KV RAM | Pure SSMs fail exact verbatim lookup; immature serving ecosystems |
| **7. Reasoning Models** | o1/o3, DeepSeek-R1, Claude 3.7+ Thinking, Qwen3 | Math, hard debugging, multi-file refactors, planning, verifiable synthesis | Real-time voice, simple classification, sub-500ms UI autocomplete |

---

## 3. Worked Numerical Example

### Hardware Footprint & Memory-Bandwidth Comparison at $S = 32{,}768$ Tokens

Suppose an engineering team is sizing four model families for an enterprise document assistant ($32{,}768$-token inputs, BF16 $= 2\text{ B/param}$, H100 $80\text{ GB}$ HBM at $3.35\text{ TB/s}$). Instead of comparing API prices (covered in [00-02](../00-overview/02-the-ai-landscape-and-model-selection.md)), compare the **physical architecture constraints**—resident weight memory, context state per request, and active FLOPs per generated token:

1. **Encoder-Only Classifier / Reranker (`150M` ModernBERT, $S = 512$ chunks):**
   - Weight footprint: $0.15\text{ B} \times 2 = \mathbf{0.30\text{ GB}}$; KV cache $= \mathbf{0\text{ B}}$ (single parallel pass, no autoregressive loop).
   - Forward compute per 512-token pass: $\approx 2 \times 1.5\times 10^8 \times 512 = \mathbf{153.6\text{ GFLOPs}}$ ($< 5\text{ ms}$ batched on a single GPU).
2. **Dense Decoder (`32B` GQA, $L = 64, n_{\text{kv}} = 8, d_h = 128$):**
   - Weight footprint: $32\text{ B} \times 2 = \mathbf{64.0\text{ GB}}$ (fits on 1$\times$ 80 GB H100, leaving $\sim 14.9\text{ GiB}$ free).
   - KV cache per $32{,}768$-token request: $2 \times 64 \times 8 \times 128 \times 32{,}768 \times 2 = \mathbf{8.00\text{ GiB/req}}$ $\implies$ **max concurrent batch $= 1$** on a single 80 GB GPU!
   - Active FLOPs/token: $2 \times 32\text{ B} = \mathbf{64.0\text{ GFLOPs}}$.
3. **MoE Decoder (`8×7B`: `46.7B` total / `12.9B` active, $L = 32, n_{\text{kv}} = 8, d_h = 128$):**
   - Weight footprint: $46.7\text{ B} \times 2 = \mathbf{93.4\text{ GB}}$ (cannot fit on 1$\times$ 80 GB H100 in BF16—needs 2 GPUs + All-to-All communication!).
   - KV cache per $32{,}768$-token request: $2 \times 32 \times 8 \times 128 \times 32{,}768 \times 2 = \mathbf{4.00\text{ GiB/req}}$.
   - Active FLOPs/token: $2 \times 12.9\text{ B} = \mathbf{25.8\text{ GFLOPs}}$ (**$2.48\times$ fewer active FLOPs** than Dense `32B`, paying off *only* at high batch $B \ge 32$ across multi-GPU nodes).
4. **7:1 Hybrid SSM–Attention (`L = 32`: 4 GQA Attn + 28 Mamba layers, $d_{\text{inner}} = 8192, d_{\text{state}} = 16$):**
   - Attention KV cache ($4$ layers at $32{,}768$): $4 \times (2 \times 8 \times 128 \times 2) \times 32{,}768 = \mathbf{512\text{ MiB}}$ ($0.500\text{ GiB}$).
   - Mamba FP32 recurrent state (constant in $S$): $28 \times 8192 \times 16 \times 4\text{ B} = \mathbf{14.0\text{ MiB}}$ ($0.014\text{ GiB}$).
   - Total context state per $32\text{K}$ request: **$\mathbf{0.514\text{ GiB/req}}$** (**$7.79\times$ smaller** than pure 32-layer GQA's $4.00\text{ GiB}$, and **$15.6\times$ smaller** than the 64-layer Dense `32B` model)—unlocking massive concurrent batches at long context while retaining exact attention lookup in the 4 global layers!

---

## 4. Minimal Code Pattern

```python
from __future__ import annotations
from dataclasses import dataclass
from typing import Literal

ArchChoice = Literal[
    "classical_ml_bm25",
    "encoder_only",
    "encoder_decoder",
    "dense_decoder",
    "moe_decoder",
    "ssm_hybrid",
    "reasoning_model",
]


@dataclass
class WorkloadSpec:
    generative: bool
    modality_transform: bool = False  # e.g., audio->text or strict seq2seq
    max_latency_ms: int = 500
    context_tokens: int = 4096
    high_qps_cloud: bool = True
    requires_verifiable_reasoning: bool = False
    exact_keyword_or_cpu_only: bool = False


def recommend_architecture(spec: WorkloadSpec) -> tuple[ArchChoice, str]:
    """First-principles decision router encoding cost, memory, and task structure."""
    if not spec.generative:
        if spec.exact_keyword_or_cpu_only or spec.max_latency_ms <= 3:
            return "classical_ml_bm25", "Sub-3ms CPU SLA or exact identifier/lexical matching."
        return "encoder_only", "Bidirectional single-pass classification, retrieval, or reranking."

    if spec.modality_transform:
        return "encoder_decoder", "Dedicated bidirectional source encoding + causal decoding (e.g., Whisper/T5)."

    if spec.requires_verifiable_reasoning and spec.max_latency_ms >= 3000:
        return "reasoning_model", "Test-time compute RL reasoning justifies higher latency/token cost."

    if spec.context_tokens >= 256_000 and not spec.requires_verifiable_reasoning:
        return "ssm_hybrid", "256K+ long-stream KV cache compression via Mamba+Attention hybrid."

    if spec.high_qps_cloud:
        return "moe_decoder", "High batch concurrency amortizes total VRAM for lower active FLOPs/token."

    return "dense_decoder", "Low-QPS or single-GPU/edge deployment avoids MoE weight RAM & All-to-All."


if __name__ == "__main__":
    cases = [
        WorkloadSpec(generative=False, max_latency_ms=15),
        WorkloadSpec(generative=True, high_qps_cloud=False, context_tokens=8192),
        WorkloadSpec(generative=True, high_qps_cloud=True, requires_verifiable_reasoning=True, max_latency_ms=8000),
    ]
    for c in cases:
        print(recommend_architecture(c))
```

---

## 5. Failure Modes, Tradeoffs & Production Reality

### Common Architectural Anti-Patterns
1. **Prompt-engineering a 70B+ Decoder when 5,000 labeled rows exist for a 150M Encoder:** Fine-tuning `ModernBERT` or `DeBERTa-v3` on 5K examples routinely *beats* zero-shot GPT-4/Claude on narrow domain classification/NER at **1/50th the latency and 1/500th the cost**!
2. **Deploying MoE on single-GPU or low-QPS workloads:** Without large continuous batches to reuse loaded expert weights, a 47B–400B MoE suffers giant VRAM overhead and slow HBM reads compared to a quantized 8B–32B dense model.
3. **Enabling Extended Thinking on real-time voice or UI autocomplete:** Voice agents require `<300–500 ms` time-to-first-audio; spending 4 seconds emitting hidden reasoning tokens breaks conversational turn-taking completely.
4. **Assuming 1M-context removes RAG / Hybrid Search:** Even with Hybrid/Long-context models, stuffing 500K unranked tokens incurs Lost-in-the-Middle degradation, input billing explosion, and latency spikes compared to BM25 + Bi-Encoder + Cross-Encoder retrieval of the best 8K tokens.
5. **Underestimating Fine-Tuning & Distillation Pipelines:** Many teams prototype with a Reasoning frontier model (teacher), generate synthetic Chain-of-Thought + clean outputs, and distill into a fast **Dense 8B or Encoder** student for production!

---

## 6. Interview Angles

### Q1 (Easy): You need to classify 50M support messages per day into 25 categories with $<20\text{ ms}$ p99 latency. Would you pick TF-IDF + Logistic Regression, an Encoder-only model, or a Decoder-only LLM?
**Answer:** Reject the Decoder-only LLM immediately: autoregressive prefill + decode latency and token costs are orders of magnitude too slow and expensive for 25-way classification. Start with **TF-IDF + Logistic Regression** as a sub-2ms CPU baseline; if error analysis shows semantic ambiguity, negation, or phrasing variation degrades accuracy, deploy a **fine-tuned Encoder-only classifier** (`ModernBERT` / `DeBERTa-v3` at ~150M params, INT8/ONNX or TensorRT on small GPUs), which delivers full bidirectional contextual understanding in a single forward pass at $5\text{–}15\text{ ms}$ latency for a tiny fraction of LLM cost.

**Cross-questions to expect:**
- *What if you have zero labeled training data on day 1?* -> Use a fast Decoder LLM (or zero-shot NLI encoder) offline to label an initial 5K–10K synthetic dataset, verify a stratified human eval slice, and train/distill into the fast Encoder classifier for production!
- *When would you keep TF-IDF + LogReg even if the Encoder is 2% more accurate?* -> If CPU-only deployment is mandatory, interpretability of exact feature weights is legally audited, or keyword/SKU signals dominate the 25 classes.

**Trap:** Jumping straight to "fine-tune Llama 8B with LoRA" for fixed-label classification. Even a LoRA-tuned 8B model is ~$50\times$ heavier and slower per classification than a $150\text{M}$ bidirectional encoder!

### Q2 (Medium): You are designing two serving deployments: (A) a local workstation / single-GPU coding autocomplete tool, and (B) a 10,000 QPS multi-tenant cloud chat API. Between a Dense 70B model and an MoE (17B active / 400B total), which goes where?
**Answer:** Put the **MoE (17B active / 400B total)** in Deployment B (10,000 QPS cloud API) and a **Dense model** (likely a quantized 8B–32B dense model, or 70B on dual GPUs—never the 400B MoE!) in Deployment A. In Deployment B, 10,000 QPS fills large continuous batches across multi-GPU expert parallelism, amortizing the 400B weight footprint while paying only 17B active FLOPs per token—giving frontier quality at ~4$\times$ better cost/throughput than Dense 70B. In Deployment A (single user, batch=1), you cannot load 400B weights into a single workstation GPU, and even if offloaded to RAM, batch=1 destroys MoE expert amortization—while a quantized Dense model fits cleanly in VRAM and maximizes single-stream memory-bandwidth throughput (plus pairs effortlessly with speculative decoding!).

**Cross-questions to expect:**
- *What if Deployment B suddenly drops to 2 QPS overnight?* -> Minimum GPU count stays pinned by the 400B total weight footprint (~4–8× H100/H200 GPUs even at idle!)—showing why MoE's fixed floor cost exceeds a small dense model under low utilization.
- *Why are dense small models (`0.5B–3B`) also paired with big models inside speculative decoding?* -> Because low-latency draft verification needs minimal memory reads at batch=1, favoring compact dense architectures.

**Trap:** Saying MoE belongs on edge/single-GPU devices because "it only activates 17B parameters." Active parameters set FLOPs, **total parameters set minimum VRAM**!

### Q3 (Hard): Design the complete model architecture stack for an enterprise codebase assistant that searches 10M lines of code, answers architectural questions, edits multi-file PRs, and enforces secret/PII guardrails under strict cost and latency SLAs.
**Answer:** Use a **multi-architecture pipeline**, assigning each subtask to its optimal model family:
1. **Input/Output Guardrails (Secret/PII/Injection):** Regex/entropy scanners + a fast **Encoder-only token classifier** ($<10\text{ ms}$) before and after LLM calls.
2. **Code Retrieval (10M lines):** Pair **BM25/lexical AST search** (exact symbol/function/variable names like `get_user_by_uuid_v2`, where dense vectors blur identifier variants) with a **Code Bi-Encoder** (chunked by AST function/class boundaries using the encoder's exact tokenizer), fused via RRF and narrowed to top-10 by a lightweight **Cross-Encoder Reranker**.
3. **Interactive Q&A & Inline Autocomplete:** Route simple/low-latency queries via a fast classifier to a **Dense or MoE standard non-thinking Decoder** ($<400\text{ ms}$ TTFT, cached repository prefix KV).
4. **Multi-File PR Generation & Hard Bug Fixing:** Escalate complex multi-step edits (verified by running unit tests/linters in a sandbox!) to a **Reasoning Model** (`Claude Extended Thinking` / `DeepSeek-R1` / `o3`), paying higher latency and thinking tokens *only* where verifiable test feedback yields huge pass@1 gains!

**Cross-questions to expect:**
- *Why not skip retrieval and put the entire 10M-line repo into a 1M-10M token Hybrid/Long-context model?* -> 10M lines is $\sim 100\text{M}$ tokens (exceeds even 10M context!), and even for a 500K-token repo, raw full-context stuffing suffers Lost-in-the-Middle recall drops and blows up input cost and TTFT on every single turn (unless prefix-cached heavily for a static small repo).
- *What if your retrieval stage misses an indirect caller across 4 files?* -> Add **agentic tool calls** (`ripgrep`, LSP `find_references`) executed by the fast/reasoning decoder rather than trusting single-shot vector similarity alone!

**Trap:** Treating architecture choice as picking "one model for the whole product." Production AI systems compose **BM25 + Encoders + Standard Decoders + Reasoning Decoders** in layered cascades.

---

## 7. Takeaways & Connections

- **Key Takeaways:**
  - Never pay autoregressive decoding FLOPs or thinking-token multipliers for discriminative tasks that **TF-IDF/BM25** or **Encoder-only** models solve in $<15\text{ ms}$.
  - **Dense Decoders** win low-batch, edge, and speculative-draft regimes; **MoE Decoders** dominate high-concurrency cloud APIs; **Hybrid SSM-Attention** cuts KV RAM at $256\text{K}+$; **Reasoning Models** win verifiable hard synthesis when latency permits.
  - Best-in-class AI applications compose **multiple architectures** in cost/latency cascades.
- **Next & Related Topics:**
  - Landscape overview & model-selection guide: [The AI Landscape & Model Selection](../00-overview/02-the-ai-landscape-and-model-selection.md)
  - How reasoning models are RL-trained for test-time compute: [Reasoning Models & Test-Time Compute](../10-pretraining-alignment-and-reasoning/05-reasoning-models-and-test-time-compute.md)
  - Routing queries dynamically across cheap & frontier models: [Cost Modeling, Model Routing & Cascades](../13-ai-architecture-and-llmops/03-cost-modeling-model-routing-and-cascades.md)
  - When to adapt weights instead of swapping architectures: [When to Fine-Tune Decision Framework](../11-fine-tuning-and-adaptation/01-when-to-fine-tune-decision-framework.md)
  - End-to-end system design math & tradeoffs: [AI System Design Framework & Math](../17-ai-system-design-cases/01-ai-system-design-framework-and-math.md)
