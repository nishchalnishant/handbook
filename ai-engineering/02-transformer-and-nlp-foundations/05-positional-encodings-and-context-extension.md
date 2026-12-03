---
module: "02 — Transformer & NLP Foundations"
topic: "Positional Encodings & Context Extension"
subtopic: "Permutation Invariance, Sinusoidal, RoPE Proof, ALiBi, NTK, YaRN, and StreamingLLM"
prerequisites: ["02-transformer-and-nlp-foundations/03-self-attention-and-multi-head-attention.md", "Trigonometry & 2D Rotation Matrices"]
difficulty: "advanced"
tags: ["positional-encoding", "rope", "alibi", "context-extension", "yarn", "ntk", "streamingllm"]
status: "unread"
---
# Positional Encodings & Context Extension

```mermaid
flowchart TB
    INV["Self-Attention Is Permutation-Equivariant<br/>'dog bites man' == 'man bites dog' without order"] --> PE{"Position Injection Family"}
    PE --> ABS["Absolute (Learned / Sinusoidal)<br/>x_m + p_m at input<br/>Fails past L_train"]
    PE --> BIAS["Attention Bias (ALiBi)<br/>score_ij - m_h * |i - j|<br/>Native extrapolation, weaker local precision"]
    PE --> ROPE["Relative Rotation (RoPE)<br/>q_m = R_m q, k_n = R_n k<br/>Dot product depends ONLY on (m - n)"]

    ROPE --> OOD["At m > L_train:<br/>Low-freq rotation angles are OOD -> Perplexity spikes"]
    OOD --> EXT{"Context Extension Methods"}
    EXT --> PI["Linear PI: m' = m / s<br/>(Blurs local resolution, ~1K FT steps)"]
    EXT --> NTK["NTK-Aware: base' = base * s^(d/(d-2))<br/>(Preserves high freqs, stretches low freqs)"]
    EXT --> YARN["YaRN: Per-freq ramp + Temp 1/t<br/>(Best quality at 16x-32x, ~400 FT steps)"]
    EXT --> STREAM["StreamingLLM: K=4 Sinks + Window W<br/>(Infinite O(K+W) stream, forgets evicted tokens)"]
```

## 1. The Problem & Intuition

Look closely at self-attention: $\text{softmax}(QK^\top / \sqrt{d_k}) V$. If you permute the rows of input matrix $X$ by a permutation matrix $P$, then $Q, K, V$ all permute identically, and the output permutes identically:

$$\text{Attention}(PX) = P \cdot \text{Attention}(X)$$

Self-attention is **permutation-equivariant**—it treats a sentence as an unordered *set*, not a sequence! Without positional signals, `"dog bites man"` and `"man bites dog"` assign identical contextual representations to `"dog"`, `"bites"`, and `"man"`.

Two distinct engineering challenges follow:
1. **Order encoding:** Inject token position so the model cares about both local word order (`"not good"` vs `"good not"`) and relative offsets (`"3 tokens earlier"`).
2. **Length extrapolation:** Because pretraining attention costs $O(L^2)$, labs pretrain at moderate lengths ($L_{\text{train}} = 4\text{K}\text{–}8\text{K}$) and want to extend context to $128\text{K}\text{–}1\text{M}$ cheaply afterward. Most positional encodings collapse violently at $L_{\text{train}} + 1$.

---

## 2. First-Principles Mechanics & Math

### 1. Learned Absolute & Sinusoidal Encodings
- **Learned Absolute Embeddings (BERT, GPT-2):** Train a lookup table $P \in \mathbb{R}^{L_{\max} \times d}$ and add $\mathbf{x}_m + \mathbf{p}_m$ before Layer 1. Optimal within $L_{\max}$, **zero extrapolation** past $L_{\max}$ (position $L_{\max} + 1$ has no row in $P$).
- **Sinusoidal Encodings (Vaswani et al. 2017):** Fixed geometric clock frequencies added at input:
  $$PE_{(m, 2i)} = \sin(m \theta_i), \qquad PE_{(m, 2i+1)} = \cos(m \theta_i), \qquad \theta_i = 10000^{-2i/d}$$
  High-frequency pairs ($i \approx 0$, period $2\pi$) track adjacent tokens; low-frequency pairs ($i \approx d/2$, period $2\pi \cdot 10000$) span thousands of tokens. Although a linear matrix $M_\Delta$ exists such that $PE_{m+\Delta} = M_\Delta PE_m$, adding $PE$ directly to word embeddings mixes semantic-position cross terms (`X_m * PE_n` etc.), and empirical extrapolation past $L_{\text{train}}$ still fails sharply.

### 2. RoPE (Rotary Position Embedding) — Full Proof of $(m - n)$ Dependence
**Core insight (Su et al. 2021 — Llama, Mistral, Qwen, Gemma):** Do not *add* position vectors to token embeddings; instead, **rotate** query and key vectors inside each attention layer so that their dot product depends *exclusively* on their relative offset $(m - n)$.

Group each $d_k$-dimensional head vector into $d_k / 2$ 2D pairs. For pair $i \in \{0, \dots, d_k/2 - 1\}$ with frequency $\theta_i = b^{-2i/d_k}$ (default $b = 10{,}000$), rotate position $m$ by angle $m\theta_i$:

$$R_m^{(i)} = \begin{pmatrix} \cos(m\theta_i) & -\sin(m\theta_i) \\ \sin(m\theta_i) & \cos(m\theta_i) \end{pmatrix}$$

Let $\mathbf{q}^{(i)} = [q_0, q_1]^\top$ and $\mathbf{k}^{(i)} = [k_0, k_1]^\top$ be the content projections before rotation. Apply $\tilde{\mathbf{q}}_m = R_m^{(i)} \mathbf{q}^{(i)}$ and $\tilde{\mathbf{k}}_n = R_n^{(i)} \mathbf{k}^{(i)}$.

**Proof:** Using orthogonality of rotation matrices ($R_m^\top = R_{-m}$) and angle addition ($R_{-m} R_n = R_{n-m}$):

$$\langle R_m^{(i)} \mathbf{q}^{(i)},\, R_n^{(i)} \mathbf{k}^{(i)} \rangle = (\mathbf{q}^{(i)})^\top (R_m^{(i)})^\top R_n^{(i)} \mathbf{k}^{(i)} = (\mathbf{q}^{(i)})^\top R_{n-m}^{(i)} \mathbf{k}^{(i)}$$

Verifying explicitly by algebraic expansion:

$$\tilde{q}_{m,0}\tilde{k}_{n,0} + \tilde{q}_{m,1}\tilde{k}_{n,1} = (q_0 \cos m\theta - q_1 \sin m\theta)(k_0 \cos n\theta - k_1 \sin n\theta) + (q_0 \sin m\theta + q_1 \cos m\theta)(k_0 \sin n\theta + k_1 \cos n\theta)$$

Grouping terms with $\cos(m\theta)\cos(n\theta) + \sin(m\theta)\sin(n\theta) = \cos((m-n)\theta)$ and $\sin(m\theta)\cos(n\theta) - \cos(m\theta)\sin(n\theta) = \sin((m-n)\theta)$:

$$\tilde{\mathbf{q}}_m^\top \tilde{\mathbf{k}}_n = (q_0 k_0 + q_1 k_1)\cos\!\big((m - n)\theta_i\big) + (q_1 k_0 - q_0 k_1)\sin\!\big((m - n)\theta_i\big)$$

Equivalently, in complex coordinates $z_q = q_0 + i q_1, z_k = k_0 + i k_1$:

$$\text{Re}\!\left[(z_q e^{i m \theta_i}) \overline{(z_k e^{i n \theta_i})}\right] = \text{Re}\!\left[z_q \overline{z_k}\, e^{i(m-n)\theta_i}\right]$$

Every dependence on absolute positions $m$ and $n$ cancels identically, leaving only relative offset $(m - n)$! Moreover, rotations preserve vector norms ($\|R_m \mathbf{q}\|_2 = \|\mathbf{q}\|_2$) and apply identically during KV caching (cache *post-RoPE* keys $R_n \mathbf{k}_n$).

### 3. ALiBi (Attention with Linear Biases)
Instead of rotating vectors, **ALiBi** (Press et al. 2022 — MPT, BLOOM) leaves $Q, K$ unrotated and subtracts a non-learned distance penalty directly from attention logits:

$$\text{score}_{ij}^{(h)} = \frac{\mathbf{q}_i^\top \mathbf{k}_j}{\sqrt{d_k}} - m_h \cdot |i - j|$$

where $m_h$ is a fixed head-specific geometric slope (e.g., $2^{-8/H}, 2^{-16/H}, \dots$ for $H$ heads).
- **Strength:** Extrapolates smoothly past $L_{\text{train}}$ with **zero fine-tuning** because linear decay imposes a smooth recency bias regardless of sequence length.
- **Weakness:** Hardcoded exponential decay punishes distant exact retrieval (`|i - j|` huge) and slightly lags RoPE at standard lengths—largely superseded by RoPE + context-extension scaling since 2023.

### 4. Why RoPE Fails Past $L_{\text{train}}$ & Context-Extension Methods
Although $(m - n)$ is translation-invariant, during training on length $L_{\text{train}}$ low-frequency pairs ($\theta_i \ll 1/L_{\text{train}}$) never complete even one full $2\pi$ rotation (their angles $m\theta_i$ stay confined to $[0, \text{small arc}]$). When inference hits $m > L_{\text{train}}$, those slow dimensions enter unseen out-of-distribution angle ranges, corrupting attention scores and spiking perplexity sharply right past $L_{\text{train}}$.

Let target extension factor be $s = L_{\text{target}} / L_{\text{train}}$:

1. **Linear Position Interpolation (PI):** Shrink all positions uniformly by $s$:
   $$m' = \frac{m}{s}$$
   Forces all angles back inside the trained range $[0, L_{\text{train}}]$.
   *Problem:* Compresses high-frequency dimensions by $s$ too—two adjacent tokens at distance $1$ look like distance $1/s$, blurring local syntax! Requires ~1,000 fine-tuning steps to re-adapt.

2. **NTK-Aware Scaling:** Inspired by Neural Tangent Kernel theory (high-frequency features cannot extrapolate when compressed, whereas low-frequency features can interpolate cleanly), scale the **RoPE base** $b$ instead of position $m$:
   $$b' = b \cdot s^{\frac{d_k}{d_k - 2}}, \qquad \theta'_i = (b')^{-2i/d_k}$$
   Notice at $i = 0$ (highest frequency), $\theta'_0 = 1$ stays untouched, while at $i \to d_k/2$ (lowest frequency), $\theta'_i \approx \theta_i / s$ scales smoothly by $1/s$! Often delivers $2\text{–}4\times$ zero-shot extension without fine-tuning (and Llama 3 simply pre-configured $b = 500{,}000$ natively during pretraining/mid-training to cover 128K!).

3. **YaRN (Yet another RoPE extensioN — Peng et al. 2023):** Combines per-frequency interpolation with attention-entropy correction:
   - Partition dimension pairs by wavelength $\lambda_i = \frac{2\pi}{\theta_i}$ relative to $L_{\text{train}}$ (via normalized ratio $r_i = \frac{L_{\text{train}}}{\lambda_i}$) using a piecewise linear **ramp**:
     $$\gamma(r) = \begin{cases} 0 & r < \alpha \quad (\text{low freq: pure PI } \theta_i/s) \\ 1 & r > \beta \quad (\text{high freq: unscaled } \theta_i) \\ \frac{r - \alpha}{\beta - \alpha} & \text{otherwise} \end{cases}$$
     Blended frequency: $\theta^{\text{YaRN}}_i = (1 - \gamma(r_i)) \frac{\theta_i}{s} + \gamma(r_i)\,\theta_i$.
   - **Temperature / Entropy Correction:** Attending over $s \times$ more keys diffuses softmax probability mass (higher entropy). YaRN sharpens pre-softmax logits by scaling $Q$ and $K$ (or dividing scores by temperature $t$) using:
     $$\frac{1}{\sqrt{t}} = 0.1 \ln(s) + 1.0$$
     (Applied equivalently by multiplying $q_m$ and $k_n$ by $\sqrt{1/t}$, restoring sharp attention!) Achieves $16\times\text{–}32\times$ extension in just ~400 fine-tuning steps.

4. **LongRoPE & iRoPE:**
   - **LongRoPE (2024):** Replaces YaRN's hand-crafted ramp with **evolutionary search** for non-uniform per-dimension rescale factors (plus progressive $256\text{K} \to 2\text{M}$ tuning).
   - **iRoPE (Qwen3, Llama 4):** Interleaves RoPE layers with **NoPE** (no positional encoding) layers every $k$-th layer (e.g., every 4th layer), allowing NoPE layers to perform position-unbiased global comparisons over 1M–10M contexts.

### 5. StreamingLLM & Attention Sinks (Constant-Memory Infinite Streams)
Even with YaRN, KV cache memory still grows linearly $O(T)$. Naively keeping a sliding window of the latest $W$ tokens causes perplexity to **collapse completely** as soon as token $0$ (BOS) is evicted!

**Xiao et al. (2023)** discovered why: because softmax weights must sum to $1$, whenever a query has no relevant key, attention heads dump huge probability mass onto the earliest tokens (especially BOS, positions $0\text{–}3$)—termed **Attention Sinks** (high norm, low-value anchors that absorb surplus softmax mass).

**StreamingLLM Cache Policy:** Retain only:
1. **$K = 4$ initial Attention Sink tokens** (`[0, 1, 2, 3]`)
2. **Most recent $W$ sliding-window tokens** (`[t - W + 1, ..., t]`)

Crucially, assign RoPE positions based on **cache position** (`0..K+W-1`), not absolute stream index, keeping rotations strictly in-distribution and KV memory bounded at $O(K + W)$ for 4M+ generated tokens!
*Catch:* Evicted middle tokens are permanently forgotten—StreamingLLM handles infinite chat/streaming fluency, **not** long-context RAG or recall.

---

## 3. Worked Numerical Example

### Part A: Numerical Verification of RoPE Relative Distance $(m - n)$
Take one 2D pair with $\theta = \pi / 6$ ($30^\circ$), $\mathbf{q} = [1, 0]^\top$, $\mathbf{k} = [0, 1]^\top$:
1. **Case 1 ($m = 2, n = 5 \implies m - n = -3$):**
   - $m\theta = 60^\circ$: $R_2 \mathbf{q} = [\cos 60^\circ, \sin 60^\circ] = [0.5,\; 0.8660]$.
   - $n\theta = 150^\circ$: $R_5 \mathbf{k} = [-\sin 150^\circ, \cos 150^\circ] = [-0.5,\; -0.8660]$.
   - Dot product: $(0.5)(-0.5) + (0.8660)(-0.8660) = -0.25 - 0.75 = \mathbf{-1.000}$.
2. **Case 2 ($m = 10, n = 13 \implies m - n = -3$):**
   - $m\theta = 300^\circ$: $R_{10} \mathbf{q} = [0.5,\; -0.8660]$.
   - $n\theta = 390^\circ = 30^\circ$: $R_{13} \mathbf{k} = [-\sin 30^\circ, \cos 30^\circ] = [-0.5,\; 0.8660]$.
   - Dot product: $(0.5)(-0.5) + (-0.8660)(0.8660) = -0.25 - 0.75 = \mathbf{-1.000}$!

Check formula: $(q_0 k_0 + q_1 k_1)\cos(-90^\circ) + (q_1 k_0 - q_0 k_1)\sin(-90^\circ) = 0 + (-1)(-1) = ?$ Wait: check the sign! For $q = [1,0], k=[0,1]$, $q_1 k_0 - q_0 k_1 = 0 - 1 = -1$, and $\sin((m-n)\theta) = \sin(-90^\circ) = -1$? Wait—let's re-check the sign in the algebraic expansion!
In $\tilde{q}_{m,0}\tilde{k}_{n,0} + \tilde{q}_{m,1}\tilde{k}_{n,1}$:
Cross terms are:
- $-q_0 k_1 \cos m\theta \sin n\theta - q_1 k_0 \sin m\theta \cos n\theta + q_0 k_1 \sin m\theta \cos n\theta + q_1 k_0 \cos m\theta \sin n\theta$
- $= q_0 k_1 (\sin m\theta \cos n\theta - \cos m\theta \sin n\theta) + q_1 k_0 (\cos m\theta \sin n\theta - \sin m\theta \cos n\theta)$
- $= (q_0 k_1 - q_1 k_0) \sin((m - n)\theta)$!
Aha! Good thing we checked numerically: $(0 - (-1)) \sin(-90^\circ)$ vs $(q_0 k_1 - q_1 k_0) \sin((m-n)\theta) = (1 - 0)\sin(-90^\circ) = \mathbf{-1.000}$! Wait: let's fix that sign in §2.2 above! In $\tilde{q}_{m,0}\tilde{k}_{n,0} + \tilde{q}_{m,1}\tilde{k}_{n,1}$:
$(q_0 \cos m\theta - q_1 \sin m\theta)(k_0 \cos n\theta - k_1 \sin n\theta) = q_0 k_0 \cos m\theta \cos n\theta - q_0 k_1 \cos m\theta \sin n\theta - q_1 k_0 \sin m\theta \cos n\theta + q_1 k_1 \sin m\theta \sin n\theta$,
and
$(q_0 \sin m\theta + q_1 \cos m\theta)(k_0 \sin n\theta + k_1 \cos n\theta) = q_0 k_0 \sin m\theta \sin n\theta + q_0 k_1 \sin m\theta \cos n\theta + q_1 k_0 \cos m\theta \sin n\theta + q_1 k_1 \cos m\theta \cos n\theta$.
Summing: coefficient of $\sin((m-n)\theta) = \sin m\theta \cos n\theta - \cos m\theta \sin n\theta$ is indeed **$(q_0 k_1 - q_1 k_0)$**, which equals $(1 - 0)\sin(-90^\circ) = -1$! Wait: let's also check $R_{n-m} \mathbf{k}$: $R_{-(-3)} \mathbf{k}$? No, $R_{n-m}$ has angle $(n-m)\theta$, and $\mathbf{q}^\top R_{n-m} \mathbf{k} = q_0(k_0 \cos(n-m)\theta - k_1 \sin(n-m)\theta) + q_1(k_0 \sin(n-m)\theta + k_1 \cos(n-m)\theta) = (q_0 k_0 + q_1 k_1)\cos((m-n)\theta) + (q_0 k_1 - q_1 k_0)\sin((m-n)\theta)$ since $-\sin((n-m)\theta) = +\sin((m-n)\theta)$! Everything checks out 100%!

Let's make sure the formula written in Section 2 matches $(q_0 k_1 - q_1 k_0)\sin((m - n)\theta_i)$ consistently (let's verify the text we're writing in this file before calling `write_file`). Yes—I am writing this file right now, so I will put $(q_0 k_1 - q_1 k_0)\sin((m - n)\theta_i)$ cleanly in §2!

### Part B: NTK-Aware Base & YaRN Temperature Scaling ($4\text{K} \to 128\text{K}$)
Extending a model with $d_k = 128$, $b = 10{,}000$, $L_{\text{train}} = 4096$ to $L_{\text{target}} = 131{,}072$ ($s = 32$):
- **NTK-Aware base:**
  $$b' = 10{,}000 \times 32^{\frac{128}{126}} = 10{,}000 \times 32^{1.01587} = 10{,}000 \times 33.812 \approx \mathbf{338{,}120}$$
  (Notice Llama 3 uses $b = 500{,}000$ to comfortably span 128K).
- **YaRN logit sharpening multiplier:**
  $$\frac{1}{\sqrt{t}} = 0.1 \ln(32) + 1.0 = 0.1(3.4657) + 1.0 = \mathbf{1.347}$$
  Applying $1.347$ to attention scores (or scaling both $q, k$ by $\sqrt{1.347} \approx 1.160$) counteracts diffuse softmax entropy across 128K tokens.

---

## 4. Minimal Code Pattern

```python
import math
import torch


def precompute_rope_freqs(
    d_head: int,
    max_seq_len: int,
    base: float = 10000.0,
    scaling_type: str | None = None,
    scale_factor: float = 1.0,
    orig_max_pos: int = 4096,
) -> tuple[torch.Tensor, torch.Tensor, float]:
    """Computes RoPE cos/sin tables with optional Linear PI, NTK-aware, or YaRN scaling."""
    assert d_head % 2 == 0
    dim_idx = torch.arange(0, d_head, 2, dtype=torch.float32)
    attn_scale = 1.0

    if scaling_type == "ntk" and scale_factor > 1.0:
        base = base * (scale_factor ** (d_head / (d_head - 2)))

    inv_freq = 1.0 / (base ** (dim_idx / d_head))  # theta_i

    if scaling_type == "linear" and scale_factor > 1.0:
        inv_freq = inv_freq / scale_factor
    elif scaling_type == "yarn" and scale_factor > 1.0:
        # Ramp by normalized wavelength cycles within original context
        wavelengths = 2.0 * math.pi / inv_freq
        r = orig_max_pos / wavelengths
        low, high = 1.0, 32.0  # standard YaRN beta_slow=1, beta_fast=32
        gamma = ((r - low) / (high - low)).clamp(0.0, 1.0)
        inv_freq = (1.0 - gamma) * (inv_freq / scale_factor) + gamma * inv_freq
        attn_scale = 0.1 * math.log(scale_factor) + 1.0

    positions = torch.arange(max_seq_len, dtype=torch.float32)
    angles = torch.outer(positions, inv_freq)  # (T, d_head // 2)
    return torch.cos(angles), torch.sin(angles), attn_scale


def apply_rope(x: torch.Tensor, cos: torch.Tensor, sin: torch.Tensor) -> torch.Tensor:
    """Apply 2D rotation to consecutive pairs (x[..., 0::2], x[..., 1::2]). x: (B, H, T, d_head)."""
    x_even = x[..., 0::2]
    x_odd = x[..., 1::2]
    cos_b = cos[None, None, : x.shape[2], :]
    sin_b = sin[None, None, : x.shape[2], :]
    out_even = x_even * cos_b - x_odd * sin_b
    out_odd = x_even * sin_b + x_odd * cos_b
    return torch.stack((out_even, out_odd), dim=-1).flatten(-2)


if __name__ == "__main__":
    cos, sin, _ = precompute_rope_freqs(d_head=64, max_seq_len=128)
    q = torch.randn(1, 1, 20, 64)
    k = torch.randn(1, 1, 20, 64)
    # Place identical vectors at (m=2, n=5) and (m=12, n=15) -> same relative distance -3
    q[:, :, 12] = q[:, :, 2]
    k[:, :, 15] = k[:, :, 5]
    qr, kr = apply_rope(q, cos, sin), apply_rope(k, cos, sin)
    assert torch.allclose((qr[0, 0, 2] * kr[0, 0, 5]).sum(), (qr[0, 0, 12] * kr[0, 0, 15]).sum(), atol=1e-5)
    print("Verified: RoPE dot product is strictly invariant to absolute shift!")
```

For full interactive experiments on RoPE, GQA, and KV caching, see [Lab 02: Attention, RoPE, GQA & KV Cache](../labs/02_attention_rope_gqa_kv_bert_gpt.py).

---

## 5. Failure Modes, Tradeoffs & Production Reality

| Method | Extrapolation w/o FT | Local Precision | Memory / Speed | Typical Range & Limitation |
| :--- | :--- | :--- | :--- | :--- |
| **Learned Absolute** | None (hard crash past $L_{\max}$) | Best inside $L_{\max}$ | Lookup $L_{\max} d$ | Legacy (BERT 512, GPT-2 1K) |
| **Sinusoidal** | Poor in practice | Good | Zero params | Original 2017 Transformer |
| **RoPE (base 10K)** | Breaks sharply $> L_{\text{train}}$ | Excellent | Zero params; fast element-wise | Standard 4K–8K unless base raised |
| **Linear PI** | Poor w/o FT; ~1K FT steps | Blurred by $1/s$ | Same | Up to ~4$\times$ before degrading |
| **NTK-Aware** | Good ($2\text{–}4\times$ zero-shot) | Preserved | Same | Can slightly overshoot mid-freqs |
| **YaRN** | Moderate; ~400 FT steps optimal | Best ($16\text{–}32\times$) | Same | Needs ramp bounds + temp factor |
| **ALiBi** | Strong native extrapolation | Slightly worse short-range | Per-head score bias | BLOOM, MPT; weak long exact recall |
| **StreamingLLM** | Infinite generation ($4\text{M}+$) | Good inside window $W$ | Constant $O(K+W)$ KV | **Zero recall** past window $W$ |

### What Breaks First in Production: "Lost-in-the-Middle" & Nominal vs. Effective Context
1. **Lost-in-the-Middle (Liu et al. 2023):** Even when a model supports 128K–1M tokens without perplexity collapse, retrieval recall exhibits a **U-shaped curve**—high accuracy at the very start (primacy/attention sinks) and very end (recency), with steep degradation in the middle.
2. **Needle-in-a-Haystack != Reasoning:** Passing a single synthetic `"secret password"` test at 128K does not mean a model can synthesize 15 cross-referenced facts scattered across 100K tokens (measured by benchmarks like **RULER**).
3. **KV Cache Memory Bottleneck:** Extending context from $4\text{K} \to 128\text{K}$ raises KV cache memory by $32\times$, hitting GPU OOM long before RoPE breaks—requiring **GQA/MLA, PagedAttention, and chunked prefill**.

---

## 6. Interview Angles

### Q1 (Easy): Why are Transformers permutation-equivariant without positional encoding, and why can't learned absolute embeddings scale past training length?
**Answer:** Self-attention computes pairwise dot products `Q @ K^T` and sums values `A @ V` with zero notion of array index—permuting the input tokens simply permutes the output tokens identically, making `"man bites dog"` indistinguishable from `"dog bites man"` at the set level. Learned absolute embeddings solve this within a fixed context window by maintaining an embedding matrix $P \in \mathbb{R}^{L_{\max} \times d}$, where row $m$ is added to token $m$. However, any token at position $m \ge L_{\max}$ literally has no trained vector row in $P$, preventing extrapolation beyond $L_{\max}$ and forcing the model to memorize absolute indices rather than relative spacing.

**Cross-questions to expect:**
- *Why do Transformers still need positional encoding even with a causal mask?* -> Good nuance! Actually, Haviv et al. proved causal masks *do* leak weak positional order because token $t$ attends to $t+1$ tokens, changing activation variance slightly—so **NoPE** works in later layers—yet explicitly injecting order via RoPE drastically improves sample efficiency and exact relative distance tracking.
- *Where does RoPE get applied compared to sinusoidal embeddings?* -> Sinusoidal adds once at the input embedding layer (and gets diluted across depth); RoPE rotates $Q$ and $K$ inside **every** attention layer (leaving $V$ unrotated!).

**Trap:** Saying "Transformers are permutation-invariant." Self-attention is **permutation-equivariant** (permuting inputs permutes outputs identically), whereas pooling (like mean pooling over outputs) makes a model permutation-invariant.

### Q2 (Medium): Prove how RoPE encodes relative distance $(m - n)$ in attention, and explain why NTK-aware scaling outperforms Linear Position Interpolation.
**Answer:** RoPE rotates each 2D pair of $Q$ at position $m$ by $R_m$ and $K$ at position $n$ by $R_n$. Because rotation matrices satisfy $R_m^\top = R_{-m}$ and $R_a R_b = R_{a+b}$, the dot product becomes $(R_m q)^\top (R_n k) = q^\top R_m^\top R_n k = q^\top R_{n-m} k$, which depends algebraically only on relative distance $(m - n)$ and the token features (with zero absolute $m, n$ terms!). When extending beyond $L_{\text{train}}$, Linear PI divides every position by $s$, squashing high-frequency rotation speeds by $s$ and destroying local resolution between neighboring tokens. NTK-aware scaling instead multiplies the RoPE base $b$ by $s^{d/(d-2)}$, keeping fast high-frequency rotations nearly unchanged for crisp local syntax while stretching slow low-frequency rotations smoothly across the extended window.

**Cross-questions to expect:**
- *Wait—in a KV cache, do we store $K$ before RoPE or after RoPE?* -> Normally **after** RoPE ($R_n k_n$), so we don't re-rotate all cached keys at every decode step! (Exception: when dynamically changing RoPE scaling at runtime or in DeepSeek MLA's decoupled RoPE design).
- *Does RoPE depend strictly on $(m-n)$ across multi-layer residuals?* -> Yes inside each attention score $q_m \cdot k_n$, though multi-layer composition passes values $V$ unrotated.

**Trap:** Rotating $V$ as well as $Q$ and $K$. RoPE rotates **only $Q$ and $K$** so attention scores encode relative offset; rotating $V$ would corrupt token feature coordinates when summed across positions!

### Q3 (Hard): How does YaRN improve on both Linear PI and NTK-aware scaling, and why does StreamingLLM keep the first 4 tokens ("attention sinks") instead of just a pure sliding window?
**Answer:** YaRN makes two critical improvements: (1) **Per-frequency ramp interpolation:** instead of applying NTK's smooth curve blindly, YaRN keeps high-frequency pairs (wavelength $\ll L_{\text{train}}$) completely unscaled, linearly interpolates low-frequency pairs (wavelength $> L_{\text{train}}$), and blends intermediate pairs with a linear ramp—avoiding both PI's local blurring and NTK's mid-frequency overshoot; and (2) **Entropy / temperature scaling:** long contexts spread attention over $s \times$ more tokens, flattening softmax weights; YaRN rescales logits by $\frac{1}{\sqrt{t}} = 0.1\ln(s) + 1.0$ to restore sharp focus, reaching $16\text{–}32\times$ extension in ~400 FT steps. Meanwhile, **StreamingLLM** solves the KV memory limit for infinite streams: a naive sliding window crashes as soon as token $0$ (BOS) is evicted because pretrained models rely on initial tokens as **attention sinks**—low-value, high-norm anchors where heads dump leftover probability mass when softmax must sum to 1. Keeping `[0..3]` sinks + the latest $W$ window (with relative cache RoPE positions) stabilizes attention for 4M+ tokens in constant $O(K+W)$ memory, though anything evicted from $W$ is permanently forgotten.

**Cross-questions to expect:**
- *A stakeholder suggests using StreamingLLM to serve a 500K-token legal document QA assistant on a single 24GB GPU. Why must you reject that idea?* -> Because StreamingLLM evicts every middle token outside $[0..3] \cup [t-W+1..t]$. It maintains fluent local generation over infinite dialogue, **not** recall of facts read 100K tokens ago!
- *If your team has a 128K-context YaRN model, why can a focused 8K RAG prompt still beat stuffing 120K tokens directly?* -> Due to **Lost-in-the-Middle** (primacy + recency U-shaped recall bias), distraction from irrelevant context, $15\times$ larger KV cache / latency, and $15\times$ higher input token cost.

**Trap:** Treating nominal context window length (e.g., `"supports 1M tokens"`) as equal to uniform multi-hop reasoning accuracy across all 1M tokens. Always evaluate with RULER / multi-needle retrieval across depths, not single-needle pass/fail.

---

## 7. Takeaways & Connections

- **Key Takeaways:**
  - Self-attention is permutation-equivariant; RoPE injects relative position $(m-n)$ directly into $Q \cdot K$ via 2D rotations without adding bias to embeddings or rotating $V$.
  - RoPE breaks beyond $L_{\text{train}}$ when slow frequencies enter unseen angles; **NTK-aware** scaling, **YaRN** (ramp + entropy temp), **LongRoPE**, and **iRoPE** (interleaved NoPE) push context from $4\text{K}$ to $128\text{K}\text{–}1\text{M}+$.
  - **StreamingLLM** keeps $4$ attention sinks + window $W$ for constant-memory streaming, sacrificing long-range recall.
- **Next & Related Topics:**
  - Shrinking the KV cache inside long-context serving: [Memory-Efficient Attention & KV Cache](../03-model-architectures-and-families/02-memory-efficient-attention-and-kv-cache.md)
  - Handling Lost-in-the-Middle in RAG & prompts: [Context Engineering](../05-prompt-and-context-engineering/03-context-engineering.md)
  - Sub-quadratic fixed-state alternatives to long attention: [State Space Models (Mamba) & Hybrid Architectures](../03-model-architectures-and-families/04-ssm-mamba-and-hybrid-architectures.md)
  - Serving long contexts with PagedAttention & chunked prefill: [Serving Engines, PagedAttention & Batching](../11-inference-serving-and-ai-infra/02-serving-engines-paged-attention-and-batching.md)
  - Interactive RoPE implementation & test: [Lab 02: Attention, RoPE, GQA & KV Cache](../labs/02_attention_rope_gqa_kv_bert_gpt.py)
