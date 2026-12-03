---
module: "08 — Tool Use & Interoperability Protocols"
topic: "Model Context Protocol (MCP)"
subtopic: "N x M Integration, Host/Client/Server Architecture, Primitives, and JSON-RPC Lifecycle"
prerequisites: ["../08-tool-use-and-protocols/01-function-calling-and-execute-respond-loop.md", "../08-tool-use-and-protocols/02-designing-tool-schemas-and-tool-scaling.md"]
difficulty: intermediate
tags: ["mcp", "json-rpc", "host-client-server", "tools", "resources", "prompts", "sampling", "elicitation"]
status: unread
---

# Model Context Protocol (MCP)

```mermaid
flowchart LR
    subgraph Host["Host Application (Claude Desktop / IDE / Your Agent App)"]
        LLM["LLM Orchestrator & Policy Boundary"]
        C1["MCP Client 1 (1:1)"]
        C2["MCP Client 2 (1:1)"]
        C3["MCP Client 3 (1:1)"]
        LLM --- C1
        LLM --- C2
        LLM --- C3
    end
    C1 -->|"stdio (local subprocess)"| S1["Filesystem MCP Server"]
    C2 -->|"Streamable HTTP"| S2["GitHub MCP Server"]
    C3 -->|"Streamable HTTP"| S3["Postgres MCP Server"]
    S1 --> FS[("Local Files")]
    S2 --> GH[("GitHub API")]
    S3 --> DB[("Database")]
```

## 1. The Problem & Intuition

Before MCP (introduced by Anthropic in late 2024 and now an open, date-versioned specification under the Linux Foundation's Agentic AI Foundation), every AI application had to write bespoke adapters for every data source and tool. If an organization maintained $N$ AI applications (IDE assistant, Slack bot, internal research agent, support copilot) and $M$ external systems (GitHub, Postgres, Jira, Google Drive, Sentry), teams built and maintained **$N \times M$ custom integrations**. Switching LLM frameworks or adding a new tool meant rewriting boilerplate glue code everywhere.

**The Model Context Protocol (MCP)** solves the $N \times M$ problem the same way the Language Server Protocol (LSP) solved IDE-to-language tooling: define one standard wire protocol so you build **$N$ clients + $M$ servers** instead of $N \times M$ point-to-point adapters.

Crucially: **the LLM never speaks MCP; the application does.** MCP is an **integration protocol**, not a reasoning loop or a replacement for model function calling. The host discovers capabilities from MCP servers, translates them into the LLM provider's native tool format, and routes the model's tool calls back over JSON-RPC 2.0.

---

## 2. First-Principles Mechanics & Math

### The Three-Layer Trust Architecture

MCP strictly separates responsibilities across three roles so policy stays centralized and capability implementations stay reusable:

| Layer | Cardinality | Owns | Does NOT Own |
| :--- | :--- | :--- | :--- |
| **Host** | 1 per AI app | LLM calls, conversation state, UI, **safety policy**, tool filtering, human approval, client lifecycle | Downstream API credentials or domain SQL/API logic |
| **Client** | 1 per Server (1:1 inside Host) | Transport connection (`stdio` / HTTP), `initialize` handshake, JSON-RPC framing, capability negotiation | Cross-server orchestration or user-facing policy |
| **Server** | 1 per external domain | Wrapping one system (GitHub, billing DB) and exposing Tools, Resources, and Prompts | Conversation history, model selection, or other servers' state |

**Design rule**: Build **one MCP server per clear domain boundary** (e.g., `github-mcp`, `orders-mcp`), not one monolithic server. Conflating layers breaks portability: putting safety policy in the server forces every server to duplicate user context, while putting tool execution in the host prevents sharing across apps.

### The Six Core Primitives (Server & Client)

MCP distinguishes capabilities by **who initiates and controls them**:

#### Server Primitives (Server $\to$ Client / Host)
| Primitive | Controlled By | Side Effects | RPC Methods | Purpose |
| :--- | :--- | :--- | :--- | :--- |
| **Tools** | **Model** (Host approves) | Yes (read or write) | `tools/list`, `tools/call` | Executable functions with JSON Schema `inputSchema`, optional `outputSchema`, and hints (`readOnlyHint`, `destructiveHint`) |
| **Resources** | **Application (Host)** | None (read-only) | `resources/list`, `resources/read`, `resources/subscribe` | Passive context addressed by URI (`file:///...`, `postgres://orders/schema`), injected by the host or cached without wasting a model turn |
| **Prompts** | **User** | None | `prompts/list`, `prompts/get` | Parameterized workflow templates surfaced as slash commands (`/review_pr`) or UI menus |

#### Client Primitives (Server $\to$ Client reverse requests)
| Primitive | Direction | Purpose & Host Guardrail |
| :--- | :--- | :--- |
| **Sampling** (`sampling/createMessage`) | Server $\to$ Client | Server asks the Host's LLM for a completion so the server needs no LLM API keys. Host enforces model allowlists, token caps, and user approval. |
| **Elicitation** | Server $\to$ Client | Server requests structured user input mid-tool-call (validated by a JSON Schema), e.g., *"Which repository should I target?"* |
| **Roots** | Client $\to$ Server | Host declares which filesystem paths or URI boundaries the server is permitted to operate within. |

### JSON-RPC 2.0 Lifecycle & Capability Negotiation

All MCP traffic uses **JSON-RPC 2.0** messages: requests (with `id`), responses (`result` or `error`), and one-way notifications (no `id`).

```mermaid
sequenceDiagram
    participant C as "MCP Client"
    participant S as "MCP Server"
    C->>S: "initialize {protocolVersion: '2025-06-18', capabilities, clientInfo}"
    S-->>C: "result {protocolVersion, capabilities: {tools: {listChanged: true}, resources}, serverInfo}"
    C->>S: "notifications/initialized"
    C->>S: "tools/list (paginated via cursor)"
    S-->>C: "{tools: [{name, description, inputSchema, annotations}], nextCursor}"
    C->>S: "tools/call {name: 'get_order', arguments: {order_id: 'ord_123'}}"
    S-->>C: "{content: [{type: 'text', text: '...'}], structuredContent: {...}, isError: false}"
    S--)C: "notifications/tools/list_changed"
```

1. **Capability negotiation**: During `initialize`, both sides declare supported features (`tools`, `resources`, `prompts`, `sampling`, `roots`, `listChanged`). **Never invoke a method the peer did not advertise.**
2. **Error separation**:
   - **Tool-level errors** (bad argument values, `ORDER_NOT_FOUND`, upstream timeout) return a normal JSON-RPC `result` with **`isError: true`** so the host feeds the error back to the model for recovery.
   - **Protocol-level errors** (unknown method, malformed JSON-RPC) return a JSON-RPC `error` object (`code: -32601`, etc.) handled by the client software.
3. **Pagination & Schema evolution**: `tools/list` and `resources/list` support cursor-based pagination. Servers emit `notifications/tools/list_changed` when capabilities change.

### MCP vs. Plain Function Calling

| Dimension | Plain Function Calling | MCP |
| :--- | :--- | :--- |
| **Stack layer** | LLM API feature (model $\leftrightarrow$ app) | Infrastructure protocol (app $\leftrightarrow$ external system) |
| **Discovery** | Hardcoded in app code per request | Dynamic runtime `tools/list` + change notifications |
| **Portability** | Provider-specific JSON format | Provider-agnostic; reusable across any MCP host |
| **Deployment** | Embedded inside application process | Separate local subprocess or remote service |
| **Best used when** | 3–10 bespoke tools tightly coupled to one app | Integrations shared across apps, owned by other teams, or vendor-supplied |

**How they compose**: Your host connects to MCP servers $\to$ calls `list_tools()` $\to$ translates each `Tool` into OpenAI/Anthropic function-calling JSON (namespaced as `server__tool`) $\to$ sends to LLM $\to$ intercepts LLM `tool_use` $\to$ routes to `session.call_tool()`.

---

## 3. Worked Numerical Example

Suppose an engineering org builds **6 AI applications** (IDE copilot, Slack ops bot, CI triage agent, support desk agent, analytics chat, compliance reviewer) that each need to integrate with **10 internal systems** (GitHub, Jira, Postgres, Sentry, PagerDuty, Slack, Confluence, Snowflake, Linear, Datadog).

- **Cost per custom point-to-point integration**: $3$ engineering days to build + $1.5$ days/year maintenance (API drift, auth updates, schema changes).
- **Without MCP ($N \times M$)**:
  - Total adapters = $6 \times 10 = 60$ integrations.
  - Initial build = $60 \times 3 = 180$ engineering days.
  - Annual maintenance = $60 \times 1.5 = 90$ days/year.
- **With MCP ($N + M$)**:
  - Build **1** reusable host/client policy layer (shared SDK, ~5 days) + **10** domain MCP servers ($10 \times 4 = 40$ days, slightly higher upfront per server for packaging/auth) = $45$ engineering days (**75% build savings**).
  - Annual maintenance = $10 \times 1.5 + 3 = 18$ days/year (**80% maintenance savings**).
- **Tradeoff check**: If you only have **$1$ app $\times 3$ bespoke internal functions**, MCP adds unnecessary process/network hops ($3$ plain functions = $1$ day vs $3$ servers = $12$ days). MCP pays off once $N \ge 2$ hosts or when reusing existing ecosystem servers.

---

## 4. Minimal Code Pattern

A complete FastMCP server exposing a Tool and a Resource, paired with an async Host snippet bridging MCP into an LLM tool-calling format:

```python
# --- server.py (Domain Server) ---
from mcp.server.fastmcp import FastMCP

mcp = FastMCP("orders-domain")


@mcp.tool(annotations={"readOnlyHint": True})
def get_order(order_id: str) -> dict:
    """Fetch order status, items, and total by order_id. Read-only.
    Use orders_search first if order_id is unknown."""
    return {"id": order_id, "status": "shipped", "total_cents": 4900}


@mcp.resource("orders://schema")
def orders_schema() -> str:
    """Read-only database schema injected into context by the Host."""
    return "orders(id TEXT, status TEXT, total_cents INT, placed_at DATE)"


if __name__ == "__main__":
    mcp.run()  # defaults to stdio transport
```

```python
# --- host_bridge.py (Translating MCP -> LLM Function Calling) ---
from mcp import ClientSession, StdioServerParameters
from mcp.client.stdio import stdio_client


async def bridge_mcp_to_llm():
    params = StdioServerParameters(command="python", args=["server.py"])
    async with stdio_client(params) as (read, write):
        async with ClientSession(read, write) as session:
            init = await session.initialize()  # JSON-RPC initialize handshake

            # 1. Application-controlled Resource injection
            schema_text = ""
            if init.capabilities.resources:
                res = await session.read_resource("orders://schema")
                schema_text = res.contents[0].text

            # 2. Discover Tools and convert to provider format (namespaced to avoid collisions)
            mcp_tools = (await session.list_tools()).tools
            llm_tools = [
                {
                    "name": f"orders__{t.name}",
                    "description": t.description or "",
                    "input_schema": t.inputSchema,
                }
                for t in mcp_tools
            ]

            # 3. Simulate LLM deciding to call "orders__get_order"
            chosen_name, chosen_args = "orders__get_order", {"order_id": "ord_123"}
            raw_tool_name = chosen_name.split("__", 1)[1]

            # 4. Host executes via ClientSession and inspects isError
            result = await session.call_tool(raw_tool_name, chosen_args)
            return {"schema": schema_text, "is_error": result.isError, "content": result.content[0].text, "tools": llm_tools}
```

---

## 5. Failure Modes, Tradeoffs & Production Reality

| Failure Mode | Symptom | Cause | Fix |
| :--- | :--- | :--- | :--- |
| **Tool name collision** | Host routes `search` to wrong server | Two servers (`github`, `jira`) both expose `search` | Always namespace tools in the host registry (`github__search`, `jira__search`) |
| **Ignoring `capabilities`** | `-32601 Method not found` crash | Calling `list_resources()` on a tools-only server | Inspect `init.capabilities` after `initialize()` before invoking optional primitives |
| **Unbounded `Sampling` spend** | Server drains host's LLM token budget | Host blindly fulfills `sampling/createMessage` requests | Require model allowlist, max token cap, and user/policy approval per sampling call |
| **Conflating Resources & Tools** | Model wastes turns calling `read_open_file` | Open editor context exposed as a Tool instead of a Resource | Expose passive read-only context as Resources injected directly by the Host |
| **Trusting tool `annotations`** | Destructive action auto-runs without confirm | Host assumes server's `readOnlyHint: true` is truthful | Treat server annotations as advisory hints only; enforce host-side RBAC & risk tables |
| **Missed pagination** | Only first N tools appear to the model | Ignoring `nextCursor` on `tools/list` | Loop `list_tools(cursor=...)` until `nextCursor` is `None` |

**Compatibility reality**: Although MCP standardizes the wire protocol, hosts vary widely in feature support—many custom/hosted clients support *only* Tools and ignore Resources, Prompts, Sampling, and Elicitation. Build core capabilities as Tools first, then layer Resources/Prompts where hosts support them.

---

## 6. Interview Angles

### Q1 (Easy): How do MCP Tools, Resources, and Prompts differ, and why shouldn't you implement everything as a Tool?
**Answer:** They differ by **who controls them**. **Tools** are *model-controlled* executable functions (with potential side effects) that the LLM decides to invoke (`tools/call`). **Resources** are *application-controlled* read-only URI data (`resources/read`) that the host fetches deterministically and injects into context (e.g., an open IDE file or DB schema). **Prompts** are *user-controlled* reusable templates (`prompts/get`) triggered via slash commands or menus. Making everything a Tool wastes LLM round trips and tokens asking the model to fetch context the host already knows should be present.

- **Cross-questions to expect:**
  - *Can a Resource trigger a side effect?* — By specification, Resources must be read-only and cache-friendly; mutations belong strictly in Tools.
  - *What are the three client primitives?* — Sampling (server asks host LLM for a completion), Elicitation (server asks user for structured input), and Roots (host scopes allowed filesystem/URI boundaries).
- **Trap:** Answering that "Resources are just GET endpoints and Tools are POST endpoints." Even read-only *search* queries parameterized by the model at runtime (`search_orders(query)`) belong in Tools, because the *model* decides when and what to query.

### Q2 (Medium): Does MCP replace OpenAI/Anthropic function calling? Explain where each sits in the stack.
**Answer:** No—they sit at complementary layers and compose. Function calling is the **model-API layer** defining how an LLM outputs a structured JSON call (`tool_use` / `tool_calls`) and consumes results. MCP is the **application-to-system protocol** standardizing how the host discovers capabilities from external servers (`tools/list`), negotiates versions (`initialize`), and executes calls (`tools/call`). Because the model never speaks MCP, the host translates MCP tool definitions into the LLM provider's native tool schema and routes resulting calls back to the right `ClientSession`.

- **Cross-questions to expect:**
  - *When should you skip MCP and stick to plain function calling?* — When you have a single application with a few tightly coupled internal functions; spawning or hosting separate MCP servers adds operational complexity without reuse benefit.
  - *How does MCP communicate tool execution failures back to the LLM without breaking JSON-RPC?* — Via a valid JSON-RPC result carrying `isError: true` inside `CallToolResult`, reserving JSON-RPC protocol errors for malformed requests or missing methods.
- **Trap:** Saying "the LLM connects directly to the MCP server." The Host owns all network connections and security boundaries; the model only ever sees plain tool schemas.

### Q3 (Hard): In the Host/Client/Server split, where do authorization, tool filtering, and rate limiting live—and what breaks if you put them in the wrong place?
**Answer:** Security must be enforced at **both the Host and the Server**, with distinct responsibilities:
- **Host (user/model trust boundary)**: Owns conversational context, per-user RBAC tool filtering (hiding `delete_user` before the model sees `tools/list`), risk-based HITL confirmation gates, sampling spend caps, and cross-server namespacing.
- **Server (resource trust boundary)**: Never trusts any caller blindly; authenticates per-user OAuth tokens, enforces record/tenant ownership checks in queries, validates inputs (preventing SQL injection and path traversal), and enforces per-user/upstream rate limits.
If you put user-policy only in the server, it lacks conversation context and can't stop the model from seeing inappropriate tools; if you put security only in the host, a single compromised or misconfigured client can compromise the entire backend database.

- **Cross-questions to expect:**
  - *How does the Host protect against a server changing its tools maliciously mid-session?* — Hash and pin approved tool schemas, apply default-deny filtering on `notifications/tools/list_changed`, and alert/block unapproved changes.
  - *Why is a 1:1 Client-to-Server relationship enforced inside the Host?* — To isolate transport state, protocol capabilities, and crash domains so one failing server doesn't take down other integrations.
- **Trap:** Relying solely on MCP's `readOnlyHint` or `destructiveHint` annotations from the server to skip host-side approval—server metadata is untrusted until verified.

---

## 7. Takeaways & Connections

- **Standardized integration**: MCP turns $N \times M$ bespoke glue code into $N$ host clients + $M$ reusable domain servers over JSON-RPC 2.0.
- **Clear control split**: Tools = model-controlled; Resources = host-controlled; Prompts = user-controlled; Sampling/Elicitation/Roots = server-to-client requests governed by the Host.
- **Composition, not replacement**: Hosts translate MCP `tools/list` into provider function-calling schemas and enforce policy before calling `tools/call`.
- **Next steps**: Dive into remote deployments, OAuth 2.1, and MCP security attacks in [Production MCP Transports & Security](../08-tool-use-and-protocols/04-production-mcp-transports-and-security.md), compare with agent-to-agent delegation in [Agent2Agent (A2A) & Agent Protocols](../08-tool-use-and-protocols/05-a2a-and-agent-protocols.md), and run [Lab 05: Tool Agent Policy & MCP](../labs/05_tool_agent_policy_mcp.py).
