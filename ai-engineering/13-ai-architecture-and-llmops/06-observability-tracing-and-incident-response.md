---
module: "13 — AI Architecture & LLMOps"
topic: "Observability, Tracing & Incident Response"
subtopic: "OTel GenAI Conventions, Tail Sampling, PII Redaction, DCGM Alerts & AI Runbooks"
prerequisites: ["13-ai-architecture-and-llmops/01-ai-application-architecture-and-gateway.md", "13-ai-architecture-and-llmops/05-cicd-rollouts-and-prompt-lifecycle.md"]
difficulty: intermediate
tags: ["observability", "opentelemetry", "langfuse", "langsmith", "phoenix", "tail-sampling", "pii-redaction", "dcgm", "incident-response"]
status: unread
---

# Observability, Tracing & Incident Response

```mermaid
flowchart LR
    REQ["Request (release_id + trace_id)"] --> RED["Pre-Persistence PII Scrubber"]
    RED --> APP["Nested OTel GenAI Spans (retrieve -> rerank -> llm -> tool -> guard)"]
    APP --> TS{"Tail-Based Sampler"}
    TS -->|"Error / High Latency / Flagged (100%)"| STORE["Trace Store (Langfuse / LangSmith / Phoenix)"]
    TS -->|"Success (1-5%)"| STORE
    APP --> MET["Metrics (Prometheus: TTFT, Cost, Fallbacks, DCGM GPU)"]
    MET --> ALT["Multi-Window Burn Alerts"]
    ALT & STORE --> INC["Incident Loop (Mitigate -> Preserve -> Investigate -> Eval Case)"]
```

## 1. The Problem & Intuition

Traditional web monitoring relies on HTTP status codes, CPU utilization, and flat log lines. In AI systems, **the primary failure mode is a `200 OK` that is wrong**: hallucinated policies, stale retrieved chunks, truncated JSON, over-refusals, or runaway agent loops burning thousands of dollars. Meanwhile, multi-step RAG and agent workflows hide *which* stage failed unless every retrieval, rerank, LLM call, and tool execution is linked in a nested parent–child trace.

Logging everything blindly creates two new crises: **storage/cost explosion** (recording $10\text{K}$-token contexts on $100\%$ of traffic) and **compliance breaches** (persisting raw user PII, secrets, or medical/financial data into trace backends). Production AI observability solves this via **OpenTelemetry GenAI semantic conventions**, **tail/error-based sampling** ($100\%$ of errors/flags, $1\text{--}5\%$ of successes), **pre-persistence PII redaction**, infrastructure + quality alerting (including **DCGM GPU telemetry** for self-hosted models), and an incident workflow ordered strictly as **mitigate first $\to$ preserve evidence $\to$ investigate $\to$ add eval case**.

## 2. First-Principles Mechanics & Math

### OpenTelemetry GenAI Semantic Conventions & Nested Spans

Standardizing on OTel GenAI attributes avoids vendor lock-in across platforms like **Langfuse** (open-source, self-hostable tracing + prompt registry), **LangSmith** (deep LangChain/LangGraph integration + datasets), and **Arize Phoenix** (open-source, OpenInference/OTel native with embedding/drift views). A single request trace forms a tree of spans:

- **Root Span (`app.request`):** `app.release_id`, `app.tenant_id` (pseudonymized), `app.feature`, `enduser.id`.
- **Child Span (`retrieval`):** `retrieval.query`, `retrieval.index_version`, `retrieval.k`, `retrieval.doc_ids`, `retrieval.top_score`, `latency_ms`.
- **Child Span (`gen_ai.chat`):** `gen_ai.system`, `gen_ai.request.model` (exact snapshot), `gen_ai.request.temperature`, `gen_ai.usage.input_tokens`, `gen_ai.usage.output_tokens`, `gen_ai.usage.cached_input_tokens`, `gen_ai.response.finish_reasons` (`stop`, `length`/`max_tokens`, `tool_calls`), `app.cost_usd`, `app.ttft_ms`.
- **Child Span (`tool.execute`):** `tool.name`, redacted args, status, `idempotency_key`.

### Tail-Based Sampling & Cost Math

Head-based sampling decides whether to keep a trace at `t = 0`—meaning you discard $95\text{--}99\%$ of rare errors and tail-latency spikes. **Tail-based sampling** buffers spans in the OTel Collector until the root span completes, then applies deterministic retention rules:

$$P(\text{keep trace}) = \begin{cases} 1.0 & \text{if } \text{error} \lor \text{fallback} \lor \text{thumbs\_down} \lor \text{latency} > p_{95} \lor \text{guardrail\_block} \\ p_{\text{base}} \in [0.01, 0.05] & \text{otherwise (healthy baseline)} \end{cases}$$

If total traffic is $10\text{M req/day}$ with $2\%$ errors/slow outliers and $p_{\text{base}} = 0.02$, stored traces drop from $10\text{M}$ to $(0.02 + 0.98 \times 0.02) \times 10\text{M} = 396\text{K/day}$ (**$25\times$ storage reduction**) while retaining **$100\%$ of debuggable failures**.

### Pre-Persistence PII Redaction

Redacting PII *after* writing to a trace database leaves sensitive data exposed in write-ahead logs, S3 backups, and downstream warehouses. Redaction **must execute in-process or in the OTel Collector pipeline prior to persistence**:
- Scrub regex/NER patterns (emails, SSNs, credit cards, API keys, bearer tokens via Presidio/DLP) into typed placeholders (`<EMAIL_1>`).
- For regulated domains (HIPAA/GDPR/DPDP), log **hashes + metadata** (`doc_ids`, token counts, latency) by default, storing redacted text only in a short-TTL ($30$-day), access-audited vault.

### Multi-Layer Alerting (Quality, Cost, Latency & DCGM GPUs)

Prefer **multi-window SLO burn-rate alerts** (fast burn: $2\%$ budget in $1\text{ h}$ pages; slow burn: $5\%$ in $6\text{ h}$ tickets) across four layers:
1. **Service & Reliability:** Error rate $> 2\%$, provider fallback rate $> 10\%$, schema-valid rate $< 99\%$, circuit breaker open.
2. **Latency & Cost:** $\text{TTFT } p_{95} > 2\times$ baseline, hourly spend burn $> 2\times$ forecast, agent step-cap hit rate $> 5\%$.
3. **Online Quality & Safety:** Sampled judge groundedness drops $> 5\text{ pts}$, refusal rate jumps $> 3\times$, thumbs-down $> 2\times$ baseline.
4. **Self-Hosted GPU / DCGM Metrics:** For vLLM/SGLang clusters, monitor NVIDIA **DCGM** (`DCGM_FI_DEV_GPU_UTIL`, `DCGM_FI_DEV_FB_USED`, `DCGM_FI_DEV_XID_ERRORS` for hardware faults) alongside serving engine metrics (`vllm:gpu_cache_usage_perc` KV-cache saturation $> 90\%$, `vllm:num_requests_waiting` queue buildup, `DCGM_FI_DEV_MEM_COPY_UTIL` memory-bandwidth saturation during decode).

## 3. Worked Numerical Example

Suppose your RAG app processes $2\text{M requests/day}$, averaging $8\text{ KB}$ per trace ($4\text{K}$ input + output text + metadata), with $1.5\%$ error/timeout rate, $1.0\%$ user thumbs-down/flag rate, and $5.0\%$ latency tail ($> p_{95}$), with partial overlap giving $6.5\%$ anomalous traces.

1. **Trace Storage Cost (100% Sampling vs. Tail Sampling at $p_{\text{base}} = 2\%$):**
   - **100% sampling:** $2{,}000{,}000 \times 8\text{ KB} = 16\text{ GB/day} = 480\text{ GB/month}$. At typical hosted trace ingestion pricing ($\sim\$0.50\text{--}\$1.00/\text{GB}$ or per-span fees), plus $30$-day retention indexing, observability alone costs thousands/month and balloons if contexts grow to $32\text{ KB}$.
   - **Tail sampling:** Keep $100\%$ of the $6.5\%$ anomalous traces ($130{,}000$) + $2\%$ of the remaining $93.5\%$ ($37{,}400$) $= 167{,}400\text{ traces/day}$ ($1.34\text{ GB/day}$)—an **$11.9\times$ reduction** with **zero lost failure traces**.

2. **SLO Burn-Rate Math for Valid-Output Rate:**
   - Suppose your schema-validity SLO is $99.5\%$ over $30$ days (error budget $= 0.5\% = 0.005$).
   - After a prompt deploy, schema failures jump to $3.0\%$ ($6\times$ allowed error rate).
   - Time to exhaust the entire 30-day error budget $= \frac{30\text{ days}}{6} = 5\text{ days}$, and a **fast-burn alert** ($14.4\times$ burn over $1\text{ h}$ or $6\times$ over $6\text{ h}$) pages on-call automatically while canary volume is still small, triggering rollback before $100\%$ rollout.

## 4. Minimal Code Pattern

```python
from __future__ import annotations

import re
import time
from opentelemetry import trace

tracer = trace.get_tracer("ai.rag.service")

PII_PATTERNS = [
    (re.compile(r"\b[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Z|a-z]{2,}\b"), "<EMAIL>"),
    (re.compile(r"\b\d{3}-\d{2}-\d{4}\b"), "<SSN>"),
    (re.compile(r"\b(sk-[A-Za-z0-9]{20,}|Bearer\s+[A-Za-z0-9._-]+)\b"), "<SECRET>"),
]


def scrub_pii(text: str) -> str:
    """Must run BEFORE spans/logs leave process memory."""
    for pat, repl in PII_PATTERNS:
        text = pat.sub(repl, text)
    return text


async def traced_rag_call(query: str, user, release_id: str, deps) -> dict:
    with tracer.start_as_current_span("rag.request") as root:
        root.set_attributes({
            "app.release_id": release_id,
            "app.tenant_id": user.tenant_hash,
            "app.tail_sample.force": False,
        })
        t0 = time.perf_counter()

        with tracer.start_as_current_span("rag.retrieve") as ret_span:
            docs = await deps.retrieve(query, tenant=user.tenant)
            ret_span.set_attributes({
                "retrieval.index_version": deps.index_version,
                "retrieval.k": len(docs),
                "retrieval.top_score": docs[0].score if docs else 0.0,
                "retrieval.doc_ids": [d.id for d in docs[:10]],
            })

        with tracer.start_as_current_span("gen_ai.chat") as llm_span:
            model = "claude-sonnet-4-20250514"
            llm_span.set_attributes({
                "gen_ai.system": "anthropic",
                "gen_ai.request.model": model,
                "gen_ai.prompt.redacted": scrub_pii(query)[:1000],
            })
            try:
                resp = await deps.generate(model=model, query=query, docs=docs)
                ttft_ms = resp.ttft_ms
                llm_span.set_attributes({
                    "gen_ai.usage.input_tokens": resp.in_tokens,
                    "gen_ai.usage.output_tokens": resp.out_tokens,
                    "gen_ai.response.finish_reasons": [resp.stop_reason],
                    "app.cost_usd": resp.cost_usd,
                    "app.ttft_ms": ttft_ms,
                })
                if ttft_ms > 2500 or resp.stop_reason == "max_tokens":
                    root.set_attribute("app.tail_sample.force", True)
                return resp.payload
            except Exception as exc:
                root.set_attribute("app.tail_sample.force", True)
                llm_span.record_exception(exc)
                raise
            finally:
                root.set_attribute("app.e2e_ms", (time.perf_counter() - t0) * 1000)
```

## 5. Failure Modes, Tradeoffs & Production Reality

| Failure Mode | What Breaks First | Root Cause | Mitigation |
|---|---|---|---|
| **Post-hoc PII scrubbing** | Compliance breach in backups/analytics | Raw prompts persisted before async scrubber runs | Scrub PII/secrets **before persistence** in SDK or OTel Collector |
| **Debuggability blind spot** | Incident root cause cannot be reproduced | Traces lack `release_id`, `index_version`, or model snapshot | Log immutable `release_id` + `doc_ids` on every root/retrieval span |
| **Head sampling misses rare bugs** | Critical `2%` failure disappears from trace store | Random $1\%$ head sampling drops failures equally | Use **tail sampling**: $100\%$ of errors, fallbacks, slow tails, flags; $1\text{--}5\%$ baseline |
| **Investigating before mitigating** | Thousands of users receive broken/unsafe answers | Engineers debug prompts for 30 min during live SEV1 | Follow **Mitigate $\to$ Preserve Evidence $\to$ Investigate $\to$ Eval Case** |
| **Replay triggers real side effects** | Incident replay emails customers or double-refunds | Re-running production traces with live tool handlers | Run all trace replays with `tools="dry_run"` in a read-only sandbox |
| **KV-cache OOM / GPU stall unseen** | Self-hosted p99 spikes despite low GPU compute | Monitoring only `DCGM_FI_DEV_GPU_UTIL`, missing KV/memory | Alert on `vllm:gpu_cache_usage_perc > 0.9`, waiting queue depth, and `DCGM_FI_DEV_XID_ERRORS` |

### Incident Triage & Blameless Postmortem Protocol

1. **Triage by Blast Radius $\times$ Reversibility:** One bad chat reply is SEV4; an agent emailing $10{,}000$ customers wrong prices or a cross-tenant cache leak is **SEV1**.
2. **Mitigate in Seconds (Pre-Built Levers):** Feature kill switch, prompt/model version flag rollback, tool approval toggle, index alias swap, or per-tenant spend cap.
3. **Preserve Evidence Before Purging:** Export affected trace IDs, active `release_id`, provider response headers, and bad cache/index snapshots before TTL expiry or cache flush.
4. **Investigate via Dry-Run Replay:** Diff traces across `last-known-good` vs. `current` release (`retrieval wrong -> data`, `retrieval right + answer wrong -> prompt/model`).
5. **Blameless Postmortem & Closed Loop:** Document timeline, detection gap, and root cause—every AI postmortem **must** produce new golden eval cases, slice gates, or online alerts so the exact failure class can never silently recur.

## 6. Interview Angles

**Q1 (Easy): Why is head-based sampling (e.g., logging 2% of requests at random) poor for LLM observability, and what replaces it?**
- **Answer:** Head-based sampling decides whether to trace at request arrival, before you know if the request failed, hit a fallback, timed out, or received a user thumbs-down—meaning you lose $98\%$ of the exact traces you need to debug incidents. **Tail-based sampling** buffers the request's spans until completion and retains **$100\%$ of anomalous traces** (errors, `max_tokens` truncations, high latency $> p_{95}$, fallbacks, guardrail blocks, negative user feedback) plus **$1\text{--}5\%$ of healthy traces** for baseline drift monitoring.
- **Cross-questions to expect:** *Where does tail sampling run?* (Typically in the OpenTelemetry Collector `tail_sampling` processor, or via an async ring buffer in the gateway before exporting to Langfuse/Phoenix/Tempo.)
- **Trap:** Storing $100\%$ of raw $20\text{K}$-token RAG prompts indefinitely at scale—this creates massive storage bills and a high-risk PII liability.

**Q2 (Medium): Compare Langfuse, LangSmith, and Arize Phoenix, and explain why OpenTelemetry GenAI conventions matter.**
- **Answer:** **LangSmith** offers deep native integration with LangChain/LangGraph plus hosted dataset/eval workflows. **Langfuse** is open-source and self-hostable, framework-agnostic, with strong prompt management and cost tracking—often chosen when VPC/data residency is mandatory. **Arize Phoenix** is open-source and built directly on OpenTelemetry (OpenInference spec), excelling at embedding/UMAP drift visualization alongside LLM traces. Instrumenting with **OpenTelemetry GenAI semantic conventions** (`gen_ai.request.model`, `gen_ai.usage.*`) decouples your application code from any single vendor so you can switch or dual-ship backends without rewriting instrumentation.
- **Cross-questions to expect:** *Why shouldn't you log full retrieved documents inside every trace span?* (It bloats trace payloads $10\times$ and duplicates sensitive corpus data; log `doc_ids`, chunk hashes, `index_version`, and similarity scores so documents can be re-fetched by reference when authorized.)
- **Trap:** Treating an observability platform as a substitute for offline CI evals—tracing explains *what happened* on live requests, while eval frameworks gate *whether a change is safe to ship*.

**Q3 (Hard): A self-hosted vLLM cluster triggers a TTFT p95 alert while `DCGM_FI_DEV_GPU_UTIL` is only 45%, and simultaneously support reports a prompt-injection leak via a RAG document. Walk through your incident response.**
- **Answer:** First, recognize **two independent severities**: the potential data/injection leak is **SEV1**, while the TTFT spike is **SEV2**.
  1. **Mitigate immediately (seconds):** Flip the feature flag to disable the compromised tool or quarantine the affected RAG source/connector (or kill-switch the feature if cross-tenant exposure is suspected); shift excess inference traffic to the gateway's backup hosted deployment to restore TTFT.
  2. **Preserve evidence:** Snapshot active `release_id`, export the exact flagged OTel trace IDs, retrieved `doc_ids`, and vLLM Prometheus/DCGM snapshots before rotating caches or pods.
  3. **Investigate both:**
     - *Injection:* Inspect the retrieved chunk in the trace to confirm indirect prompt injection; check why input/context sanitization and tool-permission guardrails didn't block the abnormal tool call.
     - *TTFT at 45% GPU util:* Check `vllm:gpu_cache_usage_perc` and `vllm:num_requests_waiting`—a saturated KV cache (due to long uncached contexts or a prefix-cache miss burst) forces continuous batching to preempt and stall requests in the queue, tanking TTFT even though tensor cores sit idle (`45%` util). Also check `DCGM_FI_DEV_XID_ERRORS` and NVLink/PCIe copy util.
  4. **Blameless postmortem:** Add the injected document pattern to the red-team eval suite, enforce strict tool allowlists/HITL approvals, add KV-cache saturation alerts, and test the kill switch.
- **Cross-questions to expect:** *Why did GPU compute utilization look low during a KV-cache bottleneck?* (Requests cannot be scheduled onto the GPU when HBM KV-cache blocks are full, leaving SMs underutilized while requests wait in the scheduler queue.)
- **Trap:** Waiting to confirm root cause of the prompt injection before turning off the affected tool or feature—in AI security incidents, **mitigate blast radius first**.

## 7. Takeaways & Connections

- **Instrument nested OTel GenAI spans:** Link root request, retrieval, rerank, LLM (`model`, `tokens`, `cost`, `TTFT`, `finish_reasons`), tools, guardrails, and `release_id`.
- **Tail-sample & scrub early:** Retain $100\%$ of errors/outliers and $1\text{--}5\%$ of successes; redact PII/secrets **before** spans are persisted.
- **Alert across all four layers:** Reliability/fallbacks, cost burn/latency, sampled quality/refusals, and DCGM + KV-cache metrics.
- **Run disciplined incidents:** `Mitigate first -> Preserve evidence -> Dry-run replay -> Blameless postmortem -> New eval case`.

**Next & Related:**
- [CI/CD, Rollouts & Prompt Lifecycle](05-cicd-rollouts-and-prompt-lifecycle.md)
- [Eval-Driven Development](../14-evaluation-and-error-analysis/01-eval-driven-development.md)
- [Online Evaluation & Experimentation](../14-evaluation-and-error-analysis/05-online-evaluation-and-experimentation.md)
- [Agent Security, Sandboxing & the Lethal Trifecta](../15-safety-security-and-governance/02-agent-security-sandboxing-and-lethal-trifecta.md)
- [Compliance, Privacy & Governance](../15-safety-security-and-governance/05-compliance-privacy-and-governance.md)
