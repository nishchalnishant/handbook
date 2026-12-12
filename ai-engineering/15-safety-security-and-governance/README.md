---
module: "15 — Safety, Security & Governance"
topic: "Safety, Security and Governance"
subtopic: "Module overview"
prerequisites: ["../14-evaluation-and-error-analysis/README.md", "../03-prompt-and-context-engineering/03-context-engineering.md", "../06-tool-use-and-protocols/01-function-calling-and-execute-respond-loop.md"]
difficulty: "intermediate"
tags: [safety, security, governance, overview]
status: unread
---
# Module 15: Safety, Security and Governance

Once a model can read untrusted text and call tools, it stops being a chatbot and becomes an attack surface. The lessons in this module cover the failure modes that follow from that: prompt injection and jailbreaks, agents that can be talked into leaking data or taking actions, answers that sound right but are not supported by the sources, guardrail layers that either miss attacks or block legitimate users, and the privacy and regulatory obligations that apply to the data flowing through the system.

The approach is defence in depth. No single prompt, filter or policy document stops a determined attacker, so each lesson focuses on what you can control: the tools an agent can reach, the data it can see, how its output is checked, and what evidence you keep. Read the lessons in order if you are new to security work. Lesson 02 builds directly on lesson 01.

## Lessons

| Lesson | What it covers | Difficulty |
|---|---|---|
| [Prompt Injection and Jailbreaks](01-prompt-injection-and-jailbreaks.md) | Direct and indirect injection, jailbreak families, spotlighting and datamarking, why prompt wording alone fails | Intermediate |
| [Agent Security, Sandboxing and the Lethal Trifecta](02-agent-security-sandboxing-and-lethal-trifecta.md) | Least-privilege tool policy, taint tracking, plan-then-execute and dual-LLM patterns, container and VM sandboxing, SSRF defence | Advanced |
| [Hallucination Detection and Mitigation](03-hallucination-detection-and-mitigation.md) | Faithfulness versus factuality, NLI-based verification, SelfCheckGPT and semantic entropy, grounding and abstention | Intermediate |
| [Guardrails Architecture and Red Teaming](04-guardrails-architecture-and-red-teaming.md) | Rail types, parallel guardrail execution, precision at low base rates, OWASP LLM mapping, garak, PyRIT, promptfoo and AgentDojo | Advanced |
| [Compliance, Privacy and Governance](05-compliance-privacy-and-governance.md) | GDPR, HIPAA and EU AI Act obligations, pseudonymisation, retention and erasure, risk frameworks such as NIST AI RMF | Intermediate |

## Prerequisites, hands-on, and next module

Before starting, review [Module 14: Evaluation & Error Analysis](../14-evaluation-and-error-analysis/README.md) for red-team/guardrail calibration math, and make sure you are comfortable with how prompts and context are assembled ([context engineering](../03-prompt-and-context-engineering/03-context-engineering.md)) and with tool calling ([function calling and the execute-respond loop](../06-tool-use-and-protocols/01-function-calling-and-execute-respond-loop.md)). Security issues in this module become much more serious once an agent has tools, so the [agents module](../07-agents-and-agentic-systems/01-workflows-vs-agents-and-orchestration-patterns.md) is a natural companion.

For a runnable implementation of `PolicyGate` taint tracking, IDOR prevention, Lethal Trifecta guards, and MCP JSON-RPC 2.0 policy enforcement, inspect [labs/05_tool_agent_policy_mcp.py](../labs/05_tool_agent_policy_mcp.py).

**Where to next:** [Module 16: Multimodal and Voice AI](../16-multimodal-and-voice-ai/README.md) applies the same security thinking to images, audio, and live voice, where injection can arrive through a picture or a recording.
