---
module: "13 — AI Architecture & LLMOps"
topic: "Caching Strategies for LLMs"
subtopic: "Exact, Semantic, and Provider Prompt/Prefix Caching"
prerequisites: ["04-embeddings-and-vector-search/01-embedding-fundamentals-and-training.md", "12-inference-serving-and-ai-infra/01-inference-physics-prefill-decode-and-roofline.md", "13-ai-architecture-and-llmops/01-ai-application-architecture-and-gateway.md"]
difficulty: intermediate
tags: ["caching", "semantic-cache", "prompt-caching", "prefix-caching", "kv-cache", "acl", "invalidation", "single-flight"]
status: unread
---

# Caching Strategies for LLMs

```mermaid
flowchart LR
    REQ["Incoming Request (query + user + ACL)"] --> L1{"L1: Exact Hash Cache"}
    L1 -->|"Hit (0 ms LLM)"| RET["Return Cached Response"]
    L1 -->|"Miss"| L2{"L2: Semantic Cache (cos >= tau + ACL match)"}
    L2 -->|"Hit + Safe"| RET
    L2 -->|"Miss"| SF["Single-Flight Coalescer"]
    SF --> RET_ST["Retrieval (Embedding + Result Cache)"]
    RET_ST --> L3["L3: Provider Prefix Cache (Static -> Volatile)"]
    L3 -->|"KV Reuse (50-90% cheaper)"| LLM["LLM Decode"]
    LLM --> WRITE["Write L1/L2 (Scoped by Tenant + KB + Model)"]
    WRITE --> RET
```

## 1. The Problem & Intuition

LLM inference repeats massive amounts of redundant work: thousands of requests share the exact same $3{,}000$-token system prompt and tool schemas; users ask slightly rephrased versions of the same top-100 FAQs; ingestion pipelines re-embed unchanged chunks; and concurrent users trigger identical misses simultaneously.

Caching eliminates this redundant compute across **three complementary layers**, ordered from cheapest to deepest:
- **L1 — Exact Response Cache:** Hash of the normalized request payload (`messages`, `model`, `prompt_version`, `params`, `tenant`, `acl`, `kb_version`). Zero model compute on hit, $100\%$ savings, zero false-positive risk—but low hit rate on open-ended natural language.
- **L2 — Semantic Cache:** Embeds the user query and searches a vector index for a previously answered query with cosine similarity $\ge \tau$ (typically $\tau \in [0.92, 0.97]$) scoped strictly to the same tenant, ACL, model, and KB version. Delivers $100\%$ LLM savings on paraphrased queries, but introduces **false-positive risk** (e.g., *"cancel my order"* vs. *"don't cancel my order"*).
- **L3 — Provider Prompt / Prefix Caching:** Reuses the Transformer's precomputed **KV cache** across requests that share a byte-identical prefix. Unlike L1/L2, it runs every unique user query through decode, cutting **input prefill cost by $50\text{--}90\%$** and significantly reducing **TTFT** for long-context prompts, RAG, and multi-turn agents.

Below the model, production apps also cache **embeddings**, **retrieval results**, **rerank scores**, and **tool outputs**.

## 2. First-Principles Mechanics & Math

### L1 & L2 Economics (Expected Value of Caching)

Caching is only net-positive when savings outweigh lookup overhead and error cost:

$$\text{EV}_{\text{cache}} = h \cdot C_{\text{call}} - C_{\text{lookup}} - (h \cdot p_{\text{false}}) \cdot C_{\text{wrong}}$$

where:
- $h \in [0, 1]$ is the cache hit rate,
- $C_{\text{call}}$ is the full LLM call cost,
- $C_{\text{lookup}}$ is hashing/embedding/vector-query cost per request,
- $p_{\text{false}}$ is the semantic false-positive rate given threshold $\tau$,
- $C_{\text{wrong}}$ is the business/support/safety cost of serving a mismatched answer.

For **L1 exact caching**, $p_{\text{false}} = 0$ and $C_{\text{lookup}} \approx 0$. For **L2 semantic caching**, lowering $\tau$ raises $h$ but increases $p_{\text{false}}$ super-linearly; if $C_{\text{wrong}}$ is high (financial/legal/state-changing queries), even $p_{\text{false}} = 0.01$ can make $\text{EV}_{\text{cache}} < 0$.

### L3 Prefix Caching & KV-Cache Mechanics

During LLM prefill of a prompt of length $N = N_{\text{prefix}} + N_{\text{suffix}}$, attention computes keys and values $\mathbf{K}, \mathbf{V} \in \mathbb{R}^{N \times d}$ across all layers in $O(N^2)$ attention FLOPs (or $O(N)$ linear projection FLOPs). Because causal attention is lower-triangular, tokens in the prefix $[1 \dots N_{\text{prefix}}]$ depend **only** on earlier prefix tokens, never on the suffix $[N_{\text{prefix}}+1 \dots N]$.

If the first $N_{\text{prefix}}$ tokens are **byte-identical** (token-ID-identical), the serving engine loads the cached KV blocks from HBM/host DRAM and computes prefill only over $N_{\text{suffix}}$:

$$C_{\text{input}} = \frac{N_{\text{uncached}} \cdot P_{\text{in}} + N_{\text{cached}} \cdot (P_{\text{in}} \cdot \alpha_{\text{read}}) + N_{\text{write}} \cdot (P_{\text{in}} \cdot \alpha_{\text{write}})}{10^6}$$

Hosted providers implement L3 prefix caching with distinct API contracts and billing rules (while self-hosted engines like vLLM APC and SGLang RadixAttention manage block-level KV reuse directly; see [Serving Engines, PagedAttention & Batching](../12-inference-serving-and-ai-infra/02-serving-engines-paged-attention-and-batching.md)):

| Provider / Mechanism | Activation & Granularity | Write Premium ($\alpha_{\text{write}}$) | Read Discount ($\alpha_{\text{read}}$) | TTL / Best Fit |
|---|---|---|---|---|
| **OpenAI Automatic Prefix Caching** | Automatic once prompt $\ge \mathbf{1{,}024}$ tokens; matches in **$128$-token increments** | **$1.0\times$** (no write fee) | $0.10\times\text{--}0.50\times$ (50–90% off by model) | Ephemeral (~5–10 min inactivity, up to 1 hr); zero-config system/tool prefixes |
| **Anthropic Explicit `cache_control`** | Opt-in `{"type": "ephemeral"}` breakpoints (up to 4 across tools/system/messages; $\ge 1{,}024\text{–}2{,}048+$ tok min) | **$1.25\times$** (5-min) or **$2.0\times$** (1-hr) | **$0.10\times$** (90% off) | 5-min or 1-hr TTL; breaks even after 1–2 reads |
| **Google Gemini Context Caching** | **Implicit** automatic prefix reuse + **explicit** `CachedContent` object with pinned TTL | Storage fee per token-hour (explicit) / $1.0\times$ (implicit) | **$0.10\times\text{--}0.25\times$** (75–90% off) | Configurable explicit TTL; massive static repos, docs, or video/audio |

**Prefix Ordering Rule (Static $\to$ Volatile):** Any single changed token at index $j$ invalidates the KV cache for **all tokens $\ge j$**. Therefore, prompts must be strictly ordered:

```text
[1. System Instructions]       <- Static (never changes per release)
[2. Tool Schemas (sorted)]     <- Static
[3. Few-Shot Examples]         <- Static
[4. Shared / Static Docs]      <- Semi-static
[5. Conversation History]      <- Append-only across turns
[6. Current Query + Fresh RAG] <- Volatile (always last!)
```

### Tenant & ACL Isolation Invariant

For any multi-tenant or permissioned RAG system, cache lookup **must** enforce:

$$\text{Match}(q, \text{entry}) \implies \text{entry.tenant} = u.\text{tenant} \;\land\; \text{entry.acl\_fp} = \text{ACL}(u) \;\land\; \text{entry.kb\_v} = V_{\text{kb}}$$

Failing to include `acl_fingerprint` or `tenant_id` in the L1 key or L2 pre-filter causes **cross-tenant data leaks** (SEV1 security incident).

## 3. Worked Numerical Example

Consider a RAG coding assistant handling $100{,}000$ requests/day with:
- System prompt + tools + static repo map: $N_{\text{prefix}} = 8{,}000$ tokens
- Dynamic retrieved chunks + query: $N_{\text{suffix}} = 1{,}500$ tokens
- Output: $N_{\text{out}} = 400$ tokens
- Illustrative prices: $P_{\text{in}} = \$3.00 / 1\text{M}$, $P_{\text{cached\_read}} = \$0.30 / 1\text{M}$ ($90\%$ off), $P_{\text{out}} = \$15.00 / 1\text{M}$
- Observed hit rates: L1 exact $= 5\%$, L2 semantic $= 15\%$ (of remaining), L3 prefix cache read hit rate $= 85\%$ on calls reaching the LLM.

1. **Baseline (No Caching):**
   $$C_{\text{base}} = \frac{9{,}500 \times 3.00 + 400 \times 15.00}{10^6} = \frac{28{,}500 + 6{,}000}{10^6} = \$0.0345/\text{req}$$
   Daily cost $= 100{,}000 \times \$0.0345 = \$3{,}450/\text{day}$.

2. **With L1 ($5\%$) + L2 ($15\%$ of remaining $95\% = 14.25\%$, total response cache $= 19.25\%$):**
   Only $80{,}750$ requests/day reach the LLM.
   Suppose L2 has $p_{\text{false}} = 0.005$ ($0.5\%$ bad semantic hits) at $C_{\text{wrong}} = \$1.00$ support cost per mistake, and $C_{\text{lookup}} = \$0.0001$:
   $$\text{Daily L2 error + lookup cost} = 14{,}250 \times 0.005 \times 1.00 + 95{,}000 \times 0.0001 = \$71.25 + \$9.50 = \$80.75/\text{day}$$

3. **Adding L3 Prefix Caching ($85\%$ prefix hit on the $80{,}750$ LLM calls):**
   - On prefix hit ($85\%$): input cost $= (1{,}500 \times 3.00 + 8{,}000 \times 0.30)/10^6 = \$0.0069$; plus output $\$0.0060 \implies \$0.0129/\text{req}$.
   - On prefix miss ($15\%$, ignoring minor write premium): $\$0.0345/\text{req}$.
   - Weighted LLM cost $= 0.85(0.0129) + 0.15(0.0345) = \$0.01614/\text{req}$.
   - Total daily LLM cost $= 80{,}750 \times \$0.01614 = \$1{,}303.31/\text{day}$.
   - Net daily total $= \$1{,}303.31 + \$80.75 = \$1{,}384.06/\text{day}$ (**$59.9\%$ total savings**, saving $\$62{,}000/\text{month}$).

Notice: if someone accidentally injects `timestamp = datetime.now()` at line 1 of the system prompt, L3 drops from $85\%$ to **$0\%$**, adding **$\$1{,}482/\text{day}$** back onto the invoice overnight.

## 4. Minimal Code Pattern

```python
from __future__ import annotations

import asyncio
import hashlib
import json
import re
from typing import Any


NEGATION_OR_VOLATILE = re.compile(r"\b(not|don't|never|no|cancel|today|now|my|balance|order)\b", re.I)


def build_exact_key(model: str, prompt_v: str, kb_v: str, tenant: str,
                    acl_fp: str, messages: list[dict], params: dict) -> str:
    normalized = [
        {"role": m["role"], "content": " ".join(m["content"].split())}
        for m in messages
    ]
    payload = {
        "v": 1,
        "model": model,
        "prompt_v": prompt_v,
        "kb_v": kb_v,
        "tenant": tenant,
        "acl": acl_fp,
        "messages": normalized,
        "params": {k: params.get(k) for k in ("temperature", "max_tokens", "tools")},
    }
    digest = hashlib.sha256(json.dumps(payload, sort_keys=True).encode()).hexdigest()
    return f"llm:exact:{digest}"


class SingleFlight:
    """Coalesces concurrent identical cache misses into one upstream LLM call."""
    def __init__(self) -> None:
        self._inflight: dict[str, asyncio.Future[Any]] = {}

    async def do(self, key: str, fn):
        if key in self._inflight:
            return await self._inflight[key]
        fut = asyncio.get_running_loop().create_future()
        self._inflight[key] = fut
        try:
            res = await fn()
            fut.set_result(res)
            return res
        except Exception as exc:
            fut.set_exception(exc)
            raise
        finally:
            self._inflight.pop(key, None)


async def cached_answer(req, user, exact_store, vec_cache, embed_fn, llm_fn, sf: SingleFlight):
    exact_key = build_exact_key(
        req.model, req.prompt_v, req.kb_v, user.tenant, user.acl_fp, req.messages, req.params
    )
    if hit := await exact_store.get(exact_key):
        return {**hit, "cache": "exact"}

    # L2 Semantic cache: skip if personalized/negated/volatile query
    if not NEGATION_OR_VOLATILE.search(req.query_text):
        q_vec = await embed_fn(req.query_text)
        hits = await vec_cache.search(
            q_vec, k=1,
            filters={"tenant": user.tenant, "acl": user.acl_fp, "kb_v": req.kb_v, "model": req.model},
        )
        if hits and hits[0]["score"] >= 0.95:
            return {"answer": hits[0]["answer"], "cache": "semantic"}

    async def call_with_prefix_cache():
        # Static -> Volatile layout so L3 provider prefix cache hits
        system_blocks = [
            {"type": "text", "text": req.static_system_prompt, "cache_control": {"type": "ephemeral"}},
            {"type": "text", "text": req.static_tools_doc, "cache_control": {"type": "ephemeral"}},
        ]
        # Volatile retrieval + user query placed strictly at the end
        messages = req.history + [{"role": "user", "content": f"Context:\n{req.docs}\n\nQ: {req.query_text}"}]
        resp = await llm_fn(system=system_blocks, messages=messages)
        if resp.get("valid"):  # Never cache errors or refusals
            await exact_store.set(exact_key, resp, ttl=3600)
        return resp

    return await sf.do(exact_key, call_with_prefix_cache)
```

## 5. Failure Modes, Tradeoffs & Production Reality

| Failure Mode | What Breaks First | Root Cause | Mitigation |
|---|---|---|---|
| **Missing tenant/ACL in cache key** | Cross-tenant data leak (SEV1) | Key hashes only `query` or `messages`, omitting permissions | Scope every L1 key & L2 pre-filter by `(tenant, acl_fingerprint, kb_version)` |
| **Semantic false positive** | Wrong policy/negated answer served | Low similarity threshold $\tau$ (e.g., $0.85$) misses negations or entities | Set $\tau \ge 0.95$, bypass L2 on negations/user-specific entities, restrict to FAQs |
| **Prefix cache invalidation** | Input bill jumps $4\text{--}10\times$; TTFT spikes | Timestamp, `request_id`, unsorted JSON keys, or RAG docs placed before system prompt | Enforce **Static $\to$ Volatile** ordering, sort tool schemas deterministically, monitor `cache_read_tokens / total_input_tokens` |
| **Cache stampede** | Simultaneous 429 burst on hot FAQ miss | 500 users ask the same trending question before L1 is populated | Wrap miss path in **single-flight request coalescing** (`asyncio.Future` or Redis lock) |
| **Stale answers after doc edit** | Users see outdated prices/policies | Fixed TTL outlives knowledge-base update | Include `kb_version` in key + event-driven purge by `source_doc_ids` on update/delete |
| **Caching errors or refusals** | Transient refusal or malformed JSON served repeatedly | Response written to L1/L2 without checking validation/status | Cache **only** validated, non-refusal, non-truncated completions |

## 6. Interview Angles

**Q1 (Easy): How do exact caching, semantic caching, and provider prompt caching differ in what they reuse and what they save?**
- **Answer:** **Exact caching** reuses the full completion for byte/normalized-identical requests ($100\%$ LLM savings, zero error risk, low hit rate on free text). **Semantic caching** reuses the full completion for embedding-similar queries ($\ge \tau$, $100\%$ savings on hits, but risks false positives on subtle wording differences). **Provider prompt/prefix caching** reuses the Transformer's KV cache for identical leading token prefixes—it still runs generation for each unique query, saving $50\text{--}90\%$ of input token cost and cutting TTFT.
- **Cross-questions to expect:** *Which layer should you implement first in a RAG app?* (Provider prompt caching + exact caching first—they require zero semantic tuning and preserve correctness; add semantic caching later only on vetted, non-personalized intents.)
- **Trap:** Assuming semantic caching works well for multi-turn personalized assistants ("What is my order status?")—user-specific context makes cross-user semantic hits both wrong and a security breach.

**Q2 (Medium): Your team enabled Anthropic/OpenAI prompt caching on a 6,000-token RAG system prompt, yet `cache_read_input_tokens` stays near zero. List the 4 most likely bugs.**
- **Answer:** (1) A dynamic token (current timestamp, UUID `request_id`, user's name) was injected at the top of the system prompt, breaking byte-identity from index $0$. (2) Tool definitions or JSON schemas are serialized from an unordered dict/set, changing token order across requests. (3) Retrieved RAG chunks were placed *before* static few-shot examples or system rules. (4) Requests are load-balanced across multiple providers or model snapshots mid-conversation, preventing prefix affinity.
- **Cross-questions to expect:** *What is sticky routing and why does it matter here?* (Hashing `conversation_id` to consistently hit the same provider/region/vLLM worker so prefix KV blocks remain warm in memory.)
- **Trap:** Putting `cache_control` breakpoints *after* dynamic retrieved documents—the prefix up to the breakpoint changes on every query, turning every call into a paid cache write with $0\%$ read hits.

**Q3 (Hard): How do you calibrate the similarity threshold $\tau$ for an L2 semantic cache, and how do you handle GDPR/right-to-erasure across all three cache layers?**
- **Answer:** To calibrate $\tau$: sample historical query pairs from production logs, have domain experts label whether pairs have the **same canonical answer** (especially testing minimal pairs with negations, dates, and SKUs), and sweep $\tau$ to plot precision vs. hit rate—choosing $\tau$ where expected value $\text{EV} = h \cdot C_{\text{call}} - C_{\text{lookup}} - h p_{\text{false}} C_{\text{wrong}}$ is maximized under a strict max false-positive ceiling (often $\tau \ge 0.95$ + entity/negation bypass). For GDPR erasure: L1 and L2 entries must store `user_id` / `tenant_id` / `source_doc_ids` metadata so deletion events purge matching exact keys and vector cache records; L3 provider KV caches are ephemeral (minutes) and non-exportable, though providers must be configured with zero-data-retention (ZDR) agreements.
- **Cross-questions to expect:** *How do you detect silent semantic cache degradation in production?* (Log cache-hit provenance and include semantic cache hits in your $1\text{--}5\%$ sampled LLM-judge evaluation and explicit feedback tracking.)
- **Trap:** Relying on cosine similarity of a general-purpose embedding model alone without checking numbers/negations—dense embeddings often assign cosine $> 0.94$ to *"enable MFA"* and *"disable MFA"*.

## 7. Takeaways & Connections

- **Layer caches intentionally:** L1 (exact) for deterministic/batch/FAQ traffic, L2 (semantic) only for vetted high-volume canonical intents with $\tau \ge 0.95$, and L3 (prefix) on every long-prompt/RAG/agent call.
- **Order prompts Static $\to$ Volatile:** System instructions $\to$ sorted tools $\to$ few-shot examples $\to$ conversation history $\to$ fresh retrieval & user message.
- **Security lives in the key:** Always include `tenant_id`, `acl_fingerprint`, `kb_version`, `prompt_version`, and `model` in L1/L2 lookup filters.
- **Protect the miss path:** Coalesce concurrent misses with single-flight, cache only validated completions, and invalidate via key versioning + document-change events.

**Next & Related:**
- [AI Application Architecture & Gateway Pattern](01-ai-application-architecture-and-gateway.md)
- [Cost Modeling, Model Routing & Cascades](03-cost-modeling-model-routing-and-cascades.md)
- [Inference Physics (Prefill, Decode & Roofline)](../12-inference-serving-and-ai-infra/01-inference-physics-prefill-decode-and-roofline.md)
- [Serving Engines, PagedAttention & Batching](../12-inference-serving-and-ai-infra/02-serving-engines-paged-attention-and-batching.md)
- [RAG Architecture & When to Use It](../05-rag-systems/01-rag-architecture-and-when-to-use-it.md)
