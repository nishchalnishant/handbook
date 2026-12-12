---
module: "03 — Classical ML"
topic: "When Classical ML Wins"
subtopic: "Tabular Inductive Bias, Sample Efficiency Bounds, Microsecond CPU Latency & Simulatability, Native Calibration, and GBDT + Neural Embedding Hybrids"
prerequisites:
  - "06-dimensionality-reduction.md"
difficulty: "intermediate"
tags:
  - "classical-ml"
  - "tabular-data"
  - "gbdt"
  - "inductive-bias"
  - "interpretability"
  - "hybrid-models"
status: "unread"
---
# When Classical ML Wins

```mermaid
flowchart LR
    SPEC["Problem Specification"] --> MOD{"Input Modality?"}
    MOD -->|"Raw Images / Audio / Unstructured Text"| DL["Pretrained Neural Backbone + Fine-Tuning"]
    MOD -->|"Structured Tabular"| N{"Sample Size n & Constraints?"}
    N -->|"n < 1k or Legally Simulatable"| LR["Logistic Regression / Ridge / Shallow Tree"]
    N -->|"1k <= n <= 500k or SLA < 5ms CPU"| GBDT["XGBoost / LightGBM / CatBoost + TreeSHAP"]
    MOD -->|"Mixed: Tabular + Text/Image Columns"| HYB["Frozen Pretrained Encoder + PCA -> GBDT"]
```

## 1. The Problem & Intuition

Every ML team eventually hits the same architectural debate: you have a 40-column tabular dataset—user tenure, debt-to-income ratio, merchant category, 30-day transaction velocity—and someone proposes replacing XGBoost with a Transformer or a 5-layer MLP.

Choosing deep learning here does not merely waste GPU budget; **it routinely produces worse accuracy**. Why? Because neural architectures win when their **inductive bias matches the data geometry**: convolutions exploit 2D pixel translation invariance, and attention exploits sequence/token structure. Tabular columns have **no spatial or sequential locality**: permuting columns changes nothing about the problem, target functions often have sharp threshold steps (`income < 40k`), and real CSVs carry uninformative noise columns. Gradient-boosted trees embrace irregular axis-aligned splits and ignore irrelevant features naturally, whereas smooth neural networks spend thousands of parameters approximating step boundaries across noisy coordinates.

## 2. First-Principles Mechanics

### Tabular Inductive Bias & Empirical Benchmarks

In a large-scale benchmark across 45 diverse tabular datasets (Grinsztajn et al., NeurIPS 2022), tuned tree-based ensembles (`XGBoost`, `Random Forest`, `HistGradientBoosting`) outperformed deep neural architectures (including tabular Transformers like `FT-Transformer` and `TabNet`) on roughly **90% of datasets**, driven by three structural causes:
1. **Irregular target functions:** Tabular decision boundaries often shift abruptly at policy thresholds (`credit_score >= 680`, `days_past_due > 30`). Decision trees fit sharp step functions in a single split; smooth MLPs require many stacked ReLU units to approximate discontinuities.
2. **Uninformative features:** Real feature tables routinely contain `30%`–`70%` weak or noisy columns. Trees evaluate split gain column-by-column (`colsample_bytree`), never routing capacity through useless features; MLPs are rotation-invariant and mix every column into dense first-layer matrix multiplications.
3. **Mixed feature scales & high-cardinality categoricals:** Trees are invariant to monotonic feature scaling and handle categorical thresholds directly (LightGBM optimal partitioning, CatBoost ordered target stats) without needing embedding lookup tables.

### Sample Efficiency & Capacity-to-Data Ratios

Generalization error scales inversely with sample count $n$ relative to effective model capacity ($O(\sqrt{d_{\text{eff}} / n})$). An MLP with `3` hidden layers of `256` units over `50` features carries `~145,000` continuous weights—at $n = 3{,}000$ rows, you have **nearly 50 weights per training row**, forcing heavy dropout/weight-decay tuning just to avoid memorizing noise.

| Sample Regime ($n$) | Strongest Default | Why It Wins |
|---|---|---|
| **$n < 1{,}000$** | Regularized Linear / Logistic / Linear SVM | Ultra-low parameter count ($d + 1$); strong $L_1/L_2$ bias control |
| **$1{,}000 \le n \le 100{,}000$** | Random Forest, CatBoost, LightGBM, XGBoost | Axis-aligned splits + bagging/shrinkage match tabular signal density |
| **$n > 500{,}000$** | GBDT vs. Tabular NN / Pretrained Transfer | Scaling laws let regularized neural nets compete; GBDT still faster to tune |
| **Small $n$ + Pretrained Backbone** | Fine-tuned Transformer / ResNet | Transfer learning borrows supervised representation from millions of prior examples |

### Regulatory Interpretability, Latency SLAs & Calibration

Beyond offline AUC, three production constraints tilt the decision decisively toward classical ML:
1. **Regulated explainability (GDPR Art. 22, FCRA, EU AI Act):** Under adverse-action rules, "the neural net scored `0.78`" fails compliance. Shallow trees (`depth <= 5`) are **human-simulatable**; Logistic Regression gives exact additive log-odds (`w_j * x_j`); and **TreeSHAP** computes exact game-theoretic Shapley attributions for GBDTs in $O(T L D^2)$ milliseconds—unlike **KernelSHAP** or **Integrated Gradients**, which are sampling/smoothness approximations on neural networks.
2. **Single-request CPU latency (`< 5` ms):** Logistic Regression executes a single dot product + sigmoid in `1`–`5` microseconds. Compiled GBDTs (`treelite` to C, or CatBoost's branchless symmetric table lookups) score single requests in `< 1` ms on CPU with zero GPU cold-start or batch-queueing delay. Neural networks only close this gap when requests can be batched (`batch_size >= 64`) on GPUs.
3. **Native calibration & composable imbalance levers:** Logistic Regression optimizes log-loss (a strictly proper scoring rule) and emits **natively calibrated probabilities** without post-hoc temperature scaling. Under `0.1%` class imbalance, GBDTs combine exact loss reweighting (`scale_pos_weight = n_neg / n_pos`), `CalibratedClassifierCV`, and PR-curve threshold tuning cleanly.

### The Hybrid Pattern: Pretrained Neural Embeddings + GBDT

Modern production tables rarely stay 100% numeric—fraud, e-commerce, and healthcare records mix structured KPIs (`account_age`, `tx_amount_ratio`) with rich unstructured fields (`item_description`, `merchant_name`, `clinical_notes`). Rather than abandoning GBDTs for an end-to-end multimodal Transformer or feeding `768`-dim embeddings raw into XGBoost:
1. Encode unstructured text/images once using a **frozen pretrained encoder** (e.g., sentence-transformer or ResNet).
2. Fit **PCA / TruncatedSVD** inside each CV fold to compress `768 -> 8–24` orthogonal dense components.
3. Concatenate those compressed semantic axes with domain-engineered tabular ratios (`tx_amount / user_30d_mean`) and train **LightGBM / CatBoost**.

Compressing the embedding prevents `768` neural columns from starving `15` critical tabular features during `colsample_bytree` feature subsampling.

## 3. Worked Numerical / Trace Example

Suppose we are building a real-time credit-underwriting classifier on **$n = 4{,}000$ rows**, **$d = 64$ tabular features**, and a **single-request CPU SLA of `5` ms**:
1. **Parameter-to-Sample Ratio Check:**
   - **3-Layer MLP (`64 -> 256 -> 256 -> 1`):**
     $$\text{Params} = (64 \cdot 256 + 256) + (256 \cdot 256 + 256) + (256 \cdot 1 + 1) = 16{,}640 + 65{,}792 + 257 = \mathbf{82{,}689}$$
     Ratio: $82{,}689 / 4{,}000 = \mathbf{20.7\text{ parameters per training row}}$—severely overparameterized without aggressive tuning.
   - **Logistic Regression ($L_2$):** $64 + 1 = \mathbf{65}$ parameters (`61.5` rows per parameter).
   - **LightGBM (`100` trees, `max_depth=5`, `31` leaves/tree):** At most `30` split nodes + `31` leaf weights per tree $\implies 100 \times 61 = 6{,}100$ total scalars, and **only $100 \times 5 = \mathbf{500}$ branch comparisons** per prediction (`< 0.5` ms on single CPU core!).
2. **Hybrid Text + Tabular Feature Dilution Check:**
   - Suppose you append a raw `768`-dim text embedding to `16` structured financial ratios (`784` total columns) and train XGBoost with `colsample_bytree = 0.5`.
   - Probability that a single random column pick hits a structured feature is $\frac{16}{784} = \mathbf{2.04\%}$! Nearly every split chases noisy embedding coordinates.
   - Compressing the `768`-dim embedding via fold-fit PCA down to $k = 16$ dense components gives `16` structured + `16` semantic columns (`50% / 50%` split budget), preserving semantic signal while letting tabular ratios compete cleanly at root splits.

## 4. Minimal Production / Reference Pattern

```python
from __future__ import annotations

import numpy as np
from sklearn.compose import ColumnTransformer
from sklearn.decomposition import TruncatedSVD
from sklearn.ensemble import HistGradientBoostingClassifier
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression
from sklearn.model_selection import StratifiedKFold, cross_val_score
from sklearn.neural_network import MLPClassifier
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import StandardScaler


def benchmark_classical_vs_hybrid() -> dict[str, float]:
    """Compare Logistic Regression, MLP, and a leakage-free Text-SVD + Tabular GBDT hybrid."""
    rng = np.random.default_rng(42)
    pos_phrases = [
        "gift card wire transfer urgent crypto wallet",
        "new device overnight offshore chargeback risk",
        "prepaid anonymous topup rapid cashout",
    ]
    neg_phrases = [
        "grocery supermarket weekly household receipt",
        "monthly utility electric water autopay",
        "commuter transit coffee bakery local purchase",
    ]
    n_rows = 400
    y = rng.integers(0, 2, size=n_rows)
    texts = [
        pos_phrases[i % len(pos_phrases)] if label == 1 else neg_phrases[i % len(neg_phrases)]
        for i, label in enumerate(y)
    ]

    # Tabular signals (nonlinear threshold interaction + noisy feature)
    amount_ratio = np.where(y == 1, rng.uniform(2.5, 6.0, n_rows), rng.uniform(0.3, 3.0, n_rows))
    account_age_days = rng.integers(5, 1000, size=n_rows).astype(float)
    noise_col = rng.normal(0, 1.0, size=n_rows)
    X_mixed = np.column_stack([texts, amount_ratio, account_age_days, noise_col]).astype(object)

    text_branch = Pipeline(
        [
            ("tfidf", TfidfVectorizer(max_features=200, stop_words="english")),
            ("svd", TruncatedSVD(n_components=4, random_state=42)),
        ]
    )
    preproc = ColumnTransformer(
        transformers=[
            ("txt", text_branch, 0),
            ("num", StandardScaler(), [1, 2, 3]),
        ]
    )

    models = {
        "logistic": Pipeline(
            [("prep", preproc), ("clf", LogisticRegression(C=1.0, max_iter=1000, random_state=42))]
        ),
        "mlp": Pipeline(
            [
                ("prep", preproc),
                ("clf", MLPClassifier(hidden_layer_sizes=(128, 64), max_iter=300, random_state=42)),
            ]
        ),
        "gbdt_hybrid": Pipeline(
            [
                ("prep", preproc),
                (
                    "clf",
                    HistGradientBoostingClassifier(
                        max_iter=120, learning_rate=0.05, max_leaf_nodes=31, random_state=42
                    ),
                ),
            ]
        ),
    }

    cv = StratifiedKFold(n_splits=5, shuffle=True, random_state=42)
    return {
        name: round(float(cross_val_score(pipe, X_mixed, y, cv=cv, scoring="roc_auc").mean()), 4)
        for name, pipe in models.items()
    }


if __name__ == "__main__":
    print(benchmark_classical_vs_hybrid())
```

## 5. Failure Modes, Tradeoffs & Reality

| Failure Mode | Symptom | Root Cause | Fix |
|---|---|---|---|
| **Raw high-dim embeddings drown tabular features** | Hybrid XGBoost ignores strong tabular KPIs and loses to tabular-only model | `768` embedding dims outnumber `15` structured columns by `50:1` | Compress embeddings via fold-fit PCA/SVD (`8`–`24` dims) or train a stacker |
| **Deep learning on small noisy tabular data** | MLP hits `99%` train AUC and trails LightGBM by `5`–`10` points on CV | Smooth overparameterized weights memorize noise in irrelevant columns | Start with Logistic Regression $\to$ LightGBM/CatBoost before trying MLPs |
| **Unbatched NN breaching CPU latency SLA** | P99 jumps to `40` ms per request without GPU provisioning | Dense matmuls lack branch-predicted CPU efficiency at `batch=1` | Compile GBDT (`treelite` / CatBoost symmetric tables) or use Logistic Regression |
| **Un-engineered raw time/ratio inputs for trees** | GBDT needs deep trees to approximate `debt / income` or 30d slope | Axis-aligned splits approximate diagonal ratios via inefficient staircases | Engineer domain ratios, differences, and rolling aggregations explicitly |
| **Classical ML forced onto raw pixels/text** | TF-IDF + SVM hits a ceiling on semantic paraphrase or medical imaging | Bag-of-words/handcrafted filters cannot match pretrained representations | Fine-tune a pretrained Transformer/CNN backbone or feed its embeddings to GBDT |

**What breaks first in practice:** **Over-engineering before baselining** and **missing domain features.** Teams spend three weeks building a PyTorch tabular pipeline when a 20-line `LogisticRegression` + `LightGBM` baseline with three domain ratios (`balance / limit`, `30d_velocity`, `days_since_last_tx`) sets a higher bar on day one—and meets latency and regulatory audit requirements automatically.

## 6. Interview Angles

### [Easy] Why do gradient-boosted trees (XGBoost / LightGBM / CatBoost) consistently beat deep neural networks on structured tabular datasets?
- **Answer:** Tabular data lacks the spatial or sequential locality that CNNs and Transformers exploit. Instead, tabular signals typically involve irregular threshold rules (`income < 40k`), mixed-scale columns, and many uninformative noise features. Trees split axis-aligned one feature at a time and naturally ignore useless columns, whereas MLPs are rotation-invariant, spread capacity across all inputs, and waste parameters approximating step functions. Empirically (Grinsztajn et al., 2022), GBDTs win ~`90%` of tabular benchmarks with lower tuning cost and faster CPU inference.
- **Cross-questions to expect:**
  - *When can a neural network actually beat GBDT on tabular-looking data?* → When $n > 500\text{k}$ with complex smooth continuous interactions, when inputs contain rich text/image/sequence fields needing joint representation learning, or when streaming online gradient updates are required without full batch rebuilds.
  - *Why do trees still struggle on $y = x_1 + x_2$?* → Diagonal linear sums force axis-aligned trees into deep staircase approximations unless you engineer `x1 + x2` explicitly or stack with a linear model.
- **Trap:** Claiming "deep learning always wins if you have enough data"—even at moderate-to-large tabular scales, irregular step boundaries and uninformative columns still favor GBDTs unless raw unstructured modalities dominate.

### [Medium] A regulator under FCRA / GDPR requires exact per-applicant adverse-action reason codes, and your serving SLA is `< 5` ms P99 on CPU. Walk through your model choice.
- **Answer:** Start with **$L_2$-regularized Logistic Regression** if linear log-odds suffice: inference takes `1`–`5` $\mu$s on CPU, probabilities are natively calibrated under log-loss, and `w_j * x_j` gives exact, auditable reason codes. If non-linear feature interactions yield meaningful lift, promote to **CatBoost or LightGBM** compiled via `treelite` (or CatBoost oblivious lookup tables) for `< 1`–`2` ms CPU latency, paired with **TreeSHAP** (`O(T L D^2)`) for exact Shapley feature attributions—avoiding neural nets where KernelSHAP is slow and approximate and single-request CPU latency fails SLA.
- **Cross-questions to expect:**
  - *If you switch from Logistic Regression to LightGBM, what breaks about your probability outputs?* → GBDT leaf log-odds under boosting often drift toward overconfidence; validate with reliability diagrams / ECE and apply `CalibratedClassifierCV` (isotonic or Platt) on a fresh calibration fold.
  - *Can you combine neural text embeddings with strict adverse-action explainability?* → Be cautious: raw PCA-compressed embedding dimensions (`text_pc_3`) are not human-auditable adverse-action reasons; for regulated credit, convert unstructured text into audited discrete risk flags or keep regulated underwriting strictly on interpretable structured features.
- **Trap:** Offering KernelSHAP on a deep neural net as equivalent to TreeSHAP—KernelSHAP is a noisy Monte Carlo approximation that can flip reason rankings across seeds.

### [Hard] You have a fraud table with 20 structured transaction features (`amount`, `velocity_1h`, `account_age`) and a free-text `merchant_descriptor` column (`n = 80,000`). Design the architecture so neither modality breaks the other.
- **Answer:** Do not one-hot encode thousands of merchant strings (blows up dimension) and do not feed a raw `768`-dim sentence-transformer vector directly into LightGBM (`20` structured KPIs get starved to `< 3%` column sampling odds). Instead: (1) encode `merchant_descriptor` once with a compact pretrained text encoder (or TF-IDF + `TruncatedSVD` as a fast baseline), (2) fit **PCA/SVD down to `8`–`16` components strictly inside each CV fold** (or train a Level-0 text classifier producing `1` calibrated out-of-fold `p_text_fraud` meta-feature!), and (3) join those compact text features with the `20` structured features inside LightGBM/CatBoost using `scale_pos_weight` or threshold tuning evaluated via PR-AUC.
- **Cross-questions to expect:**
  - *Why is a single OOF text probability `p_text_fraud` often even stronger than `16` PCA components for GBDT?* → A supervised OOF text head condenses `768` dimensions down to `1` maximally task-aligned feature without losing label correlation, and keeps tree depth focused on interactions between `p_text_fraud` and `velocity_1h`.
  - *How do you keep `< 5` ms latency if running a Transformer encoder at inference?* → Precompute and cache embeddings per `merchant_id` in Redis/feature store, or distill the text head into a fast TF-IDF + linear model for cold-start descriptors.
- **Trap:** Fitting `TruncatedSVD` or target encoding on the entire `80k` dataset before cross-validation, leaking test-fold merchant frequencies into training.

## 7. Takeaways & Connections

- **Match inductive bias to modality:** Trees win on irregular tabular features (`1k`–`500k` rows); pretrained neural networks win on images, audio, and natural language; hybrids bridge mixed tables via compressed or OOF neural features.
- **Optimize for production constraints early:** CPU microsecond latency, native log-loss calibration, and exact TreeSHAP explanations often outweigh a `0.002` offline AUC difference.
- **Engineer ratios before adding layers:** Explicit domain ratios and rolling aggregations solve GBDT diagonal-split limits far cheaper than neural architectures.
- **Previous / Next:** [Dimensionality Reduction](06-dimensionality-reduction.md) explains SVD/PCA compression used in embedding hybrids; [Hyperparameter Optimization](08-hyperparameter-optimization.md) covers tuning GBDT and hybrid pipelines without CV leakage.
- **Related:** [Calibration & Uncertainty](../04-evaluation/04-calibration-and-uncertainty.md) & [Model Interpretation](../04-evaluation/05-model-interpretation.md) detail reliability curves and TreeSHAP; [When to Fine-Tune](../../ai-engineering/11-fine-tuning-and-adaptation/01-when-to-fine-tune-decision-framework.md) and [Inference Physics](../../ai-engineering/12-inference-serving-and-ai-infra/01-inference-physics-prefill-decode-and-roofline.md) cover the LLM side of the classical-vs-deep boundary.
