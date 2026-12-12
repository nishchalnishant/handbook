---
module: "14 — Evaluation & Error Analysis"
topic: "Eval Datasets & Error Analysis"
subtopic: "Splits, Stratified Slicing, Open & Axial Coding, Synthetic Dimensions & Labeling Guides"
prerequisites: ["14-evaluation-and-error-analysis/01-eval-driven-development.md"]
difficulty: intermediate
tags: ["eval-datasets", "error-analysis", "open-coding", "axial-coding", "synthetic-data", "slicing", "cohens-kappa", "criteria-drift"]
status: unread
---

# Eval Datasets & Error Analysis

```mermaid
flowchart TB
    subgraph SRC["Dataset Sources"]
        PROD["Production Traces (PII Scrubbed)"]
        SME["Domain Expert Cases"]
        SYN["Multi-Dim Synthetic (Intent x Persona x Complexity)"]
        ADV["Adversarial / Red-Team"]
    end

    SRC --> LAB["Labeling Guide (Binary Criteria + Kappa >= 0.6)"]
    LAB --> SPLITS["Splits (Smoke / Dev / Golden / Held-Out / Adversarial)"]
    SPLITS --> RUN["Run Pipeline & Read 50-100 Traces"]
    RUN --> OPEN["Open Coding (Free-Text First-Failure Notes)"]
    OPEN --> AXIAL["Axial Coding (Group into Failure Taxonomy)"]
    AXIAL --> RANK["Rank by Frequency x Severity + Locate Failing Layer"]
    RANK --> FIX["Fix Top 1-3 Modes + Add Regression Cases"]
    FIX --> SPLITS
```

## 1. The Problem & Intuition

An evaluation suite is only as faithful as the dataset behind it. Most teams make two symmetric mistakes: either they launch with $20$ sanitized "happy-path" examples written by engineers (missing real users' typos, code-switching, multi-intent prompts, and hostile inputs), or they ask an LLM to *"generate 200 test questions"* and receive repetitive, bland sentences that share none of production's failure modes.

Equally damaging is fixing failures blindly. When a pipeline fails $25\%$ of the time, guessing *"maybe we need a better model or a longer prompt"* wastes weeks. The highest-leverage habit in AI engineering—borrowed from qualitative grounded-theory research—is systematic **Error Analysis via Open Coding and Axial Coding**: reading $50\text{--}100$ raw traces, writing unfiltered notes on the first thing that broke (**open coding**), clustering those notes into concrete failure modes (**axial coding**), ranking by **frequency $\times$ severity**, and fixing the top bottlenecks one layer at a time.

## 2. First-Principles Mechanics & Math

### Dataset Splits & Stratified Slicing

Just like ML train/val/test splits prevent overfitting, AI evaluation datasets require **five purpose-built splits**:

| Split | Typical Size | Refresh Cadence | Role & Access Rule |
|---|---|---|---|
| **Smoke** | $20\text{--}50$ | Stable | Runs in $<30\text{ s}$ locally on every prompt/code tweak |
| **Dev** | $100\text{--}300$ | Weekly | Active error-analysis & prompt-iteration sandbox (you *will* overfit this) |
| **Golden Regression** | $200\text{--}1{,}000$ | Weekly (from prod) | Versioned CI PR gate; paired comparison vs. prod baseline |
| **Held-Out Test** | $100\text{--}500$ | Monthly | Untouched during prompt iteration; checked only for major release decisions |
| **Adversarial / Red-Team** | $50\text{--}500$ | Weekly/Monthly | Prompt injection, jailbreaks, PII extraction, out-of-scope abuse |

**Stratified Slicing:** Uniform random sampling starves rare-but-critical intents (e.g., `legal_threat` at $1\%$ of traffic yields only $2$ cases in a $200$-case random sample, giving $95\%$ CI width $\pm 50\%$). Stratify by `intent`, `customer_tier`, `language`, and `complexity` so every critical slice has **$n_s \ge 20\text{--}30$ cases** (for rough signal) or $n_s \ge 100$ (for narrow $\pm 8\%$ slice CIs).

### Systematic Error Analysis: Open Coding & Axial Coding

Do **not** invent failure categories before reading the data. Execute this $5$-step loop on $50\text{--}100$ traces (mix of failures, negative feedback, and random baseline samples):
1. **Open Coding:** Read each trace end-to-end (input $\to$ retrieved chunks $\to$ rendered prompt $\to$ tool calls $\to$ output). Record a short free-text note describing the **first upstream root failure**—e.g., *"retrieved v1.0 PDF instead of v2.0"*, *"called cancel tool before verifying order ID"*, *"model answered in English to Spanish query"*.
2. **Axial Coding:** Cluster the open codes into a mutually exclusive **failure taxonomy** $\{M_1, M_2, \dots, M_K\}$ and tag each mode with its **failing pipeline layer** (`input_understanding -> retrieval -> context_assembly -> generation -> tool_exec -> post_process`).
3. **Prioritization Score:** Rank modes by expected impact:

$$\text{Priority}(M_k) = f_k \cdot w_{\text{sev}}(M_k), \qquad \text{e.g., } w_{\text{sev}} \in \{1\text{ (low)},\; 3\text{ (med)},\; 10\text{ (critical)}\}$$

4. **Fix Cheapest Failing Layer:** Fix data/parsing bugs $<$ retrieval filters $<$ prompt instructions $<$ tool schemas $<$ model upgrade $<$ fine-tuning.
5. **Regression Lock-In:** Add $10\text{--}20$ targeted cases for $M_k$ into the Golden split *before* deploying the fix.

### Multi-Dimensional Synthetic Data Generation

To avoid bland, homogeneous synthetic prompts, define orthogonal **generation dimensions** $\mathcal{D}_1 \times \mathcal{D}_2 \times \dots \times \mathcal{D}_m$ (e.g., `intent` $\times$ `persona` $\times$ `complexity` $\times$ `noise_level`), sample stratified tuples, generate inputs conditioned on the tuple, **deduplicate via embedding similarity** ($\cos < 0.88$), and **have a domain expert label expected behavior**. Synthetic data solves *input coverage*; human experts provide *ground-truth labels*.

### Labeling Guides, Binary Criteria & Criteria Drift

Humans disagree heavily on $1\text{--}10$ Likert scales. Use **binary pass/fail per criterion** backed by a written **labeling guide** with concrete borderline examples. Measure inter-annotator agreement on an overlap sample ($50\text{--}100$ cases) using **Cohen's $\kappa$**:

$$\kappa = \frac{p_o - p_e}{1 - p_e}, \qquad p_e = p_{A,1} p_{B,1} + p_{A,0} p_{B,0}$$

where $p_o$ is observed agreement and $p_e$ is chance agreement. If $\kappa < 0.6$, the **labeling rubric is ambiguous** (not the labelers' fault)—clarify the guide. Expect **criteria drift**: as teams read more real outputs, their definition of "good" evolves (Shankar et al., *Who Validates the Validators?*). When a criterion changes, version the labeling guide and re-label affected golden cases so historical baselines remain valid. Early on, a single **"benevolent dictator"** domain expert produces higher-consistency labels faster than large committees.

## 3. Worked Numerical Example

### Part A — 10-Trace Open Coding $\to$ Axial Taxonomy Consolidation

Before scoring 100+ traces, walk 10 raw failing customer-support traces end-to-end and record **unfiltered open codes** describing the *first* upstream thing that broke, then consolidate them into mutually exclusive **axial failure codes** with clear engineering ownership:

| Trace | Raw Open-Coding Note (First Upstream Failure) | Consolidated Axial Code | Failing Layer | Owner |
|---|---|---|---|---|
| `T-01` | Retrieved `v1.0` router manual instead of user's `v2.0` device | `M1`: Wrong product-version retrieved | Retrieval | Search / Ingestion |
| `T-02` | Generated 460-word wall of text for a simple return-window question | `M2`: Verbose $>400$-word reply | Generation | Prompt Eng |
| `T-03` | Claimed refund *"was issued yesterday"* without calling `get_order` | `M3`: Fabricated order/refund status | Tool use | Agent / Policy Gate |
| `T-04` | Chunks returned came from archived `2023` SKUs lacking `version` filter | `M1`: Wrong product-version retrieved | Retrieval | Search / Ingestion |
| `T-05` | User wrote in Spanish; bot retrieved English docs and replied in English | `M4`: Replied in English to non-English user | Generation | Prompt Eng |
| `T-06` | Retrieved `v1.0` troubleshooting guide because query omitted firmware tag | `M1`: Wrong product-version retrieved | Retrieval | Search / Ingestion |
| `T-07` | Repeated all 6 policy paragraphs verbatim instead of a 2-sentence answer | `M2`: Verbose $>400$-word reply | Generation | Prompt Eng |
| `T-08` | User asked *"is my package delayed?"* in French; reply defaulted to English | `M4`: Replied in English to non-English user | Generation | Prompt Eng |
| `T-09` | Repeated apology and legal boilerplate across 500 words | `M2`: Verbose $>400$-word reply | Generation | Prompt Eng |
| `T-10` | Pulled legacy `v1.0` reset steps even though session metadata had `sku=v2` | `M1`: Wrong product-version retrieved | Retrieval | Search / Ingestion |

Consolidating those 10 raw notes produces 4 crisp axial modes with counts and owners: `M1` ($4/10$, Search/Ingestion), `M2` ($3/10$, Prompt Eng), `M4` ($2/10$, Prompt Eng), and `M3` ($1/10$, Agent/Policy Gate). Notice how a generic "LLM hallucinated" label would have missed that 4 of the 10 failures originated in missing metadata filters inside retrieval.

### Part B — Scaling to 100 Traces & Cohen's $\kappa$ Calibration

Expanding that exact taxonomy across $100$ sampled failing/flagged production traces gives the prioritization table:

| Axial Failure Mode | Failing Layer (Owner) | Count ($/100$) | Severity Weight ($w$) | Priority ($f \cdot w$) | Fix Target |
|---|---|---|---|---|---|
| `M1`: Wrong product-version doc retrieved | Retrieval — Search / Ingestion | $24$ | $5$ (wrong troubleshooting) | $\mathbf{120}$ | Extract `product_version` before search |
| `M2`: Verbose $>400$-word replies | Generation — Prompt Eng | $35$ | $1$ (minor UX friction) | $35$ | Add length constraint + few-shot |
| `M3`: Fabricated order/refund status | Tool use — Agent / Policy Gate | $8$ | $10$ (critical policy risk) | $\mathbf{80}$ | Force `get_order` tool or abstain |
| `M4`: Replied in English to non-English user | Generation — Prompt Eng | $11$ | $3$ (medium) | $33$ | Add language-matching rule |

Even though `M2` (verbosity) is the **most frequent** ($35\%$), `M1` ($120$) and `M3` ($80$) dominate `frequency × severity`—and notice `M1` is a **retrieval metadata bug** that no amount of prompt engineering on the generator could ever fix.

Next, two annotators label $100$ overlap cases on `M3` (binary `PASS`/`FAIL` for grounded order status):
- Both `PASS`: $70$, Both `FAIL`: $18$, A=`PASS`/B=`FAIL`: $7$, A=`FAIL`/B=`PASS`: $5$.
- Observed agreement: $p_o = (70 + 18)/100 = 0.88$.
- Marginals: $p_{A,1} = 0.77, p_{A,0} = 0.23$; $p_{B,1} = 0.75, p_{B,0} = 0.25$.
- Chance agreement: $p_e = (0.77 \times 0.75) + (0.23 \times 0.25) = 0.5775 + 0.0575 = 0.635$.
- **Cohen's $\kappa$:**
  $$\kappa = \frac{0.88 - 0.635}{1 - 0.635} = \frac{0.245}{0.365} = \mathbf{0.671}$$
Since $\kappa = 0.671 \ge 0.60$, agreement is acceptable, though inspecting the $12$ disagreements tightens the labeling guide further (e.g., clarifying whether partial tracking numbers count as `FAIL`).

## 4. Minimal Code Pattern

```python
from __future__ import annotations

import itertools
import random
from collections import Counter


def cohens_kappa(labels_a: list[int], labels_b: list[int]) -> float:
    """Compute Cohen's kappa for binary (0/1) annotations."""
    n = len(labels_a)
    assert n == len(labels_b) and n > 0
    po = sum(a == b for a, b in zip(labels_a, labels_b)) / n
    pa1 = sum(labels_a) / n
    pb1 = sum(labels_b) / n
    pe = pa1 * pb1 + (1 - pa1) * (1 - pb1)
    return 1.0 if pe == 1.0 else (po - pe) / (1.0 - pe)


def generate_stratified_prompts(n_samples: int = 40, seed: int = 7) -> list[str]:
    """Multi-dimensional combinatorial sampling to prevent bland synthetic datasets."""
    dims = {
        "intent": ["refund", "cancel_subscription", "shipping_delay", "broken_item"],
        "persona": ["angry VIP", "terse mobile user with typos", "non-native speaker", "polite new user"],
        "edge": ["missing order ID", "two issues in one message", "mentions legal action", "normal"],
    }
    grid = list(itertools.product(dims["intent"], dims["persona"], dims["edge"]))
    chosen = random.Random(seed).sample(grid, k=min(n_samples, len(grid)))
    return [
        (
            f"Write ONE realistic user support message. Intent={intent}; Persona={persona}; "
            f"Condition={edge}. Output only the raw user message."
        )
        for intent, persona, edge in chosen
    ]


def axial_priority_table(coded_traces: list[dict], sev_weights: dict[str, int]) -> list[tuple[str, int, int, str]]:
    """Aggregate open-coded traces into axial failure modes ranked by freq * severity."""
    counts = Counter(t["axial_mode"] for t in coded_traces if t.get("axial_mode"))
    mode_meta = {
        t["axial_mode"]: (t["severity"], t.get("owner", "unassigned"))
        for t in coded_traces
        if t.get("axial_mode")
    }
    scored = [
        (mode, cnt, cnt * sev_weights.get(mode_meta[mode][0], 1), mode_meta[mode][1])
        for mode, cnt in counts.items()
    ]
    return sorted(scored, key=lambda row: -row[2])
```

## 5. Failure Modes, Tradeoffs & Production Reality

| Failure Mode | What Breaks First | Root Cause | Mitigation |
|---|---|---|---|
| **Testing only happy-path synthetic data** | High offline score, broken live UX | Unconditioned *"generate 100 examples"* LLM prompt | Mix real prod traces + **multi-dimensional** synthetic + adversarial red-team |
| **Pre-defining failure taxonomy before reading data** | Real root causes get shoehorned into wrong buckets | Skipping open coding and guessing categories upfront | Read $50\text{--}100$ traces first (**open coding**), then cluster (**axial coding**) |
| **Using 1–10 scales for human labeling** | Low $\kappa$ ($<0.4$), noisy judge calibration | Subjective anchors ("what is a 6 vs. a 7?") | Switch to **binary pass/fail per criterion** with borderline examples in guide |
| **Ignoring criteria drift** | Old eval baselines become incomparable | Product definition of "good" shifts during error analysis | Version labeling guides; re-label golden cases when criteria change |
| **Eval contamination** | Artificially inflated scores ($99\%$ pass) | Golden eval cases leaked into few-shot prompts or SFT data | Separate dataset repos/ACLs; dedupe few-shot & training sets against golden/held-out |
| **PII leakage in eval repos** | Compliance violation in Git / third-party tools | Production traces copied into eval JSONL without scrubbing | Scrub PII/secrets before export; strip or tokenize user identifiers |

## 6. Interview Angles

**Q1 (Easy): How do the Smoke, Dev, Golden, Held-Out, and Adversarial splits differ, and why shouldn't you iterate on your Golden or Held-Out sets?**
- **Answer:** **Smoke** ($20\text{--}50$) runs in seconds for fast local sanity checks; **Dev** ($100\text{--}300$) is where you do error analysis and tune prompts; **Golden** ($200\text{--}1{,}000$) is the versioned CI regression gate refreshed from prod failures; **Held-Out** ($100\text{--}500$) stays unseen during iteration to catch overfitting before major launches; **Adversarial** ($50\text{--}500$) tests injections, jailbreaks, and policy edge cases. Iterating directly on Golden/Held-Out causes "teaching to the test," making scores look great while generalization to real traffic silently degrades.
- **Cross-questions to expect:** *How many cases do you need per tag slice?* (At least $20\text{--}30$ for a rough signal; $100+$ for narrow confidence intervals on critical intents.)
- **Trap:** Putting eval examples into the prompt's few-shot list or fine-tuning dataset—instant train/eval leakage.

**Q2 (Medium): Walk through how you run Error Analysis (Open Coding & Axial Coding) on a failing RAG assistant.**
- **Answer:** Pull $50\text{--}100$ traces (weighted toward failures/thumbs-down plus a random baseline slice). Step 1 (**Open coding**): read each full trace—query, retrieved docs, prompt, tool calls, answer—and write a free-text note on the *first* upstream failure without forcing a pre-made taxonomy. Step 2 (**Axial coding**): group notes into concrete failure modes tagged by pipeline layer (retrieval vs. context assembly vs. generation vs. tool). Step 3: rank by `frequency × severity`, fix the cheapest/highest-impact failing layer first (often retrieval or parsing bugs, not the LLM prompt), and add targeted regression cases for each mode before deploying.
- **Cross-questions to expect:** *Why note the "first" upstream failure rather than every downstream symptom?* (Because downstream hallucinations are often caused by upstream bad retrieval—fixing the generator won't solve a missing chunk.)
- **Trap:** Delegating trace reading entirely to an LLM summary—engineers who don't read raw traces routinely miss subtle formatting, retrieval-filter, and UX issues.

**Q3 (Hard): Your two human annotators achieve 82% raw agreement on grading hallucination, so you launch an LLM judge tuned to their labels—yet product managers say the labels miss 40% of real errors. What went wrong?**
- **Answer:** Two issues: (1) **Class imbalance masking via raw agreement:** if $90\%$ of outputs pass, two labelers who almost always say `PASS` can hit $82\%$ raw agreement with $\kappa \approx 0.0\text{--}0.2$ (barely better than chance!). Always check **Cohen's $\kappa \ge 0.6$** and class-conditional agreement. (2) **Criteria drift / ambiguous labeling guide:** as the team saw real production failures, the PMs' mental bar evolved (e.g., deciding that un-cited numerical claims count as hallucinations even if true), while the labeling guide and old annotations stayed outdated. Fix by rewriting the labeling guide with explicit binary rules + borderline examples, achieving $\kappa \ge 0.6$ between domain experts, re-labeling the calibration split, and only *then* recalibrating the LLM judge.
- **Cross-questions to expect:** *Should you use a committee of 5 labelers early on?* (No—early on, one "benevolent dictator" domain expert with a tight written guide produces consistent truth much faster than averaging ambiguous committee votes.)
- **Trap:** Blaming the LLM judge before verifying that human annotators actually agree with each other ($\kappa \ge 0.6$) on the same rubric.

## 7. Takeaways & Connections

- **Organize datasets by lifecycle role:** Smoke $\to$ Dev $\to$ Golden (CI) $\to$ Held-Out (release check) $\to$ Adversarial, stratified so rare critical slices have $\ge 20\text{--}30$ cases.
- **Read the traces:** Open coding $\to$ Axial coding $\to$ `frequency × severity` prioritization is the highest-ROI activity in AI engineering.
- **Keep synthetic data diverse:** Sample orthogonal `(intent, persona, edge_case)` combinations, dedupe by embedding, and label outputs with humans.
- **Standardize human truth first:** Use binary pass/fail rubrics, verify Cohen's $\kappa \ge 0.6$, and re-label when criteria drift.

**Next & Related:**
- [Eval-Driven Development](01-eval-driven-development.md)
- [LLM-as-a-Judge & Calibration](03-llm-as-a-judge-and-calibration.md)
- [Online Evaluation & Experimentation](05-online-evaluation-and-experimentation.md)
- [Agentic RAG, CRAG & Self-RAG](../05-rag-systems/05-agentic-rag-crag-and-self-rag.md)
- [Evaluating & Debugging RAG](../05-rag-systems/08-evaluating-and-debugging-rag.md)
