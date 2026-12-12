---
module: "05 — RAG Systems"
topic: "Evaluating & Debugging RAG"
subtopic: "Decoupled Retrieval & Generation Evaluation, RAGAS Metrics, CI Regression Gates, and Failure Debugging Playbook"
prerequisites:
  - "01-rag-architecture-and-when-to-use-it.md"
  - "07-citations-grounding-and-acl-security.md"
  - "../04-embeddings-and-vector-search/02-choosing-and-evaluating-embeddings.md"
difficulty: "intermediate"
tags:
  - "rag-evaluation"
  - "ragas"
  - "faithfulness"
  - "debugging"
  - "llm-as-judge"
  - "regression-testing"
status: "unread"
---
# Evaluating & Debugging RAG

```mermaid
flowchart TB
    LOG["Failed Prod Answer"] --> S1{"Step 1: Is Answer in Raw Index?"}
    S1 -->|"No"| F1["Ingestion / Freshness / Delete Bug -> Fix Connectors & Parser"]
    S1 -->|"Yes"| S2{"Step 2: In Top-50 Candidates (Recall@50)?"}
    S2 -->|"No"| F2["Chunking / Embedder / BM25 / Filter Bug -> Fix Chunks, Hybrid, Prefixes, Query Rewrite"]
    S2 -->|"Yes"| S3{"Step 3: In Top-5 Sent to LLM (Recall@5)?"}
    S3 -->|"No"| F3["Ranking Bug -> Add / Tune Cross-Encoder Reranker"]
    S3 -->|"Yes"| S4{"Step 4: Faithful to Context?"}
    S4 -->|"No"| F4["Generation / Context Infidelity -> Fix U-Order, Grounding Prompt, NLI Gate"]
    S4 -->|"Yes"| F5["Gold Label / Stale Doc Conflict -> Update Golden Set or Superseded Filter"]
```

## 1. The Problem & Intuition

When a RAG application produces a wrong answer, most teams say `"the LLM hallucinated"` and spend days tweaking system prompts or upgrading to a pricier generator model. That fails because RAG is a **compound pipeline** (ingestion $\to$ chunking $\to$ embedding $\to$ filtering $\to$ hybrid search $\to$ reranking $\to$ context assembly $\to$ generation $\to$ verification). End-to-end scores like `"68% accuracy"` cannot tell you which stage broke.

If retrieval fails to surface the answer, no prompt engineering on Earth can make a strictly grounded LLM answer correctly. Conversely, if retrieval Recall@5 is 98% and faithfulness is 65%, swapping embedding models changes nothing. **You must decouple retrieval evaluation from generation evaluation**, and debug failures in strict upstream-to-downstream order.

## 2. First-Principles Mechanics & Math

Treat RAG evaluation like isolating faults in an audio chain (microphone $\to$ amplifier $\to$ speaker): if no sound reaches the amplifier, replacing the speaker changes nothing. Measuring retrieval coverage first and generation faithfulness second tells you immediately whether the evidence never entered the prompt or the LLM ignored it.

### Decoupled Evaluation Metrics (RAGAS & Retrieval Triad)

Evaluate **Retrieval** (given query $q$ and retrieved context $C$) independently from **Generation** (given $q$, $C$, generated answer $A$, and reference answer $A^*$):

| Layer | Metric | Formula / Operational Definition | What It Isolates |
|---|---|---|---|
| **Retrieval** | **Recall@k (vs. Hit Rate@k)** | $\text{Recall@}k = \frac{\|\text{Rel}_q \cap \text{Top}_k\|}{\|\text{Rel}_q\|}$; $\text{Hit Rate@}k = \mathbb{I}[\|\text{Rel}_q \cap \text{Top}_k\| > 0]$ | Coverage ceiling: did *all* required docs enter top-$k$ (`Recall@k`) vs. *at least one* (`Hit Rate@k`)? |
| **Retrieval** | **MRR / nDCG@k** | $\frac{1}{\|Q\|}\sum \frac{1}{\text{rank}_q}$ / $\frac{\text{DCG@}k}{\text{IDCG@}k}$ | Ranking quality: did gold evidence sit at top ranks vs rank 45? |
| **Retrieval** | **Context Precision** | Mean $\text{Precision@}k$ over relevant ranks in $C$: $\frac{\sum_{k=1}^K \text{P@}k \cdot v_k}{\sum_{k=1}^K v_k}$ | Signal-to-noise ratio: are relevant chunks ranked above distractors? |
| **Retrieval** | **Context Recall** | $\frac{\text{reference facts in } A^* \text{ attributed to } C}{\text{total facts in reference } A^*}$ | Evidence coverage without pinning unstable `chunk_id`s across chunker changes |
| **Generation** | **Faithfulness** | $\frac{\text{atomic claims in } A \text{ entailed by } C}{\text{total atomic claims in } A}$ | Groundedness / hallucination rate relative to retrieved context |
| **Generation** | **Answer Relevancy** | Mean cosine similarity between $q$ and synthetic questions $q'_i$ reverse-generated from $A$ | Did $A$ actually answer *what was asked* instead of rambling faithfully off-topic? |
| **Generation** | **Correctness** | Fact-level F1 / calibrated judge against reference $A^*$ | End-to-end factual accuracy |
| **Behavior** | **Abstention Accuracy** | TPR/FPR of `"I don't know"` across answerable vs unanswerable splits | Over-refusal vs false-confidence hallucination |

*(Key distinction: when a multi-hop query requires 2 documents `{d1, d2}` and `top_k` retrieves only `d1`, **Hit Rate@k = 1.0** while true **Recall@k = 0.50**—only when $|\text{Rel}_q| = 1$ are they identical.)*

### Diagnostic Matrix: Localizing the Broken Layer

| Recall@5 | Faithfulness | Correctness | Diagnosis | First Action |
|---|---|---|---|---|
| **Low** | – | **Low** | **Retrieval failure** (answer never reached LLM) | Inspect raw doc $\to$ parser $\to$ chunk boundaries $\to$ hybrid BM25 $\to$ reranker |
| **High** | **Low** | **Low** | **Generation infidelity** (LLM ignored or misread context) | Cut `top_k`, U-order context, tighten grounding + citation schema, add NLI check |
| **High** | **High** | **Low** | **Stale/wrong context or wrong reference** (or off-topic faithful answer) | Check Answer Relevancy, `superseded` doc versions, or fix stale golden label |
| **High** | **High** | **High** | **Healthy pipeline** | Optimize cost, p95 latency, and tail slices (multi-hop, ACL filters) |

### Building a Trustworthy Golden Dataset & Calibrating Judges

- **Composition (200–500 items minimum for stable signal; $\pm 3\text{–}5\%$ is noise at $N=100$):**
  60% realistic single-hop from prod logs, 15% multi-hop/comparative, 10–15% **unanswerable** (must abstain!), 10% conversational follow-ups, 5% adversarial/injection/ACL edge cases.
- **Avoid the synthetic-only trap:** LLM-generated questions per chunk often copy exact terminology, inflating Recall@10 artificially. Prompt for paraphrased questions and verify against real log samples.
- **Calibrate LLM-as-a-Judge:** Use binary claim-level verdicts (`SUPPORTED` / `UNSUPPORTED` / `CONTRADICTED`) at `temperature=0`, never vague 1–10 scales. Validate judge agreement (Cohen's $\kappa \ge 0.7\text{–}0.8$) against 100–200 human labels before trusting CI gates.

### Step-by-Step Production Debugging Playbook

Whenever a bad answer is reported, inspect logged traces in **strict causal order**—never touch the LLM prompt until Steps 1–3 pass:
1. **Step 1 — Corpus & Freshness Audit:** Is the ground-truth fact actually present in the normalized doc store? Was the PDF table parsed cleanly, or did OCR scramble it? Is an older version still indexed?
2. **Step 2 — Candidate Recall Audit (`Recall@50`):** Did the right chunk appear in top-50 dense/BM25 results? If **no**: inspect chunk boundaries (did the answer span a cut?), check silent 512-token truncation, verify query/doc prefixes, check ACL/metadata filter selectivity, and verify BM25 exact-term matching.
3. **Step 3 — Reranking & Budget Audit (`Recall@5`):** Was the gold chunk at rank 28 in fused candidates, then dropped before entering the prompt? If **yes**: add/tune a cross-encoder reranker or raise candidate pool size from 20 to 60–100.
4. **Step 4 — Context Assembly & Generation Audit:** Did the gold chunk enter the prompt? If **yes**, was it buried in the middle of 15 distractors? Reorder top chunks to front/back, reduce `top_k`, enforce atomic citations, and lower temperature ($0.0\text{–}0.2$).

## 3. Worked Numerical Example

Suppose your RAG system ships v2 and end-to-end Correctness drops from **0.78 $\to$ 0.71** across 200 golden queries. You inspect the decoupled stage metrics:

- **v1 Baseline:** `Candidate Recall@50 = 0.92`, `Post-Rerank Recall@5 = 0.85`, `Context Precision = 0.72`, `Faithfulness = 0.93`, `Answer Relevancy = 0.90`, `Correctness = 0.78`.
- **v2 Release (switched chunk size 400 $\to$ 1200 tokens + swapped embedder):** `Candidate Recall@50 = 0.79`, `Post-Rerank Recall@5 = 0.74`, `Context Precision = 0.54`, `Faithfulness = 0.92`, `Answer Relevancy = 0.89`, `Correctness = 0.71`.

**Diagnosis from numbers:**
1. **Faithfulness stayed at 0.92** ($\Delta = -0.01$): The LLM generator is **not** hallucinating—it faithfully summarizes whatever context it gets! Prompt tweaking would waste time.
2. **Candidate Recall@50 dropped 13 points (`0.92 -> 0.79`) and Context Precision dropped 18 points (`0.72 -> 0.54`)**: Larger 1200-token chunks diluted embeddings across multiple subtopics *and* exceeded the 512-token `max_tokens` limit of the new embedder, silently truncating the bottom 58% of every chunk!
3. **Concrete Fix:** Revert to 400-token chunks (or parent-child 250/1000) strictly $\le \text{max\_tokens}$, verify prefixes, and re-run `Recall@50` before touching generation.

**Confidence Interval Sanity Check ($N = 200$):** Standard error at $p = 0.78$:
$$\text{SE} = \sqrt{\frac{0.78 \times 0.22}{200}} \approx 0.029 \implies 95\%\text{ CI} \approx \pm 1.96(0.029) = \pm \mathbf{5.7\%}$$
A 7-point drop ($0.78 \to 0.71$, and 13-point retrieval drop) is statistically real, whereas a $\pm 1.5\%$ swing on 200 items is pure sampling noise—never ship or block releases on un-replicated 1-point deltas.

## 4. Minimal Code Pattern

```python
from __future__ import annotations

def evaluate_rag_pipeline(golden_set: list[dict], retrieve_fn, rerank_fn, generate_fn, judge_fn) -> dict:
    """Decoupled stage-by-stage RAG evaluation: Recall@k vs Hit Rate@k, Faithfulness, Abstention."""
    rec_50, rec_5, hit_5, faith_scores, abstain_hits, abstain_total = [], [], [], [], 0, 0

    for item in golden_set:
        cands = retrieve_fn(item["question"], k=50)
        top5 = rerank_fn(item["question"], cands, top_k=5)
        gold_docs = set(item["relevant_doc_ids"])

        if item["answerable"] and gold_docs:
            cand_ids = {c["doc_id"] for c in cands[:50]}
            top5_ids = {c["doc_id"] for c in top5[:5]}
            # True Recall@k measures fraction of ALL required gold docs retrieved (critical for multi-hop)
            rec_50.append(len(cand_ids & gold_docs) / len(gold_docs))
            rec_5.append(len(top5_ids & gold_docs) / len(gold_docs))
            # Hit Rate@k only checks whether at least ONE gold doc appeared
            hit_5.append(int(bool(top5_ids & gold_docs)))

        ans = generate_fn(item["question"], top5)
        if not item["answerable"]:
            abstain_total += 1
            abstain_hits += int(ans["abstained"])
            continue

        # Claim-level faithfulness check against retrieved context only
        ctx_text = "\n\n".join(c["text"] for c in top5)
        claims = judge_fn(answer=ans["text"], context=ctx_text)  # [{"verdict": "SUPPORTED"|...}]
        n_sup = sum(1 for c in claims if c["verdict"] == "SUPPORTED")
        faith_scores.append(n_sup / max(len(claims), 1))

    return {
        "candidate_recall@50": sum(rec_50) / max(len(rec_50), 1),
        "post_rerank_recall@5": sum(rec_5) / max(len(rec_5), 1),
        "post_rerank_hit_rate@5": sum(hit_5) / max(len(hit_5), 1),
        "faithfulness": sum(faith_scores) / max(len(faith_scores), 1),
        "unanswerable_abstain_rate": abstain_hits / max(abstain_total, 1),
    }
```

*(See runnable evaluation harness in [Eval Harness Lab](../labs/06_eval_harness.py).)*

## 5. Failure Modes, Tradeoffs & Production Reality

| Failure Mode | What Breaks First | Root Cause | Production Fix |
|---|---|---|---|
| **End-to-end-only evaluation** | Teams tune prompts endlessly while retrieval recall sits at 0.60 | Single accuracy metric masks whether retriever or generator failed | Always log & gate `Recall@50`, `Recall@5`, `Faithfulness`, and `Abstention` separately |
| **No observability logging** | Impossible to reproduce `"yesterday's bad answer"` | Only final response logged; retrieved IDs, scores, and rewritten queries discarded | Trace `{raw_q, rewritten_q, filters, dense_bm25_rerank_scores, prompt_ver, citations}` |
| **Missing unanswerable test split** | System gets 95% on golden set but hallucinates wildly on out-of-scope prod queries | Golden set contains 100% answerable questions | Reserve 10–15% of eval items for unanswerable / missing-doc cases |
| **Chunk-ID fragility across eval runs** | Eval breaks every time chunk size changes from 512 to 384 | Golden labels pinned to ephemeral `chunk_id` instead of `doc_id` / text span | Label relevance at `doc_id` (or normalized span) level for apples-to-apples comparisons |
| **Uncalibrated LLM judge** | Judge drifts or favors verbose answers after judge model update | Never validated judge against human ground truth | Pin judge version, use binary claim decomposition, validate $\kappa \ge 0.75$ vs 100+ human labels |

**What breaks first in practice:** Missing **per-stage trace logging** and **corpus drift**. Without logging the exact rewritten query, applied ACL filters, and retrieved chunk scores for every production request, debugging a user complaint is pure guesswork—and without pinning corpus snapshots in CI, new documents slowly invalidate old golden labels.

## 6. Interview Angles

### Q1 (Easy): Why can't you evaluate a RAG system with a single end-to-end accuracy score (or ROUGE/BLEU)?
- **Answer:** First, ROUGE and BLEU measure surface n-gram overlap rather than factual grounding or correctness—a response missing `"not"` scores high ROUGE while flipping the answer's meaning. Second, a single end-to-end score conflates **retrieval failures** (the gold document never reached the prompt) with **generation failures** (the gold document was in the prompt, yet the LLM ignored it or hallucinated). Decoupling retrieval metrics (`Recall@k`, `MRR`, `nDCG`, `Context Precision/Recall`) from generation metrics (`Faithfulness`, `Answer Relevancy`, `Correctness`) tells you *which component* to fix.
- **Cross-questions to expect:**
  - *Can an answer have 100% Faithfulness and still be completely useless to the user?* → Yes! If the retriever returned an irrelevant doc about Password Policy and the model faithfully summarized Password Policy when asked about Refund Policy, Faithfulness is 1.0 while **Answer Relevancy** and **Context Precision** are 0.0.
  - *Why measure both `Recall@50` (before reranker) and `Recall@5` (after reranker)?* → If `Recall@50` is low, the reranker cannot save you—fix chunking, hybrid BM25, or embeddings. If `Recall@50` is high (`0.94`) and `Recall@5` is low (`0.68`), your reranker is missing or miscalibrated.
- **Trap:** Optimizing the LLM prompt or swapping GPT models before checking whether `Recall@5` even contains the answer.

### Q2 (Medium): Walk through your exact debugging protocol when a production RAG system starts returning wrong answers.
- **Answer:** Work strictly upstream-to-downstream using logged request traces before touching the generator prompt: (1) **Inspect the source store:** Does the document exist, was it parsed cleanly (especially PDFs/tables), and is it fresh (not superseded)? (2) **Inspect `Recall@50` candidates:** If the gold chunk is missing, check applied ACL/metadata filters, inspect query condensation/rewrites, check silent `max_tokens` truncation, and test if BM25 exact matching is missing for codes/IDs. (3) **Inspect `Recall@5` post-rerank:** If it was in top-50 but dropped before the prompt, add/tune a cross-encoder reranker. (4) **Inspect generation & context:** Only if the gold chunk *was* in the prompt do you fix lost-in-the-middle ordering, reduce `top_k`, tighten grounding prompts, or add an NLI verification gate.
- **Cross-questions to expect:**
  - *What single piece of telemetry makes this debugging protocol possible in production?* → Per-request structured tracing (e.g., OpenTelemetry/Langfuse) recording `raw_query -> condensed_query -> filters -> top_50_ids_and_scores -> top_5_prompt_chunks -> citations`.
  - *What online signals detect silent RAG regressions between offline eval runs?* → Zero-result rate, score distribution shifts (e.g., sudden drop in mean top-1 cosine after an index push), citation click-through rate, query reformulations, and sampled (1–5%) online LLM-judge faithfulness monitoring.
- **Trap:** Guessing "hallucination" and tightening the system prompt when the root cause is a broken PDF table parser or stale index—which only converts wrong answers into silent over-refusals.

### Q3 (Hard): How do you build a CI regression gate for a RAG pipeline that detects real quality drops without flaky alerts or synthetic-eval bias?
- **Answer:** Build a versioned golden set (`200–500` items stratified across single-hop, multi-hop, unanswerable, and filter slices) seeded from real anonymized query logs and production bug reports—never purely from synthetic chunk-copying questions. Label ground truth at the `doc_id` (or span) level so chunking experiments stay comparable, and snapshot the eval corpus/index so live doc edits don't cause false failures. Run deterministic retrieval metrics (`Recall@50`, `Recall@5`, `nDCG@10`) + binary claim-decomposed `Faithfulness` + `Unanswerable Abstention Rate` with a pinned, human-calibrated judge ($\kappa \ge 0.75$) and compute confidence intervals or multi-seed averages so you gate on statistically meaningful drops (e.g., $>2\text{–}3\%$ regression or slice collapse) alongside `p95_latency` and `cost_per_query`.
- **Cross-questions to expect:**
  - *Why do you inspect per-slice regressions even if the aggregate `Recall@10` improved by +2%?* → Aggregate improvements often mask catastrophic regressions on critical slices (e.g., exact error-code queries or selective tenant-filtered queries dropping 20% while general FAQ queries rose 4%).
  - *How do you keep the golden set fresh as the knowledge base evolves?* → Pipe every triaged production thumbs-down and escalation into the golden set weekly, and re-verify/retire items whose underlying documents are archived or superseded.
- **Trap:** Treating a 1% score movement on 50 synthetic questions as a statistically significant signal, or evaluating against a shifting live production index without snapshotting.

## 7. Takeaways & Connections

- **Decouple retrieval (`Recall@50`, `Recall@5`, `MRR`, `nDCG`, `Context Precision/Recall`) from generation (`Faithfulness`, `Answer Relevancy`, `Correctness`, `Abstention`)**—never rely on one aggregate score.
- **Debug upstream first:** Freshness/parsing $\to$ candidate recall $\to$ reranking $\to$ context ordering/grounding.
- **Gate releases with a 200–500 item stratified golden set**, pinned corpus snapshots, and human-calibrated binary claim judges, and close the loop from production traces back into evals.
- **Next:** [Designing Tool Schemas & Scaling Tools](../06-tool-use-and-protocols/02-designing-tool-schemas-and-tool-scaling.md) and [Workflows vs Agents & Orchestration Patterns](../07-agents-and-agentic-systems/01-workflows-vs-agents-and-orchestration-patterns.md) expand beyond RAG into general tool-using AI systems.
- **Hands-on & Reference:** [Eval Harness Lab](../labs/06_eval_harness.py), [Eval-Driven Development](../14-evaluation-and-error-analysis/01-eval-driven-development.md), and [LLM-as-a-Judge & Calibration](../14-evaluation-and-error-analysis/03-llm-as-a-judge-and-calibration.md).
