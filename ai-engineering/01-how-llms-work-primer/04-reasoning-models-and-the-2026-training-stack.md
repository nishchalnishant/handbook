---
module: "01 — How LLMs Work Primer"
topic: "Reasoning Models and the 2026 Training Stack"
subtopic: "RLVR, o1, DeepSeek-R1, GRPO, Distillation, and the 6-Row Report-Filing Stack"
prerequisites: ["03-instruction-tuning-and-rlhf.md"]
difficulty: "beginner"
tags: ["llm-primer", "reasoning", "rlvr", "grpo", "deepseek-r1", "distillation", "training-stack"]
status: "unread"
---
# Reasoning Models & the 2026 Training Stack

```mermaid
flowchart TD
    PRE["1. Pretrain (Next-Token on Filtered Web/Code/Math)"] --> MID["2. Mid-Train & Anneal (Clean Mix + Longer Context)"]
    MID --> SFT["3. SFT (Chat Format, Tool Calls, Cold-Start Traces)"]
    SFT --> PREF["4. Preference Tuning (DPO / Online RLHF for Tone & Helpfulness)"]
    PREF --> RLVR["5. Reasoning RL (RLVR / GRPO against Unit Tests & Math Graders)"]
    RLVR --> DIST["6. Distill & Safety Pass (SFT Verified Traces into Small Models)"]
```

## 1. The Problem & Intuition

Preference tuning (RLHF and DPO) solved helpful chat tone—and then hit a wall on hard math, debugging, and multi-constraint logic. Why? Because neither human raters nor learned reward models can reliably audit a 40-step mathematical proof or a subtle concurrency patch. Optimizing against human impressions rewards answers that *look* careful and confident, not answers that are *true*.

In late 2024 and early 2025, two breakthroughs unlocked a new scaling axis—**test-time compute**:

1. **RLVR (Reinforcement Learning with Verifiable Rewards):** On code, math, SQL, and formal verification, you do not need a fuzzy reward model. A compiler, unit test suite, or exact answer checker tells you unambiguously whether the solution passed (`1`) or failed (`0`). OpenAI's **o1** proved that training a model with RL against verifiable outcomes makes it spontaneously learn to spend extra thinking tokens—planning, backtracking, and catching its own mistakes—before printing the final answer. **DeepSeek-R1** then published an open recipe using **GRPO (Group Relative Policy Optimization)** and **trace distillation** to transfer reasoning habits down to smaller models.
2. **The Converged 6-Stage Training Stack:** Today, frontier labs publish reports full of shifting marketing terms (*"post-trained"*, *"aligned"*, *"reasoner"*). Yet underneath, virtually every modern LLM follows the same **6-stage dependency stack**—and you can decode any new research paper in 30 seconds simply by asking: **what is the loss objective, what is the grader, and what dataset distribution ran?**

## 2. First-Principles Mechanics & Math

### 2.1 GRPO: Replacing PPO's Giant Critic with Group Contrast

Classic PPO required training a second transformer-sized **critic (value) network** alongside the policy just to estimate *"how well should the model score on this question?"* **GRPO** eliminates that critic network completely:

1. For one verifiable prompt $x$, sample a **group** of $G$ candidate solutions $(y_1, \dots, y_G)$ from the current policy.
2. Grade each completion with the programmatic verifier (unit tests / math checker) to get scores $r_1, \dots, r_G$.
3. Compute each sample's relative advantage purely against its siblings in the **same prompt group**:
   $$A_i = \frac{r_i - \mathrm{mean}(r)}{\mathrm{std}(r)}$$

Solutions that beat the group average ($A_i > 0$) get reinforced; solutions below average ($A_i < 0$) get suppressed—still tethered by a light KL penalty to a reference model so the chain of thought doesn't degrade into unreadable gibberish.

**Cold-Start SFT vs. R1-Zero & Distillation:** DeepSeek's `R1-Zero` ablation proved pure RLVR on a base model could invent self-correction all by itself, but produced messy, language-mixing thoughts. Adding a small **cold-start SFT** pass on clean readable traces before GRPO kept thoughts readable. Once the giant RL model finishes training, labs sample thousands of verified reasoning traces and **distill** them into smaller 7B–32B models via ordinary SFT—buying reasoning behavior without paying RL search costs on small models that rarely stumble upon hard proofs alone.

### 2.2 The 6-Row Report-Filing Stack

Whenever a new model technical report lands, ignore the press release and file every training claim into one of these six rows:

| Stage | Objective | Grader / Signal | What It Buys | What It Cannot Fix |
|---|---|---|---|---|
| **1. Pretrain** | Next-token cross-entropy | Raw corpus (filtered web, code, books) | World knowledge, syntax, coding fluency | Chat turn-taking, refusal calibration |
| **2. Mid-Train / Anneal** | Next-token cross-entropy | High-signal code/math slice + longer sequences | Sharp base capabilities & long-context window (e.g., 128K+) | Instruction following |
| **3. SFT** | Next-token on assistant tokens | `(prompt, demonstration)` pairs | Chat template, tool-call syntax, readable thought format | Ranking subtle tradeoffs; hard search |
| **4. Preference** | Pairwise logistic (DPO) or online RLHF | Human or AI comparison pairs | Tone, helpfulness, conciseness, balanced refusals | Verifying 40-step logic where judges are fooled |
| **5. Reasoning RL** | Group-relative policy gradient (GRPO) | Programmatic verifier (tests, math, schema) | Self-correction, test-time search, hard coding/math accuracy | Open-ended creative writing (no unit test exists!) |
| **6. Distill & Safety** | SFT on verified traces + safety tuning | Saved teacher traces + policy compliance checks | Fast, cheap 7B–32B reasoners safe to ship | Solving problems far outside the teacher's verified domains |

*(For the full GRPO token-level objective, KL estimators, and test-time MCTS / best-of-$N$ tradeoffs, see [Reasoning Models & Test-Time Compute](../10-pretraining-alignment-and-reasoning/05-reasoning-models-and-test-time-compute.md) and [Open Research Fronts & Failure Triage](../10-pretraining-alignment-and-reasoning/06-open-research-fronts-and-failure-triage.md).)*

## 3. Worked Execution Trace

### Trace A — GRPO Group Scoring on One Coding Prompt

Suppose we sample $G = 4$ candidate patches for a single coding prompt and run `pytest`:
- Verifier rewards: $r = [1.0,\; 0.0,\; 0.0,\; 1.0]$ (2 pass, 2 fail).
- Group mean: $\mu = 0.50$. Population standard deviation: $\sigma = \sqrt{\frac{4 \times (0.5)^2}{4}} = 0.50$.
- Normalized advantages:
  $$A = \left[\frac{1-0.5}{0.5},\; \frac{0-0.5}{0.5},\; \frac{0-0.5}{0.5},\; \frac{1-0.5}{0.5}\right] = [+1.0,\; -1.0,\; -1.0,\; +1.0]$$
- Now trace the edge case: suppose a prompt is *too hard* and all 4 rollouts fail ($r = [0, 0, 0, 0]$), or *too easy* and all 4 pass ($r = [1, 1, 1, 1]$). Then $\sigma = 0$: **there is zero contrast in the group**, so the trainer must skip that group (dividing by $\approx 0$ explodes gradients, and zero contrast wastes rollout compute!).

### Trace B — Token Scale & Filing Real Report Claims

1. **Why tiny post-training stages transform huge base models:**
   $$\frac{10 \times 10^{12}\text{ pretrain tokens}}{1 \times 10^{9}\text{ SFT tokens}} = 10{,}000\times$$
   Even a 200B-token mid-train is just **2%** of pretraining, and 1B SFT tokens is **0.01%**. Post-training dominates product behavior not through token volume, but because 100% of its tokens live in the exact chat/tool/thinking format used at inference.
2. **Filing 3 common report claims without getting fooled:**
   - *"Extended context window from 8K to 128K with RoPE rescaling"* $\to$ **Row 2 (Mid-train)**, *not* a new architecture or RL stage.
   - *"Trained with RL against sandboxed compiler execution"* $\to$ **Row 5 (Reasoning RL / RLVR)**, because the grader is deterministic code execution.
   - *"Small 8B model gained o1-style `<think>` blocks using 800K curated reasoning traces"* $\to$ **Row 6 (Distillation via SFT)**, *not* RL run directly on the 8B weights!

## 4. Minimal Code Pattern

This Python 3.9+ diagnostic computes **GRPO group advantages**, flags zero-contrast wasted rollout groups across a batch of prompts, and calculates the **test-time compute cost multiplier** when hidden reasoning tokens are billed at output pricing:

```python
from __future__ import annotations
from dataclasses import dataclass
from typing import Optional


@dataclass(frozen=True)
class GRPOBatchReport:
    advantages_by_prompt: list[Optional[list[float]]]
    active_groups: int
    skipped_zero_contrast: int
    signal_efficiency: float


def analyze_grpo_batch(prompt_rewards: list[list[float]]) -> GRPOBatchReport:
    """Compute per-prompt GRPO advantages and measure wasted zero-contrast groups."""
    out: list[Optional[list[float]]] = []
    skipped = 0
    for rewards in prompt_rewards:
        g = len(rewards)
        if g < 2:
            out.append(None)
            skipped += 1
            continue
        mean = sum(rewards) / g
        var = sum((r - mean) ** 2 for r in rewards) / g
        if var == 0.0:
            out.append(None)  # All pass or all fail -> skip instead of dividing by zero
            skipped += 1
            continue
        std = var ** 0.5
        out.append([round((r - mean) / std, 3) for r in rewards])

    total = len(prompt_rewards)
    active = total - skipped
    return GRPOBatchReport(
        advantages_by_prompt=out,
        active_groups=active,
        skipped_zero_contrast=skipped,
        signal_efficiency=round(active / max(1, total), 3),
    )


def reasoning_cost_ratio(n_in: int, n_vis: int, n_think: int, out_to_in_price: float = 4.0) -> float:
    """Cost multiplier of a reasoning call vs. a standard call (thinking billed at P_out)."""
    standard_units = n_in + out_to_in_price * n_vis
    reasoning_units = n_in + out_to_in_price * (n_vis + n_think)
    return round(reasoning_units / max(1.0, standard_units), 2)


if __name__ == "__main__":
    batch = [
        [1.0, 0.0, 0.0, 1.0],  # Mixed -> strong contrast
        [0.0, 0.0, 0.0, 0.0],  # Too hard -> zero contrast, skipped
        [1.0, 1.0, 1.0, 1.0],  # Saturated -> zero contrast, skipped
        [1.0, 0.5, 0.0, 0.5],  # Partial credit verifier -> valid contrast
    ]
    print(analyze_grpo_batch(batch))
    print("Cost multiplier (1,000 in, 200 vis, 2,500 think):", reasoning_cost_ratio(1000, 200, 2500))
```

## 5. Failure Modes, Tradeoffs & Production Reality

| Failure Mode | Symptom | Root Cause | Fix |
|---|---|---|---|
| **Saturated or impossible GRPO prompts** | Training stalls despite huge GPU rollout spend | Zero-contrast groups (`all 1s` or `all 0s`) yield $\sigma = 0$ and skipped updates | Curriculum-filter prompts to medium pass rates (20%–80%) before RL rollouts |
| **Verifier gaming / reward hacking** | Unit tests pass, yet patch hard-codes test expectations or skips edge cases | Grader has loopholes (weak tests, visible test assertions) | Hold out hidden property/fuzz tests and check invariants |
| **Reasoning overthinking on easy UX** | Simple `"Classify this email"` takes 9 seconds and bills 2,000 hidden tokens | Routing low-entropy tasks to a reasoning model by default | Use a standard mini model for extraction/chat; route only hard logic to reasoners |
| **Applying RLVR to open-ended writing** | Essays become formulaic and stiff | Replaced verifier with an LLM rubric judge (reintroducing reward hacking!) | Keep subjective style in Row 4 (preference tuning); reserve Row 5 for verifiable tasks |
| **Distilled student outside teacher domain** | Small 8B reasoner writes long confident `<think>` traces that hallucinate | Student imitated thinking syntax via SFT without learning search outside verified domains | Evaluate distilled models strictly per domain; pair with RAG & validators |

**What breaks first when deploying reasoning models in production?** **Token budget truncation (`max_completion_tokens`) and TTFT expectations.** Hidden thinking tokens eat out of the *exact same* completion token budget as the visible answer—and delay the very first streamed user token until thinking finishes.

## 6. Interview Angles

### Q1 (Easy): Why did GRPO/RLVR succeed on math and coding tasks where classic RLHF plateaued?
**Answer:** Classic RLHF trains against human preferences or a learned reward model—both of which struggle to judge deep multi-step correctness and instead reward surface fluency. **RLVR** swaps out the fuzzy judge for an objective programmatic verifier (unit tests, compilers, symbolic math checkers), and **GRPO** scores multiple sampled solutions per prompt against their own group average—teaching the model to spend extra test-time tokens verifying, backtracking, and self-correcting until the checker passes.

**Cross-questions to expect:**
- *Is "chain-of-thought prompting" the same as a reasoning model?* -> No. Prompting steers patterns already present in a model; RLVR actively reshapes weights so extended self-correcting search becomes high-probability behavior.

**Trap:** Applying GRPO with a "helpful writing quality" LLM judge and claiming you don't have reward-model bias—an LLM judge *is* a learned preference proxy.

### Q2 (Medium): Why do labs distill reasoning traces from a giant RL model into an 8B model via SFT instead of running GRPO directly on the 8B model?
**Answer:** If an 8B model solves a hard coding problem `0%` of the time initially, every GRPO group of samples returns `[0, 0, 0, 0]`—zero contrast, zero gradient, and wasted GPU rollouts. A massive frontier reasoner can discover valid paths cleanly; once verified, saving those traces and running plain **SFT distillation** onto the 8B student teaches the reasoning habit in a single sequence pass without needing the student to stumble onto solutions from scratch.

**Cross-questions to expect:**
- *When can you run GRPO directly on a small model?* -> On domains where the base 7B–8B model already achieves a non-trivial pass rate (say 15%–60%) so sampled groups contain both passes and failures.

**Trap:** Saying a distilled 8B reasoning model "learned to search via RL." Its weights only ran supervised imitation on saved teacher traces.

### Q3 (Hard): A vendor pitches a new model trained with "proprietary next-gen alignment and long-context reasoning." What 4 diagnostic questions pinpoint what actually changed in their 6-stage stack?
**Answer:** Ask directly for the objective, grader, and data behind the claim: (1) **Long context:** Was context length extended via **Row 2 mid-training** (annealing at full sequence length with adjusted RoPE), or just bolted onto short SFT? (2) **"Alignment":** Did Row 4 use offline **DPO** pairs or **on-policy RL**? (3) **"Reasoning":** What fraction of training used **Row 5 verifiable checks** vs. rubric judges—and were hidden reasoning tokens trained end-to-end? (4) **Small tier:** Is the small model **Row 6 distilled** via SFT or trained with direct RL? Mapping those four answers drops every buzzword neatly into Rows 1–6.

**Cross-questions to expect:**
- *If they bolted 128K context on solely during Row 3 SFT, what failure shows up immediately?* -> "Lost in the middle" attention collapse on multi-document retrieval beyond the original pretrain context length.

**Trap:** Treating every new model release as a brand-new learning algorithm when 95% of announcements adjust data mixes, verifier coverage, or stage scaling inside the same 6 rows.

## 7. Takeaways & Connections

- **RLVR + GRPO unlocked test-time compute:** Sampling groups scored by deterministic checkers eliminates PPO's critic network and teaches models to verify before answering.
- **Distillation moves capability down the size ladder:** Pay expensive RL search once on a frontier model, then SFT smaller models on verified traces.
- **Read any paper through the 6-row stack:** Pretrain $\to$ Mid-train/Anneal $\to$ SFT $\to$ Preference $\to$ Reasoning RL $\to$ Distill/Safety.
- **Next step in your journey:** Now that you have the full end-to-end mental model of how LLMs are built, move to [02 — Python and API Foundations](../02-python-and-api-foundations/README.md) to master streaming, async concurrency, sampling mechanics, and constrained decoding.
- **Deep mathematical dives for later:** [Pretraining, Alignment & Reasoning](../10-pretraining-alignment-and-reasoning/README.md) and [Open Research Fronts & Failure Triage](../10-pretraining-alignment-and-reasoning/06-open-research-fronts-and-failure-triage.md).
