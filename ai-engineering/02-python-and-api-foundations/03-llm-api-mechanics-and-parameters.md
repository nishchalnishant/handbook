---
module: "02 — Python and API Foundations"
topic: "LLM API Mechanics & Sampling"
subtopic: "Chat vs Responses APIs, Sampling Math, Logprobs, SSE & History"
prerequisites: ["01-python-patterns-for-ai.md"]
difficulty: intermediate
tags: ["llm-api", "responses-api", "temperature", "top-p", "logprobs", "sse", "ttft", "tpot"]
status: unread
---
# LLM API Mechanics & Sampling Parameters

```mermaid
flowchart LR
    HIST["App State (System + History + Query)"] --> API["POST /chat/completions or /responses"]
    API --> PRE["Prefill (TTFT)"]
    PRE --> DEC["Decode Loop (Per Token)"]
    subgraph SAMP["Sampling Pipeline at Step t"]
        direction LR
        Z["Logits z_i"] --> PEN["Penalties"] --> TEMP["Scale / T"] --> SM["Softmax"] --> TK["Top-k"] --> TP["Top-p"] --> DRAW["Sample + SSE Delta"]
    end
    DEC --> SAMP
    DRAW -->|"finish_reason + usage"| STORE["App Persists Turn"]
```

## 1. The Problem & Intuition

Calling an LLM API looks like a single HTTP POST, yet subtle misunderstandings of API surfaces, sampling parameters, and streaming mechanics cause major production bugs: truncated JSON (`finish_reason="length"`), unlogged reasoning costs, broken multi-turn tool histories, and misconfigured `temperature` + `top_p` interactions.

### API Surfaces: Chat Completions vs. Responses vs. Anthropic Messages

LLM inference APIs are **stateless by default**: the server retains nothing between calls, so your application owns conversation persistence and must resend the required context on every turn.

| Feature | OpenAI Chat Completions | OpenAI Responses API | Anthropic Messages API |
|---|---|---|---|
| **System instructions** | `{"role": "system" \| "developer", ...}` in `messages` | Top-level `instructions="..."` | Top-level `system="..."` |
| **Output payload** | `choices[0].message.content` | `output_text` / typed `output[]` items (reasoning, calls, text) | `content[]` blocks (`thinking`, `text`, `tool_use`) |
| **Output token cap** | `max_completion_tokens` | `max_output_tokens` | `max_tokens` (**required**) |
| **Statefulness** | Stateless | Optional `previous_response_id` (server-side state) | Stateless |
| **Built-in tools / reasoning** | Basic tool calls | Native multi-item reasoning + built-in tools | Extended thinking blocks + MCP/tool blocks |

**Tradeoff on `previous_response_id`:** Server-side state simplifies prototype code, but sacrifices vendor portability and fine-grained context trimming/compaction control. Most production multi-provider architectures store history in Postgres/Redis and send explicit message arrays.

## 2. First-Principles Mechanics & Math

### The Sampling Pipeline

At decode step $t$, the model outputs raw logits $z \in \mathbb{R}^{|V|}$ over vocabulary $V$.

1. **Frequency & Presence Penalties** (applied to logits before temperature):
   $$z_i' = z_i - \alpha_{\text{freq}} \cdot c_i - \alpha_{\text{pres}} \cdot \mathbb{I}[c_i > 0]$$
   where $c_i$ is the count of token $i$ generated so far in the completion. Practical range: $0.3\text{–}0.8$; $>1.5$ degrades fluency.

2. **Temperature Scaling & Softmax:**
   $$p_i(T) = \frac{\exp(z_i' / T)}{\sum_{j \in V} \exp(z_j' / T)}$$
   - As $T \to 0^+$, $p_i(T)$ concentrates all mass on $\arg\max_i z_i'$ (**greedy decoding**).
   - $T = 1.0$ samples from the unscaled model distribution; $T > 1.0$ flattens the distribution (more diversity, more nonsense).
   - **Why $T = 0$ is still non-deterministic:** GPU floating-point reduction order is non-associative across varying continuous-batch sizes, and sparse MoE top-$k$ routing can flip near-tie experts across batches. `seed` + `system_fingerprint` is best-effort only.

3. **Top-$k$ Filtering:** Keep only the $k$ highest-probability tokens; zero out the rest and renormalize. Fixed $k$ does not adapt to distribution entropy. (Exposed by Anthropic, Gemini, vLLM; not OpenAI).

4. **Top-$p$ (Nucleus Sampling):** Keep the smallest subset $V^{(p)} \subseteq V$ (sorted descending by $p_i$) whose cumulative mass reaches $p$:
   $$\sum_{i \in V^{(p)}} p_i \ge p, \qquad \tilde{p}_i = \frac{p_i}{\sum_{j \in V^{(p)}} p_j}$$
   Top-$p$ **adapts dynamically**: when the model is 95% confident in one token, $|V^{(0.9)}| = 1$; when uncertain across 20 synonyms, $|V^{(0.9)}|$ expands automatically. **Tune either `temperature` OR `top_p`, not both.**

### Logprobs & Classification Confidence

Requesting `logprobs=True, top_logprobs=5` returns $\ell_i = \log p_i \le 0$ for each emitted token and its top alternatives. Probability is $p_i = e^{\ell_i}$. For single-token classification (e.g., `"billing"` vs `"technical"`), the **probability margin** $\Delta p = p_1 - p_2$ (or token entropy $H = -\sum_j p_j \log p_j$) is a calibrated signal for human-review routing.

### Streaming SSE & Latency Metrics

Streaming delivers tokens over HTTP **Server-Sent Events (`text/event-stream`)** as `data: {"choices":[{"delta":{"content":"..."}}]}\n\n` frames ending with `data: [DONE]\n\n`:
- **TTFT (Time to First Token):** Network + queue + **prefill** (+ hidden reasoning tokens). Dominates perceived latency.
- **TPOT (Time Per Output Token):** Decode step time ($\approx 1 / \text{TPS}$).
- **Total Latency:** $T_{\text{total}} = \text{TTFT} + N_{\text{out}} \cdot \text{TPOT}$.

Usage totals (`prompt_tokens`, `completion_tokens`) only arrive in a final chunk if you pass `stream_options={"include_usage": True}`.

## 3. Worked Numerical Example

Suppose at step $t$, the top 5 logits over a vocabulary are $z = [4.0,\; 3.2,\; 2.5,\; 1.8,\; 0.5]$ (ignore tail mass for illustration).

1. **Compute probabilities at $T = 1.0$ vs. $T = 0.5$:**
   - At $T = 1.0$: $\exp(z) = [54.60,\; 24.53,\; 12.18,\; 6.05,\; 1.65]$, sum $= 99.01$:
     $$p(1.0) = [0.551,\; 0.248,\; 0.123,\; 0.061,\; 0.017]$$
   - At $T = 0.5$: $z/0.5 = [8.0,\; 6.4,\; 5.0,\; 3.6,\; 1.0]$, $\exp(z/0.5) = [2981.0,\; 601.8,\; 148.4,\; 36.6,\; 2.7]$, sum $= 3770.5$:
     $$p(0.5) = [0.791,\; 0.160,\; 0.039,\; 0.010,\; 0.001]$$
   Halving temperature boosts the top token from **55.1% to 79.1%** while suppressing the 5th token by $17\times$.

2. **Apply Nucleus Sampling ($p = 0.90$) at $T = 1.0$:**
   - Cumulative probabilities: $0.551 \to 0.799 \to \mathbf{0.922} \ge 0.90$.
   - The nucleus keeps the top **3 tokens**, dropping tokens 4 and 5, and renormalizes by $0.922$:
     $$\tilde{p} = \left[\frac{0.551}{0.922}, \frac{0.248}{0.922}, \frac{0.123}{0.922}\right] = [0.598,\; 0.269,\; 0.133]$$

3. **Streaming Latency Check:** If $\text{TTFT} = 450\text{ ms}$, $\text{TPOT} = 18\text{ ms/tok}$ ($\approx 55.6\text{ tok/s}$), and $N_{\text{out}} = 300$ tokens:
   $$T_{\text{total}} = 0.450 + 300(0.018) = 5.85\text{ s}$$
   Streaming drops user-perceived wait from **5.85s to 0.45s** ($13\times$ faster perceived start).

## 4. Minimal Code Pattern

```python
from __future__ import annotations
import math
import time
from typing import Optional
from openai import OpenAI


def stream_and_measure(client: OpenAI, messages: list[dict], model: str = "gpt-4o-mini") -> dict:
    """Streams SSE deltas while tracking TTFT, TPOT, finish_reason, and exact usage."""
    t0 = time.perf_counter()
    ttft: Optional[float] = None
    chunks: list[str] = []
    usage = None
    finish_reason = None

    stream = client.chat.completions.create(
        model=model,
        messages=messages,
        temperature=0.2,
        max_completion_tokens=600,
        stream=True,
        stream_options={"include_usage": True},
    )
    for event in stream:
        if event.usage:
            usage = event.usage
        if not event.choices:
            continue
        choice = event.choices[0]
        if choice.delta.content:
            if ttft is None:
                ttft = time.perf_counter() - t0
            chunks.append(choice.delta.content)
        if choice.finish_reason:
            finish_reason = choice.finish_reason

    total_s = time.perf_counter() - t0
    out_toks = usage.completion_tokens if usage else 0
    tpot_ms = ((total_s - (ttft or total_s)) / max(1, out_toks - 1)) * 1000
    return {
        "text": "".join(chunks),
        "finish_reason": finish_reason,
        "ttft_ms": round((ttft or total_s) * 1000, 1),
        "tpot_ms": round(tpot_ms, 2),
        "usage": usage,
    }


def classify_with_margin(client: OpenAI, text: str) -> tuple[str, float, bool]:
    """Uses logprobs margin to flag uncertain classifications for human review."""
    resp = client.chat.completions.create(
        model="gpt-4o-mini",
        messages=[
            {"role": "system", "content": "Reply with one word: billing or technical."},
            {"role": "user", "content": text},
        ],
        temperature=0.0,
        max_completion_tokens=2,
        logprobs=True,
        top_logprobs=2,
    )
    top = resp.choices[0].logprobs.content[0].top_logprobs
    p1 = math.exp(top[0].logprob)
    p2 = math.exp(top[1].logprob) if len(top) > 1 else 0.0
    needs_review = (p1 - p2) < 0.25  # Low margin -> uncertain
    return top[0].token.strip(), round(p1, 3), needs_review
```

## 5. Failure Modes, Tradeoffs & Production Reality

| Failure / Gotcha | Cause | Defense |
|---|---|---|
| **Silent JSON truncation** | Hit `max_completion_tokens` (or reasoning ate budget) | Always check `finish_reason == "length"` before parsing |
| **Missing usage on streams** | Default SSE omits token counts | Pass `stream_options={"include_usage": True}`; estimate fallback via `tiktoken` if client cancels early |
| **Orphaned `tool` message error (400)** | Sliding-window history trimmed an `assistant` `tool_calls` message while keeping its `tool` result (or vice versa) | Always trim history in atomic exchange units (keep tool call + tool result pairs together) |
| **Nginx / ALB buffering SSE** | Reverse proxy buffers 4KB before flushing, destroying TTFT | Set response header `X-Accel-Buffering: no` and `Cache-Control: no-cache` |
| **Client disconnect still billing** | User closes tab, FastAPI generator doesn't close upstream stream | Catch `asyncio.CancelledError` and explicitly `await stream.close()` |
| **Mid-stream failure** | HTTP `200 OK` headers already sent before chunk 15 fails | Emit an SSE `event: error` payload and render partial text + retry button in UI |

## 6. Interview Angles

### Q1 (Easy): Explain the difference between `temperature` and `top_p`, and why providers recommend tuning only one.
**Answer:** `temperature` rescales all logits ($z_i / T$) before softmax, uniformly sharpening ($T < 1$) or flattening ($T > 1$) the entire vocabulary distribution. `top_p` (nucleus sampling) truncates the sorted probability distribution at cumulative mass $p$ and renormalizes, dynamically adapting the candidate set size to model confidence. Tuning both simultaneously compounds two non-linear truncation/scaling effects (e.g., low $T$ already makes top-1 > 0.9, rendering `top_p=0.9` a no-op, or high $T$ + low `top_p` creates erratic cutoffs). Keep one at its default (`top_p=1.0`) and tune `temperature` (0–0.2 for extraction/code, 0.7–1.0 for creative generation).

**Cross-questions to expect:**
- *How does `top_k` differ from `top_p`?* -> `top_k` keeps a fixed count $k$ of tokens regardless of uncertainty, which cuts off valid options on flat distributions and keeps junk tokens on peaked ones; `top_p` adapts to entropy.
- *Why isn't `temperature=0` 100% deterministic on hosted APIs?* -> Floating-point non-associativity across dynamic continuous-batch sizes and MoE routing ties.

**Trap:** Saying "`temperature=0` guarantees identical outputs across runs for unit tests"—never assert exact string equality on LLM outputs without tolerance/semantic checks.

### Q2 (Medium): How can you get calibrated confidence scores out of an LLM classifier without asking it "rate your confidence 1–10"?
**Answer:** Verbalized confidence ("I am 95% sure") is notoriously overconfident and poorly calibrated. Instead, constrain the output to single-token class labels and request `logprobs=True, top_logprobs=5`. Compute $p_k = \exp(\ell_k)$ for the top two classes and inspect both $p_1$ and the margin $p_1 - p_2$ (after normalizing over the valid label tokens if needed). Calibrate a routing threshold (e.g., via temperature scaling or ROC curve on a labeled dev set) to escalate low-margin cases to a stronger model or human reviewer.

**Cross-questions to expect:**
- *What if a label splits into multiple BPE tokens (e.g., `"billing_issue"`)?* -> Inspect the first distinguishing token, map classes to single-token IDs (`A`, `B`, `C`), or sum logprobs across the full label sequence.
- *Can you get logprobs on reasoning models?* -> Usually not (or only on visible output tokens, which reflect post-thinking certainty rather than uncertainty during reasoning).

**Trap:** Relying on self-reported `"confidence": 0.9` in JSON—models tend to cluster around 0.85–0.95 regardless of actual accuracy.

### Q3 (Hard): You build a FastAPI SSE proxy for an AI chat app. Users complain that answers appear all at once after 8 seconds, and aborted generations still show full token charges on your OpenAI bill. Diagnose both bugs.
**Answer:**
1. **8-second burst instead of streaming:** Either an intermediate reverse proxy/ingress (Nginx, Cloudflare, ALB) is response-buffering (`proxy_buffering on`)—fix by emitting `X-Accel-Buffering: no` and periodic SSE comments (`: keepalive\n\n`)—or the backend accidentally used `await` on a non-streaming/buffered generator or waited for JSON validation before yielding.
2. **Billing on aborted requests:** Closing the browser tab cancels the FastAPI `StreamingResponse` generator (`asyncio.CancelledError`), **but** if the backend iterates the OpenAI `async for chunk in stream:` without closing the underlying `httpx` stream on cancellation (or buffers chunks in a background task), the provider keeps generating until `max_completion_tokens`. Fix: wrap the generator in `try ... except asyncio.CancelledError: await stream.close(); raise` (and `finally: await stream.close()`).

**Cross-questions to expect:**
- *If the client cancels halfway through, how do you record token usage if `usage` only arrives at the final chunk?* -> Count streamed output characters/tokens locally with `tiktoken` (and estimate prefill tokens from the prompt) on cancellation so cost telemetry doesn't go dark.
- *How do you handle a multi-turn conversation where the user hits "Stop" mid-generation?* -> Persist the partial assistant text with a `[stopped]` marker or let the user regenerate; never leave an open `tool_calls` message without a matching `tool` response in saved history.

**Trap:** Thinking HTTP `200` SSE streaming automatically aborts upstream provider GPU work when a browser disconnects—without explicitly closing the upstream TCP stream/SDK response, the backend may drain or hang.

## 7. Takeaways & Connections

- **APIs are stateless:** Your app owns history storage, atomic tool-pair trimming, and context budgeting.
- **Know the sampling pipeline:** Penalties $\to$ Temperature $\to$ Softmax $\to$ Top-$k$ $\to$ Top-$p$; tune one randomness knob, check `finish_reason`, and use `logprobs` for real confidence signals.
- **Stream cleanly end-to-end:** Measure TTFT vs TPOT, disable proxy buffering, include usage options, and close upstream streams on cancellation.

**Next & Related Reading:**
- [Structured Outputs & Constrained Decoding](./04-structured-outputs-and-constrained-decoding.md)
- [Context Engineering](../03-prompt-and-context-engineering/03-context-engineering.md)
- [Inference Physics (Prefill, Decode & Roofline)](../12-inference-serving-and-ai-infra/01-inference-physics-prefill-decode-and-roofline.md)
- [Latency Engineering & AI UX](../13-ai-architecture-and-llmops/04-latency-engineering-and-ai-ux.md)
