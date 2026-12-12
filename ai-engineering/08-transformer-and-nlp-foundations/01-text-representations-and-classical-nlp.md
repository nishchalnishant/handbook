---
module: "08 — Transformer & NLP Foundations"
topic: "Text Representations & Classical NLP"
subtopic: "BoW, TF-IDF, Word2Vec, GloVe, and Contextual Embeddings"
prerequisites: ["Linear Algebra & Probability", "00-overview/01-what-is-ai-engineering.md"]
difficulty: "beginner"
tags: ["nlp", "tfidf", "bm25", "word2vec", "glove", "embeddings", "polysemy"]
status: "unread"
---
# Text Representations & Classical NLP

```mermaid
flowchart LR
    TXT["Input Text: 'river bank' vs 'bank account'"] --> SPARSE["Sparse Representations (BoW / TF-IDF / BM25)"]
    TXT --> STATIC["Static Dense Embeddings (Word2Vec / GloVe)"]
    TXT --> CONTEXT["Contextual Embeddings (BERT / Transformers)"]

    SPARSE --> S_OUT["Dim = |V| (~50K+)<br/>Zero similarity for synonyms<br/>Exact token match"]
    STATIC --> D_OUT["Dim = d (~300)<br/>Captures semantic similarity<br/>Single static vector for 'bank' (Polysemy failure)"]
    CONTEXT --> C_OUT["Dim = d (~768–4096)<br/>v('bank' | river) != v('bank' | account)<br/>Sequence-conditioned"]
```

## 1. The Problem & Intuition

Neural networks and linear models operate on tensors of floating-point numbers, never raw strings. The foundational design question of NLP is: **how do we map discrete text into geometry where algebraic operations reflect human meaning?**

Ideally, a text representation satisfies four properties:
1. **Semantic similarity:** `"car"` and `"automobile"` sit close together in vector space.
2. **Polysemy resolution:** `"bank"` in `"river bank"` gets a different representation than `"bank"` in `"bank account"`.
3. **Order & compositionality:** `"dog bites man"` differs from `"man bites dog"`.
4. **Computational tractability:** vectors remain compact enough for fast similarity search and gradient updates.

Historically, NLP solved these requirements in three waves:
- **Sparse lexical counts (Bag-of-Words, TF-IDF, BM25):** represent documents by exact word frequencies in a $|V|$-dimensional space. Fast, interpretable, zero training required—but blind to synonyms and word order.
- **Static dense embeddings (Word2Vec, GloVe):** learn low-dimensional vectors ($d \approx 100\text{–}300$) from the **distributional hypothesis** (*"you shall know a word by the company it keeps"*). Synonyms cluster and analogies emerge, yet each vocabulary entry still has only **one fixed vector** regardless of context.
- **Contextual embeddings (Transformers):** compute each token's vector dynamically as a function of the entire surrounding sequence.

Understanding classical sparse and static methods is not mere history—**BM25 + dense hybrid retrieval** and **TF-IDF + logistic regression baselines** remain production staples because they solve exact-match and latency/cost regimes where pure LLMs fail.

---

## 2. First-Principles Mechanics & Math

Before writing the general equations, picture a tiny 3-word vocabulary `["river", "bank", "loan"]`. Counting words turns a query `"river bank"` into `[1, 1, 0]` and a finance doc `"bank loan"` into `[0, 1, 1]`: their dot product is `1` solely because they share `"bank"`, even though `"river"` is the rarer, more informative clue. Scaling each coordinate by corpus rarity (**TF-IDF / BM25**) downweights common overlap, while compressing `50,000` orthogonal word axes into `300` shared latent coordinates (**Word2Vec / GloVe**) lets `"car"` and `"automobile"` align whenever they keep the same neighboring words (`"engine"`, `"tire"`).

### Bag-of-Words (BoW) and $n$-Grams
Given a fixed vocabulary $V$ of size $|V|$, a document $d$ is mapped to a count vector $\mathbf{x}_d \in \mathbb{R}^{|V|}$ where $x_{d,t} = f_{t,d}$ is the frequency of term $t$ in $d$.

- **Order blindness:** BoW treats a document as an unordered multiset. Adding bigrams/trigrams ($n$-grams like `"not good"`) recovers local phrases at the cost of blowing up vocabulary size from $|V|$ to $O(|V|^n)$.
- **Orthogonality failure:** Distinct words occupy orthogonal basis axes $\mathbf{e}_i^\top \mathbf{e}_j = 0$, so `"car"` and `"automobile"` have zero similarity unless they co-occur with overlapping terms in the same query/document.

### TF-IDF (Term Frequency–Inverse Document Frequency)
Raw counts over-weight high-frequency stopwords (`"the"`, `"is"`). TF-IDF scales each term by how common it is in a single document relative to how rare it is across a corpus $D$ of $N$ documents:

$$\text{TF}(t, d) = \frac{f_{t,d}}{\sum_{k \in d} f_{k,d}}, \qquad \text{IDF}(t, D) = \log \left(\frac{N}{|\{d \in D : t \in d\}|}\right)$$

$$\text{TF-IDF}(t, d, D) = \text{TF}(t, d) \times \text{IDF}(t, D)$$

In practice, libraries like `scikit-learn` add smoothing to prevent division by zero and ensure terms appearing in every document still retain non-zero weight:

$$\text{IDF}_{\text{smooth}}(t, D) = \log\left(\frac{1 + N}{1 + \text{df}(t)}\right) + 1$$

Document vectors are usually $L_2$-normalized ($\hat{\mathbf{v}}_d = \mathbf{v}_d / \|\mathbf{v}_d\|_2$) so cosine similarity reduces to a sparse dot product $\hat{\mathbf{v}}_q^\top \hat{\mathbf{v}}_d$ unaffected by document length.

**BM25 (Modern Search Refinement):** Production keyword search engines (Elasticsearch, OpenSearch) refine TF-IDF with **term-frequency saturation** ($k_1 \approx 1.2\text{–}2.0$, so repeating a word 50 times does not give $50\times$ the score) and **soft document-length normalization** ($b \approx 0.75$):

$$\text{BM25}(q, d) = \sum_{t \in q} \text{IDF}(t) \cdot \frac{f_{t,d} (k_1 + 1)}{f_{t,d} + k_1 \left(1 - b + b \frac{|d|}{\text{avgdl}}\right)}$$

### Static Dense Embeddings: Word2Vec & GloVe
Instead of one axis per word, Word2Vec learns an embedding matrix $W \in \mathbb{R}^{|V| \times d}$ (center vectors $v_w$) and an output matrix $W' \in \mathbb{R}^{|V| \times d}$ (context vectors $u_w$) where $d \ll |V|$ (typically $d = 300$).

#### Word2Vec Skip-Gram Objective
Given a center word $w_t$, Skip-gram predicts surrounding context words within window size $c$:

$$\mathcal{L}_{\text{SG}} = -\sum_{t=1}^{T} \sum_{-c \le j \le c,\; j \ne 0} \log P(w_{t+j} \mid w_t)$$

Under the full softmax formulation:

$$P(w_o \mid w_c) = \frac{\exp(u_o^\top v_c)}{\sum_{w=1}^{|V|} \exp(u_w^\top v_c)}$$

Computing the partition function $\sum_{w=1}^{|V|} \exp(u_w^\top v_c)$ costs $O(|V|d)$ per word—prohibitive when $|V| = 10^6$.

#### Negative Sampling (SGNS)
Skip-gram with Negative Sampling replaces the $|V|$-way softmax with $k + 1$ binary logistic classifications (1 true context pair + $k$ noise words drawn from a smoothed unigram distribution $P_n(w) \propto U(w)^{3/4}$, which boosts rare words relative to raw unigram frequencies):

$$\mathcal{L}_{\text{SGNS}} = -\log \sigma(u_o^\top v_c) - \sum_{i=1}^{k} \mathbb{E}_{w_i \sim P_n}\left[\log \sigma(-u_{w_i}^\top v_c)\right]$$

where $\sigma(z) = \frac{1}{1 + e^{-z}}$. Per-step complexity drops from $O(|V|d)$ to $O(kd)$ ($k \approx 5\text{–}20$). (Its sibling, **CBOW**, averages context vectors to predict the center word—faster on frequent words, whereas Skip-gram trains better representations for rare words.)

#### GloVe (Global Vectors)
Rather than iterating over sliding windows stochastically, GloVe constructs a global word-word co-occurrence matrix $X$ ($X_{ij}$ = weighted co-occurrences of $i$ and $j$) and optimizes weighted least squares directly against log co-occurrence counts:

$$J_{\text{GloVe}} = \sum_{i,j=1}^{|V|} f(X_{ij}) \left(w_i^\top \tilde{w}_j + b_i + \tilde{b}_j - \log X_{ij}\right)^2$$

where $f(X_{ij}) = \min\left(1, (X_{ij}/x_{\max})^{0.75}\right)$ prevents ultra-frequent pairs (like `"of"` + `"the"`) from dominating the loss. Mathematically, Levy & Goldberg showed that SGNS implicitly factorizes a shifted Pointwise Mutual Information (PMI) matrix $\text{PMI}(w, c) - \log k$, unifying Skip-gram and GloVe as low-rank factorizations of co-occurrence statistics.

**Why linear analogies emerge:** Because log co-occurrence ratios reflect relational shifts (e.g., $\frac{P(\text{royal} \mid \text{king})}{P(\text{royal} \mid \text{queen})} \approx 1$ while $\frac{P(\text{he} \mid \text{king})}{P(\text{he} \mid \text{queen})} \gg 1$), difference vectors cancel shared semantics: $\mathbf{v}_{\text{king}} - \mathbf{v}_{\text{man}} + \mathbf{v}_{\text{woman}} \approx \mathbf{v}_{\text{queen}}$.

### Why Static Embeddings Fail vs. Contextual Embeddings
A static embedding layer is a pure lookup table $f(w) = E[w] \in \mathbb{R}^d$. Regardless of context:

$$E[\text{"bank"} \mid \text{"river bank"}] \equiv E[\text{"bank"} \mid \text{"bank account"}]$$

Because `"bank"` appears near both `{"river", "water", "erosion"}` and `{"loan", "account", "vault"}`, SGNS converges to a single vector sitting roughly at a weighted superposition of both senses.

**Contextual embeddings** (Transformers) replace the lookup output with a sequence-conditioned function:

$$\mathbf{h}_i = \text{Transformer}(w_1, \dots, w_i, \dots, w_T)_i \in \mathbb{R}^d$$

Through self-attention, the representation of `"bank"` pulls features from `"river"` in sentence A and from `"account"` in sentence B, dynamically separating word senses in representation space.

---

## 3. Worked Numerical Example

### Part A: TF-IDF & Lexical Collision on a 3-Document Corpus
Consider $N = 3$ short documents:
- $D_1$: `"river bank overflow"` (3 terms)
- $D_2$: `"bank account balance"` (3 terms)
- $D_3$: `"river water flow"` (3 terms)

Using unsmoothed $\text{IDF}(t) = \ln(N / \text{df}(t))$ and $\text{TF}(t, d) = f_{t,d}/|d|$:
- $\text{df}(\text{river}) = 2 \implies \text{IDF}(\text{river}) = \ln(3/2) \approx 0.4055$
- $\text{df}(\text{bank}) = 2 \implies \text{IDF}(\text{bank}) = \ln(3/2) \approx 0.4055$
- $\text{df}(\text{overflow}) = \text{df}(\text{account}) = \text{df}(\text{balance}) = \text{df}(\text{water}) = \text{df}(\text{flow}) = 1 \implies \text{IDF} = \ln(3/1) \approx 1.0986$

For $D_1$ (`river`, `bank`, `overflow`): each term has $\text{TF} = 1/3$:
- $w_{\text{river}, D_1} = \frac{1}{3}(0.4055) = 0.1352$
- $w_{\text{bank}, D_1} = \frac{1}{3}(0.4055) = 0.1352$
- $w_{\text{overflow}, D_1} = \frac{1}{3}(1.0986) = 0.3662$
- Norm $\|D_1\|_2 = \sqrt{0.1352^2 + 0.1352^2 + 0.3662^2} = \sqrt{0.1707} = 0.4131$

For $D_2$ (`bank`, `account`, `balance`), by symmetry $\|D_2\|_2 = 0.4131$ and $w_{\text{bank}, D_2} = 0.1352$.
Cosine similarity between $D_1$ (geology) and $D_2$ (finance):

$$\cos(D_1, D_2) = \frac{0.1352 \times 0.1352}{0.4131 \times 0.4131} = \frac{0.01828}{0.17065} \approx 0.107$$

Meanwhile, suppose a query is $Q = \text{"stream flooding"}$ (synonyms of $D_1$):

$$\cos(Q, D_1) = 0.000$$

TF-IDF falsely matches $D_1$ and $D_2$ because of the homograph `"bank"`, while scoring $0$ on a semantically identical query with zero exact word overlap.

### Part B: One SGNS Update Step
Suppose center vector $v_{\text{bank}} = [0.6, 0.2]$, true context $u_{\text{river}} = [0.8, 0.4]$, and 1 negative sample $u_{\text{pizza}} = [0.5, -0.5]$:
1. Positive logit: $u_{\text{river}}^\top v_{\text{bank}} = 0.6(0.8) + 0.2(0.4) = 0.56 \implies \sigma(0.56) \approx 0.6365$.
2. Negative logit: $-u_{\text{pizza}}^\top v_{\text{bank}} = -(0.6(0.5) + 0.2(-0.5)) = -0.20 \implies \sigma(-0.20) \approx 0.4502$.
3. Loss: $\mathcal{L} = -\ln(0.6365) - \ln(0.4502) \approx 0.4518 + 0.7981 = 1.2499$.
4. Gradient wrt $v_{\text{bank}}$:

$$\frac{\partial \mathcal{L}}{\partial v_{\text{bank}}} = (\sigma(0.56) - 1) u_{\text{river}} + (1 - \sigma(-0.20)) u_{\text{pizza}} = -0.3635[0.8, 0.4] + 0.5498[0.5, -0.5] = [-0.0159, -0.4203]$$

Subtracting $\eta \nabla v_{\text{bank}}$ pulls $v_{\text{bank}}$ closer to $u_{\text{river}}$ and away from $u_{\text{pizza}}$—and if `"bank"` also co-occurs with `"account"`, the opposite pull averages them into one compromised vector.

---

## 4. Minimal Code Pattern

```python
import numpy as np
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression
from sklearn.metrics.pairwise import cosine_similarity
from sklearn.pipeline import make_pipeline

docs = [
    "river bank overflow after heavy rain",
    "bank account balance and wire transfer",
    "automobile engine repair and tire service",
]

# 1. TF-IDF retrieval fails on exact synonyms ("car" vs "automobile")
vec = TfidfVectorizer()
doc_matrix = vec.fit_transform(docs)
query_vec = vec.transform(["car maintenance"])
sims = cosine_similarity(query_vec, doc_matrix)[0]
print("TF-IDF cosine sims for 'car maintenance':", np.round(sims, 3))
# Output: [0. 0. 0.] -> zero lexical overlap despite clear semantic match

# 2. Static embedding lookup demonstrates polysemy collapse
static_table = {
    "river": np.array([0.9, 0.1]),
    "bank": np.array([0.5, 0.5]),      # forced compromise between river & finance
    "account": np.array([0.1, 0.9]),
}
def static_sentence_mean(words):
    return np.mean([static_table[w] for w in words], axis=0)

print("Static 'bank' is identical in both contexts:",
      np.allclose(static_table["bank"], static_table["bank"]))

# 3. Classical production baseline: TF-IDF (1,2)-grams + Logistic Regression
train_texts = [
    "wire transfer failed error 502",
    "refund for duplicate charge on invoice",
    "river flooding warning near bridge",
    "heavy rain caused creek overflow",
]
train_labels = ["billing", "billing", "weather", "weather"]

clf = make_pipeline(
    TfidfVectorizer(ngram_range=(1, 2), sublinear_tf=True, min_df=1),
    LogisticRegression(C=2.0, class_weight="balanced", max_iter=1000),
)
clf.fit(train_texts, train_labels)
print("Prediction:", clf.predict(["invoice charge failed"])[0])  # -> 'billing'
```

---

## 5. Failure Modes, Tradeoffs & Production Reality

| Dimension | BoW / TF-IDF / BM25 | Static Dense (Word2Vec / GloVe) | Contextual Dense (Transformers) |
| :--- | :--- | :--- | :--- |
| **Vector Type** | Sparse, dim $= \|V\|$ ($10^4\text{–}10^6$) | Dense, $d = 100\text{–}300$ | Dense, $d = 384\text{–}4096$ |
| **Polysemy Handling** | None | None (one vector per word) | Full context conditioning |
| **Synonym Matching** | Fails (zero dot product) | Strong at word level | Strong at phrase/document level |
| **Exact Code / SKU / Error IDs** | Exact and deterministic | Often OOV or blurred | Can blur rare codes (e.g., `ERR_4092` vs `ERR_4093`) |
| **Training Data Required** | Zero (unsupervised corpus stats) | Large unlabeled corpus | Massive pretraining + contrastive tuning |
| **Inference Latency** | $<1\text{ ms}$ on CPU | $<1\text{ ms}$ (array lookup) | $5\text{–}50\text{ ms}$ (GPU preferred) |
| **Interpretability** | High (exact term weights) | Low | Low |

### What Breaks First in Production
1. **Pure dense retrieval on technical strings:** Dense embeddings map `"INV-2024-0081"` and `"INV-2024-0082"` to nearly identical vectors ($\cos \approx 0.99$), returning the wrong invoice. Production RAG therefore fuses **BM25 + Dense Vector Search** via Reciprocal Rank Fusion (RRF).
2. **Vocabulary drift in TF-IDF:** New product names or slang absent at `fit()` time are silently dropped by `TfidfVectorizer` (mitigated via character $n$-grams or feature hashing `HashingVectorizer`, though hashing sacrifices inverse interpretability).
3. **Unweighted static averaging:** Averaging Word2Vec vectors across a 100-word document dilutes signal with stopwords; weighting by SIF (Smooth Inverse Frequency) or switching to a contextual encoder is required beyond short phrases.

---

## 6. Interview Angles

### Q1 (Easy): How does TF-IDF prevent common words like "the" from dominating similarity scores, and what refinement does BM25 add?
**Answer:** TF-IDF multiplies local Term Frequency (how often $t$ appears in document $d$) by Inverse Document Frequency $\log(N / \text{df}(t))$ (how rare $t$ is across the corpus). Words appearing in nearly every document have $\text{df}(t) \approx N$, driving $\text{IDF} \to 0$. BM25 improves on raw TF-IDF in two ways: (1) it applies **TF saturation** via $k_1$ so a term appearing 50 times does not score $50\times$ higher than appearing 5 times, and (2) it uses tunable length normalization $b$ relative to average document length so short titles are not unfairly penalized against long articles.

**Cross-questions to expect:**
- *Why do we usually L2-normalize TF-IDF vectors before computing dot products?* -> Without normalization, long documents accumulate larger vector norms simply by containing more words, biasing dot-product ranking toward verbosity.
- *What happens if a query term never appeared in the training corpus?* -> Unsmoothed IDF causes division by zero; smoothed IDF (`+1` in numerator and denominator) or ignoring unseen terms avoids crashes.

**Trap:** Claiming TF-IDF captures word order or semantics. Unigram TF-IDF is strictly order-invariant and assigns zero similarity to synonyms like `"physician"` and `"doctor"` unless both occur in the same document.

### Q2 (Medium): Compare Skip-gram with Negative Sampling (SGNS) to GloVe, and explain why Word2Vec cannot disambiguate "apple" (fruit) vs "Apple" (company).
**Answer:** Skip-gram trains a shallow classifier to predict context words within window $c$ given a center word, using Negative Sampling ($k$ noise draws from $U(w)^{3/4}$) to turn an $O(|V|d)$ softmax into $O(kd)$ binary logistic updates. GloVe instead builds a global co-occurrence matrix $X_{ij}$ first and performs weighted least-squares regression on $\log X_{ij}$. Both implicitly factorize global log co-occurrence/PMI statistics. Neither can disambiguate `"apple"` vs `"Apple"` (assuming normalized casing) because both map each token string deterministically to a single row index in an embedding table $E \in \mathbb{R}^{|V| \times d}$—the learned vector is forced into an average of all contexts where the string appears.

**Cross-questions to expect:**
- *Why does SGNS raise unigram frequencies to the $3/4$ power instead of uniform or raw frequencies?* -> Raw unigram sampling draws `"the"` too often and rare words almost never; uniform sampling picks rare gibberish words with zero signal. Raising to $0.75$ compresses the heavy tail, upweighting mid-to-rare words so their embeddings receive meaningful negative updates.
- *Why does CBOW train faster than Skip-gram, yet Skip-gram is often preferred for smaller corpora?* -> CBOW averages $2c$ context words into one update step, smoothing over rare word signals; Skip-gram creates $2c$ separate training pairs per center word, giving rare words explicit individual gradient updates.

**Trap:** Assuming Word2Vec vectors encode compositional phrase meaning automatically or that `king - man + woman = queen` is explicitly trained. Linear analogies are an emergent side effect of log co-occurrence ratios across contexts.

### Q3 (Hard): A product team wants to replace a legacy TF-IDF + Logistic Regression ticket classifier (0.8 ms p99 on CPU) with an LLM embedding model + neural classifier. When should you push back, and when should you switch?
**Answer:** Push back if: (1) classes are driven by explicit lexical cues, SKU/error codes, or domain terminology (`"chargeback"`, `"ERR_502"`), (2) labeled data is plentiful (>10K clean examples per class) and TF-IDF already hits target F1, or (3) strict CPU latency (<5 ms) or zero-GPU cost constraints dominate. Switch to contextual embeddings (e.g., a 100M–300M encoder like ModernBERT/DeBERTa or contrastive bi-encoder) when: (a) labels depend on paraphrase, negation (`"not working"` vs `"working"`), sarcasm, or cross-clause coreference where n-gram TF-IDF fails, (b) labeled data is scarce (<500 samples) so pretrained semantic transfer matters, or (c) multilingual generalization is needed without maintaining separate per-language tokenizers/vocabularies.

**Cross-questions to expect:**
- *Suppose error analysis shows the TF-IDF classifier fails mainly on unseen synonyms, but GPU inference violates your 5 ms budget. What architectural middle ground exists?* -> Distill a fine-tuned encoder teacher into a TinyBERT/MiniLM ONNX/INT8 quantized student (~2–4 ms on CPU), or enrich TF-IDF with subword character $n$-grams + frozen fastText subword vectors + Logistic Regression, or run TF-IDF as stage 1 and route only low-confidence margin predictions to an encoder!
- *Why might an off-the-shelf dense embedding actually score worse than BM25 on a support-ticket search benchmark?* -> Dense models compress whole passages into a single fixed vector, smoothing over exact rare tokens like product serial numbers, error codes, or acronyms (`"K8s OOMKilled 137"`). Without hybrid lexical fusion, precision on exact-match queries drops sharply.

**Trap:** Treating classical NLP as strictly obsolete. In enterprise search and low-latency routing, BM25 and linear classifiers over sparse $n$-grams frequently win on cost-adjusted accuracy and exact identifier recall.

---

## 7. Takeaways & Connections

- **Key Takeaways:**
  - TF-IDF / BM25 remain unbeatable for zero-training, interpretable, exact-token matching (error codes, SKUs, names), though blind to synonyms.
  - Word2Vec (SGNS) and GloVe compress co-occurrence statistics into dense $d \ll |V|$ spaces where geometry captures similarity, but fail fundamentally on **polysemy** due to static single-vector lookup.
  - Contextual representations solve polysemy and compositionality by making every token's vector depend on the full sequence—first requiring subword tokenization and self-attention.
- **Next & Related Topics:**
  - How raw text becomes discrete IDs before embedding lookup: [Tokenization Deep Dive](./02-tokenization-deep-dive.md)
  - How Transformers build dynamic contextual embeddings: [Self-Attention & Multi-Head Attention](./03-self-attention-and-multi-head-attention.md)
  - Modern contrastive embeddings & ANN search: [Embedding Fundamentals & Training](../04-embeddings-and-vector-search/01-embedding-fundamentals-and-training.md)
  - Combining BM25 with dense vector search in production RAG: [Hybrid Search & Reranking](../05-rag-systems/03-hybrid-search-and-reranking.md)
  - Deciding when classical ML beats encoders or LLMs: [Choosing the Right Architecture](../09-model-architectures-and-families/05-choosing-the-right-architecture.md)
