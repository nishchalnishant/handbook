---
module: "05 — RAG Systems"
topic: "Query Transformation & Conversational RAG"
subtopic: "Intent Routing, Query Rewriting, Multi-Query, HyDE, Step-Back Prompting, and Conversational Condensation"
prerequisites:
  - "03-hybrid-search-and-reranking.md"
  - "../03-prompt-and-context-engineering/03-context-engineering.md"
difficulty: "intermediate"
tags:
  - "query-rewriting"
  - "multi-query"
  - "hyde"
  - "step-back-prompting"
  - "conversational-rag"
  - "coreference"
status: "unread"
---
# Query Transformation & Conversational RAG

```mermaid
flowchart LR
    T["User Turn + History + Session State"] --> RT{"Intent Router"}
    RT -->|"Chit-Chat / Clarification"| DIRECT["Skip Retrieval -> Reply / Update State"]
    RT -->|"Conversational Follow-Up"| COND["Condense Follow-Up -> Standalone Query + Sticky Filters"]
    COND --> XF{"Query Transform"}
    XF -->|"Short / Vocabulary Gap"| HYDE["HyDE or Query Rewrite"]
    XF -->|"Broad / Multi-Aspect"| MQ["Multi-Query + Step-Back"]
    XF -->|"Clear Lookup"| RAW["Original + Rewrite"]
    HYDE & MQ & RAW --> RET["Hybrid Search + RRF + Rerank"]
    RET --> GEN["Generate (Recent Turns + State + Grounded Sources)"]
```

## 1. The Problem & Intuition

Users rarely type clean, self-contained search queries. In real RAG systems, raw queries fail before the vector index even runs for four distinct reasons:
1. **Short & underspecified:** `"pricing?"` produces a broad, low-information vector that matches general finance pages rather than your Enterprise pricing tier.
2. **Question–document style asymmetry:** Users ask short questions (`"Why does sync fail with 403?"`), while docs contain declarative troubleshooting guides.
3. **Too narrow or multi-faceted:** `"What are the side effects of Drug X for pediatric Stage 3 patients?"` may miss high-level dosing contraindications documented under `"general Drug X precautions"`.
4. **Conversational coreference:** In multi-turn chat, `"Does it support SSO?"` or `"What about in the EU?"` relies on earlier turns; embedding `"Does it support SSO?"` verbatim retrieves irrelevant noise.

Query transformation and conversational state management fix the **input side** of retrieval without touching the index.

## 2. First-Principles Mechanics & Math

Treat query transformation like a triage nurse before an expensive lab test: first decide whether retrieval is needed at all, next resolve pronouns from recent turns into a standalone request, and only expand into multiple search phrasings when a raw query looks too vague or multi-faceted to hit cleanly.

### Query Transformation Techniques

1. **Intent Routing & Self-Querying Filters:**
   Classify whether retrieval is even needed (`docs`, `sql`, `no_retrieval`, `clarify`) and extract structured metadata filters from natural language (`"Q4 2025 pricing docs"` $\to$ `{"query": "pricing", "filter": {"quarter": "Q4", "year": 2025}}`). Skipping retrieval on `"thanks!"` or `"explain your last bullet simpler"` saves an entire retrieval round-trip.

2. **Query Rewriting & Multi-Query Expansion (RAG-Fusion):**
   An LLM rewrites the query into $n$ diverse search phrasings $\{q_1, \dots, q_n\}$ (expanding acronyms, adding domain synonyms). Each runs hybrid search in parallel, and lists are merged via RRF:
   $$R_{\text{fused}} = \text{RRF}\!\left(\text{search}(q_0),\; \text{search}(q_1),\; \dots,\; \text{search}(q_n)\right)$$
   - *Cost:* $+1$ fast LLM call + $(n+1)$ parallel searches (latency stays low if searches run concurrently, though DB QPS multiplies by $n+1$).

3. **HyDE (Hypothetical Document Embeddings):**
   Instead of embedding question $q$, prompt an LLM to generate a plausible hypothetical passage $h = \text{LLM}(q)$ answering $q$, embed $h$ (optionally averaging $\frac{1}{k}\sum \hat{h}_j$ or fusing with $\hat{q}$), and search dense vectors with $\hat{h}$.
   - **Why it helps:** $h$ shares declarative style, vocabulary, and length distribution with real stored documents, reducing the question–passage geometric gap in zero-shot domains.
   - **When HyDE fails catastrophically:** On **rare, proprietary, or post-cutoff queries** where the LLM *doesn't* know the domain! The LLM hallucinates a confident-sounding wrong feature or wrong API name inside $h$, steering the vector search directly into irrelevant documents—moving hallucination upstream into retrieval where it's harder to spot. Always fuse HyDE with the original query (`RRF(search(q), search(h))`) rather than replacing $q$ blindly.

4. **Step-Back Prompting:**
   Abstract a hyper-specific query (`"Side effects of metformin in elderly renal patients"`) into a broader principle query (`"Metformin contraindications and general safety"`), retrieving both specific and foundational chunks together.

### Conversational Query Condensation & Session State

In multi-turn RAG, raw chat history cannot be fed straight into the retriever. We separate **understanding user intent** from **grounding facts**:

1. **Query Condensation:** Pass the last $4\text{–}8$ turns + current message to a small, fast model (`gpt-4o-mini` / Haiku / 8B) to output structured JSON: `{"needs_search": bool, "standalone_query": str, "topic_switched": bool, "extracted_filters": dict}`.
   - *Rule:* Resolve pronouns (`"it"`, `"that plan"`), carry forward active product/region constraints, and **drop old constraints if the user switches topics**.
   - *Safety hedge:* Run hybrid search on **both** `standalone_query` and `raw_message` (if `len > 3` words) fused via RRF when rewrite drift is risky.
2. **Structured Session State:** Track `{active_entities, sticky_filters, cited_source_ids, rolling_summary}` explicitly rather than hoping the LLM re-reads 30 turns of chat history accurately.
3. **Turn-by-Turn Context Budget:** Divide the generator window explicitly (e.g., 16K budget: `1K` system rules + `0.5K` session state/summary + `3K` last 4–6 verbatim turns + `10K` fresh & carried-over sources + `1.5K` output reserve). Include the strict prompt boundary: *"Use conversation history ONLY to understand intent; use retrieved `<source>` blocks ONLY for factual claims."*

## 3. Worked Numerical Example

Suppose a multi-turn user asks Turn 4: `"What about rate limits on it?"` after discussing `"Acme Vault API"` in `"eu-west"` on Turns 1–3.

1. **Without Condensation:**
   - Raw embedding of `"What about rate limits on it?"` matches generic rate-limit docs across 12 products; `region` filter is missing. Recall@5 on the true Vault EU doc = **0.00**.

2. **With Condensation + Multi-Query + Latency/Budget Math:**
   - **Step 1 (Condense, fast 8B/mini model, ~180 tokens in / ~40 tokens out):**
     Outputs `{"needs_search": true, "standalone_query": "Acme Vault API rate limits", "sticky_filters": {"product": "vault", "region": "eu-west"}}`. Latency: **140 ms**.
   - **Step 2 (2-variant Multi-Query + Original in parallel, QPS = 3x on DB):**
     Variants: `q0 = "Acme Vault API rate limits"`, `q1 = "Acme Vault requests per minute throttling quota"`, `q2 = "Vault API 429 limits eu-west"`.
     Because all 3 searches run concurrently (`asyncio.gather`) against `product="vault" AND region="eu-west"`, wall-clock retrieval latency stays **25 ms** (vs 20 ms for 1 query), while DB compute load is $3\times$.
   - **Step 3 (Context Assembly within 12K-token Generator Budget):**
     - System prompt: `650` tokens
     - Session state (`product=vault, region=eu-west`) + summary of turns 1–2: `350` tokens
     - Turn 3 verbatim: `450` tokens
     - Reranked top-5 sources (`5 × 450`): `2,250` tokens
     - Total prefill $= \mathbf{3,700\text{ tokens}}$ (leaving $8,300$ headroom). End-to-end added latency from condensation = **+140 ms** to turn a 0% recall miss into a rank-1 hit.

## 4. Minimal Code Pattern

```python
from __future__ import annotations

from dataclasses import dataclass, field

@dataclass
class SessionState:
    entities: dict[str, str] = field(default_factory=dict)
    sticky_filters: dict[str, str] = field(default_factory=dict)
    cited_ids: list[str] = field(default_factory=list)
    summary: str = ""

CONDENSE_PROMPT = """Rewrite the latest user message into a standalone search query.
- Resolve pronouns using recent history and active entities: {entities}
- Carry over sticky filters unless the user changes topic: {filters}
- If no search is needed (greeting, thanks, reformat previous answer), set needs_search=false.
Return JSON: {{"needs_search": bool, "standalone_query": str, "topic_switched": bool, "filters": dict}}

History: {history}
Latest user message: {message}"""

def conversational_retrieve(message: str, history: list[dict], state: SessionState,
                            fast_llm_json, hybrid_search, rrf_fn, rerank_fn):
    plan = fast_llm_json(CONDENSE_PROMPT.format(
        entities=state.entities,
        filters=state.sticky_filters,
        history=history[-6:],
        message=message,
    ))
    if plan["topic_switched"]:
        state.sticky_filters = plan.get("filters", {})
    else:
        state.sticky_filters.update(plan.get("filters", {}))

    if not plan["needs_search"]:
        return []  # answer directly from history + previously cited sources

    q_clean = plan["standalone_query"]
    # Multi-query expansion (2 paraphrases + condensed query) fused via RRF
    variants = fast_llm_json(f"Generate 2 keyword-rich search paraphrases for: {q_clean}")["queries"]
    ranked_lists = [hybrid_search(q, filters=state.sticky_filters, k=30) for q in [q_clean, *variants]]
    fused = rrf_fn(ranked_lists)[:50]
    return rerank_fn(q_clean, fused, top_k=5)
```

## 5. Failure Modes, Tradeoffs & Production Reality

| Failure Mode | What Breaks First | Root Cause | Production Fix |
|---|---|---|---|
| **HyDE hallucination hijack** | Retrieval surfaces wrong product/API docs on proprietary queries | Model invents plausible-but-false terms in hypothetical answer | Never use HyDE alone; fuse `RRF(search(raw_q), search(hyde_doc))` and disable on entity/code lookups |
| **Condensation topic-bleed** | User switches from Billing to Auth; rewriter drags `"Billing"` into query | Prompt blindly merges all prior entities into every follow-up | Instruct rewriter to detect `topic_switched=true` and reset `sticky_filters` |
| **Answer drift across turns** | Assistant hallucinates by treating its own prior summary as ground truth | Chat history mixed with evidence without role separation | Prompt: *"History is for intent only; cite retrieved `<source>` blocks for all facts"*; carry over `cited_ids` |
| **Multi-query QPS amplification** | Vector DB CPU saturates at $4\times$ traffic spikes | Generating 3–5 variants per query multiplies search load by $4\text{–}6\times$ | Trigger multi-query conditionally (only on short/ambiguous queries or low initial score) |
| **Latency bloat on simple turns** | `"Hi"` or `"Thanks"` takes 2.5 seconds | Running condensation + HyDE + search on conversational turns | Put a fast intent router first (`needs_search=false` skips retrieval completely) |

**What breaks first in practice:** Unmonitored **query rewrite drift**—the condenser drops a version number (`"v2"`), alters an exact error code (`"4012"` $\to$ `"401"`), or drags stale filters from 4 turns earlier. Always log `(raw_turn, condensed_query, extracted_filters)` in traces so you can inspect rewrites immediately when users thumbs-down an answer.

## 6. Interview Angles

### Q1 (Easy): Why does conversational RAG break on follow-up questions like "Does it work on Linux?", and how do you fix it?
- **Answer:** Single-turn RAG embeds the user message directly. Embedding `"Does it work on Linux?"` has almost zero semantic signal about *what* `"it"` refers to, so retrieval returns random OS compatibility docs across unrelated products. Fix it with **query condensation**: pass the last 4–6 turns and structured `SessionState` (`active_entities`, `sticky_filters`) to a fast LLM to rewrite the turn into a standalone query (`"Does Acme Sync v3 work on Linux?"`), while also classifying whether retrieval is even needed.
- **Cross-questions to expect:**
  - *What happens if the user asks `"Make that shorter"` or `"Explain bullet 2"`?* → An intent router should skip new retrieval and reuse the previous turn's already-retrieved sources (`cited_source_ids`) rather than running a fresh search.
  - *Why keep explicit `SessionState` instead of just passing 30 turns of raw chat history?* → Long histories blow token budgets, push constraints into the lost-in-the-middle zone, and cause old constraints (`"we are on EU region"`) to be forgotten.
- **Trap:** Putting the entire 20-turn conversation into the embedding model directly—bi-encoders aren't trained to resolve multi-turn coreference and exceed token limits or dilute the current question.

### Q2 (Medium): Explain HyDE (Hypothetical Document Embeddings). When does it improve retrieval, and when does it make retrieval strictly worse?
- **Answer:** HyDE asks an LLM to generate a hypothetical passage that would answer the user's query, then embeds that passage instead of (or alongside) the raw query. It helps when queries are short, vague, or phrased as questions while the corpus consists of detailed declarative documents—because the hypothetical passage mimics document vocabulary and structure, landing closer to real answer chunks in embedding space. It makes retrieval **strictly worse** on rare, proprietary, or exact-identifier queries where the LLM lacks knowledge: the generator hallucinates plausible-sounding wrong terminology, and the retriever fetches neighbors of that fiction.
- **Cross-questions to expect:**
  - *How do you mitigate HyDE's hallucination risk in production?* → Fuse `RRF(search(raw_query), search(hyde_passage))` so exact keywords in the raw query anchor retrieval, and gate HyDE off when queries contain exact codes/SKUs or when BM25 already finds strong hits.
  - *What is the latency/cost tradeoff of HyDE?* → Adds a full LLM generation call on the critical path *before* retrieval can even begin (+300–800ms), unlike query rewriting which only emits ~20 tokens.
- **Trap:** Claiming HyDE solves hallucinations—it actually moves LLM hallucination *upstream into the retrieval step* on out-of-domain queries.

### Q3 (Hard): A multi-turn enterprise assistant handles 200 QPS with a p95 latency SLO of 2.5 seconds. How do you design query transformation without blowing up latency or DB QPS?
- **Answer:** Use **conditional, tiered transformation** rather than running every trick unconditionally: (1) Run a single small, fast router+condenser call (100–150ms via an 8B/mini model with strict JSON schema) *only* when `len(history) > 0` or the query looks ambiguous; simple single-turn lookups skip condensation completely. (2) Keep DB QPS bounded: run 1 condensed query + 1 lexical/expanded variant only when initial top-1 rerank confidence falls below a threshold (adaptive expansion), instead of $5\times$ RAG-Fusion on every turn. (3) Enforce `sticky_filters` deterministically in code from `SessionState` rather than relying on the LLM to remember them across turns. (4) Log `(raw, condensed, filters, top1_score)` to tune router precision offline.
- **Cross-questions to expect:**
  - *If your condenser runs on a small 8B model and accidentally corrupts an exact error code (`ERR_4012` $\to$ `ERR_401`), how do you protect exact-match recall?* → Keep the original un-rewritten query's exact tokens (or BM25 search over `raw_message + extracted_entities`) in RRF fusion so a bad rewrite never drops verbatim identifiers.
  - *How do you evaluate conversational RAG offline?* → Multi-turn conversation trajectories (not isolated turns!), grading both **rewrite accuracy** (does condensed query preserve intent & constraints?) and **turn-level Recall@k & cross-turn consistency**.
- **Trap:** Stacking condensation + HyDE + 5x multi-query + step-back sequentially on every request—adding 1.5s+ pre-retrieval LLM latency and multiplying vector DB load by 6x.

## 7. Takeaways & Connections

- **Fix underspecified and conversational queries upstream** via fast intent routing, query condensation, and explicit `SessionState` (`entities`, `sticky_filters`, `cited_ids`).
- **Use multi-query + RRF** for ambiguous/multi-aspect queries, **step-back prompting** for overly specific queries, and **HyDE cautiously** (fused with raw query, never alone on proprietary facts).
- **Separate history from facts in the prompt:** History resolves *what the user means*; retrieved `<source>` blocks supply *every factual claim*.
- **Next:** [Agentic RAG, CRAG & Self-RAG](05-agentic-rag-crag-and-self-rag.md) generalizes single-pass query transforms into bounded iterative retrieval loops.
- **Related:** [Agent Memory Systems](../07-agents-and-agentic-systems/03-agent-memory-systems.md) covers long-term user memory beyond single-session RAG state.
