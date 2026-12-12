---
module: "ML Overview"
topic: "Flashcards"
subtopic: "Active Recall Q&A Deck Across Modules 01-13"
prerequisites: []
difficulty: "intermediate"
tags: ["flashcards", "active-recall", "interview-prep", "ml"]
status: "unread"
---

# ML Engineering Flashcards: Active Recall

45 high-signal active-recall Q&A cards spanning Foundations & Data (`01`–`02`), Classical ML & Evaluation (`03`–`04`), Deep Learning, Architectures & Domains (`05`–`07`), Generative & RL (`08`–`09`), and Systems, Production ML, Responsible AI & System Design (`10`–`13`).

---

## Domain 1: Math Foundations & Data (`01`–`02`)

<details>
<summary><b>Q1: Why does multicollinearity destabilize OLS weights without hurting in-sample predictions, and how does Ridge fix it?</b></summary>
<br>
<b>Answer:</b> When features are nearly collinear, $X^T X$ has near-zero eigenvalues, so inverting it in $\hat{w}_{\text{OLS}} = (X^T X)^{-1} X^T y$ amplifies small label noise into huge opposing weights (high variance). Ridge adds $\lambda I$ to the diagonal, lifting every eigenvalue by $\lambda > 0$, bounding the condition number and trading a tiny bias for sharp variance reduction (equivalent to a Gaussian prior $w \sim \mathcal{N}(0, \tau^2 I)$).
<br>🔗 <i>Related Lesson:</i> [Linear Algebra and Matrix Calculus](01-math-foundations/01-linear-algebra-and-matrix-calculus.md)
</details>

<details>
<summary><b>Q2: What is the difference between L1 (Lasso) and L2 (Ridge) regularization geometrically and under correlated features?</b></summary>
<br>
<b>Answer:</b> L1 constrains weights inside a diamond ($\|w\|_1 \le t$) whose sharp corners lie on coordinate axes, causing RSS contours to hit corners and drive weak weights to exact zero (feature selection). L2 constrains weights inside a smooth sphere ($\|w\|_2^2 \le t$), shrinking correlated weights evenly together. With strongly correlated predictors, pure L1 arbitrarily picks one and drops the rest; ElasticNet combines both penalties to select correlated groups stably.
<br>🔗 <i>Related Lesson:</i> [Core ML Derivations](01-math-foundations/06-core-ml-derivations.md)
</details>

<details>
<summary><b>Q3: Why does "peeking" at an online A/B test every day and stopping early when p &lt; 0.05 inflate false positives?</b></summary>
<br>
<b>Answer:</b> Fixed-horizon null hypothesis testing assumes a single test at sample size $N$. Repeatedly testing cumulative data gives random walks multiple chances to cross $p < 0.05$, pushing true Type I error from 5% to 20%–30%+. Fix this with fixed pre-registered sample sizes, alpha-spending boundaries (O'Brien-Fleming), or always-valid sequential p-values (mSPRT).
<br>🔗 <i>Related Lesson:</i> [Hypothesis Testing and Statistical Traps](01-math-foundations/03-hypothesis-testing-and-stats-traps.md)
</details>

<details>
<summary><b>Q4: How does AdamW differ from Adam with L2 regularization, and why does it matter?</b></summary>
<br>
<b>Answer:</b> In standard Adam + L2, the weight penalty $\lambda \theta$ enters the gradient $g_t$, gets divided by $\sqrt{\hat{v}_t}$, and shrinks parameters with large historical gradients *less* than intended. AdamW decouples weight decay from the adaptive gradient step ($\theta_t \leftarrow \theta_{t-1} - \eta(\hat{m}_t / (\sqrt{\hat{v}_t}+\epsilon) + \lambda\theta_{t-1})$), applying uniform relative decay across all weights.
<br>🔗 <i>Related Lesson:</i> [Optimization and Loss Landscapes](01-math-foundations/04-optimization-and-loss-landscapes.md)
</details>

<details>
<summary><b>Q5: What is the difference between MCAR, MAR, and MNAR missingness, and when does imputation fail?</b></summary>
<br>
<b>Answer:</b> <b>MCAR</b> (missing completely at random) is independent of all variables; <b>MAR</b> depends only on observed features (recoverable via conditional/model-based imputation); <b>MNAR</b> depends on the unobserved value itself (e.g., sickest patients skip follow-up labs). Under MNAR, mean/KNN imputation hides critical signal—always add an explicit binary missingness indicator (`is_missing`) and audit selection bias.
<br>🔗 <i>Related Lesson:</i> [EDA, Cleaning & Preprocessing](02-data/02-eda-cleaning-and-preprocessing.md)
</details>

<details>
<summary><b>Q6: Why does naive target encoding leak, and how do you compute it safely?</b></summary>
<br>
<b>Answer:</b> Computing mean target per category across the full dataset (or even the full training fold without out-of-fold masking) embeds row $i$'s own label $y_i$ into its feature, causing severe overfitting on rare categories. Safe target encoding uses **out-of-fold (OOF)** splits inside the training fold plus Bayesian smoothing toward the global prior: $\frac{n_c \bar{y}_c + m \bar{y}_{\text{global}}}{n_c + m}$.
<br>🔗 <i>Related Lesson:</i> [Feature Engineering & Leakage](02-data/03-feature-engineering-and-leakage.md)
</details>

<details>
<summary><b>Q7: Why must SMOTE / oversampling happen strictly inside each CV fold and never before splitting?</b></summary>
<br>
<b>Answer:</b> Generating synthetic minority points before splitting places near-identical neighbors of validation examples inside the training set. The model memorizes those neighborhoods, inflating validation F1/PR-AUC while generalizing poorly to unseen test data. Always place `SMOTE()` inside an `imblearn.pipeline.Pipeline` so resampling runs only on training folds and never touches validation/test sets.
<br>🔗 <i>Related Lesson:</i> [Imbalanced Data](02-data/06-imbalanced-data.md)
</details>

<details>
<summary><b>Q8: What is a point-in-time (ASOF) join and why does a standard SQL LEFT JOIN create silent training leakage?</b></summary>
<br>
<b>Answer:</b> A standard `LEFT JOIN` on `user_id` often pulls the latest row in a dimension/feature table (such as current account balance or future chargebacks) rather than the value known at `decision_timestamp`. An `ASOF` join enforces `feature_ts <= decision_ts` taking the most recent snapshot prior to prediction time, guaranteeing zero future leakage and train-serve parity.
<br>🔗 <i>Related Lesson:</i> [Data Engineering for ML](02-data/07-data-engineering.md)
</details>

---

## Domain 2: Classical ML & Evaluation (`03`–`04`)

<details>
<summary><b>Q9: Contrast Bagging (Random Forest) vs. Boosting (GBDT) in terms of bias, variance, and noise sensitivity.</b></summary>
<br>
<b>Answer:</b> <b>Bagging</b> trains deep, low-bias trees independently on bootstrap samples and averages them, cutting variance ($\sigma^2 \rightarrow \rho\sigma^2 + \frac{1-\rho}{B}\sigma^2$) with high noise tolerance. <b>Boosting</b> fits shallow, high-bias trees sequentially onto pseudo-residuals (negative gradients), primarily reducing bias; it beats bagging on clean tabular data but can overfit noisy labels without shrinkage ($\eta$) and subsampling.
<br>🔗 <i>Related Lesson:</i> [Ensemble Methods](03-classical-ml/04-ensemble-methods.md)
</details>

<details>
<summary><b>Q10: How do XGBoost, LightGBM, and CatBoost differ in tree construction and categorical handling?</b></summary>
<br>
<b>Answer:</b> <b>XGBoost</b> uses histogram binning with level-wise growth and second-order gradient/hessian gain. <b>LightGBM</b> uses leaf-wise growth (faster accuracy gain, needs `max_depth`/`num_leaves` caps on small data) plus GOSS and EFB. <b>CatBoost</b> grows symmetric oblivious trees and uses ordered target statistics to prevent target-encoding shift on high-cardinality categoricals.
<br>🔗 <i>Related Lesson:</i> [Ensemble Methods](03-classical-ml/04-ensemble-methods.md)
</details>

<details>
<summary><b>Q11: Why do GBDTs consistently outperform standard MLPs on medium-sized tabular datasets?</b></summary>
<br>
<b>Answer:</b> Tabular data has irregular, axis-aligned thresholds, mixed scales, missing values, and uninformative features. Decision trees are invariant to monotonic feature scaling, natively partition axis-aligned subregions, ignore uninformative columns, and handle missing values via learned default branch directions—whereas vanilla MLPs suffer from rotational invariance and oversmooth sharp threshold boundaries.
<br>🔗 <i>Related Lesson:</i> [When Classical ML Wins](03-classical-ml/07-when-classical-ml-wins.md)
</details>

<details>
<summary><b>Q12: Why does Isolation Forest isolate anomalies with shorter average tree path lengths?</b></summary>
<br>
<b>Answer:</b> Random axis-aligned splits fall mostly in high-density regions where normal points cluster, requiring many cuts to isolate any single normal point. Sparse, outlying anomalies sit far from dense clusters, so random splits separate them near the root, yielding a small path length $h(x)$ relative to the BST expectation $c(n)$ and an anomaly score $s(x,n) = 2^{-E[h(x)]/c(n)} \rightarrow 1$.
<br>🔗 <i>Related Lesson:</i> [Anomaly Detection](03-classical-ml/09-anomaly-detection.md)
</details>

<details>
<summary><b>Q13: Why can ROC-AUC look artificially high on 1:1000 imbalanced data while PR-AUC reveals failure?</b></summary>
<br>
<b>Answer:</b> $\text{FPR} = \frac{\text{FP}}{\text{FP} + \text{TN}}$. When negatives outnumber positives $1000:1$, even thousands of false positives move FPR only slightly because TN is huge. Precision ($\frac{\text{TP}}{\text{TP} + \text{FP}}$) ignores TN completely, so PR-AUC exposes false-alarm floods immediately.
<br>🔗 <i>Related Lesson:</i> [Classification, Regression & Ranking Metrics](04-evaluation/01-classification-regression-ranking-metrics.md)
</details>

<details>
<summary><b>Q14: When should you use StratifiedGroupKFold vs. Purged TimeSeriesSplit vs. Nested CV?</b></summary>
<br>
<b>Answer:</b> Use <b>StratifiedGroupKFold</b> when multiple rows share an entity ID (`user_id`, `patient_id`) to prevent memorization across folds while keeping class ratios balanced. Use <b>Purged TimeSeriesSplit</b> with an embargo when temporal rows have rolling features or overlapping horizon labels. Use <b>Nested CV</b> when dataset size $N$ is small and hyperparameter tuning on the same folds would create optimistic selection bias.
<br>🔗 <i>Related Lesson:</i> [Cross-Validation & Leakage-Free Splitting](04-evaluation/03-cross-validation.md)
</details>

<details>
<summary><b>Q15: When do you calibrate probabilities with Temperature Scaling vs. Platt Scaling vs. Isotonic Regression, and what does Split Conformal Prediction add?</b></summary>
<br>
<b>Answer:</b> <b>Temperature Scaling</b> ($1$ parameter $T$ on logits) preserves argmax accuracy and excels for multi-class neural nets; <b>Platt Scaling</b> fits $2$-parameter logistic sigmoid for SVM/boosting margins; <b>Isotonic Regression</b> fits a non-parametric monotonic curve when calibration data is plentiful ($>10^3$ samples) and distortion is non-sigmoidal. <b>Split Conformal Prediction</b> wraps any model on a holdout calibration set to produce prediction sets/intervals with a distribution-free $\ge 1-\alpha$ coverage guarantee.
<br>🔗 <i>Related Lesson:</i> [Calibration & Uncertainty Quantification](04-evaluation/04-calibration-and-uncertainty.md)
</details>

<details>
<summary><b>Q16: Why is tree MDI (Gini importance) biased, and when is ALE better than PDP?</b></summary>
<br>
<b>Answer:</b> <b>MDI</b> favors high-cardinality and continuous features because they offer more split candidates to reduce training impurity. Use <b>Permutation Importance</b> or <b>TreeSHAP</b> on held-out data instead. When features are correlated, <b>PDP</b> averages over unrealistic out-of-distribution combinations (e.g., `age=5, income=200k`), whereas <b>ALE</b> integrates local differences strictly within observed conditional distributions.
<br>🔗 <i>Related Lesson:</i> [Model Interpretation: Feature Importance, PDP/ALE, SHAP & LIME](04-evaluation/05-model-interpretation.md)
</details>

<details>
<summary><b>Q17: How do you check for Sample Ratio Mismatch (SRM) and accelerate an A/B test with CUPED?</b></summary>
<br>
<b>Answer:</b> Run a Pearson chi-squared test on observed vs. expected arm counts ($p < 10^{-4}$ flags non-random traffic loss, invalidating the readout). Once SRM passes, apply <b>CUPED</b>: $Y_i^{\text{cuped}} = Y_i - \theta(X_i - \bar{X})$ using pre-experiment covariate $X_i$, reducing metric variance by $(1 - \rho^2)$ without biasing the treatment estimate.
<br>🔗 <i>Related Lesson:</i> [A/B Testing & Experimentation Infrastructure](04-evaluation/06-ab-testing-experimentation.md)
</details>

<details>
<summary><b>Q18: Why must you never condition on a collider in a causal DAG?</b></summary>
<br>
<b>Answer:</b> A collider $C$ has arrows pointing into it from two independent causes ($A \rightarrow C \leftarrow B$). Conditioning on or filtering by $C$ (Berkson's paradox—for instance, conditioning on hospitalized patients or clicked ads) creates a spurious correlation between $A$ and $B$ that biases causal effect estimation.
<br>🔗 <i>Related Lesson:</i> [Causal Inference When You Can't Randomize](04-evaluation/07-causal-inference.md)
</details>

---

## Domain 3: Deep Learning, Architectures & Applied Domains (`05`–`07`)

<details>
<summary><b>Q19: Why do residual skip connections ($x + F(x)$) solve vanishing gradients better than simply changing activation functions?</b></summary>
<br>
<b>Answer:</b> In $y = x + F(x)$, $\frac{\partial y}{\partial x} = I + \frac{\partial F}{\partial x}$. Even when weights in $F(x)$ are small or temporarily kill gradients, the identity term $I$ routes an unattenuated gradient highway straight back to early layers, letting 100+ layer networks train reliably.
<br>🔗 <i>Related Lesson:</i> [Hidden Layers & Skip Connections](05-deep-learning-core/04-hidden-layers-and-skip-connections.md)
</details>

<details>
<summary><b>Q20: Why does Kaiming (He) init use variance $2/n_{\text{in}}$ while Xavier uses $2/(n_{\text{in}} + n_{\text{out}})$?</b></summary>
<br>
<b>Answer:</b> Xavier assumes zero-centered linear/tanh activations with unit derivative near $0$ to preserve forward and backward variance. ReLU zeroes out negative half-spaces ($\mathbb{E}[\text{ReLU}(z)^2] = \frac{1}{2}\text{Var}(z)$), halving signal variance every layer—Kaiming init multiplies variance by $2$ ($\frac{2}{n_{\text{in}}}$) to keep activation variance constant across depth.
<br>🔗 <i>Related Lesson:</i> [Weight Initialization](05-deep-learning-core/03-weight-initialization.md)
</details>

<details>
<summary><b>Q21: Why can BatchNorm fail silently during inference or small-batch training, and why do Transformers prefer Pre-LN + RMSNorm?</b></summary>
<br>
<b>Answer:</b> BatchNorm depends on batch statistics during training and frozen running EMA statistics in `model.eval()`; small batches produce noisy variance estimates, and forgetting `.eval()` or shifting batch distributions breaks predictions. Transformers use <b>LayerNorm / RMSNorm</b> per token (batch-size independent), placed in <b>Pre-LN</b> order so residual streams avoid gradient explosion without heavy warmup.
<br>🔗 <i>Related Lesson:</i> [Normalization](05-deep-learning-core/07-normalization.md)
</details>

<details>
<summary><b>Q22: When do you choose `torch.bfloat16` vs. `torch.float16` under AMP, and why does `float16` require `GradScaler`?</b></summary>
<br>
<b>Answer:</b> `float16` has only 5 exponent bits (max ~65,504, min subnormal ~$6\times 10^{-8}$), so small gradients underflow to exact zero unless multiplied up by `GradScaler` before backward and unscaled before optimizer step. `bfloat16` keeps FP32's 8 exponent bits (same dynamic range, no `GradScaler` needed) at the cost of 7 mantissa bits on Ampere+ GPUs.
<br>🔗 <i>Related Lesson:</i> [Optimisers & Mixed Precision](05-deep-learning-core/06-optimisers.md)
</details>

<details>
<summary><b>Q23: Why do LSTMs use additive cell-state updates ($c_t = f_t \odot c_{t-1} + i_t \odot \tilde{c}_t$) instead of multiplicative hidden updates?</b></summary>
<br>
<b>Answer:</b> Vanilla RNNs repeatedly multiply hidden states by $W_{hh}$ at every step, causing gradients to vanish ($\lambda_{\max} < 1$) or explode ($\lambda_{\max} > 1$) exponentially over sequence length $T$. The LSTM cell state acts as an additive conveyor belt gated by $f_t \in (0,1)$; when $f_t \approx 1$, $\frac{\partial c_t}{\partial c_{t-1}} \approx f_t$ passes long-range gradients cleanly without repeated matrix products.
<br>🔗 <i>Related Lesson:</i> [RNN, LSTM, and GRU](06-architectures/02-rnn-lstm-gru.md)
</details>

<details>
<summary><b>Q24: Why does scaled dot-product attention divide $QK^T$ by $\sqrt{d_k}$?</b></summary>
<br>
<b>Answer:</b> For independent unit-variance components in $q, k \in \mathbb{R}^{d_k}$, the dot product $q^T k = \sum_{i=1}^{d_k} q_i k_i$ has variance $d_k$. Without scaling by $\sqrt{d_k}$, large logits push softmax into flat regions where probabilities approach $0$ or $1$ and gradients vanish.
<br>🔗 <i>Related Lesson:</i> [Attention and Transformers Bridge](06-architectures/03-attention-and-transformers-bridge.md)
</details>

<details>
<summary><b>Q25: What causes over-smoothing and neighbor explosion in Graph Neural Networks (GNNs), and how do you mitigate them?</b></summary>
<br>
<b>Answer:</b> Stacking $L$ message-passing layers averages each node's embedding over its $L$-hop neighborhood: node representations converge to indistinguishable values (<b>over-smoothing</b>), while runtime/memory grows as $O(d_{\text{avg}}^L)$ (<b>neighbor explosion</b>). Mitigate with shallow depth ($L=2\text{–}4$), residual/JK-Net skip connections, DropEdge, and mini-batch neighbor sampling (GraphSAGE).
<br>🔗 <i>Related Lesson:</i> [Graph Neural Networks and Architecture Selection](06-architectures/04-gnn-and-architecture-selection.md)
</details>

<details>
<summary><b>Q26: Compare Bi-Encoders vs. Cross-Encoders in NLP retrieval and ranking pipelines.</b></summary>
<br>
<b>Answer:</b> A <b>Bi-Encoder</b> embeds query and document independently, allowing offline document indexing and millisecond ANN retrieval—but misses fine-grained token-level cross-attention. A <b>Cross-Encoder</b> concatenates `[CLS] query [SEP] doc` and runs full cross-attention for top accuracy, but cannot pre-index documents ($O(N)$ forward passes per query). Production systems pair Bi-Encoder (+ BM25) recall with Cross-Encoder reranking on top 50–100 candidates.
<br>🔗 <i>Related Lesson:</i> [Classical and Task NLP](07-domains/01-classical-and-task-nlp.md)
</details>

<details>
<summary><b>Q27: Compare ViT vs. ConvNeXt inductive biases and why ViTs need more data or distillation to match CNNs from scratch.</b></summary>
<br>
<b>Answer:</b> CNNs/ConvNeXt bake in translation equivariance and local spatial hierarchies via $k \times k$ kernels, converging efficiently on small/medium image sets. ViTs split images into non-overlapping patches and apply global self-attention from layer 1—lacking spatial locality priors, so they underfit small datasets unless pretrained at scale (CLIP/DINOv2/MAE) or distilled from a CNN teacher.
<br>
🔗 <i>Related Lesson:</i> [Computer Vision Foundations: CNNs and ViTs](07-domains/02-cv-foundations-cnns-and-vits.md)
</details>

<details>
<summary><b>Q28: Why does non-stationary time-series forecasting require `shift(1)` before rolling aggregations and differencing/ADF+KPSS checks?</b></summary>
<br>
<b>Answer:</b> Calling `.rolling(7).mean()` without `.shift(1)` includes the current timestep's target $y_t$ inside the feature predicting $y_t$, causing catastrophic leakage. Pairing ADF (null: unit root / non-stationary) with KPSS (null: stationary) distinguishes true random walks from trend-stationarity before fitting ARIMA or lag-feature GBDTs.
<br>
🔗 <i>Related Lesson:</i> [Time Series: Classical Models and Feature Engineering](07-domains/04-time-series-classical-and-features.md)
</details>

---

## Domain 4: Generative Models & Reinforcement Learning (`08`–`09`)

<details>
<summary><b>Q29: Why does a VAE use the reparameterization trick ($z = \mu + \sigma \odot \epsilon$), and what causes posterior collapse?</b></summary>
<br>
<b>Answer:</b> Sampling $z \sim \mathcal{N}(\mu, \sigma^2)$ directly is non-differentiable, blocking gradients to the encoder. Reparameterizing $z = \mu + \sigma \odot \epsilon$ with $\epsilon \sim \mathcal{N}(0, I)$ pushes randomness outside the gradient path. <b>Posterior collapse</b> happens when a strong autoregressive decoder ignores $z$ so the encoder minimizes $D_{\text{KL}}(q(z|x) \parallel p(z)) \rightarrow 0$; fix via KL annealing, free bits, or VQ-VAE discrete codes.
<br>
🔗 <i>Related Lesson:</i> [Autoencoders & Variational Autoencoders](08-generative/01-autoencoders-and-vaes.md)
</details>

<details>
<summary><b>Q30: Why do standard GANs suffer vanishing gradients under Jensen-Shannon divergence, and how does WGAN-GP fix it?</b></summary>
<br>
<b>Answer:</b> When generated and real distributions lie on disjoint low-dimensional manifolds, an optimal discriminator separates them perfectly, saturating JS divergence at a constant $\log 2$ with zero gradient for the generator. WGAN replaces JS with continuous Wasserstein-1 (Earth Mover's) distance using a 1-Lipschitz critic enforced via gradient penalty ($\mathbb{E}[(\|\nabla_{\hat{x}} D(\hat{x})\|_2 - 1)^2]$), giving smooth gradients everywhere.
<br>
🔗 <i>Related Lesson:</i> [Generative Adversarial Networks](08-generative/02-gans.md)
</details>

<details>
<summary><b>Q31: How does Classifier-Free Guidance (CFG) work in Diffusion, and why does Rectified Flow Matching sample faster?</b></summary>
<br>
<b>Answer:</b> <b>CFG</b> trains one diffusion model with random condition dropout so it learns both conditional $\epsilon_\theta(x_t, c)$ and unconditional $\epsilon_\theta(x_t, \emptyset)$ noise, extrapolating at inference via $\epsilon_\theta(x_t, \emptyset) + w(\epsilon_\theta(x_t, c) - \epsilon_\theta(x_t, \emptyset))$ ($w > 1$) to sharpen prompt adherence at the cost of diversity. <b>Rectified Flow Matching</b> regresses straight linear ODE velocities $(x_1 - x_0)$ along $x_t = (1-t)x_0 + t x_1$, cutting sampling from 50+ steps down to 10–25 steps.
<br>
🔗 <i>Related Lesson:</i> [Diffusion Models & Flow Matching](08-generative/03-diffusion-and-flow-matching.md)
</details>

<details>
<summary><b>Q32: Compare UCB1 vs. Thompson Sampling for contextual/multi-armed bandits.</b></summary>
<br>
<b>Answer:</b> <b>UCB1</b> is deterministic—it picks the arm with the highest upper confidence bound $\hat{\mu}_a + \sqrt{\frac{2 \ln t}{n_a}}$, which is easy to audit but vulnerable to batch/delayed feedback where deterministic choices repeat the same arm before updates land. <b>Thompson Sampling</b> samples parameters from each arm's posterior (e.g., Beta-Bernoulli) and picks the best sample, naturally randomizing under delayed batch logs and matching asymptotic regret bounds.
<br>
🔗 <i>Related Lesson:</i> [Bandits & Exploration](09-reinforcement-learning/02-bandits-and-exploration.md)
</details>

<details>
<summary><b>Q33: What is the "Deadly Triad" in RL, and how does Double DQN fix Q-learning overestimation bias?</b></summary>
<br>
<b>Answer:</b> Combining (1) function approximation, (2) bootstrapping (TD), and (3) off-policy updates can cause Q-values to diverge unboundedly (the <b>Deadly Triad</b>). Vanilla DQN also overestimates values because $\max_{a'} Q(s', a')$ uses the same noisy network to both *select* and *evaluate* the greedy action. <b>Double DQN</b> decouples them: online network $\theta$ selects $a^* = \arg\max_a Q_\theta(s', a)$, while slow target network $\theta^-$ evaluates $Q_{\theta^-}(s', a^*)$.
<br>
🔗 <i>Related Lesson:</i> [Value-Based Methods — TD Learning, Q-Learning & DQN](09-reinforcement-learning/03-value-based-methods.md)
</details>

<details>
<summary><b>Q34: Compare PPO vs. GRPO vs. Offline RL (CQL/IQL) when rewards are sparse or simulators are unavailable.</b></summary>
<br>
<b>Answer:</b> <b>PPO</b> clips policy ratios $r_t(\theta) \in [1-\epsilon, 1+\epsilon]$ using GAE advantages from a learned critic network, ensuring stable on-policy updates. <b>GRPO</b> eliminates the critic network by sampling $G$ rollouts per prompt and normalizing rewards within the group—saving ~50% RL memory for reasoning LLMs. Without a simulator, standard off-policy RL diverges on out-of-distribution (OOD) actions; <b>Offline RL</b> (CQL penalizes OOD Q-values; IQL uses expectile regression) keeps policies inside the logged dataset support.
<br>
🔗 <i>Related Lesson:</i> [Policy Gradient Methods](09-reinforcement-learning/04-policy-gradient-methods.md) · [Advanced & Deep RL](09-reinforcement-learning/05-advanced-and-deep-rl.md)
</details>

---

## Domain 5: Systems, Production ML, Responsible AI & System Design (`10`–`13`)

<details>
<summary><b>Q35: Why does Knowledge Distillation use soft teacher logits with temperature $T > 1$ instead of hard labels alone?</b></summary>
<br>
<b>Answer:</b> Hard one-hot labels carry zero information about class similarity ("dark knowledge"—for example, an image of a `3` looks somewhat like an `8`, not a `0`). Raising softmax temperature $T > 1$ softens teacher logits to expose relative probabilities across incorrect classes; scaling the KL distillation loss by $T^2$ preserves gradient magnitude relative to the hard cross-entropy term.
<br>
🔗 <i>Related Lesson:</i> [Model Compression and Knowledge Distillation](10-systems-and-scale/01-model-compression-and-distillation.md)
</details>

<details>
<summary><b>Q36: Compare Affine vs. Symmetric INT8 Quantization and PTQ vs. QAT.</b></summary>
<br>
<b>Answer:</b> <b>Symmetric quantization</b> sets zero-point $z = 0$ ($q = \text{clip}(\text{round}(x/s))$), eliminating zero-point cross-terms in fast INT8 matrix multiplications (ideal for weights). <b>Affine quantization</b> learns $(s, z)$ to tightly utilize all 256 bins on asymmetric activations (like ReLU outputs). <b>PTQ</b> calibrates scales post-training with zero retraining; <b>QAT</b> inserts fake-quantize nodes with Straight-Through Estimator (STE) gradients during fine-tuning to recover accuracy at INT4/INT8.
<br>
🔗 <i>Related Lesson:</i> [Quantization and Pruning](10-systems-and-scale/02-quantization-and-pruning.md)
</details>

<details>
<summary><b>Q37: How do DDP, ZeRO-1, ZeRO-2, and ZeRO-3 (FSDP) trade memory per GPU against inter-GPU communication?</b></summary>
<br>
<b>Answer:</b> Mixed-precision AdamW needs $16\Psi$ bytes ($2\Psi$ weights, $2\Psi$ grads, $12\Psi$ FP32 master+m+v). <b>DDP</b> replicates all $16\Psi$ on every GPU and runs $2\Psi$ AllReduce on grads. <b>ZeRO-1</b> shards optimizer states ($12\Psi/N$); <b>ZeRO-2</b> adds gradient sharding; <b>ZeRO-3 / FSDP</b> shards weights, grads, and optimizer states ($16\Psi/N$ per GPU) by AllGathering layer weights on the fly during forward/backward ($1.5\times$ communication volume vs. DDP).
<br>
🔗 <i>Related Lesson:</i> [Distributed Training and Serving Reliability](10-systems-and-scale/04-distributed-training-and-reliability.md)
</details>

<details>
<summary><b>Q38: Contrast Shadow, Canary, Blue-Green, and A/B deployments—when does each fail?</b></summary>
<br>
<b>Answer:</b> <b>Shadow</b> mirrors live traffic for latency/skew checks without affecting users (cannot measure user reaction/CTR); <b>Canary</b> shifts 1%–5% real traffic with automated SLO rollbacks (catches serving/KPI regressions early, but small traffic lacks power for subtle lifts); <b>Blue-Green</b> swaps 100% traffic instantaneously for zero-downtime rollback (doubled peak capacity cost); <b>A/B</b> measures true causal business lift at pre-calculated sample power.
<br>
🔗 <i>Related Lesson:</i> [Deployment Patterns and Rollout Safety](11-production-ml/02-deployment-patterns.md)
</details>

<details>
<summary><b>Q39: How do you prevent train-serve skew in a Feature Store, and why must PSI bins be locked to the baseline reference?</b></summary>
<br>
<b>Answer:</b> Materialize online Redis/DynamoDB values from the exact same feature transformations used to write offline Parquet/Iceberg snapshots, and enforce `ASOF` point-in-time joins offline. When monitoring drift with <b>PSI</b> ($\sum (A_b - E_b)\ln(A_b/E_b)$), always lock bin edges to the training baseline (with Laplace smoothing for empty bins); recomputing quantile bins per window hides mean/scale shifts completely.
<br>
🔗 <i>Related Lesson:</i> [Feature Store Architecture](11-production-ml/06-feature-store-architecture.md) · [Model Governance](11-production-ml/03-model-governance.md)
</details>

<details>
<summary><b>Q40: A scoring service returns `200 OK` within SLA, yet conversion or fraud capture drops 15%. Walk through the 4-step triage.</b></summary>
<br>
<b>Answer:</b> (1) Audit upstream schema contracts, null rates, and streaming watermark freshness (`TTL` expirations); (2) Replay raw production payload logs through the offline feature pipeline to detect <b>train-serve skew</b>; (3) Check reference-locked feature and prediction-score <b>PSI</b> ($\ge 0.25$ indicates covariate shift); (4) Inspect delayed ground truth slices for <b>concept drift</b> ($P(Y|X)$ changed) or feedback-loop bias.
<br>
🔗 <i>Related Lesson:</i> [Production ML Diagnosis Playbook](11-production-ml/09-production-diagnosis-playbook.md)
</details>

<details>
<summary><b>Q41: State the Fairness Impossibility Theorem (Chouldechova / Kleinberg) and its practical consequence.</b></summary>
<br>
<b>Answer:</b> Whenever base rates differ across protected groups ($P(Y=1|G=0) \ne P(Y=1|G=1)$) and the predictor is imperfect, a model cannot simultaneously satisfy **Calibration** (equal $P(Y=1|\hat{p}, G)$), **Balance for the Positive Class** (equal TPR), and **Balance for the Negative Class** (equal FPR). Teams must explicitly pick the fairness criterion aligned with downstream harm (e.g., equal FNR in clinical triage vs. calibrated risk scores in lending).
<br>
🔗 <i>Related Lesson:</i> [Privacy and Fairness in Machine Learning](12-responsible-ai/01-privacy-and-fairness.md)
</details>

<details>
<summary><b>Q42: Why do two-stage retrieval + ranking architectures dominate large-scale search, feed, and RecSys designs?</b></summary>
<br>
<b>Answer:</b> Scoring $10^7\text{–}10^8$ items with a heavy multi-task DCN/Transformer ranker at 50–100 ms SLA is computationally impossible. Splitting into **Stage 1 Retrieval** (Two-Tower ANN + lexical BM25 returning ~500 candidates in &lt;15 ms) $\rightarrow$ **Stage 2 Heavy Ranker** (rich user-item cross features + multi-task predictions) $\rightarrow$ **Stage 3 Business/Diversity Re-ranker** balances recall, expressive interaction modeling, and strict P99 latency.
<br>
🔗 <i>Related Lesson:</i> [ML Engineering & Production Design Patterns](13-system-design/02-ml-engineering-and-patterns.md) · [End-to-End Recommendation System](13-system-design/cases/11-recommendation-system.md)
</details>

<details>
<summary><b>Q43: Why must Ad CTR prediction models output calibrated probabilities rather than merely high ROC-AUC rankings?</b></summary>
<br>
<b>Answer:</b> Downstream ad auctions compute expected value $\text{eCPM} = p(\text{click}) \times \text{bid}$ (or $\text{pCTR} \times \text{pCVR} \times \text{value}$). AUC is rank-invariant—multiplying all probabilities by $2\times$ leaves AUC unchanged while causing systematic overbidding and budget exhaustion. Always calibrate on holdout logs (logistic recalibration / isotonic) and monitor predicted-over-observed ratio (`P/O = sum(p_hat) / sum(y)`).
<br>
🔗 <i>Related Lesson:</i> [Ad Click-Through Rate (CTR) Prediction](13-system-design/cases/01-ad-ctr-prediction.md)
</details>

<details>
<summary><b>Q44: How do you handle 30-to-90-day chargeback label delay in real-time payment fraud detection?</b></summary>
<br>
<b>Answer:</b> Recent transactions lacking chargebacks are *right-censored*, not guaranteed non-fraud. Naive negative labeling leaks false negatives into recent training windows. Fix with maturity-window filtering (wait $W$ days before finalizing negatives), importance/delay weighting, dual-speed models (fast rule/anomaly layer + calibrated GBDT), and human-in-the-loop review queues for borderline risk scores.
<br>
🔗 <i>Related Lesson:</i> [Real-Time Payment Fraud Detection](13-system-design/cases/05-fraud-detection.md)
</details>

<details>
<summary><b>Q45: Why does Two-Tower retrieval suffer popularity bias with in-batch negatives, and how does Log-Q correction fix it?</b></summary>
<br>
<b>Answer:</b> Sampling negatives uniformly from the batch exposes popular items far more often as negatives, overly penalizing their logits unless corrected. Subtracting $\log Q(j)$ from the dot-product score ($\text{logit}(u, i) = \langle e_u, e_i \rangle - \log Q(i)$, where $Q(i)$ is item $i$'s sampling probability) yields an unbiased softmax gradient over the true full catalog.
<br>
🔗 <i>Related Lesson:</i> [End-to-End Recommendation System](13-system-design/cases/11-recommendation-system.md)
</details>
