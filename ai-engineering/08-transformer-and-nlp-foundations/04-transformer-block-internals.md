---
module: "08 — Transformer & NLP Foundations"
topic: "Transformer Block Internals"
subtopic: "Residual Stream, Pre-Norm vs Post-Norm, RMSNorm, SwiGLU, and Parameter Math"
prerequisites: ["08-transformer-and-nlp-foundations/03-self-attention-and-multi-head-attention.md"]
difficulty: "intermediate"
tags: ["transformer", "residual-stream", "rmsnorm", "layernorm", "swiglu", "parameter-counting"]
status: "unread"
---
# Transformer Block Internals

```mermaid
flowchart TB
    X0["Token + Position Embedding x_0<br/>(B, T, d_model)"] --> STREAM_IN["Residual Stream Highway x_l"]

    subgraph BLOCK["Transformer Block l (Repeated L times)"]
        direction TB
        STREAM_IN --> N1["Pre-Norm: RMSNorm / LayerNorm"]
        N1 --> ATT["Multi-Head Attention<br/>(Cross-Token Communication)"]
        STREAM_IN --> ADD1(("+"))
        ATT --> ADD1
        ADD1 --> STREAM_MID["Intermediate Residual Stream"]
        STREAM_MID --> N2["Pre-Norm: RMSNorm / LayerNorm"]
        N2 --> FFN["Position-Wise FFN / SwiGLU<br/>(Per-Token Computation & Knowledge)"]
        STREAM_MID --> ADD2(("+"))
        FFN --> ADD2
    end

    ADD2 --> NF["Final Norm (Mandatory in Pre-Norm)"]
    NF --> HEAD["LM Head W_head in R^(d x V)"]
    HEAD --> LOGITS["Next-Token Logits (B, T, V)"]
```

## 1. The Problem & Intuition

Self-attention alone has two fatal gaps: (1) it only performs *weighted linear averages* of value vectors across tokens—without per-token non-linear MLPs, stacking attention layers collapses toward linear transformations; and (2) stacking 32 to 128 layers easily causes activations to explode and gradients to vanish.

A **Transformer Block** pairs two complementary operations around a central **residual stream**:
- **Attention moves information *between* tokens** (communication across positions).
- **FFN / MLP transforms each token *independently*** (per-position computation and factual memory recall).
- **Residual connections** turn the hidden representation $x \in \mathbb{R}^{B \times T \times d}$ into a shared **communication bus** (the *residual stream*): every sublayer reads a normalized snapshot of the bus and writes an additive update back onto it, rather than replacing it cleanly.

Modern LLMs (Llama 2/3/4, Qwen, Mistral, Gemma) all converged on **Pre-Norm + RMSNorm + SwiGLU** because each piece fixes a concrete gradient-flow, throughput, or training-convergence bottleneck in the original 2017 Transformer.

---

## 2. First-Principles Mechanics & Math

### 1. Pre-Norm vs. Post-Norm & Gradient Stability
Where normalization sits relative to the residual addition determines whether 100-layer networks train from random initialization:

- **Post-Norm (Original Transformer, BERT):**
  $$x_{l+1} = \text{Norm}\big(x_l + \text{Sublayer}_l(x_l)\big)$$
  By the chain rule, gradients from layer $L$ back to layer $0$ pass through $2L$ normalization Jacobians $\prod_{l=0}^{L-1} J_{\text{Norm}, l}$. Near initialization, Post-Norm scales down residual gradients relative to upper layers, causing severe **gradient instability or divergence** in deep networks without fragile learning-rate warmup or specialized scaling (like DeepNorm).

- **Pre-Norm (Modern LLM Default — GPT-2+, Llama, Qwen):**
  $$x_{l+1} = x_l + \text{Sublayer}_l\big(\text{Norm}(x_l)\big)$$
  Unrolling across $L$ layers reveals an exact additive sum:
  $$x_L = x_0 + \sum_{l=0}^{L-1} \text{Sublayer}_l\big(\text{Norm}(x_l)\big)$$
  Differentiating any loss $\mathcal{L}$ wrt early layer $x_0$:
  $$\frac{\partial \mathcal{L}}{\partial x_0} = \frac{\partial \mathcal{L}}{\partial x_L} \left(I + \sum_{l=0}^{L-1} \frac{\partial \text{Sublayer}_l(\text{Norm}(x_l))}{\partial x_0}\right)$$
  The identity term $I$ guarantees an **unobstructed gradient highway** directly from the output head to layer $0$!

**Tradeoffs of Pre-Norm:**
1. **Mandatory Final Norm:** Because updates are purely additive, the residual stream norm $\|x_L\|$ grows monotonically with depth $L$. Pre-Norm architectures *must* apply a final `RMSNorm`/`LayerNorm` right before the LM head so logit magnitudes stay calibrated.
2. **Depth utilization & representation drift:** Late Pre-Norm layers see huge residual norms relative to their sublayer input, slightly muting late-layer contributions—leading models like Gemma 2 to use **Pre+Post-Norm** (sandwich norm around each sublayer inside the residual branch) or **QK-Norm** (normalizing $Q$ and $K$ before dot products) to prevent attention-logit blowup at massive scale.

### 2. LayerNorm vs. RMSNorm (and Why Not BatchNorm)
- **Why not BatchNorm?** BatchNorm normalizes across the `(batch, seq)` axes using batch statistics—unusable for variable-length sequence padding, tiny micro-batches during 70B training, and step-by-step autoregressive decode where batch statistics leak across sequences or collapse at $B=1$.
- **LayerNorm (Ba et al. 2016):** Normalizes each token vector $\mathbf{x} \in \mathbb{R}^d$ independently across its $d$ feature dimensions:
  $$\mu = \frac{1}{d}\sum_{i=1}^d x_i, \qquad \sigma^2 = \frac{1}{d}\sum_{i=1}^d (x_i - \mu)^2$$
  $$\text{LayerNorm}(\mathbf{x}) = \gamma \odot \frac{\mathbf{x} - \mu}{\sqrt{\sigma^2 + \epsilon}} + \beta \qquad (\gamma, \beta \in \mathbb{R}^d)$$
- **RMSNorm (Zhang & Sennrich 2019 — Llama, Mistral, Qwen, DeepSeek):** Observes that LayerNorm's empirical success comes from **re-scaling invariance**, not mean re-centering ($\mu$). Dropping $\mu$ and bias $\beta$ yields:
  $$\text{RMS}(\mathbf{x}) = \sqrt{\frac{1}{d}\sum_{i=1}^d x_i^2 + \epsilon}, \qquad \text{RMSNorm}(\mathbf{x}) = \gamma \odot \frac{\mathbf{x}}{\text{RMS}(\mathbf{x})}$$
  Removing one full reduction pass over $d$ and eliminating $\beta$ cuts memory-bandwidth traffic inside the normalization kernel, speeding up norm operations by **10–15%** (and eliminating subtle mean-shift overhead) with identical or better perplexity.

### 3. Position-Wise FFN & SwiGLU ($\frac{8}{3}d$)
- **Standard FFN (2017 Transformer / GPT-2 / BERT):**
  $$\text{FFN}(\mathbf{x}) = \phi(\mathbf{x} W_1 + \mathbf{b}_1) W_2 + \mathbf{b}_2$$
  where $\phi$ is $\text{ReLU}$ or $\text{GELU}$, $W_1 \in \mathbb{R}^{d \times 4d}$, $W_2 \in \mathbb{R}^{4d \times d}$. Parameter count (ignoring bias): $2 \times (d \times 4d) = 8 d^2$.
- **SwiGLU (Shazeer 2020 — PaLM, Llama, Mistral, Qwen):** Replaces simple activation with a **Gated Linear Unit** using Swish ($\text{SiLU}(z) = z \cdot \sigma(z)$):
  $$\text{SwiGLU}(\mathbf{x}) = \big(\text{SiLU}(\mathbf{x} W_{\text{gate}}) \odot (\mathbf{x} W_{\text{up}})\big) W_{\text{down}}$$
  Element-wise multiplication between two learned linear projections allows input-dependent multiplicative gating, consistently achieving faster pretraining convergence and lower perplexity than GELU/ReLU.

**Why $d_{\text{ff}} = \frac{8}{3} d$?** SwiGLU uses **three** matrices ($W_{\text{gate}}, W_{\text{up}} \in \mathbb{R}^{d \times d_{\text{ff}}}$, $W_{\text{down}} \in \mathbb{R}^{d_{\text{ff}} \times d}$) instead of two. To match the $8 d^2$ parameter and FLOP budget of a standard $4d$ FFN:

$$3 \cdot d \cdot d_{\text{ff}} = 8 d^2 \implies d_{\text{ff}} = \frac{8}{3} d \approx 2.67 d$$

In real configs, $\frac{8}{3} d$ is rounded up to a hardware-friendly multiple of $64$, $128$, or $256$ so GPU Tensor Cores achieve peak matmul efficiency (e.g., for $d = 4096$, $\frac{8}{3}(4096) = 10{,}922.7 \to \mathbf{11{,}008}$ in Llama 2 7B; Llama 3 8B intentionally widened it further to $14{,}336 = 3.5 d$ to pack more capacity into 8B).

### 4. Block Evolution: 2017 Transformer $\to$ GPT-2 $\to$ LLaMA Dense Decoder

Putting these design choices on a single timeline explains why modern open-weight decoders converge on the exact same drawing while leaving only minor schedule differences:

```mermaid
flowchart LR
    T17["2017 Transformer<br/>Encoder-Decoder, Post-Norm,<br/>Sinusoids, ReLU, Biases"] -->|"Keep Causal Decoder<br/>Drop Encoder + Cross-Attn"| GPT2["GPT-2 (2019)<br/>Pre-Norm LayerNorm,<br/>Learned Abs Pos, GELU"]
    T17 -->|"Keep Bidirectional Encoder"| BERT["BERT (2018)<br/>Post-Norm, Learned Abs Pos,<br/>GELU"]
    GPT2 -->|"RMSNorm, SwiGLU (8/3 d),<br/>RoPE on Q/K, Bias Removal"| LLAMA["Modern Dense Decoder (LLaMA+)<br/>Pre-Norm RMSNorm, RoPE,<br/>SwiGLU, Serial Residual"]
```

| Architectural Axis | 2017 Transformer (Vaswani) | GPT-2 (2019) | Modern Dense Decoder (LLaMA / Qwen / Mistral) | Why It Changed |
| :--- | :--- | :--- | :--- | :--- |
| **Stack Topology** | Encoder + Decoder + Cross-Attn | Causal Decoder-Only | Causal Decoder-Only | Single uniform stack; multi-turn KV prefix reuse |
| **Residual Norm Order** | Post-Norm $\text{LN}(x + f(x))$ | Pre-Norm $x + f(\text{LN}(x))$ | Pre-Norm $x + f(\text{RMSNorm}(x))$ (+ Final Norm) | Unobstructed identity gradient highway at depth |
| **Normalization** | LayerNorm (mean + std + $\beta$) | LayerNorm | **RMSNorm** (RMS only, no mean/$\beta$) | ~10–15% faster norm kernel; same quality |
| **Position Injection** | Sinusoids added at input | Learned absolute table at input | **RoPE** rotating $Q, K$ in every layer | Relative distance $(m-n)$ + context extension |
| **FFN Nonlinearity** | ReLU ($2$ matrices, $4d$) | GELU ($2$ matrices, $4d$) | **SwiGLU** ($3$ matrices, $\approx \frac{8}{3}d$) | Multiplicative gating beats ReLU/GELU at matched $8d^2$ |
| **Linear Biases** | Included on $Q, K, V, O$ & FFN | Included | **Removed** (`bias=False`, except Qwen QKV) | Cleaner Tensor Core kernels & length extrapolation |

*What did not become universal:* **PaLM's parallel block** computed attention and FFN simultaneously from the same normalized residual ($x + \text{Attn}(\text{LN}(x)) + \text{FFN}(\text{LN}(x))$) to trim sequential critical-path latency on huge TPU pods. Most later open-weight decoders returned to the **serial Pre-Norm schedule** because it trains more stably at modest scales and aligns with published kernel ecosystems.

### 5. Where Factual Knowledge Lives
Mechanistic interpretability (Geva et al. 2021; Meng et al. ROME) models a standard two-layer FFN $\sum_{j=1}^{d_{\text{ff}}} \phi(\mathbf{x}^\top \mathbf{k}_j) \mathbf{v}_j$ as **$d_{\text{ff}}$ neural key-value memories**:
- Rows of $W_1$ (or $W_{\text{gate}}/W_{\text{up}}$) act as pattern **keys** detecting concepts (e.g., *"The Eiffel Tower is in..."*).
- Non-linear activation produces memory activation weights.
- Rows of $W_2$ ($W_{\text{down}}$) act as **values** injecting the recalled answer vector (`"Paris"`) directly into the residual stream!

Because roughly **$\frac{2}{3}$ of all non-embedding Transformer parameters** sit inside the FFN layers, the FFNs serve as the model's primary static factual knowledge store, while Attention heads route contextual bindings across positions.

### 6. Exact Parameter Counting Derivation ($\approx 12 L d^2$)
For a standard dense Transformer with $L$ layers, hidden width $d = d_{\text{model}}$, standard MHA ($n_{\text{kv}} = n_h$), and $4d$ (or $\frac{8}{3}d$ SwiGLU) FFN (ignoring tiny norm/bias terms):
1. **Attention block:** $W_Q, W_K, W_V, W_O \in \mathbb{R}^{d \times d} \implies \mathbf{4 d^2}$ params/layer.
2. **FFN block:** $2 \times (d \times 4d)$ or $3 \times (d \times \frac{8}{3}d) \implies \mathbf{8 d^2}$ params/layer.
3. **Norms:** $2 \times d$ (RMSNorm) or $4 \times d$ (LayerNorm) $\ll d^2$ (negligible).
4. **Total per layer:** $\mathbf{12 d^2}$.
5. **Across $L$ layers + Vocab:**
   $$N_{\text{total}} \approx 12 L d^2 + V d \quad (\text{tied}) \qquad \text{or} \qquad 12 L d^2 + 2 V d \quad (\text{untied})$$

**GQA Adjustment:** When using GQA with $n_{\text{kv}}$ KV heads and $n_h$ query heads ($r = n_{\text{kv}} / n_h$):
- $W_Q, W_O$ remain $2 d^2$, while $W_K, W_V$ shrink to $2 r d^2$.
- Attention params become $(2 + 2r) d^2$, and FFN with arbitrary width $d_{\text{ff}}$ is $3 d \cdot d_{\text{ff}}$ (SwiGLU).

---

## 3. Worked Numerical Example

### Part A: Exact Parameter Count for Llama 2 7B vs. Llama 3 8B
**1. Quick Rule of Thumb ($12 L d^2 + 2 V d$) for $L = 32, d = 4096, V = 32{,}000$:**
- Transformer blocks: $12 \times 32 \times 4096^2 = 384 \times 16{,}777{,}216 = \mathbf{6.442\text{ B}}$.
- Untied embedding + LM head: $2 \times 32{,}000 \times 4096 = \mathbf{0.262\text{ B}}$.
- Rule-of-thumb total: $6.442 + 0.262 = \mathbf{6.704\text{ B}}$ (matches Llama 2 7B's actual $6.74\text{B}$ within $0.5\%$ when adjusting $d_{\text{ff}} = 11{,}008$!).

**2. Exact Check on Llama 3 8B (`L=32, d=4096, n_h=32, n_kv=8, d_ff=14336, V=128256`, untied):**
- Attention per layer ($W_Q, W_O = 2 d^2$, $W_K, W_V = 2 \cdot \frac{8}{32} d^2 = 0.5 d^2$):
  $$2.5 \times 4096^2 = 41{,}943{,}040 \text{ params/layer}$$
- SwiGLU FFN per layer ($3 \times 4096 \times 14{,}336$):
  $$176{,}160{,}768 \text{ params/layer}$$
- Per-layer sum (+ $2 \times 4096$ RMSNorm): $218{,}111{,}992 \implies 32$ layers $= \mathbf{6.980\text{ B}}$.
- Vocab ($2 \times 128{,}256 \times 4096$) + Final norm: $\mathbf{1.051\text{ B}}$.
- Exact total: $6.980 + 1.051 = \mathbf{8.03\text{ B}}$ parameters! (Notice how GQA shrank attention to $19\%$ of layer params while widening $d_{\text{ff}}$ and $V = 128\text{K}$ moved total params from $6.7\text{B}$ to $8.03\text{B}$).

### Part B: LayerNorm vs. RMSNorm on $\mathbf{x} = [2.0, 0.0, -2.0, 4.0]$ ($\gamma = \mathbf{1}, \beta = \mathbf{0}, \epsilon = 0$)
- **LayerNorm:**
  $\mu = \frac{2 + 0 - 2 + 4}{4} = 1.0$. Centered: $[1.0, -1.0, -3.0, 3.0]$.
  $\sigma^2 = \frac{1^2 + (-1)^2 + (-3)^2 + 3^2}{4} = \frac{20}{4} = 5.0 \implies \sigma = \sqrt{5} \approx 2.236$.
  $\text{LN}(\mathbf{x}) = [0.447, -0.447, -1.342, 1.342]$.
- **RMSNorm:**
  $\text{RMS} = \sqrt{\frac{2^2 + 0^2 + (-2)^2 + 4^2}{4}} = \sqrt{\frac{24}{4}} = \sqrt{6} \approx 2.449$.
  $\text{RMSNorm}(\mathbf{x}) = \frac{[2, 0, -2, 4]}{2.449} = [0.816, 0.000, -0.816, 1.633]$.

---

## 4. Minimal Code Pattern

```python
from __future__ import annotations
import torch
import torch.nn as nn
import torch.nn.functional as F


class RMSNorm(nn.Module):
    def __init__(self, dim: int, eps: float = 1e-6):
        super().__init__()
        self.eps = eps
        self.weight = nn.Parameter(torch.ones(dim))

    def forward(self, x: torch.Tensor) -> torch.Tensor:
        # Compute RMS in fp32 for mixed-precision numerical stability, then cast back
        x_fp32 = x.float()
        rms = torch.rsqrt(x_fp32.pow(2).mean(dim=-1, keepdim=True) + self.eps)
        return (x_fp32 * rms).type_as(x) * self.weight


class SwiGLUFFN(nn.Module):
    def __init__(self, d_model: int, d_ff: int | None = None):
        super().__init__()
        if d_ff is None:
            # 8/3 * d_model rounded up to multiple of 64 for Tensor Core alignment
            raw = int(8 * d_model / 3)
            d_ff = ((raw + 63) // 64) * 64
        self.w_gate = nn.Linear(d_model, d_ff, bias=False)
        self.w_up = nn.Linear(d_model, d_ff, bias=False)
        self.w_down = nn.Linear(d_ff, d_model, bias=False)

    def forward(self, x: torch.Tensor) -> torch.Tensor:
        return self.w_down(F.silu(self.w_gate(x)) * self.w_up(x))


class PreNormTransformerBlock(nn.Module):
    def __init__(self, d_model: int, n_heads: int, d_ff: int | None = None):
        super().__init__()
        self.attn_norm = RMSNorm(d_model)
        self.attn = nn.MultiheadAttention(d_model, n_heads, batch_first=True, bias=False)
        self.ffn_norm = RMSNorm(d_model)
        self.ffn = SwiGLUFFN(d_model, d_ff)

    def forward(self, x: torch.Tensor, attn_mask: torch.Tensor | None = None) -> torch.Tensor:
        h = self.attn_norm(x)
        attn_out, _ = self.attn(h, h, h, attn_mask=attn_mask, need_weights=False)
        x = x + attn_out                  # residual connection 1 (unobstructed highway)
        x = x + self.ffn(self.ffn_norm(x))  # residual connection 2
        return x


if __name__ == "__main__":
    block = PreNormTransformerBlock(d_model=512, n_heads=8)
    n_params = sum(p.numel() for p in block.parameters())
    print(f"Exact params: {n_params:,} | 12*d^2 estimate: {12 * 512**2:,}")
```

---

## 5. Failure Modes, Tradeoffs & Production Reality

| Choice | What It Solved | Tradeoff / What Breaks |
| :--- | :--- | :--- |
| **Pre-Norm** | Eliminates Post-Norm vanishing gradients in deep nets ($>24$ layers) | Residual norm grows with depth; **forgetting Final Norm** before LM head destabilizes logits |
| **RMSNorm** | Removes mean subtraction + $\beta$; ~10–15% faster normalization kernel | Must compute RMS in **FP32** under BF16/FP16 training to avoid underflow/NaN |
| **SwiGLU** | Multiplicative gating yields stronger loss per FLOP than ReLU/GELU | 3 matmuls vs 2; requires Tensor-Core multiple padding (64/128/256) and extra activation RAM |
| **Untied LM Head** | Decouples input token representation from output logit geometry | Doubles vocabulary memory ($2Vd$); huge overhead on small ($<3\text{B}$) models |
| **QK-Norm** | Normalizes $Q, K$ before dot product to stop attention-logit explosion | Extra norm op per head; adopted in Gemma 2, Qwen3, Chameleon for large-scale stability |

### Production Reality
- **Activation checkpointing & Fused Kernels:** In SwiGLU, storing `w_gate(x)` and `w_up(x)` consumes $50\%$ more intermediate activation memory during training backprop than a 2-layer FFN—mitigated via `torch.compile` fusion or selective activation checkpointing.
- **Residual stream scaling at extreme depth:** Without scaling down output projection weights $W_O, W_{\text{down}}$ by $\frac{1}{\sqrt{2L}}$ at initialization (GPT-2 style), variance of the Pre-Norm residual stream grows linearly as $O(L)$, causing early training spikes.

---

## 6. Interview Angles

### Q1 (Easy): Derive why a standard Transformer has roughly $12 L d^2$ non-embedding parameters, and explain which sublayer holds most of the model's factual knowledge.
**Answer:** Each block has an Attention sublayer and an FFN sublayer. In MHA, $W_Q, W_K, W_V, W_O$ are each $d \times d$, totaling $4 d^2$ parameters. In a standard $4d$-wide FFN, $W_1 \in \mathbb{R}^{d \times 4d}$ and $W_2 \in \mathbb{R}^{4d \times d}$ total $8 d^2$ parameters (SwiGLU with $d_{\text{ff}} = \frac{8}{3}d$ also equals $3 \cdot d \cdot \frac{8}{3}d = 8 d^2$). Summing across $L$ layers gives $12 L d^2$ (+ negligible $O(Ld)$ norm parameters + $Vd$ or $2Vd$ for embeddings). Because $8/12 = \mathbf{67\%}$ of layer weights sit in the FFN, mechanistic interpretability research shows the FFN acts as neural key-value memory where factual associations are primarily stored, while attention routes context across tokens.

**Cross-questions to expect:**
- *How does that $12 L d^2$ rule change for Llama 3 8B or Mixtral 8×7B?* -> GQA cuts $W_K, W_V$ by $n_{\text{kv}} / n_h$ (reducing attention from $4d^2$ to e.g. $2.5d^2$); MoE multiplies the FFN $8 d^2$ term by $N_{\text{experts}}$ for total parameters while keeping *active* FFN FLOPs proportional to $k$!
- *When do embeddings make up a significant fraction of total model parameters?* -> In small models ($<3\text{B}$) with modern large multilingual vocabularies ($V = 128\text{K}\text{–}256\text{K}$); e.g., for Gemma 2B ($V=256\text{K}, d=2048$), tied embeddings alone are $524\text{M}$ params ($\sim 20\%$ of the model).

**Trap:** Forgetting to double $V d$ when input embeddings and the LM head are **untied** (which is standard in Llama 3, GPT-4-era, and Qwen models above small sizes).

### Q2 (Medium): Compare Pre-Norm vs. Post-Norm and LayerNorm vs. RMSNorm. Why did modern LLMs switch, and what breaks in Pre-Norm if you forget the final normalization layer?
**Answer:** Post-Norm (`LN(x + Sublayer(x))`) forces backward gradients through repeated LayerNorm Jacobians on the main residual path, causing vanishing gradients at early layers or instability above ~24 layers. Pre-Norm (`x + Sublayer(RMSNorm(x))`) leaves the main residual path as pure addition, creating an identity gradient highway `I` from the loss back to layer 0. RMSNorm replaces LayerNorm by dropping mean-centering ($\mu$) and shift ($\beta$), normalizing solely by root-mean-square—giving ~10–15% faster normalization kernels with equivalent model quality. In Pre-Norm, because every sublayer simply adds onto $x$, the residual vector's L2 norm grows unchecked across $L$ layers; omitting the **Final Norm** before the LM head feeds uncalibrated, depth-scaled activations into $W_{\text{head}}$, blowing up softmax logit magnitudes and destabilizing training.

**Cross-questions to expect:**
- *If Pre-Norm is strictly more stable, why did BERT use Post-Norm and why do models like Gemma 2 add Post-Norm back?* -> BERT only had 12–24 layers where warmup sufficed and Post-Norm empirically yielded slightly better representation quality when stabilized (because late layers cannot be bypassed as easily). Gemma 2 uses a *sandwich* norm (normalizing both input and output of each sublayer *inside* the residual branch, still keeping the identity highway intact!) to prevent activation spikes at scale.
- *Why must RMSNorm still cast activations to FP32 internally during BF16/FP16 training?* -> Squaring large values and averaging over $d = 4096+$ in FP16 risks overflow or precision loss before taking `rsqrt`.

**Trap:** Thinking RMSNorm reduces model capacity because it has half the element-wise parameters (no $\beta$). At $d=4096$, `2 * d` parameters is $0.0001\%$ of the layer—speed comes from eliminating a memory-bound pass over HBM to compute the mean, not parameter savings.

### Q3 (Hard): Why is SwiGLU's intermediate width $\frac{8}{3}d$ instead of $4d$, and why do real configs (like Llama 2's $11{,}008$) deviate slightly from exact $\frac{8}{3}d$? Also, why might a Pre-Norm Transformer still diverge during 100B+ pretraining?
**Answer:** SwiGLU (`down(silu(gate(x)) * up(x))`) uses 3 weight matrices instead of 2, so matching a standard $4d$ FFN's $8 d^2$ parameter and FLOP count requires $3 \cdot d \cdot d_{\text{ff}} = 8 d^2 \implies d_{\text{ff}} = \frac{8}{3} d$. Real models round $\frac{8}{3}d$ up to a multiple of $64, 128$, or $256$ (e.g., $\frac{8}{3} \cdot 4096 = 10{,}922.7 \to 11{,}008 = 43 \times 256$) because GPU Tensor Core matrix multiplication kernels execute tile sizes aligned to powers of 2 and suffer sharp throughput drops on misaligned matrix dimensions (plus models like Llama 3 8B intentionally expand $d_{\text{ff}}$ to $14{,}336$ to boost capacity under GQA savings). Even with Pre-Norm, huge models still diverge due to **attention-logit entropy collapse** (unbounded $QK^\top$ magnitudes before softmax) and **residual stream norm drift**, which modern architectures fix with **QK-Norm**, **logit soft-capping**, and **FP32 norm/softmax precision**.

**Cross-questions to expect:**
- *What happens to inference memory if you switch a model from GELU ($4d$) to SwiGLU ($\frac{8}{3}d$) at the exact same parameter count?* -> Parameter memory and weight FLOPs stay equal, **but** training activation memory changes: SwiGLU must store both the gate branch and up branch outputs for backward (`2 * 2.67d = 5.33d` vs `4d`), unless recomputed via fused kernels.
- *Wait—what about inference latency?* -> During single-batch autoregressive decode (memory-bandwidth bound), SwiGLU streams $8d^2$ bytes just like a $4d$ MLP, though launching 2 parallel projections (`gate` and `up`) is typically fused into a single `[d, 2 * d_ff]` GEMM so kernel launch overhead doesn't increase.

**Trap:** Saying $\frac{8}{3}d$ was chosen for mathematical regularization. It is purely an iso-parameter/iso-FLOP algebra adjustment ($3 \times \frac{8}{3} = 8$) rounded to Tensor Core tile multiples!

---

## 7. Takeaways & Connections

- **Key Takeaways:**
  - The Transformer block pairs **Attention** (cross-token routing) with **FFN** (per-token non-linear transformation & factual key-value storage) on a shared **residual stream**.
  - **Pre-Norm + RMSNorm + SwiGLU ($\frac{8}{3}d$ rounded to multiples of 64/256)** became the universal modern baseline for gradient stability, kernel efficiency, and convergence speed.
  - Every dense Transformer layer contains roughly **$12 d^2$** parameters (~$2/3$ FFN, ~$1/3$ Attention), making total model size $\approx 12 L d^2 + 2Vd$.
- **Next & Related Topics:**
  - How order is injected into the attention dot product: [Positional Encodings & Context Extension](./05-positional-encodings-and-context-extension.md)
  - Replacing the dense FFN with sparse experts: [Mixture of Experts (MoE)](../09-model-architectures-and-families/03-mixture-of-experts.md)
  - Training stability at frontier scale (LR, QK-Norm, logit spikes): [Scaling Laws & Training Stability](../10-pretraining-alignment-and-reasoning/02-scaling-laws-and-training-stability.md)
  - How $12 L d^2$ sets prefill FLOPs vs decode bandwidth: [Inference Physics (Prefill, Decode & Roofline)](../12-inference-serving-and-ai-infra/01-inference-physics-prefill-decode-and-roofline.md)
