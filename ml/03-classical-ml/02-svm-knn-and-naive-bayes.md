---
module: "03 — Classical ML"
topic: "SVM, k-NN & Naive Bayes"
subtopic: "Hard/Soft Margin SVM, Kernel Trick, k-NN Curse of Dimensionality & Spatial Indexing, and Naive Bayes Laplace Smoothing"
prerequisites:
  - "01-linear-and-logistic-regression.md"
difficulty: "intermediate"
tags:
  - "svm"
  - "kernel-trick"
  - "knn"
  - "naive-bayes"
  - "curse-of-dimensionality"
status: "unread"
---
# SVM, k-NN & Naive Bayes

```mermaid
flowchart LR
    DATA["Scaled / Sparse Inputs"] -->|"Max Margin + Kernel"| SVM["SVM (Support Vectors Only, O(n^2-n^3))"]
    DATA -->|"Local Neighbors"| KNN["k-NN (Lazy Memory, k-d Tree / HNSW)"]
    DATA -->|"Generative Factorized"| NB["Naive Bayes (O(nd) Closed-Form Counts)"]
```

## 1. The Problem & Intuition

Linear and logistic regression draw global hyperplanes directly in raw feature space. Three classical situations break that setup:
1. **You want the safest possible separating boundary in high dimensions** (e.g., 20,000-dim TF-IDF vectors with 1,000 labeled docs), or a smooth nonlinear boundary without stacking neural layers $\to$ **Support Vector Machines (SVM)** maximize the geometric margin and borrow implicit infinite-dimensional features via kernels.
2. **You have complex local pockets with zero global parametric shape** (e.g., matching user behavior to nearby historical cases) $\to$ **k-Nearest Neighbors (k-NN)** skips training entirely and lets the closest training points vote.
3. **You need millisecond training on sparse text/counts with tiny sample budgets** $\to$ **Naive Bayes** assumes features are conditionally independent given the class so probabilities collapse from an exponential joint table into a linear sum of log-likelihoods.

## 2. First-Principles Mechanics

### Support Vector Machines: Margins, Slack, and the Kernel Trick

Among infinitely many separating hyperplanes $w^\top x + b = 0$, the hyperplane that maximizes the geometric margin $\frac{2}{\|w\|_2}$ to the closest points (**support vectors**) minimizes sensitivity to boundary noise:
- **Hard-margin primal (linearly separable only):**
  $$\min_{w, b} \frac{1}{2}\|w\|_2^2 \quad \text{s.t.} \quad y_i (w^\top x_i + b) \ge 1 \quad \forall i$$
- **Soft-margin primal (real noisy data):** Introduce slack variables $\xi_i \ge 0$ (equivalent to minimizing **hinge loss** $\frac{1}{2}\|w\|_2^2 + C \sum_i \max(0, 1 - y_i(w^\top x_i + b))$):
  $$\min_{w, b, \xi} \frac{1}{2}\|w\|_2^2 + C \sum_{i=1}^n \xi_i \quad \text{s.t.} \quad y_i(w^\top x_i + b) \ge 1 - \xi_i$$
  Here **large `C`** heavily penalizes margin violations (narrow margin, low bias / high variance), while **small `C`** tolerates violations for a wider margin (strong regularization).
- **Dual & The Kernel Trick:** Solving the Lagrangian dual expresses $w = \sum_i \alpha_i y_i x_i$ where $\alpha_i > 0$ **only for support vectors** (points inside or on the margin). Predictions depend solely on pairwise inner products $\langle \phi(x_i), \phi(x_j) \rangle$. A **Mercer kernel** $K(x_i, x_j)$ computes that inner product directly without ever materializing $\phi(x)$:
  - **Linear:** $K(x, z) = x^\top z$ (best for high-dim sparse text; use `LinearSVC` for $O(nd)$ linear scaling).
  - **RBF / Gaussian:** $K(x, z) = \exp(-\gamma \|x - z\|_2^2)$ (implicitly infinite-dimensional; large $\gamma$ shrinks each point's influence radius into isolated islands $\implies$ overfitting).
  - **Polynomial:** $K(x, z) = (\gamma x^\top z + r)^d$ (degree-$d$ interactions; numerically unstable for $d > 3$).
- **Scaling & calibration limits:** Kernel SVM builds an $n \times n$ Gram matrix ($O(n^2)$ memory, $O(n^2)$–$O(n^3)$ training time), becoming impractical past $n \sim 50\text{k}$–$100\text{k}$. Raw decision scores $w^\top \phi(x) + b$ are margins, not probabilities—enable Platt scaling (`probability=True` or `CalibratedClassifierCV`) if probabilities are needed.

### k-Nearest Neighbors (k-NN): Curse of Dimensionality & Spatial Search

k-NN is non-parametric and lazy ($O(1)$ training, $O(n \cdot d)$ brute-force inference):
- **Bias-Variance via $k$:** $k=1$ gives zero training error and jagged, high-variance boundaries; larger $k$ smooths boundaries toward global priors (higher bias, lower variance). Odd $k$ avoids binary ties, and `weights="distance"` ($1/d$) prevents far neighbors from outvoting tight clusters.
- **Curse of Dimensionality:** As dimension $d$ grows, data becomes exponentially sparse ($n^d$ points needed to hold density constant), and pairwise distances concentrate:
  $$\frac{d_{\max}(q) - d_{\min}(q)}{d_{\min}(q)} \xrightarrow{d \to \infty} 0$$
  Past $d \approx 20$–$30$, Euclidean "nearest neighbors" are nearly equidistant from random points—degrading k-NN silently unless you standardize and project via PCA first, or switch to cosine distance on normalized embeddings.
- **Indexing for Latency:** Exact **k-d trees** bisect coordinate axes ($O(d \log n)$ query in low $d \le 15$), but backtrack through almost every leaf when $d > 20$, reverting to $O(nd)$ brute-force scans. **Ball trees** survive slightly higher $d$, and million-scale embedding retrieval switches to **Approximate Nearest Neighbors (ANN)** such as HNSW or IVF (see [ANN Algorithms: HNSW, IVF & DiskANN](../../ai-engineering/04-embeddings-and-vector-search/03-ann-algorithms-hnsw-ivf-diskann.md)).

### Naive Bayes: Factorized Generative Classification & Smoothing

Applying Bayes' theorem with the **conditional independence assumption** $P(x_1, \dots, x_d \mid y) = \prod_{j=1}^d P(x_j \mid y)$ reduces parameter estimation from $O(2^d)$ to $O(d \cdot K)$ closed-form counts/means in log space (preventing floating-point underflow):
$$\hat{y} = \arg\max_{y} \left[\ln P(y) + \sum_{j=1}^d \ln P(x_j \mid y)\right]$$

| Variant | Feature Likelihood Model | Best Use Case | Core Caveat |
|---|---|---|---|
| **GaussianNB** | $x_j \mid y \sim \mathcal{N}(\mu_{jy}, \sigma_{jy}^2)$ | Low-dim continuous measurements | Fails on multimodal or skewed features unless transformed |
| **MultinomialNB** | Word/token count proportions $\theta_{jy}$ | Bag-of-words / TF-IDF text | Needs **Laplace/Lidstone smoothing** ($\alpha > 0$) |
| **BernoulliNB** | Binary feature presence $x_j \in \{0, 1\}$ | Short texts, binary presence flags | Explicitly penalizes *absent* vocabulary words |

**Laplace ($\alpha = 1$) / Lidstone ($\alpha > 0$) Smoothing:** If word `"invoice"` never appeared in `ham` training emails, raw MLE gives $P(\text{"invoice"} \mid \text{ham}) = 0$, multiplying the entire product to `0` (`log(0) = -inf`) regardless of 50 other strong `ham` clues! Smoothing adds pseudo-counts:
$$\hat{\theta}_{jy} = \frac{N_{jy} + \alpha}{N_y + \alpha \cdot V}$$
where $V$ is vocabulary size. Also note: because correlated words double-count evidence in the product, Naive Bayes probabilities are pushed toward `0` and `1` (**poor calibration**), yet its class *ranking* remains remarkably strong.

## 3. Worked Numerical / Trace Example

### Part A — SVM Margin & RBF Kernel Similarity

Suppose a binary linear SVM has learned $w = [3.0,\; 4.0]^\top$ and $b = -5.0$:
1. Norm: $\|w\|_2 = \sqrt{3^2 + 4^2} = 5.0$, so total margin width $= \frac{2}{\|w\|_2} = \frac{2}{5} = \mathbf{0.40}$ (half-margin $= 0.20$).
2. Evaluate a positive point ($y_1 = +1$) at $x_1 = [2.0,\; 0.5]^\top$:
   - Functional margin: $y_1(w^\top x_1 + b) = +1 \cdot (3(2) + 4(0.5) - 5) = 6 + 2 - 5 = 3.0 \ge 1 \implies \xi_1 = \mathbf{0}$ (comfortably outside margin).
3. Evaluate another positive point ($y_2 = +1$) at $x_2 = [1.0,\; 0.2]^\top$:
   - $w^\top x_2 + b = 3(1) + 4(0.2) - 5 = -1.2$.
   - Slack penalty: $\xi_2 = \max(0,\; 1 - (+1)(-1.2)) = \mathbf{2.20}$ (misclassified across the boundary; contributes $2.20 \cdot C$ to the hinge loss).
4. **RBF kernel check** ($\gamma = 0.5$) between $x_1 = [2.0, 0.5]$ and $z = [1.0, 0.5]$:
   $$K(x_1, z) = \exp\!\left(-0.5 \cdot ((2-1)^2 + (0.5-0.5)^2)\right) = e^{-0.5} \approx \mathbf{0.6065}$$
   If $\gamma$ increases `10x` to `5.0`, $K = e^{-5.0} = 0.0067$—points barely see even close neighbors, creating overfitting islands.

### Part B — Multinomial Naive Bayes With vs. Without Laplace Smoothing

Suppose vocabulary size $V = 4$ (`"free"`, `"win"`, `"meeting"`, `"invoice"`), priors $P(\text{spam}) = 0.4$, $P(\text{ham}) = 0.6$:
- Training word totals: `spam` has $N_{\text{spam}} = 10$ tokens (`free`: 5, `win`: 4, `meeting`: 1, `invoice`: 0); `ham` has $N_{\text{ham}} = 10$ tokens (`free`: 0, `win`: 1, `meeting`: 5, `invoice`: 4).
- New message: `"free meeting invoice"`.
1. **Without smoothing ($\alpha = 0$):**
   - $P(\text{"invoice"} \mid \text{spam}) = 0/10 = 0 \implies P(\text{spam} \mid x) \propto 0.4 \times 0.5 \times 0.1 \times \mathbf{0} = \mathbf{0}$.
   - $P(\text{"free"} \mid \text{ham}) = 0/10 = 0 \implies P(\text{ham} \mid x) \propto 0.6 \times \mathbf{0} \times 0.5 \times 0.4 = \mathbf{0}$.
   Both classes collapse to `0 / 0`!
2. **With Laplace smoothing ($\alpha = 1$, denominator $10 + 1 \cdot 4 = 14$):**
   - Spam score: $\ln(0.4) + \ln\frac{5+1}{14} + \ln\frac{1+1}{14} + \ln\frac{0+1}{14} = -0.916 - 0.847 - 1.946 - 2.639 = \mathbf{-6.348}$.
   - Ham score: $\ln(0.6) + \ln\frac{0+1}{14} + \ln\frac{5+1}{14} + \ln\frac{4+1}{14} = -0.511 - 2.639 - 0.847 - 1.030 = \mathbf{-5.027}$.
   - Winner: **Ham** ($-5.027 > -6.348$; normalized posterior $P(\text{ham} \mid x) = \frac{e^{-5.027}}{e^{-5.027} + e^{-6.348}} \approx 78.9\%$).

## 4. Minimal Production / Reference Pattern

```python
from __future__ import annotations

from sklearn.datasets import make_classification
from sklearn.model_selection import StratifiedKFold, cross_val_score
from sklearn.naive_bayes import GaussianNB
from sklearn.neighbors import KNeighborsClassifier
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import StandardScaler
from sklearn.svm import SVC


def compare_margin_local_generative(n_samples: int = 500) -> dict[str, float]:
    """Compare RBF SVM, distance-weighted k-NN, and GaussianNB inside scaled Pipelines."""
    X, y = make_classification(
        n_samples=n_samples,
        n_features=12,
        n_informative=6,
        n_redundant=2,
        random_state=42,
    )
    models = {
        "svm_rbf": Pipeline(
            [("scale", StandardScaler()), ("clf", SVC(kernel="rbf", C=1.0, gamma="scale"))]
        ),
        "knn_dist": Pipeline(
            [
                ("scale", StandardScaler()),
                ("clf", KNeighborsClassifier(n_neighbors=9, weights="distance", metric="minkowski")),
            ]
        ),
        "gaussian_nb": Pipeline([("scale", StandardScaler()), ("clf", GaussianNB())]),
    }
    cv = StratifiedKFold(n_splits=5, shuffle=True, random_state=42)
    results: dict[str, float] = {}
    for name, pipe in models.items():
        roc_auc = cross_val_score(pipe, X, y, cv=cv, scoring="roc_auc").mean()
        results[name] = round(float(roc_auc), 4)
    return results


if __name__ == "__main__":
    print(compare_margin_local_generative())
```

## 5. Failure Modes, Tradeoffs & Reality

| Failure Mode | Symptom | Root Cause | Fix |
|---|---|---|---|
| **Unscaled SVM / k-NN** | Accuracy drops sharply; one large-range column dominates boundary | Distance $\|x - z\|_2^2$ and margin $\|w\|_2$ depend on feature scale | Put `StandardScaler()` inside `Pipeline` before SVM/k-NN |
| **RBF SVM OOM / timeout at $n > 10^5$** | Training hangs for hours | Kernel Gram matrix scales $O(n^2)$–$O(n^3)$ | Switch to `LinearSVC`, Nyström approximation (`Nystroem` + `SGDClassifier`), or LightGBM |
| **k-d Tree degradation in high $d$** | Exact k-NN queries no faster than brute force past $d > 20$ | Hyper-rectangles overlap across many dimensions, forcing full backtracking | Apply PCA first or use HNSW/IVF ANN retrieval |
| **Naive Bayes probability extremes** | Predicted probabilities pinned at `0.0001` or `0.9999` | Correlated features double-count likelihood ratios | Calibrate with `CalibratedClassifierCV` or switch to Logistic Regression |
| **Zero-count vocabulary collapse** | Unseen test token wipes out class probability | `alpha=0` in Multinomial/Bernoulli NB | Keep Laplace/Lidstone smoothing (`alpha=1.0` default, tune on CV) |

**What breaks first in practice:** **Scale assumptions and memory limits.** Unscaled features kill k-NN and RBF SVM immediately; past ~50k rows, kernel SVM training stalls and exact k-NN query latency violates serving SLAs; and correlated features make Naive Bayes probabilities severely overconfident even when class predictions look accurate.

## 6. Interview Angles

### [Easy] Why does Naive Bayes still classify accurately when its conditional independence assumption is blatantly false?
- **Answer:** Classification only requires the **relative ordering (argmax)** of class scores $P(y \mid x)$ to stay on the right side of the decision boundary, not calibrated probability magnitudes. Even when correlated features (e.g., `"credit"` and `"card"`) double-count evidence and push predicted probabilities toward `0` or `1`, they usually push in the direction of the true class, preserving accuracy while corrupting calibration.
- **Cross-questions to expect:**
  - *When does correlated double-counting actually flip the predicted class?* → When one class contains a large block of tightly correlated boilerplate features (e.g., email signature tokens) whose cumulative log-likelihood overwhelms stronger independent clues for the other class.
  - *What role does `alpha` play in MultinomialNB?* → Laplace/Lidstone smoothing adds $\alpha$ pseudo-counts per word so unseen test words never multiply the posterior to zero.
- **Trap:** Using Naive Bayes raw `predict_proba()` directly for risk pricing or thresholding without post-hoc calibration.

### [Medium] Explain the kernel trick in SVMs and the interplay between `C` and RBF `gamma` on the bias-variance curve.
- **Answer:** A soft-margin SVM's dual objective and decision function depend only on pairwise dot products $\phi(x_i)^\top \phi(x_j)$. A kernel $K(x_i, x_j)$ computes that dot product directly in a potentially infinite-dimensional space (for RBF, $K(x, z) = \exp(-\gamma \|x-z\|^2)$) at $O(d)$ per pair without constructing $\phi(x)$. `C` penalizes slack violations $\xi_i$: large `C` forces narrow margins to classify every point (low bias, high variance), while small `C` accepts errors for a wider margin (high bias, low variance). `gamma` controls RBF width ($\propto 1/\sigma^2$): large `gamma` restricts each support vector's influence to a tiny neighborhood (wiggly islands, overfitting), while small `gamma` acts nearly linear.
- **Cross-questions to expect:**
  - *Which training points remain in the deployed SVM model?* → Only the **support vectors** ($\alpha_i > 0$, points on or inside the margin); all other points have $\alpha_i = 0$ and can be discarded after training.
  - *Why is `LinearSVC` orders of magnitude faster than `SVC(kernel="linear")` on 500k text documents?* → `LinearSVC` solves the primal linear objective directly in $O(n \cdot d_{\text{nnz}})$ via `liblinear`, avoiding the $O(n^2)$ dual kernel computations.
- **Trap:** Confusing SVM `C` with `alpha` in Ridge—both `LogisticRegression(C=...)` and `SVC(C=...)` put `C` on the *data loss* term, so **larger `C` = weaker regularization**.

### [Hard] Why do k-d trees lose their $O(\log n)$ query speedup for k-NN beyond ~20 dimensions, and how does the curse of dimensionality affect both latency and accuracy?
- **Answer:** In $d$ dimensions, a hypersphere of radius $r$ touches faces across $2^d$ hypercube orthants. During a k-d tree query, pruning a sibling branch requires the hypersphere around the query to sit strictly on one side of the splitting hyperplane—an event whose probability shrinks exponentially as $d$ grows, forcing search to visit nearly all $n$ leaves ($O(nd)$ worst-case scan). Simultaneously, **distance concentration** makes $\frac{d_{\max} - d_{\min}}{d_{\min}} \to 0$, so nearest neighbors are barely closer than random training points, causing accuracy to degrade alongside latency. Fix accuracy via PCA/metric learning or switching to trees, and fix million-scale vector latency via ANN graphs like HNSW.
- **Cross-questions to expect:**
  - *If you normalize vectors to unit $L_2$ norm in 768-dim embedding space, doesn't cosine distance still work?* → Yes, because real embeddings live on a much lower-dimensional semantic **manifold** rather than filling 768 independent Gaussian coordinates—and HNSW indexes that manifold sub-linearly without axis-aligned hypercube splitting.
  - *Why does Manhattan ($L_1$) distance sometimes beat Euclidean ($L_2$) in moderate high dimensions?* → $L_2$ squares differences, amplifying noisy coordinates and accelerating distance concentration slightly faster than $L_1$.
- **Trap:** Claiming k-d trees always give $O(\log n)$ nearest-neighbor queries regardless of $d$.

## 7. Takeaways & Connections

- **Margin vs. local vs. generative:** Use `LinearSVC` / Naive Bayes for fast high-dim sparse text baselines, RBF SVM for clean medium-$N$ nonlinear boundaries, and k-NN only at low effective dimension with scaling.
- **Always scale for geometry:** Distance- and margin-based models break silently on unscaled columns.
- **Smooth counts and calibrate margins:** Use Laplace smoothing in Multinomial/Bernoulli NB, and apply Platt/isotonic calibration whenever raw SVM margins or Naive Bayes scores must act as probabilities.
- **Next:** [Decision Trees](03-decision-trees.md) drops smooth distance metrics altogether in favor of scale-invariant, axis-aligned recursive partitioning.
- **Related:** [ANN Algorithms: HNSW, IVF & DiskANN](../../ai-engineering/04-embeddings-and-vector-search/03-ann-algorithms-hnsw-ivf-diskann.md) shows how modern vector search scales nearest-neighbor lookup to billions of embeddings; [Calibration & Uncertainty](../04-evaluation/README.md) covers Platt scaling for SVM/NB probabilities.
