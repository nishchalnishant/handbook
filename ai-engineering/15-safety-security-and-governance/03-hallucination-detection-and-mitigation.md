---
module: "15 — Safety, Security & Governance"
topic: "Hallucination Detection & Mitigation"
subtopic: "Taxonomy, Root Causes, Semantic Entropy, FActScore & Abstention"
prerequisites: ["../10-pretraining-alignment-and-reasoning/04-preference-tuning-rlhf-dpo-and-variants.md", "../05-rag-systems/07-citations-grounding-and-acl-security.md"]
difficulty: intermediate
tags: ["hallucination", "faithfulness", "factuality", "nli", "selfcheckgpt", "factscore", "semantic-entropy", "abstention"]
status: unread
---
# Hallucination Detection & Mitigation

```mermaid
flowchart TD
    Q["User Query"] --> RET["Retrieve Grounding Evidence"]
    RET --> SUFF{"Evidence Sufficient?"}
    SUFF -->|"No"| ABS["Abstain / Ask Clarifying Question"]
    SUFF -->|"Yes"| GEN["Generate Draft + Inline Citations"]
    GEN --> DEC["Decompose into Atomic Claims"]
    DEC --> VER{"Verify Claims (NLI / Judge / Citation Span)"}
    VER -->|"All Supported"| OUT["Return Verified Answer"]
    VER -->|"Partially Supported"| FIX["Drop Unsupported Claims / Regenerate"]
    VER -->|"Unsupported / Contradicted"| ABS
    OUT & ABS --> MET["Log Hallucination Rate + Abstention Rate"]
```

## 1. The Problem & Intuition

Language models are trained to minimize next-token prediction loss—to emit text that is statistically plausible given a prefix—not to consult a built-in truth oracle. Inside the cross-entropy objective, a recalled fact and a fluent confabulation are indistinguishable if both match surface linguistic patterns. Hallucination is therefore not an accidental bug; it is the baseline behavior of a generative density estimator operating without external verification.

Engineering against hallucinations starts with a **2×2 taxonomy** that interviewers test relentlessly:

| Dimension | Definition | Example |
|---|---|---|
| **Intrinsic Hallucination** | Output **contradicts** the provided source context | Source says "30-day refund window"; answer states "60-day refund window" |
| **Extrinsic Hallucination** | Output **adds unverified information** absent from the source context | Summarizer invents a penalty fee or citation not present in the PDF |
| **Faithfulness (Groundedness)** | Consistency *with the provided context*, regardless of world truth | Context wrongly says "Einstein was born in France"; model faithfully summarizes "born in France" |
| **Factuality** | Consistency *with real-world ground truth*, regardless of context | Without context (or overriding wrong context), model states "Einstein was born in Ulm" |

Note that **faithful $\neq$ factual**. An NLI verifier checking a RAG answer against retrieved chunks measures *faithfulness*; if your RAG index contains stale or poisoned documents, a 100% faithful answer is still factually wrong.

## 2. First-Principles Mechanics & Math

### Root Causes
1. **Exposure Bias (Teacher Forcing vs. Autoregression):** During pretraining and SFT, the model always conditions on the ground-truth prefix $w^*_{<t}$, optimizing $\mathcal{L}_{\text{CE}} = -\sum_t \log P_\theta(w^*_t \mid w^*_{<t})$. At inference, it conditions on its *own* sampled tokens $\hat{w}_{<t}$:
   $$\text{Training: } P_\theta(w_t \mid w^*_1, \dots, w^*_{t-1}) \quad \neq \quad \text{Inference: } P_\theta(w_t \mid \hat{w}_1, \dots, \hat{w}_{t-1})$$
   A single early token error shifts the prefix distribution out-of-distribution, causing compounding drift where the model invents details to stay consistent with its own mistake.
2. **Long-Tail Facts & Calibration Lower Bounds:** For rare facts seen only $k=1$ time in pretraining (monopoly/singleton facts), empirical frequency cannot reliably separate truth from noise—forcing smooth interpolation across similar entities (Kalai & Vempala, 2024).
3. **RLHF Sycophancy & Overconfidence:** Human preference raters disproportionately reward confident, thorough, agreeable answers over hesitant "I don't know" responses. Optimizing a reward model $r_\phi(x, y)$ shifts probability mass away from calibrated uncertainty toward assertive confabulation and sycophantic reversal under user pushback.
4. **Calibration Error (ECE):** Over $M$ confidence bins $B_m$, Expected Calibration Error measures the gap between stated confidence and empirical accuracy:
   $$\text{ECE} = \sum_{m=1}^M \frac{|B_m|}{n} \left|\text{acc}(B_m) - \text{conf}(B_m)\right|$$

### Detection Methods
- **Self-Consistency & SelfCheckGPT:** Generate a greedy primary answer ($T=0$) and $N$ stochastic samples ($T>0$). For each sentence $s_i$ in the primary answer, score its average support/similarity across the $N$ samples:
  $$\text{HallucinationScore}(s_i) = 1 - \frac{1}{N}\sum_{n=1}^N \text{support}(s_i, R^{(n)})$$
  *Limitation:* Catches **random uncertainty**, but fails completely on **systematic hallucinations** (common misconceptions where all $N$ samples confidently repeat the same falsehood).
- **Semantic Entropy (Farquhar et al., Nature 2024):** Raw token-level predictive entropy penalizes harmless paraphrasing ("Paris is the capital" vs. "The capital city is Paris"). Semantic Entropy solves this by (1) sampling $N$ responses, (2) clustering them into semantic equivalence classes $c \in \mathcal{C}$ using bidirectional NLI entailment ($y_a \Rightarrow y_b \land y_b \Rightarrow y_a$), summing sequence probabilities per cluster $P(c \mid x) = \sum_{y \in c} P(y \mid x)$, and (3) computing Shannon entropy over *meanings*:
  $$H_{\text{sem}}(x) = -\sum_{c \in \mathcal{C}} P(c \mid x) \log P(c \mid x)$$
- **NLI Faithfulness Checking:** DeBERTa-NLI / MiniCheck / Vectara HHEM classifies `(premise = retrieved_chunk, hypothesis = generated_claim)` into `{entailment, neutral, contradiction}`.
- **FActScore (Min et al., 2023):** Decomposes long-form output into atomic facts $A = \{a_1, \dots, a_m\}$, retrieves evidence per atom, and computes precision:
  $$\text{FActScore} = \frac{1}{|A|} \sum_{a \in A} \mathbb{I}[\text{supported}(a, \mathcal{K})]$$

## 3. Worked Numerical Example

**Part A — Token Entropy vs. Semantic Entropy:**
Suppose an LLM is asked *"What is the capital of Australia?"* and we draw $N=5$ samples (with uniform sample probability $p_i = 0.2$ for illustration):
1. *"Canberra."* (meaning $c_1$: Canberra)
2. *"The capital is Canberra."* (meaning $c_1$: Canberra)
3. *"It is Canberra, located in the ACT."* (meaning $c_1$: Canberra)
4. *"Sydney."* (meaning $c_2$: Sydney)
5. *"Melbourne."* (meaning $c_3$: Melbourne)

- **Naive lexical/sequence clustering** treats all 5 strings as distinct:
  $$H_{\text{lex}} = -5 \times (0.2 \ln 0.2) = \ln 5 \approx 1.609\text{ nats}$$
- **Semantic clustering** merges $\{1, 2, 3\} \to c_1$ ($P(c_1) = 0.6$), $c_2$ ($P(c_2) = 0.2$), $c_3$ ($P(c_3) = 0.2$):
  $$H_{\text{sem}} = -\left(0.6 \ln 0.6 + 0.2 \ln 0.2 + 0.2 \ln 0.2\right) = 0.3065 + 0.3219 + 0.3219 = 0.950\text{ nats}$$
If all 5 samples were lexical paraphrases of Canberra ($P(c_1) = 1.0$), $H_{\text{lex}} = 1.609$ (false alarm!) while $H_{\text{sem}} = 0.0\text{ nats}$ (correctly identifies zero semantic uncertainty).

**Part B — Why Hallucination Rate Must Be Paired with Abstention Rate:**
Consider an eval set of $100$ medical RAG queries ($80$ answerable from docs, $20$ unanswerable):
- **Baseline prompt:** Answers all $100$; gets $72$ right and hallucinates on $28$ ($8$ wrong + $20$ fabricated on unanswerable queries) $\implies$ **Hallucination Rate = 28%**, **Abstention Rate = 0%**, **Coverage = 72%**.
- **Aggressive NLI gate ($\tau = 0.95$):** Abstains on $40$ queries (including $20$ answerable ones), answers $60$ with $58$ grounded and $2$ errors $\implies$ **Hallucination Rate = 2%**, **Abstention Rate = 40%**, **Coverage = 58%**.
Reporting "we cut hallucinations from 28% to 2%" hides a 14-point drop in useful task completion unless **Abstention Rate** is reported alongside it.

## 4. Minimal Code Pattern

```python
from __future__ import annotations

from dataclasses import dataclass
from typing import Literal

@dataclass
class ClaimVerdict:
    claim: str
    label: Literal["entailment", "neutral", "contradiction"]
    score: float

def verify_and_decide(
    answer: str,
    contexts: list[str],
    decompose_fn,
    nli_fn,
    min_faithfulness: float = 0.9,
) -> dict:
    """Atomic-claim NLI verification with risk-tiered abstention policy."""
    claims = decompose_fn(answer)  # Split draft into atomic factual propositions
    if not claims:
        return {"status": "abstain", "answer": "Insufficient verifiable information.", "faithfulness": 0.0}

    premise = "\n".join(contexts)
    verdicts: list[ClaimVerdict] = []
    for c in claims:
        # Check claim against retrieved evidence (never against parametric memory)
        label, score = nli_fn(premise=premise, hypothesis=c)
        verdicts.append(ClaimVerdict(claim=c, label=label, score=score))

    if any(v.label == "contradiction" for v in verdicts):
        return {"status": "abstain", "answer": "Draft contradicted retrieved sources.", "faithfulness": 0.0}

    supported = [v for v in verdicts if v.label == "entailment" and v.score >= 0.7]
    faithfulness = len(supported) / len(verdicts)

    if faithfulness < min_faithfulness:
        return {
            "status": "abstain",
            "answer": "I cannot verify all details from the provided documents.",
            "faithfulness": faithfulness,
        }
    return {"status": "ok", "answer": answer, "faithfulness": faithfulness, "claims": verdicts}

def compute_paired_metrics(records: list[dict]) -> dict[str, float]:
    """Always report hallucination rate and abstention rate together."""
    n = len(records)
    abstained = sum(r["status"] == "abstain" for r in records)
    hallucinated = sum(r["status"] == "ok" and r["has_unsupported_claim"] for r in records)
    return {
        "abstention_rate": abstained / n,
        "hallucination_rate": hallucinated / n,
        "grounded_answer_rate": (n - abstained - hallucinated) / n,
    }
```

## 5. Failure Modes, Tradeoffs & Production Reality

| Intervention | Compute / Latency Cost | What It Fixes | What It Leaves Broken (What Breaks First) |
|---|---|---|---|
| **Prompting ("Answer only from context, say IDK")** | Near zero | Reduces unprompted extrapolation | Ignored under confident parametric priors or long noisy context ("lost in the middle") |
| **Constrained Decoding (JSON Schema / Regex FSM)** | Low ($\sim 1\text{–}5\%$ overhead) | **Format hallucinations** (bad keys, invalid enums, malformed JSON) | **Factual hallucinations**—model happily emits schema-valid JSON full of invented values |
| **RAG (Hybrid Search + Cross-Encoder Rerank)** | Medium infra + prefill tokens | Parametric knowledge gaps & stale cutoffs | Retrieval misses (model falls back to weights); poisoned or conflicting retrieved chunks |
| **Nullable Fields + Tool Offloading** | Zero extra LLM calls | Forced guesses on missing fields; arithmetic/date hallucinations | Doesn't stop narrative fabrication outside structured tool outputs |
| **NLI / MiniCheck Claim Gate** | Low ($\sim 20\text{–}80\text{ ms}$ on DeBERTa) | Extrinsic/intrinsic unfaithfulness vs. context | Domain shift on legal/medical jargon; measures *faithfulness*, not world truth |
| **SelfCheckGPT / Semantic Entropy** | High ($N\times$ generation cost, e.g., $5\times$) | Random confabulations when no reference exists | **Systematic hallucinations** (memorized myths echoed across all $N$ samples) |
| **Factuality SFT / RLHF / RLVR** | Very high (GPU + curated data) | Reduces baseline confabulation & sycophancy | Over-refusal or reward hacking (hedging everything to avoid penalty) |

## 6. Interview Angles

### Q1 (Easy): Distinguish between intrinsic vs. extrinsic hallucinations and faithful vs. factual hallucinations. Why does this distinction matter for RAG evaluation?
- **Answer:** **Intrinsic** hallucinations directly contradict the provided context (reversing a number or date in the source), whereas **extrinsic** hallucinations invent plausible claims not supported by the source (fabricated citations or URLs). **Faithfulness** measures consistency strictly with the retrieved context; **factuality** measures consistency with world truth. This matters in RAG because NLI verifiers and RAGAS faithfulness metrics only confirm *faithfulness*—if retrieval pulls an outdated wiki page, a 100% faithful model is still factually wrong. Conversely, if a model ignores an outdated chunk and answers from newer weights, it is factual but *unfaithful* to the supplied evidence.
- **Cross-questions to expect:**
  - *How does teacher forcing contribute to intrinsic/extrinsic drift?* — During training, each token conditions on ground truth; during inference, it conditions on its own previous tokens. One wrong entity early in a paragraph pushes the prefix out-of-distribution, leading the model to fabricate supporting details to stay fluent.
  - *Does greedy decoding (`temperature=0`) eliminate hallucinations?* — No; it removes sampling variance, but if the distribution mode itself is a confabulation or systematic misconception, `T=0` produces it deterministically.
- **Trap:** Claiming "we deployed an NLI faithfulness check, so our RAG system no longer states false facts." That ignores retrieval correctness and document freshness.

### Q2 (Medium): How do Self-Consistency, SelfCheckGPT, and Semantic Entropy detect hallucinations without ground truth, and where do they fail?
- **Answer:** All three exploit stochastic variance across $N$ independent samples at $T>0$: if the model genuinely knows a fact, samples agree; if it is confabulating, samples diverge. **Self-Consistency** extracts a short-form final answer and checks majority vote. **SelfCheckGPT** extends this to long-form prose by checking whether each sentence in a $T=0$ primary response is entailed/consistent across $N$ stochastic variants. **Semantic Entropy** fixes a major flaw in raw token entropy: paraphrases inflate token entropy even when meaning is identical, so Semantic Entropy clusters samples by bidirectional NLI equivalence first and computes Shannon entropy over meaning clusters. All three fail on **systematic hallucinations** (misconceptions memorized strongly in pretraining), where all $N$ samples agree on the same wrong claim, and all add $N\times$ generation latency/cost.
- **Cross-questions to expect:**
  - *How would you make Semantic Entropy cheap enough for production?* — Run it asynchronously on sampled production traffic for offline monitoring, or trigger $N$-sampling selectively only when token log-probs or an input complexity router flags high uncertainty.
  - *Why does RLHF often worsen calibration?* — Human raters prefer confident, fluent prose over cautious hedging, teaching the policy to sound certain even on low-knowledge tail queries (sycophancy and elevated ECE).
- **Trap:** Using SelfCheckGPT as a synchronous inline guardrail on latency-sensitive chat—running $5\times$–$10\times$ generations multiplies TTFT/cost unless offloaded or gated.

### Q3 (Hard): You lead a clinical/legal RAG system and a colleague proposes driving hallucinations to 0% by setting an NLI faithfulness threshold of 0.99 and blocking everything else. Critique this and propose the right production design.
- **Answer:** Driving hallucination rate to 0% in isolation is trivial—just refuse 100% of queries—and completely destroys product utility. You must track and optimize the **paired frontier of Hallucination Rate vs. Abstention Rate** (plus Grounded Answer Rate), segmented by query risk tier. For a high-stakes clinical/legal RAG system, I would: (1) Improve the retrieval ceiling first (hybrid BM25 + dense + cross-encoder reranking) so abstentions reflect true missing knowledge rather than retrieval failures. (2) Use nullable structured fields and explicit `"I cannot verify"` instructions so the model doesn't feel forced to guess. (3) Run fast atomic-claim NLI verification (e.g., MiniCheck / DeBERTa-NLI) in parallel or post-generation: drop or flag neutral/unverified claims instead of throwing away the whole answer when partial verification succeeds, and abstain/escalate only on contradictions or critical low faithfulness. (4) Surface clickable inline span citations so humans can verify in one click, and evaluate weekly on both answerable and intentionally unanswerable test slices.
- **Cross-questions to expect:**
  - *Does constrained JSON decoding reduce factual hallucinations here?* — No; it only eliminates schema/format hallucinations. Always pair schemas with nullable fields (`str | None`) so the model can legally emit `null` instead of fabricating.
  - *How do you handle conflicting retrieved passages?* — Surface both versions with timestamps/source authority rather than letting the LLM silently pick one, or prioritize by document metadata recency/authority at rerank time.
- **Trap:** Reporting hallucination rate as a standalone KPI without abstention rate and unanswerable-query precision/recall.

## 7. Takeaways & Connections

- **Fluency $\neq$ truth:** Next-token prediction optimizes plausibility; exposure bias, long-tail sparsity, and RLHF sycophancy make confident confabulation the default.
- **Separate faithfulness from factuality:** NLI and FActScore check grounding against sources; retrieval quality and source accuracy still determine world truth.
- **Semantic Entropy > raw token entropy:** Clustering paraphrases via bidirectional NLI prevents penalizing harmless rewordings, though variance methods still miss systematic myths.
- **Always pair Hallucination Rate with Abstention Rate:** Zero hallucinations via 90% abstention is a broken product; tune thresholds by risk tier and use nullable fields + clickable citations.
- **Next & Related:**
  - [Citations, Grounding & ACL Security](../05-rag-systems/07-citations-grounding-and-acl-security.md) — Span-level grounding and retrieval access control
  - [Evaluating & Debugging RAG](../05-rag-systems/08-evaluating-and-debugging-rag.md) — Faithfulness vs. context recall diagnostics
  - [Structured Outputs & Constrained Decoding](../02-python-and-api-foundations/04-structured-outputs-and-constrained-decoding.md) — FSM masking and nullable schema design
  - [Preference Tuning (RLHF, DPO & Variants)](../10-pretraining-alignment-and-reasoning/04-preference-tuning-rlhf-dpo-and-variants.md) — Reward hacking and sycophancy mechanics
