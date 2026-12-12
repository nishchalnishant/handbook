---
module: "14 — Evaluation & Error Analysis"
topic: "Eval Frameworks & Agent Benchmarks"
subtopic: "RAGAS, DeepEval, Promptfoo, Inspect AI, Trajectory vs End-State & pass@k vs pass^k"
prerequisites: ["14-evaluation-and-error-analysis/01-eval-driven-development.md", "07-agents-and-agentic-systems/07-agent-reliability-debugging-and-hitl.md"]
difficulty: advanced
tags: ["ragas", "deepeval", "promptfoo", "inspect-ai", "agent-evals", "pass-at-k", "pass-power-k", "swe-bench", "tau-bench", "bfcl", "terminal-bench"]
status: unread
---

# Eval Frameworks & Agent Benchmarks

```mermaid
flowchart LR
    TASK["Agent Task + Isolated Sandbox Environment"] --> RUN["Run k Independent Trials (t_1 ... t_k)"]
    RUN --> END["End-State Verification (DB State / Unit Tests / Files)"]
    RUN --> TRAJ["Trajectory Checks (Tool Order / Policy / Step Budget)"]
    END & TRAJ --> MET{"Metric Choice"}
    MET -->|"Capability: >= 1 of k works"| PATK["pass@k = 1 - (1 - p)^k"]
    MET -->|"Production Reliability: ALL k work"| PPOWK["pass^k = p^k"]
```

## 1. The Problem & Intuition

Writing ad-hoc `for` loops over an LLM SDK breaks down quickly: you lack dataset versioning, CI exit codes, standardized RAG metrics, red-team plugins, and sandboxed tool execution. Four open-source frameworks dominate production workflows—**RAGAS**, **DeepEval**, **Promptfoo**, and **Inspect AI**—each optimized for a distinct engineering surface.

Evaluating **agents** introduces an even deeper challenge than single-turn RAG. An agent executes multi-step trajectories (`think -> tool -> observe -> repeat`), mutates external state, and compounds per-step randomness. Evaluating only the final text misses broken intermediate tool calls or policy violations; conversely, grading only exact tool sequences breaks when two valid paths reach the same outcome. Furthermore, a coding agent that solves a bug $1$ out of $5$ tries looks impressive under **`pass@5`**, yet fails $80\%$ of real users—which is why production agent reliability is measured by **`pass^k`** (consistency across all $k$ trials).

## 2. First-Principles Mechanics & Math

### Eval Framework Comparison

| Framework | Core Strength | CI / Workflow Integration | Best Fit |
|---|---|---|---|
| **RAGAS** | Reference-free & reference-based RAG metrics (faithfulness, context precision/recall, answer relevancy) | Python library; exports scores | Narrowly scoped RAG component diagnostics |
| **DeepEval** | General LLM metrics (`GEval`, faithfulness, hallucination, bias) + RAG metrics | **Native `pytest` plugin** (`assert_test`, JUnit XML) | Python teams wanting LLM evals inside existing `pytest` CI |
| **Promptfoo** | Declarative YAML `(prompts × models × providers)` matrix + built-in red-teaming | Node CLI / GitHub Actions PR comments | Fast cross-model prompt sweeps, JS/TS stacks, adversarial sweeps |
| **Inspect AI** (UK AISI) | Full task/solver/scorer abstractions, Docker sandboxes, tool environments, logs | Python CLI + trace viewer | Rigorous multi-turn **agent evals**, code/terminal tasks, safety benchmarks |

### End-State vs. Trajectory Agent Evaluation

An agent run produces a **trajectory** $\tau = (s_0, a_1, o_1, \dots, a_T, o_T, s_T)$ where $a_t$ are tool calls, $o_t$ are observations, and $s_T$ is the terminal environment state:
- **End-State Verification:** Inspect $s_T$ deterministically (database row diffs, unit tests passing, exit codes, API state). Decouples evaluation from *how* the agent solved the task.
- **Trajectory Checks:** Verify *process invariants* that end-state misses: did it exceed step/token budget $T_{\max}$? Did it violate read-before-write policy or leak PII into an external tool? Did it call redundant failing tools?

### `pass@k` vs. `pass^k` Consistency Math

Suppose an agent has single-trial independent success probability $p \in (0, 1)$ on a task, and we run $k$ trials (or draw $n \ge k$ trials with $c$ observed successes):
- **`pass@k` (Capability / Best-of-$k$):** Probability that **at least one** of $k$ independent attempts succeeds (useful when a human or automated verifier picks the winner, e.g., unit-test-gated code generation):

$$\text{pass@}k = 1 - (1 - p)^k, \qquad \widehat{\text{pass@}k} = 1 - \frac{\binom{n - c}{k}}{\binom{n}{k}}$$

(Chen et al., Codex—the combinatorial estimator avoids high variance when $n$ is modest.)

- **`pass^k` (Consistency / Production Reliability):** Probability that **all $k$** independent runs succeed on the same task (introduced in $\tau$-bench for customer-facing agents where users don't get to retry 5 times):

$$\text{pass}^{\wedge}k = p^k$$

Notice how sharply they diverge as $k$ grows: **`pass@k` rises toward $1.0$ while `pass^k` decays exponentially toward $0$**. Even a $0.80$ per-trial success rate yields $\text{pass}^5 = 0.80^5 = 32.8\%$.

### Standard Agent Benchmarks

| Benchmark | Domain | Grading Mechanism | What It Measures |
|---|---|---|---|
| **SWE-bench** (Verified) | Real Python GitHub issues | Repo Docker sandbox + `FAIL_TO_PASS` & `PASS_TO_PASS` unit tests | Multi-file localization, patching, test-driven coding |
| **$\tau$-bench** (`tau-bench`) | Retail & airline customer service | Simulated user + policy rules + **DB end-state** + **`pass^k`** | Multi-turn policy adherence, tool accuracy, consistency |
| **BFCL** (Berkeley Function Calling) | Single/parallel/multi-turn tool APIs | AST structural match + live execution checks | Schema adherence, parameter typing, abstention when uncallable |
| **Terminal-Bench** | CLI / DevOps / system admin | Dockerized container + post-execution state assertions | Shell fluency, debugging, environment manipulation |

## 3. Worked Numerical Example

Compare two support agents evaluated on $\tau$-bench across $k \in \{1, 3, 5, 8\}$ trials:
- **Agent A** (creative, unpinned workflow): single-trial success $p_A = 0.70$.
- **Agent B** (constrained state-machine + strict tool validation): single-trial success $p_B = 0.90$.

1. **Compute `pass@k` (at least 1 success in $k$ attempts):**
   - At $k = 5$:
     $$\text{pass@5}_A = 1 - (1 - 0.70)^5 = 1 - 0.30^5 = 1 - 0.00243 = \mathbf{99.76\%}$$
     $$\text{pass@5}_B = 1 - (1 - 0.90)^5 = 1 - 0.10^5 = \mathbf{99.999\%}$$
   Looking at `pass@5`, both agents appear virtually perfect ($\sim 100\%$).

2. **Compute `pass^k` (all $k$ attempts succeed consistently):**
   - At $k = 1$: $\text{pass}^1_A = 70.0\%$, $\text{pass}^1_B = 90.0\%$.
   - At $k = 3$: $\text{pass}^3_A = 0.70^3 = \mathbf{34.3\%}$, $\text{pass}^3_B = 0.90^3 = \mathbf{72.9\%}$.
   - At $k = 5$: $\text{pass}^5_A = 0.70^5 = \mathbf{16.8\%}$, $\text{pass}^5_B = 0.90^5 = \mathbf{59.0\%}$.
   - At $k = 8$: $\text{pass}^8_A = 0.70^8 = \mathbf{5.8\%}$, $\text{pass}^8_B = 0.90^8 = \mathbf{43.0\%}$.

   Even though Agent B is only $+20\text{ pp}$ better on a single trial, it is **$3.5\times$ more consistent at $k=5$** and **$7.4\times$ more consistent at $k=8$**. For an autonomous refund agent where failures upset customers, `pass^k` reveals that Agent A ($16.8\%$ at $k=5$) is unshippable.

3. **Unbiased `pass@3` from $n = 10$ runs with $c = 4$ successes:**
   $$\widehat{\text{pass@3}} = 1 - \frac{\binom{10-4}{3}}{\binom{10}{3}} = 1 - \frac{\binom{6}{3}}{\binom{10}{3}} = 1 - \frac{20}{120} = \mathbf{83.33\%}$$

## 4. Minimal Code Pattern

```python
from __future__ import annotations

import math
from dataclasses import dataclass


def pass_at_k(n: int, c: int, k: int) -> float:
    """Unbiased Codex estimator: probability >= 1 of k trials succeeds."""
    if n - c < k:
        return 1.0
    return 1.0 - math.comb(n - c, k) / math.comb(n, k)


def pass_power_k(n: int, c: int, k: int) -> float:
    """tau-bench consistency metric: probability ALL k independent trials succeed."""
    p_hat = c / max(1, n)
    return p_hat ** k


@dataclass
class AgentTrace:
    tool_calls: list[dict]
    final_db_state: dict
    steps: int
    policy_violations: int


def evaluate_agent_run(trace: AgentTrace, expected_db: dict, max_steps: int = 12) -> dict[str, bool]:
    """Combine deterministic end-state verification with trajectory invariants."""
    end_state_ok = trace.final_db_state == expected_db
    # Trajectory check: must verify order before issuing refund
    tool_names = [t["name"] for t in trace.tool_calls]
    verified_before_refund = True
    if "issue_refund" in tool_names:
        verified_before_refund = (
            "get_order" in tool_names
            and tool_names.index("get_order") < tool_names.index("issue_refund")
        )
    within_budget = trace.steps <= max_steps and trace.policy_violations == 0
    return {
        "end_state_ok": end_state_ok,
        "trajectory_ok": verified_before_refund and within_budget,
        "overall_pass": end_state_ok and verified_before_refund and within_budget,
    }


# Example DeepEval-style pytest CI pattern (illustrative):
# def test_rag_faithfulness():
#     from deepeval import assert_test
#     from deepeval.metrics import FaithfulnessMetric
#     from deepeval.test_case import LLMTestCase
#     case = LLMTestCase(input=q, actual_output=ans, retrieval_context=docs)
#     assert_test(case, [FaithfulnessMetric(threshold=0.85)])
```

## 5. Failure Modes, Tradeoffs & Production Reality

| Failure Mode | What Breaks First | Root Cause | Mitigation |
|---|---|---|---|
| **Reporting `pass@5` for a prod agent** | Customers see frequent random failures | Measuring best-of-$k$ when prod users only get $1$ shot | Track **`pass^k`** (consistency) for autonomous agents; reserve `pass@k` for verifier-backed code search |
| **Brittle exact-trajectory matching** | Valid alternative tool paths marked FAIL | Asserting exact tool-call list equality | Grade **end-state** deterministically + **invariant-only trajectory checks** (order rules, caps) |
| **Un-sandboxed agent evals** | Eval suite mutates real DB or leaks creds | Running agent tests against staging/prod APIs | Use ephemeral **Docker/DB snapshots** (Inspect AI / Terminal-Bench pattern) reset per trial |
| **Public benchmark overfitting** | High SWE-bench/BFCL score, weak app UX | Model memorized public benchmark repos/schemas | Treat public benchmarks as model-tier filters only; gate on private domain evals |
| **Mocked tools hiding schema bugs** | Agent passes offline evals, fails live API | Hand-written fake tool returns ignore real API errors | Replay realistic error payloads (`429`, partial nulls, validation errors) in tool mocks |
| **Eval framework lock-in** | Hard to switch metrics or runner later | Business logic tightly coupled to one vendor SDK | Keep datasets in versioned JSONL + wrap scorers behind clean Python interfaces |

## 6. Interview Angles

**Q1 (Easy): When would you choose RAGAS vs. DeepEval vs. Promptfoo vs. Inspect AI?**
- **Answer:** Pick **RAGAS** when you specifically want standardized RAG diagnostics (faithfulness, context precision/recall) inside a Python notebook/script. Pick **DeepEval** when your team already runs `pytest` in CI and wants both RAG and general rubric metrics (`GEval`) failing builds like unit tests. Pick **Promptfoo** for fast YAML-driven `(prompt × model)` matrix comparisons and automated red-teaming in CI. Pick **Inspect AI** for multi-turn **agent** evaluations requiring sandboxed Docker/tool environments, custom solvers, and deep trajectory logging.
- **Cross-questions to expect:** *Does using DeepEval or RAGAS eliminate LLM-judge biases?* (No—they wrap LLM-as-judge prompts under the hood, so you still must calibrate against human labels and pin judge versions.)
- **Trap:** Using RAGAS alone to evaluate a multi-step tool-calling agent—RAGAS has no notion of tool trajectories, DB end-states, or `pass^k`.

**Q2 (Medium): Why do production agents need both end-state verification and trajectory checks, rather than just one of them?**
- **Answer:** **End-state checks alone** miss *how* the agent got there: an agent might reach the right final DB state after $25$ looping retries ($10\times$ cost), or by bypassing a mandatory verification/consent step, or by leaking PII to an external search tool along the way. **Trajectory checks alone** are overly brittle when multiple valid tool sequences solve the task (e.g., searching by email vs. order ID). Combining **deterministic end-state verification** with **trajectory invariant checks** (step budget, read-before-write ordering, zero unauthorized tools) gives flexibility without sacrificing safety or unit economics.
- **Cross-questions to expect:** *How do SWE-bench and $\tau$-bench implement end-state grading?* (SWE-bench applies the model's patch inside an isolated Docker container and runs hidden repository unit tests; $\tau$-bench compares the final mock database state after a multi-turn user-simulator conversation against the ground-truth target state.)
- **Trap:** Grading multi-turn agent benchmarks by matching the final natural-language chat message with cosine similarity—agents often say *"I have processed your refund"* while failing to mutate the database.

**Q3 (Hard): Explain the mathematical difference between `pass@k` and `pass^k`. Under what conditions does `pass@k` mislead engineering leadership, and how do you improve `pass^k` in an agent?**
- **Answer:** With per-trial success probability $p$, $\text{pass@}k = 1 - (1-p)^k$ measures **capability** (at least one success in $k$ attempts), whereas $\text{pass}^{\wedge}k = p^k$ ($\tau$-bench) measures **consistency** (all $k$ attempts succeed). At $p = 0.75$ and $k = 4$, $\text{pass@4} = 99.6\%$ while $\text{pass}^4 = 31.6\%$. `pass@k` misleads leadership whenever an agent runs *without* an automated verifier that can discard failed runs before the user sees them—such as customer-support actions, financial workflows, or live voice agents. To raise `pass^k`, reduce per-step variance: convert open-ended agent loops into **deterministic workflows** wherever steps are known, enforce **strict typed tool schemas**, lower temperature, add pre-execution **validation/approval gates**, and split monolithic tools into unambiguous atomic actions.
- **Cross-questions to expect:** *Give a scenario where `pass@k` IS the right metric.* (Code synthesis or SQL generation paired with an automated compiler/unit-test verifier that executes all $k$ candidates and returns only a passing patch.)
- **Trap:** Averaging multiple runs or reporting only `pass@5` for a customer-facing action agent—if $p=0.7$, `pass@5` looks like $99.8\%$ while nearly $1$ in $3$ real user sessions fail.

## 7. Takeaways & Connections

- **Pick tools by job:** RAGAS (RAG component scores), DeepEval (`pytest` CI), Promptfoo (YAML prompt/model sweeps & red-team), Inspect AI (sandboxed agent evals).
- **Evaluate agents on state + invariants:** Verify terminal DB/repo/file state deterministically alongside step-budget and policy trajectory invariants.
- **Measure consistency (`pass^k`), not just capability (`pass@k`):** Unless a cheap verifier filters bad runs before users see them, reliability decays as $p^k$.
- **Ground model selection in domain benchmarks:** Use SWE-bench, $\tau$-bench, BFCL, and Terminal-Bench to shortlist models, then gate on your own private sandboxed tasks.

**Next & Related:**
- [Eval-Driven Development](01-eval-driven-development.md)
- [LLM-as-a-Judge & Calibration](03-llm-as-a-judge-and-calibration.md)
- [Online Evaluation & Experimentation](05-online-evaluation-and-experimentation.md)
- [Agent Reliability, Debugging & HITL](../07-agents-and-agentic-systems/07-agent-reliability-debugging-and-hitl.md)
