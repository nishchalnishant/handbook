---
module: "01 — How LLMs Work Primer"
topic: "Instruction Tuning, RLHF, DPO & Data Quality"
subtopic: "SFT prompt masking, Reward Models, PPO KL leash, DPO, RLAIF, FineWeb & Annealing"
prerequisites: ["02-gpt3-scaling-laws-and-the-base-model.md"]
difficulty: "beginner"
tags: ["llm-primer", "sft", "rlhf", "dpo", "rlaif", "fineweb", "annealing", "alignment"]
status: "unread"
---
# Instruction Tuning, RLHF, DPO & Data Quality

```mermaid
flowchart TD
    BASE["Base Model (Completes Web Documents)"] --> DATA["Cleaner Pretraining + Annealing (FineWeb, Llama 3)"]
    DATA --> SFT["Stage 1: SFT / Instruction Tuning (Mask Prompt, Train Answer)"]
    SFT --> SPLIT{"Alignment Choice"}
    SPLIT -->|"Classic Online RLHF (2022)"| RM["Reward Model + PPO with KL Leash"]
    SPLIT -->|"Open Offline Recipe (2023-24)"| DPO["DPO / RLAIF (Implicit Log-Ratio Margin)"]
    RM & DPO --> CHAT["Helpful, Steerable Chat Assistant"]
```

## 1. The Problem & Intuition

A base model trained on trillions of web tokens knows an astonishing amount—and still makes a terrible assistant. Ask a base model `"Summarize this contract clause"` and it is just as likely to emit `"2. Translate the following paragraph"` because it learned document continuation, not conversational turn-taking.

Between 2021 and 2024, labs closed that gap through two breakthroughs that reshaped modern LLMs:

1. **Post-Training Behavior Shaping (SFT $\to$ RLHF $\to$ DPO):**
   - **Instruction Tuning / SFT (Supervised Fine-Tuning):** Show the model tens of thousands of `(user prompt, ideal assistant answer)` pairs. Suddenly the model snaps into assistant mode! **InstructGPT (2022)** famously showed that a **1.3B** post-trained model beat an untuned **175B** base GPT-3 in human preference ratings.
   - **RLHF (Reinforcement Learning from Human Feedback):** Demonstrations teach *format*, but humans disagree on *trade-offs* (concise vs. thorough, cautious vs. direct). Asking raters *"Is Answer A better than Answer B?"* is far easier than writing essays from scratch. Classic RLHF trained a **Reward Model** on those pairs and used **PPO** (an online RL optimizer) with a **KL leash** (a penalty keeping the model close to the SFT baseline) so it didn't exploit quirks in the reward model.
   - **DPO & Constitutional AI (2023–2024):** Classic PPO needed four models in memory at once and blew up easily. **DPO (Direct Preference Optimization)** eliminated the separate reward model and online RL loop by turning chosen-vs-rejected probability shifts into a direct supervised loss, while **Constitutional AI (RLAIF)** used AI critiques guided by written rules to generate preference pairs cheaply.

2. **Pretraining Data Quality & Annealing (2024):**
   Once open models like **LLaMA** and synthetic SFT (`Alpaca`, `Vicuna`) made post-training accessible on one GPU, teams discovered that **better tokens beat clever RL tricks**. Pipelines like **FineWeb** and **DCLM** stripped SEO spam and duplicates, while **late-stage annealing** (shifting the final slice of pretraining onto high-quality math, code, and textbooks as learning rate decays) boosted downstream intelligence across *every* post-training recipe.

## 2. First-Principles Mechanics & Math

### 2.1 Stage 1: SFT Prompt Masking (Same Loss, Targeted Tokens)

Supervised fine-tuning does **not** invent a new mathematical objective. It reuses next-token cross-entropy—with one critical implementation rule: **mask out the user's prompt tokens from the loss**.

Why? You want gradient updates to teach the model *how to write a great answer*, not waste capacity memorizing how users phrase questions. Because every single unmasked token sits directly inside the `<|user|> ... <|assistant|> ...` format you sample in production, just **10K–100K clean conversations** transform model behavior dramatically compared to trillions of messy web tokens. *(Warning: synthetic SFT distilled from a stronger teacher copies both the teacher's style and the teacher's blind spots.)*

### 2.2 Classic RLHF vs. DPO (How Preferences Move Weights)

Why add preference optimization after SFT? SFT treats every token of one human's answer as equally ideal. Preference training instead uses pairs $(x, y_w, y_l)$ where $y_w$ ("chosen") beat $y_l$ ("rejected"):

- **Classic RLHF (InstructGPT / ChatGPT):**
  1. Train a scalar **Reward Model** $r_\phi(x, y)$ so chosen completions score higher than rejected ones.
  2. Optimize the language model policy $\pi_\theta$ to maximize expected reward *minus a KL-divergence leash* back to the frozen SFT checkpoint $\pi_{\mathrm{SFT}}$:
     $$\max_\theta \; \mathbb{E}\big[r_\phi(x, y)\big] - \beta\,\mathrm{KL}\!\big(\pi_\theta(\cdot\mid x)\,\|\,\pi_{\mathrm{SFT}}(\cdot\mid x)\big)$$
  Without the $\beta$-weighted KL leash, the model quickly discovers **reward hacking**—emitting unnatural boilerplate or sycophantic fluff that scores high with the imperfect proxy $r_\phi$ while failing human users.

- **DPO (Direct Preference Optimization):**
  DPO algebraically solves that exact KL-constrained objective and substitutes the closed form back into the preference comparison, deleting the reward model and PPO loop entirely! It increases the relative probability gap between chosen $y_w$ and rejected $y_l$ *measured against a frozen reference checkpoint* $\pi_{\mathrm{ref}}$ (typically the SFT model):
  $$\Delta_{\mathrm{DPO}} = \beta \left(\log \frac{\pi_\theta(y_w\mid x)}{\pi_{\mathrm{ref}}(y_w\mid x)} - \log \frac{\pi_\theta(y_l\mid x)}{\pi_{\mathrm{ref}}(y_l\mid x)}\right), \qquad \mathcal{L}_{\mathrm{DPO}} = -\log \sigma(\Delta_{\mathrm{DPO}})$$
  Because DPO trains on a static dataset of pre-collected pairs, it is dramatically simpler and cheaper—**but** offline pairs go stale once $\pi_\theta$ drifts into new failure modes not covered in the pair set.

*(Want the full Bradley-Terry derivation, ORPO/KTO/SimPO comparisons, and loss-masking code? See [SFT & Instruction Tuning](../10-pretraining-alignment-and-reasoning/03-sft-and-instruction-tuning.md) and [Preference Tuning: RLHF, DPO & Variants](../10-pretraining-alignment-and-reasoning/04-preference-tuning-rlhf-dpo-and-variants.md).)*

### 2.3 Data Filtering & Annealing (Pretraining's 2024 Comeback)

Two data upgrades multiplied post-training quality without changing the transformer loss:
- **Quality Filtering & Deduplication (`FineWeb`, `DCLM`):** Remove boilerplate, duplicate scrapes, and benchmark leaks (`decontamination`) before spending trillions of FLOPs.
- **Late-Stage Annealing (`Llama 3`):** During the last ~5–10% of pretraining as the learning rate decays toward zero, up-weight high-signal math, code, and curated prose. Because final gradient steps dominate checkpoint behavior, annealing locks in sharper reasoning foundations before SFT even begins.

## 3. Worked Execution & Numerical Trace

### Trace A — SFT Loss Masking on One Chat Turn

Suppose a training sample is tokenized as:
`["<user>", "Capital", "of", "Peru", "?", "<asst>", "Lima", ".", "<eos>"]`

| Token Position | 1 | 2 | 3 | 4 | 5 | 6 | 7 | 8 | 9 |
|---|---|---|---|---|---|---|---|---|---|
| **Token** | `<user>` | `Capital` | `of` | `Peru` | `?` | `<asst>` | `Lima` | `.` | `<eos>` |
| **Loss Mask** | `0` | `0` | `0` | `0` | `0` | `0` | **`1`** | **`1`** | **`1`** |

Only positions 7–9 contribute gradients—including `<eos>` so the model learns *when to stop talking* instead of rambling into another simulated user turn!

### Trace B — DPO Margin & KL Leash Numbers

Take $\beta = 0.1$. Suppose for a prompt $x$, the frozen SFT reference $\pi_{\mathrm{ref}}$ assigns probability $0.20$ to both the chosen answer $y_w$ and rejected answer $y_l$. After a few DPO updates, the tuned model $\pi_\theta$ assigns $\pi_\theta(y_w|x) = 0.40$ ($\text{ratio} = 2.0$) and $\pi_\theta(y_l|x) = 0.10$ ($\text{ratio} = 0.5$):
1. **Implicit reward margin:**
   $$\Delta_{\mathrm{DPO}} = 0.1 \times \big(\ln(2.0) - \ln(0.5)\big) = 0.1 \times (0.693 - (-0.693)) = 0.139$$
2. **DPO probability & loss:**
   $$\sigma(0.139) = \frac{1}{1 + e^{-0.139}} \approx 0.535, \qquad \mathcal{L}_{\mathrm{DPO}} = -\ln(0.535) \approx 0.626$$
   As $\pi_\theta$ separates chosen from rejected further, $\sigma(\Delta_{\mathrm{DPO}}) \to 1$ and the gradient smoothly shrinks instead of pushing infinitely.
3. **Token-level KL leash check (why drift is priced):** If one token shifts from $\pi_{\mathrm{ref}} = 0.50$ to $\pi_\theta = 0.90$, its weighted KL contribution is $0.90 \times \ln(0.90 / 0.50) \approx 0.529\text{ nats}$. At $\beta = 0.1$, that drift costs $0.053$ of reward—preventing the model from abandoning coherent English just to game a noisy score.

## 4. Minimal Code Pattern

This Python 3.9+ diagnostic inspects **both** halves of post-training health: verifying SFT prompt-masking coverage (preventing wasted gradients on user prompts) and evaluating DPO implicit reward margins + KL drift against the frozen reference checkpoint:

```python
from __future__ import annotations
import math
from dataclasses import dataclass


@dataclass(frozen=True)
class PreferencePairStats:
    implicit_reward_chosen: float
    implicit_reward_rejected: float
    margin: float
    dpo_loss: float
    kl_penalty_chosen: float


def sft_active_token_fraction(roles: list[str]) -> tuple[int, int, float]:
    """Count how many tokens actually receive loss when prompt tokens are masked out."""
    total = len(roles)
    active = sum(1 for r in roles if r == "assistant")
    return active, total, round(active / max(1, total), 3)


def inspect_dpo_pair(
    beta: float,
    pi_w: float,
    ref_w: float,
    pi_l: float,
    ref_l: float,
) -> PreferencePairStats:
    """Diagnostic for one DPO preference pair plus beta*KL drift check on chosen sample."""
    r_w = beta * math.log(pi_w / ref_w)
    r_l = beta * math.log(pi_l / ref_l)
    margin = r_w - r_l
    prob = 1.0 / (1.0 + math.exp(-margin))
    loss = -math.log(prob)
    kl_penalty = beta * pi_w * math.log(pi_w / ref_w)
    return PreferencePairStats(
        implicit_reward_chosen=round(r_w, 4),
        implicit_reward_rejected=round(r_l, 4),
        margin=round(margin, 4),
        dpo_loss=round(loss, 4),
        kl_penalty_chosen=round(kl_penalty, 4),
    )


if __name__ == "__main__":
    turn_roles = ["user", "user", "user", "user", "assistant", "assistant", "assistant"]
    print("SFT active tokens:", sft_active_token_fraction(turn_roles))
    stats = inspect_dpo_pair(beta=0.1, pi_w=0.40, ref_w=0.20, pi_l=0.10, ref_l=0.20)
    print("DPO pair check:", stats)
```

## 5. Failure Modes, Tradeoffs & Production Reality

| Failure Mode | Symptom | Root Cause | Fix |
|---|---|---|---|
| **Wrong DPO reference checkpoint** | Loss oscillates wildly or model forgets chat formatting immediately | Used raw base model as $\pi_{\mathrm{ref}}$ when pairs use SFT chat templates | Always initialize both $\pi_\theta$ and $\pi_{\mathrm{ref}}$ from the exact SFT checkpoint |
| **Reward hacking / length bias** | Outputs balloon into bloated multi-paragraph essays for trivial questions | Human/AI raters favored longer, polite answers; policy exploits length proxy | Penalize verbosity in pairs, enforce KL leash, validate on concise tasks |
| **Over-refusal & sycophancy** | Refuses benign coding/security questions or agrees with false user claims | Preference data punished borderline refusals or rewarded flattering tone | Include nuanced safe-completion examples and disagreement counterexamples |
| **Synthetic SFT collapse** | Student model repeats identical phrasing ticks (`"Certainly! Here's..."`) | Trained too many epochs on single-teacher synthetic outputs | Mix diverse human + synthetic traces, deduplicate, cap epochs (1–3) |
| **Offline DPO staleness** | Same production hallucination persists even after adding more offline pairs | Current policy makes *new* errors never represented in static dataset | Sample fresh completions from current policy (iterated DPO / online RL) |

**What breaks first in a DIY post-training run?** Usually **data formatting or missing EOS/prompt masking**—not optimizer hyperparameters. One mismatched special token between training and inference (`<|eot_id|>` vs `<|endoftext|>`) causes an otherwise strong fine-tune to babble endlessly until hitting `max_tokens`.

## 6. Interview Angles

### Q1 (Easy): Why couldn't cleaner web pretraining alone turn GPT-3 into a reliable ChatGPT-style assistant?
**Answer:** Pretraining teaches the probability distribution of the internet—articles, quizzes, forums, and boilerplate—where questions are often followed by more questions or contradictory replies. **SFT (instruction tuning)** shifts the model into the `(prompt -> helpful answer + stop token)` interface using tens of thousands of clean demonstrations. **Preference tuning (RLHF / DPO)** then resolves subtle trade-offs among fluent answers (tone, conciseness, harmlessness) that demonstrations alone express inconsistently.

**Cross-questions to expect:**
- *Does RLHF inject new factual knowledge into the model?* -> Rarely; factual knowledge comes predominantly from pretraining. Post-training controls *how* and *when* existing knowledge is expressed (and when to abstain).

**Trap:** Conflating SFT ("imitate a single good answer") with RLHF/DPO ("rank two answers so the policy learns what to prefer and what to avoid").

### Q2 (Medium): What complexity did DPO eliminate from InstructGPT's 3-stage RLHF stack, and what limitation did it trade in return?
**Answer:** Classic InstructGPT RLHF required training a separate **Reward Model** on preference pairs and running **online PPO**—generating rollouts from the policy while coordinating an actor, critic, reference model, and reward model in GPU memory. **DPO** algebraically rewrites the optimal KL-constrained policy so the reward becomes an implicit log-probability ratio against a frozen SFT reference, collapsing preference alignment to a simple supervised binary logistic loss over offline pairs. The tradeoff is **off-policy staleness**: DPO only optimizes over completions already written in its static dataset, whereas online RL samples and corrects errors produced by the *current* evolving policy.

**Cross-questions to expect:**
- *What happens if you drop the frozen reference model $\pi_{\mathrm{ref}}$ or set $\beta$ too small?* -> Without the anchor to $\pi_{\mathrm{ref}}$, the model drifts off-distribution into gibberish or degenerates on out-of-domain prompts.

**Trap:** Claiming DPO "doesn't have a reward or KL constraint." Both are baked algebraically into the implicit log-ratio $\beta \log(\pi_\theta / \pi_{\mathrm{ref}})$.

### Q3 (Hard): A team fine-tuned an open 8B model with synthetic SFT + DPO, yet it keeps rambling past answers and failing multi-step coding tasks. Diagnose the likely bugs across the stack.
**Answer:** Three distinct culprits map to different rows: (1) **Rambling past answers** almost always traces to **chat-template / `<eos>` token mismatch** or unmasked user prompts during SFT—check loss masking and exact stop-token alignment between training and vLLM/serving config; (2) **Plateau on multi-step coding** reflects the limit of **offline preference tuning**: human/AI preference pairs reward plausible-looking code rather than execution correctness, which requires **verifiable-reward RL** (Lesson `04`) or better code annealing data during pretraining; (3) **Mode collapse / generic phrasing** comes from over-training on narrow single-teacher synthetic SFT traces.

**Cross-questions to expect:**
- *If pretraining is so much larger than SFT, why did 2024 data papers like FineWeb and annealing move coding/math benchmarks more than tweaking DPO loss?* -> SFT/DPO steer surface format and selection among capabilities the base model already holds; cleaner code/math annealing directly builds the underlying representations those stages draw from.

**Trap:** Tweaking DPO's $\beta$ hyperparameter for weeks when the actual bug is missing `<eos>` masking or trying to teach algorithmic reasoning via style preferences.

## 7. Takeaways & Connections

- **Post-training is small in tokens, huge in distribution:** Masking prompt tokens in SFT teaches the assistant interface (`prompt -> reply -> stop`); preference tuning optimizes relative quality.
- **RLHF vs. DPO:** Classic RLHF trains a Reward Model + online PPO with a KL leash; DPO turns that into an offline log-ratio loss against a frozen SFT reference.
- **Clean tokens + annealing matter:** FineWeb-style filtering and late-stage code/math annealing lift every downstream post-training run.
- **Next:** See why preference models hit a wall on math and code—and how verifiable rewards + the unified 6-row training stack solve it—in [Reasoning Models & the 2026 Training Stack](./04-reasoning-models-and-the-2026-training-stack.md).
- **Full math & variants:** [SFT & Instruction Tuning](../10-pretraining-alignment-and-reasoning/03-sft-and-instruction-tuning.md) and [Preference Tuning: RLHF, DPO & Variants](../10-pretraining-alignment-and-reasoning/04-preference-tuning-rlhf-dpo-and-variants.md).
