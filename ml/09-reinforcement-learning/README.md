---
module: "09 — Reinforcement Learning"
topic: "Overview"
subtopic: "MDPs, Bandits, Value-Based Methods, Policy Gradients, Offline, Model-Based & Multi-Agent RL"
prerequisites: ["../01-math-foundations/02-probability-and-distributions.md", "../05-deep-learning-core/05-loss-functions.md"]
difficulty: "intermediate"
tags: ["rl", "mdp", "bandits", "dqn", "ppo", "grpo", "offline-rl", "index"]
status: "unread"
---

# 09 — Reinforcement Learning

Reinforcement Learning (RL) solves sequential decision-making under delayed, evaluative scalar feedback rather than supervised ground-truth labels. In ML and AI engineering interviews, RL shows up across three distinct entry points: **Bandits** (ad routing, recsys, adaptive experimentation), **Full Online RL** (Bellman control, DQN, PPO, SAC), and **Post-Training / Alignment** (RLHF, PPO, GRPO for LLMs).

| Lesson | Core Topics Covered | Key Mathematical Object |
| :--- | :--- | :--- |
| [01 — RL Foundations](01-rl-foundations.md) | MDP tuple, Markov state design, returns & $\gamma$, $V/Q/A$, Bellman Expectation vs. Optimality, Value/Policy Iteration | $Q^*(s, a) = \mathbb{E}[r + \gamma \max_{a'} Q^*(s', a')]$ |
| [02 — Bandits & Exploration](02-bandits-and-exploration.md) | Cumulative regret ($O(\log T)$ vs. linear), $\varepsilon$-greedy, UCB1, Beta-Bernoulli Thompson Sampling, LinUCB contextual bandits | $\text{UCB}_a(t) = \hat{\mu}_a + c\sqrt{2\ln t / n_a}$ |
| [03 — Value-Based Methods](03-value-based-methods.md) | MC vs. TD(0), SARSA vs. Q-learning, max-bias overestimation, Deadly Triad, DQN replay/target nets, Double & Dueling DQN | $y_t^{\text{DDQN}} = r + \gamma Q_{\theta^-}(s', \arg\max_{a'} Q_\theta(s', a'))$ |
| [04 — Policy Gradient Methods](04-policy-gradient-methods.md) | Log-derivative theorem, REINFORCE & baselines, Actor-Critic, GAE($\lambda$), TRPO vs. PPO clipping, GRPO, SAC | $L^{\text{CLIP}} = \mathbb{E}[\min(r_t \hat{A}_t, \text{clip}(r_t, 1\pm\epsilon)\hat{A}_t)]$ |
| [05 — Advanced & Deep RL](05-advanced-and-deep-rl.md) | Offline RL (CQL, IQL, Decision Transformer), Model-based (Dyna, MuZero, MCTS PUCT), Imitation (BC, DAgger, IRL), MARL (QMIX, COMA) | $\text{PUCT} = Q + c P \frac{\sqrt{N_{\text{parent}}}}{1+N}$ |

## The Core Decision Rule: Bandit vs. Value-Based vs. Policy Gradient

1. **Always check if actions alter future state first:** If requests are stateless (ad selection, content ranking, prompt routing), use a **Bandit (`02`)**—not full RL.
2. **Discrete actions with expensive environment steps:** Off-policy **Value-Based (`03`, Double/Dueling DQN)** reuses replay buffers efficiently, provided you guard against Deadly Triad divergence.
3. **Continuous actions, stochastic optimal policies, or LLM token generation:** **Policy Gradients (`04`, PPO, GRPO, SAC)** optimize $\pi_\theta(a \mid s)$ directly.
4. **Static historical logs or unspecifiable rewards:** Step to **Offline RL / Imitation (`05`, CQL, IQL, DAgger)** paired with rigorous Off-Policy Evaluation.

## LLM Alignment & Production Bridges

- [Preference Tuning: RLHF, DPO, ORPO, KTO & Constitutional AI](../../ai-engineering/10-pretraining-alignment-and-reasoning/04-preference-tuning-rlhf-dpo-and-variants.md) — 4-model PPO vs. closed-form DPO and reward over-optimization.
- [Reasoning Models & Test-Time Compute](../../ai-engineering/10-pretraining-alignment-and-reasoning/05-reasoning-models-and-test-time-compute.md) — critic-free GRPO, RLVR, and search scaling.
- [A/B Testing & Experimentation](../04-evaluation/06-ab-testing-experimentation.md) & [Causal Inference](../04-evaluation/07-causal-inference.md) — fixed-split inference vs. bandit regret and IPS evaluation.
