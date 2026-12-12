---
module: "07 — Domains"
topic: "Classical and Task NLP"
subtopic: "Subword Tokenizers, BM25 vs. SPLADE, Word2Vec Negative Sampling, BIO NER & Viterbi/CRF, and Bi-Encoder vs. Cross-Encoder"
prerequisites: ["../06-architectures/02-rnn-lstm-gru.md", "../06-architectures/03-attention-and-transformers-bridge.md"]
difficulty: "intermediate"
tags: ["nlp", "bpe", "wordpiece", "sentencepiece", "bm25", "splade", "word2vec", "ner", "crf", "reranking"]
status: "unread"
---
# Classical and Task NLP

```mermaid
flowchart LR
    RAW["Raw Text"] --> TOK["Subword Tokenizer (BPE / WordPiece / SentencePiece)"]
    TOK -->|"Lexical / Sparse"| SPARSE["BM25 or Learned SPLADE"]
    TOK -->|"Token Sequence"| ENC["Encoder (BiLSTM-CRF or BERT)"]
    ENC -->|"Span Labeling"| NER["BIO NER + Viterbi Decode"]
    SPARSE -->|"Stage-1 Recall"| CAND["Top-K Candidates"]
    TOK -->|"Dense Bi-Encoder"| CAND
    CAND -->|"Stage-2 Precision"| CROSS["Cross-Encoder Reranker"]
```

## 1. The Problem & Intuition

Every NLP system solves two distinct problems before any prediction happens: **segmentation** (turning an arbitrary Unicode string into discrete indices without blowing up vocabulary size or losing rare words to `<UNK>`) and **representation** (turning those indices into vectors that capture lexical precision, morphology, and syntax).

Treating whitespace words as atomic tokens collapses immediately: a 100K-word table wastes parameters on rare inflections while still failing on `"unhappiness"` or medical compounds. Treating raw characters as tokens inflates sequence lengths $4\text{–}5\times$, wasting $O(T^2)$ attention compute. Modern **subword tokenizers** (BPE, WordPiece, SentencePiece) find the sweet spot where frequent words stay whole and rare words split into reusable morphemes.

Similarly, modern retrieval and extraction pipelines rarely jump straight to an LLM. In production search, NER, and document classification, **BM25**, **SPLADE**, **BIO-tagged BiLSTM-CRFs / BERT token classifiers**, and **bi-encoder + cross-encoder** two-stage cascades deliver orders-of-magnitude lower latency and higher lexical precision than zero-shot prompting alone.

---

## 2. First-Principles Mechanics

### Subword Tokenization: BPE, WordPiece, and SentencePiece

| Method | Merge / Pruning Criterion | Whitespace Assumption | Continuation Marker | Canonical Models |
|---|---|---|---|---|
| **BPE (Byte-Pair)** | Bottom-up: merge most frequent adjacent byte/char pair | Byte-level (GPT-2+) needs none; classic BPE pre-splits | None (or `Ġ` for leading space) | GPT-2/4, LLaMA 3, RoBERTa |
| **WordPiece** | Bottom-up: merge pair maximizing corpus unigram likelihood $\frac{\text{count}(AB)}{\text{count}(A)\cdot\text{count}(B)}$ | Pre-splits on whitespace/punctuation | `##` on non-initial pieces | BERT, DistilBERT, Electra |
| **SentencePiece (Unigram)** | Top-down: start with huge candidate set, prune subwords with smallest loss drop via EM | **None** — treats space as `_` (`\u2581`) on raw stream | Leading `_` marks word start | T5, mT5, LLaMA 1/2, XLM-R |

**The vocabulary-size tradeoff:** Increasing $|V|$ from $32\text{K}$ to $128\text{K}$ shortens sequence lengths (saving $O(T^2)$ attention FLOPs and boosting multilingual/code fertility) at the cost of a larger embedding matrix $|V| \times d_{\text{model}}$ (e.g., $128\text{K} \times 4096 \approx 524\text{M}$ parameters in the embedding + tied LM head).

### Sparse Lexical & Learned Retrieval: TF-IDF, BM25, and SPLADE

TF-IDF multiplies normalized term frequency by $\log\frac{N}{\text{df}(t)+1}$, but raw TF scales linearly—repeating `"error"` 50 times in a log inflates its score $50\times$. **BM25** fixes both term-frequency saturation and document-length bias:

$$\text{BM25}(q, d) = \sum_{t \in q} \text{IDF}(t) \cdot \frac{f_{t,d} \cdot (k_1 + 1)}{f_{t,d} + k_1 \cdot \left(1 - b + b \cdot \frac{|d|}{\text{avgdl}}\right)}$$

where $k_1 \in [1.2, 2.0]$ saturates repeated terms (as $f_{t,d} \to \infty$, the TF factor plateaus at $k_1 + 1$) and $b \approx 0.75$ penalizes verbose documents ($|d| > \text{avgdl}$). Because BM25 matches exact stems/tokens only, `"automobile"` misses `"car"`. **SPLADE** fixes vocabulary mismatch while keeping an inverted index: a masked LM head predicts positive log-importance weights $\log(1 + \operatorname{ReLU}(w_j))$ over the whole WordPiece vocabulary, learning synonym expansion (activating `"car"` when reading `"automobile"`) with an L1/FLOPS sparsity regularizer.

### Static Embeddings & Negative Sampling: Word2Vec, GloVe, FastText

**Word2Vec (Mikolov et al., 2013)** learns vectors by predicting context words within a window around center word $w_c$ (Skip-gram) or vice versa (CBOW). Computing the full softmax denominator $\sum_{w \in V} \exp(u_w^\top v_c)$ costs $O(|V|)$ per token. **Negative Sampling (SGNS)** converts that $|V|$-way softmax into $K + 1$ binary logistic regressions against $K$ noise words drawn from the smoothed unigram distribution $P_n(w) \propto f(w)^{3/4}$:

$$\mathcal{L}_{\text{SGNS}}(c, o) = -\log \sigma(u_o^\top v_c) - \sum_{k=1}^{K} \mathbb{E}_{w_k \sim P_n} \big[\log \sigma(-u_{w_k}^\top v_c)\big]$$

**GloVe** instead fits global log co-occurrence counts directly ($w_i^\top \tilde{w}_j + b_i + \tilde{b}_j \approx \log X_{ij}$). **FastText** sums character $n$-gram vectors (e.g., `<ru`, `run`, `unn`, `ng>`) so out-of-vocabulary morphological variants inherit meaningful vectors. **The static ceiling:** every word gets one static vector regardless of context, collapsing `"river bank"` and `"bank account"` into an averaged representation.

### Sequence Labeling: BIO NER Tagging, CRF/Viterbi, and Subword Alignment

Named Entity Recognition (NER) turns span extraction into token-level classification using **BIO tags** (`B-PER`, `I-PER`, `B-ORG`, `I-ORG`, `O`). Independent token softmax classifiers can emit illegal transitions like `O -> I-PER` without a preceding `B-PER`. A **Linear-Chain CRF** on top of a BiLSTM or Transformer adds a learned $(K \times K)$ transition score matrix $T_{y_{t-1}, y_t}$ to emission logits $E_{t, y_t}$ and decodes the globally highest-scoring tag sequence via **Viterbi dynamic programming** in $O(T K^2)$:

$$\text{Score}(x, \mathbf{y}) = \sum_{t=1}^{T} E_{t, y_t} + \sum_{t=1}^{T-1} T_{y_t, y_{t+1}}$$

When fine-tuning BERT for NER, subword tokenization splits `"Obama"` into `["O", "##bama"]`. Assigning entity labels to continuation pieces breaks word alignment; standard practice assigns the label to the **first subword only** and sets `ignore_index = -100` on continuation subwords and special tokens (`[CLS]`, `[SEP]`).

### Bi-Encoder Retrieval vs. Cross-Encoder Reranking (and Classical Metrics)

- **Bi-Encoder (Dense Retrieval):** Encodes query $E(q)$ and document $E(d)$ separately; precomputes millions of $E(d)$ vectors offline into an HNSW/IVF index and retrieves top-$K$ via dot product in $\sim 5\text{–}15\text{ ms}$. Cannot model fine-grained token-to-token interactions between $q$ and $d$.
- **Cross-Encoder (Reranker):** Concatenates `[CLS] q [SEP] d [SEP]` into one Transformer so every query token attends directly to every document token. Far higher precision on negation, entity disambiguation, and exact phrasing—but cannot precompute document vectors, so running it over $1\text{M}$ docs costs $1\text{M}$ forward passes. Production systems pair **BM25/SPLADE + Bi-Encoder** (top-100 recall) with a **Cross-Encoder** (top-10 precision).
- **Task Metrics:** **Perplexity** $\exp(-\frac{1}{N}\sum_i \log P(w_i \mid w_{<i}))$ is only comparable across models sharing the *exact same tokenizer*; **BLEU** measures $n$-gram precision + brevity penalty (translation); **ROUGE-1/2/L** measures $n$-gram/LCS recall (summarization); **BERTScore** computes greedy token-level cosine matching using contextual embeddings when surface paraphrases matter.

*(For deep derivations of Transformer blocks, RoPE, and LLM pretraining/alignment, jump to [08 — Transformer & NLP Foundations](../../ai-engineering/08-transformer-and-nlp-foundations/README.md).)*

---

## 3. Worked Numerical / Trace Example

### Part A: BM25 Scoring on a Short Technical Corpus

Suppose corpus $N = 1{,}000$ docs, average length $\text{avgdl} = 100$ tokens, $k_1 = 1.5$, $b = 0.75$. Query $q = \text{["cuda", "oom"]}$:
- Term `"cuda"` appears in $\text{df} = 40$ docs:
  $$\text{IDF}(\text{"cuda"}) = \ln\!\left(\frac{1000 - 40 + 0.5}{40 + 0.5} + 1\right) = \ln(24.716) \approx 3.207$$
- Term `"oom"` appears in $\text{df} = 5$ docs:
  $$\text{IDF}(\text{"oom"}) = \ln\!\left(\frac{1000 - 5 + 0.5}{5 + 0.5} + 1\right) = \ln(182.0) \approx 5.204$$
- Document $d$ has length $|d| = 120$ tokens, $f_{\text{cuda}, d} = 3$, $f_{\text{oom}, d} = 1$. Length norm factor: $1 - 0.75 + 0.75 \cdot \frac{120}{100} = 1.15$.
  - `"cuda"` contribution: $3.207 \cdot \frac{3 \cdot (1.5 + 1)}{3 + 1.5 \cdot 1.15} = 3.207 \cdot \frac{7.5}{4.725} \approx 5.091$
  - `"oom"` contribution: $5.204 \cdot \frac{1 \cdot 2.5}{1 + 1.725} = 5.204 \cdot 0.9174 \approx 4.774$
  - **Total BM25 score:** $5.091 + 4.774 \approx 9.866$. Notice that even though `"cuda"` occurred $3\times$ as often, rare `"oom"` nearly matches its score because saturation ($k_1$) caps term frequency while IDF rewards rarity.

### Part B: Viterbi BIO Decoding on a 2-Token Span

Tags $\{B\text{-PER}, I\text{-PER}, O\}$ for tokens `["Ada", "Lovelace"]` with illegal transition penalty $T_{O, I\text{-PER}} = -10.0$, valid continuation $T_{B\text{-PER}, I\text{-PER}} = +2.5$, and $T_{B\text{-PER}, O} = +0.5$.
Suppose token emissions are $E_{\text{Ada}} = [2.0, -3.0, 1.8]$ and $E_{\text{Lovelace}} = [0.5, 1.5, 2.2]$:
- Greedy argmax per token picks `B-PER` ($2.0$) then `O` ($2.2$), totaling $2.0 + 2.2 = 4.2$ (splitting the name!).
- Viterbi adds transitions:
  - Path `B-PER -> O`: $2.0 + 0.5 + 2.2 = 4.7$
  - Path `B-PER -> I-PER`: $2.0 + 2.5 + 1.5 = 6.0$ (**winner!**)
  - Path `O -> I-PER`: $1.8 - 10.0 + 1.5 = -6.7$
Viterbi recovers the coherent full-entity span `[B-PER, I-PER]`.

---

## 4. Minimal Production / Reference Pattern

```python
from __future__ import annotations

import math
from collections import Counter


def bm25_score(
    query_tokens: list[str],
    doc_tokens: list[str],
    doc_freqs: dict[str, int],
    num_docs: int,
    avg_doc_len: float,
    k1: float = 1.5,
    b: float = 0.75,
) -> float:
    """Computes Lucene-style BM25 relevance score for a single tokenized document."""
    tf = Counter(doc_tokens)
    doc_len = len(doc_tokens)
    norm_factor = 1.0 - b + b * (doc_len / max(avg_doc_len, 1e-9))
    score = 0.0
    for term in query_tokens:
        f = tf.get(term, 0)
        if f == 0:
            continue
        df = doc_freqs.get(term, 0)
        idf = math.log((num_docs - df + 0.5) / (df + 0.5) + 1.0)
        score += idf * (f * (k1 + 1.0)) / (f + k1 * norm_factor)
    return score


def align_ner_labels(
    word_ids: list[int | None],
    word_labels: list[int],
    ignore_index: int = -100,
) -> list[int]:
    """Aligns word-level BIO labels to HuggingFace fast-tokenizer subword word_ids()."""
    aligned: list[int] = []
    prev_word_id: int | None = None
    for word_id in word_ids:
        if word_id is None:
            # Special tokens ([CLS], [SEP], <PAD>)
            aligned.append(ignore_index)
        elif word_id != prev_word_id:
            # Assign label only to the FIRST subword of each word
            aligned.append(word_labels[word_id])
        else:
            # Ignore continuation subwords (e.g., "##bama") during CrossEntropyLoss
            aligned.append(ignore_index)
        prev_word_id = word_id
    return aligned
```

---

## 5. Failure Modes, Tradeoffs & Reality

| Failure Mode | Symptom | Root Cause | Fix |
|---|---|---|---|
| **NER subword label shift** | Token classification F1 stalls or entity spans truncate mid-word | Assigned word labels to every subword without masking continuations (`-100`) | Align via `encoding.word_ids()` and mask continuation subwords with `-100` |
| **Perplexity comparison across tokenizers** | Smaller-vocab model appears "smarter" via lower perplexity | Token-level PPL depends on $|V|$ and average tokens/word; splitting words lowers per-token entropy | Compare **bits-per-byte (BPB)** or downstream accuracy instead of raw token PPL |
| **Static embedding polysemy failure** | Financial classifier confuses `"river bank"` and `"bank loan"` | Word2Vec/FastText averages all contexts into one vector per surface form | Use contextual encoders (DeBERTa/RoBERTa) or task-specific bi-encoders |
| **BM25 vs. semantic blind spot** | Dense bi-encoder misses exact SKU IDs, error codes (`ERR_5042`), or rare drugs | Dense encoders compress long text into 768 floats, smoothing rare exact tokens | Combine **BM25/SPLADE + dense bi-encoder** via Reciprocal Rank Fusion (RRF), then rerank |
| **Negation blindness in BoW/TF-IDF** | `"server is not healthy"` scores near-identical to `"server is healthy"` | Unigrams treat `"not"` as a low-weight stopword and discard syntax | Include bigrams, keep negation words out of stopword lists, or use a cross-encoder |

**What breaks first in practice:** Before training a 110M-parameter DeBERTa classifier, teams frequently skip a **TF-IDF + Logistic Regression** (or BM25) baseline—and discover later that 90% of production errors come from **tokenizer mismatches** (e.g., aggressive English stopword removal stripping `"not"`, `"no"`, or case-folding destroying ticker symbols/acronyms in NER) and **document truncation** at BERT's 512-token limit (losing the conclusion paragraph of legal/medical PDFs).

---

## 6. Interview Angles

### [Easy] Compare BPE, WordPiece, and SentencePiece Unigram. Why does vocabulary size matter in production?

BPE starts from characters/bytes and greedily merges the most frequent adjacent pair; WordPiece merges the pair that maximizes corpus likelihood ($\text{count}(AB)/(\text{count}(A)\text{count}(B))$); SentencePiece Unigram starts from a large seed vocabulary and iteratively prunes tokens that minimally reduce unigram likelihood while treating raw whitespace (`_`) as a normal symbol. SentencePiece works identically on whitespace-free scripts (Japanese, Chinese) and guarantees lossless detokenization. Larger vocabularies ($100\text{K}+$) compress sequences into fewer tokens (lowering $O(T^2)$ attention cost and API billing per token) but inflate the embedding table $|V| \times d$ and leave rare tokens under-trained.

**Cross-questions to expect:**
- *Why do English-trained BPE tokenizers impose a "token tax" on non-Latin scripts or numbers?* -> Non-English scripts split down to raw UTF-8 bytes ($2\text{–}4\times$ more tokens per sentence), directly multiplying latency and context consumption.
- *What happens if a model sees a character combination never seen during BPE merges?* -> Byte-level BPE (BBPE, base vocab 256 bytes) falls back cleanly to bytes with zero `<UNK>` tokens.

**Trap:** Claiming SentencePiece *is* an algorithm distinct from BPE. SentencePiece is a **library/framework** that supports both Unigram LM (T5/LLaMA 1–2 default) and BPE directly on raw byte streams without pre-tokenization.

### [Medium] How does Word2Vec Negative Sampling avoid an $O(|V|)$ softmax bottleneck, and why does BM25 still beat dense embeddings on exact identifiers?

Standard Skip-gram softmax divides by $\sum_{w \in V} \exp(u_w^\top v_c)$, requiring $|V|$ dot products per training pair. Negative sampling replaces this with binary logistic classification between the true context word $(w_o)$ and $K$ noise words sampled from $P_n(w) \propto f(w)^{3/4}$ (the $3/4$ exponent upweights rare words relative to raw frequency), cutting step complexity from $O(|V|)$ to $O(K+1)$. Separately, dense bi-encoders project text into fixed 768-dim vectors where rare alphanumeric tokens (`"CVE-2024-3094"`) blend into surrounding context; BM25 preserves exact inverted-index term matches with TF saturation ($k_1$) and length normalization ($b$).

**Cross-questions to expect:**
- *Why does SPLADE bridge BM25 and dense retrieval?* -> It uses a Transformer MLM head to output sparse learned expansion weights over the vocabulary, preserving inverted-index exact matching while adding learned synonyms.
- *Why do classic Word2Vec analogies (`king - man + woman = queen`) fail on polysemous words?* -> Static embeddings average distinct senses (`bank`) into one point in vector space.

**Trap:** Assuming dense embeddings strictly dominate BM25 across all queries. Out-of-domain specialized corpora (BEIR benchmarks) consistently show BM25 beating unadapted dense models on exact entities, SKUs, and rare acronyms.

### [Hard] Design a production two-stage search + NER extraction pipeline for 10M clinical/enterprise documents with a 120 ms p95 latency SLA.

For **retrieval**, run a hybrid Stage-1 fan-in: **BM25** (for exact drug codes, ICD-10 IDs, and acronyms) fused with an **HNSW bi-encoder** ($E(d)$ precomputed offline) to fetch top-100 candidates in $<15\text{ ms}$. Then run a distilled **Cross-Encoder reranker** (e.g., MiniLM/BGE-reranker, batch size 32 on FP16 GPU) over only the top-50 candidates ($\sim 40\text{ ms}$) for full cross-attention precision. For **NER**, run a fine-tuned encoder with `word_ids()` first-subword label alignment—and if strict transition invariants (`O -> I-DRUG` forbidden) or nested spans matter, top the encoder with a **Linear-Chain CRF + Viterbi** head rather than independent token argmax.

**Cross-questions to expect:**
- *Why not run the cross-encoder over all 10M documents or even top-1,000?* -> Cross-encoders cannot precompute document embeddings; scoring 1,000 docs of 512 tokens takes seconds per query, blowing the 120 ms SLA.
- *What breaks when documents exceed BERT's 512-token context in NER?* -> Overlapping sliding windows (e.g., stride 128) with center-token voting so entities near chunk boundaries retain left and right context.

**Trap:** Applying independent `argmax` per subword in NER without merging subwords back to word spans or guarding against illegal `I-` transitions.

---

## 7. Takeaways & Connections

- **Subwords balance vocabulary RAM vs. sequence length:** BPE merges by frequency, WordPiece by likelihood, SentencePiece Unigram prunes raw byte streams without whitespace assumptions.
- **BM25 + Dense Bi-Encoder + Cross-Encoder** remains the dominant production retrieval stack: inverted-index precision, semantic recall, and cross-attention reranking within tight latency budgets.
- **NER requires structural alignment twice:** align word-level BIO labels to first subwords (`-100` on continuations) and enforce valid tag transitions via CRF/Viterbi when span legality is strict.
- **LLM & Retrieval deep dives:**
  - [08 — Transformer & NLP Foundations](../../ai-engineering/08-transformer-and-nlp-foundations/README.md) (deep tokenization, self-attention, RoPE, Transformer blocks)
  - [04 — Embeddings and Vector Search](../../ai-engineering/04-embeddings-and-vector-search/README.md) (HNSW, IVF, contrastive embedding training)
  - [05 — Hybrid Search and Reranking](../../ai-engineering/05-rag-systems/03-hybrid-search-and-reranking.md) (RRF, SPLADE, cross-encoder cascades)
- **Next in this module:** [02 — CV Foundations: CNNs and ViTs](02-cv-foundations-cnns-and-vits.md).
