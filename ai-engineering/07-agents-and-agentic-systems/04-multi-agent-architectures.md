---
module: "07 — Agents & Agentic Systems"
topic: "Multi-Agent Architectures"
subtopic: "Hierarchical Orchestrator, Supervisor/Worker, Debate/Critic, Context Isolation, Handoff Contracts, and Error Compounding"
prerequisites: ["../07-agents-and-agentic-systems/02-agent-reasoning-loops.md", "../07-agents-and-agentic-systems/03-agent-memory-systems.md"]
difficulty: advanced
tags: ["multi-agent", "supervisor-worker", "hierarchical", "handoff-contract", "context-isolation", "error-compounding", "debate"]
status: unread
---

# Multi-Agent Architectures

```mermaid
flowchart TB
    T["Complex Goal"] --> SUP["Supervisor / Orchestrator<br/>(Decompose · Dispatch · Synthesize)"]
    SUP -->|"Typed Handoff Brief (Scope + Constraints + Budget)"| W1["Worker 1 (Isolated Context)<br/>Tools: Search A"]
    SUP -->|"Typed Handoff Brief (Scope + Constraints + Budget)"| W2["Worker 2 (Isolated Context)<br/>Tools: Search B"]
    W1 -->|"Condensed Result + Artifact IDs"| SUP
    W2 -->|"Condensed Result + Artifact IDs"| SUP
    SUP -->|"Draft"| CRIT["Independent Critic / Verifier<br/>(Fresh Context + Rubric / Tests)"]
    CRIT -->|"Specific Defects (max 2-3 rounds)"| SUP
    CRIT -->|"Pass"| OUT["Final Verified Output"]
```

## 1. The Problem & Intuition

Single-loop agents hit a hard ceiling on large, multi-phase tasks. Cramming web research, database queries, code generation, verification, and synthesis into one context window causes four failures:
1. **Context saturation**: Early noisy tool dumps push out the original constraints before step 25.
2. **Tool overload**: Giving one agent 40 tools degrades selection accuracy.
3. **Conflicting personas**: Asking one prompt to be *"boldly creative"* and *"strictly skeptical"* at once produces mediocre compromises or lenient self-review.
4. **Serial bottlenecks**: Five independent investigations run one-by-one instead of concurrently.

A **multi-agent architecture** splits work across specialized agents—each with its own **role, small toolset (3–8 tools), and isolated context window**—returning condensed outputs rather than raw trajectories.

> **Crucial warning (Cognition's counter-argument & Anthropic's scaling data):** Multi-agent systems do **not** magically increase reliability; they multiply tokens ($3\text{–}15\times$), add coordination latency, and introduce boundary bugs when context isn't shared carefully. Add multiple agents **only** when context isolation, parallelism, distinct security permissions, or independent verification explicitly pays for the overhead.

---

## 2. First-Principles Mechanics & Math

Before comparing topologies, notice what changes when you split one researcher loop into an Orchestrator plus 4 Workers. Instead of stuffing 12 noisy web pages into a single 30K-token prompt—where early facts disappear into the middle—each Worker opens a fresh, clean window with 3 search tools and returns a 350-word typed summary. You pay a fixed orchestration tax, so the split only wins when clean attention and parallel fan-out outweigh handoff overhead.

### Core Multi-Agent Topologies

| Topology | Mechanics | When It Wins | Primary Failure Risk |
| :--- | :--- | :--- | :--- |
| **Hierarchical Orchestrator-Workers** | Lead agent decomposes goal into bounded briefs, spawns isolated workers in parallel, synthesizes results | Breadth-first research, multi-repo analysis, parallelizable subtasks | Lead bottleneck; vague briefs cause overlapping/duplicated worker effort |
| **Supervisor / Worker (LangGraph style)** | Central supervisor node routes state transitions among specialized workers until emitting `FINISH` | Dynamic multi-turn workflows (research $\to$ code $\to$ QA) needing stateful checkpoints | Ping-pong routing loops; bloated shared state |
| **Pipeline / Swarm Handoff** | Active specialist transfers control (`transfer_to_billing`) directly to next specialist | Customer support triage across distinct policies/permissions | Lost user constraints across handoffs if full transcript isn't summarized |
| **Critic / Evaluator-Optimizer** | Generator produces output; **separate** Critic in a fresh context verifies against tests/rubric | Code review, citation verification, compliance checks | Echo chamber if critic shares generator's blind spots; unbounded revisions |
| **Peer Debate** | $N \ge 2$ agents argue independently, read peer arguments, revise; Judge picks winner | Hard reasoning tasks with verifiable ground truth | $N \times R$ token blowup; agents can converge on a confident wrong consensus |

### Context Isolation & Typed Handoff Contracts

Most multi-agent bugs occur at **handoff boundaries** when Agent A passes ambiguous prose to Agent B. Enforce a **typed handoff contract** that isolates noisy raw traces while preserving essential invariants:

- **Pass**: `task` (exact objective), `scope_exclusions` (what *not* to cover), `context_summary` (distilled facts only), `constraints` (user requirements that must never be dropped), `artifact_refs` (DB/file IDs, never 50KB inline blobs), and `budget` (`max_steps`, `max_tokens`).
- **Return**: Condensed findings ($\le 300\text{–}500$ words), cited `artifact_refs`, explicit `confidence`, and `unresolved_gaps`.

### Error Compounding & Token/Latency Math

1. **Serial Error Compounding ($p^n$)**:
   Suppose a multi-agent pipeline chains $n$ sequential handoffs where each agent succeeds with probability $p$ (and silently passes corrupted assumptions downstream if it fails):
   $$P(\text{end-to-end success}) = p^n$$
   - If $p = 0.90$ and $n = 6$ sequential agents: $0.90^6 = \mathbf{53.1\%}$ success!
   - Even at $p = 0.95$ across $n = 8$ hops: $0.95^8 = \mathbf{66.3\%}$.
   - **Why independent verification matters**: Inserting a deterministic validator or high-recall Critic (catching fraction $c$ of errors and triggering retry) turns per-stage failure $(1-p)$ into $(1-p)(1-c) + (1-p)^2 \dots$, flattening serial decay—provided the subtasks aren't tightly coupled (where shared context matters more than isolation, as in single-file coding).

2. **Token Multiplication**:
   If a single-turn chat uses $N_0$ tokens, a single-agent ReAct loop uses $\sim 4\text{–}10 N_0$, and a multi-agent orchestrator spawning $W$ workers (each running $T_w$ steps with its own prompt + tools) consumes:
   $$N_{\text{multi}} \approx N_{\text{orch}} + \sum_{w=1}^{W} N_{\text{worker}}^{(w)}$$
   In Anthropic's *How We Built Our Multi-Agent Research System* (2025), multi-agent research beat a single-agent baseline by **~90%** on internal evals, but consumed **~15× the tokens of chat** (and $\sim 3\text{–}4\times$ a single agent). Notably, coding tasks—which have high sequential interdependence and require shared state—benefited far less from multi-agent splitting.

3. **Latency Multiplication vs. Parallelism**:
   - **Sequential handoffs**: $L = \sum_{i=1}^n L_i$ (worst-case $2\text{–}5\times$ slower than single agent).
   - **Parallel fan-out ($W$ workers)**: $L = L_{\text{plan}} + \max_{w=1\dots W} L_w + L_{\text{synth}}$, trading extra tokens for lower wall-clock time on independent branches.

---

## 3. Worked Numerical Example

Compare **Single-Agent** vs. **Orchestrator + 4 Parallel Workers** on a 4-company competitive analysis ($4$ deep searches + synthesis):

- **Baseline Single Agent (sequential, 12 ReAct turns)**:
  - Each company search takes 3 turns adding $2{,}000$ tokens/turn ($24{,}000$ accumulated observation tokens by turn 12).
  - Prompt prefix $P_0 = 2{,}500$ tokens. Total input tokens $\approx 13(2{,}500) + \sum_{t=1}^{12} 2{,}000 t = 32{,}500 + 156{,}000 = \mathbf{188{,}500\text{ input tokens}}$.
  - Wall-clock latency (13 LLM turns @ $1.2\text{ s}$ + 12 serial tool calls @ $0.8\text{ s}$) = $15.6 + 9.6 = \mathbf{25.2\text{ s}}$.
  - Risk: By Company 4 (turn 10), Companies 1–3 sit in the noisy middle of a 22K-token window, causing missed comparisons.

- **Orchestrator + 4 Isolated Workers (parallel fan-out, 3 turns per worker)**:
  - **Orchestrator** (1 plan call + 1 synthesis call): Plan ($2{,}000$ in, $300$ out) + Synth ($2{,}000 + 4 \times 400$ condensed summaries $= 3{,}600$ in, $1{,}000$ out) = $5{,}600$ in, $1{,}300$ out.
  - **Each Worker** (3 turns, isolated 1.5K prefix, $2{,}000$ tok/turn): $4(1{,}500) + 2{,}000(1+2+3) = 18{,}000$ in, $500$ out per worker $\implies 4 \times 18{,}000 = 72{,}000$ in, $2{,}000$ out total.
  - **Total tokens**: $77{,}600$ in + $3{,}300$ out (**59% fewer input tokens** than a bloated 12-turn single window!).
  - **Wait—what if each worker needs 8 turns?** Then $4 \times \big(9(1{,}500) + 2{,}000\sum_{t=1}^{8}t\big) + 5{,}600 = 347{,}600$ input tokens ($\approx 1.84\times$ the 12-turn single agent, and up to $15\times$ chat), **yet wall-clock latency drops** from $25.2\text{ s}$ to $L_{\text{plan}} + \max(L_w) + L_{\text{synth}} \approx 1.2 + 6.0 + 1.5 = \mathbf{8.7\text{ s}}$ (**2.9× faster**), with clean isolated attention per company!

---

## 4. Minimal Code Pattern

Supervisor-worker orchestration enforcing **typed handoff contracts**, **explicit scope boundaries**, **parallel worker isolation**, and hierarchical **budget framing** via the canonical `LoopGuard` defined in [Agent Reasoning Loops](02-agent-reasoning-loops.md) (never re-implemented ad hoc):

```python
from __future__ import annotations

import asyncio
from typing import Any
from pydantic import BaseModel, Field  # pydantic >= 2.0
# Reuse canonical LoopGuard from 02-agent-reasoning-loops.md


class WorkerBrief(BaseModel):
    worker_id: str
    objective: str
    exclude_scope: str = Field(description="Explicit boundaries so workers do not duplicate effort.")
    constraints: list[str]
    max_steps: int = Field(default=6, le=10)
    max_usd: float = Field(default=0.25, le=0.50)


class BriefPlan(BaseModel):
    briefs: list[WorkerBrief]


class WorkerReport(BaseModel):
    worker_id: str
    summary: str = Field(max_length=1500)
    artifact_ids: list[str] = Field(default_factory=list)
    confidence: str
    gaps: list[str] = Field(default_factory=list)
    spent_usd: float = 0.0
    steps_used: int = 0


async def run_isolated_worker(brief: WorkerBrief, worker_llm: Any, tools: list[str], LoopGuardCls: Any) -> WorkerReport:
    """Fresh context window + dedicated child LoopGuard per isolated worker."""
    worker_guard = LoopGuardCls(max_steps=brief.max_steps, max_usd=brief.max_usd, max_seconds=30.0)
    system = (
        "You are a specialist worker. Investigate ONLY `objective`, respect `exclude_scope` and "
        "`constraints`, and return a concise WorkerReport JSON with artifact_ids."
    )
    raw = await worker_llm(
        system=system,
        user=brief.model_dump_json(),
        tools=tools,
        guard=worker_guard,  # worker loop enforces canonical step/dup/stagnation stops
        response_schema=WorkerReport,
    )
    return WorkerReport.model_validate(raw)


async def supervisor_orchestrate(
    goal: str,
    constraints: list[str],
    planner_llm: Any,
    worker_llm: Any,
    critic_llm: Any,
    LoopGuardCls: Any,
    max_rounds: int = 2,
) -> str:
    global_guard = LoopGuardCls(max_steps=24, max_usd=1.50, max_seconds=90.0)
    plan: BriefPlan = await planner_llm(
        f"Split goal into 2-4 disjoint parallel WorkerBriefs.\nGoal: {goal}\nConstraints: {constraints}",
        schema=BriefPlan,
    )
    briefs = plan.briefs
    all_reports: list[WorkerReport] = []

    for _ in range(max_rounds):
        if global_guard.check_before_step() is not None:
            break
        batch = await asyncio.gather(
            *(run_isolated_worker(b, worker_llm, tools=["search"], LoopGuardCls=LoopGuardCls) for b in briefs[:4])
        )
        all_reports.extend(batch)
        # Roll worker step & dollar spend up into the parent global budget
        global_guard.steps += sum(r.steps_used for r in batch)
        global_guard.usd += sum(r.spent_usd for r in batch)

        verdict = await critic_llm(
            f"Check if reports satisfy goal & constraints.\nGoal: {goal}\nConstraints: {constraints}\n"
            f"Reports: {[r.model_dump() for r in all_reports]}\nReturn {{pass: bool, followup_briefs: [...]}}"
        )
        if verdict["pass"] or not verdict.get("followup_briefs"):
            break
        briefs = [WorkerBrief.model_validate(b) for b in verdict["followup_briefs"]]

    return await planner_llm(f"Synthesize final answer for '{goal}' using: {[r.model_dump() for r in all_reports]}")
```

---

## 5. Failure Modes, Tradeoffs & Production Reality

| Failure Mode | Symptom | Root Cause | Mitigation |
| :--- | :--- | :--- | :--- |
| **Overlapping duplicate workers** | 3 workers fetch the exact same docs | Vague briefs (`"research AI"`) with no `exclude_scope` | Require explicit disjoint `objective` + `exclude_scope` per brief |
| **Lost constraints across handoffs** | Final output violates user's budget or format requirement | Prose summaries drop constraints at hop 2 | Carry `constraints: list[str]` explicitly in every `Handoff`; verify at final Critic |
| **Echo-chamber debate / critic** | Critic approves flawed draft | Critic uses same model + sees generator's reasoning bias | Run Critic in a **fresh context** with concrete rubric/deterministic tests |
| **Infinite supervisor ping-pong** | Supervisor $\to$ Researcher $\to$ Supervisor $\to$ Writer loops 15× | No per-pair round cap or global budget | Cap supervisor turns + worker fan-out; add `effort scaling` rules to supervisor prompt |
| **Tightly coupled split degrades quality** | Splitting coding task into Planner/Coder/Tester breaks interfaces | Subtasks share implicit context (Cognition critique) | Keep tightly coupled stateful edits in a single agent with subagents used *only* for read-only exploration |
| **Untraceable blame** | Final answer wrong; unclear which agent broke | Missing distributed trace ID | Propagate single `trace_id` across orchestrator, workers, and MCP calls |

---

## 6. Interview Angles

### Q1 (Easy): When should you split a single agent into a multi-agent system, and when should you NOT?
**Answer:** Split into multiple agents only to solve one of four specific bottlenecks: (1) **context saturation** (subagents explore noisy branches in fresh windows and return compact summaries), (2) **parallelism** (independent subtasks run concurrently), (3) **tool/security isolation** (separating a read-only untrusted-web researcher from a write-capable executor), or (4) **independent verification** (a fresh-context Critic checking work against a rubric). Do **not** split when steps are tightly coupled and depend heavily on shared intermediate reasoning (like editing interconnected code files) or when tight latency/cost budgets cannot absorb $3\text{–}15\times$ token overhead.

- **Cross-questions to expect:**
  - *What is the main argument in Cognition's "Don't Build Multi-Agents"?* — Subagents acting independently without seeing each other's full decision trace make conflicting assumptions (e.g., two coding subagents designing incompatible APIs); tightly coupled work belongs in one continuous context or careful shared-trace architecture.
  - *Is "Debate" usually worth the cost?* — Usually no; sampling $N$ outputs with self-consistency or pairing 1 generator with 1 deterministic/rubric Critic gives better accuracy-per-dollar than multi-round agent debates.
- **Trap:** Assuming "more agents = smarter system." Without isolation or parallelism benefits, extra hops strictly lower reliability ($p^n$) and raise cost.

### Q2 (Medium): How do you prevent "telephone game" drift and context bloat across agent handoffs?
**Answer:** Never pass raw multi-turn transcripts between agents, and never pass unconstrained free text. Define a **typed handoff contract** (Pydantic model) separating: (1) `task` and `exclude_scope`, (2) `context_summary` (distilled verified facts only), (3) `constraints` (explicit list of non-negotiable user requirements preserved verbatim across every hop), and (4) `artifact_refs` (storing bulky files/tables in an external store and passing only IDs). Enforce output size caps on worker returns ($\le 500$ words) and run a final Critic check against the original `constraints`.

- **Cross-questions to expect:**
  - *How does Anthropic's multi-agent research system prevent a supervisor from spawning 20 workers for a simple fact?* — Explicit **effort-scaling rules** in the supervisor prompt (e.g., *"Simple fact: 1 agent, 3–10 tool calls; deep comparison: 2–4 subagents"*) combined with hard code caps on fan-out and spend.
  - *How do LangGraph's Supervisor vs. Swarm (handoff) patterns differ?* — In Supervisor, all workers return control to a central coordinator node; in Swarm, the active specialist transfers control directly to a peer specialist (`Command(goto="billing")`), saving a round trip through the central hub at the cost of harder global flow visibility.
- **Trap:** Passing the entire `messages` list to every subagent—that destroys context isolation and blows up token costs.

### Q3 (Hard): A 4-stage sequential multi-agent pipeline (Planner $\to$ Researcher $\to$ Analyst $\to$ Writer) only succeeds 65% of the time end-to-end despite each agent feeling "pretty good" (~90%) individually. Diagnose the math and redesign it to hit >90%.
**Answer:** Mathematically, serial handoffs compound errors multiplicatively: $0.90^4 = 65.6\%$. Worse, if the Researcher returns noisy/missing data, the Analyst computes confident garbage (`cascade failure`), and the Writer polishes it.
Redesign across three levers:
1. **Collapse unnecessary agent hops**: If Planner $\to$ Researcher or Analyst $\to$ Writer don't require independent tool boundaries, merge them or replace the Analyst LLM math with deterministic Python code ($p \to 1.0$).
2. **Insert validation gates & typed contracts between stages**: Validate Researcher output with a schema + minimum-evidence check (e.g., $\ge 2$ citations with quotes) before Analyst runs, catching bad handoffs early with bounded retry.
3. **Add a fresh-context Critic + fallback**: Verify the Writer's claims against the Researcher's evidence ledger (catch rate $c \ge 0.85$), converting $0.90$ single-pass reliability into $1 - (1 - 0.90)(1 - 0.85) = 98.5\%$ effective stage survival.

- **Cross-questions to expect:**
  - *How do you pinpoint which of the 4 agents is actually dragging down the 65% rate?* — Capture distributed OpenTelemetry traces with a shared `run_id`, then evaluate each agent's *intermediate* output independently against labeled ground truth/rubrics (component-level evals) rather than guessing from final outputs.
  - *Why shouldn't you just tweak the Planner's prompt to fix the 65% failure?* — Boundary failures come from schema mismatches, unvalidated handoffs, and cascading bad tool results—fixing only the top prompt rarely cures downstream handoff corruption.
- **Trap:** Accepting $p^n$ serial decay as "LLM randomness" instead of adding deterministic inter-stage validators and collapsing redundant agent boundaries.

---

## 7. Takeaways & Connections

- **Earn the complexity**: Use multi-agent designs strictly for context isolation, parallel fan-out, privilege separation, or independent verification—never for tightly coupled sequential edits.
- **Typed handoffs & effort scaling**: Pass explicit `constraints`, `exclude_scope`, and `artifact_refs` instead of raw transcripts, and cap fan-out to control $3\text{–}15\times$ token growth.
- **Fight $p^n$ decay**: Replace LLM hops with code where deterministic, validate handoff schemas at every edge, and pair generators with fresh-context Critics.
- **Next steps**: Implement stateful graphs, checkpointers, and durable engines in [Agent Frameworks & Durable Execution](../07-agents-and-agentic-systems/05-agent-frameworks-and-durable-execution.md), and study cross-org protocols in [Agent2Agent (A2A) & Agent Protocols](../06-tool-use-and-protocols/05-a2a-and-agent-protocols.md).
