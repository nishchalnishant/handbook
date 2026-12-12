---
module: "13 — ML System Design"
topic: "Content Moderation System"
subtopic: "Perceptual Hashing, Multimodal Cascades, Policy Routing & Unbiased Prevalence"
prerequisites: ["../01-ml-system-design-framework.md", "../02-ml-engineering-and-patterns.md"]
difficulty: "hard"
tags: ["system-design", "trust-and-safety", "content-moderation", "multimodal", "photodna", "hitl"]
status: "unread"
---
# Multimodal Content Moderation System Design

```mermaid
flowchart LR
    UP["UGC Upload<br/>(500M+ / Day, 30K Peak QPS)"] --> HASH["Ingest Perceptual Hash<br/>(PhotoDNA / MD5 in FAISS <10 ms)"]
    HASH -->|"Known CSAM / Bad"| ZT["Immediate Hold + NCMEC<br/>(<1 s Action SLA)"]
    HASH -->|"No Hash Match"| MM["Parallel Multimodal Classifiers<br/>(XLM-RoBERTa + CNN/ViT + Whisper)"]
    MM --> CM["Cross-Modal Consistency<br/>& Policy Router"]
    CM -->|"Clear Safe / Low Spam"| PUB["Distribute / Auto-Throttle"]
    CM -->|"Uncertain / High Reach / 2% Audit"| HITL["Active-Learning Review Queue<br/>(2h P1 -> 72h P3 + Wellness Caps)"]
    HITL -->|"Versioned Policy Labels"| EVAL["Horvitz-Thompson Prevalence<br/>& Weekly Model Retrain"]
```

## 1. The Problem & Intuition

At UGC platform scale (`500M+` uploads/day, `~6K` sustained / `30K` peak QPS across `100+` languages), content moderation must block known severe harms like CSAM and imminent violence in **`<1 second`** while avoiding false takedowns of news, satire, and political speech.

Three properties make content moderation fundamentally harder than fraud detection:
1. **Ambiguous, shifting policy:** `"I'm going to kill this presentation"` is benign while subtle dog-whistles or coordinated image+text overlays (`benign photo + hateful caption`) evade single-modality rules—and platform rules shift abruptly during elections or conflicts.
2. **Symmetric political & safety error costs:** False negatives expose users to real-world harm; false positives silence legitimate speech (and trigger regulatory scrutiny under EU DSA / NetzDG).
3. **Evaluation & feedback traps:** You cannot measure platform violation **prevalence** from classifier output (circular!) or reversal appeals (self-selected!), and human moderators reviewing traumatic queues require strict exposure caps and blurred previews.

---

## 2. First-Principles Mechanics

### Ingestion Hashing + Multimodal Cascade

- **Perceptual Hashing (`<10 ms` at ingestion):** **PhotoDNA** (144-byte DCT perceptual hash robust to crop/resize/re-encode) indexed in `FAISS IVF` catches known CSAM before any neural classifier runs, tuned for **near-zero false positives** (false NCMEC legal referrals are catastrophic) while novel variants fall through to ML.
- **Text (`<50–100 ms` P99):** Distilled **multilingual multi-label Transformer** (`XLM-RoBERTa` across `~100` languages) with `Sigmoid` heads (posts often violate hate speech + harassment simultaneously), conversation thread context, and temperature calibration.
- **Image & Video (`<200 ms` image; `<30 s` video):** Two-stage cascade—fast `ResNet-50`/`EfficientNet` (`<50 ms`) exits clear safe (`<0.1`) or clear severe (`>0.95`), escalating borderline (`0.3–0.7`) to `ViT-L/16 + OCR`. Video uses hierarchical sampling (`1 fps` baseline -> `5 fps` if `>0.3` -> all frames + `Whisper` audio transcription if `>0.6`).
- **Cross-Modal Consistency & CIB:** Large gaps between modalities (`benign image + violent audio/OCR`) boost suspicion; **Coordinated Inauthentic Behavior (CIB)** clusters near-duplicate text via `MinHash LSH` and flags synchronized new accounts.

### Severity Routing, Policy Versioning & Unbiased Evaluation

Route scores combined with reach (`follower_count`) and prior strikes into explicit SLAs (`<1 s` auto-remove zero-tolerance -> `2h` high-severity hold -> `24h/72h` borderline distribute + audit). Tag every training label with its **policy version** (`policy_v3`)—never mix pre- and post-policy labels without conditioning, and shadow-flag forward rather than mass-removing old posts retroactively.

Measure true harm via **stratified random sampling + Horvitz-Thompson prevalence estimation** over score deciles (explicitly oversampling the huge low-score tail where rare missed violations can sum to massive total views!), alongside **Proactive Rate (`>95%`)** and audited **Over-Removal Rate (`<5%`)**.

---

## 3. Worked Numerical / Trace Example

Suppose a platform serves `100,000,000` daily content views divided into three model-score strata, and expert adjudicators audit a stratified sample of `2,000` posts (`1,000` from high-score, `500` from mid-score, `500` from low-score):

| Score Stratum | Traffic Share ($w_h$) | Views ($N_h$) | Audited Sample ($n_h$) | Confirmed Violations ($k_h$) | Stratum Rate ($\hat{p}_h$) |
|---|---|---|---|---|---|
| **High (`>= 0.70`)** | `0.01` (`1%`) | `1,000,000` | `1,000` | `400` | `0.400` (`40.0%`) |
| **Mid (`0.30–0.70`)** | `0.04` (`4%`) | `4,000,000` | `500` | `25` | `0.050` (`5.0%`) |
| **Low (`< 0.30`)** | `0.95` (`95%`) | `95,000,000` | `500` | `1` | `0.002` (`0.2%`) |

1. **Unbiased Stratified Prevalence Estimate:**
   $$\hat{P} = \sum_h w_h \hat{p}_h = (0.01 \times 0.400) + (0.04 \times 0.050) + (0.95 \times 0.002) = 0.0040 + 0.0020 + 0.0019 = 0.0079\text{ (0.79\%)}$$
2. **Why the Low-Score Tail Dominates Harm:**
   Notice the Low stratum has only a `0.2%` violation rate—yet across `95M` views, it accounts for `0.0019 / 0.0079 = 24.1%` of all violating views (`190,000` views)! Without allocating a uniform `1%–2%` exploration/audit slice into the low-score tail, the system is completely blind to `~1/4` of platform harm and never gathers negatives/positives to fix model blind spots.

---

## 4. Minimal Production / Reference Pattern

```python
from __future__ import annotations

import math
from dataclasses import dataclass


@dataclass(frozen=True)
class ModerationDecision:
    action: str  # "REMOVE", "HOLD_REVIEW", "DISTRIBUTE_AUDIT", "DISTRIBUTE"
    tier: str
    priority: float


def cross_modal_fusion(text_score: float, image_score: float, audio_score: float) -> float:
    """Boost score when one modality strongly contradicts benign companion media."""
    scores = [text_score, image_score, audio_score]
    peak = max(scores)
    gap = peak - min(scores)
    if peak > 0.70 and gap > 0.50:
        return min(1.0, peak * 1.15)
    return peak


def route_moderation(
    scores: dict[str, float],
    prior_violations: int,
    follower_count: int,
    is_verified_news: bool = False,
) -> ModerationDecision:
    """Severity-tiered policy routing with news/context guardrails."""
    if scores.get("csam", 0.0) > 0.85 or scores.get("imminent_violence", 0.0) > 0.85:
        return ModerationDecision("REMOVE", "zero_tolerance", 1.0)

    max_score = max(scores.values(), default=0.0)
    priority = max_score
    if prior_violations > 2:
        priority *= 1.3
    if follower_count > 100_000:
        priority *= 1.2
    priority = min(priority, 1.0)

    # Newsworthy graphic content: hold/label via human review rather than auto-delete
    if scores.get("graphic_violence", 0.0) > 0.65 and is_verified_news:
        return ModerationDecision("HOLD_REVIEW", "newsworthy_expedited", priority)
    if scores.get("hate_speech", 0.0) > 0.65:
        return ModerationDecision("HOLD_REVIEW", "high_severity", priority)
    if max_score > 0.30:
        return ModerationDecision("DISTRIBUTE_AUDIT", "borderline", priority)
    return ModerationDecision("DISTRIBUTE", "clean", priority)


def stratified_prevalence_ci(strata: list[tuple[float, int, int]]) -> tuple[float, float, float]:
    """Compute weighted Horvitz-Thompson prevalence and 95% CI from (weight, n, positives)."""
    est = 0.0
    var = 0.0
    for weight, n, pos in strata:
        if n <= 0:
            raise ValueError("Sample size n must be positive.")
        p_h = pos / n
        est += weight * p_h
        var += (weight ** 2) * (p_h * (1.0 - p_h) / n)
    margin = 1.96 * math.sqrt(var)
    return est, max(0.0, est - margin), min(1.0, est + margin)


if __name__ == "__main__":
    fused = cross_modal_fusion(text_score=0.82, image_score=0.05, audio_score=0.10)
    assert abs(fused - 0.943) < 1e-6, fused

    dec = route_moderation({"graphic_violence": 0.78}, prior_violations=0, follower_count=500_000, is_verified_news=True)
    assert dec.action == "HOLD_REVIEW" and dec.tier == "newsworthy_expedited"

    prev, lo, hi = stratified_prevalence_ci([(0.01, 1000, 400), (0.04, 500, 25), (0.95, 500, 1)])
    assert abs(prev - 0.0079) < 1e-6, prev
    print(f"Fused score: {fused:.3f} | Route: {dec} | Prevalence: {prev:.4%} (95% CI {lo:.4%}–{hi:.4%})")
```

---

## 5. Failure Modes, Tradeoffs & Reality

| Failure Mode | Symptom | Root Cause | Fix |
|---|---|---|---|
| **Low-Resource Language Blindness** | Severe hate speech spreads unchecked in Burmese/Swahili | `95%+` training labels in English; zero local policy reviewers | Cross-lingual `XLM-RoBERTa` + `2x` active-learning boost + per-language prevalence SLAs |
| **Circular / Appeal-Only Eval** | Dashboards look clean while real-world harm or silent over-removal rises | Measuring prevalence via classifier flags or self-selected appeals | Stratified random sampling + adjudicated panels (`kappa > 0.7`) + Horvitz-Thompson CI |
| **Adversarial Obfuscation** | `h4t3`, Cyrillic homoglyphs, text-in-image, benign-frame sandwiches bypass filters | Raw token matching and fixed `1 fps` frame sampling | Unicode `NFKC` normalization, mandatory image OCR, motion-adaptive frame sampling, CIB graph clustering |
| **Policy Drift Batch Poisoning** | Post-election accuracy drops; contradictory decisions | Pre- and post-policy labels mixed blindly in retraining | Version-tag every label; condition on `policy_version` or relabel shifted slice |
| **Moderator Burnout / Trauma** | High reviewer turnover and collapsing `kappa` agreement | Uncapped graphic queues without previews or rotation | `4h/day` severe-queue caps, blurred/muted previews, zero-penalty escalation |

**What breaks first in practice:** **Context-blind auto-removal** on news/counter-speech and **under-resourced non-English markets**. Automated classifiers cannot separate documentary reporting of war crimes from glorification—routing high-reach or newsroom items to expedited human review with context beats instant auto-takedowns every time.

---

## 6. Interview Angles

### [Easy] How do you guarantee <1 second action on known CSAM at 500M uploads/day?
Keep heavy ML out of the critical path for known material. At upload ingestion, compute a perceptual hash (**PhotoDNA**, robust to crops, resizes, and re-encoding) and query an in-memory **FAISS IVF** index in `<10 ms`. Tune the match threshold for near-zero false positives (wrongful legal referrals are catastrophic), immediately holding matches and queuing NCMEC reporting, while novel variants fall through to the `<200 ms` image/video ML cascade.

**Cross-questions to expect:**
- *What if an adversary mirrors or overlays text to break PhotoDNA?* -> Index augmented flipped/rotated hashes and run OCR + text matching alongside visual hashing.

**Trap:** Claiming the `ViT` classifier handles `<1 s` CSAM enforcement across `30K QPS` directly.

### [Medium] How do you stop feedback loops where content the model misses never enters review?
Never allocate `100%` of human review capacity by descending model risk score. Treat the queue as an explore-exploit bandit: reserve a thin uniform **exploration/audit slice** (`~1%–2%` sampling frame subsampled to fit reviewer capacity) across low-score strata, combined with **active-learning uncertainty sampling** (`1 - |2p - 1|`) boosted for low-resource languages and newly updated policies.

**Cross-questions to expect:**
- *Can't you rely on user reports to catch low-score misses?* -> User reports share blind spots (harassment in closed groups or minority languages often goes unreported), though high-volume reports do boost reactive queue priority.

**Trap:** Sampling `2%` of `500M/day` (`10M/day`) literally without subsampling to reviewer capacity.

### [Hard] Platform policy adds a new hate-speech category. How do you update the model without breaking consistency?
Version-tag every label (`policy_v1`, `policy_v2`), draw an adjudicated sample under the new rules to measure `kappa` against old labels (sliced by topic/language, since aggregate `kappa` hides localized flips), and **condition or relabel the affected slice** rather than discarding all historical data or mixing conflicting labels blindly. Deploy the updated model in **shadow mode** first over recent content, queuing newly-flagged items for review rather than retroactively mass-removing posts uploaded in good faith under the prior policy.

**Cross-questions to expect:**
- *Why not measure classifier improvement using user appeal reversal rate?* -> Appeals suffer severe selection bias—many wronged users never appeal, and correctly-removed bad actors rarely appeal. Use stratified human audits instead.

**Trap:** Mixing pre- and post-policy training batches or retroactively auto-deleting old posts without review.

---

## 7. Takeaways & Connections

- Moderation at scale runs a **perceptual-hash -> fast CNN/distilled LLM -> heavy multimodal ViT/OCR -> severity router** cascade, backed by **CIB network clustering**.
- Measure true harm with **Horvitz-Thompson stratified audits** (including the low-score tail), version-tag every policy label, and protect human reviewers operationally.
- **Previous case:** [Clinical ML System](06-clinical-ml-system.md) | **Next case:** [News Feed Ranking](08-news-feed-ranking.md).
- **Related foundations:** [Governance, Safety & LLM Bridge](../../12-responsible-ai/03-governance-safety-and-llm-bridge.md), [ML Engineering & Patterns](../02-ml-engineering-and-patterns.md), and [Adversarial Robustness](../../12-responsible-ai/02-adversarial-robustness.md).
