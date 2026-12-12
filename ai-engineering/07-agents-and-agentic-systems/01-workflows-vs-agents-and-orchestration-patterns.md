---
module: "07 — Agents & Agentic Systems"
topic: "Workflows vs. Agents and Orchestration Patterns"
subtopic: "Autonomy Spectrum, Anthropic's 5 Workflow Patterns, and When Not to Use an Agent"
prerequisites: ["../06-tool-use-and-protocols/01-function-calling-and-execute-respond-loop.md", "../02-python-and-api-foundations/04-structured-outputs-and-constrained-decoding.md"]
difficulty: beginner
tags: ["workflows", "agents", "autonomy-spectrum", "prompt-chaining", "routing", "parallelization", "orchestrator-workers", "evaluator-optimizer"]
status: unread
---

# Workflows vs. Agents and Orchestration Patterns

```mermaid
flowchart LR
    T["Incoming Task"] --> Q{"Can you enumerate<br/>the control-flow steps<br/>in advance?"}
    Q -->|"Yes (Fixed or known branches)"| WF["Workflow (Code Controls Flow)<br/>Chaining · Routing · Parallel · Evaluator"]
    Q -->|"Partial (Dynamic subtasks, bounded)"| OW["Orchestrator-Workers<br/>LLM plans subtasks -> Code executes"]
    Q -->|"No (Open-ended exploration)"| AG["Agent Loop (Model Controls Next Step)<br/>Observe -> Decide -> Act + Hard Budgets"]
```

## 1. The Problem & Intuition

When engineers discover tool calling, the natural temptation is to throw an autonomous `while` loop at every problem. In production, that is usually a mistake. Autonomous loops have variable latency, quadratic token growth, non-deterministic paths, and cascading error risks when an early tool returns noisy data.

Anthropic's foundational distinction separates **workflows** from **agents**:
- **Workflows** are systems where LLMs and tools are orchestrated through **predefined code paths**. The application owns the control flow; models act as typed judgment components inside fixed steps.
- **Agents** are systems where **the LLM dynamically directs its own processes and tool usage**, maintaining control over how it accomplishes the goal and when to stop.

> **Core rule of thumb:** If you can write the execution steps down on a whiteboard in advance, build a **workflow**. Add autonomy only where unpredictability genuinely demands it.

---

## 2. First-Principles Mechanics & Math

To feel the boundary in practice, compare **invoice extraction** with **bug triage**. Every invoice passes through OCR $\to$ classification $\to$ field extraction $\to$ line-item sum validation $\to$ ledger insert—fixed steps you can draw on a whiteboard, so a deterministic workflow handles edge cases with bounded validation retries at minimal cost. Debugging an unfamiliar CI failure, by contrast, cannot be scripted upfront because each stack trace determines the next file or test to inspect—earning a bounded agent loop.

### The Autonomy Spectrum

Autonomy is not binary; choosing a level is a **risk-cost-reversibility tradeoff**:

| Level | Who Picks Next Step | Human Role | Typical Latency & Cost | Best Fit |
| :--- | :--- | :--- | :--- | :--- |
| **1. Chatbot (Single-turn)** | App (1 call) | Prompt/read | Lowest (1x) | Static Q&A, drafting, summarization |
| **2. Copilot** | Model proposes, human triggers | Approves every edit/action | Low–Medium | IDE code edits, drafted customer refunds |
| **3. Supervised Agent** | Model executes low-risk reads; pauses at risky writes | Approves gates / exceptions | Medium–High | Most production agents (support, ops triage) |
| **4. Autonomous Agent** | Model executes end-to-end inside hard budgets | Audits logs/metrics async | Highest (5–50x) | Narrow background tasks (CI bug reproduction, log cleanup) |

### Anthropic's Five Core Workflow Patterns

Before reaching for an open-ended agent, compose these five deterministic patterns:

| Pattern | Topology | Mechanics | Ideal Use Case |
| :--- | :--- | :--- | :--- |
| **1. Prompt Chaining** | $A \to \text{Gate} \to B \to C$ | Decompose task into sequential LLM calls with deterministic code validation gates between steps | Generate marketing copy $\to$ check length/policy $\to$ translate |
| **2. Routing** | $\text{Router} \to \{P_1, P_2, P_3\}$ | Cheap classifier (small model or structured output) dispatches input to specialized prompts, models, or RAG pipelines | Customer support triage (FAQ $\to$ small model; Billing $\to$ refund workflow) |
| **3. Parallelization (Sectioning / Voting)** | $\text{Split} \to [W_1 \parallel W_2 \parallel W_3] \to \text{Agg}$ | **Sectioning**: independent subtasks run concurrently. **Voting**: same input run $k$ times for majority consensus | Guardrail checks in parallel with answer gen; 3-judge safety voting |
| **4. Orchestrator-Workers** | $\text{Lead LLM} \to \text{Dynamic } [W_i] \to \text{Synth}$ | Central LLM dynamically decides *which* subtasks exist at runtime; code executes workers and returns results | Multi-file code refactoring where affected files aren't known upfront |
| **5. Evaluator-Optimizer** | $\text{Gen} \leftrightarrow \text{Critique}$ (capped) | Generator produces candidate; separate evaluator checks against rubric/tests and returns actionable feedback | Structured translation, SQL repair loops, rubric-checked writing |

*(Note: Map-Reduce over chunked documents is simply Sectioning + hierarchical aggregation.)*

### Reliability & Cost Math: Workflow vs. Agent

Let $p$ be the per-step success probability of a model decision. For a $k$-step chain:
- In a **deterministic workflow**, you can insert code assertions/schema repairs at every boundary, raising effective per-step reliability $p_{\text{wf}} \to 0.99+$ (e.g., $0.99^5 = 95.1\%$), while input tokens grow **linearly** across fixed steps: $C_{\text{wf}} = \sum_{i=1}^k c_i$.
- In an **unconstrained agent loop**, each step depends on the model choosing the right tool *and* interpreting noisy history. If per-step accuracy is $p_{\text{ag}} = 0.90$ across $8$ turns, end-to-end reliability without repair drops to $0.90^8 = 43.0\%$, while full-history resending drives input tokens **quadratically** ($O(T^2)$).

### When NOT to Use an Agent

Avoid open-ended agent loops when:
1. **The steps are fixed**: Invoice OCR $\to$ classify $\to$ extract JSON $\to$ validate totals $\to$ DB upsert belongs in a deterministic pipeline.
2. **Latency SLA is tight ($< 2\text{ s}$)**: Real-time autocomplete or voice turn-taking cannot afford 4–8 sequential reasoning round trips.
3. **High-stakes compliance with zero error tolerance**: Never let a free-form loop decide loan approvals or wire transfers without deterministic state-machine transitions.
4. **Unit economics are thin**: If a query earns $\$0.002$ in value, a $\$0.04$ 10-step agent is structurally unprofitable.

---

## 3. Worked Numerical Example

Suppose you handle **100,000 support tickets/day**:
- 60% are simple FAQs (answerable by small model + RAG).
- 30% are order-status lookups (fixed 2-step DB lookup + template response).
- 10% are complex multi-system investigations (billing + shipping + policy conflicts).

Compare **Design 1 (Pure ReAct Agent for everything)** vs. **Design 2 (Routing Workflow + Bounded Agent only for the 10% tail)**:

- **Pricing**: Small router/FAQ model (`$0.20/1M` in, `$0.80/1M` out); Frontier agent model (`$3.00/1M` in, `$15.00/1M` out).
- **Design 1 (All 100K tickets run through Frontier Agent averaging 5 turns, 8K input + 500 output tok/ticket)**:
  $$\text{Daily Cost}_1 = 100{,}000 \times \left( \frac{8{,}000}{10^6}\cdot \$3.00 + \frac{500}{10^6}\cdot \$15.00 \right) = 100{,}000 \times (\$0.024 + \$0.0075) = \$3{,}150/\text{day}$$
  Average latency: ~6.5 s.
- **Design 2 (Routing Workflow)**:
  - Router classifies all 100K tickets (400 in + 20 out tok on small model): $\$0.000096/\text{ticket} \implies \$9.60/\text{day}$.
  - 60K FAQs (2K in + 200 out on small model): $60{,}000 \times \$0.00056 = \$33.60/\text{day}$.
  - 30K Status lookups (deterministic code DB fetch + 1.5K in + 150 out on small model): $30{,}000 \times \$0.00042 = \$12.60/\text{day}$.
  - 10K Complex investigations (Frontier Agent at $\$0.0315/\text{ticket}$): $\$315.00/\text{day}$.
  - **Total Daily Cost$_2$**: $\$9.60 + \$33.60 + \$12.60 + \$315.00 = \$370.80/\text{day}$ (**88.2% cost reduction**, saving **$\$1.01\text{M/year}$**) while cutting p50 latency from $6.5\text{ s}$ to $< 1.0\text{ s}$.

---

## 4. Minimal Code Pattern

A hybrid workflow combining **Routing** + **Evaluator-Optimizer (schema validation & repair loop)** + **Escalation to an Agent only when required**:

```python
from __future__ import annotations

from decimal import Decimal
from typing import Literal
from pydantic import BaseModel, ValidationError, model_validator  # pydantic >= 2.0


class RouteDecision(BaseModel):
    route: Literal["faq", "invoice_extract", "complex_agent"]


class Invoice(BaseModel):
    vendor: str
    total: Decimal
    line_items: list[Decimal]

    @model_validator(mode="after")
    def verify_sum(self):
        if abs(sum(self.line_items) - self.total) > Decimal("0.01"):
            raise ValueError(f"Line items sum {sum(self.line_items)} != total {self.total}")
        return self


async def extract_with_repair(doc_text: str, llm_structured, max_repairs: int = 2) -> Invoice:
    """Evaluator-Optimizer workflow: deterministic validator drives bounded LLM repair."""
    feedback = ""
    for _ in range(max_repairs + 1):
        raw_json = await llm_structured(
            prompt=f"Extract invoice JSON.\n{feedback}\n<doc>{doc_text}</doc>",
            schema=Invoice,
        )
        try:
            return Invoice.model_validate_json(raw_json)
        except ValidationError as e:
            feedback = f"Previous JSON failed validation: {e}. Fix exact arithmetic/fields."
    raise RuntimeError("Escalating to manual review queue after repair cap.")


async def handle_request(user_input: str, router_llm, faq_fn, agent_fn) -> dict:
    # 1. Routing Workflow (fast small model)
    decision: RouteDecision = await router_llm(user_input, schema=RouteDecision)
    if decision.route == "faq":
        return {"mode": "workflow:faq", "answer": await faq_fn(user_input)}
    if decision.route == "invoice_extract":
        invoice = await extract_with_repair(user_input, router_llm)
        return {"mode": "workflow:extract", "data": invoice.model_dump()}
    # 2. Reserve open-ended agent loop strictly for unpredictable multi-step tail
    return {"mode": "agent", "answer": await agent_fn(user_input, max_steps=8)}
```

---

## 5. Failure Modes, Tradeoffs & Production Reality

| Pattern | What Breaks First | Root Cause | Fix |
| :--- | :--- | :--- | :--- |
| **Routing** | Misrouted queries silently fail | Router lacks `"uncertain/fallback"` class; answers from stale weights | Add explicit confidence threshold + fallback route; track router confusion matrix |
| **Prompt Chaining** | Step 4 collapses silently | Intermediate prose leaks format drift into Step 2 | Enforce Pydantic typed contracts + deterministic gates between every step |
| **Parallelization** | Rate limits (HTTP 429) or lost cross-chunk context | Unbounded `asyncio.gather` or zero chunk overlap | Bound concurrency via `asyncio.Semaphore`; overlap chunk headings in Map-Reduce |
| **Evaluator-Optimizer** | Endless critique/revise churn | Vague rubric or generator and evaluator share identical blind spots | Use deterministic checks (unit tests, AST, SQL explain) whenever possible; cap repairs $\le 2\text{–}3$ |
| **Open-Ended Agent** | Runaway cost & fragile latency | Used where a deterministic DAG belonged | Extract fixed subsequences into code workflows; keep agent scope narrow |

---

## 6. Interview Angles

### Q1 (Easy): What is the fundamental architectural difference between an AI workflow and an AI agent?
**Answer:** Control flow ownership. In a **workflow**, application code defines the execution graph—which steps run, in what order, and how branches route—while LLMs act as bounded function calls inside specific steps. In an **agent**, the LLM sits inside a loop and dynamically decides which tools to call, in what order, and when the task is complete. Workflows give predictability, lower cost, and easy unit testing; agents give adaptability for open-ended tasks where steps cannot be enumerated upfront.

- **Cross-questions to expect:**
  - *Can a workflow contain an agent, or vice versa?* — Yes; hybrid architectures are the production norm—for example, a fixed incident-response DAG with one bounded `"investigate_logs"` agentic step, or an agent calling a deterministic `"extract_invoice"` workflow as a single tool.
  - *Name Anthropic's 5 workflow patterns.* — Prompt chaining, routing, parallelization (sectioning & voting), orchestrator-workers, and evaluator-optimizer.
- **Trap:** Claiming "an agent is any system that calls an LLM more than once" or "workflows don't use tools." A fixed chain calling 4 tools in code is still a deterministic workflow.

### Q2 (Medium): How do "Orchestrator-Workers" and "Evaluator-Optimizer" workflows differ from a generic ReAct agent?
**Answer:** An **Orchestrator-Workers** workflow delegates subtask *planning* to a lead LLM once (or per wave), then executes fixed bounded workers in code and synthesizes—unlike a free-form ReAct agent, workers don't recursively wander across arbitrary toolsets, and the orchestration loop stays structured. An **Evaluator-Optimizer** separates generation from verification against an explicit rubric or deterministic checker (compiler, test suite, Pydantic validator) in a capped loop, avoiding the self-confirmation bias of single-pass generation without opening up arbitrary external tool exploration.

- **Cross-questions to expect:**
  - *When does Evaluator-Optimizer fail to improve output?* — When the evaluator is an LLM judging subtle factual claims with the same blind spots as the generator ("echo chamber"), rather than a deterministic test/validator or a stronger/differently prompted judge.
  - *When should you choose Parallel Sectioning vs. Voting?* — Use **sectioning** to speed up distinct subtasks (checking tone, PII, and policy simultaneously); use **voting** to boost accuracy/safety by sampling the *same* judgment $k$ times and taking consensus.
- **Trap:** Using an unbounded Evaluator-Optimizer loop (`while not perfect:`) without a `max_repairs` cap.

### Q3 (Hard): A product team proposes replacing their 6-step document-processing pipeline with a single autonomous agent "so it handles edge cases automatically." How do you push back and design the right architecture?
**Answer:** Replacing a deterministic pipeline with an autonomous agent trades known reliability and unit economics for unbounded variance. In a 6-step pipeline with schema validation at each gate, 99% per-step accuracy yields ~94% end-to-end reliability at fixed linear cost and predictable latency. Moving to an autonomous agent introduces $O(T^2)$ token overhead, variable 5–20s latency, and silent failure paths when the agent improvises around missing fields instead of failing loudly.
Instead, keep the **deterministic workflow backbone** (OCR $\to$ classify $\to$ schema extract with $\le 2$ repair iterations $\to$ arithmetic validator) for the 90% happy path, and apply **Routing + Human Escalation** for genuine edge cases—or isolate an **Evaluator-Optimizer** / bounded agentic lookup step strictly for resolving missing vendor metadata before returning to the deterministic write gate.

- **Cross-questions to expect:**
  - *What metric proves the router/workflow is missing edge cases?* — Track manual-queue escalation rate, validation failure rate per step, and sampled online accuracy on the auto-processed slice.
  - *How do you prevent losing money if step 5 of 6 fails due to a transient 503?* — Checkpoint step outputs keyed by `(workflow_id, step_name, input_hash)` so retries resume at step 5 rather than re-running OCR and extraction.
- **Trap:** Saying "never use agents in document processing"—bounded agentic steps for exception resolution work well *inside* a deterministic outer workflow.

---

## 7. Takeaways & Connections

- **Default to workflows**: Use prompt chaining, routing, parallelization, orchestrator-workers, and evaluator-optimizer wherever paths are enumerable.
- **Earn autonomy**: Move up the autonomy spectrum (Chatbot $\to$ Copilot $\to$ Supervised $\to$ Autonomous) only when task unpredictability justifies $5\text{–}50\times$ token cost and trajectory testing.
- **Compose hybrids**: Wrap deterministic validation gates around LLM calls and embed bounded agents as single nodes inside predictable outer DAGs.
- **Next steps**: Examine the internal reasoning mechanics when you *do* need an agent in [Agent Reasoning Loops](../07-agents-and-agentic-systems/02-agent-reasoning-loops.md), and see durable workflow engines in [Agent Frameworks & Durable Execution](../07-agents-and-agentic-systems/05-agent-frameworks-and-durable-execution.md).
