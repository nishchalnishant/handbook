---
module: "System Design / LLM System Design (Book Notes)"
topic: "Study Plan"
tags: ["start-here", "study-plan"]
status: "unread"
title: "Study Plan — 45 Sessions × 25 Minutes"
---

# Study Plan

**One session = 25 minutes.** Tick a box only when you've done the closed-book recall step.
About 1–2 sessions a day, 5 days a week, gets you through in **5–6 weeks**.

**Spaced review rule:** each card gets revisited on **day 1, 3, 7 and 21** after you first study it. A review is 3 minutes: open the card's recall questions and answer them out loud. Mark anything you miss with `#review`.

Each chapter session follows the [[README#The 25-minute loop|25-minute loop]]: card → one deep section → recall.

---

## Week 1 — The skeleton (patterns + foundations)
- [ ] 1. [[concept-map]]: read P1–P5 and say each one in a sentence.
- [ ] 2. [[concept-map]]: read P6–P10 and redraw the flow diagram from memory.
- [ ] 3. [[numbers-that-matter]]: learn Tier 1, then do the worked estimate on paper.
- [ ] 4. Ch 1: Framework (card + "Interview Scoping")
- [ ] 5. Ch 2: Stack & Patterns (card + "Pattern Selection")
- [ ] 6. Ch 3: Data & Vectors (card + "Chunking" + "Hybrid Retrieval")
- [ ] 7. Ch 4: Serving (card + "KV Cache Management")
- [ ] 8. Ch 5: Eval & Guardrails (card + "Guardrail Pipeline Design")
- [ ] 9. [[N4 - Modern Inference Stack]] (read [[transformer-internals]] first if it's rusty)
- [ ] 10. **Review:** recall for all Part 1 cards plus the 13 numbers.

## Week 2 — RAG and search (the most-asked area)
- [ ] 11. Ch 6: Support Chatbot
- [ ] 12. Ch 7: Enterprise Search
- [ ] 13. Ch 21: Advanced RAG Platform
- [ ] 14. [[N5 - Agentic RAG and Retrieval Upgrades]]
- [ ] 15. [[N3 - Context Engineering and Prompt Caching]]
- [ ] 16. Ch 11: Financial Extraction
- [ ] 17. Ch 17: Legal Review
- [ ] 18. Ch 12: Shopping Assistant
- [ ] 19. Ch 15: Multimodal Search
- [ ] 20. **Review:** Part 2 recall + [[drill-questions]] (Conversational & Search section)

## Week 3 — Agents (the hottest area in 2026)
- [ ] 21. Ch 9: Research Agent
- [ ] 22. Ch 22: Multi-Agent Orchestrator
- [ ] 23. Ch 23: MCP Platform
- [ ] 24. [[N6 - Agent Architecture 2026]]
- [ ] 25. [[N7 - Agent Security and the Lethal Trifecta]]
- [ ] 26. [[N8 - Evaluating Agents]]
- [ ] 27. Ch 16: Text-to-SQL
- [ ] 28. Ch 19: NPC Engine
- [ ] 29. [[N9 - Design Cases - Coding Agent and Deep Research]]
- [ ] 30. **Review:** Part 3 recall + [[drill-questions]] (Agents section)

## Week 4 — Models: prompting, tuning, reasoning
- [ ] 31. Ch 25: Prompt Engineering
- [ ] 32. Ch 26: Fine-Tuning
- [ ] 33. [[N2 - Post-Training - DPO, GRPO, RLVR, Distillation]]
- [ ] 34. [[N1 - Reasoning Models and Test-Time Compute]]
- [ ] 35. Ch 8: Coding Assistant
- [ ] 36. Ch 10: Content Pipeline
- [ ] 37. **Review:** Part 4 recall + Week 1–2 cards that are due

## Week 5 — Production (ops, cost, safety, real-time)
- [ ] 38. Ch 24 + Ch 27: LLMOps + Eval at Scale (two cards, one deep section)
- [ ] 39. Ch 28 + Ch 29: Cost + Observability
- [ ] 40. [[N10 - AI Gateway, Structured Outputs, and Programmatic Prompting]]
- [ ] 41. Ch 20 + Ch 30: Healthcare + Privacy
- [ ] 42. Ch 13: AI Tutor (card only, 10 min) + Ch 14 + Ch 18: Meeting + Voice
- [ ] 43. Ch 31: Edge

## Week 6 — Perform
- [ ] 44. **Mock 1.** Pick a random chapter problem. Run 45 minutes on a whiteboard using the 5-step framework. Then grade yourself against its card. ([[mock-interview]])
- [ ] 45. **Mock 2 + 3.** One agent problem and one from N9. Afterwards, re-study anything you marked `#review`.

---

## Fast track — 2 weeks (if the interview is soon)

| Day | Do (2 × 25 min) |
|---|---|
| 1 | [[concept-map]] · [[numbers-that-matter]] |
| 2 | Part 1 cards (all 5) |
| 3 | Part 2 cards: Ch 6, 7, 21 + [[N5 - Agentic RAG and Retrieval Upgrades]] |
| 4 | Part 3 cards: Ch 9, 22, 23 + [[N7 - Agent Security and the Lethal Trifecta]] |
| 5 | [[N6 - Agent Architecture 2026]] · [[N3 - Context Engineering and Prompt Caching]] |
| 6 | [[N1 - Reasoning Models and Test-Time Compute]] · [[N4 - Modern Inference Stack]] |
| 7 | **Mock 1** + review your misses |
| 8 | Remaining Part 2 + Part 4 cards |
| 9 | Part 5–7 cards |
| 10 | [[N2 - Post-Training - DPO, GRPO, RLVR, Distillation]] · [[N8 - Evaluating Agents]] |
| 11 | [[N9 - Design Cases - Coding Agent and Deep Research]] · [[N10 - AI Gateway, Structured Outputs, and Programmatic Prompting]] |
| 12 | **Mock 2** |
| 13 | Recall on every card (just the questions, fast) |
| 14 | **Mock 3** + rest |

---

## If you fall behind
Skip deep sections, not cards. Cards plus the concept map are **80% of the interview value in 20% of the time**. The deep sections are there for answering follow-ups.
