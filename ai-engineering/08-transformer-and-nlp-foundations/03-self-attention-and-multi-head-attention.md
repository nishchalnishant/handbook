---
module: "08 — Transformer & NLP Foundations"
topic: "Self-Attention & Multi-Head Attention"
subtopic: "Scaled Dot-Product Attention, Variance Proof, Masks, Cross-Attention, and MHA"
prerequisites: ["08-transformer-and-nlp-foundations/02-tokenization-deep-dive.md", "Linear Algebra & Matrix Calculus"]
difficulty: "intermediate"
tags: ["attention", "self-attention", "multi-head-attention", "causal-mask", "cross-attention", "pytorch"]
status: "unread"
---
# Self-Attention & Multi-Head Attention

```mermaid
flowchart TB
    X["Input X (B, T, d_model)"] --> WQ["Linear W_Q"]
    X --> WK["Linear W_K"]
    X --> WV["Linear W_V"]
    WQ --> SPLIT_Q["Split into H heads<br/>Q (B, H, T, d_k)"]
    WK --> SPLIT_K["Split into H heads<br/>K (B, H, T, d_k)"]
    WV --> SPLIT_V["Split into H heads<br/>V (B, H, T, d_v)"]
    SPLIT_Q --> MAT["Scaled Dot Product<br/>S = (Q @ K^T) / sqrt(d_k)"]
    SPLIT_K --> MAT
    MAT --> MASK["Add Mask M<br/>(-inf for future/pad)"]
    MASK --> SM["Row-wise Softmax<br/>A = softmax(S + M)"]
    SM --> AV["Weighted Sum<br/>O = A @ V (B, H, T, d_v)"]
    SPLIT_V --> AV
    AV --> CONCAT["Concat Heads (B, T, H*d_v)"]
    CONCAT --> WO["Output Projection W_O<br/>Out (B, T, d_model)"]
```

## 1. The Problem & Intuition

Before Transformers, sequence modeling relied on RNNs and LSTMs, which suffer from two structural bottlenecks:
1. **Information & Gradient Bottleneck ($O(T)$ Path Length):** Token $T$ can only access token $1$ by passing information sequentially through $T - 1$ fixed-size hidden states $h_1 \to h_2 \to \dots \to h_T$. Even with LSTM cell-state highways, early context gets overwritten, and long-range gradient flow attenuates or diverges.
2. **Sequential Training Bottleneck:** Step $t$ strictly depends on $h_{t-1}$, preventing parallelization across the sequence dimension on GPU Tensor Cores.

**Self-Attention** solves both by collapsing maximum path length between any two positions from $O(T)$ to **$O(1)$**. Instead of compressing history into a bottleneck vector, every token acts like a database query that directly looks up and blends information from all tokens in parallel:
- **Query ($Q$):** *"What information am I looking for right now?"*
- **Key ($K$):** *"What index / tag does each token advertise?"*
- **Value ($V$):** *"What actual payload does each token deliver if matched?"*

In `"The animal didn't cross the street because it was too tired"`, the query vector for `"it"` matches the key vector for `"animal"` more strongly than `"street"`, pulling `"animal"`'s value directly into `"it"`'s representation in a single parallel matrix operation.

---

## 2. First-Principles Mechanics & Math

Geometrically, each token's query $\mathbf{q}_i \in \mathbb{R}^{d_k}$ and key $\mathbf{k}_j \in \mathbb{R}^{d_k}$ are arrows in a $d_k$-dimensional feature space: their dot product $\mathbf{q}_i^\top \mathbf{k}_j$ measures directional alignment—large when the query matches the key's advertised features, zero when orthogonal. Picture 3 tokens with $d_k = 4$ ($\sqrt{d_k} = 2$) where token 2's query $\mathbf{q}_2 = [2, 0, 0, 0]$ aligns with $\mathbf{k}_0 = [2, 0, 0, 0]$, is orthogonal to $\mathbf{k}_1 = [0, 2, 0, 0]$, and weakly aligns with $\mathbf{k}_2 = [1, 1, 0, 0]$: raw dot products $Q K^\top$ give $[4, 0, 2]$, and dividing by $\sqrt{4} = 2$ brings them to $[2.0, 0.0, 1.0]$ so $\text{softmax}$ assigns smooth blending weights $[0.67, 0.09, 0.24]$ rather than collapsing onto a single token as $d_k$ grows to $64$ or $128$.

### Scaled Dot-Product Attention & Tensor Shapes
Let input sequence representations be $X \in \mathbb{R}^{B \times T \times d_{\text{model}}}$. For a single head with key/query dimension $d_k$ and value dimension $d_v$:

$$Q = X W_Q \in \mathbb{R}^{B \times T \times d_k}, \qquad K = X W_K \in \mathbb{R}^{B \times T \times d_k}, \qquad V = X W_V \in \mathbb{R}^{B \times T \times d_v}$$

$$\text{Attention}(Q, K, V) = \text{softmax}\!\left(\frac{Q K^\top}{\sqrt{d_k}} + M\right) V \in \mathbb{R}^{B \times T \times d_v}$$

where $Q K^\top \in \mathbb{R}^{B \times T \times T}$ holds all pairwise compatibility scores $s_{ij} = \frac{\mathbf{q}_i^\top \mathbf{k}_j}{\sqrt{d_k}}$, and $\text{softmax}$ normalizes along the **last axis** (over keys $j$) so each query row sums to 1.

### Full Variance Proof of $\frac{1}{\sqrt{d_k}}$ Scaling
Why divide by $\sqrt{d_k}$? Assume each component of $\mathbf{q}, \mathbf{k} \in \mathbb{R}^{d_k}$ is an independent random variable with mean $0$ and variance $1$:

$$\mathbb{E}[q_r] = \mathbb{E}[k_r] = 0, \qquad \text{Var}(q_r) = \text{Var}(k_r) = 1 \quad (r = 1, \dots, d_k)$$

Consider the unscaled dot product $z = \mathbf{q}^\top \mathbf{k} = \sum_{r=1}^{d_k} q_r k_r$:
1. **Mean:** By linearity and independence:
   $$\mathbb{E}[z] = \sum_{r=1}^{d_k} \mathbb{E}[q_r]\,\mathbb{E}[k_r] = 0$$
2. **Variance of each product term $q_r k_r$:**
   $$\text{Var}(q_r k_r) = \mathbb{E}[q_r^2 k_r^2] - (\mathbb{E}[q_r k_r])^2 = \mathbb{E}[q_r^2]\,\mathbb{E}[k_r^2] - 0 = \text{Var}(q_r)\,\text{Var}(k_r) = 1$$
3. **Total variance of $z$:** Since the $d_k$ summands are independent:
   $$\text{Var}(z) = \sum_{r=1}^{d_k} \text{Var}(q_r k_r) = d_k \implies \text{Std}(z) = \sqrt{d_k}$$

**Why large variance breaks training:** For $d_k = 128$, raw dot products have $\text{Std}(z) \approx 11.3$. Typical score gaps between two keys reach $10\text{–}20$, pushing $\text{softmax}$ into extreme saturation where one entry approaches $1$ and all others approach $0$. Recall the softmax Jacobian for output $\mathbf{p} = \text{softmax}(\mathbf{s})$:

$$\frac{\partial p_i}{\partial s_j} = p_i (\delta_{ij} - p_j)$$

When $p_k \to 1$ and $p_{j \ne k} \to 0$, **every entry of the Jacobian approaches $0$**, killing gradients through $Q$ and $K$. Dividing by $\sqrt{d_k}$ gives:

$$\text{Var}\!\left(\frac{\mathbf{q}^\top \mathbf{k}}{\sqrt{d_k}}\right) = \frac{1}{d_k}\,\text{Var}(\mathbf{q}^\top \mathbf{k}) = \frac{d_k}{d_k} = 1$$

preserving healthy unit variance regardless of head dimension $d_k$.

### Causal Masking vs. Bidirectional Masking
- **Bidirectional (Encoder) Mask:** Every non-padding token attends to every other token (both left and right context). Mask matrix $M_{ij} = 0$ for valid keys $j$ and $M_{ij} = -\infty$ for `<PAD>` keys $j$.
- **Causal (Decoder) Mask:** Token $i$ may attend only to positions $j \le i$ so autoregressive training never leaks future ground-truth tokens:
  $$M_{ij} = \begin{cases} 0 & \text{if } j \le i \text{ (and } j \text{ is not PAD)} \\ -\infty & \text{if } j > i \end{cases}$$
  **Critical order:** Masking **must** happen *before* softmax by setting disallowed logits to $-\infty$ (so $e^{-\infty} = 0$ drops out of the denominator $\sum_j e^{s_{ij}}$). Zeroing weights *after* softmax leaks mass into the denominator, so valid weights no longer sum to 1!

### Self-Attention vs. Cross-Attention
- **Self-Attention:** $Q, K, V$ originate from the same sequence $X \in \mathbb{R}^{B \times T \times d}$. Matrix $QK^\top$ has shape $(B, H, T, T)$.
- **Cross-Attention:** Used in Encoder-Decoder models (T5, Whisper) and cross-attention VLMs (Flamingo, Llama 3.2 Vision). Queries come from the decoder sequence $X_{\text{dec}} \in \mathbb{R}^{B \times T_{\text{dec}} \times d}$, while Keys and Values come from the frozen/encoded source sequence $H_{\text{enc}} \in \mathbb{R}^{B \times T_{\text{enc}} \times d}$:
  $$Q = X_{\text{dec}} W_Q, \qquad K = H_{\text{enc}} W_K, \qquad V = H_{\text{enc}} W_V$$
  Attention matrix shape is $(B, H, T_{\text{dec}}, T_{\text{enc}})$, and **no causal mask** is applied because the entire source representation is already observed.

### Multi-Head Attention (MHA)
One attention head computes only a single convex combination of values per position—if it tracks syntactic subject-verb agreement, it struggles to simultaneously track long-range coreference or local punctuation. **MHA** splits $d_{\text{model}}$ into $h$ independent subspaces of dimension $d_k = d_v = d_{\text{model}} / h$:

$$\text{head}_i = \text{Attention}\!\left(X W_i^Q,\, X W_i^K,\, X W_i^V\right), \quad W_i^Q, W_i^K, W_i^V \in \mathbb{R}^{d_{\text{model}} \times d_k}$$

$$\text{MHA}(X) = \text{Concat}(\text{head}_1, \dots, \text{head}_h)\, W^O, \qquad W^O \in \mathbb{R}^{d_{\text{model}} \times d_{\text{model}}}$$

Notice the compute & parameter conservation law:
- Total projection parameters: $h \cdot 3(d_{\text{model}} \cdot \frac{d_{\text{model}}}{h}) + d_{\text{model}}^2 = 4 d_{\text{model}}^2$ — **identical** to 1 giant head of size $d_{\text{model}}$.
- Total attention score FLOPs: $h \cdot (2 T^2 \frac{d_{\text{model}}}{h}) = 2 T^2 d_{\text{model}}$ — **identical** to 1 giant head, while enabling $h$ simultaneous distinct relational patterns!

### Complexity Summary (Standard Un-tiled MHA)
- **Projection FLOPs:** $8 B T d^2$ (4 linear layers: $W_Q, W_K, W_V, W_O$).
- **Attention FLOPs:** $4 B T^2 d$ ($QK^\top$ and $AV$). Note: $T^2 d$ overtakes $T d^2$ once sequence length $T > 2d$ (e.g., $T > 8192$ for $d = 4096$).
- **Attention Matrix Memory:** $O(B h T^2)$ unless tiled via FlashAttention ($O(B T)$).

---

## 3. Worked Numerical Example

Let $T = 3$ tokens, 1 head, $d_k = d_v = 4$ (so $\sqrt{d_k} = 2$), with causal masking:

$$Q = \begin{pmatrix} 1 & 0 & 1 & 0 \\ 0 & 2 & 0 & 2 \\ 1 & 1 & 0 & 0 \end{pmatrix}, \qquad K = \begin{pmatrix} 1 & 0 & 1 & 0 \\ 1 & 1 & 0 & 0 \\ 0 & 2 & 0 & 1 \end{pmatrix}, \qquad V = \begin{pmatrix} 10 & 0 \\ 0 & 20 \\ 5 & 5 \end{pmatrix}$$

**Step 1: Raw dot products $Q K^\top$:**
- Row 0 ($\mathbf{q}_0 = [1,0,1,0]$): $[2,\, 1,\, 0]$
- Row 1 ($\mathbf{q}_1 = [0,2,0,2]$): $[0,\, 2,\, 6]$
- Row 2 ($\mathbf{q}_2 = [1,1,0,0]$): $[1,\, 2,\, 2]$

**Step 2: Scale by $\frac{1}{\sqrt{d_k}} = \frac{1}{2}$:**

$$S_{\text{scaled}} = \begin{pmatrix} 1.0 & 0.5 & 0.0 \\ 0.0 & 1.0 & 3.0 \\ 0.5 & 1.0 & 1.0 \end{pmatrix}$$

**Step 3: Apply Causal Mask ($j > i \mapsto -\infty$):**

$$S_{\text{masked}} = \begin{pmatrix} 1.0 & -\infty & -\infty \\ 0.0 & 1.0 & -\infty \\ 0.5 & 1.0 & 1.0 \end{pmatrix}$$

**Step 4: Row-wise Softmax $A = \text{softmax}(S_{\text{masked}})$:**
- Row 0: $[1.000,\; 0,\; 0]$ (token 0 sees only itself).
- Row 1: $[e^0, e^1, 0] / (1 + e) = [1/3.7183,\; 2.7183/3.7183,\; 0] \approx [0.269,\; 0.731,\; 0]$.
- Row 2: $[e^{0.5}, e^1, e^1] / (1.6487 + 2.7183 + 2.7183) = [1.6487, 2.7183, 2.7183] / 7.0853 \approx [0.233,\; 0.384,\; 0.384]$.

**Step 5: Output $O = A V$:**
- $\mathbf{o}_0 = 1.0[10, 0] = [10.00,\; 0.00]$
- $\mathbf{o}_1 = 0.269[10, 0] + 0.731[0, 20] = [2.69,\; 14.62]$
- $\mathbf{o}_2 = 0.233[10, 0] + 0.384[0, 20] + 0.384[5, 5] = [4.25,\; 9.60]$

**Scaling check:** If $d_k = 64$ ($\sqrt{d_k} = 8$) and unscaled scores for row 2 were $8 \times [0.5, 1.0, 1.0] = [4, 8, 8]$, softmax turns into $[0.009, 0.495, 0.495]$—almost obliterating token 0's gradient. Scaling restores smooth probability mass.

---

## 4. Minimal Code Pattern

```python
from __future__ import annotations
import math
import torch
import torch.nn as nn
import torch.nn.functional as F


class MultiHeadAttention(nn.Module):
    """Supports Self-Attention, Cross-Attention, Causal Masking, and Padding Masks."""

    def __init__(self, d_model: int, n_heads: int, dropout: float = 0.0, bias: bool = False):
        super().__init__()
        assert d_model % n_heads == 0, "d_model must be divisible by n_heads"
        self.d_model = d_model
        self.n_heads = n_heads
        self.d_k = d_model // n_heads

        self.w_q = nn.Linear(d_model, d_model, bias=bias)
        self.w_k = nn.Linear(d_model, d_model, bias=bias)
        self.w_v = nn.Linear(d_model, d_model, bias=bias)
        self.w_o = nn.Linear(d_model, d_model, bias=bias)
        self.attn_dropout = nn.Dropout(dropout)

    def forward(
        self,
        query: torch.Tensor,                      # (B, T_q, d_model)
        key: torch.Tensor | None = None,          # (B, T_k, d_model); defaults to query
        value: torch.Tensor | None = None,        # (B, T_k, d_model); defaults to key
        is_causal: bool = False,
        key_padding_mask: torch.Tensor | None = None,  # (B, T_k), True = valid, False = pad
    ) -> torch.Tensor:
        if key is None:
            key = query
        if value is None:
            value = key

        B, T_q, _ = query.shape
        T_k = key.shape[1]

        # Project and reshape: (B, T, d_model) -> (B, n_heads, T, d_k)
        q = self.w_q(query).view(B, T_q, self.n_heads, self.d_k).transpose(1, 2)
        k = self.w_k(key).view(B, T_k, self.n_heads, self.d_k).transpose(1, 2)
        v = self.w_v(value).view(B, T_k, self.n_heads, self.d_k).transpose(1, 2)

        scores = torch.matmul(q, k.transpose(-2, -1)) / math.sqrt(self.d_k)  # (B, H, T_q, T_k)

        if is_causal:
            # Upper triangle (strictly j > i) masked to -inf
            causal_mask = torch.triu(
                torch.ones(T_q, T_k, dtype=torch.bool, device=query.device), diagonal=1
            )
            scores = scores.masked_fill(causal_mask, float("-inf"))

        if key_padding_mask is not None:
            # Broadcast (B, 1, 1, T_k); mask where key_padding_mask is False
            pad_mask = ~key_padding_mask[:, None, None, :]
            scores = scores.masked_fill(pad_mask, float("-inf"))

        attn_weights = F.softmax(scores, dim=-1)
        attn_weights = self.attn_dropout(attn_weights)

        out = torch.matmul(attn_weights, v)                                  # (B, H, T_q, d_k)
        out = out.transpose(1, 2).contiguous().view(B, T_q, self.d_model)    # (B, T_q, d_model)
        return self.w_o(out)


if __name__ == "__main__":
    mha = MultiHeadAttention(d_model=64, n_heads=8)
    x = torch.randn(2, 10, 64)
    enc_out = torch.randn(2, 16, 64)
    pad_mask = torch.ones(2, 16, dtype=torch.bool)
    pad_mask[1, 12:] = False  # second batch item has 4 pad tokens

    y_causal = mha(x, is_causal=True)
    y_cross = mha(query=x, key=enc_out, value=enc_out, key_padding_mask=pad_mask)
    assert y_causal.shape == (2, 10, 64) and y_cross.shape == (2, 10, 64)
```

For an interactive lab covering MHA, RoPE, GQA, KV cache, and causal vs bidirectional masking, see [Lab 02: Attention, RoPE, GQA & KV Cache](../labs/02_attention_rope_gqa_kv_bert_gpt.py).

---

## 5. Failure Modes, Tradeoffs & Production Reality

1. **All-Masked Softmax `NaN`:** If an entire row in `scores` is `-inf` (e.g., an all-padding row or a causal mismatch where `T_q` starts before valid keys), `exp(-inf) / sum(exp(-inf)) = 0 / 0 = NaN`—poisoning the entire batch's gradients! Guard padding queries or use FlashAttention/PyTorch `scaled_dot_product_attention` edge handling.
2. **FP16 Overflow & Softmax Precision:** Dot products $QK^\top$ in FP16 (`max = 65504`) can overflow before scaling or accumulate rounding errors inside softmax. Production kernels cast attention logits to FP32 before `softmax` (BF16 avoids overflow due to FP32-width exponent, though softmax still accumulates in FP32).
3. **The $O(T^2)$ HBM Wall:** Materializing the `(B, H, T, T)` score tensor in GPU HBM explodes memory at $T \ge 16\text{K}$ (`32 heads * 16K * 16K * 2B = 16 GB` for a *single* batch item!). Always prefer `F.scaled_dot_product_attention` (which dispatches to FlashAttention) in production.
4. **Head Redundancy & Small $d_k$ Collapse:** Setting too many heads (e.g., $d_k = 16$) starves each head of rank to express rich key-query matching; modern LLMs standardize around **$d_k = 64$ or $128$** (e.g., Llama 3 8B/70B uses $d_k = 128$).
5. **Dropout Inside Attention vs. FlashAttention:** Pretraining frontier LLMs (`Llama`, `GPT-4`) typically sets attention dropout to `0.0`—data diversity regularizes better and maximizes kernel throughput.

---

## 6. Interview Angles

### Q1 (Easy): Explain Query, Key, and Value intuitively, and contrast self-attention against cross-attention.
**Answer:** Think of attention as a soft, differentiable hash table. Each token produces a **Query** (what it is looking for), a **Key** (what attributes it advertises to others), and a **Value** (the semantic content it contributes when matched). Compatibility $\mathbf{q}_i^\top \mathbf{k}_j$ determines how much weight $\alpha_{ij}$ token $i$ assigns to token $j$'s value $\mathbf{v}_j$. In **self-attention**, $Q, K, V$ all derive from the same input tensor $X$, enabling tokens inside one sequence to exchange context with each other. In **cross-attention**, $Q$ derives from a target/decoder sequence while $K$ and $V$ derive from a separate source/encoder sequence (e.g., English decoder attending to French encoder output, or text tokens attending to image patch embeddings).

**Cross-questions to expect:**
- *Why do we need separate $W_Q, W_K, W_V$ projections instead of computing $X X^\top$ directly?* -> Direct $X X^\top$ is strictly symmetric ($\mathbf{x}_i^\top \mathbf{x}_j = \mathbf{x}_j^\top \mathbf{x}_i$) and forces tokens to attend mainly to themselves; separate $W_Q$ and $W_K$ permit asymmetric directional relations (like verb looking for subject), while $W_V$ separates *what to match on* from *what payload to pass*.
- *In cross-attention, do we apply a causal mask?* -> No—cross-attention queries attend to the entire already-computed encoder output; only decoder *self-attention* uses a causal mask.

**Trap:** Thinking self-attention alone replaces position information. Without positional encoding, self-attention is a permutation-equivariant set operation.

### Q2 (Medium): Derive why we divide attention scores by $\sqrt{d_k}$, and explain why masking must happen *before* softmax rather than zeroing weights *after* softmax.
**Answer:** Assuming elements of $\mathbf{q}, \mathbf{k} \in \mathbb{R}^{d_k}$ are i.i.d. with mean $0$ and variance $1$, their dot product $\sum_{r=1}^{d_k} q_r k_r$ has mean $0$ and variance $\sum_{r=1}^{d_k} \text{Var}(q_r)\text{Var}(k_r) = d_k$, so its standard deviation grows as $\sqrt{d_k}$. At $d_k = 64\text{–}128$, large raw scores push $\text{softmax}$ toward a one-hot spike where Jacobian terms $p_i(\delta_{ij} - p_j) \approx 0$, starving gradients. Dividing by $\sqrt{d_k}$ restores variance to $\frac{d_k}{d_k} = 1$. As for masking: setting future logits to $-\infty$ *before* softmax ensures $e^{-\infty} = 0$, completely excluding future tokens from the softmax normalization sum $\sum_j e^{s_{ij}}$ so valid weights sum to $1$. Zeroing weights *after* softmax both leaks future token logit magnitudes into the denominator (violating causality!) and yields rows that no longer sum to $1$.

**Cross-questions to expect:**
- *If $W_Q$ and $W_K$ are learnable, couldn't the network just learn smaller weights instead of dividing by $\sqrt{d_k}$?* -> At initialization (Xavier/He), weights aren't scaled to keep $QK^\top$ variance at $1$ across varying $d_k$, so gradients vanish *before* the optimizer can shrink them. Moreover, explicit $\frac{1}{\sqrt{d_k}}$ keeps weight norms in the healthy regime for weight decay and mixed-precision training.
- *What happens if you use `-1e9` instead of `-inf` in FP16?* -> `-1e9` overflows FP16 (max representable magnitude is `65504`), turning into `-inf` or `NaN` depending on cast rules; PyTorch's `float("-inf")` or `torch.finfo(dtype).min` handles dtype safely.

**Trap:** Saying "dividing by $\sqrt{d_k}$ keeps scores in $[-1, 1]$" (incorrect—dot products aren't cosine similarity and aren't bounded to $[-1, 1]$; scaling restores **unit variance**).

### Q3 (Hard): Multi-Head Attention splits $d_{\text{model}}$ into $h$ heads of size $d_{\text{model}}/h$. Does this increase FLOPs or parameters compared to a 1-head attention of size $d_{\text{model}}$? Why don't we use 1 giant head or 512 tiny heads, and how do we change MHA when $n_{\text{kv}} < n_{\text{heads}}$?
**Answer:** Neither parameter count ($4 d_{\text{model}}^2$) nor attention FLOPs ($O(T^2 d_{\text{model}})$) change when splitting $d_{\text{model}}$ across $h$ heads, because $h \cdot d_k = d_{\text{model}}$. We avoid 1 giant head ($h=1$) because it collapses all attention into a single probability distribution per token—unable to simultaneously attend to local syntax, distant coreference, and punctuation. Conversely, using 512 tiny heads ($d_k = 8$) creates an extreme low-rank bottleneck inside each head's $Q_i K_i^\top$ dot product ($d_k \ll \text{rank needed}$), degrading matching expressiveness and lowering GPU Tensor Core tile efficiency (modern models fix $d_k = 64$ or $128$). Finally, when $n_{\text{kv}} < n_{\text{heads}}$ (GQA/MQA), $W_K$ and $W_V$ project to $n_{\text{kv}} \cdot d_k$ instead of $n_{\text{heads}} \cdot d_k$, shrinking KV cache memory by $n_{\text{heads}} / n_{\text{kv}}$ while keeping query heads rich.

**Cross-questions to expect:**
- *Notice in PyTorch MHA we do `.transpose(1, 2).contiguous().view(...)` before `W_o`. Why is `.contiguous()` needed and what does `W_o` actually compute?* -> `.transpose(1, 2)` changes tensor strides without moving memory, so `.view()` fails unless copied into contiguous layout (or `.reshape()` handles it). Conceptually, multiplying concatenated heads by $W^O$ computes a learned linear superposition $\sum_{i=1}^h \text{head}_i W_i^O$—each head writes into the shared $d_{\text{model}}$ residual stream.
- *Why do recent models use `bias=False` on `W_q, W_k, W_v, W_o` (unlike original Vaswani/GPT-2)?* -> Empirically, dropping biases in attention and FFN layers gives equal or better training stability and length extrapolation while simplifying Tensor Core kernels (note Qwen2 intentionally kept QKV biases to boost length extrapolation / attention sinks).

**Trap:** Answering that MHA multiplies compute by $h$. Because each head projects to $d_k = d_{\text{model}} / h$, total compute stays $O(T^2 d_{\text{model}})$ regardless of $h$.

---

## 7. Takeaways & Connections

- **Key Takeaways:**
  - Self-attention connects any two tokens in $O(1)$ path length in parallel, overcoming RNN sequential bottlenecks at the cost of $O(T^2 d)$ compute and $O(T^2)$ naive memory.
  - $\frac{1}{\sqrt{d_k}}$ scaling keeps pre-softmax variance at $1$, preventing softmax Jacobian collapse as $d_k$ grows.
  - Multi-Head Attention buys simultaneous multi-subspace relational patterns at the exact same projection/dot-product FLOPs as a single full-width head.
- **Next & Related Topics:**
  - Inside the complete block (Residual Stream, Pre-Norm, RMSNorm, SwiGLU, Parameter Counting): [Transformer Block Internals](./04-transformer-block-internals.md)
  - Injecting sequence order via RoPE & ALiBi: [Positional Encodings & Context Extension](./05-positional-encodings-and-context-extension.md)
  - Shrinking KV memory and eliminating the $O(T^2)$ HBM wall: [Memory-Efficient Attention & KV Cache](../09-model-architectures-and-families/02-memory-efficient-attention-and-kv-cache.md)
  - Encoder vs Decoder vs Encoder-Decoder masks in action: [BERT vs GPT vs T5](../09-model-architectures-and-families/01-bert-vs-gpt-vs-t5-architectures.md)
  - Hands-on PyTorch lab: [Lab 02: Attention, RoPE, GQA & KV Cache](../labs/02_attention_rope_gqa_kv_bert_gpt.py)
