---
module: "05 — Prompt & Context Engineering"
topic: "Context Engineering"
subtopic: "Token Budgets, Prefix Caching, Compaction, Context Rot & Isolation"
prerequisites: ["05-prompt-and-context-engineering/01-prompt-anatomy-and-design.md"]
difficulty: intermediate
tags: ["context-engineering", "prefix-caching", "token-budget", "compaction", "lost-in-the-middle", "context-rot"]
status: unread
---
# Context Engineering

```mermaid
flowchart TB
    subgraph PREFIX["Stable Cacheable Prefix (Exact Token Match -> ~90% Read Discount)"]
        direction LR
        SYS["System Prompt"] --> TOOLS["Sorted Tool Schemas"] --> EX["Static Few-Shot"] --> DOCS["Shared Reference Docs"]
    end
    subgraph VOL["Volatile Per-Turn Tail (Budgeted & Pruned)"]
        direction LR
        MEM["User Memory"] --> HIST["Compacted History + Recent Turns"] --> RAG["Reranked RAG Chunks (Edges > Middle)"] --> Q["User Turn"]
    end
    PREFIX --> VOL --> WIN["Context Window Budget"]
    WIN -->|"Agent Heavy Subtask"| SUB["Isolated Subagent (Fresh Window -> Condensed Summary)"]
```

## 1. The Problem & Intuition

**Prompt engineering** designs the wording of instructions (~100 tokens). **Context engineering** designs *everything* entering the model's context window on every call (~10K–100K+ tokens): what enters, what gets excluded, in what exact byte/token order it is serialized, and how it is compressed over long sessions.

In production, **context selection and ordering almost always dominate prompt wordsmithing**. Even when models advertise 128K–1M+ token windows, treating the window as a dumping ground fails on three fronts:
1. **Cost:** Input tokens are billed on every turn; full-history chat grows quadratically $O(T^2)$ across turns.
2. **Latency:** Prefill compute scales with total uncached prompt length, directly inflating TTFT.
3. **Quality ("Context Rot" & "Lost in the Middle"):** Accuracy degrades well before the context limit as irrelevant distractors dilute attention, and models recall facts placed at the **beginning or end** of long contexts significantly better than facts buried in the **middle** (Liu et al., 2023; RULER / Chroma Context Rot benchmarks).

### Context Window as an Explicit Token Budget

Allocate hard slot caps just like a latency budget:

| Context Slot | Stability | Typical Budget (32K Target) | Management Strategy |
|---|---|---|---|
| **System & Policies** | Static | 1.5K | Keep concise; cache in prefix |
| **Tool Definitions** | Mostly static | 2.5K | Sort deterministically; use dynamic tool search if $>30$ tools |
| **Static Reference / Examples** | Static | 4.0K | Put before volatile slots for cache hits |
| **User Memory / Profile** | Per-user | 1.0K | Structured key-value facts |
| **Conversation History** | Volatile (grows) | 6.0K | Rolling compaction + verbatim recent turns |
| **Retrieved RAG Chunks** | Volatile | 12.0K | Metadata filter $\to$ hybrid search $\to$ rerank $\to$ dedupe |
| **Tool Results** | Volatile (bursty) | 1.0K | Truncate / clear stale bulky outputs after use |
| **Reserved Output** | N/A | 4.0K | Hard reserve (`max_completion_tokens`) |

## 2. First-Principles Mechanics & Math

### Quadratic Cost of Unbounded Multi-Turn History

If a user sends $K$ turns, each adding $\Delta$ tokens (user + assistant), total cumulative input tokens without caching or truncation grow quadratically:

$$N_{\text{in\_total}} = \sum_{t=1}^{K} \big(S + (t - 1)\Delta\big) = K S + \frac{K(K - 1)}{2} \Delta$$

Over $K = 40$ turns with $S = 2{,}000$ and $\Delta = 500$, cumulative input tokens reach $80{,}000 + 390{,}000 = \mathbf{470{,}000}$ tokens—nearly half a million tokens for a single chat session!

### Prefix Caching Mechanics (API & Self-Hosted)

Both hosted APIs (OpenAI automatic prefix caching, Anthropic `cache_control` breakpoints, Gemini context caching) and self-hosted engines (vLLM Automatic Prefix Caching, SGLang RadixAttention) reuse stored **KV-cache blocks** for any **exact token prefix match** from index `0` up to the first differing token:

$$\text{Effective Input Cost} = N_{\text{cached}} \cdot (0.10 \cdot P_{\text{in}}) + N_{\text{uncached}} \cdot P_{\text{in}}$$

(Note: some providers charge a small cache-write premium, e.g., $1.25\times$, on the first miss, breaking even after just 1–2 cache hits; self-hosted prefix caching skips prefill FLOPs entirely, cutting TTFT and boosting throughput.)

**The Prefix Invariance Rule:** Because KV cache keys depend on all preceding tokens (causal attention), **a single changed token at index $j$ invalidates the entire cache for all tokens $\ge j$**. Therefore, put **100% static content first** and **volatile content last**—and serialize JSON keys deterministically (`sort_keys=True`).

### Four Pillars of Long-Horizon Context Control

1. **Select:** Metadata ACL filter $\to$ reranker $\to$ deduplicate near-identical chunks $\to$ dynamic tool loading (don't dump 100 MCP schemas into every call).
2. **Compress:**
   - **Compaction:** When history approaches threshold (e.g., 70% budget), summarize older turns into a structured state (goal, constraints, decisions, file IDs, open TODOs) and keep the last $k$ turns verbatim.
   - **Tool-result clearing:** Replace old 5,000-token search/DOM outputs with a 1-line stub (`"[Cleared tool output: found 3 matching rows in orders.csv]"`).
3. **Write (External Scratchpads):** Persist plans, diffs, and discovered facts to external files/DB state outside the window; pull back by ID just-in-time.
4. **Isolate (Subagents):** Offload noisy search/browsing subtasks to a subagent with a clean context window; return only a concise 300-token summary to the main orchestrator.

## 3. Worked Numerical Example

**Scenario:** A coding/support agent runs a **20-turn session** with static system + tool schemas $S = 8{,}000$ tokens, adding $\Delta = 1{,}000$ tokens per turn (user + tool output + assistant). Input price $P_{\text{in}} = \$3.00 / 1\text{M}$, cached read price $= \$0.30 / 1\text{M}$ ($90\%$ off), cache write $= \$3.00 / 1\text{M}$. Compare three context designs:

1. **Bad Ordering (Timestamp `now()` in System Prompt line 1, Unbounded History):**
   - Cache hit rate $= \mathbf{0\%}$ (timestamp breaks prefix match at token 5 every turn!).
   - Total input tokens over 20 turns: $20(8{,}000) + \frac{20(19)}{2}(1{,}000) = 160{,}000 + 190{,}000 = 350{,}000$ tokens.
   - Input cost: $0.35 \times \$3.00 = \mathbf{\$1.05/\text{session}}$.

2. **Static Prefix First + Append-Only History (Prefix Cached, No Compaction):**
   - Turn 1 writes $8{,}000$ uncached tokens. Turns $2\text{–}20$: the growing prefix `(S + turns 1..t-1)` hits cache ($334{,}000$ cached tokens, $16{,}000$ uncached new-turn tokens across turns).
   - Input cost: $\frac{16{,}000(3.00) + 334{,}000(0.30)}{10^6} = \$0.048 + \$0.1002 = \mathbf{\$0.148/\text{session}}$ (**7.1$\times$ cheaper**!).

3. **Static Prefix + Compaction & Tool-Result Clearing (Cap volatile history $\le 6{,}000$ tokens):**
   - Prevents context rot in turns 12–20 *and* caps worst-case turn latency (TTFT stays flat instead of growing linearly), yielding similar ~$0.15 cost while keeping retrieval/tool accuracy high.

## 4. Minimal Code Pattern

```python
import json
from dataclasses import dataclass


@dataclass
class Message:
    role: str
    content: str
    tokens: int
    is_tool_output: bool = False


def serialize_tools_deterministically(tools: list[dict]) -> str:
    """Sort tools & keys so byte representation never invalidates prefix KV cache."""
    ordered = sorted(tools, key=lambda t: t["function"]["name"])
    return json.dumps(ordered, sort_keys=True, separators=(",", ":"))


def pack_context_window(
    system_static: str,
    tool_schemas_json: str,
    history: list[Message],
    rag_chunks: list[tuple[str, str, int]],  # (doc_id, text, tokens) sorted best-first
    user_query: str,
    *,
    max_history_tokens: int = 6_000,
    max_rag_tokens: int = 8_000,
) -> list[dict[str, str]]:
    """Orders static prefix first (cacheable) and places highest-value RAG chunks at edges."""
    # 1. Clear bulky old tool outputs (keep most recent 2 turns intact)
    cleaned_hist: list[Message] = []
    for idx, msg in enumerate(history):
        if msg.is_tool_output and idx < len(history) - 2 and msg.tokens > 300:
            cleaned_hist.append(Message(msg.role, "[Old tool output cleared]", tokens=10))
        else:
            cleaned_hist.append(msg)

    # 2. Fit recent history within budget (newest first, never cut mid-pair)
    kept_hist, used_h = [], 0
    for msg in reversed(cleaned_hist):
        if used_h + msg.tokens > max_history_tokens:
            break
        kept_hist.append(msg)
        used_h += msg.tokens
    kept_hist.reverse()

    # 3. Budget RAG chunks and reorder U-shaped: best at start & end to fight lost-in-the-middle
    selected_rag, used_r = [], 0
    for doc_id, text, toks in rag_chunks:
        if used_r + toks > max_rag_tokens:
            break
        selected_rag.append(f'<doc id="{doc_id}">{text}</doc>')
        used_r += toks

    # Interleave: rank 0 at start, rank 1 at end, rank 2 second, etc.
    u_ordered = [""] * len(selected_rag)
    left, right = 0, len(selected_rag) - 1
    for i, chunk_xml in enumerate(selected_rag):
        if i % 2 == 0:
            u_ordered[left] = chunk_xml; left += 1
        else:
            u_ordered[right] = chunk_xml; right -= 1

    rag_block = "<context>\n" + "\n".join(u_ordered) + "\n</context>" if u_ordered else ""
    msgs = [{"role": "system", "content": f"{system_static}\n{tool_schemas_json}"}]
    msgs.extend({"role": m.role, "content": m.content} for m in kept_hist)
    msgs.append({"role": "user", "content": f"{rag_block}\n<question>{user_query}</question>"})
    return msgs
```

## 5. Failure Modes, Tradeoffs & Production Reality

| Failure Mode | Root Cause | Production Fix |
|---|---|---|
| **0% prefix cache hit rate** | Putting `current_timestamp`, `user_id`, `request_id`, or unsorted tool dicts in the system prompt | Move all per-request/per-user metadata to the *end* (volatile user turn); sort JSON keys |
| **Cache thrashing across replicas** | Load balancer round-robins same-session requests across 8 self-hosted vLLM pods | Use **prefix-aware / session-affinity routing** at the gateway |
| **Context poisoning in agents** | An early hallucination or noisy HTML scrape stays in history and gets reinforced every turn | Validate tool results, strip boilerplate, isolate noisy search into subagents, compact cleanly |
| **Instruction drift in 30-turn chats** | System rules buried 40K tokens back lose attention weight | Keep system rules short; restate 1–2 critical format/policy constraints near the final user turn |
| **Compaction amnesia** | Free-form summarization silently drops exact error codes, UUIDs, or file paths | Use a **structured compaction schema** pinning IDs, paths, constraints, and open TODOs verbatim |

## 6. Interview Angles

### Q1 (Easy): What is the difference between prompt engineering and context engineering, and why does context engineering matter more in production?
**Answer:** Prompt engineering focuses on crafting the instruction text (role, task wording, formatting). Context engineering is systems-level curation of the **entire token payload** sent to the model: system rules, tool schemas, user memory, conversation history, retrieved docs, and tool outputs—managing token budgets, prefix-cache ordering, compression, and isolation. In production, a mediocre prompt with the exact right 3 retrieved chunks beats a masterpiece prompt fed stale, noisy, or truncated context.

**Cross-questions to expect:**
- *Why not just dump everything into a 1M-token context window and skip retrieval?* -> Three reasons: cost scales with input tokens per call, TTFT prefill latency grows with length, and distractors trigger context rot and lost-in-the-middle errors—plus 1M windows have no native document-level ACLs.
- *Where do you put the most important retrieved chunks?* -> At the very **beginning and end** of the context block (U-shaped placement), never buried in the middle.

**Trap:** Treating context engineering as simply increasing `max_tokens` or stuffing `top_k=50` chunks into every request.

### Q2 (Medium): Name four subtle engineering mistakes that silently destroy LLM prefix-cache hit rates, and explain how KV-cache prefix matching works.
**Answer:** Causal LLMs compute each token's Key/Value tensors conditioned on *every preceding token*. Therefore, prefix caching (both cloud APIs and vLLM/SGLang) requires an **exact token-level match starting from token 0**. Four silent cache killers: (1) Putting `Current date/time: ...` or `request_id` at the top of the system prompt; (2) Dynamically reordering or filtering tool definitions before the static instructions; (3) Non-deterministic JSON/dict serialization (`json.dumps` without `sort_keys=True`); (4) Inserting per-query dynamic few-shot examples or RAG docs *before* static reference material. Fix by placing 100% invariant content first and volatile content strictly at the tail.

**Cross-questions to expect:**
- *If I run a sliding window that drops turn 1 when turn 11 arrives, what happens to the prefix cache?* -> Dropping turn 1 shifts every subsequent token left, invalidating the KV cache for turns 2–10! **Pro tip:** Don't evict one turn at a time; keep history append-only until a batch compaction threshold (e.g., 70% window), then compact once—preserving cache hits across ~10 turns between compactions.
- *What happens in self-hosted serving if two pods hold different prefix caches?* -> Without prefix-aware routing, random load balancing cuts cache hits by $1/N_{\text{replicas}}$.

**Trap:** Implementing a per-turn rolling sliding window (`turns[-6:]`)—it invalidates the KV cache on *every single turn* once the window fills!

### Q3 (Hard): Design the context management architecture for a long-running software-engineering agent that reads dozens of files, runs failing tests, and lasts 60+ turns.
**Answer:** Combine four mechanisms around a strict token budget:
1. **Cacheable Prefix:** Static coding policy + sorted tool schemas + repository architecture summary (cached).
2. **Tool-Result Clearing & Truncation:** Cap stdout/stderr/grep outputs (e.g., head+tail 100 lines); once a tool output is $>3$ turns old, replace the raw dump with a 1-line stub while keeping the file path/handle for re-reading if needed.
3. **External Structured State (Memory File / Scratchpad):** Maintain an explicit task ledger outside the chat log (`plan`, `edited_files`, `failing_tests`, `key_symbols`) updated deterministically by tool wrappers.
4. **Subagent Context Isolation + Threshold Compaction:** Delegate noisy repo exploration ("find all callers of `AuthMiddleware` across 40 files") to a read-only subagent with a fresh context window that returns only a 10-line list of `file:line` references. When the parent window hits ~70% budget, run structured compaction keeping the last 4 turns verbatim.

**Cross-questions to expect:**
- *Why cap compaction at ~70% rather than 98%?* -> Waiting until 98% triggers context rot earlier and leaves no headroom for a large tool output or reasoning burst before hitting the hard window limit.
- *How do you prevent compaction from losing a critical compiler error or variable name?* -> Use a structured compaction prompt/schema that explicitly preserves exact identifiers, file paths, and unresolved errors verbatim, alongside the external task ledger.

**Trap:** Summarizing every turn continuously—this both invalidates the prefix cache every turn *and* compounds lossy summary drift ("telephone game" forgetting).

## 7. Takeaways & Connections

- **Budget the context window:** Every token competes for attention, latency (TTFT), and dollars.
- **Static first, volatile last:** Never put timestamps, IDs, or dynamic examples ahead of cacheable prefixes; compact in batches rather than sliding turn-by-turn.
- **Fight context rot actively:** Rerank, dedupe, place critical facts at edges, clear stale tool outputs, and isolate noisy subtasks in subagents.

**Next & Related Reading:**
- [Prompt Versioning & Pipelines](./04-prompt-versioning-and-pipelines.md)
- [Caching Strategies for LLMs](../12-ai-architecture-and-llmops/02-caching-strategies-for-llms.md)
- [Agent Memory Systems](../09-agents-and-agentic-systems/03-agent-memory-systems.md)
- [Distributed Serving, Prefix Routing & Multi-Tenancy](../11-inference-serving-and-ai-infra/06-distributed-serving-routing-and-multi-tenancy.md)
