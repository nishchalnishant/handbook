---
module: "01 — How LLMs Work Primer"
topic: "From N-grams to the First Pretrained Transformers"
subtopic: "N-grams, NNLM, Word2Vec, ELMo, GPT, BERT, and T5"
prerequisites: ["../00-overview/01-what-is-ai-engineering.md"]
difficulty: "beginner"
tags: ["llm-primer", "ngrams", "word2vec", "elmo", "bert", "gpt", "t5", "causal-mask"]
status: "unread"
---
# From N-grams to the First Pretrained Transformers

```mermaid
flowchart LR
    N["N-gram Counts (Fixed Lookup)"] --> NNLM["Fixed-Window Neural LM (Bengio 2003)"]
    NNLM --> EMB["Static Word Vectors (Word2Vec 2013)"]
    EMB --> ELMO["Context-Aware BiLSTM (ELMo 2018)"]
    ELMO --> GPT["Causal Decoder Pretrain (GPT 2018)"]
    ELMO --> BERT["Bidirectional Masked Encoder (BERT 2018)"]
    GPT --> GPT2["Scaled Causal Generator (GPT-2 2019)"]
    BERT --> T5["Encoder-Decoder Span Repair (T5 2019)"]
```

## 1. The Problem & Intuition

Every language model tries to answer one deceptively simple question: *given the surrounding text, what probability should we assign to each possible token?* What changed between 2003 and 2019 was **how much past context the model could actually see** and **whether its training objective left behind a model that can write fluent text left-to-right**.

For a software engineer, think of this evolution like upgrading a text autocomplete engine across four bottlenecks:
1. **N-grams (counting):** A hash map keyed by the last $n-1$ exact words. Fast, interpretable, and blind to everything earlier than $n-1$ words—plus completely unable to generalize to synonyms it never saw in that exact slot.
2. **Bengio's Neural LM & Word2Vec (2003–2013):** Replace string keys with learned vectors (embeddings) so `"cat"` and `"dog"` share probability behavior. Word2Vec dropped generation completely to learn fast static word vectors—meaning `"bank"` had one frozen vector whether you meant a river or a credit union.
3. **ELMo (2018):** Processed full sentences forward and backward with a Recurrent Neural Network (BiLSTM), making `"bank"` context-aware, but sequential word-by-word execution prevented training across web-scale corpora.
4. **The 2018 Transformer Fork (BERT vs. GPT vs. T5):** Transformers replaced sequential recurrence with parallel **self-attention**, allowing every token to inspect every other allowed token at once—splitting into **encoders** (great at reading and search) and **causal decoders** (built for streaming generation).

None of these pre-2020 models could reliably follow arbitrary instructions out of the box, because they were trained to fill blanks or predict web continuations—not answer a user.

## 2. First-Principles Mechanics & Math

### 2.1 Counting vs. Continuous Context Windows

An $n$-gram model estimates next-token probability strictly from observed counts inside a trailing window of $n-1$ tokens:

$$P(x_t \mid x_{t-n+1}, \ldots, x_{t-1}) = \frac{\mathrm{count}(x_{t-n+1:t})}{\mathrm{count}(x_{t-n+1:t-1})}$$

Because the lookup table can theoretically contain $|V|^n$ tuples for vocabulary size $|V|$, practical $n$-grams stay around $n = 3$ to $5$. Anything further back than four words—like the subject of a long sentence before a relative clause—vanishes completely from the conditioning key.

Neural language models compress words into continuous vectors and replace the count table with learned parameters $\theta$. Crucially, **causal (left-to-right) Transformers** train every single token position $1 \dots T$ in a document in one parallel pass:

$$\mathcal{L}_{\mathrm{LM}} = -\frac{1}{T}\sum_{t=1}^{T}\log P_\theta(x_t \mid x_{<t})$$

Unlike an $n$-gram window, $x_{<t}$ represents **every earlier token inside the model's context window**, weighted dynamically by self-attention.

### 2.2 Bidirectional Masking vs. Causal Masking (The Fork Every SWE Should Know)

When Google (BERT) and OpenAI (GPT) released Transformer models in 2018, they chose opposite visibility rules—which directly maps to what each architecture still does in production today:

| Architecture | Visibility Mask During Training | Training Task | Production Superpower | What Breaks If Misused |
|---|---|---|---|---|
| **BERT (Encoder)** | **Bidirectional:** every token sees both left *and* right neighbors | Mask ~15% of tokens (`[MASK]`) and reconstruct them | Text embeddings, semantic search, reranking, fast classification | Cannot stream left-to-right answers naturally (no `[MASK]` exists at chat inference) |
| **GPT / GPT-2 (Causal Decoder)** | **Causal (triangular):** token $t$ sees *only* $x_{\le t}$; future tokens hidden | Predict every next token $x_{t+1}$ left-to-right | Unified generation loop: chat, code, JSON, tool calls, streaming | Cannot peek ahead at future user tokens while computing earlier representations |
| **T5 (Encoder-Decoder)** | Bidirectional encoder reads input; causal decoder writes output | Corrupt random spans in input and reconstruct missing spans | Sequence translation, structured seq2seq tasks | Two separate parameter stacks & task prefixes; heavier serving than one unified decoder |

**Why causal decoders won general AI products:** One next-token loop (`given prefix -> sample next token -> append -> repeat`) serves translation, summarization, coding, and multi-turn chat through a single KV-cacheable architecture. Meanwhile, BERT-style encoders quietly power the **embedding and reranking models** inside modern RAG pipelines!

*(Want the matrix multiplication behind self-attention, positional encodings, and BPE tokenization? Dive into [Module 08 — Transformer & NLP Foundations](../08-transformer-and-nlp-foundations/README.md) once you finish the applied on-ramp.)*

## 3. Worked Execution Trace

Consider this 10-token sentence:

`["The", "bank", "that", "held", "our", "savings", "denied", "the", "new", "___"]`

Trace what three model families actually "see" when predicting token 10 (`"loan"`) or encoding token 2 (`"bank"`):

1. **3-Gram Model predicting token 10:**
   - Conditioning key is strictly the last 2 tokens: `("the", "new")`.
   - It **cannot see** `"bank"`, `"savings"`, or `"denied"`. So `"car"`, `"menu"`, `"loan"`, and `"policy"` compete purely on generic bigram frequencies after `"the new"`.
2. **BERT Encoder encoding token 2 (`"bank"`):**
   - Because attention is **bidirectional**, `"bank"` attends simultaneously to left context (`"The"`) and right context (`"held"`, `"savings"`, `"denied"`).
   - Its contextual vector locks firmly onto *financial institution* rather than *riverbank*—which is why encoder embeddings crush keyword overlap on ambiguous queries.
3. **Causal Decoder (GPT / GPT-2) predicting token 10:**
   - The causal mask lets position 9 (`"new"`) attend back across **all 9 prior tokens** (`"The" ... "new"`), picking up `"bank"`, `"savings"`, and `"denied"` with zero fixed-window cutoff.
   - At training time, that single forward pass simultaneously grades predictions at positions $2, 3, \dots, 10$ (predicting `"bank"`, `"that"`, ..., `"loan"`), extracting signal from 100% of tokens instead of BERT's 15% masked subset.

## 4. Minimal Code Pattern

This Python 3.9+ diagnostic implements a Laplace-smoothed $n$-gram model and demonstrates the exact **context-collapse failure mode**: once a separating clause pushes the subject past $n-1$ tokens, the $n$-gram probability becomes completely blind to the subject.

```python
from __future__ import annotations
import math
from collections import Counter, defaultdict


class NGramModel:
    """Laplace-smoothed n-gram language model for measuring context-window collapse."""

    def __init__(self, n: int, smoothing: float = 0.5) -> None:
        if n < 2:
            raise ValueError("n must be >= 2")
        self.n = n
        self.smoothing = smoothing
        self.counts: dict[tuple[str, ...], Counter[str]] = defaultdict(Counter)
        self.vocab: set[str] = set()

    def fit(self, sentences: list[list[str]]) -> None:
        pad = ["<bos>"] * (self.n - 1)
        for sent in sentences:
            tokens = pad + sent + ["<eos>"]
            self.vocab.update(tokens)
            for i in range(self.n - 1, len(tokens)):
                ctx = tuple(tokens[i - self.n + 1 : i])
                self.counts[ctx][tokens[i]] += 1

    def next_token_prob(self, prefix: list[str], candidate: str) -> float:
        ctx = tuple((["<bos>"] * (self.n - 1) + prefix)[-(self.n - 1) :])
        ctx_counts = self.counts.get(ctx, Counter())
        total = sum(ctx_counts.values())
        v = max(1, len(self.vocab))
        return (ctx_counts.get(candidate, 0) + self.smoothing) / (total + self.smoothing * v)


if __name__ == "__main__":
    corpus = [
        "the bank approved the loan".split(),
        "the bank denied the loan".split(),
        "the river bank flooded the trail".split(),
        "the storm flooded the trail".split(),
    ]
    trigram = NGramModel(n=3)
    trigram.fit(corpus)

    short_ctx = "the bank approved the".split()
    long_ctx = "the bank that held our savings approved the".split()

    p_short = trigram.next_token_prob(short_ctx, "loan")
    p_long = trigram.next_token_prob(long_ctx, "loan")
    # Both histories end in ("approved", "the") — any clue older than 2 tokens vanishes!
    print(f"P(loan | short) = {p_short:.4f}, logP = {math.log(p_short):.3f}")
    print(f"P(loan | long)  = {p_long:.4f}, logP = {math.log(p_long):.3f}")
```

## 5. Failure Modes, Tradeoffs & Production Reality

| Failure Mode | Symptom | Root Cause | Modern Replacement |
|---|---|---|---|
| **Fixed-window amnesia** | Model forgets constraints or subjects separated by a long clause | N-grams / fixed MLP windows only condition on $n-1$ trailing tokens | Causal self-attention across the entire prompt prefix |
| **Static word embeddings** | `"Apple"` and `"apple"` or `"bank"` (river vs. finance) collapse to one vector | Word2Vec assigns one static vector per vocabulary string | Contextualized encoders (BERT/BGE/E5) or decoder hidden states |
| **Using BERT as a generator** | Cannot sample fluent multi-sentence answers left-to-right | Masked LM only trains on ~15% masked tokens; inference has no masks | Causal decoders (GPT family, Llama, Qwen, Claude) |
| **Shipping a raw 2019 base LM as a bot** | Prompt `"Summarize this email:"` yields another quiz question or web boilerplate | Pretraining learns document continuation, not user/assistant turns | Instruction tuning (SFT) & preference alignment (Lesson `03`) |

**What breaks first if you confuse encoder and decoder roles?** Teams sometimes try to fine-tune a causal chat model to act as a high-QPS bi-encoder embedding index—or try to force a BERT encoder to generate structured text. Keep the split clear: **bidirectional encoders** compress documents into dense search vectors and rerank scores; **causal decoders** generate streaming text and tool calls.

## 6. Interview Angles

### Q1 (Easy): Why did causal decoders (GPT) become the universal LLM interface instead of masked encoders (BERT) or encoder-decoders (T5)?
**Answer:** BERT's bidirectional masked objective produces strong representations for classification and embeddings, but it is trained to fill `[MASK]` slots rather than generate left-to-right continuations—so it cannot cleanly stream open-ended answers token by token. T5's encoder-decoder *can* generate text, but maintaining two separate parameter stacks adds serving complexity. Causal decoders unify every task into one loop—`append prefix -> predict next token -> cache KV states`—which scales cleanly with KV caching and prompt-only conditioning.

**Cross-questions to expect:**
- *Where does BERT's masked/bidirectional design still win in modern AI stacks?* -> Embedding models, cross-encoder rerankers, and fast lightweight classifiers/guardrails (Modules `04`, `05`, `15`).

**Trap:** Saying "BERT is obsolete because GPT replaced it." Every serious RAG stack relies on bidirectional encoders for retrieval and reranking.

### Q2 (Medium): An $n$-gram model and GPT both maximize next-token probability. What fundamental limitation of $n$-grams did neural Transformers actually remove?
**Answer:** An $n$-gram stores discrete empirical counts for exact trailing tuples, so state-space complexity grows exponentially as $|V|^n$, forcing $n \le 5$ and discarding all longer-range context. Neural embeddings share statistical strength across similar tokens, and causal self-attention replaces the fixed $n-1$ lookup key with a learned function over **all prior tokens** inside the context window—converting exponential vocabulary sparsity into dense matrix operations that scale smoothly with data and compute.

**Cross-questions to expect:**
- *Why didn't bidirectional LSTMs (ELMo) scale up to GPT-3 sizes?* -> Recurrence computes hidden state $h_t$ sequentially from $h_{t-1}$, preventing parallel GPU training across long sequences, whereas attention processes all $T$ training positions simultaneously.

**Trap:** Thinking Transformers use a different loss function from $n$-grams—both optimize next-token cross-entropy; what changed is the conditioning capacity over $x_{<t}$.

### Q3 (Hard): Suppose a downstream RAG system fails because queries like `"apple quarterly margin"` match fruit-orchard docs alongside financial filings. Would you diagnose this as a tokenizer problem or an encoder/context problem?
**Answer:** Primarily a **static-vs-contextual representation problem** (plus retrieval/domain mismatch). A Word2Vec or bag-of-words/BM25 lexical matcher treats `"apple"` as an identical static symbol in both corpora. A bidirectional Transformer encoder (BERT-style embedding) computes the token representation conditioned on `"quarterly"` and `"margin"`, separating Apple Inc. from orchards—provided your chunking preserves surrounding context and your embedding model handles financial entities cleanly.

**Cross-questions to expect:**
- *What happens if the chunk itself only contains `"Apple rose 4%"` without surrounding financial nouns?* -> Even a contextual encoder has little disambiguating signal; contextual chunk headers or metadata filtering fix that at ingestion (Module `05`).

**Trap:** Jumping immediately to fine-tuning a generator LLM when the upstream retrieval embeddings failed to disambiguate context.

## 7. Takeaways & Connections

- **N-grams $\to$ Neural $\to$ Transformers:** The training loss stayed "predict text," while the visible context expanded from 2–4 trailing words to thousands of tokens.
- **Keep encoders and decoders straight:** Bidirectional encoders (`BERT`) power search/embeddings/reranking; causal decoders (`GPT`) power streaming generation.
- **Pretrained base models still don't follow instructions:** Next, see how GPT-3 unlocked few-shot prompting and how Chinchilla changed training budgets in [GPT-3, Scaling Laws, and the Base Model](./02-gpt3-scaling-laws-and-the-base-model.md).
- **Ready for full matrix mechanics later?** See [Self-Attention & Multi-Head Attention](../08-transformer-and-nlp-foundations/03-self-attention-and-multi-head-attention.md) and [BERT vs. GPT vs. T5](../09-model-architectures-and-families/01-bert-vs-gpt-vs-t5-architectures.md).
