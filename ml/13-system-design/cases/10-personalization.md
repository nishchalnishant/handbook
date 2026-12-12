---
module: "13 — ML System Design"
topic: "Personalization System"
subtopic: "Long-Term EMA Profiles, Session Intent Override, Tiered Cold Start & Stateless Redis Serving"
prerequisites: ["../01-ml-system-design-framework.md", "../02-ml-engineering-and-patterns.md"]
difficulty: "intermediate"
tags: ["system-design", "personalization", "session-context", "cold-start", "bandits", "mmr"]
status: "unread"
---
# Personalization System Design

```mermaid
flowchart LR
    EVT["Event Stream<br/>(Clicks / Dwell / Purchases)"] --> UPD["Profile Updater<br/>(EMA Affinity -> Redis <5 ms)"]
    CTX["Live Session Context<br/>(Query · Device · Last 10 Events)"] --> W["Intent Weighting<br/>(0.8 Query / 0.6 Cat / 0.3 Browse)"]
    UPD --> RET["Two-Tower / User Tower<br/>(ANN + Item Features <10 ms)"]
    W --> FUSE["Personalized Fusion<br/>(Base + Profile/Context + Price Gate)"]
    RET --> FUSE
    CS["Tiered Cold-Start Gate<br/>(Pop -> Demo -> Collab -> Full)"] -->|"0-19 Events"| FUSE
    FUSE --> DIV["MMR Diversity & Bandit Explore<br/>(5-10% Discovery Slots)"]
```

## 1. The Problem & Intuition

At `100K QPS` across `500M` users and `50M` items within a **`<50 ms` P99 budget**, personalization must reconcile two opposing timescales: **who the user is over months** (long-term taste) and **what the user wants right now** (short-term session intent). A user whose long-term profile is `90%` running shoes who searches `"birthday gifts for kids"` needs kids' toys immediately—a static blend of long-term and session scores keeps pushing running shoes and ruins the session.

Equally tricky is **cold start without filter-bubble lock-in**: falling back purely to demographic buckets (`"25-34 tech male"`) creates self-reinforcing echo chambers faster than learned models, requiring tiered escalation (`population prior -> demographic + exploration -> collaborative similarity -> full attention history`) and stateless horizontal serving over Redis profiles.

---

## 2. First-Principles Mechanics

### Long-Term Profiles (`EMA`) vs. Dynamic Session Context

- **Weighted Implicit Feedback & EMA:** Weight actions by commitment (`purchase: +1.0`, `dwell > 60s: +0.7`, `click: +0.4`, `skip: -0.3`, `dislike: -1.0`) and update category affinities via **Exponential Moving Average** ($\alpha = 0.1$):
  $$a_{t+1} = (1 - \alpha) a_t + \alpha s_t$$
  Unlike an unweighted all-time average, EMA lets recent taste shifts overwrite years of stale clicks while keeping per-user Redis state $O(1)$.
- **Dynamic Intent Weight (`w_ctx`):** Let current session signals dynamically override long-term history:
  - Active search query in last 5 events -> `w_ctx = 0.80` (`80%` session, `20%` long-term profile).
  - Single dominant category in last 5 events (no query) -> `w_ctx = 0.60`.
  - Exploratory browsing -> `w_ctx = 0.30` (lean on long-term profile).
- **Multiplicative Price-Sensitivity Gate:** Never add price match as a linear sum term (strong category affinity would wash out price resistance). Multiply the personalization signal by a `price_score` penalty (`0.6x` when `item_price > 1.5 * avg_paid` for price-sensitive users) and `(1 - 0.3 * similarity_penalty)` to curb intra-session repetition.

### Tiered User & Item Cold Start + Exploration

| User History Depth | Cold-Start Tier | Mechanism |
|---|---|---|
| `0` events | **Population prior** | Geo + time-of-day trending list + `10%` cross-category exploration |
| `1–4` events | **Demographic fallback** | Coarse `(age_bucket, country, device)` prior **mixed with random category exploration** |
| `5–19` events | **Collaborative similarity** | Sparse history embedding -> top-50 nearest neighbor users -> aggregate unseen likes |
| `20+` events | **Full personalized** | Attention-pooled `UserTower` + dynamic session intent + Redis EMA profile |

For **new items**, compute initial embeddings from content metadata (`title`, `category`, `brand`, `price bucket`) and allocate a decaying **time-bounded impression boost** (`+30%` for `<24h`, `+10%` for `24–72h`) or **Thompson Sampling** exploration (`5%–10%` of UI slots) to gather unbiased feedback.

---

## 3. Worked Numerical / Trace Example

Suppose a returning runner has `category_affinity["running"] = 0.80`, `category_affinity["toys"] = 0.10`, `price_sensitivity = 0.85` (`avg_price_purchased = USD 80`), and just searched `"birthday gifts for kids"` (putting `dominant_category = "toys"`, `w_ctx = 0.80`, `w_prof = 0.20`):

1. **Candidate A (Premium Running Shoes, `USD 200`, `base_score = 0.85`, `diversity_penalty = 0.40` from 2 shoes just viewed):**
   - Weighted affinity: $0.20(0.80) + 0.80(0.0) = 0.160$.
   - Price gate (`200 > 1.5 * 80 = 120`, sensitive user): `price_score = 0.60`.
   - Diversity factor: $1 - 0.3(0.40) = 0.88$.
   - Personalization signal: $0.160 \times 0.60 \times 0.88 = 0.0845$.
   - Final score (`0.6 * base + 0.4 * pers`): $0.6(0.85) + 0.4(0.0845) = 0.510 + 0.0338 = \mathbf{0.5438}$.
2. **Candidate B (Kids' Science Kit, `USD 45`, `base_score = 0.72`, `diversity_penalty = 0.0`):**
   - Weighted affinity: $0.20(0.10) + 0.80(1.0) = 0.820$.
   - Price gate (`45 <= 120`): `price_score = 1.00`.
   - Personalization signal: $0.820 \times 1.00 \times 1.00 = 0.820$.
   - Final score: $0.6(0.72) + 0.4(0.820) = 0.432 + 0.328 = \mathbf{0.7600}$.
3. **EMA Profile Update After Purchase of Science Kit (`signal = 1.0`, `alpha = 0.1`):**
   $$a_{\text{toys, new}} = 0.9(0.10) + 0.1(1.0) = \mathbf{0.19}$$
   Dynamic intent override (`0.7600 > 0.5438`) immediately wins the active gift session, while the single purchase smoothly bumps `"toys"` from `0.10 -> 0.19` without erasing months of running affinity.

---

## 4. Minimal Production / Reference Pattern

```python
from __future__ import annotations

from dataclasses import dataclass, field


SIGNAL_WEIGHTS: dict[str, float] = {
    "purchase": 1.0,
    "long_dwell": 0.7,
    "click": 0.4,
    "skip": -0.3,
    "explicit_dislike": -1.0,
}


@dataclass
class UserProfile:
    user_id: str
    event_count: int = 0
    category_affinity: dict[str, float] = field(default_factory=dict)
    price_sensitivity: float = 0.5
    avg_price_purchased: float = 100.0


def update_ema_affinity(profile: UserProfile, category: str, event_type: str, alpha: float = 0.1) -> float:
    """Update category affinity using O(1) Exponential Moving Average."""
    signal = SIGNAL_WEIGHTS.get(event_type, 0.0)
    prev = profile.category_affinity.get(category, 0.0)
    updated = (1.0 - alpha) * prev + alpha * signal
    profile.category_affinity[category] = updated
    profile.event_count += 1
    return updated


def compute_intent_weight(recent_events: list[dict[str, str]]) -> float:
    """Shift weight dynamically toward session context when active intent is clear."""
    window = recent_events[-5:]
    if any(e.get("query") for e in window):
        return 0.80
    cats = {e["category"] for e in window if e.get("category")}
    if len(cats) == 1 and window:
        return 0.60
    return 0.30


def score_personalized_item(
    base_score: float,
    item_category: str,
    item_price: float,
    profile: UserProfile,
    dominant_session_cat: str | None,
    intent_weight: float,
    diversity_penalty: float = 0.0,
) -> float:
    """Fuse base relevance, profile vs. session intent, multiplicative price gate, and diversity."""
    prof_score = profile.category_affinity.get(item_category, 0.0)
    ctx_score = 1.0 if dominant_session_cat == item_category else 0.0

    price_score = 1.0
    if profile.price_sensitivity > 0.7 and item_price > profile.avg_price_purchased * 1.5:
        price_score = 0.6

    pers_signal = ((1.0 - intent_weight) * prof_score + intent_weight * ctx_score) * price_score * (
        1.0 - 0.3 * min(max(diversity_penalty, 0.0), 1.0)
    )
    return 0.6 * base_score + 0.4 * pers_signal


if __name__ == "__main__":
    p = UserProfile("u1", event_count=40, category_affinity={"running": 0.80, "toys": 0.10}, price_sensitivity=0.85, avg_price_purchased=80.0)
    w_ctx = compute_intent_weight([{"query": "birthday gifts for kids", "category": "toys"}])
    assert w_ctx == 0.80

    s_shoes = score_personalized_item(0.85, "running", 200.0, p, "toys", w_ctx, diversity_penalty=0.40)
    s_toy = score_personalized_item(0.72, "toys", 45.0, p, "toys", w_ctx, diversity_penalty=0.0)
    assert abs(s_shoes - 0.5438) < 1e-4 and abs(s_toy - 0.7600) < 1e-4

    new_aff = update_ema_affinity(p, "toys", "purchase", alpha=0.1)
    assert abs(new_aff - 0.19) < 1e-6
    print(f"Shoes: {s_shoes:.4f} vs Toy: {s_toy:.4f} | New toys EMA: {new_aff:.2f}")
```

---

## 5. Failure Modes, Tradeoffs & Reality

| Failure Mode | Symptom | Root Cause | Fix |
|---|---|---|---|
| **Demographic Filter-Bubble Lock-In** | New user trapped in `"25-34 tech"` forever | Demographic prior serves only tech -> clicks confirm tech -> never sees cooking | Mix mandatory cross-category **exploration** into cold-start tiers |
| **Intent Blindness** | Gift shopper sees running gear during active query | Fixed blend weights let months of profile overpower current session | Dynamic `intent_weight` jumping to `0.80` on active query/narrow category |
| **Additive Price-Sensitivity Washout** | Budget shopper still gets `USD 300` recommendations | Adding price as a small negative linear term loses to strong affinity | Apply `price_score` as a **multiplicative gate** on personalization signal |
| **Stateful Service Memory Bottleneck** | Sticky-session routing hotspots & pod OOMs at `100K QPS` | Caching `500M` user profiles in app-server RAM instead of Redis | Keep personalization pods **stateless**; store EMA profiles & session state in Redis (`<5 ms`) |
| **New-Item Starvation** | Great new catalog SKUs get 0 impressions | Collaborative filtering embeds unseen IDs near zero | Initialize from content embeddings + decaying 24–72h exploration boost |

**What breaks first in practice:** **Stale session context and cold-start feedback loops**. If a gift buyer switches back to personal shopping 20 minutes later, keeping a sticky session-category lock without TTL decay keeps showing kids' toys; enforce short session-event windows (`last 10 events` / `30 min TTL`) alongside `7d` EMA profile TTLs.

---

## 6. Interview Angles

### [Easy] Why use an Exponential Moving Average (EMA) for user category affinity instead of an all-time running average?
User preferences drift over life events (injury stops running; new baby shifts shopping). An all-time average weights 500 historical clicks from two years ago far more than 5 new clicks today, making the profile unresponsive. An EMA (`0.9 * current + 0.1 * signal`) decays old history exponentially in $O(1)$ Redis state per user so genuine taste shifts surface within a few interactions.

**Cross-questions to expect:**
- *Why weight purchases (`+1.0`) and explicit dislikes (`-1.0`) differently from clicks (`+0.4`) and skips (`-0.3`)?* -> Clicks can be accidental curiosity, whereas purchases carry monetary commitment and active skips/dislikes carry clean negative intent (unlike passive absence of a click).

**Trap:** Letting session context overwrite long-term profile permanently; a one-off gift search should elevate `w_ctx` temporarily, not erase long-term taste.

### [Medium] How do you balance explore vs. exploit in personalization without ruining user experience?
Pure exploitation traps users in narrow feedback loops and starves new items. Allocate `5%–10%` of list slots to structured exploration via **Thompson Sampling** or **UCB** rather than uniform `epsilon-greedy`: Thompson Sampling samples from posterior reward uncertainty, prioritizing *"promising but uncertain"* new items over items already proven bad. Measure the short-term **"exploration tax"** (Day-1 CTR dip) against Day-30 retention and breadth in an A/B test.

**Cross-questions to expect:**
- *Why isn't exploration just adding random Gaussian noise to ranking scores?* -> Uniform noise wastes impressions on low-quality items; bandits concentrate exploration proportional to posterior uncertainty and expected upside.

**Trap:** Over-relying on demographic fallbacks for cold-start users without mixing exploration—demographics lock users into stereotype bubbles faster than behavioral models.

### [Hard] A user complains their personalized feed shows 10 nearly identical items in a row. Where and how do you fix this?
Pointwise rankers predict $P(\text{click}_i \mid u, i)$ independently—so if Marvel movies have the highest individual probability, all 10 top slots become Marvel movies despite diminishing marginal utility. Fix **listwise diversity in the final re-ranking/fusion layer** (never inside single-item retrieval or pointwise BCE loss) via **Maximal Marginal Relevance (MMR)** or **DPP**, penalizing each next candidate by its maximum embedding cosine similarity to already-selected items.

**Cross-questions to expect:**
- *Why keep personalization pods stateless when session state changes every click?* -> At `100K QPS` and `500M` users, storing state in-process forces brittle sticky routing and limits autoscaling; keeping EMA profiles and session windows in Redis (`<5 ms`) lets any horizontal replica serve any request.

**Trap:** Trying to solve intra-list repetition by tweaking pointwise neural network loss weights instead of listwise post-ranking (`MMR`/`DPP`).

---

## 7. Takeaways & Connections

- Reconcile long-term taste and immediate intent using **EMA profiles** paired with **dynamic session `intent_weight`** (`0.80` on active queries) and **multiplicative price gates**.
- Scale cold start cleanly across **tiered priors -> exploration bandits -> collaborative/attention towers**, served by **stateless replicas** backed by Redis (`<5 ms`).
- **Previous case:** [Search Ranking](09-search-ranking.md) | **Next case:** [Recommendation System](11-recommendation-system.md).
- **Related foundations:** [News Feed Ranking](08-news-feed-ranking.md), [Video Recommendation](12-video-recommendation.md), and [ML Engineering & Patterns](../02-ml-engineering-and-patterns.md).
