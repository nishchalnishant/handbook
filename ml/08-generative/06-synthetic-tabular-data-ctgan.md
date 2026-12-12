---
module: "Generative Models"
topic: "Synthetic Tabular Data"
subtopic: "CTGAN, Mode-Specific Normalisation, Conditional Sampling, Fidelity/Utility/Privacy Evaluation"
prerequisites: ["02-gans.md"]
difficulty: "intermediate"
tags: ["synthetic-data", "ctgan", "tabular-gan", "privacy", "healthcare-ml"]
status: "unread"
---

# Synthetic Tabular Data & CTGAN

```mermaid
flowchart LR
    R["Real table (mixed types)"] --> P["Preprocess: clean, drop identifiers"]
    P --> E["Encode: VGM modes for continuous, one-hot for discrete"]
    E --> G["CTGAN: conditional generator + WGAN-GP critic"]
    G --> C["Constraint filter (business rules)"]
    C --> V{"Fidelity, utility, privacy gates"}
    V -->|"Pass"| S["Release synthetic table"]
    V -->|"Fail"| P
```

## 1. The Problem & Intuition

Clinical, financial and HR teams constantly need realistic data they are not allowed to share: a vendor building a trial-management tool, a team planning an upcoming study, a test environment that must not hold real patients. Synthetic data promises a table with the same statistical shape as the real one but no real person in it.

The naive approaches break in instructive ways:

- **Sample each column independently** from its marginal distribution. Every column looks right, but relationships vanish: you get 70-year-old patients in a paediatric trial and male patients marked pregnant.
- **Generate columns one at a time, each predicted from the previous ones** (sequential synthesis with decision trees or gradient boosting). Better, but only the dependencies the model learns in that column order survive, and rare combinations are often violated, because tree models trained on imbalanced data rarely predict the minority class conditioned on the right parents.
- **Use an image-style GAN on the raw table.** Continuous columns are often multi-modal (lab values cluster around "normal" and "abnormal"), and discrete columns are heavily imbalanced. A vanilla GAN smooths the modes and ignores rare categories.

CTGAN (Xu et al., 2019) was designed for exactly these two pathologies of tabular data: multi-modal continuous columns and imbalanced discrete columns.

## 2. First-Principles Mechanics

### 2.1 Mode-specific normalisation (continuous columns)

Min-max scaling a multi-modal column squashes its modes together and makes them hard for a generator to reproduce. CTGAN instead fits a **variational Gaussian mixture (VGM)** per continuous column, which picks the number of active modes automatically. A value $c$ is then encoded as:

- a one-hot vector $\beta$ for the mode it most likely came from, sampled in proportion to the mode's responsibility, and
- a scalar $\alpha = \dfrac{c - \mu_k}{4\sigma_k}$, its position within that mode.

The generator outputs $(\alpha, \beta)$ and the value is decoded back as $c = 4\sigma_k\alpha + \mu_k$. Each mode becomes an easy, roughly bounded target.

### 2.2 Conditional generator and training-by-sampling (discrete columns)

If 2% of patients are pregnant, random minibatches barely contain any, so the critic never forces the generator to learn that category. CTGAN fixes this with a **condition vector**:

1. Pick a discrete column uniformly at random.
2. Pick one of its values with probability proportional to the **log** of its frequency (so rare values are oversampled, but not uniformly).
3. Feed that choice as a one-hot condition to the generator, sample a real row that has that value for the critic, and add a cross-entropy penalty if the generator's output doesn't match the condition.

At generation time you can sample conditions from the real marginal (to reproduce the original distribution) or fix them (to generate, say, only patients over 65).

### 2.3 Training objective

CTGAN uses the **WGAN-GP** loss (Wasserstein distance with gradient penalty) for stable gradients, and **PacGAN**: the critic scores small packs of samples (for example 10 rows) together, which makes mode collapse visible to it.

### 2.4 What CTGAN does not guarantee

CTGAN learns joint structure statistically, not logically. It reduces invalid combinations but never drives them to zero, and it can memorise rare real rows. Two layers sit on top in production: **constraints** (explicit business rules enforced by reject-and-resample) and **privacy checks**.

### 2.5 Method comparison

| Method | Handles multi-modal numeric | Handles rare categories | Captures joint structure | Typical use |
|---|---|---|---|---|
| Independent marginals | Yes | Yes | No | Smoke-test fixtures only |
| Gaussian copula | Partly | Partly | Linear-ish correlations | Fast baseline (SDV) |
| Sequential trees (CART, boosted) | Yes | Weak on rare combos | Depends on column order | Small census-style tables |
| CTGAN | Yes (VGM) | Yes (conditional sampling) | Non-linear | Mixed-type tables, 10K+ rows |
| TVAE | Yes | Moderate | Non-linear | Often matches CTGAN, trains faster |
| DP-CTGAN / PATE-GAN | Yes | Weaker | Weaker | When a formal privacy guarantee is required |

## 3. Worked Numerical / Trace Example

A trial-planning table with 20,000 real patients. Two columns matter for the bug: `sex` (F 52%, M 48%) and `pregnant` (2.0% overall, all female, ages 18 to 44).

**Independent marginals.** P(male and pregnant) $= 0.48 \times 0.02 = 0.0096$. On 20,000 synthetic rows that is about **192 impossible patients**.

**Sequential tree synthesis with order (age, sex, pregnant).** The tree for `pregnant` sees 400 positives out of 20,000. With default depth limits it often never predicts the positive class confidently, so sampled probabilities flatten towards 2% across all leaves. Suppose the flattened model gives 0.6% pregnancy to males: **about 58 impossible rows**, plus pregnant 60-year-olds when age splits are too coarse.

**CTGAN.** Conditional sampling picks `pregnant` as the conditioning column about $1/k$ of the time (for $k$ discrete columns) and then picks the rare value "yes" with log-frequency weight:

$$P(\text{yes}) = \frac{\log(400)}{\log(400) + \log(19600)} = \frac{5.99}{5.99 + 9.88} \approx 0.38$$

So instead of 2%, roughly 38% of the conditioned batches on that column show pregnant rows, and the critic learns their joint profile (female, 18 to 44). Typical result: invalid rate drops below 0.1%, about **20 rows**.

**Constraint filter.** Rule: `pregnant == yes` implies `sex == F` and `18 <= age <= 50`. Reject-and-resample the 20 rows. Final invalid rate: 0, at the cost of about 0.1% extra sampling.

**Gates before release.**

| Check | Metric | Threshold (example) | Result |
|---|---|---|---|
| Fidelity, numeric | KS statistic per column | < 0.10 | max 0.06 |
| Fidelity, categorical | Total variation distance | < 0.05 | max 0.03 |
| Fidelity, pairs | Abs. correlation difference | < 0.10 | max 0.08 |
| Utility | TSTR AUC vs TRTR AUC | within 0.03 | 0.84 vs 0.86 |
| Privacy | Synthetic rows with DCR below the real-to-real 5th percentile | < 1% | 0.4% |

TSTR means train-on-synthetic, test-on-real; TRTR means train-on-real, test-on-real. DCR is the distance to the closest real record.

## 4. Minimal Code / Config / Execution Pattern

The two pieces you will be asked to explain, written from scratch: mode-specific normalisation for one column, and the release gates (constraint check and distance to closest record).

```python
import numpy as np
from sklearn.mixture import BayesianGaussianMixture
from sklearn.neighbors import NearestNeighbors


def fit_mode_normaliser(values, max_modes=10, seed=0):
    vgm = BayesianGaussianMixture(
        n_components=max_modes,
        weight_concentration_prior=1e-3,
        max_iter=200,
        random_state=seed,
    )
    vgm.fit(values.reshape(-1, 1))
    return vgm


def encode(vgm, values, rng):
    probs = vgm.predict_proba(values.reshape(-1, 1))
    modes = np.array([rng.choice(len(p), p=p) for p in probs])
    means = vgm.means_.ravel()[modes]
    stds = np.sqrt(vgm.covariances_.ravel()[modes])
    alpha = np.clip((values - means) / (4 * stds), -0.99, 0.99)
    return alpha, modes


def invalid_rows(sex, pregnant, age):
    return (pregnant == 1) & ((sex == "M") | (age < 18) | (age > 50))


def dcr_breach_rate(real, synth, quantile=0.05):
    nn = NearestNeighbors(n_neighbors=2).fit(real)
    real_to_real = nn.kneighbors(real)[0][:, 1]
    threshold = np.quantile(real_to_real, quantile)
    synth_to_real = nn.kneighbors(synth, n_neighbors=1)[0][:, 0]
    return float(np.mean(synth_to_real < threshold))


if __name__ == "__main__":
    rng = np.random.default_rng(0)
    lab = np.concatenate([rng.normal(5.0, 0.5, 900), rng.normal(9.0, 1.0, 100)])
    vgm = fit_mode_normaliser(lab)
    alpha, modes = encode(vgm, lab, rng)
    print("active modes:", int(np.sum(vgm.weights_ > 0.01)))
    real = rng.normal(size=(1000, 4))
    synth = rng.normal(size=(1000, 4))
    print("DCR breach rate:", dcr_breach_rate(real, synth))
```

In practice you train with a library (the `ctgan` or `sdv` package: `CTGANSynthesizer(metadata, epochs=300)`) and keep the gates above in your own code, because they encode your domain's rules and your privacy policy.

## 5. Failure Modes, Tradeoffs & Reality

| Failure Mode | Symptom | Root Cause | Fix |
|---|---|---|---|
| Impossible records | Male and pregnant, age 3 and retired | Model learns statistics, not rules | Explicit constraints with reject-and-resample; report the violation rate |
| Mode collapse on rare groups | A rare diagnosis never appears | Imbalanced discrete column | Conditional sampling (default in CTGAN); more epochs; check per-category counts |
| Memorisation | Synthetic row nearly equal to a real patient | Small dataset, long training, unique rows | DCR gate, drop identifiers and quasi-identifiers, fewer epochs, DP training if shared externally |
| Good marginals, useless for modelling | TSTR far below TRTR | Joint structure lost | Check pairwise metrics; try TVAE or more data; tune embedding and epochs |
| Dirty source data reproduced | Synthetic data inherits coding errors | Garbage in | Clean and validate the real table first; most of the work is here |
| Date and ID columns | Unrealistic sequences | GANs don't model order or keys | Generate relative offsets; regenerate IDs after sampling |

**What breaks first in practice:** source-data quality. Teams expect the model to be the hard part, then spend most of the time on cleaning, re-coding categories and writing the constraints that the model can't learn.

## 6. Interview Angles

**[Easy] Why can't you just sample each column from its own distribution?**
Model answer: It preserves marginals but destroys every relationship between columns, so you get impossible combinations and a dataset useless for modelling. Show the arithmetic: 48% male times 2% pregnant gives about 1% impossible rows.
**Cross-questions to expect:** "What's the cheapest method that keeps correlations?" (Gaussian copula.)
**Trap:** Saying "the means match, so it's fine".

**[Medium] What problems of tabular data does CTGAN address, and how?**
Model answer: Multi-modal continuous columns, via mode-specific normalisation with a variational Gaussian mixture; imbalanced discrete columns, via a conditional generator trained by sampling categories by log-frequency; plus WGAN-GP and PacGAN for stable training and less mode collapse.
**Cross-questions to expect:** "Why log-frequency instead of uniform?" (Uniform overweights very rare values and distorts the learned distribution; log is a compromise.)
**Trap:** Describing CTGAN as "a GAN for tables" without naming either mechanism.

**[Medium] How do you know the synthetic data is good enough to use?**
Model answer: Three families of checks with thresholds agreed with the data owner: fidelity (KS, total variation, pairwise correlations), utility (TSTR close to TRTR on a task that matters), and privacy (distance to closest record, membership-inference tests). Plus a zero-tolerance constraint check for domain rules.
**Cross-questions to expect:** "Who set the thresholds?", "What if utility passes but privacy fails?"
**Trap:** Only reporting fidelity metrics.

**[Hard] Is CTGAN output anonymous? Could it leak a real patient?**
Model answer: Not guaranteed. A GAN can memorise rare rows, so you measure (DCR, membership inference) rather than assume. If the data leaves the organisation, use a differentially private variant and accept lower fidelity, and remove quasi-identifiers (rare combinations of age, site and diagnosis) before training.
**Cross-questions to expect:** "What epsilon would you use?", "How do you explain the trade-off to a compliance team?"
**Trap:** "It's synthetic, so it's private by definition."

## 7. Takeaways & Connections

- Tabular data breaks naive generators in two ways: multi-modal numeric columns and rare categories. CTGAN's VGM encoding and conditional sampling target exactly those.
- Statistics are not rules: enforce domain constraints explicitly and report the violation rate.
- Release synthetic data only through fidelity, utility and privacy gates, with thresholds agreed in advance.
- Most of the real effort is cleaning the source table.
- GAN training mechanics behind CTGAN: [02-gans.md](02-gans.md). Variational encoders and TVAE's roots: [01-autoencoders.md](01-autoencoders-and-vaes.md).
- Privacy and governance context: [../14-responsible-ai/README.md](../12-responsible-ai/README.md) and [../../ai-engineering/14-safety-security-and-governance/05-compliance-privacy-and-governance.md](../../ai-engineering/15-safety-security-and-governance/05-compliance-privacy-and-governance.md).
- Synthetic data for LLM fine-tuning is a different problem: [../../ai-engineering/10-fine-tuning-and-adaptation/02-fine-tuning-data-engineering-and-synthetic-data.md](../../ai-engineering/11-fine-tuning-and-adaptation/02-fine-tuning-data-engineering-and-synthetic-data.md).
