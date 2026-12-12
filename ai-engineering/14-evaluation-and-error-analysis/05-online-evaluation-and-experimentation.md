---
module: "14 — Evaluation & Error Analysis"
topic: "Online Evaluation & Experimentation"
subtopic: "Implicit/Explicit Signals, Online Judge Sampling, A/B Guardrails, Drift & Data Flywheel"
prerequisites: ["14-evaluation-and-error-analysis/03-llm-as-a-judge-and-calibration.md", "13-ai-architecture-and-llmops/06-observability-tracing-and-incident-response.md"]
difficulty: intermediate
tags: ["online-eval", "ab-testing", "implicit-feedback", "guardrail-metrics", "interleaving", "drift", "data-flywheel"]
status: unread
---

# Online Evaluation & Experimentation

```mermaid
flowchart LR
    TRAF["Live User Traffic (Sticky Release Assignment)"] --> SIG["Signals (Implicit Edits/Retries + Explicit + Outcomes)"]
    TRAF --> DET["100% Cheap Code Checks (Schema, Refusal, PII)"]
    TRAF --> SAMP["1-10% Sampled Online LLM Judge"]
    SIG & DET & SAMP --> AB["A/B Analysis (Primary Metric + Guardrail Metrics)"]
    SAMP & SIG -->|"Low Score / Negative Feedback"| RQ["Human Review Queue"]
    RQ -->|"Labeled & PII-Scrubbed"| GS["Golden Eval Set + DPO/Few-Shot Store"]
    GS -->|"Next Iteration"| TRAF
```

## 1. The Problem & Intuition

Offline evals only measure performance on the inputs you anticipated yesterday. Production immediately surfaces novel user phrasing, code-switching, messy PDFs, shifting knowledge bases, and silent provider updates—and offline evals cannot tell you whether a "better" answer actually improves **user behavior** or business outcomes.

Explicit feedback (thumbs up/down) is too sparse ($<1\text{--}5\%$ of sessions) and heavily skewed toward extreme complaints. Closing the production loop requires combining **high-volume implicit feedback** (user edits, copy/accept rates, regenerations, human escalations, abandonment), **100% deterministic checks + 1–10% sampled online LLM judges**, **rigorous A/B experimentation with hard guardrail metrics**, and a disciplined **feedback-to-eval-set flywheel** that continuously turns live failures into permanent regression tests.

## 2. First-Principles Mechanics & Math

### Feedback Signal Taxonomy

| Signal | Category | Coverage | Diagnostic Interpretation & Caveat |
|---|---|---|---|
| **Thumbs up/down + reason tag** | Explicit | $1\text{--}5\%$ | Direct, high-precision if paired with reason chips (`wrong`, `outdated`, `unsafe`); skews negative |
| **Acceptance / Copy / Insert** | Implicit (+) | High | Strong proxy for drafting/coding assistants (e.g., Copilot acceptance); *accept $\ne$ factually verified* |
| **Normalized Edit Distance** | Implicit (graduated) | High | $\text{NED} = \frac{\text{Levenshtein}(y_{\text{AI}}, y_{\text{final}})}{\max(|y_{\text{AI}}|, |y_{\text{final}}|)}$ measures exact post-edit effort |
| **Regenerate / Retry / Rephrase** | Implicit (-) | High | Immediate dissatisfaction signal; distinguish exploration from failure via subsequent accept/abandon |
| **Human Escalation / Abandonment** | Outcome (-) | $100\%$ | Direct business cost; confounded by query difficulty unless randomized |
| **Ticket Resolved / No Reopen** | Outcome (+) | $100\%$ | True north-star metric; delayed ($24\text{--}72\text{ h}$) |

### Online Judge Sampling & Continuous Drift Monitoring

Running an LLM judge on $100\%$ of live traffic doubles inference spend. Instead:
1. **Run deterministic assertions on $100\%$:** Schema validity, refusal rate, citation presence, output length, PII regexes ($\sim\$0$).
2. **Sample $s \in [0.01, 0.10]$ of traces for asynchronous LLM judging** (oversampling new releases, critical slices, and $100\%$ of negative-feedback/escalated sessions). Apply Rogan–Gladen prevalence correction ($\hat{\theta}$) when tracking true pass rates across time.
3. **Monitor 4 types of drift:**
   - *Input drift:* Embedding centroid / topic-cluster shifts in live queries.
   - *Model drift:* Unexpected shifts on nightly fixed-set runs (caught early by pinning snapshots).
   - *Knowledge drift:* Rising no-result / low-retrieval-score rates as docs change.
   - *Behavior drift:* Users adapting phrasing or gaming limits over time.

### A/B Experimentation with Guardrail Metrics

An LLM A/B test compares **Treatment** vs. **Control** on:
- **One Primary Success Metric** (e.g., ticket resolution without human reopen, code acceptance rate).
- **Hard Guardrail Metrics** (p95 latency, cost/request, safety violation rate, refusal rate, error rate, escalation rate): **any significant regression blocks shipping**, even if the primary metric wins.

**Sample Size Power Calculation (Two-Proportion Test):** To detect a minimum detectable effect $\Delta = p_T - p_C$ with significance $\alpha = 0.05$ ($z_{\alpha/2} = 1.96$) and power $1 - \beta = 0.80$ ($z_\beta = 0.84$) around baseline rate $\bar{p}$:

$$n_{\text{per arm}} \approx \frac{2\,(z_{\alpha/2} + z_\beta)^2\,\bar{p}(1 - \bar{p})}{\Delta^2} \approx \frac{15.7\,\bar{p}(1 - \bar{p})}{\Delta^2}$$

**AI-Specific Experimentation Pitfalls:**
1. **Unit of randomization:** Randomize by **user** (or account) with sticky hashing, *never* per request—otherwise one user sees two different assistant personas mid-conversation.
2. **Sample Ratio Mismatch (SRM):** Before reading any lift, check whether observed arm counts $(O_1, \dots, O_m)$ match expected traffic weights $(r_1, \dots, r_m)$ using Pearson's goodness-of-fit test:
   $$\chi^2_{\text{SRM}} = \sum_{i=1}^{m} \frac{(O_i - E_i)^2}{E_i}, \qquad E_i = N \cdot \frac{r_i}{\sum_j r_j}$$
   If $p < 0.001$ (for $50/50$, $\chi^2 > 10.83$), **stop and debug telemetry**: a broken hash, asymmetric latency timeouts dropping Treatment logs, or bot traffic is biasing the arms.
3. **Cache contamination:** Key L1/L2 caches on `experiment_arm` (or `release_id`); otherwise Treatment reads Control's cached answers and dilutes the treatment effect toward zero.
4. **Proxy hacking:** Longer, friendlier answers often boost thumbs-up while *hurting* actual task resolution or raising cost. Always anchor decisions on the primary outcome metric + guardrails.
5. **Novelty effects & Team-Draft Interleaving for low traffic:** Run split tests for at least $1\text{--}2$ full weekly cycles. When traffic is too low for a split A/B test on RAG/search ranking, use **Team-Draft Interleaving** (Radlinski et al.): blend top-$k$ documents from Ranker A and Ranker B into one ranked list via round-by-round coin flips while tracking which ranker "drafted" each document, then score clicks per session ($\Delta_{\text{pref}} = \frac{\text{wins}_A - \text{wins}_B}{\text{wins}_A + \text{wins}_B}$). Because every query compares both rankers on the same user, interleaving requires $\sim 10\times$ fewer sessions than split A/B testing.

## 3. Worked Numerical Example

Suppose a support assistant currently resolves $\bar{p} = 60\%$ of tickets without human escalation ($0.60$). We want to run an A/B test on a new RAG reranker + prompt expected to lift resolution by $\Delta = +3.0\text{ pp}$ ($60\% \to 63\%$) at $\alpha = 0.05$, $80\%$ power, with traffic $= 2{,}000$ unique users/day ($1{,}000$ per arm).

1. **Required Sample Size per Arm:**
   $$n_{\text{per arm}} \approx \frac{15.7 \times 0.60 \times 0.40}{(0.03)^2} = \frac{3.768}{0.0009} = \mathbf{4{,}187\text{ users per arm}}$$
   At $1{,}000$ users/arm/day, the test requires at least $4.2\text{ days}$ for statistical power—so we pre-register a **$7$-day (full weekly cycle) or $14$-day** runtime ($7{,}000$ users/arm) without peeking.

2. **SRM Gate & Evaluating Results + Guardrails after 7 Days ($n = 7{,}000$ per arm):**
   - **SRM sanity check:** Suppose a logging bug dropped $500$ slow Treatment timeouts, yielding $O_{\text{ctrl}} = 7{,}250$ vs. $O_{\text{treat}} = 6{,}750$ against $E = 7{,}000$ each:
     $$\chi^2_{\text{SRM}} = \frac{(7250 - 7000)^2}{7000} + \frac{(6750 - 7000)^2}{7000} = \frac{125{,}000}{7000} = \mathbf{17.86} \quad (p = 2.38 \times 10^{-5} < 0.001)$$
     That SRM breach invalidates the test immediately. Assuming clean $7{,}000$ vs. $7{,}000$ ($\chi^2 = 0.0, p = 1.0$):
   - Control: $4{,}200 / 7{,}000 = 60.0\%$ resolved; Cost $= \$0.012/\text{req}$; p95 latency $= 2.1\text{ s}$; Escalation $= 40.0\%$.
   - Treatment: $4{,}445 / 7{,}000 = 63.5\%$ resolved ($\Delta = +3.5\text{ pp}$); Cost $= \$0.026/\text{req}$ (**$+117\%$**); p95 latency $= 4.8\text{ s}$ (**$+129\%$**).
   - **Primary z-test:**
     $$\text{SE} = \sqrt{0.6175(0.3825)\left(\frac{1}{7000} + \frac{1}{7000}\right)} = 0.00821 \implies z = \frac{0.035}{0.00821} = \mathbf{4.26} \;(p < 10^{-4})$$
   - **Guardrail decision:** Even though primary resolution won decisively ($+3.5\text{ pp}, p < 10^{-4}$), cost ($+117\%$) and p95 latency ($4.8\text{ s} > 3.0\text{ s}$ guardrail) **breached hard guardrails**. **Do not ship blindly**—either optimize the reranker ($k=20 \to 10$, cache embeddings) or cascade so unit economics hold before full rollout.

3. **Team-Draft Interleaving (Low-Traffic RAG Reranker Check):**
   Over $300$ enterprise search sessions comparing New Reranker ($B$) vs. Baseline ($A$), $120$ sessions had ties ($c_A = c_B$), $114$ sessions favored $B$ ($c_B > c_A$), and $66$ favored $A$ ($c_A > c_B$):
   - Net preference for $B$: $\Delta_{\text{pref}} = \frac{114 - 66}{114 + 66} = \frac{48}{180} = \mathbf{+26.7\%}$, with sign-test $z = \frac{114 - 90}{\sqrt{180 \times 0.25}} = \frac{24}{6.708} = \mathbf{3.58}$ ($p < 0.0004$)—decisive signal in $300$ sessions instead of $8{,}374$ users!

## 4. Minimal Code Pattern

```python
from __future__ import annotations

import hashlib
import math
import random


def assign_ab_arm(user_id: str, exp_id: str, treat_pct: float = 0.5) -> str:
    """Sticky user-level assignment; never randomize per-request in chat."""
    h = int(hashlib.sha256(f"{exp_id}:{user_id}".encode()).hexdigest(), 16) % 10_000
    return "treatment" if h < int(treat_pct * 10_000) else "control"


def _chi2_sf(x: float, df: int) -> float:
    """Survival function P(Chi2_df >= x) using stdlib math only."""
    if x <= 0.0:
        return 1.0
    if df == 1:
        return math.erfc(math.sqrt(x / 2.0))
    if df == 2:
        return math.exp(-x / 2.0)
    a, z = df / 2.0, x / 2.0
    if z < a + 1.0:
        ap, term, total = a, 1.0 / a, 1.0 / a
        for _ in range(200):
            ap += 1.0
            term *= z / ap
            total += term
            if abs(term) < abs(total) * 1e-12:
                break
        return max(0.0, min(1.0, 1.0 - total * math.exp(-z + a * math.log(z) - math.lgamma(a))))
    b, c, d = z + 1.0 - a, 1e30, 1.0 / (z + 1.0 - a)
    h = d
    for i in range(1, 200):
        an = -i * (i - a)
        b += 2.0
        d = 1.0 / max(1e-30, an * d + b) if abs(an * d + b) < 1e-30 else 1.0 / (an * d + b)
        c = b + an / c if abs(b + an / c) >= 1e-30 else 1e-30
        delta = d * c
        h *= delta
        if abs(delta - 1.0) < 1e-12:
            break
    return max(0.0, min(1.0, math.exp(-z + a * math.log(z) - math.lgamma(a)) * h))


def check_srm_chi2(observed: list[int], expected_ratios: list[float], alpha: float = 0.001) -> dict:
    """Detect Sample Ratio Mismatch before interpreting A/B lifts."""
    assert len(observed) == len(expected_ratios) and len(observed) >= 2
    total_obs = sum(observed)
    total_ratio = sum(expected_ratios)
    assert total_obs > 0 and total_ratio > 0
    expected = [total_obs * (r / total_ratio) for r in expected_ratios]
    chi2 = sum(((o - e) ** 2) / e for o, e in zip(observed, expected))
    df = len(observed) - 1
    p_val = _chi2_sf(chi2, df)
    return {"chi2": round(chi2, 4), "df": df, "p_value": p_val, "srm_detected": p_val < alpha}


def team_draft_interleave(
    ranker_a: list[str], ranker_b: list[str], k: int = 10, seed: int | None = None
) -> tuple[list[str], dict[str, str]]:
    """Team-Draft Interleaving (Radlinski et al.) returning (merged_docs, doc_id -> 'A'|'B')."""
    rng = random.Random(seed)
    idx_a, idx_b = 0, 0
    merged: list[str] = []
    seen: set[str] = set()
    attribution: dict[str, str] = {}

    def _next_unseen(ranker: list[str], idx: int) -> tuple[str | None, int]:
        while idx < len(ranker) and ranker[idx] in seen:
            idx += 1
        return (ranker[idx], idx + 1) if idx < len(ranker) else (None, idx)

    while len(merged) < k and (idx_a < len(ranker_a) or idx_b < len(ranker_b)):
        order = ("A", "B") if rng.random() < 0.5 else ("B", "A")
        for team in order:
            if len(merged) >= k:
                break
            if team == "A":
                doc, idx_a = _next_unseen(ranker_a, idx_a)
            else:
                doc, idx_b = _next_unseen(ranker_b, idx_b)
            if doc is not None:
                seen.add(doc)
                merged.append(doc)
                attribution[doc] = team
    return merged, attribution


def score_interleaved_preference(sessions: list[tuple[dict[str, str], set[str]]]) -> dict:
    """Aggregate (attribution_map, clicked_doc_ids) across interleaved sessions."""
    wins_a = wins_b = ties = 0
    for attribution, clicked in sessions:
        clicks_a = sum(1 for doc in clicked if attribution.get(doc) == "A")
        clicks_b = sum(1 for doc in clicked if attribution.get(doc) == "B")
        if clicks_a > clicks_b:
            wins_a += 1
        elif clicks_b > clicks_a:
            wins_b += 1
        else:
            ties += 1
    decisive = wins_a + wins_b
    net_pref = (wins_a - wins_b) / decisive if decisive else 0.0
    z_stat = (wins_a - 0.5 * decisive) / math.sqrt(0.25 * decisive) if decisive else 0.0
    return {
        "wins_a": wins_a,
        "wins_b": wins_b,
        "ties": ties,
        "net_pref_a": round(net_pref, 4),
        "z_stat": round(z_stat, 3),
    }


def normalized_edit_distance(ai_draft: str, user_final: str) -> float:
    """Implicit feedback signal: 0.0 = accepted verbatim, 1.0 = completely rewritten."""
    a, b = ai_draft, user_final
    if not a and not b:
        return 0.0
    dp = list(range(len(b) + 1))
    for i, ca in enumerate(a, 1):
        prev, dp[0] = dp[0], i
        for j, cb in enumerate(b, 1):
            cost = 0 if ca == cb else 1
            prev, dp[j] = dp[j], min(dp[j] + 1, dp[j - 1] + 1, prev + cost)
    return dp[-1] / max(len(a), len(b))


def evaluate_ab_decision(ctrl_ok: int, ctrl_n: int, treat_ok: int, treat_n: int,
                       guardrails: dict[str, tuple[float, float]]) -> dict:
    """Two-proportion z-test gated by mandatory guardrail thresholds."""
    p_c, p_t = ctrl_ok / ctrl_n, treat_ok / treat_n
    p_pool = (ctrl_ok + treat_ok) / (ctrl_n + treat_n)
    se = math.sqrt(p_pool * (1.0 - p_pool) * (1.0 / ctrl_n + 1.0 / treat_n))
    z_stat = (p_t - p_c) / max(1e-9, se)

    breaches = [
        f"{name}: {val} > max {limit}"
        for name, (val, limit) in guardrails.items()
        if val > limit
    ]
    return {
        "lift": round(p_t - p_c, 4),
        "z_stat": round(z_stat, 3),
        "primary_win": z_stat >= 1.96 and (p_t > p_c),
        "guardrail_breaches": breaches,
        "ship": (z_stat >= 1.96 and p_t > p_c and len(breaches) == 0),
    }
```

## 5. Failure Modes, Tradeoffs & Production Reality

| Failure Mode | What Breaks First | Root Cause | Mitigation |
|---|---|---|---|
| **Shared cache across A/B arms** | Treatment shows $0$ effect (false negative) | L1/L2 cache key omits `experiment_arm` / `release_id` | Include `release_id` / `arm` in every cache key during experiments |
| **Per-request randomization in chat** | User experiences jarring style/quality flips | Hashing `request_id` instead of `user_id` | Always use sticky **`user_id`** (or account-level) assignment |
| **Peeking at p-values daily** | False-positive ships $> 25\%$ | Repeated significance testing without sequential correction | Pre-register sample size & duration ($\ge 1\text{--}2$ weeks) or use sequential testing |
| **Optimizing proxy over outcome** | Thumbs-up rises while task completion falls | Model produces flattering, verbose answers that miss the fix | Pair primary business outcome with **cost/latency/escalation guardrails** |
| **Poisoned data flywheel** | Model regresses on edge cases or leaks PII | Raw prod logs auto-added to golden/SFT sets without review | Gate flywheel via **human review queue + PII scrub + consent check** + dedup against held-out |
| **Unpinned model during A/B** | Both arms shift mid-week; results invalidated | Provider silently updates an unpinned alias | Pin identical or explicitly compared dated snapshots for Control & Treatment |

## 6. Interview Angles

**Q1 (Easy): Why are explicit thumbs-up/down ratings alone insufficient for online AI evaluation, and what implicit signals should you instrument from day one?**
- **Answer:** Explicit ratings typically appear on only $1\text{--}5\%$ of sessions and suffer heavy negative selection bias—most silent failures go unrated. From day one, log high-volume **implicit signals** tied to `trace_id` and `release_id`: **copy/accept/insert rate**, **normalized edit distance** between the AI draft and final user submission, **regenerate/retry rate**, **follow-up query rephrasing**, **abandonment**, and **human escalation / ticket reopen outcomes**. These are cheap to log at $100\%$ volume and impossible to backfill later.
- **Cross-questions to expect:** *Why can an implicit signal like "copy" or "short session" be ambiguous?* (A user might copy a snippet to paste into a bug report, or abandon quickly because they found their answer immediately—always correlate implicit proxies against true outcome metrics.)
- **Trap:** Treating "0% thumbs-down" as "100% quality"—users who hit a bad answer often simply close the tab or escalate to a human without clicking thumbs-down.

**Q2 (Medium): You are A/B testing a new RAG prompt. List 4 AI-specific pitfalls that invalidate standard web A/B tests and how you prevent each.**
- **Answer:** (1) **Shared cache contamination:** Control and Treatment hit the same L1/L2 cache $\to$ include `arm`/`release_id` in cache keys. (2) **Mid-conversation arm flipping:** per-request randomization breaks multi-turn coherence $\to$ sticky `user_id` hashing. (3) **Non-stationary provider updates:** provider silently updates an unpinned model alias mid-test $\to$ pin dated snapshots. (4) **Shared-resource interference (agents):** Treatment and Control agents modifying shared inventory/ticket queues affect each other $\to$ cluster/account-level randomization or switchback designs.
- **Cross-questions to expect:** *What if you don't have enough traffic (e.g., 50 enterprise queries/day) for a 2-week split A/B test?* (Use **interleaving** for retrieval ranking comparisons, or run **paired shadow evaluation** where both models answer the same live inputs and a calibrated pairwise judge with position swapping scores the diffs.)
- **Trap:** Celebrating a $+4\%$ lift in user engagement/session length on a support bot—longer chats in customer support usually mean the bot is failing to resolve the issue quickly!

**Q3 (Hard): Design the end-to-end "feedback-to-eval-set flywheel" for a production enterprise AI product without causing PII leaks, eval contamination, or criteria drift.**
- **Answer:** (1) **Capture & Link:** Instrument every request with `trace_id`, `release_id`, implicit signals (edits, retries, escalations), $100\%$ code checks, and $1\text{--}5\%$ sampled calibrated judge scores. (2) **Prioritized Review Queue:** Route low judge scores, high edit-distance sessions, and explicit thumbs-down/unsafe flags into a human review queue, gated by user consent/retention policy. (3) **Pre-Persistence Scrub & Label:** Strip PII/secrets *before* traces enter the review/dataset store; domain experts label root failure modes (open/axial coding) using a versioned binary labeling guide. (4) **Split & Isolation:** Route newly verified cases into the **Golden Regression** (CI gate) or **Held-Out** split—strictly blocking them from entering few-shot prompt pools or fine-tuning datasets (preventing contamination). (5) **Audit & Erasure:** Track provenance (`source_trace_id`, `user_hash`) so GDPR/DPDP deletion requests propagate through logs, semantic caches, *and* eval datasets.
- **Cross-questions to expect:** *How do you keep the Golden set from growing unboundedly slow over time?* (Cap CI smoke/golden size by retiring obsolete intents, deduplicating semantically near-identical failures, and keeping rare critical slices stratified.)
- **Trap:** Automatically promoting raw thumbs-down traces into the CI golden set or fine-tuning data without human labeling—many user complaints are ambiguous, adversarial, or out-of-scope, which corrupts your ground truth.

## 7. Takeaways & Connections

- **Measure real user behavior:** Pair sparse explicit feedback with $100\%$ implicit signals (edit distance, retries, accepts, escalations) and $1\text{--}10\%$ sampled calibrated online judges.
- **Experiment with discipline:** Randomize by sticky `user_id`, isolate caches by arm, pin model snapshots, and gate every primary metric win behind hard latency/cost/safety guardrails.
- **Watch all four drift axes:** Input, model, knowledge, and user behavior drift continuously after launch.
- **Close the flywheel safely:** Turn flagged production traces through human review and PII scrubbing into permanent golden regression cases without contaminating training or few-shot data.

**Next & Related:**
- [Eval-Driven Development](01-eval-driven-development.md)
- [Eval Datasets & Error Analysis](02-eval-datasets-and-error-analysis.md)
- [LLM-as-a-Judge & Calibration](03-llm-as-a-judge-and-calibration.md)
- [CI/CD, Rollouts & Prompt Lifecycle](../13-ai-architecture-and-llmops/05-cicd-rollouts-and-prompt-lifecycle.md)
- [Observability, Tracing & Incident Response](../13-ai-architecture-and-llmops/06-observability-tracing-and-incident-response.md)
