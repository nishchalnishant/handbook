---
module: "Interview Question Bank"
topic: "Revision Questions"
subtopic: "RAG and agents"
prerequisites: ["README.md"]
difficulty: "advanced"
tags: ["interview-prep", "rag", "agents", "question-bank"]
status: "unread"
---
# 6. RAG and agents

★ = asked very often. Deeper notes: [RAG systems](../ai-engineering/05-rag-systems/README.md), [embeddings and vector search](../ai-engineering/04-embeddings-and-vector-search/README.md), [agents](../ai-engineering/07-agents-and-agentic-systems/README.md), [tool use and MCP](../ai-engineering/06-tool-use-and-protocols/README.md).

## A. RAG

**Q1 [Easy] ★ Walk me through a RAG pipeline.** Ingest (parse, clean, chunk, embed, store with metadata) → query (rewrite, embed, retrieve top-k, rerank, filter by permissions) → generate with the retrieved context and citations → evaluate.

**Q2 [Medium] ★ How do you choose chunk size?** Small chunks: precise retrieval, lost context. Large chunks: more context, diluted embeddings and higher cost. Start at 300 to 800 tokens with 10 to 20% overlap, split on structure (headings, paragraphs), then tune by retrieval recall on your own eval set.

**Q3 [Medium] ★ Dense vs sparse (BM25) vs hybrid retrieval.** Dense catches meaning and paraphrase; BM25 catches exact terms, IDs, drug names, codes. Hybrid with Reciprocal Rank Fusion usually wins in enterprise data.

**Q4 [Medium] ★ What does a reranker do?** A cross-encoder scores (query, chunk) pairs jointly: more accurate than the bi-encoder but slower, so retrieve 50, rerank to 5.

**Q5 [Medium] ★ How do you evaluate RAG?** Separate retrieval and generation. Retrieval: recall@k, MRR, nDCG on labelled query-to-chunk pairs. Generation: faithfulness (is every claim supported?), answer relevance, citation accuracy. RAGAS-style metrics plus human spot checks.

**Q6 [Medium] ★ The answer is wrong. Was it retrieval or generation?** Check if the right chunk was in the retrieved set. Not there → retrieval problem (chunking, embedding model, filters, query rewrite). There but ignored → generation problem (prompt, context order, too much context, model).

**Q7 [Medium] How does HNSW work?** A layered graph of neighbours; search starts at the sparse top layer and greedily descends. Fast approximate search; tune M and ef for the recall/latency trade-off; memory-heavy.

**Q8 [Medium] ★ Metadata filtering and access control.** Store tenant, document permissions, date and type as metadata; filter at query time inside the vector search. Never rely on the LLM to hide documents a user can't see.

**Q9 [Medium] Query transformation.** Rewrite follow-up questions into standalone queries using chat history; HyDE (embed a hypothetical answer); multi-query; step-back questions.

**Q10 [Medium] Handling tables and PDFs.** Layout-aware parsing, keep tables as Markdown or structured rows, add section titles to chunks, parent-child chunks (retrieve small, send the larger parent).

**Q11 [Medium] Choosing an embedding model.** Test on your own data, not only MTEB; consider domain, language, dimension (storage cost), latency, and whether it's hosted or self-hosted. Re-embedding everything is the cost of switching.

**Q12 [Hard] ★ RAG vs long context.** Long context is simpler for a few documents but costs more per query, is slower, and models miss information in the middle. RAG scales to large corpora, adds permissions and citations. Often combine: retrieve, then use a generous context.

**Q13 [Hard] Keeping the index fresh.** Change-data capture or scheduled re-ingest, document version ids, delete tombstones, re-embed changed chunks only, blue-green re-index when you change the embedding model.

## B. Agents

**Q14 [Easy] ★ What's an agent vs a workflow?** Workflow: you fix the steps in code. Agent: the model decides the next step and which tool to call in a loop. Prefer workflows when the steps are known; agents for open-ended tasks.

**Q15 [Medium] ★ How does tool/function calling work?** You give tool names, descriptions and JSON schemas; the model returns a tool call with arguments; your code validates and runs it, then passes the result back; repeat until a final answer.

**Q16 [Medium] ★ ReAct vs plan-and-execute.** ReAct: think, act, observe, one step at a time; adaptive but can wander. Plan-and-execute: plan all steps first, then run them; cheaper and more predictable, re-plan on failure.

**Q17 [Medium] ★ How do you make agents reliable?** Small set of well-described tools, schemas with validation, max-step and budget limits, timeouts and retries, idempotent tools, human approval for actions that write or spend, structured state with checkpoints, tracing of every step, and an eval set of tasks.

**Q18 [Medium] ★ Multi-agent: when is it worth it?** When tasks split cleanly into roles with different tools or context (researcher, writer, reviewer). Costs: more tokens, more failure points, errors compound (0.9 per step over 5 steps ≈ 0.59). Start with one agent.

**Q19 [Medium] Agent memory.** Short-term: the conversation and scratchpad. Long-term: facts and past episodes in a store, retrieved when relevant. Summarise old turns to control context growth.

**Q20 [Medium] ★ What is MCP?** Model Context Protocol: a standard way to expose tools, resources and prompts to any LLM client, so one integration works across apps (solves N clients × M tools). Transports: stdio for local, streamable HTTP for remote.

**Q21 [Medium] LangGraph vs plain code.** LangGraph models the agent as a state graph with checkpoints, interrupts for human approval, and retries; plain code is simpler for a linear flow. Know why you chose either.

**Q22 [Medium] ★ How do you evaluate an agent?** Task success rate on a set of scenarios, tool-call accuracy, number of steps, cost and latency, safety violations; check the trajectory, not only the final answer; run several times since agents are non-deterministic (pass@k vs pass^k).

**Q23 [Hard] ★ Securing an agent with tools.** Least-privilege tools and credentials, allow-lists, sandboxing for code execution, confirmation for actions that write, treat tool output and retrieved text as untrusted (prompt injection), audit logs.

**Q24 [Hard] An agent loops forever or repeats the same tool call.** Step limits, detect repeated calls, feed back clear error messages, improve tool descriptions, add a planner or a fallback to a human.
