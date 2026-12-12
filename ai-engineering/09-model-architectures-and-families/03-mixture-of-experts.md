---
module: "09 — Model Architectures & Families"
topic: "Mixture of Experts (MoE)"
subtopic: "Sparse Routing, Load-Balancing Loss, Capacity Factor, DeepSeek MoE, and Expert Parallelism"
prerequisites: ["08-transformer-and-nlp-foundations/04-transformer-block-internals.md"]
difficulty: "advanced"
tags: ["moe", "mixture-of-experts", "routing", "load-balancing", "deepseek", "mixtral", "expert-parallelism"]
status: "unread"
---
# Mixture of Experts (MoE)

```mermaid
flowchart TB
    X["Hidden State x (after Attention)<br/>(B*T, d_model)"] --> ROUTER["Linear Router W_r + Softmax/Sigmoid<br/>Select Top-K Routed Experts"]
    X --> SHARED["Shared Experts (DeepSeek-style)<br/>Always Active (No Routing)"]

    ROUTER -->|"All-to-All Dispatch (EP)"| E1["Expert 1 FFN (GPU 0)"]
    ROUTER -->|"All-to-All Dispatch (EP)"| E2["Expert 2 FFN (GPU 1)"]
    ROUTER -->|"All-to-All Dispatch (EP)"| EN["Expert N FFN (GPU N-1)"]

    E1 -->|"All-to-All Combine + Gate Weights g_i"| SUM(("+"))
    E2 -->|"All-to-All Combine + Gate Weights g_i"| SUM
    EN -->|"All-to-All Combine + Gate Weights g_i"| SUM
    SHARED --> SUM
    X -->|"Residual Connection"| SUM
    SUM --> OUT["Block Output (B*T, d_model)"]
```

## 1. The Problem & Intuition

In a dense Transformer, ~$\frac{2}{3}$ of all weights live in the FFN, and **every single token** executes $100\%$ of those parameters. Scaling factual capacity and multilingual breadth from 30B to 500B+ parameters forces you to pay 500B parameters' worth of training and inference FLOPs on every trivial token like `" the"`.

**Mixture of Experts (MoE)** breaks the tight coupling between **parameter count (knowledge capacity)** and **FLOPs per token (compute cost)**:
- Leave Attention, RMSNorm, and residuals dense.
- Replace the single dense FFN in each block with $N$ parallel **expert FFNs** ($E_1, \dots, E_N$) plus a lightweight linear **router** $W_r \in \mathbb{R}^{d \times N}$.
- For each token $x$, the router activates only the **top-$k$** experts ($k \ll N$, e.g., $k=2$ of $N=8$ in Mixtral, or $k=8$ of $N=256$ in DeepSeek-V3).

**The Golden Rule of MoE Economics:** Total parameters set **HBM memory footprint**; active parameters set **FLOPs per token**. You get a 47B–671B model's knowledge capacity at ~13B–37B dense compute—*if* you can pay the VRAM and cross-GPU routing cost!

---

## 2. First-Principles Mechanics & Math

### 1. Sparse Top-$k$ Routing
Given token vector $\mathbf{x} \in \mathbb{R}^d$, compute router logits $\mathbf{z} = \mathbf{x} W_r \in \mathbb{R}^N$ and probabilities $\mathbf{p} = \text{softmax}(\mathbf{z})$ (or $\sigma(\mathbf{z})$ in DeepSeek-V3). Let $\mathcal{I} = \text{TopK}(\mathbf{p}, k)$ be the indices of the $k$ highest-scoring experts:

$$g_i(\mathbf{x}) = \frac{p_i}{\sum_{j \in \mathcal{I}} p_j} \quad (i \in \mathcal{I}), \qquad \text{MoE}(\mathbf{x}) = \sum_{i \in \mathcal{I}} g_i(\mathbf{x}) \cdot E_i(\mathbf{x})$$

Notice the router itself adds negligible cost ($d \cdot N$ FLOPs vs $O(d \cdot d_{\text{ff}})$ for experts).

### 2. Expert Collapse & Auxiliary Load-Balancing Loss ($\alpha N \sum f_i P_i$)
**Why routers collapse without regularization:** At initialization, slight random noise makes Expert 3 marginally lower loss on a few tokens. Those tokens flow gradients back into Expert 3, improving it slightly; the router shifts *more* tokens to Expert 3; Expert 3 improves faster while Experts 1, 2, 4 starve of gradient updates—a rich-get-richer feedback loop until 1–2 experts capture $95\%+$ of tokens (**expert collapse**), wasting $90\%$ of total parameters!

**Switch Transformer Auxiliary Loss (Fedus et al. 2021):** Over a batch of $T$ tokens:

$$\mathcal{L}_{\text{aux}} = \alpha \cdot N \sum_{i=1}^{N} f_i \cdot P_i$$

where:
- **$f_i$** is the actual fraction of tokens dispatched to expert $i$:
  $$f_i = \frac{1}{T \cdot k} \sum_{t=1}^{T} \mathbb{I}(i \in \mathcal{I}_t)$$
- **$P_i$** is the mean router probability assigned to expert $i$:
  $$P_i = \frac{1}{T} \sum_{t=1}^{T} p_{t, i}$$

**Why $\sum f_i P_i$ works & where gradients flow:**
1. Notice $\sum_{i=1}^N f_i = 1$ and $\sum_{i=1}^N P_i = 1$. If routing is perfectly uniform ($f_i = P_i = \frac{1}{N}$), then $\mathcal{L}_{\text{aux}} = \alpha N \sum_{i=1}^N \frac{1}{N^2} = \alpha$. Any skew increases $\sum f_i P_i > \frac{1}{N}$.
2. **Gradient path:** Because `TopK` / `argmax` uses discrete indicator $\mathbb{I}(\cdot)$, **$f_i$ is non-differentiable ($\frac{\partial f_i}{\partial W_r} = 0$)**! Differentiability flows strictly through **$P_i$**:
   $$\frac{\partial \mathcal{L}_{\text{aux}}}{\partial p_{t, i}} = \frac{\alpha N}{T} f_i$$
   If expert $i$ is overloaded ($f_i$ large), its gradient penalty pushes router probabilities $p_{t, i}$ downward, shifting tokens to underused experts! Typical $\alpha \in [0.001, 0.02]$.

**DeepSeek-V3 Auxiliary-Loss-Free Load Balancing (2024):** Even small $\alpha$ creates gradient interference against the main language modeling loss, pulling router weights toward artificial uniformity. DeepSeek-V3 removes $\mathcal{L}_{\text{aux}}$ from backpropagation entirely and instead maintains a non-gradient dynamic bias $b_i$ added *only* during `TopK` expert selection:

$$\mathcal{I} = \text{TopK}(\mathbf{p} + \mathbf{b},\; k), \qquad g_i(\mathbf{x}) = \frac{p_i}{\sum_{j \in \mathcal{I}} p_j} \quad (\text{using raw } p_i, \text{ not } p_i + b_i)$$

After each training step, if expert $i$'s token load exceeds the batch mean, $b_i \leftarrow b_i - \gamma$; if underloaded, $b_i \leftarrow b_i + \gamma$ (with tiny step $\gamma \approx 10^{-3}$). Because $\mathbf{b}$ never enters gradient descent and raw $p_i$ still weights the expert outputs, the router achieves near-perfect hardware balance with zero loss distortion.

**Sparse Upcycling (Dense $\to$ MoE):** Instead of training an MoE from random initialization, teams can **upcycle** a pretrained dense checkpoint by replicating its FFN weights into $N$ experts (optionally breaking symmetry with small noise or splitting wide FFNs) and inserting a freshly initialized router. Upcycling converges far faster than from-scratch MoE pretraining—though native from-scratch fine-grained MoE models eventually reach higher specialization ceilings when compute allows.

### 3. Capacity Factor & Token Dropping
Under static tensor shapes (TPUs, XLA, early GPU implementations), every expert allocates a fixed buffer of length `capacity`:

$$\text{Expert Capacity} = \left\lceil \frac{T \cdot k}{N} \cdot C_f \right\rceil$$

where $C_f$ is the **capacity factor** (typically $1.0\text{–}1.5$ during training).
- If more than `Capacity` tokens pick expert $i$, overflow tokens are **dropped**—they skip the expert completely and pass straight through the residual connection ($x + 0$), losing non-linear FFN compute!
- Raising $C_f$ reduces token drops at the cost of padded zero-compute memory/FLOPs.
- Modern GPU serving/training increasingly uses **Dropless MoE (dMoE / MegaBlocks)** via dynamic block-sparse kernels so zero tokens are ever dropped!

### 4. Expert-Choice Routing (Zhou et al. 2022)
Flip the Top-$k$ axis: instead of each token choosing its top-$k$ experts, **each expert chooses its top-$C$ tokens** across the batch ($C = \frac{T \cdot k}{N}$):
- **Pros:** Guarantees **100% perfect load balance** and zero buffer overflow by construction, with zero $\mathcal{L}_{\text{aux}}$ needed! Plus complex tokens can receive >$k$ experts while trivial tokens (`"."`) get 0.
- **Fatal Con:** Violates causality across tokens in a batch! At training, selecting top-$C$ tokens requires seeing future tokens in the sequence; at single-token autoregressive decode ($T=1$), an expert cannot compare across a sequence of tokens—limiting adoption in causal generative LLMs.

### 5. DeepSeek MoE: Fine-Grained + Shared Experts
Classic Mixtral uses $N = 8$ large experts, $k = 2$. **DeepSeek-V2/V3** introduces two structural upgrades:
1. **Fine-grained expert segmentation:** Split $8$ huge experts into $N = 160\text{–}256$ small experts and raise $k = 6\text{–}8$ (keeping active params constant!). Combinatorial routing pathways explode from $\binom{8}{2} = 28$ to $\binom{256}{8} \approx 4 \times 10^{14}$, letting experts specialize crisply.
2. **Shared experts ($K_s$ always active):** Reserve $1\text{–}2$ experts that process **every token** alongside the $k$ routed experts:
   $$\mathbf{y} = \mathbf{x} + \sum_{j=1}^{K_s} E_j^{\text{shared}}(\mathbf{x}) + \sum_{i \in \mathcal{I}} g_i(\mathbf{x})\, E_i^{\text{routed}}(\mathbf{x})$$
   Common syntactic/universal transformations live cleanly in shared experts instead of being redundantly duplicated across 50 routed experts!

### 6. Expert Parallelism (EP), All-to-All & Serving Reality
Because total parameters are massive (Mixtral 8$\times$7B $= 46.7\text{ B}$; DeepSeek-V3 $= 671\text{ B}$), experts are sharded across $P$ GPUs (**Expert Parallelism**): GPU $r$ holds experts $\{r \frac{N}{P}, \dots\}$.
- **Forward pass:** Tokens on GPU 0 routed to Expert 5 on GPU 2 must traverse an **All-to-All** collective dispatch over NVLink/InfiniBand, run the expert GEMM on GPU 2, and execute a second **All-to-All** combine back to GPU 0!
- **Serving RAM vs. Active FLOPs Paradox:** Even if only $21\text{B}$ or $37\text{B}$ parameters are active per token, **all $236\text{B}\text{–}671\text{B}$ weights must sit resident in HBM!** At small batch sizes ($B = 1\text{–}4$), each token touches different experts, forcing GPU HBM to stream scattered weights with terrible Tensor Core reuse—meaning a dense 13B model beats Mixtral 8$\times$7B in single-user latency and VRAM cost, while MoE shines at **high-concurrency batch serving** ($B \ge 64\text{–}256$) where tokens aggregate onto shared active experts!

---

## 3. Worked Numerical Example

### Part A: Load-Balancing Loss & Gradient Check ($N = 4, k = 1, T = 4, \alpha = 0.01$)
Suppose a 4-token batch produces softmax router probabilities:

1. **Balanced Case:** Each token routes to a distinct expert $[E_0, E_1, E_2, E_3]$, with $P = [0.25, 0.25, 0.25, 0.25]$ and $f = [0.25, 0.25, 0.25, 0.25]$:
   $$\mathcal{L}_{\text{aux}} = 0.01 \times 4 \times \big(4 \times 0.25 \times 0.25\big) = 0.04 \times 0.25 = \mathbf{0.010}$$
   Gradient on every probability $p_{t, i}$: $\frac{\partial \mathcal{L}_{\text{aux}}}{\partial p_{t, i}} = \frac{0.01 \times 4}{4} (0.25) = 0.0025$ (uniform—no distortion).

2. **Collapsed Case:** All 4 tokens pick $E_0$: $f = [1.0, 0, 0, 0]$, mean probabilities $P = [0.85, 0.05, 0.05, 0.05]$:
   $$\mathcal{L}_{\text{aux}} = 0.01 \times 4 \times \big(1.0(0.85) + 0 + 0 + 0\big) = 0.04 \times 0.85 = \mathbf{0.034} \quad (3.4\times \text{ penalty!})$$
   Gradient wrt $p_{t, 0}$: $\frac{0.01 \times 4}{4}(1.0) = \mathbf{0.010}$ (actively pushing $p_{t, 0}$ down), while Experts $1, 2, 3$ receive **0** penalty.

### Part B: Capacity Factor Buffer & Serving Footprint (Mixtral 8$\times$7B)
- **Buffer sizing:** Batch of $T = 4096$ tokens, $N = 8$ experts, $k = 2$ top experts, $C_f = 1.25$:
  $$\text{Capacity per expert} = \left\lceil \frac{4096 \times 2}{8} \times 1.25 \right\rceil = \lceil 1024 \times 1.25 \rceil = \mathbf{1280\text{ tokens}}$$
  Total compute slots $= 8 \times 1280 = 10{,}240$ slots ($25\%$ extra buffer headroom over the $8{,}192$ real token-expert pairs). If Expert 0 attracts $1{,}500$ tokens, $220$ tokens drop!
- **Hardware Reality (Mixtral 8$\times$7B in BF16):**
  - Total weights: $46.7\text{ B} \times 2\text{ B} = \mathbf{93.4\text{ GB}}$ (does **not** fit on a single 80GB A100 without INT4/FP8 quantization or 2 GPUs—unlike a dense 13B model at $26\text{ GB}$!).
  - Active FLOPs per token: $\approx 2 \times 12.9\text{ B} = \mathbf{25.8\text{ GFLOPs}}$ ($\sim 3.6\times$ cheaper compute than a dense 47B model!).

---

## 4. Minimal Code Pattern

```python
from __future__ import annotations
import torch
import torch.nn as nn
import torch.nn.functional as F


class SwiGLUExpert(nn.Module):
    def __init__(self, d_model: int, d_ff: int):
        super().__init__()
        self.w_gate = nn.Linear(d_model, d_ff, bias=False)
        self.w_up = nn.Linear(d_model, d_ff, bias=False)
        self.w_down = nn.Linear(d_ff, d_model, bias=False)

    def forward(self, x: torch.Tensor) -> torch.Tensor:
        return self.w_down(F.silu(self.w_gate(x)) * self.w_up(x))


class SparseMoELayer(nn.Module):
    """Top-k MoE FFN with optional shared expert and Switch auxiliary load-balancing loss."""

    def __init__(self, d_model: int, d_ff: int, n_experts: int = 8, top_k: int = 2, use_shared: bool = True):
        super().__init__()
        self.n_experts = n_experts
        self.top_k = top_k
        self.router = nn.Linear(d_model, n_experts, bias=False)
        self.experts = nn.ModuleList([SwiGLUExpert(d_model, d_ff) for _ in range(n_experts)])
        self.shared_expert = SwiGLUExpert(d_model, d_ff) if use_shared else None

    def forward(self, x: torch.Tensor, aux_alpha: float = 0.01) -> tuple[torch.Tensor, torch.Tensor]:
        B, T, D = x.shape
        x_flat = x.view(-1, D)                                 # (N_tok, D)
        n_tok = x_flat.shape[0]

        probs = F.softmax(self.router(x_flat), dim=-1)         # (N_tok, N_exp)
        topk_probs, topk_idx = torch.topk(probs, self.top_k, dim=-1)
        topk_weights = topk_probs / topk_probs.sum(dim=-1, keepdim=True)

        # Load-balancing auxiliary loss: alpha * N * sum(f_i * P_i)
        counts = torch.zeros(self.n_experts, device=x.device)
        ones = torch.ones(n_tok, device=x.device)
        for slot in range(self.top_k):
            counts.scatter_add_(0, topk_idx[:, slot], ones)
        f = counts / (n_tok * self.top_k)                      # non-differentiable fraction
        P = probs.mean(dim=0)                                  # differentiable mean prob
        aux_loss = aux_alpha * self.n_experts * (f * P).sum()

        # Dropless token dispatch
        out = self.shared_expert(x_flat) if self.shared_expert else torch.zeros_like(x_flat)
        for expert_id, expert in enumerate(self.experts):
            # Find which (token, slot) pairs selected this expert
            tok_mask, slot_idx = torch.where(topk_idx == expert_id)
            if tok_mask.numel() > 0:
                expert_out = expert(x_flat[tok_mask])
                w = topk_weights[tok_mask, slot_idx].unsqueeze(-1)
                out.index_add_(0, tok_mask, w * expert_out)

        return out.view(B, T, D), aux_loss


if __name__ == "__main__":
    moe = SparseMoELayer(d_model=128, d_ff=256, n_experts=8, top_k=2)
    x = torch.randn(2, 16, 128)
    y, loss = moe(x)
    print("MoE output:", y.shape, "| Aux balance loss:", f"{loss.item():.4f}")
```

---

## 5. Failure Modes, Tradeoffs & Production Reality

| Model | Experts ($N$) | Active ($k$) | Shared Experts | Active Params | Total Params |
| :--- | :--- | :--- | :--- | :--- | :--- |
| **Mixtral 8$\times$7B** | 8 | 2 | 0 | 12.9B | 46.7B |
| **Mixtral 8$\times$22B** | 8 | 2 | 0 | 39B | 141B |
| **DeepSeek-V2** | 160 | 6 | 2 | 21B | 236B |
| **DeepSeek-V3 / R1** | 256 | 8 | 1 | 37B | 671B |
| **Llama 4 Maverick** | 128 | 1 | 1 | 17B | 400B |
| **Qwen3-235B-A22B** | 128 | 8 | 0 | 22B | 235B |

### What Breaks First in Production
1. **Small-batch decode latency & HBM waste:** If your service handles low QPS ($B = 1\text{–}4$), each request touches different experts, leaving $85\text{–}95\%$ of resident GPU memory idle while paying full multi-GPU tensor/expert-parallel overhead. A dense 14B–32B model often achieves lower latency and $4\times$ cheaper GPU hosting!
2. **All-to-All communication stragglers:** Under Expert Parallelism across nodes, if 60% of tokens in a batch route to Expert 3 on GPU 2 (e.g., an all-code or all-Chinese prompt), every other GPU stalls waiting at the All-to-All barrier—mitigated by **device-limited routing** (restricting a token's experts to at most $M$ nodes) and **dynamic expert replication** of hot experts across GPUs during serving!
3. **Fine-tuning router collapse / overfitting:** Standard LoRA or full SFT on small domain datasets easily overfits the tiny linear router, collapsing active diversity. Best practice: lower router learning rate, freeze router weights during light SFT, or retain the load-balancing constraint.
4. **Over-regularization homogenization:** Cranking $\alpha$ too high forces uniform routing regardless of token semantics, turning specialized experts into redundant blurry clones.

---

## 6. Interview Angles

### Q1 (Easy): How does MoE achieve 400B+ parameter capacity at ~20B dense compute, and why can't you serve Mixtral 8$\times$7B on a single 24GB GPU?
**Answer:** MoE replaces each dense FFN with $N$ independent expert FFNs and uses a learned linear router to evaluate only the top-$k$ experts per token. Because Attention stays shared and only $k/N$ experts execute per token, **active FLOPs** match a much smaller dense model (12.9B for Mixtral 8$\times$7B), while total capacity scales with all $N$ experts (46.7B). However, you cannot predict upfront which experts the next token will request—**all 46.7B weights must remain loaded in GPU HBM simultaneously** ($\sim 93.4\text{ GB}$ in BF16, or $\sim 25\text{ GB}$ in aggressive 4-bit quantization + KV cache), making Mixtral far too large for a 24GB GPU even though its FLOPs match a 13B model.

**Cross-questions to expect:**
- *What happens to KV cache size in an MoE model?* -> MoE makes the **FFN** sparse, not Attention! KV cache size depends only on layers, $n_{\text{kv}}$, and $d_h$—so Mixtral 8$\times$7B's KV cache matches a standard 32-layer GQA model, not an 8$\times$ bigger cache!
- *Can you offload inactive experts to CPU RAM to fit on 24GB?* -> Offloading experts over PCIe ($32\text{ GB/s}$ vs HBM $2\text{–}3\text{ TB/s}$) adds tens of milliseconds per layer when cache misses occur—viable only for offline/low-throughput local use, unusable for real-time API serving.

**Trap:** Assuming MoE shrinks VRAM proportionally to active parameters. MoE saves **compute FLOPs**, *not* weight memory—total weight RAM scales with total parameters!

### Q2 (Medium): Explain the Switch Transformer load-balancing loss $\alpha N \sum f_i P_i$. Why is $f_i$ non-differentiable, where do gradients come from, and how do DeepSeek's shared experts + loss-free balancing improve on it?
**Answer:** Without balancing, early gradient advantage causes a feedback loop where 1–2 experts win nearly all tokens (**expert collapse**), leaving other experts untrained. In $\mathcal{L}_{\text{aux}} = \alpha N \sum f_i P_i$, $f_i$ is the discrete fraction of tokens dispatched to expert $i$, which comes from `TopK`/`argmax` and has zero gradient. $P_i$ is the continuous mean softmax router probability for expert $i$, providing the gradient $\frac{\partial \mathcal{L}_{\text{aux}}}{\partial p_{t,i}} = \frac{\alpha N}{T} f_i$—penalizing probabilities assigned to currently overloaded experts. DeepSeek improves this in two ways: (1) adding always-active **shared experts** absorbs universal common knowledge so routed experts don't waste slots duplicating basics while splitting into $160\text{–}256$ fine-grained experts; and (2) DeepSeek-V3 introduces **aux-loss-free balancing** using a tiny non-gradient bias $b_i$ inside `TopK` selection, avoiding gradient interference with the primary LM loss.

**Cross-questions to expect:**
- *If routing fractions $f_i$ are uniform across experts ($1/N$), does that guarantee your MoE router learned meaningful specialization?* -> No! A router could route uniformly based on superficial positional parity or random hash—balanced load is necessary for hardware utilization, not sufficient proof of semantic specialization; inspect routing entropy per token and downstream ablation.
- *What happens if $\alpha$ is set too large (say $\alpha = 1.0$)?* -> Load-balancing overwhelms language modeling loss, forcing uniform unspecialized routing where every expert becomes an averaged clone.

**Trap:** Saying $\mathcal{L}_{\text{aux}}$ pushes gradients through $f_i$. $f_i$ is a step-function count; gradients flow *only* through the mean router probabilities $P_i$ weighted by $f_i$.

### Q3 (Hard): Why does Expert-Choice routing break autoregressive inference, and how do Expert Parallelism (EP) and batch size interact to make or break MoE serving economics?
**Answer:** In Expert-Choice routing, each expert picks its top-$C$ tokens *across* the batch/sequence instead of tokens picking experts—guaranteeing perfect load balance and zero drops during training. However, during autoregressive decoding ($T_{\text{new}} = 1$ token per sequence), a sequence cannot inspect future tokens to decide whether an expert picks it, and a small batch doesn't have enough tokens per request to fill fixed top-$C$ expert buffers cleanly without leaking cross-request dependencies! Meanwhile, in **Expert Parallelism**, sharding 256 experts across GPUs requires two **All-to-All** collectives per layer. At large API batch sizes ($B \ge 128$), tokens aggregate cleanly onto each GPU's experts, turning expert matmuls compute-bound and amortizing total parameter RAM. At small batch sizes ($B = 1\text{–}8$) or skewed batches (one hot expert), all-to-all latency and unbatched scattered HBM weight reads make MoE *slower* and more expensive per token than a smaller dense model!

**Cross-questions to expect:**
- *How do modern serving engines like vLLM/SGLang scale MoE efficiently across 8×H100 or multi-node clusters?* -> Combining **Data Parallelism for Attention** (shrinking KV replication!) with **Expert Parallelism for FFN** (maximizing aggregated token batch size per expert across all DP workers!), overlapping All-to-All communication with compute, and replicating hot experts across GPUs!
- *How do capacity factor $C_f$ and token dropping differ between training and inference?* -> Static-buffer training sets $C_f \approx 1.25$ and silently drops overflowing tokens (passing residual only); inference sets $C_f = 2.0+$ or uses **dropless block-sparse kernels (MegaBlocks)** because dropping user tokens degrades output quality unpredictably.

**Trap:** Pricing an MoE service strictly by active FLOPs (`37B active -> same cost as a 37B dense model`). Total HBM footprint (`671B` weights), multi-node NVLink/IB All-to-All traffic, and minimum batch size required to saturate experts dominate real-world TCO.

---

## 7. Takeaways & Connections

- **Key Takeaways:**
  - MoE replaces dense FFNs with $N$ sparse experts + top-$k$ routing, decoupling **capacity/VRAM ($N$)** from **per-token FLOPs ($k$)**.
  - Prevent **expert collapse** via Switch load-balancing loss $\alpha N \sum f_i P_i$ (gradients flow through $P_i$) or DeepSeek-V3's aux-loss-free dynamic bias; use **shared + fine-grained experts** to eliminate redundancy.
  - MoE shines at **high-concurrency batched serving** with Expert Parallelism + All-to-All overlap, while dense models still win low-batch / memory-constrained deployments.
- **Next & Related Topics:**
  - Dense FFN & $12 L d^2$ parameter baseline: [Transformer Block Internals](../08-transformer-and-nlp-foundations/04-transformer-block-internals.md)
  - Sub-quadratic sequence models often paired with MoE (e.g., Jamba): [State Space Models (Mamba) & Hybrid Architectures](./04-ssm-mamba-and-hybrid-architectures.md)
  - Distributed EP, TP, and NVLink/InfiniBand scaling: [GPU Hardware, Interconnects & Parallelism](../12-inference-serving-and-ai-infra/05-gpu-hardware-interconnects-and-parallelism.md)
  - Deciding Dense vs MoE for your workload: [Choosing the Right Architecture](./05-choosing-the-right-architecture.md)
