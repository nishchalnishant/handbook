---
module: "18 — How LLMs Are Trained"
topic: "From the 2017 Transformer to the First LLM Blocks"
subtopic: "Post-norm, absolute positions, multi-head attention, ReLU and GELU FFNs"
prerequisites:
  - "02-transformer-and-nlp-foundations/04-transformer-block-internals.md"
  - "18-how-llms-are-trained/01-from-ngrams-to-the-first-pretrained-transformers.md"
difficulty: intermediate
tags:
  - architecture
  - transformer
  - post-norm
  - absolute-positions
  - multi-head-attention
status: unread
---

# From the 2017 Transformer to the First LLM Blocks

```mermaid
flowchart LR
    T17["2017 encoder-decoder<br/>post-norm, sinusoids, ReLU"] --> GPT["2018 GPT<br/>decoder only, learned positions"]
    T17 --> BERT["2018 BERT<br/>encoder only, learned positions"]
    GPT --> GPT2["GPT-2<br/>pre-norm, still absolute positions"]
    BERT --> SCALE["Same block, more layers<br/>until depth and length break it"]
```

## 1. The Problem & Intuition

Lesson 01 followed the training objective. The block those objectives ran inside also changed, and the 2017 version is not the block inside a current decoder.

The original Transformer is an encoder-decoder built to translate. Each sublayer is followed by a residual add and then a LayerNorm. Positions are absolute sinusoids added once at the input. The feed-forward network is a two-layer ReLU expansion to four times the model width. Multi-head attention gives every head its own queries, keys, and values. That design was enough to beat recurrent translation models. It was not yet a stable recipe for a 100-layer causal language model, and the absolute positions had no clean way to read a longer document than they were trained on.

GPT and BERT did not invent a new block so much as they picked one half of this one. GPT kept the causal decoder. BERT kept the bidirectional encoder. The architectural arguments that come later, pre-norm, RoPE, gated FFNs, grouped-query attention, only make sense once you can see what this first block was paying for.

## 2. First-Principles Mechanics & Math

### 2.1 One residual block, post-norm

The 2017 sublayer is post-norm:

$$y = \mathrm{LayerNorm}(x + \mathrm{Sublayer}(x))$$

The residual is added first, then normalized. That keeps activations on a convenient scale for the next layer when the stack is shallow, which a translation model was. In a deep language-model stack the gradient to early layers is multiplied by the LayerNorm derivative on every step down. Pre-norm, which GPT-2 adopted, flips the order so the residual path is a clean skip:

$$y = x + \mathrm{Sublayer}(\mathrm{LayerNorm}(x))$$

The skip no longer passes through a norm. Deep decoders became trainable without the careful learning-rate warmup the original post-norm stack demanded. BERT itself stayed closer to post-norm. The line that continues into LLaMA is the GPT-2 order, not the 2017 order.

### 2.2 Where the parameters sat

Ignore biases. For width $d$ and an FFN hidden size $d_{\mathrm{ff}} = 4d$, one block holds

$$P_{\mathrm{attn}} = 4d^2, \qquad P_{\mathrm{ffn}} = 2 \cdot d \cdot 4d = 8d^2$$

Four $d \times d$ matrices for $Q$, $K$, $V$, and the output projection. Two matrices for the ReLU expansion and the projection back. The feed-forward network is twice the attention parameters. That ratio is why later capacity tricks, mixture-of-experts especially, replace the FFN and leave attention dense. Attention is the communication. The FFN is where most of the weights, and most of the memorized facts, sit.

Multi-head attention does not change that count if the heads partition $d$. Eight heads of size $d/8$ and one head of size $d$ are the same number of parameters. The heads buy different subspaces, not a bigger matrix.

### 2.3 Positions were an embedding, not a rotation

Sinusoidal positions, and the learned absolute embeddings GPT and BERT actually used, are vectors added to the token embedding at the input. Position 5 is a fixed vector, whether the previous tokens were a short sentence or a long document. Nothing in the attention score explicitly depends on the distance between query and key. The model can learn to use the absolute vectors, and it does, inside the lengths it trained on. Past that length the position vectors are either unseen (learned embeddings) or a phase the model never optimized (sinusoids at untrained offsets). Length extrapolation is the failure this choice leaves for the next lesson.

### 2.4 What GPT and BERT each threw away

| Piece | 2017 Transformer | GPT line | BERT line |
|---|---|---|---|
| Stack | Encoder and decoder, cross-attention | Decoder only, causal mask | Encoder only, bidirectional |
| Norm | Post-norm | Pre-norm from GPT-2 | Post-norm |
| Nonlinearity | ReLU | GELU | GELU |
| Positions | Sinusoids | Learned absolute | Learned absolute |
| Product | Translate a sentence | Continue a document | Classify or fill a blank |

Cross-attention, the decoder reading the encoder, is the piece chat models deleted and retrieval systems later reinvented outside the weights. A current assistant does not have a separate encoder in the forward pass. If it needs a document, the document is more tokens in the same causal sequence, or a tool call.

## 3. Worked Numerical Example

Take $d = 512$, the original base width, and $d_{\mathrm{ff}} = 2048$.

$$P_{\mathrm{attn}} = 4 \times 512^2 = 1{,}048{,}576$$

$$P_{\mathrm{ffn}} = 2 \times 512 \times 2048 = 2{,}097{,}152$$

One block is about 3.1 million parameters, and two thirds of them are the feed-forward network. Stack 12 blocks, the original base depth, and the blocks alone are about 38 million parameters before token embeddings and the output head. The head is $d \times V$. At a 32,000 word vocabulary that head is $512 \times 32000 = 16.4$ million parameters, comparable to several blocks. Early models spent a surprising fraction of their budget on the vocabulary matrix. Tying the input embedding to the output head was the first architectural economy, and it is still common.

Eight heads do not add parameters. They split the $512$ dimensions into eight slices of $64$. The $4d^2$ count is unchanged.

## 4. Minimal Code Pattern

```python
def block_params(d_model: int, d_ff: int | None = None) -> dict[str, int]:
    """Parameter count of one 2017-style block, biases ignored."""
    hidden = 4 * d_model if d_ff is None else d_ff
    attention = 4 * d_model * d_model
    ffn = 2 * d_model * hidden
    return {"attention": attention, "ffn": ffn, "total": attention + ffn}


base = block_params(512)
print(base["ffn"] // base["attention"])
print(base["total"])
```

The prints are `2` and `3145728`. Any later block that claims to be "more efficient" has to say which of these two piles it shrank, and whether it shrank the training cost, the serving cost, or only the active parameters.

## 5. Failure Modes, Tradeoffs & Production Reality

| Failure mode | Symptom | Root cause | What replaced it |
|---|---|---|---|
| Post-norm at depth | Loss spikes or the run needs a long warmup | The residual path is normalized on every layer | Pre-norm, from GPT-2 onward |
| Learned absolute positions | Quality falls off a cliff past the training length | Position $t$ is a row that was never updated for $t$ larger than the training context | Relative positions, then RoPE |
| ReLU FFN | A simple expansion works, and wastes the hidden units that sit at zero | ReLU is not gated; half the units can die | GELU, then SwiGLU |
| Encoder-decoder for chat | Two stacks to serve, and a cross-attention pattern that is not "continue this transcript" | The 2017 product was translation | Decoder-only |
| Full multi-head KV at long $T$ | Decode memory is dominated by stored keys and values | Every head writes its own $K$ and $V$ | Grouped-query attention, next architecture lesson |

**What breaks first if you ship a 2018 block at 2026 context lengths:** the position embedding and the KV cache, in that order. The loss can look fine at 2,048 tokens. At 32,000 the absolute positions are out of range and the cache is eight times larger than the context growth alone, because every new token stores a vector per layer per head.

## 6. Interview Angles

### Q1 (Easy): What did GPT keep from the 2017 Transformer, and what did it delete?

**Answer:** It kept causal self-attention, the residual block, and a position-wise feed-forward network. It deleted the encoder and the cross-attention. GPT-2 then moved LayerNorm to the input of each sublayer. The objective change, next-token loss on documents, is a separate decision from this block. BERT made the opposite cut: encoder only, bidirectional mask.

**Cross-questions to expect:**

- *Why is the FFN larger than the attention in parameter count?* Two matrices of shape $d \times 4d$ are $8d^2$. Four attention matrices of shape $d \times d$ are $4d^2$.

**Trap:** Saying multi-head attention is what made the model big. Heads split a fixed $d$. They do not multiply the parameter count.

### Q2 (Medium): Why did post-norm become a liability once language models got deep?

**Answer:** Post-norm is $y = \mathrm{LN}(x + f(x))$. The identity path that lets a layer "do nothing" still goes through the norm, so early layers receive a gradient that has been rescaled by every norm above them. Pre-norm is $y = x + f(\mathrm{LN}(x))$. The skip is addition. GPT-2 made that change so a deeper decoder could be trained without the original paper's warmup ritual. Translation models of 6 layers did not need it. A 48-layer language model did.

**Cross-questions to expect:**

- *Does pre-norm remove the need for a final norm?* No. The last residual stream is unnormalized. A final norm before the output head is part of the pre-norm recipe.

**Trap:** Drawing the 2017 block and calling it LLaMA. LLaMA is pre-norm, RMSNorm, SwiGLU, and RoPE. You have only accounted for the first of those.

### Q3 (Hard): Absolute sinusoidal positions are defined at any length. Why did they still fail to extrapolate?

**Answer:** The formula is defined. The weights are not. Attention and the FFN learned to use the particular phases that appeared in training. A sinusoid at an offset the optimizer never saw is a new feature, not a free generalization. Learned absolute embeddings are worse: the row for position 8,000 does not exist if you trained to 2,048. Relative methods, and then RoPE, put the distance $m-n$ into the score explicitly so the same relative offset is the same feature at any absolute index.

**Cross-questions to expect:**

- *Where do absolute embeddings still appear?* In some vision models and older encoders. Not in a modern causal LLM.

**Trap:** Treating "we added positional encodings" as if every positional encoding were RoPE. The 2017 choice and the 2021 choice solve different problems.

## 7. Takeaways & Connections

- The 2017 block is post-norm, absolute positions, ReLU, and an encoder-decoder. The FFN holds about twice the parameters of attention.
- GPT kept the decoder. BERT kept the encoder. GPT-2 moved the norm before the sublayer.
- Length and KV memory are the two debts this block still owes. They are paid in [the modern dense decoder](08-the-modern-dense-decoder.md).
- Block equations as used today are in [transformer block internals](../02-transformer-and-nlp-foundations/04-transformer-block-internals.md). Family differences are in [BERT vs GPT vs T5](../03-model-architectures-and-families/01-bert-vs-gpt-vs-t5-architectures.md).
