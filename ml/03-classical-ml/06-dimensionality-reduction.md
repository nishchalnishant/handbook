---
module: "03 — Classical ML"
topic: "Dimensionality Reduction"
subtopic: "Curse of Dimensionality, PCA via Covariance/SVD & Explained Variance, Kernel PCA, Supervised LDA, and t-SNE vs UMAP Manifold Embeddings"
prerequisites:
  - "05-clustering-and-unsupervised.md"
difficulty: "intermediate"
tags:
  - "dimensionality-reduction"
  - "pca"
  - "svd"
  - "kernel-pca"
  - "lda"
  - "t-sne"
  - "umap"
status: "unread"
---
# Dimensionality Reduction

```mermaid
flowchart LR
    X["High-Dim Data X (n x d)"] -->|"Labels Available"| SUP{"Linear or Manifold?"}
    SUP -->|"Linear Class Margin"| LDA["LDA (Fisher S_W^-1 S_B, max C-1 dims)"]
    SUP -->|"Non-Linear"| SUMAP["Supervised UMAP"]
    X -->|"Unlabeled"| GOAL{"Goal: Features or 2D Viz?"}
    GOAL -->|"Preprocessing / Compression"| LIN{"Linear or Curved?"}
    LIN -->|"Linear"| PCA["PCA / TruncatedSVD (EVR >= 90-95%)"]
    LIN -->|"Curved, Small N"| KPCA["Kernel PCA (RBF / Poly Gram Matrix)"]
    GOAL -->|"2D/3D Exploration"| VIZ["UMAP (Topology + transform) / t-SNE (Local KL)"]
```

## 1. The Problem & Intuition

Adding features feels harmless until models suddenly overfit and nearest-neighbor queries stop working. In high dimensions, our 3D geometric intuition collapses across three mechanisms:
1. **Volume & sample sparsity:** Keeping `10` samples per unit interval in $1\text{D}$ requires $10^d$ samples in $d$ dimensions—at $d = 20$, almost the entire unit hypercube sits empty in its corners, and the volume of an inscribed hypersphere vanishes toward `0`.
2. **Distance concentration:** For independent bounded-variance features, the relative gap between the farthest and nearest neighbor shrinks to zero as $d \to \infty$:
$$\frac{d_{\max}(q) - d_{\min}(q)}{d_{\min}(q)} \xrightarrow{d \to \infty} 0$$
When every point looks roughly equidistant, k-NN, RBF kernels, and K-Means lose signal silently.
3. **Collinearity & noise directions:** Real high-dimensional inputs (pixel patches, sensor arrays, one-hot text) rarely fill $\mathbb{R}^d$; they occupy a much lower-dimensional **intrinsic manifold** plus redundant correlated axes. Dimensionality reduction compresses $X \in \mathbb{R}^{n \times d}$ down to $Z \in \mathbb{R}^{n \times k}$ ($k \ll d$)—either to speed up and stabilize downstream models, or to render structure in 2D/3D without distorting what matters.

## 2. First-Principles Mechanics

### PCA: Variance Maximization & SVD Equivalence

Given centered data $\tilde{X} = X - \bar{x} \in \mathbb{R}^{n \times d}$ (standardized first whenever feature units differ!), **Principal Component Analysis (PCA)** finds orthogonal unit vectors $\{w_1, \dots, w_k\}$ maximizing projected variance. For the first axis:
$$w_1 = \arg\max_{\|w\|_2 = 1} \frac{1}{n - 1}\|\tilde{X} w\|_2^2 = \arg\max_{\|w\|_2 = 1} w^\top \Sigma w, \qquad \Sigma = \frac{1}{n - 1}\tilde{X}^\top \tilde{X}$$
Introducing a Lagrange multiplier $\lambda$ on $w^\top w = 1$ and setting the gradient to zero yields the eigenvalue equation $\Sigma w = \lambda w$. Thus $w_1$ is the top eigenvector of $\Sigma$ with variance $\lambda_1$, and each subsequent $w_j \perp \{w_1, \dots, w_{j-1}\}$ is the $j$-th eigenvector. Equivalently, PCA is the **unique orthogonal projection minimizing squared reconstruction error** $\|\tilde{X} - \tilde{X} W_k W_k^\top\|_F^2$.

In production (`scikit-learn`), computing $\Sigma$ explicitly costs $O(nd^2 + d^3)$ and squares the condition number, losing numerical precision. Instead, compute the **Singular Value Decomposition (SVD)** directly on $\tilde{X}$:
$$\tilde{X} = U S V^\top$$
Columns of $V$ are the exact principal axes, singular values $\sigma_i = S_{ii}$ satisfy $\lambda_i = \frac{\sigma_i^2}{n - 1}$, and randomized truncated SVD extracts the top $k$ components in $O(ndk)$ time. Choose $k$ via cumulative **Explained Variance Ratio** ($\text{EVR}_k = \frac{\sum_{i=1}^k \lambda_i}{\sum_{i=1}^d \lambda_i} \ge 0.90\text{–}0.95$) or a scree-plot elbow. Applying **whitening** ($z_i = \frac{w_i^\top \tilde{x}}{\sqrt{\lambda_i}}$) sets every component to unit variance—useful before linear/K-Means stages, though dangerous if trailing noise eigenvalues get amplified.

### Kernel PCA (Non-Linear Subspaces)

Because PCA only rotates and truncates the span of original axes, it slices straight through curved manifolds like concentric circles or a Swiss roll. **Kernel PCA** computes dot products in an implicit feature space $\phi(x)$ via the $n \times n$ **centered kernel Gram matrix** $\tilde{K}$ (e.g., RBF $K_{ij} = \exp(-\gamma \|x_i - x_j\|_2^2)$) and solves $\tilde{K}\alpha = \lambda \alpha$. Because forming and decomposing $\tilde{K}$ costs $O(n^2)$ memory and $O(n^3)$ compute—and inverse mapping requires approximate pre-image regression—Kernel PCA fits small-to-medium datasets ($n \lesssim 10\text{k}$) with known non-linear geometry.

### Supervised Projection: Fisher's LDA

PCA ignores labels completely: if the largest-variance axis separates customer age while the target class varies narrowly along income, PCA discards the discriminative signal. **Linear Discriminant Analysis (LDA)** maximizes **between-class scatter** $S_B$ relative to **within-class scatter** $S_W$:
$$S_W = \sum_{c=1}^{C} \sum_{x \in \mathcal{C}_c} (x - \mu_c)(x - \mu_c)^\top, \qquad S_B = \sum_{c=1}^{C} n_c (\mu_c - \mu)(\mu_c - \mu)^\top$$
Maximizing **Fisher's criterion** $J(w) = \frac{w^\top S_B w}{w^\top S_W w}$ reduces to the generalized eigenproblem $S_W^{-1} S_B w = \lambda w$. Because $S_B$ is the sum of $C$ rank-1 outer products whose weighted means sum to zero, $\text{rank}(S_B) \le C - 1$: **LDA produces at most $\min(d, C - 1)$ components** (e.g., `1` axis for binary classification!). When $d > n$, $S_W$ becomes singular and requires shrinkage (`solver="eigen", shrinkage="auto"`) or PCA pre-reduction.

### Non-Linear Visualization: t-SNE vs. UMAP

When projecting curved high-dimensional clusters to 2D/3D for human inspection:
- **t-SNE** converts Euclidean distances into conditional Gaussian affinities $p_{j|i} \propto \exp(-\|x_i - x_j\|_2^2 / 2\sigma_i^2)$, binary-searching $\sigma_i$ per point to match target **perplexity** $= 2^{H(P_i)}$ (effective neighbor count, typically `15`–`50`, always $< n/3$). In 2D, volume scales as $r$ rather than $r^{d-1}$, creating the **crowding problem** where moderately distant neighbors lack space and collapse together. t-SNE solves this by using a heavy-tailed **Student-$t$ distribution ($\text{df}=1$, Cauchy)** for low-D affinities $q_{ij} \propto (1 + \|y_i - y_j\|_2^2)^{-1}$ and minimizing $\text{KL}(P \| Q)$.
  - **What t-SNE breaks:** Adaptive $\sigma_i$ equalizes effective neighborhood density, so **blob size does not reflect true variance/density** and **inter-cluster gaps carry no metric meaning**. Vanilla t-SNE has **no `transform()`** for unseen points.
- **UMAP** builds a weighted **fuzzy topological graph** where each point's nearest neighbor gets weight `1` ($v_{ij} = \exp(-(d(x_i,x_j) - \rho_i)/\sigma_i)$), symmetrizes via fuzzy union $w_{ij} = v_{ij} + v_{ji} - v_{ij}v_{ji}$, initializes spectrally via Laplacian eigenmaps, and minimizes graph cross-entropy with negative sampling (`n_neighbors` tunes local vs. global balance; `min_dist` tunes cluster tightness). UMAP runs much faster empirically ($\sim O(n^{1.14})$), preserves global layout better, and exposes `.transform(X_new)`—yet still warps inter-cluster distances compared to PCA.

*(Briefly: **NMF** factorizes non-negative matrices $X \approx WH$ into additive parts for topic/image decomposition; **FastICA** maximizes non-Gaussianity to unmix statistically independent audio/EEG sources.)*

| Method | Supervision | Preserves | Out-of-Sample `transform()`? | Complexity (Fit) | Primary Role |
|---|---|---|---|---|---|
| **PCA / SVD** | Unsupervised | Global linear variance | Exact: $O(dk)$ | $O(ndk)$ (truncated) | Preprocessing, denoising, collinearity |
| **Kernel PCA** | Unsupervised | Non-linear kernel distances | Approximate | $O(n^3)$ / $O(n^2)$ mem | Small-$N$ curved manifolds |
| **LDA** | Supervised ($y$) | Linear class separability | Exact: $O(dk)$, $k \le C-1$ | $O(nd^2 + d^3)$ | Supervised feature compression |
| **t-SNE** | Unsupervised | Local neighborhood probs | No (must refit all) | $O(n \log n)$ (Barnes-Hut) | 2D/3D exploratory visualization |
| **UMAP** | Unsupervised / Semi | Fuzzy local + partial global topology | Yes (approximate graph) | $\sim O(n^{1.14})$ | Fast 2D/3D viz & non-linear embedding |
| **NMF / ICA** | Unsupervised | Additive parts / independence | Exact / iterative | $O(ndk \cdot \text{iter})$ | Topic parts (NMF) / signal unmixing (ICA) |

## 3. Worked Numerical / Trace Example

Compute exact 2D PCA on $n = 5$ already-centered points:
$$X = \begin{pmatrix} -2 & -2 \\ -1 & 1 \\ 0 & 0 \\ 1 & -1 \\ 2 & 2 \end{pmatrix}, \qquad \bar{x} = (0, 0)$$
1. **Sample covariance matrix** ($n - 1 = 4$):
   $$\Sigma = \frac{1}{4} X^\top X = \frac{1}{4}\begin{pmatrix} 4+1+0+1+4 & 4-1+0-1+4 \\ 4-1+0-1+4 & 4+1+0+1+4 \end{pmatrix} = \frac{1}{4}\begin{pmatrix} 10 & 6 \\ 6 & 10 \end{pmatrix} = \begin{pmatrix} 2.5 & 1.5 \\ 1.5 & 2.5 \end{pmatrix}$$
2. **Eigenvalues** via $\det(\Sigma - \lambda I) = (2.5 - \lambda)^2 - 1.5^2 = 0$:
   $$2.5 - \lambda = \pm 1.5 \implies \lambda_1 = \mathbf{4.0}, \qquad \lambda_2 = \mathbf{1.0}$$
   Total variance $= 4.0 + 1.0 = 5.0$, so $\text{EVR}_1 = \frac{4.0}{5.0} = \mathbf{80\%}$ and $\text{EVR}_2 = \frac{1.0}{5.0} = \mathbf{20\%}$.
3. **Principal axes (unit eigenvectors):**
   - For $\lambda_1 = 4.0$: $(\Sigma - 4I)w_1 = \begin{pmatrix} -1.5 & 1.5 \\ 1.5 & -1.5 \end{pmatrix} w_1 = 0 \implies w_1 = \frac{1}{\sqrt{2}}\begin{pmatrix} 1 \\ 1 \end{pmatrix}$.
   - For $\lambda_2 = 1.0$: $w_2 = \frac{1}{\sqrt{2}}\begin{pmatrix} 1 \\ -1 \end{pmatrix}$ (orthogonal: $w_1^\top w_2 = 0$).
4. **1D projection & reconstruction check:** Projecting onto $w_1$ alone gives $z_1 = X w_1 = [-2\sqrt{2},\; 0,\; 0,\; 0,\; 2\sqrt{2}]^\top$. Reconstructing $\hat{X} = z_1 w_1^\top$ recovers `(-2,-2), (0,0), (0,0), (0,0), (2,2)`. Only `(-1, 1)` and `(1, -1)` incur reconstruction error: $\|(-1, 1) - (0, 0)\|_2^2 = 2$ each, total squared error $= 4 = (n - 1)\lambda_2$, confirming that discarded eigenvalues equal exact reconstruction variance lost.

## 4. Minimal Production / Reference Pattern

```python
from __future__ import annotations

import numpy as np
from sklearn.datasets import load_wine
from sklearn.decomposition import KernelPCA, PCA
from sklearn.discriminant_analysis import LinearDiscriminantAnalysis
from sklearn.linear_model import LogisticRegression
from sklearn.model_selection import StratifiedKFold, cross_val_score
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import StandardScaler


def benchmark_reduction_pipelines() -> dict[str, dict[str, float]]:
    """Evaluate leakage-free PCA, KernelPCA, and LDA pipelines inside Stratified CV."""
    X, y = load_wine(return_X_y=True)  # d=13 continuous features, C=3 classes
    cv = StratifiedKFold(n_splits=5, shuffle=True, random_state=42)

    pipelines = {
        "pca_95": Pipeline(
            [
                ("scale", StandardScaler()),
                ("reduce", PCA(n_components=0.95, svd_solver="full")),
                ("clf", LogisticRegression(max_iter=1000, random_state=42)),
            ]
        ),
        "kpca_rbf": Pipeline(
            [
                ("scale", StandardScaler()),
                ("reduce", KernelPCA(n_components=4, kernel="rbf", gamma=0.05)),
                ("clf", LogisticRegression(max_iter=1000, random_state=42)),
            ]
        ),
        "lda_2d": Pipeline(
            [
                ("scale", StandardScaler()),
                ("reduce", LinearDiscriminantAnalysis(n_components=2)),
                ("clf", LogisticRegression(max_iter=1000, random_state=42)),
            ]
        ),
    }

    summary: dict[str, dict[str, float]] = {}
    for name, pipe in pipelines.items():
        acc = cross_val_score(pipe, X, y, cv=cv, scoring="accuracy")
        summary[name] = {
            "cv_acc_mean": round(float(np.mean(acc)), 4),
            "cv_acc_std": round(float(np.std(acc)), 4),
        }
    return summary


if __name__ == "__main__":
    print(benchmark_reduction_pipelines())
```

## 5. Failure Modes, Tradeoffs & Reality

| Failure Mode | Symptom | Root Cause | Fix |
|---|---|---|---|
| **Fitting PCA before train/test split** | CV score artificially high; test distribution drifts | Principal axes and scaler $\mu, \sigma$ leaked test-fold variance | Fit `StandardScaler` + `PCA` strictly inside a `Pipeline` per fold |
| **Unscaled PCA** | PC1 aligns `99%` with `revenue_cents` and ignores normalized ratios | Variance is scale-dependent | Always standardize (`StandardScaler`) unless units match identically |
| **Misreading t-SNE / UMAP plots** | Analysts treat inter-blob spacing or blob area as real distance/density | Adaptive $\sigma_i$ and Cauchy/cross-entropy repulsion normalize local density | Sweep `perplexity` / `n_neighbors` across seeds; validate separation in raw space |
| **t-SNE as classifier features** | Cannot embed live inference rows without refitting full corpus | No parametric out-of-sample `transform()`, plus broken global distances | Use PCA, LDA, or learned neural encoders for downstream features |
| **LDA singularity ($d > n$)** | `LinAlgError` or wild overfitting on genomics/text matrices | $S_W \in \mathbb{R}^{d \times d}$ is rank-deficient ($\text{rank} \le n - C$) | Use `shrinkage="auto"` (`eigen`/`lsqr` solver) or run PCA to $k < n$ first |

**What breaks first in practice:** **Unscaled PCA** and **over-interpreting 2D t-SNE/UMAP plots.** People forget `StandardScaler()` so PCA simply mirrors whichever column has the biggest numeric units, or they tweak t-SNE `perplexity` until a scatter plot looks clean and present empty screen space as proof of cluster separation.

## 6. Interview Angles

### [Easy] Why does sklearn compute PCA via SVD on the centered data matrix instead of eigendecomposing $X^\top X$?
- **Answer:** Forming $\Sigma = \frac{1}{n-1}\tilde{X}^\top \tilde{X}$ costs $O(nd^2 + d^3)$ and **squares the condition number** $\kappa(\tilde{X})^2$, erasing precision on smaller singular values. Computing truncated SVD $\tilde{X} = U S V^\top$ directly recovers the exact right singular vectors ($V$) and eigenvalues ($\lambda_i = \sigma_i^2 / (n-1)$) in $O(ndk)$ time with better numerical stability, especially when $d \gg n$.
- **Cross-questions to expect:**
  - *What happens if you run PCA without centering $\tilde{X}$?* → The first component simply points toward the sample mean vector rather than the direction of maximum variance around the mean (which is actually what `TruncatedSVD` does on sparse TF-IDF matrices to preserve sparsity!).
  - *Does high explained variance guarantee high downstream classification accuracy?* → No; PCA is unsupervised, so if class labels depend on a tiny-variance axis, PCA may discard the signal entirely.
- **Trap:** Confusing `PCA` (centers dense matrices) with `TruncatedSVD` (skips centering so sparse matrices stay sparse—commonly called LSA on TF-IDF).

### [Medium] Explain the crowding problem in t-SNE and why UMAP often replaces it in workflows.
- **Answer:** In $d$ dimensions, surface area at radius $r$ scales as $r^{d-1}$, whereas in 2D it scales only as $r$. Moderately distant neighbors in high-D cannot fit into a 2D annulus around a point without collapsing onto close neighbors. t-SNE replaces the low-D Gaussian with a heavy-tailed **Student-$t$ ($\text{df}=1$)** kernel so moderate similarities can sit farther apart in 2D without exploding the KL gradient. **UMAP** improves on t-SNE empirically by initializing spectrally, optimizing a fuzzy graph cross-entropy with negative sampling (much faster at $n > 50\text{k}$), preserving global layout better, and providing `.transform()` for new points.
- **Cross-questions to expect:**
  - *A colleague sees 3 separated blobs in t-SNE at `perplexity=30` and 5 blobs at `perplexity=10`. Which is true?* → Neither is ground truth; perplexity sets the neighborhood scale, and repulsive optimization forces manufacture screen gaps. Verify cluster structure in the original feature space.
  - *Does UMAP's `.transform()` make it completely safe for downstream ML models?* → Safer than t-SNE (no leakage/refitting), yet UMAP still warps global distances and cluster densities; treat it cautiously vs. linear PCA or supervised encoders.
- **Trap:** Reading relative cluster sizes or inter-cluster distances off a t-SNE plot.

### [Hard] Compare PCA and LDA mathematically. You have $n = 300$ samples, $d = 2{,}000$ features, and $C = 4$ classes—what breaks in LDA and how do you fix it?
- **Answer:** PCA maximizes total variance $w^\top \Sigma w$ unsupervised up to $d$ axes; LDA maximizes Fisher's ratio $\frac{w^\top S_B w}{w^\top S_W w}$ supervised, producing at most $C - 1 = 3$ axes because $\text{rank}(S_B) \le C - 1$. At $n = 300, d = 2{,}000$, the within-class scatter $S_W \in \mathbb{R}^{2000 \times 2000}$ has rank at most $n - C = 296$, so $S_W$ is **singular (non-invertible)** and unregularized $S_W^{-1} S_B$ explodes on null-space directions. Fix via **Ledoit-Wolf / shrinkage LDA** (`LinearDiscriminantAnalysis(solver="eigen", shrinkage="auto")`) or run **PCA first** inside CV to compress $2{,}000 \to k \le 100 < n - C$ dimensions before fitting LDA.
- **Cross-questions to expect:**
  - *What assumption does LDA make that QDA relaxes?* → LDA assumes Gaussian class-conditionals sharing a single covariance matrix $\Sigma$, yielding linear boundaries; QDA fits per-class $\Sigma_c$ (quadratic boundaries) at $O(C d^2)$ parameter cost.
  - *When can PCA beat LDA even when labels exist?* → When class means coincide ($\mu_1 = \mu_2$, e.g., concentric rings or XOR) so $S_B = 0$, or when $n$ per class is tiny and $S_W$ estimation variance swamps signal.
- **Trap:** Claiming LDA can return `50` components on a `4`-class problem—it is mathematically capped at $C - 1 = 3$.

## 7. Takeaways & Connections

- **Check assumptions before compressing:** Use **PCA/SVD** for linear variance compression and decorrelation, **LDA** when class labels exist and Gaussian covariance assumptions hold, **Kernel PCA** for small-$N$ curved manifolds, and **UMAP/t-SNE** strictly for 2D/3D exploration.
- **Never leak test variance:** Fit scalers and reducers strictly inside cross-validation folds via `Pipeline`.
- **Respect visualization distortions:** Neither t-SNE nor UMAP preserves inter-cluster metric distance or true cluster density.
- **Previous / Next:** [Clustering & Unsupervised Learning](05-clustering-and-unsupervised.md) uses PCA/UMAP to cure distance washout; [When Classical ML Wins](07-when-classical-ml-wins.md) contrasts tabular feature pipelines against deep representation learning.
- **Related:** [Autoencoders & VAEs](../08-generative/01-autoencoders-and-vaes.md) extends linear PCA to nonlinear neural bottlenecks and VAEs; [Embedding Fundamentals](../../ai-engineering/04-embeddings-and-vector-search/01-embedding-fundamentals-and-training.md) covers modern dense representation spaces in AI engineering.
