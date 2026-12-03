---
module: "18 — How LLMs Are Trained"
topic: "Attention, MoE, and Hybrid Blocks"
subtopic: "MQA, GQA, MLA, sliding windows, mixture-of-experts, Mamba hybrids"
prerequisites:
  - "18-how-llms-are-trained/08-the-modern-dense-decoder.md"
difficulty: advanced
tags:
  - gqa
  - mla
  - moe
  - mamba
  - kv-cache
status: unread
---

# Attention, MoE, and Hybrid Blocks

```mermaid
flowchart TD
    DENSE["Dense decoder<br/>full multi-head KV"] --> MQA["MQA then GQA<br/>fewer KV heads"]
    DENSE --> MOE["Sparse FFN<br/>top-k experts"]
    DENSE --> LOCAL["Sliding or local windows<br/>plus a few global layers"]
    MQA --> MLA["MLA<br/>KV compressed to a latent"]
    DENSE --> SSM["Mamba and hybrids<br/>a different sequence mixer"]
```

## 1. The Problem & Intuition

The LLaMA block trains well and decodes badly at long context, and it spends most of its parameters on a feed-forward network that runs for every token. Those are two different pains, and the architectural changes after 2022 attack them separately.

Decode stores every layer's keys and values for every previous token. Full multi-head attention writes one pair per head. Multi-query attention, then grouped-query attention, then multi-head latent attention, shrink that store without deleting attention. Sliding windows shrink how much of the past each layer is allowed to read.

Separately, the FFN is most of the weights and most of the FLOPs. A mixture of experts keeps many FFNs on disk and runs one or two of them per token. Total parameters go up. Active parameters stay near a dense model you could have served. State-space layers, Mamba and the hybrids that alternate them with attention, are the more radical cut: replace the all-pairs score with a recurrent state. Each of these is a response to a measured cost. None of them is a new training objective.

## 2. First-Principles Mechanics & Math

### 2.1 KV heads were the expensive copy

For one sequence, in fp16, the cache is

$$\text{bytes} = 2 \cdot L \cdot n_{\mathrm{kv}} \cdot d_{\mathrm{head}} \cdot T \cdot 2$$

The leading 2 is $K$ and $V$. The trailing 2 is bytes per element. $L$ is layers, $n_{\mathrm{kv}}$ is KV heads, $d_{\mathrm{head}}$ is head dimension, $T$ is cached tokens.

Multi-head attention sets $n_{\mathrm{kv}}$ equal to the query heads. Multi-query attention (Shazeer, 2019) sets $n_{\mathrm{kv}} = 1$. Quality dropped enough that the compromise won: grouped-query attention (Ainslie et al., 2023) lets a group of query heads share one $K$ and $V$. Llama 2's 70B model used 8 KV heads against 64 query heads. The cache shrinks by the same ratio as $n_{\mathrm{kv}}$.

Multi-head latent attention, from DeepSeek-V2, compresses the KV pair into a low-rank latent and reconstitutes heads from it. The cache stores the latent, not the heads. That is the next step after GQA when the cache, not the matmul, is the serving bottleneck. The arithmetic is in [memory-efficient attention and the KV cache](../03-model-architectures-and-families/02-memory-efficient-attention-and-kv-cache.md).

FlashAttention does not change $n_{\mathrm{kv}}$. It computes the same scores without materializing the $T \times T$ matrix during training. It is why long sequences became trainable. It is not a new connectivity.

### 2.2 Local attention cuts $T$, not the head count

A sliding window of width $W$ means each layer's score is over the last $W$ tokens, not the whole prefix. Mistral used this so a stack of layers still has a receptive field of many windows, while each layer's attention is cheap. Longformer had made the same split earlier, with a few global tokens. Gemma 2 alternates local and global layers and caps attention logits so long-context scores do not saturate. The pattern through 2024 is: most layers can be local, a minority must see the whole prefix, or you will lose the needle in the middle of the prompt.

### 2.3 Experts replace the FFN, not the attention

A Switch-style or Mixtral-style layer keeps $E$ feed-forward networks and a router. Top-$k$ routing runs $k$ of them and mixes the outputs. Mixtral uses 8 experts and $k = 2$: about 47 billion parameters in total and about 13 billion active on a given token. You pay memory for 47 billion. You pay FLOPs for roughly 13 billion. The router is a small softmax over experts. A load-balancing loss keeps it from sending every token to the same expert, which would turn the model back into a dense FFN plus a pile of idle weights.

DeepSeek-V2 and V3 pushed the same idea harder and paired it with MLA. The architectural statement is unchanged. Sparsity belongs on the FFN, because that is the parameter pile from lesson 07. Attention stays dense, or is compressed in the cache, because every token may need to read every other token.

### 2.4 Hybrids are what you try when all-pairs attention is the wrong mixer

Mamba keeps a state that is updated at every token, with a selective gate so the state can forget. Cost per new token does not grow with $T$ the way a growing KV cache does. Recall of an arbitrary earlier token is weaker, because that token has to have been written into a fixed-size state. Jamba-style hybrids alternate Mamba layers with attention layers so the state handles the long cheap context and attention handles the lookups that have to be exact. As of 2026 this is the alternative you should be able to describe. It is not the default checkpoint you will be handed. The default is still the dense or MoE decoder with GQA or MLA. The hybrid math is in [SSMs, Mamba, and hybrids](../03-model-architectures-and-families/04-ssm-mamba-and-hybrid-architectures.md).

QK-norm and attention logit soft-caps are smaller than any of the above. They are stabilizers on the same scores: a norm on $Q$ and $K$, or a tanh cap on the logit, so RoPE at long range does not dump the softmax onto one key. They showed up in large vision models first and in open language models around 2024. File them as a patch on the dense block, not as a new family.

## 3. Worked Numerical Example

One sequence, 32 layers, head dimension 128, context 4,096, fp16. Query heads are 32.

Full multi-head attention stores 32 KV heads:

$$2 \times 32 \times 32 \times 128 \times 4096 \times 2 = 2{,}147{,}483{,}648\ \text{bytes}$$

about 2 GiB for a single sequence, before weights and activations. Grouped-query attention with 8 KV heads divides $n_{\mathrm{kv}}$ by 4:

$$2 \times 32 \times 8 \times 128 \times 4096 \times 2 = 536{,}870{,}912\ \text{bytes}$$

about 512 MiB. The query count did not change. The cache did, because only $K$ and $V$ are stored for the prefix. At batch 32 those numbers multiply by 32, and the cache, not the 7 billion weights, is what runs out of GPU memory first.

Mixtral's split is the FFN version of the same idea. About 47 billion weights sit in memory so the router can choose. About 13 billion of them run for one token. If your serving box cannot hold 47 billion parameters, the FLOP saving does not help. Memory bandwidth and capacity are the constraint experts move, not the existence of a forward pass.

## 4. Minimal Code Pattern

```python
def kv_cache_bytes(layers: int, n_kv_heads: int, d_head: int, tokens: int, bytes_per_elem: int = 2) -> int:
    """K and V for one sequence. bytes_per_elem is 2 for fp16."""
    return 2 * layers * n_kv_heads * d_head * tokens * bytes_per_elem


mha = kv_cache_bytes(32, 32, 128, 4096)
gqa = kv_cache_bytes(32, 8, 128, 4096)
print(mha // gqa)
print(mha, gqa)
```

The prints are `4`, then `2147483648` and `536870912`. The ratio is the only number that matters in a design review. If someone proposes GQA and cannot tell you $n_{\mathrm{kv}}$ before and after, they have not proposed an architecture.

## 5. Failure Modes, Tradeoffs & Production Reality

| Failure mode | Symptom | Root cause | Fix |
|---|---|---|---|
| MQA quality drop | Long-context tasks regress, especially copying and retrieval | One KV head is too small a bottleneck for every query | GQA, typically 4 to 8 KV heads, not 1 |
| Expert collapse | Training FLOPs match a dense model and quality does not | The router sends almost all tokens to one or two experts | A load-balancing loss, and monitor expert frequency |
| MoE on a small GPU | The chip still runs out of memory | Inactive experts must be resident or you pay a swap | Shard experts, or do not use MoE below the memory budget |
| Sliding window only | A fact at the start of the prompt disappears | No layer's receptive field reaches it | Interleave global layers, or keep a full-attention layer |
| Hybrid sold as "no KV cache" | The attention layers still allocate a cache | Only the Mamba layers are recurrent | Size the cache from the attention layers that remain |
| Soft-cap as a substitute for RoPE scaling | Logits are tame and the model still cannot use position 100,000 | The cap stops saturation. It does not teach new offsets | Mid-train at the target length |

**What breaks first in production is almost always the cache at the batch you promised, not the benchmark at batch 1.** Multiply the single-sequence GiB by the concurrent decode batch before you pick MHA.

## 6. Interview Angles

### Q1 (Easy): Why did architectures after LLaMA attack the KV cache and the FFN separately?

**Answer:** They dominate different bills. The cache grows with layers, KV heads, and tokens, and it is paid on every decode step. The FFN dominates parameter count and training FLOPs. GQA and MLA shrink the cache. MoE shrinks the active FFN. Doing both is normal. Doing one does not do the other.

**Cross-questions to expect:**

- *Does GQA change the loss?* No. It changes how many key and value vectors you store and compute. The training objective is still next token.

**Trap:** Calling FlashAttention a smaller cache. It avoids a $T \times T$ matrix in training. The decode cache is still $K$ and $V$.

### Q2 (Medium): A model has 32 query heads and 8 KV heads, 32 layers, head size 128, and you decode 4,096 tokens in fp16. How big is the cache for one sequence, and what did full MHA cost?

**Answer:** $2 \times 32 \times 8 \times 128 \times 4096 \times 2 = 5.37 \times 10^8$ bytes, 512 MiB. Full MHA with 32 KV heads is four times that, 2 GiB, because $n_{\mathrm{kv}}$ is the only factor that changed. At batch 16 the GQA cache is 8 GiB before weights. That is the number you compare to the GPU.

**Cross-questions to expect:**

- *Why not MQA and take another factor of eight?* Quality. One KV head is a single bottleneck for every query head. GQA is the knee of that curve for most open models.

**Trap:** Forgetting the 2 for $K$ and $V$, or using the query-head count in the cache formula. Queries are recomputed for the new token. They are not stored for the prefix.

### Q3 (Hard): When would you pick a Mamba hybrid over MoE plus GQA?

**Answer:** When the context is so long that even a GQA cache does not fit, and most of that context is something a compressed state can summarize rather than something the model must quote verbatim. MoE plus GQA is still a Transformer. It quotes the past by attending to it. A hybrid forgets whatever did not fit in the state, except in the attention layers you kept. Choose the hybrid for throughput at extreme $T$ with lossy recall. Choose MoE plus GQA when total memory can hold the experts and exact lookup inside the context is the product. In 2026 the second is still the default serving target. The first is the design you reach for when the cache math above cannot be satisfied.

**Cross-questions to expect:**

- *Where does MLA sit?* On the Transformer side. It compresses the cache of an attention model. It does not replace attention with a recurrence.

**Trap:** Treating "linear time" as "same quality at long context." The state is smaller than the cache because it discarded information. Say what was discarded.

## 7. Takeaways & Connections

- After the dense decoder, architecture splits. GQA and MLA shrink the KV cache. Sliding windows shrink the span of most layers. MoE shrinks the active FFN. Hybrids replace some attention with a state.
- One 4,096-token sequence at 32 layers and 8 KV heads is about 512 MiB of fp16 cache. The same stack with a KV head per query head is about 2 GiB.
- Mixtral-class MoE keeps about 47 billion parameters resident and runs about 13 billion of them per token.
- These are not new training stages. The loss is still the stack in [lesson 06](06-the-training-stack-through-2026.md).
- Derivations: [KV cache](../03-model-architectures-and-families/02-memory-efficient-attention-and-kv-cache.md), [mixture of experts](../03-model-architectures-and-families/03-mixture-of-experts.md), [Mamba and hybrids](../03-model-architectures-and-families/04-ssm-mamba-and-hybrid-architectures.md).
