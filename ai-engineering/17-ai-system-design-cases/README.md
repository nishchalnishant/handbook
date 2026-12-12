---
module: "17 — AI System Design Cases"
topic: "AI System Design Cases"
subtopic: "Module overview"
prerequisites: ["../13-ai-architecture-and-llmops/README.md"]
difficulty: "advanced"
tags: [system-design, interview, case-study]
status: unread
---
# 17. AI system design cases

Every other module in this handbook teaches a part: tokenizers, attention, RAG, agents, serving. This one makes you assemble the parts under a clock. An AI system design interview is 45 minutes in front of a whiteboard, with an interviewer who will change the requirements halfway through. You are being graded on whether you can pick a sensible architecture, put numbers on it, and defend the tradeoffs when pushed.

The first lesson gives you a repeatable 7-step template, the back-of-envelope formulas you will use in every case, and a playbook for curveballs. The six cases that follow are the prompts that come up most often in AI Engineer and LLM-infra loops. Each one is written as a whiteboard session: problem statement, clarifying questions with assumed answers, requirements with numbers, worked math, architecture, deep dives, evals, failure modes, cost, and the follow-ups a staff-level interviewer will push.

Read the framework first. Then, for each case, close the page after the requirements section and try to produce your own design before reading on. The cases are most useful as a comparison against your own attempt.

## Lessons

| Lesson | What it covers | Difficulty |
|---|---|---|
| [01 Framework and math](01-ai-system-design-framework-and-math.md) | 7-step 45-minute template, clarifying questions, back-of-envelope formulas, curveballs | intermediate |
| [02 Enterprise ACL RAG assistant](02-case-enterprise-acl-rag-assistant.md) | 20M docs, connectors, freshness SLOs, early vs late ACL filtering, hybrid search, permission tests | advanced |
| [03 Customer support and action agent](03-case-customer-support-and-action-agent.md) | Triage routing, scoped refund tools, session-derived authz, HITL, MCP, deflection and CSAT evals | advanced |
| [04 AI coding assistant and agent](04-case-ai-coding-assistant-and-agent.md) | Sub-200ms FIM autocomplete, repo-context chat, sandboxed edit-run-observe agent | advanced |
| [05 Real-time voice agent](05-case-real-time-voice-agent.md) | Cascaded vs speech-to-speech, 800ms budget, turn detection, barge-in, noisy audio | advanced |
| [06 Multi-tenant LLM inference platform](06-case-multi-tenant-llm-inference-platform.md) | 10K tenants, vLLM/SGLang, disaggregation, prefix-affinity routing, multi-LoRA, SLO tiers | advanced |
| [07 Document extraction and multimodal pipeline](07-case-document-extraction-and-multimodal-pipeline.md) | VLM vs OCR+LLM routing, schema and rule validation, human review, distillation loop | advanced |

## Prerequisites and next module

- Before this module: [AI application architecture and gateway](../13-ai-architecture-and-llmops/01-ai-application-architecture-and-gateway.md), [RAG architecture](../05-rag-systems/01-rag-architecture-and-when-to-use-it.md), [inference physics](../12-inference-serving-and-ai-infra/01-inference-physics-prefill-decode-and-roofline.md).
- Next: [18. Interview prep](../18-interview-prep/README.md) for the question bank, tradeoff matrix and checklist.
