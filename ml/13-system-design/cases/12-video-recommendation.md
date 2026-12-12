---
module: "13 — ML System Design"
topic: "Video Recommendation System"
subtopic: "Multimodal Two-Tower, MMoE Watch-Time vs. Satisfaction, 4-Phase Cold Start & Creator Gini"
prerequisites: ["../01-ml-system-design-framework.md", "11-recommendation-system.md"]
difficulty: "hard"
tags: ["system-design", "video-recsys", "mmoe", "multimodal", "cold-start", "satisfaction", "gini"]
status: "unread"
---
# Video Recommendation System Design

```mermaid
flowchart LR
    REQ["Homepage / Feed Open<br/>(2B MAU, <200 ms SLA)"] --> UT["User Tower<br/>(Watch History Attention + Context)"]
    VT["Video Tower<br/>(Frames ViT + Whisper + Audio CNN)"] --> ANN["ScaNN / FAISS ANN<br/>(800M Videos -> 1,000-5,000 <50 ms)"]
    UT --> ANN
    FAST["New-Video Fast Lane<br/>(<5 min Content Emb + Thompson)"] --> RANK["MMoE Multi-Task Ranker<br/>(Watch% · Like · Share · Skip · Regret)"]
    ANN --> RANK
    RANK --> RERANK["Slate Re-ranker<br/>(MMR · Creator Gini · Policy Ceilings)"]
    RERANK -->|"Impressions + 1% Surveys"| FB["Kafka -> Flink Feature Store<br/>& IPW / Interleaving Eval"]
    FB --> UT
```

## 1. The Problem & Intuition

At YouTube/TikTok scale (`2B+` MAU, `800M+` videos, `500` hours uploaded every minute, `<200 ms` E2E latency), pure watch-time optimization breaks user trust. A viewer baited by a misleading thumbnail often watches `80%` of a video out of sunk-cost frustration, and pure engagement rewards progressively narrower, higher-arousal rabbit holes—causing `watch_time` and self-reported `satisfaction` to diverge sharply.

Simultaneously, `~720K` new videos arrive daily with **zero watch history**. Every upload needs a multimodal representation (`<5 min` from upload to ANN index) and a principled exploration mechanism (**Thompson Sampling** + content-KNN embedding priors) so breakout creators aren't starved by legacy viral channels.

---

## 2. First-Principles Mechanics

### Multimodal Two-Tower Retrieval & Incremental Cold Start

- **User Tower:** Self-attention over the last `50–100` watched video embeddings (preserving sequential order—unlike average pooling, which blurs `5 Minecraft -> 5 Python` into gibberish) fused with long-term category histograms, negative signals (`"Not interested"`), and real-time session context (`device`, `time_of_day`). L2-normalized for MIPS/cosine lookup in `ScaNN` / `FAISS` (`<50 ms`).
- **Video Tower:** Adaptive frame sampling (`1 fps` first 30s, `1/5s` thereafter + scene-cut keyframes, max `64` frames -> `ViT`/`CLIP`), `Whisper` ASR transcript + `BERTopic`, audio spectrogram CNN, and thumbnail-vs-content divergence score (clickbait detector).
- **Four-Phase New-Video Cold Start:**
  1. `0–5 min`: Content-only embedding inserted incrementally into ANN + KNN initialization from $K$ nearest established content neighbors ($\mathbf{e}_{v_{\text{new}}}^{(0)} = \frac{1}{K}\sum \mathbf{e}_{v_k}$).
  2. `5 min–6h`: `1%–3%` exploration slot budget routed to novelty-tolerant users.
  3. `6h–48h`: **Thompson Sampling** ($\text{Beta}(\alpha, \beta)$ updated from early 30s retention & CTR) concentrates impressions on promising uploads.
  4. **Viral Fast Lane (`<30 min`):** Uploads crossing `>2 sigma` CTR and `>70%` watch completion across **disconnected** user clusters (filtering out bot rings) bypass hourly batch rebuilds into a trending injection lane.

### `MMoE` Multi-Task Ranking, Position Debiasing & Slate Diversity

A **Multi-gate Mixture-of-Experts (`MMoE`)** ranker shares `8` expert MLPs with task-specific gating networks across `watch%`, `like`, `share`, `subscribe`, `skip (<5s)`, `dislike`, and `regret` (calibrated by `~1%` in-app 1–5 star surveys). A decoupled policy layer computes composite scores (so policy weight shifts require zero retraining):

$$\text{score}(u, v) = w_w \hat{p}_{\text{watch}} + w_l \hat{p}_{\text{like}} + w_s \hat{p}_{\text{share}} + w_{\text{sub}} \hat{p}_{\text{sub}} - w_{\text{sk}} \hat{p}_{\text{skip}} - w_r \hat{p}_{\text{regret}}$$

Correct logged position bias via **position-as-feature clamped to `0` at inference** (YouTube's production baseline) or clipped **IPW**, then run **Greedy MMR** (`max 2` consecutive per creator, serendipity slot, per-user $\lambda$ tuned to novelty tolerance) and **hard policy ceilings** on flagged high-risk topic clusters. Monitor ecosystem inequality with the **Creator Reach Gini**:

$$\text{Gini}_{\text{creator}} = \frac{\sum_{i,j} |r_i - r_j|}{2n \sum_i r_i}$$

---

## 3. Worked Numerical / Trace Example

### Part A: Multi-Task Score With Regret & Clickbait Penalty

Compare two candidate videos (`w_watch = 2.0`, `w_like = 1.5`, `w_share = 3.0`, `w_skip = -2.0`, `w_regret = -4.0`):
- **Video A (Thumbnail Clickbait):** `watch% = 0.65`, `like = 0.02`, `share = 0.005`, `skip = 0.25`, `regret = 0.18`
  $$\text{Score}_A = 2.0(0.65) + 1.5(0.02) + 3.0(0.005) - 2.0(0.25) - 4.0(0.18) = 1.30 + 0.03 + 0.015 - 0.50 - 0.72 = \mathbf{+0.125}$$
- **Video B (High-Satisfaction Tutorial):** `watch% = 0.55`, `like = 0.08`, `share = 0.03`, `skip = 0.05`, `regret = 0.01`
  $$\text{Score}_B = 2.0(0.55) + 1.5(0.08) + 3.0(0.03) - 2.0(0.05) - 4.0(0.01) = 1.10 + 0.12 + 0.09 - 0.10 - 0.04 = \mathbf{+1.170}$$
Under pure watch-time (`0.65 > 0.55`), clickbait Video A wins. Adding explicit skip and regret heads flips the ranking decisively (`+1.170` vs `+0.125`).

### Part B: Creator Reach Gini Check

Suppose `3` creators receive `[10, 10, 80]` impressions (`n = 3`, $\sum r_i = 100$). Pairwise absolute differences: $|10-10| + |10-80| + |10-80|$ (counted twice in ordered pairs) $= 2 \times (0 + 70 + 70) = 280$:
$$\text{Gini} = \frac{280}{2 \times 3 \times 100} = \frac{280}{600} \approx \mathbf{0.467}$$
If a new ranker pushes concentration to `[2, 3, 95]`, $\text{Gini} = \frac{2(1 + 93 + 92)}{600} = \mathbf{0.620}$, triggering creator-exploration adjustments even if aggregate watch-time stayed flat.

---

## 4. Minimal Production / Reference Pattern

```python
from __future__ import annotations

import random
from dataclasses import dataclass


def composite_video_score(preds: dict[str, float]) -> float:
    """Policy-decoupled multi-task fusion penalizing skips and session regret."""
    return (
        2.0 * preds.get("watch_pct", 0.0)
        + 1.5 * preds.get("like", 0.0)
        + 3.0 * preds.get("share", 0.0)
        - 2.0 * preds.get("skip", 0.0)
        - 4.0 * preds.get("regret", 0.0)
    )


def creator_gini(reaches: list[float]) -> float:
    """Compute Gini inequality coefficient across creator impression counts."""
    n = len(reaches)
    total = sum(reaches)
    if n == 0 or total <= 0:
        return 0.0
    diff_sum = sum(abs(ri - rj) for ri in reaches for rj in reaches)
    return diff_sum / (2.0 * n * total)


@dataclass
class ColdStartBandit:
    """Beta-Bernoulli Thompson Sampling for new-video exploration allocation."""

    alpha: dict[str, float]
    beta: dict[str, float]

    def sample(self, video_id: str, rng: random.Random) -> float:
        a = self.alpha.get(video_id, 1.0)
        b = self.beta.get(video_id, 1.0)
        return rng.betavariate(a, b)

    def update(self, video_id: str, success: bool) -> None:
        self.alpha[video_id] = self.alpha.get(video_id, 1.0) + (1.0 if success else 0.0)
        self.beta[video_id] = self.beta.get(video_id, 1.0) + (0.0 if success else 1.0)


def mmr_slate_rerank(
    candidates: list[str],
    scores: list[float],
    sim_fn,
    lam: float = 0.7,
    k: int = 10,
) -> list[str]:
    """Maximal Marginal Relevance slate diversification."""
    remaining = list(range(len(candidates)))
    selected: list[int] = []
    while remaining and len(selected) < k:
        if not selected:
            pick = max(remaining, key=lambda i: scores[i])
        else:
            pick = max(
                remaining,
                key=lambda i: lam * scores[i] - (1.0 - lam) * max(sim_fn(candidates[i], candidates[j]) for j in selected),
            )
        selected.append(pick)
        remaining.remove(pick)
    return [candidates[i] for i in selected]


if __name__ == "__main__":
    s_bait = composite_video_score({"watch_pct": 0.65, "like": 0.02, "share": 0.005, "skip": 0.25, "regret": 0.18})
    s_good = composite_video_score({"watch_pct": 0.55, "like": 0.08, "share": 0.03, "skip": 0.05, "regret": 0.01})
    assert abs(s_bait - 0.125) < 1e-6 and abs(s_good - 1.170) < 1e-6

    g = creator_gini([10.0, 10.0, 80.0])
    assert abs(g - (280.0 / 600.0)) < 1e-6

    bandit = ColdStartBandit(alpha={}, beta={})
    bandit.update("v_new", True)
    val = bandit.sample("v_new", random.Random(42))
    assert 0.0 <= val <= 1.0
    print(f"Clickbait: {s_bait:.3f} vs Good: {s_good:.3f} | Gini: {g:.3f} | Bandit draw: {val:.3f}")
```

---

## 5. Failure Modes, Tradeoffs & Reality

| Failure Mode | Symptom | Root Cause | Fix |
|---|---|---|---|
| **Watch-Time -> Radicalization Loop** | Sessions drift toward narrow, extreme clusters | Pure watch-time correlates with emotional arousal; high regret unpenalized | **Hard safety-cluster ceilings** + regret head + trajectory topic breaks |
| **Thumbnail Clickbait Gaming** | High CTR paired with `<10%` completion & abrupt exits | Ranking rewards clickbait before measuring short-exit dissatisfaction | Penalize `thumbnail-content divergence` + short-watch regret rate |
| **Slow Viral Amplification vs. Safety** | Breakout video waits 2h for ANN rebuild | Hourly batch indexing & historical engagement dominance | Gated `<30 min` trending lane requiring **multi-cluster organic spread** + safety check |
| **Network I/O Latency Bottleneck** | `<50 ms` GPU ranker blows `200 ms` budget | Fetching features for `500` videos from remote DB on each refresh | Cache `500` retrieval candidates (`10–15m`), item stats, and Flink user state in Redis |
| **Biased Offline Recall / Simulators** | Offline held-out accuracy rises while live satisfaction stalls | Evaluating against old policy's logs or circular simulators | Use clipped **IPW** on randomized traffic + **Team-Draft Interleaving** |

**What breaks first in practice:** **Feature/candidate caching under variable-length histories and viral safety races**. Instantaneously boosting any spiking video without checking audience cluster diversity and safety classifiers turns the viral fast lane into an amplification engine for coordinated brigading and policy violations.

---

## 6. Interview Angles

### [Easy] Why normalize Two-Tower embeddings and mine hard negatives during retrieval training?
L2-normalizing user and video vectors turns inner products into cosine similarity, preventing popular videos with large embedding magnitudes from dominating retrieval purely on norm. Because random in-batch negatives are trivially easy (`cooking vs. gaming`), adding **hard negatives** (same topic/creator, not watched) forces the towers to learn fine-grained taste boundaries.

**Cross-questions to expect:**
- *How do you represent a user whose watch history ranges from 1 to 10,000 videos, and a video with zero text metadata?* -> Truncate real-time attention (`SASRec`/Transformer) to the last `50–100` **contextualized** watches (including watch duration/skips, not bare IDs!) + $O(1)$ pooled long-term category histograms; encode text-less videos via **multimodal fusion** of shot-boundary keyframes (`ViT`), `mel-spectrogram` audio CNNs, and temporal motion blocks (`TimeSformer`).

**Trap:** Averaging all 10,000 video embeddings into one vector—averaging destroys recent sequential intent.

### [Medium] How do YouTube's Homepage and TikTok's For You Page differ architecturally, and how do you fix slow viral video pickup?
YouTube Homepage serves mixed-intent, largely logged-in browsing over heterogeneous lengths (`30s–4h`) with multi-signal objectives (`watch%`, `like`, `sub`, `surveys`), whereas TikTok FYP serves pure infinite-scroll short-form discovery with high anonymous/thin-identity traffic driven by immediate watch-through/scroll-away and real-time session embedding updates (`Monolith` collisionless streaming tables). To accelerate viral videos without blowing up ANN rebuilds, run a **gated trending fast-lane** (`Flink` velocity > `2 sigma` across **diverse, unlinked user clusters** + safety pass) alongside **Thompson Sampling** cold-start exploration.

**Cross-questions to expect:**
- *Why require cross-cluster spread before boosting a spiking video?* -> Single-cluster spikes often reflect bot rings or coordinated brigading rather than organic appeal.

**Trap:** Removing all indexing lag blindly—part of that lag buys time for Content ID and safety classifiers to vet uploads before mass distribution.

### [Hard] How do you detect and break the watch-time -> extremism pipeline, and evaluate quality offline when you only observe shown videos?
Label harmful topic clusters externally via policy teams (never solely from the recommender's own co-watch graph, which is circular!), enforce **hard score ceilings / eligibility gates** rather than soft weighted penalties (since high watch-time can otherwise outbid a small safety penalty), and break narrow session chains with topic diversity—balancing false-positive trajectory rates explicitly. Offline, never trust raw held-out watch recall (which rewards mimicking the old policy); use **clipped IPW** on randomized logged slices and **Team-Draft Interleaving** online before full A/B tests.

**Cross-questions to expect:**
- *Why not rely on a learned user-behavior simulator offline?* -> Simulators trained on biased historical logs reproduce the current policy's blind spots and are unfalsifiable offline.

**Trap:** Treating safety floors as soft linear penalty terms or relying purely on unclipped IPW (`1/p` variance explosion on low-rank slots).

---

## 7. Takeaways & Connections

- Balance depth against satisfaction using **MMoE multi-task ranking** (`watch%`, `like`, `share`, `skip`, `regret`), **hard safety ceilings**, and **Creator Gini + MMR** slate control.
- Solve `720K/day` upload cold start via **multimodal embeddings**, **KNN priors**, and **Beta-Bernoulli Thompson Sampling** within `<5 min` of upload.
- **Previous case:** [Recommendation System](11-recommendation-system.md) | **Back to module index:** [ML System Design README](../README.md).
- **Related foundations:** [News Feed Ranking](08-news-feed-ranking.md), [Embedding Pipelines for Search & RecSys](../../11-production-ml/07-embedding-pipelines-for-search-recsys.md), and [A/B Testing & Experimentation](../../04-evaluation/06-ab-testing-experimentation.md).
