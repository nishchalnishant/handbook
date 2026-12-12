---
module: "09 — Reinforcement Learning"
topic: "Value-Based Methods"
subtopic: "Monte Carlo vs TD(0), SARSA vs Q-Learning, Max-Bias Overestimation, Deadly Triad, DQN, Double & Dueling DQN"
prerequisites: ["01-rl-foundations.md", "02-bandits-and-exploration.md", "../05-deep-learning-core/05-loss-functions.md"]
difficulty: "intermediate"
tags: ["rl", "td-learning", "q-learning", "sarsa", "dqn", "double-dqn", "dueling-dqn", "deadly-triad"]
status: "unread"
---

# Value-Based Methods — TD Learning, Q-Learning & DQN

```mermaid
flowchart LR
    ENV["Environment Transition (s, a, r, s', done)"] --> RB["Experience Replay Buffer (Decorrelates Samples)"]
    RB -->|"Minibatch"| QNET["Online Q-Network Q_theta(s, a)"]
    RB -->|"s' for Target"| TARG["Target Q-Network Q_theta_minus(s', a')"]
    QNET -->|"Double DQN: argmax_a' Q_theta(s', a')"| TARG
    TARG -->|"Target y = r + gamma * Q_target"| LOSS["Huber Loss L(Q_theta(s, a), y)"]
    QNET --> LOSS
    LOSS -->|"Polyak / Periodic Sync"| TARG
```

## 1. The Problem & Intuition

Value Iteration requires knowing the full transition table $P(s' \mid s, a)$ and enumerating every state—impossible in real systems where dynamics are unknown and observations are high-dimensional images or sensor vectors. How do you learn optimal values $Q^*(s, a)$ strictly from sampled interaction?

Imagine learning commute times across a city. Under **Monte Carlo (MC)** learning, you drive the entire 45-minute route, record the final arrival time, and update every intersection afterward—unbiased, yet slow and impossibly noisy because every random traffic light along the full trip corrupts the update. Under **Temporal-Difference (TD)** learning, you update after crossing just *one* block: *"I expected 30 minutes total; 10 minutes in, my new remaining estimate is 25 minutes, so my original estimate was 5 minutes too optimistic."* You learn a guess from a guess (**bootstrapping**) without waiting for the trip to finish.

Bootstrapping makes model-free control fast and applicable to continuing tasks, yet combining it with neural networks and off-policy replay triggers two classic instabilities: **maximization overestimation bias** and **Deadly Triad divergence**. Everything in Deep Q-Networks (DQN) exists to tame those two failures.

---

## 2. First-Principles Mechanics

### Monte Carlo vs. TD(0) & Bias–Variance Tradeoff

- **Monte Carlo:** Updates toward the full realized episodic return $G_t$:
  $$V(s_t) \leftarrow V(s_t) + \alpha\big(G_t - V(s_t)\big)$$
  Because $G_t$ is a true sample of $\mathbb{E}[G_t \mid s_t]$, MC targets are **unbiased**, yet suffer **high variance** (summing noise over long horizons) and require episodes to terminate.
- **TD(0):** Replaces $G_t$ with a 1-step bootstrapped estimate $r_{t+1} + \gamma V(s_{t+1})$:
  $$V(s_t) \leftarrow V(s_t) + \alpha \underbrace{\big[r_{t+1} + \gamma V(s_{t+1}) - V(s_t)\big]}_{\text{TD error } \delta_t}$$
  TD(0) has **low variance** (only one transition of randomness) and works online step-by-step, at the cost of **bootstrapping bias** while $V(s_{t+1})$ is inaccurate. **$n$-step returns** and **TD($\lambda$)** interpolate smoothly between TD(0) ($\lambda=0$) and MC ($\lambda=1$).

### SARSA (On-Policy) vs. Q-Learning (Off-Policy)

Extending TD(0) to state-action values $Q(s, a)$ splits into two fundamental algorithms depending on how the next action value is chosen:

- **SARSA (On-Policy):** Uses the action $a_{t+1}$ *actually sampled* by the current behavior policy (e.g., $\varepsilon$-greedy):
  $$Q(s_t, a_t) \leftarrow Q(s_t, a_t) + \alpha\big[r_{t+1} + \gamma Q(s_{t+1}, a_{t+1}) - Q(s_t, a_t)\big]$$
  Because SARSA's target prices in future exploratory mistakes, on a cliff-walking grid it learns a **safe path away from the cliff edge**.
- **Q-Learning (Off-Policy):** Targets the greedy optimal policy regardless of which exploratory action was taken:
  $$Q(s_t, a_t) \leftarrow Q(s_t, a_t) + \alpha\big[r_{t+1} + \gamma \max_{a'} Q(s_{t+1}, a') - Q(s_t, a_t)\big]$$
  Q-learning converges directly to $Q^*$ (the shortest path right along the cliff edge) and—critically—can learn from **off-policy replay buffers** collected by older policies.

### Max-Bias Overestimation & Double Q-Learning

Q-learning's $\max_{a'} Q(s', a')$ introduces a systematic **positive overestimation bias**. By Jensen's inequality, for noisy estimates $\hat{Q}(s', a) = Q^*(s', a) + \epsilon_a$ with zero-mean noise $\mathbb{E}[\epsilon_a] = 0$:

$$\mathbb{E}\!\left[\max_{a'} \hat{Q}(s', a')\right] \ge \max_{a'} \mathbb{E}\!\left[\hat{Q}(s', a')\right] = \max_{a'} Q^*(s', a')$$

Whichever action happens to draw the largest positive noise $\epsilon_a$ wins the $\arg\max$, pushing the target upward—and bootstrapping feeds that inflated target into upstream states repeatedly. **Double DQN** breaks this correlation by decoupling action **selection** (using online weights $\theta$) from action **evaluation** (using target weights $\theta^-$):

$$y_t^{\text{DDQN}} = r_{t+1} + \gamma (1 - \text{done})\; Q_{\theta^-}\!\left(s_{t+1},\; \arg\max_{a'} Q_\theta(s_{t+1}, a')\right)$$

### The Deadly Triad & DQN Stabilization

Replacing tabular $Q$ with a deep neural network $Q_\theta(s, a)$ hits Sutton & Barto's **Deadly Triad**: whenever **Function Approximation** + **Bootstrapping** + **Off-Policy Learning** coexist, updates to $(s, a)$ generalize across shared weights to $s'$, pushing the bootstrap target in the same direction as the update—creating positive feedback divergence where Q-values explode to $\infty$.

**DQN** stabilizes (though does not provably eliminate) the triad with three mechanisms:
1. **Experience Replay Buffer:** Stores transitions `(s, a, r, s', done)` and samples random minibatches, breaking temporal correlation between sequential frames and reusing each transition across multiple updates. **Prioritized Experience Replay (PER)** weights sampling by $|\delta_t|^\alpha$ with importance-sampling weights to focus compute on surprising transitions.
2. **Target Network ($\theta^-$):** Freezes the bootstrap target $y_t$ via periodic hard copies (every $C$ steps) or smooth **Polyak averaging** ($\theta^- \leftarrow \tau \theta + (1 - \tau)\theta^-$, $\tau \approx 0.005$), turning each update window into stationary supervised regression.
3. **Huber Loss & Reward Clipping:** Replaces MSE with Huber (`smooth_l1_loss`) so huge outlier TD errors produce linear rather than quadratic gradients.

**Dueling DQN** further improves sample efficiency by splitting the network head into a state-value stream $V_\theta(s)$ and advantage stream $A_\theta(s, a)$, centered for identifiability:

$$Q_\theta(s, a) = V_\theta(s) + \left(A_\theta(s, a) - \frac{1}{|\mathcal{A}|}\sum_{a'} A_\theta(s, a')\right)$$

That lets the network learn $V(s)$ from *every* action update in states where individual action choices barely matter.

| Method | Policy Type | Bootstrap Target | Key Fix / Strength |
| :--- | :--- | :--- | :--- |
| **Monte Carlo** | Either | Realized return $G_t$ | Unbiased; high variance, episodic only |
| **SARSA** | On-policy | $r + \gamma Q(s', a')$ | Safer online learning under $\varepsilon$-greedy exploration |
| **DQN** | Off-policy | $r + \gamma \max_{a'} Q_{\theta^-}(s', a')$ | Replay + Target Net tame deep Q-learning |
| **Double DQN** | Off-policy | $r + \gamma Q_{\theta^-}(s', \arg\max_{a'} Q_\theta(s', a'))$ | Eliminates max-operator overestimation bias |
| **Dueling DQN** | Off-policy | Same as DQN/DDQN | Separates $V(s)$ from $A(s, a)$ for faster state-value learning |

---

## 3. Worked Numerical / Trace Example

### Part A — Geometric Convergence of Tabular Q-Learning

Let $\alpha = 0.5$, $\gamma = 0.9$, and initialize $Q(s_1, a_1) = 0$. Suppose we repeatedly observe transition $(s_1, a_1) \xrightarrow{r=5} s_2$ where $Q(s_2, \cdot) = [0.0,\; 3.0]$:
- Fixed target: $y = 5 + 0.9 \max(0.0, 3.0) = 5 + 2.7 = \mathbf{7.7}$.
- **Update 1:** $Q \leftarrow 0 + 0.5(7.7 - 0) = \mathbf{3.85}$
- **Update 2:** $Q \leftarrow 3.85 + 0.5(7.7 - 3.85) = 3.85 + 1.925 = \mathbf{5.775}$
- **Update 3:** $Q \leftarrow 5.775 + 0.5(7.7 - 5.775) = 5.775 + 0.9625 = \mathbf{6.7375}$

Because $\alpha = 0.5$, each update halves the gap toward $7.7$. Notice why a target network is essential in deep RL: if $Q(s_2, \cdot)$ shifts upward at the same step due to shared weights, the target $7.7$ runs away as fast as $Q(s_1, a_1)$ chases it.

### Part B — Max-Bias Overestimation vs. Double Q-Learning

Suppose in state $s_2$ there are $4$ actions whose *true* optimal value is identical: $Q^*(s_2, a) = 0.0$ for all $a \in \{1, 2, 3, 4\}$ (so true $\max_a Q^*(s_2, a) = \mathbf{0.0}$).
- **Standard Q-learning:** Independent estimation noise corrupts the 4 actions to $\hat{Q}(s_2, \cdot) = [-0.8,\; -0.2,\; +0.3,\; +1.1]$ (sample mean $= +0.10$). Taking the max selects $a_4$ and bootstraps $\max_{a'} \hat{Q}(s_2, a') = \mathbf{+1.10}$—an upward overestimation error of **$+1.10$**!
- **Double Q-learning / Double DQN:** Online network $\theta$ estimates $Q_\theta(s_2, \cdot) = [-0.8,\; -0.2,\; +0.3,\; +1.1]$ and selects $a^* = \arg\max = a_4$. Meanwhile, the independent target network $\theta^-$ estimates $Q_{\theta^-}(s_2, \cdot) = [+0.5,\; +0.1,\; -0.4,\; -0.3]$. Evaluating $a_4$ on $\theta^-$ gives $Q_{\theta^-}(s_2, a_4) = \mathbf{-0.30}$—whose expected noise conditioned on selection is **zero**, eliminating systematic upward bias.

---

## 4. Minimal Production / Reference Pattern

```python
from __future__ import annotations

import torch
import torch.nn as nn
import torch.nn.functional as F


class DuelingQNetwork(nn.Module):
    """Dueling architecture separating state value V(s) and mean-centered advantages A(s, a)."""

    def __init__(self, obs_dim: int, n_actions: int, hidden_dim: int = 64) -> None:
        super().__init__()
        self.trunk = nn.Sequential(nn.Linear(obs_dim, hidden_dim), nn.ReLU())
        self.val_head = nn.Sequential(nn.Linear(hidden_dim, hidden_dim), nn.ReLU(), nn.Linear(hidden_dim, 1))
        self.adv_head = nn.Sequential(nn.Linear(hidden_dim, hidden_dim), nn.ReLU(), nn.Linear(hidden_dim, n_actions))

    def forward(self, obs: torch.Tensor) -> torch.Tensor:
        feat = self.trunk(obs)
        v = self.val_head(feat)
        a = self.adv_head(feat)
        return v + (a - a.mean(dim=-1, keepdim=True))


def double_dqn_loss(
    online_net: nn.Module,
    target_net: nn.Module,
    states: torch.Tensor,
    actions: torch.Tensor,
    rewards: torch.Tensor,
    next_states: torch.Tensor,
    dones: torch.Tensor,
    gamma: float = 0.99,
) -> torch.Tensor:
    """Compute Double DQN Huber loss without gradient flow through the target."""
    q_pred = online_net(states).gather(1, actions.unsqueeze(1)).squeeze(1)
    with torch.no_grad():
        best_next_actions = online_net(next_states).argmax(dim=1, keepdim=True)
        q_next = target_net(next_states).gather(1, best_next_actions).squeeze(1)
        targets = rewards + gamma * q_next * (1.0 - dones)
    return F.smooth_l1_loss(q_pred, targets)


@torch.no_grad()
def polyak_update(online_net: nn.Module, target_net: nn.Module, tau: float = 0.005) -> None:
    """Smooth exponential moving average update for target network weights."""
    for p, p_targ in zip(online_net.parameters(), target_net.parameters()):
        p_targ.data.mul_(1.0 - tau).add_(tau * p.data)


if __name__ == "__main__":
    online = DuelingQNetwork(obs_dim=8, n_actions=4)
    target = DuelingQNetwork(obs_dim=8, n_actions=4)
    target.load_state_dict(online.state_dict())
    s = torch.randn(16, 8)
    ns = torch.randn(16, 8)
    a = torch.randint(0, 4, (16,))
    r = torch.randn(16)
    done = torch.zeros(16)
    loss = double_dqn_loss(online, target, s, a, r, ns, done)
    loss.backward()
    polyak_update(online, target, tau=0.005)
    assert loss.item() >= 0.0
```

---

## 5. Failure Modes, Tradeoffs & Reality

| Failure Mode | Symptom | Root Cause | Fix |
| :--- | :--- | :--- | :--- |
| **Deadly Triad Divergence** | Predicted $Q$-values explode to $10^6$ while true return stagnates | Positive feedback loop across shared features, bootstrapping, & off-policy data | Double DQN + slower Polyak target ($\tau \le 0.005$) + Huber loss + lower LR |
| **Max-Bias Overestimation** | Evaluation return collapses once agent picks inflated bogus actions | $\mathbb{E}[\max \hat{Q}] \ge \max \mathbb{E}[\hat{Q}]$ compounds across bootstraps | Double DQN (or twin clipped Q-networks as in TD3/SAC) |
| **Replay Buffer RAM OOM** | Training crashes on image observations | Storing `float32` tensors for $10^6$ frames (~30+ GB) | Store `uint8` frames in circular buffer; cast `/ 255.0` on minibatch sample |
| **Stale Off-Policy Distribution** | Agent learns early then collapses midway through training | Huge replay buffer keeps ancient transitions contradicting current states | Tune buffer capacity, or use Prioritized Replay + higher replay ratio control |
| **Continuous Action Wall** | $\arg\max_a Q(s, a)$ intractable in robotics/pricing | Enumerating actions only works for small discrete sets | Switch to Policy Gradients / Actor-Critic (PPO or SAC) |

**What breaks first in practice:** Two traps hit almost every first DQN deployment: (1) forgetting to multiply the bootstrap term by `(1 - done)` on terminal transitions (causing Q-values at terminal states to bootstrap phantom future rewards and diverge), and (2) measuring training return rather than greedy evaluation return (training logs stay depressed by $\varepsilon$-greedy exploration noise). Moreover, remember DQN's sample budget: classic Atari DQN required ~200M frames; when environment steps cost real money or robot hardware wear, model-based or offline methods beat vanilla DQN dramatically.

---

## 6. Interview Angles

### Q1 [Easy]: Contrast Q-learning and SARSA. When is SARSA actually preferable in deployment?
Q-learning is **off-policy**: its TD target $r + \gamma \max_{a'} Q(s', a')$ evaluates the greedy optimal action regardless of the behavior policy, learning $Q^*$. SARSA is **on-policy**: its target $r + \gamma Q(s', a')$ uses the action $a'$ actually executed by the current exploratory policy.

On the classic cliff-walking grid, Q-learning walks right along the cliff edge (optimal if exploration is turned off), whereas SARSA learns a safer inland path because it accounts for the $\varepsilon$-greedy risk of accidentally stepping off the cliff during training. Whenever exploration happens live on physical hardware, financial accounts, or real users where exploratory mistakes carry real cost, SARSA's conservatism protects online performance.

**Cross-questions to expect:**
- *"Why can't SARSA cleanly use a huge multi-million-step replay buffer like DQN?"* — Because old transitions came from stale behavior policies; SARSA's on-policy target becomes invalid once $\pi$ changes unless corrected via importance sampling.
- *"What happens to SARSA if you decay $\varepsilon \to 0$ cleanly over time (GLIE)?"* — As $\varepsilon \to 0$, SARSA converges to the exact same $Q^*$ as Q-learning.

**Trap:** Claiming Q-learning is strictly better than SARSA. Q-learning optimizes *asymptotic* greedy return; SARSA optimizes *actual* return accumulated while learning.

### Q2 [Medium]: Explain the distinct roles of DQN's Experience Replay Buffer and Target Network. Would removing just one break training?
Yes—they solve **two completely separate pathologies**:
1. **Experience Replay Buffer** fixes **temporal correlation and sample inefficiency**: consecutive transitions $(s_t, a_t, s_{t+1})$ are strongly correlated, violating SGD's i.i.d. assumption and causing the network to overfit the current room/level while forgetting earlier ones. Random minibatches decorrelate updates.
2. **Target Network** fixes **moving-target non-stationarity**: without $\theta^-$, $y_t = r + \gamma \max_{a'} Q_\theta(s', a')$ shifts every single gradient step as $\theta$ moves, causing runaway oscillations. Freezing $\theta^-$ (or Polyak averaging) holds the target steady over a window so optimization resembles stable regression.

**Cross-questions to expect:**
- *"Does the target network prevent overfitting?"* — No. It stabilizes bootstrapping by decoupling target estimation from parameter updates.
- *"What's the trade-off in choosing target update cadence $C$ (or Polyak $\tau$)?"* — Too frequent ($\tau \to 1$) brings back moving-target instability; too slow ($\tau \to 0$) forces the network to regress toward stale outdated values, slowing convergence.

**Trap:** Conflating the two mechanisms (saying replay fixes moving targets or target nets fix correlated samples).

### Q3 [Hard]: Your DQN agent's predicted Q-values explode to $10^5$ while episode return stays flat near random. Walk through the root cause (Deadly Triad) and how you fix it systematically.
Exploding Q-values paired with flat return is the textbook signature of **Deadly Triad divergence** amplified by **max-operator overestimation bias**. The Deadly Triad occurs whenever **(1) Function Approximation**, **(2) Bootstrapping**, and **(3) Off-Policy Learning** operate together: updating $Q_\theta(s, a)$ shifts shared hidden features at $s'$, pushing $\max_{a'} Q(s', a')$ upward in a self-reinforcing positive feedback loop, while off-policy sampling fails to visit those inflated $(s', a')$ pairs often enough to pull them back down.

**Diagnostic & remediation order:**
1. **Log TD error distribution & compare predicted $Q$ vs. actual discounted Monte Carlo return** on evaluation episodes to confirm overestimation vs. dead exploration.
2. **Enable Double DQN** (decouples $\arg\max$ selection from evaluation) — almost zero compute cost, cuts max-bias dramatically.
3. **Slow target updates & use Huber loss:** Switch to Polyak $\tau = 0.001\text{–}0.005$ (or increase $C$), replace MSE with `smooth_l1_loss`, and verify `(1 - done)` terminal masking and reward scaling/clipping.
4. **If divergence persists:** Lower learning rate, check gradient norms, or switch to an **on-policy algorithm (PPO)** which drops the off-policy leg of the Deadly Triad altogether.

**Cross-questions to expect:**
- *"Why does dropping any single leg of the Deadly Triad restore stability?"* — Dropping function approximation (tabular Q) isolates every state update; dropping bootstrapping (Monte Carlo) fixes non-moving ground-truth targets; dropping off-policy (SARSA/PPO) keeps data aligned with the value updates, giving provable semi-gradient convergence guarantees under linear approximation.
- *"Why is flat return sometimes unrelated to the exploding Q-values?"* — If $\varepsilon$ decayed too fast on a sparse-reward task, the agent never found positive reward, leaving exploration broken independently.

**Trap:** Trying to "fix" Deadly Triad divergence by shrinking the replay buffer alone or adding dropout—neither stops positive bootstrap feedback unless you curb overestimation and target coupling.

---

## 7. Takeaways & Connections

- **TD(0)** trades small bootstrapping bias for drastically lower variance than Monte Carlo, enabling online step-by-step learning.
- **Q-learning** is off-policy ($\max_{a'} Q$) while **SARSA** is on-policy ($Q(s', a')$); off-policy replay unlocks sample reuse at the cost of triggering the **Deadly Triad**.
- **DQN** stabilizes deep Q-learning via **Experience Replay**, **Target Networks**, **Huber loss**, **Double DQN** (fixing max-bias overestimation), and **Dueling heads** ($V + A$).
- **Next:** [04 — Policy Gradient Methods](04-policy-gradient-methods.md) (dropping the discrete $\arg\max$ bottleneck for continuous actions, stochastic policies, PPO, and RLHF).
- **Adjacent Modules:** [01 — RL Foundations](01-rl-foundations.md) · [02 — Bandits & Exploration](02-bandits-and-exploration.md) · [Loss Functions](../05-deep-learning-core/05-loss-functions.md).
