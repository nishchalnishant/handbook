---
module: "06 — Tool Use & Protocols"
topic: "Tool Use and Protocols"
subtopic: "Module overview"
prerequisites: ["../05-rag-systems/README.md", "../02-python-and-api-foundations/03-llm-api-mechanics-and-parameters.md", "../02-python-and-api-foundations/04-structured-outputs-and-constrained-decoding.md"]
difficulty: "intermediate"
tags: [tool-use, mcp, a2a, module-overview]
status: unread
---
# Module 06: Tool Use and Protocols

A model that can only emit text is a very good autocomplete. Once you pair retrieval from [Module 05 (RAG Systems)](../05-rag-systems/README.md) with live action boundaries, the model can propose tool calls—with your application deciding whether and how to execute them—and becomes the core of an application that does real work. This module covers that boundary: how function calling works on the wire, how to design and scale tool catalogs safely, and the protocols (MCP, A2A, and AG-UI) that standardize how tools and peer agents connect.

You will learn to write the execute-respond loop for any provider with strict-mode schemas, build dynamic top-$k$ tool selectors and Programmatic Tool Calling (Code Mode), trace MCP's JSON-RPC lifecycle and server-side OAuth 2.1 security boundary, and draw the line between agent-to-tool and agent-to-agent delegation. [Module 07](../07-agents-and-agentic-systems/README.md) builds full agent loops, memory, and durable execution on top of these pieces.

| Lesson | What it covers | Difficulty |
|---|---|---|
| [01 Function calling and the execute-respond loop](01-function-calling-and-execute-respond-loop.md) | Wire formats side by side, strict JSON schemas, `tool_choice`, parallel calls, errors as data, full loop | Intermediate |
| [02 Designing tool schemas and tool scaling](02-designing-tool-schemas-and-tool-scaling.md) | Schema design, dynamic top-$k$ selector, Programmatic Tool Calling (Code Mode), session-derived authz, idempotency | Intermediate |
| [03 Model Context Protocol](03-model-context-protocol-mcp.md) | $N \times M \to N + M$, host/client/server, primitives, JSON-RPC wire & token-budget trace, FastMCP bridge | Intermediate |
| [04 Production MCP: transports and security](04-production-mcp-transports-and-security.md) | `stdio` vs Streamable HTTP, OAuth 2.1 middleware + FastMCP `Context`, poisoning, rug pulls, confused deputy, lethal trifecta | Advanced |
| [05 A2A and agent protocols](05-a2a-and-agent-protocols.md) | Agent cards, tasks (`input-required`), MCP vs A2A, AG-UI, ACP, when to skip protocols | Advanced |

Hands-on: [labs/05_tool_agent_policy_mcp.py](../labs/05_tool_agent_policy_mcp.py).

**Previous module:** [05 — RAG Systems](../05-rag-systems/README.md).
**Prerequisites:** [LLM API mechanics](../02-python-and-api-foundations/03-llm-api-mechanics-and-parameters.md) and [structured outputs](../02-python-and-api-foundations/04-structured-outputs-and-constrained-decoding.md).
**Next module:** [07 — Agents and Agentic Systems](../07-agents-and-agentic-systems/README.md).
