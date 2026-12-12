---
module: "10 — Pretraining, Alignment & Reasoning"
topic: "Reasoning Models & Test-Time Compute"
subtopic: "RLVR, GRPO, PRM vs ORM, MCTS, Budget Forcing & Reasoning Distillation"
prerequisites:
  - "10-pretraining-alignment-and-reasoning/03-sft-and-instruction-tuning.md"
  - "10-pretraining-alignment-and-reasoning/04-preference-tuning-rlhf-dpo-and-variants.md"
difficulty: advanced
tags:
  - reasoning-models
  - rlvr
  - grpo
  - test-time-compute
  - prm
  - orm
  - mcts
  - budget-forcing
  - deepseek-r1
status: unread
---

# Reasoning Models & Test-Time Compute (RLVR, GRPO, MCTS)

```mermaid
flowchart TD
    BASE["Base / Cold-Start SFT Model"] -->|"Sample G Rollouts<br/>per Prompt q"| ROLL["Group Completions<br/>{o_1, ..., o_G}"]
    ROLL --> VER{"Verifiable Grader (RLVR)<br/>Math Answer / Unit Tests / Format"}
    VER -->|"Scalar Rewards r_1...r_G"| ADV["Group-Relative Z-Score Advantage<br/>A_i = (r_i - mean) / std"]
    ADV --> GRPO["GRPO Update (No Critic Network)<br/>Clipped Surrogate + Unbiased KL"]
    GRPO --> RM["Reasoning Model<br/>(<think>...</think> + Answer)"]
    RM --> TTC{"Test-Time Compute Mode"}
    TTC -->|"Sequential"| COT["Long CoT & Budget Forcing<br/>(Clamp / Extend Thinking Tokens)"]
    TTC -->|"Parallel"| BON["Self-Consistency / Best-of-N<br/>(Scored by ORM or Exact Verifier)"]
    TTC -->|"Tree Search"| MCTS["Beam Search / MCTS<br/>(Guided by Process Reward Model)"]
    RM -->|"Distill Verified Traces"| SMALL["Small Student Models<br/>(1.5B - 32B SFT)"]
```

## 1. The Problem & Intuition

Pretraining scaling hit two walls simultaneously: high-quality public human text is finite (the **Data Wall**), and traditional RLHF relies on subjective human-trained reward models that are easy to game on complex math, coding, or planning problems. If a human rater can't verify a 200-line proof or subtle concurrency bug at a glance, neither can a Bradley-Terry reward model trained on their ratings.

**The paradigm shift (o1 / DeepSeek-R1):** On verifiable domains (math, algorithmic coding, formal proofs, tool validation), you do not need a learned preference reward model—**you have an exact ground-truth verifier**. Pairing **Reinforcement Learning with Verifiable Rewards (RLVR)** with **GRPO** (which drops PPO's expensive critic network) lets the model discover extended internal reasoning chains (`<think>...</think>`), backtracking, and self-verification purely by searching for correct answers. At deployment time, this creates a second scaling axis alongside parameter count: **test-time compute (TTC)**—trading extra inference thinking tokens or search branches for dramatically higher accuracy on hard problems.

---

## 2. First-Principles Mechanics & Math

### 2.1 GRPO: Dropping PPO's Critic Network

In standard PPO-RLHF, estimating advantage $\hat{A}_t$ requires training a separate LLM-sized **value/critic network** $V_\psi(s_t)$, roughly doubling memory and compute alongside the policy. **Group Relative Policy Optimization (GRPO, Shao et al. / DeepSeek-R1)** eliminates the critic entirely by using **Monte Carlo empirical baselines across a group of rollouts for the same prompt**.

For each prompt $q$, sample $G$ complete rollouts $\{o_1, o_2, \ldots, o_G\} \sim \pi_{\theta_{\text{old}}}(\cdot \mid q)$ (typically $G = 8\text{--}64$), score each with a reward/verifier $r_i = R(q, o_i)$, and compute the normalized group-relative advantage (applied identically across every token $t \in \{1, \ldots, |o_i|\}$ of completion $o_i$):

$$\hat{A}_{i,t} = \frac{r_i - \text{mean}(r_1, \ldots, r_G)}{\text{std}(r_1, \ldots, r_G) + \epsilon}$$

*(Note: Variants like Dr. GRPO drop the $\text{std}$ denominator to avoid skewing gradient weight toward artificially easy/hard low-variance prompts and remove per-sequence length division to avoid penalizing correct long thoughts or encouraging verbose wrong answers.)*

GRPO maximizes the PPO clipped surrogate averaged over the group plus an explicit **unbiased KL divergence penalty** (Schulman's $k_3$ estimator, guaranteed $\ge 0$) directly in the loss rather than folded inside per-token rewards:

$$\mathcal{J}_{\text{GRPO}}(\theta) = \mathbb{E}_{q,\, \{o_i\}}\!\left[\frac{1}{G}\sum_{i=1}^G \frac{1}{|o_i|}\sum_{t=1}^{|o_i|} \left(\min\!\Big(\rho_{i,t}\hat{A}_{i,t},\, \text{clip}(\rho_{i,t}, 1-\epsilon, 1+\epsilon)\hat{A}_{i,t}\Big) - \beta \, \hat{D}_{\text{KL}}\big(\pi_\theta \| \pi_{\text{ref}}\big)_{i,t}\right)\right]$$

where $\rho_{i,t} = \frac{\pi_\theta(o_{i,t} \mid q, o_{i,<t})}{\pi_{\theta_{\text{old}}}(o_{i,t} \mid q, o_{i,<t})}$ and the low-variance unbiased KL estimator is:

$$\hat{D}_{\text{KL}}(\pi_\theta \| \pi_{\text{ref}})_{i,t} = \frac{\pi_{\text{ref}}(o_{i,t} \mid q, o_{i,<t})}{\pi_\theta(o_{i,t} \mid q, o_{i,<t})} - \log \frac{\pi_{\text{ref}}(o_{i,t} \mid q, o_{i,<t})}{\pi_\theta(o_{i,t} \mid q, o_{i,<t})} - 1$$

### 2.2 RLVR & Emergent Thinking Behaviors

**RL with Verifiable Rewards (RLVR)** scores completions purely with deterministic checks:
- **Accuracy reward:** $1.0$ if final boxed/extracted math answer matches ground truth or all hidden unit tests pass, else $0.0$.
- **Format reward:** small bonus (e.g., $+0.1$) for enclosing reasoning inside `<think>...</think>` and final answer cleanly.

Crucially, **no step-level supervision is required**. DeepSeek-R1-Zero demonstrated that pure outcome-based RLVR on a strong base model spontaneously produces lengthening thoughts, error recognition (*"Wait, let me double-check that step"*), and alternative strategy exploration ("aha moments") because sequences containing self-correction succeed more often and receive positive group advantage. Adding a small **cold-start SFT** dataset (a few thousand clean `<think>` trajectories) prior to RLVR fixes early R1-Zero pathologies like language mixing and unreadable formatting.

### 2.3 ORM vs. PRM (Outcome vs. Process Reward Models)

| Dimension | Outcome Reward Model (ORM) / Verifier | Process Reward Model (PRM) |
| :--- | :--- | :--- |
| **Granularity** | Scores entire trajectory $R(q, o) \in [0, 1]$ at `<eos>` | Scores each intermediate reasoning step $R(q, s_1, \ldots, s_k) \in [0, 1]$ |
| **Credit Assignment** | Coarse: penalizes/rewards every token equally | Fine-grained: localizes exact step where reasoning broke |
| **Search Integration** | Only filters complete candidates (Best-of-$N$) | Enables pruning partial dead branches mid-tree (Beam Search / MCTS) |
| **Labeling / Training Cost** | Cheap (exact answer or test pass/fail) | Expensive (human step labels or costly Monte Carlo rollouts from each prefix) |
| **Hacking Vulnerability** | Hard to hack when backed by true compiler/math verifier | Prone to PRM reward hacking if model learns "good-looking" filler steps |

*Why DeepSeek-R1 avoided PRMs during RL:* Generating reliable step boundaries and Monte Carlo rollout labels for PRMs added huge compute overhead while remaining vulnerable to PRM hacking during RL; outcome RLVR proved simpler and harder to game. PRMs remain valuable at **inference time** for step-level tree search on smaller models.

### 2.4 Test-Time Compute Scaling Strategies & Budget Forcing

Spending $N$ times more FLOPs at inference lets smaller models match far larger models on verifiable problems:

1. **Long Single Chain-of-Thought:** Model spends $T_{\text{think}}$ tokens before answering; accuracy empirically scales roughly logarithmically with thinking budget: $\text{Acc} \propto \log(T_{\text{think}})$.
2. **Self-Consistency (Majority Vote):** Sample $K$ independent CoT traces at $T > 0$ and take modal final answer. Works only for short extractable answers (numbers, multiple choice), not open-ended code.
3. **Best-of-$N$ + Verifier/ORM:** Generate $N$ full solutions; execute unit tests or rank with ORM. If single-sample solve probability is $p$, Pass@$N$ scales as:
   $$\text{Pass}@N = 1 - (1 - p)^N$$
4. **Step-Level Search (Beam Search / MCTS):** Expand $B$ candidate steps per node, score prefixes with a PRM, or run **Monte Carlo Tree Search** balancing exploration vs exploitation via PUCT/UCB1:
   $$a^* = \arg\max_a \left( Q(s, a) + c_{\text{puct}} P(a \mid s) \frac{\sqrt{\sum_b N(s, b)}}{1 + N(s, a)} \right)$$
   (e.g., AlphaProof). Snell et al. (2024) showed test-time compute allocation should adapt to prompt difficulty: parallel sampling/majority vote helps easy/medium problems, whereas sequential refinement + PRM tree search helps hard ones.
5. **Budget Forcing (e.g., s1 / Muennighoff et al., 2025):** Inference-time token-budget clamping without retraining:
   - *Upper bound:* When thinking reaches budget $B_{\max}$, forcibly inject `</think>\nFinal Answer:` to stop runaway thoughts.
   - *Lower bound (Wait-injection):* If the model tries to emit `</think>` before $B_{\min}$, suppress `</think>` and append `"Wait"` so the model re-checks its derivation!

### 2.5 Reasoning Trace Distillation

Running RLVR directly on a weak 1.5B–7B base model often fails because the base model rarely samples a correct trace ($p \approx 0 \implies$ zero variance across groups). **Reasoning distillation** solves this: sample verified `<think>...</think> + answer` traces from a large RL-trained teacher (like DeepSeek-R1 671B) and run standard SFT on a 1.5B–32B student. The student inherits structured backtracking and verification habits orders of magnitude more cheaply than running RL from scratch—though it stays bounded by the teacher's traces until further RLVR refines it.

---

## 3. Worked Numerical Example

### Part A: GRPO Advantage Calculation & Zero-Variance Dead Batches

For prompt $q$, sample $G = 4$ completions scored by a unit-test verifier:
- **Mixed group:** rewards $r = [1.0, 0.0, 1.0, 0.0]$.
  - $\mu = \frac{1 + 0 + 1 + 0}{4} = 0.50$.
  - Population $\sigma = \sqrt{\frac{4 \times 0.25}{4}} = 0.50$ (sample std $\approx 0.577$).
  - Group advantages:
    $$\hat{A} = \left[\frac{1 - 0.5}{0.5},\, \frac{0 - 0.5}{0.5},\, \frac{1 - 0.5}{0.5},\, \frac{0 - 0.5}{0.5}\right] = [+1.0, -1.0, +1.0, -1.0]$$
  - Successful traces get pushed up equally; failing traces get suppressed equally—with zero critic network!
- **Too-easy or too-hard group:** If $r = [1.0, 1.0, 1.0, 1.0]$ or $[0.0, 0.0, 0.0, 0.0]$, then $r_i - \mu = 0 \implies \hat{A}_i = 0$ for every rollout! The clipped policy gradient is **identically zero**, which is why RLVR pipelines filter out saturated prompts during rollout sampling (e.g., DAPO dynamic sampling).

### Part B: Test-Time Compute Cost & Pass@N

Suppose an 8B model solves a hard Python benchmark problem with single-shot probability $p = 0.25$, using $500$ input tokens and $2{,}000$ thinking + answer tokens per sample, priced at $\$0.15$/M input and $\$0.60$/M output vs a heavy frontier model ($p = 0.55$, $\$2.50$/M input, $\$10.00$/M output, $2{,}000$ output tokens):

- **8B Best-of-8 with exact unit-test runner:**
  $$\text{Pass}@8 = 1 - (1 - 0.25)^8 = 1 - 0.1001 = 89.99\%$$
  - Cost for 8 samples (assuming shared prompt caching or uncached): $8 \times (500 \times 1.5\times 10^{-7} + 2000 \times 6.0\times 10^{-7}) = 8 \times \$0.001275 = \$0.0102$.
- **Frontier single-shot:** $55\%$ solve rate at $(500 \times 2.5\times 10^{-6} + 2000 \times 1.0\times 10^{-5}) = \$0.02125$—over **$2\times$ pricier** for **35 points lower accuracy** when an exact verifier exists!

---

## 4. Minimal Code Pattern

```python
import torch


def grpo_loss(
    policy_logps: torch.Tensor,     # [G, T] log P_theta(o_t | q, o_<t)
    old_logps: torch.Tensor,        # [G, T] log P_old
    ref_logps: torch.Tensor,        # [G, T] log P_ref
    completion_mask: torch.Tensor,  # [G, T] 1 for generated tokens, 0 for pad
    rewards: torch.Tensor,          # [G] scalar verifier score per rollout
    eps: float = 0.2,
    beta: float = 0.04,
) -> torch.Tensor:
    """GRPO clipped surrogate + Schulman k3 unbiased KL over one G-rollout group."""
    # 1. Group-relative z-score advantage (zero critic network)
    mean_r = rewards.mean()
    std_r = rewards.std(unbiased=False)
    if std_r < 1e-6:
        return (policy_logps * 0.0).sum()  # Zero variance group: skip gradient
    adv = ((rewards - mean_r) / (std_r + 1e-6)).unsqueeze(-1)  # [G, 1]

    # 2. Clipped PPO surrogate per token
    ratio = torch.exp(policy_logps - old_logps)
    unclipped = ratio * adv
    clipped = torch.clamp(ratio, 1.0 - eps, 1.0 + eps) * adv
    surrogate = torch.minimum(unclipped, clipped)

    # 3. Unbiased KL(pi_theta || pi_ref) >= 0 (Schulman k3 estimator)
    log_ratio_ref = ref_logps - policy_logps
    kl_per_token = torch.exp(log_ratio_ref) - log_ratio_ref - 1.0

    # 4. Sequence-averaged objective (minimize negative reward + KL)
    token_obj = (surrogate - beta * kl_per_token) * completion_mask
    seq_lengths = completion_mask.sum(dim=-1).clamp(min=1.0)
    return -(token_obj.sum(dim=-1) / seq_lengths).mean()


def budget_force_generate(model, tokenizer, prompt: str, min_think: int = 256, max_think: int = 2048):
    """Conceptual budget forcing: inject 'Wait' before min_think; force </think> at max_think."""
    think_end_id = tokenizer.encode("</think>", add_special_tokens=False)[0]
    wait_ids = tokenizer.encode("\nWait, let me double-check that step.\n", add_special_tokens=False)
    ids = tokenizer.encode(prompt)
    think_tokens = 0

    while think_tokens < max_think:
        next_id = model.sample_next_token(ids)
        if next_id == think_end_id and think_tokens < min_think:
            ids.extend(wait_ids)  # Suppress early stop; force verification pass
            think_tokens += len(wait_ids)
            continue
        ids.append(next_id)
        think_tokens += 1
        if next_id == think_end_id:
            break
    else:
        ids.extend(tokenizer.encode("\n</think>\nFinal Answer: ", add_special_tokens=False))
    return model.finish_answer(ids)
```

---

## 5. Failure Modes, Tradeoffs & Production Reality

| Failure Mode / Strategy | Mechanism & What Breaks | Impact in Prod / Training | Mitigation |
| :--- | :--- | :--- | :--- |
| **Zero-variance rollout groups** | All $G$ samples get reward $1.0$ or $0.0$ | $\hat{A}_i = 0 \implies$ wasted rollout GPU hours with zero policy gradient | Curriculum/difficulty filtering; drop all-right/all-wrong groups or dynamically oversample medium-difficulty prompts |
| **Overthinking on trivial prompts** | Model emits 4,000 `<think>` tokens for `"Capital of Japan?"` | Latency ($3\text{--}10\times$ TTFT) and output billing ($3\text{--}5\times$ input price) explode | Query difficulty router (`reasoning_effort = none/low/high`), budget forcing, length penalty in RLVR |
| **Best-of-$N$ without a verifier** | Sampling $N$ traces with weak/absent scorer | Picks fluent confident hallucinations; pays $N\times$ cost for zero gain | Only deploy Best-of-$N$ when backed by executable tests, math/schema check, or calibrated judge |
| **Verifier / Test-suite hacking** | RL discovers loopholes (hardcoding unit-test outputs, editing test files, skipping edge cases) | $100\%$ training reward while failing held-out private tests | Sandbox execution, hidden held-out test cases, strict AST/static checks |
| **Length bias via `1 / \|o_i\|` normalization** | Dividing sequence loss by length amplifies short bad answers or dilutes negative gradients on long rambles | Wrong traces balloon to max context length | Use fixed token normalizer $1 / T_{\max}$ across batch (Dr. GRPO) + max-length cutoff penalty |
| **Cold-start readability collapse** | Running RLVR directly on raw base checkpoint (R1-Zero) | Mixed languages inside `<think>`, chaotic formatting | Run 1k–5k curated long-CoT cold-start SFT prior to RLVR |

**System design reality:** Reasoning tokens are **billed as output tokens** and occur *before* the first visible token streams to the user (spiking Time-To-First-Token). Production systems always separate **planner (high reasoning effort)** from **executor (fast non-reasoning model)**, cap `max_reasoning_tokens`, log `reasoning_tokens` separately from `visible_output_tokens`, and disable thinking completely on real-time voice or `<300\text{ ms}` lookup paths.

---

## 6. Interview Angles

### Q1 (Easy): What is test-time compute scaling, and when does spending extra thinking tokens or running Best-of-N actually fail to help?
**Answer:** Test-time compute (TTC) trades extra inference compute (extended internal chain-of-thought, Best-of-$N$ sampling, or MCTS) for higher accuracy without training a larger model. However, extra inference compute **fails or wastes money** in three cases: (1) **No reliable verifier exists** for Best-of-$N$—you cannot select the best candidate among $N$ open-ended answers; (2) **Missing external knowledge**—thinking for 10,000 tokens cannot recover a private company policy or yesterday's stock price missing from context (fix retrieval/RAG instead); and (3) **Simple/latency-bound paths** like classification, extraction, routing, or $<500\text{ ms}$ real-time voice agents.

**Cross-questions to expect:**
- *How does Self-Consistency differ from Best-of-N?* -> Self-consistency samples $K$ traces and takes a majority vote over extractable final answers (no verifier needed, works only for discrete/numerical outputs). Best-of-$N$ scores full trajectories using an external verifier, test runner, or reward model.
- *How do reasoning tokens impact LLM unit economics?* -> Thinking tokens are hidden from or summarized for the user, yet billed as *output* tokens (typically $3\text{--}5\times$ pricier than input tokens) and directly extend Time-To-First-Visible-Token.

**Trap:** Turning `reasoning_effort="high"` on globally for all traffic. Always route by task difficulty (`none -> low -> high`).

---

### Q2 (Medium): Explain how GRPO removes PPO's critic network, write the advantage formula, and identify a concrete failure mode unique to group-relative advantages.
**Answer:** PPO trains an LLM-sized value critic $V_\psi$ to estimate state values for GAE advantages, roughly doubling VRAM and adding value-loss bias. GRPO drops the critic and instead samples a group of $G$ completions $\{o_1, \ldots, o_G\}$ per prompt, computes verifier rewards $r_1, \ldots, r_G$, and normalizes each rollout against the group mean and standard deviation:
$$\hat{A}_i = \frac{r_i - \text{mean}(r)}{\text{std}(r) + \epsilon}$$
It then applies PPO's clipped surrogate objective with an unbiased $k_3$ KL penalty against $\pi_{\text{ref}}$.

**Unique failure modes:** (1) **Zero-variance groups:** if a prompt is too easy (all $1$) or too hard (all $0$), $\hat{A}_i = 0$ for every rollout, wasting expensive rollout generation compute with zero gradient signal. (2) **Coarse trajectory-level credit assignment:** every token in a 4,000-token thought gets identical $\hat{A}_i$, including wrong sub-steps inside a lucky correct trajectory.

**Cross-questions to expect:**
- *Why does GRPO need larger rollout batch compute per step than DPO?* -> Offline DPO uses pre-collected pairs; GRPO must run autoregressive decoding for $G = 8\text{--}64$ full long-CoT completions per prompt at every RL step, making inference rollout generation (often served via vLLM/SGLang alongside training) the dominant bottleneck!
- *Why did DeepSeek-R1 use outcome RLVR instead of a Process Reward Model (PRM)?* -> PRMs are costly to label accurately across arbitrary intermediate thoughts and are vulnerable to reward hacking when optimized aggressively during RL.

**Trap:** Saying GRPO doesn't use a reference model. GRPO drops the *critic/value* network (and learned reward model when using verifiers), **not** the frozen reference model $\pi_{\text{ref}}$ needed for KL regularization.

---

### Q3 (Hard): Compare Process Reward Models (PRMs), Outcome Reward Models (ORMs), and RLVR. Why does distilling R1's `<think>` traces into a 7B model outperform running RLVR directly on a 7B base model?
**Answer:** ORMs/verifiers grade only the complete trajectory at `<eos>`, whereas PRMs grade intermediate reasoning steps $s_1, \ldots, s_k$, providing localized credit assignment and enabling tree pruning during MCTS or step-level beam search. RLVR replaces learned ORMs on checkable domains (math, unit-tested code) with exact programmatic verifiers, preventing neural reward hacking.

Running RLVR from scratch on a weak 7B base model hits an **exploration bottleneck**: on hard Olympiad problems, $p(\text{correct}) \approx 0$ across $G=16$ rollouts, so group advantages stay identically zero and the model never discovers multi-step backtracking. In contrast, **distilling verified `<think>...</think>` traces from a 671B RL-trained teacher** via SFT directly transfers the algorithmic search pattern (planning, branching, self-checking) onto the 7B model's manifold in hours—bringing pass rates into a range where subsequent 7B RLVR can further amplify accuracy.

**Cross-questions to expect:**
- *What happens if you try to distill ONLY the final answers (without `<think>` traces) from R1 into a 7B model?* -> The student memorizes input-to-output jumps it cannot actually compute in a single forward pass, causing catastrophic hallucinations on unseen problems.
- *How does Budget Forcing control latency without retraining?* -> By clamping thinking tokens at `max_think` (injecting `</think>`) or extending shallow thoughts by suppressing `</think>` with `"Wait"` until `min_think`.

**Trap:** Assuming a PRM is always better than an ORM/verifier. In RL loops, imperfect neural PRMs get gamed far more easily than exact outcome verifiers; PRMs shine primarily for inference-time tree search on fixed models.

---

## 7. Takeaways & Connections

- **RLVR + GRPO unlocked trained reasoning:** Verifiable rewards avoid reward-model hacking; group z-score advantages cut PPO's critic memory while inducing self-verification and backtracking.
- **Test-time compute scales with verifiability:** Long CoT, self-consistency, Best-of-$N$, MCTS, and budget forcing only pay off when tasks have checkable correctness or calibrated judges.
- **Rollout & distillation synergy:** Teacher RLVR creates clean reasoning traces that bootstrap smaller students far more reliably than small-model RL from scratch.

**Connected Modules:**
- Previous: [Preference Tuning (RLHF, DPO, ORPO, KTO, Constitutional AI)](04-preference-tuning-rlhf-dpo-and-variants.md).
- Next: [Open Research Fronts & Failure Triage](06-open-research-fronts-and-failure-triage.md).
- Applied RL & Serving: [Applied Preference & RL Fine-Tuning](../11-fine-tuning-and-adaptation/04-applied-preference-and-rl-fine-tuning.md), [Knowledge Distillation & Model Merging](../11-fine-tuning-and-adaptation/05-knowledge-distillation-and-model-merging.md).
- Agents & Routing: [Agent Reasoning Loops](../07-agents-and-agentic-systems/02-agent-reasoning-loops.md), [Cost Modeling, Model Routing & Cascades](../13-ai-architecture-and-llmops/03-cost-modeling-model-routing-and-cascades.md).
