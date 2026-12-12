---
module: "04 — Embeddings & Vector Search"
topic: "Embedding Fundamentals & Contrastive Training"
subtopic: "Contrastive Loss, Pooling, Matryoshka Representation Learning, and Similarity Metrics"
prerequisites:
  - "../08-transformer-and-nlp-foundations/01-text-representations-and-classical-nlp.md"
  - "../08-transformer-and-nlp-foundations/03-self-attention-and-multi-head-attention.md"
  - "../09-model-architectures-and-families/01-bert-vs-gpt-vs-t5-architectures.md"
difficulty: "intermediate"
tags:
  - "embeddings"
  - "contrastive-learning"
  - "infonce"
  - "pooling"
  - "matryoshka"
  - "cosine-similarity"
status: "unread"
---
# Embedding Fundamentals & Contrastive Training

```mermaid
flowchart LR
    Q["Query text"] --> TQ["Tokenizer"] --> EQ["Transformer Encoder"]
    EQ --> PQ["Masked Mean / CLS Pooling"] --> NQ["L2 Normalize (q in R^d)"]
    D["Passage text"] --> TD["Tokenizer"] --> ED["Shared Transformer Encoder"]
    ED --> PD["Masked Mean / CLS Pooling"] --> ND["L2 Normalize (d+ in R^d)"]
    NQ --> LOSS["InfoNCE Contrastive Loss (Pull d+, Push In-Batch & Hard d-)"]
    ND --> LOSS
    NQ --> MRL["Matryoshka Prefix Truncation (d -> k < d) + Re-normalize"]
```

## 1. The Problem & Intuition

Lexical matching fails whenever two texts share meaning without sharing surface words: `"reset my password"` and `"forgot login credentials"` have zero token overlap, yet a search engine must treat them as neighbors. Conversely, `"apple stock split"` and `"apple pie recipe"` share `"apple"` while sitting far apart semantically.

An **embedding model** maps variable-length text into a fixed-dimensional vector $v \in \mathbb{R}^d$ such that semantic similarity becomes geometric proximity. For retrieval, we use a **bi-encoder** architecture: queries and documents are encoded *independently* into the same vector space. Because document vectors do not depend on the query, we can precompute and index billions of document vectors offline, leaving only a single forward pass for the query at search time.

Three design choices determine the geometry of that vector space:
1. **Contrastive training** shapes *what* sits near *what* (using InfoNCE with in-batch and hard negatives).
2. **Pooling** compresses variable-length token states $[T, d_{\text{model}}]$ into one vector $[d]$ without leaking padding artifacts.
3. **Normalization and truncation** (such as Matryoshka Representation Learning) govern which distance metric applies and how cheaply vectors can be stored.

## 2. First-Principles Mechanics & Math

To see why pooling and normalization matter before reading the equations, imagine batching two queries: `"reset password"` (2 tokens) and `"how to rotate enterprise SSO keys"` (6 tokens). Padding the short query with four `[PAD]` tokens turns its matrix into 6 rows—if you average all 6 rows without masking, two-thirds of the vector becomes padding noise, dragging short queries toward an artificial centroid.

### Bi-Encoder Forward Pass and Pooling

Given an input token sequence of length $T$ (with attention mask $m \in \{0, 1\}^T$ marking non-padding tokens), a transformer encoder outputs contextualized token hidden states:
$$H = \text{Encoder}(x) \in \mathbb{R}^{B \times T \times d}$$

We must aggregate along the sequence axis $T$ to produce a single representation $u \in \mathbb{R}^{B \times d}$:

1. **Masked Mean Pooling** (standard for Sentence-BERT, E5, Nomic, MiniLM):
   $$u = \frac{\sum_{t=1}^{T} m_t \, h_t}{\max\!\left(\sum_{t=1}^{T} m_t,\; \epsilon\right)}$$
   Masking is mandatory; averaging over `[PAD]` tokens pulls shorter texts toward an uninformative padding centroid.
2. **`[CLS]` Token Pooling** (used in BGE-en-v1.5, DPR):
   $$u = h_1$$
   Relies on contrastive fine-tuning concentrating sequence-level semantics into position 1 (`[CLS]`). Without contrastive training, raw BERT `[CLS]` vectors perform worse than unpooled averages.
3. **Last-Token Pooling** (used in decoder-based embedders like `e5-mistral-7b-instruct` or Qwen3-Embedding):
   $$u = h_{T_{\text{last}}}$$
   Causal attention means only the final non-padding token attends to the entire sequence.

Finally, **L2 normalization** projects $u$ onto the unit hypersphere $\mathbb{S}^{d-1}$:
$$\hat{u} = \frac{u}{\|u\|_2} = \frac{u}{\sqrt{\sum_{i=1}^{d} u_i^2 + \epsilon}}$$

### Contrastive Learning & InfoNCE Loss

For a batch of $B$ queries $\{q_i\}_{i=1}^B$, each paired with one relevant positive passage $d_i^+$ and $M$ explicit **hard negatives** $\{d_{i,j}^-\}_{j=1}^M$, every other passage $d_k^+$ ($k \neq i$) in the batch acts as an **in-batch negative**. With temperature $\tau > 0$ (typically $\tau \in [0.01, 0.07]$) and cosine similarity $s(q, d) = \hat{q}^\top \hat{d}$:

$$\mathcal{L}_{\text{InfoNCE}} = -\frac{1}{B} \sum_{i=1}^{B} \log \frac{\exp\!\left(s(q_i, d_i^+) / \tau\right)}{\exp\!\left(s(q_i, d_i^+) / \tau\right) + \sum_{k \neq i} \exp\!\left(s(q_i, d_k^+) / \tau\right) + \sum_{j=1}^{M} \exp\!\left(s(q_i, d_{i,j}^-) / \tau\right)}$$

Why temperature $\tau$ and hard negatives matter:
- **Temperature $\tau$** sharpens the softmax distribution. Because cosine similarity is bounded in $[-1, 1]$, dividing by $\tau = 0.05$ amplifies a $0.1$ similarity gap into a $\Delta = 2.0$ logit gap, creating strong gradients.
- **In-batch negatives** give $B - 1$ negatives for free per query (and $B \cdot G - 1$ across $G$ GPUs via all-gather), but most random passages are *easy negatives* (different topic entirely).
- **Hard negatives** (passages retrieved near $q_i$ by BM25 or an earlier bi-encoder that do *not* answer $q_i$, often filtered via a cross-encoder teacher to avoid false negatives) force the encoder to separate topically similar near-misses.

### Matryoshka Representation Learning (MRL)

Standard encoders spread information uniformly across all $d$ coordinates; slicing $v_{1:k}$ destroys recall. **MRL** trains the model by summing the InfoNCE loss across nested prefixes $\mathcal{M} = \{64, 128, 256, 512, 1024, \dots, d\}$:

$$\mathcal{L}_{\text{MRL}} = \sum_{m \in \mathcal{M}} w_m \, \mathcal{L}_{\text{InfoNCE}}\!\left(\frac{q_{1:m}}{\|q_{1:m}\|_2},\; \frac{d_{1:m}}{\|d_{1:m}\|_2}\right)$$

Early dimensions learn coarse semantic concepts; later dimensions encode fine distinctions. At inference time, you truncate $v \in \mathbb{R}^d$ to $v_{1:m}$ and **must re-normalize** to restore unit length, because $\|v_{1:m}\|_2 \le \|v\|_2 = 1$.

### Similarity Metrics & Geometric Equivalence

| Metric | Formula | Range | When to Use |
|---|---|---|---|
| **Cosine Similarity** | $\frac{a \cdot b}{\|a\|_2 \|b\|_2}$ | $[-1, 1]$ | Scale-invariant directional default |
| **Dot Product (IP)** | $a \cdot b$ | $(-\infty, \infty)$ | Fastest in SIMD/ANN; identical to cosine when $\|a\|_2 = \|b\|_2 = 1$ |
| **Euclidean ($L_2$)** | $\|a - b\|_2 = \sqrt{\sum_i (a_i - b_i)^2}$ | $[0, \infty)$ | Sensitivity to vector norms; matches cosine ranking on unit sphere |

On unit-normalized vectors ($\|\hat{a}\|_2 = \|\hat{b}\|_2 = 1$), Euclidean distance and cosine similarity are strictly monotonic transforms of each other:
$$\|\hat{a} - \hat{b}\|_2^2 = \|\hat{a}\|_2^2 + \|\hat{b}\|_2^2 - 2(\hat{a} \cdot \hat{b}) = 2 - 2\cos(\theta)$$

Thus maximizing dot product, maximizing cosine similarity, and minimizing $L_2$ distance produce the **exact same top-$k$ ranking** once vectors are unit-normalized.

## 3. Worked Numerical Example

**Part A — InfoNCE Loss & Gradient Signal:**
Suppose $B = 2$ with $\tau = 0.1$ and one hard negative $d_{1,1}^-$ for query $q_1$:
- $s(q_1, d_1^+) = 0.80 \implies \text{logit}^+ = 0.80 / 0.1 = 8.0$
- In-batch negative $s(q_1, d_2^+) = 0.20 \implies \text{logit}_{\text{in-batch}} = 0.20 / 0.1 = 2.0$
- Hard negative $s(q_1, d_{1,1}^-) = 0.65 \implies \text{logit}_{\text{hard}} = 0.65 / 0.1 = 6.5$

Compute exponentials (subtracting max logit $8.0$ for numerical stability):
- $\exp(8.0 - 8.0) = 1.000$
- $\exp(2.0 - 8.0) = e^{-6.0} \approx 0.0025$
- $\exp(6.5 - 8.0) = e^{-1.5} \approx 0.2231$

Denominator $= 1.000 + 0.0025 + 0.2231 = 1.2256$.
$$\mathcal{L}_1 = -\log\left(\frac{1.000}{1.2256}\right) = \log(1.2256) \approx 0.2034$$
Notice the softmax weights on the negatives: the in-batch negative has probability $0.0025 / 1.2256 = 0.2\%$ (almost zero gradient), whereas the hard negative has probability $0.2231 / 1.2256 = 18.2\%$, driving nearly all the learning signal.

**Part B — MRL Truncation & Re-normalization:**
Suppose a 4D MRL vector is unit-normalized:
$$v = [0.60,\; 0.60,\; 0.40,\; 0.32] \implies \|v\|_2 = \sqrt{0.36 + 0.36 + 0.16 + 0.1024} = \sqrt{0.9824} \approx 0.9912 \text{ (or normalized } [0.605, 0.605, 0.404, 0.323]\text{)}$$
Let's take exact unit vectors $q = [0.60, 0.80, 0.00, 0.00]$ ($\|q\|_2 = 1$) and $d = [0.60, 0.60, 0.40, 0.32]$ normalized to $\hat{d} = [0.6053, 0.6053, 0.4036, 0.3229]$ ($\|\hat{d}\|_2 = 1$).
Now truncate both to $m = 2$ dimensions:
- $q_{1:2} = [0.60, 0.80]$, norm $= 1.0000$.
- $d_{1:2} = [0.6053, 0.6053]$, norm $= \sqrt{0.6053^2 + 0.6053^2} = 0.8560 \neq 1$.
- If you **forget to re-normalize** and compute dot product: $q_{1:2} \cdot d_{1:2} = 0.60(0.6053) + 0.80(0.6053) = 0.8474$.
- If you **re-normalize** $\hat{d}_{1:2} = [0.7071, 0.7071]$: $\hat{q}_{1:2} \cdot \hat{d}_{1:2} = 0.60(0.7071) + 0.80(0.7071) = 0.9899$.
Without re-normalization, documents whose energy sits in dimensions $m+1$ through $d$ get systematically penalized under dot-product search! And on the normalized 2D vectors, $L_2^2 = 2 - 2(0.9899) = 0.0202 \implies \|\hat{q}_{1:2} - \hat{d}_{1:2}\|_2 = 0.142$.

## 4. Minimal Code Pattern

```python
import torch
import torch.nn.functional as F

def masked_mean_pool(last_hidden_state: torch.Tensor, attention_mask: torch.Tensor) -> torch.Tensor:
    """Pool token embeddings [B, T, D] -> [B, D] ignoring padding tokens."""
    mask = attention_mask.unsqueeze(-1).type_as(last_hidden_state)  # [B, T, 1]
    summed = (last_hidden_state * mask).sum(dim=1)                  # [B, D]
    counts = mask.sum(dim=1).clamp(min=1e-9)                        # [B, 1]
    return summed / counts

def truncate_and_normalize(embeddings: torch.Tensor, target_dim: int) -> torch.Tensor:
    """Matryoshka truncation followed by mandatory L2 renormalization."""
    sliced = embeddings[..., :target_dim]
    return F.normalize(sliced, p=2, dim=-1)

def infonce_loss(q: torch.Tensor, pos: torch.Tensor, hard_negs: torch.Tensor, tau: float = 0.05) -> torch.Tensor:
    """
    q: [B, D], pos: [B, D], hard_negs: [B, M, D] — all L2-normalized.
    Uses all other positives in the batch as in-batch negatives plus explicit hard negatives.
    """
    # In-batch similarity matrix: [B, B] (diagonal i == j are positives)
    in_batch_logits = (q @ pos.T) / tau
    # Hard negative logits: [B, M]
    hard_logits = torch.bmm(q.unsqueeze(1), hard_negs.transpose(1, 2)).squeeze(1) / tau
    logits = torch.cat([in_batch_logits, hard_logits], dim=1)       # [B, B + M]
    labels = torch.arange(q.size(0), device=q.device)               # positives sit at col index i
    return F.cross_entropy(logits, labels)
```

## 5. Failure Modes, Tradeoffs & Production Reality

| Failure Mode | What Breaks First | Root Cause | Production Fix |
|---|---|---|---|
| **Missing L2 renormalization after MRL slicing** | Dot-product search under-ranks documents with variance in trailing dims | Slicing drops vector norm below 1.0 | Always call `F.normalize(v[:, :m], p=2, dim=-1)` before indexing and querying |
| **Pooling over `[PAD]` tokens** | Short texts cluster together and match unrelated short queries | Averaging across fixed padded length $T$ without `attention_mask` | Apply `attention_mask` before summation and clamp denominator |
| **False negatives in contrastive fine-tuning** | Model pushes apart valid answers and recall regresses | Top BM25 "hard negatives" actually contain the answer | Filter mined negatives with a cross-encoder teacher or margin threshold |
| **Metric mismatch (L2 index on unnormalized dot-product model)** | Arbitrary ranking inversions favoring short/long norms | Some models (e.g. legacy DPR) encode importance in magnitude | Match the exact distance metric used during model training |
| **Cross-model threshold reuse** | Score threshold `0.75` drops 90% of results after model swap | Cosine distributions differ per model (anisotropy varies by model/temp $\tau$) | Calibrate thresholds empirically on a labeled validation set per model |

**What breaks first in practice:** Mixing embedding models or forgetting prefixes/normalization silently produces plausible-looking *wrong* neighbors rather than throwing an exception. Absolute cosine scores are non-transferable across models: one encoder clusters unrelated pairs around `0.65` (high anisotropy), while another centers them near `0.15`.

## 6. Interview Angles

### Q1 (Easy): Why are cosine similarity, dot product, and Euclidean ($L_2$) distance equivalent for normalized embeddings, and why do production vector engines still prefer dot product?
- **Answer:** When $\|\hat{a}\|_2 = \|\hat{b}\|_2 = 1$, cosine similarity simplifies to $\hat{a} \cdot \hat{b}$, and squared Euclidean distance satisfies $\|\hat{a} - \hat{b}\|_2^2 = 2 - 2(\hat{a} \cdot \hat{b})$. Therefore, ranking by highest cosine, highest dot product, or lowest $L_2$ produces the exact same ordering. Production engines prefer dot product (Inner Product) because normalizing once at ingest avoids computing two norms per candidate comparison at query time—cutting inner-loop arithmetic and maximizing SIMD throughput.
- **Cross-questions to expect:**
  - *When are cosine similarity and dot product NOT equivalent?* → When vectors are unnormalized (e.g., forgetting to re-normalize after MRL truncation or PCA, or using models trained specifically with unnormalized Maximum Inner Product Search where norm encodes document popularity/authority).
  - *What happens if you pass unnormalized vectors into an Inner Product index?* → High-norm vectors (often long or repetitive texts) dominate the top-$k$ regardless of angle.
- **Trap:** Claiming Euclidean distance gives "different" semantic rankings than cosine on unit-normalized OpenAI or BGE embeddings.

### Q2 (Medium): Explain InfoNCE loss in contrastive embedding training. Why aren't in-batch negatives sufficient on their own?
- **Answer:** InfoNCE frames retrieval as $(B + M)$-way classification over one positive passage and $B-1+M$ negatives scaled by temperature $\tau$. In-batch negatives are cheap—for batch size $B$, you get $B-1$ negatives with zero extra encoder passes—but random passages from the batch are almost always topically unrelated (*easy negatives*). Once the encoder learns coarse topic separation, $\exp(s(q, d_k^+)/\tau)$ becomes negligible and gradients vanish. Explicit **hard negatives** (documents that share keywords or surface topic with $q$ without answering it) keep gradient magnitude alive and force fine-grained discrimination.
- **Cross-questions to expect:**
  - *What is the danger of mining hard negatives blindly from top BM25 or dense hits?* → **False negatives**: a top-5 unclicked or unlabeled passage might actually answer the query; penalizing it corrupts the embedding space. Mitigate via cross-encoder distillation/filtering or margin-based denoising.
  - *How does temperature $\tau$ affect training?* → Too high ($\tau \to 1$) flattens the softmax and weakens gradients; too low ($\tau \to 0.005$) overfits to the single hardest negative and destabilizes training.
- **Trap:** Assuming increasing batch size alone replaces hard negative mining. Larger batches improve recall slightly, but still mostly add easy negatives unless negatives are actively mined.

### Q3 (Hard): How does Matryoshka Representation Learning (MRL) allow truncating a 3072-d vector to 512-d without re-training, and what operational constraint still remains?
- **Answer:** MRL optimizes the sum of contrastive losses over nested prefixes (e.g., dims $64, 128, 256, 512, 1024, 3072$) simultaneously during training. Backpropagating gradients through each prefix packs coarse, high-variance semantic features into the earliest coordinates while relegating finer nuance to trailing coordinates. At deployment, you can slice `v[:512]` and re-normalize with minimal recall loss (often $<2$–$3\%$ drop for $6\times$ memory savings). **The operational constraint:** you *cannot* compare a 512-d query vector against a 3072-d index, nor slice an index in-place without rebuilding the ANN graph/quantizer, because MRL changes both dimensionality and normalized geometry.
- **Cross-questions to expect:**
  - *How is MRL used in a two-stage search pipeline?* → Store truncated 256-d (or int8-quantized) vectors in RAM for fast ANN candidate generation (`top-200`), then rescore those 200 candidates using full 3072-d vectors stored on SSD/NVMe.
  - *Why not just use PCA on a standard 3072-d model instead of MRL?* → PCA is a dataset-dependent linear projection fitted post-hoc; it requires storing/applying a projection matrix, degrades out-of-distribution text, and doesn't align with the encoder's nonlinear training objective the way MRL does.
- **Trap:** Telling an interviewer you can pass `dimensions=512` at query time against an existing `1536`-d vector index without re-indexing or slicing + re-normalizing the stored index.

## 7. Takeaways & Connections

- **Bi-encoders separate query and document encoding**, enabling offline precomputation and sub-10ms ANN retrieval, at the cost of missing token-level cross-attention.
- **Contrastive InfoNCE relies on temperature $\tau$ and mined hard negatives**—easy in-batch negatives alone stop teaching fine-grained distinctions early in training.
- **Always apply masked pooling and L2 normalization** (especially after MRL prefix truncation), and match your vector index metric to the model's training metric.
- **Next:** [Choosing & Evaluating Embeddings](02-choosing-and-evaluating-embeddings.md) covers selecting models across four engineering axes and measuring Recall@k, MRR, and nDCG@k on your own corpus.
- **Related:** [Hybrid Search & Reranking](../05-rag-systems/03-hybrid-search-and-reranking.md) contrasts bi-encoders with cross-encoders and ColBERT late interaction.
