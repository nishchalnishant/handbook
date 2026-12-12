---
module: "02 — Python and API Foundations"
topic: "Async Concurrency & Resilience"
subtopic: "asyncio, Semaphores, Rate Limiting, Backoff & Pooling"
prerequisites: ["01-python-patterns-for-ai.md"]
difficulty: intermediate
tags: ["asyncio", "semaphore", "rate-limiting", "token-bucket", "tenacity", "http2", "resilience"]
status: unread
---
# Async Concurrency & Resilience

```mermaid
flowchart LR
    BATCH["Batch of N Requests"] --> SEM["asyncio.Semaphore (Concurrency Cap M)"]
    SEM --> TB["Dual Token Bucket (RPM + TPM Budget)"]
    TB --> RET["tenacity Retry (Exp Backoff + Full Jitter + Retry-After)"]
    RET --> POOL["httpx.AsyncClient (HTTP/2 Connection Pool)"]
    POOL -->|"429 / 5xx / Timeout"| RET
    POOL -->|"200 OK"| OUT["Ordered Results / TaskGroup"]
```

## 1. The Problem & Intuition

AI applications are overwhelmingly **I/O-bound**: a single LLM or vector DB call spends 99% of its wall time waiting on network sockets and remote GPUs. Running 100 embedding or classification requests sequentially at 1.5s each takes **150 seconds**; overlapping them on one `asyncio` event loop can finish in **2–5 seconds**.

However, naive `asyncio.gather(*[call(x) for x in 10_000_items])` causes an immediate **thundering herd**:
1. You exhaust local ephemeral ports / TLS handshakes or hit `httpx` pool timeouts.
2. You blast past the provider's **RPM** (requests/minute) and **TPM** (tokens/minute) quotas, triggering cascading `429 Too Many Requests` errors.
3. Synchronous retries without jitter synchronize all workers into periodic retry spikes, extending outages.

Production async AI engineering combines **four coordinated controls**: (1) structured concurrency (`TaskGroup` / `gather`), (2) concurrency caps (`Semaphore`), (3) dual **RPM + TPM token-bucket** rate limiting, and (4) **exponential backoff with jitter** over a **pooled HTTP/2 client**.

## 2. First-Principles Mechanics & Math

### Concurrency vs. Throughput: Little's Law

An `asyncio.Semaphore(M)` caps **in-flight concurrency** $M$, not **rate** $\lambda$ (requests/sec). By Little's Law, expected throughput depends on mean request latency $W$:

$$\lambda = \frac{M}{W}$$

- If mean LLM latency is $W = 2.0\text{ s}$ and $M = 20$, throughput is $\lambda = 10\text{ req/s} = 600\text{ RPM}$.
- If an upstream slowdown pushes $W \to 10.0\text{ s}$, throughput automatically drops to $2\text{ req/s}$ (natural backpressure!).
- Conversely, if fast cached responses drop $W \to 0.2\text{ s}$, $M = 20$ suddenly fires **$100\text{ req/s} = 6{,}000\text{ RPM}$**, blowing past rate limits! That is why **concurrency caps alone cannot replace rate limiters**.

### Token-Bucket Rate Limiting (RPM & TPM)

A token bucket has capacity $C$ and steady refill rate $r$ (tokens/sec). Available tokens $B(t)$ evolve over elapsed time $\Delta t$:

$$B(t) = \min\Big(C,\; B(t_0) + r \cdot (t - t_0)\Big)$$

A request estimating $k_{\text{tok}}$ (input + `max_completion_tokens`) proceeds only after acquiring $1$ token from the **RPM bucket** and $k_{\text{tok}}$ tokens from the **TPM bucket**. Note that many providers enforce sliding-window or leaky-bucket TPM using `prompt_tokens + max_completion_tokens` up front, refunding unused output tokens afterward.

### Exponential Backoff with Full Jitter

Deterministic backoff ($t_k = \min(T_{\max}, T_0 \cdot 2^k)$) causes synchronized retry waves. **Full jitter** spreads retries uniformly across $[0, t_k]$:

$$\text{sleep}_k \sim \text{Uniform}\Big(0,\; \min(T_{\max},\; T_0 \cdot 2^k)\Big)$$

If the HTTP `429` response includes a `Retry-After` (or `x-ratelimit-reset-tokens`) header, wait at least $\max(\text{Retry-After}, \text{sleep}_k)$.

### HTTP/2 Connection Pooling

Opening a fresh TCP + TLS connection per request adds $\sim 50\text{–}150\text{ ms}$ overhead and risks socket exhaustion. Reusing a single `httpx.AsyncClient(http2=True)` multiplexes multiple concurrent streams over persistent TLS connections, cutting handshake overhead to zero on warm calls.

## 3. Worked Numerical Example

**Scenario:** Batch-scoring **1,000 documents** via an LLM API with quotas $\text{RPM} = 500$, $\text{TPM} = 200{,}000$. Each request uses $N_{\text{in}} = 1{,}200$ input tokens and $N_{\text{out}} = 300$ max output tokens ($1{,}500$ total tokens/req), with mean latency $W = 1.8\text{ s}$.

1. **Which quota binds first (RPM vs. TPM)?**
   - Max rate allowed by RPM: $500 / 60 = 8.33\text{ req/s}$.
   - Max rate allowed by TPM: $\frac{200{,}000 / 60}{1{,}500} = \frac{3{,}333.3}{1{,}500} = \mathbf{2.22\text{ req/s}}$ ($133\text{ RPM}$).
   - **TPM is the binding constraint** (nearly $4\times$ tighter than RPM).

2. **Compute safe concurrency $M$ via Little's Law:**
   $$M = \lambda \cdot W = 2.22\text{ req/s} \times 1.8\text{ s} \approx 4\text{ concurrent requests}$$
   If you naively set `Semaphore(20)` without a TPM limiter, you burst $20 \times 1{,}500 = 30{,}000$ tokens in the first 1.8s ($10\times$ the sustained rate), triggering immediate `429` storms.

3. **Total batch completion time:**
   $$T_{\text{total}} \approx \frac{1{,}000\text{ reqs}}{2.22\text{ req/s}} \approx 450\text{ s} \approx \mathbf{7.5\text{ minutes}}$$
   (Versus $1{,}000 \times 1.8\text{ s} = 30\text{ minutes}$ sequential—a $4\times$ speedup at maximum quota utilization with zero 429s.)

## 4. Minimal Code Pattern

```python
from __future__ import annotations
import asyncio
import time
import httpx
from openai import AsyncOpenAI, RateLimitError, APITimeoutError, InternalServerError
from tenacity import retry, retry_if_exception_type, stop_after_attempt, wait_random_exponential


class AsyncTokenBucket:
    """Thread/coroutine-safe token bucket for RPM or TPM pacing."""
    def __init__(self, rate_per_sec: float, capacity: float) -> None:
        self.rate = rate_per_sec
        self.capacity = capacity
        self.tokens = capacity
        self.updated = time.monotonic()
        self._lock = asyncio.Lock()

    async def acquire(self, amount: float = 1.0) -> None:
        while True:
            async with self._lock:
                now = time.monotonic()
                self.tokens = min(self.capacity, self.tokens + (now - self.updated) * self.rate)
                self.updated = now
                if self.tokens >= amount:
                    self.tokens -= amount
                    return
                wait_s = (amount - self.tokens) / self.rate
            await asyncio.sleep(wait_s)  # Sleep outside lock so other coroutines don't starve


class ResilientLLMRunner:
    def __init__(self, api_key: str, max_concurrency: int = 16, rpm: int = 500, tpm: int = 200_000):
        self.sem = asyncio.Semaphore(max_concurrency)
        self.rpm_bucket = AsyncTokenBucket(rpm / 60.0, capacity=max(10, rpm / 6))
        self.tpm_bucket = AsyncTokenBucket(tpm / 60.0, capacity=max(5_000, tpm / 6))
        self.http = httpx.AsyncClient(
            http2=True,
            timeout=httpx.Timeout(60.0, connect=5.0),
            limits=httpx.Limits(max_connections=100, max_keepalive_connections=50),
        )
        self.client = AsyncOpenAI(api_key=api_key, http_client=self.http, max_retries=0)

    @retry(
        # Catch both asyncio.TimeoutError (Python 3.9/3.10) and TimeoutError (3.11+) so timeouts actually retry!
        retry=retry_if_exception_type(
            (RateLimitError, APITimeoutError, InternalServerError, asyncio.TimeoutError, TimeoutError)
        ),
        wait=wait_random_exponential(multiplier=1, min=1, max=30),  # Exponential backoff + full jitter
        stop=stop_after_attempt(5),
        reraise=True,
    )
    async def call(self, messages: list[dict], est_tokens: int, model: str = "gpt-4o-mini") -> str:
        await self.rpm_bucket.acquire(1)
        await self.tpm_bucket.acquire(est_tokens)
        async with self.sem:
            # asyncio.wait_for works across Python 3.9+; on Python 3.11+ you can also use async with asyncio.timeout(30.0)
            resp = await asyncio.wait_for(
                self.client.chat.completions.create(
                    model=model, messages=messages, max_completion_tokens=400
                ),
                timeout=30.0,
            )
            return resp.choices[0].message.content or ""

    async def close(self) -> None:
        await self.http.aclose()
```

## 5. Failure Modes, Tradeoffs & Production Reality

| Choice / Pattern | Tradeoff / What Breaks First | Production Mitigation |
|---|---|---|
| **`asyncio.gather(..., return_exceptions=True)` vs `TaskGroup`** | `gather` keeps going on failure (good for batch); `TaskGroup` cancels all siblings immediately on any exception (good for fan-out within one user request) | Use `TaskGroup` for single-request sub-calls; `gather(return_exceptions=True)` for offline batch jobs |
| **SDK built-in retries + `tenacity`** | Stacking SDK `max_retries=2` inside `tenacity(5)` silently causes $3 \times 5 = 15$ attempts! | Set SDK `max_retries=0` when using `tenacity` (or vice versa) |
| **Blocking calls inside `async def`** | `time.sleep()`, `requests.get()`, or heavy CPU regex/PDF parsing freezes the entire event loop | Use `await asyncio.sleep()`, `httpx`, and `await asyncio.to_thread()` / `ProcessPoolExecutor` |
| **Global vs per-worker rate limits** | An in-memory token bucket per pod fails when Kubernetes scales to 10 replicas ($10\times$ quota) | Use a Redis Lua token bucket or centralized AI gateway for multi-pod TPM/RPM sharing |
| **Leaking `httpx.AsyncClient`** | Creating a new client per request exhausts sockets and loses TLS pooling; never closing leaks FDs | Share one singleton client per worker lifecycle and close cleanly on shutdown |

## 6. Interview Angles

### Q1 (Easy): Why doesn't `asyncio.Semaphore(10)` guarantee you stay under a provider's 500 RPM or 100K TPM limit?
**Answer:** A semaphore bounds **concurrent in-flight requests**, not **rate over time**. By Little's Law ($\lambda = M / W$), if the provider responds quickly ($W = 0.3\text{ s}$), 10 concurrent slots fire $10 / 0.3 = 33.3\text{ req/s} = 2{,}000\text{ RPM}$ ($4\times$ over limit). Furthermore, a semaphore is blind to token count per request—10 long-context requests of 30K tokens each consume 300K tokens instantly. You need a **Semaphore** (protecting sockets/pool) paired with **RPM and TPM token-bucket limiters**.

**Cross-questions to expect:**
- *What happens if you only use a token bucket without a semaphore?* -> If upstream latency spikes from 1s to 20s, tokens keep refilling and opening new requests while old ones hang, piling up hundreds of concurrent open sockets.
- *Where do you put `acquire()` vs `async with sem:`?* -> Acquire rate-limit tokens *before* (or inside) the semaphore carefully so slow retries don't hold concurrency slots while sleeping! Ideally sleep for backoff *outside* the semaphore.

**Trap:** Conflating concurrency limits (active slots) with rate limits (events per minute).

### Q2 (Medium): Explain why `TaskGroup` is preferred over `asyncio.gather` for fan-out inside a user-facing endpoint, and how cancellation interacts with `try/except`.
**Answer:** In a user request that fans out to `retrieve_docs()`, `fetch_user_profile()`, and `classify_intent()`, if `fetch_user_profile()` fails, continuing the other two wastes LLM tokens and latency. `asyncio.TaskGroup` (Python 3.11+) enforces structured concurrency: any sibling failure cancels all remaining tasks cleanly and raises an `ExceptionGroup`. Crucially, `asyncio.CancelledError` inherits from `BaseException` (since 3.8), so `except Exception:` won't accidentally swallow cancellation—but if you catch `BaseException` or do cleanup, always re-raise `CancelledError` and close upstream SSE streams so you stop paying for tokens on client disconnect.

**Cross-questions to expect:**
- *How do you handle partial failures in a 1,000-item eval script?* -> Switch to `asyncio.gather(..., return_exceptions=True)` (or per-task `try/except` inside `TaskGroup`), inspect exceptions per item, and checkpoint progress.
- *What happens if a synchronous PDF parser runs inside a coroutine?* -> It blocks the single-threaded event loop, starving heartbeats and timing out sibling coroutines; offload via `await asyncio.to_thread(...)`.

**Trap:** Using `TaskGroup` for batch jobs where 1 transient failure out of 1,000 aborts 999 healthy tasks.

### Q3 (Hard): You run 12 FastAPI pods behind a load balancer calling a shared OpenAI/Anthropic org key. Under burst traffic, 429s spike, retries pile up, and P99 latency hits 45s. Diagnose and fix the architecture.
**Answer:** Three compounding bugs: (1) **Per-pod limiters don't coordinate** ($12\times$ overshoot on shared org TPM/RPM); (2) **Retry amplification** (retry storms without jitter or with stacked SDK+app retries hold slots while failing); (3) **Head-of-line queueing** in `Semaphore` when sleeping *inside* the lock or failing to honor `Retry-After`.
**Fix:** (1) Move rate limiting to a **centralized AI Gateway or Redis-backed distributed token bucket** (with local fast-fail + adaptive AIMD throttling from `x-ratelimit-remaining-tokens` headers); (2) Disable SDK retries (`max_retries=0`) and use a single exponential-backoff + full-jitter layer *outside* the concurrency semaphore; (3) Add **circuit breaking + cross-provider/region fallback** (e.g., primary OpenAI $\to$ Azure OpenAI region B $\to$ Bedrock Claude) and **hedged requests** only for critical low-volume paths.

**Cross-questions to expect:**
- *Why can't you just use hedged requests everywhere to cut P99?* -> Hedging duplicates traffic ($2\times$ token cost and $2\times$ TPM consumption), which worsens 429 saturation under load!
- *How do you set `httpx.Limits` vs `Semaphore`?* -> Keep `max_connections` slightly above your per-pod semaphore limit and enable `http2=True` so multiplexed streams share connections cleanly.

**Trap:** Raising `max_retries` to 10 in each pod—this amplifies load during a 429 outage and turns a 5-second blip into a 45-second queue collapse.

## 7. Takeaways & Connections

- **Little's Law links concurrency, latency, and rate:** Pair `Semaphore` (in-flight cap) with dual **RPM + TPM token buckets**.
- **Never stack retries silently:** Set SDK `max_retries=0` if wrapping with `tenacity` exponential backoff + full jitter.
- **Reuse one HTTP/2 pool** (`httpx.AsyncClient(http2=True)`) and never block the event loop with synchronous I/O or CPU work.

**Next & Related Reading:**
- [LLM API Mechanics & Sampling Parameters](./03-llm-api-mechanics-and-parameters.md)
- [AI Application Architecture & Gateway Pattern](../13-ai-architecture-and-llmops/01-ai-application-architecture-and-gateway.md)
- [Latency Engineering & AI UX](../13-ai-architecture-and-llmops/04-latency-engineering-and-ai-ux.md)
