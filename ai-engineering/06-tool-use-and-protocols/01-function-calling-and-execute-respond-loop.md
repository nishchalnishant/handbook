---
module: "06 — Tool Use & Interoperability Protocols"
topic: "Function Calling and the Execute-Respond Loop"
subtopic: "Model Proposals, Wire Formats, Control Modes, and Loop Invariants"
prerequisites: ["../02-python-and-api-foundations/03-llm-api-mechanics-and-parameters.md", "../02-python-and-api-foundations/04-structured-outputs-and-constrained-decoding.md"]
difficulty: beginner
tags: ["function-calling", "tool-use", "execute-respond-loop", "tool-choice", "parallel-tool-calls", "wire-formats"]
status: unread
---

# Function Calling and the Execute-Respond Loop

```mermaid
sequenceDiagram
    participant U as "User"
    participant A as "Application Host (Your Code)"
    participant M as "LLM API"
    participant S as "External System (DB / API)"
    U->>A: "What is the weather in Tokyo and London?"
    A->>M: "messages + tools schema + tool_choice"
    M-->>A: "stop_reason: tool_use [call_1(Tokyo), call_2(London)]"
    A->>A: "Parse JSON -> Pydantic Validate -> Authorize"
    par "Parallel Execution"
        A->>S: "GET /weather?city=Tokyo"
        A->>S: "GET /weather?city=London"
    end
    S-->>A: "JSON payloads (or structured error)"
    A->>M: "tool_result(call_1), tool_result(call_2)"
    M-->>A: "stop_reason: end_turn (Synthesized answer)"
    A-->>U: "Tokyo is 22C sunny; London is 14C rainy."
```

## 1. The Problem & Intuition

Large language models are pure sequence-to-sequence text predictors over tokens in their context window. Left on their own, they cannot query live database rows, inspect current inventory, execute arithmetic reliably without precision loss, or trigger side effects like issuing refunds or sending emails. Retrieval-Augmented Generation (RAG) adds read-only static context before generation, yet fails whenever the required data depends on runtime parameters, live transactional state, or active state mutation.

**Function calling** (also called **tool use**) solves this by splitting responsibility across a strict architectural boundary:

> **The model proposes; your application executes.**

The LLM never runs code or touches external networks directly. Instead, you supply tool definitions (name, description, JSON Schema parameters) in the prompt payload, and the model emits a structured JSON intent (`name` + `arguments`) coupled with a unique `call_id`. Your application parses, validates, authorizes, executes, logs, and returns the outcome back into the conversation loop as data.

| Task | Plain LLM Call? | Tool Use Required? | Why |
| :--- | :--- | :--- | :--- |
| Explain how HTTP 429 retries work | Yes | No | Static parametric knowledge from pretraining |
| Draft a customer apology email | Yes | No | Pure text synthesis |
| Check order `ord_8812` shipping status | No | Yes (Read tool) | Requires live private database state |
| Issue a \$49 refund to Visa ending 42 | No | Yes (Write tool) | Mutates external financial state |

---

## 2. First-Principles Mechanics & Math

Before writing the general equations, picture a single concrete round trip for `"What is the weather in Tokyo?"`. Your app sends `1` user message plus `1` tool schema (`get_weather`); the model halts text generation and emits a tiny structured proposal (`id="call_1", name="get_weather", args={"location": "Tokyo, Japan", "units": null}`); your code runs `GET /weather` over HTTPS and appends `{role: "tool", tool_call_id: "call_1", content: '{"temp": 22}'}` to the conversation; finally, the model reads that observation and writes the plain-English answer. Every agentic loop in production—whether 2 steps or 50—is simply this handshake repeated until the model stops proposing calls.

### The Four-Phase Execute-Respond Loop

Every tool-using system implements the same state transition loop:

1. **Advertise**: Inject $K$ tool schemas $\mathcal{T} = \{T_1, \dots, T_K\}$ into the model request alongside message history $H_t$.
2. **Propose**: The model samples either a final text response ($a_t = \emptyset$) or a set of $m_t \ge 1$ tool calls $C_t = \{(id_j, \text{name}_j, \text{args}_j)\}_{j=1}^{m_t}$, halting generation with a tool-use stop reason.
3. **Validate & Execute**: The host parses `args_j`, validates against application-owned schemas and session permissions, executes the underlying implementation (sequentially or concurrently), and captures either a JSON result or a structured error.
4. **Respond**: The host appends the assistant's tool-call message and **one tool-result message per `id_j`** to form $H_{t+1}$, then re-invokes the model until $C_t = \emptyset$ or a hard step limit $T_{\max}$ triggers.

### Provider Wire Formats

While the semantics are identical, each provider serializes tool proposals and results differently:

| Provider API | Tool Call Shape (Model $\to$ App) | Stop Signal | Tool Result Shape (App $\to$ Model) |
| :--- | :--- | :--- | :--- |
| **OpenAI Chat Completions** | `choices[0].message.tool_calls[i]` (`id`, `function.name`, `function.arguments` as JSON string) | `finish_reason == "tool_calls"` | `{"role": "tool", "tool_call_id": id, "content": json_str}` |
| **OpenAI Responses** | Output item `{"type": "function_call", "call_id": ..., "name": ..., "arguments": ...}` | `response.output` contains `function_call` items | Input item `{"type": "function_call_output", "call_id": ..., "output": json_str}` |
| **Anthropic Messages** | Content block `{"type": "tool_use", "id": ..., "name": ..., "input": dict}` | `stop_reason == "tool_use"` | `{"role": "user", "content": [{"type": "tool_result", "tool_use_id": id, "content": ...}]}` |
| **Google Gemini** | `Part(function_call=FunctionCall(name=..., args=dict))` | `function_call` present in `candidates[0].content.parts` | `Part(function_response=FunctionResponse(name=..., response=dict))` |

### OpenAI `strict: true` Schema Rules (Avoiding HTTP 400s)

When enabling OpenAI's constrained-decoding mode (`"strict": True` on a function definition), the API compiles your JSON Schema into a context-free grammar ahead of generation and rejects any unsupported construct with `HTTP 400 Invalid schema`:
- **Object closure**: Every object schema must set `"additionalProperties": false` (in Pydantic v2: `model_config = ConfigDict(extra="forbid")`).
- **All properties must be `required`**: OpenAI strict mode forbids omitting keys from `"required"`. Represent optional fields as nullable unions (`Optional[Literal[...]]` $\to$ `anyOf: [..., {"type": "null"}]`) **without** a `"default"` value, and apply the default inside your Python function (`units or "celsius"`).
- **No `"default"` or regex/numeric keywords**: `"default"`, `"pattern"`, `"minLength"`, `"maxLength"`, `"minimum"`, `"maximum"`, `"format"`, and `"oneOf"` trigger strict schema validation failures. Replace regex enums like `pattern="^(celsius|fahrenheit)$"` with `Literal["celsius", "fahrenheit"]` (`"enum"`), and enforce regex/range checks inside your application-side Pydantic runtime validator after decoding.

### Controlling Selection with `tool_choice` and Parallelism

| Mode | OpenAI Syntax | Anthropic Syntax | Behavior & Use Case |
| :--- | :--- | :--- | :--- |
| **Auto (default)** | `"auto"` | `{"type": "auto"}` | Model chooses direct text or $\ge 1$ tool calls. Standard conversational mode. |
| **None** | `"none"` | Omit tools or prompt | Forces plain text output. Critical when `max_steps` is hit and you want a graceful final summary. |
| **Required / Any** | `"required"` | `{"type": "any"}` | Model **must** call at least one tool. Prevents hallucinated answers without grounding. |
| **Forced specific** | `{"type": "function", "function": {"name": "X"}}` | `{"type": "tool", "name": "X"}` | Forces a single named tool. Useful for deterministic state-machine steps or schema extraction. |

Parallel tool calling (`parallel_tool_calls=True` in OpenAI; default in Anthropic unless `disable_parallel_tool_use: True`) allows the model to emit $m_t > 1$ independent calls in a single turn.

### Token & Latency Economics

Let $P_{\text{sys}}$ be the system prompt tokens, $S_{\text{tools}} = \sum_{k=1}^K \text{tok}(T_k)$ be the tool schema overhead, $u_0$ be user query tokens, $c_t$ be assistant tool-call tokens at turn $t$, and $r_t$ be returned tool-result tokens at turn $t$. Across $T$ tool-calling rounds followed by a final answer turn ($T+1$ model calls total), cumulative input tokens scale quadratically in $T$ if context is uncached and unpruned:

$$N_{\text{input}}^{\text{total}} = \sum_{t=0}^{T} \left( P_{\text{sys}} + S_{\text{tools}} + u_0 + \sum_{i=1}^{t} (c_i + r_i) \right) = (T+1)(P_{\text{sys}} + S_{\text{tools}} + u_0) + \sum_{t=1}^{T} (T + 1 - t)(c_t + r_t)$$

Total wall-clock latency across $T$ turns with $m_t$ parallel calls per turn is:

$$L_{\text{total}} = \sum_{t=0}^{T} L_{\text{LLM}}^{(t)} + \sum_{t=1}^{T} \max_{j=1 \dots m_t} L_{\text{tool}}^{(t, j)}$$

Notice why parallelization matters: $m_t$ independent tools execute in $\max_j L_{\text{tool}}^{(t,j)}$ rather than $\sum_j L_{\text{tool}}^{(t,j)}$, and eliminate $m_t - 1$ extra LLM round trips $L_{\text{LLM}}$.

### Loop Invariants (Non-Negotiable)

1. **1-to-1 `tool_call_id` conservation**: Every `tool_call` / `tool_use` block emitted by the model **must** receive exactly one matching result carrying the exact ID. Dropping an ID or mismatching it causes a `400 Bad Request` on the next API call.
2. **Errors as data, never unhandled exceptions**: Tool failures (`ValidationError`, `TimeoutError`, `404`) must be serialized into `{"ok": false, "error": ...}` (or `is_error=True` in Anthropic) so the model can self-correct arguments or explain the failure honestly.
3. **Hard step cap (`max_steps`)**: Never run `while True` without a bounded iteration counter; on exhaustion, issue one final call with `tool_choice="none"` to synthesize a best-effort partial answer.
4. **Sequential writes vs. parallel reads**: Disable parallel calls (`parallel_tool_calls=False`) or serialize execution in code whenever tools mutate shared state with ordering dependencies.

---

## 3. Worked Numerical Example

Suppose a support agent handles a multi-city comparison query: *"Compare current weather in Tokyo, London, and Paris, and convert Tokyo's temperature to Fahrenheit."*

- **Setup**: $P_{\text{sys}} = 600$ tokens, $K = 8$ tools averaging $250$ tokens each $\implies S_{\text{tools}} = 2{,}000$ tokens, user query $u_0 = 30$ tokens.
- **Per-call profile**: LLM latency $L_{\text{LLM}} = 0.9\text{ s}$; weather API $L_{\text{tool}} = 0.4\text{ s}$; assistant call generation $c_t = 45$ tokens per call; weather payload $r_t = 120$ tokens per call.
- **Pricing**: $\$3.00 / 1\text{M}$ input tokens (uncached), $\$0.30 / 1\text{M}$ cached prefix tokens (90% discount), $\$15.00 / 1\text{M}$ output tokens.

**Case A — Sequential execution ($m_t = 1$, 3 weather calls + 1 answer = 4 LLM turns):**
- Turn 0 input: $600 + 2{,}000 + 30 = 2{,}630$ tok; output: $45$ tok.
- Turn 1 input: $2{,}630 + (45 + 120) = 2{,}795$ tok; output: $45$ tok.
- Turn 2 input: $2{,}795 + 165 = 2{,}960$ tok; output: $45$ tok.
- Turn 3 input: $2{,}960 + 165 = 3{,}125$ tok; output (final answer): $110$ tok.
- **Total uncached input**: $2{,}630 + 2{,}795 + 2{,}960 + 3{,}125 = 11{,}510$ tok. **Total output**: $245$ tok.
- **Total latency**: $4(0.9\text{ s}) + 3(0.4\text{ s}) = 4.8\text{ s}$.

**Case B — Parallel execution ($m_1 = 3$ calls in Turn 0, then 1 final answer = 2 LLM turns):**
- Turn 0 input: $2{,}630$ tok; output (3 parallel calls): $3 \times 45 = 135$ tok.
- Turn 1 input: $2{,}630 + 3(45 + 120) = 3{,}125$ tok; output: $110$ tok.
- **Total uncached input**: $2{,}630 + 3{,}125 = 5{,}755$ tok (**50% reduction**).
- **With prompt caching** on the $2{,}600$-token prefix ($P_{\text{sys}} + S_{\text{tools}}$): Turn 0 writes prefix ($2{,}600$ at full price or small cache-write fee) + $30$ uncached; Turn 1 hits $2{,}600$ cached tokens ($2{,}600 \times \$0.30/1\text{M} = \$0.00078$) + $525$ uncached.
- **Total latency**: $2(0.9\text{ s}) + \max(0.4, 0.4, 0.4)\text{ s} = 2.2\text{ s}$ (**54% faster**).

---

## 4. Minimal Code Pattern

Below is a clean, production-grade OpenAI Chat Completions execute-respond loop (`openai >= 1.40`, `pydantic >= 2.0`) enforcing OpenAI `strict: True` schema compatibility, runtime validation, parallel execution via `asyncio.gather`, error-as-data recovery, 1-to-1 ID matching, and graceful step-cap fallback:

```python
from __future__ import annotations

import asyncio
import json
from typing import Any, Callable, Literal, Optional

from openai import AsyncOpenAI
from pydantic import BaseModel, ConfigDict, Field, ValidationError


# Strict-mode compliant schema: extra="forbid", every field required, no "default" or "pattern"
class WeatherArgs(BaseModel):
    model_config = ConfigDict(extra="forbid")

    location: str = Field(description="City and country, e.g., 'Tokyo, Japan'")
    units: Optional[Literal["celsius", "fahrenheit"]] = Field(
        description="Temperature unit. Pass null when the user does not specify."
    )


async def get_weather(location: str, units: Optional[str] = None) -> dict[str, Any]:
    await asyncio.sleep(0.05)  # simulated async API call
    resolved_units = units or "celsius"
    return {
        "location": location,
        "temp": 22 if resolved_units == "celsius" else 72,
        "units": resolved_units,
    }


TOOLS = [
    {
        "type": "function",
        "function": {
            "name": "get_weather",
            "description": "Get live current weather. Use for 'now/today'. Do not use for multi-day forecasts.",
            "parameters": WeatherArgs.model_json_schema(),
            "strict": True,
        },
    }
]
REGISTRY: dict[str, tuple[type[BaseModel], Callable[..., Any]]] = {
    "get_weather": (WeatherArgs, get_weather),
}


async def execute_one(call: Any) -> dict[str, str]:
    entry = REGISTRY.get(call.function.name)
    if entry is None:
        payload = {"ok": False, "error": "UNKNOWN_TOOL", "hint": f"Unknown tool '{call.function.name}'."}
        return {"role": "tool", "tool_call_id": call.id, "content": json.dumps(payload)}

    schema_cls, fn = entry
    try:
        raw = json.loads(call.function.arguments)
        args = schema_cls.model_validate(raw)
        result = await asyncio.wait_for(fn(**args.model_dump()), timeout=10.0)
        payload = {"ok": True, "data": result}
    except (json.JSONDecodeError, ValidationError) as e:
        payload = {"ok": False, "error": "INVALID_ARGS", "message": str(e), "retryable": True}
    except asyncio.TimeoutError:
        payload = {"ok": False, "error": "TIMEOUT", "message": "Upstream timed out.", "retryable": True}
    except Exception as e:
        payload = {"ok": False, "error": type(e).__name__, "message": str(e), "retryable": False}

    return {"role": "tool", "tool_call_id": call.id, "content": json.dumps(payload)}


async def run_tool_loop(
    user_query: str,
    client: Optional[AsyncOpenAI] = None,
    max_steps: int = 6,
) -> str:
    client = client or AsyncOpenAI()
    messages: list[dict[str, Any]] = [
        {"role": "system", "content": "Answer accurately. Call tools only for live data."},
        {"role": "user", "content": user_query},
    ]
    for _ in range(max_steps):
        resp = await client.chat.completions.create(
            model="gpt-4.1-mini", messages=messages, tools=TOOLS, tool_choice="auto"
        )
        msg = resp.choices[0].message
        messages.append(msg.model_dump(exclude_none=True))

        if not msg.tool_calls:
            return msg.content or ""

        # Execute all independent calls in this turn concurrently; preserve 1-to-1 tool_call_id
        tool_msgs = await asyncio.gather(*(execute_one(c) for c in msg.tool_calls))
        messages.extend(tool_msgs)

    # Step cap reached: force text synthesis without tools
    messages.append({"role": "user", "content": "Step limit reached. Summarize what you know and what failed."})
    final = await client.chat.completions.create(
        model="gpt-4.1-mini", messages=messages, tools=TOOLS, tool_choice="none"
    )
    return final.choices[0].message.content or ""
```

---

## 5. Failure Modes, Tradeoffs & Production Reality

| Failure Mode | Symptom | Root Cause | Production Mitigation |
| :--- | :--- | :--- | :--- |
| **Missing `tool_call_id` response** | HTTP 400 API error on next turn | Partial exception broke loop before appending all tool results | Wrap per-call execution in `try/except`; guarantee every ID produces one tool message |
| **Strict-mode HTTP 400 on schema** | API rejects request before generation | `"default"`, `"pattern"`, missing `"required"`, or missing `additionalProperties: false` | Use `extra="forbid"`, nullable `Optional[Literal[...]]` without `default`, and move regex/range checks to runtime Pydantic |
| **Hallucinated / malformed JSON args** | `json.loads` or Pydantic fails | Unconstrained decoding or ambiguous parameter descriptions | Enable `strict: true` (constrained decoding) + return `INVALID_ARGS` with correction hint |
| **Unnecessary tool calls** | Model calls `search_web` for `"2 + 2"` | Overly broad description or `tool_choice="required"` left active | Add negative boundaries ("Only use for live data"); reserve `"required"` for specific steps |
| **Write race conditions** | Double refund or out-of-order updates | Parallel tool calls emitted for mutating operations | Set `parallel_tool_calls=False` when writes are present; enforce idempotency keys |
| **Prompt injection in tool results** | Model leaks data or runs unintended calls | Untrusted external text returned inside `tool_result` | Isolate in dedicated `tool` role; enforce authorization and risk gates in host code |
| **Context explosion from retries** | Latency spikes and premature truncation | Verbose stack traces or 50KB raw API blobs returned to context | Return compact JSON envelopes; cap payload size and truncate with pagination cursors |

**What breaks first at scale**: Unbounded tool output sizes and sequential round trips. Returning a 20KB HTML/JSON dump on step 1 multiplies input token costs across every subsequent step of the conversation. Trim payloads at the executor boundary before appending them to `messages`.

---

## 6. Interview Angles

### Q1 (Easy): Who executes a function call, and what happens if the tool throws an exception?
**Answer:** The model never executes anything—it only emits a structured JSON proposal containing the tool name and arguments. The application host validates, authorizes, and runs the actual function. If the function raises an exception (invalid arguments, timeout, upstream 500), the host must **not** crash the loop or omit the response; instead, it catches the error and returns a structured error payload (`{"ok": false, "error": ..., "retryable": ...}`) linked to that exact `tool_call_id` so the model can self-correct or inform the user.

- **Cross-questions to expect:**
  - *What happens if the model emits 3 parallel tool calls and 1 of them throws?* — You still must return 3 `tool` messages matching all 3 IDs (2 with results, 1 with the structured error); omitting the failed one triggers a 400 API validation error.
  - *When do you use `tool_choice="none"` vs omitting `tools`?* — Setting `tool_choice="none"` keeps the `tools` prefix intact so prompt caching stays warm while forcing a text-only final response.
- **Trap:** Saying "the LLM calls the API directly" or "let Python exceptions propagate out of the loop to trigger an HTTP 500." Letting the model read structured errors enables single-turn self-repair.

### Q2 (Medium): Why do OpenAI Chat Completions, Responses API, and Anthropic Messages require different wrapper code, and what loop invariants stay identical across all of them?
**Answer:** Wire serialization differs: Chat Completions puts tool calls in `message.tool_calls` (with stringified JSON arguments) and expects `role: "tool"` messages; OpenAI Responses uses `function_call` and `function_call_output` items; Anthropic uses `tool_use` content blocks (already parsed dicts) with `stop_reason == "tool_use"` and expects `tool_result` blocks inside a `role: "user"` message. Despite syntax differences, four invariants are universal: (1) exact 1-to-1 matching between call IDs and result IDs, (2) errors returned as data, (3) hard step/budget caps with graceful fallback, and (4) host-side validation and authorization independent of model arguments.

- **Cross-questions to expect:**
  - *Why does OpenAI pass `function.arguments` as a JSON string instead of a dict?* — Because streaming token deltas emit raw JSON characters incrementally, making malformed partial JSON inspectable on truncation.
  - *How does `strict: true` change what you still have to validate in code?* — Strict mode uses grammar-constrained decoding to guarantee JSON *shape* (types, required keys), not semantic *truth* (whether `order_id` exists or belongs to the current user).
- **Trap:** Assuming `strict: true` eliminates the need for server-side Pydantic validation and ownership checks.

### Q3 (Hard): A multi-turn agent takes 12 seconds and costs \$0.08 per request because it runs 5 sequential tool turns with 40 tools defined. How do you cut both latency and cost by >50% without changing the underlying model?
**Answer:** Attack both terms of the quadratic token equation and latency sum:
1. **Parallelize independent calls**: Ensure `parallel_tool_calls=True` and execute returned calls concurrently with `asyncio.gather`, collapsing 5 sequential turns into 1–2 turns and reducing tool latency from $\sum L_i$ to $\max L_i$.
2. **Enable prompt caching**: Keep system instructions and the static tool schema array identical at the start of every request so turns $1 \dots T$ pay cached input rates (~90% cheaper) on the $P_{\text{sys}} + S_{\text{tools}}$ prefix.
3. **Prune tools & truncate outputs**: Filter or dynamically retrieve only the 5–10 relevant tools per intent (cutting $S_{\text{tools}}$), and trim/summarize tool result payloads before appending them to history.
4. **Short-circuit deterministic chains in code**: If tool B always follows tool A with no branching judgment, merge them into a composite tool or deterministic code sequence to eliminate an entire LLM round trip.

- **Cross-questions to expect:**
  - *What breaks prompt caching if you dynamically filter tools per turn?* — Changing the tool list on turn 2 invalidates the cached prefix from turn 1! Either keep the tool set fixed across turns of a single session, or place dynamic tool additions after the cached prefix.
  - *When must you intentionally disable parallel tool calls?* — When write tools have causal dependencies (e.g., `create_cart` then `checkout_cart`) or rate-limited APIs require strict serialization.
- **Trap:** Suggesting "just switch to a smaller model" when the bottleneck is round-trip count, uncached tool definitions, and bloated tool outputs.

---

## 7. Takeaways & Connections

- **Separation of concerns**: Models emit structured call proposals; application code owns validation, authorization, execution, retries, and logging.
- **Universal loop invariants**: Maintain 1-to-1 `tool_call_id` pairing, return errors as structured data, cap `max_steps`, and serialize dependent writes.
- **Control knobs**: Use `tool_choice` (`auto`, `none`, `required`, forced) and `parallel_tool_calls` to balance determinism, latency, and safety.
- **Next steps**: Learn how schema quality and dynamic discovery solve 50+ tool bloat in [Designing Tool Schemas & Scaling Tools](../06-tool-use-and-protocols/02-designing-tool-schemas-and-tool-scaling.md), see standardized transport in [Model Context Protocol (MCP)](../06-tool-use-and-protocols/03-model-context-protocol-mcp.md), and inspect a complete runnable loop in [Lab 05: Tool Agent Policy & MCP](../labs/05_tool_agent_policy_mcp.py).
