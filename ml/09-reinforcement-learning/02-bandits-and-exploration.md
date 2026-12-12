---
module: "09 — Reinforcement Learning"
topic: "Bandits & Exploration"
subtopic: "Regret Bounds, Epsilon-Greedy, UCB1, Beta-Bernoulli Thompson Sampling & LinUCB Contextual Bandits"
prerequisites: ["01-rl-foundations.md", "../01-math-foundations/02-probability-and-distributions.md"]
difficulty: "intermediate"
tags: ["rl", "bandits", "ucb1", "thompson-sampling", "linucb", "contextual-bandits", "regret", "ab-testing"]
status: "unread"
---

# Bandits & Exploration

```mermaid
flowchart LR
    CTX["Observe Context x_t (or None for MAB)"] --> ALG["Bandit Policy: UCB1 / Thompson / LinUCB"]
    ALG -->|"Pick Arm a_t (Mean + Uncertainty)"| ACT["Serve Creative / Rec / Variant"]
    ACT -->|"Observe Reward r_t"| UPD["Update Counts / Posterior / (A_a, b_a)"]
    UPD --> ALG
```

## 1. The Problem & Intuition

Suppose you need to pick among $K$ ad creatives, ranking models, or onboarding layouts. Each option yields a noisy reward when served, yet unlike chess or robotics, picking an ad for one request does not change the next user's state. This is the **Multi-Armed Bandit (MAB)** problem—and when user/request features $x_t$ inform which arm works best, a **Contextual Bandit**.

Why does this matter so much before jumping to DQN or PPO? Because a huge fraction of industry "RL problems" (recommendations, notifications, dynamic pricing, creative selection) have negligible state transitions. Treating them as full MDPs wastes orders of magnitude more data, risks Bellman divergence, and introduces delayed-credit variance you do not have.

A naive A/B test solves uncertainty by splitting traffic uniformly ($50/50$) for weeks until statistical power hits $80\%$, knowingly wasting half its impressions on the losing arm. A naive greedy policy flips the opposite mistake: pull each arm twice, lock onto whichever got lucky early, and starve the true winner forever. Every principled bandit resolves this exploration–exploitation tension with the same core principle: **explore in proportion to uncertainty, not uniformly at random.**

---

## 2. First-Principles Mechanics

### Cumulative Regret: Linear vs. Logarithmic Bounds

Let $\mu_a = \mathbb{E}[r \mid a]$ and $\mu^* = \max_a \mu_a$. **Cumulative regret** after $T$ rounds measures total expected reward forfeited relative to an oracle that always pulled the optimal arm $a^*$:

$$\text{Regret}(T) = T \mu^* - \sum_{t=1}^{T} \mathbb{E}[r_t] = \sum_{a:\, \Delta_a > 0} \Delta_a \, \mathbb{E}[N_a(T)], \qquad \Delta_a = \mu^* - \mu_a$$

- **Linear regret $\Theta(T)$:** The algorithm pulls suboptimal arms at a constant fraction of traffic forever (pure uniform exploration, or fixed $\varepsilon$-greedy, or greedy premature lock-in). Unacceptable.
- **Logarithmic regret $O(\log T)$:** The Lai–Robbins lower bound proves any consistent stochastic bandit algorithm must incur at least $\Omega\left(\sum_{\Delta_a > 0} \frac{\ln T}{\text{KL}(\mu_a \| \mu^*)}\right)$ regret. Achieving $O(\log T)$ means the fraction of exploratory mistakes shrinks toward zero as $\frac{\ln T}{T}$.

### Four Core Algorithms

1. **$\varepsilon$-Greedy (Fixed vs. Decaying):**
   With probability $\varepsilon$, pick a uniform random arm; otherwise pick $\arg\max_a \hat{\mu}_a$. Fixed $\varepsilon$ explores forever, suffering **linear regret** $\ge \frac{\varepsilon}{K} \sum_a \Delta_a \cdot T$ and wasting clicks equally on arms proven terrible and arms barely tested. Decaying $\varepsilon_t \propto \min(1, c K / (d^2 t))$ recovers $O(\log T)$ regret at the cost of knowing the gap scale $d$.

2. **UCB1 (Upper Confidence Bound — Optimism in the Face of Uncertainty):**
   Derived from Hoeffding's inequality for bounded rewards $r \in [0, 1]$, UCB1 picks the arm maximizing empirical mean plus a deterministic confidence radius:
   $$\text{UCB}_a(t) = \hat{\mu}_a + c \sqrt{\frac{2 \ln t}{n_a}}$$
   Notice how exploration is **directed and deterministic**: arms with few pulls $n_a$ carry a wide bonus $\propto 1/\sqrt{n_a}$, guaranteeing every arm is revisited as $\ln t$ grows slowly while keeping suboptimal pulls $N_a(T) \le O\left(\frac{\ln T}{\Delta_a^2}\right)$ for $O(\log T)$ total regret.

3. **Thompson Sampling (Beta-Bernoulli Bayesian Posterior):**
   Maintain a conjugate posterior over each arm's true success rate $\theta_a \sim \text{Beta}(\alpha_a, \beta_a)$ (starting from $\text{Beta}(1, 1) = \text{Uniform}(0, 1)$). At each round $t$:
   - Sample $\tilde{\theta}_a \sim \text{Beta}(\alpha_a, \beta_a)$ independently for every arm $a$.
   - Play $a_t = \arg\max_a \tilde{\theta}_a$ (**probability matching**: play each arm with its posterior probability of being optimal).
   - Observe binary reward $r_t \in \{0, 1\}$ and update $(\alpha_{a_t}, \beta_{a_t}) \leftarrow (\alpha_{a_t} + r_t,\; \beta_{a_t} + 1 - r_t)$.
   Because uncertain arms have wide Beta distributions whose upper tail occasionally beats the current leader, exploration happens automatically—and naturally diversifies across batched requests.

4. **LinUCB (Contextual Bandits for Personalization):**
   When user/item context $x_t \in \mathbb{R}^d$ governs reward ($\mathbb{E}[r_t \mid x_t, a] = x_t^T \theta_a^*$), maintain ridge-regression sufficient statistics per arm $a$:
   $$A_a = I_d + \sum_{s: a_s = a} x_s x_s^T, \qquad b_a = \sum_{s: a_s = a} r_s x_s, \qquad \hat{\theta}_a = A_a^{-1} b_a$$
   At round $t$, score each arm by its predicted reward plus its **ellipsoidal confidence width** along feature vector $x_t$:
   $$p_{t, a} = x_t^T \hat{\theta}_a + \alpha \sqrt{x_t^T A_a^{-1} x_t}$$
   Choosing the argmax explores directions in feature space where $A_a$ has low historical curvature (high uncertainty $x_t^T A_a^{-1} x_t$). For disjoint arm features of size $d$, LinUCB achieves $\tilde{O}(d \sqrt{T})$ regret—independent of the number of arms $K$ when parameters are shared!

| Algorithm | Regret Bound | Exploration Mechanism | Batched / Delayed Feedback | Production Fit |
| :--- | :--- | :--- | :--- | :--- |
| **Fixed $\varepsilon$-Greedy** | $O(T)$ linear | Undirected uniform noise | Fine (if $\varepsilon$ stays $>0$) | Sanity-check baseline only |
| **UCB1** | $O(\log T)$ | Directed, deterministic bonus | Poor in batches (identical picks) | Reproducible deterministic routing |
| **Thompson Sampling** | $O(\log T)$ | Directed, stochastic posterior draw | **Strong** (naturally diversifies) | Default choice for MABs |
| **LinUCB** | $\tilde{O}(d\sqrt{T})$ | Feature-space confidence ellipsoid | Moderate (batch matrix updates) | Real-time personalization & recsys |

---

## 3. Worked Numerical / Trace Example

### Part A — UCB1 vs. Greedy at $t = 100$

Suppose three ad creatives have binary click rewards after $t = 100$ total impressions:

| Creative | Impressions $n_a$ | Clicks $S_a$ | Failures $F_a$ | Empirical Mean $\hat{\mu}_a$ |
| :--- | ---: | ---: | ---: | ---: |
| **A** | $70$ | $7$ | $63$ | $0.100$ |
| **B** | $20$ | $3$ | $17$ | $0.150$ |
| **C** | $10$ | $1$ | $9$ | $0.100$ |

- **Greedy policy** selects **B** ($\hat{\mu}_B = 0.150$).
- **UCB1 ($c = 1.0$)** computes $\sqrt{2 \ln(100) / n_a}$ where $2 \ln(100) \approx 9.2103$:
  - $\text{UCB}_A = 0.100 + \sqrt{9.2103 / 70} = 0.100 + 0.363 = \mathbf{0.463}$
  - $\text{UCB}_B = 0.150 + \sqrt{9.2103 / 20} = 0.150 + 0.679 = \mathbf{0.829}$
  - $\text{UCB}_C = 0.100 + \sqrt{9.2103 / 10} = 0.100 + 0.960 = \mathbf{1.060}$
  **UCB1 selects C** despite its lower empirical CTR, because $n_C = 10$ leaves $0.960$ uncertainty—far larger than the $0.050$ gap between B and C.

### Part B — Thompson Sampling Beta-Bernoulli Update Trace

Starting from uniform prior $\text{Beta}(1, 1)$, after $10$ impressions and $1$ click on creative **C**:
- Posterior is $\text{Beta}(1 + 1,\; 1 + 9) = \text{Beta}(2, 10)$.
- Posterior mean: $\frac{2}{2 + 10} = \mathbf{0.1667}$ (smoothed upward by Laplace prior).
- Posterior standard deviation: $\sqrt{\frac{2 \times 10}{12^2 \times 13}} = \mathbf{0.1034}$.
Compare that to **A**'s posterior $\text{Beta}(8, 64)$ (mean $0.1111$, std $\mathbf{0.0368}$). Because C's std is nearly $3\times$ wider, samples $\tilde{\theta}_C \sim \text{Beta}(2, 10)$ regularly exceed $0.25$ and win draws against A and B until more impressions shrink C's variance. If the next impression on C produces a **click** ($r = 1$), C updates in $O(1)$ to $\text{Beta}(3, 10)$ (mean $0.2308$).

### Part C — LinUCB Contextual Score Trace

Suppose a user arrives with feature vector $x = [1.0, 0.5]^T$, and for arm $a$ we currently have $A_a = \text{diag}(2.0, 4.0)$, $b_a = [1.0, 0.8]^T$, and exploration weight $\alpha = 1.0$:
- Weight estimate: $\hat{\theta}_a = A_a^{-1} b_a = [1.0/2.0,\; 0.8/4.0]^T = [0.5,\; 0.2]^T$.
- Predicted reward: $x^T \hat{\theta}_a = 1.0(0.5) + 0.5(0.2) = \mathbf{0.600}$.
- Uncertainty bonus: $\alpha \sqrt{x^T A_a^{-1} x} = 1.0 \sqrt{\frac{1.0^2}{2.0} + \frac{0.5^2}{4.0}} = \sqrt{0.5 + 0.0625} = \sqrt{0.5625} = \mathbf{0.750}$.
- Final LinUCB score: $0.600 + 0.750 = \mathbf{1.350}$.

---

## 4. Minimal Production / Reference Pattern

```python
from __future__ import annotations

import math
import random


class BetaThompsonBandit:
    """Discounted Beta-Bernoulli Thompson Sampling supporting non-stationary arms."""

    def __init__(self, n_arms: int, discount: float = 1.0, seed: int = 42) -> None:
        self.n_arms = n_arms
        self.discount = discount  # < 1.0 (e.g. 0.995) adapts to ad fatigue / drift
        self.alpha = [1.0] * n_arms
        self.beta = [1.0] * n_arms
        self.rng = random.Random(seed)

    def select_arm(self) -> int:
        draws = [self.rng.betavariate(self.alpha[i], self.beta[i]) for i in range(self.n_arms)]
        return max(range(self.n_arms), key=lambda i: draws[i])

    def update(self, arm: int, reward: int) -> None:
        if self.discount < 1.0:
            for i in range(self.n_arms):
                # Decay toward prior (1.0, 1.0) so stale impressions fade
                self.alpha[i] = 1.0 + self.discount * (self.alpha[i] - 1.0)
                self.beta[i] = 1.0 + self.discount * (self.beta[i] - 1.0)
        self.alpha[arm] += float(reward)
        self.beta[arm] += float(1 - reward)


def ucb1_select(counts: list[int], mean_rewards: list[float], total_steps: int, c: float = 1.0) -> int:
    """Deterministic UCB1 arm selection."""
    for i, n in enumerate(counts):
        if n == 0:
            return i
    t = max(1, total_steps)
    scores = [
        mean_rewards[i] + c * math.sqrt(2.0 * math.log(t) / counts[i])
        for i in range(len(counts))
    ]
    return max(range(len(counts)), key=lambda i: scores[i])


if __name__ == "__main__":
    ts = BetaThompsonBandit(n_arms=3, discount=0.995, seed=7)
    true_probs = [0.08, 0.18, 0.11]
    rng = random.Random(7)
    chosen_counts = [0, 0, 0]
    for _ in range(500):
        arm = ts.select_arm()
        chosen_counts[arm] += 1
        r = 1 if rng.random() < true_probs[arm] else 0
        ts.update(arm, r)
    assert chosen_counts[1] > chosen_counts[0] and chosen_counts[1] > chosen_counts[2]
    assert ucb1_select([70, 20, 10], [0.10, 0.15, 0.10], 100) == 2
```

---

## 5. Failure Modes, Tradeoffs & Reality

| Failure Mode | Symptom | Root Cause | Fix |
| :--- | :--- | :--- | :--- |
| **Non-Stationarity / Ad Fatigue** | Winning creative CTR slides steadily for weeks; traffic stays locked on it | Accumulated $n_a$ shrinks bonus/posterior variance to $\sim 0$ | Exponential discounting ($\gamma_{\text{disc}} < 1$), sliding windows, or age context |
| **Batched Routing Collapse (UCB)** | Model updates hourly; every single user in the hour gets the same arm | UCB is deterministic between updates | Switch to Thompson Sampling (stochastic draws diversify batches naturally) |
| **Biased Post-Hoc Inference** | Standard A/B p-values look significant on false winners | Adaptive allocation breaks i.i.d. sampling (survivorship bias) | Reserve a small $2\text{–}5\%$ uniform random holdout + IPS / always-valid CIs |
| **Delayed Feedback Skew** | Arms with slow conversion look weak initially and get starved | Updates record impressions (`0`) hours before conversions (`1`) arrive | Update only after attribution window closes, or model delay weights |
| **Proxy Reward Misalignment** | Click-through rate rises while 7-day retention or revenue drops | Bandit optimizes immediate noisy click signal | Optimize composite reward with guardrail holdouts |

**What breaks first in practice:** Two operational details burn real recommender/ad bandit launches before math does: **non-stationarity** and **inference bias**. Real arms decay (ad fatigue, news cycle decay, seasonal inventory shifts), so an undiscounted bandit locks onto last week's winner using $10^6$ stale impressions. Second, once product teams turn on a bandit, stakeholders inevitably ask *"what was the exact lift?"*—and naive confidence intervals computed on adaptive bandit logs are biased downward because arms that happen to run hot early get *more* samples, while unlucky arms stop getting samples to regress to the mean. Always log the serving propensity $p(a_t \mid x_t)$ alongside a small uniform exploration slice so **Inverse Propensity Scoring (IPS)** and unbiased offline replay work cleanly.

---

## 6. Interview Angles

### Q1 [Easy]: Why does fixed $\varepsilon$-greedy suffer linear regret, and how do UCB1 and Thompson Sampling achieve $O(\log T)$?
With a fixed $\varepsilon$, the algorithm picks a random arm on $\varepsilon T$ rounds forever—even after accumulating millions of samples proving those arms are suboptimal—causing regret to grow linearly as $\Omega(\varepsilon T)$. Both **UCB1** and **Thompson Sampling** explore *proportionally to uncertainty*: as an arm's sample count $n_a$ grows, its confidence width $\sqrt{2\ln t / n_a}$ (UCB1) or Beta posterior standard deviation (Thompson) shrinks at rate $O(1/\sqrt{n_a})$. Suboptimal arms are sampled only $O(\ln T / \Delta_a^2)$ times over horizon $T$, achieving the Lai–Robbins $O(\log T)$ lower bound.

**Cross-questions to expect:**
- *"What is the simplest fix to give $\varepsilon$-greedy $O(\log T)$ regret?"* — Decay $\varepsilon_t \propto 1/t$, though it still explores poorly compared to UCB/Thompson because its random draws remain undirected among non-greedy arms.
- *"Why does UCB1 need $\ln t$ in the numerator instead of a constant?"* — Without $\ln t$, if the true best arm happened to get an unlucky string of zeros early on, a shrinking constant numerator could stop revisiting it forever.

**Trap:** Calling UCB1 "randomized exploration." UCB1 is 100% deterministic given historical counts; exploration comes from optimism, not random sampling.

### Q2 [Medium]: When would you deploy a Bandit vs. a classic A/B test—and can you combine them?
Choose an **A/B test** when you need an unbiased, high-power causal estimate for a permanent product/architectural decision (e.g., launching a new checkout flow) where stakeholders require valid $p$-values and fixed-sample inference. Choose a **Bandit** when the decision is ongoing among many transient options (ad creatives, headlines, ranking models) and sending $50\%$ of traffic to losers for weeks is unacceptably expensive.

You can—and in production **should**—combine them: allocate $90\text{–}95\%$ of traffic via Thompson Sampling (or LinUCB) to minimize regret, while keeping a $5\text{–}10\%$ **uniform random holdout** (and logging exact serving propensities) to compute unbiased lifts, detect non-stationary drift, and evaluate new counterfactual policies offline.

**Cross-questions to expect:**
- *"Why are standard A/B t-tests invalid on pure bandit data?"* — Because future sample sizes depend on past observed outcomes, inflating false-positive rates and biasing empirical means of under-sampled arms downward.
- *"When does a contextual bandit stop being sufficient and require full RL?"* — As soon as today's action causally changes tomorrow's state—for example, sending a push notification today causes a user to mute notifications tomorrow, or recommending a prerequisite lesson changes future mastery.

**Trap:** Recommending a bandit for a 2-variant UI change that requires rigorous statistical sign-off, or forgetting to reserve a logged random holdout when running a production bandit.

### Q3 [Hard]: Your production Thompson Sampling ad-creative bandit converged on Creative A in 48 hours, yet overall campaign conversion rate steadily dropped over the next 3 weeks. Diagnose and fix it.
This is **non-stationarity (ad fatigue) coupled with collapsed exploration**. Creative A genuinely outperformed early on, accumulating huge counts $(\alpha_A, \beta_A)$ that shrank its Beta posterior variance near zero. As users saw Creative A repeatedly, its true conversion rate decayed—yet its huge historical sample weight prevented recent failures from pulling its posterior down, and narrow variance prevented other creatives from winning posterior draws.

**Diagnostic steps:**
1. Check **per-arm CTR/CVR over time** inside the fixed uniform holdout slice (separating true creative fatigue from market-wide traffic shifts).
2. Inspect **traffic share / arm entropy** over time to confirm exploration collapsed onto A.

**Fixes:**
- Apply **Discounted Thompson Sampling** (decaying $\alpha, \beta$ toward prior each step or day) or a **sliding window** of recent $W$ days so stale impressions expire.
- Add a **minimum exploration floor** (e.g., $2\text{–}5\%$ uniform or forced-exploration slice) and log propensities for offline replay.
- Upgrade to a **contextual bandit (LinUCB / neural bandit)** that includes `creative_age` and `user_exposure_count` as explicit features so the model predicts fatigue directly.

**Cross-questions to expect:**
- *"Would switching from Thompson Sampling to UCB1 have prevented this?"* — No. Standard UCB1 also assumes stationary reward distributions and gets even harder to unstick once $n_A \gg n_B$ unless discounted.
- *"How do you pick the discount factor $\gamma_{\text{disc}}$?"* — Match the effective half-life $\frac{\ln 2}{1 - \gamma_{\text{disc}}}$ to the historical decay timescale of creative performance (e.g., 3–7 days for display ads).

**Trap:** Blaming the bandit algorithm choice (UCB vs. Thompson) instead of the broken **stationarity assumption**.

---

## 7. Takeaways & Connections

- **Bandits** strip away state transitions to solve exploration–exploitation cleanly; always verify whether a problem is a contextual bandit before deploying full RL.
- Fixed $\varepsilon$-greedy incurs **linear regret** $O(T)$; **UCB1** (deterministic optimism) and **Thompson Sampling** (Bayesian probability matching) achieve the optimal **$O(\log T)$** bound.
- **LinUCB** extends exploration to feature space ($x_t^T A_a^{-1} x_t$) for personalization, while **discounting + random holdouts** protect production bandits against ad fatigue and biased post-hoc evaluation.
- **Next:** [03 — Value-Based Methods](03-value-based-methods.md) (adding state transitions and TD bootstrapping when actions change future states).
- **Evaluation & Experimentation:** [A/B Testing & Experimentation](../04-evaluation/06-ab-testing-experimentation.md) · [Causal Inference & IPS](../04-evaluation/07-causal-inference.md) · [Math Rapid-Fire](../01-math-foundations/_rapid-fire.md).
