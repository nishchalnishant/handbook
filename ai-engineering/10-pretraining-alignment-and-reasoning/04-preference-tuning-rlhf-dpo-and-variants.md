---
module: "10 — Pretraining, Alignment & Reasoning"
topic: "Preference Tuning (RLHF, DPO, ORPO, KTO, Constitutional AI)"
subtopic: "Bradley-Terry Reward Modeling, 4-Model PPO, DPO Closed-Form Derivation & Variants"
prerequisites:
  - "10-pretraining-alignment-and-reasoning/03-sft-and-instruction-tuning.md"
difficulty: advanced
tags:
  - rlhf
  - ppo
  - dpo
  - ipo
  - kto
  - orpo
  - simpo
  - constitutional-ai
  - rlaif
status: unread
---

# Preference Tuning (RLHF, DPO, ORPO, KTO, Constitutional AI)

```mermaid
flowchart TD
    SFT["SFT Checkpoint<br/>(pi_ref)"] --> GEN["Sample Completions<br/>& Collect Judgments"]
    GEN -->|"Pairwise (y_w > y_l)<br/>Human or RLAIF/Constitutional"| PATH{"Algorithm Family?"}
    PATH -->|"Online RL (RLHF)"| RM["Train Reward Model r_phi<br/>(Bradley-Terry Loss)"]
    RM --> PPO["4-Model PPO Loop<br/>(Policy, Ref, RM, Critic + KL Penalty)"]
    PATH -->|"Offline Closed-Form"| DPO["DPO / IPO / SimPO<br/>(Direct Contrastive Log-Ratio Loss)"]
    GEN -->|"Single Binary Labels<br/>(Thumbs Up / Down)"| KTO["KTO<br/>(Prospect Theory Utility)"]
    GEN -->|"Combined SFT + Align<br/>(No Ref Model)"| ORPO["ORPO<br/>(SFT NLL + Log-Odds Ratio)"]
    PPO & DPO & KTO & ORPO --> ALIGN["Aligned Policy pi_theta<br/>(Monitor KL, Length & Chosen Log-Probs)"]
```

## 1. The Problem & Intuition

SFT cross-entropy can only push up probability mass on a single "ideal" reference answer; it has no mechanism to say *"Response A is fluent and safe, while Response B is equally fluent but sycophantic, subtly wrong, or dangerous—suppress B relative to A."* For subjective qualities like helpfulness, harmlessness, honesty, tone, and conciseness, humans (or AI critics) are far better at **comparing two candidate outputs** ($y_w \succ y_l$) than writing gold-standard responses from scratch.

**The core challenge:** Once you score responses with a learned preference proxy, aggressive optimization triggers **Goodhart's Law / reward hacking**—the policy learns to game annotator quirks (excessive length, sycophancy, bullet-point spam) while diverging from coherent language. Therefore, every alignment method balances **maximizing preference signal** against **staying anchored to the reference SFT distribution** via an explicit or implicit KL-divergence leash.

---

## 2. First-Principles Mechanics & Math

Before writing down reward models or KL objectives, notice what *every* preference-tuning method does on a single prompt $x$: it takes one preferred completion $y_w$ and one dispreferred completion $y_l$, pushes up the model's log-probability of $y_w$ relative to the starting SFT model $\pi_{\text{ref}}$, and pushes down $y_l$—without letting weights drift so far from $\pi_{\text{ref}}$ that the model loses fluent English.

**Concrete 1-pair warmup:** Suppose for prompt $x = \text{"Explain HTTP 429 in one sentence."}$, the SFT baseline assigns $\log \pi_{\text{ref}}(y_w \mid x) = -12.0$ to a crisp answer and $\log \pi_{\text{ref}}(y_l \mid x) = -11.5$ to a rambling wrong one (so the SFT model initially tilts toward $y_l$ by $-0.5$ nats). After one small update with KL scale $\beta = 0.1$, suppose $\log \pi_\theta(y_w \mid x) = -10.5$ ($+1.5$ nats) and $\log \pi_\theta(y_l \mid x) = -14.0$ ($-2.5$ nats). Relative to $\pi_{\text{ref}}$, the scaled log-ratio margin flips to:

$$\Delta_{\text{margin}} = \beta \Big[\big(\log \pi_\theta(y_w \mid x) - \log \pi_{\text{ref}}(y_w \mid x)\big) - \big(\log \pi_\theta(y_l \mid x) - \log \pi_{\text{ref}}(y_l \mid x)\big)\Big] = 0.1\,\big(1.5 - (-2.5)\big) = +0.40$$

turning the preference probability toward $y_w$ ($\sigma(0.40) \approx 59.9\%$) while anchoring updates to $\pi_{\text{ref}}$. The rest of this section formalizes the two ways to optimize this preference gap: learning an explicit reward model plus online PPO, or solving for the policy directly in closed form (DPO).

### 2.1 Classical 3-Stage RLHF (Bradley-Terry + 4-Model PPO)

1. **Stage 1 — Preference Collection:** Given prompt $x$, sample completions $(y_w, y_l)$ where annotators (or AI judges) prefer $y_w \succ y_l$.
2. **Stage 2 — Reward Model Training:** Under the **Bradley-Terry** pairwise model, the probability that $y_w$ beats $y_l$ is modeled via the sigmoid of scalar reward difference $r_\phi(x, y)$:

$$P(y_w \succ y_l \mid x) = \sigma\!\big(r_\phi(x, y_w) - r_\phi(x, y_l)\big)$$

Maximizing log-likelihood over preference dataset $\mathcal{D}$ yields the reward-model training loss:

$$\mathcal{L}_{\text{RM}}(\phi) = -\mathbb{E}_{(x, y_w, y_l) \sim \mathcal{D}} \left[\log \sigma\big(r_\phi(x, y_w) - r_\phi(x, y_l)\big)\right]$$

*(Notice shift invariance: adding any prompt-dependent constant $c(x)$ to $r_\phi$ leaves $r_\phi(x,y_w) - r_\phi(x,y_l)$ unchanged.)*

3. **Stage 3 — KL-Constrained PPO Optimization:** Treat token generation as an MDP where each token $a_t = y_t$ transitions state $s_t = (x, y_{<t})$. Optimize the policy $\pi_\theta$ to maximize expected reward while constraining KL divergence from the frozen reference $\pi_{\text{ref}} = \pi_{\text{SFT}}$:

$$\max_{\pi_\theta} \; \mathbb{E}_{x \sim \mathcal{D},\; y \sim \pi_\theta(\cdot \mid x)} \Big[ r_\phi(x, y) \Big] - \beta \, D_{\text{KL}}\!\big(\pi_\theta(\cdot \mid x) \,\|\, \pi_{\text{ref}}(\cdot \mid x)\big)$$

In practice, PPO folds the per-token KL penalty into token-level rewards $r_t = -\beta \log \frac{\pi_\theta(y_t \mid x, y_{<t})}{\pi_{\text{ref}}(y_t \mid x, y_{<t})}$ (plus $r_\phi(x, y)$ on the terminal `<|eos|>` token), computes GAE advantages $\hat{A}_t$ using a learned value critic $V_\psi(s_t)$, and updates $\pi_\theta$ with PPO's clipped surrogate:

$$\mathcal{L}^{\text{CLIP}}(\theta) = \mathbb{E}_t \left[\min\!\big(\rho_t(\theta)\hat{A}_t,\; \text{clip}(\rho_t(\theta), 1-\epsilon, 1+\epsilon)\hat{A}_t\big)\right], \qquad \rho_t(\theta) = \frac{\pi_\theta(y_t \mid s_t)}{\pi_{\theta_{\text{old}}}(y_t \mid s_t)}$$

**Operational cost:** PPO requires **4 LLM-scale models** simultaneously in distributed memory: Policy $\pi_\theta$ (trainable), Critic $V_\psi$ (trainable), Reference $\pi_{\text{ref}}$ (frozen), and Reward Model $r_\phi$ (frozen)—plus sensitive tuning of advantage normalization, adaptive KL controllers, and value clipping.

### 2.2 DPO Closed-Form Derivation (Step-by-Step)

Rafailov et al. (*Direct Preference Optimization*, 2023) proved that the KL-constrained RLHF objective has an exact closed-form analytical solution—allowing us to bypass reward-model training and online RL completely.

**Step 1 — Solve for the optimal policy $\pi^*$:** Rewrite the RLHF objective inside the expectation over $y \sim \pi(\cdot \mid x)$:

$$\max_\pi \; \mathbb{E}_{y \sim \pi(\cdot \mid x)} \left[ r(x, y) - \beta \log \frac{\pi(y \mid x)}{\pi_{\text{ref}}(y \mid x)} \right] = \min_\pi \; \beta \, D_{\text{KL}}\!\left(\pi(y \mid x) \,\Big\|\, \frac{1}{Z(x)} \pi_{\text{ref}}(y \mid x) \exp\!\left(\frac{r(x, y)}{\beta}\right)\right) - \beta \log Z(x)$$

where the partition function $Z(x) = \sum_y \pi_{\text{ref}}(y \mid x) \exp\!\big(r(x,y)/\beta\big)$ is independent of $\pi$. Because KL divergence is minimized at zero iff both distributions match, the unique optimal policy is:

$$\pi^*(y \mid x) = \frac{1}{Z(x)} \pi_{\text{ref}}(y \mid x) \exp\!\left(\frac{r(x, y)}{\beta}\right)$$

**Step 2 — Invert to express reward in terms of policy:** Taking logarithms and solving for $r(x, y)$:

$$r(x, y) = \beta \log \frac{\pi^*(y \mid x)}{\pi_{\text{ref}}(y \mid x)} + \beta \log Z(x)$$

**Step 3 — Cancel $Z(x)$ inside Bradley-Terry:** Plug $r(x, y)$ into the Bradley-Terry preference probability $P(y_w \succ y_l \mid x) = \sigma(r(x, y_w) - r(x, y_l))$. Both terms share the identical $\beta \log Z(x)$, which **cancels identically**:

$$\mathcal{L}_{\text{DPO}}(\theta) = -\mathbb{E}_{(x, y_w, y_l) \sim \mathcal{D}} \left[ \log \sigma\!\left( \beta \log \frac{\pi_\theta(y_w \mid x)}{\pi_{\text{ref}}(y_w \mid x)} - \beta \log \frac{\pi_\theta(y_l \mid x)}{\pi_{\text{ref}}(y_l \mid x)} \right) \right]$$

**Step 4 — Gradient Mechanics & Chosen Log-Prob Collapse:** Define the implicit reward $\hat{r}_\theta(x, y) = \beta \log \frac{\pi_\theta(y \mid x)}{\pi_{\text{ref}}(y \mid x)}$. Differentiating $\mathcal{L}_{\text{DPO}}$ gives:

$$\nabla_\theta \mathcal{L}_{\text{DPO}}(\theta) = -\beta \, \mathbb{E}_{(x, y_w, y_l)} \Big[ \underbrace{\sigma\!\big(\hat{r}_\theta(x, y_l) - \hat{r}_\theta(x, y_w)\big)}_{\text{larger when ranking is wrong}} \Big( \nabla_\theta \log \pi_\theta(y_w \mid x) - \nabla_\theta \log \pi_\theta(y_l \mid x) \Big) \Big]$$

Notice a subtle geometric pathology: DPO optimizes only the *difference* $\log \pi_\theta(y_w) - \log \pi_\theta(y_l)$. Because $\sum_y \pi_\theta(y) = 1$ across huge autoregressive vocabularies, pushing down $\log \pi_\theta(y_l)$ can inadvertently shift probability mass onto unpreferred/off-manifold tokens rather than $y_w$—causing **chosen log-prob collapse** where *both* $\log \pi_\theta(y_w)$ and $\log \pi_\theta(y_l)$ decline simultaneously while the margin grows! Mitigations include lowering LR ($\sim 5\times 10^{-7}$), raising $\beta$, or adding a small NLL anchor $\alpha_{\text{NLL}}\mathcal{L}_{\text{SFT}}(y_w)$ (often called RPO/CPO).

### 2.3 DPO Variants & Reference-Free Methods

- **IPO (Identity Preference Optimization):** Replaces log-sigmoid with a squared margin regression loss:
  $$\mathcal{L}_{\text{IPO}}(\theta) = \mathbb{E}\left[\left(\log \frac{\pi_\theta(y_w \mid x)}{\pi_{\text{ref}}(y_w \mid x)} - \log \frac{\pi_\theta(y_l \mid x)}{\pi_{\text{ref}}(y_l \mid x)} - \frac{1}{2\tau}\right)^2\right]$$
  Why: When human preferences are near-deterministic ($p \approx 1$), standard DPO drives $\hat{r}_w - \hat{r}_l \to +\infty$, pushing $\beta \to 0$ effectively and overfitting even if KL penalty is present. IPO targets a finite margin $\frac{1}{2\tau}$.
- **KTO (Kahneman-Tversky Optimization):** Works with **unpaired binary feedback** ($y \sim$ good or bad, e.g., user thumbs-up/down). Models human loss aversion via asymmetric value weighting around a KL reference baseline $z_0 = \text{KL}(\pi_\theta \| \pi_{\text{ref}})$, without needing matched $(y_w, y_l)$ pairs for the same prompt.
- **ORPO (Odds Ratio Preference Optimization):** Eliminates both the separate SFT stage and the frozen reference model:
  $$\mathcal{L}_{\text{ORPO}} = \mathcal{L}_{\text{SFT}}(y_w) + \lambda \, \mathcal{L}_{\text{OR}}, \qquad \mathcal{L}_{\text{OR}} = -\log \sigma\!\left(\log \frac{\text{odds}_\theta(y_w \mid x)}{\text{odds}_\theta(y_l \mid x)}\right)$$
  where sequence probability $p_\theta(y \mid x)$ uses geometric mean $\exp\!\big(\frac{1}{|y|}\sum_t \log P_\theta(y_t \mid x, y_{<t})\big)$ and $\text{odds}_\theta = \frac{p_\theta}{1 - p_\theta}$. Saves $\sim 33\text{--}50\%$ GPU VRAM vs DPO.
- **SimPO (Simple Preference Optimization):** Reference-free and **length-normalized** by construction, replacing $\beta \log(\pi_\theta/\pi_{\text{ref}})$ with average token log-probability minus a target reward margin $\gamma$:
  $$\mathcal{L}_{\text{SimPO}}(\theta) = -\log \sigma\!\left(\frac{\beta}{|y_w|} \log \pi_\theta(y_w \mid x) - \frac{\beta}{|y_l|} \log \pi_\theta(y_l \mid x) - \gamma\right)$$
  Directly eliminates DPO's bias toward inflating response lengths.

### 2.4 Constitutional AI & RLAIF

Collecting millions of human pairwise comparisons costs $\$5\text{--}20$/pair and suffers from inter-annotator disagreement. **Constitutional AI (Anthropic, 2022)** automates alignment via explicit written principles ("the constitution"):
1. **Supervised Critique & Revision:** Sample response from helpful-only model -> prompt model to critique against a constitutional principle -> revise response -> run SFT on revised outputs.
2. **RLAIF (RL from AI Feedback):** Sample pairs from the revised SFT model -> ask an AI judge model to pick the pair satisfying constitutional principles -> train a preference model / DPO / RL on those AI labels.

**Risk:** Systematic blind spots, stylistic biases, or sycophancy in the judge/critic model are amplified at scale across the student.

---

## 3. Worked Numerical Example

Suppose $\beta = 0.1$ and for a fixed prompt $x$:
- Reference log-probabilities: $\log \pi_{\text{ref}}(y_w \mid x) = -20.0$, $\log \pi_{\text{ref}}(y_l \mid x) = -20.0$.

**Case 1 (Healthy update at step 200):** $\log \pi_\theta(y_w) = -17.0$ (chosen increased by $+3.0$ nats), $\log \pi_\theta(y_l) = -25.0$ (rejected decreased by $-5.0$ nats).
- Implicit rewards:
  $$\hat{r}_w = 0.1(-17.0 - (-20.0)) = +0.30, \qquad \hat{r}_l = 0.1(-25.0 - (-20.0)) = -0.50$$
- Margin: $\Delta = \hat{r}_w - \hat{r}_l = 0.80$.
- Sigmoid gradient weight: $\sigma(-0.80) = \frac{1}{1 + e^{0.80}} \approx 0.310$.
- DPO loss: $-\ln \sigma(0.80) = \ln(1 + e^{-0.80}) \approx 0.371$.

**Case 2 (Chosen log-prob collapse):** Suppose $\log \pi_\theta(y_w) = -24.0$ (dropped by **$-4.0$ nats**!) while $\log \pi_\theta(y_l) = -42.0$ (dropped by **$-22.0$ nats**).
- Implicit rewards: $\hat{r}_w = -0.40$, $\hat{r}_l = -2.20$.
- Margin: $\Delta = -0.40 - (-2.20) = +1.80 > 0.80$!
- DPO loss: $-\ln \sigma(1.80) \approx 0.153 < 0.371$!
Even though the DPO loss looks better and accuracy is $100\%$, the policy **degraded the likelihood of the preferred response by $e^4 \approx 55\times$** relative to SFT—illustrating why monitoring raw $\log \pi_\theta(y_w)$ alongside margin is essential.

---

## 4. Minimal Code Pattern

```python
from __future__ import annotations

import torch
import torch.nn.functional as F


def dpo_loss(
    policy_chosen_logps: torch.Tensor,    # [B] summed over completion tokens
    policy_rejected_logps: torch.Tensor,  # [B]
    ref_chosen_logps: torch.Tensor,       # [B]
    ref_rejected_logps: torch.Tensor,     # [B]
    beta: float = 0.1,
    nll_alpha: float = 0.05,              # Optional RPO/NLL anchor vs chosen collapse
    chosen_token_count: torch.Tensor | None = None,
) -> tuple[torch.Tensor, dict[str, float]]:
    """Exact DPO loss with optional NLL regularizer and diagnostic metrics."""
    chosen_rewards = beta * (policy_chosen_logps - ref_chosen_logps)
    rejected_rewards = beta * (policy_rejected_logps - ref_rejected_logps)
    logits = chosen_rewards - rejected_rewards

    loss = -F.logsigmoid(logits).mean()
    if nll_alpha > 0.0 and chosen_token_count is not None:
        nll = (-policy_chosen_logps / chosen_token_count.clamp(min=1)).mean()
        loss = loss + nll_alpha * nll

    with torch.no_grad():
        metrics = {
            "rewards/chosen": float(chosen_rewards.mean()),
            "rewards/rejected": float(rejected_rewards.mean()),
            "rewards/margin": float(logits.mean()),
            "rewards/accuracy": float((logits > 0).float().mean()),
            "logps/chosen": float(policy_chosen_logps.mean()),
        }
    return loss, metrics
```

---

## 5. Failure Modes, Tradeoffs & Production Reality

| Method | Models in VRAM | Data Format | Online Sampling? | Main Strengths | Primary Failure Mode |
| :--- | :--- | :--- | :--- | :--- | :--- |
| **RLHF (PPO)** | 4 (Policy, Ref, RM, Critic) | Pairs -> RM -> Rollouts | Yes | Handles off-policy shift; frontier ceiling when tuned | Reward hacking, KL explosion, complex instability |
| **DPO** | 2 (Policy, Ref; 1 w/ PEFT) | $(x, y_w, y_l)$ pairs | No (offline) | Simple, stable, closed-form | Length bias, chosen log-prob collapse, off-policy fragility |
| **IPO** | 2 (Policy, Ref) | $(x, y_w, y_l)$ pairs | No | Prevents overfitting to noisy/deterministic labels | Requires tuning target margin $\tau$; less aggressive separation |
| **KTO** | 2 (Policy, Ref) | Unpaired $(x, y, \pm)$ | No | Leverages real thumbs-up/down production telemetry | Sensitive to positive/negative class imbalance |
| **ORPO** | **1** (Self-referential) | $(x, y_w, y_l)$ pairs | No | 1-stage SFT+alignment; saves ~33–50% memory | No KL anchor; noisy pairs degrade general skills fast |
| **SimPO** | **1** (No ref model) | $(x, y_w, y_l)$ pairs | No | Length-normalized by construction; cheap | No reference KL bound; sensitive to margin $\gamma$ |

**What breaks in production:**
1. **Reward hacking & sycophancy:** Optimizing an imperfect reward proxy leads to polite fluff, agreeing with false user premises, and overly long answers. **Fix:** Track KL from $\pi_{\text{ref}}$ (keep $2\text{--}8\text{ nats}$; alert $>20$), monitor average response length, and evaluate human/calibrated-judge quality against KL (it follows an inverted-U curve!).
2. **Offline vs Online gap:** Offline DPO only pushes down responses present in the static dataset $\mathcal{D}$; the updated policy can drift into novel regions where no rejected samples existed. Sampling fresh pairs from the current checkpoint (**iterative/online DPO**) or running PPO/GRPO fixes this.

---

## 6. Interview Angles

### Q1 (Easy): Why isn't SFT on high-quality human demonstrations enough to align a model? Why do we need preference optimization?
**Answer:** SFT minimizes cross-entropy on a single target sequence per prompt, treating all tokens equally and giving zero signal about *contrasting* undesirable outputs that are nearly as likely (e.g., fluent hallucinations, subtle policy violations, or sycophantic agreement). Preference optimization (RLHF/DPO) trains directly on comparisons ($y_w \succ y_l$), explicitly raising relative probability of preferred traits while suppressing rejected failure modes—while a KL constraint anchors the model's language priors.

**Cross-questions to expect:**
- *What is the "alignment tax"?* -> A small (typically 1–5%) drop on raw capability or calibration benchmarks when post-training heavily shifts output distributions toward safety/style heuristics.
- *When would you pick KTO over DPO?* -> When your product logs capture single-turn thumbs-up/down feedback rather than side-by-side A/B completions on the same prompt.

**Trap:** Saying RLHF/DPO is for fixing JSON schemas or adding company facts. Format consistency is vastly cheaper via SFT or constrained decoding; facts belong in RAG.

---

### Q2 (Medium): Derive the DPO loss from the KL-constrained RLHF objective and explain why the partition function $Z(x)$ disappears.
**Answer:** Starting from $\max_\pi \mathbb{E}_{y\sim\pi}[r(x,y)] - \beta D_{\text{KL}}(\pi \| \pi_{\text{ref}})$, completing the KL gives the closed-form optimal policy $\pi^*(y\mid x) = \frac{1}{Z(x)} \pi_{\text{ref}}(y\mid x)\exp(r(x,y)/\beta)$. Inverting yields $r(x,y) = \beta \log \frac{\pi^*(y\mid x)}{\pi_{\text{ref}}(y\mid x)} + \beta \log Z(x)$. Because Bradley-Terry depends *only* on the reward *difference* $r(x,y_w) - r(x,y_l)$ for the same prompt $x$, the intractable normalizing constant $\beta \log Z(x)$ cancels cleanly—leaving a binary logistic loss over log-probability ratios scaled by $\beta$.

**Cross-questions to expect:**
- *What happens if $\beta$ is set too small (e.g., 0.001) vs too large (e.g., 5.0)?* -> $\beta$ acts as the inverse temperature / KL penalty strength: $\beta \to 0$ lets $\pi_\theta$ drift far from $\pi_{\text{ref}}$ and overfit/reward-hack; $\beta$ too large locks $\pi_\theta$ tightly onto $\pi_{\text{ref}}$ so alignment gains vanish.
- *Why does DPO need a frozen reference model if we use ORPO/SimPO without one?* -> The reference anchors the token distribution to SFT priors and prevents unbounded drift; ORPO/SimPO trade that anchor for 33–50% lower VRAM, relying on NLL regularization (ORPO) or target margin $\gamma$ (SimPO).

**Trap:** Saying DPO "doesn't have a reward model or KL constraint." DPO *does* enforce an implicit KL constraint via $\pi_{\text{ref}}$ and $\beta$, and explicitly parameterizes an implicit reward $\hat{r}_\theta = \beta \log(\pi_\theta/\pi_{\text{ref}})$.

---

### Q3 (Hard): Explain "chosen log-prob collapse" in DPO, and explain why frontier labs still frequently choose online RL (PPO/GRPO) over offline DPO despite DPO's simplicity.
**Answer:**
1. **Chosen log-prob collapse:** DPO's loss depends only on $\hat{r}_w - \hat{r}_l$. Gradient updates push down $y_l$ while pulling up $y_w$, but over large softmax vocabularies, suppressing $y_l$ often leaks probability mass onto random unannotated tokens rather than $y_w$—causing *both* $\log \pi_\theta(y_w)$ and $\log \pi_\theta(y_l)$ to drop while accuracy hits 99% and generation fluency/reasoning collapses. Fix with lower LR ($5\times 10^{-7}$), higher $\beta$, or an SFT/NLL loss term on $y_w$ (RPO/CPO).
2. **Why online RL (PPO/GRPO) still wins at frontier scale:** DPO is strictly *offline* on fixed static pairs—it cannot probe novel mistakes the evolving policy begins generating mid-training. Online RL samples fresh rollouts from the live $\pi_\theta$, uncovering and penalizing out-of-distribution errors dynamically, and allows separate robust reward models or programmatic verifiers that generalize better than direct pairwise imitation.

**Cross-questions to expect:**
- *How do you mitigate length bias in DPO?* -> Length-balance chosen vs rejected pairs during curation, or switch to length-normalized objectives like SimPO ($\frac{\beta}{|y|}\log\pi_\theta$).
- *What is the major risk of Constitutional AI / RLAIF?* -> Judge bias amplification: if the critic LLM prefers verbose bullet points or holds subtle blind spots, RL/DPO systematically bakes those flaws into the policy.

**Trap:** Claiming PPO is obsolete because DPO is newer. Iterative/online RL (PPO for preference/safety, GRPO for verifiable reasoning) consistently outperforms pure offline DPO at frontier performance ceilings.

---

## 7. Takeaways & Connections

- **Preferential contrast shapes behavior:** Bradley-Terry RLHF learns an explicit reward proxy + 4-model PPO; DPO folds the closed-form optimal policy into a 2-model contrastive loss where $\beta$ acts as the KL leash.
- **Monitor beyond accuracy:** Always track `logps/chosen`, `kl`, and output lengths to catch chosen log-prob collapse and verbosity gaming early.
- **Pick the right tool for your labels:** Pairs + SFT checkpoint -> DPO/SimPO/IPO; unpaired thumbs-up/down -> KTO; tight VRAM + single stage -> ORPO; verifiable math/code -> GRPO/RLVR.

**Connected Modules:**
- Previous: [SFT & Instruction Tuning](03-sft-and-instruction-tuning.md).
- Next: [Reasoning Models & Test-Time Compute](05-reasoning-models-and-test-time-compute.md).
- Applied tuning & safety: [Applied Preference & RL Fine-Tuning](../11-fine-tuning-and-adaptation/04-applied-preference-and-rl-fine-tuning.md), [Guardrails Architecture & Red Teaming](../15-safety-security-and-governance/04-guardrails-architecture-and-red-teaming.md).
