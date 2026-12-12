---
module: "09 — Model Architectures & Families"
topic: "BERT vs GPT vs T5 Architectures"
subtopic: "Encoder-Only, Decoder-Only, Encoder-Decoder, Bi-Encoders vs Cross-Encoders"
prerequisites: ["08-transformer-and-nlp-foundations/03-self-attention-and-multi-head-attention.md", "08-transformer-and-nlp-foundations/04-transformer-block-internals.md"]
difficulty: "intermediate"
tags: ["bert", "gpt", "t5", "modernbert", "encoder", "decoder", "bi-encoder", "cross-encoder"]
status: "unread"
---
# BERT vs GPT vs T5 (Encoder, Decoder, Encoder-Decoder)

```mermaid
flowchart TB
    IN["Input Sequence x_1 ... x_T"] --> SPLIT{"Pretraining Objective & Mask"}

    SPLIT -->|"MLM (Bidirectional Mask)"| ENC["Encoder-Only<br/>(BERT, RoBERTa, DeBERTa, ModernBERT)"]
    ENC --> E_MASK["All Tokens See Left & Right"]
    E_MASK --> E_OUT["[CLS] / Mean Pooling<br/>Embeddings, Reranking, Classification"]

    SPLIT -->|"CLM (Causal Mask)"| DEC["Decoder-Only<br/>(GPT, Llama, Claude, Qwen)"]
    DEC --> D_MASK["Lower-Triangular Mask (j <= i)"]
    D_MASK --> D_OUT["Autoregressive Next-Token Loop<br/>Chat, Code, Agents, Reasoning"]

    SPLIT -->|"Span Corruption / Seq2Seq"| ED["Encoder-Decoder<br/>(T5, BART, Whisper)"]
    ED --> ED_ENC["Bidirectional Encoder<br/>Full Source Context"]
    ED_ENC --> ED_XATT["Causal Decoder + Cross-Attention<br/>(Q_dec, K_enc, V_enc)"]
    ED_XATT --> ED_OUT["Translation, ASR, Summarization"]
```

## 1. The Problem & Intuition

Every major Transformer architecture family shares the exact same building blocks—Attention, FFN, Residual Connections, and Normalization—yet solves fundamentally different tasks because **the pretraining objective dictates the attention mask**, and **the attention mask dictates what information flows into each representation**:

- If you want to **understand, classify, or embed** a complete input text upfront, hiding right-hand context is pure self-sabotage. An **Encoder-only** Transformer lets every token attend bidirectionally across the entire sequence in every layer.
- If you want to **generate** text token-by-token, allowing token $t$ to see token $t+1$ during training lets the model cheat instead of learning to predict the future. A **Decoder-only** Transformer enforces a strict causal (lower-triangular) mask.
- If you want to **map one modality or fixed source sequence into a distinct target sequence** (speech audio $\to$ text, French $\to$ English), an **Encoder-Decoder** encodes the full source bidirectionally once and lets a causal decoder query it via cross-attention.

Understanding why Decoder-only conquered general-purpose LLMs while Encoders still dominate retrieval, reranking, and low-latency guardrails is one of the highest-signal architecture interviews in AI engineering.

---

## 2. First-Principles Mechanics & Math

### 1. Encoder-Only (BERT, RoBERTa, DeBERTa, ModernBERT)
**Attention Mask:** Full bidirectional visibility ($M_{ij} = 0$ for all non-padding tokens).

**BERT Masked Language Modeling (MLM):** Corrupt $15\%$ of input tokens $\mathcal{M}$ and predict the original IDs from full surrounding context:

$$\mathcal{L}_{\text{MLM}} = -\sum_{i \in \mathcal{M}} \log P_\theta(x_i \mid \tilde{x})$$

Of the chosen $15\%$ positions, BERT applies the classic **80 / 10 / 10 split**:
- **80%** replaced with `[MASK]` token.
- **10%** replaced with a random vocabulary token.
- **10%** left **unchanged**.

*Why 80/10/10 instead of 100% `[MASK]`?* Because `[MASK]` **never appears at fine-tuning or inference time**. If the model saw only `[MASK]` tokens predicting missing words, it could ignore non-masked inputs and only build deep context representations at `[MASK]` positions (train-test skew). The 10% random + 10% unchanged tokens force the encoder to maintain accurate, contextualized representations at *every* token position!

**Evolution of Encoder-Only Models:**
- **BERT (2018):** MLM + Next Sentence Prediction (NSP—binary classification of whether segment B follows A or comes from a random document). Later shown to be too easy (mainly topic matching).
- **RoBERTa (2019):** Dropped NSP, switched from static preprocessing masks to dynamic per-epoch masking, trained longer on larger batches ($160\text{ GB}$ vs $16\text{ GB}$).
- **ALBERT (2019):** Replaced NSP with **Sentence Order Prediction (SOP)**—distinguishing `[A, B]` vs swapped `[B, A]` from the same document, testing true discourse coherence.
- **DeBERTa / DeBERTa-v3 (2020–2021):** Disentangled content-to-content, content-to-position, and position-to-content attention + ELECTRA-style Replaced Token Detection (RTD, training a discriminator over *all* 100% of tokens instead of 15%!). Dominant for NLU classification/reranking.
- **ModernBERT (2024):** Retrofitted BERT with LLM-era advances—**RoPE** ($8{,}192$ native context vs $512$), **GeGLU**, **Pre-Norm**, **FlashAttention** alternating global/local sliding-window layers, and unpadded sequence packing.

**Pooling Strategies (`[CLS]` vs. Mean Pooling):**
- **`[CLS]` Pooling:** Extract final hidden vector $\mathbf{h}_{\text{[CLS]}}$ (trained explicitly via classification or contrastive pairs). Works well when fine-tuned for pooling; poor out-of-the-box for cosine similarity due to anisotropy.
- **Mean Pooling:** Average final representations over non-padding tokens $\mathbf{e} = \frac{\sum_t m_t \mathbf{h}_t}{\sum_t m_t}$ (where $m_t \in \{0, 1\}$). Empirically preserves semantic geometry across the full sequence far better for bi-encoder embeddings.

**Bi-Encoders vs. Cross-Encoders:**
- **Bi-Encoder (Dense Retrieval):** Encodes query $q$ and document $d$ *independently*:
  $$s(q, d) = \cos\big(E_\theta(q),\, E_\theta(d)\big)$$
  Document vectors $E_\theta(d)$ are computed **offline** and indexed in an ANN database (HNSW). Query time = 1 forward pass on $q$ + $O(\log N)$ vector lookup. *Limitation:* No token-to-token attention between $q$ and $d$—compressed through a single vector bottleneck!
- **Cross-Encoder (Reranking):** Concatenates `[CLS] q [SEP] d [SEP]` and runs full bidirectional attention across all layers:
  $$s(q, d) = w^\top \mathbf{h}_{\text{[CLS]}}\big([q;\, d]\big)$$
  Every token in $q$ attends directly to every token in $d$ across all $L$ layers—capturing fine-grained negation, exact alignment, and multi-hop clues. *Cost:* Cannot pre-compute document embeddings; requires $O(K)$ forward passes per query (used on top-$K \approx 20\text{–}100$ candidates!).

### 2. Decoder-Only (GPT, Llama, Claude, Qwen)
**Attention Mask:** Strict causal upper-triangular mask ($M_{ij} = -\infty$ for $j > i$).

**Causal Language Modeling (CLM):** Factorizes joint probability autoregressively via the chain rule:

$$\mathcal{L}_{\text{CLM}} = -\sum_{t=1}^{T} \log P_\theta(x_t \mid x_1, \dots, x_{t-1})$$

- **100% Training Token Density:** Every token from $t=2$ to $T$ receives a direct cross-entropy loss gradient in a single forward pass—contrasting with BERT's $15\%$ masked signal!
- **Prefix KV Cache Sharing:** In multi-turn chat or RAG, past tokens' Keys and Values never depend on future tokens, allowing exact KV caching across turns and decoding steps.

### 3. Encoder-Decoder (T5, BART, Whisper)
Combines a **bidirectional Encoder** over source $x_{1..S}$ with a **causal Decoder** over target $y_{1..T}$ bridged by **Cross-Attention**:

$$\text{CrossAttn}(Q_{\text{dec}}, K_{\text{enc}}, V_{\text{enc}}) = \text{softmax}\!\left(\frac{Q_{\text{dec}} K_{\text{enc}}^\top}{\sqrt{d_k}}\right) V_{\text{enc}}$$

- **T5 Span Corruption:** Replaces random contiguous spans of length $\mu \approx 3$ in the input with single unique sentinel tokens (`<extra_id_0>`, `<extra_id_1>`), and trains the decoder to output only the masked spans (`<extra_id_0> span_0 <extra_id_1> span_1`). Unifies all NLP tasks into `"prefix: text -> target"`.
- **BART:** Reconstructs documents corrupted by arbitrary noise (token deletion, text infilling, sentence permutation)—strong for abstractive summarization.
- **Whisper:** Encodes 30-second audio log-mel spectrograms in a bidirectional encoder and decodes text transcriptions/timestamps autoregressively.

### 4. Why Decoder-Only Won Generation, While Encoders Still Dominate Embeddings & Reranking
**Why Decoder-Only won frontier LLMs:**
1. **Training signal efficiency:** $100\%$ of tokens contribute loss vs $15\%$ in MLM or variable span targets in T5.
2. **Simpler scaling & single-graph serving:** No asymmetric encoder/decoder load balancing or static encoder-output memory during beam/sampling; unified tensor parallelism and PagedAttention KV caching across prompts + generation.
3. **In-Context Learning (ICL) & multi-turn reuse:** Repeating system prompts and conversation history only extends the causal KV cache instead of re-encoding an entire bidirectional context on every user turn!
4. **Rank collapse avoidance:** Adding causal prefix masking (or pure CLM) naturally builds hierarchical representations across depths without the cross-attention parameter split ($\sim 1.33\times$ params for same depth when adding cross-attn).

**Why Encoders still dominate Embeddings, Classification & Reranking:**
1. **True layer-1 bidirectionality:** In a causal decoder, token $1$ cannot see token $500$ at layer $1..L$—only the *last* token sees the entire sequence, forcing information bottlenecks into late positions (mitigated in decoder-embedders only by removing the causal mask via contrastive post-training).
2. **10–100$\times$ lower latency & cost:** Production embeddings (`BGE-M3`, `E5-large`, `ModernBERT`) and rerankers (`bge-reranker`, `Cohere Rerank`) pack $100\text{M}\text{–}600\text{M}$ parameters and execute in a **single forward pass** ($<10\text{ ms}$) with zero autoregressive decode loop or KV-cache explosion!

---

## 3. Worked Numerical Example

### Part A: Bi-Encoder vs. Cross-Encoder Compute on 100,000 Documents
Suppose a RAG corpus has $N = 100{,}000$ documents of $200$ tokens each, a $20$-token user query, and a 110M-parameter BERT-base encoder ($12\text{ layers}, d = 768$). Using standard dense Transformer prefill FLOP approximation $\approx 2 N_{\text{params}} T$ per sequence (ignoring small $O(T^2)$ term at $T \le 220$):

1. **Pure Cross-Encoder Search over all 100K docs (Naive — catastrophic):**
   Must concatenate query + doc ($T = 220$ tokens) for **every** document at query time:
   $$\text{FLOPs}_{\text{naive}} = 100{,}000 \times (2 \times 1.1\times 10^8 \times 220) = \mathbf{4.84 \times 10^{15}\text{ FLOPs (4,840 TFLOPs)}}$$
   On an A100 (~312 TFLOPS FP16 peak, ~150 effective): **$32+$ seconds per single user query**!

2. **Two-Stage Bi-Encoder + Cross-Encoder Reranker (Production Standard):**
   - **Offline indexing:** Compute $100{,}000$ doc vectors once.
   - **Online Stage 1 (Bi-Encoder Query + HNSW ANN):** Encode only the $20$-token query:
     $$2 \times 1.1\times 10^8 \times 20 = \mathbf{4.4\text{ GFLOPs}} \quad (\approx 0.5\text{ ms}) + \text{HNSW lookup} \; (\approx 1\text{–}2\text{ ms})$$
   - **Online Stage 2 (Cross-Encoder Rerank Top-50):** Score only the top $K = 50$ candidates ($T = 220$):
     $$50 \times (2 \times 1.1\times 10^8 \times 220) = \mathbf{2.42\text{ TFLOPs}} \quad (\approx 16\text{ ms batched on GPU})$$
   **Speedup:** $4{,}840\text{ TFLOPs} \to 2.42\text{ TFLOPs}$ (**$2{,}000\times$ reduction in compute**) while achieving Cross-Encoder ranking accuracy on the final top results!

### Part B: MLM vs. CLM Gradient Density on a 512-Token Document
- **BERT MLM ($15\%$ masked):** $0.15 \times 512 \approx 77$ tokens compute cross-entropy loss ($\approx 61$ replaced by `[MASK]`, $8$ random, $8$ unchanged). Requires $\sim 6.6\times$ more forward passes to accumulate the same number of next/missing-token gradient updates as CLM.
- **GPT CLM:** $511$ tokens ($t = 1 \dots 511$ predicting $x_{t+1}$) contribute to loss on every single training sequence ($100\%$ gradient density).

---

## 4. Minimal Code Pattern

```python
from __future__ import annotations
import torch
import torch.nn as nn
import torch.nn.functional as F


def build_attention_masks(dec_len: int, enc_len: int, enc_valid_lens: torch.Tensor):
    """Illustrates additive masks (0 = attend, -inf = mask) for all 3 Transformer families."""
    B = enc_valid_lens.shape[0]
    pad_mask = torch.arange(enc_len)[None, :] >= enc_valid_lens[:, None]  # (B, enc_len)

    # 1. Encoder-only (BERT): bidirectional over enc_len except padding keys
    enc_mask = torch.zeros(B, 1, enc_len, enc_len)
    enc_mask = enc_mask.masked_fill(pad_mask[:, None, None, :], float("-inf"))

    # 2. Decoder-only (GPT): strictly causal over dec_len (upper triangle j > i is -inf)
    causal = torch.triu(torch.full((dec_len, dec_len), float("-inf")), diagonal=1)
    dec_mask = causal[None, None, :, :].expand(B, 1, -1, -1)

    # 3. Encoder-Decoder Cross-Attention (T5/Whisper): no causal mask, only encoder padding
    cross_mask = torch.zeros(B, 1, dec_len, enc_len)
    cross_mask = cross_mask.masked_fill(pad_mask[:, None, None, :], float("-inf"))
    return enc_mask, dec_mask, cross_mask


def mean_pool(last_hidden_state: torch.Tensor, attention_mask: torch.Tensor) -> torch.Tensor:
    """Standard Bi-Encoder pooling: average non-padding tokens, then L2 normalize."""
    mask = attention_mask.unsqueeze(-1).type_as(last_hidden_state)  # (B, T, 1)
    summed = (last_hidden_state * mask).sum(dim=1)
    counts = mask.sum(dim=1).clamp(min=1e-9)
    return F.normalize(summed / counts, p=2, dim=-1)


if __name__ == "__main__":
    enc_m, dec_m, cross_m = build_attention_masks(
        dec_len=6, enc_len=8, enc_valid_lens=torch.tensor([6, 4])
    )
    assert enc_m.shape == (2, 1, 8, 8)
    assert dec_m.shape == (2, 1, 6, 6)
    assert cross_m.shape == (2, 1, 6, 8)
    hidden = torch.randn(2, 6, 384)
    attn_mask = torch.tensor([[1, 1, 1, 1, 1, 1], [1, 1, 1, 1, 0, 0]])
    emb = mean_pool(hidden, attn_mask)
    print("Masks:", enc_m.shape, dec_m.shape, cross_m.shape, "| Pooled emb:", emb.shape)
```

See [Lab 02: Attention, RoPE, GQA & KV Cache](../labs/02_attention_rope_gqa_kv_bert_gpt.py) for an executable side-by-side comparison of bidirectional encoder blocks vs causal decoder blocks.

---

## 5. Failure Modes, Tradeoffs & Production Reality

| Dimension | Encoder-Only (BERT / ModernBERT) | Decoder-Only (GPT / Llama / Qwen) | Encoder-Decoder (T5 / BART / Whisper) |
| :--- | :--- | :--- | :--- |
| **Attention Pattern** | Bidirectional self-attention | Causal self-attention | Bidirectional enc + Causal dec + Cross-attn |
| **Pretraining Loss** | MLM ($15\%$) or RTD/ELECTRA ($100\%$) | CLM next-token ($100\%$) | Span corruption / seq2seq denoising |
| **Native Context** | $512$ (BERT) $\to$ $8192$ (ModernBERT) | $8\text{K}\text{–}1\text{M}+$ | $512\text{–}16\text{K}$ (audio/doc bound) |
| **Generation Capability** | Cannot autoregressively generate fluently | Native generation + ICL + chat | Native generation conditioned on fixed source |
| **Retrieval / Reranking** | **Optimal** (cheap, bidirectional, single pass) | Heavyweight unless pruned/distilled | Rarely used for dense vector indexing |
| **Multi-Turn KV Caching** | N/A (single pass) | **Seamless** prefix KV reuse | Awkward (source changes invalidate enc cache) |
| **Typical Sweet Spot** | Bi-encoders, cross-encoders, NER, PII/safety classifiers | Chat, agents, code, reasoning, general LLM | Speech ASR (Whisper), MT, narrow seq2seq distillation |

### What Breaks First in Production
1. **Using raw BERT `[CLS]` or un-tuned embeddings for cosine search:** Raw MLM BERT maps sentence embeddings into an **anisotropic cone** where almost any two unrelated sentences have cosine similarity $> 0.7$. Always use contrastively fine-tuned bi-encoders (`BGE`, `E5`, `text-embedding-3`) with **mean pooling** (or their specified pooling token).
2. **Expecting a Decoder-only LLM to beat a $400\text{M}$ Cross-Encoder on latency-sensitive reranking:** Prompting an 8B–70B LLM as a pairwise reranker adds $200\text{–}1000\text{ ms}$ and high token cost, whereas a specialized ModernBERT/BGE Cross-Encoder scores 50 documents in $<20\text{ ms}$ with calibrated scores.
3. **Mistaking Encoder-Decoder T5 parameter efficiency for lower serving complexity:** T5-XXL ($11\text{B}$) splits weights unevenly across encoder and decoder, requiring custom graph partitioning in vLLM/TensorRT-LLM that lags behind Decoder-only ecosystem optimizations (PagedAttention, FP8 kernels, speculative decoding).

---

## 6. Interview Angles

### Q1 (Easy): Explain BERT's 80/10/10 masking strategy during Masked Language Modeling, and why RoBERTa removed Next Sentence Prediction (NSP).
**Answer:** BERT selects $15\%$ of tokens to predict, replacing $80\%$ with `[MASK]`, $10\%$ with a random vocabulary token, and leaving $10\%$ unchanged. Leaving $20\%$ unmasked (`random` + `unchanged`) eliminates the train-inference discrepancy where `[MASK]` never exists at test time, forcing the encoder to learn strong contextual representations for *every* token position rather than only `[MASK]`. RoBERTa later removed NSP because BERT's negative pairs came from entirely different documents—allowing the model to cheat via shallow topic overlap rather than logical sentence coherence (ALBERT's Sentence Order Prediction fixed this test, yet dropping NSP altogether matched or beat downstream accuracy).

**Cross-questions to expect:**
- *Why not mask 50% of tokens instead of 15% to speed up training?* -> Higher masking removes too much surrounding context, turning prediction ambiguous (though ModernBERT / MAE-style setups push masking up to $30\%$ successfully with careful scheduling, and ELECTRA hits $100\%$ token efficiency using a Replaced Token Detection discriminator).
- *When extracting sentence embeddings from BERT for clustering, should you pick `[CLS]` or mean pooling?* -> Mean pooling across non-padding tokens (especially after contrastive fine-tuning); raw `[CLS]` was trained only for NSP and suffers severe representation collapse.

**Trap:** Thinking BERT is only trained on the 80% `[MASK]` tokens. Loss is computed on **all 15% selected tokens** (including the 10% random and 10% unchanged tokens!).

### Q2 (Medium): Compare Bi-Encoders and Cross-Encoders in detail. Why does modern RAG combine both instead of picking just one?
**Answer:** A **Bi-Encoder** embeds query $q$ and document $d$ separately into fixed vectors $E(q), E(d)$ and scores them via dot product/cosine similarity. Because documents can be pre-encoded offline and indexed in HNSW/IVF, searching millions of docs takes milliseconds—but squeezing an entire paragraph into one vector before seeing the query creates an information bottleneck with zero cross-token interaction. A **Cross-Encoder** feeds `[CLS] q [SEP] d [SEP]` jointly through full self-attention across all layers, allowing every query word to interact with every document word for vastly higher ranking precision—at the cost of $O(N)$ full Transformer forward passes per query. Combining them (**Bi-Encoder/BM25 top-100 recall $\to$ Cross-Encoder top-5 rerank**) captures sub-20ms web-scale speed alongside deep cross-attention accuracy.

**Cross-questions to expect:**
- *Where does ColBERT (late interaction) sit between Bi-Encoders and Cross-Encoders?* -> ColBERT stores *per-token* document embeddings offline and computes cheap MaxSim token-to-token dot products at query time—preserving token-level matching without running deep cross-attention over every candidate!
- *If you feed a 1,000-token document and a 10-token query into a BERT-base Cross-Encoder, what breaks?* -> Standard BERT has a hard 512-token absolute positional limit (truncating the second half of the document!); you need a RoPE-based long-context encoder like ModernBERT or chunk-level reranking.

**Trap:** Claiming Bi-Encoders are strictly worse because they lack cross-attention. On exact retrieval latency at $N > 10^4$, Cross-Encoders are physically unusable alone; and with hard-negative contrastive pretraining, Bi-Encoders reach >90–95% recall@50 so the Cross-Encoder only needs to sharpen the top candidates.

### Q3 (Hard): Why did Decoder-only models replace Encoder-Decoder models (like T5) as the universal LLM backbone, while Encoder-only models remain the standard for embeddings and guardrails?
**Answer:** Decoder-only models won frontier generation for three structural reasons: (1) **100% training efficiency:** CLM trains on every token ($T-1$ losses per sequence) versus T5's partial span corruption; (2) **Prefix KV caching & multi-turn reuse:** in chat, agents, and tool loops, appending new messages keeps the entire prior KV cache valid, whereas an encoder-decoder's bidirectional encoder shifts every token representation whenever new context enters, preventing trivial prefix reuse; and (3) **Scaling & serving simplicity:** one uniform stack of identical blocks simplifies tensor/pipeline parallelism, FlashAttention, and PagedAttention compared to asymmetric encoder + cross-attention + decoder graphs. Conversely, Encoder-only models win embeddings, PII detection, and reranking because bidirectional attention aggregates future context from layer 1 in a single pass at $100\text{M}\text{–}400\text{M}$ scale—running $10\text{–}100\times$ faster and cheaper than prompting a causal decoder. (Note: Decoder-derived embedders like Qwen3-Embedding exist when 32K+ context or multilingual LLM knowledge is needed, typically dropping the causal mask or using contrastive EOS-token pooling.)

**Cross-questions to expect:**
- *Why do Prefix-LMs (causal on target, bidirectional on prefix, like UL2/PaLM-style hybrids) lose out to pure causal Decoders?* -> Because prefix-bidirectionality still breaks clean autoregressive prompt caching if the prefix boundary shifts across multi-turn conversations, and empirically pure causal models matched or exceeded Prefix-LMs at scale.
- *Where do Encoder-Decoder models still beat Decoder-only models today?* -> Specialized bounded-input modality transformations like **Whisper** (audio spectrogram encoder $\to$ text decoder) and ultra-fast **distilled translation/summarization** models where encoding a fixed source once with a deeper encoder and decoding with a tiny shallow decoder minimizes per-output-token latency!

**Trap:** Saying "Decoder-only won because bidirectional attention can't scale." Bidirectional encoders scale fine—they lost *general generation & multi-turn chat* due to autoregressive efficiency, 100% token gradient density, and incremental KV-cache reuse.

---

## 7. Takeaways & Connections

- **Key Takeaways:**
  - Pretraining objectives create the three Transformer archetypes: **MLM/RTD (Bidirectional Encoder)**, **CLM (Causal Decoder)**, and **Span Corruption/Seq2Seq (Encoder-Decoder)**.
  - Encoder **80/10/10 MLM** avoids `[MASK]` train-test skew; **ModernBERT** brings RoPE + FlashAttention + GeGLU to encoders; **Mean Pooling** + contrastive training outperforms raw `[CLS]`.
  - **Bi-Encoders + BM25** retrieve at scale; **Cross-Encoders** rerank the top candidates; **Decoders** dominate generation and multi-turn KV reuse.
- **Next & Related Topics:**
  - Shrinking the Decoder KV cache and speeding up attention IO: [Memory-Efficient Attention & KV Cache](./02-memory-efficient-attention-and-kv-cache.md)
  - Contrastive embedding training & MTEB tradeoffs: [Embedding Fundamentals & Training](../04-embeddings-and-vector-search/01-embedding-fundamentals-and-training.md)
  - Hybrid BM25 + Bi-Encoder + Cross-Encoder pipelines: [Hybrid Search & Reranking](../05-rag-systems/03-hybrid-search-and-reranking.md)
  - Full model-selection framework across architectures: [Choosing the Right Architecture](./05-choosing-the-right-architecture.md)
  - Hands-on lab comparing BERT vs GPT attention & KV caching: [Lab 02: Attention, RoPE, GQA & KV Cache](../labs/02_attention_rope_gqa_kv_bert_gpt.py)
