---
module: "System Design / HLD Problems"
topic: "LLM Chat System (ChatGPT)"
subtopic: "Off-GPU SSE token buffering, prefix-cache-safe context compaction, continuous batching, PagedAttention, and KV-cache affinity routing"
prerequisites: ["../../02-building-blocks/01-networking/06-websockets-sse.md", "../../02-building-blocks/02-performance/02-rate-limiting.md"]
difficulty: "hard"
tags: ["hld", "llm", "chatgpt", "sse", "vllm", "paged-attention", "kv-cache", "context-window"]
status: "unread"
---

# Design an LLM Chat System (ChatGPT)

```mermaid
flowchart LR
    U["User Browser (EventSource SSE)"] <-->|"HTTP/2 SSE stream"| GW["API Gateway (Auth + Token Quota)"]
    GW --> CS["Chat Service (History + Prompt Compaction)"]
    CS <-->|"load/save turns"| PG[("PostgreSQL (Conversations & Messages)")]
    CS -->|"RAG / uploads"| S3[("S3 + Vector DB (Attachments)")]
    CS --> RT["Inference Router (KV-Cache Affinity + Queue Fallback)"]
    RT -->|"continuous batching + PagedAttention"| GPU["GPU Cluster (vLLM / TensorRT-LLM)"]
    GPU -->|"drain fast"| BUF["CPU Token Ring Buffer (Off-GPU SSE Drainer)"]
    BUF -->|"paced stream"| GW
```

## 1. The Problem & Intuition

Asked at OpenAI, Anthropic, Google, and Microsoft. This builds directly on [WebSockets & SSE](../../02-building-blocks/01-networking/06-websockets-sse.md) (the transport) and [Rate Limiting](../../02-building-blocks/02-performance/02-rate-limiting.md) (the quota), changing the unit of work from a request to a token. Conversational AI platforms stream generated tokens live over HTTP while keeping multi-turn context inside fixed model context windows and driving expensive H100/A100 GPU clusters above 80% utilization.

**Clarifying scope and functional requirements:** token-by-token streaming responses, persistent multi-turn conversation threads, model selection per thread (`gpt-4o`, small/fast tiers), optional RAG retrieval over user-uploaded files (PDF/code), and per-user token accounting.

**Non-functional requirements:**

- Scale: 10M DAU, 100M messages/day (~1,157 req/s average), up to 1M concurrent streaming connections at global peak.
- Latency: time-to-first-token (TTFT) under 500 ms (~200 ms target); sustained decode > 20 tokens/s (10x better perceived latency than waiting 2+ seconds for full completion).
- GPU efficiency: > 80% utilization on expensive inference GPUs.
- Context: support up to 128K–200K token context windows.
- Availability: 99.9% uptime with automatic retry/failover on worker crashes.

**Why the naive design breaks.** Waiting for full generation before responding forces multi-second blank screens. Processing one request per GPU leaves compute utilization under 30% because autoregressive decoding is memory-bandwidth-bound per step. Pausing GPU token generation whenever a slow mobile SSE client stalls holds massive GPU HBM KV-cache tensors hostage, starving healthy traffic. Popping oldest messages from the front of a prompt shifts the token prefix on every turn and destroys KV-prefix cache reuse.

## 2. First-Principles Mechanics

### SSE streaming and off-GPU backpressure decoupling

LLM output during a turn is strictly unidirectional (server -> client), making **Server-Sent Events (SSE)** (`text/event-stream`) over HTTP/2 superior to WebSockets: it traverses corporate proxies natively, multiplexes over HTTP/2, and gets built-in browser reconnection via `EventSource`.

The main production constraint is **where backpressure lands**. GPUs generate ~100 tokens/s, faster than congested cellular connections drain sockets. If the SSE socket writer blocks the GPU inference loop directly, one stalled user pins 10–40 GB of scarce GPU HBM KV-cache memory for seconds or minutes. Instead, **decouple generation from network delivery**: drain generated tokens rapidly into a cheap **CPU-side ring buffer** (e.g., 1,000 tokens in gateway/router RAM), free the GPU slot immediately upon EOS, and bound how long a stalled client may hold an un-drained stream before closing with a cursor-based resume.

### Context window compaction and prefix-cache stability

When a 200-turn thread hits 150,000 tokens against a 128K limit, compaction strategies trade off cost, coherence, and **KV-prefix cache hits**:

| Strategy | Mechanism | Latency / Cost | Prefix-Cache Impact |
|---|---|---|---|
| Sliding window | Drop oldest `user+assistant` pair (`pop(1)`) | 0 extra calls | **Destructive:** shifting `messages[1]` invalidates the prefix cache every turn, forcing full re-prefill |
| Hierarchical summarization | Summarize old block into a frozen summary prefix | +1 LLM call (~500 ms) periodically | **Cache-friendly:** `[system] + [frozen summary]` stays byte-identical across many turns |
| Conversation RAG | Embed older turns in vector DB; inject top-K | Embedding + vector lookup | **Cache-busting:** retrieved snippets change every turn, preventing deep prefix reuse |

Choose compaction by prefix stability: summarize periodically into a *frozen* prefix so repeat follow-ups stay cache-warm, and reserve vector RAG for long-document attachments where relevance outweighs re-prefill cost.

### Continuous batching, PagedAttention, and cache-affinity routing

Two inference engine mechanisms keep GPU utilization > 80%:

- **Continuous (iteration-level) batching:** Static batching forces short 50-token answers to sit idle while a 2,000-token coding response finishes. Continuous batching schedules at the *token-iteration* boundary—completed sequences exit immediately and queued requests slot in on the next decode step.
- **PagedAttention (vLLM):** A single 128K-context KV cache consumes 10–40 GB, exceeding an 80 GB A100 across 64 concurrent requests if pre-allocated contiguously. PagedAttention slices KV tensors into virtual-memory pages allocated on demand and **shared copy-on-write across requests** for common system prompts (saving ~20% compute on repeated 500-token system prompts).

For **routing**, consistent-hashing by `conversation_id` increases KV-cache warmth on multi-turn follow-ups, but hard pinning creates hotspots during long-context coding sessions. Treat cache affinity as a **soft preference** that spills over to the least-loaded worker whenever the target replica's queue depth crosses a threshold (e.g., > 5 waiting requests). Autoscale GPU pools on queue depth (scale out > 5 queued requests; scale down after 10 minutes < 1).

### Token-based rate limiting and tiered model routing

Request counts are broken proxies for cost: a 100K-token PDF summary costs 500x a `"Hi"` message. Gate requests with **token-bucket quotas** (pre-deducting `input_tokens + max_tokens`, reconciling unused output tokens on completion) and route simple classifications/chat to fast small models while reserving frontier models for complex reasoning.

## 3. Worked Numerical / Trace Example

KV-cache size per token is what turns a model into a capacity number. For a 70B-class model with grouped-query attention (80 layers, 8 KV heads, head dim 128, fp16), one token costs 2 (K and V) x 80 x 8 x 128 x 2 B = about 327 KB. A 128K-token conversation therefore holds about 42 GB of KV cache, and a typical 4K-token chat holds about 1.3 GB. On an 80 GB GPU that also stores the weights (int8 weights of a 70B model are about 70 GB, so in practice they are tensor-parallel sharded across several GPUs), the leftover for KV is a few tens of GB per GPU, which is a few dozen concurrent 4K chats or about one 128K conversation. That is why "10 concurrent per GPU" below is a deliberately conservative planning figure, and why admission control counts tokens, not requests. Model internals behind these numbers are in [Inference Physics](../../../ai-engineering/12-inference-serving-and-ai-infra/01-inference-physics-prefill-decode-and-roofline.md) and [Serving Economics](../../../ai-engineering/12-inference-serving-and-ai-infra/07-serving-economics-and-capacity-planning.md).

```text
Request rate:       100M messages/day / 86,400 s   = ~1,157 requests/s average
Inference load:     200 output tokens / 100 tok/s  = 2 s GPU slot -> 2,314 concurrent slots
Batched GPUs:       ~10 concurrent/A100 (effective)= 2,314 / 10 = ~231 A100 GPUs
Compute cost:       231 x USD 3/hr                 = USD 693/hr (~USD 6M/year)
Prompt prefix tax:  500-token system prompt x 1,157/s = 578,500 tokens/s
                    At USD 0.003/1K tokens = USD 1.74/s (~USD 150K/day) without KV prefix reuse
History storage:    1M convos/day x 4,000 tokens x 4 B = ~16 GB/day (~480 GB for 30 days in Postgres)
Redis hot cache:    1,157 active convos x 2,000 tokens x 4 B = ~9 MB (negligible)
SSE bandwidth:      1,157 streams x ~50 tok/s x ~100 B = ~5.8 MB/s (or ~115 KB/s per-token frame avg)
```

**Turn execution trace:**

1. User posts `"Explain quantum entanglement"` in `conv123`. API Gateway verifies auth and reserves `input_tokens + max_tokens` from the user's daily token quota.
2. Chat Service loads the last turns from Redis/PostgreSQL, appends the user message, and ensures `[system_prompt] + [frozen_summary] + [recent_turns]` fits inside the 128K budget.
3. Inference Router hashes `conv123` -> prefers GPU Node 14 (which still caches `conv123`'s prefix KV pages). Node 14's queue depth is `2` (< `5` spillover cap), so it accepts the request.
4. vLLM slots `conv123` into its running continuous batch, reuses shared system-prompt KV pages, emits token 1 in ~200 ms, and streams 200 tokens into Node 14's CPU-side SSE buffer.
5. Gateway forwards SSE `data:` frames to the browser, saves the completed assistant turn to PostgreSQL, and reconciles exact `total_tokens` on the user's quota.

## 4. Minimal Code / Schema / Execution Pattern

```http
POST /api/v1/chat/completions
Body: { "conversation_id": "conv123", "message": "Explain entanglement simply.", "model": "gpt-4o", "stream": true }
Response 200 (text/event-stream):
  data: {"delta": "Quantum", "token_id": 1}
  data: {"delta": " entanglement", "token_id": 2}
  data: {"delta": "", "finish_reason": "stop", "total_tokens": 142}

POST /api/v1/conversations
Body: { "model": "gpt-4o", "system_prompt": "You are a helpful coding assistant." }
Response 201: { "conversation_id": "conv123" }

GET /api/v1/conversations/{conv_id}/messages?limit=50
```

```python
import hashlib
from typing import Callable


def build_cache_stable_prompt(
    system_msg: dict[str, str],
    frozen_summary: str,
    turns: list[dict[str, str]],
    new_message: str,
    count_tokens: Callable[[str], int],
    max_tokens: int = 120_000,
) -> list[dict[str, str]]:
    """Keeps [system + frozen_summary] intact at index 0..1 so KV-prefix cache stays warm."""
    prefix = [system_msg]
    if frozen_summary:
        prefix.append({"role": "system", "content": f"Summary so far: {frozen_summary}"})

    working = list(turns) + [{"role": "user", "content": new_message}]
    prefix_tokens = sum(count_tokens(m["content"]) for m in prefix)
    tail_tokens = sum(count_tokens(m["content"]) for m in working)

    # Drop only oldest un-summarized pairs after the frozen prefix
    while prefix_tokens + tail_tokens > max_tokens and len(working) > 2:
        dropped_u = working.pop(0)
        dropped_a = working.pop(0) if len(working) > 1 else {"content": ""}
        tail_tokens -= count_tokens(dropped_u["content"]) + count_tokens(dropped_a["content"])
    return prefix + working


class CacheAffinityRouter:
    """Routes to conversation's warm GPU replica unless queue depth exceeds threshold."""

    def __init__(self, workers: list[str], max_queue_depth: int = 5) -> None:
        self.workers = sorted(workers)
        self.max_queue_depth = max_queue_depth

    def select_worker(self, conversation_id: str, queue_depths: dict[str, int]) -> str:
        digest = int(hashlib.sha256(conversation_id.encode("utf-8")).hexdigest(), 16)
        preferred = self.workers[digest % len(self.workers)]
        if queue_depths.get(preferred, 0) <= self.max_queue_depth:
            return preferred
        return min(self.workers, key=lambda w: queue_depths.get(w, 0))
```

## 5. Failure Modes, Tradeoffs & Production Reality

| Failure Mode | Symptom | Root Cause | Fix |
|---|---|---|---|
| GPU KV cache pinned by slow clients | GPU memory fills & TTFT spikes for healthy users | SSE backpressure blocks the GPU decode loop directly | Drain tokens to an off-GPU CPU ring buffer + cap stalled-stream TTL |
| Prefix-cache thrashing | High prefill latency & 2x–5x inference compute cost | Sliding window pops `messages[1]` every turn, shifting prefix | Anchor a frozen summary prefix; compact in periodic batches |
| GPU OOM under concurrency | Worker crashes mid-batch during 128K prompts | Contiguous worst-case KV allocation wastes HBM | Use PagedAttention block allocation + admission control on token load |
| Hot-worker saturation | One GPU replica builds a 30s queue while peers sit idle | Hard consistent hashing on `conversation_id` | Soft cache affinity that spills over above queue-depth threshold |
| Mid-stream GPU crash | User receives truncated half-sentence SSE stream | GPU node preempted or OOMs mid-generation | Persist partial tokens / auto-retry idempotently on healthy worker |
| Free-tier quota bypass | Burst concurrent requests exceed daily token cap | Checking quota only after completion instead of reserving | Pre-reserve `input + max_tokens` atomically in Redis, reconcile delta |
| RAG blowing TTFT SLA | First token arrives after 2+ seconds | Synchronous vector query + large top-K document re-prefill | Run hybrid retrieval in parallel, cap chunk tokens, cache doc KV prefixes |

Queueing explains the autoscaling threshold. Once a replica runs near full batch, wait time grows sharply as utilization approaches 100% ([Queueing and Tail Latency](../../03-scaling/05-queueing-and-tail-latency.md)), so scale on queue depth and KV-block occupancy with headroom, and shed or degrade (smaller model, shorter max output) under the rules in [Overload Control and Timeouts](../../03-scaling/06-overload-control-and-timeouts.md) before TTFT collapses. Long prompts also harm other users: one 100K-token prefill occupies a GPU for seconds while decodes stall, which is the reason for chunked prefill or prefill/decode disaggregation ([Distributed Serving and Routing](../../../ai-engineering/12-inference-serving-and-ai-infra/06-distributed-serving-routing-and-multi-tenancy.md)).

**What breaks first in practice:** HBM KV-cache exhaustion (when concurrent long-context requests spike) and silent prefix-cache misses caused by naive sliding-window truncation or unpinned system prompts—before SSE network bandwidth ever saturates.

## 6. Interview Angles

**[Easy] What is a context window, what is a token, and why stream via SSE instead of standard HTTP or WebSockets?**
A token is a subword unit (~4 characters in English) that defines both model memory and billing; the context window is the maximum input + output tokens the attention mechanism can attend to in one turn. Streaming via SSE delivers the first token in ~200 ms instead of making users stare at a blank screen for 2+ seconds, and beats WebSockets here because response streaming is unidirectional over standard HTTP/2 with automatic `EventSource` reconnection.
**Cross-questions to expect:** How do you support cancelling a response mid-stream? Why use token-based limits instead of requests/day?
**Trap:** Using WebSockets blindly when unidirectional HTTP/2 SSE avoids connection upgrade state and proxy headaches.

**[Medium] How do you handle context overflow, why does continuous batching boost GPU utilization, and how do you rate-limit?**
Use periodic hierarchical summarization into a stable prefix (or sliding window when latency beats long-term memory) so prompt length stays inside 128K without invalidating prefix caches on every turn. Continuous batching lets finished requests exit the GPU batch immediately on any token step while new requests join, boosting utilization from < 30% to > 85%. Rate-limit via atomic Redis token buckets reserving estimated tokens up front and refunding unused output tokens at `[DONE]`.
**Cross-questions to expect:** Why does naive sliding-window popping hurt prefix caching? What happens when a mobile client reads SSE slowly?
**Trap:** Pausing the GPU decode step on slow SSE sockets, tying up scarce GPU HBM KV cache.

**[Hard] Explain PagedAttention + KV-cache routing, design RAG over uploaded PDFs, and recover from mid-stream GPU failure.**
PagedAttention manages KV-cache tensors as non-contiguous virtual-memory blocks, preventing HBM fragmentation and letting concurrent users share one physical copy of common system-prompt prefixes. Route via soft consistent hashing on `conversation_id` so follow-up turns reuse warm KV pages, falling back to least-loaded workers when queue depth spikes. For uploaded PDFs, extract text asynchronously into S3 + a chunked vector index, retrieve top-K chunks within a strict ~150 ms budget, and inject them cleanly *after* the stable system prefix. If a GPU worker dies mid-stream, the router detects the dropped stream, checks whether partial tokens were emitted (either resuming with `prefix + partial_tokens` on a backup worker or emitting a retryable SSE error event), and updates quota only for delivered tokens.
**Cross-questions to expect:** How does prefill-decode disaggregation help when mixing 100K-token PDF queries with short chat turns? What triggers GPU autoscaling?
**Trap:** Hard-pinning conversations to GPUs without a queue-depth spillover, creating hot-GPU stalls during heavy coding sessions.

## 7. Takeaways & Connections

- Stream over HTTP/2 SSE, and always drain GPU output into an **off-GPU CPU buffer** so slow clients never hold GPU KV-cache memory hostage.
- Design context compaction around **prefix-cache stability**: keep `[system] + [frozen summary]` intact instead of shifting early turns every message.
- Combine **continuous batching** and **PagedAttention** to drive GPU utilization above 80% while sharing system-prompt KV pages.
- Route with **soft KV-cache affinity** (`conversation_id` hash) guarded by queue-depth spillover.

Related: [WebSockets & SSE](../../02-building-blocks/01-networking/06-websockets-sse.md), [Rate Limiting](../../02-building-blocks/02-performance/02-rate-limiting.md), [Caching Layer](../../02-building-blocks/02-performance/01-caching-layer.md), [Message Brokers](../../02-building-blocks/04-coordination/01-message-brokers.md), [Circuit Breaker](../../02-building-blocks/02-performance/03-circuit-breaker.md), [RAG System](rag-system.md), [Chat System](chat-system.md), [Queueing and Tail Latency](../../03-scaling/05-queueing-and-tail-latency.md), [Overload Control and Timeouts](../../03-scaling/06-overload-control-and-timeouts.md), [ML System Design Framework](../04-ml-systems/01-ml-system-design-framework.md), [Serving Engines: PagedAttention and Batching](../../../ai-engineering/12-inference-serving-and-ai-infra/02-serving-engines-paged-attention-and-batching.md), [Caching Strategies for LLMs](../../../ai-engineering/13-ai-architecture-and-llmops/02-caching-strategies-for-llms.md), [Case Study: Multi-Tenant LLM Inference Platform](../../../ai-engineering/17-ai-system-design-cases/06-case-multi-tenant-llm-inference-platform.md). Frameworks: [HLD Template](../../07-interview-templates/01-frameworks/01-hld-template.md), [Capacity Estimation](../../07-interview-templates/02-cheat-sheets/02-capacity-estimation.md), [Trade-offs Cheat Sheet](../../07-interview-templates/02-cheat-sheets/01-trade-offs-cheat-sheet.md).
