---
module: "06 — Architectures"
topic: "Attention and Transformers Bridge"
subtopic: "Bahdanau vs. Scaled Dot-Product QKV, Variance Proof, Masks, Multi-Head & Cross-Attention, PyTorch SDPA, and LLM Bridge"
prerequisites: ["02-rnn-lstm-gru.md", "../01-math-foundations/01-linear-algebra-and-matrix-calculus.md"]
difficulty: "intermediate"
tags: ["attention", "transformers", "self-attention", "multihead-attention", "flash-attention", "sdpa", "rope", "gqa"]
status: "unread"
---
# Attention and Transformers Bridge

```mermaid
flowchart TB
    X["Input X (B, T, d_model)"] --> LN1["Pre-Norm (LayerNorm / RMSNorm)"]
    LN1 --> QKV["Project Q, K, V & Split H Heads"]
    QKV --> ATTN["Scaled Dot-Product (Q K^T / sqrt(d_k) + Mask)"]
    ATTN -->|"O = softmax(...) V"| WO["Concat Heads & Project W_O"]
    X -->|"Residual Connection (+)"| RES1["Residual Stream h"]
    WO --> RES1
    RES1 --> LN2["Pre-Norm"]
    LN2 --> FFN["Position-Wise FFN (GELU / SwiGLU)"]
    RES1 -->|"Residual Connection (+)"| RES2["Block Output"]
    FFN --> RES2
```

## 1. The Problem & Intuition

Even with LSTM cell highways, sequence-to-sequence RNNs hit two structural ceilings:
1. **The fixed-context bottleneck:** Before a translation decoder generates word 1, the encoder must compress an entire 60-word source sentence into one fixed vector $h_T \in \mathbb{R}^h$. Early clauses get overwritten, so BLEU drops sharply past 20–30 tokens.
2. **The sequential training bottleneck:** Computing $h_t$ strictly waits on $h_{t-1}$, preventing GPU parallelization across sequence length $T$.

**Attention** first solved (1) in Bahdanau et al. (2014) by letting the decoder query *all* encoder states directly at every decoding step instead of reading a single summary vector. **Transformers** (Vaswani et al., 2017) then solved (2) by dropping recurrence altogether: every token projects into Query, Key, and Value vectors and attends to every other token in **one parallel matrix multiply**, collapsing maximum path length between any two positions from $O(T)$ to $O(1)$.

---

## 2. First-Principles Mechanics

### Bahdanau Additive Attention vs. QKV Scaled Dot-Product Attention

Bahdanau attention computes alignment scores between the previous decoder hidden state $s_{t-1}$ and each encoder state $h_j$ via a small learned MLP:

$$e_{t,j} = v_a^\top \tanh(W_a s_{t-1} + U_a h_j), \qquad \alpha_{t,j} = \frac{\exp(e_{t,j})}{\sum_{k=1}^{T_s} \exp(e_{t,k})}, \qquad c_t = \sum_{j=1}^{T_s} \alpha_{t,j} h_j$$

While expressive, evaluating a nonlinear $\tanh$ over all $(t, j)$ pairs cannot be expressed as a single batched GEMM (matrix-matrix multiply). **Scaled dot-product attention** replaces the MLP with a fast matrix product over learned projections $Q = X_q W_Q \in \mathbb{R}^{B \times T_q \times d_k}$, $K = X_k W_K \in \mathbb{R}^{B \times T_k \times d_k}$, and $V = X_k W_V \in \mathbb{R}^{B \times T_k \times d_v}$:

$$\text{Attention}(Q, K, V) = \operatorname{softmax}\!\left(\frac{Q K^\top}{\sqrt{d_k}} + M\right) V$$

### Proof of the $1 / \sqrt{d_k}$ Variance Scaling

Assume each component of $\mathbf{q}, \mathbf{k} \in \mathbb{R}^{d_k}$ is independent with zero mean and unit variance: $\mathbb{E}[q_r] = \mathbb{E}[k_r] = 0$ and $\operatorname{Var}(q_r) = \operatorname{Var}(k_r) = 1$. For the unscaled dot product $z = \sum_{r=1}^{d_k} q_r k_r$:

$$\mathbb{E}[z] = \sum_{r=1}^{d_k} \mathbb{E}[q_r]\mathbb{E}[k_r] = 0, \qquad \operatorname{Var}(q_r k_r) = \mathbb{E}[q_r^2]\mathbb{E}[k_r^2] - 0 = 1 \implies \operatorname{Var}(z) = d_k$$

At $d_k = 128$, raw dot products have standard deviation $\sqrt{128} \approx 11.3$. Score gaps of $15\text{–}25$ push $\operatorname{softmax}$ into extreme saturation where one entry $p_k \to 1$ and all others $\to 0$. Since the softmax Jacobian is $\frac{\partial p_i}{\partial s_j} = p_i(\delta_{ij} - p_j)$, saturation sends **every entry of the Jacobian toward zero**, starving $W_Q$ and $W_K$ of gradients. Dividing by $\sqrt{d_k}$ restores $\operatorname{Var}(z / \sqrt{d_k}) = \frac{1}{d_k} \cdot d_k = 1$.

### Causal Masking vs. Padding Masking

Masks $M$ **must be added before softmax** (setting disallowed positions to $-\infty$ so $e^{-\infty} = 0$ vanishes from the normalization denominator). Zeroing weights *after* softmax leaves disallowed keys inside $\sum_j e^{s_{ij}}$, so remaining weights fail to sum to $1$.
- **Padding mask:** Sets $M_{ij} = -\infty$ whenever key $j$ is a `<PAD>` token so real tokens never pull garbage vectors from padding.
- **Causal (autoregressive) mask:** Sets $M_{ij} = -\infty$ for $j > i$ (strictly upper triangle) so token $i$ cannot cheat by reading future tokens $j > i$.

### Multi-Head Splitting, Cross-Attention, and the Transformer Block

A single attention head outputs one convex blend of values per token. Splitting $d_{\text{model}}$ into $H$ parallel heads of dimension $d_k = d_{\text{model}} / H$ lets head 1 track syntax while head 2 tracks coreference—with **zero extra projection parameters** ($H \cdot 3 d_{\text{model}}(d_{\text{model}}/H) + d_{\text{model}}^2 = 4 d_{\text{model}}^2$) and identical score FLOPs ($O(T^2 d_{\text{model}})$).

- **Self-attention:** $Q, K, V$ all project from the same sequence $X$.
- **Cross-attention:** $Q$ comes from decoder states ($T_{\text{dec}}$), while $K, V$ come from encoder states ($T_{\text{enc}}$) with no causal mask (the entire source is already observed).

Inside a full **Transformer block**, Multi-Head Attention mixes information *across tokens* ($O(B T^2 d)$ attention + $8 B T d^2$ projections), while a **position-wise FFN** transforms each token independently ($d \to d_{\text{ff}} \to d$ with $d_{\text{ff}} = 4d$ for GELU or $\frac{8}{3}d$ for 3-matrix **SwiGLU**, accounting for roughly two-thirds of dense model weights). Placing **LayerNorm / RMSNorm before** each sublayer (**Pre-Norm**: $x = x + \text{Sublayer}(\text{Norm}(x))$) rather than after (**Post-Norm**: $x = \text{Norm}(x + \text{Sublayer}(x))$) preserves an unscaled identity residual highway, eliminating early gradient explosion at deep LLM scales.

| Family | Attention Mask | Typical Pretraining | Primary Role | Canonical Models |
|---|---|---|---|---|
| **Encoder-Only** | Bidirectional (+ pad mask) | Masked LM (MLM) | Classification, NER, dense embeddings | BERT, RoBERTa, DeBERTa |
| **Decoder-Only** | Causal lower-triangular | Next-token prediction (CLM) | Generation, reasoning, chat, agents | GPT-4, LLaMA 3, Qwen, Mistral |
| **Encoder-Decoder** | Bidirectional enc + Causal/Cross dec | Span corruption / seq2seq | Translation, ASR, structured mapping | T5, BART, Whisper |

### Bridge to Modern LLM Internals

Standard dense self-attention incurs $O(T^2)$ HBM memory and linear KV-cache growth ($2 \cdot n_{\text{layers}} \cdot n_{\text{kv\_heads}} \cdot d_k \cdot T$ elements during autoregressive decoding). Modern LLMs layer four core upgrades onto this block—all covered in full mathematical and systems depth in `../../ai-engineering/`:
1. **Positional Encoding (RoPE / ALiBi):** Self-attention is permutation-equivariant; RoPE rotates $Q$ and $K$ by position angles so $\mathbf{q}_m^\top \mathbf{k}_n$ depends only on relative offset $m - n$ (see [Positional Encodings & Context Extension](../../ai-engineering/08-transformer-and-nlp-foundations/05-positional-encodings-and-context-extension.md)).
2. **GQA / MQA:** Groups of query heads share $K, V$ projections, shrinking inference KV cache by $4\text{–}8\times$ with negligible loss (see [Memory-Efficient Attention & KV Cache](../../ai-engineering/09-model-architectures-and-families/02-memory-efficient-attention-and-kv-cache.md)).
3. **FlashAttention:** Tiles $Q, K, V$ in GPU on-chip SRAM with online softmax to compute exact attention in $O(T)$ HBM memory instead of materializing $T \times T$ matrices (see [Self-Attention & Multi-Head Attention](../../ai-engineering/08-transformer-and-nlp-foundations/03-self-attention-and-multi-head-attention.md)).
4. **SwiGLU, RMSNorm, MoE, & Chinchilla ($D \approx 20N$):** Covered in [Transformer Block Internals](../../ai-engineering/08-transformer-and-nlp-foundations/04-transformer-block-internals.md) and [Mixture of Experts](../../ai-engineering/09-model-architectures-and-families/03-mixture-of-experts.md).

---

## 3. Worked Numerical / Trace Example

Let $T = 3$ tokens, single head, $d_k = d_v = 4$ (so $\sqrt{d_k} = 2$), with a **causal mask** ($j > i$ set to $-\infty$):

$$Q = \begin{pmatrix} 1 & 0 & 1 & 0 \\ 0 & 2 & 0 & 2 \\ 1 & 1 & 0 & 0 \end{pmatrix}, \qquad K = \begin{pmatrix} 1 & 0 & 1 & 0 \\ 1 & 1 & 0 & 0 \\ 0 & 2 & 0 & 1 \end{pmatrix}, \qquad V = \begin{pmatrix} 10 & 0 \\ 0 & 20 \\ 5 & 5 \end{pmatrix}$$

1. **Raw dot products $Q K^\top$:**
   - Row 0 ($\mathbf{q}_0 \cdot K^\top$): $[1\cdot 1 + 1\cdot 1,\; 1\cdot 1,\; 0] = [2,\; 1,\; 0]$
   - Row 1 ($\mathbf{q}_1 \cdot K^\top$): $[0,\; 2\cdot 1,\; 2\cdot 2 + 2\cdot 1] = [0,\; 2,\; 6]$
   - Row 2 ($\mathbf{q}_2 \cdot K^\top$): $[1,\; 2,\; 2]$

2. **Divide by $\sqrt{d_k} = 2$:**
   $$S = \begin{pmatrix} 1.0 & 0.5 & 0.0 \\ 0.0 & 1.0 & 3.0 \\ 0.5 & 1.0 & 1.0 \end{pmatrix}$$

3. **Apply causal mask ($j > i \implies -\infty$) BEFORE softmax:**
   $$S + M = \begin{pmatrix} 1.0 & -\infty & -\infty \\ 0.0 & 1.0 & -\infty \\ 0.5 & 1.0 & 1.0 \end{pmatrix}$$

4. **Row-wise Softmax $A = \operatorname{softmax}(S + M)$:**
   - Row 0: $[1.000,\; 0,\; 0]$
   - Row 1: $e^0 = 1.0,\; e^1 \approx 2.718 \implies [1/3.718,\; 2.718/3.718,\; 0] \approx [0.269,\; 0.731,\; 0]$
   - Row 2: $e^{0.5} \approx 1.649,\; e^1 \approx 2.718,\; e^1 \approx 2.718 \implies \text{sum} \approx 7.085 \implies [0.233,\; 0.384,\; 0.384]$

5. **Output $O = A V$:**
   - Token 0: $1.000 \cdot [10, 0] = [10.00,\; 0.00]$
   - Token 1: $0.269 \cdot [10, 0] + 0.731 \cdot [0, 20] = [2.69,\; 14.62]$
   - Token 2: $0.233 \cdot [10, 0] + 0.384 \cdot [0, 20] + 0.384 \cdot [5, 5] = [4.25,\; 9.60]$

Without $\sqrt{d_k} = 2$ scaling, token 1's unscaled logits $[0, 2]$ would sharpen to $[0.119, 0.881]$—and at $d_k = 128$, unscaled differences collapse completely to one-hot $[0, 1]$, stalling training.

---

## 4. Minimal Production / Reference Pattern

Two critical PyTorch traps fixed here:
1. **`torch.nn.attention.sdpa_kernel`:** `torch.backends.cuda.sdp_kernel` is deprecated in modern PyTorch; use `from torch.nn.attention import SDPBackend, sdpa_kernel`.
2. **`nn.MultiheadAttention` `attn_mask` inversion trap:** In PyTorch `nn.MultiheadAttention`, a **`bool` `attn_mask` interprets `True` as "MASK / DO NOT ATTEND"** (the exact *inverse* of `keep_mask = 1`!), whereas a **`float` `attn_mask` is added directly to logits** (so passing a `0/1` keep mask silently adds `+1.0` to valid keys and `0.0` to masked keys—failing to mask them at all!). Always pass `True = ignore` for boolean masks or `0.0 / -inf` for float masks.

```python
from __future__ import annotations

from contextlib import nullcontext
import torch
import torch.nn as nn
import torch.nn.functional as F
from torch.nn.attention import SDPBackend, sdpa_kernel


def flash_sdpa(
    q: torch.Tensor,
    k: torch.Tensor,
    v: torch.Tensor,
    is_causal: bool = True,
) -> torch.Tensor:
    """q, k, v: (B, H, T, d_k). Uses modern sdpa_kernel API when running on CUDA."""
    ctx = (
        sdpa_kernel([SDPBackend.FLASH_ATTENTION, SDPBackend.EFFICIENT_ATTENTION])
        if q.is_cuda
        else nullcontext()
    )
    with ctx:
        return F.scaled_dot_product_attention(q, k, v, is_causal=is_causal)


class PreNormTransformerBlock(nn.Module):
    """Pre-Norm Transformer block with explicit, bug-free causal + padding mask handling."""

    def __init__(self, d_model: int, n_heads: int, d_ff: int, dropout: float = 0.1) -> None:
        super().__init__()
        self.attn = nn.MultiheadAttention(
            d_model, n_heads, dropout=dropout, batch_first=True
        )
        self.ff = nn.Sequential(
            nn.Linear(d_model, d_ff),
            nn.GELU(),
            nn.Linear(d_ff, d_model),
        )
        self.norm1 = nn.LayerNorm(d_model)
        self.norm2 = nn.LayerNorm(d_model)
        self.drop = nn.Dropout(dropout)

    def forward(
        self,
        x: torch.Tensor,
        is_causal: bool = True,
        pad_mask: torch.Tensor | None = None,
    ) -> torch.Tensor:
        # pad_mask: (B, T) bool where True indicates a <PAD> token to IGNORE
        seq_len = x.size(1)
        causal_mask: torch.Tensor | None = None
        if is_causal:
            # Boolean attn_mask in nn.MultiheadAttention: True means MASKED OUT (future j > i)
            causal_mask = torch.triu(
                torch.ones(seq_len, seq_len, device=x.device, dtype=torch.bool),
                diagonal=1,
            )

        normed = self.norm1(x)
        attn_out, _ = self.attn(
            normed,
            normed,
            normed,
            attn_mask=causal_mask,
            key_padding_mask=pad_mask,
            need_weights=False,
        )
        x = x + self.drop(attn_out)
        x = x + self.drop(self.ff(self.norm2(x)))
        return x
```

---

## 5. Failure Modes, Tradeoffs & Reality

| Failure Mode | Symptom | Root Cause | Fix |
|---|---|---|---|
| **Silent `0/1` `attn_mask` inversion** | Causal decoder "trains" to near-zero loss immediately and outputs gibberish at inference | Passed `torch.tril(ones)` (`1=keep`) into `nn.MultiheadAttention(attn_mask=...)`, which treats `True` as masked or adds `0/1` floats to logits | Pass `torch.triu(..., diagonal=1).bool()` (`True=mask`) or `nn.Transformer.generate_square_subsequent_mask` (`0/-inf`) |
| **Post-softmax masking** | Attention weights on valid tokens don't sum to 1 and scale shifts with padding length | Zeroed attention probabilities *after* softmax instead of adding $-\infty$ *before* softmax | Always add $-\infty$ (or `torch.finfo(logits.dtype).min`) to logits prior to `softmax` |
| **All-masked row `NaN` in padding** | Loss suddenly turns `NaN` on batches containing an empty/fully-padded sequence | Every key in row $i$ gets $-\infty$, causing `softmax([-inf, ..., -inf]) = 0/0 = NaN` | Ensure valid tokens attend to at least self/BOS, or zero out completely padded rows |
| **Missing final norm in Pre-Norm** | Output logits explode or drift across checkpoints | Pre-Norm keeps the residual stream unnormalized across all $L$ blocks | Always apply a final `LayerNorm` / `RMSNorm` after the last Transformer block |
| **Deprecated `sdp_kernel` / silent Math fallback** | OOM at $T = 16\text{K}$ despite importing FlashAttention | `torch.backends.cuda.sdp_kernel` deprecated, or non-contiguous tensors / arbitrary float `attn_mask` forced fallback to $O(T^2)$ Math kernel | Use `torch.nn.attention.sdpa_kernel(SDPBackend.FLASH_ATTENTION)` and `is_causal=True` with FP16/BF16 |

**What breaks first in practice:** The `0/1` mask inversion bug in `nn.MultiheadAttention` is notorious because it throws **zero runtime errors**. If you pass a `float` lower-triangular `0/1` mask (`1` = attend, `0` = ignore), PyTorch silently *adds* `1.0` to past scores and `0.0` to future scores—so future tokens still get `exp(s) / Z` weight and leak straight through training! Always unit-test causal masking by verifying that changing token $T$'s input leaves outputs at positions $0 \dots T-1$ bit-for-bit identical.

---

## 6. Interview Angles

### [Easy] Why does scaled dot-product attention divide by $\sqrt{d_k}$, and why must causal masking happen before softmax?

If query and key coordinates are independent with zero mean and unit variance, their dot product $z = \sum_{r=1}^{d_k} q_r k_r$ has variance $d_k$ and standard deviation $\sqrt{d_k}$. For large $d_k$ (e.g., $64$ or $128$), extreme dot-product spreads push $\operatorname{softmax}$ into saturation where one weight approaches $1$ and all others approach $0$, collapsing the softmax Jacobian $p_i(\delta_{ij} - p_j)$ to zero and stalling $W_Q, W_K$ gradients. Dividing by $\sqrt{d_k}$ restores unit variance. Causal masking must set future logits ($j > i$) to $-\infty$ *before* softmax so $e^{-\infty} = 0$ removes them from the denominator; zeroing weights *after* softmax leaks future mass into $\sum_j e^{s_{ij}}$ and breaks the probability sum.

**Cross-questions to expect:**
- *Why does dividing by $\sqrt{d_k}$ not hurt expressiveness?* -> Weights can still sharpen whenever the learned projections align strongly; scaling only prevents random initialization from starting inside saturated softmax plateaus.
- *What happens if a query row has all keys masked to $-\infty$?* -> `softmax` evaluates $0/0 = \text{NaN}$, propagating `NaN` gradients on the first backward step.

**Trap:** Explaining $\sqrt{d_k}$ vaguely as "keeping numbers small" without linking variance $d_k$ to softmax Jacobian saturation.

### [Medium] Compare Multi-Head Attention (MHA), Multi-Query Attention (MQA), and Grouped-Query Attention (GQA), and compute their KV-cache impact.

MHA gives all $H$ query heads independent $K$ and $V$ projections—maximum expressiveness, but at inference each token caches $2 \cdot n_{\text{layers}} \cdot H \cdot d_k$ elements. MQA shares a single $K, V$ head across all $H$ query heads, shrinking KV cache by $H\times$ at the cost of slight quality degradation. GQA partitions the $H$ query heads into $G$ groups sharing $K, V$ ($n_{\text{kv}} = G$, e.g., $H=64, G=8$ in Llama 3 70B), cutting KV cache and memory-bandwidth reads by $8\times$ with virtually identical accuracy to MHA. Because autoregressive decoding is memory-bandwidth bound on loading the KV cache per generated token, GQA directly multiplies serving throughput.

**Cross-questions to expect:**
- *How much KV cache does a 64-layer, $H=64$, $d_k=128$ MHA model need at $T=32\text{K}$ in BF16 (2 bytes) vs. GQA-8?* -> MHA: $2 \times 64 \times 64 \times 128 \times 32{,}768 \times 2 \text{ B} \approx 68.7\text{ GB}$ per request! GQA-8 cuts that $8\times$ to $\sim 8.6\text{ GB}$.
- *Does FlashAttention reduce KV-cache memory?* -> No! FlashAttention eliminates the $O(T^2)$ attention score matrix during forward/backward passes; GQA and KV quantization reduce the persistent $O(T)$ KV cache.

**Trap:** Confusing FlashAttention ($O(T^2) \to O(T)$ activation memory) with GQA/PagedAttention (KV-cache capacity/bandwidth during decoding).

### [Hard] Contrast Bahdanau attention, Transformer self-attention, and FlashAttention in tensor ops, memory hierarchy, and modern LLM design choices.

Bahdanau attention computes $v_a^\top \tanh(W_a s_{t-1} + U_a h_j)$ sequentially step-by-step, preventing parallel training across $T$. Transformer self-attention reformulates alignment as parallel $QK^\top / \sqrt{d_k}$ GEMMs across all $(i, j)$ simultaneously ($O(T^2 d)$ compute, $O(T^2)$ HBM memory). Standard attention is **HBM memory-bandwidth bound** because writing and reading the $T \times T$ score matrix saturates HBM bandwidth while Tensor Cores sit idle. FlashAttention fuses QK-dot, online-softmax rescaling (tracking running max $m$ and sum $\ell$), and $AV$ inside fast on-chip SRAM tiles without writing $T \times T$ to HBM—producing **exact** output in $O(T)$ memory and $2\text{–}4\times$ faster wall time.

**Cross-questions to expect:**
- *Is FlashAttention an approximation?* -> No, online softmax produces mathematically identical outputs up to floating-point associativity.
- *Why did Pre-RMSNorm + SwiGLU + RoPE become the standard LLM block?* -> Pre-Norm prevents deep gradient spikes without warmup fragility; RMSNorm skips mean-centering ($\sim 10\%$ faster); SwiGLU improves convergence per FLOP; RoPE encodes relative distances directly in $QK^\top$.

**Trap:** Claiming FlashAttention reduces FLOPs from $O(T^2 d)$ to $O(T d)$. Compute remains $O(T^2 d)$ (in fact slightly higher in backward due to recomputation); the speedup comes entirely from eliminating HBM I/O.

---

## 7. Takeaways & Connections

- **Attention trades sequential compression for $O(1)$ path length**, with $1/\sqrt{d_k}$ preserving unit logit variance and pre-softmax $-\infty$ masks enforcing causality without distorting probability sums.
- **Always audit PyTorch masks:** `nn.MultiheadAttention` treats `bool` `True` as masked and adds `float` masks directly to logits; use `torch.nn.attention.sdpa_kernel` for modern FlashAttention dispatch.
- **Next in this module:** [04 — GNNs and Architecture Selection](04-gnn-and-architecture-selection.md) generalizes attention to sparse arbitrary graphs (GAT) and unifies MLP, CNN, RNN, Transformer, and GNN selection.
- **Deep LLM internals (avoiding duplication):**
  - [03 — Self-Attention and Multi-Head Attention](../../ai-engineering/08-transformer-and-nlp-foundations/03-self-attention-and-multi-head-attention.md)
  - [04 — Transformer Block Internals](../../ai-engineering/08-transformer-and-nlp-foundations/04-transformer-block-internals.md)
  - [05 — Positional Encodings & Context Extension](../../ai-engineering/08-transformer-and-nlp-foundations/05-positional-encodings-and-context-extension.md)
  - [02 — Memory-Efficient Attention & KV Cache](../../ai-engineering/09-model-architectures-and-families/02-memory-efficient-attention-and-kv-cache.md)
