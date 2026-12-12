---
module: "13 — AI Architecture & LLMOps"
topic: "Latency Engineering & AI UX"
subtopic: "Critical-Path Profiling, Parallelism, Hedging, Co-Location & AI-Native UX"
prerequisites: ["13-ai-architecture-and-llmops/01-ai-application-architecture-and-gateway.md", "12-inference-serving-and-ai-infra/01-inference-physics-prefill-decode-and-roofline.md"]
difficulty: intermediate
tags: ["latency", "ttft", "tpot", "sse", "streaming", "hedging", "async", "speculative", "ai-ux"]
status: unread
---

# Latency Engineering & AI UX

```mermaid
flowchart LR
    U["User Action (< 100 ms Ack)"] --> PAR

    subgraph PAR["Parallel Pre-LLM Critical Path"]
        direction TB
        A["Load History + Auth"]
        B["Input Guardrail"]
        C["Speculative Raw Embed + BM25"]
        D["Optional Query Rewrite"]
    end

    PAR --> RER["Parallel Doc Fetch + Rerank"]
    RER --> HEDGE{"TTFT > p95 Timer?"}
    HEDGE -->|"No"| P1["Primary LLM Stream"]
    HEDGE -->|"Yes (Idempotent)"| P2["Hedged Backup Request (Take First)"]
    P1 & P2 --> SSE["SSE Stream (status -> sources -> tokens -> done)"]
    SSE --> UX["AI UX (Citations + Undo + Stop + Regenerate)"]
```

## 1. The Problem & Intuition

In RAG and agentic applications, latency is a property of the **entire pipeline**, not just the LLM call. Teams routinely spend weeks shaving $200\text{ ms}$ off model decode while ignoring a sequential $600\text{ ms}$ query rewrite, $300\text{ ms}$ cross-region embedding call, $400\text{ ms}$ serial document fetches, and an unlogged validation retry that adds $3\text{ s}$ at p95.

Worse, traditional web UX (a spinner followed by a final JSON payload) breaks completely when end-to-end (E2E) latency spans $2\text{--}15\text{ s}$ and outputs are probabilistic. Users abandon requests after $10\text{ s}$ without feedback, distrust ungrounded claims, and need safe ways to steer or undo actions. Effective latency engineering pairs **critical-path waterfall compression** (async parallelism, speculative work, hedged tail requests, region co-location) with **AI-native UX** (instant SSE stage updates, token streaming, inline citations, and reversibility-tiered controls).

## 2. First-Principles Mechanics & Math

### The Latency Decomposition Equation

An AI request's **Time to First Token (TTFT)** and **End-to-End (E2E)** latency decompose into additive critical-path terms:

$$\text{TTFT}_{\text{user}} = T_{\text{net}} + T_{\text{critical\_pre}} + \text{TTFT}_{\text{model}}(N_{\text{uncached}})$$

$$\text{E2E} = \text{TTFT}_{\text{user}} + N_{\text{out}} \cdot \text{TPOT} + T_{\text{post}} + \mathbb{I}_{\text{retry}} \cdot T_{\text{retry}}$$

where:
- $T_{\text{critical\_pre}}$ is the **longest serial path** of auth, history fetch, query rewrite, embedding, retrieval, reranking, and prompt assembly,
- $\text{TTFT}_{\text{model}}$ scales with **uncached prefill tokens** $N_{\text{uncached}}$ (quadratic attention / linear projection compute),
- $\text{TPOT}$ (Time Per Output Token, $\text{ms/token}$) is $1 / \text{throughput}_{\text{decode}}$,
- $T_{\text{post}}$ covers output parsing, schema validation, and output guardrails.

### Parallelism & Speculative Execution

If $m$ independent pre-LLM tasks have latencies $T_1, T_2, \dots, T_m$, serial execution costs $\sum_{i=1}^m T_i$, whereas parallel execution (`asyncio.gather`) reduces the stage to:

$$T_{\text{parallel}} = \max_{1 \le i \le m} T_i + \epsilon_{\text{overhead}}$$

For **speculative work**, when an optional slow step (like an LLM query rewriter taking $600\text{ ms}$) runs, launch raw-query embedding + retrieval **concurrently**. If the rewrite finishes and differs materially from the raw query, fire a second fast retrieval; if the raw query already suffices (e.g., standalone first turn), the retrieval is already done at $t = 150\text{ ms}$ instead of $750\text{ ms}$.

### Hedged Requests for Tail Latency

Provider serving queues exhibit heavy-tailed latency distributions ($p_{99} \gg p_{50}$). Following Dean & Barroso (*The Tail at Scale*), for **idempotent, read-only** LLM or retrieval calls, send the primary request at $t = 0$; if no first byte/token arrives by delay $\Delta = p_{95}(\text{TTFT})$, dispatch a **hedged secondary request** (e.g., to another region or deployment) and take whichever completes first, cancelling the slower stream:

$$P(\text{both slow} > t) = P(L_1 > t) \cdot P(L_2 > t - \Delta)$$

If $P(L > 3\text{ s}) = 0.05$ independently across deployments and $\Delta = 1.5\text{ s}$ (so $5\%$ of requests trigger a hedge), tail probability collapses from $5\%$ to $\approx 0.25\%$ while adding only **$+5\%$ extra request volume** (and almost zero extra output tokens if the loser is cancelled immediately on first byte).

### Region Co-Location & Connection Reuse

Each cross-region round trip (e.g., US-East $\leftrightarrow$ EU-West) adds $70\text{--}150\text{ ms}$ per hop, plus $2\text{--}3$ RTTs for a cold TLS handshake ($200\text{--}450\text{ ms}$). Co-locating the app, vector DB, object store, and model endpoint in the same cloud region with persistent **HTTP/2 connection pools** collapses network overhead to $< 10\text{ ms}$ total.

### Mid-Stream SSE Disconnect Recovery (`Last-Event-ID` & Redis Streams)

On mobile networks or flaky Wi-Fi, SSE connections routinely drop mid-generation (e.g., after token 140 of 400). Without a resume cursor, the client either loses the partial answer or re-submits the prompt from scratch—re-paying full prefill cost and jittering UX. Production streaming gateways decouple **generation** from **SSE delivery**:
1. A background worker consumes the upstream LLM stream and appends each frame (`seq_id`, payload) to a short-TTL **Redis Stream** (`XADD stream:{req_id} * ...`, `EXPIRE 300`).
2. Every SSE frame carries a monotonic `id: <cursor>` field (`id: 140`).
3. On network drop, the client (or standard browser `EventSource`) reconnects with `Last-Event-ID: 140`. The gateway replays strictly unseen frames (`XRANGE stream:{req_id} (140 +`) and seamlessly resumes tailing live tokens—with **zero duplicate LLM calls**.

## 3. Worked Numerical Example

Consider a RAG endpoint with the following measured p95 stage latencies (baseline serial execution):
- Auth ($40\text{ ms}$) + Load chat history ($110\text{ ms}$) $= 150\text{ ms}$
- LLM query rewrite ($550\text{ ms}$, executed unconditionally)
- Query embedding API cross-region ($180\text{ ms}$)
- Vector search ($70\text{ ms}$) + BM25 search ($60\text{ ms}$) $= 130\text{ ms}$
- Serial fetch of $10$ chunks from object store ($10 \times 45\text{ ms} = 450\text{ ms}$)
- Cross-encoder rerank ($220\text{ ms}$)
- Model TTFT ($1{,}100\text{ ms}$ uncached $6\text{K}$ prefix) + Decode $320$ tokens at $80\text{ tok/s}$ ($\text{TPOT} = 12.5\text{ ms/tok} \implies 4{,}000\text{ ms}$)

1. **Serial Baseline (Non-Streaming):**
   - Pre-LLM $= 150 + 550 + 180 + 130 + 450 + 220 = 1{,}680\text{ ms}$.
   - User waits for full completion: $\text{TTFT}_{\text{user}} = \text{E2E} = 1{,}680 + 1{,}100 + 4{,}000 = \mathbf{6{,}780\text{ ms}}$ ($6.8\text{ s}$ blank spinner).

2. **Optimized Parallel + Co-Located + Prefix-Cached + Streaming Pipeline:**
   - **Skip rewrite on single-turn queries** (or run speculatively in parallel with raw embed) $\implies$ removes $550\text{ ms}$ from single-turn critical path.
   - **Co-locate + keep-alive pool:** embedding drops $180 \to 45\text{ ms}$.
   - **Parallel pre-LLM:** `max(auth=40, history=110, embed=45 + vec=70, bm25=60)` $= \max(40, 110, 115, 60) = 115\text{ ms}$.
   - **Parallel doc fetch** (`asyncio.gather` over $10$ chunks) $= 55\text{ ms}$ (instead of $450\text{ ms}$).
   - **Rerank** (reduced top-$k$ from $20 \to 12$) $= 140\text{ ms}$.
   - **Provider prefix caching** cuts TTFT from $1{,}100 \to 420\text{ ms}$.
   - **SSE Streaming:**
     $$\text{TTFT}_{\text{user}} = 115 + 55 + 140 + 420 = \mathbf{730\text{ ms}} \quad (\mathbf{9.3\times\text{ faster perceived start}})$$
   - Plus instant SSE stage events (`status: retrieving` at $10\text{ ms}$, `sources` at $310\text{ ms}$) keep the user engaged well below the $1\text{ s}$ flow threshold.

## 4. Minimal Code Pattern

```python
from __future__ import annotations

import asyncio
import json
from typing import AsyncIterator, Optional


def sse_event(event: str, data: object, event_id: Optional[str] = None) -> str:
    prefix = f"id: {event_id}\n" if event_id is not None else ""
    return f"{prefix}event: {event}\ndata: {json.dumps(data)}\n\n"


def replay_from_cursor(buffered_frames: list[tuple[str, str]], last_event_id: Optional[str]) -> list[tuple[str, str]]:
    """Replay only frames strictly after `last_event_id` (simulating Redis XRANGE)."""
    if last_event_id is None:
        return list(buffered_frames)
    for idx, (cursor, _) in enumerate(buffered_frames):
        if cursor == last_event_id:
            return buffered_frames[idx + 1 :]
    return list(buffered_frames)


async def hedged_ttft_stream(primary_fn, backup_fn, hedge_delay_s: float = 1.2):
    """Race primary stream against a hedged backup; always `aclose()` losers and aborted streams."""
    async def open_and_peek(fn):
        agen = fn()
        try:
            first = await agen.__anext__()
            return agen, first
        except BaseException:
            await agen.aclose()
            raise

    async def close_task_gen(task: asyncio.Task) -> None:
        if not task.done():
            task.cancel()
            await asyncio.gather(task, return_exceptions=True)
        elif not task.cancelled() and task.exception() is None:
            losing_agen, _ = task.result()
            await losing_agen.aclose()

    t1 = asyncio.create_task(open_and_peek(primary_fn))
    t2: Optional[asyncio.Task] = None
    winner_agen = None
    try:
        done, _ = await asyncio.wait({t1}, timeout=hedge_delay_s)
        if t1 in done and not t1.cancelled() and t1.exception() is None:
            winner_agen, first = t1.result()
        else:
            # Primary missed p95 TTFT target (or failed early) -> fire hedged backup
            t2 = asyncio.create_task(open_and_peek(backup_fn))
            active = {t for t in (t1, t2) if not t.done()} or {t1, t2}
            done, pending = await asyncio.wait(active, return_when=asyncio.FIRST_COMPLETED)
            # Prefer a task that succeeded cleanly; if first-done errored, wait for the peer
            succeeded = [t for t in done if not t.cancelled() and t.exception() is None]
            if not succeeded and pending:
                done2, pending = await asyncio.wait(pending, return_when=asyncio.FIRST_COMPLETED)
                succeeded = [t for t in done2 if not t.cancelled() and t.exception() is None]
                done = done | done2
            if not succeeded:
                next(iter(done)).result()  # re-raise failure
            winner = succeeded[0]
            winner_agen, first = winner.result()
            for other in (done | pending) - {winner}:
                await close_task_gen(other)

        yield first
        async for chunk in winner_agen:
            yield chunk
    finally:
        if winner_agen is not None:
            await winner_agen.aclose()
        if winner_agen is None:
            await close_task_gen(t1)
            if t2 is not None:
                await close_task_gen(t2)


async def rag_sse_pipeline(query: str, user, deps) -> AsyncIterator[str]:
    yield sse_event("status", {"stage": "searching"}, event_id="1")  # < 50 ms instant ack

    # Parallelize independent pre-LLM steps + speculative raw retrieval
    history_task = asyncio.create_task(deps.load_history(user.id))
    guard_task = asyncio.create_task(deps.input_guard(query))
    embed_task = asyncio.create_task(deps.embed(query))
    bm25_task = asyncio.create_task(deps.bm25(query, tenant=user.tenant))

    history, allowed, q_vec, kw_hits = await asyncio.gather(
        history_task, guard_task, embed_task, bm25_task
    )
    if not allowed:
        yield sse_event("error", {"message": "Request blocked by safety policy."})
        return

    vec_hits = await deps.vector_search(q_vec, tenant=user.tenant)
    doc_ids = deps.fuse_rrf(vec_hits, kw_hits)[:12]
    docs = await asyncio.gather(*(deps.fetch_doc(did) for did in doc_ids))
    ranked = await deps.rerank(query, docs[:12])[:5]

    # Stream sources before LLM finishes so user can inspect immediately
    yield sse_event("sources", [{"id": d.id, "title": d.title, "url": d.url} for d in ranked])
    yield sse_event("status", {"stage": "drafting"})

    async for tok in hedged_ttft_stream(
        lambda: deps.stream_primary(query, history, ranked),
        lambda: deps.stream_backup(query, history, ranked),
    ):
        yield sse_event("token", {"text": tok})

    yield sse_event("done", {"can_undo": False, "citations": len(ranked)})
```

## 5. Failure Modes, Tradeoffs & Production Reality

| Failure Mode | What Breaks First | Root Cause | Mitigation |
|---|---|---|---|
| **Proxy buffers SSE stream** | Tokens appear all at once; TTFT $=$ E2E | Nginx / API gateway buffers response chunks | Set `X-Accel-Buffering: no`, `Cache-Control: no-cache`, flush per token/frame |
| **Zombie upstream streams** | Token bill continues after user hits Stop | Client disconnects without cancelling backend `asyncio` task | Tie `request.is_disconnected()` / `AbortController` directly to upstream cancel |
| **Hedging non-idempotent calls** | Double-charged refunds or duplicate emails | Hedged request fires a second mutating tool call | Hedge **strictly read-only / idempotent** inference calls; never hedge write tools |
| **Speculative guardrail race** | Unsafe answer partially streamed to screen | Parallel guardrail finishes *after* first tokens yield | Wait for fast input guard before starting stream, or send `retract` SSE event on output violation |
| **Fake confidence theater** | Users ignore warnings or over-trust hallucinations | Displaying arbitrary percentages ("94% confident") | Use inline `[1]` citations, stale-doc badges, qualitative cues ("1 source found"), and abstention |
| **Markdown XSS / data exfil** | Model renders malicious link or tracking pixel | Unsanitized LLM markdown rendered directly as HTML | Sanitize HTML, restrict URL schemes, block auto-loading model-supplied image URLs |

### AI-Native UX Action Matrix

| Action Risk Tier | Examples | Required UX Pattern |
|---|---|---|
| **Read-only** | Search KB, read ticket, summarize thread | Execute automatically; display sources read |
| **Reversible write** | Create draft email, apply tag, edit local doc | Execute optimistically; surface prominent **Undo** |
| **Irreversible / external** | Send email, issue refund, delete prod data | **Preview payload/diff + explicit Confirm** before execution |
| **Bulk mutation** | Update 300 CRM records | **Dry-run count + sample preview + Confirm** |

## 6. Interview Angles

**Q1 (Easy): How does streaming change TTFT vs. E2E latency, and what UX thresholds govern perceived speed?**
- **Answer:** Streaming does **not** reduce total E2E latency (in fact it adds tiny framing overhead), but it decouples **perceived wait time** from generation length: the user reacts to **TTFT** instead of E2E. Per UX latency thresholds: `< 100 ms` feels instant (echo input + show thinking state), `< 1 s` keeps conversational flow (target TTFT), `1–10 s` holds attention only with stage progress (`searching -> reading 6 sources -> drafting`), and `> 10 s` requires background async jobs with resumable status and notifications.
- **Cross-questions to expect:** *How do you validate structured JSON when streaming?* (Stream partial fields for UI cards via a streaming JSON parser, or run schema validation on completion with a fallback/repair state rather than blocking all visual feedback.)
- **Trap:** Claiming "streaming cuts LLM latency in half"—it only cuts **TTFT** (perceived latency); E2E stays $\text{TTFT} + N_{\text{out}} \cdot \text{TPOT}$.

**Q2 (Medium): Your RAG p95 latency is 5.2 s, even though model decode takes only 1.8 s. Walk through how you profile and cut p95 below 2.0 s.**
- **Answer:** First instrument every stage as an OTel span to build a p50/p95 waterfall—never optimize blind. Common culprits in the $3.4\text{ s}$ gap: (1) an unconditional LLM query rewrite on every turn ($600\text{ ms}$) $\to$ skip on standalone queries or run speculatively in parallel with raw retrieval; (2) sequential `for doc_id in ids: fetch(doc_id)` ($400\text{ ms}$) $\to$ `asyncio.gather`; (3) cross-region vector DB/embedding calls ($300\text{ ms}$) $\to$ co-locate in one region with HTTP/2 pooling; (4) uncached $8\text{K}$ prefix prefill ($1.2\text{ s}$) $\to$ enforce Static $\to$ Volatile prompt ordering for provider prefix caching.
- **Cross-questions to expect:** *What if you run input moderation in parallel with retrieval to save time?* (Great optimization—start both via `asyncio.gather`, and cancel retrieval / block generation immediately if moderation flags the input.)
- **Trap:** Optimizing the LLM's `TPOT` when the critical path is actually blocked on serial pre-LLM network hops and uncached prefill.

**Q3 (Hard): Explain hedged requests for LLM tail latency. How do you pick the hedge delay $\Delta$, prevent retry/hedge storms during an outage, and decide when hedging is unsafe?**
- **Answer:** Send a hedged request to a backup deployment if the primary hasn't delivered its first byte/token after $\Delta \approx p_{95}(\text{TTFT})$. That adds at most $\sim 5\%$ extra request traffic in steady state while squaring the tail-failure probability ($0.05^2 = 0.0025$) assuming uncorrelated endpoints. To prevent storms during a global outage, couple hedging with a **hedge budget** (e.g., max $10\%$ of traffic may hedge) and circuit breakers: if the backup is also degraded or rate-limited, stop hedging immediately. Finally, hedging is **unsafe** for non-idempotent tool calls, stateful writes, or requests routed to the *same* overloaded upstream quota (where the backup just worsens `429` queueing).
- **Cross-questions to expect:** *Why hedge on TTFT rather than E2E?* (By the time E2E finishes you've already paid for all output tokens; hedging on TTFT lets you cancel the slow stream before decode runs, avoiding double output billing.)
- **Trap:** Hedging against the *same* provider deployment that shares the same TPM/RPM rate-limit bucket—you double token reservations right when the bucket is congested.

## 7. Takeaways & Connections

- **Measure the waterfall first:** Track `TTFT`, `TPOT`, `E2E`, and per-stage `p50/p95/p99` spans before tuning anything.
- **Compress the critical path:** Parallelize independent I/O, run speculative raw retrieval alongside query rewrites, co-locate app + data + model in one region, and cut prefill TTFT with prefix caching.
- **Tame tails safely:** Use idempotent TTFT-hedged requests across independent deployments with a strict hedge budget.
- **Design AI-native UX:** Stream SSE stage updates + sources + tokens, wire `Stop` to upstream cancellation, show real citations/abstention, and gate actions by reversibility (`Undo` vs. `Preview + Confirm`).

**Next & Related:**
- [AI Application Architecture & Gateway Pattern](01-ai-application-architecture-and-gateway.md)
- [Caching Strategies for LLMs](02-caching-strategies-for-llms.md)
- [Observability, Tracing & Incident Response](06-observability-tracing-and-incident-response.md)
- [Speculative Decoding, Disaggregated P/D & Multi-LoRA](../12-inference-serving-and-ai-infra/03-speculative-decoding-and-advanced-serving.md)
- [Lab 07: Async Rate Limiting, SSE Parsing & KV/Roofline Simulator](../labs/07_async_rate_limit_and_kv_sim.py)
