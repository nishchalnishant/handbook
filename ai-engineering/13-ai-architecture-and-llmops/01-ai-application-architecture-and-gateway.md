---
module: "13 — AI Architecture & LLMOps"
topic: "AI Application Architecture & Gateway Pattern"
subtopic: "Architecture Evolution, Resilience, Rate Limiting & Multi-Tenant Gateways"
prerequisites: ["02-python-and-api-foundations/02-async-concurrency-and-resilience.md", "07-agents-and-agentic-systems/01-workflows-vs-agents-and-orchestration-patterns.md"]
difficulty: intermediate
tags: ["architecture", "ai-gateway", "circuit-breaker", "rate-limiting", "token-bucket", "tpm", "budgets", "littles-law"]
status: unread
---

# AI Application Architecture & Gateway Pattern

```mermaid
flowchart LR
    subgraph APP["Application Evolution"]
        direction TB
        S1["Single LLM Call (Stateless)"] --> S2["Chain / Pipeline (Fixed DAG)"]
        S2 --> S3["RAG (Retrieve + Rerank + Generate)"]
        S3 --> S4["Agent Loop (Observe -> Decide -> Act)"]
    end

    S1 & S2 & S3 & S4 --> GW

    subgraph GW["AI Gateway Layer"]
        direction LR
        AUTH["Auth (Virtual Keys + Tenant)"] --> LIM["Token-Bucket TPM/RPM + Budgets"]
        LIM --> POL["Policy (PII Redact + Guardrails)"]
        POL --> RTR["Router (Alias -> Provider/Model)"]
        RTR --> RES["Timeouts + Retries + Circuit Breakers"]
    end

    RES --> P1["OpenAI / Anthropic"]
    RES --> P2["Bedrock / Vertex / Azure"]
    RES --> P3["Self-Hosted vLLM"]
```

## 1. The Problem & Intuition

Most production AI failures happen in the **system around the model**, not inside the model weights. Unlike a traditional web endpoint that hits a database in $5\text{--}50\text{ ms}$ with fixed compute cost, an LLM call takes $1\text{--}60\text{ s}$, streams variable-length token payloads, bills per token, and fails silently with `200 OK` responses that are malformed, truncated, or off-policy.

AI applications almost always evolve along an **architecture ladder**:
1. **Single call**: Direct prompt $\to$ completion (classification, extraction, summarization).
2. **Chain / Pipeline**: Fixed, deterministic DAG of steps (`extract -> chunk -> embed -> store`, or `rewrite -> classify -> draft`), often backed by queues for long-running work.
3. **RAG**: Request-time retrieval (`embed -> vector + BM25 search -> rerank -> prompt assembly -> generate`) that grounds answers in private, fresh data.
4. **Agent loop**: Dynamic control flow (`observe -> decide -> act -> repeat`) where the model chooses tools and termination, bounded by step, token, and wall-clock budgets.

When each product feature integrates directly with model providers, teams accumulate duplicated retry loops, leaked or scattered API keys, inconsistent cost attribution, and brittle failover during provider outages. The **AI Gateway** solves this by placing a unified, model-aware proxy between all application workloads and model providers—centralizing normalized APIs, virtual keys, token-bucket rate limits, per-tenant budgets, circuit breakers, timeouts, and telemetry.

## 2. First-Principles Mechanics & Math

### Concurrency & Throughput Scaling (Little's Law)

Because LLM requests hold connections open for seconds rather than milliseconds, **in-flight concurrency** explodes even at modest request rates. By Little's Law:

$$L = \lambda \cdot W$$

where $L$ is average concurrent in-flight requests, $\lambda$ is arrival rate ($\text{req/s}$), and $W$ is average end-to-end latency ($\text{s}$).

For token capacity planning against provider **TPM (Tokens Per Minute)** and **RPM (Requests Per Minute)** quotas:

$$\text{TPM}_{\text{peak}} = \lambda_{\text{peak}} \cdot 60 \cdot (\bar{T}_{\text{in}} + \bar{T}_{\text{out}})$$

$$\text{RPM}_{\text{peak}} = \lambda_{\text{peak}} \cdot 60$$

where $\bar{T}_{\text{in}}$ and $\bar{T}_{\text{out}}$ are average input and output tokens per request. A synchronous thread-per-request server with $L = 400$ stalls 400 OS threads; non-blocking async I/O handles $L = 400$ on a single event loop while keeping connection pools and reverse-proxy idle timeouts ($\ge 60\text{--}300\text{ s}$) open for SSE streams.

### Token-Bucket Rate Limiting for Unknown Output Lengths

Traditional RPM limiters fail for LLMs because one request might consume $100$ tokens while another consumes $150{,}000$. A **token bucket** of burst capacity $B$ (tokens) refilling at rate $r = \text{TPM}/60$ (tokens/s) models variable token cost:

$$b(t) = \min\Big(B,\; b(t_0) + (t - t_0)\cdot r\Big)$$

Because actual output tokens $T_{\text{out}}$ are unknown until generation finishes, the gateway uses **reserve-and-settle** admission:
1. **Reserve** at admission: $T_{\text{res}} = T_{\text{in}} + T_{\text{max\_tokens}}$. Reject with `429` + `Retry-After` if $b(t) < T_{\text{res}}$.
2. **Settle** on completion: refund $\Delta = T_{\text{max\_tokens}} - T_{\text{out}}$ back into the bucket (clamped to $B$). On total failure before upstream completion (e.g., circuit open, local timeout, or `429`), **refund 100% of $T_{\text{res}} = T_{\text{in}} + T_{\text{max\_tokens}}$** so failed requests never leak `in_tokens` out of the bucket.

### Hierarchical Deadlines, Retries & Circuit Breakers

Each request carries a **total deadline budget** $D_{\text{total}}$ partitioned across stages:

$$D_{\text{rem}}(t) = D_{\text{total}} - (t - t_{\text{start}})$$

An LLM call uses three distinct timers: **connect timeout** ($t_{\text{conn}} \approx 2\text{ s}$), **Time-To-First-Token timeout** ($t_{\text{TTFT}} \approx 5\text{ s}$), and **stream idle timeout** ($t_{\text{idle}} \approx 10\text{ s}$ between consecutive chunks). Retries use **full jitter exponential backoff**:

$$t_{\text{sleep}} \sim \text{Uniform}\Big(0,\; \min(t_{\text{cap}},\; t_{\text{base}} \cdot 2^{k})\Big)$$

Retries occur at **one layer only** (the gateway) with a global **retry budget** ($\le 10\text{--}20\%$ of total requests) so an upstream brownout is never amplified into a $3^n\times$ retry storm. A **circuit breaker** wraps each `(provider, model, region)` target with three states:
- **Closed**: Requests pass; track rolling failure rate $\hat{p}_{\text{fail}}$ or consecutive errors $n_{\text{fail}}$.
- **Open**: Trip when $n_{\text{fail}} \ge N_{\text{thresh}}$ (or $\hat{p}_{\text{fail}} > \theta$); fail fast for cooldown $t_{\text{cd}}$ and route immediately to the next fallback target.
- **Half-Open**: After $t_{\text{cd}}$, admit $m$ probe requests; reset to Closed if probes succeed, else re-open.

### Per-Tenant Budgets

Real-time spend tracking evaluates cost at completion and checks pre-flight limits before dispatch:

$$\text{Spend}_{\text{tenant}}(t) = \sum_{i} \frac{T_{\text{in},i}^{\text{uncached}} P_{\text{in}} + T_{\text{in},i}^{\text{cached}} P_{\text{cached}} + T_{\text{out},i} P_{\text{out}}}{10^6}$$

Enforce tiered thresholds: **80%** (ops alert), **95%** (auto-downgrade to smaller model / shorter `max_tokens`), **100%** (hard stop `402/429`).

## 3. Worked Numerical Example

Suppose an enterprise support RAG app handles $\lambda_{\text{avg}} = 10\text{ req/s}$ with a $3\times$ peak burst ($\lambda_{\text{peak}} = 30\text{ req/s}$), average latency $W = 6\text{ s}$, $\bar{T}_{\text{in}} = 3{,}500$ tokens, $\bar{T}_{\text{out}} = 500$ tokens, and `max_tokens` $= 1{,}500$.

1. **Peak concurrency (Little's Law)**:
   $$L_{\text{peak}} = 30\text{ req/s} \times 6\text{ s} = 180\text{ concurrent in-flight streams}$$
2. **Peak actual TPM vs. reserved TPM**:
   $$\text{TPM}_{\text{actual}} = 30 \times 60 \times (3{,}500 + 500) = 7{,}200{,}000\text{ TPM}$$
   With reserve-and-settle (`max_tokens = 1,500`), initial reservation per request is $3{,}500 + 1{,}500 = 5{,}000$ tokens, requiring instantaneous headroom for $180 \times 1{,}000 = 180{,}000$ unsettled output tokens on top of steady flow—if provider quota is $5\text{M TPM}$ per region, the gateway must balance across **at least 2 regions/deployments** (e.g., primary Anthropic + Bedrock fallback) and shed low-priority batch jobs.
3. **Retry amplification check**:
   If a naive SDK retries $3\times$ inside the app *and* $3\times$ inside the gateway *and* $2\times$ at the load balancer, a single failure produces $3 \times 3 \times 2 = 18$ upstream calls. Centralizing retries in the gateway with a $15\%$ retry budget caps total extra load at $1.15\times$.

## 4. Minimal Code Pattern

```python
from __future__ import annotations

import asyncio
import random
import time
from dataclasses import dataclass, field
from typing import Optional


class RetryableError(Exception):
    def __init__(self, status: int, retry_after: Optional[float] = None):
        super().__init__(f"HTTP {status}")
        self.status = status
        self.retry_after = retry_after


class BudgetExceededError(Exception):
    pass


@dataclass
class TokenBucket:
    capacity: float
    refill_per_sec: float
    tokens: float = field(init=False)
    last_ts: float = field(default_factory=time.monotonic)

    def __post_init__(self) -> None:
        self.tokens = self.capacity

    def _refill(self) -> None:
        now = time.monotonic()
        self.tokens = min(self.capacity, self.tokens + (now - self.last_ts) * self.refill_per_sec)
        self.last_ts = now

    def reserve(self, cost: float) -> bool:
        self._refill()
        if self.tokens < cost:
            return False
        self.tokens -= cost
        return True

    def refund(self, unused: float) -> None:
        self._refill()
        self.tokens = min(self.capacity, self.tokens + max(0.0, unused))


@dataclass
class CircuitBreaker:
    fail_threshold: int = 5
    cooldown_s: float = 30.0
    failures: int = 0
    opened_at: Optional[float] = None

    def allow(self) -> bool:
        if self.opened_at is None:
            return True
        if time.monotonic() - self.opened_at >= self.cooldown_s:
            return True  # Half-open probe allowed
        return False

    def record(self, success: bool) -> None:
        if success:
            self.failures = 0
            self.opened_at = None
        else:
            self.failures += 1
            if self.failures >= self.fail_threshold:
                self.opened_at = time.monotonic()


class AIGateway:
    def __init__(self, routes: dict[str, list[tuple[str, str]]], tenant_tpm: int, tenant_budget_usd: float):
        self.routes = routes
        self.buckets: dict[str, TokenBucket] = {}
        self.breakers: dict[tuple[str, str], CircuitBreaker] = {}
        self.spend_usd: dict[str, float] = {}
        self.tenant_tpm = tenant_tpm
        self.tenant_budget_usd = tenant_budget_usd

    async def complete(self, tenant_id: str, alias: str, in_tokens: int, max_tokens: int,
                       caller, deadline_s: float = 15.0) -> dict:
        if self.spend_usd.get(tenant_id, 0.0) >= self.tenant_budget_usd:
            raise BudgetExceededError(f"Tenant {tenant_id} reached hard budget cap")

        bucket = self.buckets.setdefault(
            tenant_id, TokenBucket(capacity=self.tenant_tpm, refill_per_sec=self.tenant_tpm / 60.0)
        )
        reserved = in_tokens + max_tokens
        if not bucket.reserve(reserved):
            raise RetryableError(429, retry_after=1.0)

        deadline = time.monotonic() + deadline_s
        try:
            for provider, model in self.routes[alias]:
                breaker = self.breakers.setdefault((provider, model), CircuitBreaker())
                if not breaker.allow():
                    continue
                for attempt in range(3):
                    rem = deadline - time.monotonic()
                    if rem <= 0:
                        raise TimeoutError("Request deadline exceeded")
                    try:
                        resp = await asyncio.wait_for(caller(provider, model), timeout=min(rem, 8.0))
                        breaker.record(True)
                        actual_out = min(max_tokens, max(0, resp["output_tokens"]))
                        bucket.refund(max_tokens - actual_out)
                        self.spend_usd[tenant_id] = self.spend_usd.get(tenant_id, 0.0) + resp["cost_usd"]
                        return {**resp, "served_by": f"{provider}/{model}"}
                    except RetryableError as e:
                        if attempt == 2:
                            breaker.record(False)
                            break
                        delay = e.retry_after or random.uniform(0.0, min(4.0, 0.25 * (2 ** attempt)))
                        await asyncio.sleep(min(delay, max(0.0, deadline - time.monotonic())))
            raise RuntimeError("All fallback providers failed or circuit-open")
        except Exception:
            # Total failure: refund 100% of (in_tokens + max_tokens) so failed calls never leak TPM
            bucket.refund(reserved)
            raise
```

## 5. Failure Modes, Tradeoffs & Production Reality

| Failure Mode | What Breaks First | Root Cause | Mitigation |
|---|---|---|---|
| **Retry amplification storm** | Provider returns `429` globally; latency spikes | Retries implemented at client, app, and gateway simultaneously | Retry at **one layer only** (gateway) with full jitter + global $10\text{--}20\%$ retry budget |
| **Unbounded agent / prompt cost** | Daily spend cap blown in minutes | Missing `max_tokens` cap, leaked key, or infinite agent loop | Gateway per-request `max_tokens`, per-tenant $80/95/100\%$ spend caps, virtual keys |
| **Silent fallback quality regression** | Users complain of worse answers despite `200 OK` | Fallback swaps `frontier` $\to$ `small` model without tagging or evals | Tag responses with `served_by`, alert on fallback rate $> 2\%$, run CI evals on fallback path |
| **Single-AZ gateway SPOF** | All AI features go dark simultaneously | Stateful in-memory rate limits or single-pod gateway | Stateless multi-AZ gateway pods + Redis Lua atomic token buckets; emergency direct-bypass flag |
| **Broken SSE streaming** | Tokens buffer until completion; TTFT $= \text{E2E}$ | Reverse proxy buffering or LB idle timeout $< 60\text{ s}$ | Set `X-Accel-Buffering: no`, stream SSE heartbeats, cancel upstream request on client abort |
| **Wrong-tier starvation** | Interactive chat stalls behind bulk backfill | Single shared FIFO queue for interactive and batch traffic | Priority lanes (`interactive > paid > free > batch`) + reserve $\ge 60\%$ TPM for interactive |

## 6. Interview Angles

**Q1 (Easy): Why are RPM-only rate limits insufficient for an AI gateway, and how do you handle unknown output token counts?**
- **Answer:** A single LLM request can consume $50$ tokens or $150{,}000$ tokens, so RPM alone neither protects provider TPM quotas nor bounds GPU/cost exposure. Gateways enforce **token-bucket TPM limits** using **reserve-and-settle**: reserve $T_{\text{in}} + T_{\text{max\_tokens}}$ upfront before forwarding to the provider, and refund $T_{\text{max\_tokens}} - T_{\text{out}}$ once the stream finishes.
- **Cross-questions to expect:** *Where do you store the token bucket in a multi-pod gateway?* (Redis with an atomic Lua script for global per-tenant TPM; local in-process buckets are only safe for per-pod upstream pacing.) *What about concurrency?* (Add a semaphore/concurrency cap for long-lived streams and agent sandboxes.)
- **Trap:** Counting tokens only *after* the response returns—under a burst of long-context requests, all in-flight calls pass admission before the first finishes and trigger upstream `429`s.

**Q2 (Medium): Your app has 30 QPS peak and 8 s average latency. Your gateway runs on 4 synchronous Gunicorn workers with 8 threads each. What fails first, and how do you fix it?**
- **Answer:** By Little's Law, $L = 30 \times 8 = 240$ concurrent in-flight requests. Four workers $\times$ 8 threads $= 32$ worker slots, so requests queue up immediately, hit upstream timeouts, and drop connections even though CPU utilization is near $0\%$. Fix by switching to **non-blocking async I/O** (FastAPI/uvicorn or Go), scaling pods on **in-flight connections / queue depth** rather than CPU, and increasing LB idle timeouts for SSE.
- **Cross-questions to expect:** *Should background batch jobs share the same gateway queue?* (No—route offline/bulk work through a queue or Batch API with separate priority lanes and $50\%$ lower token rates.)
- **Trap:** Autoscaling on CPU utilization—while pods sit blocked waiting on external LLM HTTP streams, CPU stays low and the autoscaler never scales out.

**Q3 (Hard): Design a resilient multi-provider fallback policy in an AI gateway when your primary provider experiences a partial brownout (elevated p99 TTFT and intermittent 529 errors).**
- **Answer:** Combine **hierarchical timeouts** (strict $t_{\text{TTFT}}$ e.g. $4\text{ s}$ within a $15\text{ s}$ total deadline), **circuit breakers** scoped per `(provider, model, region)` (trip on rolling error/timeout rate $> X\%$, enter open state for cooldown, probe via half-open), and an **ordered fallback chain** (primary model $\to$ same model on another host like Bedrock/Vertex for quality parity $\to$ smaller model for simple intents $\to$ deterministic degraded mode like top-$k$ search snippets). Propagate remaining deadline budget so a retry never starts with $1\text{ s}$ left, and disable retries if the global retry budget ($15\%$) is exhausted.
- **Cross-questions to expect:** *What breaks when falling back across different model families (e.g., Claude $\to$ GPT)?* (Prompt instructions, tool-call schemas, and refusal thresholds differ—you must translate tool schemas and run your eval suite on fallback models.) *What about prompt caching during failover?* (Failover breaks sticky prefix cache affinity, temporarily spiking input cost and TTFT—factor that into circuit-breaker thresholds.)
- **Trap:** Retrying `400`/`422` schema errors or safety refusals against the same model, or running health-check liveness probes (`/healthz`) that call the LLM provider (causing Kubernetes to restart all healthy pods during a provider outage).

## 7. Takeaways & Connections

- **Architecture evolves on demand:** Start with a single call, move to pipelines/RAG when state or fresh private data is required, and use bounded agent loops only when control flow cannot be predetermined.
- **Little's Law governs AI scaling:** $L = \lambda W$ means multi-second LLM calls create hundreds of concurrent connections; use async I/O, priority queues, and scale on in-flight work, not CPU.
- **The AI Gateway is the control plane:** Centralize normalized APIs, virtual keys, reserve-and-settle TPM token buckets, per-tenant budgets, single-layer jittered retries, and circuit breakers.
- **A `200 OK` can still be a failure:** Pair transport resilience with schema validation and pre-planned degraded modes.

**Next & Related:**
- [Caching Strategies for LLMs](02-caching-strategies-for-llms.md)
- [Cost Modeling, Model Routing & Cascades](03-cost-modeling-model-routing-and-cascades.md)
- [Latency Engineering & AI UX](04-latency-engineering-and-ai-ux.md)
- [Distributed Serving, Prefix Routing & Multi-Tenancy](../12-inference-serving-and-ai-infra/06-distributed-serving-routing-and-multi-tenancy.md)
- [AI System Design Framework & Math](../17-ai-system-design-cases/01-ai-system-design-framework-and-math.md)
- [Lab 07: Async Rate Limiting, SSE Parsing & KV/Roofline Simulator](../labs/07_async_rate_limit_and_kv_sim.py)
