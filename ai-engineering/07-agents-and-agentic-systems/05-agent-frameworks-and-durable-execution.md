---
module: "07 — Agents & Agentic Systems"
topic: "Agent Frameworks and Durable Execution"
subtopic: "DIY SDK vs Frameworks, LangGraph (Typed State, Checkpointers, interrupt()), OpenAI/Claude Agent SDKs, Pydantic AI, and Temporal/Restate"
prerequisites: ["../07-agents-and-agentic-systems/01-workflows-vs-agents-and-orchestration-patterns.md", "../07-agents-and-agentic-systems/04-multi-agent-architectures.md"]
difficulty: intermediate
tags: ["agent-frameworks", "langgraph", "durable-execution", "temporal", "restate", "pydantic-ai", "openai-agents-sdk", "claude-agent-sdk", "checkpointing"]
status: unread
---

# Agent Frameworks and Durable Execution

```mermaid
flowchart LR
    REQ["Agent Task"] --> DEC{"Need crash recovery,<br/>multi-hour HITL waits,<br/>or complex graph routing?"}
    DEC -->|"No (< 10 tools, < 30s)"| DIY["DIY Loop / Lightweight SDK<br/>(OpenAI / Claude Agent SDK / Pydantic AI)"]
    DEC -->|"Yes (State + Interrupts)"| LG["Stateful Graph<br/>(LangGraph + PostgresSaver + interrupt)"]
    DEC -->|"Mission-Critical / Days-long"| DUR["Durable Execution Engine<br/>(Temporal / Restate / DBOS)"]
    LG & DUR --> IDEM["Idempotent Side-Effect Activities<br/>(Replay-safe + OpenTelemetry Traces)"]
```

## 1. The Problem & Intuition

Building a 40-line `while` loop with the OpenAI or Anthropic Python SDK is trivial for a demo. Running that agent reliably in production exposes hard infrastructure problems that have nothing to do with prompt engineering:
- **Process crashes & pod evictions**: If step 9 of a 12-step run dies during a Kubernetes deploy, an in-memory Python loop loses all intermediate work—or worse, restarts from step 1 and double-charges a customer.
- **Multi-hour human-in-the-loop (HITL) pauses**: You cannot block an async HTTP worker waiting 4 hours for a finance manager to click *"Approve refund"*.
- **Retry & replay semantics**: LLM calls return 429s; downstream APIs time out after mutating state.
- **Visibility & handoffs**: Streaming intermediate node updates, tracing every span, and isolating multi-agent subgraphs.

Agent frameworks and durable execution engines exist to solve this **infrastructure layer**—never reasoning quality itself.

---

## 2. First-Principles Mechanics & Math

Picture a customer refund workflow that fetches order history, asks an LLM whether the claim meets policy, pauses 4.5 hours for a finance manager, and then issues a Stripe refund. A plain in-memory `while` loop holds an HTTP coroutine open during that 4.5-hour wait—so the next Kubernetes pod roll kills the run or restarts from step 1 and double-refunds the customer. Durable orchestrators solve this by separating **pure state-transition logic** from **side-effecting steps**, persisting every completed transition to disk before advancing.

### Framework Landscape & Abstraction Spectrum

| Category | Representative Tools | Core Model | Persistence / HITL | Best For |
| :--- | :--- | :--- | :--- | :--- |
| **DIY Direct SDK** | `openai`, `anthropic` + your own `while` loop | Zero hidden prompts; full control | None unless you build DB checkpoints | Simple agents ($< 10$ tools), latency-critical paths, learning failure modes |
| **Lightweight Agent-Loop SDKs** | **OpenAI Agents SDK**, **Claude Agent SDK**, **Pydantic AI** | `Agent(instructions, tools, handoffs)` + SDK runner loop; Pydantic AI adds typed Dependency Injection (`RunContext`) | Session stores (OpenAI/Claude); Temporal/DBOS plugins (Pydantic AI) | Fast single/multi-agent apps; Claude Agent SDK embeds Claude Code's battle-tested file/shell/MCP harness |
| **Stateful Graph Orchestrators** | **LangGraph**, LlamaIndex Workflows, Google ADK | Explicit `StateGraph` of nodes + conditional edges over **Typed State** (`TypedDict` / Pydantic) | Built-in **Postgres/Redis/SQLite checkpointers** + `interrupt()` / `Command(resume=...)` | Complex branching workflows, multi-agent supervisors, interactive HITL pause/resume |
| **Role-Based / Conversational** | CrewAI, AutoGen / AG2 | Agent personas collaborating on tasks/chats | Basic state persistence | Rapid prototyping of role-based workflows |
| **Durable Execution Engines** | **Temporal**, **Restate**, **DBOS**, Inngest | Deterministic workflow replay over an append-only event history; LLM & tool calls run as **Activities** | Native multi-day/week durable timers, signals, automatic retries | Mission-critical, long-running, financial/ops agents where crashes & replays must be 100% lossless |

### How LangGraph Works Under the Hood

LangGraph models an agent as a discrete-time **Pregel / state-machine graph**:
1. **Typed State + Reducers**: A `TypedDict` or Pydantic schema holds fields (e.g., `messages: Annotated[list, add_messages]`, `approved: bool`). Each node returns a *partial dict update* merged via reducers.
2. **Nodes & Conditional Edges**: Pure Python/async functions act as nodes; router functions inspect `state` to return the next node key.
3. **Checkpointing (`PostgresSaver`)**: After *every* superstep/node transition, LangGraph serializes a checkpoint keyed by `(thread_id, checkpoint_id)` to Postgres.
4. **Native HITL (`interrupt()`)**: Inside any node, calling `interrupt(payload)` raises a special control signal that persists the exact checkpoint and exits immediately (freeing the worker process). Later, `graph.invoke(Command(resume=decision), config={"configurable": {"thread_id": ...}})` reloads the checkpoint and feeds `decision` back as the return value of `interrupt()`.

### How Durable Execution (Temporal / Restate) Works

In **Temporal**, workflow orchestration code must be **deterministic** so it can replay safely after any worker crash:
- Every non-deterministic operation (LLM API calls, MCP tool calls, `datetime.now()`, random IDs) runs inside an **Activity** (Temporal) or **`ctx.run()`** (Restate).
- When Activity 3 finishes, its serialized result is written to Temporal's durable event log.
- If the worker pod gets OOM-killed at Step 7, a new worker **replays** Steps 1–6 instantly from the event log *without re-invoking the LLM or re-executing already-completed tool calls*, then resumes cleanly at Step 7.
- Human approval becomes a **Temporal Signal** (`await workflow.wait_condition(...)`) capable of sleeping for days with zero RAM overhead.

### Checkpointing Overhead & Replay Cost Math

Suppose a 12-step agent workflow writes a checkpoint after every step ($S = 12$ steps), where state size grows linearly at $4\text{ KB/step}$ (averaging $26\text{ KB}$ per checkpoint):
- **Total DB write volume**: $\sum_{s=1}^{12} 4s\text{ KB} = 312\text{ KB}$ per run. At $5\text{ ms}$ per Postgres upsert, total checkpoint latency across the run is $12 \times 5\text{ ms} = 60\text{ ms}$ ($< 0.5\%$ of a $15\text{ s}$ LLM run).
- **Crash recovery savings**: Suppose a worker crashes at Step 10 of 12, where each LLM+tool step costs $\$0.03$. Without checkpointing, restarting from Step 1 wastes $9 \times \$0.03 = \$0.27$ (plus risks duplicate external writes). With step-level checkpointing/replay, wasted compute is at most $1$ in-flight step ($\le \$0.03$), and completed side effects are skipped cleanly.

---

## 3. Worked Numerical Example

Evaluate **DIY Loop** vs. **LangGraph + PostgresSaver** vs. **Temporal + OpenAI Agents SDK** for an enterprise refund/dispute agent handling $50{,}000$ runs/month, where:
- $80\%$ finish automatically in $6$ steps ($\sim 12\text{ s}$, $\$0.04/\text{run}$).
- $20\%$ ($10{,}000$ runs/month) require manager HITL approval averaging **$4.5\text{ hours}$** wait time.
- Infrastructure worker eviction/restart rate during multi-hour waits $= 100\%$ (pods redeploy every ~2 hours).

1. **DIY Loop holding state in worker RAM**:
   - Holding $10{,}000$ paused coroutines for $4.5\text{ hours}$ averages $\frac{10{,}000 \times 4.5}{720} \approx 62.5$ perpetually blocked tasks, and **every 2-hour deploy kills ~100% of in-flight HITL runs**, dropping $10{,}000$ customer disputes/month unless you manually build DB serialization, webhook resume handlers, lock leases, and idempotent tool deduplication (~4–6 engineering weeks).
2. **LangGraph + `PostgresSaver` + `interrupt()`**:
   - Worker RAM consumed while waiting for 4.5-hour manager approval: **$0\text{ bytes}$** (state sits in Postgres keyed by `thread_id`).
   - Storage for 50K runs $\times 250\text{ KB}$ checkpoints $\approx 12.5\text{ GB/month}$ (trivial, ~\$1.50/month on managed Postgres).
   - Resume reliability across deploys: **100%** (re-hydrates from checkpoint on webhook `Command(resume=...)`).
   - Caveat: If an LLM call crashes *mid-node* after firing two tool calls, you must still attach idempotency keys or split each side-effecting tool into its own graph node/task so replay doesn't double-execute.
3. **Temporal Durable Workflow**:
   - Every tool activity has built-in exponential retry, heartbeat timeouts, and **exact-once activity log replay**—even if a node had 3 sequential tool calls and crashed after #2, Temporal replays #1 and #2 from history and only runs #3.

---

## 4. Minimal Code Pattern

Three complementary production patterns: (A) **LangGraph** (`langgraph >= 0.2`, `langgraph-checkpoint-postgres >= 2.0`) with `AsyncPostgresSaver`, typed state, conditional routing, and `interrupt()` HITL; (B) **Temporal** (`temporalio >= 1.7`) with `@workflow.defn`, `@activity.defn`, retry policies, HITL `@workflow.signal`, and replay-safe idempotency keys; and (C) **Pydantic AI** (`pydantic-ai >= 0.1`) typed dependency injection (`RunContext`) suitable for running inside an activity.

```python
# --- Pattern A: LangGraph + AsyncPostgresSaver + interrupt() HITL (langgraph >= 0.2) ---
from __future__ import annotations

from typing import Annotated, Literal, Optional, TypedDict
from langgraph.checkpoint.postgres.aio import AsyncPostgresSaver  # Use MemorySaver() only in unit tests
from langgraph.graph import END, START, StateGraph
from langgraph.graph.message import add_messages
from langgraph.types import Command, interrupt


class RefundState(TypedDict):
    messages: Annotated[list, add_messages]
    thread_id: str
    order_id: str
    amount_cents: int
    approved: Optional[bool]
    result: Optional[str]


def lookup_order(state: RefundState) -> dict:
    return {"amount_cents": 18_500}


def route_risk(state: RefundState) -> Literal["human_gate", "execute_refund"]:
    return "human_gate" if state["amount_cents"] > 10_000 else "execute_refund"


def human_gate(state: RefundState) -> dict:
    # Durably persists checkpoint in Postgres & frees worker process immediately
    decision = interrupt({"action": "refund", "order_id": state["order_id"], "amount_cents": state["amount_cents"]})
    return {"approved": bool(decision.get("approved"))}


async def execute_refund(state: RefundState) -> dict:
    if state.get("approved") is False:
        return {"result": "cancelled_by_reviewer"}
    idem_key = f"{state['thread_id']}:{state['order_id']}:{state['amount_cents']}"
    return {"result": f"refunded:{state['order_id']}:idem={idem_key}"}


def build_refund_graph() -> StateGraph:
    builder = StateGraph(RefundState)
    builder.add_node("lookup", lookup_order)
    builder.add_node("human_gate", human_gate)
    builder.add_node("execute_refund", execute_refund)
    builder.add_edge(START, "lookup")
    builder.add_conditional_edges("lookup", route_risk)
    builder.add_edge("human_gate", "execute_refund")
    builder.add_edge("execute_refund", END)
    return builder


async def run_with_postgres(db_uri: str, thread_id: str) -> dict:
    async with AsyncPostgresSaver.from_conn_string(db_uri) as checkpointer:
        await checkpointer.setup()
        graph = build_refund_graph().compile(checkpointer=checkpointer)
        cfg = {"configurable": {"thread_id": thread_id}}
        # Run until human_gate interrupt(), then later resume via webhook:
        paused = await graph.ainvoke({"thread_id": thread_id, "order_id": "ord_8812", "messages": []}, cfg)
        return await graph.ainvoke(Command(resume={"approved": True}), cfg) if "__interrupt__" in paused else paused
```

```python
# --- Pattern B: Temporal Durable Workflow & Activities (temporalio >= 1.7) ---
from __future__ import annotations

from datetime import timedelta
from typing import Any, Optional
from temporalio import activity, workflow
from temporalio.common import RetryPolicy


@activity.defn
async def propose_refund_step(order_id: str) -> dict[str, Any]:
    """Non-deterministic LLM + DB lookup runs inside an Activity; cached in event log on replay."""
    return {"order_id": order_id, "amount_cents": 18_500, "eligible": True}


@activity.defn
async def commit_refund_api(order_id: str, amount_cents: int, idempotency_key: str) -> str:
    """External payment mutation receives deterministic idempotency_key across retries."""
    return f"refunded:{order_id}:{amount_cents}:idem={idempotency_key}"


@workflow.defn
class RefundAgentWorkflow:
    def __init__(self) -> None:
        self.approved: Optional[bool] = None

    @workflow.signal
    def submit_approval(self, approved: bool) -> None:
        self.approved = approved

    @workflow.run
    async def run(self, order_id: str) -> str:
        # Step 1: Deterministic replay of LLM/lookup decision via durable Activity
        proposal = await workflow.execute_activity(
            propose_refund_step,
            order_id,
            start_to_close_timeout=timedelta(seconds=30),
            retry_policy=RetryPolicy(maximum_attempts=4, initial_interval=timedelta(seconds=2)),
        )
        if not proposal["eligible"]:
            return "rejected_ineligible"

        # Step 2: Durable HITL wait (sleeps up to 24h in Temporal history at 0 worker RAM)
        if proposal["amount_cents"] > 10_000:
            decided = await workflow.wait_condition(
                lambda: self.approved is not None, timeout=timedelta(hours=24)
            )
            if not decided or not self.approved:
                return "cancelled_or_timed_out"

        # Step 3: Replay-safe deterministic idempotency key from workflow_id (never uuid4() in workflow!)
        idem_key = f"{workflow.info().workflow_id}:{order_id}"
        return await workflow.execute_activity(
            commit_refund_api,
            args=[order_id, proposal["amount_cents"], idem_key],
            start_to_close_timeout=timedelta(seconds=15),
            retry_policy=RetryPolicy(maximum_attempts=5, initial_interval=timedelta(seconds=1), backoff_coefficient=2.0),
        )
```

```python
# --- Pattern C: Pydantic AI Dependency Injection inside an Activity (pydantic-ai >= 0.1) ---
from __future__ import annotations

from dataclasses import dataclass
from typing import Any
from pydantic_ai import Agent, RunContext


@dataclass
class Deps:
    tenant_id: str
    db: Any


support_agent = Agent(
    "openai:gpt-4.1-mini",
    deps_type=Deps,
    system_prompt="Verify order ownership before answering.",
)


@support_agent.tool
async def fetch_order(ctx: RunContext[Deps], order_id: str) -> dict[str, Any]:
    # Dependency Injection keeps tenant_id out of the LLM JSON schema
    return await ctx.deps.db.get_order(tenant_id=ctx.deps.tenant_id, order_id=order_id)
```

---

## 5. Failure Modes, Tradeoffs & Production Reality

| Failure Mode | Symptom | Root Cause | Mitigation |
| :--- | :--- | :--- | :--- |
| **Non-deterministic workflow replay (Temporal)** | `NondeterminismError` on worker restart | Calling `llm()`, `random()`, or `datetime.now()` directly inside workflow code instead of an Activity | Wrap all I/O, LLM calls, and clocks inside Activities (`@activity.defn`) |
| **Side effect re-executed on node retry** | Double email or refund on LangGraph node crash | Multi-tool node crashed after tool 1 succeeded, before checkpoint saved | Isolate each write in its own node/task + pass deterministic `idempotency_key` |
| **Hidden framework prompts** | Unexpected agent behavior or high token bills | High-level abstractions inject hidden system prompts/few-shots | Inspect raw HTTP payloads in traces; prefer transparent SDKs or low-level graphs |
| **Unbounded checkpoint bloat** | Postgres JSONB checkpoints hit 50MB/row | Storing full base64 screenshots or raw 100KB tool outputs in `State` | Store large blobs in S3/GCS and save only artifact URIs in `State` |
| **Framework lock-in & churn** | Weeks spent migrating on v0.x $\to$ v1.0 breaking releases | Business logic coupled to framework decorators & state types | Keep tools & domain rules as pure, framework-agnostic Python functions; pin versions |

**Build-vs-Buy pragmatism**: Start with a **raw SDK loop** (~40 lines) to understand every token and failure mode in your problem. Adopt **LangGraph** when you need explicit branching state, streaming, and `interrupt()` HITL persistence. Adopt **Temporal / Restate** when runs span hours/days, orchestrate financial/infra mutations, or must survive arbitrary machine crashes with replay guarantees.

---

## 6. Interview Angles

### Q1 (Easy): What problems do agent frameworks (LangGraph, OpenAI/Claude Agent SDK, Pydantic AI) actually solve, and when are you better off writing a raw 40-line loop?
**Answer:** Frameworks solve **plumbing, not reasoning quality**: schema generation, state management, durable checkpoints across crashes, pause/resume HITL interrupts, multi-agent handoffs, and tracing hooks. You should write a **raw loop** when you have a single agent with $< 10$ tools, runs completing in seconds within one HTTP request, latency-sensitive UX, or when you need total control over exact prompt token layout without hidden abstractions or version churn.

- **Cross-questions to expect:**
  - *How does Pydantic AI's `RunContext` help with security?* — It uses typed Dependency Injection (`deps_type`) to pass session/DB/tenant handles directly into tools without exposing `tenant_id` in the LLM-visible JSON schema.
  - *What differentiates the Claude Agent SDK from a generic API wrapper?* — It packages Claude Code's production agent harness (file tools, bash execution, subagent spawning, `canUseTool` permission hooks, MCP integration, and context compaction) as an embeddable library.
- **Trap:** Claiming "we need LangGraph so the LLM reasons better." Reasoning quality comes from model capability, schemas, and context engineering—not the orchestrator library.

### Q2 (Medium): Explain how LangGraph's checkpointer and `interrupt()` enable scalable Human-in-the-Loop (HITL) approvals without keeping servers blocked.
**Answer:** When a LangGraph workflow compiles with a persistent checkpointer (e.g., `PostgresSaver`), every node transition atomically saves the typed `State` keyed by `thread_id`. Calling `interrupt(payload)` inside an approval node snapshots the exact graph position and suspends execution immediately, returning control to the API layer so the worker frees all memory/CPU. Hours or days later, when a human clicks approve/reject in the UI, the backend invokes the graph with `Command(resume=decision)` and the same `thread_id`; LangGraph reloads the Postgres checkpoint and resumes from inside that exact node with `interrupt()` returning `decision`.

- **Cross-questions to expect:**
  - *What happens if two operations run in the same node before `interrupt()`?* — On resume, LangGraph **re-executes that node from the top** up to `interrupt()`, so any non-idempotent side effect placed *before* `interrupt()` inside the same node would run twice! Always place `interrupt()` at the start of a dedicated gate node or isolate side effects in subsequent nodes.
  - *Why shouldn't you store raw images or full 100KB API dumps inside LangGraph `State`?* — Checkpointers serialize the entire state on every step; storing blobs explodes DB I/O and replay latency—store artifact references/URIs instead.
- **Trap:** Putting a `send_email()` call *before* `interrupt()` inside the same LangGraph node and forgetting that resume replays the node from its beginning.

### Q3 (Hard): Compare LangGraph Checkpointing vs. Temporal Durable Execution for an autonomous agent that runs for 6 hours and executes external writes.
**Answer:** Both persist progress, but their durability guarantees operate at different granularities:
- **LangGraph Checkpointer**: Persists state **between graph supersteps (nodes)**. If a worker crashes mid-node, that entire node replays; it does not natively manage distributed task queues, cross-day cluster upgrades, or per-API-call activity event logs unless you layer a queue + idempotency on top. Great for interactive conversational graphs with explicit state transitions.
- **Temporal / Restate**: Provides **step-level deterministic replay** via an append-only event log. Each LLM call and each tool call is wrapped as an **Activity** with its own retry policy, heartbeat timeout, and worker queue. On a crash mid-run, Temporal replays finished activities from cached history without re-running them, supports durable timers across days/weeks, and decouples workflow logic from transient worker pools.
Even with Temporal, external writes still require **idempotency keys** because a crash *after* the downstream API committed but *before* Temporal recorded the activity completion will retry that activity once.

- **Cross-questions to expect:**
  - *Why can't you call `llm.create()` directly inside a Temporal `@workflow.defn` method?* — Workflow code must be strictly deterministic during history replay; calling a live LLM directly would produce different tokens on replay and violate determinism—it must be wrapped in an `@activity.defn`.
  - *Can you combine OpenAI Agents SDK or Pydantic AI with Temporal?* — Yes; both offer integrations where the agent's model requests and tool calls execute as durable Temporal activities inside a deterministic outer workflow.
- **Trap:** Claiming Temporal eliminates the need for idempotency keys on payment/write APIs—distributed systems still have the "committed downstream, crashed before ack" window (at-least-once activity execution).

---

## 7. Takeaways & Connections

- **Start simple, upgrade deliberately**: Prototype with a raw 40-line loop, move to lightweight agent SDKs for velocity, adopt **LangGraph** for explicit state + `interrupt()` HITL, and use **Temporal/Restate** for mission-critical, multi-hour/day durable execution.
- **Keep tools pure**: Write tools as framework-agnostic typed functions with idempotency keys so you can swap orchestrators without rewriting domain logic.
- **Separate side effects from gates**: Never place non-idempotent writes before `interrupt()` in a replayed node, and never put non-deterministic I/O inside Temporal workflow bodies.
- **Next steps**: See how these harnesses power domain agents in [Specialized Agents (Coding, Deep Research, Computer Use)](../07-agents-and-agentic-systems/06-specialized-agents-coding-research-computer-use.md), and master production reliability & HITL UX in [Agent Reliability, Debugging & HITL](../07-agents-and-agentic-systems/07-agent-reliability-debugging-and-hitl.md).
