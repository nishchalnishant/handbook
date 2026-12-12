---
module: "07 — Agents & Agentic Systems"
topic: "Agents and Agentic Systems"
subtopic: "Module overview"
prerequisites: ["../06-tool-use-and-protocols/README.md"]
difficulty: "intermediate"
tags: [agents, workflows, multi-agent, module-overview]
status: unread
---
# Module 07: Agents and Agentic Systems

An agent is a model in a loop with tools, and most of the engineering is about deciding how much loop to allow. This module builds directly on [Module 06 (Tool Use and Protocols)](../06-tool-use-and-protocols/README.md): it starts with the autonomy spectrum (workflows first, agents only where needed), then covers reasoning loops and canonical `LoopGuard` controls, memory tiers, multi-agent tradeoffs, durable execution frameworks (LangGraph Postgres checkpoints and Temporal workflows), specialized domain harnesses, and the reliability, OpenTelemetry tracing, Evidence Ledger, and HITL gates that make production agents safe to run.

Completing Module 07 also finishes the **Applied SWE On-Ramp** (`00`–`07`), leading naturally into **Deep Internals** starting at [Module 08 (Transformer and NLP Foundations)](../08-transformer-and-nlp-foundations/README.md).

| Lesson | What it covers | Difficulty |
|---|---|---|
| [01 Workflows vs agents and orchestration patterns](01-workflows-vs-agents-and-orchestration-patterns.md) | Autonomy spectrum, five workflow patterns, when not to use an agent | Intermediate |
| [02 Agent reasoning loops](02-agent-reasoning-loops.md) | ReAct, Plan-and-Execute DAG scheduler, canonical `LoopGuard`, reflection, ToT, quadratic token growth | Intermediate |
| [03 Agent memory systems](03-agent-memory-systems.md) | Working/episodic/semantic/procedural tiers, write/retrieve/consolidate/forget, poisoning defense | Intermediate |
| [04 Multi-agent architectures](04-multi-agent-architectures.md) | Topologies, typed handoffs, context isolation, error compounding, cost multiplier | Advanced |
| [05 Agent frameworks and durable execution](05-agent-frameworks-and-durable-execution.md) | DIY vs SDKs, LangGraph (`AsyncPostgresSaver` + `interrupt()`), Temporal `@workflow.defn` / `@activity.defn` | Advanced |
| [06 Specialized agents](06-specialized-agents-coding-research-computer-use.md) | Coding (`edit_file`), deep research, computer use (DOM vs pixels), long-running async agents | Advanced |
| [07 Reliability, debugging and HITL](07-agent-reliability-debugging-and-hitl.md) | `LoopGuard` budget integration, OTel `gen_ai.*` spans, Evidence Ledger, approval gates, `pass^k` | Advanced |

**Previous module:** [06 — Tool Use and Protocols](../06-tool-use-and-protocols/README.md), especially the [execute-respond loop](../06-tool-use-and-protocols/01-function-calling-and-execute-respond-loop.md).
**Next module:** [08 — Transformer and NLP Foundations](../08-transformer-and-nlp-foundations/README.md) (bridging the Applied SWE On-Ramp into Deep Internals). Related: [15 — Safety, Security and Governance](../15-safety-security-and-governance/README.md) and [14 — Evaluation and Error Analysis](../14-evaluation-and-error-analysis/README.md).
