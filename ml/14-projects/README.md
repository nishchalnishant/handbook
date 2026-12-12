---
module: "14 — Hands-On Projects"
topic: "Projects Index"
subtopic: "Runnable Tabular, RAG, LoRA Fine-Tuning, Multi-Agent A2A+MCP & Interview Templates"
status: "unread"
tags: ["projects", "hands-on"]
---
# Hands-On Projects

Everything else in this handbook is reference material—theory, math, system design, and interview Q&A. This folder is the runnable counterpart: five self-contained projects (each with its own `requirements.txt`, README, and synthetic data or smoke tests) verified end-to-end on a laptop.

## Projects

| Project | What It Demonstrates |
| :--- | :--- |
| [01-tabular-ml-pipeline/](01-tabular-ml-pipeline/README.md) | Leakage-safe `sklearn` pipeline on synthetic churn data: `ColumnTransformer`, `LogisticRegression` vs. `XGBoost` CV, PyTorch `TabularMLP`, AMP profiling, and FastAPI/batch serving. |
| [02-rag-pipeline/](02-rag-pipeline/README.md) | Retrieval-augmented generation pipeline: overlapping chunking, local embeddings, two-stage dense + lexical retrieval, and citation-forced generation with pluggable backends. |
| [03-llm-finetuning/](03-llm-finetuning/README.md) | Parameter-efficient LoRA fine-tuning: adapter injection via `peft`, `Trainer` loop, adapter-only checkpoints, and before/after evaluation. |
| [04-multi-agent-a2a-mcp/](04-multi-agent-a2a-mcp/README.md) | Three independent agent OS processes (Research, Analysis, Report), each with restricted stdio MCP clients, handing tasks over HTTP via the A2A protocol. |
| [05-interview-template/](05-interview-template/README.md) | Live-coding 60-minute ML/DL interview skeleton, regression drill, and ambiguous fraud-scoring production scenario walkthrough. |

## Study Aids

- [Projects Comparison Cheat Sheet](_comparison.md)
- [Hands-On Projects Interview Q&A](_interview-questions.md)

## Where to Next

- **Concepts behind Project 01:** [EDA, Cleaning & Preprocessing](../02-data/02-eda-cleaning-and-preprocessing.md), [Classical ML](../03-classical-ml/README.md)
- **Concepts behind Project 02:** [RAG Systems](../../ai-engineering/05-rag-systems/README.md)
- **Concepts behind Project 03:** [Fine-Tuning & Adaptation](../../ai-engineering/11-fine-tuning-and-adaptation/README.md)
- **Concepts behind Project 04:** [Agents & Agentic Systems](../../ai-engineering/07-agents-and-agentic-systems/README.md)
- **Concepts behind Project 05:** [Interview Prep](../15-interview-prep/README.md)
- **Additional self-contained AI engineering labs:** [AI Engineering Labs](../../ai-engineering/labs/README.md)
