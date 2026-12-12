---
module: "09 — Model Architectures & Families"
topic: "Memory-Efficient Attention & KV Cache"
subtopic: "KV Cache Math, MQA, GQA, DeepSeek MLA, and FlashAttention"
prerequisites: ["08-transformer-and-nlp-foundations/03-self-attention-and-multi-head-attention.md", "08-transformer-and-nlp-foundations/05-positional-encodings-and-context-extension.md"]
difficulty: "advanced"
tags: ["kv-cache", "mha", "mqa", "gqa", "mla", "deepseek", "flash-attention", "online-softmax"]
status: "unread"
---
# Memory-Efficient Attention & KV Cache (MQA, GQA, MLA, FlashAttention)

```mermaid
flowchart TB
    WALL["Two Attention Memory Walls"] --> W1["1. Decode KV Cache Wall (O(B * S * L) HBM)"]
    WALL --> W2["2. Prefill/Train Score Matrix Wall (O(N^2) HBM)"]

    W1 --> MHA["MHA: H KV heads<br/>(Max quality, 1x KV RAM)"]
    MHA --> GQA["GQA: G KV groups (e.g., 8/64)<br/>(4-8x smaller KV, <1% loss)"]
    GQA --> MQA["MQA: 1 KV head<br/>(H-x smaller KV, quality drop)"]
    MHA --> MLA["DeepSeek MLA: Low-rank c_KV + Decoupled k_rope<br/>(13-57x smaller KV via matrix absorption)"]

    W2 --> FA["FlashAttention (IO-Aware Tiling)<br/>Q, K, V blocks in fast SRAM + Online Softmax<br/>Never materializes N x N in HBM -> O(N) memory, 2-4x speedup"]
```

## 1. The Problem & Intuition

Vanilla Multi-Head Attention hits **two completely different hardware walls** across training/prefill versus autoregressive decoding:

1. **The Decode KV Cache Wall (Memory Capacity & Bandwidth):** Generating token $t+1$ requires attending to all keys and values $1 \dots t$. Without caching, every generated token forces recomputing $K, V$ for the entire prefix—turning $T$-token generation into $O(T^3)$ total compute! Caching $K_{1:t}, V_{1:t}$ reduces step compute to $O(t)$, **but** the cached tensors grow linearly with `batch_size * seq_len * layers`. At $B=64, S=32\text{K}$, KV cache swells past model weights themselves, turning single-token decode into a strictly **HBM-bandwidth-bound** crawl.
2. **The Prefill / Training $O(N^2)$ Matrix Wall (HBM Round-Trips):** Even when compute is parallel (prefill or training), naive PyTorch attention writes the full $N \times N$ matrix $S = QK^\top$ and $P = \text{softmax}(S)$ to slow GPU HBM, reading and writing $O(N^2)$ floats while Tensor Cores sit idle waiting on memory!

**MQA, GQA, and DeepSeek MLA** attack Wall #1 (shrinking stored KV bytes per token), while **FlashAttention** attacks Wall #2 (eliminating $O(N^2)$ HBM IO via tiled SRAM online softmax).

---

## 2. First-Principles Mechanics & Math

### 1. KV Cache Memory Formula & Capacity Math
Why do we cache $K$ and $V$ but **never $Q$**? At decode step $t$, we only need the *current* token's query $\mathbf{q}_t$ to score against all historical keys $\mathbf{k}_1 \dots \mathbf{k}_t$ and sum values $\mathbf{v}_1 \dots \mathbf{v}_t$. Past queries $\mathbf{q}_1 \dots \mathbf{q}_{t-1}$ are never reused.

For batch size $B$, sequence length $S$, $L$ layers, $n_{\text{kv}}$ KV heads per layer, head dimension $d_h$, and $b_{\text{dtype}}$ bytes per element ($2$ for FP16/BF16, $1$ for FP8/INT8):

$$\text{KV Cache Bytes} = 2 \times B \times S \times L \times n_{\text{kv}} \times d_h \times b_{\text{dtype}}$$

(The factor of $2$ accounts for storing both **Key** and **Value** tensors.)

**Why decode is memory-bandwidth bound:** During single-token decode ($T_{\text{new}} = 1$), each attention layer performs $O(B \cdot S \cdot n_h \cdot d_h)$ FLOPs while streaming the entire KV cache ($2 B S n_{\text{kv}} d_h b_{\text{dtype}}$ bytes) + weights from HBM. Arithmetic intensity ($\text{FLOPs / Byte}$) sits around $1\text{–}8$—orders of magnitude below modern GPU compute ridge points ($\sim 150\text{–}300\text{ FLOPs/Byte}$ on A100/H100). Therefore, **cutting KV bytes loaded directly speeds up token-to-token decode latency and unlocks larger concurrent batch sizes!**

### 2. MHA vs. MQA vs. GQA
Let $n_h$ be the number of Query heads:
- **MHA (Multi-Head Attention):** $n_{\text{kv}} = n_h$. Every query head has its own private $K_i, V_i$. Maximum expressiveness, $1\times$ baseline KV memory.
- **MQA (Multi-Query Attention — Shazeer 2019, PaLM, Falcon):** $n_{\text{kv}} = 1$. All $n_h$ query heads broadcast-attend to a **single** shared $K$ and $V$ head. Cuts KV memory by $n_h\times$, at a noticeable quality cost on complex retrieval/multi-hop tasks.
- **GQA (Grouped-Query Attention — Ainslie et al. 2023, Llama 2 70B, Llama 3, Mistral, Qwen):** Divides $n_h$ query heads into $G = n_{\text{kv}}$ groups (e.g., $G = 8$ groups of $8$ query heads for $n_h = 64$), sharing one $K, V$ head per group:
  $$\frac{\text{GQA KV}}{\text{MHA KV}} = \frac{n_{\text{kv}}}{n_h}$$
  Empirically recovers nearly $100\%$ of MHA quality (within $<1\%$, even supports "uptraining" existing MHA checkpoints by mean-pooling KV heads within each group) while cutting KV cache by $4\text{–}16\times$.

### 3. DeepSeek MLA (Multi-Head Latent Attention)
Even GQA stores $2 n_{\text{kv}} d_h$ floats per token per layer. **DeepSeek-V2 / V3** compress $K$ and $V$ jointly into a single low-rank latent vector $\mathbf{c}_t^{KV} \in \mathbb{R}^{d_c}$ where $d_c \ll n_h d_h$ (e.g., $d_c = 512$):

$$\mathbf{c}_t^{KV} = W^{DKV} \mathbf{h}_t, \qquad \mathbf{k}_t^C = W^{UK} \mathbf{c}_t^{KV}, \qquad \mathbf{v}_t^C = W^{UV} \mathbf{c}_t^{KV}$$

**The Weight-Absorption Trick:** At inference, notice that in the dot product without position rotation:

$$(\mathbf{q}_t^C)^\top \mathbf{k}_j^C = (\mathbf{h}_t^\top W^{Q \top}) (W^{UK} \mathbf{c}_j^{KV}) = \big(\mathbf{h}_t^\top (W^{Q \top} W^{UK})\big) \mathbf{c}_j^{KV}$$

We can **absorb $W^{UK}$ into $W^Q$** (and $W^{UV}$ into $W^O$), meaning we **never even materialize $\mathbf{k}_j^C$ or $\mathbf{v}_j^C$ during decode**—we cache *only* the compact $d_c$-dim latent $\mathbf{c}_j^{KV}$!

**Why RoPE breaks naive absorption & how Decoupled RoPE fixes it:**
If we applied RoPE directly to $\mathbf{k}_j^C = W^{UK} \mathbf{c}_j^{KV}$, the attention score becomes $\mathbf{q}_t^\top R_t^\top R_j W^{UK} \mathbf{c}_j^{KV} = \mathbf{q}_t^\top R_{j-t} W^{UK} \mathbf{c}_j^{KV}$. Because the position-dependent rotation matrix $R_{j-t}$ sits *between* $W^Q$ and $W^{UK}$, it **does not commute** past $W^{UK}$, blocking matrix absorption!

**DeepSeek's Solution (Decoupled RoPE):** Split attention head channels into a **content (`nope`)** part and a small shared **positional (`rope`)** part ($d_R = 64$):

$$\mathbf{k}_t^R = \text{RoPE}(W^{KR} \mathbf{h}_t) \in \mathbb{R}^{d_R} \text{ (shared across all heads)}, \qquad \mathbf{q}_{t, i}^R = \text{RoPE}(W_i^{QR} \mathbf{c}_t^Q) \in \mathbb{R}^{d_R}$$

$$\mathbf{q}_{t, i} = [\mathbf{q}_{t, i}^C;\; \mathbf{q}_{t, i}^R], \qquad \mathbf{k}_{j, i} = [\mathbf{k}_{j, i}^C;\; \mathbf{k}_j^R]$$

Only $[\mathbf{c}_t^{KV};\; \mathbf{k}_t^R]$ ($d_c + d_R = 512 + 64 = 576$ floats/layer/token) is written to the KV cache! Score = $(\mathbf{q}_t^C)^\top W^{UK} \mathbf{c}_j^{KV} + (\mathbf{q}_t^R)^\top \mathbf{k}_j^R$—preserving exact RoPE relative position while keeping matrix absorption intact and achieving up to **$13\text{–}57\times$ KV compression vs. MHA** with *better* accuracy than MHA!

| Attention Variant | KV Projections Stored per Token | Cache Floats / Token / Layer | Key-Value Expressiveness |
| :--- | :--- | :--- | :--- |
| **MHA** | $W_K, W_V \in \mathbb{R}^{d \times n_h d_h}$ | $2 n_h d_h$ | Full independent $K, V$ per head |
| **GQA ($G$ groups)** | $W_K, W_V \in \mathbb{R}^{d \times G d_h}$ | $2 G d_h$ | Shared $K, V$ across $n_h / G$ query heads |
| **MQA ($G=1$)** | $W_K, W_V \in \mathbb{R}^{d \times d_h}$ | $2 d_h$ | Single $K, V$ shared across all heads (quality drop) |
| **MLA (DeepSeek)** | $W^{DKV} \in \mathbb{R}^{d \times d_c},\; W^{KR} \in \mathbb{R}^{d \times d_R}$ | $d_c + d_R$ | Up-projected via $W^{UK}, W^{UV}$ to full $n_h$ distinct heads (absorbed at decode) |

### 4. FlashAttention: SRAM vs. HBM IO-Aware Tiling & Online Softmax
GPU memory forms a sharp hierarchy:
- **HBM (High Bandwidth Memory):** Huge ($40\text{–}192\text{ GB}$), slow bandwidth ($\sim 2\text{–}3.35\text{ TB/s}$ on A100/H100).
- **On-chip SRAM:** Tiny ($\sim 20\text{–}50\text{ MB}$ across SMs), ultra-fast ($\sim 19+\text{ TB/s}$).

Standard attention executes three separate kernel launches (`S = Q @ K.T` $\to$ write $N^2$ to HBM; `P = softmax(S)` $\to$ read $N^2$, write $N^2$ to HBM; `O = P @ V` $\to$ read $N^2$, write $Nd$ to HBM).

**FlashAttention (Dao et al. 2022–2024)** fuses the entire attention computation into **one tiled SRAM kernel** that computes **exact** attention without ever writing the $N \times N$ matrix to HBM:
1. Partition $Q$ into blocks $Q_i$ ($B_r \times d$) and $K, V$ into blocks $K_j, V_j$ ($B_c \times d$) sized to fit in SRAM.
2. Load $Q_i$ into SRAM; iterate over tiles $K_j, V_j$ inside SRAM.
3. Because standard softmax denominator $\sum_{k=1}^N e^{s_k - m}$ normally needs all columns at once, compute **Online Softmax** incrementally by tracking a running row max $m^{(j)}$ and running unnormalized sum $\ell^{(j)}$ across tiles:
   $$\tilde{m}_{ij} = \text{rowmax}(S_{ij}), \qquad m_{\text{new}} = \max(m_{\text{old}},\, \tilde{m}_{ij})$$
   $$\tilde{P}_{ij} = \exp(S_{ij} - \tilde{m}_{ij}), \qquad \tilde{\ell}_{ij} = \text{rowsum}(\tilde{P}_{ij})$$
   $$\ell_{\text{new}} = e^{m_{\text{old}} - m_{\text{new}}} \ell_{\text{old}} + e^{\tilde{m}_{ij} - m_{\text{new}}} \tilde{\ell}_{ij}$$
   $$O_{\text{new}} = \text{diag}(\ell_{\text{new}})^{-1} \left(\text{diag}(\ell_{\text{old}}) e^{m_{\text{old}} - m_{\text{new}}} O_{\text{old}} + e^{\tilde{m}_{ij} - m_{\text{new}}} \tilde{P}_{ij} V_j\right)$$
4. Write only final output $O_i$ and log-sum-exp statistics $(m_i, \ell_i)$ ($O(N)$ memory!) back to HBM. During backward pass, FlashAttention recomputes $S_{ij}, P_{ij}$ on-the-fly in SRAM using stored $(m, \ell)$—trading tiny extra FLOPs for massive HBM IO reduction.

**Complexity & Generations:**
- **HBM accesses:** Reduced from $\Theta(Nd + N^2)$ to $\Theta(N^2 d^2 / M_{\text{SRAM}})$ (often $10\times$ fewer HBM bytes moved!).
- **Memory:** $O(N^2) \to \mathbf{O(N)}$ (exact mathematical output, **2–4$\times$ wall-clock speedup**).
- **FA-1 $\to$ FA-2 $\to$ FA-3:** FA-2 swaps loop order (parallelizes over sequence blocks & reduces non-matmul FLOPs, $2\times$ faster); FA-3 exploits H100 asynchronous WGMMA tensor cores + warp specialization + **FP8** support.

---

## 3. Worked Numerical Example

### Part A: KV Cache Capacity Math (Llama-3 70B on 80GB GPUs)
Specs: $L = 80$ layers, $n_h = 64$ query heads, $d_h = 128$, BF16 ($b = 2\text{ bytes}$), context $S = 8{,}192$:
- **Hypothetical MHA ($n_{\text{kv}} = 64$):**
  $$\text{Bytes/token} = 2 \times 80 \times 64 \times 128 \times 2 = \mathbf{2{,}621{,}440\text{ B} = 2.50\text{ MiB/token}}$$
  At $S = 8{,}192$: $8{,}192 \times 2.50\text{ MiB} = \mathbf{20.0\text{ GiB per single request}}$! (Across $4\times 80\text{GB}$ H100s holding $140\text{ GB}$ weights, only $180\text{ GB}$ remains $\implies$ max batch size $= 9$ requests!).
- **Actual Llama-3 70B GQA ($n_{\text{kv}} = 8$):**
  $$\text{Bytes/token} = 2 \times 80 \times 8 \times 128 \times 2 = \mathbf{327{,}680\text{ B} = 320\text{ KiB/token}}$$
  At $S = 8{,}192$: $\mathbf{2.50\text{ GiB per request}}$ (**$8\times$ smaller**, jumping max batch size from $9 \to \mathbf{72}$!).
- **DeepSeek-V2/V3 MLA Equivalent ($L = 60, n_h = 128, d_h = 128, d_c = 512, d_R = 64$, BF16):**
  MHA would cost $2 \times 60 \times 128 \times 128 \times 2 = 3.93\text{ MB/token}$.
  MLA caches only $512 + 64 = 576$ floats/layer/token:
  $$60 \times 576 \times 2 = \mathbf{69{,}120\text{ B} = 67.5\text{ KiB/token}}$$
  ($\mathbf{56.9\times}$ smaller than MHA, or equivalent to GQA with just $2.25$ KV heads!).

### Part B: Online Softmax Numerical Verification
Suppose one query row sees 4 keys split into 2 SRAM tiles, with scores $\mathbf{s}_1 = [1.0, 3.0]$ and $\mathbf{s}_2 = [2.0, 4.0]$ and scalar values $v = [10, 20, 30, 40]^\top$:
1. **Global Reference:** $\max = 4.0$, $\mathbf{s} - 4 = [-3, -1, -2, 0]$, $e^{\mathbf{s}-4} = [0.04979, 0.36788, 0.13534, 1.00000]$, sum $= 1.55300$.
   Output $O = \frac{0.04979(10) + 0.36788(20) + 0.13534(30) + 1.0(40)}{1.55300} = \frac{51.9157}{1.55300} = \mathbf{33.429}$.
2. **Online Softmax Tile 1 ($\mathbf{s}_1 = [1, 3]$):**
   $m_1 = 3.0$, $\tilde{P}_1 = [e^{-2}, 1] = [0.13534, 1.0]$, $\ell_1 = 1.13534$.
   $O_1 = \frac{0.13534(10) + 1.0(20)}{1.13534} = \frac{21.3534}{1.13534} = 18.8080$.
3. **Online Softmax Tile 2 ($\mathbf{s}_2 = [2, 4]$):**
   $\tilde{m}_2 = 4.0 \implies m_2 = \max(3.0, 4.0) = 4.0$.
   $\tilde{P}_2 = [e^{-2}, 1] = [0.13534, 1.0]$, $\tilde{\ell}_2 = 1.13534$.
   $\ell_2 = e^{3-4}(1.13534) + e^{4-4}(1.13534) = 0.36788(1.13534) + 1.13534 = 0.41767 + 1.13534 = \mathbf{1.55300}$.
   $O_2 = \frac{1.13534 \cdot e^{-1} \cdot (18.8080) + 0.13534(30) + 1.0(40)}{1.55300} = \frac{7.8555 + 4.0602 + 40.0}{1.55300} = \frac{51.9157}{1.55300} = \mathbf{33.429}$! Exact match without ever holding all 4 scores in memory at once!

---

## 4. Minimal Code Pattern

```python
from __future__ import annotations
import torch
import torch.nn as nn
import torch.nn.functional as F


def sdpa_with_kv_cache(
    q: torch.Tensor, k: torch.Tensor, v: torch.Tensor, past_len: int
) -> torch.Tensor:
    """Exact causal SDPA for prefill (past=0), chunked prefill (T>1, past>0), and decode (T=1)."""
    T_q = q.shape[2]
    total_len = k.shape[2]
    if T_q == 1:
        return F.scaled_dot_product_attention(q, k, v, is_causal=False)
    if past_len == 0:
        return F.scaled_dot_product_attention(q, k, v, is_causal=True)
    # Query row i (0 <= i < T_q) attends to keys 0 <= j <= past_len + i
    causal_mask = torch.tril(
        torch.ones(T_q, total_len, dtype=torch.bool, device=q.device), diagonal=past_len
    )
    return F.scaled_dot_product_attention(q, k, v, attn_mask=causal_mask)


class GroupedQueryAttentionWithCache(nn.Module):
    def __init__(self, d_model: int, n_heads: int, n_kv_heads: int):
        super().__init__()
        assert n_heads % n_kv_heads == 0
        self.n_heads = n_heads
        self.n_kv_heads = n_kv_heads
        self.n_rep = n_heads // n_kv_heads
        self.d_head = d_model // n_heads

        self.wq = nn.Linear(d_model, n_heads * self.d_head, bias=False)
        self.wk = nn.Linear(d_model, n_kv_heads * self.d_head, bias=False)
        self.wv = nn.Linear(d_model, n_kv_heads * self.d_head, bias=False)
        self.wo = nn.Linear(n_heads * self.d_head, d_model, bias=False)

    def forward(self, x: torch.Tensor, kv_cache: tuple[torch.Tensor, torch.Tensor] | None = None):
        B, T, _ = x.shape
        past_len = 0 if kv_cache is None else kv_cache[0].shape[2]
        q = self.wq(x).view(B, T, self.n_heads, self.d_head).transpose(1, 2)
        k = self.wk(x).view(B, T, self.n_kv_heads, self.d_head).transpose(1, 2)
        v = self.wv(x).view(B, T, self.n_kv_heads, self.d_head).transpose(1, 2)

        if kv_cache is not None:
            k = torch.cat([kv_cache[0], k], dim=2)  # append along sequence axis
            v = torch.cat([kv_cache[1], v], dim=2)
        updated_cache = (k, v)  # store ONLY n_kv_heads (not repeated!)

        # PyTorch 2.2+ SDPA supports enable_gqa=True natively without repeating K/V in memory;
        # manual expand shown for clarity across all versions:
        k_exp = k.repeat_interleave(self.n_rep, dim=1)
        v_exp = v.repeat_interleave(self.n_rep, dim=1)
        out = sdpa_with_kv_cache(q, k_exp, v_exp, past_len=past_len)
        return self.wo(out.transpose(1, 2).contiguous().view(B, T, -1)), updated_cache


class SimplifiedMLA(nn.Module):
    """DeepSeek-style Multi-Head Latent Attention with decoupled RoPE key."""

    def __init__(self, d_model: int, n_heads: int, d_c: int, d_rope: int):
        super().__init__()
        self.n_heads = n_heads
        self.d_nope = (d_model // n_heads) - d_rope
        self.d_c = d_c
        self.d_rope = d_rope

        self.w_dkv = nn.Linear(d_model, d_c, bias=False)
        self.w_kr = nn.Linear(d_model, d_rope, bias=False)  # shared RoPE key
        self.w_uk = nn.Linear(d_c, n_heads * self.d_nope, bias=False)
        self.w_uv = nn.Linear(d_c, n_heads * self.d_nope, bias=False)
        self.w_q = nn.Linear(d_model, n_heads * (self.d_nope + d_rope), bias=False)
        self.w_o = nn.Linear(n_heads * self.d_nope, d_model, bias=False)

    def forward(self, x: torch.Tensor, kv_cache: tuple[torch.Tensor, torch.Tensor] | None = None):
        B, T, _ = x.shape
        past_len = 0 if kv_cache is None else kv_cache[0].shape[1]
        c_kv = self.w_dkv(x)  # (B, T, d_c)  <-- ONLY compressed latent + k_rope are cached!
        k_rope = self.w_kr(x)  # (B, T, d_rope) — apply RoPE here in full implementation
        if kv_cache is not None:
            c_kv = torch.cat([kv_cache[0], c_kv], dim=1)
            k_rope = torch.cat([kv_cache[1], k_rope], dim=1)

        S = c_kv.shape[1]
        k_nope = self.w_uk(c_kv).view(B, S, self.n_heads, self.d_nope).transpose(1, 2)
        v = self.w_uv(c_kv).view(B, S, self.n_heads, self.d_nope).transpose(1, 2)
        k_r_exp = k_rope[:, None, :, :].expand(B, self.n_heads, S, self.d_rope)
        k = torch.cat([k_nope, k_r_exp], dim=-1)
        q = self.w_q(x).view(B, T, self.n_heads, self.d_nope + self.d_rope).transpose(1, 2)

        out = sdpa_with_kv_cache(q, k, v, past_len=past_len)
        return self.w_o(out.transpose(1, 2).contiguous().view(B, T, -1)), (c_kv, k_rope)


if __name__ == "__main__":
    torch.manual_seed(0)
    x = torch.randn(2, 10, 64)
    gqa = GroupedQueryAttentionWithCache(d_model=64, n_heads=8, n_kv_heads=2)
    y_full, _ = gqa(x)
    y_p1, cache = gqa(x[:, :4])
    y_p2, cache = gqa(x[:, 4:9], kv_cache=cache)  # chunked prefill (T=5, past_len=4)
    y_p3, _ = gqa(x[:, 9:], kv_cache=cache)       # single-token decode (T=1, past_len=9)
    assert torch.allclose(y_full, torch.cat([y_p1, y_p2, y_p3], dim=1), atol=1e-5)

    mla = SimplifiedMLA(d_model=64, n_heads=4, d_c=16, d_rope=4)
    m_full, _ = mla(x)
    m_p1, m_cache = mla(x[:, :6])
    m_p2, _ = mla(x[:, 6:], kv_cache=m_cache)
    assert torch.allclose(m_full, torch.cat([m_p1, m_p2], dim=1), atol=1e-5)
    print("Verified: GQA & MLA chunked-prefill + decode match full attention!")
```

See [Lab 02: Attention, RoPE, GQA & KV Cache](../labs/02_attention_rope_gqa_kv_bert_gpt.py) to benchmark KV cache speedups and GQA memory savings live.

---

## 5. Failure Modes, Tradeoffs & Production Reality

| Mechanism | KV Bytes/Token/Layer | Prefill Memory | Quality vs MHA | Serving Compatibility & Gotchas |
| :--- | :--- | :--- | :--- | :--- |
| **MHA** | $2 n_h d_h b$ | $O(N^2)$ (or $O(N)$ w/ FA) | Baseline (best) | Fails at long ctx / high batch due to KV RAM |
| **GQA** ($G$ groups) | $2 G d_h b$ | Same | $<1\%$ gap ($G \ge 4$) | Universal standard (Llama 3, Qwen, Mistral) |
| **MQA** ($G=1$) | $2 d_h b$ | Same | Noticeable drop on multi-hop | Rare in new 2024–2025 models; beaten by GQA/MLA |
| **MLA** (DeepSeek) | $(d_c + d_R) b$ | Same | Often **beats** MHA | Weight absorption requires custom kernels; incompatible w/ naive TP splitting of `W_UK` without duplicating |
| **FlashAttention** | Orthogonal (same KV) | **$O(N)$ exact** | Identical (FP rounding) | Requires Ampere+ GPUs (SM80+) & specific head dims ($\le 256$) |

### What Breaks First in Production
1. **GQA is a pretraining/uptraining architectural choice, not a serving toggle:** You cannot switch a pretrained MHA model into GQA in vLLM at deploy time; at serving time your remaining levers are **PagedAttention**, **KV quantization (`FP8`/`INT8`)**, and **prefix caching**.
2. **Pre-allocating contiguous KV buffers causes 60–80% RAM waste:** Solved by **PagedAttention** (fixed 16-token virtual KV pages).
3. **KV quantization (`INT8`/`FP8`) degrades extreme long contexts:** Quantization noise accumulates across 100K+ keys—where you need long-context retrieval accuracy most, aggressive `INT4` KV quantization hurts needle recall first.
4. **Misunderstanding FlashAttention:** FlashAttention does **not** make prefill $O(N)$ FLOPs! At $128\text{K}$ tokens, $O(N^2)$ compute still takes seconds—FlashAttention simply stops you from hitting OOM on the attention matrix and feeds the Tensor Cores instead of stalling on HBM bandwidth.

---

## 6. Interview Angles

### Q1 (Easy): Why do we cache $K$ and $V$ during generation, why don't we cache $Q$, and how does GQA shrink that cache?
**Answer:** During autoregressive generation, past tokens' Keys and Values depend only on preceding tokens (under causal masking), so they never change once computed. Caching $K$ and $V$ prevents recomputing the whole prefix from scratch at each token, dropping step compute from $O(t^2)$ to $O(t)$. We never cache $Q$ because only the *new* token's query vector $\mathbf{q}_t$ is needed to attend over cached history. **GQA** shrinks the KV cache by grouping the $n_h$ query heads into $G$ groups ($G \ll n_h$) where each group shares one $K$ and one $V$ projection—cutting KV cache memory by $n_h / G$ (e.g., $8\times$ in Llama 3 70B with $64$ Q heads and $8$ KV heads) while keeping query head diversity intact.

**Cross-questions to expect:**
- *During prefill vs decode, which phase benefits from the KV cache?* -> Prefill *populates* the KV cache in parallel; **decode** consumes and appends to it!
- *Why did GQA mostly replace MQA?* -> MQA ($1$ KV head) saves slightly more RAM than GQA-8 but loses accuracy on diverse attention tasks (multi-hop reasoning, code); GQA-8 recovers almost all MHA accuracy while still giving an $8\times$ memory win.

**Trap:** Thinking GQA reduces attention FLOPs. During decode, each query head still attends to all $n_h$ attention patterns (broadcasting the shared KV head); GQA reduces **weight parameters in $W_K/W_V$ and HBM KV-cache bytes**, which speeds up memory-bound decode without changing attention FLOPs!

### Q2 (Medium): FlashAttention uses the exact same $O(N^2 d)$ FLOPs (and slightly more in backward due to recomputation) as naive attention. How is it 2–4$\times$ faster and $O(N)$ memory?
**Answer:** Naive attention is **memory-bandwidth bound**, not FLOP-bound: it materializes the giant $N \times N$ score and probability matrices in slow GPU HBM, forcing SMs to sit idle during multiple $O(N^2)$ HBM read/write round-trips. FlashAttention uses **tiling** to keep blocks of $Q, K, V$ inside ultra-fast on-chip SRAM (~19 TB/s vs ~3 TB/s HBM) and computes **exact softmax across tiles via Online Softmax** (maintaining running max $m$ and normalizer $\ell$ to rescale partial outputs). Because the $N \times N$ matrix is never written to HBM, memory drops from $O(N^2)$ to $O(N)$ and HBM IO drops by $\sim 10\times$, unlocking Tensor Core utilization and $2\text{–}4\times$ wall-clock speedups.

**Cross-questions to expect:**
- *Why can't we just store the $N \times N$ matrix during forward and use FlashAttention only in backward?* -> Storing the $N \times N$ tensor breaks the $O(N)$ memory win; instead, FlashAttention stores only the $O(N)$ vector statistics $(m, \ell)$ and cheaply recomputes the tile scores inside SRAM during the backward pass.
- *Does FlashAttention help single-token decode latency at short contexts?* -> Not much—during single-token decode $T_q = 1$, so the score matrix is only $1 \times S$, not $N \times N$! For decode, **FlashDecoding** (splitting the KV cache across $S$ in parallel across threadblocks) provides the speedup.

**Trap:** Claiming FlashAttention is an approximation (like sparse/linear attention) or reduces $O(N^2)$ FLOPs to $O(N)$. It computes **exact** attention (identical up to floating-point order of summation) and remains $O(N^2 d)$ in FLOPs.

### Q3 (Hard): Explain DeepSeek's Multi-Head Latent Attention (MLA). Why does standard RoPE block low-rank weight absorption, and how does Decoupled RoPE solve it?
**Answer:** MLA compresses both $K$ and $V$ into a single shared low-rank latent vector $\mathbf{c}_t^{KV} = W^{DKV}\mathbf{h}_t \in \mathbb{R}^{d_c}$ ($d_c = 512$), storing only $\mathbf{c}_t^{KV}$ in the KV cache instead of $2 n_h d_h$ values. At decode, the up-projection $W^{UK}$ can normally be multiplied offline into $W^Q$ ($\mathbf{q}_t^\top W^{UK} \mathbf{c}_j^{KV}$) so full $K$ tensors never hit HBM. **However**, RoPE inserts a position-dependent rotation matrix $R_{j-t}$ between $W^Q$ and $W^{UK}$, which does *not* commute past $W^{UK}$—blocking weight absorption and forcing you to decompress all cached $\mathbf{c}_j^{KV}$ into massive full-head $K$ matrices! DeepSeek solves this via **Decoupled RoPE**: each key/query splits into an unrotated content vector (`nope`, generated from $\mathbf{c}^{KV}$ with full weight absorption) plus a small dedicated RoPE vector (`k_rope`, $d_R=64$, shared across heads). You cache $[\mathbf{c}_t^{KV};\, \mathbf{k}_t^R]$, preserving RoPE relative position while cutting DeepSeek-V2/V3 KV cache by $13\text{–}57\times$ vs MHA!

**Cross-questions to expect:**
- *Why does DeepSeek's MLA outperform GQA in modeling accuracy despite storing even fewer bytes per token?* -> Because during training and prefill, up-projecting $\mathbf{c}^{KV}$ via $W^{UK}, W^{UV}$ produces distinct, expressive rank-$d_c$ Keys and Values for all $128$ heads, whereas GQA forces 8–16 heads to use identical $K, V$ vectors!
- *What serving/Tensor-Parallelism complication does MLA introduce?* -> During weight absorption, $W^{UK}$ and $W^{UV}$ are absorbed per head into $W^Q$ and $W^O$, increasing per-token compute FLOPs during prefill/decode slightly and requiring MLA-aware KV paging kernels (like FlashMLA / SGLang / vLLM MLA backends) so Tensor Parallel GPUs don't redundantly store or duplicate the shared latent cache poorly.

**Trap:** Saying MLA simply runs PCA/quantization on GQA's KV cache post-hoc. MLA is a **trained architectural low-rank projection** with decoupled RoPE that must be trained from scratch.

---

## 7. Takeaways & Connections

- **Key Takeaways:**
  - KV cache size ($2 \cdot B \cdot S \cdot L \cdot n_{\text{kv}} \cdot d_h \cdot b$) makes decode **HBM-bandwidth bound**; **GQA** ($4\text{–}8\times$ reduction) and **DeepSeek MLA** ($13\text{–}57\times$ reduction via low-rank latent + decoupled RoPE) solve it architecturally.
  - **FlashAttention** uses SRAM tiling + Online Softmax to avoid materializing the $N \times N$ score matrix in HBM, achieving $O(N)$ memory and $2\text{–}4\times$ faster exact attention.
- **Next & Related Topics:**
  - Roofline analysis of Prefill vs Decode: [Inference Physics (Prefill, Decode & Roofline)](../12-inference-serving-and-ai-infra/01-inference-physics-prefill-decode-and-roofline.md)
  - OS-style KV virtual memory & continuous batching: [Serving Engines, PagedAttention & Batching](../12-inference-serving-and-ai-infra/02-serving-engines-paged-attention-and-batching.md)
  - KV Cache Quantization (`FP8`/`INT8`): [Quantization & Model Compression](../12-inference-serving-and-ai-infra/04-quantization-and-model-compression.md)
  - Hands-on benchmark of GQA, RoPE & KV Cache: [Lab 02: Attention, RoPE, GQA & KV Cache](../labs/02_attention_rope_gqa_kv_bert_gpt.py)
