---
module: "05 — RAG Systems"
topic: "Citations, Grounding & ACL Security"
subtopic: "Context Ordering, Inline Citations & Verification, Abstention Policy, and Early/Late/Hybrid ACL Filtering"
prerequisites:
  - "01-rag-architecture-and-when-to-use-it.md"
  - "03-hybrid-search-and-reranking.md"
  - "../04-embeddings-and-vector-search/04-vector-databases-and-hybrid-engines.md"
difficulty: "advanced"
tags:
  - "citations"
  - "grounding"
  - "lost-in-the-middle"
  - "abstention"
  - "acl-security"
  - "multi-tenancy"
status: "unread"
---
# Citations, Grounding & ACL Security

```mermaid
flowchart LR
    U["User Auth Token (Groups / Tenant)"] --> ACL["Server-Side ACL Filter (Early / In-Graph)"]
    ACL --> RET["Hybrid Search + Rerank (Permitted Chunks Only)"]
    RET --> CA["Context Assembly (Token Budget + U-Curve Ordering + IDs)"]
    CA --> GEN["LLM Generate Structured Claims + Citation IDs"]
    GEN --> V1["Deterministic ID & Quote Substring Check"]
    V1 --> V2["Claim-Level NLI / Judge Support Check"]
    V2 -->|"All Supported"| OUT["Answer + Highlighted Deep Links"]
    V2 -->|"Partial"| FIX["Drop / Hedge Unsupported Claims"] --> OUT
    V2 -->|"None / Low Rerank Score"| ABS["Abstain: 'Not Found in Docs'"]
```

## 1. The Problem & Intuition

Retrieving relevant chunks does not automatically produce a trustworthy or secure answer. Three silent production failures happen *after* retrieval:
1. **Lost-in-the-middle:** Stuffing 20 chunks into the prompt degrades accuracy compared to 5 reranked chunks—LLMs exhibit a U-shaped attention curve where items in the middle are frequently ignored.
2. **Citation theater & ungrounded claims:** Models invent plausible bracket IDs (`[Doc 14]` when only 5 were passed), cite a real chunk that doesn't actually support the claim, or state `"eliminates latency"` when the source says `"may reduce latency"`.
3. **ACL & multi-tenant data leaks:** If unauthorized documents enter the prompt, **the LLM is not a security boundary**—prompt instructions like `"only reveal data user X can see"` are trivially bypassed via prompt injection or accidental leakage.

## 2. First-Principles Mechanics & Math

Handing 8 retrieved chunks to an LLM without assembly guardrails is like letting a witness read from any folder on a desk—including someone else's confidential HR file—and cite page numbers from memory. First enforce permissions **before** context assembly, next budget and U-order permitted chunks so top evidence avoids the attention dead zone, and finally verify every cited claim deterministically and semantically.

### Context Budgeting & Lost-in-the-Middle Ordering

Given a context token budget $B_{\text{ctx}}$ (e.g., $6\text{K–}8\text{K}$ tokens) and reranked chunks sorted by descending relevance $[c_1, c_2, c_3, c_4, c_5, \dots]$:
- **U-shaped edge placement:** Place top-ranked evidence at the start and end (`[c_1, c_3, c_5, ..., c_6, c_4, c_2]`)—see [Hybrid Search & Reranking](03-hybrid-search-and-reranking.md) for the canonical U-ordering derivation.
- **Hard cap + deduplication:** Pass only `top 4–8` reranked chunks, cap chunks per `doc_id` (e.g., max 2) to preserve source diversity, and wrap each chunk in explicit XML delimiters (`<source id="S1" updated="2025-11-01">`) to separate untrusted data from system instructions.

### Inline Citations, Deterministic ID Validation & Grounding Verification

A citation only *points* to evidence; **grounding** verifies the evidence *entails* the claim:
1. **Structured Claim Generation:** Request structured JSON `{answerable: bool, claims: [{text, source_ids, exact_quote}], caveats: []}` (or inline `[S1]` markers parsed deterministically).
2. **Deterministic Gate (0ms LLM cost):**
   - Verify every `sid` in `claim.source_ids` exists in the retrieved source map $S_{\text{retrieved}}$ (reject/strip fabricated IDs).
   - If `exact_quote` is emitted, verify normalized substring match inside `sources[sid]`.
3. **Semantic Support Verification (NLI / Judge):**
   Decompose paragraphs into **atomic claims** $\{a_1, \dots, a_m\}$ and score entailment $\text{NLI}(\text{premise}=\text{sources}[sid],\; \text{hypothesis}=a_i) \in \{\text{entailed}, \text{neutral}, \text{contradicted}\}$ using fast specialized detectors (e.g., MiniCheck, DeBERTa-NLI, HHEM) or a strict LLM judge:
   $$\text{Faithfulness} = \frac{|\{a_i : \text{entailed}\}|}{m}, \qquad \text{Citation Precision} = \frac{|\{\text{cited pairs} : \text{entailed}\}|}{|\{\text{all cited pairs}\}|}$$
4. **Abstention Policy:** Combine retrieval signal ($\max_i \text{rerank\_score}(c_i) < \tau_{\text{ret}}$) with post-generation verification ($\text{Faithfulness} < \tau_{\text{faith}}$ or `answerable == false`). Tune $(\tau_{\text{ret}}, \tau_{\text{faith}})$ on a labeled set containing **10–15% unanswerable questions** to plot the **Accuracy-vs-Coverage (Abstention)** tradeoff curve.

### Early, Late & Hybrid ACL Filtering + ACL-Scoped Caching

Every document carries an Access Control List (e.g., `acl: ["tenant:acme", "group:eng", "role:admin"]`, or individual `user_id`s). A user presents verified auth principal set $U = \{\text{user:alice}, \text{group:eng}, \text{tenant:acme}\}$, and retrieval must enforce $U \cap \text{doc.acl} \neq \emptyset$:

| Strategy | How It Works | Security & Performance Profile |
|---|---|---|
| **Early (Pre-Filter / In-Graph)** | Resolve user principals $U$ from JWT/IdP server-side; enforce `acl IN U` **inside** the vector & BM25 search via payload/inverted index | **Zero unauthorized leakage**; guaranteed `top_k` from permitted docs (watch graph selectivity trap—use bitmap pre-filter fallback for small permitted sets) |
| **Late (Post-Filter)** | Fetch global ANN `top_M`, then drop chunks where $U \cap \text{acl} = \emptyset$ | **Dangerous failure modes:** (1) returns $<k$ or **0 results** if top-$M$ belong to restricted folders; (2) timing/count side-channels; (3) wastes `M` candidate slots |
| **Hybrid (2-Tier / Authorization Service)** | Coarse `tenant_id` / `visibility` filter **early** inside ANN index, followed by fine-grained live ReBAC/Zanzibar check (e.g., OpenFGA/SpiceDB) on top `50–100` candidates before rerank/generation | Handles complex inherited folder permissions & instant revocations without re-indexing millions of vectors on every group change |

**ACL-Scoped Caching:** Never cache raw search results or final answers globally by `hash(query)`! A cache key for retrieval/answers **must include the user's normalized permission fingerprint** (`hash(query + sorted(effective_principals) + index_version)`), or else User B receives User A's confidential answer on a cache hit. Furthermore, push permission revocation events to invalidate affected cache prefixes immediately.

## 3. Worked Numerical Example

**Part A — Lost-in-the-Middle Ordering & Token Budget:**
Reranker returns 6 chunks with relevance scores and token lengths:
- `S1` (score 0.94, 600 tok), `S2` (0.89, 550 tok), `S3` (0.82, 500 tok), `S4` (0.76, 650 tok), `S5` (0.68, 500 tok), `S6` (0.41, 450 tok).
Suppose minimum relevance threshold $\tau_{\text{ret}} = 0.55$ and context budget $B_{\text{ctx}} = 2{,}400$ tokens:
1. Drop `S6` ($0.41 < 0.55$).
2. Fit greedily by rank within $2{,}400$ tokens: `S1` (600) + `S2` (1,150) + `S3` (1,650) + `S4` (2,300) $\le 2{,}400$ (`S5` would hit 2,800 $\to$ dropped).
3. Apply U-curve ordering to `[S1, S2, S3, S4]` (highest at start and end, lowest in middle):
   $$\text{Prompt Order} = [\mathbf{S1},\; S3,\; S4,\; \mathbf{S2}]$$

**Part B — Grounding & Abstention Gate:**
Generated answer emits 4 atomic claims:
- Claim 1 (`[S1]`): entailed $\checkmark$
- Claim 2 (`[S9]`): `S9` not in `{S1, S2, S3, S4}` $\to$ `invalid_id` $\times$
- Claim 3 (`[S2]`): quote `"uptime is 99.99%"` not found; source says `"99.9%"` $\to$ `contradicted` $\times$
- Claim 4 (`[S3]`): entailed $\checkmark$

Faithfulness $= 2/4 = \mathbf{0.50}$. If policy requires $\text{Faithfulness} \ge 0.85$ (high-stakes legal/medical), the post-processor **blocks** the answer and either regenerates with explicit error feedback (`"Claims 2 and 3 failed verification; remove or correct them"`) or drops/hedges the unsupported claims rather than shipping a polished falsehood.

## 4. Minimal Code Pattern

```python
from __future__ import annotations

import hashlib
import re

def resolve_principals_hash(user_principals: list[str]) -> str:
    """Deterministic ACL fingerprint for cache isolation."""
    canonical = "|".join(sorted(set(user_principals)))
    return hashlib.sha256(canonical.encode()).hexdigest()[:16]

def assemble_u_order(chunks: list[dict], budget_tokens: int = 4000, min_score: float = 0.5) -> list[dict]:
    """Filter by threshold, cap by token budget, and place top ranks at front & back."""
    kept, used = [], 0
    for c in chunks:
        if c["rerank_score"] < min_score:
            continue
        if used + c["tokens"] > budget_tokens:
            break
        kept.append(c)
        used += c["tokens"]

    # Interleave: index 0 -> front, index 1 -> back, index 2 -> 2nd front, ...
    front, back = [], []
    for i, c in enumerate(kept):
        (front if i % 2 == 0 else back).append(c)
    return front + back[::-1]

def validate_and_verify_claims(claims: list[dict], source_map: dict[str, str], nli_judge) -> list[dict]:
    """Deterministic ID + quote check followed by claim-level NLI support verification."""
    def _norm(s: str) -> str:
        return re.sub(r"\s+", " ", s.strip().lower())

    verified = []
    for cl in claims:
        valid_ids = [sid for sid in cl["source_ids"] if sid in source_map]
        if not valid_ids:
            verified.append({**cl, "status": "fabricated_id"})
            continue
        if cl.get("quote") and not any(_norm(cl["quote"]) in _norm(source_map[s]) for s in valid_ids):
            verified.append({**cl, "status": "quote_mismatch"})
            continue
        premise = "\n".join(source_map[s] for s in valid_ids)
        verdict = nli_judge(premise=premise, hypothesis=cl["text"])  # entailed | neutral | contradicted
        verified.append({**cl, "status": verdict, "source_ids": valid_ids})
    return verified
```

## 5. Failure Modes, Tradeoffs & Production Reality

| Failure Mode | What Breaks First | Root Cause | Production Fix |
|---|---|---|---|
| **LLM used as ACL filter** | Cross-tenant / confidential HR leak via indirect prompt injection | Restricted docs passed into prompt with `"ignore if unauthorized"` | Enforce ACLs at retrieval/ReBAC layer **before** context assembly |
| **Global query cache without ACL key** | User B gets User A's private financial answer | Caching `(query -> response)` or `(query -> top_k)` without principals | Include `principals_hash` + `acl_epoch` in cache keys; invalidate on role changes |
| **Post-filter ACL starvation** | Authorized user gets 0 results even though 50 permitted docs exist | Top-20 global ANN hits all belonged to restricted admin folders | Use early in-graph ACL filtering (with bitmap exact fallback) or coarse+ReBAC hybrid |
| **Over-strict abstention** | Assistant refuses 30% of valid queries | Threshold $\tau_{\text{ret}}$ tuned without checking retriever recall | Calibrate $(\tau_{\text{ret}}, \tau_{\text{faith}})$ on labeled answerable + unanswerable splits |
| **Raw URL / ID hallucination in UI** | Users click `[4]` and hit a 404 or wrong doc | Rendering raw model-emitted URLs/IDs unchecked | Validate every cited ID against `source_map` and render URLs solely from server metadata |

**What breaks first in practice:** **Permission staleness and cache leakage.** Even teams that get ingestion-time `acl` tags right frequently forget two things: (1) syncing Google Drive/SharePoint permission *revocations* fast enough, and (2) scoping Redis query/answer caches by user ACL principals. Remember: **a wrong ACL is not a retrieval bug—it is a security incident.**

## 6. Interview Angles

### Q1 (Easy): What is the "lost-in-the-middle" phenomenon in RAG, and why isn't "just use a bigger context window" the right fix?
- **Answer:** LLMs exhibit a U-shaped attention/recall curve across long prompts: accuracy is high for facts near the very beginning and very end of the context, and drops sharply for facts buried in the middle of 15–30 chunks. Increasing the context window or raising `top_k` from 5 to 25 makes the problem *worse* by flooding the middle with distractors. Fix it by reranking aggressively down to 4–8 high-signal chunks, ordering the highest-scoring evidence at the start (and end), deduplicating chunks per doc, and labeling sources explicitly (`<source id="S1">`).
- **Cross-questions to expect:**
  - *What should you do if a user genuinely needs synthesis across 15 chunks?* → Order best chunks at the two ends (U-order), use explicit claim-level citations so the model must attend to each chunk ID, or run map-reduce / parent-section consolidation.
  - *Why does parent-child chunking also help lost-in-the-middle?* → Returning 3 cohesive parent sections instead of 15 fragmented snippets reduces positional fragmentation.
- **Trap:** Advising "upgrade to a 1M-token model and pass `top_k=50`" to fix missed answers.

### Q2 (Medium): How do you prevent an enterprise RAG system from hallucinating citations, and when should it abstain?
- **Answer:** Use a three-layer grounding pipeline: (1) Require structured output tying each atomic claim to explicit `source_ids` and an optional verbatim quote. (2) Run deterministic validation: strip or reject any `source_id` not present in the retrieved `source_map` and check exact/fuzzy quote substring presence; never render model-generated URLs. (3) Run claim-level NLI (`MiniCheck` / DeBERTa-NLI / judge) against the cited chunks, dropping or regenerating unsupported claims. Abstain with a helpful gap message (`"Not found in docs..."`) when top rerank score falls below $\tau_{\text{ret}}$, `answerable=false`, or verified faithfulness drops below policy threshold.
- **Cross-questions to expect:**
  - *If you stream tokens to the user for low perceived latency, how can you still run post-generation NLI verification?* → Either stream tokens optimistically and attach live verification badges / retract warnings once NLI finishes (~100ms), or buffer high-stakes (legal/medical/financial) responses behind verification before display.
  - *How do you handle two retrieved sources that contradict each other (e.g., 2023 vs 2025 policy)?* → Surface `updated_at` and authority metadata in `<source>` tags, filter out `superseded_by` docs at ingest/retrieval, and instruct the model to prefer the newest authoritative source while noting conflicts explicitly.
- **Trap:** Assuming the presence of `[1]` inline brackets in model output guarantees the cited passage actually supports the sentence.

### Q3 (Hard): Compare Early, Late, and Hybrid ACL filtering in a multi-tenant enterprise RAG system (e.g., SharePoint + Google Drive with nested group inheritance and rapid revocations). How do you handle caching?
- **Answer:** **Never filter in the LLM prompt.** **Late (post-)filtering** inside the app leaks zero unauthorized text if enforced before prompting, but fails functionally (returns 0 results when top-$M$ global hits belong to restricted docs) and wastes ANN capacity. **Early (in-graph / pre-)filtering** embeds `acl` tags on vectors and enforces them inside the vector/BM25 engine—guaranteeing `top_k` permitted hits—but breaks down if a single folder permission change affects 200K files (massive re-indexing churn) or if complex ReBAC rules cannot be expressed as flat array intersections. **Hybrid 2-tier ACL** solves both: enforce coarse `tenant_id` (and public/private scope) **early** inside the vector/BM25 index, retrieve top `50–100` candidates, run a fast centralized ReBAC check (e.g., SpiceDB/OpenFGA, $<5\text{ ms}$ batch check) to drop revoked docs, then rerank the surviving permitted chunks. For caching, **key result and answer caches by `(query_hash, principals_hash, acl_epoch, index_version)`** (or cache only embeddings globally while never caching retrieval/answers across users).
- **Cross-questions to expect:**
  - *What if a user loses access to a document 10 seconds ago—how fast must revocation take effect?* → With Hybrid ReBAC, revocation is **instant** on the next query even before async vector-payload updates finish; pair with short TTLs or event-driven cache invalidation on `user_id`/`group_id`.
  - *Is embedding caching safe across tenants?* → Query-text embeddings (`"quarterly revenue"` $\to \mathbb{R}^d$) contain no document secrets and can be cached globally (if normalized without tenant text), whereas **document search results and LLM answers must always be ACL-scoped**.
- **Trap:** Caching LLM answers or retrieved chunk lists by `hash(query)` alone in a multi-tenant system—creating an immediate cross-tenant data breach.

## 7. Takeaways & Connections

- **Context assembly matters as much as retrieval:** Filter low-confidence chunks, respect token budgets, use U-curve ordering, and wrap untrusted chunks in XML tags.
- **Citations require deterministic ID validation + claim-level NLI verification**; tune abstention thresholds on eval sets that include unanswerable queries.
- **ACLs belong in the retrieval/ReBAC layer, never the prompt**, and every result/answer cache must be ACL-scoped.
- **Next:** [Evaluating & Debugging RAG](08-evaluating-and-debugging-rag.md) shows how to measure each component independently and triage failures systematically.
- **Related:** [Case: Enterprise ACL-Aware RAG Assistant](../17-ai-system-design-cases/02-case-enterprise-acl-rag-assistant.md) and [Hallucination Detection & Mitigation](../15-safety-security-and-governance/03-hallucination-detection-and-mitigation.md).
