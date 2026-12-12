---
module: "01 — Math Foundations"
topic: "Core ML Derivations"
subtopic: "OLS, Ridge MAP, Logistic BCE, Softmax Jacobian, SVM KKT, GMM/EM ELBO & PCA"
prerequisites: ["01-linear-algebra-and-matrix-calculus.md", "02-probability-and-distributions.md", "04-optimization-and-loss-landscapes.md"]
difficulty: "advanced"
tags: ["derivations", "normal-equation", "ridge", "logistic-regression", "softmax", "svm-kkt", "elbo", "pca"]
status: "unread"
---
# Core ML Derivations

```mermaid
flowchart LR
    OBJ["Objective L(theta)"] -->|"Set grad = 0"| CF["Closed Form: OLS, Ridge, PCA Eigenvectors"]
    OBJ -->|"Conjugate loss + link"| GRAD["Clean Gradients: Logistic (y_hat - y), Softmax (s - e_y)"]
    OBJ -->|"Inequality constraints"| KKT["Lagrangian + KKT -> SVM Dual & Support Vectors"]
    OBJ -->|"Intractable latent log p(x)"| ELBO["Jensen -> ELBO -> E-step / M-step"]
```

## 1. The Problem & Intuition

At work, PyTorch autograd and `scikit-learn` compute derivatives and matrix solves automatically. Yet interviews repeatedly put you in front of a blank whiteboard and ask you to derive the Normal Equation, Softmax Jacobian, or KKT conditions by hand—not to test rote algebra, but because **every major numerical instability and modeling design rule sits visibly inside the simplified formula**.

Deriving these seven canonical results reveals *why* Ridge fixes collinearity, *why* `CrossEntropyLoss` expects raw logits rather than probabilities, *why* MSE stalls with a sigmoid output, *why* only support vectors determine an SVM boundary, and *why* EM monotonically tightens a lower bound on log-likelihood.

## 2. First-Principles Mechanics

### 1. OLS Normal Equation and Convexity

Minimize squared error $\mathcal{L}(\theta) = \|X\theta - \mathbf{y}\|_2^2 = \theta^T X^T X \theta - 2\mathbf{y}^T X \theta + \mathbf{y}^T \mathbf{y}$:

$$\nabla_\theta \mathcal{L} = 2 X^T X \theta - 2 X^T \mathbf{y} = 0 \implies \hat{\theta}_{\text{OLS}} = (X^T X)^{-1} X^T \mathbf{y}$$

Since the Hessian is $H = 2X^T X \succeq 0$, the loss is convex. However, inverting $X^T X$ costs $O(d^3)$ (prohibitive when $d \gtrsim 10^4$, where $O(nd)$ GD wins) and fails whenever columns are linearly dependent ($\det(X^T X) = 0$).

### 2. Ridge Regression Closed Form and Gaussian MAP Equivalence

Minimize $\mathcal{L}_{\text{ridge}}(\theta) = \|X\theta - \mathbf{y}\|_2^2 + \lambda \|\theta\|_2^2$ with $\lambda > 0$. Setting gradient $2(X^T X + \lambda I)\theta - 2X^T \mathbf{y} = 0$ yields:

$$\hat{\theta}_{\text{ridge}} = (X^T X + \lambda I)^{-1} X^T \mathbf{y}$$

Every eigenvalue of $X^T X$ is $\ge 0$, so adding $\lambda I$ shifts all eigenvalues to $\mu_i + \lambda \ge \lambda > 0$: **$(X^T X + \lambda I)$ is strictly positive definite and always invertible**, even under exact multicollinearity or $d > n$. Dividing by $2\sigma^2$ matches maximizing log-posterior under $y \mid X, \theta \sim \mathcal{N}(X\theta, \sigma^2 I)$ and prior $\theta \sim \mathcal{N}(0, \tau^2 I)$ with $\lambda = \sigma^2 / \tau^2$.

### 3. Logistic Regression BCE Gradient (and Why Sigmoid + MSE Stalls)

For $z = \mathbf{w}^T \mathbf{x} + b$, $\hat{y} = \sigma(z) = (1 + e^{-z})^{-1}$ (note $\sigma'(z) = \hat{y}(1 - \hat{y})$), and binary cross-entropy $L = -[y\log \hat{y} + (1 - y)\log(1 - \hat{y})]$:

$$\frac{\partial L}{\partial z} = \frac{\partial L}{\partial \hat{y}} \cdot \frac{\partial \hat{y}}{\partial z} = \left(-\frac{y}{\hat{y}} + \frac{1-y}{1-\hat{y}}\right)\hat{y}(1-\hat{y}) = -y(1-\hat{y}) + (1-y)\hat{y} = \hat{y} - y$$

$$\implies \frac{\partial L}{\partial \mathbf{w}} = (\hat{y} - y)\mathbf{x}, \quad \frac{\partial L}{\partial b} = \hat{y} - y$$

The sigmoid derivative $\hat{y}(1-\hat{y})$ cancels out cleanly because Bernoulli NLL and the logit link are canonical conjugates. By contrast, **MSE with sigmoid** $L_{\text{MSE}} = \frac{1}{2}(\hat{y}-y)^2$ gives $\frac{\partial L_{\text{MSE}}}{\partial z} = (\hat{y}-y)\hat{y}(1-\hat{y})$: when the model is maximally wrong ($\hat{y} \to 0, y = 1$), $\hat{y}(1-\hat{y}) \to 0$ kills the gradient.

### 4. Softmax Jacobian and Cross-Entropy Cancellation

For $s_i = e^{z_i} / \sum_k e^{z_k}$, differentiating by quotient rule splits into diagonal ($i=j$) and off-diagonal ($i \neq j$) terms:

$$\frac{\partial s_i}{\partial z_j} = \begin{cases} s_i(1 - s_i) & i = j \\ -s_i s_j & i \neq j \end{cases} \quad \Longleftrightarrow \quad \frac{\partial \mathbf{s}}{\partial \mathbf{z}} = \operatorname{diag}(\mathbf{s}) - \mathbf{s}\mathbf{s}^T$$

With cross-entropy $L = -\log s_y$ for true class $y$:

$$\frac{\partial L}{\partial z_i} = -\frac{1}{s_y} \frac{\partial s_y}{\partial z_i} = \begin{cases} -\frac{1}{s_y} \cdot s_y(1-s_y) = s_y - 1 & i = y \\ -\frac{1}{s_y} \cdot (-s_y s_i) = s_i & i \neq y \end{cases} \quad \Longleftrightarrow \quad \nabla_{\mathbf{z}} L = \mathbf{s} - \mathbf{e}_y$$

Computing `log_softmax` directly from logits (`z - max(z) - log(sum(exp(z - max(z))))`) avoids overflow/underflow before cancelling cleanly to prediction minus one-hot target.

### 5. SVM Primal, Dual, and KKT Complementary Slackness

Maximizing geometric margin $2/\|\mathbf{w}\|_2$ on separable data $(x_i, y_i \in \{\pm 1\})$ gives the convex **primal**:

$$\min_{\mathbf{w}, b} \frac{1}{2}\|\mathbf{w}\|_2^2 \quad \text{s.t.} \quad y_i(\mathbf{w}^T \mathbf{x}_i + b) \ge 1\;\forall i$$

Introduce Lagrange multipliers $\alpha_i \ge 0$: $\mathcal{L}(\mathbf{w}, b, \boldsymbol{\alpha}) = \frac{1}{2}\|\mathbf{w}\|_2^2 - \sum_i \alpha_i [y_i(\mathbf{w}^T \mathbf{x}_i + b) - 1]$. Setting $\nabla_{\mathbf{w}}\mathcal{L} = 0$ and $\partial_b \mathcal{L} = 0$ yields $\mathbf{w} = \sum_i \alpha_i y_i \mathbf{x}_i$ and $\sum_i \alpha_i y_i = 0$. Substituting back gives the **dual** (maximizing over $\alpha_i \ge 0$ subject to $\sum_i \alpha_i y_i = 0$):

$$\max_{\boldsymbol{\alpha}} \sum_{i=1}^n \alpha_i - \frac{1}{2}\sum_{i,j} \alpha_i \alpha_j y_i y_j (\mathbf{x}_i^T \mathbf{x}_j)$$

By **KKT complementary slackness**, $\alpha_i \,[y_i(\mathbf{w}^T \mathbf{x}_i + b) - 1] = 0$: points strictly outside the margin ($y_i(\mathbf{w}^T\mathbf{x}_i + b) > 1$) must have $\alpha_i = 0$. Only **support vectors** on the margin boundary ($\alpha_i > 0$) define $\mathbf{w}$, and replacing $\mathbf{x}_i^T \mathbf{x}_j$ with a PSD Mercer kernel $k(\mathbf{x}_i, \mathbf{x}_j)$ yields the kernel trick.

### 6. GMM / EM via Jensen's Inequality and the ELBO

To maximize intractable latent marginal log-likelihood $\log p_\theta(\mathbf{x}) = \log \sum_z p_\theta(\mathbf{x}, z)$ (or integral over $z$), introduce an auxiliary distribution $q(z)$ and apply **Jensen's inequality** to concave $\log$:

$$\log p_\theta(\mathbf{x}) = \log \mathbb{E}_{z \sim q}\!\left[\frac{p_\theta(\mathbf{x}, z)}{q(z)}\right] \ge \underbrace{\mathbb{E}_{q}\!\left[\log \frac{p_\theta(\mathbf{x}, z)}{q(z)}\right]}_{\text{ELBO}(q, \theta)} = \mathbb{E}_q[\log p_\theta(\mathbf{x} \mid z)] - D_{\text{KL}}(q(z) \,\|\, p(z))$$

Algebraic identity: $\log p_\theta(\mathbf{x}) = \text{ELBO}(q, \theta) + D_{\text{KL}}(q(z) \,\|\, p_\theta(z \mid \mathbf{x}))$.
- **E-step (GMM responsibilities):** Fix $\theta$, set $q(z) = p_\theta(z \mid \mathbf{x})$ so $D_{\text{KL}} = 0$ and the ELBO equals $\log p_\theta(\mathbf{x})$ tightly.
- **M-step:** Fix $q$, maximize $\mathbb{E}_q[\log p_\theta(\mathbf{x}, z)]$ wrt $\theta$ (closed-form updates for GMM means, covariances, and mixing weights), guaranteeing $\log p_\theta(\mathbf{x})$ never decreases.

### 7. PCA Variance Maximization via Lagrange Multiplier

Given centered covariance $C = \frac{1}{n-1}X^T X$, maximize projected variance $\mathbf{v}^T C \mathbf{v}$ subject to unit length $\mathbf{v}^T \mathbf{v} = 1$:

$$\mathcal{L}(\mathbf{v}, \lambda) = \mathbf{v}^T C \mathbf{v} - \lambda(\mathbf{v}^T \mathbf{v} - 1) \implies \nabla_{\mathbf{v}}\mathcal{L} = 2C\mathbf{v} - 2\lambda \mathbf{v} = 0 \implies C\mathbf{v} = \lambda \mathbf{v}$$

Left-multiplying by $\mathbf{v}^T$ gives $\mathbf{v}^T C \mathbf{v} = \lambda$, proving that the **unit eigenvector with largest eigenvalue $\lambda_1$** maximizes projected variance.

*(For transformer-specific derivations—scaled dot-product attention $\nabla Q, \nabla K, \nabla V$, why $1/\sqrt{d_k}$ prevents softmax saturation, and RoPE rotary embeddings—see [`03 — Self-Attention and Multi-Head Attention`](../../ai-engineering/08-transformer-and-nlp-foundations/03-self-attention-and-multi-head-attention.md) and [`05 — Positional Encodings & Context Extension`](../../ai-engineering/08-transformer-and-nlp-foundations/05-positional-encodings-and-context-extension.md). For multi-layer backpropagation and BatchNorm backward passes, see [05 — Deep Learning Core](../05-deep-learning-core/README.md).)*

## 3. Worked Numerical / Trace Example

**Part A — Collinear Ridge vs. OLS Breakdown:**
Let $X = \begin{bmatrix} 1 & 2 \\ 2 & 4 \end{bmatrix}$ and $\mathbf{y} = \begin{bmatrix} 3 \\ 6 \end{bmatrix}$. Column 2 equals $2\times$ Column 1, so $X^T X = \begin{bmatrix} 5 & 10 \\ 10 & 20 \end{bmatrix}$ has $\det(X^T X) = 100 - 100 = 0$: **OLS normal equation has no inverse**.

Now add Ridge $\lambda = 1$:
- $X^T X + \lambda I = \begin{bmatrix} 6 & 10 \\ 10 & 21 \end{bmatrix}$, $\det = 6(21) - 100 = 26 > 0$ (invertible!).
- $X^T \mathbf{y} = \begin{bmatrix} 1(3)+2(6) \\ 2(3)+4(6) \end{bmatrix} = \begin{bmatrix} 15 \\ 30 \end{bmatrix}$.
- Closed-form Ridge solution:
  $$\hat{\theta}_{\text{ridge}} = \frac{1}{26}\begin{bmatrix} 21 & -10 \\ -10 & 6 \end{bmatrix}\begin{bmatrix} 15 \\ 30 \end{bmatrix} = \frac{1}{26}\begin{bmatrix} 315 - 300 \\ -150 + 180 \end{bmatrix} = \begin{bmatrix} 15/26 \\ 30/26 \end{bmatrix} \approx \begin{bmatrix} 0.5769 \\ 1.1538 \end{bmatrix}$$

**Part B — Softmax + Cross-Entropy Logit Gradient:**
Let logits $\mathbf{z} = [2.0, 1.0, 0.0]^T$ and true class $y = 0$:
- $e^{\mathbf{z}} = [7.3891,\; 2.7183,\; 1.0000]^T$, sum $= 11.1074$.
- Probabilities $\mathbf{s} = [0.6652,\; 0.2447,\; 0.0900]^T$.
- Cross-entropy loss $L = -\ln(0.6652) = 0.4076$.
- Analytical logit gradient $\nabla_{\mathbf{z}} L = \mathbf{s} - [1, 0, 0]^T = [-0.3348,\; +0.2447,\; +0.0900]^T$ (notice components sum to $0.000$, because shifting all logits by a constant leaves softmax unchanged).

## 4. Minimal Production / Reference Pattern

```python
from __future__ import annotations

import numpy as np


def softmax_ce_loss_and_grad(logits: np.ndarray, target_idx: int) -> tuple[float, np.ndarray]:
    """Numerically stable log-sum-exp cross-entropy loss and exact logit gradient (s - e_y)."""
    shifted = logits - np.max(logits)
    exp_z = np.exp(shifted)
    probs = exp_z / np.sum(exp_z)
    loss = float(-np.log(max(probs[target_idx], 1e-15)))
    grad = probs.copy()
    grad[target_idx] -= 1.0
    return loss, grad


def finite_diff_check(logits: np.ndarray, target_idx: int, h: float = 1e-6) -> float:
    """Verify analytical softmax+CE gradient against central finite differences."""
    _, analytic = softmax_ce_loss_and_grad(logits, target_idx)
    numeric = np.zeros_like(logits)
    for i in range(len(logits)):
        e = np.zeros_like(logits)
        e[i] = h
        loss_plus, _ = softmax_ce_loss_and_grad(logits + e, target_idx)
        loss_minus, _ = softmax_ce_loss_and_grad(logits - e, target_idx)
        numeric[i] = (loss_plus - loss_minus) / (2.0 * h)
    return float(np.max(np.abs(analytic - numeric)))


if __name__ == "__main__":
    z = np.array([2.0, 1.0, 0.0], dtype=np.float64)
    loss_val, grad_z = softmax_ce_loss_and_grad(z, target_idx=0)
    print(f"Loss={loss_val:.4f}, Grad={np.round(grad_z, 4)}")
    print("Max finite-diff error:", f"{finite_diff_check(z, 0):.2e}")

    x = np.array([[1.0, 2.0], [2.0, 4.0]])
    y = np.array([3.0, 6.0])
    lam = 1.0
    theta_ridge = np.linalg.solve(x.T @ x + lam * np.eye(2), x.T @ y)
    print("Collinear Ridge solution:", np.round(theta_ridge, 4))
```

## 5. Failure Modes, Tradeoffs & Reality

| Failure Mode | Symptom | Root Cause | Fix |
|---|---|---|---|
| **Softmax Overflow / Underflow** | `NaN` in cross-entropy for large logits (e.g., $z = 100$) | Computing `exp(z)` directly instead of subtracting `max(z)` | Use log-sum-exp trick (`F.cross_entropy` on raw logits) |
| **Double-Applying Softmax** | Training loss stalls or probabilities distort | Passing `softmax(logits)` into `nn.CrossEntropyLoss` (which applies `log_softmax` again) | Feed raw unnormalized logits into `CrossEntropyLoss` |
| **Explicit `(X^T X)^{-1}` Inversion** | `LinAlgError` or high condition-number precision loss | Collinear features or explicit matrix inversion instead of linear solver | Use `np.linalg.lstsq` (SVD-based) or `solve(X.T @ X + lam * I, X.T @ y)` |
| **Unregularized EM Covariance Collapse** | GMM log-likelihood spikes to $+\infty$ | A Gaussian component shrinks onto a single point ($\sigma_k \to 0$) | Add diagonal variance floor $\Sigma_k + \epsilon I$ or MAP conjugate prior |

**What breaks first in practice:** **Double softmax** and **naive `exp(z)` overflow** in custom loss functions, closely followed by **trying to materialize $(X^T X)^{-1}$** directly instead of calling a regularized linear solver (`lstsq` or Cholesky/QR).

## 6. Interview Angles

### [Easy] Why do PyTorch's `BCEWithLogitsLoss` and `CrossEntropyLoss` take raw logits rather than probabilities?

Two reasons: (1) **Numerical stability**—computing `log(softmax(z))` via the log-sum-exp shift `z - max(z)` avoids `exp` overflow and `log(0)` underflow; (2) **Gradient cancellation**—the derivative wrt logits collapses cleanly to $\hat{y} - y$ (or $\mathbf{s} - \mathbf{e}_y$), avoiding dividing by small probabilities $\hat{y}$ and multiplying by tiny $\hat{y}(1-\hat{y})$.

**Cross-questions to expect:** Show algebraically how sigmoid + MSE stalls when $\hat{y} \approx 0$ and $y = 1$.

**Trap:** Applying `F.softmax` in `model.forward()` and then calling `nn.CrossEntropyLoss()` in the training loop.

### [Medium] Derive the Ridge closed-form solution and explain two independent reasons why $\lambda I$ fixes OLS failure modes.

Minimizing $\|X\theta - \mathbf{y}\|_2^2 + \lambda \|\theta\|_2^2$ gives $(X^T X + \lambda I)\theta = X^T \mathbf{y}$. First, **linear algebraically**, every eigenvalue $\mu_i$ of $X^T X$ is $\ge 0$, so adding $\lambda > 0$ guarantees eigenvalues $\ge \lambda > 0$, making the matrix strictly positive definite and invertible under collinearity or $d > n$. Second, **probabilistically**, it equals MAP estimation with a Gaussian prior $\theta \sim \mathcal{N}(0, (\sigma^2/\lambda)I)$, shrinking high-variance directions.

**Cross-questions to expect:** Should you penalize the bias/intercept term $\theta_0$? (No—penalizing the intercept shifts predictions away from the sample mean; center targets or exclude $\theta_0$ from $\lambda I$.)

**Trap:** Applying Ridge without standardizing features first—penalty $\lambda \|\theta\|_2^2$ unfairly crushes small-unit features whose weights have larger numerical scale.

### [Hard] In EM / VAEs, prove why the E-step closes the gap between the ELBO and $\log p_\theta(\mathbf{x})$, and explain what goes wrong if the variational family $q_\phi(z \mid x)$ is too restrictive.

Writing $\log p_\theta(\mathbf{x}) - \text{ELBO}(q, \theta) = \mathbb{E}_q\!\left[\log \frac{p_\theta(\mathbf{x})}{p_\theta(\mathbf{x}, z)/q(z)}\right] = \mathbb{E}_q\!\left[\log \frac{q(z)}{p_\theta(z \mid \mathbf{x})}\right] = D_{\text{KL}}(q(z) \,\|\, p_\theta(z \mid \mathbf{x})) \ge 0$. In exact EM (like GMMs), the posterior $p_\theta(z \mid \mathbf{x})$ is tractable, so the E-step sets $q(z) = p_\theta(z \mid \mathbf{x})$ to make $D_{\text{KL}} = 0$ and the bound exact. In VAEs, $q_\phi$ is restricted to e.g. a diagonal Gaussian; if the true posterior is multimodal or correlated, $D_{\text{KL}}(q_\phi \| p_\theta) > 0$ leaves a permanent **amortization/approximation gap**, causing the decoder to blur across modes.

**Cross-questions to expect:** Why does Jensen's inequality point $\log \mathbb{E}[\cdot] \ge \mathbb{E}[\log \cdot]$ instead of $\le$? (Because $\log$ is concave.)

**Trap:** Thinking the M-step increases the ELBO only—because the E-step made the bound exact at $\theta^{(t)}$, increasing the ELBO wrt $\theta$ guarantees $\log p_{\theta^{(t+1)}}(\mathbf{x}) \ge \log p_{\theta^{(t)}}(\mathbf{x})$.

## 7. Takeaways & Connections

- **Canonical cancellations power stable training:** Logit + cross-entropy yields $\hat{y} - y$; never separate the link and the loss numerically.
- **Regularization and constraints share one geometry:** Ridge ($\lambda I$) guarantees PD inversion and MAP shrinkage; KKT complementary slackness isolates SVM support vectors; Lagrange unit-norm constraints yield PCA eigenvectors.
- **Keep a finite-difference check handy:** Whenever you write a custom gradient or layer, 10 lines of central-difference checking catch sign and factor bugs immediately.
- **Continue Into Applied & Modern Modules:**
  - [02 — Data](../02-data/README.md) · [03 — Classical ML](../03-classical-ml/README.md) · [05 — Deep Learning Core](../05-deep-learning-core/README.md)
  - Transformer Attention & RoPE Derivations: [`03 — Self-Attention and Multi-Head Attention`](../../ai-engineering/08-transformer-and-nlp-foundations/03-self-attention-and-multi-head-attention.md) & [`05 — Positional Encodings & Context Extension`](../../ai-engineering/08-transformer-and-nlp-foundations/05-positional-encodings-and-context-extension.md)
