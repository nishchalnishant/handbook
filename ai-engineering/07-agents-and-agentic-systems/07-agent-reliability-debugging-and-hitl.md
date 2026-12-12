---
module: "07 — Agents & Agentic Systems"
topic: "Agent Reliability, Debugging, and Human-in-the-Loop (HITL)"
subtopic: "LoopGuard Budgets, OpenTelemetry gen_ai.* Spans, Evidence Ledger, Approval Gates, and pass^k"
prerequisites: ["../07-agents-and-agentic-systems/05-agent-frameworks-and-durable-execution.md", "../13-ai-architecture-and-llmops/06-observability-tracing-and-incident-response.md", "../14-evaluation-and-error-analysis/04-eval-frameworks-and-agent-benchmarks.md"]
difficulty: advanced
tags: ["agent-reliability", "debugging", "hitl", "budgets", "tracing", "opentelemetry", "otel-genai", "evidence-ledger", "pass-at-k", "approval-fatigue"]
status: unread
---

# Agent Reliability, Debugging, and Human-in-the-Loop (HITL)

```mermaid
flowchart LR
    REQ["User Request"] --> G1["Input Guardrails"] --> LOOP["Agent Step Loop"]
    LOOP --> BUD{"Hard Guardrails<br/>Steps · Tokens · $ · Time · Repeats"}
    BUD -->|"Violated"| ESC["Partial Answer / Escalate"]
    BUD -->|"OK"| RISK{"Risk Tier (0-4) &<br/>Policy Signals"}
    RISK -->|"0-2 Auto"| EXEC["Typed Tool (Validated · Timed Out · Idempotent)"]
    RISK -->|"3-4 Gate"| HITL["Durable Pause -> Review UI<br/>(Plain Diff + Evidence + Edit/Reject)"]
    HITL -->|"Approve / Edit"| EXEC
    HITL -->|"Reject"| LOOP
    EXEC --> LOOP
    HITL -.-> CORR[("Corrections Dataset<br/>-> Evals & DPO")]
    LOOP -.-> TRACE[("OTel Trace<br/>Run · Model · Tool · Stop Reason")]
```

## 1. The Problem & Intuition

Single-turn LLM features fail visibly: one bad prompt produces one bad completion. Agents fail **silently and expensively** across multi-step trajectories: picking an overlapping tool at step 2, misreading an opaque error at step 4, looping identically until spending $\$4.00$ per run, hallucinating *"I've cancelled your order"* without calling the tool, or executing an irreversible write from indirect prompt injection.

Reliability cannot be prompted in after a prototype works—it is **system architecture**:
1. **Hard deterministic budgets** outside the model's reach.
2. **Full-trajectory tracing & deterministic replay** so debugging isn't guesswork.
3. **Risk-tiered HITL approval gates** calibrated to prevent **approval fatigue** (rubber-stamping).
4. **Consistency metrics (`pass^k`)** that measure whether an agent succeeds *every* time, not just once out of five tries.

---

## 2. First-Principles Mechanics & Math

To see why agent reliability is an infrastructure problem rather than a prompt problem, imagine an agent tasked with refunding damaged orders. If Step 2 silently fails to check order eligibility, Step 4 hallucinates *"Order verified"*, and Step 5 issues a $\$450$ refund, reading only the final user reply tells you nothing about *where* the run went wrong. Production agents stay reliable by wrapping the loop in four outer controls: canonical `LoopGuard` budgets, **OpenTelemetry `gen_ai.*` tracing**, an **Evidence Ledger** proving every mutation rests on real tool receipts, and risk-tiered HITL approval gates.

### Hard Budgets & Stopping Envelope (`LoopGuard` Integration)

Every production agent run must enforce five independent outer limits in application code using the canonical **`LoopGuard`** defined in [Agent Reasoning Loops](02-agent-reasoning-loops.md) (`max_steps`, `max_tokens`, `max_usd`, `max_seconds`, `max_duplicate_calls`, plus `stagnation_window`):

| Budget / Guard | Typical Interactive Default | Typical Background Default | Behavior on Trip |
| :--- | :--- | :--- | :--- |
| `max_steps` | 8–15 LLM turns | 30–100 turns | Force `tool_choice="none"` final partial summary |
| `max_tokens` | 50K–150K cumulative | 500K–2M cumulative | Stop loop; preserve `TaskState` |
| `max_usd` | $\$0.10\text{–}\$0.50$/run | $\$2.00\text{–}\$10.00$/run | Stop loop; alert on spend outliers |
| `max_seconds` | 30–60 s | 15–120 min | Cancel pending async calls (`asyncio.wait_for`) |
| `max_identical_calls` | 2–3× identical `(tool, args)` | 3× identical `(tool, args)` | Inject steering error at 2×; halt/escalate at 3× |

### Trajectory Tracing (OpenTelemetry `gen_ai.*`) & Systematic Debugging

Without structured spans, debugging a 10-step agent failure is pure guesswork. Emit an **OpenTelemetry GenAI semantic conventions** trace tree per run (`invoke_agent` root $\to$ `gen_ai.chat` per LLM step $\to$ `execute_tool` per tool call):

| Span Level | Operation Name | Mandatory `gen_ai.*` & Runtime Attributes |
| :--- | :--- | :--- |
| **Root Agent Run** | `invoke_agent` | `gen_ai.operation.name="invoke_agent"`, `gen_ai.agent.name`, `agent.run_id`, `agent.stop_reason` |
| **LLM Turn** | `gen_ai.chat` | `gen_ai.operation.name="chat"`, `gen_ai.request.model`, `gen_ai.usage.input_tokens`, `gen_ai.usage.output_tokens`, `gen_ai.response.finish_reasons` |
| **Tool Execution** | `execute_tool` | `gen_ai.operation.name="execute_tool"`, `gen_ai.tool.name`, `gen_ai.tool.call.id`, `tool.is_error`, `tool.latency_ms` |

**Five-Step Systematic Debugging Workflow**:
1. **Filter failing traces**: Group by `agent.stop_reason != "done"`, `tool.is_error == true` spikes, cost outliers, or negative feedback.
2. **Locate the *first bad step***: Never debug the final eloquent wrong answer; trace backward to the exact `gen_ai.chat` / `execute_tool` span where the model first misread a result, picked a bad tool, or dropped a constraint.
3. **Classify root cause**: Missing/bad tool schema $>$ missing context $>$ tool bug $>$ prompt instructions $>$ model capability $>$ infra timeout.
4. **Deterministic Replay**: Re-hydrate `messages_before(first_bad_step)` and mock upstream tool spans from the trace at `temp=0` across 5–10 runs to verify whether the fix resolves the issue consistently.
5. **Fix at the lowest layer & lock in evals**: A code/schema/error-hint fix always beats a prompt patch, and a prompt patch beats an expensive model swap. Convert the trace into a permanent CI regression case.

### Evidence Ledger & Grounded Mutations

Agents frequently hallucinate successful checks (*"Verified order eligibility!"*) or fabricate IDs under context pressure. An **Evidence Ledger** enforces cryptographic provenance before any high-stakes assertion or write tool executes:
1. Every read-tool response (`get_order`, `search_policy`) is hashed into an append-only `EvidenceReceipt(receipt_id, tool_name, source_uri, content_sha256, excerpt)` stored outside model write access.
2. Any Tier 3–4 mutation (`issue_refund`, `send_email`) or grounded claim must reference one or more `evidence_ids`.
3. `verify_claims(evidence_ids)` verifies that every ID exists in the current run's ledger before either auto-executing or rendering the HITL review card—turning hallucinated provenance into an immediate deterministic block.

### Consistency Math: `pass@k` vs. `pass^k`

As formalized in **$\tau$-bench** (Yao et al., 2024), if an agent has single-run task success probability $q \in [0, 1]$ across $k$ independent trials:
- **Capability (`pass@k`)** — succeeds *at least once* in $k$ attempts:
  $$\text{pass@}k = 1 - (1 - q)^k$$
- **Reliability (`pass^k`)** — succeeds on *all* $k$ trials:
  $$\text{pass}\!\wedge\!k = q^k$$

Even an agent that looks "pretty good" ($q = 0.80$) has $\text{pass@}5 = 99.97\%$, yet $\text{pass}\!\wedge\!5 = 0.80^5 = \mathbf{32.8\%}$! Production enterprise systems care about **`pass^k`**, not `pass@k`.

### Risk-Tiered HITL & Avoiding Approval Fatigue

| Risk Tier | Action Examples | Control Mechanism |
| :--- | :--- | :--- |
| **0: Read Public** | Docs search, weather | Auto-run |
| **1: Read Private** | `get_order`, `search_tickets` | Auto-run scoped to session `tenant_id` |
| **2: Reversible Write** | Draft email, add internal tag, create draft ticket | Auto-run or lightweight notify; audit log |
| **3: Consequential Write** | Send customer email, change billing plan, refund $\le \$X$ | **Durable HITL pause** with deterministic preview + arg hash |
| **4: Destructive / High-Impact** | Delete account, bulk update $> N$, refunds $> \$X$, prod deploy | Second-person approval or **not exposed** to model at all |

**The Autonomy Paradox & Approval Fatigue**:
- Adding too few gates lets silent errors compound.
- Adding too many gates (e.g., asking approval for every read or low-risk write) destroys agent value and causes **rubber-stamping**—reviewers blindly click *"Approve"* in $< 2\text{ seconds}$ without reading.

**Defeating approval fatigue in Review UX**:
1. **Gate only irreversible/high-impact/uncertain actions** using **policy rules first** (dollar amount, external comms), then retrieval/verifier/disagreement signals (never trust raw LLM self-reported confidence alone).
2. **Render deterministic plain-language diffs** from validated arguments (`"Refund $49.00 to Visa ••42 for Order #8812"`), never raw JSON payloads or 40-turn transcripts.
3. **Bind approval to an argument hash** (`sha256(tool + canonical_args)`) with expiry—if the model alters an argument, re-confirm.
4. **Support Approve / Inline-Edit / Reject-with-Reason**, log every human edit as labeled correction data (for regression evals, few-shots, or DPO), track `< 2s` rubber-stamp rates, and **promote** workflows up autonomy levels (L1 $\to$ L2 $\to$ L3) only when data shows $> 98\%$ unchanged approvals over $500+$ cases.

---

## 3. Worked Numerical Example

Suppose a support agent processes $1{,}000$ refund requests/day:
- $750$ are small/routine ($\le \$50$, reversible/low-risk).
- $250$ are high-value ($> \$50$).
- Reviewer capacity is $300$ careful reviews/day (each taking $\sim 30\text{ s}$ to inspect evidence + diff $= 2.5\text{ hours}$ total).

**Scenario A — L1 Approve-Everything Policy ($1{,}000$ approvals/day):**
- Reviewer workload $= 1{,}000 \times 30\text{ s} = \mathbf{8.3\text{ hours/day}}$ (exceeds 300-review budget by $3.3\times$).
- Reviewers rush to $6\text{ s/item}$, missing $40\%$ of real policy mistakes (rubber-stamping) while wasting 6 hours approving routine $\$12$ refunds.

**Scenario B — L2 Risk-Tiered Policy (gate only writes $> \$50$ OR policy/verifier flags, $\sim 28\%$ escalation):**
- Review queue $= 250 + 30\text{ flagged} = 280\text{ items/day} \times 30\text{ s} = \mathbf{2.33\text{ hours/day}}$ (fits capacity cleanly, zero fatigue).
- **Random quality audit**: Sample $3\%$ of the $720$ auto-approved runs ($\approx 22\text{ runs/day}$) for async human review to catch silent policy drift without blocking users.
- **Reliability math**: Suppose un-gated agent reliability is $q = 0.88$. With 4-trial consistency required before shipping a prompt update (`k=4`):
  - Before fix: $\text{pass}\!\wedge\!4 = 0.88^4 = \mathbf{60.0\%}$.
  - After isolating schema errors + adding deterministic pre-write checks ($q \to 0.97$): $\text{pass}\!\wedge\!4 = 0.97^4 = \mathbf{88.5\%}$.

---

## 4. Minimal Code Pattern

A production reliability layer combining canonical **`LoopGuard`** budget invocation (from [Agent Reasoning Loops](02-agent-reasoning-loops.md)), **OpenTelemetry `gen_ai.*` span emission** (`opentelemetry-api >= 1.25`), an **Evidence Ledger** for verifiable mutation grounding, **risk-tiered durable approval hashing**, and **trace replay debugging**:

```python
from __future__ import annotations

import hashlib
import json
from dataclasses import dataclass, field
from typing import Any, Callable, Optional

from opentelemetry import trace  # opentelemetry-api >= 1.25

# Reuse canonical LoopGuard from 02-agent-reasoning-loops.md instead of duplicating budget classes
# guard = LoopGuard(max_steps=12, max_tokens=100_000, max_usd=0.40, max_seconds=60.0, max_duplicate_calls=2)
tracer = trace.get_tracer("agent.runtime")


@dataclass(frozen=True)
class EvidenceReceipt:
    receipt_id: str
    tool_name: str
    source_uri: str
    content_sha256: str
    excerpt: str


@dataclass
class EvidenceLedger:
    """Append-only provenance store tying read observations to SHA-256 receipts."""

    receipts: dict[str, EvidenceReceipt] = field(default_factory=dict)

    def record(self, tool_name: str, source_uri: str, payload: Any) -> EvidenceReceipt:
        raw = json.dumps(payload, sort_keys=True)
        digest = hashlib.sha256(raw.encode()).hexdigest()
        rid = f"ev_{digest[:10]}"
        receipt = EvidenceReceipt(
            receipt_id=rid,
            tool_name=tool_name,
            source_uri=source_uri,
            content_sha256=digest,
            excerpt=raw[:240],
        )
        self.receipts[rid] = receipt
        return receipt

    def verify_claims(self, required_ids: list[str]) -> list[EvidenceReceipt]:
        if not required_ids:
            raise ValueError("GROUNDING_ERROR: Mutation requires >= 1 verified evidence receipt_id.")
        missing = [rid for rid in required_ids if rid not in self.receipts]
        if missing:
            raise PermissionError(f"UNVERIFIED_EVIDENCE: Missing or fabricated receipt IDs: {missing}")
        return [self.receipts[rid] for rid in required_ids]


def run_traced_step(
    run_id: str,
    agent_name: str,
    model_name: str,
    guard: Any,
    llm_fn: Callable[[], Any],
    tool_fn: Callable[[str, dict[str, Any]], Any],
) -> Any:
    """Emit OTel invoke_agent -> gen_ai.chat -> execute_tool hierarchy around LoopGuard checks."""
    with tracer.start_as_current_span("invoke_agent") as root:
        root.set_attribute("gen_ai.operation.name", "invoke_agent")
        root.set_attribute("gen_ai.agent.name", agent_name)
        root.set_attribute("agent.run_id", run_id)

        stop_reason = guard.check_before_step()
        if stop_reason is not None:
            root.set_attribute("agent.stop_reason", stop_reason)
            return {"status": f"stopped:{stop_reason}"}

        with tracer.start_as_current_span("gen_ai.chat") as chat_span:
            chat_span.set_attribute("gen_ai.operation.name", "chat")
            chat_span.set_attribute("gen_ai.request.model", model_name)
            resp = llm_fn()
            guard.record_llm_step(resp.in_tokens, resp.out_tokens, resp.cost_usd)
            chat_span.set_attribute("gen_ai.usage.input_tokens", resp.in_tokens)
            chat_span.set_attribute("gen_ai.usage.output_tokens", resp.out_tokens)
            chat_span.set_attribute("gen_ai.response.finish_reasons", [resp.finish_reason])

        for call in resp.tool_calls:
            with tracer.start_as_current_span("execute_tool") as tool_span:
                tool_span.set_attribute("gen_ai.operation.name", "execute_tool")
                tool_span.set_attribute("gen_ai.tool.name", call.name)
                tool_span.set_attribute("gen_ai.tool.call.id", call.id)
                out = tool_fn(call.name, call.args)
                tool_span.set_attribute("tool.is_error", not bool(out.get("ok", True)))
        root.set_attribute("agent.stop_reason", "done")
        return resp


def approval_hash(tool: str, args: dict[str, Any]) -> str:
    return hashlib.sha256(f"{tool}:{json.dumps(args, sort_keys=True)}".encode()).hexdigest()[:16]


def gate_tool_call(
    tool: str,
    args: dict[str, Any],
    risk: int,
    run_state: dict[str, Any],
    ledger: EvidenceLedger,
    evidence_ids: list[str],
) -> Optional[dict[str, Any]]:
    """Verify EvidenceLedger provenance first, then enforce HITL risk gate."""
    verified = ledger.verify_claims(evidence_ids)
    if risk < 3 and not (tool == "issue_refund" and args.get("amount_cents", 0) > 5_000):
        return None
    sig = approval_hash(tool, args)
    if sig in run_state.get("approved_hashes", set()):
        return None  # Verified exact args were approved
    preview = f"Execute {tool} with validated params: {json.dumps(args)}"
    return {
        "status": "awaiting_approval",
        "approval_hash": sig,
        "preview": preview,
        "evidence": [{"id": r.receipt_id, "source": r.source_uri, "sha256": r.content_sha256[:12]} for r in verified],
    }


def replay_from_first_bad_step(trace_log: Any, first_bad_step: int, new_system_prompt: str, run_fn: Any) -> Any:
    """Deterministic debugging: replay exact context before failure with mocked prior tool spans."""
    msgs = trace_log.messages_before(step=first_bad_step)
    mocked_tools = {span.tool_call_id: span.result for span in trace_log.tool_spans}
    return run_fn(msgs, system=new_system_prompt, tool_override=lambda cid, fn: mocked_tools.get(cid) or fn())
```

---

## 5. Failure Modes, Tradeoffs & Production Reality

| Failure Mode | Symptom | Root Cause | Fix |
| :--- | :--- | :--- | :--- |
| **Approval fatigue (rubber-stamping)** | Reviewers approve invalid writes in $< 2\text{ s}$ | Low-risk calls gated; raw JSON dumps shown instead of clear diffs | Gate only risk 3–4; render plain-language diff + evidence; alert on `< 2s` approval rate |
| **Hallucinated tool execution** | Agent claims *"Refund issued!"* with zero tool calls in trace | Model skipped tool and generated plausible confirmation | Require verified tool receipt ID in response formatter; check claims against tool spans |
| **Argument bait-and-switch** | User approves `$50`, execution runs `$500` | Approval wasn't bound to exact arg hash | Bind approval token to `sha256(tool + canonical_args)` with short TTL |
| **Prompt-patching symptoms** | Fixing Step 7 wording breaks 3 other eval cases | Tweaked top-level prompt instead of fixing Step 2 schema/error | Trace back to **first bad step**; fix at lowest layer (tool/schema $>$ prompt $>$ model) |
| **Over-reliance on LLM confidence** | Agent auto-runs wrong actions claiming `"99% confident"` | LLM verbalized probabilities are uncalibrated | Gate using **policy rules**, reranker scores, verifier checks, and `self-consistency` disagreement |
| **No rollback / kill switch** | Broken release keeps firing bad emails across 500 queued runs | Missing compensating actions and global feature flags | Implement undo/soft-delete tools, dry-run modes, and per-tool/per-agent feature-flag kill switches |

---

## 6. Interview Angles

### Q1 (Easy): Why are `max_steps` alone and LLM self-reported confidence insufficient for agent reliability?
**Answer:** `max_steps` caps turn count, yet a single step calling 5 expensive tools or dumping 80KB outputs can still blow your token/USD budget or hang for 5 minutes—you need independent **step, token, USD, wall-clock, and duplicate-call** limits. Meanwhile, LLM self-reported confidence (*"I am 95% sure"*) is notoriously miscalibrated on hallucinated facts. Production escalation must rely on **deterministic policy rules** (monetary thresholds, data sensitivity, irreversibility) paired with measurable signals like retrieval reranker scores, validator failures, repeated tool errors, or $k$-sample disagreement.

- **Cross-questions to expect:**
  - *What should happen when a budget cap trips mid-run?* — Never throw an unhandled 500; invoke one final `tool_choice="none"` pass summarizing gathered evidence and what remains unverified, or escalate to a human.
  - *What is the difference between `pass@k` and `pass^k`?* — `pass@k` measures whether *at least 1* of $k$ trials succeeds (optimistic capability); `pass^k` measures whether *all* $k$ trials succeed (production consistency, $q^k$).
- **Trap:** Putting `"Do not spend more than \$0.50 or loop more than 5 times"` in the system prompt instead of enforcing counters in Python code.

### Q2 (Medium): An agent fails intermittently (20% of the time) on a 9-step customer workflow. How do you systematically debug and fix it?
**Answer:** Follow a trace-driven root-cause loop rather than blindly editing the system prompt:
1. Pull failing OpenTelemetry traces (`stop_reason` + eval failures) and locate the **first bad step**—the earliest turn where a decision, tool selection, or observation interpretation diverged.
2. Classify whether the cause is a **tool/schema ambiguity**, an **unhelpful tool error message**, **missing context**, or **model reasoning**.
3. **Replay deterministically** from `messages_before(first_bad_step)` using mocked tool results across $k=5\text{–}10$ trials to reproduce the 20% flakiness locally.
4. Fix at the **lowest layer** (sharpen schema/enum/error hint or move deterministic chaining into code before touching the system prompt), then add the trace as a regression test gated on `pass^k` in CI.

- **Cross-questions to expect:**
  - *Why is fixing at the schema/tool layer better than patching the system prompt?* — System prompt patches add bloat, compete for attention across unrelated tasks, and frequently cause regressions elsewhere; tightening an `enum` or returning `"hint": "Call search_orders first"` fixes the root interface cleanly.
  - *How do you catch "hallucinated success" where the agent tells the user an action happened without calling the tool?* — Add a deterministic post-check verifying any claimed write action matches a recorded `ok: true` tool span in that run's trace.
- **Trap:** Reading only the final wrong response and guessing a prompt tweak without inspecting intermediate tool arguments and `isError` responses.

### Q3 (Hard): How do you design a Human-in-the-Loop (HITL) approval system that actually prevents costly mistakes without causing reviewer approval fatigue?
**Answer:** Avoid gating everything (L1 rubber-stamping) and avoid gating nothing (L4 blind risk). Design a **risk-tiered, durable, correction-capturing** HITL loop:
1. **Risk-based gating**: Auto-run Tier 0–2 (reads and reversible writes scoped to session tenant); durably pause (`interrupt()` / Temporal signal) only on Tier 3–4 actions (irreversible writes, external comms, monetary thresholds) or policy/loop escalations.
2. **High-signal Review UX**: Render a deterministic plain-language diff from validated args + highlighted source evidence + *why* it was flagged—never raw JSON or full chat transcripts. Bind approval to an exact `sha256(tool + args)` hash with expiry.
3. **Correction loops & calibration**: Give reviewers **Approve / Inline-Edit / Reject-with-Reason** buttons; log edits as structured training/eval data; monitor review duration (flagging `< 2s` rubber-stamps); sample 1–5% of auto-approved runs asynchronously; and promote/demote autonomy thresholds based on measured unchanged-approval rates ($> 98\%$ over 500+ runs).

- **Cross-questions to expect:**
  - *Why must the preview be rendered by code from validated args rather than generated by the LLM?* — A hallucinating or prompt-injected model can generate a harmless-looking summary (*"Refunding \$10"*) while passing `amount=10000` in the actual tool arguments.
  - *How do you keep a pause/resume approval secure if the user edits arguments or waits 48 hours?* — Expire pending approvals (e.g., 24h), re-validate business preconditions at execution time (world state may have changed), and bind execution to the approved argument hash + reviewer audit log.
- **Trap:** Blocking an async HTTP thread waiting for human approval, or trusting an LLM-written confirmation message instead of a deterministic diff over validated arguments.

---

## 7. Takeaways & Connections

- **Hard limits live in code**: Enforce `max_steps`, `max_tokens`, `max_usd`, `max_seconds`, duplicate-action hashes, and stagnation windows via canonical [`LoopGuard`](02-agent-reasoning-loops.md) outside the model.
- **Measure consistency (`pass^k`), not luck (`pass@k`)**: Trace every `invoke_agent` $\to$ `gen_ai.chat` $\to$ `execute_tool` span with OpenTelemetry, attach verifiable `EvidenceLedger` SHA-256 receipts before mutations, debug from the **first bad step** via trace replay, and fix at the lowest layer.
- **High-signal HITL**: Gate only consequential/uncertain actions with deterministic diff previews, arg-hash binding, and correction capture to defeat approval fatigue.
- **Next steps**: Connect tracing and eval pipelines in [Observability, Tracing & Incident Response](../13-ai-architecture-and-llmops/06-observability-tracing-and-incident-response.md), [Eval Frameworks & Agent Benchmarks](../14-evaluation-and-error-analysis/04-eval-frameworks-and-agent-benchmarks.md), and [Case: Customer Support & Action Agent](../17-ai-system-design-cases/03-case-customer-support-and-action-agent.md).
