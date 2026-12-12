---
module: "10 — Pretraining, Alignment & Reasoning"
topic: "Pretraining Pipeline & Data Engineering"
subtopic: "Web Curation, Quality Classifiers, Deduplication & Next-Token Objective"
prerequisites:
  - "08-transformer-and-nlp-foundations/02-tokenization-deep-dive.md"
  - "08-transformer-and-nlp-foundations/04-transformer-block-internals.md"
difficulty: intermediate
tags:
  - pretraining
  - data-curation
  - deduplication
  - minhash-lsh
  - decontamination
  - fineweb-edu
  - mid-training
status: unread
---

# Pretraining Pipeline & Data Engineering

```mermaid
flowchart TD
    RAW["Raw Sources<br/>(Common Crawl WARC, Code, Books, Papers)"] --> EXT["HTML & Text Extraction<br/>(Trafilatura / Resiliparse)"]
    EXT --> URL["URL Blocklist & Language ID<br/>(fastText LID)"]
    URL --> HEUR["Heuristic Filters<br/>(length, symbol ratio, repetition)"]
    HEUR --> QUAL["Model-Based Quality Classifier<br/>(FineWeb-Edu / DCLM fastText)"]
    QUAL --> DEDUP["Deduplication<br/>(Exact SHA-256 + Fuzzy MinHash LSH)"]
    DEDUP --> SCRUB["PII / Toxicity Scrubbing &<br/>Benchmark Decontamination"]
    SCRUB --> MIX["Domain Mixing &<br/>Curriculum Annealing"]
    MIX --> PACK["Tokenization & Sequence Packing<br/>(EOS-reset causal masks)"]
    PACK --> PT["Causal Next-Token Pretraining<br/>(Trillions of tokens)"]
    PT --> MID["Mid-Training<br/>(Long-context + reasoning/math boost)"]
```

## 1. The Problem & Intuition

You want a single neural network that simultaneously understands syntax, factual world knowledge, Python debugging, multi-step logic, and dozens of languages. Yet "world knowledge" and "reasoning" are not differentiable loss functions. You need a scalable self-supervised objective that runs over petabytes of unlabelled text, paired with a data refinery capable of turning noisy internet scrapes into clean training signal.

**Why raw internet text fails without curation:** Common Crawl contains overwhelming quantities of SEO spam, navigation boilerplate (`Home | About | Privacy Policy`), machine-translated gibberish, duplicated scraper mirrors, and corrupted encoding. Every gradient step spent fitting low-entropy spam or near-identical boilerplate wastes expensive GPU FLOPs and actively consumes finite model capacity. Worse, if evaluation benchmarks like MMLU or HumanEval leak into the crawl, your validation metrics measure memorization rather than generalization.

**The core insight:** Next-token prediction is a remarkably simple objective, so **the intelligence of the pretrained base model is bounded by the signal-to-noise ratio of the tokens fed into it**. Modern frontier labs routinely discard **80–90%** of raw web tokens through staged heuristic, classifier, and deduplication pipelines—then carefully re-weight domains and anneal onto ultra-clean STEM, code, and synthetic textbook data near the end of training.

---

## 2. First-Principles Mechanics & Math

### 2.1 The Causal Next-Token Objective & Document Packing

Given a tokenized sequence $x = (x_1, x_2, \ldots, x_T)$ drawn from vocabulary $\mathcal{V}$ of size $V$, an autoregressive decoder transformer predicts the conditional distribution over the next token at every position simultaneously in a single forward pass:

$$\mathcal{L}_{\text{LM}}(\theta) = -\frac{1}{T} \sum_{t=1}^{T} \log P_\theta(x_t \mid x_1, \ldots, x_{t-1})$$

where for input batch $X \in \mathbb{Z}^{B \times T}$, the model outputs logits $Z \in \mathbb{R}^{B \times T \times V}$, shifted logits $Z_{:, :-1, :}$ predict target tokens $X_{:, 1:}$, and perplexity measures uncertainty across the sequence:

$$\text{PPL}(x) = \exp\!\big(\mathcal{L}_{\text{LM}}(\theta)\big)$$

**Document packing without cross-contamination:** Real documents vary widely in length ($10^2$ to $10^5$ tokens). Padding short documents to $T = 8192$ wastes compute on pad tokens. Instead, pretraining pipelines **pack** multiple documents end-to-end into fixed-length $T$-token sequences separated by `<|eos|>` (or `<|endoftext|>`) tokens. Crucially, to prevent tokens in Document B from attending to unrelated tokens in Document A, modern FlashAttention varlen / FlexAttention kernels enforce **block-diagonal causal masks** and reset rotary position IDs (`position_ids`) at each `<|eos|>` boundary.

### 2.2 Staged Curation Pipeline

1. **HTML & Boilerplate Extraction:** Raw WARC files contain markup, cookie banners, and sidebars. Extractors like **Trafilatura** or **Resiliparse** strip DOM boilerplate while preserving headings, paragraphs, tables, and code indentation.
2. **URL/Domain Filtering & Language ID:** Drop malware, adult, and known content-farm domains; score language probabilities using lightweight **fastText** classifiers ($\sim 1\text{ MB}$ linear/n-gram classifier running at $>100\text{ MB/s}$ per CPU core).
3. **Heuristic Filters (C4 / Gopher / FineWeb rules):** Fast $O(L)$ rules catching pathological text before expensive neural classifiers run:
   - Document length bounds (e.g., drop $<50$ or $>100\text{k}$ words).
   - Mean word length ($3\text{--}10$ chars), symbol-to-word ratio ($<0.1$), bullet/ellipsis line fractions.
   - Line/n-gram repetition ratio (e.g., top $n$-gram character share $>20\%$ flags degenerate scraper loops).
4. **Model-Based Quality Filtering (FineWeb-Edu / DCLM):** Heuristic filters pass fluent SEO marketing copy. To separate high-pedagogy signal from bland web fluff, pipelines use:
   - **Reference-distribution fastText:** Train binary classifier separating Wikipedia/books/curated links from random Common Crawl (e.g., DCLM-Baseline).
   - **Educational rubric distillation (FineWeb-Edu):** Use a strong LLM to score ~500k documents on a 0–5 educational value rubric, then distill those scores into a small encoder regressor (`Snowflake-arctic-embed` / BERT-sized) running over trillions of tokens at negligible cost.

### 2.3 Exact & Fuzzy Deduplication (MinHash LSH Math)

Repeated documents distort gradient variance, inflate effective learning rate on memorized strings, and cause verbatim PII/copyright regurgitation.

- **Exact deduplication:** Hash normalized documents or paragraphs with SHA-256 in $O(N)$ memory/disk sort.
- **Fuzzy deduplication via MinHash LSH:** Represent each document $A$ as its set of character/word $k$-shingles (typically $5$-grams). The Jaccard similarity is:

$$J(A, B) = \frac{|A \cap B|}{|A \cup B|}$$

MinHash applies $m$ independent hash permutations $h_1, \ldots, h_m$ and stores $\min_{w \in A} h_i(w)$, yielding an unbiased estimator $\mathbb{P}[h_i^{\min}(A) = h_i^{\min}(B)] = J(A, B)$.

To avoid $O(N^2)$ pairwise signature comparisons across billions of documents, **Locality-Sensitive Hashing (LSH)** splits the $m$-length signature into $b$ bands of $r$ rows each ($m = b \cdot r$). Two documents become candidate pairs if they match identically across **all $r$ rows in at least one band**. For true Jaccard similarity $s = J(A, B)$:

$$P(\text{match in 1 band}) = s^r \implies P(\text{candidate match}) = 1 - \left(1 - s^r\right)^b$$

This produces a sharp S-curve centered around the inflection threshold:

$$t_{\text{LSH}} \approx \left(\frac{1}{b}\right)^{1/r}$$

Choosing $(b, r)$ lets engineers precisely tune recall vs false-positive verification cost before performing exact Jaccard checks on candidate clusters.

### 2.4 PII, Toxicity & Benchmark Decontamination

- **PII & Toxicity:** Regex + lightweight NER passes strip emails, SSNs, IP addresses, API keys, and phone numbers; blocklists/classifiers filter hate speech and CSAM before tokenization.
- **Benchmark Decontamination:** Match training documents against held-out benchmarks (MMLU, GSM8K, MATH, HumanEval, MBPP) using exact $n$-gram overlap (typically 8- to 13-gram matching with whitespace/punctuation normalization) plus embedding similarity for paraphrased rewrites. Contaminated documents are dropped or quarantined so downstream evals measure true generalization.

### 2.5 Domain Mixing, Annealing & Mid-Training

Pretraining data is never a uniform web sample; domains are sampled according to empirically tuned mixture weights $\pi_k$:

| Domain Source | Primary Capability Contributed | Typical Pretrain Weight |
| :--- | :--- | :--- |
| Filtered Web (FineWeb-Edu / DCLM) | Broad world knowledge, fluency, prose | 45–60% |
| Source Code (GitHub / permissively licensed) | Syntax, formal logic, algorithmic planning | 12–20% |
| Books & Long-Form Prose | Long-range discourse coherence, narrative memory | 10–15% |
| Scientific Papers & ArXiv | STEM terminology, LaTeX, technical reasoning | 5–10% |
| Curated Encyclopedia (Wikipedia) | Dense factual grounding, entity linking | 3–8% |
| Math & Verified Synthetic Textbooks | Symbolic manipulation, structured proofs | 2–8% |

**Annealing (Cooldown Phase):** During the final 5–10% of pretraining steps (often paired with linear/cosine LR decay to near zero, as in WSD schedules), teams shift the data mix sharply toward the highest-quality subsets: math, code, academic papers, synthetic textbooks, and curated SFT-adjacent prose. Annealing reliably yields 2–5 point jumps on reasoning benchmarks without increasing total parameter count.

**Mid-Training:** An intermediate phase between base pretraining and SFT where the model is trained for ~50B–500B tokens on long-context documents ($8\text{k} \to 128\text{k}$ via RoPE $\theta_{\text{base}}$ extension, e.g., $10{,}000 \to 500{,}000$), repository-level code, and reasoning traces while preserving base diversity.

---

## 3. Worked Numerical Example

### Part A: Attrition Funnel from 30T Raw Tokens

Suppose a team starts with **30.0T** raw Common Crawl tokens (comparable to the scale behind Llama 3's 15T final training mix):

1. **HTML Extraction + URL/Language Filter (55% retained):**
   $$30.0\text{T} \times 0.55 = 16.5\text{T tokens}$$
2. **Heuristic + Repetition Filters (65% retained):**
   $$16.5\text{T} \times 0.65 = 10.725\text{T tokens}$$
3. **Exact SHA-256 + MinHash LSH Fuzzy Dedup (58% retained):**
   $$10.725\text{T} \times 0.58 = 6.22\text{T unique web tokens}$$
4. **FineWeb-Edu / Quality Classifier Filter (50% retained for highest-tier English):**
   $$6.22\text{T} \times 0.50 = 3.11\text{T tokens}$$

To reach a **15T-token** training run, engineers combine ~3.1T ultra-clean web tokens (upweighted $2\text{--}3\times$ across epochs for top tiers), multilingual web, code repositories, books, scientific papers, and synthetic textbook/math corpora—ensuring no low-quality spam occupies the budget.

### Part B: MinHash LSH Banding Probability

Configure MinHash with $m = 128$ permutations split into $b = 16$ bands of $r = 8$ rows ($16 \times 8 = 128$).

- **Inflection threshold:**
  $$t_{\text{LSH}} \approx \left(\frac{1}{16}\right)^{1/8} = (2^{-4})^{1/8} = 2^{-0.5} \approx 0.707$$
- **True near-duplicate pair ($s = 0.85$):**
  $$P(\text{candidate}) = 1 - (1 - 0.85^8)^{16} = 1 - (1 - 0.2725)^{16} = 1 - (0.7275)^{16} \approx 1 - 0.0061 = 99.39\%$$
- **Unrelated pair ($s = 0.30$):**
  $$P(\text{candidate}) = 1 - (1 - 0.30^8)^{16} = 1 - (1 - 6.56 \times 10^{-5})^{16} \approx 16 \times 6.56 \times 10^{-5} = 0.105\%$$

Nearly $99.4\%$ of true duplicates collide in at least one LSH bucket while $99.9\%$ of unrelated pairs are skipped in $O(1)$ hash lookups.

---

## 4. Minimal Code Pattern

```python
from __future__ import annotations

import hashlib
import re
from collections import Counter
import torch
import torch.nn.functional as F
from datasketch import MinHash, MinHashLSH


def heuristic_pass(text: str, min_words: int = 80, max_rep_ratio: float = 0.20) -> bool:
    """Fast O(L) quality screen before neural classification."""
    words = text.split()
    if len(words) < min_words:
        return False
    # Flag degenerate scraper loops via top-trigram share
    if len(words) >= 6:
        trigrams = [tuple(words[i : i + 3]) for i in range(len(words) - 2)]
        most_common_count = Counter(trigrams).most_common(1)[0][1]
        if (most_common_count * 3) / len(words) > max_rep_ratio:
            return False
    alpha_chars = sum(c.isalpha() for c in text)
    return (alpha_chars / max(len(text), 1)) > 0.60


def build_ngrams(text: str, n: int = 13) -> set[str]:
    norm = re.sub(r"\s+", " ", re.sub(r"[^\w\s]", "", text.lower())).strip()
    tokens = norm.split()
    return {" ".join(tokens[i : i + n]) for i in range(max(0, len(tokens) - n + 1))}


def curate_corpus(docs: list[str], eval_texts: list[str], lsh_thresh: float = 0.8) -> list[str]:
    """Heuristic filter -> eval decontamination -> exact SHA-256 -> MinHash LSH."""
    eval_ngrams: set[str] = set()
    for ev in eval_texts:
        eval_ngrams |= build_ngrams(ev, n=13)

    seen_sha: set[str] = set()
    lsh = MinHashLSH(threshold=lsh_thresh, num_perm=128)
    kept: list[str] = []

    for idx, doc in enumerate(docs):
        if not heuristic_pass(doc):
            continue
        if build_ngrams(doc, n=13) & eval_ngrams:
            continue  # Contaminated with held-out benchmark
        digest = hashlib.sha256(doc.strip().encode("utf-8")).hexdigest()
        if digest in seen_sha:
            continue
        seen_sha.add(digest)

        mh = MinHash(num_perm=128)
        for shingle in build_ngrams(doc, n=5):
            mh.update(shingle.encode("utf-8"))
        if lsh.query(mh):
            continue
        lsh.insert(str(idx), mh)
        kept.append(doc)
    return kept


def packed_lm_loss(logits: torch.Tensor, input_ids: torch.Tensor, eos_id: int) -> torch.Tensor:
    """Next-token cross-entropy on packed docs; ignores predictions across <eos>."""
    # logits: [B, T, V], input_ids: [B, T]
    shift_logits = logits[:, :-1, :].contiguous()
    shift_labels = input_ids[:, 1:].contiguous()
    # Do not predict the first token of a new packed document from previous <eos>
    cross_doc_boundary = input_ids[:, :-1] == eos_id
    shift_labels = shift_labels.masked_fill(cross_doc_boundary, -100)
    return F.cross_entropy(
        shift_logits.view(-1, shift_logits.size(-1)),
        shift_labels.view(-1),
        ignore_index=-100,
    )
```

---

## 5. Failure Modes, Tradeoffs & Production Reality

| Failure Mode / Tradeoff | Root Cause | What Breaks First in Production | Concrete Mitigation |
| :--- | :--- | :--- | :--- |
| **Over-aggressive deduplication** | Dropping every fuzzy cluster at $t=0.7$ across Wikipedia/textbooks | Factual recall on rare entities degrades (single-exposure facts aren't memorized robustly) | Apply aggressive fuzzy dedup to noisy web scrapes, but allow controlled multi-epoch upsampling ($2\text{--}4\times$) for encyclopedic/STEM sources |
| **Cross-document packing leakage** | Concatenating documents without resetting attention masks & `position_ids` | Model hallucinates topic transitions mid-generation and learns spurious cross-doc correlations | Pass cumulative sequence lengths (`cu_seqlens`) to FlashAttention varlen and reset RoPE `position_ids` at `<|eos|>` |
| **HTML boilerplate contamination** | Naive regex tag stripping leaves cookie banners, nav menus, timestamps | Base model appends `"Subscribe to our newsletter"` or HTML scraps to generations | Use DOM-aware extractors (Trafilatura/Resiliparse) + line-level boilerplate dedup |
| **Benchmark contamination** | Eval questions or paraphrased solutions appear in Common Crawl | Internal MMLU/GSM8K looks stellar while real-world user performance stalls | Enforce $n$-gram + semantic decontamination prior to sharding; rotate fresh private holdout evals |
| **Classifier bias (Wikipedia-centrism)** | Training quality classifier strictly against Wikipedia positives | Model loses colloquial dialogue, diverse code idioms, and domain-specific formats | Train rubric-based educational/reasoning classifiers (FineWeb-Edu style) plus explicit code/dialogue/book buckets |
| **Unscrubbed PII / Secrets** | Raw dumps retain emails, keys, personal records | Memorized secrets/PII surface under prefix prompting | Multi-pass regex + NER scrubbing + exact dedup (verbatim memorization scales super-linearly with repetition count) |

**What breaks first at petabyte scale:** Distributed MinHash LSH memory! Storing 128 uint64 hashes for 5 billion documents takes $\sim 5\text{ TB}$ of RAM if done naively on one host. Production pipelines (Datatrove, NeMo Curator) run distributed MapReduce-style band-hashing across Spark/Ray clusters, writing band keys to partitioned Parquet buckets and running connected-components graph deduplication out-of-core.

---

## 6. Interview Angles

### Q1 (Easy): Next-token prediction only predicts the next word. Why does it produce models capable of code synthesis, biology QA, and multi-step reasoning without task-specific losses?
**Answer:** Minimizing cross-entropy $-\frac{1}{T}\sum_t \log P_\theta(x_t \mid x_{<t})$ forces the model to compress all predictive structure present in human text. To minimize loss on a Python file, the network must infer variable scopes, types, and control flow; to predict the conclusion of a math proof or medical chart, it must track state and domain semantics. However, the objective is agnostic to truth vs fluent fiction—if the corpus contains confident errors or toxic prose, next-token prediction models those just as faithfully, which is why curation and subsequent alignment stages are mandatory.

**Cross-questions to expect:**
- *If next-token prediction learns all capabilities implicitly, why do we still need SFT and RLHF?* -> Pretraining teaches capability and world modeling, not assistant interaction boundaries, helpfulness, or refusal values. Given a question, a base model often continues with more questions from a quiz.
- *What happens to downstream capabilities if we double the weight of code in the pretraining mix?* -> Code and math improve both programming and structured logical/reasoning benchmarks because code has dense causal dependencies and unambiguous syntax.

**Trap:** Claiming next-token prediction optimizes for factual truth. It optimizes conditional likelihood under the training distribution—truth is only rewarded insofar as curated data is truthful.

---

### Q2 (Medium): Walk through how you would curate 30T raw Common Crawl tokens down to a high-signal 3T web corpus, and explain why MinHash LSH uses bands and rows instead of comparing signatures directly.
**Answer:** Apply a strict cost-ordered funnel so the cheapest filters remove the bulk of garbage before expensive neural scorers run: (1) DOM/boilerplate extraction (Trafilatura/Resiliparse) and URL blocklisting; (2) fastText language identification; (3) $O(L)$ heuristics (length bounds, character/trigram repetition, punctuation ratios); (4) exact SHA-256 + fuzzy MinHash LSH deduplication (at document and paragraph levels); (5) educational/quality scoring via distilled classifiers like FineWeb-Edu; (6) PII redaction and $n$-gram/semantic decontamination against eval benchmarks.

MinHash compresses sets to $m$-element signatures, reducing single-pair comparison to $O(m)$, but all-pairs across $N = 10^9$ documents is still $O(N^2 m) \sim 10^{20}$ ops. LSH divides each $m$-element signature into $b$ bands of $r$ rows and hashes each band into buckets. Only documents sharing an identical band hash become candidates, turning global dedup into $O(N \cdot b)$ linear hashing with candidate collision probability $1 - (1 - s^r)^b$ creating a sharp S-curve threshold near $(1/b)^{1/r}$.

**Cross-questions to expect:**
- *Why run heuristic filtering before neural quality filtering, and should dedup happen before or after quality filtering?* -> Heuristics run at GB/s on CPUs and kill ~35% of garbage cheaply before GPU/BERT scorers run. Running exact/global dedup early avoids scoring the same spam page 500 times; running fuzzy dedup per-crawl and globally prevents duplicate dominance in the quality tail.
- *How do you detect subtle benchmark contamination if a test question was paraphrased on a blog?* -> $n$-gram exact matching catches verbatim copies; embedding nearest-neighbor search or LLM-verified semantic overlap catches rewordings.

**Trap:** Running $O(N^2)$ cosine or Jaccard checks on raw documents, or using global-only dedup without checking that `eval_ngrams` are stripped *after* normalization (case, punctuation, whitespace).

---

### Q3 (Hard): Explain mid-training and late-stage annealing (cooldown). Why do frontier models like Llama 3 change their data mixture and RoPE base frequency during the final 5–10% of pretraining?
**Answer:** Standard pretraining prioritizes broad generalization using a relatively stable web-heavy mixture at high learning rates and shorter context lengths (e.g., 4k–8k) to maximize token throughput (since attention scales $O(T^2)$). During **late-stage annealing (cooldown)**, as the learning rate decays toward zero (e.g., in the decay phase of a Warmup-Stable-Decay schedule), gradient updates refine the local basin. Shifting the mixture sharply toward ultra-clean math, code, academic prose, and synthetic textbooks during cooldown acts like an implicit prior toward structured reasoning without sacrificing earlier world knowledge.

**Mid-training** precedes post-training and bridges base capability to long-context/agentic readiness: teams progressively extend context length (e.g., $8\text{k} \to 128\text{k}$) by increasing RoPE's base wavelength $\theta_{\text{base}}$ (e.g., $10{,}000 \to 500{,}000+$) while mixing long-document data (repos, books, multi-doc synthesis) and preserving short-context data so short-range perplexity doesn't regress.

**Cross-questions to expect:**
- *What breaks if you increase context length to 128k using ONLY 128k books during mid-training?* -> Catastrophic regression on short-context benchmarks and code/QA density; you must keep ~60–75% high-quality short-context data in the long-context stage.
- *Why pack documents with attention mask resets instead of simple `<|eos|>` concatenation?* -> Without attention mask resets, Document B attends to Document A's KV states across `<|eos|>`, leaking irrelevant context and inflating long-range attention noise.

**Trap:** Treating pretraining as a static single-pass mixture from step 0 to step $T_{\max}$. Modern frontier pretraining is staged (broad crawl -> quality upsampling -> long-context mid-training -> high-signal cooldown annealing).

---

## 7. Takeaways & Connections

- **Quality beats raw volume:** Discarding 80–90% of Common Crawl via cheap-to-expensive cascades (DOM extraction -> heuristics -> MinHash LSH -> FineWeb-Edu classifier -> decontamination) unlocks stronger performance per FLOP than training on unfiltered web tokens.
- **LSH scales fuzzy dedup to trillions of tokens:** Splitting $m = b \cdot r$ MinHash rows makes candidate search linear with threshold $(1/b)^{1/r}$.
- **Pretraining is staged:** Document packing requires `<|eos|>` attention-mask and `position_ids` resets; mid-training extends context and reasoning density; cooldown annealing sharpens reasoning right as LR decays.

**Connected Modules:**
- Next in Module 10: [Scaling Laws & Training Stability](02-scaling-laws-and-training-stability.md) and [SFT & Instruction Tuning](03-sft-and-instruction-tuning.md).
- Foundations: [Tokenization Deep Dive](../08-transformer-and-nlp-foundations/02-tokenization-deep-dive.md) and [Positional Encodings & Context Extension](../08-transformer-and-nlp-foundations/05-positional-encodings-and-context-extension.md).
- Applied fine-tuning data pipelines: [Fine-Tuning Data Engineering & Synthetic Data](../11-fine-tuning-and-adaptation/02-fine-tuning-data-engineering-and-synthetic-data.md).
