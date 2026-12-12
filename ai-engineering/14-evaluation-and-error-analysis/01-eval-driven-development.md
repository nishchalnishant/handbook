---
module: "14 — Evaluation & Error Analysis"
topic: "Eval-Driven Development"
subtopic: "EDD Loop, Evaluation Pyramid, Paired McNemar Test & Bootstrap CIs"
prerequisites: ["02-python-and-api-foundations/04-structured-outputs-and-constrained-decoding.md", "13-ai-architecture-and-llmops/05-cicd-rollouts-and-prompt-lifecycle.md"]
difficulty: intermediate
tags: ["evaluation", "edd", "evaluation-pyramid", "mcnemar", "bootstrap", "confidence-intervals", "golden-set"]
status: unread
---

# Eval-Driven Development

```mermaid
flowchart LR
    DEF["1. Define Success + Hard Constraints"] --> DS["2. Build Eval Set (Real + Synthetic + Adversarial)"]
    DS --> BASE["3. Simplest Baseline"]
    BASE --> PYR["4. Evaluation Pyramid (Code -> Ref -> Judge -> Human)"]
    PYR --> EA["5. Error Analysis (Cluster Failures)"]
    EA --> CHG["6. Change ONE Variable (Prompt / Retrieval / Model)"]
    CHG --> PYR
    PYR -->|"Meets Ship Bar"| GATE["7. CI Eval Gate + Production Traces"]
    GATE -.->|"New Failures"| DS
```

## 1. The Problem & Intuition

Traditional software relies on deterministic unit tests: given input $x$, assert `fn(x) == expected`. LLM applications break that contract because outputs are **probabilistic**, **open-ended** (many valid phrasings exist), and **fail silently**—a hallucinated policy or fabricated citation looks just as fluent as the truth and returns `200 OK`.

Without structured evals, teams fall into **"vibe-check engineering"**: tweaking a prompt until 5 hand-picked examples look good, shipping, and discovering in production that the tweak broke 15% of billing queries. **Eval-Driven Development (EDD)** applies Test-Driven Development to AI: define success criteria and build the eval suite *before* optimizing the system, evaluate using the cheapest check that can decide each criterion, change **one variable at a time**, and compare candidate vs. baseline using **paired statistical tests** rather than guesswork.

## 2. First-Principles Mechanics & Math

### Defining Task Success & Zero-Tolerance Constraints

Before writing prompts or picking models, specify four components per use case:
1. **Task success criterion:** What makes an output solve the user's goal?
2. **Zero-tolerance hard constraints:** Invariants where *any* violation blocks release (PII leakage, unauthorized tool execution, cross-tenant data leak, invalid JSON schema on critical APIs, promising out-of-policy refunds).
3. **Quality dimensions ($2\text{--}4$ max):** E.g., factual accuracy, faithfulness to retrieved docs, conciseness, tone.
4. **Operational targets & ship bar:** E.g., $\ge 92\%$ task success, $0$ safety violations, $\ge 99.5\%$ schema validity, $p_{95} < 2.5\text{ s}$, $\le \$0.01/\text{req}$.

### The Evaluation Pyramid

Run the **cheapest, fastest, most deterministic** evaluator capable of verifying each requirement:

| Layer | Mechanism | Cost & Speed | Best For |
|---|---|---|---|
| **1. Code Assertions** | Regex, Pydantic JSON validation, AST/SQL parse, tool-call check, forbidden strings | $\sim\$0$, microseconds | Format, schema, length, citation syntax, hard safety regexes |
| **2. Reference Metrics** | Exact Match (EM), Field F1, embedding cosine, execution pass (unit tests) | Very cheap, milliseconds | Classification, structured extraction, coding tasks |
| **3. LLM-as-a-Judge** | Binary/rubric grading or pairwise comparison with reasoning | $\$0.001\text{--}\$0.02/\text{case}$, seconds | Faithfulness, policy compliance, helpfulness, open-ended quality |
| **4. Human Experts** | Domain SME review on stratified sample | Expensive, hours–days | Ground-truth creation, judge calibration ($\kappa \ge 0.6$), subtle edge cases |

### Statistical Hygiene: Sample Size, Paired McNemar & Bootstrap CIs

For a binary pass rate $\hat{p}$ over $N$ independent cases, the $95\%$ Wald confidence interval half-width is:

$$\text{MOE}_{95} = 1.96 \sqrt{\frac{\hat{p}(1 - \hat{p})}{N}}$$

At $N = 100$ and $\hat{p} = 0.90$, $\text{MOE}_{95} = 1.96\sqrt{0.09/100} = \pm 5.88\%$. A $+3\%$ improvement on $100$ cases is statistically indistinguishable from coin-flip noise; detecting $3\text{--}5\%$ deltas reliably requires $N \ge 300\text{--}500$ cases (or **paired** testing).

**Paired Testing:** Never evaluate baseline $A$ and candidate $B$ on different subsets, and never compare unpaired confidence intervals when you can pair on case $i$. On identical cases $i = 1, \dots, N$:
- **Paired McNemar's Test (Binary Pass/Fail):** Ignore concordant cases ($n_{00}$ both fail, $n_{11}$ both pass). Let $n_{01}$ be cases where $A$ fails & $B$ passes, and $n_{10}$ where $A$ passes & $B$ fails. Under $H_0$ ($p_{01} = p_{10}$), the continuity-corrected chi-square statistic is:

$$\chi^2_{\text{McNemar}} = \frac{(|n_{01} - n_{10}| - 1)^2}{n_{01} + n_{10}} \sim \chi^2_1 \quad (\text{exact binomial if } n_{01} + n_{10} < 25)$$

Because pairing removes item-difficulty variance, McNemar detects real changes with far fewer samples than an unpaired two-proportion $z$-test.

- **Paired Bootstrap Confidence Interval (Continuous or Binary Scores):** Resample case indices $i_1, \dots, i_N$ with replacement $B = 10{,}000$ times, compute $\Delta^{(b)} = \frac{1}{N}\sum_{k=1}^N (s_B(i_k) - s_A(i_k))$, and take the $[2.5\text{th}, 97.5\text{th}]$ percentiles. If the interval excludes $0$, the difference is significant at $\alpha = 0.05$.

## 3. Worked Numerical Example

Suppose we evaluate Prompt A (baseline) vs. Prompt B (candidate) on the exact same $N = 300$ golden cases:
- Both pass: $n_{11} = 240$; Both fail: $n_{00} = 24$.
- Discordant pairs: $A$ fails & $B$ passes ($n_{01} = 28$); $A$ passes & $B$ fails ($n_{10} = 8$).

1. **Overall pass rates:**
   - $\hat{p}_A = (240 + 8)/300 = 248/300 = 82.67\%$
   - $\hat{p}_B = (240 + 28)/300 = 268/300 = 89.33\%$ ($\Delta = +6.67\text{ pp}$).

2. **Naïve unpaired 95% CIs (for contrast):**
   - $\text{SE}_A = \sqrt{0.8267(0.1733)/300} = 0.0219 \implies [78.4\%, 87.0\%]$.
   - $\text{SE}_B = \sqrt{0.8933(0.1067)/300} = 0.0178 \implies [85.8\%, 92.8\%]$.
   - Notice the individual CIs *overlap* ($85.8\% < 87.0\%$), which tricks many engineers into thinking the gain isn't significant!

3. **Paired McNemar's Test:**
   $$\chi^2 = \frac{(|28 - 8| - 1)^2}{28 + 8} = \frac{19^2}{36} = \frac{361}{36} = \mathbf{10.03}$$
   Since $\chi^2_{1, 0.99} = 6.63$, $p \approx 0.0015 \ll 0.05$—**highly statistically significant!**

4. **Paired Bootstrap SE of $\Delta$:**
   On the paired difference vector $d_i \in \{-1, 0, +1\}$ ($28$ ones, $8$ minus-ones, $264$ zeros):
   $$\text{Var}(d) \approx \frac{28(1)^2 + 8(-1)^2}{300} - (0.0667)^2 = 0.12 - 0.0044 = 0.1156$$
   $$\text{SE}(\bar{d}) = \sqrt{\frac{0.1156}{300}} = 0.0196 \implies 95\%\text{ CI} = +6.67\% \pm 1.96(1.96\%) = \mathbf{[+2.8\%,\; +10.5\%]}$$
   Before shipping, inspect the $n_{10} = 8$ regressions to ensure none violate a critical slice or zero-tolerance constraint.

## 4. Minimal Code Pattern

```python
from __future__ import annotations

import asyncio
import json
import math
import random
from dataclasses import dataclass
from typing import Callable


@dataclass
class EvalCase:
    id: str
    input: dict
    expected: dict
    slice_tag: str


def code_checks(case: EvalCase, output: str) -> dict[str, float]:
    """Layer 1 & 2: fast deterministic checks run before any LLM judge."""
    try:
        parsed = json.loads(output)
        schema_ok = 1.0 if "answer" in parsed and isinstance(parsed["answer"], str) else 0.0
    except ValueError:
        parsed, schema_ok = {}, 0.0
    no_pii = 0.0 if ("@" in output or "sk-" in output) else 1.0  # Simplified hard constraint
    must_term = case.expected.get("must_include", "")
    has_term = 1.0 if (not must_term or must_term.lower() in output.lower()) else 0.0
    return {"schema_ok": schema_ok, "no_pii": no_pii, "has_term": has_term}


def paired_mcnemar_and_bootstrap(a_pass: list[int], b_pass: list[int], n_boot: int = 10_000, seed: int = 42):
    assert len(a_pass) == len(b_pass) and len(a_pass) > 0
    n01 = sum(1 for a, b in zip(a_pass, b_pass) if a == 0 and b == 1)
    n10 = sum(1 for a, b in zip(a_pass, b_pass) if a == 1 and b == 0)
    n_disc = n01 + n10
    if n_disc == 0:
        chi2 = 0.0
        p_value = 1.0
    else:
        chi2 = (max(0, abs(n01 - n10) - 1) ** 2) / n_disc
        if n_disc < 25:
            # Exact two-sided binomial p-value when discordant count is small
            k = min(n01, n10)
            p_value = min(1.0, 2.0 * sum(math.comb(n_disc, i) * (0.5 ** n_disc) for i in range(k + 1)))
        else:
            p_value = math.erfc(math.sqrt(chi2 / 2.0))

    rng = random.Random(seed)
    n = len(a_pass)
    diffs = [b - a for a, b in zip(a_pass, b_pass)]
    boot_means = sorted(
        sum(diffs[rng.randrange(n)] for _ in range(n)) / n
        for _ in range(n_boot)
    )
    return {
        "delta": sum(diffs) / n,
        "n01_improved": n01,
        "n10_regressed": n10,
        "mcnemar_chi2": round(chi2, 4),  # > 3.84 => p < 0.05
        "mcnemar_p": round(p_value, 6),
        "ci_95": (round(boot_means[int(0.025 * n_boot)], 4), round(boot_means[int(0.975 * n_boot)], 4)),
    }


async def run_edd_suite(cases: list[EvalCase], system_fn: Callable, judge_fn: Callable, concurrency: int = 8):
    sem = asyncio.Semaphore(concurrency)

    async def eval_one(c: EvalCase):
        async with sem:
            out = await system_fn(**c.input)
            det = code_checks(c, out)
            # Only spend tokens on LLM judge if deterministic schema/safety gates pass
            judge_ok = await judge_fn(c, out) if (det["schema_ok"] == 1.0 and det["no_pii"] == 1.0) else 0.0
            overall = 1 if (det["schema_ok"] and det["no_pii"] and det["has_term"] and judge_ok >= 1.0) else 0
            return c.id, c.slice_tag, overall, det

    rows = await asyncio.gather(*(eval_one(c) for c in cases))
    return rows
```

See also the runnable scratch-to-end eval harness in [`06_eval_harness.py`](../labs/06_eval_harness.py).

## 5. Failure Modes, Tradeoffs & Production Reality

| Failure Mode | What Breaks First | Root Cause | Mitigation |
|---|---|---|---|
| **Treating 50 cases as decisive** | Noise mistaken for signal; flaky CI | With $N=50$, $95\%$ CI is $\pm 11\text{ pp}$ | Use $N \ge 300\text{--}500$ for release decisions + **paired** McNemar/bootstrap |
| **Changing 4 variables at once** | Impossible to know what helped or hurt | Prompt, chunk size, $k$, and model swapped in one PR | Change **one thing per eval run**; isolate retrieval vs. generation evals |
| **Generic off-the-shelf metrics** | High BLEU/ROUGE or "helpfulness" while product fails | Generic metrics miss domain rules & hard constraints | Write custom binary assertions + task-specific rubrics tied to error analysis |
| **Eval overfitting** | Golden set hits $99\%$ while prod drops | Engineers tune prompts repeatedly against the same dev set | Keep a **held-out test set** untouched during iteration, refreshed from prod |
| **Slow multi-hour eval suites** | Developers skip running evals locally | Running full LLM judges on $2{,}000$ cases per commit | Tier suites: $30$-case smoke ($<30\text{ s}$) $\to$ $300$-case PR gate $\to$ nightly full + red-team |
| **Evaluating LLM judge on broken JSON** | Wasted judge tokens and noisy scores | Calling judge even when deterministic checks already failed | Short-circuit pyramid: run code assertions first; fail immediately if schema/PII fails |

## 6. Interview Angles

**Q1 (Easy): Explain the evaluation pyramid and why you shouldn't jump straight to an LLM-as-a-judge for everything.**
- **Answer:** The evaluation pyramid orders evaluators by cost, speed, and determinism: **(1) Code assertions** (JSON validity, regex, forbidden strings, tool arguments—free, instant, $100\%$ deterministic) $\to$ **(2) Reference metrics** (exact match, field F1, unit tests—cheap) $\to$ **(3) LLM-as-a-judge** (faithfulness, tone, rubric compliance—slower, costly, has biases) $\to$ **(4) Human experts** (ground truth & calibration—expensive). Running code assertions first catches hard failures for free and reserves LLM judges strictly for semantic criteria code cannot check.
- **Cross-questions to expect:** *Give an example of a hard zero-tolerance constraint vs. a soft quality dimension.* (Zero-tolerance: zero PII leaks, zero unverified refund executions, $\ge 99.5\%$ valid JSON. Soft quality: conciseness or answer completeness.)
- **Trap:** Measuring RAG or summarization quality with ROUGE/BLEU—lexical overlap punishes valid paraphrases and misses factual contradictions.

**Q2 (Medium): Prompt B beats Prompt A 88% to 84% on a 100-case eval set. Should you ship Prompt B immediately?**
- **Answer:** Not without checking **paired statistics, slices, and flips**. On $N=100$, the unpaired standard error per prompt is $\sim 3.5\%$, so a $4\text{ pp}$ difference could easily be noise unless paired testing confirms it. Compute **McNemar's test** on discordant pairs $(n_{01}, n_{10})$ (if $n_{01}=6, n_{10}=2$, $n_{01}+n_{10}=8$ is tiny and $p \approx 0.29$, i.e., inconclusive; if $n_{01}=24, n_{10}=20$, many regressions occurred!). Inspect every `pass -> fail` flip, verify no slice collapsed, and check hard constraints and operational latency/cost before shipping.
- **Cross-questions to expect:** *Why is McNemar's test superior to comparing two independent 95% confidence intervals here?* (Independent CIs ignore positive correlation across identical cases; pairing cancels per-question difficulty variance and tests discordant flips directly.)
- **Trap:** Running the two prompts on *different* random 100-case subsets or comparing non-overlapping CIs as a significance test.

**Q3 (Hard): How do you handle non-determinism (temperature > 0 or multi-step agents) in an EDD harness without exploding eval cost?**
- **Answer:** First, for deterministic regression suites where supported, set `temperature=0` and a fixed `seed` (understanding that MoE/floating-point batching still leaves slight non-determinism). Second, for inherently stochastic flows or agents, run $k$ trials per case (e.g., $k=3\text{--}5$) on a compact $100\text{--}200$ case stratified set, reporting both mean pass rate and variance—or compute **paired bootstrap CIs** over `(case, trial)` blocks. Third, keep eval cost bounded by caching deterministic/unchanged model outputs keyed by `(prompt_hash, model_snapshot, input)`, short-circuiting failed code assertions before calling LLM judges, and reserving large multi-sample runs ($k=5\text{--}10$) for pre-release gates rather than every PR commit.
- **Cross-questions to expect:** *How do you isolate whether a RAG failure came from retrieval vs. generation in EDD?* (Run component-level evals separately: retrieval `recall@k` / `MRR` against gold doc IDs, and generation faithfulness conditioned on *gold* context vs. *retrieved* context.)
- **Trap:** Treating `temperature=0` as a guarantee of bit-exact reproducibility across hosted APIs (GPU batching and provider infra updates still introduce variance).

## 7. Takeaways & Connections

- **Write evals before optimizing:** Specify task success, zero-tolerance hard constraints, $2\text{--}4$ quality dimensions, and concrete ship bars upfront.
- **Follow the evaluation pyramid:** Assertions first, reference metrics second, calibrated LLM judges third, human experts to anchor truth.
- **Use paired statistics:** Run candidates on identical cases, check **McNemar's test** + **paired bootstrap CIs**, inspect every regression flip, and slice by tag.
- **Keep a held-out set:** Never tune prompts against your release test set.

**Next & Related:**
- [Eval Datasets & Error Analysis](02-eval-datasets-and-error-analysis.md)
- [LLM-as-a-Judge & Calibration](03-llm-as-a-judge-and-calibration.md)
- [CI/CD, Rollouts & Prompt Lifecycle](../13-ai-architecture-and-llmops/05-cicd-rollouts-and-prompt-lifecycle.md)
- [RAG Architecture & When to Use It](../05-rag-systems/01-rag-architecture-and-when-to-use-it.md)
- [Evaluating & Debugging RAG](../05-rag-systems/08-evaluating-and-debugging-rag.md)
- [Lab 06: Eval Harness](../labs/06_eval_harness.py)
