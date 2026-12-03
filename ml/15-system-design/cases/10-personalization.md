---
module: System Design
topic: System Design
subtopic: Personalization System
status: unread
tags: [productionml, ml, system-design-personalization-]
difficulty: "intermediate"
---

# Personalization System Design

## 1. The Problem & Intuition

```mermaid
flowchart LR
    subgraph UserData["User Data Layer"]
        A1["Event Stream\nClicks/Views/Purchases"] --> A2["User Profile\nService"]
        A3["Long-term History\nDW / S3"] --> A2
        A2 --> A4["Real-time Profile\nRedis"]
        A2 --> A5["Batch Profile\nOffline Store"]
    end
    subgraph Context["Context Layer"]
        B1["Device / OS"]
        B2["Location / Time"]
        B3["Current Session\nEvents"]
        B4["Active Intent\nSearch Query"]
    end
    subgraph Models["Personalization Models"]
        A4 --> C1["Real-Time\nContext Model"]
        A5 --> C2["Long-Term\nPreference Model"]
        B1 & B2 & B3 & B4 --> C1
        C1 & C2 --> C3["Score Fusion\nFinal Ranking"]
    end
    subgraph ColdStart["Cold Start Handling"]
        D1[New User?] -->|Yes| D2["Demographic\nFallback"]
        D1 -->|No| C3
        D2 --> C3
    end
    subgraph Delivery["Delivery"]
        C3 --> E1["Personalized\nSurface"]
        E1 --> E2["Feedback Loop\nLogging"]
        E2 --> A1
    end
```

---

## 2. First-Principles Mechanics

### What Personalization Systems Do

**The problem**: serving the same content to all users is suboptimal. A user who exclusively reads tech news should not see sports headlines. A user who buys running shoes should not see fashion ads. Personalization adapts the product experience to each individual user's preferences, context, and intent.

**The core insight**: personalization is a combination of (1) user modelling — understanding stable long-term preferences, (2) context modelling — understanding the current session's intent, and (3) a ranking layer — combining both signals to produce a relevant ordered list.

---


### Long-Term Preference Profile

**The problem**: a user's preferences are not directly observable — only their actions are. From clicks, purchases, and dwell time, the system must infer what the user actually likes vs. what they merely noticed.

**The mechanics**:


The runnable pattern is in section 4.


### Embedding-Based User Modelling

**The mechanics**:

```python
import torch
import torch.nn as nn

class UserTower(nn.Module):
    """
    Encode user into a dense embedding that captures preferences.
    Used in two-tower retrieval architecture.
    """
    def __init__(self, n_users: int, n_items: int, embed_dim: int = 128):
        super().__init__()
        self.user_embed = nn.Embedding(n_users, embed_dim)
        self.item_embed = nn.Embedding(n_items, embed_dim)

        # Context features
        self.category_embed = nn.Embedding(500, 32)
        self.hour_embed = nn.Embedding(24, 8)
        self.device_embed = nn.Embedding(10, 8)

        # History encoder: aggregate item history
        self.history_attention = nn.MultiheadAttention(
            embed_dim, num_heads=4, batch_first=True
        )

        fusion_dim = embed_dim + 32 + 8 + 8
        self.fc = nn.Sequential(
            nn.Linear(fusion_dim, 256),
            nn.ReLU(),
            nn.Linear(256, embed_dim)
        )

    def forward(
        self,
        user_id: torch.Tensor,
        item_history: torch.Tensor,    # [batch, history_len]
        category_prefs: torch.Tensor,  # [batch]
        hour: torch.Tensor,
        device: torch.Tensor
    ) -> torch.Tensor:
        u = self.user_embed(user_id)   # [batch, embed_dim]

        # Encode item history with attention
        h = self.item_embed(item_history)  # [batch, history_len, embed_dim]
        h_agg, _ = self.history_attention(u.unsqueeze(1), h, h)
        h_agg = h_agg.squeeze(1)

        # Context embeddings
        cat = self.category_embed(category_prefs)
        hr = self.hour_embed(hour)
        dev = self.device_embed(device)

        combined = torch.cat([h_agg, cat, hr, dev], dim=-1)
        return nn.functional.normalize(self.fc(combined), p=2, dim=-1)
```

---


### Real-Time Session Context

**The problem**: a user's long-term profile says they like running gear. But right now they're searching for "birthday gifts for kids." Their current intent is completely different from their profile. Personalization that ignores context shows running shoes for a kids' gift search.

**The core insight**: personalization has two components: long-term preference (who the user is) and short-term context (what the user wants right now). Context must dominate when it signals a clear intent.

**The mechanics**:

```python
class SessionContextEncoder:
    def __init__(self):
        self.session_events: list = []
        self.session_start: float = 0.0

    def update(self, event: dict):
        self.session_events.append(event)

    def get_context_features(self) -> dict:
        recent_events = self.session_events[-10:]  # last 10 events

        # Extract intent signals from recent behaviour
        recent_categories = [e.get('category') for e in recent_events if e.get('category')]
        recent_queries = [e.get('query') for e in recent_events if e.get('query')]
        recent_price_range = [e.get('price') for e in recent_events if e.get('price')]

        # Dominant category in session
        from collections import Counter
        category_counts = Counter(recent_categories)
        dominant_category = category_counts.most_common(1)[0][0] if category_counts else None

        import time
        return {
            "session_length_minutes": (time.time() - self.session_start) / 60,
            "dominant_category": dominant_category,
            "recent_queries": recent_queries[-3:],  # last 3 queries
            "avg_price_viewed": np.mean(recent_price_range) if recent_price_range else None,
            "event_count": len(self.session_events),
            "is_browsing": len(recent_queries) == 0,  # no search = browsing mode
            "is_searching": len(recent_queries) > 0   # active search intent
        }

    def get_intent_weight(self) -> float:
        """
        How much to weight session context vs long-term profile.
        Strong intent signal → weight context more.
        """
        has_clear_query = len([e for e in self.session_events[-5:] if e.get('query')]) > 0
        has_dominant_category = len(set(
            e.get('category') for e in self.session_events[-5:] if e.get('category')
        )) == 1  # all recent events from same category

        if has_clear_query:
            return 0.8  # query intent is strong: 80% context, 20% profile
        elif has_dominant_category:
            return 0.6
        else:
            return 0.3  # exploratory browsing: rely more on profile
```

---


### User Cold Start

**The problem**: a new user has no history. The user profile is empty. The recommendation system has no signal to personalize on.

**The three-stage cold start strategy**:

```python
class ColdStartHandler:
    def get_strategy(self, user: dict) -> str:
        """Determine which cold-start strategy to apply."""
        history_events = user.get('event_count', 0)

        if history_events == 0:
            return "population_prior"   # zero history
        elif history_events < 5:
            return "demographic_fallback"  # minimal history
        elif history_events < 20:
            return "collaborative_similarity"  # some history
        else:
            return "personalized"  # sufficient history

    def population_prior(self, context: dict) -> list:
        """Serve trending/popular content with no personalization."""
        return self.trending_items(
            geo=context.get('country'),
            time_of_day=context.get('hour'),
            device=context.get('device_type')
        )

    def demographic_fallback(self, user: dict, context: dict) -> list:
        """Use age, location, device to proxy preferences."""
        demographic_key = (
            user.get('age_bucket'),    # 18-24, 25-34, etc.
            user.get('country'),
            context.get('device_type')
        )
        return self.demographic_precomputed_lists.get(
            demographic_key,
            self.population_prior(context)
        )

    def collaborative_similarity(self, user: dict) -> list:
        """Find similar users based on limited history; borrow their preferences."""
        user_embedding = self.embed_sparse_history(user['recent_items'])
        similar_users = self.user_index.search(user_embedding, k=50)
        # Aggregate items liked by similar users; filter out user's seen items
        return self.aggregate_similar_user_items(similar_users, user['seen_items'])
```

### Item Cold Start

**The problem**: new items have no interaction history. Collaborative filtering cannot represent them. The system defaults to never showing new items.

**The mechanics**:

```python
def handle_item_cold_start(item: dict) -> np.ndarray:
    """
    Generate embedding for new item from content features.
    No interaction history needed.
    """
    # Content-based embedding: use item attributes
    title_embedding = text_encoder.encode(item['title'])
    category_embedding = category_encoder.encode(item['category'])
    brand_embedding = brand_encoder.encode(item.get('brand', 'unknown'))

    # Price bucket embedding
    price_bucket = min(int(item['price'] / 50), 19)  # 20 buckets
    price_embedding = price_encoder.encode(price_bucket)

    # Fuse content features into item embedding space
    content_embedding = content_fusion_model(
        title_embedding, category_embedding, brand_embedding, price_embedding
    )

    # Initialize with content embedding; refine as interactions accumulate
    return content_embedding

# Exploration budget for new items
def new_item_boost(item_score: float, item_age_hours: float) -> float:
    """Boost new items to give them impression budget for learning."""
    if item_age_hours < 24:
        return item_score * 1.3  # 30% boost for first 24 hours
    elif item_age_hours < 72:
        return item_score * 1.1  # 10% boost for 24-72 hours
    return item_score
```

---


### Combining Long-Term Profile and Context

**The mechanics**:

```python
def personalized_score(
    item_id: str,
    user_profile: UserProfile,
    session_context: dict,
    base_score: float,
    context_weight: float  # from get_intent_weight()
) -> float:
    """
    Compute final personalized score by fusing multiple signals.
    """
    profile_weight = 1.0 - context_weight

    # Long-term preference signal
    item_category = get_item_category(item_id)
    profile_score = user_profile.category_affinity.get(item_category, 0.0)

    # Context signal
    context_score = 0.0
    if session_context.get('dominant_category') == item_category:
        context_score = 1.0  # strong session match

    # Price sensitivity
    item_price = get_item_price(item_id)
    price_score = 1.0
    if user_profile.price_sensitivity > 0.7:
        avg_price = user_profile.avg_price_purchased or 100
        if item_price > avg_price * 1.5:
            price_score = 0.6  # user is price sensitive, penalize expensive items

    # Diversity: penalize items similar to recently shown
    diversity_penalty = compute_diversity_penalty(item_id, session_context['seen_items'])

    # Final score: weighted combination
    personalization_signal = (
        profile_weight * profile_score +
        context_weight * context_score
    ) * price_score * (1.0 - 0.3 * diversity_penalty)

    # Blend base score (quality) with personalization signal
    return 0.6 * base_score + 0.4 * personalization_signal
```

---

### Real-Time Profile Updates

**The mechanics**:

```python
from kafka import KafkaConsumer

class RealTimeProfileUpdater:
    def __init__(self, redis_client, kafka_bootstrap: str):
        self.redis = redis_client
        self.consumer = KafkaConsumer(
            'user-events',
            bootstrap_servers=[kafka_bootstrap],
            value_deserializer=lambda m: json.loads(m.decode()),
            group_id='profile-updater'
        )

    def run(self):
        for message in self.consumer:
            event = message.value
            user_id = event['user_id']

            # Load current profile from Redis
            profile_key = f"profile:{user_id}"
            raw = self.redis.get(profile_key)
            profile = json.loads(raw) if raw else {}

            # Update category affinity with EMA
            category = event.get('item_category')
            if category:
                current = profile.get('category_affinity', {}).get(category, 0.0)
                signal_map = {
                    'purchase': 1.0, 'long_dwell': 0.7,
                    'click': 0.3, 'skip': -0.2
                }
                signal = signal_map.get(event['type'], 0.0)
                profile.setdefault('category_affinity', {})[category] = (
                    0.9 * current + 0.1 * signal
                )

            # Write back with TTL
            self.redis.setex(profile_key, 7 * 86400, json.dumps(profile))  # 7 day TTL
```

---

### Personalization at Scale: Architecture

```
Traffic: 100K requests/second
User count: 500M users
Item catalog: 50M items

Components:
┌─────────────────────────────────────────┐
│ Load Balancer                           │
│ (route by user_id for session affinity) │
└────────────────┬────────────────────────┘
                 │
┌────────────────▼────────────────────────┐
│ Personalization Service (stateless)     │
│ - Retrieve user profile from Redis      │
│ - Retrieve session context from Redis   │
│ - Call retrieval service (ANN search)   │
│ - Apply personalized scoring            │
│ - Return ranked list                    │
│ P99 budget: 50ms total                 │
└────────────────┬────────────────────────┘
     │           │             │
     ▼           ▼             ▼
Profile Store  ANN Index   Item Features
(Redis)      (FAISS/ScaNN) (Redis + S3)
<5ms read    <10ms search   <5ms read
```

**What breaks**: personalizing cold-start users with demographic fallbacks creates filter bubbles faster than personalized recommendations. A user in the "25-34 tech male" demographic bucket gets served tech content → engages with tech → reinforces the bucket. The demographic model never learns they actually prefer cooking content. Mix exploration (random from diverse categories) into cold-start responses.

---

## 3. Worked Numerical / Trace Example

Take the smallest numeric case named in the mechanics and evaluate one step by hand before trusting a library call. The formulas above are the ones to plug in. If a symbol is a probability, keep it inside $(0, 1)$ and clip only at $10^{-8}$ when a log is required.

## 4. Minimal Code / Config / Execution Pattern

```python
from dataclasses import dataclass, field
from typing import Dict, List
import numpy as np

@dataclass
class UserProfile:
    user_id: str

    # Explicit signals (high confidence)
    explicit_likes: List[str] = field(default_factory=list)
    explicit_dislikes: List[str] = field(default_factory=list)

    # Implicit signals (aggregated over time)
    category_affinity: Dict[str, float] = field(default_factory=dict)
    brand_affinity: Dict[str, float] = field(default_factory=dict)
    price_sensitivity: float = 0.5  # 0=price-insensitive, 1=very price-sensitive

    # Behavioural features
    avg_session_length_minutes: float = 15.0
    preferred_content_formats: Dict[str, float] = field(default_factory=dict)
    active_hours: List[int] = field(default_factory=list)

    # Embedding representation (learned)
    user_embedding: np.ndarray = field(default_factory=lambda: np.zeros(128))

def update_user_profile(profile: UserProfile, event: dict) -> UserProfile:
    """Update profile based on a new user event."""
    category = event.get('item_category')
    if not category:
        return profile

    # Exponential moving average: recent events weighted more
    alpha = 0.1  # learning rate for EMA
    current_affinity = profile.category_affinity.get(category, 0.0)

    if event['type'] == 'purchase':
        signal = 1.0
    elif event['type'] == 'long_dwell':  # >60s
        signal = 0.7
    elif event['type'] == 'click':
        signal = 0.4
    elif event['type'] == 'skip':
        signal = -0.3
    elif event['type'] == 'explicit_dislike':
        signal = -1.0
    else:
        signal = 0.0

    profile.category_affinity[category] = (
        (1 - alpha) * current_affinity + alpha * signal
    )
    return profile
```

## 5. Failure Modes, Edge Cases & Reality

| Failure Mode | Symptom | Root Cause | Fix |
|---|---|---|---|
| Leakage | Offline score far above production | A feature or preprocessing fit saw the label or the future | Fit encoders inside the training fold only |
| Shift | Yesterday's threshold floods alerts | $p(x)$ or $p(y\mid x)$ moved | Monitor input stats and re-estimate the threshold |
| Overconfidence | High accuracy, bad probabilities | The loss ranked well but was not calibrated | Calibrate on a fresh validation slice |
| Silent cost | The metric you logged improved and users did not | The proxy diverged from the decision | Tie the offline metric to one online outcome |

## 6. Interview Angles


### Q1: How do you balance explore-exploit in personalization? [Medium]

A pure exploit model only shows the user what it already knows they like. Over time, the user's profile becomes a self-fulfilling filter bubble and the system never discovers new interests. To solve this, you need **Multi-Armed Bandits** (MAB). Instead of serving the top 10 ranked items deterministically, you use techniques like **Thompson Sampling** or **Upper Confidence Bound (UCB)**. This means items with high uncertainty (new items or categories the user rarely sees) get occasional artificial boosts. You intentionally dedicate a small fraction of the screen real-estate (e.g., 5-10%) to exploration to continuously gather unbiased labels.

---

**Cross-questions to expect:**
- *"Epsilon-greedy vs Thompson Sampling. Which do you choose and why?"* → Thompson Sampling is usually preferred in personalization. Epsilon-greedy explores uniformly at random (which can serve terrible items and hurt user experience), whereas Thompson Sampling samples from the posterior distribution of the item's expected reward, naturally favoring "promising but uncertain" items over definitively bad ones.
- *"How do you measure the cost of exploration?"* → You run an A/B test comparing the bandit model against a pure-exploit greedy baseline. The short-term metric (e.g., day 1 CTR) will drop in the bandit group (the "exploration tax"), but the long-term metric (e.g., day 30 retention or lifetime value) should be higher as the bandit discovers better content for users.

**Trap:** Assuming exploration is just "adding random noise to the scores." Random noise explores inefficiently and damages the user experience. Bandit algorithms provide mathematically optimal ways to minimize regret while exploring.

---

### Q2: A user complains their feed is too repetitive. How do you balance diversity vs relevance? [Hard]

Pure relevance scoring maximizes the probability of a click on each individual item independently. If the user loves Marvel movies, the top 10 most relevant items might all be Marvel movies. But the marginal utility of the 10th Marvel movie is zero if they just clicked the 1st one. To fix this, we implement **intra-list diversity**. We penalize items that are too similar to items already ranked higher in the list. This can be done via **Maximal Marginal Relevance (MMR)** or Determinantal Point Processes (DPP). MMR iteratively selects the next item by maximizing a combination of its relevance score and its dissimilarity to the already-selected items.

---

**Cross-questions to expect:**
- *"How do you compute 'dissimilarity' for MMR?"* → You use the distance between the items' dense embeddings (e.g., 1 minus cosine similarity). If a candidate item's embedding is nearly identical to an item already in the top 3, its MMR penalty is huge.
- *"Where does this diversity logic live in the architecture?"* → It must live in the final re-ranking/fusion layer, right before the UI. You cannot do diversity in the retrieval step because retrieval operates on items independently; diversity is a property of the *list*, not the item.

**Trap:** Trying to solve diversity by tuning the deep learning model's loss function. The ML model predicts *pointwise* relevance (probability of clicking item X). Diversity is a *listwise* constraint best handled by a post-processing algorithm (like MMR) applied to the ML model's outputs.

---

### Flashcards

**Why does category affinity use an exponential moving average instead of a simple running average of all-time events?** #flashcard
A user's taste shifts over time (they stop liking running gear after an injury, start liking baby products after having a kid); an EMA with a small learning rate (e.g. 0.1) lets recent signals dominate while a plain average would let years of stale history drown out a real preference shift.

**Why does the system weight purchase/dwell/click/skip signals differently instead of treating all engagement as equally positive?** #flashcard
A click can be accidental or driven by curiosity, but a purchase or 60-second dwell represents real cost paid by the user, so it's much stronger evidence of true preference; skips and explicit dislikes are given negative weight because silence (no interaction) is ambiguous but an active skip is a genuine negative signal.

**Why must session context be allowed to override the long-term profile rather than always blending them at a fixed ratio?** #flashcard
A user with a "running gear" long-term profile who is actively searching "birthday gifts for kids" has a completely different immediate intent; a fixed blend would keep surfacing running shoes during a gift search, so the system computes an intent_weight that shifts toward 80% context when a clear query signal exists, and toward the stable profile only during ambiguous, query-less browsing.

**Why does the cold-start handler use a tiered strategy (population prior → demographic fallback → collaborative similarity → personalized) instead of one fallback method?** #flashcard
Each tier requires progressively more data to be reliable: zero events means even a demographic guess is unfounded, so raw popularity is safest; a handful of events supports a coarse demographic bucket; dozens of events support finding genuinely similar users; the tiers let the system upgrade personalization quality as evidence accumulates instead of over- or under-fitting at any given data volume.

**Why can new items get content-based embeddings instead of collaborative-filtering embeddings at launch?** #flashcard
Collaborative filtering embeddings are learned purely from interaction history, which a brand-new item has none of; deriving an initial embedding from title/category/brand/price content features lets the item enter the same embedding space immediately, with the content embedding gradually refined as real interactions accumulate.

**Why do new items get an explicit score boost (e.g. +30% in the first 24 hours) rather than competing purely on predicted relevance?** #flashcard
A new item's predicted score is unreliable — the model has almost no signal to base it on — so without a boost it would rarely be shown, would never accumulate interaction data, and would be permanently stuck looking unpopular; the boost buys it an "impression budget" to let the model learn its true quality.

**Why does the fusion score include a diversity penalty for items similar to what's already been shown in the session?** #flashcard
Pure relevance-maximizing scoring will happily show 10 near-identical items if they all match the user's dominant affinity, which feels repetitive rather than helpful; penalizing similarity to recently-seen items forces variety within a session even when the raw personalization signal favors near-duplicates.

**Why does demographic-fallback cold start risk creating filter bubbles even faster than a trained personalization model?** #flashcard
The demographic bucket (e.g. "25-34 tech male") is a hard prior that then gets reinforced by its own predictions — the user engages with the tech content they're shown because it's the only thing shown, and that engagement is read back as confirming the demographic guess, so the system never discovers the user's actual off-prior preferences (e.g. cooking) unless exploration is deliberately mixed in.

**Why is the personalization service kept stateless while user profiles and session context live in Redis rather than in-process memory?** #flashcard
At 100K requests/second across 500M users, a stateless service can be scaled horizontally behind a load balancer without needing to route a given user consistently to the same server; profile state in a shared Redis layer lets any service instance serve any request while still hitting sub-5ms profile reads within the 50ms P99 budget.

**Why is item price sensitivity applied as a multiplicative penalty on the fused score rather than as another additive term like category affinity?** #flashcard
A price-sensitive user should have expensive items suppressed regardless of how strong their category affinity is (a price-sensitive user who loves running gear still shouldn't see $300 shoes ranked at the top); multiplying the combined relevance score by a price_score factor lets a bad price match scale down an otherwise-high relevance score instead of just being outweighed by it in a sum.

## 7. Takeaways & Connections

- Personalization System Design is a response to a concrete failure, not a catalog entry.
- Compute one step by hand before comparing library defaults.
- The first production break is usually leakage, shift, or a metric that is not the decision.
- Neighboring lessons in this folder continue the same pipeline. LLM-specific follow-ons live in `../../ai-engineering/` when this topic touches generation, retrieval, or serving.

Source file: `15-system-design/cases/10-personalization.md`.
