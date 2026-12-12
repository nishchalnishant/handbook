---
module: "13 — AI Architecture & LLMOps"
topic: "CI/CD, Rollouts & Prompt Lifecycle"
subtopic: "Immutable Releases, Per-Example Eval Gates, Progressive Rollouts & Provider Drift"
prerequisites: ["03-prompt-and-context-engineering/04-prompt-versioning-and-pipelines.md", "13-ai-architecture-and-llmops/01-ai-application-architecture-and-gateway.md"]
difficulty: intermediate
tags: ["cicd", "prompt-versioning", "eval-gates", "canary", "shadow", "ab-testing", "drift", "rollback"]
status: unread
---

# CI/CD, Rollouts & Prompt Lifecycle

```mermaid
flowchart LR
    CHG["Change (Code / Prompt / Model / Index / Policy)"] --> MAN["Immutable Release Manifest (release_id)"]
    MAN --> CI1["Fast Checks (Lint + Mocked LLM Contracts)"]
    CI1 --> CI2["Eval Gate (Per-Example Diffs + Slice Bounds + Hard Blockers)"]
    CI2 -->|"Pass"| SH["Shadow (0% User Impact, 2x Cost)"]
    CI2 -->|"Fail"| BLK["Block Merge + Post Flip Report"]
    SH -->|"Diff OK"| CAN["Canary (1-5% Sticky Users + Auto-Rollback)"]
    CAN --> AB["A/B Experiment (Primary + Guardrails)"]
    AB -->|"Ship"| PROD["100% Production + Nightly Drift Cron"]
    PROD -.->|"Silent Provider Drift / Incident"| RB["Instant Flag Rollback (< 5 s)"]
```

## 1. The Problem & Intuition

In traditional software, production behavior changes only when application code or configuration changes. In AI systems, behavior changes across **five independent axes**: application code, prompts/few-shot examples, model snapshot + decoding params (`temperature`, `reasoning_effort`), retrieval pipeline/index data, and safety guardrails—**plus a sixth hidden axis**: a hosted provider silently updating weights or quantization behind an unpinned model alias (`gpt-4o-latest`).

Because AI outputs are probabilistic, two classic deployment mistakes cause production regressions:
1. **Prompt edits bypassing CI/CD:** Editing a prompt directly in a hosted dashboard without version pinning or eval gates makes incidents impossible to bisect or roll back cleanly.
2. **Gating on aggregate averages alone:** If a prompt change raises average faithfulness from $0.91 \to 0.92$ while breaking $8\%$ of legal-intent queries, the aggregate score looks green while a critical slice silently collapses.

Reliable LLMOps treats `(code_sha, prompt_version, model_snapshot, index_version, policy_version)` as a single **immutable release manifest**, gates PRs with **per-example diffing and slice bounds**, ships via **shadow $\to$ canary $\to$ A/B**, and defends against silent drift with pinned snapshots and nightly fixed-set evals.

## 2. First-Principles Mechanics & Math

### The Immutable Release Tuple

Every request log and trace must record an immutable release identifier $R$:

$$R = \big(\text{git\_sha},\; \text{prompt\_hash},\; \text{model\_snapshot},\; \text{decoding\_cfg},\; \text{index\_version},\; \text{guardrail\_version}\big)$$

Prompts may be authored in Git (code review, single PR workflow) or a Prompt Registry (Langfuse, LangSmith, Braintrust), **never fetched as mutable `latest` in production**: CI exports pinned, content-hashed prompt versions into the release manifest.

### Per-Example Eval Gating & Statistical Significance

Rather than comparing a candidate release $R_{\text{cand}}$ against a static absolute score, evaluate it **paired** against the active production baseline $R_{\text{base}}$ on the same golden dataset $\mathcal{D}$ partitioned into tag slices $\{S_1, \dots, S_K\}$:

- **Hard blockers (zero tolerance):** Safety violations $= 0$, PII leaks $= 0$, critical schema validity $\ge 0.995$.
- **Per-example flip matrix:** Count $(n_{01}, n_{10})$ where $n_{01}$ = baseline fail $\to$ candidate pass, and $n_{10}$ = baseline pass $\to$ candidate fail (**regressions**). Even if net gain $\Delta = (n_{01} - n_{10})/|\mathcal{D}| > 0$, large $n_{10}$ flags hidden regressions for manual inspection.
- **Slice-level significance guard:** For each slice $S_k$, reject if candidate regresses beyond noise:

$$\bar{\delta}_k = \bar{y}_{\text{cand}, k} - \bar{y}_{\text{base}, k} < -\max\left(\epsilon_{\min},\; z_{\alpha/2} \cdot \text{SE}(\delta_k)\right)$$

where $\text{SE}(\delta_k) = \frac{\sigma_{\delta, k}}{\sqrt{|S_k|}}$ is computed from paired per-example differences $\delta_i = y_{\text{cand},i} - y_{\text{base},i}$ (which cancels per-item difficulty variance). With $|S_k| = 100$ binary cases and $p \approx 0.9$, $1.96\text{ SE}$ is roughly $\pm 6$ percentage points—so a $1\%$ delta on $100$ cases is pure sampling noise unless paired flips or larger $N$ ($300\text{--}500+$) confirm it.

### Progressive Delivery Ladder

1. **Shadow (Dark Launch):** Duplicate live requests asynchronously to $R_{\text{cand}}$; discard user-facing output, log latency/errors/judge diffs. Costs $2\times$ inference; **must mock or disable mutating tool calls** so shadow traffic never double-charges or emails users.
2. **Canary ($1\text{--}5\%$):** Serve live responses with **sticky user hashing** (`hash(exp + user_id) % 100 < pct`) so conversations never flip models mid-thread. Automated Canary Analysis (ACA) triggers instant feature-flag rollback if error rate, p95 TTFT, schema failure, fallback rate, or thumbs-down rate breaches control bounds.
3. **A/B Experiment ($10\text{--}50\%$):** Measure causal impact on primary product metrics (task resolution, acceptance) with cost/latency/safety guardrails.

### Silent Provider Drift Detection

Hosted APIs periodically update weights, system prompts, or serving quantization behind unpinned aliases. Pin dated snapshots (e.g., `claude-sonnet-4-20250514`, `gpt-4o-2024-11-20`) and run a **nightly fixed-set eval** (`temperature=0`, fixed seed) against production config; alert if per-slice pass rate shifts $> 2\text{ SE}$ or output length / refusal distribution drifts. For vector index upgrades (new embedding model), use **expand $\to$ migrate $\to$ contract**: build new index `kb_v43` in parallel, run retrieval recall gate, atomically swap alias `kb -> kb_v43`, and retain `kb_v42` for instant rollback.

## 3. Worked Numerical Example

Suppose a PR edits the RAG system prompt to make answers more concise. We run the paired golden gate ($N = 400$ cases across slices: `general` $n=250$, `billing` $n=100$, `legal_policy` $n=50$).

1. **Aggregate illusion:**
   - Baseline passes $360/400 = 90.0\%$; Candidate passes $366/400 = 91.5\%$ ($\Delta_{\text{agg}} = +1.5\%$). An aggregate-only gate says **SHIP**.
2. **Per-example flip inspection & slice breakdown:**
   - `general` ($n=250$): $225 \to 235$ ($+4.0\%$, $n_{01}=12, n_{10}=2$).
   - `billing` ($n=100$): $90 \to 91$ ($+1.0\%$).
   - `legal_policy` ($n=50$): $45/50$ ($90.0\%$) $\to$ $40/50$ ($80.0\%$), with $n_{01} = 1, n_{10} = 6$ (the concise instruction dropped mandatory disclaimer clauses!).
3. **Paired McNemar & SE Check on `legal_policy` (Why Small Slices Need Hard Policy Gates):**
   - Paired difference vector has $43$ zeros, $1$ gain ($+1$), $6$ regressions ($-1$).
   - Mean $\bar{\delta} = -5/50 = -0.10$ ($-10.0\text{ pp}$).
   - Sample SD of paired diffs $\approx \sqrt{\frac{1(1.1)^2 + 6(-0.9)^2 + 43(-0.1)^2}{49}} \approx 0.364$, so $\text{SE}(\delta) = 0.364 / \sqrt{50} \approx 0.0515$.
   - **Statistical power limit on small slices:** Notice that $\bar{\delta} = -0.10$ barely stays inside the $2\text{ SE}$ threshold ($-\max(0.02, 2 \times 0.0515) = -0.103$), **and** an exact two-sided McNemar binomial test on $(n_{01}=1, n_{10}=6)$ ($N_{\text{disc}} = 7$ discordant pairs) yields:
     $$p_{\text{exact}} = 2 \sum_{k=0}^{1} \binom{7}{k} 0.5^7 = \frac{2 \times (1 + 7)}{128} = \mathbf{0.125 > 0.05}$$
     So $(1, 6)$ **fails** a strict $\alpha = 0.05$ significance gate on sample size alone (whereas $(0, 8)$ discordant regressions gives $p = \frac{2}{256} = \mathbf{0.0078 < 0.05}$ and passes significance).
   - **Why the gate still blocks the PR:** Because the 6 regressions failed a **zero-tolerance hard policy check** (mandatory legal disclaimer dropped) and triggered the **$6:1$ flip-asymmetry audit**, the CI gate **blocks the PR** and posts the 6 `legal_policy` trace IDs directly for review—proving why critical small slices cannot rely solely on $p < 0.05$ gates.

## 4. Minimal Code Pattern

```python
from __future__ import annotations

from dataclasses import dataclass
import hashlib
import math


def mcnemar_exact_p(n01: int, n10: int) -> float:
    """Exact two-sided McNemar binomial p-value for paired discordant counts (n01, n10)."""
    n_disc = n01 + n10
    if n_disc == 0:
        return 1.0
    k = min(n01, n10)
    tail = sum(math.comb(n_disc, i) for i in range(k + 1))
    return min(1.0, 2.0 * tail / (2 ** n_disc))


@dataclass(frozen=True)
class ReleaseManifest:
    release_id: str
    git_sha: str
    prompt_id: str        # e.g., "answer_v14@a91f" (never "latest")
    model_snapshot: str   # e.g., "gpt-4o-2024-11-20"
    index_alias: str      # e.g., "kb_v43"


def sticky_variant(user_id: str, experiment: str, canary_pct: float) -> str:
    """Deterministic sticky routing so a user never flips prompts mid-conversation."""
    h = int(hashlib.sha256(f"{experiment}:{user_id}".encode()).hexdigest(), 16) % 10_000
    return "canary" if h < int(canary_pct * 100) else "control"


def evaluate_pr_gate(cases: list[dict], base_scores: dict[str, float],
                     cand_scores: dict[str, float], cand_meta: dict) -> dict:
    """Paired per-example + per-slice CI gate (never trust aggregates alone)."""
    blockers = []
    if cand_meta["safety_violations"] > 0:
        blockers.append(f"HARD_BLOCK: {cand_meta['safety_violations']} safety violations")
    if cand_meta["schema_valid_rate"] < 0.995:
        blockers.append(f"HARD_BLOCK: schema_valid_rate={cand_meta['schema_valid_rate']:.3f} < 0.995")
    if cand_meta["p95_latency_ms"] > 1.20 * cand_meta["base_p95_latency_ms"]:
        blockers.append("BLOCK: p95 latency regression > 20%")

    flips_regressed, flips_improved = [], []
    by_slice: dict[str, list[float]] = {}
    for c in cases:
        cid = c["id"]
        delta = cand_scores[cid] - base_scores[cid]
        if delta < -0.5:
            flips_regressed.append(cid)
        elif delta > 0.5:
            flips_improved.append(cid)
        for sl in c["slices"]:
            by_slice.setdefault(sl, []).append(delta)

    for sl, deltas in by_slice.items():
        n = len(deltas)
        mean_d = sum(deltas) / n
        var_d = sum((d - mean_d) ** 2 for d in deltas) / max(1, n - 1)
        se_d = math.sqrt(var_d / n)
        if mean_d < -max(0.02, 2.0 * se_d):
            blockers.append(f"SLICE_REGRESSION[{sl}]: delta={mean_d:+.3f} (2*SE={2*se_d:.3f})")

    return {
        "passed": len(blockers) == 0,
        "blockers": blockers,
        "regressed_ids": flips_regressed[:20],
        "improved_ids": flips_improved[:20],
    }
```

## 5. Failure Modes, Tradeoffs & Production Reality

| Failure Mode | What Breaks First | Root Cause | Mitigation |
|---|---|---|---|
| **Aggregate hides slice collapse** | One language, tenant, or high-risk intent breaks | PR gate checks only global mean pass rate | Gate on **per-slice paired deltas** and surface exact `pass -> fail` flip IDs on PR |
| **Shadow traffic mutates prod state** | Duplicate emails, orders, or DB writes | Shadow runner executes live write tools | Enforce `tools="dry_run"` / read-only sandbox for all shadow executions |
| **Mid-conversation variant flip** | Incoherent assistant tone or format shifts | Random per-request canary routing | Use **sticky `user_id` / `conversation_id` hashing** for canary and A/B splits |
| **Silent provider drift** | Quality/refusal rate shifts with zero deploys | Using unpinned alias (`gpt-4o`, `claude-sonnet`) | Pin dated model snapshots + run **nightly fixed-set drift eval** |
| **CI eval suite too slow / costly** | Engineers skip evals or disable CI gates | Running $5{,}000$ LLM-judged cases on every typo commit | Path-filter triggers (`prompts/**`, `retrieval/**`), run $50\text{--}200$ smoke set on PR, full suite pre-release, cache unchanged LLM calls |
| **Broken index rollback** | Outdated or broken RAG after embedding upgrade | Re-embedding vectors in-place inside live collection | Use **expand $\to$ migrate $\to$ contract** with versioned index aliases |

## 6. Interview Angles

**Q1 (Easy): Why are traditional unit tests insufficient for AI CI/CD, and what should an immutable AI release manifest contain?**
- **Answer:** Traditional unit tests verify deterministic code paths with mocked dependencies; they catch syntax, parsing, and retry logic bugs, but cannot detect whether a prompt tweak or retrieval change caused hallucinations, tone drift, or tool-selection errors. An immutable AI release manifest binds **every behavioral artifact** into one traceable ID logged on every request: `git_sha`, pinned `prompt_version` (hash), pinned `model_snapshot` (dated ID, never `latest`), decoding parameters, `index_version`, and `guardrail_version`.
- **Cross-questions to expect:** *How do you keep mocked-LLM unit tests useful?* (Use contract tests with deterministic fake streams to test tool-call parsing, timeouts, retries, and SSE disconnects in $< 5\text{ s}$ before spending money on live LLM evals.)
- **Trap:** Versioning prompts in an external UI registry where non-engineers edit `prod` live without triggering CI evals or bumping a release ID.

**Q2 (Medium): A candidate prompt improves overall golden-set pass rate from 88% to 91%, yet you recommend blocking the release. Walk through why and how you design the CI gate.**
- **Answer:** An aggregate average can rise while a critical sub-slice collapses (Simpson's paradox / slice masking). A production CI gate must: (1) run **paired** comparisons against the live baseline on the exact same test set, (2) enforce **zero-tolerance hard blockers** (safety, PII, schema validity $\ge 99.5\%$), (3) check **per-slice deltas** against paired standard errors ($-\max(0.02, 2\text{ SE})$), and (4) report **per-example flips** (`pass -> fail` vs. `fail -> pass`) directly on the PR so engineers review every regression before merging.
- **Cross-questions to expect:** *How do you handle LLM non-determinism in CI gates?* (Use `temperature=0` + seed where supported, or run $k=3$ repeats on borderline cases and gate with confidence intervals so $\pm 1\%$ noise doesn't cause flaky builds.)
- **Trap:** Using a fixed static threshold (e.g., "pass if score $\ge 0.85$") instead of comparing paired deltas against the current production baseline.

**Q3 (Hard): Design a zero-downtime migration to a new embedding model and chunking strategy in a live multi-tenant RAG system.**
- **Answer:** Never overwrite vectors in-place—query embeddings and stored chunk embeddings must come from the same vector space. Use **expand $\to$ migrate $\to$ contract**: (1) *Expand*: provision a new versioned index (`kb_v2`) alongside `kb_v1` while dual-writing CDC updates to both. (2) *Migrate*: backfill chunks into `kb_v2` using content hashes, run an offline retrieval + end-to-end RAG eval gate (`recall@10`, faithfulness) comparing `kb_v2` vs. `kb_v1`, then run shadow traffic on `kb_v2`. (3) *Cutover*: atomically flip the alias `kb -> kb_v2` (paired with the new query embedder config in the release manifest) and run canary monitoring. (4) *Contract*: keep `kb_v1` warm for $24\text{--}72\text{ h}$ for instant alias rollback before decommissioning.
- **Cross-questions to expect:** *What if you use semantic caching alongside this migration?* (Include `kb_version` / `index_version` in the exact and semantic cache keys so cached answers from `kb_v1` don't pollute `kb_v2` or break rollback.)
- **Trap:** Updating the query embedding model in the API deployment before the vector backfill finishes—causing mismatched vector spaces and instant retrieval collapse.

## 7. Takeaways & Connections

- **Version everything that changes behavior:** Bind code, prompts, dated model snapshots, decoding params, index versions, and guardrails into one release manifest logged per trace.
- **Diff per example, gate per slice:** Aggregate averages hide critical regressions; use paired comparisons, flip inspection, slice SE bounds, and hard safety/schema blockers.
- **Stage every rollout:** Progress through `shadow (read-only) -> sticky canary (auto-rollback) -> A/B`, with feature-flag rollback in seconds.
- **Defend against silent drift:** Pin provider snapshots and run nightly fixed-set evals.

**Next & Related:**
- [Observability, Tracing & Incident Response](06-observability-tracing-and-incident-response.md)
- [Prompt Versioning & Pipelines](../03-prompt-and-context-engineering/04-prompt-versioning-and-pipelines.md)
- [Eval-Driven Development](../14-evaluation-and-error-analysis/01-eval-driven-development.md)
- [Online Evaluation & Experimentation](../14-evaluation-and-error-analysis/05-online-evaluation-and-experimentation.md)
