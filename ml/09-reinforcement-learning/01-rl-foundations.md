---
module: "09 — Reinforcement Learning"
topic: "RL Foundations"
subtopic: "MDPs, Returns & Discounting, Bellman Expectation vs Optimality, Value/Policy Iteration & RL Taxonomy"
prerequisites: ["../01-math-foundations/02-probability-and-distributions.md", "../01-math-foundations/04-optimization-and-loss-landscapes.md"]
difficulty: "intermediate"
tags: ["rl", "mdp", "bellman", "value-iteration", "policy-iteration", "markov-property"]
status: "unread"
---

# RL Foundations — MDPs, Returns & the Bellman Equations

```mermaid
flowchart LR
    AGENT["Agent (Policy pi(a | s))"] -->|"Action a_t"| ENV["Environment P(s' | s, a)"]
    ENV -->|"Next State s_{t+1}"| AGENT
    ENV -->|"Scalar Reward r_{t+1}"| AGENT
```

## 1. The Problem & Intuition

Supervised learning assumes a fixed dataset of i.i.d. `(input, label)` pairs where an oracle tells you the right answer at every step. Sequential decision problems—playing chess, controlling a robot arm, pacing ad budgets across a day, or steering an LLM's multi-step reasoning chain—break both assumptions simultaneously:

1. **Delayed credit assignment:** A move on turn 14 may lose the game on turn 35. No immediate label says whether turn 14 was good or bad; you only receive sparse, delayed scalar **rewards** $r_t$ long after the causative decision.
2. **Policy-dependent, non-i.i.d. data:** In supervised learning your dataset sits still. In reinforcement learning (RL), the policy's actions determine which future states you visit and what data you observe next. A weak policy collects narrow, poor trajectories that reinforce weak behavior unless exploration intervenes.

Think of training an agent like navigating a city without a map using only arrival-time penalties: you can't ask an oracle for the optimal turn at every intersection, so you propagate future expected costs backward from destinations to earlier intersections. Every core RL algorithm—from tabular Value Iteration to PPO—rests on this recursive backward propagation formalized by Markov Decision Processes and the Bellman equations.

---

## 2. First-Principles Mechanics

### The Markov Decision Process (MDP) & State Representation

An MDP formalizes sequential decision making as a 5-tuple $(\mathcal{S}, \mathcal{A}, P, R, \gamma)$:

| Symbol | Name | Meaning |
| :--- | :--- | :--- |
| $\mathcal{S}$ | State space | Complete description of the agent's situation |
| $\mathcal{A}$ | Action space | Feasible decisions (discrete or continuous) |
| $P(s' \mid s, a)$ | Transition kernel | Probability of landing in $s'$ after taking $a$ in $s$ |
| $R(s, a)$ | Reward function | Expected scalar feedback after $(s, a)$ |
| $\gamma \in [0, 1]$ | Discount factor | Relative weight of future vs. immediate reward |

The **Markov property** requires the future to be conditionally independent of the past given the present state: $P(s_{t+1} \mid s_t, a_t) = P(s_{t+1} \mid s_1, a_1, \dots, s_t, a_t)$. Crucially, this is a constraint on your **state representation**, not an immutable law of the world. A single Atari frame omits ball velocity and violates Markovianity; stacking four consecutive frames restores velocity and makes the state Markovian. When observations omit hidden state (turning the environment into a **POMDP**), practitioners either stack history or use recurrent/transformer belief states.

### Returns, Discounting & Value Functions

The agent seeks a policy $\pi(a \mid s)$ maximizing expected discounted **return** $G_t$:

$$G_t = R_{t+1} + \gamma R_{t+2} + \gamma^2 R_{t+3} + \cdots = \sum_{k=0}^{\infty} \gamma^k R_{t+k+1}$$

The discount factor $\gamma$ performs three distinct jobs simultaneously:
1. **Convergence:** Guarantees $G_t \le \frac{R_{\max}}{1 - \gamma} < \infty$ in continuing (infinite-horizon) tasks when $\gamma < 1$.
2. **Time preference:** Encodes preference for sooner rewards over distant rewards.
3. **Effective horizon & variance:** Limits lookahead to roughly $\frac{1}{1-\gamma}$ steps ($\approx 100$ steps at $\gamma = 0.99$; $\approx 10$ at $\gamma = 0.9$), trading bias against return variance.

Two value functions evaluate a fixed policy $\pi$, and their difference defines **Advantage**:

$$V^\pi(s) = \mathbb{E}_\pi[G_t \mid s_t = s], \qquad Q^\pi(s, a) = \mathbb{E}_\pi[G_t \mid s_t = s, a_t = a], \qquad A^\pi(s, a) = Q^\pi(s, a) - V^\pi(s)$$

Notice why $Q$ and $V$ serve different masters: with $Q^*(s, a)$, you can select the optimal action greedily via $\arg\max_a Q^*(s, a)$ **without knowing** $P(s' \mid s, a)$ (model-free control). With only $V^*(s)$, choosing an action still requires simulating where each action leads via $P(s' \mid s, a)$. Meanwhile, $A^\pi(s, a)$ centers action quality around the state's baseline $V^\pi(s)$, slashing gradient variance in actor-critic algorithms.

### Bellman Expectation vs. Bellman Optimality

Unrolling $G_t = R_{t+1} + \gamma G_{t+1}$ gives the linear **Bellman Expectation Equations** for evaluating a fixed policy $\pi$:

$$V^\pi(s) = \sum_{a} \pi(a \mid s) \sum_{s'} P(s' \mid s, a)\big[R(s, a, s') + \gamma V^\pi(s')\big]$$

$$Q^\pi(s, a) = \sum_{s'} P(s' \mid s, a)\left[R(s, a, s') + \gamma \sum_{a'} \pi(a' \mid s') Q^\pi(s', a')\right]$$

Replacing the policy expectation with a $\max$ over actions yields the nonlinear **Bellman Optimality Equations** satisfied by every optimal policy $\pi^*$:

$$V^*(s) = \max_{a} \sum_{s'} P(s' \mid s, a)\big[R(s, a, s') + \gamma V^*(s')\big]$$

$$Q^*(s, a) = \sum_{s'} P(s' \mid s, a)\left[R(s, a, s') + \gamma \max_{a'} Q^*(s', a')\right]$$

Because the Bellman optimality operator $\mathcal{T}^*$ is a **$\gamma$-contraction** in $\ell_\infty$ norm ($\|\mathcal{T}^* U - \mathcal{T}^* V\|_\infty \le \gamma \|U - V\|_\infty$), repeated synchronous application from *any* initialization converges uniquely to $V^*$.

### Policy Iteration vs. Value Iteration & RL Taxonomy

When dynamics $(P, R)$ are known, two exact dynamic-programming algorithms solve for $\pi^*$:
- **Policy Iteration:** Alternates (1) **Policy Evaluation** (iteratively solving linear Bellman expectation equations until $V \approx V^\pi$) and (2) **Policy Improvement** ($\pi'(s) = \arg\max_a Q^\pi(s, a)$). Converges in very few outer iterations, though each full evaluation step is expensive.
- **Value Iteration:** Fuses evaluation and improvement into one sweep using the Bellman optimality operator: $V_{k+1}(s) \leftarrow \max_a \sum_{s'} P(s' \mid s, a)[R + \gamma V_k(s')]$. Cheaper per sweep; takes more sweeps when $\gamma$ is close to $1$.

When $(P, R)$ are unknown, algorithms branch along three axes:

| Axis | Option A | Option B | Practical Consequence |
| :--- | :--- | :--- | :--- |
| **Dynamics** | **Model-free** (learn $Q$ or $\pi$ from samples) | **Model-based** (learn $\hat{P}, \hat{R}$ & plan) | Model-based uses far fewer real steps, yet suffers model compounding error |
| **Target** | **Value-based** (learn $Q$, greedy $\arg\max$) | **Policy-gradient** (parameterize $\pi_\theta$ directly) | Value-based needs discrete actions; policy gradients handle continuous/stochastic actions |
| **Data reuse** | **On-policy** (learn from current $\pi$, e.g., PPO/SARSA) | **Off-policy** (learn from replay/logs, e.g., DQN/SAC) | Off-policy enables replay buffers and sample efficiency, yet risks Deadly Triad divergence |

---

## 3. Worked Numerical / Trace Example

Consider a 3-state chain MDP:
- States: $S_1$, $S_2$, and terminal state $S_3$ ($V(S_3) = 0$ always).
- From $S_1$, action `right` transitions deterministically to $S_2$ with reward $R = 0$; action `stay` loops back to $S_1$ with reward $R = 1$.
- From $S_2$, the sole action `finish` transitions deterministically to $S_3$ with reward $R = 10$.

Initialize $V_0 = [0.0,\; 0.0,\; 0.0]$ and run synchronous **Value Iteration** under two discount factors:

**Case 1: Patient agent ($\gamma = 0.9$)**
- **Sweep 1:**
  - $V_1(S_2) = 10 + 0.9(0) = \mathbf{10.0}$
  - $V_1(S_1) = \max\big(\text{right}: 0 + 0.9(0) = 0.0,\;\; \text{stay}: 1 + 0.9(0) = 1.0\big) = \mathbf{1.0}$ (`stay`)
- **Sweep 2:**
  - $V_2(S_2) = 10.0$
  - $V_2(S_1) = \max\big(\text{right}: 0 + 0.9(10.0) = \mathbf{9.0},\;\; \text{stay}: 1 + 0.9(1.0) = 1.9\big) = \mathbf{9.0}$ (policy temporarily flips to `right`!)
- **Sweep 3:**
  - $V_3(S_1) = \max\big(\text{right}: 9.0,\;\; \text{stay}: 1 + 0.9(9.0) = \mathbf{9.1}\big) = \mathbf{9.1}$ (`stay` overtakes `right`)
- **Sweep 4:**
  - $V_4(S_1) = \max\big(\text{right}: 9.0,\;\; \text{stay}: 1 + 0.9(9.1) = \mathbf{9.19}\big) = \mathbf{9.19}$
- **Analytical fixed point:** Solving $V^*(S_1) = 1 + 0.9 V^*(S_1)$ yields $V^*(S_1) = \frac{1}{0.1} = \mathbf{10.0} > 9.0$. So the optimal policy at $\gamma = 0.9$ is **`stay` forever**.

**Case 2: Impatient agent ($\gamma = 0.5$)**
- **Sweep 1:** $V_1(S_2) = 10.0$, $V_1(S_1) = \max(0.0, 1.0) = \mathbf{1.0}$
- **Sweep 2:** $V_2(S_1) = \max(\text{right}: 0 + 0.5(10.0) = \mathbf{5.0},\;\; \text{stay}: 1 + 0.5(1.0) = 1.5) = \mathbf{5.0}$
- **Sweep 3:** $V_3(S_1) = \max(\text{right}: 5.0,\;\; \text{stay}: 1 + 0.5(5.0) = 3.5) = \mathbf{5.0}$ (converged identically!)
- Fixed point check: staying forever pays only $\frac{1}{1 - 0.5} = 2.0 < 5.0$, so the optimal policy **flips to `right`**.

Notice the structural takeaway: $\gamma$ is not a minor training hyperparameter—changing $\gamma$ changes the definition of optimality itself.

---

## 4. Minimal Production / Reference Pattern

```python
from __future__ import annotations


def value_iteration(
    transitions: dict[str, dict[str, list[tuple[float, str, float]]]],
    gamma: float = 0.9,
    tol: float = 1e-8,
    max_iters: int = 1000,
) -> tuple[dict[str, float], dict[str, str | None]]:
    """Exact synchronous Value Iteration for finite tabular MDPs."""
    states = list(transitions.keys())
    values: dict[str, float] = {s: 0.0 for s in states}

    for _ in range(max_iters):
        delta = 0.0
        next_values: dict[str, float] = {}
        for s in states:
            actions = transitions[s]
            if not actions:
                next_values[s] = 0.0
                continue
            q_vals = [
                sum(prob * (reward + gamma * values[next_s]) for prob, next_s, reward in outcomes)
                for outcomes in actions.values()
            ]
            best_v = max(q_vals)
            next_values[s] = best_v
            delta = max(delta, abs(best_v - values[s]))
        values = next_values
        if delta < tol:
            break

    policy: dict[str, str | None] = {}
    for s in states:
        actions = transitions[s]
        if not actions:
            policy[s] = None
            continue
        policy[s] = max(
            actions.keys(),
            key=lambda a: sum(p * (r + gamma * values[ns]) for p, ns, r in actions[a]),
        )
    return values, policy


if __name__ == "__main__":
    chain_mdp = {
        "S1": {"right": [(1.0, "S2", 0.0)], "stay": [(1.0, "S1", 1.0)]},
        "S2": {"finish": [(1.0, "S3", 10.0)]},
        "S3": {},
    }
    v_09, pi_09 = value_iteration(chain_mdp, gamma=0.9)
    v_05, pi_05 = value_iteration(chain_mdp, gamma=0.5)
    assert abs(v_09["S1"] - 10.0) < 1e-5 and pi_09["S1"] == "stay"
    assert abs(v_05["S1"] - 5.0) < 1e-5 and pi_05["S1"] == "right"
```

---

## 5. Failure Modes, Tradeoffs & Reality

| Failure Mode | Symptom | Root Cause | Fix |
| :--- | :--- | :--- | :--- |
| **Non-Markovian State** | Agent oscillates or plateaus despite big networks | Observation omits hidden velocity, inventory, or history | Stack frames, add time-delta/velocity features, or use RNN/Transformer state |
| **Reward Hacking** | High episodic return paired with absurd behavior | Proxy reward misses constraints (e.g., boat spinning on bonus loops) | Add terminal penalties, potential-based shaping, and holdout business metrics |
| **Sparse Reward Stagnation** | Flat reward curve from step 0 | Random exploration never reaches rare terminal goal | Dense potential-based shaping $F(s,s') = \gamma \Phi(s') - \Phi(s)$, curriculum, or demos |
| **Wrong Problem Framing (RL vs. Bandit)** | Millions of samples spent learning unstable dynamics | Actions don't actually affect future states | Replace full RL with a **contextual bandit** (orders of magnitude simpler & safer) |
| **Mis-Set $\gamma$ Horizon** | Agent grabs tiny short-term rewards and fails long goals | $\frac{1}{1-\gamma}$ shorter than true delay between action and outcome | Match $\gamma$ to payoff timescale (e.g., $\gamma=0.99$ for ~100-step delay) |

**What breaks first in practice:** Reaching for full RL when supervised learning or a contextual bandit would solve 90% of the business value is the #1 real-world engineering mistake. Full online RL demands $10^6\text{–}10^8$ environment interactions, breaks silently whenever simulator dynamics diverge from reality (sim-to-real gap), and hurts live users during exploration. Always ask three gating questions before writing an RL loop: *(1) Do actions causally alter future states? (2) Can we afford exploratory mistakes? (3) Is our reward immune to literal optimization?*

---

## 6. Interview Angles

### Q1 [Easy]: What is the Markov property, and what do you do when an environment violates it?
The Markov property states that the transition and reward distribution of the next step depends solely on the current state and action, not earlier history: $P(s_{t+1} \mid s_t, a_t) = P(s_{t+1} \mid s_{1:t}, a_{1:t})$. Crucially, Markovianity is a property of your **state representation**, not an immutable property of the universe. When raw observations omit needed state (a single Pong frame lacks velocity; a patient snapshot lacks medication history), the problem becomes a **POMDP**, causing value functions to average conflicting situations. You restore Markovianity by enriching the state: stacking consecutive frames, adding rolling window/EMA features, or using a recurrent/Transformer encoder to maintain an internal belief state.

**Cross-questions to expect:**
- *"Can any sequential problem be made Markovian?"* — Yes, in the theoretical limit by setting $s_t = (o_1, a_1, \dots, o_t)$; the practical engineering art is finding the minimal sufficient summary.
- *"Why does a non-Markovian state break Q-learning?"* — Bellman updates assume $V(s')$ and $Q(s, a)$ have well-defined expected returns given $s$ alone; if $s$ aliases two distinct hidden states, Bellman targets contradict each other.

**Trap:** Declaring "this problem is non-Markovian so RL cannot work." That almost always means your feature engineering left out a state variable.

### Q2 [Medium]: Compare $V^\pi(s)$, $Q^\pi(s, a)$, and $A^\pi(s, a)$. Why do actor-critic algorithms learn $V$ instead of $Q$ when $Q$ allows model-free action selection?
$V^\pi(s)$ evaluates expected return from state $s$ following $\pi$; $Q^\pi(s, a)$ conditions additionally on taking action $a$ first; and $A^\pi(s, a) = Q^\pi(s, a) - V^\pi(s)$ measures how much better $a$ is than $\pi$'s average choice in $s$.

In pure value-based methods (DQN), learning $Q$ is mandatory because $\arg\max_a Q(s, a)$ chooses actions without needing transition dynamics $P(s' \mid s, a)$. However, in **actor-critic** methods, a separate actor network $\pi_\theta(a \mid s)$ already handles action selection! Learning $V_\phi(s)$ as the critic requires only $|\mathcal{S}|$ targets instead of $|\mathcal{S}| \times |\mathcal{A}|$, handles continuous/huge action spaces (like LLM vocabularies) cleanly, and lets you estimate advantage via low-variance 1-step TD error $\delta_t = r_{t+1} + \gamma V_\phi(s_{t+1}) - V_\phi(s_t)$.

**Cross-questions to expect:**
- *"Does subtracting $V(s)$ inside the policy gradient introduce bias?"* — No, because any state-only baseline $b(s)$ satisfies $\mathbb{E}_{a \sim \pi}[\nabla_\theta \log \pi(a \mid s)\, b(s)] = b(s) \nabla_\theta \sum_a \pi(a \mid s) = 0$.
- *"When do actor-critic methods still learn $Q$ instead of $V$?"* — Off-policy continuous control (TD3, SAC), where learning $Q_\phi(s, a)$ allows training from an off-policy replay buffer without importance sampling.

**Trap:** Saying $V$ is just a smaller version of $Q$ with no functional trade-off—losing $Q$ forces you either to have a transition model $P$ or to learn an explicit actor $\pi_\theta$.

### Q3 [Hard]: Your team has 6 months of logged user interaction trajectories from a heuristic policy. Can you just train supervised learning to predict the action, or do you need full RL?
Start by checking two things before touching RL:
1. **Supervised Learning / Behavioral Cloning fails to exceed the logger:** Training $\arg\max_\theta \log \pi_\theta(a \mid s)$ on logged `(state, action)` pairs only imitates the existing heuristic—including its mistakes—and cannot improve beyond it. Even if you filter to "high-reward" trajectories, you ignore counterfactual outcomes of unchosen actions and suffer covariate shift when deployed.
2. **Bandit vs. Full RL check:** If the logged action affects immediate reward (click/conversion) without causally altering future user states, model it as an **offline contextual bandit** with inverse propensity scoring (IPS) / doubly robust off-policy evaluation. Only if actions alter future states (e.g., retention trajectories, curriculum progression) should you step up to **Offline RL** (CQL / IQL) paired with strict off-policy evaluation—never naive online Q-learning, which blows up on out-of-distribution logged actions.

**Cross-questions to expect:**
- *"What happens if the heuristic policy was deterministic (zero logging propensity on alternative actions)?"* — Zero overlap (positivity violation) makes unbiased off-policy evaluation impossible for unexplored actions; you need an exploratory $\epsilon$-greedy slice or conservative offline RL bounded to the logged support.
- *"How do you prevent reward hacking if you do launch an RL policy?"* — Pair the scalar reward with constraint penalties, evaluate against holdout business KPIs the policy cannot game, and ship via a small randomized A/B test.

**Trap:** Immediately proposing PPO or DQN on logged data. PPO is on-policy (cannot ingest static logs directly without off-policy correction) and naive DQN diverges on out-of-distribution actions.

---

## 7. Takeaways & Connections

- MDPs formalize delayed credit assignment and policy-dependent data via $(\mathcal{S}, \mathcal{A}, P, R, \gamma)$; the **Markov property** is a state-design obligation.
- **Bellman Expectation** equations evaluate a fixed policy linearly; **Bellman Optimality** equations insert a $\max$ operator and yield a $\gamma$-contraction solved by Value Iteration.
- Choosing $\gamma$ changes which policy is optimal, not merely convergence speed.
- **Next:** [02 — Bandits & Exploration](02-bandits-and-exploration.md) (the stateless special case you should deploy first whenever actions don't alter future states).
- **Adjacent Modules:** [03 — Value-Based Methods](03-value-based-methods.md) · [04 — Policy Gradient Methods](04-policy-gradient-methods.md) · [05 — Advanced & Deep RL](05-advanced-and-deep-rl.md) · [Probability & Distributions](../01-math-foundations/02-probability-and-distributions.md).
