---
module: "04 — Evaluation"
topic: "Model Interpretation"
subtopic: "MDI Bias, Permutation Importance, PDP/ICE/ALE, Shapley Axioms, TreeSHAP/KernelSHAP & Leakage Audits"
prerequisites: ["01-classification-regression-ranking-metrics.md", "03-cross-validation.md"]
difficulty: "intermediate"
tags: ["interpretability", "shap", "treeshap", "kernelshap", "lime", "pdp", "ale", "permutation-importance", "leakage"]
status: "unread"
---

# Model Interpretation: Feature Importance, PDP/ALE, SHAP & LIME

```mermaid
flowchart TD
    Q["What Question Are You Answering?"] --> G["Global Model Behavior"]
    Q --> L["Local (Single-Prediction) Explanation"]

    G --> CORR{"Strong feature correlation?"}
    CORR -->|"Yes"| G1["ALE Plots + Grouped Permutation Importance"]
    CORR -->|"No"| G2["Held-Out Permutation Importance + PDP/ICE"]
    G --> AVOID["Avoid Raw Tree MDI for High-Cardinality Features"]

    L --> TREE{"Tree ensemble (XGBoost / LightGBM / RF)?"}
    TREE -->|"Yes"| TS["TreeSHAP (Exact, O(T * L * D))"]
    TREE -->|"No"| TEXT{"Text / Vision Neural Net?"}
    TEXT -->|"Yes"| IG["Integrated Gradients / Saliency (Not Raw Attention)"]
    TEXT -->|"No"| KS["KernelSHAP (Deterministic) or LIME (Fast Local Surrogate)"]
```

## 1. The Problem & Intuition

Suppose your gradient-boosted loan model rejects an applicant, and compliance asks *why*. You inspect `model.feature_importances_` (Mean Decrease in Impurity, MDI) and see `account_zip_code` and `random_session_id` sitting near the top, even though shuffling `random_session_id` barely changes validation AUC. Two things just happened simultaneously: first, you confused **training impurity reduction** (which rewards high-cardinality columns with many split candidates) with **held-out predictive value**; second, you confused a **global training summary** with a **per-applicant additive explanation**.

Equally dangerous is the reverse mistake: treating a clean SHAP waterfall plot as **causal truth**. Post-hoc explanation tools build a simplified model *of your trained model*, not of the real world. If `zip_code` correlates with race or income, SHAP faithfully reports that the model leaned on `zip_code`, without telling you whether `zip_code` is carrying causal neighborhood risk or acting as a protected-attribute proxy. Knowing what each explainer actually computes—and where correlated features break it—is essential for debugging leakage, defending adverse-action notices, and passing high-stakes ML interviews.

## 2. First-Principles Mechanics

### Interpretability vs. Explainability

- **Intrinsic Interpretability:** The model's learned mechanism *is* the explanation—linear/logistic coefficients (standardized features), shallow decision trees, or Generalized Additive Models (GAMs / EBMs) where each feature's shape function is directly inspectable.
- **Post-Hoc Explainability:** A secondary approximation (SHAP, LIME, PDP, Permutation Importance) applied *after* training a black-box model. Post-hoc tools faithfully summarize the model's input–output mapping only to the extent their sampling assumptions hold.

### Tree MDI Bias vs. Permutation Importance (and Correlated Feature Dilution)

| Method | Computed On | High-Cardinality Bias? | Correlated Feature Behavior | Speed |
|---|---|---|---|---|
| **Tree MDI (Gini / Gain)** | Training splits | **Severe** (prefers continuous & high-cardinality IDs) | Splits credit arbitrarily among correlated peers | Instant (free during fit) |
| **Permutation Importance** | Held-out validation | **None** (measures actual metric drop) | **Dilutes both features** toward zero | Moderate ($O(R \cdot p)$ evals) |
| **Mean \|SHAP\|** | Validation samples | Mild (depends on background distribution) | Splits credit if interventional; concentrates if conditional | Fast (TreeSHAP) / Slow (KernelSHAP) |

**Why Permutation Importance dilutes correlated features:** Permutation importance measures $\text{PI}_j = \text{Score}(y, f(X)) - \text{Score}(y, f(X^{\pi_j}))$, shuffling column $j$ independently. If `income` and `credit_limit` carry 95% redundant signal, shuffling `income` alone leaves `credit_limit` intact—the tree recovers nearly the full score, making *both* features appear misleadingly unimportant. **Fix:** cluster highly correlated features (Spearman $|\rho| > 0.8$) and permute each correlated *group* together, or run drop-and-retrain ablation.

### PDP vs. ICE vs. ALE (On-Manifold vs. Off-Manifold)

- **Partial Dependence Plot (PDP):** Marginalizes over all other features $X_C$:
  $$\widehat{\text{PDP}}_j(v) = \frac{1}{n}\sum_{i=1}^{n} f(v, x_C^{(i)})$$
  When $x_j$ correlates with $X_C$, substituting $v$ creates impossible off-manifold inputs (e.g., `age = 8` paired with `income = USD 200,000`), forcing trees or neural nets to extrapolate into empty regions.
- **Individual Conditional Expectation (ICE):** Plots each row's individual curve $f(v, x_C^{(i)})$ instead of averaging. Reveals heterogeneous interactions (e.g., half the population slopes up, half slopes down—which flatlines in a mean PDP).
- **Accumulated Local Effects (ALE):** Fixes PDP's extrapolation bias by integrating local prediction differences within narrow quantile bins $N_j(k)$ where real data exists, then centering:
  $$\widehat{\text{ALE}}_j(x) = \sum_{k=1}^{k_j(x)} \frac{1}{|N_j(k)|} \sum_{i \in N_j(k)} \left[f(z_{k}, x_C^{(i)}) - f(z_{k-1}, x_C^{(i)})\right] - \text{constant}$$
  Because every evaluation stays within the observed joint support of $(x_j, X_C)$, **ALE is strictly preferred over PDP when features are correlated**.

### Shapley Values, the 4 Axioms, TreeSHAP vs. KernelSHAP

Grounded in cooperative game theory, the Shapley value $\phi_i$ of feature $i$ averages its marginal contribution across every subset $S \subseteq F \setminus \{i\}$:

$$\phi_i = \sum_{S \subseteq F \setminus \{i\}} \frac{|S|!\,(|F| - |S| - 1)!}{|F|!} \left[v(S \cup \{i\}) - v(S)\right]$$

Shapley values are the **unique** attribution rule satisfying four axioms simultaneously:
1. **Efficiency:** $\sum_{i=1}^{|F|} \phi_i = f(x) - \mathbb{E}[f(X)]$ (contributions sum *exactly* to prediction minus baseline—essential for regulatory adverse-action notices).
2. **Symmetry:** Features with identical marginal contributions across all subsets receive identical $\phi_i$.
3. **Dummy:** A feature that never changes $v(S \cup \{i\}) - v(S)$ receives $\phi_i = 0$.
4. **Additivity (Linearity):** For ensembles $f = f_1 + f_2$, $\phi_i(f) = \phi_i(f_1) + \phi_i(f_2)$.

Evaluating all $2^{|F|}$ subsets is exponential. Two practical algorithms bypass that cost:
- **TreeSHAP:** Walks tree decision paths recursively in exact polynomial time $O(T \cdot L \cdot D^2)$ (or $O(T \cdot L \cdot D)$ with tree-path-dependent expectation, where $T=$ trees, $L=$ max leaves, $D=$ depth). Exact and millisecond-fast.
- **KernelSHAP:** Model-agnostic weighted linear regression over sampled coalition masks $S$ using the Shapley kernel weight $\pi(S) = \frac{|F|-1}{\binom{|F|}{|S|}|S|(|F|-|S|)}$. Works on any black box (neural nets, SVMs), at higher latency and sampling variance.

**Warning on $v(S)$:** Interventional SHAP replaces missing features independently from a background dataset (like PDP, risking off-manifold combinations), whereas observational/conditional SHAP conditions on observed correlations (which can assign non-zero credit to a correlated unused feature!).

### LIME, Attention Weights vs. Integrated Gradients, and Leakage Audits

- **LIME:** Perturbs an input $x$ locally, weights neighbors by $\exp(-d(x, x')^2 / \sigma^2)$, and fits a sparse linear regression. Useful for intuitive text/image superpixel masking, yet **stochastic across random seeds** and lacks SHAP's exact additivity guarantee.
- **Attention $\neq$ Explanation:** Transformer attention weights reflect intermediate token routing, not causal output sensitivity—two weight matrices can yield identical outputs with wildly different attention maps. For differentiable neural nets, use **Integrated Gradients** integrating path gradients from baseline $x'$ to input $x$:
  $$\text{IG}_i(x) = (x_i - x_i') \int_{0}^{1} \frac{\partial F(x' + \alpha(x - x'))}{\partial x_i}\,d\alpha$$
- **Debugging Target Leakage & Spurious Proxies:** Rank features by global `mean(|SHAP|)` and compare their SHAP sign against held-out correlation and domain logic. Whenever an administrative timestamp (`account_updated_at`), post-outcome flag (`collections_letter_sent`), or noise ID dominates top SHAP attributions, you have uncovered target leakage before shipping.

## 3. Worked Numerical / Trace Example

Compute exact Shapley values by hand for a 2-feature interaction model ($|F| = 2$):

$$f(x_1, x_2) = 10 + 20 x_1 - 30 x_2 + 10 x_1 x_2, \qquad x_1, x_2 \in \{0, 1\}$$

Suppose the background expectation across subsets is evaluated directly via the binary baseline $(0,0)$:
- $v(\emptyset) = f(0, 0) = 10$
- $v(\{1\}) = f(1, 0) = 10 + 20 = 30$
- $v(\{2\}) = f(0, 1) = 10 - 30 = -20$
- $v(\{1, 2\}) = f(1, 1) = 10 + 20 - 30 + 10 = 10$

Now explain the instance $x = (1, 1)$, where $f(1, 1) = 10$ (total deviation from baseline $= 10 - 10 = 0$):

1. **Shapley value $\phi_1$ for feature $1$:**
   - $S = \emptyset$: weight $\frac{0!\,1!}{2!} = 0.5$, marginal $v(\{1\}) - v(\emptyset) = 30 - 10 = +20$.
   - $S = \{2\}$: weight $\frac{1!\,0!}{2!} = 0.5$, marginal $v(\{1, 2\}) - v(\{2\}) = 10 - (-20) = +30$.
   $$\phi_1 = 0.5(20) + 0.5(30) = \mathbf{+25}$$
2. **Shapley value $\phi_2$ for feature $2$:**
   - $S = \emptyset$: weight $0.5$, marginal $v(\{2\}) - v(\emptyset) = -20 - 10 = -30$.
   - $S = \{1\}$: weight $0.5$, marginal $v(\{1, 2\}) - v(\{1\}) = 10 - 30 = -20$.
   $$\phi_2 = 0.5(-30) + 0.5(-20) = \mathbf{-25}$$
3. **Verify Efficiency Axiom:**
   $$v(\emptyset) + \phi_1 + \phi_2 = 10 + 25 + (-25) = \mathbf{10} = f(1, 1)$$
   Notice how the $+10$ interaction term $10 x_1 x_2$ was split cleanly ($+5$ to $\phi_1$, $+5$ to $\phi_2$) by Symmetry, leaving exact zero unexplained residual.

## 4. Minimal Production / Reference Pattern

```python
from __future__ import annotations

from typing import Sequence
import numpy as np
import pandas as pd


def compute_global_shap_importance(
    shap_values: np.ndarray,
    feature_names: Sequence[str],
) -> pd.DataFrame:
    """Aggregate local SHAP matrices into ranked global mean(|SHAP|) importance."""
    shap_arr = np.asarray(shap_values, dtype=float)
    if shap_arr.ndim != 2 or shap_arr.shape[1] != len(feature_names):
        raise ValueError("shap_values shape must be (n_samples, len(feature_names))")

    return (
        pd.DataFrame(
            {
                "feature": list(feature_names),
                "mean_abs_shap": np.abs(shap_arr).mean(axis=0),
            }
        )
        .sort_values("mean_abs_shap", ascending=False)
        .reset_index(drop=True)
    )


def find_spurious_correlations(
    X_val: pd.DataFrame,
    y_val: pd.Series | np.ndarray,
    shap_values: np.ndarray,
    top_k: int = 20,
    protected_proxies: Sequence[str] = ("customer_age", "zip_code", "name_initial"),
) -> pd.DataFrame:
    """Audit top global SHAP features for proxy attributes, sign reversals, and leakage."""
    global_importance = compute_global_shap_importance(shap_values, X_val.columns.tolist())
    top_features = global_importance.head(top_k)
    y_series = pd.Series(y_val, index=X_val.index, dtype=float)
    proxy_set = set(protected_proxies)

    findings: list[dict[str, object]] = []
    for _, row in top_features.iterrows():
        feat = str(row["feature"])
        col_idx = X_val.columns.get_loc(feat)
        col_vals = pd.to_numeric(X_val[feat], errors="coerce")
        corr_with_label = float(col_vals.corr(y_series)) if col_vals.std() > 0 else 0.0

        # Correlation between feature value and its per-row SHAP contribution reveals direction
        feat_shap = shap_values[:, col_idx]
        shap_corr = (
            float(np.corrcoef(col_vals.fillna(0.0), feat_shap)[0, 1])
            if col_vals.std() > 0 and np.std(feat_shap) > 0
            else 0.0
        )
        findings.append(
            {
                "feature": feat,
                "mean_abs_shap": float(row["mean_abs_shap"]),
                "label_corr": corr_with_label,
                "shap_value_corr": shap_corr,
                "is_proxy_candidate": feat in proxy_set,
                "potential_leakage": abs(corr_with_label) > 0.90,
            }
        )
    return pd.DataFrame(findings)


if __name__ == "__main__":
    rng = np.random.default_rng(42)
    X_demo = pd.DataFrame(
        {
            "income": rng.normal(60_000, 15_000, 100),
            "zip_code": rng.integers(10000, 99999, 100),
            "leak_flag": np.concatenate([np.zeros(50), np.ones(50)]),
        }
    )
    y_demo = np.concatenate([np.zeros(50), np.ones(50)])
    shap_demo = np.column_stack(
        [
            rng.normal(0.0, 0.2, 100),
            rng.normal(0.0, 0.05, 100),
            np.where(y_demo == 1, 2.5, -2.5),
        ]
    )
    audit_df = find_spurious_correlations(X_demo, y_demo, shap_demo, top_k=3)
    assert bool(audit_df.loc[audit_df["feature"] == "leak_flag", "potential_leakage"].iloc[0])
    assert bool(audit_df.loc[audit_df["feature"] == "zip_code", "is_proxy_candidate"].iloc[0])
```

## 5. Failure Modes, Tradeoffs & Reality

| Failure Mode | Symptom | Root Cause | Fix |
|---|---|---|---|
| **MDI high-cardinality bias** | `user_id` or noisy continuous feature ranks #1 | Impurity gain favors features with maximum split points on train | Use held-out **Permutation Importance** or validation **TreeSHAP** |
| **Correlated dilution** | Two crucial collinear features both score near zero | Shuffling one leaves the redundant twin carrying the prediction | Cluster collinear features ($\|\rho\| > 0.8$) and run grouped permutation |
| **Off-manifold PDP / SHAP** | Impossible combinations flip explanation sign | Marginal sampling pairs incompatible feature values | Use **ALE plots** globally and check conditional vs. interventional SHAP |
| **LIME seed instability** | Re-running LIME on the same row flips top reasons | Random Gaussian perturbations vary across invocations | Use deterministic **TreeSHAP** / fixed-seed **KernelSHAP** for compliance |
| **Attribution $\neq$ Causation** | Team acts on SHAP ("lower age -> raise feature X") and fails | SHAP explains $f(x)$, including confounded proxies | Validate any intervention using causal DAGs or A/B experiments |
| **Trusting raw attention** | Attention heatmaps contradict gradient sensitivity | Attention weights are internal routing, not output derivatives | Use **Integrated Gradients** or occlusion sensitivity |

**What breaks first in practice:** Teams compute SHAP on the *training* set instead of a held-out validation set, then wonder why an overfitted noise feature looks hugely important—or run KernelSHAP in a live synchronous microservice with `nsamples=500`, blowing up p99 latency from 15 ms to 2.5 seconds. Compute explanations on held-out/production logs asynchronously, or restrict synchronous local explanations to TreeSHAP / linear surrogates.

## 6. Interview Angles

- **Q1 [Easy]: Why shouldn't you trust `RandomForest.feature_importances_` (MDI) when debugging a model?**
  - **Answer:** MDI measures impurity reduction on the **training** set and is structurally biased toward continuous features and high-cardinality categoricals because they offer far more candidate split thresholds to overfit noise. Moreover, MDI is global only and cannot explain an individual prediction. Prefer held-out **Permutation Importance** for generalization impact and **TreeSHAP** for local + additive explanations.
  - **Cross-questions to expect:** *When is MDI still fine to look at?* (Fast, zero-cost sanity check during early EDA on clean low-cardinality features.)
  - **Trap:** Assuming Permutation Importance has no flaws—it fails silently under strong multicollinearity by splitting/diluting importance across correlated twins.

- **Q2 [Medium]: Why do Partial Dependence Plots mislead when features are correlated, and how do ALE plots fix it?**
  - **Answer:** PDP computes $\frac{1}{n}\sum_i f(v, x_C^{(i)})$ by forcing feature $x_j = v$ across every row's observed $x_C^{(i)}$. When $x_j$ correlates with $X_C$ (e.g., `bedrooms` vs. `square_footage`), it evaluates impossible houses (`10 bedrooms, 400 sq ft`) far off the training manifold where predictions are arbitrary extrapolation. **ALE** partitions $x_j$ into narrow quantile bins, computes local differences $f(z_k, x_C^{(i)}) - f(z_{k-1}, x_C^{(i)})$ *only* for rows actually residing in that bin, and accumulates them—keeping every evaluation on-manifold.
  - **Cross-questions to expect:** *What if a feature has strong opposing interactions (positive effect for young users, negative for older users)?* (Both PDP and ALE average across rows and can flatten out to zero—overlay **ICE curves** to reveal heterogeneous subgroups.)
  - **Trap:** Claiming SHAP automatically avoids off-manifold extrapolation—interventional/marginal SHAP suffers from the exact same correlation extrapolation!

- **Q3 [Medium]: LIME returns different top features every time you run it on the same rejected loan. Is your model unstable?**
  - **Answer:** No—**LIME** is stochastic. LIME generates random local perturbations around the instance and weights them by kernel distance; sampling variance shifts the fitted sparse linear surrogate across runs. Confirm model stability by running deterministic **TreeSHAP** (or exact linear coefficients). In regulated domains (GDPR Article 22 / US ECOA adverse action), non-reproducible explanations are indefensible.
  - **Cross-questions to expect:** *When is LIME still helpful?* (Quick local sanity checks on unstructured text or image superpixels where word/patch masking is intuitive.)
  - **Trap:** Trying to "fix" LIME non-determinism purely by raising `num_samples` to 10,000—that reduces variance at high latency without giving SHAP's Efficiency axiom.

- **Q4 [Hard]: Your model's #1 SHAP feature is `zip_code`. Legal asks whether the model is racially discriminatory. How do you answer?**
  - **Answer:** SHAP cannot prove or disprove discrimination by itself—it only proves the model relies heavily on `zip_code`, without distinguishing legitimate regional risk (income, cost of living) from protected-attribute proxy usage. Run a three-step audit: (1) check mutual information / AUC predicting the protected attribute from `zip_code`, (2) measure group fairness metrics (**equalized odds**, **false positive rate parity**, **calibration within groups**) across demographic slices, and (3) run a counterfactual retrain dropping `zip_code`. If disparity persists after dropping `zip_code`, other correlated features (merchant category, device, spend pattern) are reconstructing the proxy—proving why "fairness through unawareness" fails.
  - **Cross-questions to expect:** *If fairness parity and overall accuracy trade off, how do you decide?* (That is a legal/policy decision, not an engineering one—quantify the Pareto frontier of accuracy vs. disparity and escalate to risk/legal stakeholders.)
  - **Trap:** Answering with pure SHAP methodology or proposing "just drop `zip_code`" without measuring subgroup error-rate disparities.

## 7. Takeaways & Connections

- **Choose the explainer to match correlation & scope:** Held-out Permutation Importance (grouped when correlated) + ALE for global behavior; TreeSHAP / Integrated Gradients for local attribution.
- **Efficiency makes SHAP auditable:** Exact decomposition $f(x) = \mathbb{E}[f(X)] + \sum \phi_i$ powers adverse-action notices and leakage audits.
- **Explanations describe $f(x)$, not reality:** Never confuse high SHAP credit with causal impact or fairness compliance.

**Next & Related:**
- [Responsible AI Overview](../12-responsible-ai/README.md) — fairness auditing, privacy, and governance where proxy questions are resolved.
- [Privacy & Fairness](../12-responsible-ai/01-privacy-and-fairness.md) — equalized odds, demographic parity, and impossibility theorems.
- [Adversarial Robustness](../12-responsible-ai/02-adversarial-robustness.md) — why fragile decision boundaries break local explanations.
- [Causal Inference When You Can't Randomize](07-causal-inference.md) — moving from model attribution to causal intervention.
- [ML Interview Prep Index](../15-interview-prep/README.md) — scenario drills combining evaluation, fairness, and debugging.
