---
module: "18 — How LLMs Are Trained"
topic: "The Modern Dense Decoder"
subtopic: "Pre-norm, RMSNorm, SwiGLU, RoPE, and the LLaMA block"
prerequisites:
  - "18-how-llms-are-trained/07-from-the-2017-transformer-to-the-first-blocks.md"
difficulty: advanced
tags:
  - rope
  - rmsnorm
  - swiglu
  - llama
  - pre-norm
status: unread
---

# The Modern Dense Decoder

```mermaid
flowchart TD
    X["Residual stream"] --> RN1["RMSNorm"]
    RN1 --> ATT["Causal attention<br/>RoPE on Q and K"]
    X --> ADD1["+"]
    ATT --> ADD1
    ADD1 --> RN2["RMSNorm"]
    RN2 --> FFN["SwiGLU FFN<br/>three matrices, gated"]
    ADD1 --> ADD2["+"]
    FFN --> ADD2
    ADD2 --> NEXT["Next block"]
```

## 1. The Problem & Intuition

By 2023 the open models that people actually fine-tuned had converged on one dense block. It is still a causal decoder with a residual stream, attention, and a feed-forward network. Four substitutions distinguish it from the 2017 drawing.

LayerNorm lost its mean subtraction and became RMSNorm. The ReLU expansion became a gated SwiGLU, with a third matrix so the parameter count could stay in the same budget. Absolute position vectors became rotary positions applied to queries and keys. Biases on the linear layers were dropped. LLaMA is the paper that made this combination the default you are expected to draw. PaLM had already shown a parallel attention-plus-FFN schedule for throughput. That one did not become universal. The four substitutions did.

None of this changes the next-token loss. It changes how deep a stack you can train, how the model measures distance, and how much of the FFN is wasted on units that are off.

## 2. First-Principles Mechanics & Math

### 2.1 RMSNorm

LayerNorm subtracts the mean of the activations and divides by their standard deviation, then applies a learned gain. RMSNorm keeps the gain and the division by the root-mean-square, and skips the mean:

$$\mathrm{RMSNorm}(x) = \frac{x}{\sqrt{\frac{1}{d}\sum_i x_i^2 + \epsilon}} \odot g$$

The mean subtraction is a synchronization across the hidden vector and, in practice, was not earning its cost. Pre-norm plus RMSNorm is the stable default. The final RMSNorm before the language-model head stays, because the residual stream itself is never normalized by the pre-norm block.

### 2.2 SwiGLU spends the same parameter budget on a gate

A ReLU FFN is $W_2\,\mathrm{ReLU}(W_1 x)$, two matrices, hidden size $4d$, about $8d^2$ parameters. A gated linear unit is

$$\mathrm{SwiGLU}(x) = W_2\big(\mathrm{SiLU}(W_x x) \odot W_g x\big)$$

Three matrices. If each stayed at hidden size $4d$, the FFN would jump from $8d^2$ to $12d^2$ and you would not know whether the gain was the gate or the extra weights. The LLaMA adjustment sets the hidden size near $\tfrac{2}{3}\cdot 4d = \tfrac{8}{3}d$, often rounded to a multiple of a power of two. Three matrices at that width are

$$3 \cdot d \cdot \tfrac{8}{3}d = 8d^2$$

the same budget as the ReLU FFN. The gate can zero a unit. ReLU also zeroes units, but it zeroes them with a single linear map. The gate is a second linear map, so "off" can depend on features that are not the ones being passed through.

### 2.3 RoPE puts distance in the score

Rotary position embeddings multiply each pair of query and key coordinates by a 2-D rotation that depends on the token index. In one pair of dimensions, position $m$ rotates by $m\theta$. The dot product between a query at $m$ and a key at $n$ depends on $m-n$, not on $m$ and $n$ separately. Relative distance becomes a property of the score. That is why the same block can be continued at a longer context by rescaling the angles or the base frequency, instead of inventing new position rows.

ALiBi, a linear penalty on attention logits by distance, was the competing 2021 idea and shipped in BLOOM. RoPE won the next generation of decoders because it composes with efficient attention kernels and with the extrapolation tricks (NTK-aware scaling, YaRN) used in mid-training. Those tricks are a continuation of this block, not a new block. They belong to the mid-train row of [the 2026 stack](06-the-training-stack-through-2026.md).

### 2.4 What did not stick

PaLM computed attention and the FFN in parallel from the same normalized input and added both residuals at once. It saves a bit of depth on the critical path of a giant TPU run. Later open decoders mostly went back to the serial pre-norm block because it is easier to train at smaller scale and the quality difference was not decisive. Parallel residuals are an implementation schedule. SwiGLU, RMSNorm, and RoPE are the architecture.

## 3. Worked Numerical Example

**Gate budget.** $d = 4096$. A ReLU FFN at $4d$ has

$$2 \times 4096 \times 16384 = 134{,}217{,}728$$

parameters. SwiGLU at hidden size $\tfrac{8}{3}\times 4096 \approx 10923$, rounded to $11008$ in the LLaMA-style choice, has three matrices:

$$3 \times 4096 \times 11008 = 135{,}266{,}304$$

About the same $1.35 \times 10^8$ weights. You did not buy a bigger FFN. You bought a gate.

**One rotary pair.** Query vector $(1, 0)$ at a position whose angle is $\pi/2$. The rotation sends it to $(\cos\pi/2,\ \sin\pi/2) = (0, 1)$. A key $(1, 0)$ at angle $0$ stays $(1, 0)$. Their dot product is $0$. The same query and key at the same position are rotated by the same matrix, and a shared rotation preserves the dot product. The score moved because the positions differed, which is the property absolute embeddings never wrote down explicitly.

## 4. Minimal Code Pattern

```python
import math


def swiglu_hidden(d_model: int) -> int:
    """LLaMA-style width: 2/3 of the old 4d expansion, rounded to a multiple of 256."""
    raw = int(2 * 4 * d_model / 3)
    return ((raw + 255) // 256) * 256


def rope_pair(x0: float, x1: float, angle: float) -> tuple[float, float]:
    """Rotate one 2-D pair. This is the whole of RoPE on those two axes."""
    c, s = math.cos(angle), math.sin(angle)
    return (x0 * c - x1 * s, x0 * s + x1 * c)


hidden = swiglu_hidden(4096)
params = 3 * 4096 * hidden
print(hidden, params)
print(tuple(round(v, 4) for v in rope_pair(1.0, 0.0, math.pi / 2)))
```

The prints are `11008`, `135266304`, and `(0.0, 1.0)`. The first two are the parameter-matched gate. The last is a query that started on the first axis and, one right-angle of position later, lies on the second.

## 5. Failure Modes, Tradeoffs & Production Reality

| Failure mode | Symptom | Root cause | Fix |
|---|---|---|---|
| RoPE past the trained length | The model attends as if distant tokens were at a familiar nearby offset | Angles at long range were never in the optimization | Mid-train at the longer length, with YaRN or a larger RoPE base |
| SwiGLU at full $4d$ | The ablation "wins" and you cannot tell why | Three matrices at the old width added 50% more FFN parameters | Compare at matched $8d^2$ |
| Dropping the final norm | Logits explode on long prompts | Pre-norm never normalizes the residual stream itself | Keep the final RMSNorm before the head |
| Biases added back "for capacity" | A small gain, a messier checkpoint, no change to the scaling story | The LLaMA block dropped biases because they were not worth the code | Leave them out unless an ablation on your run says otherwise |
| Treating YaRN as a new architecture | You expect zero-shot long context from a short-context checkpoint | Scaling the RoPE angles is a continuation method, and it still wants training | Continued pretraining on long documents |

**What breaks first when this block is trained at a context it will never be served at:** nothing architectural. You paid for RoPE features you will not use, and you did not pay for the ones you will. Context length is a training decision on top of this block, not a property RoPE grants for free.

## 6. Interview Angles

### Q1 (Easy): Draw the dense decoder used by LLaMA-style models and name the four changes from the 2017 block.

**Answer:** Pre-norm residual, RMSNorm instead of LayerNorm, SwiGLU instead of ReLU at a matched parameter count, RoPE on queries and keys instead of absolute position vectors. Biases on the linear maps are gone. The stack is decoder-only. The loss is still next token.

**Cross-questions to expect:**

- *Why three matrices if the parameter count is unchanged?* The third matrix is the gate. Matched parameters are how you know the gate is the experiment.

**Trap:** Calling this block "a Transformer" with no further detail. The interviewer wants the four substitutions.

### Q2 (Medium): A query and a key are rotated by angles $m\theta$ and $n\theta$. Why does the dot product depend on $m-n$?

**Answer:** Rotating both vectors by the same angle preserves their dot product, because rotation is orthogonal. Rotating the query by $m\theta$ and the key by $n\theta$ is the same as rotating the query by $(m-n)\theta$ and leaving the key fixed, up to that shared orthogonality. The score is a function of the offset. Absolute embeddings never gave you that identity. Full expansion in $d$ dimensions is one such pair per two coordinates, with a different base angle $\theta$ so nearby and far offsets live on different frequencies. See [positional encodings](../02-transformer-and-nlp-foundations/05-positional-encodings-and-context-extension.md).

**Cross-questions to expect:**

- *Why can you extend context by changing the RoPE base instead of adding rows?* The position is an angle, not a learned table. Changing the base rescales which offsets land in which frequencies. You still need to train on long sequences if you want the weights to use them.

**Trap:** Saying RoPE "adds a position vector like BERT." It multiplies $Q$ and $K$. It is not an additive embedding on the residual stream.

### Q3 (Hard): PaLM's parallel block and LLaMA's serial block compute the same two functions. Why did serial pre-norm win the open ecosystem?

**Answer:** Parallel attention and FFN remove one sequential step inside the layer, which matters when the cluster is large enough that communication and pipeline bubbles dominate. At the scale most groups train, the serial pre-norm block is the one with published stability, kernels, and fine-tunes. Quality was close enough that ecosystem convergence beat the throughput trick. If you are designing a run on tens of thousands of accelerators, parallel residuals are worth an ablation. If you are adapting Llama, you do not quietly rewrite the block.

**Cross-questions to expect:**

- *Does the parallel block change the loss?* No. It changes the schedule of the same two sublayers.

**Trap:** Listing every 2022 systems trick as part of the architecture. FlashAttention computes the same attention. It is not a new block. It is why this block could be trained at long $T$.

## 7. Takeaways & Connections

- The dense decoder you should be able to draw is pre-norm, RMSNorm, SwiGLU at a matched $8d^2$, and RoPE.
- SwiGLU's third matrix is a gate, not a free increase in width. At $d = 4096$ the rounded hidden size $11008$ keeps the FFN near $1.35 \times 10^8$ parameters.
- RoPE makes the score depend on relative offset. Longer context is still a training job.
- Capacity and cache come next: [attention variants, MoE, and hybrids](09-attention-moe-and-hybrid-blocks.md).
- Norm and FFN details: [transformer block internals](../02-transformer-and-nlp-foundations/04-transformer-block-internals.md).
