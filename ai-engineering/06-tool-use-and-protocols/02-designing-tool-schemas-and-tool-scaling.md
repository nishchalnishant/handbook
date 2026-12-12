---
module: "06 — Tool Use & Interoperability Protocols"
topic: "Designing Tool Schemas and Scaling Tool Catalogs"
subtopic: "Bulletproof JSON Schemas, Dynamic Top-K Discovery, Programmatic Tool Calling (Code Mode), AuthZ, and Idempotency"
prerequisites: ["../06-tool-use-and-protocols/01-function-calling-and-execute-respond-loop.md", "../02-python-and-api-foundations/04-structured-outputs-and-constrained-decoding.md"]
difficulty: intermediate
tags: ["tool-schema", "json-schema", "tool-scaling", "dynamic-discovery", "programmatic-tool-calling", "code-mode", "idempotency", "authorization", "pydantic"]
status: unread
---

# Designing Tool Schemas and Scaling Tool Catalogs

```mermaid
flowchart LR
    Q["User Intent"] --> DISC["Tool Discovery / Policy Filter<br/>(500 tools -> Top-k <= 15 allowed)"]
    DISC --> SCH["Prompt with Compact Schemas<br/>(enum · bounds · negative desc)"]
    SCH --> M["LLM Proposes Call"]
    M --> VAL["Pydantic Validation<br/>(extra=forbid, types, bounds)"]
    VAL -->|Invalid| ERR["Actionable Error Hint"] --> M
    VAL -->|Valid| AUTH["Session AuthZ + Idempotency Key<br/>(tenant from token, not model)"]
    AUTH --> EXEC["Execute & Truncate Output"]
```

## 1. The Problem & Intuition

A tool schema is the **agent-computer interface (ACI)**—the contract translating ambiguous natural language into deterministic backend code. Most production tool-use failures are not caused by a weak LLM; they stem from sloppy schemas: vague one-line descriptions, overlapping sibling tools, unconstrained free-text strings, missing bounds, or raw REST wrappers leaking internal database semantics.

At the same time, real enterprises do not have 5 tools—they have 50 to 500 across CRM, billing, Jira, Slack, GitHub, and internal APIs. Dumping 80 raw schemas into every prompt creates two severe failures:
1. **Token bloat & latency**: 80 verbose tools consume 15K–30K input tokens on *every* turn.
2. **Selection accuracy collapse**: Semantically similar tools compete in attention, causing wrong-tool selection and hallucinated parameters.

Finally, exposing write tools introduces two non-negotiable security and correctness requirements: **session-derived authorization** (never let the model pass `user_id` or `tenant_id`) and **idempotency keys** (retries and crash replays must never double-charge or double-send).

---

## 2. First-Principles Mechanics & Math

Before diving into formal schema rules and scaling math, compare two mental models for exposing backend operations. If you wrap raw REST endpoints like `post_refund_v2(user_id, payload_json)` with a one-line docstring, the model constantly guesses missing IDs, passes free-text statuses (`"in_transit"` instead of `"shipped"`), and triggers IDOR security holes. By contrast, when you expose a task-shaped schema with `enum` choices, a 4-sentence positive/negative description, and server-injected identity, a mid-sized model routes accurately on the first try.

### Anatomy of a Bulletproof JSON Schema

Treat tool schemas as prompts paired with strict API types:

| Schema Field | Design Rule | What It Prevents |
| :--- | :--- | :--- |
| `name` | `verb_noun` in `snake_case`, $\le 64$ chars, namespaced (`orders_get`) | Ambiguous intent and name collisions across integrations |
| `description` | 3–6 sentences: what it does, return shape, **when to use**, **when NOT to use** (naming sibling tools), side effects, preconditions | Wrong-tool selection and redundant calls |
| `enum` / `Literal` | Always constrain closed sets (`["pending", "shipped", "delivered"]`) | Invented values like `"in_transit"` or `"almost_done"` |
| `format` & `pattern` | Explicit ISO dates (`YYYY-MM-DD`), regex (`^ord_[a-z0-9]{8}$`), unit suffixes (`amount_cents`) | Unparseable dates (`"3/4"`) and dollar-vs-cent bugs |
| `minimum` / `maximum` | Bound `limit` (`1..20`), `maxLength`, `maxItems` | Unbounded `SELECT *` queries returning 50,000 rows |
| `required` | Only mark fields truly mandatory; document defaults for optional ones | Model fabricating placeholder values to satisfy `required` |
| `additionalProperties: false` | Always set `false` (or Pydantic `extra="forbid"`) | Model inventing phantom flags like `include_deleted: true` |

**Strict mode caveat**: OpenAI (`strict: true`) and Anthropic strict tool use enforce constrained decoding, which requires `additionalProperties: false` and *every* property listed in `required` (optional parameters must use nullable union types like `["string", "null"]` without `default`). As covered in [Lesson 01](01-function-calling-and-execute-respond-loop.md), OpenAI strict mode rejects `pattern`, `minimum`/`maximum`, `format`, and `default`—so keep regex and numeric bounds in `description` + your runtime Pydantic validator while exporting a stripped strict schema to the model. Remember: strict mode guarantees **syntactic shape**, never **semantic validity** (it cannot verify an `order_id` exists).

### Tool Granularity: User Tasks vs. Raw REST

- **Too broad** (`run_sql(query)` or `manage_customer(action, payload)`): Hard to authorize, high blast radius, forces the model to know internal schema details.
- **Too narrow** (`get_order_status`, `get_order_total`, `get_order_carrier`): Causes tool explosion and 4 sequential round trips for one question.
- **Right-sized** (`search_orders`, `get_order`, `request_refund`): Mapped to discrete **user tasks** with separate read and write boundaries so policy can gate writes independently.

### Scaling Past 50 Tools: Token Bloat & Dynamic Discovery

Suppose a catalog has $N = 120$ tools, each averaging $280$ tokens. Sending all tools costs $120 \times 280 = 33{,}600$ tokens per turn. How do you scale?

1. **Role & State Pre-Filtering (Deterministic)**: Filter by the authenticated user's RBAC scopes and the current workflow state *before* building the prompt. If a user is read-only or in the `lookup` state, hide all write tools immediately.
2. **Two-Stage Dynamic Discovery (Tool Search / Semantic Routing)**:
   - Expose a single meta-tool `search_tools(query: str)` (or run embedding/BM25 retrieval over tool descriptions before turn 0) to retrieve the top-$k$ ($k \approx 8\text{–}15$) candidate tools.
   - **Prompt caching tradeoff**: Injecting newly discovered tools mid-conversation invalidates the prefix cache if placed before cached messages. Place static core tools in the cached prefix and append dynamically loaded tools in a later system/developer block or use provider-native deferred tool loading.
3. **Hierarchical Routing**: First route to a domain (Billing, Shipping, Auth) with 4–6 domain categories, then load only that domain's 8–12 tools.

### Programmatic Tool Calling (Code Mode)

Even after shrinking $200$ tools down to $10$, classic JSON tool calling hits a wall on **data-heavy loops and multi-API joins**: checking delivery delays across $40$ shipped orders forces either $40$ sequential LLM round trips or dumping $100\text{ KB}$ of raw order payloads into context. **Programmatic Tool Calling** (often called **Code Mode**, popularized by Anthropic and Cloudflare) inverts the pattern:
- Instead of proposing one JSON call per turn, the model emits **one short Python (or TypeScript) orchestrator snippet** targeting typed RPC stubs (`orders_search(...)`, `shipping_delay_days(...)`).
- An isolated sandbox (container, microVM like Firecracker/gVisor, or Wasm/Pyodide isolate) executes the script's loops, filters, and joins locally, returning **only the condensed final summary** (`{"count": 2, "orders": [...]}`) back into the LLM context window.
- **Economics**: Latency drops from $T \cdot L_{\text{LLM}} + \sum L_{\text{tool}}$ to **$2 \cdot L_{\text{LLM}} + L_{\text{sandbox}}$**, and raw intermediate arrays never consume prompt tokens.
- **Security invariant**: Never hand API secrets or `tenant_id` to generated code. Expose RPC stubs that bind session credentials **outside** the sandbox boundary on the host side.

### Security & Correctness Invariants on Writes

- **Session-derived authorization**: Never accept `user_id`, `account_id`, `tenant_id`, or `is_admin` as model-populated tool arguments. Inject `session.user_id` and `session.tenant_id` in the executor from the verified auth token. Otherwise, prompt injection can trick the model into passing `account_id="victim_123"` (Indirect Object Reference / IDOR).
- **Idempotency keys on writes**: Network timeouts, LLM retries, and agent crash-resumes can replay the exact same tool call. Attach a deterministic `idempotency_key` (e.g., `f"{run_id}:{step_idx}:{tool_call_id}"` or `f"{order_id}:{refund_reason}"` generated by the host or workflow) so downstream payment/email APIs deduplicate replays within an idempotency window.
- **Actionable error envelopes**: Return `{"ok": false, "error": {"code": "INVALID_ARGS", "message": "...", "hint": "...", "retryable": true}}` so the model fixes mistakes in 1 step instead of guessing blindly.

---

## 3. Worked Numerical Example

Consider an enterprise support platform with $N = 100$ tools averaging $250$ tokens each ($25{,}000$ schema tokens total), $P_{\text{sys}} = 500$ tokens, and an average conversation requiring $3$ LLM turns with $150$ incremental context tokens per turn. Assume $\$2.50 / 1\text{M}$ uncached input tokens and $1{,}000{,}000$ conversations/month.

**Baseline (All 100 tools sent uncached on every turn):**
- Input tokens per conversation:
  - Turn 0: $500 + 25{,}000 + 50 = 25{,}550$
  - Turn 1: $25{,}550 + 150 = 25{,}700$
  - Turn 2: $25{,}700 + 150 = 25{,}850$
  - Total = $77{,}100$ input tokens/convo.
- Monthly input cost: $10^6 \times 0.0771\text{ M} \times \$2.50 = \$192{,}750/\text{month}$.
- Selection accuracy drops noticeably above ~20–30 overlapping tools.

**Optimized (Policy filter + semantic `top-k = 10` discovery via 1 lightweight retrieval step):**
- Pre-filter + embedding lookup selects $10$ relevant tools: $S_{\text{tools}} = 10 \times 250 = 2{,}500$ tokens.
- Input tokens per conversation:
  - Turn 0: $500 + 2{,}500 + 50 = 3{,}050$
  - Turn 1: $3{,}050 + 150 = 3{,}200$
  - Turn 2: $3{,}200 + 150 = 3{,}350$
  - Total = $9{,}600$ input tokens/convo (**87.5% token reduction**).
- Monthly input cost (even before prompt caching): $10^6 \times 0.0096\text{ M} \times \$2.50 = \$24{,}000/\text{month}$—saving **$\$168{,}750/\text{month}$** while dramatically improving tool-selection accuracy.

---

## 4. Minimal Code Pattern

Three complementary production building blocks: (A) single-source-of-truth Pydantic validation with session-derived authorization and idempotency keys, (B) a runnable **Dynamic Top-$K$ Tool Selector** (RBAC/domain pre-filter + BM25 + optional embedding similarity) benchmarked across $220$ tools, and (C) a **Programmatic Tool Calling / Code Mode** RPC dispatcher.

```python
# --- A. Pydantic Contract + Session AuthZ + Idempotency Key (pydantic >= 2.0) ---
from __future__ import annotations

from typing import Any, Literal
from pydantic import BaseModel, ConfigDict, Field, ValidationError


class IssueRefundArgs(BaseModel):
    model_config = ConfigDict(extra="forbid")
    order_id: str = Field(
        pattern=r"^ord_[a-z0-9]{8}$",
        description="Order ID obtained from orders_search or orders_get. Never guess.",
    )
    amount_cents: int = Field(gt=0, le=50_000, description="Refund amount in integer cents (max 50000 = $500).")
    reason: Literal["damaged", "late", "wrong_item", "other"]


REFUND_TOOL_DEF = {
    "type": "function",
    "function": {
        "name": "billing_issue_refund",
        "description": (
            "Issue a partial or full refund up to $500 for a customer order. Irreversible financial write. "
            "Use ONLY after verifying eligibility with orders_get. "
            "Do NOT use for refunds over $500 (escalate to human) or subscription cancellations."
        ),
        # Note: For OpenAI strict=True, strip unsupported pattern/gt/le or use Literal-only schema
        "parameters": IssueRefundArgs.model_json_schema(),
    },
}


def execute_issue_refund(raw_args: dict[str, Any], session: dict[str, Any], run_id: str, call_id: str, payment_gateway: Any) -> dict[str, Any]:
    # 1. Enforce RBAC in code (defense-in-depth even if tool was hidden by selector)
    if "refunds:write" not in session["scopes"]:
        return {"ok": False, "error": {"code": "FORBIDDEN", "message": "User lacks refunds:write.", "retryable": False}}

    # 2. Validate shape & bounds
    try:
        args = IssueRefundArgs.model_validate(raw_args)
    except ValidationError as e:
        err = e.errors()[0]
        return {
            "ok": False,
            "error": {
                "code": "INVALID_ARGS",
                "field": ".".join(map(str, err["loc"])),
                "message": err["msg"],
                "hint": "Use ord_xxxxxxxx format and integer cents <= 50000.",
                "retryable": True,
            },
        }

    # 3. Ownership check from SESSION (never from model args) + deterministic idempotency key
    tenant_id = session["tenant_id"]
    idem_key = f"{tenant_id}:{run_id}:billing_issue_refund:{call_id}"
    return payment_gateway.refund(
        tenant_id=tenant_id,
        order_id=args.order_id,
        amount_cents=args.amount_cents,
        reason=args.reason,
        idempotency_key=idem_key,
    )
```

```python
# --- B. Runnable Dynamic Top-K Tool Selector (200+ tool registry -> bounded Top-K) ---
from __future__ import annotations

import math
import re
from collections import Counter
from dataclasses import dataclass
from typing import Optional


@dataclass
class ToolSpec:
    name: str
    domain: str
    required_scope: str
    description: str
    schema_tokens: int
    embedding: Optional[list[float]] = None


def _tokenize(text: str) -> list[str]:
    return re.findall(r"[a-z0-9]+", text.lower().replace("_", " "))


def _cosine(a: list[float], b: list[float]) -> float:
    dot = sum(x * y for x, y in zip(a, b))
    na = math.sqrt(sum(x * x for x in a))
    nb = math.sqrt(sum(y * y for y in b))
    return dot / (na * nb) if na and nb else 0.0


class DynamicToolSelector:
    """Tag/RBAC pre-filter + BM25 lexical (+ optional cosine) top-K selector."""

    def __init__(self, tools: list[ToolSpec], k1: float = 1.5, b: float = 0.75) -> None:
        self.tools = tools
        self.k1 = k1
        self.b = b
        self.docs = [_tokenize(f"{t.name} {t.domain} {t.description}") for t in tools]
        self.tfs = [Counter(doc) for doc in self.docs]
        self.avg_dl = sum(len(doc) for doc in self.docs) / max(len(self.docs), 1)
        df: Counter[str] = Counter()
        for tf in self.tfs:
            for term in tf:
                df[term] += 1
        n = len(tools)
        self.idf = {t: math.log((n - freq + 0.5) / (freq + 0.5) + 1.0) for t, freq in df.items()}

    def _bm25(self, idx: int, q_terms: list[str]) -> float:
        tf = self.tfs[idx]
        dl = len(self.docs[idx])
        score = 0.0
        for term in q_terms:
            freq = tf.get(term, 0)
            if freq == 0:
                continue
            idf = self.idf.get(term, 0.0)
            denom = freq + self.k1 * (1.0 - self.b + self.b * dl / max(self.avg_dl, 1.0))
            score += idf * (freq * (self.k1 + 1.0)) / denom
        return score

    def select(
        self,
        query: str,
        user_scopes: set[str],
        allowed_domains: Optional[set[str]] = None,
        query_embedding: Optional[list[float]] = None,
        top_k: int = 8,
    ) -> list[ToolSpec]:
        q_terms = _tokenize(query)
        scored: list[tuple[float, ToolSpec]] = []
        for idx, tool in enumerate(self.tools):
            if tool.required_scope not in user_scopes:
                continue
            if allowed_domains is not None and tool.domain not in allowed_domains:
                continue
            bm25 = self._bm25(idx, q_terms)
            if query_embedding is not None and tool.embedding is not None:
                score = 0.6 * min(bm25 / 10.0, 1.0) + 0.4 * _cosine(query_embedding, tool.embedding)
            else:
                score = bm25
            scored.append((score, tool))
        scored.sort(key=lambda pair: pair[0], reverse=True)
        return [tool for _, tool in scored[:top_k]]


if __name__ == "__main__":
    domains = ["orders", "billing", "shipping", "crm", "jira", "github", "slack", "analytics"]
    catalog = [
        ToolSpec("orders_get", "orders", "orders:read", "Fetch order status and items by order_id.", 240),
        ToolSpec("billing_issue_refund", "billing", "refunds:write", "Issue partial or full refund up to $500.", 280),
        ToolSpec("shipping_track_package", "shipping", "shipping:read", "Check carrier tracking delay and ETA.", 250),
    ] + [
        ToolSpec(f"{domains[i % 8]}_op_{i}", domains[i % 8], f"{domains[i % 8]}:read", f"Internal tool {i}.", 250)
        for i in range(217)
    ]
    picked = DynamicToolSelector(catalog).select(
        "Need refund and tracking delay for order",
        user_scopes={"orders:read", "shipping:read", "refunds:write"},
        top_k=8,
    )
    print(f"Selected {len(picked)}/{len(catalog)} tools; tokens={sum(t.schema_tokens for t in picked)} vs {sum(t.schema_tokens for t in catalog)}")
    print("Top 3:", [t.name for t in picked[:3]])
```

```python
# --- C. Programmatic Tool Calling (Code Mode): Host RPC Stubs + Sandbox Boundary ---
from __future__ import annotations

import ast
from typing import Any, Callable

FORBIDDEN_NODES = (ast.Import, ast.ImportFrom, ast.Global, ast.Nonlocal, ast.With, ast.AsyncWith)


def validate_code_mode_ast(code: str) -> None:
    """Fast pre-screen; in production ALWAYS execute inside an isolated container/microVM/Wasm sandbox."""
    tree = ast.parse(code, mode="exec")
    for node in ast.walk(tree):
        if isinstance(node, FORBIDDEN_NODES):
            raise ValueError(f"Disallowed syntax: {type(node).__name__}")
        if isinstance(node, ast.Attribute) and node.attr.startswith("__"):
            raise ValueError("Disallowed dunder attribute")
        if isinstance(node, ast.Name) and node.id.startswith("__"):
            raise ValueError("Disallowed dunder identifier")


def execute_code_mode(
    code: str,
    session: dict[str, Any],
    rpc_factories: dict[str, Callable[[dict[str, Any]], Callable[..., Any]]],
) -> Any:
    validate_code_mode_ast(code)
    safe_builtins = {"len": len, "sum": sum, "min": min, "max": max, "sorted": sorted, "round": round, "range": range}
    env: dict[str, Any] = {"__builtins__": safe_builtins}
    # Bind tenant_id & scopes inside host RPC stubs; generated script never touches secrets
    for name, factory in rpc_factories.items():
        env[name] = factory(session)
    exec(compile(code, "<code_mode>", "exec"), env, env)
    if "main" not in env or not callable(env["main"]):
        raise ValueError("Script must define main()")
    return env["main"]()
```

---

## 5. Failure Modes, Tradeoffs & Production Reality

| Failure Mode | Example | Fix |
| :--- | :--- | :--- |
| **IDOR via model-supplied identity** | Model accepts `user_id="u_999"` from prompt injection | Remove `user_id`/`tenant_id` from schema; inject exclusively from verified session |
| **Duplicate financial writes** | Retry after 504 timeout issues refund twice | Bind deterministic `idempotency_key` in host executor; enforce unique constraint downstream |
| **Schema-validator drift** | JSON Schema allows `limit=100`, backend asserts `<= 20` | Generate schemas directly from Pydantic/Zod models in CI |
| **Boolean flag confusion** | `delete_user(user_id, force=True, dry_run=False)` | Split into distinct explicit tools (`preview_delete` vs `commit_delete`) or use clear `enum` modes |
| **Over-broad `required` list** | `placed_after` marked required when user asks `"last order"` | Keep optional filters out of `required` (or nullable in strict mode) with documented defaults |
| **Unbounded result dumps** | Search returns 400 rows (60KB JSON), blowing context | Cap `limit <= 20`, return summary fields + `next_cursor`, strip HTML/internal UUIDs, or use Code Mode |
| **In-process `exec()` for Code Mode** | Sandbox escape reads env secrets or hangs worker | Never rely on AST filtering alone; run generated code in an isolated Firecracker/gVisor/Wasm sandbox with timeouts and host-bound RPC stubs |

**Evaluation discipline**: Maintain a 50–200 case tool-selection benchmark testing ambiguous queries, missing arguments (verifying the model asks a clarification question instead of guessing), and out-of-scope queries (verifying `tool=None`). Run this eval on every schema edit and model upgrade—selection behavior shifts across model checkpoints.

---

## 6. Interview Angles

### Q1 (Easy): What makes a good tool description, and why do negative descriptions matter?
**Answer:** A tool description is a prompt read on every turn. It should cover four things: (1) what the tool does and its return shape/bounds, (2) explicit trigger conditions ("when to use"), (3) **negative boundaries** ("when NOT to use" and which sibling tool to call instead), and (4) side effects/preconditions. Negative descriptions are the highest-leverage fix for overlapping tools (e.g., `get_current_weather` vs `get_forecast`) because models match intent semantically; without explicit disambiguation, two similar descriptions split probability mass and cause frequent misrouting.

- **Cross-questions to expect:**
  - *Why shouldn't you just copy-paste your internal Swagger/OpenAPI docstrings?* — API docs describe implementation details ("Wrapper for `/v2/ord`") rather than user intents, sibling disambiguation, or precondition sequences.
  - *How do you keep schemas and runtime validation in sync?* — Generate the JSON Schema directly from a single source of truth like Pydantic (`model_json_schema()`) or Zod.
- **Trap:** Treating `description` as developer documentation rather than an active part of the model's prompt.

### Q2 (Medium): Why must `user_id` or `tenant_id` never be a parameter in a tool schema, and how do you make write tools safe against retries?
**Answer:** Any parameter in the tool schema can be populated or altered by the model—including via indirect prompt injection inside retrieved emails, tickets, or webpages. If `tenant_id` is a tool argument, an attacker can instruct the model to query `tenant_id="competitor"`. Identity and authorization scopes must come strictly from the authenticated application session outside the model's control. For write safety against network timeouts or workflow replays, the host executor must attach a deterministic **idempotency key** (derived from `run_id`, step/call ID, or business key) to every mutating downstream call.

- **Cross-questions to expect:**
  - *Wait—what if the user is an admin intentionally looking up a specific customer?* — Even then, pass `target_customer_id` as the search target while still passing `admin_actor_id` and `admin_scopes` from the verified session so the backend enforces RBAC and records an audit trail.
  - *Where should the idempotency key come from—the LLM or the host?* — Always the host (or deterministic workflow state), because an LLM retrying a step generates a fresh random string if asked to invent a key.
- **Trap:** Asking the model to generate a `uuid` idempotency key in its tool arguments—on a retry, the model will either invent a new UUID or copy an old one inconsistently.

### Q3 (Hard): Your agent has grown to 150 internal tools, causing 35K schema tokens per turn and 20% wrong-tool errors. How do you redesign the tool layer without hurting prompt caching or security?
**Answer:** Combine three layers:
1. **Hard policy pre-filtering**: Immediately prune tools the current user's role or current state-machine phase is not permitted to run (often cuts 150 tools down to 30–40).
2. **Consolidation & granularity cleanup**: Merge redundant CRUD endpoints into task-oriented tools (`search_X`, `get_X`) so the catalog shrinks structurally.
3. **Two-stage dynamic discovery with cache-safe placement**: Keep 3–5 universal tools plus a `discover_tools(intent)` meta-tool in the static cached system prefix, OR run a fast semantic/BM25 pre-pass before turn 0 to select the top $k \le 12$ tools for that session. Crucially, do not mutate the top-level `tools` array mid-conversation if doing so breaks your provider's KV prefix cache; instead, inject newly discovered schemas in a subsequent user/tool message or use provider deferred-loading features, while still re-checking RBAC at execution time.

- **Cross-questions to expect:**
  - *If you hide tools from the prompt, why do you still need to check permissions at execution time?* — Because the model can hallucinate or be prompt-injected into emitting the name of a hidden tool it saw in earlier turns or pretraining.
  - *How do you evaluate whether your dynamic discovery helped or hurt?* — Run a 100+ query tool-selection eval measuring recall@k of the retriever, end-to-end tool-selection accuracy, unnecessary-call rate, and clarification precision.
- **Trap:** Mutating the prefix tool list on every single turn of a multi-turn loop, accidentally busting prompt caching and making total cost *higher* than before.

---

## 7. Takeaways & Connections

- **Schemas are prompts + contracts**: Combine `verb_noun` names, 3–6 sentence descriptions with negative boundaries, `enum`s, bounds, and `additionalProperties: false` from a single Pydantic/Zod source of truth.
- **Scale via filtering, discovery & Code Mode**: Keep active tools $\le 15\text{–}20$ per turn using role/state pre-filtering and dynamic top-$k$ retrieval without breaking prefix cache stability, and switch to Programmatic Tool Calling (Code Mode) when workflows loop over or join large result sets.
- **Security & reliability live in the executor**: Derive tenant/user identity from the session, return actionable error hints (`code`, `hint`, `retryable`), and attach deterministic idempotency keys to writes.
- **Next steps**: See how tool schemas are served across application boundaries in [Model Context Protocol (MCP)](../06-tool-use-and-protocols/03-model-context-protocol-mcp.md), and how structured outputs enforce JSON shapes in [Structured Outputs & Constrained Decoding](../02-python-and-api-foundations/04-structured-outputs-and-constrained-decoding.md).
