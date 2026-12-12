---
module: "12 — Responsible AI"
topic: "Adversarial Robustness"
subtopic: "Threat Models, FGSM/PGD Arithmetic, Adversarial Training, Randomized Smoothing, and Gradient Masking"
prerequisites: ["01-privacy-and-fairness.md", "../05-deep-learning-core/01-backpropagation.md"]
difficulty: "intermediate"
tags: ["adversarial-robustness", "fgsm", "pgd", "adversarial-training", "randomized-smoothing", "gradient-masking", "poisoning"]
status: "unread"
---
# Adversarial Robustness

```mermaid
flowchart TD
    START["Model with 99% Clean Test Accuracy"] --> THREAT{"Adversary Threat Model?"}
    THREAT -->|"Test-Time Evasion (Lp Ball)"| EVADE["White-Box / Transfer Attacks (FGSM -> PGD)"]
    THREAT -->|"Training-Time Compromise"| POIS["Data Poisoning & Backdoor Triggers"]
    EVADE --> DEF{"Defense Strategy?"}
    DEF -->|"Empirical Robustness"| AT["PGD Min-Max Adversarial Training (5-10x Cost)"]
    DEF -->|"Provable L2 Guarantee"| RS["Randomized Smoothing (Majority Vote Over Noise)"]
    DEF -->|"Broken Shortcut (Avoid!)"| GM["Gradient Masking (Defeated by BPDA & Transfer)"]
```

## 1. The Problem & Intuition

A vision or fraud classifier achieves 99% clean test accuracy, yet flipping each pixel by $\pm 3/255$ (imperceptible to human eyes) flips "stop sign" to "speed limit 45" with 98% confidence. Standard test accuracy measures **average-case** performance on natural inputs; it says nothing about **worst-case** behavior in tiny $\epsilon$-neighborhoods around every point. Because neural networks operate in high-dimensional spaces ($d \approx 10^3\text{–}10^5$), even tiny aligned perturbations $\delta$ along the input gradient accumulate a massive dot product $w^\top \delta = \epsilon \|w\|_1$ across thousands of dimensions, pushing the input cleanly across a linear or piecewise-linear decision boundary.

**The core insight:** adversarial vulnerability is not ordinary overfitting—better generalization on clean data does not fix it. Robustness requires specifying an explicit **threat model** (attacker knowledge, perturbation norm/semantic constraint, timing) and either training on worst-case inner perturbations (PGD adversarial training) or certifying predictions via randomized smoothing, while avoiding **gradient masking** traps that merely hide gradients without moving the decision boundary.

---

## 2. First-Principles Mechanics

### Threat Model Specification

| Axis | Variants | Production Reality |
|---|---|---|
| **Knowledge** | **White-box** (weights + gradients), **Black-box** (API queries only), **Transfer** (surrogate model) | Transfer attacks mean black-box APIs are still vulnerable without gradient access |
| **Perturbation Budget** | $\ell_\infty$ ($\|\delta\|_\infty \le \epsilon$), $\ell_2$ ($\|\delta\|_2 \le \epsilon$), $\ell_0$ (sparse pixels/patches), **Semantic** (structuring transactions, paraphrasing) | Academic vision uses $\ell_\infty$ ($\epsilon = 8/255$); fraud/spam adversaries make **semantic** moves |
| **Goal** | **Untargeted** (any wrong class) vs. **Targeted** (force specific class $y_{\text{target}}$) | Targeted evasion is harder but enables physical-world spoofing |
| **Timing** | **Evasion** (inference time) vs. **Poisoning / Backdoor** (training time) | Backdoors implant a trigger pattern during training that activates a target label at test time |

### FGSM vs. PGD Mechanics

1. **FGSM (Fast Gradient Sign Method — Goodfellow et al., 2014):**
   Takes a single $\ell_\infty$-bounded step of size $\epsilon$ in the direction maximizing loss with respect to the *input* $x$:
   $$x_{\text{adv}} = \text{clip}_{[0,1]}\!\left(x + \epsilon \cdot \text{sign}\!\left(\nabla_x \mathcal{L}(\theta, x, y)\right)\right)$$
   Using $\text{sign}(\cdot)$ saturates every coordinate to $\pm \epsilon$, maximizing $\ell_1$-aligned shift within the $\ell_\infty$ budget in one backward pass.

2. **PGD (Projected Gradient Descent — Madry et al., 2018):**
   Replaces FGSM's single linear step with $K$ iterative steps of step size $\alpha$ (typically $\alpha \approx \epsilon / 4$), starting from a random point inside the $\epsilon$-ball and **projecting** back into $\mathcal{B}_\epsilon(x) = \{x' : \|x' - x\|_\infty \le \epsilon\}$ after every update:
   $$x^{t+1} = \Pi_{\mathcal{B}_\epsilon(x) \cap [0,1]^d}\!\left(x^t + \alpha \cdot \text{sign}\!\left(\nabla_x \mathcal{L}(\theta, x^t, y)\right)\right)$$
   Because PGD escapes local flat regions and follows curved boundaries, PGD accuracy is the standard empirical benchmark for $\ell_\infty$ robustness.

### Adversarial Training, Randomized Smoothing, Poisoning & Gradient Masking

- **Min-Max Adversarial Training:** Replaces empirical risk minimization with saddle-point optimization:
  $$\min_\theta \; \mathbb{E}_{(x, y)}\!\left[\max_{\|\delta\|_\infty \le \epsilon} \mathcal{L}(\theta, x + \delta, y)\right]$$
  Each training batch solves the inner $\max$ via $K$-step PGD ($5\text{–}10\times$ training compute) and updates $\theta$ on the adversarial inputs. This exposes a fundamental **clean-vs-robust accuracy tradeoff** (e.g., CIFAR-10 clean accuracy drops from ~95% to ~87% while PGD robust accuracy rises from ~0% to ~50%) because the model stops relying on fragile, non-robust predictive features.
- **Certified Defenses (Randomized Smoothing — Cohen et al., 2019):** Wraps base classifier $f$ in a smoothed classifier $g(x) = \arg\max_c P_{\eta \sim \mathcal{N}(0, \sigma^2 I)}(f(x + \eta) = c)$. If the top class probability lower bound $p_A$ exceeds the runner-up upper bound $p_B$ (via Monte Carlo sampling + Clopper-Pearson confidence bound), $g(x)$ is **provably** constant for all perturbations $\|\delta\|_2 < R$:
  $$R = \frac{\sigma}{2}\left(\Phi^{-1}(p_A) - \Phi^{-1}(p_B)\right)$$
  No attack—not even an omniscient adversary—can flip the prediction inside $R$, at the cost of $N \approx 100\text{–}10{,}000$ noisy forward passes at inference.
- **Data Poisoning & Backdoors:** If an attacker injects poisoned labels or a subtle trigger patch paired with target class $y_t$ into as little as 0.1–1% of web-scraped training data, clean accuracy remains untouched while any test input carrying the trigger flips reliably to $y_t$. Defenses include spectral signature clustering, activation pruning, and data provenance filtering.
- **Gradient Masking (Obfuscation):** Defenses using non-differentiable preprocessing (JPEG compression, bit-depth quantization, shattered gradients) look robust against naive white-box PGD only because $\nabla_x \mathcal{L}$ vanishes or points randomly. **BPDA (Backward Pass Differentiable Approximation)** substitutes the identity Jacobian on the backward pass, and **transfer attacks** from an undefended surrogate bypass the obfuscation completely. *Red flag:* any defense claiming high PGD accuracy with zero clean-accuracy drop is almost certainly masking gradients.

---

## 3. Worked Numerical / Trace Example

Consider a binary linear logit classifier $f(x) = w^\top x + b$ with weights $w = [1.5,\; -2.0,\; 1.2,\; -1.0]$, bias $b = 0.0$, and clean input $x = [0.60,\; 0.20,\; 0.50,\; 0.30] \in [0, 1]^4$ belonging to true class $y = 1$ (positive logit means class $1$, negative means class $0$). We use logistic loss $\mathcal{L}(x, y=1) = \ln(1 + e^{-f(x)})$ and $\ell_\infty$ budget $\epsilon = 0.20$.

**Step 1 — Clean forward pass:**
$$f(x) = 1.5(0.60) - 2.0(0.20) + 1.2(0.50) - 1.0(0.30) = 0.90 - 0.40 + 0.60 - 0.30 = \mathbf{+0.80}$$
Probability $p = \sigma(0.80) = \frac{1}{1 + e^{-0.80}} = \mathbf{0.690}$ $\implies$ confidently predicts class $1$!

**Step 2 — Input gradient $\nabla_x \mathcal{L}(x, y=1)$:**
By the chain rule, $\frac{\partial \mathcal{L}}{\partial f} = \sigma(f) - 1 = 0.690 - 1 = -0.310$, so:
$$\nabla_x \mathcal{L} = (\sigma(f) - 1) \cdot w = -0.310 \times [1.5,\; -2.0,\; 1.2,\; -1.0] = \mathbf{[-0.465,\; +0.620,\; -0.372,\; +0.310]}$$

**Step 3 — One-step FGSM perturbation ($\epsilon = 0.20$):**
- $\text{sign}(\nabla_x \mathcal{L}) = [-1,\; +1,\; -1,\; +1]$.
- Adversarial perturbation $\delta = 0.20 \times [-1,\; +1,\; -1,\; +1] = [-0.20,\; +0.20,\; -0.20,\; +0.20]$.
- $x_{\text{adv}} = \text{clip}_{[0, 1]}(x + \delta) = [0.40,\; 0.40,\; 0.30,\; 0.50]$ (every coordinate shifted by at most $0.20$!).

**Step 4 — Evaluate attacked prediction:**
$$f(x_{\text{adv}}) = 1.5(0.40) - 2.0(0.40) + 1.2(0.30) - 1.0(0.50) = 0.60 - 0.80 + 0.36 - 0.50 = \mathbf{-0.34}$$
Probability $p_{\text{adv}} = \sigma(-0.34) = \mathbf{0.416}$ $\implies$ **flipped to class $0$**! Notice how the logit shifted by $\Delta f = -\epsilon \|w\|_1 = -0.20 \times (1.5 + 2.0 + 1.2 + 1.0) = \mathbf{-1.14}$: in $d = 1{,}000$ dimensions with $|w_i| \approx 0.1$, a tiny $\epsilon = 0.05$ creates a massive $-5.0$ logit swing!

---

## 4. Minimal Production / Reference Pattern

```python
from __future__ import annotations

import math
import numpy as np


def sigmoid(z: float) -> float:
    return 1.0 / (1.0 + math.exp(-max(min(z, 60.0), -60.0)))


def binary_logistic_fgsm(
    x: np.ndarray, w: np.ndarray, b: float, y_true: int, eps: float
) -> np.ndarray:
    """Single-step L_inf FGSM attack on a binary logistic classifier."""
    logit = float(np.dot(w, x) + b)
    prob = sigmoid(logit)
    # d/dz [ -y*log(p) - (1-y)*log(1-p) ] = prob - y_true
    grad_x = (prob - float(y_true)) * w
    x_adv = x + eps * np.sign(grad_x)
    return np.clip(x_adv, 0.0, 1.0)


def mlp_pgd_attack(
    x: np.ndarray,
    w1: np.ndarray,
    w2: np.ndarray,
    y_true: int,
    eps: float = 0.2,
    alpha: float = 0.05,
    steps: int = 10,
    seed: int = 0,
) -> np.ndarray:
    """Iterative L_inf PGD attack on a 2-layer ReLU binary classifier (pure NumPy)."""
    rng = np.random.default_rng(seed)
    x_adv = np.clip(x + rng.uniform(-eps, eps, size=x.shape), 0.0, 1.0)

    for _ in range(steps):
        h_pre = w1 @ x_adv
        h = np.maximum(0.0, h_pre)
        logit = float(np.dot(w2, h))
        prob = sigmoid(logit)

        d_logit = prob - float(y_true)
        d_h = d_logit * w2
        d_h_pre = d_h * (h_pre > 0.0).astype(np.float64)
        grad_x = w1.T @ d_h_pre

        x_adv = x_adv + alpha * np.sign(grad_x)
        # Project onto L_inf eps-ball around original x and valid [0, 1] box
        x_adv = x + np.clip(x_adv - x, -eps, eps)
        x_adv = np.clip(x_adv, 0.0, 1.0)
    return x_adv


def certified_l2_radius(p_top: float, p_runner_up: float, sigma: float) -> float:
    """Cohen et al. (2019) randomized smoothing certified L2 radius."""
    if not (0.5 < p_top < 1.0 and 0.0 < p_runner_up < p_top):
        return 0.0
    # Normal inverse CDF via math.erfinv-free binary search for zero dependencies
    def norm_ppf(p: float) -> float:
        lo, hi = -8.0, 8.0
        for _ in range(60):
            mid = 0.5 * (lo + hi)
            cdf = 0.5 * (1.0 + math.erf(mid / math.sqrt(2.0)))
            if cdf < p:
                lo = mid
            else:
                hi = mid
        return 0.5 * (lo + hi)

    return 0.5 * sigma * (norm_ppf(p_top) - norm_ppf(p_runner_up))


if __name__ == "__main__":
    w_lin = np.array([1.5, -2.0, 1.2, -1.0])
    x_clean = np.array([0.60, 0.20, 0.50, 0.30])
    x_fgsm = binary_logistic_fgsm(x_clean, w_lin, b=0.0, y_true=1, eps=0.20)
    print("Clean logit:", round(float(np.dot(w_lin, x_clean)), 3),
          "FGSM logit:", round(float(np.dot(w_lin, x_fgsm)), 3))

    rng = np.random.default_rng(7)
    w1, w2 = rng.normal(0, 0.8, size=(8, 4)), rng.normal(0, 0.8, size=8)
    x_pgd = mlp_pgd_attack(x_clean, w1, w2, y_true=1, eps=0.2, alpha=0.05, steps=10)
    print("Max L_inf delta:", round(float(np.max(np.abs(x_pgd - x_clean))), 4))
    print("Certified L2 radius (sigma=0.25, pA=0.90, pB=0.08):", round(certified_l2_radius(0.90, 0.08, 0.25), 4))
```

---

## 5. Failure Modes, Tradeoffs & Reality

| Failure Mode | Symptom | Root Cause | Fix |
|---|---|---|---|
| **Gradient masking illusion** | FGSM/PGD attack fails completely while clean accuracy stays 95%+ | Non-differentiable preprocessing or saturating logits hide gradients | Test with **BPDA**, EOT (for randomness), and **transfer attacks** from an undefended surrogate |
| **FGSM-only overfitting** | Model resists 1-step FGSM (`eps=8/255`) but collapses under 20-step PGD | Network learns jagged local decision boundaries ("catastrophic overfitting") | Train with multi-step PGD ($K \ge 7$) or GradAlign regularizer, and evaluate against **AutoAttack** |
| **Wrong threat model** | Fraud/abuse team spends $5\times$ training cost on $\ell_\infty$ PGD, evasion persists | Real fraudsters make large **semantic** moves (splitting amounts, new devices), not $\ell_\infty$ jitter | Prioritize costly-to-fake features (device age, graph velocity), rate-limiting, and continuous adversarial retraining |
| **Unverified web data poisoning** | Clean val metrics are normal, but a hidden trigger word/patch forces one class | Backdoor samples slipped into scraped training data or crowd labels | Run dataset deduplication, spectral/clustering outlier scans, and source provenance checks |
| **Randomized smoothing latency** | Certified $\ell_2$ defense blows 50 ms inference SLA | Running 1,000+ Monte Carlo Gaussian draws per input is $1000\times$ slower | Reserve randomized smoothing for offline/high-stakes audits or small batch verification |

**What breaks first in practice:** **evaluating defenses against weak non-adaptive attacks and ignoring semantic evasion.** In production security (spam, fraud, malware), attackers query your black-box API or inspect public behavior and adapt *semantic* features—rate-limiting, query-anomaly detection, and downweighting easily spoofed features outperform $\ell_\infty$ adversarial training almost every time.

---

## 6. Interview Angles

### [Easy] Why do adversarial examples exist in models with 99% test accuracy, and why doesn't collecting more clean data eliminate them?
Standard training minimizes expected loss on the natural data distribution $p(x, y)$, leaving vast regions of the surrounding $\epsilon$-ball unconstrained in high dimensions. Moreover, Ilyas et al. showed that datasets contain genuinely predictive **non-robust features**—subtle correlations across many dimensions that improve clean test accuracy (and therefore are learned regardless of sample size) yet can be flipped with tiny $\ell_\infty$ perturbations. More clean data improves average generalization, not worst-case $\epsilon$-ball smoothness.

**Cross-questions to expect:**
- *Why do adversarial examples transfer across completely different model architectures?* — Different architectures trained on the same dataset latch onto the same underlying non-robust predictive features, so perturbations pushing along those directions fool both models.
- *Why does FGSM use `sign(grad)` instead of raw `grad`?* — Taking `sign` produces an $\ell_\infty$-bounded step of exact magnitude $\epsilon$ along every coordinate, maximizing the linear perturbation $w^\top \delta$ under the $\|\delta\|_\infty \le \epsilon$ constraint.

**Trap:** Saying "adversarial examples happen because the model overfit." Well-regularized models with tiny train-test gaps remain highly vulnerable.

### [Medium] A team proposes defending their classifier by passing images through JPEG compression + bit rounding before inference, reporting 92% robust accuracy with zero clean-accuracy drop. Do you trust it?
No—a defense claiming high robustness with zero clean-accuracy cost is the classic signature of **gradient masking (obfuscation)**. Bit rounding and JPEG quantization are non-differentiable (piecewise constant), so standard white-box PGD gets zero gradients and fails to optimize. To audit it properly: (1) apply **BPDA** (replace the non-differentiable preprocessing step with the identity function in the backward pass), (2) run **black-box transfer attacks** from an undefended surrogate model, and (3) check that attack success rises monotonically with PGD iterations and $\epsilon$. Both tests routinely collapse masked defenses back toward 0% robust accuracy.

**Cross-questions to expect:**
- *How do you distinguish true robustness from gradient masking experimentally?* — Compare white-box PGD vs. black-box/transfer attacks: if black-box attacks succeed *more* often than white-box gradient attacks, gradients are masked.
- *What defense actually provides a mathematical guarantee without relying on attack heuristics?* — **Randomized smoothing**, which certifies an exact $\ell_2$ radius via noisy majority voting.

**Trap:** Relying on standard PyTorch `.backward()` through non-differentiable layers as proof of robustness.

### [Hard] Your fraud model is being bypassed by attackers. Security asks you to add 10-step PGD adversarial training. Push back or accept, and design the defense.
Push back on $\ell_\infty$ PGD adversarial training first: $\ell_p$-norm perturbations model imperceptible continuous jitter (pixel noise), whereas fraudsters execute **semantic, asymmetric moves**—splitting USD 12,000 wires into two USD 6,000 transfers, cycling residential proxies, or aging synthetic accounts. Spending $5\text{–}10\times$ training compute on $\ell_\infty$ PGD protects the wrong geometry. Instead:
1. **Model asymmetric attacker cost:** Partition features by manipulation cost; downweight easily spoofed features (user-agent, self-reported fields) and anchor on high-cost behavioral/graph signals (device age, merchant graph velocity, cross-account links).
2. **Enforce query & abuse telemetry:** Rate-limit and detect black-box probing patterns (rapid boundary-probing sequences from single API keys/subnets).
3. **Continuous adversarial retraining + honeypots:** Feed confirmed evasion patterns and delayed chargebacks into a fast retraining cadence rather than assuming static robustness. (Only use $\ell_p$ PGD if a perceptual sub-model such as document OCR or liveness face verification is directly exposed.)

**Cross-questions to expect:**
- *How do you measure success when the adversary adapts?* — Track **attacker financial cost / friction to evade** and time-windowed evasion recall on newly observed fraud vectors, not static offline PGD accuracy.
- *What if a feature is your #1 predictor by SHAP importance today, yet trivial for an attacker to fake?* — Remove or heavily regularize it (or replace it with a rate-limited/verified signal); historical predictive power evaporates as soon as adversaries discover the rule.

**Trap:** Applying academic $\ell_\infty$ adversarial training blindly to tabular business ML without analyzing the actual attack surface.

---

## 7. Takeaways & Connections

- **State the threat model first:** Specify knowledge (white/black/transfer), budget ($\ell_\infty/\ell_2/\ell_0$/semantic), goal, and timing (evasion vs. poisoning).
- **PGD + BPDA + transfer** are the minimum evaluation suite; never trust FGSM-only numbers or zero-cost "robustness" (suspect gradient masking).
- **Match defenses to real attack surfaces:** PGD training or randomized smoothing for perceptual $\ell_p$ threats; attacker-cost modeling, rate-limiting, and continuous retraining for adaptive tabular fraud/abuse.
- **Connections:** See [01 — Privacy & Fairness](01-privacy-and-fairness.md) for adversarial *debiasing* and membership inference; see [03 — Governance, Safety & LLM Bridge](03-governance-safety-and-llm-bridge.md) and [`../../ai-engineering/15-safety-security-and-governance/01-prompt-injection-and-jailbreaks.md`](../../ai-engineering/15-safety-security-and-governance/01-prompt-injection-and-jailbreaks.md) for LLM prompt injection and jailbreak threat models.
