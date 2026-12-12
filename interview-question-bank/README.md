---
module: "Interview Question Bank"
topic: "Revision Questions"
subtopic: "Revision question bank: overview"
prerequisites: ["../ai-engineering/18-interview-prep/01-master-interview-question-bank.md"]
difficulty: "beginner"
tags: ["interview-prep", "module-overview", "question-bank", "revision"]
status: "unread"
---
# Revision Question Bank

Short answers for revision before any AI engineer, ML engineer or AI-focused SDE interview, ranked by how often each question comes up. These are the questions any interviewer may ask, apart from your own projects. For those, see [Hiring-Manager Round & Resume Defense](../ai-engineering/18-interview-prep/06-hiring-manager-round-and-resume-defense.md).

**How it's marked:** each question is tagged [Easy], [Medium] or [Hard]; ★ means it comes up very often, so revise those first. Answers are short on purpose. Each file links to the longer lesson elsewhere in this handbook when you need depth.

| # | Area | Questions | ★ count | File |
|---|---|---|---|---|
| 1 | DSA and coding (patterns, problems, approach, complexity; plus AI-flavoured coding) | 53 | 30 | [01-dsa-and-coding.md](01-dsa-and-coding.md) |
| 2 | Python and backend (language, APIs, databases, SQL, testing) | 31 | 14 | [02-python-and-backend.md](02-python-and-backend.md) |
| 3 | ML fundamentals | 27 | 14 | [03-ml-fundamentals.md](03-ml-fundamentals.md) |
| 4 | Deep learning | 20 | 10 | [04-deep-learning.md](04-deep-learning.md) |
| 5 | LLMs: transformers, fine-tuning, inference, evaluation | 32 | 21 | [05-llms.md](05-llms.md) |
| 6 | RAG and agents | 24 | 16 | [06-rag-and-agents.md](06-rag-and-agents.md) |
| 7 | MLOps and LLMOps | 22 | 12 | [07-mlops-and-llmops.md](07-mlops-and-llmops.md) |
| 8 | ML and LLM system design (6 worked designs + 6 short questions) | 12 | 8 | [08-system-design.md](08-system-design.md) |
| 9 | Behavioural | 18 | 11 | [09-behavioural.md](09-behavioural.md) |

## How to revise

- **Two weeks before interviews:** one area a day; read the ★ questions, cover the answer, say yours out loud, then check.
- **Night before:** only the ★ questions of the areas that round covers, plus your "tell me about yourself".
- **Coding:** don't read answers; solve, then compare. Two or three problems a day.
- **System design:** practise each worked design on paper in 40 minutes, then compare with the file.

## Which rounds use which files (typical AI engineer loop)

| Round | Files |
|---|---|
| Online assessment / coding | 1, 2 |
| ML / AI depth | 3, 4, 5, 6 |
| System design | 8 (and 6, 7 for deep dives) |
| Hiring manager | [06 hiring-manager round](../ai-engineering/18-interview-prep/06-hiring-manager-round-and-resume-defense.md), 7, 9 |
| Behavioural / bar raiser | 9 |

## What the rest of the handbook covers, and where it's thin

The handbook is deep on LLMs, RAG, agents, inference, evaluation, DSA patterns and system design: those files above mostly condense and link to it. It's thinner on:
- **A frequency-ranked short list.** The handbook's question banks are long and advanced (for example 120 detailed LLM questions); there was no quick ★ list to revise the night before. These files fill that.
- **General backend engineering for AI roles** (REST design, idempotency, pagination, databases and isolation levels, testing LLM code): spread across system design and DevOps notes, no single place. File 2 pulls it together.
- **Behavioural questions for AI engineers** (an AI system giving harmful output, keeping up with AI, salary and notice period): the behavioural notes are generic. File 9 adds these.
