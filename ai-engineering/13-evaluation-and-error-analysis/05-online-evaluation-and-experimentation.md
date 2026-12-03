---
module: "13 — Evaluation & Error Analysis"
topic: "Online Evaluation & Experimentation"
subtopic: "Implicit/Explicit Signals, Online Judge Sampling, A/B Guardrails, Drift & Data Flywheel"
prerequisites: ["13-evaluation-and-error-analysis/03-llm-as-a-judge-and-calibration.md", "12-ai-architecture-and-llmops/06-observability-tracing-and-incident-response.md"]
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
2. **Cache contamination:** Key L1/L2 caches on `experiment_arm` (or `release_id`); otherwise Treatment reads Control's cached answers and dilutes the treatment effect toward zero.
3. **Proxy hacking:** Longer, friendlier answers often boost thumbs-up while *hurting* actual task resolution or raising cost. Always anchor decisions on the primary outcome metric + guardrails.
4. **Novelty effects & low-traffic alternatives:** Run for at least $1\text{--}2$ full weekly cycles; when traffic is too low for a split A/B test, use **interleaving** (for search/retrieval ranking) or **paired offline judge comparisons** on live logs.

## 3. Worked Numerical Example

Suppose a support assistant currently resolves $\bar{p} = 60\%$ of tickets without human escalation ($0.60$). We want to run an A/B test on a new RAG reranker + prompt expected to lift resolution by $\Delta = +3.0\text{ pp}$ ($60\% \to 63\%$) at $\alpha = 0.05$, $80\%$ power, with traffic $= 2{,}000$ unique users/day ($1{,}000$ per arm).

1. **Required Sample Size per Arm:**
   $$n_{\text{per arm}} \approx \frac{15.7 \times 0.60 \times 0.40}{(0.03)^2} = \frac{3.768}{0.0009} = \mathbf{4{,}187\text{ users per arm}}$$
   At $1{,}000$ users/arm/day, the test requires at least $4.2\text{ days}$ for statistical power—so we pre-register a **$7$-day (full weekly cycle) or $14$-day** runtime ($7{,}000$ users/arm) without peeking.

2. **Evaluating Results + Guardrails after 7 Days ($n = 7{,}000$ per arm):**
   - Control: $4{,}200 / 7{,}000 = 60.0\%$ resolved; Cost $= \$0.012/\text{req}$; p95 latency $= 2.1\text{ s}$; Escalation $= 40.0\%$.
   - Treatment: $4{,}445 / 7{,}000 = 63.5\%$ resolved ($\Delta = +3.5\text{ pp}$); Cost $= \$0.026/\text{req}$ (**$+117\%$**); p95 latency $= 4.8\text{ s}$ (**$+129\%$**).
   - **Primary z-test:**
     $$\text{SE} = \sqrt{0.6175(0.3825)\left(\frac{1}{7000} + \frac{1}{7000}\right)} = 0.00821 \implies z = \frac{0.035}{0.00821} = \mathbf{4.26} \;(p < 10^{-4})$$
   - **Guardrail decision:** Even though primary resolution won decisively ($+3.5\text{ pp}, p < 10^{-4}$), cost ($+117\%$) and p95 latency ($4.8\text{ s} > 3.0\text{ s}$ guardrail) **breached hard guardrails**. **Do not ship blindly**—either optimize the reranker ($k=20 \to 10$, cache embeddings) or cascade so unit economics hold before full rollout.

## 4. Minimal Code Pattern

```python
import hashlib
import math


def assign_ab_arm(user_id: str, exp_id: str, treat_pct: float = 0.5) -> str:
    """Sticky user-level assignment; never randomize per-request in chat."""
    h = int(hashlib.sha256(f"{exp_id}:{user_id}".encode()).hexdigest(), 16) % 10_000
    return "treatment" if h < int(treat_pct * 10_000) else "control"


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
- [CI/CD, Rollouts & Prompt Lifecycle](../12-ai-architecture-and-llmops/05-cicd-rollouts-and-prompt-lifecycle.md)
- [Observability, Tracing & Incident Response](../12-ai-architecture-and-llmops/06-observability-tracing-and-incident-response.md)
