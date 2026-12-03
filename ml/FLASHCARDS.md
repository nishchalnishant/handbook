---
module: "ML Overview"
topic: "Flashcards"
subtopic: "Easy interview questions taken from the lessons"
difficulty: "intermediate"
tags: [flashcards, ml]
status: "unread"
---

# ML Flashcards

25 cards. Each question and answer is copied from a lesson's Easy interview angle.

<details>
<summary>What problem does Math and Theory Foundations exist to solve?</summary>

State the failure of the naive approach in one sentence, then the invariant this method restores.

Lesson: [Math and Theory Foundations](01-math-foundations/01-math-and-theory-foundations.md)

</details>

<details>
<summary>What problem does Feature Selection exist to solve?</summary>

State the failure of the naive approach in one sentence, then the invariant this method restores.

Lesson: [Feature Selection](02-data/05-feature-selection.md)

</details>

<details>
<summary>What problem does Imbalanced Data exist to solve?</summary>

State the failure of the naive approach in one sentence, then the invariant this method restores.

Lesson: [Imbalanced Data](02-data/06-imbalanced-data.md)

</details>

<details>
<summary>Why can a correct model still be wrong in production?</summary>

The features at scoring time are not the features the model trained on. Parity and point-in-time correctness are the first checks.

Lesson: [Data Engineering for ML](02-data/07-data-engineering.md)

</details>

<details>
<summary>What problem does When Classical ML Wins exist to solve?</summary>

State the failure of the naive approach in one sentence, then the invariant this method restores.

Lesson: [When Classical ML Wins](03-classical-ml/07-when-classical-ml-wins.md)

</details>

<details>
<summary>What problem does Hyperparameter Optimization exist to solve?</summary>

State the failure of the naive approach in one sentence, then the invariant this method restores.

Lesson: [Hyperparameter Optimization](03-classical-ml/08-hyperparameter-optimization.md)

</details>

<details>
<summary>Why not just train a classifier on your labeled fraud examples?</summary>

You can, and when labels are plentiful and anomalies look alike, you should — it will outperform unsupervised methods. The problem is structural: labels cover only fraud you already caught, so the classifier learns *known signatures* and generalizes poorly to a new attack. Unsupervised detection models normal behavior and flags deviation, so it can catch patterns never seen in training.

Lesson: [Anomaly Detection](03-classical-ml/10-anomaly-detection.md)

</details>

<details>
<summary>What problem does Cross-Validation Strategies exist to solve?</summary>

State the failure of the naive approach in one sentence, then the invariant this method restores.

Lesson: [Cross-Validation Strategies](04-evaluation/03-cross-validation.md)

</details>

<details>
<summary>Explain what vanishing gradients mean and why they happen.</summary>

A: For stacked layers, ∂L/∂x₁ = W_N^T · W_{N-1}^T · ... · W_1^T · ∂L/∂h_N (plus activation derivatives at each step). If the weight matrices/activation derivatives consistently scale the gradient by less than 1, repeated multiplication causes exponential decay — early layers receive a near-zero gradient and stop learning. This was the key obstacle to deep networks before ReLU (doesn't saturate for positive inputs), normalization layers, and residual connections.

Lesson: [Backpropagation](05-deep-learning-core/01-backpropagation.md)

</details>

<details>
<summary>Why is depth more parameter-efficient than width?</summary>

Depth enables hierarchical composition — each layer builds on abstractions the previous layer already learned, so a deep narrow network can represent functions that a shallow wide one would need exponentially more neurons to match. Width, in contrast, adds capacity within a single level of abstraction: extra neurons increasingly capture redundant features rather than new structure, so returns diminish quickly.

Lesson: [Hidden Layers](05-deep-learning-core/04-hidden-layers.md)

</details>

<details>
<summary>When should you use MSE vs MAE as a regression loss, and what is Huber loss?</summary>

MSE = (1/n)Σ(y_i - ŷ_i)² penalizes large errors quadratically — gradients scale with error magnitude, so large outliers dominate the loss and pull the model toward fitting them. MAE = (1/n)Σ|y_i - ŷ_i| penalizes errors linearly — more robust to outliers, but gradient is constant (sign(error)) regardless of error magnitude, which makes convergence slower near the optimum (gradient doesn't decrease as prediction improves). Huber loss combines both: δ² for |error| ≤ δ (MSE regime near the optimum) and δ·(|error| - δ/2) for |error| > δ (MAE regime for large errors). The δ hyperparameter separates "small" errors (use MSE, smooth gradients) from "large" errors (use MAE, robust to outliers). Use MSE when: errors are Gaussian, no outliers expected, and the squared error is the right business metric. Use MAE when: outliers are real signal you want to ignore, median is a better target than mean. Use Huber when: mix of both — most errors are small but occasional large outliers shouldn't dominate.

Lesson: [Loss Functions](05-deep-learning-core/05-loss-functions.md)

</details>

<details>
<summary>How do you detect and handle overfitting in a deep learning model?</summary>

Detection: training loss much lower than validation loss and diverging, or validation metric plateaus while training metric continues improving. Diagnosis first — check if overfitting is from: (1) too few examples (get more data or augment), (2) model too large (reduce depth/width), (3) training too long (early stopping), or (4) features leaking label information. Mitigation stack in order of preference: (1) More data / data augmentation — always the first resort; augmentation creates synthetic variations the model shouldn't overfit to; (2) Early stopping — checkpoints at best validation metric, stop after K epochs without improvement; (3) Dropout — typically 0.1-0.3 in transformer FFNs, 0.5 in dense layers; (4) Weight decay (L2) — λ=0.01-0.1 for most cases; (5) Reduce model size if the gap is extreme. Anti-pattern: applying heavy regularization instead of diagnosing the root cause. If the model overfits with 1K training examples, adding dropout may hide the symptom but not address that you need more data.

Lesson: [Regularization](05-deep-learning-core/08-regularization.md)

</details>

<details>
<summary>What's the difference between `.view()` and `.reshape()`?</summary>

`.view()` requires contiguous memory and returns a view (no copy). `.reshape()` handles non-contiguous tensors by making a copy if needed. After `.permute()` or `.transpose()`, the tensor may not be contiguous — `.view()` will error, `.reshape()` will silently copy. Use `.reshape()` unless you explicitly need a view guarantee.

Lesson: [PyTorch Fundamentals](05-deep-learning-core/09-pytorch-fundamentals.md)

</details>

<details>
<summary>What problem does NLP Fundamentals exist to solve?</summary>

State the failure of the naive approach in one sentence, then the invariant this method restores.

Lesson: [NLP Fundamentals](07-domains/01-nlp-fundamentals.md)

</details>

<details>
<summary>Why are VAE samples blurry while GAN samples are sharp?</summary>

Because their training objectives penalize different kinds of error. A VAE's reconstruction term is a pixel-wise likelihood (MSE/BCE) — when the true output distribution is multimodal (several plausible reconstructions for one input), minimizing expected pixel error pushes toward the *average* of the modes, which looks blurry. A GAN never averages over modes: the discriminator only ever sees one sample at a time and asks "is this realistic," so the generator has no incentive to hedge.

Lesson: [Autoencoders](08-generative/01-autoencoders.md)

</details>

<details>
<summary>Why does a GAN need two networks when a VAE needs one?</summary>

Because a GAN has no tractable likelihood to maximize. A VAE optimizes a bound on $\log p_\theta(x)$ directly. A GAN cannot evaluate $p_\theta(x)$ at all, so it replaces the likelihood criterion with a *learned* one — the discriminator is the loss function, and it is trained alongside the generator because a fixed loss function would be too weak.

Lesson: [Generative Adversarial Networks](08-generative/02-gans.md)

</details>

<details>
<summary>Why would you pick a flow over a VAE?</summary>

When you need the actual likelihood value, not a bound — density estimation, compression, or comparing how well two models fit the same data. A VAE's ELBO is a lower bound with an unknown gap, so ELBO differences between models are not trustworthy comparisons.

Lesson: [Normalizing Flows and Autoregressive Models](08-generative/04-flows-and-autoregressive.md)

</details>

<details>
<summary>What is the Markov property, and why does it matter?</summary>

The future depends only on the present state, not the path taken to reach it. It matters because every RL algorithm's correctness rests on it — value functions are defined on states, so if the state doesn't capture what's needed to predict the future, the value function is learning something incoherent.

Lesson: [RL Foundations — MDPs, Returns, and the Bellman Equations](09-reinforcement-learning/01-rl-foundations.md)

</details>

<details>
<summary>What's the exploration–exploitation trade-off?</summary>

Exploitation takes the action that currently looks best; exploration takes an action to reduce uncertainty about it. Pure exploitation risks locking onto an option that only looked good by chance; pure exploration wastes trials on options already known to be poor. Good algorithms explore in proportion to uncertainty rather than at a fixed rate.

Lesson: [Bandits and the Exploration–Exploitation Trade-off](09-reinforcement-learning/02-bandits-and-exploration.md)

</details>

<details>
<summary>Why use policy gradients instead of Q-learning?</summary>

Three reasons: continuous action spaces (no $\arg\max$ over an uncountable set), stochastic optimal policies (greedy policies are deterministic, and sometimes randomization is genuinely optimal), and smoother optimization (the policy changes continuously rather than flipping when the argmax flips).

Lesson: [Policy Gradient Methods — REINFORCE, Actor-Critic, and PPO](09-reinforcement-learning/04-policy-gradient-methods.md)

</details>

<details>
<summary>What problem does Model Compression exist to solve?</summary>

State the failure of the naive approach in one sentence, then the invariant this method restores.

Lesson: [Model Compression](12-systems-and-scale/01-model-compression.md)

</details>

<details>
<summary>Explain data parallelism vs model parallelism vs pipeline parallelism.</summary>

Data parallelism: replicate the model, shard the data. Each worker computes gradients on its shard, then all-reduce to synchronize. Best when model fits on one GPU.

Lesson: [Distributed Training and Serving Reliability](12-systems-and-scale/06-distributed-training-and-serving-reliability.md)

</details>

<details>
<summary>Explain the difference between model drift and data drift.</summary>

A: Data drift (covariate shift) means the input distribution $P(X)$ changes — e.g., a new demographic of users. Concept drift means the relationship $P(Y|X)$ changes — e.g., the same demographic now buys different products due to a trend.  **Cross-questions to expect:** - *How do you detect them?* -> Data drift is detectable immediately without labels by comparing input distributions (PSI/KS test). Concept drift requires ground-truth labels to detect a drop in accuracy, which are often delayed. **Trap:** Using the terms interchangeably. They require entirely different monitoring infrastructure.

Lesson: [MLOps — Machine Learning Operations](13-production-ml/01-mlops.md)

</details>

<details>
<summary>Why do adversarial examples exist at all?</summary>

Training minimizes *average* loss on the data distribution. It says nothing about loss at nearby points, and in high dimensions there is vast unvisited space adjacent to every training point. Models learn features that are predictive on-distribution but not robust to small perturbations in directions the training data never constrained.

Lesson: [Adversarial Robustness](14-responsible-ai/02-adversarial-robustness.md)

</details>

<details>
<summary>Your fraud model has 98% accuracy. Is that good?</summary>

A: No — with 0.1% fraud rate, a model that always predicts "not fraud" gets 99.9% accuracy while catching zero fraud. Accuracy is useless for imbalanced fraud detection. The right metrics: PR-AUC (measures precision-recall trade-off), recall at fixed FPR (e.g., recall at 0.1% FPR), and dollar-weighted metrics (how much fraud value was prevented vs how many good customers were declined). The operational question is: at our target false positive rate, what fraction of fraud do we catch?

Lesson: [Fraud Detection System Design](15-system-design/cases/05-fraud-detection.md)

</details>
