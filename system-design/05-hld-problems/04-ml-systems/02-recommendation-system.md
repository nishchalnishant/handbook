---
module: "System Design / HLD Problems / ML Systems"
topic: "Recommendation System"
subtopic: "Two-tower retrieval, ANN, multi-stage ranking, re-ranking and diversity, cold start"
prerequisites: ["01-ml-system-design-framework.md"]
difficulty: "advanced"
tags: ["hld", "ml-systems", "recommendation", "two-tower", "ann", "ranking", "cold-start"]
status: "unread"
---

# Recommendation System

```mermaid
flowchart LR
    REQ["Request (user_id, context)"] --> UF["User features + embedding"]
    UF --> RET["Retrieval (two-tower + ANN, 500 to 1000)"]
    POP["Popularity / fresh / graph sources"] --> RET
    RET --> PRE["Pre-ranker (light GBDT, 500 to 100)"]
    PRE --> RANK["Ranker (deep model, 100 to 20)"]
    RANK --> RE["Re-ranker (diversity, business rules)"]
    RE --> OUT["Response (20 items)"]
    IDX["ANN index (HNSW / ScaNN)"] --> RET
    ITEMS["Item tower batch job"] --> IDX
```

## 1. The Problem & Intuition

Following the framework in [lesson 01](01-ml-system-design-framework.md), the prediction target here is the probability that a user engages with an item, and the decision is which 20 of tens of millions of items to show. Scoring every item with a heavy model per request is impossible: 50M items times a 1 ms model is 50,000 seconds of compute per request. The whole architecture is a funnel that spends little on many items and a lot on few.

**Scope for the interview.** A video platform with 500M MAU, 100M DAU, 50M-item catalog (10k new items per hour), a home page of 20 items, p99 under 200 ms. Success: watch time per session up, with guardrails on diversity and creator exposure. Out of scope: search, notifications.

Why it is hard: huge candidate space versus tight latency; sparse implicit feedback (clicks are noisy, no explicit negatives); cold start for new users and new items; feedback loops that narrow what users see.

## 2. First-Principles Mechanics

### Stage 1: candidate generation (retrieval)

A **two-tower model** maps a user (history, demographics, context) to a vector `u` and an item (id, text, category, creator) to a vector `v`, both of dimension 64 to 256. Relevance is the dot product `u·v`. The key property is that the item tower runs offline: you embed all 50M items in a batch job, build an approximate nearest neighbor index, and at request time compute only `u` (one tower pass) and search the index. Retrieval cost is sublinear in catalog size, which is the entire point. For the index algorithms (HNSW, IVF-PQ, ScaNN-style) see [ANN algorithms](../../../ai-engineering/04-embeddings-and-vector-search/03-ann-algorithms-hnsw-ivf-diskann.md).

Training uses in-batch negatives: for a batch of B (user, clicked item) pairs, the other B-1 items are negatives, and the loss is softmax cross-entropy over the batch. Popular items appear as negatives more often just because they are frequent in the batch, so apply a logQ correction (subtract `log p(item)` from logits) to avoid under-recommending popular items. Hard negatives (items shown but not clicked, or ANN near-misses) improve recall at the cost of training instability if they are false negatives.

Real systems blend several retrieval sources: two-tower ANN, item-to-item co-watch lists (`people who watched X also watched Y`), a graph walk, subscriptions, and a trending list. Each source returns 100 to 300 candidates; the union is deduplicated.

### Stage 2: ranking

The ranker scores 100 to 500 candidates with rich cross features that a two-tower cannot use (user-item interaction history, whether the user already watched this creator today). Typical: a multi-task deep network (shared bottom, per-task heads) predicting click, watch-time bucket, like, share and dislike. The final score is a weighted combination: `score = p(click)^a * E[watch_time]^b * (1 - p(dislike))^c`, with weights tuned by online experiments. A light pre-ranker (GBDT or a small MLP) between retrieval and ranking trims 1000 to 100 when ranking cost is the limit.

### Stage 3: re-ranking

A greedy pass applies diversity and business rules, because the top-20 by score is typically 12 videos from one topic. **Maximal Marginal Relevance** picks items one at a time maximizing `lambda * score(i) - (1 - lambda) * max_{j in selected} sim(i, j)`. Add rules: no more than 2 videos per creator, freshness quota (at least 3 items under 24 hours old), and removal of already-watched or policy-violating items.

### Cold start

| Case | Approach |
|---|---|
| New user | Onboarding picks, geo/device/language priors, popular-in-segment list, then fast adaptation from the first 5 interactions via session-based features |
| New item | Content-based item tower (text, thumbnail, audio embeddings) so it gets a vector without interactions; an exploration quota so 1 to 2% of impressions go to items with under 1000 views, using bandit logic (Thompson sampling) |
| New creator | Inherit creator-level embedding and prior CTR |

### Training data and labels

Positives are watches over a threshold (e.g. over 30 seconds or over 50% completion), not raw clicks, because clickbait gets clicks. Negatives are impressions without engagement. Logged impressions carry position, so train with position as a feature (set to a default at serving) or debias with inverse propensity weights; otherwise the model learns that position 1 items are good.

## 3. Worked Numerical / Trace Example

**Capacity.** 100M DAU, 10 home loads per day, 1 B requests/day, mean 11.6k QPS, peak 35k QPS.

- Item embeddings: 50M items x 128 dims x 4 bytes = 25.6 GB raw. With product quantization to 32 bytes/vector: 1.6 GB, plus HNSW graph overhead (about 32 neighbors x 4 bytes = 128 bytes/vector, 6.4 GB). A single 16 GB-RAM replica holds the lot; shard into 4 only for QPS. At 35k QPS and roughly 1.5 ms per ANN query on a core, you need 52 cores, so 8 nodes of 16 cores with headroom.
- User embeddings: 500M x 128 x 4 B = 256 GB. Precompute daily for active users and store in Redis (about 64 GB for 125M actives at 512 B), or compute on the fly from a user history sequence (preferable for freshness).
- Ranker: 100 candidates x 35k QPS = 3.5M scores/s. A deep model at 0.2 ms per item on GPU with batching of 100 per request means about 20 ms per request; with batches coalesced across requests, 4 GPUs handle it.
- Training: 1B requests x 20 shown items = 20B impressions/day. Down-sample negatives 10:1 to get about 2B rows/day; train on 7 days, 14B rows, at 100 bytes = 1.4 TB.

**Latency budget (p99 200 ms):** user feature fetch 10 ms, user tower 5 ms, ANN 15 ms in parallel with other sources, item feature multi-get 15 ms, pre-ranker 10 ms, ranker 40 ms, re-rank 5 ms, serialization and network 30 ms. Total 130 ms with 70 ms slack for tail.

**Trace.** User u42 opens the app. Service pulls her last 50 watch ids from the session store, runs the user tower to get `u`, queries HNSW with k=500 and ef=128, merges 150 co-watch candidates from Redis, filters 40 already-watched, gets 600 candidates, light-scores to 100, deep-scores, MMR re-ranks to 20, and logs `(request_id, items, positions, features hash)` to Kafka.

## 4. Minimal Code / Config / Execution Pattern

```python
import numpy as np

def mmr_rerank(scores, embeddings, k=20, lam=0.7):
    """Greedy Maximal Marginal Relevance. scores: (n,), embeddings: (n, d) unit norm."""
    n = len(scores)
    selected, remaining = [], list(range(n))
    while remaining and len(selected) < k:
        best, best_val = None, -1e18
        for i in remaining:
            redundancy = max((float(embeddings[i] @ embeddings[j]) for j in selected), default=0.0)
            val = lam * scores[i] - (1 - lam) * redundancy
            if val > best_val:
                best, best_val = i, val
        selected.append(best)
        remaining.remove(best)
    return selected

def sampled_softmax_loss(user_vecs, item_vecs, log_q):
    """In-batch negatives with logQ correction. Row i of each is a positive pair."""
    logits = user_vecs @ item_vecs.T - log_q[None, :]
    logits -= logits.max(axis=1, keepdims=True)
    probs = np.exp(logits) / np.exp(logits).sum(axis=1, keepdims=True)
    return -np.log(np.diag(probs)).mean()

rng = np.random.default_rng(0)
emb = rng.normal(size=(50, 16)); emb /= np.linalg.norm(emb, axis=1, keepdims=True)
print(mmr_rerank(rng.random(50), emb, k=5))
```

## 5. Failure Modes, Tradeoffs & Reality

| Failure Mode | Symptom | Root Cause | Fix |
|---|---|---|---|
| Popularity bias | Same 1% of items dominate | In-batch negatives, rich-get-richer feedback | logQ correction, exploration quota, creator-exposure guardrail |
| Stale ANN index | New items never appear | Index rebuilt daily | Incremental inserts to HNSW or a small fresh index merged at query time |
| Embedding drift between versions | Retrieval returns junk after deploy | User tower and item index from different model versions | Version-pin tower and index together; atomic swap |
| Filter bubble | Engagement up short term, retention down | Optimizing click only | Long-term proxies (7-day return), diversity constraint |
| Position bias | Model rewards position-1 items | Training on logged positions | Position feature or IPW |
| Tail latency | p99 spikes | One slow retrieval source blocks | Per-source deadlines, return with partial candidates |

What breaks first is freshness: the index and features are hours old while the product expects a just-uploaded video to be eligible in minutes. Plan a separate fast path for new items.

## 6. Interview Angles

**[Easy] Why separate retrieval and ranking?**
Compute. A heavy cross-feature ranker cannot run on 50M items per request, so a cheap retrieval model shortlists hundreds and an expensive ranker orders them. Retrieval optimizes recall, ranking optimizes precision at the top. Cross-questions to expect: how many candidates per stage and why. Trap: describing them as one model run twice.

**[Medium] How does a two-tower model get trained and served, and what are its limits?**
Train with in-batch softmax on (user, positive item) pairs with logQ correction. At serving, item vectors are precomputed and indexed in an ANN structure and only the user tower runs per request. Limit: the dot product forbids user-item feature crosses, so it is weaker than a ranker; refreshing item vectors needs a rebuild and the user and item towers must share a version. Cross-questions to expect: dimension choice, hard negatives, ANN recall loss. Trap: forgetting the version-coupling between tower and index.

**[Hard] A new item is uploaded. How does it get shown fairly within minutes, without wrecking the experience?**
Content-based embedding at upload gives it a vector; insert into a fresh-items HNSW index (small, updated in seconds) queried alongside the main index. An exploration allocator gives it a budget of impressions per audience slice, using a bandit that updates CTR and watch-time posteriors as feedback arrives; items proving poor stop receiving traffic quickly. Guardrails cap exploration to 2% of slots per user. Cross-questions to expect: how to avoid exploration cost to heavy users, measuring the policy offline. Trap: waiting for interaction data to train an ID embedding.

## 7. Takeaways & Connections

- A funnel of retrieval, ranking and re-ranking exists because the compute cannot go anywhere else.
- Two-tower plus ANN is cheap because items are embedded offline; the cost is version coupling and no feature crosses.
- Cold start needs content features and explicit exploration, not just more data.
- Debias the logs: position and popularity corrupt both training and evaluation.

Related: [framework](01-ml-system-design-framework.md), [news feed ranking](03-news-feed-ranking.md), [search ranking](06-search-ranking.md), [YouTube design](../02-medium/youtube.md), [ANN algorithms](../../../ai-engineering/04-embeddings-and-vector-search/03-ann-algorithms-hnsw-ivf-diskann.md), [ml recommendation case](../../../ml/13-system-design/cases/11-recommendation-system.md), [ml video recommendation case](../../../ml/13-system-design/cases/12-video-recommendation.md).
