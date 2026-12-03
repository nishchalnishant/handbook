---
module: "AI Engineering"
topic: "Agents and Agentic Systems"
subtopic: "Module overview"
prerequisites: ["../08-tool-use-and-protocols/README.md"]
difficulty: "intermediate"
tags: [agents, workflows, multi-agent, module-overview]
status: unread
---
# Module 09: Agents and agentic systems

An agent is a model in a loop with tools, and most of the engineering is about deciding how much loop to allow. This module starts with the autonomy spectrum (workflows first, agents only where needed), then covers the reasoning loops, memory, multi-agent designs, frameworks and durable execution, specialised agents, and the guard rails that make all of it safe to run.

You will learn to pick the least autonomous design that works, compute what a loop costs, design memory that does not rot or get poisoned, justify (or reject) a multi-agent split, and operate agents with budgets, approval gates, and trajectory debugging.

| Lesson | What it covers | Difficulty |
|---|---|---|
| [01 Workflows vs agents and orchestration patterns](01-workflows-vs-agents-and-orchestration-patterns.md) | Autonomy spectrum, five workflow patterns, the autonomous agent | Intermediate |
| [02 Agent reasoning loops](02-agent-reasoning-loops.md) | ReAct, plan-and-execute, reflection, tree search, quadratic token growth, stopping | Intermediate |
| [03 Agent memory systems](03-agent-memory-systems.md) | Memory types, write/retrieve/consolidate/forget, Mem0 and Letta patterns, poisoning | Intermediate |
| [04 Multi-agent architectures](04-multi-agent-architectures.md) | Topologies, context isolation, error compounding, cost multiplier | Advanced |
| [05 Agent frameworks and durable execution](05-agent-frameworks-and-durable-execution.md) | DIY vs framework, LangGraph, SDKs, Temporal and Restate | Advanced |
| [06 Specialized agents](06-specialized-agents-coding-research-computer-use.md) | Coding, deep research, computer use, long-running agents | Advanced |
| [07 Reliability, debugging and HITL](07-agent-reliability-debugging-and-hitl.md) | Budgets, loop detection, approval gates, trajectory debugging | Advanced |

**Prerequisites:** [Module 08, tool use and protocols](../08-tool-use-and-protocols/README.md), especially the [execute-respond loop](../08-tool-use-and-protocols/01-function-calling-and-execute-respond-loop.md).
**Next module:** [10 Fine-tuning and adaptation](../10-fine-tuning-and-adaptation/README.md). Related: [safety and security](../14-safety-security-and-governance/README.md).
