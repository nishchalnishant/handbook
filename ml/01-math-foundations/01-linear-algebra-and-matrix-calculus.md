---
module: "01 — Math Foundations"
topic: "Linear Algebra and Matrix Calculus"
subtopic: "Spectral Geometry, SVD/PCA, Jacobians, Hessians, Conditioning & Einsum Shapes"
prerequisites: ["../00-overview/01-ml-engineering-landscape.md"]
difficulty: "intermediate"
tags: ["linear-algebra", "svd", "pca", "jacobian", "hessian", "condition-number"]
status: "unread"
---
# Linear Algebra and Matrix Calculus

```mermaid
flowchart LR
    X["Data Matrix X (n x d)"] -->|"Center & Factorize"| SVD["SVD: X = U Sigma V^T"]
    SVD -->|"Top-k right vectors V_k"| PCA["PCA Subspace (Rank-k)"]
    SVD -->|"Ratio sigma_max / sigma_min"| COND["Condition Number kappa(X)"]
    LOSS["Scalar Loss L(theta)"] -->|"First derivatives"| JAC["Gradient / Jacobian (Backprop)"]
    LOSS -->|"Second derivatives"| HESS["Hessian H (Curvature & Conditioning)"]
```

## 1. The Problem & Intuition

Every dataset you train on is a cloud of $n$ points in $d$-dimensional space, and every linear layer, covariance matrix, or kernel is a **geometric operator** acting on that cloud—rotating it, stretching it along certain axes, or projecting it onto a lower-dimensional subspace. Without that geometric lens, linear algebra reduces to brittle index arithmetic, and production numerical failures become mysterious.

Two concrete failures force practitioners back to linear algebra and matrix calculus:
1. **Ill-conditioned features and singular inversions:** You add correlated features (for example, `price_usd`, `price_eur`, and `total_with_tax`) to a linear model and solve the normal equation $(X^T X)^{-1} X^T y$. Suddenly weights explode to $\pm 10^6$ or training diverges, because forming $X^T X$ **squares the condition number** $\kappa(X)$ and turns slight collinearity into near-singularity.
2. **Stalled or exploding neural gradients:** Backpropagation multiplies layer Jacobians backward across depth, while optimization steps move against a gradient scaled by a single learning rate across directions whose **Hessian curvatures** differ by $10^4\times$. Knowing Jacobian shapes, positive semi-definiteness (PSD), and singular value spectra lets you diagnose whether a failure comes from feature scaling, vanishing singular values, or shape broadcasting bugs.

## 2. First-Principles Mechanics

### Eigenvalues, Spectral Theorem, and Covariance Geometry

For a square matrix $A \in \mathbb{R}^{d \times d}$, most vectors rotate when multiplied by $A$. **Eigenvectors** are the invariant directions that $A$ only scales:

$$A\mathbf{v} = \lambda \mathbf{v}, \quad \mathbf{v} \neq \mathbf{0}$$

Two identities follow immediately from the characteristic polynomial $\det(A - \lambda I) = 0$: $\sum_i \lambda_i = \operatorname{tr}(A)$ and $\prod_i \lambda_i = \det(A)$. When $A$ is **symmetric** ($A = A^T$), the **Spectral Theorem** guarantees that all eigenvalues are real and eigenvectors from distinct eigenvalues are orthogonal, giving $A = Q \Lambda Q^T$ with $Q^T Q = I$. Because a centered sample covariance matrix $C = \frac{1}{n-1} X^T X$ is symmetric and satisfies $\mathbf{u}^T C \mathbf{u} = \frac{1}{n-1}\|X\mathbf{u}\|_2^2 \ge 0$, every covariance matrix is **positive semi-definite (PSD)** with $\lambda_i \ge 0$—meaning variance along any direction $\mathbf{u}$ is non-negative.

### Singular Value Decomposition (SVD) and PCA Stability

Real data matrices $X \in \mathbb{R}^{n \times d}$ are rectangular, so eigendecomposition does not apply directly to $X$. **SVD** factorizes any matrix $X$ into orthonormal input directions $V$, orthonormal output directions $U$, and non-negative singular values $\sigma_1 \ge \sigma_2 \ge \cdots \ge \sigma_r \ge 0$:

$$X = U \Sigma V^T, \quad U \in \mathbb{R}^{n \times n},\; \Sigma \in \mathbb{R}^{n \times d},\; V \in \mathbb{R}^{d \times d}$$

By the **Eckart–Young–Mirsky theorem**, keeping only the top $k$ singular triplets gives the closest rank-$k$ matrix $X_k = U_k \Sigma_k V_k^T$ in Frobenius and spectral norm, with squared approximation error $\|X - X_k\|_F^2 = \sum_{i > k} \sigma_i^2$. Substituting $X = U \Sigma V^T$ into the covariance matrix yields:

$$C = \frac{1}{n-1} X^T X = V \left(\frac{\Sigma^T \Sigma}{n-1}\right) V^T$$

This proves why PCA uses SVD of the centered data matrix $X$ instead of eigendecomposing $X^T X$: the principal axes $V$ are identical and $\lambda_i = \sigma_i^2 / (n-1)$, **but forming $X^T X$ squares the condition number** $\kappa(X^T X) = (\sigma_{\max}/\sigma_{\min})^2 = \kappa(X)^2$, squaring floating-point rounding error.

### Jacobians, Hessians, PSD Matrices, and Norms

| Mathematical Object | Definition & Shape | Role in ML & Optimization |
|---|---|---|
| **Gradient** $\nabla_{\mathbf{x}} f$ | $f: \mathbb{R}^d \to \mathbb{R}$, vector in $\mathbb{R}^d$ | Steepest ascent direction; parameter updates step along $-\nabla_\theta L$ |
| **Jacobian** $J_f(\mathbf{x})$ | $f: \mathbb{R}^n \to \mathbb{R}^m$, $J_{ij} = \frac{\partial f_i}{\partial x_j} \in \mathbb{R}^{m \times n}$ | Chain rule across layers; reverse-mode autodiff computes vector-Jacobian products $\mathbf{v}^T J$ without materializing $J$ |
| **Hessian** $H_f(\mathbf{x})$ | $f: \mathbb{R}^d \to \mathbb{R}$, $H_{ij} = \frac{\partial^2 f}{\partial x_i \partial x_j} \in \mathbb{R}^{d \times d}$ | Local curvature: $H \succ 0$ is a strict minimum, mixed-sign eigenvalues indicate a saddle point |
| **PSD Matrix** $A \succeq 0$ | Symmetric with $\mathbf{x}^T A \mathbf{x} \ge 0\;\forall\mathbf{x}$ ($\lambda_i \ge 0$) | Required for covariance matrices, valid Mercer kernel Gram matrices $K_{ij} = k(x_i, x_j)$, and convex loss Hessians |
| **Condition Number** $\kappa(A)$ | $\sigma_{\max}(A) / \sigma_{\min}(A)$ | Controls GD zigzagging and linear-solver precision loss ($\sim \log_{10}\kappa$ digits lost) |
| **$L_1$ vs. $L_2$ Norm** | $\|\mathbf{w}\|_1 = \sum_i |w_i|$ vs. $\|\mathbf{w}\|_2 = \sqrt{\sum_i w_i^2}$ | $L_1$ unit ball is a diamond with axis-aligned corners (drives exact zeros / sparsity); $L_2$ ball is spherical (uniform shrinkage) |

### Broadcasting and Einstein Summation (`einsum`) Mechanics

In NumPy and PyTorch, shape bugs often slip through silently because **broadcasting** aligns trailing dimensions right-to-left (stretching size-1 axes automatically). Adding a `(n,)` vector to an `(n, 1)` column vector produces an `(n, n)` outer matrix instead of raising an error. Using explicit **Einstein summation** (`einsum`) prevents silent broadcasts by naming every axis: e.g., batched bilinear score `btd,bTd->btT` for attention $Q K^T$ makes batch (`b`), query position (`t`), key position (`T`), and head dimension (`d`) explicit and self-documenting.

## 3. Worked Numerical / Trace Example

Consider a centered dataset $X \in \mathbb{R}^{4 \times 2}$ with $n = 4$ samples and $d = 2$ features:

$$X = \begin{bmatrix} 3 & 3 \\ 1 & -1 \\ -1 & 1 \\ -3 & -3 \end{bmatrix}$$

Check column centering: $(3+1-1-3)/4 = 0$ and $(3-1+1-3)/4 = 0$.

1. **Compute $X^T X$ and Sample Covariance $C$:**
   $$(X^T X)_{11} = 9 + 1 + 1 + 9 = 20, \quad (X^T X)_{12} = 9 - 1 - 1 + 9 = 16, \quad (X^T X)_{22} = 20$$
   $$X^T X = \begin{bmatrix} 20 & 16 \\ 16 & 20 \end{bmatrix}, \quad C = \frac{1}{n-1} X^T X = \frac{1}{3} \begin{bmatrix} 20 & 16 \\ 16 & 20 \end{bmatrix}$$

2. **Eigenvalues, Singular Values, and Variance Explained:**
   - Characteristic equation of $X^T X$: $(20 - \mu)^2 - 16^2 = 0 \implies \mu_1 = 36,\; \mu_2 = 4$.
   - Singular values of $X$: $\sigma_1 = \sqrt{36} = 6$, $\sigma_2 = \sqrt{4} = 2$.
   - Covariance eigenvalues (variances along principal axes): $\lambda_1 = 36/3 = 12$, $\lambda_2 = 4/3 \approx 1.333$.
   - Orthonormal eigenvectors: $\mathbf{v}_1 = \frac{1}{\sqrt{2}}[1, 1]^T$, $\mathbf{v}_2 = \frac{1}{\sqrt{2}}[1, -1]^T$.
   - Fraction of variance explained by PC1:
     $$\frac{\sigma_1^2}{\sigma_1^2 + \sigma_2^2} = \frac{36}{36 + 4} = \frac{36}{40} = 90\%$$
   - Rank-1 Frobenius reconstruction error (Eckart–Young): $\|X - X_1\|_F^2 = \sigma_2^2 = 4 \implies \|X - X_1\|_F = 2$.

3. **Condition Number Comparison:**
   $$\kappa(X) = \frac{\sigma_1}{\sigma_2} = \frac{6}{2} = 3, \quad \kappa(X^T X) = \frac{\mu_1}{\mu_2} = \frac{36}{4} = 9 = \kappa(X)^2$$
   Even on a tiny $4 \times 2$ matrix, forming $X^T X$ squared the condition number from $3$ to $9$. If $\kappa(X) = 10^5$, then $\kappa(X^T X) = 10^{10}$, wiping out 10 decimal digits in `float64` (and overflowing `float32` precision completely).

## 4. Minimal Production / Reference Pattern

```python
from __future__ import annotations

import numpy as np


def pca_via_svd(x: np.ndarray, n_components: int) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    """Compute PCA stably via SVD of centered X without forming X^T X."""
    x_centered = x - x.mean(axis=0, keepdims=True)
    _, singular_values, vt = np.linalg.svd(x_centered, full_matrices=False)
    total_energy = np.sum(singular_values ** 2)
    explained_ratio = (singular_values ** 2) / total_energy
    projected = x_centered @ vt[:n_components].T
    return projected, explained_ratio[:n_components], singular_values


def condition_number(x: np.ndarray) -> float:
    """Spectral condition number sigma_max / sigma_min."""
    s = np.linalg.svd(x, compute_uv=False)
    return float(s[0] / max(s[-1], 1e-15))


if __name__ == "__main__":
    x_toy = np.array([[3.0, 3.0], [1.0, -1.0], [-1.0, 1.0], [-3.0, -3.0]])
    z, var_ratio, s_vals = pca_via_svd(x_toy, n_components=1)
    print("Singular values:", s_vals)
    print("PC1 explained variance:", round(float(var_ratio[0]), 4))
    print("cond(X):", round(condition_number(x_toy), 2), "cond(X^T X):", round(condition_number(x_toy.T @ x_toy), 2))

    # Explicit einsum avoids silent broadcasting bugs in batched bilinear attention scores
    q = np.ones((2, 4, 8))  # (batch, seq_q, d_k)
    k = np.ones((2, 6, 8))  # (batch, seq_k, d_k)
    scores = np.einsum("bqd,bkd->bqk", q, k) / np.sqrt(q.shape[-1])
    print("Attention score shape:", scores.shape)
```

## 5. Failure Modes, Tradeoffs & Reality

| Failure Mode | Symptom | Root Cause | Fix |
|---|---|---|---|
| **Squaring Condition Number** | Smallest PCA components or OLS weights jitter wildly in `float32` | Computing `eig(X.T @ X)` or `(X.T @ X)^{-1}` directly on correlated features | Use `np.linalg.svd(X)` or QR decomposition; add Ridge $\lambda I$ when solving linear systems |
| **Uncentered PCA** | First principal component tracks the dataset centroid instead of variance | Forgetting to subtract column means before SVD | Always center columns (`x - x.mean(axis=0)`); standardize if units differ |
| **Non-PSD Kernel Matrix** | Kernel SVM fails to converge or dual objective turns unbounded | Custom similarity matrix violates Mercer's condition (negative eigenvalues) | Verify $\lambda_{\min}(K) \ge 0$ or jitter diagonal $K + \epsilon I$ |
| **Silent Broadcasting Bug** | Loss drops strangely with no shape error raised | Adding `(N,)` to `(N, 1)` produces `(N, N)` silently | Assert expected shapes explicitly or use `np.einsum` with named axes |
| **Full Hessian OOM** | Trying to materialize $H \in \mathbb{R}^{d \times d}$ crashes memory | $d = 10^8$ parameters needs $10^{16}$ floats ($\approx 40\text{ PB}$) | Use Hessian-vector products (`Hv`), diagonal/K-FAC approximations, or L-BFGS |

**What breaks first in practice:** Unscaled features and silent shape broadcasting. A single unnormalized feature spanning $[0, 10^6]$ alongside features in $[0, 1]$ spikes $\kappa(H)$ by $10^{12}$, forcing gradient descent to crawl or diverge before any architectural flaw even matters.

## 6. Interview Angles

### [Easy] Why does PCA compute SVD of the centered data matrix $X$ instead of eigendecomposing $X^T X$?

Mathematically, the right singular vectors $V$ of $X = U\Sigma V^T$ equal the eigenvectors of $C = \frac{1}{n-1}X^T X$, with $\lambda_i = \sigma_i^2/(n-1)$. Numerically, forming $X^T X$ squares the condition number ($\kappa(X^T X) = \kappa(X)^2$), destroying precision along small singular directions; SVD operates directly on $X$ and preserves dynamic range.

**Cross-questions to expect:** What happens if you forget to center $X$ before SVD? How does truncated SVD relate to matrix-completion recommenders?

**Trap:** Claiming SVD and covariance eigendecomposition yield different eigenvectors on centered data—they yield the exact same subspace, differing only in numerical conditioning and $O(nd^2)$ vs. $O(d^3)$ compute trade-offs.

### [Medium] Explain geometrically why $L_1$ regularization produces exact zeros while $L_2$ only shrinks weights toward zero.

Minimizing a convex loss with penalty $\lambda \|\mathbf{w}\|_p$ is dual to minimizing the loss inside an $L_p$ ball $\|\mathbf{w}\|_p \le c$. In 2D, the $L_1$ ball is a rotated diamond with sharp corners lying directly on the coordinate axes; smooth elliptical loss contours almost always first touch a corner, setting coordinates to $0$. The $L_2$ ball is a smooth circle with no corners, so tangent contact generically occurs off-axis where weights are small but non-zero.

**Cross-questions to expect:** When does Lasso break down on correlated features, and how does Elastic Net fix it?

**Trap:** Saying "$L_1$ uses absolute value so its derivative is constant" without connecting the non-differentiable corner at $w_i = 0$ (subgradient $\in [-1, 1]$) or the polytope geometry to exact sparsity.

### [Hard] In backpropagation, why do we never form layer Jacobians explicitly, and how do Jacobian singular values control training stability?

For a layer mapping $\mathbb{R}^{4096} \to \mathbb{R}^{4096}$, the full Jacobian contains $1.68 \times 10^7$ floats per token, making materialization $O(d^2)$ prohibitive. Reverse-mode autodiff computes the **vector-Jacobian product (VJP)** $\mathbf{v}^T J$ directly in $O(d)$ work—the same order as the forward pass. Across $L$ layers, the end-to-end gradient multiplies $L$ layer Jacobians: if typical singular values stay $< 1$, products decay as $\sigma^L \to 0$ (vanishing gradients); if $> 1$, they grow as $\sigma^L \to \infty$ (exploding gradients).

**Cross-questions to expect:** How do residual connections ($\mathbf{h}_{l+1} = \mathbf{h}_l + f(\mathbf{h}_l)$) alter the Jacobian product? (They add the identity matrix $I + J_f$, anchoring singular values near $1$.)

**Trap:** Confusing parameter gradients $\partial L / \partial W$ with activation Jacobians $\partial \mathbf{h}_{l+1} / \partial \mathbf{h}_l$, or forgetting that Jacobian products govern gradient flow across depth.

## 7. Takeaways & Connections

- **Geometry over index bashing:** View matrices as rotations/scalings; eigenvectors and singular vectors expose the true axes of variance and conditioning.
- **Keep condition numbers small:** Standardize features, center data before PCA, compute via SVD rather than $X^T X$, and regularize ill-conditioned inversions.
- **Next Lesson:** [02 — Probability and Distributions](02-probability-and-distributions.md) connects this geometry to uncertainty, Bayes' theorem, MAP priors ($L_1$/$L_2$), and cross-entropy/KL divergence.
- **Related Modules:** [03 — Classical ML](../03-classical-ml/README.md) (PCA, SVM kernels) · [05 — Deep Learning Core](../05-deep-learning-core/README.md) (backprop & initialization) · [Attention & RoPE Math](../../ai-engineering/08-transformer-and-nlp-foundations/03-self-attention-and-multi-head-attention.md).
