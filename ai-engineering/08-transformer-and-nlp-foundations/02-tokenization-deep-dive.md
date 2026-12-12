---
module: "08 — Transformer & NLP Foundations"
topic: "Tokenization Deep Dive"
subtopic: "BPE, WordPiece, SentencePiece, Fertility, and Failure Modes"
prerequisites: ["08-transformer-and-nlp-foundations/01-text-representations-and-classical-nlp.md"]
difficulty: "intermediate"
tags: ["tokenization", "bpe", "wordpiece", "sentencepiece", "unigram", "tiktoken", "fertility"]
status: "unread"
---
# Tokenization Deep Dive (BPE, WordPiece, SentencePiece)

```mermaid
flowchart LR
    RAW["Raw UTF-8 String<br/>'Hello, world! 2025'"] --> NORM["1. Normalization & Pre-tokenization<br/>(Unicode NFC / regex split on spaces, punct, digits)"]
    NORM --> ALG{"2. Subword Algorithm"}
    ALG -->|"GPT / Llama 3"| BPE["Byte-Level BPE<br/>(256 base bytes, greedy max-freq merge)"]
    ALG -->|"BERT / DistilBERT"| WP["WordPiece<br/>(PMI / likelihood score, '##' suffix)"]
    ALG -->|"T5 / Llama 1-2 / mT5"| SP["SentencePiece (Unigram / BPE)<br/>(Lossless '▁' space, EM pruning)"]
    BPE --> IDS["3. Integer Token IDs<br/>[9906, 11, 1917, 0, ...]"]
    WP --> IDS
    SP --> IDS
    IDS --> EMB["4. Embedding Table Lookup<br/>E in R^(V x d)"]
```

## 1. The Problem & Intuition

An LLM never sees letters, whitespace, or punctuation—it receives a sequence of integer indices into an embedding matrix $E \in \mathbb{R}^{V \times d}$. **Tokenization** is the deterministic (or occasionally stochastic during training) bijection/compression step between raw Unicode strings and integer IDs.

Why not tokenize at word or character boundaries?
- **Word-level:** Splits on spaces/punctuation. Vocabulary $|V|$ explodes across typos, URLs, code identifiers, and inflections (`"run"`, `"running"`, `"runner"` share zero weights). Any unseen test word collapses into a dead `<UNK>` token—complete information loss.
- **Character-level:** Tiny vocabulary ($|V| \approx 256$ bytes), zero `<UNK>`, natural spelling awareness. However, English averages $\sim 5\text{–}6$ chars/word, making sequences $4\text{–}6\times$ longer. Under $O(N^2)$ self-attention, a $5\times$ longer sequence increases attention compute by **$25\times$** and shrinks effective context length by $5\times$.
- **Subword-level:** The Pareto optimal compromise. Frequent words (`" the"`, `"function"`) become single atomic tokens, while rare or compound words (`"unrecognizable"`) decompose into meaningful morphemes (`"un"`, `"recogniz"`, `"able"`).

Crucially, tokenization is **not** a harmless preprocessing detail: it directly governs API billing, usable context capacity, multilingual fairness (**token tax**), and notorious failure modes in spelling, counting, and arithmetic.

---

## 2. First-Principles Mechanics & Math

### 1. Byte-Pair Encoding (BPE) & Byte-Level BPE (`tiktoken`)
Originally a data compression algorithm (Gage 1994), adapted to NLP by Sennrich et al. (2016), and made universal by GPT-2 via **Byte-Level BPE**.

**Training Algorithm:**
1. Pre-tokenize text using regex rules (splitting whitespace, punctuation, and optionally digit chunks) so merges never cross disallowed boundaries (e.g., merging `"dog."` into one token across `"dog"` and `"."`).
2. Initialize base vocabulary with all symbols—for Byte-Level BPE, the **256 possible raw UTF-8 bytes** (`0x00`–`0xFF`, mapped to printable Unicode glyphs so whitespace displays as `Ġ`). This guarantees **zero `<UNK>` tokens** for any possible byte sequence, including emojis and unseen scripts.
3. Repeat until $|V| = V_{\text{target}}$:
   - Count all adjacent symbol pairs $(A, B)$ across the corpus.
   - Select the single most frequent pair:
     $$(A^*, B^*) = \arg\max_{(A, B)} \text{count}(A, B)$$
   - Merge all occurrences of $(A^*, B^*) \to A^*B^*$, add $A^*B^*$ to $V$, and append $(A^*, B^*)$ to the ordered merge list.

**Inference:** Start from bytes of each pre-tokenized chunk and apply learned merge rules **strictly in training order** (equivalently, always merge the next pair with the lowest merge rank). Fast Rust implementations like OpenAI's `tiktoken` run 10–100$\times$ faster than pure Python.

**Pre-tokenization digit rules:** Both `cl100k_base` (GPT-4) and Llama 3 (`128K`) use a pre-tokenization regex containing `\p{N}{1,3}`, which forces numbers to split into chunks of 1–3 digits (`"2025"` $\to$ `["202", "5"]` or `["2", "025"]`) rather than merging arbitrarily long numerals, whereas models like Gemma and Qwen2/3 enforce single-digit splitting (`"2025"` $\to$ `["2", "0", "2", "5"]`) for consistent place-value alignment.

### 2. WordPiece (BERT, DistilBERT, ELECTRA)
WordPiece resembles BPE (bottom-up greedy merging), except instead of merging the *most frequent* pair, it merges the pair that **maximizes the likelihood of a unigram language model** over the training corpus.

Removing two separate tokens $A$ and $B$ with counts $c(A), c(B)$ and replacing adjacent occurrences $c(AB)$ changes corpus log-likelihood proportionally to:

$$\text{score}(A, B) = \frac{\text{count}(AB)}{\text{count}(A) \times \text{count}(B)}$$

Notice this is proportional to $\exp(\text{PMI}(A, B))$! If `"e"` and `"s"` are individually everywhere, merging them yields a low score unless `"es"` co-occurs far more often than chance. Rare root + affix pairs that strongly co-occur get merged earlier than in raw-frequency BPE.

**Word-boundary convention:** WordPiece attaches `##` to non-initial subwords (`"tokenization"` $\to$ `["token", "##ization"]`), allowing lossless detokenization back to word boundaries (though BERT-uncased lowercases text upfront, which is lossy).

### 3. SentencePiece & Unigram LM (T5, Llama 1/2, mT5, Gemma)
**SentencePiece** (Kudo & Richardson 2018) is a framework rather than a single algorithm (it supports both BPE and Unigram LM) with two defining architectural properties:
1. **No language-specific pre-tokenization:** It treats the entire input as a raw Unicode stream, encoding spaces as the meta-symbol **`▁` (`U+2581`)**. `"Hello world"` $\to$ `["▁Hello", "▁world"]`. This makes tokenization completely **lossless/reversible** and works natively for non-space-delimited languages (Japanese, Chinese, Thai).
2. **Byte fallback (`<0xNN>`):** If an out-of-vocabulary Unicode character appears, SentencePiece falls back to its UTF-8 bytes (`<0xE2>`, `<0x82>`, `<0xAC>` for `€`), eliminating `<UNK>` when enabled (used in Llama 1/2, Gemma).

**The Unigram LM Algorithm (Top-Down EM Pruning):**
Unlike bottom-up BPE/WordPiece, Unigram LM starts with a massive seed vocabulary $V_0$ (e.g., top 1M substrings from a suffix array) and **prunes down** to $V_{\text{target}}$:
1. Under a unigram model, the probability of a segmentation $\mathbf{x} = (x_1, \dots, x_M)$ of sentence $S$ is:
   $$P(\mathbf{x}) = \prod_{i=1}^{M} p(x_i), \qquad \sum_{v \in V} p(v) = 1$$
2. **E-step / Inference:** Find the most probable segmentation $\mathbf{x}^* = \arg\max_{\mathbf{x} \in \mathcal{S}(S)} P(\mathbf{x})$ via the **Viterbi algorithm** in $O(|S|)$.
3. **M-step:** Update token probabilities $p(v)$ via **Expectation-Maximization (EM)** over expected counts across all valid segmentations.
4. **Pruning:** For each token $v \in V$ (except single characters/bytes), compute the exact corpus log-likelihood drop $\Delta \mathcal{L}_v$ if $v$ were removed. Discard the bottom $10\text{–}20\%$ least-impactful tokens and repeat until $|V| = V_{\text{target}}$.

*Bonus capability:* Because Unigram defines a probability distribution over multiple valid segmentations, training can sample subwords stochastically (**subword regularization**), improving model robustness to spelling/segmentation quirks.

### 4. Vocabulary Size, Softmax Bottleneck & Fertility Math
Choosing vocabulary size $V$ trades sequence length against parameter memory and logit compute:
- **Embedding & LM Head Memory:** With weight tying disabled (standard in modern LLMs), input embedding $E \in \mathbb{R}^{V \times d}$ and output LM head $W_{\text{head}} \in \mathbb{R}^{d \times V}$ consume:
  $$\text{Memory}_{\text{vocab}} = 2 \times V \times d \times b_{\text{dtype}}$$
  At decode step $t$, computing logits $z = h_t W_{\text{head}}$ costs $2Vd$ FLOPs and requires loading $V \cdot d \cdot b_{\text{dtype}}$ bytes from HBM—the **softmax bottleneck** for very large $V$ or small models!
- **Sparse gradients:** Larger $V$ means rare tokens occur fewer times during pretraining, leaving their embedding vectors under-trained (or even untouched—causing *"glitch tokens"* like `SolidGoldMagikarp`).
- **Fertility ($F$) and Token Tax:** Define fertility as average tokens produced per word (or per character across scripts):
  $$F = \frac{N_{\text{tokens}}}{N_{\text{words}}}$$
  Because Transformer attention scales as $O(N_{\text{tokens}}^2)$ and KV cache scales as $O(N_{\text{tokens}})$, a language with $3\times$ higher fertility suffers $3\times$ higher API token cost, $3\times$ slower decode latency, $3\times$ smaller effective context window, and $9\times$ prefill attention FLOPs!

### 5. Why LLMs Fail at Spelling, Counting & Arithmetic
1. **No character introspection inside atomic IDs:** `"strawberry"` might tokenize into `["st", "raw", "berry"]` or `["str", "aw", "berry"]`. The model receives three opaque integer IDs—it never inspects the raw ASCII characters unless it memorized the spelling of each subword piece during pretraining.
2. **Inconsistent number chunking:** Depending on BPE frequencies, `"1000"` might be `[1000]` (1 token), `"10000"` $\to$ `[1251, 15, 12279]`, while `"9999"` $\to$ `[999, 9]` and `"9998"` $\to$ `[99, 98]`. The model cannot rely on fixed base-10 place-value alignment across tokens to compute carries!
3. **Leading-space & trailing-space sensitivity:** `"dog"` and `" dog"` have completely different token IDs (`Ġdog` vs `dog`). Sending a prompt ending in a trailing space `"Tell me about "` forces the model to predict a token *without* a leading space—violating its normal distribution over word-start tokens (`Ġ...`) and degrading completions!

---

## 3. Worked Numerical Example

### Part A: BPE vs. WordPiece Merge Selection on a Toy Corpus
Suppose our pre-tokenized corpus has word counts (`</w>` marks end of word):
- `l o w </w>`: 5
- `l o w e r </w>`: 2
- `n e w e s t </w>`: 6
- `w i d e s t </w>`: 3

Initial unigram symbol counts across all $5 + 2 + 6 + 3 = 16$ words:
- `l`: $5+2=7$, `o`: $5+2=7$, `w`: $5+2+6+3=16$, `e`: $2 + 6 \times 2 + 3 = 17$ (counting both `e`s in `newest`), `r`: $2$, `n`: $6$, `s`: $6+3=9$, `t`: $6+3=9$, `i`: $3$, `d`: $3$, `</w>`: $16$.

Top adjacent pair counts:
- `(e, s)`: $6 + 3 = 9$
- `(s, t)`: $6 + 3 = 9$
- `(t, </w>)`: $6 + 3 = 9$
- `(l, o)`: $5 + 2 = 7$
- `(o, w)`: $5 + 2 = 7$

**1. What BPE picks first:** Highest raw frequency $\implies$ `(e, s)` (count **9**), merging to `es` (`n e w es t </w>`, `w i d es t </w>`). Step 2 merges `(es, t)` $\to$ `est` (count 9). Step 3 merges `(est, </w>)` $\to$ `est</w>` (count 9). Step 4 merges `(l, o)` $\to$ `lo` (count 7). Step 5 merges `(lo, w)` $\to$ `low` (count 7). On unseen word `"lowest"`, BPE encodes `["low", "est</w>"]`!

**2. What WordPiece picks first:** Computes $\text{score}(A, B) = \frac{\text{count}(AB)}{\text{count}(A) \cdot \text{count}(B)}$:
- $\text{score}(e, s) = \frac{9}{17 \times 9} = \frac{1}{17} \approx 0.0588$
- $\text{score}(s, t) = \frac{9}{9 \times 9} = \frac{1}{9} \approx 0.1111$
- $\text{score}(l, o) = \frac{7}{7 \times 7} = \frac{1}{7} \approx \mathbf{0.1429}$!
- $\text{score}(w, i) = \frac{3}{16 \times 3} = \frac{1}{16} = 0.0625$

WordPiece chooses `(l, o)` **before** `(e, s)` or `(s, t)` because `l` and `o` *exclusively* co-occur together ($100\%$ mutual information within this corpus), whereas `e` also occurs in `lower` and `newest`!

### Part B: Vocabulary Memory & Softmax Cost Math (Llama 2 vs. GPT-4o)
Assume $d = 4096$, BF16 ($2\text{ bytes/param}$), untied embedding + LM head:
- **Llama 2 (`V = 32,000`):**
  $$\text{Memory} = 2 \times 32{,}000 \times 4096 \times 2\text{ B} = \mathbf{524.3\text{ MB}}$$
  LM head FLOPs/token $= 2 \times 32{,}000 \times 4096 = \mathbf{262.1\text{ MFLOPs}}$.
- **GPT-4o-scale vocab (`V = 200,000`):**
  $$\text{Memory} = 2 \times 200{,}000 \times 4096 \times 2\text{ B} = \mathbf{3.28\text{ GB}}$$
  LM head FLOPs/token $= 2 \times 200{,}000 \times 4096 = \mathbf{1.64\text{ GFLOPs}}$.

For a **0.5B parameter** edge model ($d=1024$), a $200\text{K}$ untied vocabulary alone consumes $2 \times 200\text{K} \times 1024 \times 2 = 819\text{ MB}$ ($\sim 400\text{M}$ params—over $80\%$ of the model!). For a 70B model ($d=8192$), $V=128\text{K}$ is only $\sim 2.1\text{B}$ params ($\sim 3\%$), easily justified by cutting non-English fertility in half!

---

## 4. Minimal Code Pattern

```python
from __future__ import annotations
from collections import Counter


class MinimalByteBPE:
    """Educational byte-level BPE trainer and greedy encoder (mirrors tiktoken core)."""

    def __init__(self):
        self.merges: dict[tuple[int, int], int] = {}
        self.vocab: dict[int, bytes] = {i: bytes([i]) for i in range(256)}

    def train(self, text: str, vocab_size: int) -> None:
        assert vocab_size >= 256
        ids = list(text.encode("utf-8"))
        for new_id in range(256, vocab_size):
            counts = Counter(zip(ids, ids[1:]))
            if not counts:
                break
            pair = max(counts, key=counts.get)
            self.merges[pair] = new_id
            self.vocab[new_id] = self.vocab[pair[0]] + self.vocab[pair[1]]
            ids = self._merge(ids, pair, new_id)

    @staticmethod
    def _merge(ids: list[int], pair: tuple[int, int], new_id: int) -> list[int]:
        out, i = [], 0
        while i < len(ids):
            if i < len(ids) - 1 and (ids[i], ids[i + 1]) == pair:
                out.append(new_id)
                i += 2
            else:
                out.append(ids[i])
                i += 1
        return out

    def encode(self, text: str) -> list[int]:
        ids = list(text.encode("utf-8"))
        while len(ids) >= 2:
            pairs = set(zip(ids, ids[1:]))
            # Apply the merge with the lowest rank (earliest learned during training)
            best = min(pairs, key=lambda p: self.merges.get(p, float("inf")))
            if best not in self.merges:
                break
            ids = self._merge(ids, best, self.merges[best])
        return ids

    def decode(self, ids: list[int]) -> str:
        raw = b"".join(self.vocab[i] for i in ids)
        return raw.decode("utf-8", errors="replace")


tok = MinimalByteBPE()
tok.train("low low low low low lower lower newest newest newest newest widest widest", 265)
encoded = tok.encode("lowest 🚀")  # zero <UNK> even on unseen emoji 🚀!
print("Encoded IDs:", encoded)
print("Decoded:", tok.decode(encoded))
```

For a full hands-on lab with regex pre-tokenization and fertility benchmarking, see [Lab 01: BPE Tokenizer](../labs/01_bpe_tokenizer.py).

---

## 5. Failure Modes, Tradeoffs & Production Reality

| Tokenizer | Boundary Marker | Merge / Prune Criterion | OOV Risk | Typical Models & Vocab |
| :--- | :--- | :--- | :--- | :--- |
| **Word-level** | Whitespace | Frequency cutoff | High (`<UNK>`) | Legacy NMT ($50\text{K}\text{–}1\text{M}$) |
| **Byte-Level BPE** | `Ġ` / leading space in token | Most frequent adjacent pair | Zero ($256$ base bytes) | GPT-2 ($50\text{K}$), GPT-4 ($100\text{K}$), Llama 3 ($128\text{K}$), GPT-4o ($200\text{K}$) |
| **WordPiece** | `##` on continuations | Likelihood gain ($\approx \text{PMI}$) | `<UNK>` for rare chars | BERT ($30.5\text{K}$), DistilBERT |
| **SentencePiece BPE** | `▁` (`U+2581`) lossless | Most frequent pair on raw stream | Zero w/ byte fallback | Llama 1/2 ($32\text{K}$), Mistral ($32\text{K}$) |
| **SentencePiece Unigram** | `▁` (`U+2581`) lossless | EM + Viterbi likelihood pruning | Zero w/ byte fallback | T5 ($32\text{K}$), mT5 ($250\text{K}$), Gemma ($256\text{K}$) |

### Production Failure Modes
1. **Prompt-chunking mismatch in RAG:** Chunking documents by `len(text) // 4` characters instead of the *exact embedding model's tokenizer* silently truncates dense JSON, code, or Hindi/Arabic text (where 1 token can be $< 1.5$ chars!).
2. **Trailing-space & special-token bugs:** Leaving trailing spaces in prompt templates (`"Answer: "`) or failing to neutralize user-supplied `<|im_end|>` / `<|endoftext|>` special tokens causes completion degradation or control-token injection.
3. **Glitch / under-trained tokens:** Tokens present in the tokenizer JSON (e.g., scraped Reddit usernames or hex chunks) that appeared almost never during final training remain uninitialized near the origin, triggering gibberish hallucinations when prompted.
4. **Cross-provider token counting:** Estimating Claude or Gemini token counts using `tiktoken` produces 15–40% billing and context-limit errors; always call the provider's native `count_tokens` API or load the model's exact tokenizer.

---

## 6. Interview Angles

### Q1 (Easy): How does Byte-Level BPE eliminate `<UNK>` tokens completely, and how do BPE, WordPiece, and SentencePiece differ in handling whitespace?
**Answer:** Byte-Level BPE converts raw UTF-8 strings into bytes first and fixes the base vocabulary at all 256 possible byte values (`0x00`–`0xFF`). Because every valid string in any human language, code file, or emoji encodes into UTF-8 bytes, any unseen character gracefully falls back to 1–4 byte tokens instead of `<UNK>`. For whitespace: GPT-style BPE keeps spaces attached to the *following* word via regex pre-tokenization (`" world"` $\to$ `Ġworld`), making `"world"` and `" world"` distinct tokens; WordPiece strips whitespace via pre-tokenization and tags non-initial subwords with `##` (`"playing"` $\to$ `["play", "##ing"]`); SentencePiece runs directly on the raw text without pre-splitting on whitespace, replacing space with `▁` (`U+2581`) so encoding and decoding are strictly lossless across unspaced scripts like Japanese or Thai.

**Cross-questions to expect:**
- *Why can decoding a single arbitrary byte token produce the replacement character `U+FFFD` (`\ufffd`)?* -> Multi-byte UTF-8 characters (like `€` or emojis) span 2–4 bytes; a single byte token in isolation is an incomplete UTF-8 sequence until concatenated with its neighbors.
- *Why does SentencePiece matter specifically for multilingual models like mT5 or Gemma?* -> Whitespace-splitting pre-tokenizers fail on Chinese, Japanese, and Thai, which do not separate words with spaces.

**Trap:** Confusing "zero `<UNK>`" with "zero semantic loss." Falling back to 4 raw UTF-8 byte tokens for a rare emoji preserves the bytes losslessly, but blows up fertility and attention cost.

### Q2 (Medium): Why do LLMs struggle to count the `"r"`s in `"strawberry"` and make errors on multi-digit arithmetic, and how do modern tokenizers mitigate this?
**Answer:** LLMs do not inspect characters inside a token—`"strawberry"` enters the transformer as atomic subword IDs like `["str", "aw", "berry"]` or `["straw", "berry"]`. The model has to rely on memorized associations between subword IDs and letter counts rather than scanning characters. Similarly, traditional BPE merges multi-digit numbers irregularly (`"1000"` = 1 token, `"9999"` = `[999, 9]` or `[99, 99]`), scrambling decimal place positions and carry boundaries. Modern tokenizers mitigate arithmetic drift by restricting regex pre-tokenization: `cl100k_base` (GPT-4) and Llama 3 (`128K`) split numbers into 1–3 digit chunks (`\p{N}{1,3}`), while tokenizers like Gemma and Qwen2/3 split digits individually (`"1234"` $\to$ `["1", "2", "3", "4"]`) so every digit occupies a consistent positional step.

**Cross-questions to expect:**
- *Why doesn't single-digit splitting solve character counting in `"strawberry"`?* -> Because single-digit regex only forces digits (`0–9`) into length-1 tokens; letters still merge into 4–10 character words (`"straw"`, `"berry"`) to preserve sequence length efficiency.
- *What happens if you feed an LLM `"s t r a w b e r r y"` spaced out, or use tool calling?* -> Spacing characters separates them into distinct single-letter tokens (allowing attention heads to count), though code execution via Python tool calling is the only 100% reliable production fix.

**Trap:** Explaining arithmetic failure as "Transformers cannot learn addition." Even a small Transformer learns multi-digit addition easily once numbers are consistently tokenized digit-by-digit (and reversed or aligned); inconsistent BPE chunking destroys the regularity of the input representation.

### Q3 (Hard): Frontier models moved from 32K vocab (Llama 2) to 128K (Llama 3) and 200K (GPT-4o). Why not push vocabulary size to 1,000,000 to make every common word a single token?
**Answer:** Increasing $V$ yields diminishing returns on sequence compression while incurring three steep costs: (1) **Memory & Softmax Bottleneck:** Embedding + untied LM head parameters scale as $2Vd$; at $V = 1\text{M}, d = 4096$ in BF16, the vocabulary matrices alone eat $16.4\text{ GB}$ and force every decode step to load $8.2\text{ GB}$ of LM-head weights just to compute logits (`h @ W_head`), crushing arithmetic intensity and decode throughput. (2) **Sparse Gradients / Under-trained Tokens:** Under Zipf's law, words ranked $200\text{K}$ to $1\text{M}$ appear so rarely even in 15T-token corpora that their embeddings receive noisy, sparse gradients and fail to generalize (unlike composing rare concepts from well-trained morphemes). (3) **Lost Morphological Sharing:** Treating `"hypoallergenic"` and `"allergenic"` as unrelated atomic IDs prevents parameter sharing across shared roots. Moving from $32\text{K} \to 128\text{K}\text{–}200\text{K}$ was specifically tuned to reduce non-English and code fertility (cutting sequence lengths $1.5\text{–}2.5\times$) without crossing into the Zipfian tail or crippling LM-head bandwidth.

**Cross-questions to expect:**
- *At what model size does a 200K vocab hurt the most, and how do small edge models cope?* -> Small models (0.5B–3B, $d=1024\text{–}2048$): a 200K untied vocab would exceed 40–60% of total parameters! Edge models either use smaller $V$ ($32\text{K}\text{–}49\text{K}$), **tie input and output embeddings** ($W_{\text{head}} = E^\top$, halving vocab memory), or use factorized embeddings (ALBERT-style projection $V \times k \to k \times d$).
- *How did Llama 3 expand its vocabulary from 32K to 128K without breaking English compression?* -> They trained byte-level BPE with multilingual coverage and merged high-frequency tokens across scripts into a $128\text{K}$ vocab, dropping non-English fertility significantly while keeping English near $\sim 0.75$ words/token.

**Trap:** Evaluating vocab size purely by embedding RAM without mentioning the **per-token decode softmax matmul** (`d x V`) or **Zipfian tail under-training**. Even with abundant GPU RAM, a 1M-vocab LM head slows every autoregressive decode step.

---

## 7. Takeaways & Connections

- **Key Takeaways:**
  - Byte-Level BPE (`tiktoken`) and SentencePiece (`▁` + byte fallback) guarantee zero `<UNK>` tokens on arbitrary UTF-8 inputs.
  - BPE merges by raw pair frequency; WordPiece merges by likelihood/PMI score; SentencePiece Unigram prunes top-down via EM + Viterbi.
  - Vocab size balances **fertility** (cost, latency, context efficiency, multilingual parity) against **embedding/LM-head bandwidth** and **rare-token undertraining**.
- **Next & Related Topics:**
  - Build a BPE tokenizer from scratch: [Lab 01: BPE Tokenizer](../labs/01_bpe_tokenizer.py)
  - How token ID embeddings enter attention: [Self-Attention & Multi-Head Attention](./03-self-attention-and-multi-head-attention.md)
  - Constraining token outputs to valid JSON schemas: [Structured Outputs & Constrained Decoding](../02-python-and-api-foundations/04-structured-outputs-and-constrained-decoding.md)
  - Why chunking must use the model's exact tokenizer: [Ingestion, Parsing & Chunking](../05-rag-systems/02-ingestion-parsing-and-chunking.md)
  - How token counts drive production LLM API spend: [Cost Modeling, Model Routing & Cascades](../13-ai-architecture-and-llmops/03-cost-modeling-model-routing-and-cascades.md)
