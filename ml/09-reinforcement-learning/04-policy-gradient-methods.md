---
module: "09 — Reinforcement Learning"
topic: "Policy Gradient Methods"
subtopic: "Policy Gradient Theorem, REINFORCE & Baselines, Actor-Critic, GAE, TRPO vs PPO, GRPO & SAC"
prerequisites: ["01-rl-foundations.md", "03-value-based-methods.md"]
difficulty: "intermediate"
tags: ["rl", "reinforce", "actor-critic", "gae", "ppo", "trpo", "grpo", "sac", "rlhf"]
status: "unread"
---

# Policy Gradient Methods — REINFORCE, Actor-Critic, PPO & SAC

```mermaid
flowchart LR
    PI["Actor Policy pi_theta(a | s)"] -->|"Sample Trajectories"| ENV["Environment / Verifier"]
    ENV -->|"Rewards r_t & Next States"| CRIT["Critic V_phi(s)"]
    CRIT -->|"TD Residuals delta_t"| GAE["GAE(lambda) Advantages A_t"]
    GAE -->|"Ratio r_t = pi_theta / pi_old"| PPO["PPO Clipped Surrogate + Entropy Bonus"]
    PPO -->|"Ascent Step (Bound KL)"| PI
    GAE -->|"MSE Value Regression"| CRIT
```

## 1. The Problem & Intuition

Value-based methods (DQN) derive behavior indirectly via $\arg\max_a Q(s, a)$. That indirection breaks down in three common regimes:

1. **Continuous or huge action spaces:** A 7-DoF robot arm has continuous joint torques; an LLM generates tokens over a $128{,}000$-token vocabulary. Taking $\arg\max_a Q(s, a)$ at every step is intractable or inaccurate.
2. **Stochastic optimal policies:** In rock-paper-scissors or partially observable environments, every deterministic greedy policy is strictly suboptimal—you *must* randomize.
3. **Discontinuous policy flips:** A tiny perturbation to $Q$ flips $\arg\max_a Q$ discontinuously, destabilizing optimization.

**Policy gradient methods** parameterize a stochastic policy $\pi_\theta(a \mid s)$ directly and climb expected return $J(\theta)$ via gradient ascent. Think of coaching a tennis player without knowing physics: watch a match, compare the outcome against how well you expected them to perform (**the baseline**), and amplify shots that beat expectation while suppressing shots that fell short. Scaling that intuition stably requires three progressive fixes: **baseline variance reduction** (REINFORCE $\to$ Actor-Critic + GAE), **step-size trust regions** (TRPO $\to$ PPO), and **entropy regularization** (SAC) for continuous control.

---

## 2. First-Principles Mechanics

### The Policy Gradient Theorem & Log-Derivative Trick

Maximize expected trajectory return $J(\theta) = \mathbb{E}_{\tau \sim p_\theta}[R(\tau)]$. Because the trajectory distribution $p_\theta(\tau) = p(s_0)\prod_t \pi_\theta(a_t \mid s_t) P(s_{t+1} \mid s_t, a_t)$ depends on $\theta$, differentiating inside the expectation seems to require differentiating unknown dynamics $P$. Using the identity $\nabla_\theta p_\theta(\tau) = p_\theta(\tau)\nabla_\theta \log p_\theta(\tau)$ (**log-derivative trick**), the environment terms $\log p(s_0)$ and $\log P(s_{t+1} \mid s_t, a_t)$ vanish cleanly because they do not depend on $\theta$:

$$\nabla_\theta J(\theta) = \mathbb{E}_{\tau \sim \pi_\theta}\!\left[\sum_{t=0}^{T-1} \nabla_\theta \log \pi_\theta(a_t \mid s_t)\, \Psi_t\right]$$

where $\Psi_t$ is the causal return-to-go $G_t = \sum_{k=0}^{T-1-t} \gamma^k r_{t+k}$ (**REINFORCE**). No model of $P(s' \mid s, a)$ appears anywhere—making policy gradients purely model-free.

### Variance Reduction: Baselines & GAE($\lambda$)

Raw REINFORCE suffers extreme gradient variance because $G_t$ sums noise over an entire trajectory—and if all rewards are positive, *every* sampled action gets reinforced regardless of whether it was better or worse than average.

Subtracting any state-only baseline $b(s_t)$ leaves the expectation **strictly unbiased** because:

$$\mathbb{E}_{a_t \sim \pi_\theta(\cdot \mid s_t)}\!\big[\nabla_\theta \log \pi_\theta(a_t \mid s_t)\, b(s_t)\big] = b(s_t)\sum_{a} \pi_\theta(a \mid s_t)\frac{\nabla_\theta \pi_\theta(a \mid s_t)}{\pi_\theta(a \mid s_t)} = b(s_t)\nabla_\theta(1) = 0$$

Setting $b(s_t) = V_\phi(s_t)$ learned by a **Critic** turns $\Psi_t$ into the **Advantage** $A(s_t, a_t) = Q(s_t, a_t) - V(s_t)$. To balance TD's low variance against Monte Carlo's zero bias, **Generalized Advantage Estimation (GAE)** takes an exponentially weighted sum of TD residuals $\delta_t = r_t + \gamma V_\phi(s_{t+1}) - V_\phi(s_t)$:

$$\hat{A}_t^{\text{GAE}(\gamma, \lambda)} = \sum_{l=0}^{\infty} (\gamma \lambda)^l \delta_{t+l} = \delta_t + (\gamma \lambda)\hat{A}_{t+1}^{\text{GAE}}$$

- $\lambda = 0$: $\hat{A}_t = \delta_t$ (pure 1-step TD; lowest variance, highest critic bias).
- $\lambda = 1$: $\hat{A}_t = G_t - V_\phi(s_t)$ (Monte Carlo advantage; unbiased, high variance).
- $\lambda \approx 0.95$: standard sweet spot across robotics and RLHF.

### Trust Regions: TRPO vs. PPO Clipped Surrogate

In supervised learning, a bad gradient step merely slows training. In on-policy RL, one oversized gradient step ruins $\pi_\theta$, which immediately collects terrible rollouts on the next batch, causing **irrecoverable policy collapse**.

- **TRPO (Trust Region Policy Optimization):** Maximizes the importance-sampled surrogate $L(\theta) = \mathbb{E}_t\big[r_t(\theta) \hat{A}_t\big]$ (where $r_t(\theta) = \frac{\pi_\theta(a_t \mid s_t)}{\pi_{\theta_{\text{old}}}(a_t \mid s_t)}$) subject to a hard average KL constraint $D_{\text{KL}}(\pi_{\theta_{\text{old}}} \,\|\, \pi_\theta) \le \delta$. Principled, yet requires second-order Fisher-vector products and conjugate gradient solvers.
- **PPO (Proximal Policy Optimization):** Replaces the second-order KL constraint with a first-order **clipped pessimistic surrogate** ($\epsilon \approx 0.1\text{–}0.2$):
  $$L^{\text{CLIP}}(\theta) = \mathbb{E}_t\!\left[\min\!\Big(r_t(\theta)\hat{A}_t,\;\; \text{clip}\big(r_t(\theta),\, 1-\epsilon,\, 1+\epsilon\big)\hat{A}_t\Big)\right]$$
  Notice how the $\min$ operator enforces conservatism asymmetrically:
  - When $\hat{A}_t > 0$ (good action), gain caps once $r_t > 1+\epsilon$ (zero incentive to over-increase $\pi_\theta$ in one batch).
  - When $\hat{A}_t < 0$ (bad action), gain caps once $r_t < 1-\epsilon$ (zero incentive to crush $\pi_\theta$ to zero in one batch), while *retaining* full gradient if $\pi_\theta$ moves in the wrong direction ($r_t > 1+\epsilon$).
  Because the incentive to drift far from $\pi_{\theta_{\text{old}}}$ is removed, PPO safely reuses each collected rollout batch for $K$ minibatch SGD epochs.

### GRPO & Continuous Control (SAC)

- **GRPO (Group Relative Policy Optimization):** In LLM post-training, PPO's value critic $V_\phi$ doubles GPU VRAM! GRPO eliminates the critic by sampling a group of $G$ completions per prompt, scoring them with a verifier/reward model, and computing group-normalized advantages $\hat{A}_i = (r_i - \bar{r}) / \sigma_r$ inside PPO's clipped surrogate plus an explicit reference KL penalty.
- **SAC (Soft Actor-Critic):** For continuous robotics where on-policy PPO is too sample-hungry, **SAC** trains off-policy from a replay buffer using twin clipped Q-critics (preventing max-bias, like TD3) and maximizes **return plus policy entropy**:
  $$J(\pi) = \mathbb{E}\!\left[\sum_t \gamma^t \Big(r_t + \alpha \mathcal{H}\big(\pi(\cdot \mid s_t)\big)\Big)\right]$$
  Automatic temperature tuning of $\alpha$ keeps exploration intrinsic and prevents premature deterministic collapse.

| Method | Data Reuse | Advantage / Critic | Step Constraint | Best Suited For |
| :--- | :--- | :--- | :--- | :--- |
| **REINFORCE** | On-policy (1 step) | MC return $G_t - b(s)$ | None (tiny LR) | Conceptual baseline; tiny problems |
| **TRPO** | On-policy | GAE + Value net $V_\phi$ | Hard KL via Fisher-CG | Theoretical monotonic guarantees |
| **PPO** | On-policy ($K$ epochs) | GAE + Value net $V_\phi$ | Clipped ratio $r_t \in [1\pm\epsilon]$ | General RL, simulation & RLHF |
| **GRPO** | On-policy (group) | Group z-score (no critic) | Clipped ratio + Ref KL | LLM reasoning / verifiable rewards |
| **SAC** | Off-policy (replay) | Twin Q-critics $Q_1, Q_2$ | Maximum entropy $\alpha\mathcal{H}$ | Continuous control / real robotics |

---

## 3. Worked Numerical / Trace Example

### Part A — Why Baselines Flip Update Sign

Suppose in state $s$, the policy probabilities over 3 actions are $\pi = [0.5, 0.3, 0.2]$. An episode samples $a_2$ and observes return $G = 10.0$:
- **Without baseline:** Policy gradient pushes $\log \pi(a_2 \mid s)$ upward weighted by $+10.0$—reinforcing $a_2$.
- **With critic baseline $V(s) = 12.0$:** Advantage is $\hat{A} = G - V(s) = 10.0 - 12.0 = \mathbf{-2.0}$. Because $10.0$ underperformed the state's expected $12.0$, the gradient pushes $\log \pi(a_2 \mid s)$ **downward**—opposite sign from identical experience!

### Part B — 2-Step GAE($\lambda$) Trace

Let $\gamma = 0.99$, $\lambda = 0.95$, rewards $r_0 = 1.0, r_1 = 0.0$ (terminal at $t=2$), and critic values $V(s_0) = 2.0, V(s_1) = 1.5, V(s_2) = 0.0$:
1. **TD residuals:**
   - $\delta_1 = r_1 + \gamma V(s_2) - V(s_1) = 0.0 + 0.99(0.0) - 1.5 = \mathbf{-1.500}$
   - $\delta_0 = r_0 + \gamma V(s_1) - V(s_0) = 1.0 + 0.99(1.5) - 2.0 = 1.0 + 1.485 - 2.0 = \mathbf{+0.485}$
2. **Backward GAE recursion ($\hat{A}_t = \delta_t + \gamma\lambda \hat{A}_{t+1}$):**
   - $\hat{A}_1 = \delta_1 = \mathbf{-1.5000}$
   - $\hat{A}_0 = 0.485 + (0.99 \times 0.95)(-1.5000) = 0.485 - 1.4108 = \mathbf{-0.9258}$

Notice how $\hat{A}_0$ blends the positive local surprise ($+0.485$) with the discounted future crash ($-1.4108$).

### Part C — PPO Clipped Surrogate Cases ($\epsilon = 0.2$)

Suppose current ratio $r_t(\theta) = \frac{\pi_\theta}{\pi_{\text{old}}} = \mathbf{1.4}$ (outside $[0.8, 1.2]$):
- **Case 1 ($\hat{A}_t = +2.0$, good action already boosted $+40\%$):**
  - Unclipped: $1.4 \times 2.0 = 2.80$
  - Clipped: $\text{clip}(1.4, 0.8, 1.2) \times 2.0 = 1.2 \times 2.0 = 2.40$
  - $\min(2.80, 2.40) = \mathbf{2.40}$ (constant in $\theta$ $\implies \nabla_\theta = \mathbf{0}$, stopping further drift!)
- **Case 2 ($\hat{A}_t = -2.0$, bad action accidentally boosted $+40\%$):**
  - Unclipped: $1.4 \times (-2.0) = -2.80$
  - Clipped: $1.2 \times (-2.0) = -2.40$
  - $\min(-2.80, -2.40) = \mathbf{-2.80}$ (unclipped term is selected, preserving full negative gradient to pull $\pi_\theta$ back down!)

---

## 4. Minimal Production / Reference Pattern

```python
from __future__ import annotations

import torch
import torch.nn as nn
import torch.nn.functional as F
from torch.distributions import Categorical


def compute_gae(
    rewards: torch.Tensor,
    values: torch.Tensor,
    next_value: torch.Tensor,
    dones: torch.Tensor,
    gamma: float = 0.99,
    lam: float = 0.95,
) -> tuple[torch.Tensor, torch.Tensor]:
    """Compute GAE(lambda) advantages and value targets over a rollout of length T."""
    t_len = rewards.size(0)
    advantages = torch.zeros_like(rewards)
    gae = torch.zeros((), device=rewards.device, dtype=rewards.dtype)
    for t in reversed(range(t_len)):
        v_next = next_value if t == t_len - 1 else values[t + 1]
        non_terminal = 1.0 - dones[t]
        delta = rewards[t] + gamma * v_next * non_terminal - values[t]
        gae = delta + gamma * lam * non_terminal * gae
        advantages[t] = gae
    returns = advantages + values
    return advantages, returns


def ppo_loss(
    policy_net: nn.Module,
    value_net: nn.Module,
    obs: torch.Tensor,
    actions: torch.Tensor,
    old_log_probs: torch.Tensor,
    advantages: torch.Tensor,
    returns: torch.Tensor,
    clip_eps: float = 0.2,
    ent_coef: float = 0.01,
    vf_coef: float = 0.5,
) -> tuple[torch.Tensor, float]:
    """Compute PPO clipped actor loss + value loss - entropy bonus + approx KL."""
    dist = Categorical(logits=policy_net(obs))
    new_log_probs = dist.log_prob(actions)
    entropy = dist.entropy().mean()

    # Standardize advantages per minibatch for gradient scale stability
    adv_norm = (advantages - advantages.mean()) / (advantages.std() + 1e-8)
    log_ratio = new_log_probs - old_log_probs
    ratio = torch.exp(log_ratio)

    surr1 = ratio * adv_norm
    surr2 = torch.clamp(ratio, 1.0 - clip_eps, 1.0 + clip_eps) * adv_norm
    actor_loss = -torch.min(surr1, surr2).mean()
    value_loss = F.mse_loss(value_net(obs).squeeze(-1), returns)

    with torch.no_grad():
        approx_kl = ((ratio - 1.0) - log_ratio).mean().item()

    total_loss = actor_loss + vf_coef * value_loss - ent_coef * entropy
    return total_loss, approx_kl


if __name__ == "__main__":
    actor = nn.Linear(6, 3)
    critic = nn.Linear(6, 1)
    obs = torch.randn(10, 6)
    acts = torch.randint(0, 3, (10,))
    with torch.no_grad():
        old_lp = Categorical(logits=actor(obs)).log_prob(acts)
        vals = critic(obs).squeeze(-1)
    adv, ret = compute_gae(torch.ones(10), vals, torch.tensor(0.0), torch.zeros(10))
    loss, kl = ppo_loss(actor, critic, obs, acts, old_lp, adv, ret)
    loss.backward()
    assert kl >= 0.0 and adv.shape == (10,)
```

---

## 5. Failure Modes, Tradeoffs & Reality

| Failure Mode | Symptom | Root Cause | Fix |
| :--- | :--- | :--- | :--- |
| **Entropy Collapse** | Policy entropy hits $\approx 0$ early; agent locks onto mediocre action | Learning rate too high, missing entropy bonus, or unnormalized rewards | Add entropy coefficient (`0.01`), anneal LR, normalize advantages |
| **Policy Collapse (Stale Ratios)** | Return climbs steadily then drops off a cliff permanently | Too many SGD epochs on one batch push $r_t$ far outside trust region | Monitor `approx_kl`; early-stop epoch loop if $\text{KL} > 0.015$ |
| **Critic Overfitting / Flat Loss** | Advantages $\hat{A}_t \approx 0$ everywhere; actor stops learning | Critic overfits single rollout trajectories or reward scaling is broken | Value clipping, lower critic LR, reward normalization, GAE $\lambda \approx 0.95$ |
| **On-Policy Sample Starvation** | Robotics or real-user policy needs $10^7$ interactions to converge | PPO discards rollouts after every policy update | Switch to off-policy **SAC** (continuous) or Offline RL / World Models |
| **RLHF Reward Over-Optimization** | Learned Reward Model score climbs while human quality degrades | Policy exploits proxy quirks (verbosity, sycophancy, formatting) | Enforce KL penalty $\beta D_{\text{KL}}(\pi_\theta \,\|\, \pi_{\text{ref}})$ & eval human ratings vs. KL |

**What breaks first in practice:** Experienced RL engineers treat published PPO papers as claims about *implementation hygiene* rather than pure equations: advantage normalization per minibatch, orthogonal weight initialization, observation running-mean/std normalization, value-loss clipping, and KL early-stopping routinely account for more return gap than tuning $\epsilon$ itself. And in **RLHF**, remember that PPO's clipping bounds step size relative to $\pi_{\theta_{\text{old}}}$, *not* total drift from the starting SFT model $\pi_{\text{ref}}$—which is why RLHF must add an explicit KL penalty against $\pi_{\text{ref}}$ to stop Goodhart's Law reward hacking.

---

## 6. Interview Angles

### Q1 [Easy]: Why do we need Policy Gradients when Q-learning already converges to $Q^*$?
Q-learning derives actions via $\arg\max_a Q(s, a)$, which breaks in three situations: (1) **continuous or huge action spaces** (robot joint torques, LLM vocabularies) where enumerating $\max_a$ is impossible; (2) **stochastic optimal policies** (rock-paper-scissors or aliased POMDP states) where greedy policies are strictly exploitable; and (3) **smooth optimization**, because policy gradients adjust action probabilities continuously rather than flipping discontinuously when $Q$-estimates cross.

**Cross-questions to expect:**
- *"When does Q-learning / DQN beat PPO?"* — Discrete action spaces where environment steps are expensive and off-policy replay buffers dramatically cut sample complexity.
- *"Can value-based ideas still handle continuous control?"* — Yes, via hybrid actor-critic methods like **TD3** and **SAC**, which learn a continuous actor alongside twin Q-critics.

**Trap:** Saying "policy gradients have lower variance than Q-learning." Vanilla policy gradients actually have *higher* variance than bootstrapped TD methods, which is why Actor-Critic and GAE exist.

### Q2 [Medium]: Why does PPO take the `min` of the unclipped and clipped surrogate rather than just clipping the probability ratio $r_t(\theta)$?
Simply clipping $r_t(\theta)$ inside $[1-\epsilon, 1+\epsilon]$ kills gradients whenever $r_t$ leaves the interval—*even if the policy moved in the wrong direction* (e.g., increasing probability on a negative-advantage action so $r_t > 1+\epsilon$), leaving the policy stranded with zero corrective gradient! Taking $\min(r_t \hat{A}_t,\; \text{clip}(r_t, 1-\epsilon, 1+\epsilon)\hat{A}_t)$ forms a **pessimistic lower bound**: it zeroes out the gradient only when the update *agrees* with $\hat{A}_t$ beyond the trust region, while keeping the full unclipped corrective gradient whenever $\pi_\theta$ drifts in the harmful direction.

**Cross-questions to expect:**
- *"Does PPO's clip guarantee a bounded KL divergence between $\pi_{\theta_{\text{old}}}$ and $\pi_\theta$?"* — No. Clipping bounds individual token/action ratios only at the first step of an epoch; over multiple minibatch epochs, total KL can still spike—so production PPO monitors empirical KL and early-stops epochs when `approx_kl > 0.015`.
- *"Why does TRPO use conjugate gradients while PPO does not?"* — TRPO enforces a quadratic KL constraint directly using the Fisher information matrix (second-order), whereas PPO approximates the trust region purely with first-order clipping.

**Trap:** Claiming PPO's baseline $V(s)$ speeds up convergence by changing the true gradient direction. State-only baselines leave the expected gradient *identical* and work strictly by reducing Monte Carlo variance.

### Q3 [Hard]: In an LLM RLHF run using PPO, Reward Model (RM) scores rise monotonically over 5,000 steps while human win-rate peaks at step 1,200 and then drops sharply. Diagnose what is happening and compare PPO vs. GRPO vs. DPO here.
This is **reward over-optimization (Goodhart's Law)**. The learned reward model $r_\phi(x, y)$ is an imperfect finite-data proxy for human preference. Past step 1,200, KL divergence $D_{\text{KL}}(\pi_\theta \,\|\, \pi_{\text{ref}})$ grows large enough that $\pi_\theta$ enters out-of-distribution text styles (excessive verbosity, sycophancy, rigid bullet formatting) where $r_\phi$ extrapolates high scores while true human quality falls—forming the classic inverted-U curve against $\sqrt{\text{KL}}$.

**Diagnosis & Remediation:**
1. Plot **human/gold eval vs. $D_{\text{KL}}(\pi_\theta \,\|\, \pi_{\text{ref}})$** and response length to locate the KL sweet spot.
2. Raise KL penalty $\beta$ (or early-stop at step 1,200), add **length normalization / reward ensembles** (penalizing uncertainty across multiple RMs), or retrain the RM on fresh on-policy samples (iterated RLHF).
3. **Architecture choice:** Use **PPO** when you have dense token-level credit needs and compute for a 4-model stack; use **GRPO** for verifiable reasoning tasks (math/code) to drop the critic and halve training VRAM; use **DPO** when offline static preference pairs suffice and you want to avoid online RL instability altogether.

**Cross-questions to expect:**
- *"Why does DPO still suffer over-optimization even without a separate reward model?"* — DPO implicitly optimizes a closed-form Bradley-Terry reward $\beta \log(\pi_\theta/\pi_{\text{ref}})$ on finite offline preference pairs, so too small a $\beta$ or too many epochs still overfits annotator quirks and causes chosen log-prob collapse.
- *"How does GRPO compute advantages without a value critic?"* — By sampling $G$ completions per prompt and normalizing rewards within the group: $\hat{A}_i = (r_i - \mu_{\text{group}}) / \sigma_{\text{group}}$.

**Trap:** Blaming PPO hyperparameters (like `clip_eps`) for RM over-optimization. PPO is faithfully maximizing the reward you gave it; the failure is proxy misspecification and excessive KL drift from $\pi_{\text{ref}}$.

---

## 7. Takeaways & Connections

- **Policy Gradients** directly optimize $\pi_\theta(a \mid s)$ via the **log-derivative trick**, unlocking continuous and stochastic action spaces without environment dynamics $P$.
- Subtracting a state baseline $V_\phi(s)$ leaves gradients unbiased while slashing variance; **GAE($\lambda$)** tunes the TD-vs-MC bias-variance dial smoothly.
- **PPO** approximates TRPO's KL trust region with a first-order clipped pessimistic surrogate, **GRPO** drops the critic via group-relative baselines, and **SAC** adds maximum-entropy exploration for sample-efficient continuous control.
- **LLM Alignment & Reasoning Deep-Dives:**
  - [Preference Tuning: RLHF, DPO, ORPO, KTO & Constitutional AI](../../ai-engineering/10-pretraining-alignment-and-reasoning/04-preference-tuning-rlhf-dpo-and-variants.md) — full Bradley-Terry 4-model PPO stack, DPO closed-form derivation, and chosen log-prob collapse.
  - [Reasoning Models & Test-Time Compute](../../ai-engineering/10-pretraining-alignment-and-reasoning/05-reasoning-models-and-test-time-compute.md) — GRPO, verifiable rewards (RLVR), and test-time MCTS/search scaling.
- **Adjacent Modules:** [01 — RL Foundations](01-rl-foundations.md) · [03 — Value-Based Methods](03-value-based-methods.md) · [05 — Advanced & Deep RL](05-advanced-and-deep-rl.md) · [Governance, Safety & LLM Bridge](../12-responsible-ai/03-governance-safety-and-llm-bridge.md).
