---
module: "AI Engineering"
topic: "Interview Prep"
subtopic: "Module overview"
prerequisites: ["../16-ai-system-design-cases/README.md"]
difficulty: "advanced"
tags: ["module-overview", "interview-prep", "question-bank", "tradeoffs", "coding-patterns", "behavioral"]
status: "unread"
---
# 17. Interview Prep

Interviews for AI engineering roles test three things at once: whether you understand the mechanisms, whether you have shipped something that broke and got fixed, and whether you can make a decision under constraints and defend it. This module turns the rest of the handbook into interview material. It gives you a question bank that maps every question to the lesson that teaches it, a comparison matrix for the trade-offs interviewers love, the coding patterns that show up in take-home and live rounds, a storytelling framework for behavioral questions, and a checklist for the last week, the last day, and the last hour.

Use this module after you have worked through the lessons it points to, not before. A question bank is a map, not a substitute for the material. If a model answer in here makes no sense to you, follow its link and come back.

## What you will learn

- How to answer the 120+ questions interviewers actually ask, in two to four sentences, with the reasoning visible.
- When to pick one option over another, and how to say the trade-off out loud (embedding model vs. model, vector DB vs. pgvector, LoRA vs. full fine-tune, workflow vs. agent).
- The 11 coding patterns that recur: attention, BPE, sampling, BM25, RRF, cosine top-k, LoRA layers, tool loops, retry with backoff, streaming parsers, eval harnesses.
- How to tell a STAR story from a project recap, and how to ask questions that make you look senior.
- A checklist that keeps you from spending the last night re-reading papers.

## Lessons

| Lesson | What it covers | Difficulty |
|---|---|---|
| [01-master-interview-question-bank.md](01-master-interview-question-bank.md) | 120+ questions across modules 00–16, each with a model answer and a link to the lesson that teaches it | intermediate to advanced |
| [02-tradeoffs-and-comparisons-matrix.md](02-tradeoffs-and-comparisons-matrix.md) | Comparison tables for 3+ options per decision, with a "when to pick" line for each | intermediate |
| [03-coding-interview-patterns.md](03-coding-interview-patterns.md) | Short Python for the patterns that recur in live coding, linked to the runnable labs | intermediate to advanced |
| [04-behavioral-and-project-storytelling.md](04-behavioral-and-project-storytelling.md) | STAR structure, six reusable story skeletons, and questions to ask the interviewer | beginner to intermediate |
| [05-pre-interview-checklist.md](05-pre-interview-checklist.md) | One-week, one-day and one-hour checklists, the 20 numbers to memorize, whiteboard templates | beginner |
| [06-hiring-manager-round-and-resume-defense.md](06-hiring-manager-round-and-resume-defense.md) | The deep-dive ladder, honest ownership verbs, numbers that survive cross-examination | intermediate |
| [07-senior-ai-engineer-coverage-map.md](07-senior-ai-engineer-coverage-map.md) | What senior AI engineer postings ask for, mapped to handbook files, plus an 11-week plan and remaining gaps | intermediate |
| [question-bank/README.md](question-bank/README.md) | 239 short-answer revision questions in 9 areas (DSA, Python and backend, ML, deep learning, LLMs, RAG and agents, MLOps, system design, behavioural), ★ for the most asked | beginner to advanced |

## Suggested order

Read 02 and 01 first to see the shape of what you should know. Work through 03 with the labs running, since the coding patterns are only useful if you can type them under time pressure. Build two or three stories with 04 about projects you actually did. Finish with 05 in the final week. For the cheat sheet you carry into the interview, see [../CHEATSHEET.md](../CHEATSHEET.md).

## Prerequisites and next steps

Prerequisites are the whole course, but the most load-bearing modules are [../02-transformer-and-nlp-foundations/README.md](../02-transformer-and-nlp-foundations/README.md), [../07-rag-systems/README.md](../07-rag-systems/README.md), [../09-agents-and-agentic-systems/README.md](../09-agents-and-agentic-systems/README.md), [../13-evaluation-and-error-analysis/README.md](../13-evaluation-and-error-analysis/README.md) and [../16-ai-system-design-cases/README.md](../16-ai-system-design-cases/README.md). This is the last module, so there is no next module. Go back to whichever lesson the question bank flagged as weakest.

Further reading in this repo: [../../ml/README.md](../../ml/README.md) for the older classical ML interview notes.
