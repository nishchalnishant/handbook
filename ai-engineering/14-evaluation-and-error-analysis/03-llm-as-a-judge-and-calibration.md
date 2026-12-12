---
module: "14 — Evaluation & Error Analysis"
topic: "LLM-as-a-Judge & Calibration"
subtopic: "Judge Formats, Bias Mitigation, Position Swapping, TPR/TNR & Rogan-Gladen Prevalence Correction"
prerequisites: ["14-evaluation-and-error-analysis/01-eval-driven-development.md", "14-evaluation-and-error-analysis/02-eval-datasets-and-error-analysis.md"]
difficulty: advanced
tags: ["llm-as-a-judge", "calibration", "position-bias", "cohens-kappa", "tpr", "tnr", "rogan-gladen", "pairwise"]
status: unread
---

# LLM-as-a-Judge & Calibration

```mermaid
flowchart LR
    DATA["Sample (Input + Output + Context/Ref)"] --> FMT["Judge Prompt (1 Binary Criterion + Borderline Examples + CoT)"]
    FMT -->|"Different Model Family"| VER["Structured Verdict (Reasoning -> PASS/FAIL)"]
    PAIR["Pairwise (A vs B)"] --> SWAP["Position Swap: (A,B) and (B,A)"]
    SWAP -->|"Consistent Win Only"| VER
    HUM["Human Expert Labels (100-200 Split: Tune / Test)"] --> CAL["Measure TPR, TNR, Cohen's kappa >= 0.6"]
    VER --> CAL
    CAL -->|"Pass (TPR, TNR >= 0.85)"| CORR["Rogan-Gladen Prevalence Correction"]
    CAL -->|"Low Agreement"| FMT
```

## 1. The Problem & Intuition

Deterministic assertions cannot grade semantic properties like RAG faithfulness, tone, policy adherence, or instruction completeness. Using human experts on every PR is too slow and expensive, so teams use **LLM-as-a-Judge** to scale evaluation.

The fatal mistake is treating an LLM judge as ground truth out of the box. LLMs exhibit systematic grading pathologies: **position bias** (preferring Option A over Option B), **verbosity bias** (rewarding bloated answers), **self-preference** (favoring outputs from their own model family), **sycophancy** (accepting confident falsehoods), **scale compression** (giving everything $4/5$), and **format bias** (over-rewarding Markdown bullet lists). Worse, raw accuracy hides broken judges: on a $95\%$-pass dataset, a lazy judge that always outputs `PASS` gets $95\%$ accuracy while catching **$0\%$** of failures ($\text{TNR} = 0$).

Trustworthy LLM judging requires three disciplines: (1) **one binary criterion per judge** with reasoning before verdict (and position-swapped pairs for A/B comparisons), (2) **calibration against human labels** measuring **TPR**, **TNR**, and **Cohen's $\kappa \ge 0.6$**, and (3) **prevalence correction** when estimating true production pass rates from noisy judge outputs.

## 2. First-Principles Mechanics & Math

### Judge Formats & Prompt Design

| Format | Output | Strengths | Weaknesses & Fix |
|---|---|---|---|
| **Pointwise Binary** | `PASS` / `FAIL` | Highest human agreement ($\kappa$); directly actionable in CI | Requires splitting multi-dimensional quality into separate single-criterion judges |
| **Pointwise Anchored Scale** | $1\text{--}5$ (with per-level anchors) | Captures partial credit (e.g., G-Eval probability-weighted score) | Suffers scale compression unless every integer level is explicitly anchored |
| **Pairwise Comparison** | `A` / `B` / `TIE` | High sensitivity for small prompt/model deltas | Sensitive to order $\implies$ **mandatory position swapping**; doesn't give absolute pass rate |

Best-practice prompt anatomy: **one criterion only** $\to$ explicit PASS/FAIL boundary $\to$ $2\text{--}4$ **borderline few-shot examples** $\to$ **chain-of-thought reasoning field *before* the verdict field** in structured JSON (`{"reasoning": "...", "verdict": "PASS" | "FAIL"}`).

### Position Swapping for Pairwise Judges

Given candidate outputs $(A, B)$ for query $q$, invoke the judge twice: $J(q, A, B)$ and $J(q, B, A)$:

$$\text{Result}(A, B) = \begin{cases} A & \text{if } J(q, A, B) = \text{first} \;\land\; J(q, B, A) = \text{second} \\ B & \text{if } J(q, A, B) = \text{second} \;\land\; J(q, B, A) = \text{first} \\ \text{TIE} & \text{otherwise (inconsistent / position-biased flip)} \end{cases}$$

### Judge Calibration: TPR, TNR & Cohen's $\kappa$

Split $150\text{--}200$ human-labeled examples into **tune** ($50\text{--}100$, to iterate the judge prompt) and **held-out test** ($100$, untouched to measure final reliability). On the test split, build the $2 \times 2$ confusion matrix against human `PASS` ($Y=1$) and `FAIL` ($Y=0$):

$$\text{TPR} = P(\hat{Y}=1 \mid Y=1) = \frac{\text{TP}}{\text{TP}+\text{FN}}, \qquad \text{TNR} = P(\hat{Y}=0 \mid Y=0) = \frac{\text{TN}}{\text{TN}+\text{FP}}$$

Require **both** $\text{TPR}, \text{TNR} \ge 0.85\text{--}0.90$ and **Cohen's $\kappa \ge 0.6$** (ideally $\ge 0.75$) before using the judge in CI gates or production monitoring. Use a judge from a **different model family** (or a 3-model panel) than the generator to suppress self-preference bias.

### Prevalence Correction (Rogan–Gladen Estimator)

Because a calibrated judge still has known error rates $(1 - \text{TPR})$ and $(1 - \text{TNR})$, the raw observed pass rate $p_{\text{obs}} = P(\hat{Y}=1)$ on production traffic is biased:

$$p_{\text{obs}} = \theta \cdot \text{TPR} + (1 - \theta) \cdot (1 - \text{TNR})$$

where $\theta = P(Y=1)$ is the **true** underlying pass rate. Solving for $\theta$ gives the **Rogan–Gladen prevalence-corrected estimator**:

$$\hat{\theta} = \operatorname{clip}\!\left(\frac{p_{\text{obs}} - (1 - \text{TNR})}{\text{TPR} + \text{TNR} - 1},\; 0,\; 1\right)$$

Notice the denominator $\text{J} = \text{TPR} + \text{TNR} - 1$ is **Youden's J statistic** (informedness): if the judge is no better than random ($\text{TPR} + \text{TNR} = 1$), the denominator hits $0$ and prevalence correction is impossible; as $\text{TPR}, \text{TNR} \to 1$, $\hat{\theta} \to p_{\text{obs}}$. The standard error of $\hat{\theta}$ scales inversely with $\text{J}$:

$$\text{SE}(\hat{\theta}) \approx \frac{1}{\text{TPR} + \text{TNR} - 1}\sqrt{\frac{p_{\text{obs}}(1 - p_{\text{obs}})}{N_{\text{prod}}} + \hat{\theta}^2 \frac{\text{TPR}(1-\text{TPR})}{N_{\text{cal}, 1}} + (1-\hat{\theta})^2 \frac{\text{TNR}(1-\text{TNR})}{N_{\text{cal}, 0}}}$$

Accounting for calibration uncertainty prevents mistaking judge noise for real product drift.

## 3. Worked Numerical Example

Suppose we calibrate a RAG faithfulness judge against $150$ held-out human-labeled traces ($100$ human `PASS`, $50$ human `FAIL`):
- On the $100$ human `PASS` cases, judge says `PASS` on $92$ $\implies \text{TPR} = 0.92$ ($\text{FNR} = 0.08$).
- On the $50$ human `FAIL` cases, judge says `FAIL` on $43$ and `PASS` on $7$ $\implies \text{TNR} = 43/50 = 0.86$ ($\text{FPR} = 1 - \text{TNR} = 0.14$).

1. **Check Cohen's $\kappa$ on calibration set:**
   - Total agreements $= 92 + 43 = 135/150 \implies p_o = 0.90$.
   - Judge predicts `PASS` on $92 + 7 = 99/150 = 0.66$, `FAIL` on $0.34$.
   - Human is `PASS` on $100/150 = 0.667$, `FAIL` on $0.333$.
   - Chance agreement: $p_e = (0.66)(0.667) + (0.34)(0.333) = 0.440 + 0.113 = 0.553$.
   - $\kappa = \frac{0.90 - 0.553}{1 - 0.553} = \frac{0.347}{0.447} = \mathbf{0.776} \ge 0.6$ (strong judge!).

2. **Prevalence correction & uncertainty in production:**
   Now run this judge on $N_{\text{prod}} = 2{,}000$ sampled production requests and observe $p_{\text{obs}} = 0.80$ ($80.0\%$ raw judge pass rate). What is the **true** estimated pass rate $\hat{\theta}$ and its $95\%$ confidence interval?
   $$\hat{\theta} = \frac{0.80 - (1 - 0.86)}{0.92 + 0.86 - 1} = \frac{0.80 - 0.14}{0.78} = \frac{0.66}{0.78} = \mathbf{0.8462 \;(84.6\%)}$$
   Incorporating finite-sample variance from both production ($N_{\text{prod}} = 2{,}000$) and the calibration set ($N_{\text{cal}, 1} = 100$, $N_{\text{cal}, 0} = 50$):
   $$\text{SE}(\hat{\theta}) \approx \frac{1}{0.78}\sqrt{\frac{0.80(0.20)}{2000} + 0.8462^2\frac{0.92(0.08)}{100} + 0.1538^2\frac{0.86(0.14)}{50}} = \frac{\sqrt{0.000664}}{0.78} = \mathbf{0.0330}$$
   $$95\%\text{ CI} = 0.8462 \pm 1.96(0.0330) = \mathbf{[0.7814,\; 0.9109]} \quad (78.1\%\text{–}91.1\%)$$
   Notice two critical insights: first, the true pass rate is *higher* ($84.6\%$ vs. $80.0\%$) because the judge's $8\%$ false-negative rate on the huge passing pool generates $0.846 \times 0.08 = 6.8\%$ false fails, whereas its $14\%$ false-positive rate on the smaller failing pool generates only $0.154 \times 0.14 = 2.2\%$ false passes—netting $-4.6\text{ pp}$ downward bias in $p_{\text{obs}}$. Second, notice that **judge calibration variance** ($0.000527$) dominates production sampling variance ($0.000080$); expanding $N_{\text{prod}}$ to $100{,}000$ barely narrows the CI unless you also expand the human calibration set.

   Conversely, if raw $p_{\text{obs}} = 0.93$, $\hat{\theta} = \frac{0.93 - 0.14}{0.78} = \mathbf{1.013 \to 1.00}$ (clipped). Reporting raw $p_{\text{obs}}$ without calibration and prevalence correction systematically misstates true failure rates.

## 4. Minimal Code Pattern

```python
from __future__ import annotations

import math
from typing import Any, Callable, Literal
from pydantic import BaseModel


class JudgeVerdict(BaseModel):
    reasoning: str                # MUST precede verdict so CoT informs classification
    verdict: Literal["PASS", "FAIL"]


def pairwise_with_position_swap(judge_pair_fn: Callable[[str, str, str], str],
                                query: str, ans_a: str, ans_b: str) -> str:
    """Eliminate position bias by requiring win consistency across both orderings."""
    r1 = judge_pair_fn(query, ans_a, ans_b)  # returns "FIRST" | "SECOND" | "TIE"
    r2 = judge_pair_fn(query, ans_b, ans_a)
    if r1 == "FIRST" and r2 == "SECOND":
        return "A"
    if r1 == "SECOND" and r2 == "FIRST":
        return "B"
    return "TIE"


def calibrate_and_correct(
    human: list[int],
    judge: list[int],
    p_obs: float,
    n_prod: int = 1000,
    z: float = 1.96,
) -> dict[str, Any]:
    """Compute TPR, TNR, Cohen's kappa, and Rogan-Gladen (theta_hat, ci_low, ci_high)."""
    tp = sum(1 for h, j in zip(human, judge) if h == 1 and j == 1)
    fn = sum(1 for h, j in zip(human, judge) if h == 1 and j == 0)
    tn = sum(1 for h, j in zip(human, judge) if h == 0 and j == 0)
    fp = sum(1 for h, j in zip(human, judge) if h == 0 and j == 1)

    n_cal_1 = max(1, tp + fn)
    n_cal_0 = max(1, tn + fp)
    tpr = tp / n_cal_1
    tnr = tn / n_cal_0
    n = len(human)
    po = (tp + tn) / n
    pe = ((tp + fp) / n) * ((tp + fn) / n) + ((tn + fn) / n) * ((tn + fp) / n)
    kappa = (po - pe) / max(1e-9, 1.0 - pe)

    youden_j = tpr + tnr - 1.0
    if youden_j <= 0:
        raise ValueError(f"Uninformative judge (TPR+TNR-1 = {youden_j:.3f} <= 0)")
    theta_hat = max(0.0, min(1.0, (p_obs - (1.0 - tnr)) / youden_j))

    # Propagate production sampling variance + calibration TPR/TNR uncertainty
    var_prod = p_obs * (1.0 - p_obs) / max(1, n_prod)
    var_tpr = (theta_hat ** 2) * tpr * (1.0 - tpr) / n_cal_1
    var_tnr = ((1.0 - theta_hat) ** 2) * tnr * (1.0 - tnr) / n_cal_0
    se_theta = math.sqrt(var_prod + var_tpr + var_tnr) / youden_j
    ci_low = max(0.0, theta_hat - z * se_theta)
    ci_high = min(1.0, theta_hat + z * se_theta)

    return {
        "tpr": round(tpr, 4),
        "tnr": round(tnr, 4),
        "kappa": round(kappa, 4),
        "p_obs": round(p_obs, 4),
        "theta_corrected": round(theta_hat, 4),
        "se": round(se_theta, 4),
        "theta_ci": (round(theta_hat, 4), round(ci_low, 4), round(ci_high, 4)),
    }
```

## 5. Failure Modes, Tradeoffs & Production Reality

| Failure Mode | What Breaks First | Root Cause | Mitigation |
|---|---|---|---|
| **Rubber-stamp judge ($\text{TNR} \approx 0$)** | $95\%$ accuracy on calibration set, misses all bugs | Imbalanced dataset + vague PASS prompt | Measure **TPR & TNR separately** + **Cohen's $\kappa \ge 0.6$** |
| **Position bias in A/B comparisons** | Winner flips depending on prompt order | LLMs favor Option A (primacy) or B (recency) | Run **position swap** `(A,B)` & `(B,A)`; keep only consistent wins |
| **Verbosity / Markdown bias** | Concise accurate answers lose to padded fluff | Judge conflates length/bullet lists with quality | Penalize padding in rubric; strip/normalize styling before judging |
| **Self-preference bias** | Model X rates Model X outputs artificially high | Same model family shares style & probability priors | Use a **different model family** or 3-model judge panel |
| **Sycophancy to confident lies** | Judge accepts plausible fabricated numbers/dates | Judge lacks retrieved context or reference answer | Always pass retrieved chunks / reference facts; use claim-level verification |
| **Un-calibrated judge drift** | Online quality dashboard jumps overnight | Unpinned judge model or silent rubric tweak | Pin judge snapshot; recalibrate on any judge prompt, model, or product shift |

## 6. Interview Angles

**Q1 (Easy): Why should an LLM judge evaluate one binary criterion with reasoning before verdict, instead of asking for a 1–10 overall quality score?**
- **Answer:** Combined $1\text{--}10$ scores suffer from **scale compression** (most outputs cluster at $7\text{--}8$), low human inter-annotator agreement ($\kappa < 0.4$), and zero diagnostic clarity (you don't know *which* rule failed). Splitting into **one binary `PASS`/`FAIL` criterion per judge** maximizes $\kappa$ and yields actionable failure counts. Placing the `reasoning` field *before* `verdict` in structured JSON forces autoregressive Chain-of-Thought tokens to surface evidence before committing to the label.
- **Cross-questions to expect:** *When is pairwise judging better than pointwise binary?* (When comparing two candidate prompts/models on subtle style or helpfulness differences where absolute binary thresholds are hard to anchor—always paired with position swapping.)
- **Trap:** Putting `verdict` before `reasoning` in the JSON schema—because causal LLMs generate left-to-right, the model picks `PASS`/`FAIL` blindly and then hallucinates post-hoc rationalization.

**Q2 (Medium): Name 5 systematic biases of LLM judges and the concrete engineering mitigation for each.**
- **Answer:** (1) **Position bias:** swap `(A, B)` and `(B, A)`, count only consistent wins else `TIE`. (2) **Verbosity bias:** explicitly penalize padding/repetition in the rubric or control response length. (3) **Self-preference bias:** judge with a *different* model family than the generator (or a 3-model panel). (4) **Sycophancy to wrong claims:** always pass retrieved context / reference truth and decompose into claim-by-claim verification. (5) **Format/Markdown bias:** normalize formatting before judging or explicitly instruct the judge to ignore styling.
- **Cross-questions to expect:** *Is a 3-model judge panel always worth 3× the cost?* (No—use single calibrated strong judges in CI/online sampling and reserve panels for high-stakes release benchmarks or resolving borderline disagreements.)
- **Trap:** Assuming `temperature=0` eliminates judge bias—`temperature=0` only reduces sampling variance; systematic position, verbosity, and family biases remain at $100\%$ strength.

**Q3 (Hard): Your calibrated faithfulness judge has TPR = 0.90 and TNR = 0.80. In production, it reports an 85% raw pass rate. Estimate the true pass rate, and explain what happens if you forget prevalence correction when comparing two weeks.**
- **Answer:** Using Rogan–Gladen prevalence correction:
  $$\hat{\theta} = \frac{p_{\text{obs}} - (1 - \text{TNR})}{\text{TPR} + \text{TNR} - 1} = \frac{0.85 - 0.20}{0.90 + 0.80 - 1} = \frac{0.65}{0.70} = \mathbf{92.86\%}$$
  If you skip prevalence correction, two problems occur: (1) You misreport true failure rate as $15\%$ instead of $7.1\%$ (more than $2\times$ wrong). (2) Worse, every $1\text{ pp}$ real change in $\theta$ only moves $p_{\text{obs}}$ by Youden's $J = 0.70\text{ pp}$, compressing apparent regressions and improvements by $30\%$—and if you ever swap in a new judge with different `(TPR, TNR)` without correcting, your historical quality trendline jumps artificially even when the product didn't change!
- **Cross-questions to expect:** *What happens to variance when Youden's $J$ is small (e.g., TPR = 0.70, TNR = 0.50)?* ($J = 0.20$ inflates estimation standard error by $1/0.20 = 5\times$, making $\hat{\theta}$ too noisy to trust—which is why $\text{TPR}, \text{TNR} \ge 0.85$ and $\kappa \ge 0.6$ are prerequisites.)
- **Trap:** Claiming raw $p_{\text{obs}}$ equals true pass rate whenever $\text{TPR} = 0.90$, forgetting that false positives ($1 - \text{TNR}$) and false negatives ($1 - \text{TPR}$) cancel differently depending on the true base rate $\theta$.

## 7. Takeaways & Connections

- **Design tight judge prompts:** One binary criterion per judge, explicit PASS/FAIL rules, borderline examples, and `reasoning` before `verdict`.
- **De-bias deliberately:** Position-swap pairwise comparisons, use cross-family judges, penalize verbosity, and supply ground-truth context.
- **Calibrate before trusting:** Measure **TPR**, **TNR** ($\ge 0.85$), and **Cohen's $\kappa \ge 0.6$** on a held-out human-labeled split—and recalibrate on every judge or criteria change.
- **Correct observed pass rates:** Apply Rogan–Gladen prevalence correction $\hat{\theta} = \frac{p_{\text{obs}} - (1 - \text{TNR})}{\text{TPR} + \text{TNR} - 1}$ to translate judge scores into true failure estimates.

**Next & Related:**
- [Eval-Driven Development](01-eval-driven-development.md)
- [Eval Datasets & Error Analysis](02-eval-datasets-and-error-analysis.md)
- [Eval Frameworks & Agent Benchmarks](04-eval-frameworks-and-agent-benchmarks.md)
- [Online Evaluation & Experimentation](05-online-evaluation-and-experimentation.md)
