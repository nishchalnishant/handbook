---
module: "Interview Question Bank"
topic: "Revision Questions"
subtopic: "ML and LLM system design: worked designs"
prerequisites: ["README.md"]
difficulty: "advanced"
tags: ["interview-prep", "system-design", "question-bank"]
status: "unread"
---
# 8. ML and LLM system design (worked designs)

A design round is 45 to 60 minutes. Interviewers score structure, trade-offs and numbers more than the "right" answer. ★ = asked very often. Deeper notes: [AI system design cases](../ai-engineering/17-ai-system-design-cases/README.md), [ML system design](../ml/13-system-design/01-ml-system-design-framework.md), [general system design](../system-design/README.md).

## The framework to say out loud (use it every time)
1. **Clarify (5 min):** users, scale (requests per second, documents, users), latency target, quality bar, cost budget, privacy and compliance.
2. **Success metrics:** offline (recall@k, accuracy, faithfulness) and online (resolution rate, CTR, cost per request, p95 latency).
3. **High-level design (10 min):** boxes and data flow.
4. **Deep dives (20 min):** the two or three hardest parts, with trade-offs.
5. **Numbers:** back-of-the-envelope for storage, QPS, tokens and cost.
6. **Evaluation, monitoring, failure modes, iteration plan.**

## Worked design 1 [Hard] ★ Enterprise document Q&A assistant (RAG) for 50,000 employees

- **Clarify:** 2 million documents, 10K queries a day (peak about 1 QPS, design for 10), answers under 5 s, must respect document permissions, citations required.
- **Ingest:** connectors (SharePoint, Confluence) → layout-aware parsing → chunk 500 tokens with headings → embed → vector DB with metadata (ACL groups, source, date) + BM25 index. Incremental updates by change events.
- **Query:** rewrite the follow-up into a standalone query → hybrid retrieval (dense + BM25, RRF) filtered by the user's groups → rerank top 50 to 8 → LLM answers only from context with citations → citation check → stream to UI.
- **Numbers:** 2M docs × 10 chunks = 20M chunks × 1024 dims × 4 bytes ≈ 80 GB of vectors (halve with float16 or quantisation). Cost per query ≈ 4K input + 400 output tokens.
- **Evaluation:** 300 labelled questions with source chunks: recall@8, faithfulness, citation accuracy; weekly human review; thumbs-down triage.
- **Trade-offs to raise:** ACL filtering inside the index vs post-filtering; freshness vs re-index cost; long context vs RAG; caching popular answers per permission group.
- **Failure modes:** stale documents, permission leaks, low recall on acronyms (fix with BM25 and a synonym list), prompt injection inside documents.

## Worked design 2 [Hard] ★ Customer support agent that can take actions (refunds, order changes)

- Intent routing → RAG over help docs for questions → tools for order lookup, refund, address change.
- Guardrails: tool allow-list per intent; refunds over a limit need human approval; idempotency keys on write tools; verify the customer before account actions.
- State machine (LangGraph) with checkpoints so a human handoff keeps context.
- Metrics: resolution rate without escalation, wrong-action rate (must be near zero), CSAT, cost per conversation.
- Eval: scripted scenarios including angry users, injection attempts, ambiguous requests; run in CI.

## Worked design 3 [Hard] ★ LLM gateway / multi-tenant LLM platform

- One OpenAI-compatible API in front of several providers and self-hosted models.
- Per-tenant keys, quotas (requests and tokens per minute), budgets; routing by model, region and data residency; fallback with circuit breakers; exact and semantic cache; PII redaction; request logging with cost.
- Scale: stateless gateway pods behind a load balancer, Redis for rate limits and cache.
- Deep dive options: fair scheduling between tenants, failover without retry storms, streaming through the gateway, cost attribution.

## Worked design 4 [Hard] Natural-language infrastructure provisioning agent

- Classifier (fine-tuned small encoder for speed and cost) → slot filling with structured output → clarifying question when confidence is low → schema and policy validation in code → Terraform plan → human approval → apply.
- Key point: the LLM never writes infrastructure code directly; policies run after the LLM, so prompt injection can't bypass them.
- Eval: 200 labelled requests, policy-violation catch rate must be 100%.

## Worked design 5 [Hard] ★ Recommendation system (classic ML design)

- Candidate generation (two-tower embeddings, ANN search, plus popular and recent items) → ranking model (gradient boosting or deep model on user, item and context features) → re-ranking for diversity and business rules.
- Features from a feature store; train on logged impressions with labels (click, purchase); watch position bias.
- Metrics: offline nDCG/recall@k, online CTR and conversion via A/B test. Cold start: content features, popularity.

## Worked design 6 [Medium] ★ Real-time fraud or risk scoring

- Event stream (Kafka) → feature computation (online store for recent aggregates) → model (XGBoost, ONNX) behind a low-latency API (p99 under 50 ms) → decision rules → case review queue.
- Imbalance: PR-AUC, threshold by cost of fraud vs blocking good users. Delayed labels: monitor proxy metrics and drift; retrain weekly.

## Short design questions

**Q1 [Medium] ★ Batch or real-time for this model?** Real-time only if the decision needs fresh data within seconds; otherwise batch is cheaper and simpler.

**Q2 [Medium] ★ How would you serve an open-source LLM to 100 concurrent users?** vLLM on GPUs with continuous batching; size by KV cache memory; quantise if needed; autoscale on queue depth; stream; fallback to an API provider.

**Q3 [Medium] Design a rate limiter.** Token bucket in Redis per key with atomic Lua or INCR + expiry; sliding window for accuracy; return 429 with Retry-After.

**Q4 [Medium] Design a URL shortener / key-value cache (classic warm-ups).** Know hashing or counter-based ids, a read-heavy cache, replication and sharding, consistent hashing.

**Q5 [Medium] ★ How do you scale a vector search to a billion vectors?** Quantisation (PQ), sharding by tenant or hash, IVF or DiskANN for disk-based search, oversample then rescore, filtered search design.

**Q6 [Medium] How do you make an LLM feature cheaper by 10x?** Route most traffic to a small model, cache, shorten prompts, distil a fine-tuned small model on the big model's outputs, batch offline jobs.
