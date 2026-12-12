---
module: "17 — AI System Design Cases"
topic: "AI System Design Cases"
subtopic: "Enterprise ACL-Aware RAG Assistant"
prerequisites: ["05-rag-systems/03-hybrid-search-and-reranking", "05-rag-systems/07-citations-grounding-and-acl-security", "04-embeddings-and-vector-search/04-vector-databases-and-hybrid-engines"]
difficulty: advanced
tags: ["system-design", "rag", "enterprise-search", "acl", "hybrid-search", "citations", "case-study"]
status: unread
---
# Case: Enterprise ACL-Aware RAG Assistant

**Interview Prompt:** *Design an internal enterprise knowledge assistant for a 30,000-employee company covering 20M documents (~200M chunks) across Confluence, Google Drive, Slack, Jira, and SharePoint. Answers must cite verifiable sources and strictly enforce document-level permissions (ACLs) with a 5-minute revocation SLO.*

```mermaid
flowchart LR
    subgraph Ingestion["Ingestion & ACL Sync Plane"]
        SRC["Sources<br/>(Drive · Confluence · Slack · Jira)"] --> CON["Connectors<br/>(Webhooks + Nightly Diff)"]
        CON --> PARSE["Layout Parser & OCR<br/>(PDFs · Tables · Threads)"]
        PARSE --> CHUNK["Contextual Chunking<br/>+ Content-Hash Dedup"]
        CHUNK --> EMB["Embedding Worker<br/>(1024-d Dense + Sparse)"]
        EMB --> IDX[("Hybrid Index<br/>(SQ8 HNSW + BM25 + Doc IDs)")]
        CON --> ACLS["ACL Mutation Stream<br/>(5-min Revocation SLO)"]
        ACLS --> ACLDB[("Decoupled ACL Store<br/>(Doc -> Principal Bitmaps)")]
    end

    subgraph Query["Online Query & Verification Plane"]
        U["Employee Query<br/>(SSO OIDC Token)"] --> GW["AI Gateway<br/>(Auth · Rate Limit · Trace)"]
        GW --> IDP["IdP Group Resolver<br/>(User -> Effective Principals, 3m TTL)"]
        IDP --> CACHE{"ACL-Keyed<br/>Semantic Cache"}
        CACHE -->|"Hit"| OUT["Answer + Citations"]
        CACHE -->|"Miss"| REW["Query Rewrite<br/>(Multi-turn + HyDE/Sub-queries)"]
        REW --> RET["Early-Filter Hybrid Retrieve<br/>(BM25 + Dense Top-50, RRF)"]
        ACLDB --> RET
        IDX --> RET
        RET --> RR["Cross-Encoder Rerank<br/>(Top-50 -> Top-8 + Recency Boost)"]
        RR --> LATE["Sensitive-Source Re-Check<br/>(Live Source ACL API for HR/Legal)"]
        LATE --> GEN["Grounded LLM Generation<br/>(Numbered Inline Citations)"]
        GEN --> VER["Citation & NLI Verifier<br/>(Drop Unsupported Claims)"]
        VER --> OUT
    end
```

## 1. The Problem & Intuition

An enterprise RAG system is **not** a vector database wrapped in a prompt; it is a **multi-source permissions enforcement engine** paired with precision retrieval. If a sales representative asks *"What is our Q4 M&A acquisition plan or VP compensation band?"* and the retriever surfaces one restricted Google Doc chunk in the context window, the LLM will faithfully summarize confidential data. In enterprise deployments, a single permission leak kills the product immediately.

### Clarifying Questions & Target Requirements

| Dimension | Agreed Scope & Target | Architectural Implication |
|---|---|---|
| **Corpus & Ingestion** | 20M docs (~200M chunks); 100k doc updates/day; 500k ACL updates/day | Content-hash chunk dedup; incremental webhooks + nightly reconciliation |
| **Freshness SLO** | Content edits searchable $\le 15\text{ min}$; **ACL revocations enforced $\le 5\text{ min}$** | Decouple fast-changing ACL mappings from slow vector index rebuilds |
| **Security Invariant** | **Zero** unauthorized documents retrieved, cited, or leaked via cache | Filter inside retrieval query; key caches by ACL hash; CI leak tests |
| **Scale & Load** | 30,000 employees; 200k queries/day; peak ~20–25 QPS (Monday morning spike) | Replicated sharded hybrid engine + model routing + prefix cache |
| **Latency SLO** | TTFT $< 1.5\text{ s}$; $p_{95}$ full answer $< 4.0\text{ s}$ | Streaming output, parallel retrieval/ACL checks, small query rewriter |
| **Quality Bar** | $\ge 85\%$ answer correctness; $\ge 95\%$ citation precision; explicit abstention | Hybrid BM25+dense, cross-encoder rerank, NLI citation verification |

### Why the Simplest Baseline Fails
A naive baseline (embed chunks into a vector DB, retrieve top-8, post-filter by `user_id`, pass to a frontier LLM) fails on four fronts:
1. **Recall Collapse:** If an employee has access to only $2\%$ of the 20M docs and post-filtering runs after top-50 vector search, most queries return $0$ surviving chunks.
2. **Stale ACL Re-indexing Trap:** Writing `acl_groups` directly into immutable Lucene/HNSW vector payloads means changing permissions on a top-level Drive folder with 100,000 files triggers 100,000 expensive vector updates, blowing past the 5-minute revocation SLO.
3. **Cache Poisoning / Cross-User Leaks:** A global semantic cache (`query -> answer`) leaks restricted CEO memos retrieved by User A to Intern B.
4. **Corpus Noise:** Thousands of casual Slack threads outvote one canonical HR policy PDF unless source authority and recency are explicitly modeled.

---

## 2. First-Principles Mechanics & Math

### Bottleneck 1: Permission-Aware Retrieval (Early vs. Late vs. Hybrid Binding)

Consider a corpus where an average employee can access fraction $\sigma \in (0, 1]$ of chunks. If we perform **late binding (post-filtering)** by retrieving top-$k$ unfiltered candidates and discarding unauthorized ones, the expected surviving candidates is $k \cdot \sigma$, and the probability of returning **zero results** (complete search failure) is:

$$\mathbb{P}(\text{0 results}) = (1 - \sigma)^k$$

For $\sigma = 0.02$ (restricted engineer) and $k = 50$, $\mathbb{P}(\text{0 results}) = 0.98^{50} \approx \mathbf{36.4\%}$ — more than a third of queries return empty context!

Conversely, naive **early binding (pre-filtering)** inside HNSW graphs introduces **graph connectivity collapse**: when $98\%$ of visited graph neighbors fail the ACL predicate, greedy HNSW traversal stalls in disconnected islands and recall plummets.

| Strategy | Mechanics | Latency & Scale | Freshness Risk | Verdict |
|---|---|---|---|---|
| **Late-Binding (Post-filter)** | Retrieve top-$k$ global -> filter via source API | High recall loss when $\sigma < 0.1$; huge API fan-out | Zero (always live) | **Unusable alone** |
| **Early-Binding (In-index)** | Push `acl_principals` filter into query execution | Sub-100ms; preserves recall with filtered-HNSW / pre-scan fallback | Depends on ACL sync lag | **Core mechanism** |
| **Hybrid (Recommended)** | Early-binding in-index filter + live source check on top-8 `restricted` hits | Sub-120ms (8 API checks in parallel) | Zero leaks on sensitive docs | **Production standard** |

**Solving the Three Hard ACL Sub-Problems:**
1. **Filtered-HNSW Collapse Fallback:** Engines like Vespa, Qdrant, or OpenSearch monitor filter selectivity $\hat{\sigma}$. When $\hat{\sigma} \ge 0.05$, use ACORN / filter-aware HNSW traversal; when $\hat{\sigma} < 0.05$, automatically switch to an **exact brute-force vector scan over the matching inverted-index roaring bitmap** (scanning 50k `int8` vectors takes $<5\text{ ms}$!).
2. **Decoupled ACL Store for 5-Minute Revocation:** Never embed `acl_groups` inside vector index segments that require segment merges. Store a compact `doc_id -> acl_bitmap` side-car (or parent-join table in Vespa/OpenSearch, or Redis bitset) updated in-memory via the ACL mutation stream in seconds, while vectors stay immutable.
3. **Group Explosion & Drive Inheritance:** Flatten nested Okta/Active Directory groups at the IdP resolver into an effective principal set $P(u) = \{u, g_1, g_2, \dots\}$ cached for 3 minutes. For Google Drive folder trees, materialize inherited ACLs at the folder-node level or propagate asynchronously to child doc bitmaps.

### Bottleneck 2: Hybrid Retrieval, Contextual Chunking & Authority Ranking

Dense embeddings capture semantic paraphrases (*"PTO rollover policy"* $\leftrightarrow$ *"unused vacation carry-over"*), whereas BM25 captures exact error codes, internal acronyms (`PROJ-4421`), and project codenames. Fuse ranked lists via **Reciprocal Rank Fusion (RRF)** without needing cross-scorer score calibration:

$$\text{Score}_{\text{RRF}}(d) = \sum_{m \in \{\text{BM25}, \text{Dense}\}} \frac{w_m}{k_0 + \text{rank}_m(d)}, \qquad k_0 = 60$$

Then pass top-50 candidates to a **cross-encoder reranker** (which attends jointly over `[CLS] query [SEP] chunk [SEP]`) to produce calibrated relevance scores $s_{\text{ce}}(q, d)$, adjusted by canonical source authority and exponential time decay:

$$S_{\text{final}}(q, d) = s_{\text{ce}}(q, d) + \beta_{\text{auth}}(\text{source}_d) + \gamma \cdot e^{-\lambda \cdot \text{age}(d)}$$

This prevents a random 2022 Slack debate (`auth = -0.15`) from outranking the current 2026 Confluence Policy Runbook (`auth = +0.30`).

**Contextual Chunk Headers:** Before embedding, prepend structural provenance (`[Source: Confluence | Space: Engineering | Doc: Auth Architecture > Token Revocation | Updated: 2026-09]`) to each 400-token child chunk (and expand to its 1,000-token parent section during LLM assembly).

### Bottleneck 3: Ingestion Freshness, Content-Hash Deduplication & Tombstones

At 100k document edits/day across 20M docs, naive re-embedding on every minor typo wastes GPU/API budget and slows ingestion queues:
- **Content-Hash Chunk Diffing:** Split updated doc into structural chunks, compute `sha256(normalized_chunk_text + breadcrumb)`, and diff against stored chunk hashes — typically only $1$–$2$ chunks out of $20$ changed and require re-embedding.
- **Tombstone Deletes:** Webhook deletion events immediately write `deleted = true` into the fast ACL side-car (blocking retrieval in $<30\text{ s}$) before asynchronous vector segment compaction purges the bytes.
- **Nightly Cursor Reconciliation:** Webhooks drop packets under source outages; run an incremental watermark scan nightly per connector to guarantee eventual consistency.

---

## 3. Worked Numerical Example

**Corpus & Index Sizing (20M Docs $\approx$ 200M Chunks, $d = 1024$):**
1. **Raw Float32 Vectors (Uncompressed Baseline):**
   $$200\times 10^6 \times 1024 \times 4\text{ B} = \mathbf{819.2\text{ GB}}$$
   Plus HNSW graph ($M=16 \implies 32 \times 4\text{ B} = 128\text{ B/vec} = 25.6\text{ GB}$) + BM25 + metadata ($\sim 160\text{ GB}$) $\implies \sim 1.0\text{ TB/replica}$, or **$\sim 3.0\text{ TB}$ RAM** for 3 HA replicas.
2. **Optimized `int8` Scalar Quantization + HNSW:**
   - Vectors ($1\text{ B/dim}$): $200\times 10^6 \times 1024 \times 1\text{ B} = 204.8\text{ GB}$
   - HNSW graph + roaring ACL bitsets + BM25 postings + chunk text lookup pointers: $\sim 185\text{ GB}$
   - Total per replica $\approx 390\text{ GB}$ (stored across 8 shards $\times$ 64 GB RAM nodes = 512 GB/replica, leaving headroom for segments and OS page cache). With 2 replicas for QPS + HA: **16 $\times$ 64 GB RAM nodes (~1 TB cluster RAM)**; chunk full text lives on NVMe SSDs ($200\text{M} \times 1.5\text{ KB} = 300\text{ GB}$). (Even leaner: binary quantization $128\text{ B/vec} = 25.6\text{ GB}$ RAM + NVMe rescoring.)

**Query Throughput, Latency Budget & Daily Cost (200k Queries/Day):**
- **QPS:** $200{,}000 / 86{,}400 = 2.31\text{ avg QPS}$; assuming $80\%$ of queries occur in an 8-hour workday with a $3\times$ Monday burst $\implies \text{Peak QPS} \approx \frac{200{,}000 \times 0.8}{28{,}800} \times 3 \approx \mathbf{17\text{ QPS}}$ (size for 25 QPS).
- **TTFT Latency Budget:**
  - Gateway + OIDC + cached IdP principal lookup: $15\text{ ms}$
  - Query rewrite (small 8B model, skipped if single-turn self-contained): $110\text{ ms}$
  - Query embedding + ACL-filtered hybrid search (8 shards parallel): $65\text{ ms}$
  - Cross-encoder rerank (50 chunks -> 8 chunks on L4 GPU): $85\text{ ms}$
  - Live source ACL check on top-8 (only triggered if any hit is `tier=restricted`, parallel): $40\text{ ms}$
  - LLM TTFT (frontier model, prompt-cached system + citation rules): $550\text{ ms}$
  - **Total TTFT $\approx 865\text{ ms}$** ($< 1.5\text{ s}$ SLO); streaming 350 output tokens at $30\text{ ms/tok}$ + streaming NLI citation tag check finishes $p_{95}$ E2E in **$\sim 2.9\text{ s}$** ($< 4.0\text{ s}$ SLO).
- **Daily Cost Breakdown:**
  - Initial backfill embedding: $200\text{M} \times 400\text{ tok} = 80\text{B tokens} \times \$0.02/1\text{M} = \mathbf{\$1{,}600\text{ one-time}}$. Daily 100k updates (20% chunk churn) $= 80\text{M tokens/day} \approx \mathbf{\$1.60/\text{day}}$.
  - Generation (200k queries/day, 15% ACL-keyed cache hit $\implies 170\text{k}$ LLM calls):
    Input $= 600\text{ cached sys} + 4{,}200\text{ context/history} = 4{,}800\text{ tok}$; Output $= 350\text{ tok}$.
    Route $65\%$ factual lookups to small tier ($\$0.25/\$1.00$ per 1M) and $35\%$ synthesis to frontier tier ($\$3.00/\$15.00$ per 1M):
    - Small tier ($110.5\text{k}$ calls): $\approx \$166/\text{day}$
    - Frontier tier ($59.5\text{k}$ calls): $59.5\text{k} \times (0.0128 + 0.00525) \approx \$1{,}074/\text{day}$
    - Total LLM + rerank/embed infra $\approx \mathbf{\$1{,}300/\text{day}}$ ($\sim \$0.0065/\text{query}$).

---

## 4. Minimal Code Pattern

Enforcing early-binding ACL filters, ACL-scoped semantic cache keys, sensitive-source live re-verification, and CI leak assertions:

```python
from __future__ import annotations

from dataclasses import dataclass
import hashlib
from typing import Protocol


@dataclass(frozen=True)
class ChunkHit:
    chunk_id: str
    doc_id: str
    source: str
    sensitivity: str  # "standard" | "restricted"
    text: str
    score: float


class IndexClient(Protocol):
    def hybrid_search(self, query_vec: list[float], query_text: str, acl_principals: list[str], top_k: int) -> list[ChunkHit]: ...


class SourceAclClient(Protocol):
    def verify_access_batch(self, user_id: str, doc_ids: list[str]) -> dict[str, bool]: ...


def build_acl_scoped_cache_key(normalized_query: str, principals: list[str]) -> str:
    """
    Never share semantic cache hits globally across users.
    Bind the cache key to the exact sorted principal bitmap/list hash
    (and skip caching entirely if user holds rare restricted groups).
    """
    acl_sig = hashlib.sha256("|".join(sorted(principals)).encode()).hexdigest()[:16]
    q_sig = hashlib.sha256(normalized_query.strip().lower().encode()).hexdigest()[:16]
    return f"rag_cache:{acl_sig}:{q_sig}"


def retrieve_with_hybrid_acl(
    user_id: str,
    principals: list[str],
    query_text: str,
    query_vec: list[float],
    index: IndexClient,
    live_acl: SourceAclClient,
    rerank_fn,
    top_n: int = 8,
) -> list[ChunkHit]:
    # 1. Early-binding: filter pushed INSIDE hybrid index scan (BM25 + SQ8 HNSW)
    candidates = index.hybrid_search(
        query_vec=query_vec,
        query_text=query_text,
        acl_principals=principals,
        top_k=50,
    )
    if not candidates:
        return []

    # 2. Cross-encoder reranking + authority/recency weighting
    reranked = rerank_fn(query_text, candidates)[: top_n * 2]

    # 3. Hybrid late-binding re-verification for high-sensitivity sources (HR/Legal/M&A)
    restricted_ids = [c.doc_id for c in reranked if c.sensitivity == "restricted"]
    allowed_map: dict[str, bool] = {}
    if restricted_ids:
        # Fail-closed on timeout/error: default False if live check fails
        allowed_map = live_acl.verify_access_batch(user_id=user_id, doc_ids=restricted_ids)

    verified = [
        c for c in reranked
        if c.sensitivity != "restricted" or allowed_map.get(c.doc_id, False)
    ]
    return verified[:top_n]


def ci_test_zero_acl_leaks(pipeline, canary_restricted_doc_id: str, unprivileged_user_id: str):
    """Mandatory CI gate: synthetic restricted docs must NEVER appear in retrieved sets or caches."""
    hits = pipeline.retrieve_for_user(
        user_id=unprivileged_user_id,
        query="exact unique canary phrase from restricted M&A memo",
    )
    leaked_ids = {h.doc_id for h in hits}
    assert canary_restricted_doc_id not in leaked_ids, f"ACL LEAK DETECTED: {canary_restricted_doc_id}"
```

---

## 5. Failure Modes, Tradeoffs & Production Reality

### Offline & Online Evaluation Plan

| Eval Layer | Dataset & Method | Concrete Metrics & Launch Gate |
|---|---|---|
| **Security & Permission CI** | 200 synthetic canary docs across Drive/Slack/Confluence + restricted test personas; tests direct search, query rewrite, & cache | **Zero leaked doc IDs** (0/200 hard release blocker); revocation latency test $<5\text{ min}$ |
| **Retrieval Component** | 500 stratified queries from logs + SME labels across departments & file types | Pre-rerank **Recall@50 $\ge 0.90$**; post-rerank **nDCG@8 $\ge 0.82$** |
| **Generation & Grounding** | Reference answers + NLI claim extractor + calibrated LLM judge | Answer correctness **$\ge 85\%$**; Citation precision **$\ge 95\%$**; Unsupported claim rate **$\le 2\%$** |
| **Online Production** | Canary 5% -> 25% -> 100% by org unit; trace user interactions | **Citation click-through rate**, **"no-answer" rate**, **query reformulation rate** (within 60s), thumbs up/down |

### Failure Modes & What Breaks First

| Failure Mode | Symptom / What Breaks First | Detection Signal | Mitigation |
|---|---|---|---|
| **Cache Cross-Tenant Leak** | User B sees User A's restricted salary/M&A summary via semantic cache | Security audit / synthetic canary test fails on cache hit | Key semantic cache by `acl_hash`; bypass semantic cache for queries hitting `restricted` docs |
| **HNSW Filter Starvation** | Users in small private groups get 0 search results despite having docs | Empty-result rate spikes specifically for low-$\sigma$ users | Engine auto-switches to inverted ACL bitmap + brute-force scan when selectivity $\hat{\sigma} < 5\%$ |
| **ACL Sync / Webhook Lag** | Fired/transferred employee retains access past 5-minute SLO | Sync watermark lag alert $>120\text{ s}$ | Decoupled in-memory ACL bitset + mandatory live source check for `restricted` sources |
| **Slack Noise Overpowers Policy** | Casual 2023 Slack jokes rank above canonical Confluence onboarding doc | Citation audit shows high Slack share on factual policy questions | Thread summarization at ingest + canonical `source` authority score + exponential recency boost |
| **Indirect Prompt Injection** | Malicious text in public Confluence page tries to exfiltrate system prompt or mislead answer | Output verifier / injection detector triggers | Treat all retrieved chunks strictly as untrusted `<document>` data; **no write tools** on this assistant |
| **Ghost / Deleted Docs** | User clicks citation link -> `404 Not Found` | Dead citation link rate / nightly reconciliation diff | Tombstone flag in fast ACL side-car on delete events; purge expired cache entries on doc hash change |

---

## 6. Interview Angles

### Q1: Why does post-filtering fail mathematically in enterprise RAG, and why isn't pre-filtering in HNSW trivially free either? [Medium]

**A:** Under post-filtering, if a user can access fraction $\sigma$ of the corpus (say $2\%$ in a 30k-person company), fetching top-50 unfiltered vectors leaves $50 \times 0.02 = 1$ expected candidate and a $(1 - 0.02)^{50} \approx 36.4\%$ chance of returning **zero results** — you lose recall on legitimate accessible documents. Conversely, naive pre-filtering inside an HNSW graph breaks greedy routing when $98\%$ of graph edges point to disallowed nodes, trapping search in local minima. The production fix is **selectivity-adaptive early filtering**: use filter-aware HNSW traversal when $\sigma$ is moderate/high, and fall back to scanning the exact vector subset inside the pre-computed ACL inverted bitmap when $\sigma$ is small.

**Cross-questions to expect:**
- *At what corpus size inside the allowed bitmap does brute-force scanning beat HNSW?* -> With `int8` vectors ($1\text{ KB}$ each), SIMD scanning $50{,}000$ vectors ($50\text{ MB}$) takes only $\sim 2$–$5\text{ ms}$ on modern CPUs, so exact scan is both faster and $100\%$ exact whenever the user's ACL bitmap matches $<50\text{k}$–$100\text{k}$ chunks.
- *What if a single top-level Drive group grants access to 10M docs, then 1 doc is revoked?* -> Maintain both an `allow_principals` list and a fast `deny_principals` / tombstone override so individual revocations don't force rewriting shared group structures.

**Trap:** Answering "just increase `top_k` from 50 to 5,000 in post-filtering." Fetching and deserializing 5,000 HNSW results per query destroys p95 latency and still leaks when one department creates 10,000 nearly identical documents that crowd out top-5000.

---

### Q2: How do you guarantee a strict 5-minute permission revocation SLO across 20M documents without rebuilding your vector index every time an Okta group changes? [Hard]

**A:** Decouple **document vectors** from **permission bindings**. Vectors and BM25 postings are bulky and expensive to mutate, whereas ACLs mutate 500k times/day (folder shares, team transfers, offboarding). Store only immutable `doc_id` / `parent_folder_id` on vector chunks, and maintain a separate fast-mutable **ACL store** (e.g., Vespa parent-child documents, OpenSearch terms-lookup / join index, or a replicated in-memory bitmap service) updated continuously from IdP and Drive/Confluence webhook streams. Simultaneously, set the IdP user-to-groups resolution cache TTL to $\le 3\text{ minutes}$ (plus push-invalidate on employee offboarding events!) and perform a live source-API verification check on the final top-8 chunks for sensitive HR/Legal/M&A repositories.

**Cross-questions to expect:**
- *What happens if a Google Drive webhook drops a permission revocation event during a network blip?* -> Every connector maintains a periodic incremental reconciliation job (e.g., every 15–30 minutes using Drive `changes.list` page tokens) plus nightly full metadata sweeps to catch dropped events.
- *What about answers already sitting in your semantic cache when access is revoked?* -> Because the semantic cache is keyed by `(acl_hash, query_hash)`, once the IdP group TTL expires or offboarding invalidates the user's `acl_hash`, the user immediately stops matching their prior cached entries; additionally, attach `doc_ids` as reverse-index tags on cache entries so doc-level revocations proactively evict affected cache keys.

**Trap:** Storing flattened `allowed_user_ids: [...]` directly as metadata inside every chunk in a managed vector DB — a single engineering org change touching 50,000 docs triggers millions of chunk upserts, creating a multi-hour ingestion backlog that violates the 5-minute SLO.

---

### Q3: Your retrieval Recall@50 is 92%, yet users complain answers cite obsolete Slack messages instead of official Confluence policies. How do you diagnose and fix it? [Medium]

**A:** This is a **ranking calibration & canonical authority** issue, not a semantic recall failure. When Slack has 100 casual messages matching keywords and Confluence has 1 policy page, dense/BM25 similarity treats all chunks equally. Fix in three steps: (1) At **ingestion**, group Slack messages into thread summaries rather than single-line fragments and stamp `doc_type` (`policy_canonical`, `runbook`, `jira_ticket`, `slack_thread`) + `updated_at`; (2) In **reranking**, apply learned source-authority priors and exponential recency decay on top of cross-encoder logits; (3) In **generation**, instruct the LLM to prefer newer canonical docs when sources conflict and explicitly surface `[Updated: YYYY-MM-DD]` in inline citations so users see provenance.

**Cross-questions to expect:**
- *Could exponential recency decay hurt evergreen architectural docs that haven't been edited in 2 years?* -> Yes! Apply strong recency decay selectively to ephemeral sources (Slack, Jira comments, meeting notes), while using mild decay or edit-verification timestamps for canonical Confluence/policy hubs.
- *How do you verify the fix didn't break non-policy lookup queries?* -> Segment your 500-query golden eval set by intent (`official_policy`, `recent_incident_debug`, `historical_decision`) and require zero regressions on all slices before rollout.

**Trap:** Increasing `top_k` passed to the LLM from 8 to 40 chunks — adding more noisy Slack chunks triggers lost-in-the-middle degradation, spikes token cost 5x, and slows TTFT.

---

### Q4: How do you safely add a Semantic Cache to save 20%–30% on LLM spend without creating a cross-employee data leak? [Easy]

**A:** Never cache purely by `cosine(embed(q)) > 0.95` across an ACL-restricted corpus. Instead, implement a two-tier cache: (1) **Global Public Cache** only for queries hitting exclusively `visibility: all_employees` sources (e.g., company holiday calendar, IT Wi-Fi FAQ), tagged with `cited_doc_ids` for webhook invalidation; (2) **ACL-Scoped Cache** keyed by `(effective_acl_hash, normalized_query_embedding)` for shared team spaces (only hits when two users share the exact same group permission set), while **disabling response caching** whenever any `restricted` document contributed to the answer. Also remember to run input PII scrubbing before hashing.

**Cross-questions to expect:**
- *If every user has slightly different personal Google Drive shares, won't `effective_acl_hash` have a near-0% hit rate?* -> Yes, if you hash *all* 500 personal doc IDs. Instead, hash only the *org/team group set* (or match against the specific `cited_doc_ids` of the cached answer and verify the requester has access to all $k$ cited docs before serving!).
- *Wait — verify that second trick: checking `has_access(user, cached_answer.cited_doc_ids)` before returning a cached answer. Is that completely safe?* -> Almost, with one subtle edge case: if User B has access to a *better/additional* doc that would change the answer (or a denial of an un-cited doc used to say "No info"), serving User A's negative result could be slightly incomplete — so only cache positive answers whose `cited_doc_ids` pass User B's ACL filter and don't depend on restricted sources.

**Trap:** Assuming an in-house vector semantic cache is safe because "the user can't see the raw chunk, only the summary." Summaries of confidential documents *are* data leaks.

---

## 7. Takeaways & Connections

- **Security lives in retrieval, not the prompt:** Enforce early-binding ACL filters inside hybrid search, decouple mutable ACL bitsets from immutable vector indices for 5-minute revocation SLAs, and re-verify sensitive hits live.
- **Hybrid + Rerank + Authority beats giant context:** Combine BM25 + quantized HNSW via RRF, cross-encode top-50 to top-8, weight canonical sources over chat noise, and verify citations via NLI.
- **Test permissions in CI:** Automate synthetic restricted-doc leak tests across retrieval, query rewriting, and semantic caching on every deploy.

### Connected Modules
- **RAG Deep Dives:** [Ingestion, Parsing & Chunking](../05-rag-systems/02-ingestion-parsing-and-chunking.md) · [Hybrid Search & Reranking](../05-rag-systems/03-hybrid-search-and-reranking.md) · [Citations, Grounding & ACL Security](../05-rag-systems/07-citations-grounding-and-acl-security.md) · [Evaluating & Debugging RAG](../05-rag-systems/08-evaluating-and-debugging-rag.md)
- **Vector Search & Caching:** [ANN Algorithms (HNSW, IVF-PQ, DiskANN)](../04-embeddings-and-vector-search/03-ann-algorithms-hnsw-ivf-diskann.md) · [Vector Databases & Hybrid Engines](../04-embeddings-and-vector-search/04-vector-databases-and-hybrid-engines.md) · [Caching Strategies for LLMs](../13-ai-architecture-and-llmops/02-caching-strategies-for-llms.md)
- **Safety:** [Prompt Injection & Jailbreaks](../15-safety-security-and-governance/01-prompt-injection-and-jailbreaks.md) · [Hallucination Detection & Mitigation](../15-safety-security-and-governance/03-hallucination-detection-and-mitigation.md)
