---
module: "ML Overview"
topic: "Cheatsheet"
subtopic: "Core Formulas, Numerical Defaults, Complexity Sizing & Decision Matrices"
prerequisites: []
difficulty: "intermediate"
tags: ["cheatsheet", "formulas", "defaults", "ml", "interview-prep"]
status: "unread"
---

# ML Engineering Cheatsheet: Formulas, Defaults & Decision Matrices

High-density 1-page reference across classical ML, deep learning, evaluation, experimentation, and production systems. For LLM/RAG/vLLM specifics, see [`../ai-engineering/CHEATSHEET.md`](../ai-engineering/CHEATSHEET.md).

---

## 1. Core Math, Estimation, Calibration & Experimentation Formulas

- **OLS & Ridge MAP Closed Form:**
  $$\hat{w}_{\text{OLS}} = (X^T X)^{-1} X^T y, \qquad \hat{w}_{\text{Ridge}} = (X^T X + \lambda I)^{-1} X^T y$$
  *(Ridge corresponds to a zero-mean Gaussian weight prior $w \sim \mathcal{N}(0, \tau^2 I)$ with $\lambda = \sigma^2 / \tau^2$; Lasso corresponds to a Laplace prior.)*
- **Logistic Regression, Log-Odds & Stable Softmax:**
  $$\sigma(z) = \frac{1}{1 + e^{-z}}, \qquad \mathcal{L}_{\text{BCE}} = -\frac{1}{N}\sum_{i=1}^N \big[y_i \log p_i + (1-y_i)\log(1-p_i)\big], \qquad \text{softmax}(z)_k = \frac{e^{z_k - m}}{\sum_j e^{z_j - m}},\; m = \max_j z_j$$
- **Bias–Variance Decomposition (Squared Error):**
  $$\mathbb{E}\big[(y - \hat{f}(x))^2\big] = \big(\text{Bias}[\hat{f}(x)]\big)^2 + \text{Var}[\hat{f}(x)] + \sigma_\epsilon^2$$
- **Information Theory (Entropy, Cross-Entropy, KL):**
  $$H(P, Q) = H(P) + D_{\text{KL}}(P \parallel Q) = -\sum_x P(x)\log Q(x), \qquad D_{\text{KL}}(P \parallel Q) = \sum_x P(x)\log\frac{P(x)}{Q(x)} \ge 0$$
- **GBDT Second-Order Leaf Split Gain (XGBoost / LightGBM):**
  $$\text{Gain} = \frac{1}{2}\left[\frac{G_L^2}{H_L + \lambda} + \frac{G_R^2}{H_R + \lambda} - \frac{(G_L + G_R)^2}{H_L + H_R + \lambda}\right] - \gamma, \qquad w_j^* = -\frac{G_j}{H_j + \lambda}$$
- **Calibration & Split Conformal Prediction:**
  - *Temperature Scaling:* $\hat{p} = \text{softmax}(z / T)$ ($T > 0$ preserves argmax accuracy while lowering ECE/NLL).
  - *Split Conformal Quantile:* $\hat{q} = \text{Quantile}\!\left(\{s_i\}_{i=1}^n,\; \frac{\lceil (n+1)(1-\alpha) \rceil}{n}\right) \implies \mathbb{P}(Y_{\text{test}} \in C(X_{\text{test}})) \ge 1 - \alpha$.
- **A/B Experimentation (MDE, CUPED, PSI):**
  - *Two-Sample Size (approx.):* $n \approx \frac{2(z_{1-\alpha/2} + z_{1-\beta})^2 \sigma^2}{\Delta^2}$ (for $\alpha=0.05$, power $0.80$: $2(1.96 + 0.84)^2 \approx 15.7 \cdot \sigma^2 / \Delta^2$ per arm).
  - *CUPED Variance Reduction:* $Y_i^{\text{cuped}} = Y_i - \theta(X_i - \bar{X})$, $\theta = \frac{\text{Cov}(Y,X)}{\text{Var}(X)}$, shrinking variance by $(1 - \rho^2)$.
  - *Population Stability Index:* $\text{PSI} = \sum_{b=1}^B (A_b - E_b)\ln(A_b / E_b)$ (reference bins locked at baseline + Laplace smoothing).

*References:* [Core ML Derivations](01-math-foundations/06-core-ml-derivations.md) · [Ensemble Methods](03-classical-ml/04-ensemble-methods.md) · [Calibration & Conformal](04-evaluation/04-calibration-and-uncertainty.md) · [A/B Testing & CUPED](04-evaluation/06-ab-testing-experimentation.md)

---

## 2. Deep Learning, Attention, Generative & RL Invariants

- **Weight Initialization Variance Preservation:**
  - *Xavier / Glorot (tanh/linear):* $\text{Var}(W) = \frac{2}{n_{\text{in}} + n_{\text{out}}}$.
  - *Kaiming / He (ReLU/SiLU):* $\text{Var}(W) = \frac{2}{n_{\text{in}}}$ (factor of $2$ compensates for zeroing half the pre-activations).
  - *Residual Output Projection Scaling:* scale residual branch final weights by $1/\sqrt{2 N_{\text{layers}}}$.
- **Normalization Comparison:**
  - *BatchNorm:* normalizes across $(N, H, W)$ per channel $C$; uses running EMA mean/var in `eval()` (breaks at tiny batch sizes or train/serve batch drift).
  - *LayerNorm / RMSNorm:* normalizes across feature dim $D$ per token/sample (batch-size independent); RMSNorm drops mean subtraction ($\tilde{x} = \frac{x}{\sqrt{\text{mean}(x^2) + \epsilon}} \odot \gamma$).
- **AdamW & Mixed Precision (AMP):**
  $$m_t = \beta_1 m_{t-1} + (1-\beta_1)g_t,\quad v_t = \beta_2 v_{t-1} + (1-\beta_2)g_t^2,\quad \theta_t = \theta_{t-1} - \eta\!\left(\frac{\hat{m}_t}{\sqrt{\hat{v}_t}+\epsilon} + \lambda\theta_{t-1}\right)$$
  - *AMP Rule:* Prefer `torch.bfloat16` on Ampere+ GPUs (same exponent range as FP32, no `GradScaler` needed); use `GradScaler` strictly with `float16` to prevent gradient underflow.
- **Scaled Dot-Product Attention & KV-Cache Footprint:**
  $$\text{Attention}(Q,K,V) = \text{softmax}\!\left(\frac{QK^T}{\sqrt{d_k}}\right)V, \qquad \text{KV Bytes/Req} = 2 \cdot L \cdot n_{\text{kv}} \cdot d_{\text{head}} \cdot b_{\text{kv}} \cdot S$$
- **VAE ELBO & Flow Matching:**
  - *VAE ELBO:* $\mathcal{L}_{\text{ELBO}} = \mathbb{E}_{q_\phi(z|x)}[\log p_\theta(x|z)] - D_{\text{KL}}\big(q_\phi(z|x) \parallel p(z)\big)$.
  - *Rectified Flow Matching:* $x_t = (1-t)x_0 + t x_1$, regress velocity $v_\theta(x_t, t)$ onto $(x_1 - x_0)$ via MSE.
- **Bellman Optimality & PPO / GRPO:**
  - *Bellman Optimality:* $Q^*(s,a) = \mathbb{E}\big[R_{t+1} + \gamma \max_{a'} Q^*(S_{t+1}, a') \mid S_t=s, A_t=a\big]$.
  - *PPO Clipped Surrogate:* $L^{\text{CLIP}}(\theta) = \mathbb{E}_t\big[\min(r_t(\theta)\hat{A}_t,\; \text{clip}(r_t(\theta), 1-\epsilon, 1+\epsilon)\hat{A}_t)\big]$ (GRPO replaces the learned critic baseline with group-normalized rewards across $G$ rollouts).

*References:* [Weight Init](05-deep-learning-core/03-weight-initialization.md) · [Optimisers & AMP](05-deep-learning-core/06-optimisers.md) · [Normalization](05-deep-learning-core/07-normalization.md) · [Attention Bridge](06-architectures/03-attention-and-transformers-bridge.md) · [VAEs](08-generative/01-autoencoders-and-vaes.md) · [Diffusion & Flow](08-generative/03-diffusion-and-flow-matching.md) · [Policy Gradients](09-reinforcement-learning/04-policy-gradient-methods.md)

---

## 3. Complexity & Memory Sizing Reference

### Algorithm Time & Inference Complexity ($N$ rows, $d$ features, $k$ clusters/neighbors, $T$ trees/tokens)

| Algorithm | Training Time | Inference Time | Key Scaling Bottleneck |
|---|---|---|---|
| **OLS / Ridge** | $O(N d^2 + d^3)$ exact / $O(E N d)$ GD | $O(d)$ | $d \gg 10^4$ breaks $(X^TX)^{-1}$; use CG/SGD |
| **k-NN (Brute / HNSW)** | $O(1)$ / $O(N \log N \cdot M)$ | $O(N d)$ / $O(d \log N)$ | Curse of dimensionality above $d \sim 50\text{–}100$ without ANN |
| **Kernel SVM (RBF)** | $O(N^2 d)$ to $O(N^3 d)$ | $O(N_{\text{sv}} d)$ | Unusable above $N \sim 10^5$; switch to linear/GBDT |
| **Decision Tree / GBDT** | $O(T \cdot \text{depth} \cdot N d)$ (hist: $O(T \cdot \text{bins} \cdot N d)$) | $O(T \cdot \text{depth})$ | Binning & feature count; sub-millisecond CPU inference |
| **K-Means (Lloyd's)** | $O(I \cdot N k d)$ | $O(k d)$ | Sensitive to scale & non-spherical clusters |
| **PCA (Truncated SVD)** | $O(\min(N d^2, N^2 d))$ or $O(N d k)$ | $O(d k)$ | Linear subspace only; sensitive to outliers |
| **Self-Attention** | $O(T^2 d + T d^2)$ per layer | $O(T d)$ per decode step (KV-cached) | Quadratic prefill FLOPs; HBM-bandwidth-bound decode |

### Training Memory & Distributed Parallelism Sizing

- **Mixed-Precision AdamW Memory (per parameter $\Psi$):** Weights FP16/BF16 ($2\Psi$) + Gradients FP16/BF16 ($2\Psi$) + Optimizer Master Weights FP32 ($4\Psi$) + Adam $m, v$ FP32 ($8\Psi$) $= \mathbf{16\Psi}$ bytes (e.g., a 7B model needs $\approx 112\text{ GB}$ just for states before activations).
- **Distributed Sharding:**
  - *DDP:* Replicates all $16\Psi$ on every GPU; AllReduces gradients ($2\Psi$).
  - *ZeRO-1 / ZeRO-2 / ZeRO-3 (FSDP):* Shards optimizer states ($4\Psi + 8\Psi / N_{\text{gpu}}$), then gradients, then weights across $N_{\text{gpu}}$ at the cost of extra AllGather/ReduceScatter traffic.
- **INT8 Quantization:** Symmetric ($z=0$, centered weights) avoids zero-point cross-terms in GEMMs; Affine/Asymmetric ($s, z$) tightly bounds skewed post-ReLU activations.

*References:* [Quantization & Pruning](10-systems-and-scale/02-quantization-and-pruning.md) · [Distributed Training](10-systems-and-scale/04-distributed-training-and-reliability.md) · [ML System Design Math](13-system-design/01-ml-system-design-framework.md)

---

## 4. Numerical Defaults & Operational Guardrails

| Domain | Parameter / Metric | Production Default / Threshold |
|---|---|---|
| **DL Optimization** | AdamW LR / Weight Decay | `3e-4` (small/medium nets), `1e-5`–`5e-5` (pretrained fine-tune); `wd=0.01`–`0.1`; grad clip `1.0` |
| **LR Schedule** | Warmup + Cosine Decay | Linear warmup over `5%`–`10%` of steps, cosine decay to `0.1 * lr_max` |
| **GBDT (XGB/LGBM)** | Depth, LR, Subsample | `max_depth=4`–`8` (`num_leaves=31`–`63`), `lr=0.03`–`0.1`, `subsample=0.8`, `colsample=0.8`, early stop `50` rounds |
| **Regularization** | Dropout | `0.1`–`0.3` in Transformer/MLP hidden layers; `0.0` with heavy BatchNorm or tiny capacity |
| **Calibration** | ECE (15-bin) | Target `< 0.02` before feeding probabilities into expected-value bidding or triage thresholds |
| **Drift (PSI)** | Covariate / Score Shift | `< 0.10` (stable) · `0.10`–`0.25` (investigate) · `>= 0.25` (major drift / retrain trigger) |
| **A/B Testing** | SRM Gate & FDR | Chi-square SRM gate at $p < 10^{-4}$; Benjamini-Hochberg FDR at $q = 0.05$ for multi-metric suites |

---

## 5. Loss, Metric, CV & Regularization Decision Matrices

### Loss & Evaluation Metric Selection

| Task & Data Regime | Primary Training Loss | Primary Offline Metric | Avoid / Trap |
|---|---|---|---|
| **Balanced Classification** | Binary / Categorical Cross-Entropy | ROC-AUC + Log-Loss | Raw accuracy without base-rate context |
| **Severe Imbalance (1:100+)** | Weighted BCE / Focal Loss ($\gamma=2$) | **PR-AUC** + Cost-Weighted $F_\beta$ | ROC-AUC (inflated by massive TN count) |
| **Regression (Gaussian / Outlier)** | MSE / **Huber ($\delta$) or MAE** | RMSE (Gaussian) / **MAE & P95 Err** (heavy tail) | $R^2$ alone across differing target variances |
| **Asymmetric Business Error** | Pinball / Quantile Loss ($\tau$) | Quantile Pinball + Expected Dollar Cost | Symmetric MSE when under-prediction costs $5\times$ more |
| **Search & Ranking** | Pairwise (BPR/RankNet) / Listwise (LambdaMART) | **nDCG@k** & MRR | Pointwise MSE ignoring relative candidate order |

### Cross-Validation & Splitting Strategy

| Data Structure | Required Split | Why Standard K-Fold Fails |
|---|---|---|
| **IID Tabular** | `StratifiedKFold` | Preserves class ratios per fold |
| **Multiple Rows per User/Session/Patient** | `StratifiedGroupKFold` | Prevents entity leakage across train and validation folds |
| **Temporal / Forecasting / Fraud** | Walk-Forward `TimeSeriesSplit` + **Purge/Embargo** | Prevents future leakage and overlapping rolling-window label leakage |
| **Small $N$ + Heavy HPO** | **Nested CV** (outer eval, inner HPO) | Prevents optimistic hyperparameter selection bias |

*References:* [Metrics](04-evaluation/01-classification-regression-ranking-metrics.md) · [Cross-Validation](04-evaluation/03-cross-validation.md) · [Imbalanced Data](02-data/06-imbalanced-data.md)

---

## 6. Production Checklists & Red-Flag Traps

- **Pipeline Isolation Invariant:** Fit every scaler, imputer, PCA, SMOTE, and out-of-fold target encoder **strictly inside** each training fold via `ColumnTransformer` / `Pipeline` ([EDA & Preprocessing](02-data/02-eda-cleaning-and-preprocessing.md), [Feature Engineering & Leakage](02-data/03-feature-engineering-and-leakage.md)).
- **Point-in-Time Parity:** Training joins must use `ASOF` (`feature_ts <= label_ts`) and match online feature store windowing/null semantics ([Data Engineering](02-data/07-data-engineering.md), [Feature Store Architecture](11-production-ml/06-feature-store-architecture.md)).
- **Canary & Rollout Safety:** Shadow deploy $\rightarrow$ 1%–5% canary with debounced SLO rollbacks $\rightarrow$ A/B test gated by SRM check before full promotion ([Deployment Patterns](11-production-ml/02-deployment-patterns.md)).
- **Silent `200 OK` Failure Triage:** When business KPIs drop with healthy HTTP latency, inspect **schema/null spikes $\rightarrow$ train-serve skew $\rightarrow$ reference-locked PSI $\rightarrow$ delayed-label concept drift** ([Production Diagnosis Playbook](11-production-ml/09-production-diagnosis-playbook.md)).
- **Live Coding Skeletons:** Review [`practical/sklearn_cheatsheet.md`](practical/sklearn_cheatsheet.md) and [`practical/pytorch_cheatsheet.md`](practical/pytorch_cheatsheet.md) before timed coding rounds.
