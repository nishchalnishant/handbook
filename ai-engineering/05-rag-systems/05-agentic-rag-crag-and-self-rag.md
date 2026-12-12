---
module: "05 — RAG Systems"
topic: "Agentic RAG, CRAG & Self-RAG"
subtopic: "Agency Levels 0-4, Adaptive & Corrective Routing, Self-RAG Reflection Tokens, and Retrieval Budgets"
prerequisites:
  - "04-query-transformation-and-conversational-rag.md"
  - "../02-python-and-api-foundations/04-structured-outputs-and-constrained-decoding.md"
difficulty: "advanced"
tags:
  - "agentic-rag"
  - "crag"
  - "self-rag"
  - "router-rag"
  - "multi-hop"
  - "tool-use"
status: "unread"
---
# Agentic RAG, CRAG & Self-RAG

```mermaid
flowchart TB
    Q["User Question"] --> L1{"Router / Adaptive Check"}
    L1 -->|"No Retrieval Needed"| GEN["Direct Answer"]
    L1 -->|"Structured / Live Data"| SQL["SQL / API Tool"]
    L1 -->|"Docs / Multi-Hop"| LOOP["Plan Query & Call Retrieval Tool"]
    LOOP --> GRADE{"CRAG / Sufficiency Grade (Budget Left?)"}
    GRADE -->|"Incorrect / Missing + Budget Left"| RW["Rewrite Query or Switch Source (Step <= Max)"] --> LOOP
    GRADE -->|"Ambiguous / Fallback"| WEB["Web Search / Secondary Source"] --> GEN
    GRADE -->|"Sufficient & Supported"| GEN
    GRADE -->|"Budget Exhausted"| PART["Partial Answer + Explicit Gaps"]
```

## 1. The Problem & Intuition

Standard RAG (`embed query -> retrieve once -> generate`) is a rigid, single-pass pipeline. It breaks structurally on four classes of queries:
1. **Multi-source routing:** `"How many enterprise customers hit the bug fixed in v3.4?"` needs *both* a SQL query over customer telemetry and documentation search over v3.4 release notes.
2. **Dependent multi-hop chains:** `"What is the SLA of the team that maintains the billing service?"` cannot retrieve the SLA in pass 1 because the team name isn't known until pass 1 resolves `"billing service -> Payments team"`.
3. **Silent retrieval misses:** When pass 1 returns irrelevant chunks, a fixed pipeline hands junk to the LLM, producing a confident hallucination or unnecessary refusal.
4. **Unnecessary retrieval:** Running vector search on `"thanks, summarize that"` wastes latency and adds noisy distractors.

**Adaptive and Corrective RAG routing** replaces a rigid single pass with a conditional, bounded decision loop (self-contained here using structured JSON routing over retrieval functions; [Module 06](../06-tool-use-and-protocols/README.md) and [Module 07](../07-agents-and-agentic-systems/README.md) later generalize this pattern into cross-service tool protocols and autonomous agents). The key architectural discipline is picking the **lowest agency level** that solves your eval failures—because every extra LLM step multiplies latency, token cost, and compounding error risk.

## 2. First-Principles Mechanics & Math

### The 5 Levels of Retrieval Agency (0–4)

| Level | Pattern | Who Controls Flow | Added Cost / Latency | Best Used When |
|---|---|---|---|---|
| **0** | **Fixed Single-Shot RAG** | Deterministic code | $1\times$ retrieval + $1$ LLM call | Single-source factual lookups (default baseline) |
| **1** | **Router RAG** | Code + 1 classification call | $+1$ tiny LLM call (~100ms) | Mixed intents (`docs` vs `SQL` vs `API` vs `none`) |
| **2** | **Corrective / Adaptive (CRAG / Self-RAG)** | Code-defined retry loop | $+1\text{–}3$ evaluator/rewrite calls | Noisy retrieval needing relevance grading + fallback |
| **3** | **Multi-Step Decomposition (Plan-Retrieve)** | Fixed graph over sub-queries | $+2\text{–}5$ parallel/serial calls | Comparative & 2-hop questions (`"Compare A vs B"`) |
| **4** | **Full Tool-Using Agent (ReAct)** | Model chooses tools & stops | Unbounded without strict budgets ($3\text{–}10\times$ tokens) | Open-ended research & complex multi-source investigation |

### Router RAG & Adaptive-RAG

- **Router RAG (Level 1):** A fast classifier picks among discrete pipelines (`docs_rag`, `text_to_sql`, `live_api`, `no_retrieval`). Easy to test offline via routing accuracy.
- **Adaptive-RAG:** Estimates query complexity *first* (`A: direct answer`, `B: single-shot RAG`, `C: iterative multi-hop`), preventing simple queries from paying multi-hop latency.

### Corrective RAG (CRAG)

CRAG inserts a lightweight **retrieval evaluator** between retrieval and generation:
1. Grade each retrieved chunk $d_i$ against $q$ into three buckets: **Correct**, **Ambiguous**, or **Incorrect**.
2. **If Correct:** Extract/strip irrelevant sentences (knowledge refinement) and generate.
3. **If Incorrect:** Discard internal docs, rewrite the query, and fall back to **web search** (or a secondary index).
4. **If Ambiguous:** Combine refined internal chunks with fallback search results.

### Self-RAG (Fine-Tuned Reflection Tokens)

Unlike CRAG/Agentic RAG (external orchestration prompts wrapping any standard LLM), **Self-RAG** (Asai et al., 2023) fine-tunes the LLM's weights and vocabulary to emit special **reflection tokens** inline during decoding:
- `[Retrieve]` $\in \{\text{yes}, \text{no}, \text{continue}\}$: decides dynamically *whether* retrieval is needed.
- `[IsRel]` $\in \{\text{relevant}, \text{irrelevant}\}$: grades each retrieved passage independently (scored in parallel via beam/tree decoding).
- `[IsSup]` $\in \{\text{fully supported}, \text{partially}, \text{no support}\}$: verifies whether the candidate segment is entailed by the passage.
- `[IsUse]` $\in \{1 \dots 5\}$: scores overall utility of the final response.

You can approximate Self-RAG's *workflow* with prompt-based judges, but true Self-RAG is a **weight-level behavior** trained on reflection-annotated trajectories.

### Iterative Multi-Hop & Compound Error Math

For an $H$-hop chain where each hop independently succeeds with probability $p$ (finding the right bridging entity and formulating the next query), end-to-end chain probability without backtracking decays exponentially:
$$P(\text{chain succeeds}) = p^H$$
If $p = 0.85$ per hop, a 1-hop query succeeds $85\%$ of the time, whereas a 4-hop chain succeeds only $0.85^4 \approx \mathbf{52.2\%}$ of the time! Moreover, expected latency grows as:
$$T_{\text{total}} \approx \sum_{h=1}^{H} \left(T_{\text{plan},h} + T_{\text{retrieve},h} + T_{\text{grade},h}\right) + T_{\text{synth}}$$
Hence **parallel decomposition** (running independent sub-queries concurrently) always beats sequential hops whenever sub-queries don't depend on each other's outputs.

### Retrieval Tool Design & Hard Budgets

When exposing retrieval as Level-4 agent tools (`search_docs`, `query_sql`, `fetch_document`):
- **Narrow, explicit schemas:** Separate `query` from typed enum filters (`product`, `doc_type`), and inject `tenant_id`/`acl` **inside the tool executor from auth context—never as model arguments**.
- **Return compact previews, not full files:** Return `{doc_id, chunk_id, title, snippet, score}` so 5 tool calls don't blow the context window; let the agent call `fetch_document(doc_id)` only when a full page is needed.
- **Explicit empty-state feedback:** Return `"0 hits for query='X' with filter={...}. Try broader keywords or drop filters"` instead of `[]` so the agent adjusts intelligently instead of looping identically.
- **Hard stopping budgets:** Enforce `max_steps` (e.g., 5–6), `max_evidence_tokens` (e.g., 20K), `wall_clock_timeout` (e.g., 20s), **duplicate-query detection** (abort/force synthesis if the agent repeats a query), and `cost_cap_usd`.

## 3. Worked Numerical Example

Compare **Single-Shot RAG (Level 0)** vs. **Corrective RAG (Level 2)** vs. **Multi-Hop ReAct Agent (Level 4)** on a 1,000-query support workload (70% simple lookups, 20% noisy/ambiguous, 10% 3-hop investigations):

- **Unit Costs & Latencies:**
  - Retrieval (embed + hybrid + rerank): `120 ms`, `\$0.0005`
  - Fast grader/router/rewrite model (2K in, 50 out @ $\$0.15/1\text{M in}, \$0.60/1\text{M out}$): `150 ms` (`250 ms` for query rewrite), `\$0.00033`
  - Generator LLM (5K in, 300 out @ $\$2.50/1\text{M in}, \$10.00/1\text{M out}$): `1,200 ms`, `\$0.0155`

1. **Always Level 4 ReAct (avg `3.5` steps across all queries; accumulated `14K` input tokens):**
   - Latency per query: $3.5 \times (400\text{ ms plan} + 120\text{ ms retrieve}) + 1{,}200\text{ ms} = \mathbf{3{,}020\text{ ms}}$ (p95 $> 6\text{ s}$).
   - LLM token cost per query (3.5 planner steps averaging 6K in + final 14K in): $\approx \mathbf{\$0.068/\text{query}}$ ($4.4\times$ baseline!).

2. **Adaptive Routing (Level 1 Router $\to$ 70% Level 0, 20% Level 2 CRAG, 10% Level 4 bounded `max_steps=4`):**
   - **Per-branch latencies (including `150 ms` initial router):**
     - *70% Level 0:* $150 + 120 + 1{,}200 = \mathbf{1{,}470\text{ ms}}$ (`\$0.0163`).
     - *20% Level 2 CRAG (1 grade + 1 rewrite + 2nd retrieve):* $150 + 120 + 150 + 250 + 120 + 1{,}200 = \mathbf{1{,}990\text{ ms}}$ (`\$0.020`).
     - *10% Hard multi-hop tail (4.0 steps on complex queries):* $150 + 4.0 \times (400 + 120) + 1{,}200 = \mathbf{3{,}430\text{ ms}}$ (`\$0.068`).
   - **Weighted avg latency:**
     $$0.70(1{,}470) + 0.20(1{,}990) + 0.10(3{,}430) = 1{,}029 + 398 + 343 = \mathbf{1{,}770\text{ ms}}$$
   - **Weighted avg cost:**
     $$0.70(0.0163) + 0.20(0.020) + 0.10(0.068) = 0.0114 + 0.0040 + 0.0068 = \mathbf{\$0.0222/\text{query}}$$
   Adaptive routing cuts average cost by **$3.1\times$** and latency by **~41.4%** vs unconditional Level-4 loops while preserving high accuracy on the 10% hard multi-hop tail!

## 4. Minimal Code Pattern

```python
from __future__ import annotations

from dataclasses import dataclass, field
from typing import Literal
from pydantic import BaseModel


class RetrievalStep(BaseModel):
    sufficient: bool
    source: Literal["docs", "sql"]
    query: str


@dataclass
class Budget:
    max_steps: int = 4
    max_evidence_tokens: int = 12_000
    seen_queries: set[tuple[str, str]] = field(default_factory=set)


def bounded_adaptive_rag(
    question: str,
    tenant_id: str,
    retrievers: dict,
    llm_structured,
    llm_answer,
) -> dict:
    """Level 2/4 bounded retrieval loop with Pydantic routing and duplicate-query guard."""
    budget = Budget()
    evidence: list[dict] = []
    used_tokens = 0

    for _ in range(budget.max_steps):
        decision: RetrievalStep = llm_structured(
            prompt=(
                f"Question: {question}\n"
                f"Evidence so far ({len(evidence)} chunks): {evidence[-6:]}\n"
                "Set sufficient=true to answer now, or pick source ('docs'|'sql') and standalone query."
            ),
            response_model=RetrievalStep,
        )
        if decision.sufficient:
            break

        key = (decision.source, decision.query.strip().lower())
        if key in budget.seen_queries:
            break  # prevent infinite loop on identical retry
        budget.seen_queries.add(key)

        # ACL / tenant_id injected deterministically from server auth, NEVER from model args
        hits = retrievers[decision.source](query=decision.query, tenant_id=tenant_id, k=6)
        if not hits:
            evidence.append({"note": f"0 results for {decision.source}({decision.query}); broaden terms."})
            continue

        for h in hits:
            if used_tokens + h["tokens"] <= budget.max_evidence_tokens:
                evidence.append(h)
                used_tokens += h["tokens"]

    return {
        "answer": llm_answer(question, evidence, allow_partial=True),
        "steps_used": len(budget.seen_queries),
        "evidence_ids": [e.get("id") for e in evidence if "id" in e],
    }
```

## 5. Failure Modes, Tradeoffs & Production Reality

| Failure Mode | What Breaks First | Root Cause | Production Fix |
|---|---|---|---|
| **Unbounded retry loops** | Latency hits 60s timeout; single request burns \$0.50 | Model repeats slightly reworded queries returning 0 hits | Enforce `max_steps`, token/cost cap, and normalized duplicate-query detection |
| **Hop error propagation ($p^H$)** | Hop 2 fetches docs about the wrong entity confidently | Hop 1 retrieved wrong bridging entity with no verification | Grade intermediate hop sufficiency (CRAG check) and surface uncertainty |
| **Context window overflow across steps** | Generator hits limit or degrades via lost-in-the-middle | Appending full retrieved documents at every step | Return short previews from `search_docs`; cap `max_evidence_tokens`; compress/dedupe |
| **Wrong tool routing (silent failure)** | Agent queries `docs` for live account count and returns `"not found"` | Overlapping or vague tool descriptions | Write mutually exclusive tool descriptions + negative examples ("Not for metrics") |
| **Web fallback injection (CRAG)** | Untrusted external web snippets hijack answer | CRAG web fallback mixed directly into trusted internal context | Tag external sources clearly, sanitize text, isolate inside `<source untrusted="true">` |

**What breaks first in practice:** Teams jump straight to a Level-4 ReAct agent because it looks impressive in demos, only to hit **3–5$\times$ p95 latency spikes** on simple questions and silent tool-routing misses. Start at Level 0 (hybrid + rerank), add Level 1 routing when SQL/APIs enter, and reserve Level 2–4 strictly for verified multi-hop or low-confidence cases.

## 6. Interview Angles

### Q1 (Easy): When does standard single-shot RAG fail structurally, and what is the simplest upgrade before building a full ReAct agent?
- **Answer:** Standard single-shot RAG fails when a query needs **different data modalities** (e.g., SQL counts vs unstructured policies), **conversational/trivial skipping** (`"hello"`), or **multiple sub-retrievals** (`"Compare Plan A vs Plan B"`). Before deploying an open-ended ReAct agent, add **Level 1 Router RAG** (classify intent $\to$ `docs` / `sql` / `none`) and **Level 3 fixed parallel decomposition** (split comparative queries into 2–3 sub-queries executed concurrently). Both preserve predictable latency and are trivial to evaluate.
- **Cross-questions to expect:**
  - *Why is parallel query decomposition strictly preferable to sequential agent hops whenever sub-questions are independent?* → Wall-clock latency stays $\approx 1$ retrieval round instead of $N$ sequential LLM+search round trips, and there is zero hop-to-hop error compounding.
  - *How do you evaluate a Router RAG system?* → Track **routing confusion matrix** on a labeled intent set alongside end-to-end answer accuracy—a misrouted query fails silently downstream.
- **Trap:** Proposing an autonomous multi-step ReAct loop as the default architecture for single-document FAQ lookups.

### Q2 (Medium): Distinguish Self-RAG from Corrective RAG (CRAG) and standard Agentic RAG. Can you implement Self-RAG purely via prompting?
- **Answer:** **Agentic RAG** wraps an unmodified LLM in external orchestration code that invokes search tools in a loop. **CRAG** adds an explicit retrieval-quality evaluator (`Correct / Ambiguous / Incorrect`) that triggers query rewrites or web-search fallback when internal chunks score poorly. **Self-RAG** is fundamentally different in mechanism: it fine-tunes the LLM's own weights and tokenizer to emit specialized **reflection tokens** (`[Retrieve]`, `[IsRel]`, `[IsSup]`, `[IsUse]`) during generation, internalizing retrieval necessity, passage grading, and faithfulness critique into model decoding. You can *approximate* Self-RAG's control flow with external grader prompts (essentially CRAG), but you cannot replicate true Self-RAG without fine-tuning on reflection-labeled data.
- **Cross-questions to expect:**
  - *What is Self-RAG's biggest practical advantage over always-retrieve pipelines?* → Conditional `[Retrieve]` skipping saves retrieval overhead on general/conversational turns while `[IsSup]` checks support at claim/segment granularity.
  - *What is the hidden risk of CRAG's web-search fallback in an enterprise assistant?* → Mixing unverified public web pages with authoritative internal policies risks stale/wrong external facts and indirect prompt injection unless clearly separated and cited.
- **Trap:** Claiming "Self-RAG is just prompting GPT-4 to reflect before answering."

### Q3 (Hard): You are designing a Level-4 enterprise Agentic RAG system that accesses `search_docs`, `query_sql`, and `fetch_document`. How do you design the tool schemas and stopping controls to keep p95 latency, cost, and security bounded?
- **Answer:** Design tools for **token efficiency, deterministic security, and loop prevention**: (1) `search_docs` returns compact `{chunk_id, doc_id, title, 200-token snippet, score}`—never full 50-page PDFs; the agent calls `fetch_document(doc_id)` selectively. (2) Enforce `tenant_id` and `acl_groups` inside the tool execution layer from the user's verified JWT/session—never expose security filters as LLM tool arguments. (3) Return informative empty-result hints so the model adjusts filters rather than retrying identically. (4) Cap execution with `max_steps=5`, `max_evidence_tokens=16K`, `timeout=20s`, a normalized duplicate-query circuit breaker, and an adaptive router so 70%+ easy queries take the fast single-shot path while streaming progress updates (`"Searching release notes..."`) during multi-step runs.
- **Cross-questions to expect:**
  - *What metrics do you track to evaluate an Agentic RAG system beyond RAGAS Recall and Faithfulness?* → **Trajectory metrics**: routing accuracy, tool-call schema validity, average steps per query, duplicate/redundant search rate, budget-exhaustion rate, and quality-gain per dollar vs single-shot baseline.
  - *Why do multi-hop accuracy numbers degrade so fast past 3 hops?* → Compounding error ($p^H$) plus context dilution across steps; verify intermediate bridge entities before issuing dependent hops.
- **Trap:** Exposing `tenant_id` or `sql_where_clause` directly to LLM control without server-side injection/sandboxing, or omitting duplicate-query loop detection.

## 7. Takeaways & Connections

- **Climb the agency ladder (0 $\to$ 4) only when evals prove single-shot RAG fails** on routing, low-recall recovery, or multi-hop synthesis.
- **CRAG** grades retrieval quality and triggers rewrites/fallbacks; **Self-RAG** bakes `[Retrieve]/[IsRel]/[IsSup]/[IsUse]` decisions into fine-tuned weights; **Agentic RAG** exposes retrieval as bounded tools.
- **Always enforce hard budgets** (`max_steps`, `max_evidence_tokens`, duplicate-query guards, server-side ACLs) and measure trajectory metrics alongside quality.
- **Next & Related:** [GraphRAG & Multimodal RAG](06-graphrag-and-multimodal-rag.md) addresses corpus-wide sensemaking and visual PDFs; [Module 06: Designing Tool Schemas & Scaling Tools](../06-tool-use-and-protocols/02-designing-tool-schemas-and-tool-scaling.md) and [Module 07: Workflows vs Agents & Orchestration Patterns](../07-agents-and-agentic-systems/01-workflows-vs-agents-and-orchestration-patterns.md) expand these bounded loops into full multi-tool protocols and autonomous agent architectures.
