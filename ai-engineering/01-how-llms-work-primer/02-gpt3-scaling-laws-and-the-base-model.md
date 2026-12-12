---
module: "01 — How LLMs Work Primer"
topic: "GPT-3, Scaling Laws, and the Base Model"
subtopic: "In-context learning, base completion vs. chat, Kaplan vs. Chinchilla, overtraining"
prerequisites: ["01-from-ngrams-to-the-first-pretrained-transformers.md"]
difficulty: "beginner"
tags: ["llm-primer", "gpt-3", "in-context-learning", "scaling-laws", "chinchilla", "overtraining"]
status: "unread"
---
# GPT-3, Scaling Laws, and the Base Model

```mermaid
flowchart TD
    GPT2["GPT-2 (2019): Small scale, weak zero-shot"] --> GPT3["GPT-3 (2020): 175B params, In-Context Learning"]
    GPT3 --> KAP["Kaplan (2020): Put most compute into Model Size N"]
    KAP --> CHIN["Chinchilla (2022): Balance N and Tokens D (20:1)"]
    CHIN --> OVER["Modern Serving Era (Llama 3 8B): Deliberately Overtrain Small N"]
```

## 1. The Problem & Intuition

In 2019, adapting a pretrained Transformer to a new product feature still meant collecting labeled examples and running a gradient fine-tune. That breaks down fast when your product needs fifty different classification, extraction, and drafting behaviors.

**GPT-3 (2020)** flipped the paradigm without changing the training loss at all. By scaling a causal decoder to **175 billion parameters** across web-scale text, a surprising behavior emerged: **in-context learning**. Paste two or three input-output examples right inside your prompt, and the frozen model mimics the pattern on a fresh input in a single forward pass—with **zero weight updates**. Overnight, one pretrained **base model** replaced dozens of bespoke fine-tuned checkpoints.

Yet GPT-3 immediately exposed two crucial lessons every AI engineer must understand:
1. **A base model completes documents; it does not answer questions.** Prompt a raw base model with `"Explain recursion"` and it may continue with `"2. Explain dynamic programming 3. Explain graph search"`—because on the internet, exam questions are often followed by more exam questions!
2. **Compute-optimal training is NOT inference-optimal.** Early teams following Kaplan et al. (2020) built giant models starved of training text. **Chinchilla (2022)** proved you get far lower loss for the same GPU budget by feeding ~**20 tokens per parameter**. Modern labs then pushed even further—deliberately **overtraining smaller models** (such as training Llama 3 8B on **15 trillion tokens**) because you pay the extra pretraining cost *once*, while you pay for parameter count on *every single user request* forever.

## 2. First-Principles Mechanics & Math

### 2.1 In-Context Learning vs. Gradient Fine-Tuning

Under the hood, GPT-3 trained on the exact same next-token objective as GPT-2:

$$\mathcal{L} = -\frac{1}{T}\sum_t \log P_\theta(x_t \mid x_{<t})$$

Why do few-shot examples in the prompt steer a frozen model? Because attention layers read the prompt prefix `(Example 1 -> Label 1, Example 2 -> Label 2, Query ->)` and route activations that mirror the statistical pattern of the examples. **Crucial engineering distinction:** the model weights $\theta$ never change during in-context learning. You pay for those demonstration tokens on *every* API request (inside prefill latency and input token cost).

### 2.2 The $C \approx 6ND$ Training Budget & Three Regimes

Training a dense Transformer decoder takes roughly **6 floating-point operations (FLOPs) per parameter per training token** (~2 FLOPs for the forward pass and ~4 FLOPs for backpropagation gradients):

$$C \approx 6 N D$$

where $N$ is model parameter count and $D$ is total training tokens read. Given a fixed GPU cluster budget $C$, how should you split $N$ vs. $D$?

| Regime | Strategy | Ratio ($D / N$) | Why Teams Did It (or Switched) |
|---|---|---|---|
| **Kaplan Era (2020)** | Scale $N$ aggressively; read relatively fewer tokens | $\sim 1\text{–}5$ tok/param | Thought bigger parameter capacity mattered most; models ended up under-trained (GPT-3 175B saw only 300B tokens $\approx 1.7\times$) |
| **Chinchilla Optimal (2022)** | Scale $N$ and $D$ in tandem to minimize *training* loss for fixed FLOPs $C$ | **$\approx 20$ tok/param** | Proved a smaller model (Chinchilla 70B @ 1.4T tokens) beats a giant under-trained model (Gopher 280B @ 300B tokens) using the *same* compute! |
| **Modern Overtraining (2024+)** | Fix a fast, cheap serving size $N$, then feed massive tokens $D$ | **$100\text{–}2{,}000+$ tok/param** | Example: **Llama 3 8B on 15T tokens ($\approx 1{,}875\times$)**. Higher one-time training bill buys dramatically cheaper lifetime serving VRAM and faster decode speed |

*(Want the stability tricks, learning-rate schedules, and power-law exponents? See [Scaling Laws & Training Stability](../10-pretraining-alignment-and-reasoning/02-scaling-laws-and-training-stability.md).)*

## 3. Worked Numerical Example

Compare **training optimality** vs. **serving amortization** with exact $C \approx 6ND$ numbers.

### Part A — Kaplan vs. Chinchilla at Fixed Compute ($C = 1.2 \times 10^{22}$ FLOPs)

- **Allocation 1 (Chinchilla-balanced):** $N = 10\text{B}$ parameters, $D = 200\text{B}$ tokens:
  $$C = 6 \times (10 \times 10^9) \times (200 \times 10^9) = 1.2 \times 10^{22}\text{ FLOPs} \quad (20\text{ tok/param})$$
- **Allocation 2 (Kaplan-wide, token-starved):** $N = 40\text{B}$ parameters, $D = 50\text{B}$ tokens:
  $$C = 6 \times (40 \times 10^9) \times (50 \times 10^9) = 1.2 \times 10^{22}\text{ FLOPs} \quad (1.25\text{ tok/param})$$

Both cost the exact same cluster time, yet the 10B model achieves better accuracy *and* takes **$4\times$ less GPU memory** when deployed.

### Part B — Why Llama 3 Overtrained 8B on 15 Trillion Tokens

Suppose your fixed cluster budget is $C = 7.2 \times 10^{23}$ FLOPs:
- **Chinchilla-near 70B run:** $N = 70\text{B}$, $D = 1.714\text{T}$ tokens ($\approx 24.5\text{ tok/param}$):
  $$C = 6 \times (70 \times 10^9) \times (1.714 \times 10^{12}) \approx 7.2 \times 10^{23}\text{ FLOPs}$$
- **Overtrained 8B run:** $N = 8\text{B}$, $D = 15\text{T}$ tokens ($1{,}875\text{ tok/param}$):
  $$C = 6 \times (8 \times 10^9) \times (15 \times 10^{12}) = 7.2 \times 10^{23}\text{ FLOPs}$$

Look at what happens **after training finishes**, when millions of users call the model in production:
- **70B weights (BF16 = 2 bytes/param):** $140\text{ GB}$ VRAM (needs multi-GPU node or aggressive quantization), and every single generated token streams **70 GB** of FP8 weights from GPU memory!
- **8B weights (BF16 = 2 bytes/param):** **$16\text{ GB}$ VRAM** (8 GB in FP8—fits easily on **one single GPU**), streaming **$8.75\times$ less memory per token**, delivering roughly **$8\times$ faster single-stream decode** and dramatically lower cost per 1M tokens forever!

## 4. Minimal Code Pattern

This Python 3.9+ training-vs-serving trade-off calculator lets you check whether an architecture sits near Chinchilla balance or serving-amortized overtraining—and estimates GPU VRAM and memory-bandwidth ceilings:

```python
from __future__ import annotations
from dataclasses import dataclass


@dataclass(frozen=True)
class ModelRunPlan:
    name: str
    params_b: float
    tokens_t: float

    @property
    def flops(self) -> float:
        return 6.0 * (self.params_b * 1e9) * (self.tokens_t * 1e12)

    @property
    def tokens_per_param(self) -> float:
        return (self.tokens_t * 1e12) / (self.params_b * 1e9)

    def weights_gb(self, bytes_per_param: int = 2) -> float:
        return self.params_b * bytes_per_param  # 1B params * 2B (BF16) ~ 2 GB

    def max_decode_tps(self, hbm_bw_gb_s: float = 3350.0, bytes_per_param: int = 1) -> float:
        """Single-stream roofline ceiling (H100 ~ 3,350 GB/s HBM3, FP8 = 1 B/param)."""
        return hbm_bw_gb_s / self.weights_gb(bytes_per_param)


if __name__ == "__main__":
    plans = [
        ModelRunPlan("Chinchilla-10B (20:1)", params_b=10.0, tokens_t=0.2),
        ModelRunPlan("Chinchilla-near-70B", params_b=70.0, tokens_t=1.714),
        ModelRunPlan("Overtrained-8B (Llama3-scale)", params_b=8.0, tokens_t=15.0),
    ]
    for p in plans:
        print(
            f"{p.name:30s} | FLOPs={p.flops:.2e} | D/N={p.tokens_per_param:6.1f}x "
            f"| BF16={p.weights_gb(2):5.1f}GB | FP8 ceiling={p.max_decode_tps(bytes_per_param=1):5.1f} tok/s"
        )
```

## 5. Failure Modes, Tradeoffs & Production Reality

| Failure Mode | Symptom | Root Cause | Fix |
|---|---|---|---|
| **Base model shipped directly** | Prompt `"Write a Python parser"` returns a numbered list of other coding prompts | Next-token web pretraining completes document genre, not user intent | Run SFT & preference alignment (Lesson `03`) |
| **Chinchilla literalism** | Team halts training a 7B model at 140B tokens (`20:1`) and quality lags in production | Chinchilla optimizes *one-time training FLOPs*, ignoring *lifetime inference cost* | Overtrain small deployment-sized checkpoints well past `20:1` |
| **Few-shot prompt bloat** | Pasting 25 examples fixes accuracy on evals, then blows TTFT and doubles API bills | In-context examples consume prefill compute on every single request | Use prefix caching (`03-03`) or distill stable patterns via fine-tuning (`11`) |
| **Contaminated scaling charts** | Validation perplexity drops smoothly, yet real user queries fail | Benchmark test sets leaked into web pretraining crawl | Run strict n-gram/embedding decontamination (`10-01`) and keep private holdouts |

**What breaks first when teams quote "$C \approx 6ND$"?** They cite total training FLOPs without checking *inference* economics or *data deduplication*. Training a 7B model on 15 trillion deduplicated tokens beats 15 trillion raw noisy web crawl tokens—and beats a 70B model if your product SLA requires 150 tokens/sec on a single GPU.

## 6. Interview Angles

### Q1 (Easy): What is in-context learning, and why doesn't it update the model's weights?
**Answer:** In-context learning (popularized by GPT-3) is the emergent ability of a large pretrained model to infer a task pattern from demonstrations placed directly in the prompt prefix. Under the hood, self-attention propagates those examples across the forward pass to condition the next-token probabilities—no backpropagation or gradient step occurs, so model weights stay completely frozen. The trade-off is paying for those prompt tokens in latency and cost on every request.

**Cross-questions to expect:**
- *If weights don't change, why did a base GPT-3 model still fail as a drop-in chatbot?* -> Without instruction tuning, it predicts whatever web document genre matches the prompt—often continuing a question with another question instead of giving a helpful answer.

**Trap:** Describing few-shot prompting as "lightweight fine-tuning of the weights on the fly." No weights are modified during inference.

### Q2 (Medium): Explain why Chinchilla (`20:1`) overturned Kaplan scaling—and why modern open-weight teams deliberately break the Chinchilla rule anyway.
**Answer:** Kaplan et al. (2020) overestimated how much compute should go into parameter count $N$, leading to giant token-starved models. Chinchilla (2022) showed that for minimizing *training* loss per FLOP ($C \approx 6ND$), $N$ and training tokens $D$ should scale roughly equally at ~**20 tokens per parameter**. However, Chinchilla optimizes **training cost**, not **total lifetime serving cost**. If millions of users query a model over a year, serving an 8B model costs roughly $9\times$ less VRAM and memory bandwidth per token than a 70B model—so modern labs deliberately overtrain 3B–8B models on 10T–15T tokens (`1,000+` tokens/param).

**Cross-questions to expect:**
- *Does overtraining have diminishing returns?* -> Yes: loss follows a power law, so going from 1T to 15T tokens on 8B hits a capacity ceiling where raw knowledge memorization saturates compared to a 70B model.

**Trap:** Calling an overtrained 8B model "Chinchilla-optimal." It explicitly trades training FLOP efficiency for lower inference TCO.

### Q3 (Hard): A team wants to switch from 12-shot prompting on a frontier API to fine-tuning an 8B model. What cost and architectural shifts should they measure first?
**Answer:** Twelve long examples might add ~1,500–2,500 input tokens to *every* call, inflating both TTFT prefill latency and per-request input spend (though prefix caching can cut static prefix billing by ~90%). Moving to a fine-tuned 8B model bakes that behavior into weights, shrinking the prompt to ~100 tokens and enabling single-GPU serving. However, before switching, verify: (1) task eval parity on edge cases (remember accuracy drops trigger costly human escalations!), (2) whether prefix caching on the API already eliminates most of the cost pain, and (3) whether the task relies on mutable world knowledge (which requires RAG, not fine-tuning).

**Cross-questions to expect:**
- *How many tokens per second does an 8B FP8 model realistically hit vs. 70B?* -> Memory-bandwidth roofline scales inversely with active weight bytes read per token (~$8.75\times$ higher theoretical ceiling for 8B over 70B dense).

**Trap:** Ignoring **prefix caching** when evaluating few-shot API cost vs. fine-tuning—often prefix caching + prompt cleanup solves 80% of the cost problem in an afternoon with zero MLOps burden.

## 7. Takeaways & Connections

- **GPT-3 made the frozen base model useful** via in-context learning, while exposing the gap between *text completion* and *instruction following*.
- **$C \approx 6ND$ governs training allocation:** Chinchilla balances compute at ~20 tokens/param; production serving pushes teams to overtrain smaller $N$ (`1,000+` tokens/param).
- **Next:** Turn that raw document-completer into an assistant in [Instruction Tuning and RLHF](./03-instruction-tuning-and-rlhf.md).
- **Deep dive:** For loss-curve stability, learning rate schedules, and data mixing, see [Scaling Laws & Training Stability](../10-pretraining-alignment-and-reasoning/02-scaling-laws-and-training-stability.md).
