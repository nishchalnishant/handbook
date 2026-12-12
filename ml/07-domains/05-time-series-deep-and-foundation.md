---
module: "07 — Domains"
topic: "Time Series: Deep and Foundation Models"
subtopic: "TCN, N-BEATS/N-HiTS, Temporal Fusion Transformer, Pinball Loss Trace, PatchTST vs. iTransformer, Chronos/TimesFM, MinT Reconciliation, and Conformal Intervals"
prerequisites: ["04-time-series-classical-and-features.md", "../06-architectures/02-rnn-lstm-gru.md", "../06-architectures/03-attention-and-transformers-bridge.md"]
difficulty: "advanced"
tags: ["time-series", "nbeats", "nhits", "tft", "patchtst", "chronos", "timesfm", "quantile-loss", "conformal-prediction", "reconciliation"]
status: "unread"
---
# Time Series: Deep and Foundation Models

```mermaid
flowchart LR
    CTX["Raw Multi-Horizon Context (B, M, L)"] --> REVIN["RevIN Instance Norm (Zero Mean, Unit Var)"]
    REVIN --> ARCH{"Deep / Foundation Family"}
    ARCH -->|"Causal Conv"| TCN["Dilated Causal TCN (RF = 1 + (K-1)*sum d_l)"]
    ARCH -->|"Residual Basis MLPs"| NHITS["N-BEATS / N-HiTS (Multi-Rate Stacks)"]
    ARCH -->|"Mixed Covariates + Quantiles"| TFT["Temporal Fusion Transformer (VSN + GRN + MHA)"]
    ARCH -->|"Patched Attention"| PTST["PatchTST (Channel-Indep) / iTransformer"]
    ARCH -->|"Zero-Shot Pretrained"| FM["Chronos / TimesFM / Moirai"]
    TFT --> RECON["MinT Hierarchical Reconciliation & Conformal ACI"]
    PTST --> RECON
    FM --> RECON
```

## 1. The Problem & Intuition

Classical models (SARIMA, ETS) treat every series as an island, while GBDTs require manual lag engineering and struggle with cold-start items or hundreds of raw multi-horizon steps. Neural forecasters—**TCNs**, **N-BEATS/N-HiTS**, **Temporal Fusion Transformers (TFT)**, and **PatchTST/iTransformer**—learn global representations across thousands of series simultaneously, natively outputting multi-step horizons and calibrated quantile intervals in one pass.

Yet early "Time-Series Transformers" (Informer, Autoformer) hit an embarrassing reality check: Zeng et al. (2023) proved a simple linear layer (**DLinear**) beat them on standard ETT benchmarks because single-timestep tokens carry almost no semantic meaning and quadratic attention overfit noise! Modern neural and foundation forecasters (**PatchTST**, **Chronos**, **TimesFM**, **Moirai**) succeeded by fixing three fundamentals: **instance scale normalization (RevIN)**, **patching subseries into tokens**, and **probabilistic/conformal uncertainty** paired with **hierarchical reconciliation**.

---

## 2. First-Principles Mechanics

### Causal TCNs, Seq2Seq LSTMs, and RevIN Normalization

- **TCN (Temporal Convolutional Network):** Replaces sequential RNN loops with left-padded causal 1D convolutions ($y_t$ depends only on $x_{\le t}$). Exponentially increasing dilations $d_l = 1, 2, 4, \dots, 2^{L-1}$ expand the receptive field without depth explosion: $\text{RF} = 1 + (K - 1) \sum_{l=0}^{L-1} d_l$. Parallelizes across all timesteps during training, though RF is fixed at design time.
- **Seq2Seq LSTM & Exposure Bias:** Encodes context into $(h, c)$ and decodes $H$ steps autoregressively. Teacher forcing feeds ground truth during training, creating exposure bias at test time unless annealed or replaced by direct multi-horizon outputs.
- **RevIN (Reversible Instance Normalization):** Global models ingest series spanning $10^{-2}$ to $10^{7}$ units. RevIN normalizes each input window independently by its own mean $\mu_i$ and std $\sigma_i$ before the backbone and rescales predictions back ($\hat{y} \cdot \sigma_i + \mu_i$) at the output, eliminating cross-series scale shift.

### N-BEATS, N-HiTS, and Temporal Fusion Transformer (TFT)

- **N-BEATS (Oreshkin et al., 2020):** Pure stacked MLP blocks with residual **backcast** (reconstructing input $x_k$) and **forecast** projections: block $k+1$ receives only $x_k - \text{backcast}_k$, summing all block forecasts. Its interpretable mode projects onto explicit polynomial trend bases $[1, t, t^2]$ and Fourier seasonal bases. **N-HiTS (2022)** improves long-horizon speed and accuracy via **multi-rate hierarchical pooling** (coarse blocks model slow trend; fine blocks model rapid oscillations).
- **Temporal Fusion Transformer (TFT, Lim et al., 2021):** Engineered specifically for real-world heterogeneous enterprise forecasting where you simultaneously have **static metadata** (store ID), **past observed signals** (sales), and **known future covariates** (planned promotions, holidays):
  1. **Gated Residual Networks (GRN):** GLU gating skips nonlinearities whenever raw linear paths suffice.
  2. **Variable Selection Networks (VSN):** Softmax-weighted gating selects which covariates matter at each step, yielding built-in feature importance.
  3. **LSTM encoder-decoder + Interpretable Multi-Head Attention:** Captures local sequence state, then attends globally across long horizons while sharing $V$ across heads so attention weights stay interpretable.
  4. **Direct Multi-Quantile Output:** Outputs $P_{10}, P_{50}, P_{90}$ simultaneously via **Pinball (Quantile) Loss**—avoiding exposure bias entirely.

### PatchTST vs. iTransformer and Time-Series Foundation Models

| Architecture | Tokenization / Attention Axis | Channel Strategy | Complexity | Best Use Case |
|---|---|---|---|---|
| **Informer / Autoformer** | Single timestep; ProbSparse / FFT correlation | Channel-dependent | $O(L\log L)$ | Legacy baselines (often beaten by DLinear/PatchTST) |
| **PatchTST (2023)** | Groups $P$ consecutive steps into 1 patch token | **Channel-independent** (shared weights) | $O((L/P)^2)$ | Univariate & weakly correlated multivariate long horizons |
| **iTransformer (2024)** | Entire variate series becomes 1 token; attends across variables | **Channel-dependent** | $O(M^2 L)$ | Strongly coupled multivariate sensors / grids |
| **Chronos (Amazon)** | Quantizes scaled values into discrete vocab; T5 cross-entropy | Univariate zero-shot | Transformer | Cold-start series ($<50$ points), rich multi-modal distribution |
| **TimesFM (Google)** | Decoder-only patched input/output (200M params, 100B points) | Univariate zero-shot | Decoder | Fast zero-shot point/quantile forecasts on unseen domains |
| **Moirai (Salesforce)** | Multi-patch masked encoder with any-variate attention | Any-variate | Encoder | Arbitrary frequency & multivariate zero-shot forecasting |

**When foundation models win vs. lose:** Zero-shot foundation models shine on **cold start** (new SKUs with 14–60 points) and heterogeneous dashboards where training 10,000 bespoke models is impossible. When you have years of domain history and rich tabular covariates (pricing, weather, inventory), a tuned **LightGBM / TFT / PatchTST** still wins on accuracy and cost.

### Hierarchical Reconciliation (MinT) and Conformal Forecasting Intervals

- **Hierarchical Reconciliation (MinT):** Retail forecasts must add up: $\text{SKU}_1 + \text{SKU}_2 = \text{Region}_A$. Independent bottom-up sums amplify noise, while top-down disaggregation blurs local promo spikes. **MinT (Minimum Trace, Wickramasuriya et al., 2019)** combines base forecasts $\hat{\mathbf{y}}$ at all levels using summing matrix $S$ ($\mathbf{y} = S \mathbf{b}$) into coherent, minimum-variance unbiased reconciled forecasts:
  $$\tilde{\mathbf{y}} = S \left(S^\top W_h^{-1} S\right)^{-1} S^\top W_h^{-1} \hat{\mathbf{y}}$$
  where $W_h$ is the covariance matrix of $h$-step base forecast errors (shrunk diagonal/sample covariance).
- **Conformal Prediction & ACI:** Parametric Gaussian intervals fail under heavy tails or skewed demand. Split conformal prediction calibrates a distribution-free residual quantile $\hat{q}_{1-\alpha}$ on a held-out calibration window so $[\hat{y} - \hat{q}, \hat{y} + \hat{q}]$ achieves empirical coverage $1-\alpha$. Because temporal drift violates i.i.d. exchangeability, **Adaptive Conformal Inference (ACI)** updates the target quantile step-by-step ($\alpha_{t+1} = \alpha_t + \gamma(\alpha - \text{err}_t)$), tightening or widening bands automatically as regime volatility changes. Also evaluate full predictive distributions with **CRPS** ($\int (F(x) - \mathbb{1}[x \ge y])^2 dx$).

---

## 3. Worked Numerical / Trace Example

### Part A: Quantile (Pinball) Loss Trace

For quantile $q \in (0, 1)$, actual $y$, and predicted quantile $\hat{y}_q$:

$$L_q(y, \hat{y}_q) = \max\!\Big(q(y - \hat{y}_q),\; (q - 1)(y - \hat{y}_q)\Big)$$

Suppose true demand is $y = 120$, and a TFT head outputs quantiles $\hat{y}_{0.1} = 95$, $\hat{y}_{0.5} = 110$, and $\hat{y}_{0.9} = 125$:
1. **For $q = 0.1$** ($y - \hat{y}_{0.1} = +25 \ge 0$, under-prediction):
   $$L_{0.1} = 0.1 \times 25 = 2.50$$
   (Light penalty! The 10th percentile is *supposed* to sit below $y$ 90% of the time.)
2. **For $q = 0.5$** ($y - \hat{y}_{0.5} = +10 \ge 0$):
   $$L_{0.5} = 0.5 \times 10 = 5.00 \quad \text{(equals } 0.5 \cdot |y - \hat{y}|\text{, MAE/2)}$$
3. **For $q = 0.9$** ($y - \hat{y}_{0.9} = -5 < 0$, over-prediction):
   $$L_{0.9} = (0.9 - 1)(-5) = (-0.1)(-5) = 0.50$$
   Whereas if $\hat{y}_{0.9}$ had under-predicted at $100$ ($y - \hat{y}_{0.9} = +20$), $L_{0.9} = 0.9 \times 20 = 18.00$ ($9\times$ harsher penalty for under-predicting the 90th percentile!).
4. **Total mean Pinball loss:** $(2.50 + 5.00 + 0.50) / 3 = 2.67$.

### Part B: Split Conformal Interval & 2-Level Reconciliation Sketch

- **Conformal calibration:** Suppose a validation window yields 10 absolute residuals sorted ascending: `[1.2, 2.0, 2.5, 3.1, 4.0, 4.4, 5.1, 6.0, 7.2, 11.5]`. For target $80\%$ coverage ($\alpha = 0.2$), finite-sample conformal quantile index $\lceil (10 + 1)(1 - 0.2) \rceil = \lceil 8.8 \rceil = 9$ picks $\hat{q} = 7.2$. For a point forecast $\hat{y} = 100$, the distribution-free $80\%$ interval is $[92.8,\; 107.2]$.
- **Coherence check:** Suppose base forecasts predict Store A $= 42$, Store B $= 50$, and Total Region $= 100$ (incoherent by $+8$). Bottom-up keeps $42 + 50 = 92$ (discarding macro signal); top-down splits $100$ proportionally into $45.65 + 54.35$; **OLS/MinT reconciliation** with equal error variances ($W_h = I$) distributes the $+8$ discrepancy equally across the 3 nodes by solving $(S^\top S)^{-1} S^\top \hat{y}$ where $S = [[1,1],[1,0],[0,1]]$: Store A $= 44.67$, Store B $= 52.67$, Total $= 97.33$ ($44.67 + 52.67 = 97.33$, exact coherence with minimal L2 distortion!).

---

## 4. Minimal Production / Reference Pattern

```python
from __future__ import annotations

import numpy as np
import torch
import torch.nn as nn
import torch.nn.functional as F


class CausalConv1d(nn.Module):
    """Left-padded 1D convolution guaranteeing y_t depends strictly on x_<=t."""

    def __init__(self, in_channels: int, out_channels: int, kernel_size: int, dilation: int) -> None:
        super().__init__()
        self.left_pad = (kernel_size - 1) * dilation
        self.conv = nn.Conv1d(in_channels, out_channels, kernel_size, dilation=dilation)

    def forward(self, x: torch.Tensor) -> torch.Tensor:
        # x: (B, C, T)
        return self.conv(F.pad(x, (self.left_pad, 0)))


class RevIN(nn.Module):
    """Reversible Instance Normalization to handle multi-scale global series."""

    def __init__(self, eps: float = 1e-5) -> None:
        super().__init__()
        self.eps = eps

    def normalize(self, x: torch.Tensor) -> tuple[torch.Tensor, torch.Tensor, torch.Tensor]:
        # x: (B, T, C)
        mean = x.mean(dim=1, keepdim=True)
        std = torch.sqrt(x.var(dim=1, unbiased=False, keepdim=True) + self.eps)
        return (x - mean) / std, mean, std

    def denormalize(self, y: torch.Tensor, mean: torch.Tensor, std: torch.Tensor) -> torch.Tensor:
        return y * std + mean


def pinball_loss(y_true: torch.Tensor, y_pred: torch.Tensor, quantiles: list[float]) -> torch.Tensor:
    """y_true: (B, H), y_pred: (B, H, Q) -> scalar mean Pinball loss across horizons & quantiles."""
    q = torch.tensor(quantiles, device=y_pred.device, dtype=y_pred.dtype).view(1, 1, -1)
    err = y_true.unsqueeze(-1) - y_pred
    loss = torch.maximum(q * err, (q - 1.0) * err)
    return loss.mean()


def mint_reconcile(base_forecasts: np.ndarray, summing_matrix: np.ndarray, w_cov: np.ndarray) -> np.ndarray:
    """MinT optimal hierarchical reconciliation: y_tilde = S (S^T W^-1 S)^-1 S^T W^-1 y_hat."""
    w_inv_s = np.linalg.solve(w_cov, summing_matrix)
    proj = np.linalg.solve(summing_matrix.T @ w_inv_s, w_inv_s.T)
    return summing_matrix @ (proj @ base_forecasts)
```

---

## 5. Failure Modes, Tradeoffs & Reality

| Failure Mode | Symptom | Root Cause | Fix |
|---|---|---|---|
| **Quantile crossing ($P_{90} < P_{50}$)** | Upper confidence band dips below median forecast on noisy SKUs | Independently trained quantile heads without monotonicity constraint | Predict positive incremental deltas ($P_{50} + \text{softplus}(\Delta)$) or sort post-hoc |
| **Token quantization loss in Chronos** | Subtle 0.1% financial/sensor shifts become flat staircases | Coarse bin quantization maps small continuous changes to identical tokens | Use continuous patch models (PatchTST, TimesFM) or finer scaling |
| **Channel-dependence overfitting** | Multivariate Transformer beats PatchTST on train, loses by 20% on test | Attends to spurious cross-variable correlations that don't persist | Switch to **channel-independent** PatchTST unless causal coupling is verified |
| **RevIN shock amplification** | Sudden level jump at end of input window causes absurd forecast scale | RevIN divides by tiny window variance or recent transient spike | Use robust median/IQR scaling or damped trend-aware normalization |
| **Incoherent SKU vs. warehouse totals** | Store forecasts sum to 120K while regional finance forecast says 95K | Local models run independently across hierarchy levels | Apply **MinT reconciliation** with historical error covariance $W_h$ |

**What breaks first in practice:** Teams jump straight to a 200M-parameter Transformer or zero-shot foundation model before benchmarking **Seasonal Naive + LightGBM + DLinear**. On clean enterprise data with rich promotions and prices, LightGBM or N-HiTS often matches or beats complex attention models at $1/20\text{th}$ the GPU cost—and when probabilistic intervals are required for inventory safety stock, raw neural quantile outputs routinely suffer **under-coverage** (predicted 90% intervals cover only 72% empirically) unless calibrated post-hoc with **Adaptive Conformal Inference**.

---

## 6. Interview Angles

### [Easy] Why did PatchTST beat early Time-Series Transformers like Informer, and what does RevIN solve?

Informer treated single scalar timesteps ($y_t$) as tokens, forcing $O(L^2)$ attention over noisy raw points without local shape context—even simple linear baselines (DLinear) beat it. **PatchTST** groups $P$ consecutive steps into one patch token, shrinking sequence length to $L/P$ (cutting attention cost by $P^2\times$) while giving every token local slope/shape context, and applies **channel independence** to prevent overfitting spurious cross-variable noise. **RevIN** normalizes each window by its own instance mean and standard deviation before the network and reverses it afterward, letting one global model generalize across series ranging from $0.01$ to $10{,}000{,}000$.

**Cross-questions to expect:**
- *When does PatchTST's channel independence hurt?* -> When variables have strong, persistent causal coupling (e.g., power grid sensors or temperature driving load); **iTransformer** solves this by embedding each variable's series as a token and attending across variables.
- *When does RevIN fail?* -> Right after a sudden structural level shift where the recent input window's mean/std no longer reflects the forecast regime.

**Trap:** Explaining PatchTST's win solely as "longer context." Equally decisive is **channel independence as regularization** against noisy multivariate correlations.

### [Medium] Walk through the Temporal Fusion Transformer (TFT) architecture and explain how Pinball loss produces asymmetric uncertainty intervals.

TFT is built for multi-horizon tabular-temporal forecasting with mixed inputs: static entity metadata, past observed targets, and known future covariates (holidays, planned promos). It uses **Gated Residual Networks (GRN)** and **Variable Selection Networks (VSN)** to suppress irrelevant features cleanly, passes sequences through an LSTM encoder-decoder for local context, applies **interpretable multi-head attention** (shared $V$ weights) for long-range dependencies, and outputs multiple quantiles directly in one pass. Training minimizes **Pinball loss** $L_q(y, \hat{y}_q) = \max(q(y - \hat{y}_q), (q - 1)(y - \hat{y}_q))$: for $q=0.9$, under-predicting ($y > \hat{y}$) costs $0.9|e|$ while over-predicting costs only $0.1|e|$, pushing the optimal prediction to the 90th conditional percentile.

**Cross-questions to expect:**
- *Why use direct multi-quantile heads instead of 1-step autoregressive rollouts?* -> Direct outputs avoid exposure bias and enable simultaneous coverage across $P_{10}/P_{50}/P_{90}$ without sampling $100$ Monte Carlo trajectories.
- *What is quantile crossing and how do you fix it?* -> When noisy outputs produce $\hat{y}_{0.9} < \hat{y}_{0.5}$; fix via cumulative `softplus` parameterization or isotonic post-hoc sorting.

**Trap:** Saying TFT uses standard NLP self-attention from raw embeddings. TFT's VSN + LSTM + static enrichment layers are what make it handle heterogeneous known-future covariates cleanly.

### [Hard] Compare zero-shot foundation forecasters (Chronos/TimesFM), N-HiTS, and LightGBM for a retail hierarchy with cold-start SKUs, and explain how you ensure bottom-up coherence and guaranteed 90% coverage.

Use a **hybrid routing + reconciliation + conformal** stack: for **established SKUs** (>1 year history + promo/price covariates), **LightGBM or N-HiTS** dominates cost and accuracy; for **cold-start SKUs** (<60 days history), route to **TimesFM or Chronos** zero-shot to avoid overfitting tiny local samples. Because independent SKU and category forecasts won't sum cleanly, pass all base predictions through **MinT hierarchical reconciliation** ($\tilde{y} = S(S^\top W_h^{-1} S)^{-1} S^\top W_h^{-1} \hat{y}$) using shrunk empirical forecast error covariances $W_h$ so every store, region, and total aligns. Finally, wrap base/reconciled point predictions in **Adaptive Conformal Inference (ACI)** over rolling calibration residuals to guarantee empirical $90\%$ interval coverage even under demand drift.

**Cross-questions to expect:**
- *Why does standard split conformal prediction fail on time series, and how does ACI fix it?* -> Split conformal assumes exchangeable (i.i.d.) residuals; temporal autocorrelation and regime shifts break exchangeability, so ACI updates $\alpha_t$ online whenever empirical coverage drifts above or below $1-\alpha$.
- *Why prefer MinT over simple bottom-up summing?* -> Bottom-up ignores aggregate-level macro signals and accumulates high relative noise from noisy leaf SKUs; MinT optimally weights all hierarchy levels by inverse error variance.

**Trap:** Assuming a foundation model replaces feature engineering for promo-driven retail demand—univariate zero-shot models like base Chronos cannot see tomorrow's planned 40% discount unless covariates are fused downstream.

---

## 7. Takeaways & Connections

- **Modern neural forecasting won via inductive alignment:** RevIN (instance scaling), patching (PatchTST), multi-rate basis decomposition (N-BEATS/N-HiTS), and covariate gating (TFT).
- **Foundation forecasters (Chronos, TimesFM, Moirai)** excel at cold-start zero-shot series, while GBDTs/TFT remain hard to beat when rich exogenous covariates dominate.
- **Enterprise forecasting needs more than point accuracy:** pair **Pinball loss** with **ACI conformal intervals** for calibrated risk and **MinT reconciliation** for cross-level coherence.
- **Previous & next in this module:** [04 — Time Series: Classical & Features](04-time-series-classical-and-features.md) and [06 — Time Series: Anomaly Detection & Drift](06-time-series-anomaly-and-drift.md).
- **Related calibration & systems:** [04 — Calibration & Uncertainty](../04-evaluation/04-calibration-and-uncertainty.md) and [05 — Streaming ML Pipeline](../11-production-ml/04-real-time-and-streaming-ml.md).
