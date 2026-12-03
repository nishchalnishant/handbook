---
module: "AI Engineering"
topic: "Tool Use and Protocols"
subtopic: "Module overview"
prerequisites: ["../01-python-and-api-foundations/03-llm-api-mechanics-and-parameters.md"]
difficulty: "intermediate"
tags: [tool-use, mcp, a2a, module-overview]
status: unread
---
# Module 08: Tool use and protocols

A model that can only emit text is a very good autocomplete. The moment it can propose actions, with your code deciding whether to run them, it becomes the core of an application that does work. This module covers that boundary: how function calling works on the wire, how to design tools a model can use reliably and safely, and the protocols (MCP, A2A and friends) that standardise how tools and agents are connected.

You will learn to write the execute-respond loop for any provider, design schemas and authorization that survive prompt injection, explain MCP's architecture and its security model, and draw the line between agent-to-tool and agent-to-agent communication. The next module builds agents on top of these pieces.

| Lesson | What it covers | Difficulty |
|---|---|---|
| [01 Function calling and the execute-respond loop](01-function-calling-and-execute-respond-loop.md) | Wire formats side by side, tool_choice, parallel calls, errors as data, full loop | Intermediate |
| [02 Designing tool schemas and tool scaling](02-designing-tool-schemas-and-tool-scaling.md) | Schema design, strict mode, token cost of large catalogs, session-derived authz, idempotency | Intermediate |
| [03 Model Context Protocol](03-model-context-protocol-mcp.md) | N x M problem, host/client/server, primitives, JSON-RPC lifecycle, code | Intermediate |
| [04 Production MCP: transports and security](04-production-mcp-transports-and-security.md) | stdio vs Streamable HTTP, OAuth 2.1, poisoning, rug pulls, confused deputy, governance | Advanced |
| [05 A2A and agent protocols](05-a2a-and-agent-protocols.md) | Agent cards, tasks, MCP vs A2A, AG-UI, ACP, when to skip protocols | Advanced |

Hands-on: [labs/05_tool_agent_policy_mcp.py](../labs/05_tool_agent_policy_mcp.py).

**Prerequisites:** [LLM API mechanics](../01-python-and-api-foundations/03-llm-api-mechanics-and-parameters.md) and [structured outputs](../01-python-and-api-foundations/04-structured-outputs-and-constrained-decoding.md).
**Next module:** [09 Agents and agentic systems](../09-agents-and-agentic-systems/README.md).
