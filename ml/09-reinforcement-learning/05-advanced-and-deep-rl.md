---
module: "09 — Reinforcement Learning"
topic: "Advanced & Deep RL"
subtopic: "Offline RL (CQL & IQL), Model-Based RL (Dyna & MuZero), Imitation Learning (BC, DAgger & IRL) & Multi-Agent Credit Assignment"
prerequisites: ["01-rl-foundations.md", "03-value-based-methods.md", "04-policy-gradient-methods.md"]
difficulty: "advanced"
tags: ["rl", "offline-rl", "cql", "iql", "model-based", "muzero", "mcts", "dagger", "inverse-rl", "marl"]
status: "unread"
---

# Advanced & Deep RL — Offline, Model-Based, Imitation & Multi-Agent RL

```mermaid
flowchart TD
    REQ["Beyond Online Model-Free RL"] --> Q1{"Can Agent Explore Live?"}
    Q1 -->|"No (Fixed Logs Only)"| OFF["Offline RL: CQL / IQL (Penalize OOD Actions)"]
    Q1 -->|"Yes, But Steps Expensive"| MB["Model-Based RL: Dyna / Dreamer / MuZero"]
    Q1 -->|"No Reward Function"| IMIT["Imitation: BC -> DAgger / Inverse RL (GAIL)"]
    REQ -->|"Multiple Adapting Agents"| MARL["Multi-Agent RL: CTDE + VDN / QMIX / COMA"]
```

## 1. The Problem & Intuition

Online model-free algorithms (DQN, PPO, SAC) rely on four convenient assumptions: you can freely probe the live environment, environment steps are cheap, a scalar reward function is easy to write, and you are the only learning agent in the world. Real engineering domains—clinical dosing, autonomous driving, industrial control, multi-agent bidding, and robotics—violate at least one of those assumptions:

1. **You cannot explore online:** Letting a random policy experiment on patients or live trading capital is forbidden; you only have static logs from a legacy system (**Offline RL**).
2. **Interaction is prohibitively expensive:** Real robot wear or slow physics sims cap rollouts; you must learn a mental simulator to rehearse transitions cheaply (**Model-Based RL** & **MCTS Planning**).
3. **No hand-written reward exists:** Writing a reward for natural human driving fails edge cases, yet you have expert human demonstrations (**Imitation Learning** & **Inverse RL**).
4. **Other agents adapt simultaneously:** Traffic routing, auctions, and team games render individual transitions non-stationary and obscure who earned a shared win (**Multi-Agent RL**).

Each family modifies the standard RL loop specifically to break one of those four bottlenecks—and introduces its own characteristic failure mode in return.

---

## 2. First-Principles Mechanics

### Offline RL: Distributional Shift, CQL & IQL

Given a fixed dataset $\mathcal{D} = \{(s, a, r, s')\}$ collected by behavior policy $\pi_\beta$, running standard Q-learning or SAC fails catastrophically via **out-of-distribution (OOD) extrapolation error**. Because $\max_{a'} Q_\theta(s', a')$ queries actions $a' \notin \mathcal{D}$ where $Q_\theta$ receives zero training supervision, random positive function-approximation errors win the $\max$, inflating targets via bootstrapping with no environment interaction to refute the delusion.

Every practical offline RL algorithm enforces pessimism or stays strictly inside the logged action support:
- **CQL (Conservative Q-Learning):** Adds a regularizer to the Bellman loss that pushes *down* expected $Q$-values across all actions (via log-sum-exp) while pushing *up* $Q$-values strictly on actions observed in $\mathcal{D}$:
  $$\mathcal{L}_{\text{CQL}}(\theta) = \alpha\, \mathbb{E}_{s \sim \mathcal{D}}\!\left[\log \sum_a \exp Q_\theta(s, a) - \mathbb{E}_{a \sim \pi_\beta(\cdot \mid s)}\big[Q_\theta(s, a)\big]\right] + \frac{1}{2}\text{BellmanError}(\theta)$$
  This provably lower-bounds the true policy value on unseen actions so the greedy policy never chases phantom OOD spikes.
- **IQL (Implicit Q-Learning):** Avoids querying unseen OOD actions *altogether*. IQL fits $V_\psi(s)$ toward an upper **expectile** $\tau \in (0.5, 1)$ of $Q_\theta(s, a)$ evaluated *only* on logged $(s, a) \in \mathcal{D}$:
  $$\mathcal{L}_V(\psi) = \mathbb{E}_{(s, a) \sim \mathcal{D}}\!\left[L_2^\tau\big(Q_{\theta^-}(s, a) - V_\psi(s)\big)\right], \qquad L_2^\tau(u) = |\tau - \mathbb{1}(u < 0)|\, u^2$$
  When $\tau \to 1$, expectile regression smoothly estimates the maximum *over in-support actions* without ever evaluating $Q(s', a'_{\text{OOD}})$, then extracts $\pi_\phi$ via Advantage-Weighted Regression ($\exp(\beta (Q - V))$).
- **Decision Transformer:** Reframes offline RL as return-conditioned sequence modeling `(R_t, s_t, a_t)` trained via cross-entropy/MSE, bypassing Bellman bootstrapping entirely (at the cost of weaker trajectory stitching).

### Model-Based RL & Planning (Dyna, MCTS & MuZero)

Model-based RL learns a dynamics model $\hat{P}(s' \mid s, a)$ and reward model $\hat{r}(s, a)$:
- **Dyna:** Interleaves real environment updates with $k$ short synthetic transitions sampled from the learned model, multiplying data efficiency from scarce real steps.
- **MCTS & AlphaZero:** Combines a policy prior $P(a \mid s)$ and value leaf critic $V(s)$ with Monte Carlo Tree Search over four phases (**Selection** via PUCT, **Expansion**, **Evaluation**, **Backup**):
  $$\text{PUCT}(s, a) = Q(s, a) + c_{\text{puct}}\, P(a \mid s) \frac{\sqrt{\sum_b N(s, b)}}{1 + N(s, a)}$$
  Search acts as a policy-improvement operator producing stronger visit-count targets $\pi_{\text{MCTS}}(a \mid s) \propto N(s, a)^{1/\tau}$ for the network to imitate.
- **MuZero:** Drops the requirement of knowing simulator rules. Rather than reconstructing high-dimensional pixels (which wastes capacity on irrelevant backgrounds), MuZero learns a **value-equivalent latent dynamics model** $s_{k+1}, r_k = g_\theta(s_k, a_k)$ trained purely to match future rewards, values, and MCTS policies—achieving AlphaZero-grade planning in unknown environments.

### Imitation Learning & Inverse RL (BC, DAgger & GAIL)

- **Behavioral Cloning (BC):** Supervised learning $\max_\theta \mathbb{E}_{(s, a) \sim \mathcal{D}_{\text{expert}}}[\log \pi_\theta(a \mid s)]$. Simple, yet suffers **covariate shift**: a tiny per-step error $\epsilon$ knocks the agent into unvisited off-trajectory states where errors compound, yielding **$O(\epsilon T^2)$** regret over horizon $T$.
- **DAgger (Dataset Aggregation):** Fixes BC by running the learned policy $\pi_i$, querying the expert to label the *agent's own visited states*, aggregating into $\mathcal{D}$, and retraining—cutting compounding regret from $O(\epsilon T^2)$ to linear **$O(\epsilon T)$**.
- **Inverse RL (IRL) & GAIL:** Infers the underlying reward function $R^*$ making expert trajectories optimal (which transfers across changed dynamics better than cloned actions). **GAIL** bypasses explicit reward recovery by training a discriminator to distinguish agent vs. expert `(s, a)` occupancy and rewarding the policy (via PPO) for matching the expert's state-action distribution.

### Multi-Agent RL (MARL) & Credit Assignment

When $N$ agents act simultaneously, each agent sees a **non-stationary environment** because teammates and opponents update concurrently. Two mechanisms anchor cooperative MARL:
- **CTDE (Centralized Training with Decentralized Execution):** During training, critics observe the global state $s_{\text{global}}$ and all joint actions $\mathbf{a} = (a^1, \dots, a^N)$; at deployment, each agent acts solely on local observation $o^i$.
- **Multi-Agent Credit Assignment:** When a team receives one shared reward $r_{\text{team}}$, how does agent $i$ know whether it helped or coasted ("lazy agent" problem)? **VDN** ($Q_{\text{tot}} = \sum_i Q_i$) and **QMIX** ($Q_{\text{tot}} = f_{\text{mono}}(Q_1, \dots, Q_N; s)$ with non-negative mixing weights enforcing Individual-Global-Max consistency) decompose joint value cleanly, while **COMA** computes a counterfactual advantage subtracting agent $i$'s marginalized expectation $A^i(s, \mathbf{a}) = Q(s, \mathbf{a}) - \sum_{a'^i} \pi^i(a'^i \mid o^i) Q(s, (\mathbf{a}^{-i}, a'^i))$.

| Paradigm | Core Bottleneck Solved | Primary Mathematical Mechanism | Dominant Failure Mode |
| :--- | :--- | :--- | :--- |
| **Offline RL (CQL / IQL)** | Live exploration unsafe/forbidden | OOD value penalty or in-support expectiles | Extrapolation fantasy beyond logged support |
| **Model-Based / MuZero** | Real environment steps costly | Latent value-equivalent dynamics + PUCT search | Compounding rollout error / model exploitation |
| **Imitation (BC / DAgger)** | Reward impossible to specify | Expert state aggregation (DAgger) or IRL/GAIL | $O(\epsilon T^2)$ covariate shift on off-expert states |
| **MARL (QMIX / COMA)** | Shared team reward & non-stationarity | CTDE + monotonic mixing / counterfactual baseline | Lazy agent credit collapse & joint-action blowup |

---

## 3. Worked Numerical / Trace Example

### Part A — Offline RL OOD Extrapolation vs. CQL Penalty

Suppose at clinical state $s$, logged treatment $a_{\text{in}}$ appeared $500$ times with $Q(s, a_{\text{in}}) = 3.0$, while untested experimental drug $a_{\text{ood}}$ never appeared in $\mathcal{D}$ and randomly initialized to $Q(s, a_{\text{ood}}) = 4.5$:
- **Naive Q-learning:** $\arg\max_a Q(s, a)$ picks $a_{\text{ood}}$ ($4.5 > 3.0$) and propagates $4.5$ into upstream Bellman targets with zero data evidence!
- **CQL ($\alpha = 1.0$):** Computes $\log(e^{3.0} + e^{4.5}) - 3.0 = \log(20.09 + 90.02) - 3.0 = 4.70 - 3.0 = +1.70$, whose gradient pushes $Q(s, a_{\text{ood}})$ *down* proportional to its softmax weight $\frac{90.02}{110.11} = \mathbf{0.818}$ while pulling $Q(s, a_{\text{in}})$ *up*—forcing $Q(s, a_{\text{ood}}) < Q(s, a_{\text{in}})$ unless data supports it.

### Part B — MCTS PUCT Selection Trace

At a search node with parent visit count $\sum_b N(s, b) = 100$ and exploration constant $c_{\text{puct}} = 1.5$:
- **Move A** (well-explored): $Q = 0.55$, prior $P = 0.40$, visits $N = 30$:
  $$\text{PUCT}_A = 0.55 + 1.5(0.40)\frac{\sqrt{100}}{1 + 30} = 0.55 + \frac{6.0}{31} = 0.55 + 0.1935 = \mathbf{0.7435}$$
- **Move B** (lightly explored): $Q = 0.45$, prior $P = 0.35$, visits $N = 5$:
  $$\text{PUCT}_B = 0.45 + 1.5(0.35)\frac{\sqrt{100}}{1 + 5} = 0.45 + \frac{5.25}{6} = 0.45 + 0.875 = \mathbf{1.3250}$$

PUCT selects **Move B** despite its lower $Q$, because high policy prior $P=0.35$ coupled with low visits $N=5$ yields a dominant exploration bonus ($0.875$).

### Part C — Behavioral Cloning Compounding Error

Suppose a BC self-driving policy achieves **95% single-step accuracy** ($\epsilon = 0.05$ mistake probability per decision) over a short $T = 20$-step lane maneuver:
- Probability of zero mistakes across all 20 steps: $(1 - 0.05)^{20} = 0.95^{20} \approx 0.3585$.
- Probability of drifting off the expert manifold at least once: $1 - 0.3585 = \mathbf{64.15\%}$! Once off-distribution, error rate spikes well above $5\%$, producing $O(\epsilon T^2)$ trajectory failure unless **DAgger** adds recovery labels.

---

## 4. Minimal Production / Reference Pattern

```python
from __future__ import annotations

import math
import torch
import torch.nn as nn
import torch.nn.functional as F


def cql_loss(
    q_net: nn.Module,
    target_q_net: nn.Module,
    states: torch.Tensor,
    actions: torch.Tensor,
    rewards: torch.Tensor,
    next_states: torch.Tensor,
    dones: torch.Tensor,
    gamma: float = 0.99,
    cql_alpha: float = 1.0,
) -> torch.Tensor:
    """Discrete Conservative Q-Learning (CQL) loss penalizing OOD action values."""
    all_q = q_net(states)  # [B, A]
    q_in_data = all_q.gather(1, actions.unsqueeze(1)).squeeze(1)

    with torch.no_grad():
        q_next_max = target_q_net(next_states).max(dim=1).values
        td_target = rewards + gamma * q_next_max * (1.0 - dones)

    bellman_loss = 0.5 * F.mse_loss(q_in_data, td_target)
    # Push down log-sum-exp across all actions; push up logged actions
    cql_penalty = (torch.logsumexp(all_q, dim=1) - q_in_data).mean()
    return bellman_loss + cql_alpha * cql_penalty


def iql_expectile_value_loss(q_vals: torch.Tensor, v_pred: torch.Tensor, tau: float = 0.7) -> torch.Tensor:
    """Implicit Q-Learning asymmetric L2 loss avoiding any OOD action query."""
    diff = q_vals.detach() - v_pred
    weight = torch.where(diff < 0, 1.0 - tau, tau)
    return (weight * diff.pow(2)).mean()


def mcts_puct_select(
    q_values: list[float],
    priors: list[float],
    visits: list[int],
    c_puct: float = 1.5,
) -> int:
    """Select child action maximizing AlphaZero/MuZero PUCT score."""
    total_visits = max(1, sum(visits))
    sqrt_n = math.sqrt(total_visits)
    scores = [
        q_values[i] + c_puct * priors[i] * sqrt_n / (1 + visits[i])
        for i in range(len(q_values))
    ]
    return max(range(len(scores)), key=lambda i: scores[i])


if __name__ == "__main__":
    q = nn.Linear(6, 4)
    qt = nn.Linear(6, 4)
    loss = cql_loss(q, qt, torch.randn(8, 6), torch.randint(0, 4, (8,)), torch.ones(8), torch.randn(8, 6), torch.zeros(8))
    loss.backward()
    v_loss = iql_expectile_value_loss(torch.tensor([1.0, 3.0]), torch.tensor([2.0, 2.0]), tau=0.7)
    assert loss.item() >= 0.0 and v_loss.item() >= 0.0
    assert mcts_puct_select([0.55, 0.45], [0.40, 0.35], [30, 5], c_puct=1.5) == 1
```

---

## 5. Failure Modes, Tradeoffs & Reality

| Failure Mode | Symptom | Root Cause | Fix |
| :--- | :--- | :--- | :--- |
| **Offline OOD Delusion** | Learned policy picks rare/never-seen actions in eval | Naive $\max_{a'} Q$ exploits unconstrained OOD estimates | Use **IQL** or **CQL**, plus Weighted/Doubly-Robust OPE before deploy |
| **Narrow Behavior Dataset** | Offline RL barely improves over legacy heuristic | Logged $\pi_\beta$ was deterministic; zero counterfactual diversity | Cannot invent missing support; collect small exploratory slice first |
| **World-Model Exploitation** | Policy earns massive imaginary reward yet fails in real env | Agent finds physics bugs inside learned $\hat{P}(s' \mid s, a)$ | Short $H=1\text{–}5$ Dyna rollouts + ensemble disagreement penalty |
| **BC Covariate Shift** | 99% offline action accuracy crashes within seconds live | Errors push agent off expert manifold where no recovery labels exist | **DAgger** interactive labeling, or off-center synthetic augmentation |
| **MARL Lazy Agent Collapse** | One agent learns while teammates output junk under shared reward | Shared team reward fails per-agent credit assignment | **QMIX** monotonic mixing or **COMA** counterfactual baseline |

**What breaks first in practice:** In offline RL, teams invest 95% of their effort tuning CQL/IQL losses and 5% on **Off-Policy Evaluation (OPE)**—and then cannot safely prove to stakeholders that the learned policy beats production before shipping! Always budget serious engineering rigor for Doubly-Robust / Importance-Weighted OPE *with confidence intervals* (and reject policies whose effective sample size collapses due to extreme $\pi_{\text{new}} / \pi_\beta$ ratios). Meanwhile, in imitation learning, remember that LLM **Supervised Fine-Tuning (SFT)** is literally Behavioral Cloning on human/teacher demonstrations—which is why SFT hits a ceiling and requires on-policy RL (PPO/GRPO) afterward to learn recovery and exceed demonstrations.

---

## 6. Interview Angles

### Q1 [Easy]: When would you choose Model-Based RL over Model-Free RL, and what is its main failure mode?
Choose **Model-Based RL** (e.g., Dyna, Dreamer, MuZero) whenever real environment interactions are expensive, slow, or risky (real robotics, manufacturing control, paid simulators), because learning $\hat{P}(s' \mid s, a)$ and $\hat{r}(s, a)$ lets the agent generate synthetic rollouts cheaply and achieve $10\text{–}100\times$ higher sample efficiency. Its main failure mode is **model exploitation / compounding rollout error**: one-step prediction errors accumulate exponentially over long rollouts, and the policy actively exploits inaccuracies in $\hat{P}$ to collect phantom imaginary reward that fails in reality.

**Cross-questions to expect:**
- *"How does Dyna combine model-free and model-based updates cleanly?"* — Dyna executes real transitions to update both the $Q$-function and the learned world model, then runs $k$ short simulated planning steps from previously visited states to accelerate value propagation.
- *"How do you mitigate model exploitation over long horizons?"* — Keep synthetic rollouts short ($1\text{–}5$ steps from real buffer states), train an ensemble of dynamics models, and penalize rewards when ensemble predictions disagree.

**Trap:** Assuming Model-Based RL is always better because it uses fewer samples. When simulation is cheap (Atari, video games, RLHF verifiers), model-free PPO/DQN often achieves higher asymptotic return because it avoids world-model approximation bias.

### Q2 [Medium]: Why does standard DQN or SAC fail on a static offline dataset, and how do CQL and IQL fix it differently?
Because the Bellman target $\max_{a'} Q(s', a')$ evaluates candidate actions absent from the static dataset $\mathcal{D}$. With no live environment to visit those OOD actions and correct wrong predictions, positive estimation errors get selected by $\max$ and compound through bootstrapping.

- **CQL** keeps the $\max$ / actor target yet adds an explicit conservative regularizer pushing *down* $Q$-values across unseen actions and pushing *up* logged actions, creating a pessimistic lower bound.
- **IQL** eliminates OOD queries structurally: it uses asymmetric expectile regression ($\tau > 0.5$) between $V(s)$ and $Q(s, a)$ strictly on logged $(s, a) \in \mathcal{D}$ to approximate the in-support maximum, never passing an unseen action into $Q$ during Bellman backups.

**Cross-questions to expect:**
- *"Can offline RL outperform the behavior policy that generated $\mathcal{D}$?"* — Yes, via **trajectory stitching**: combining good segments from suboptimal trajectories (e.g., $\pi_\beta$ took good steps in region A on Monday and region B on Tuesday), *provided* those actions lie inside $\mathcal{D}$'s support.
- *"How do you evaluate an offline policy safely before production?"* — Weighted Importance Sampling or Doubly-Robust Off-Policy Evaluation using logged propensities $\pi_\beta(a \mid s)$ alongside confidence intervals.

**Trap:** Claiming CQL/IQL can discover optimal actions completely absent from the dataset. No offline algorithm can verify actions with zero support safely.

### Q3 [Medium]: Compare AlphaZero and MuZero. Why does MCTS choose the most-visited child rather than the child with the highest leaf $Q$-value?
**AlphaZero** requires the exact game simulator/rules to step forward inside MCTS; **MuZero** learns a **value-equivalent latent dynamics model** predicting future rewards, values, and policies directly in latent space without reconstructing observations or knowing environment rules—enabling search-based planning in unknown MDPs (like Atari or real-world scheduling).

MCTS acts using **most-visited child** $N(s, a)$ rather than highest raw $Q(s, a)$ because visit counts integrate uncertainty and robustness over the full search budget: PUCT concentrates visits only on moves that survive repeated adversarial counter-play, whereas a lightly visited branch can hold a noisy optimistic $Q$-estimate from a single lucky leaf evaluation.

**Cross-questions to expect:**
- *"Why does MuZero avoid reconstructing full pixels like Dreamer?"* — Reconstructing irrelevant visual textures (clouds, background grass) wastes model capacity; predicting strictly reward, value, and policy focuses representation exclusively on planning-relevant dynamics.
- *"When does MCTS break down?"* — Huge continuous action spaces (without progressive widening) or slow real-world simulators where thousands of rollouts per decision violate latency budgets.

**Trap:** Saying "MCTS just queries the policy network better." MCTS is a **policy-improvement operator** that discovers stronger actions through lookahead search, creating better training targets for the next generation of the network.

### Q4 [Hard]: Your Behavioral Cloning robotics policy hits 99% action accuracy on held-out expert demos, yet crashes repeatedly during real-time rollouts. Explain the math behind the failure and how you fix it—including how this connects to LLM post-training.
This is **covariate shift / compounding error** (Ross & Bagnell). BC trains under the expert's state visitation distribution $d^{\pi^*}(s)$, assuming i.i.d. errors. At test time, the policy induces its own state distribution $d^{\pi_\theta}(s)$: a single $1\%$ mistake nudges the robot slightly off-center into a state the expert never visited, where the policy has no training coverage and makes larger errors—producing **$O(\epsilon T^2)$ quadratic regret** over horizon $T$ instead of $O(\epsilon T)$.

**Fixes:**
1. **DAgger:** Run $\pi_\theta$ on-policy, ask the expert to label corrective actions on the states $\pi_\theta$ *actually reached*, aggregate, and retrain ($O(\epsilon T)$).
2. **Off-distribution data augmentation:** Perturb camera views/states synthetically with explicit corrective steering labels (the classic ALVINN / self-driving recipe).
3. **Inverse RL / GAIL:** Match the expert's multi-step trajectory occupancy distribution via an adversarial discriminator rather than pointwise action imitation.

**Connection to LLMs:** **SFT** is Behavioral Cloning over next-token demonstrations—exposure bias causes models to drift once they emit a slightly off-distribution token mid-reasoning. That is precisely why modern post-training layers **on-policy RL (PPO / GRPO)** on top of SFT so the model learns from its *own* generated rollouts and learns to self-correct.

**Cross-questions to expect:**
- *"Would collecting $10\times$ more i.i.d. expert demonstrations fix the crash?"* — Usually no: a flawless expert still never visits recovery states, leaving the off-distribution holes untouched.
- *"In Multi-Agent RL, how do you solve credit assignment when agents share a team win?"* — Use CTDE with monotonic value factorization (**QMIX**) or counterfactual advantage baselines (**COMA**) holding teammates' actions fixed.

**Trap:** Diagnosing 99% accuracy + live crash as "underfitting" or "overfitting." It is a distribution mismatch between expert states and agent-induced states.

---

## 7. Takeaways & Connections

- **Offline RL** (**CQL**, **IQL**) constrains value estimation to logged action support to prevent OOD Bellman overestimation—and pairs inseparably with Doubly-Robust Off-Policy Evaluation.
- **Model-Based RL** (**Dyna**, **Dreamer**, **MuZero**) trades real interaction steps for learned simulators and **MCTS PUCT** lookahead planning.
- **Imitation Learning** fights $O(\epsilon T^2)$ covariate shift via **DAgger** on-policy expert corrections and **GAIL/IRL**, while **MARL** resolves non-stationarity and team credit via **CTDE** (**QMIX**, **COMA**).
- **LLM SFT & Reasoning Bridge:** [SFT & Instruction Tuning](../../ai-engineering/10-pretraining-alignment-and-reasoning/03-sft-and-instruction-tuning.md) · [Reasoning Models & Test-Time Compute](../../ai-engineering/10-pretraining-alignment-and-reasoning/05-reasoning-models-and-test-time-compute.md).
- **Adjacent Modules:** [01 — RL Foundations](01-rl-foundations.md) · [03 — Value-Based Methods](03-value-based-methods.md) · [04 — Policy Gradient Methods](04-policy-gradient-methods.md) · [Causal Inference & OPE](../04-evaluation/07-causal-inference.md).
