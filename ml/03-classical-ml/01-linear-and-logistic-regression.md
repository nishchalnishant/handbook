---
module: "03 — Classical ML"
topic: "Linear & Logistic Regression"
subtopic: "OLS Assumptions & Collinearity, Ridge/Lasso/ElasticNet Geometry, Log-Odds, Cross-Entropy, Calibration, and Softmax"
prerequisites:
  - "../01-math-foundations/README.md"
  - "../02-data/02-eda-cleaning-and-preprocessing.md"
difficulty: "beginner"
tags:
  - "linear-regression"
  - "logistic-regression"
  - "ridge"
  - "lasso"
  - "elasticnet"
  - "calibration"
status: "unread"
---
# Linear & Logistic Regression

```mermaid
flowchart LR
    X["Scaled Features X"] --> LIN["Linear Predictor (z = w^T x + b)"]
    LIN -->|"Continuous Target"| OLS["OLS / Ridge / Lasso / ElasticNet"]
    LIN -->|"Binary Target"| SIG["Sigmoid p = 1 / (1 + e^-z) + BCE Loss"]
    LIN -->|"K-Class Target"| SOFT["Softmax p_k + Categorical Cross-Entropy"]
```

## 1. The Problem & Intuition

Suppose you need a fast, interpretable baseline for house prices or credit default probability. Linear regression fits a hyperplane $\hat{y} = w^\top x + b$ by minimizing squared residuals, and logistic regression passes that same linear score through a sigmoid $\sigma(w^\top x + b)$ to output probabilities.

Two structural failures immediately trip up naive implementations:
1. **Collinearity & High Variance in OLS:** When two predictors move together (e.g., `square_feet` and `num_rooms`), $(X^\top X)$ becomes nearly singular. Tiny measurement noise flips $w_1 = +5000, w_2 = -4990$, exploding weight variance and ruining generalization.
2. **Applying OLS / MSE to Classification:** Passing unbounded linear predictions through a threshold, or training a sigmoid with squared error $\frac{1}{2}(\sigma(w^\top x) - y)^2$, produces a **non-convex loss surface** with flat saturation gradients when predictions are confidently wrong ($\sigma(z) \approx 0$ when $y = 1$). Modeling **log-odds** linearly and optimizing **binary cross-entropy** restores strict convexity and strong error gradients.

## 2. First-Principles Mechanics

### OLS Assumptions, Normal Equation, and Collinearity

Under Ordinary Least Squares (OLS), we minimize $J(w) = \frac{1}{2n}\|Xw - y\|_2^2$ (absorbing bias $b$ into an extra `1` column). Setting $\nabla_w J = 0$ yields the Normal Equation:
$$w^* = (X^\top X)^{-1} X^\top y$$
- **Complexity tradeoff:** Exact inversion (or QR/SVD in practice) costs $O(n d^2 + d^3)$, which beats iterative gradient descent when $d < 10{,}000$; for $d > 50{,}000$, use SGD / L-BFGS ($O(n d)$ per epoch).
- **Gauss-Markov Assumptions:** Linearity in parameters, independent observations, homoscedastic errors ($\text{Var}(\epsilon_i \mid X) = \sigma^2$), zero conditional mean ($\mathbb{E}[\epsilon \mid X] = 0$), and full column rank (no multicollinearity). Under collinearity, Variance Inflation Factor $\text{VIF}_j = \frac{1}{1 - R_j^2} > 10$ signals unstable standard errors even when overall prediction error looks acceptable.

### Regularization: Ridge ($L_2$), Lasso ($L_1$), and ElasticNet

Adding a complexity penalty trades small bias for large variance reduction:

| Method | Objective Penalty | Closed Form? | Weight Effect & Geometry | Bayesian MAP Prior |
|---|---|---|---|---|
| **Ridge ($L_2$)** | $+\lambda \|w\|_2^2$ | Yes: $(X^\top X + \lambda I)^{-1} X^\top y$ | Smoothly shrinks all weights; splits weight across correlated features; never exact `0` | Gaussian $\mathcal{N}(0, \tau^2 I)$ |
| **Lasso ($L_1$)** | $+\lambda \|w\|_1$ | No (coordinate descent / subgradient) | Diamond constraint corners lie on axes $\implies$ drives weak weights to **exact `0`**; unstable on collinear groups | Laplace $\text{Laplace}(0, b)$ |
| **ElasticNet** | $+\lambda_1 \|w\|_1 + \lambda_2 \|w\|_2^2$ | No (coordinate descent) | Strict convexity along correlated twins + exact sparsity on noise | Gaussian + Laplace mixture |

Note: **never penalize the intercept $b$**, and always standardize features inside a `Pipeline` before applying $L_1$/$L_2$ penalties so units (`km` vs `meters`) do not bias shrinkage.

### Logistic Regression, Cross-Entropy, Calibration & Multinomial Softmax

Instead of modeling $p \in [0, 1]$ linearly, assume the **log-odds (logit)** is linear:
$$\ln\!\left(\frac{p}{1 - p}\right) = w^\top x + b \iff p = \sigma(z) = \frac{1}{1 + e^{-z}}$$
Maximizing Bernoulli log-likelihood equals minimizing Binary Cross-Entropy (log-loss):
$$\mathcal{L}(w) = -\frac{1}{n} \sum_{i=1}^{n} \Big[y_i \ln \hat{p}_i + (1 - y_i)\ln(1 - \hat{p}_i)\Big]$$
Taking the derivative yields an intuitive residual-weighted update identical in form to OLS:
$$\nabla_w \mathcal{L}(w) = \frac{1}{n} X^\top (\hat{p} - y)$$
Because log-loss is a **proper scoring rule** (uniquely minimized in expectation when $\hat{p}(x) = P(Y=1 \mid x)$), well-specified logistic regression outputs **natively calibrated probabilities** without post-hoc Platt scaling.

- **Multiclass extension (Softmax):** For $K$ classes with weight matrix $W \in \mathbb{R}^{K \times d}$, $P(Y=k \mid x) = \frac{\exp(w_k^\top x)}{\sum_{j=1}^K \exp(w_j^\top x)}$ minimized under categorical cross-entropy (subtracting $\max_j z_j$ before `exp` for numerical stability).
- **Scikit-learn `C` parameter trap:** `LogisticRegression(C=...)` uses **inverse** regularization strength ($C = 1/\lambda$): smaller `C` means *stronger* regularization, whereas `Ridge(alpha=...)` and `Lasso(alpha=...)` set $\alpha = \lambda$ directly.

## 3. Worked Numerical / Trace Example

### Part A — Ridge Rescuing Collinear OLS

Suppose $X = \begin{pmatrix} 1 & 1 \\ 1 & 1.01 \end{pmatrix}$ (nearly collinear features!) and $y = \begin{pmatrix} 2.0 \\ 2.02 \end{pmatrix}$:
- $X^\top X = \begin{pmatrix} 2 & 2.01 \\ 2.01 & 2.0201 \end{pmatrix}$, determinant $= 2(2.0201) - 2.01^2 = 4.0402 - 4.0401 = \mathbf{0.0001}$.
- $X^\top y = \begin{pmatrix} 4.02 \\ 4.0402 \end{pmatrix}$.
- **OLS solution:** $(X^\top X)^{-1} X^\top y = \frac{1}{0.0001}\begin{pmatrix} 2.0201 & -2.01 \\ -2.01 & 2 \end{pmatrix}\begin{pmatrix} 4.02 \\ 4.0402 \end{pmatrix} = \begin{pmatrix} 0.0 \\ 2.0 \end{pmatrix}$. Now perturb $y_2$ by tiny sensor noise $+0.01$ ($y = [2.0, 2.03]^\top$): OLS jumps wildly to $w = [-1.0,\; 3.0]^\top$!
- **Ridge with $\lambda = 0.1$:** $X^\top X + 0.1 I = \begin{pmatrix} 2.1 & 2.01 \\ 2.01 & 2.1201 \end{pmatrix}$, determinant $= 0.4121$ (`4121x` better conditioned!). Solving with perturbed $y = [2.0, 2.03]^\top$ gives $w_{\text{Ridge}} \approx [0.97,\; 1.00]^\top$—splitting credit evenly and stably across both collinear features.

### Part B — One Step of Logistic Regression Gradient Descent

Let a single sample be $x = [2.0,\; -1.0]^\top$, $y = 1$, initial $w = [0.0,\; 0.0]^\top$, $b = 0.0$, learning rate $\eta = 0.5$:
1. Logit: $z = w^\top x + b = 0.0 \implies \hat{p} = \sigma(0) = 0.50$.
2. Binary cross-entropy loss: $\mathcal{L} = -\ln(0.50) = 0.6931$.
3. Gradient: $\nabla_w \mathcal{L} = (\hat{p} - y) x = (0.50 - 1.0)[2.0,\; -1.0]^\top = [-1.0,\; +0.5]^\top$, $\frac{\partial \mathcal{L}}{\partial b} = -0.5$.
4. Update: $w_{\text{new}} = [0, 0]^\top - 0.5[-1.0, +0.5]^\top = [0.50,\; -0.25]^\top$, $b_{\text{new}} = 0.25$.
5. New logit: $z_{\text{new}} = 0.50(2.0) + (-0.25)(-1.0) + 0.25 = 1.50 \implies \hat{p}_{\text{new}} = \sigma(1.50) = \mathbf{0.8176}$, dropping loss from `0.6931` to `0.2014` in one step.

## 4. Minimal Production / Reference Pattern

```python
from __future__ import annotations

import numpy as np
from sklearn.datasets import make_classification, make_regression
from sklearn.linear_model import ElasticNetCV, LogisticRegressionCV, RidgeCV
from sklearn.model_selection import StratifiedKFold, cross_val_score
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import StandardScaler


def fit_regularized_baselines() -> dict[str, float]:
    """Fit leakage-safe Ridge, ElasticNet, and L2-regularized Logistic baselines."""
    X_reg, y_reg = make_regression(
        n_samples=300, n_features=20, n_informative=5, noise=10.0, random_state=42
    )
    ridge_pipe = Pipeline(
        [
            ("scale", StandardScaler()),
            ("ridge", RidgeCV(alphas=np.logspace(-3, 3, 13))),
        ]
    )
    enet_pipe = Pipeline(
        [
            ("scale", StandardScaler()),
            ("enet", ElasticNetCV(l1_ratio=[0.1, 0.5, 0.9], cv=5, random_state=42)),
        ]
    )
    ridge_pipe.fit(X_reg, y_reg)
    enet_pipe.fit(X_reg, y_reg)

    X_cls, y_cls = make_classification(
        n_samples=400, n_features=15, n_informative=6, random_state=42
    )
    logit_pipe = Pipeline(
        [
            ("scale", StandardScaler()),
            ("clf", LogisticRegressionCV(Cs=10, cv=5, max_iter=1000, random_state=42)),
        ]
    )
    cv = StratifiedKFold(n_splits=5, shuffle=True, random_state=42)
    auc = cross_val_score(logit_pipe, X_cls, y_cls, cv=cv, scoring="roc_auc").mean()
    return {
        "ridge_r2": round(float(ridge_pipe.score(X_reg, y_reg)), 4),
        "enet_nonzero_weights": int((enet_pipe.named_steps["enet"].coef_ != 0).sum()),
        "logit_cv_auc": round(float(auc), 4),
    }


if __name__ == "__main__":
    print(fit_regularized_baselines())
```

## 5. Failure Modes, Tradeoffs & Reality

| Failure Mode | Symptom | Root Cause | Fix |
|---|---|---|---|
| **Unscaled features + Ridge/Lasso** | Large-scale numeric column escapes shrinkage; small-scale feature gets crushed | Penalty $\lambda \sum w_j^2$ treats raw weight units equally | Wrap `StandardScaler()` before `Ridge`/`Lasso`/`LogisticRegression` in `Pipeline` |
| **Multicollinearity in OLS** | Weights flip sign wildly on tiny data splits; huge `VIF` | $X^\top X$ nearly singular ($\det \approx 0$) | Drop one duplicate (`drop_first=True`), use Ridge, or check VIF |
| **Linearly non-separable boundary** | Logistic CV AUC stalls despite 10x more training rows | Model has high **bias** (decision boundary $w^\top x + b = 0$ is flat) | Add interaction crosses, splines/polynomials, or switch to GBDT |
| **Perfect separation in Logistic** | Weights diverge to $\pm\infty$ (`ConvergenceWarning`) | Unregularized MLE pushes $\sigma(w^\top x) \to 0/1$ infinitely | Ensure finite `C` (default `C=1.0` L2 penalty prevents divergence) |
| **Dummy variable trap** | Singular design matrix in unregularized OLS | One-hot encoding all $K$ levels plus an intercept creates linear dependence | Use `drop="first"` (or `drop="if_binary"`) or keep regularization active |

**What breaks first in practice:** **Feature scaling omissions** and **missing domain nonlinearity**. Teams run `LogisticRegression` on raw skewed dollar amounts mixed with ratios, or forget that adding more rows cannot cure a linear bias ceiling when the true log-odds depend on `amount / balance` or threshold interactions.

## 6. Interview Angles

### [Easy] Why does Logistic Regression optimize binary cross-entropy instead of Mean Squared Error on sigmoid outputs?
- **Answer:** MSE composed with a sigmoid $\frac{1}{2}(\sigma(w^\top x) - y)^2$ is **non-convex**, creating saddle points and local minima, and its gradient contains $\sigma'(z) = \sigma(z)(1 - \sigma(z))$, which vanishes whenever $\sigma(z) \to 0$ or $1$—meaning confidently wrong predictions receive almost zero gradient! Cross-entropy cancels the $\sigma'(z)$ saturation factor: its gradient simplifies to $(\hat{p} - y)x$, making the loss strictly convex (with $L_2$) and providing maximum corrective gradient precisely when the model is confidently wrong.
- **Cross-questions to expect:**
  - *What probabilistic model underlies Logistic Regression?* → A Bernoulli likelihood where log-odds $\ln\frac{p}{1-p}$ are linear in $x$; minimizing cross-entropy is exact Maximum Likelihood Estimation (MLE).
  - *Why are Logistic Regression probabilities natively calibrated?* → Cross-entropy is a strictly proper scoring rule; when the linear log-odds assumption holds, the global optimum matches true $P(Y=1 \mid x)$.
- **Trap:** Calling Logistic Regression "a regression algorithm with a 0.5 step threshold"—the threshold is only a post-hoc decision rule; the model learns calibrated log-odds.

### [Medium] Explain the geometric and Bayesian differences between Ridge ($L_2$), Lasso ($L_1$), and ElasticNet. Why can't Lasso reliably select features when predictors are correlated?
- **Answer:** Geometrically, constrained optimization minimizes training loss subject to $\|w\|_2^2 \le t$ (a smooth hypersphere) or $\|w\|_1 \le t$ (a diamond/cross-polytope with sharp corners on the coordinate axes). Loss contours almost always intersect the diamond at a corner where some weights equal **exact zero** (Lasso sparsity), whereas smooth spheres almost never touch strictly on an axis (Ridge shrinks weights asymptotically toward zero without zeroing them). Bayesian view: Ridge corresponds to a zero-mean Gaussian prior, Lasso to a sharper-peaked Laplace prior. When two features are collinear, the $L_1$ diamond edge aligns with the flat loss valley $w_1 + w_2 = c$, so tiny data jitter flips selection arbitrarily between $w_1$ and $w_2$; ElasticNet adds $L_2$ curvature to select correlated groups together.
- **Cross-questions to expect:**
  - *In `sklearn.linear_model.LogisticRegression(C=0.01)`, is regularization strong or weak?* → Strong! `C` is inverse regularization strength ($1/\lambda$).
  - *Should the intercept $b$ be regularized?* → No; regularizing $b$ makes predictions depend on the arbitrary origin/centering of $y$.
- **Trap:** Claiming $L_1$ is "always better because it performs feature selection"—when true effects are dense across correlated features, Ridge consistently achieves lower prediction error.

### [Hard] Your OLS linear model has `R^2 = 0.91` on validation, yet the coefficient on `square_feet` flipped negative (`-140`) while `living_area_m2` is `+1520`. Diagnose the math and how you resolve it depending on whether you care about prediction vs. causal inference.
- **Answer:** `square_feet` and `living_area_m2` are nearly perfectly collinear ($\text{VIF} \gg 10$). Because $(X^\top X)$ has a near-zero eigenvalue along the difference direction $(w_1 - 10.76 w_2)$, OLS variance $\text{Var}(\hat{w}) = \sigma^2 (X^\top X)^{-1}$ explodes along that axis—producing huge opposite-sign coefficients that cancel out in $\hat{y}$ (leaving `R^2 = 0.91` high for in-distribution predictions) while destroying coefficient interpretability. If you only need **prediction**, Ridge ($\lambda I$ shifts every eigenvalue by $+\lambda$, bounding $(X^\top X + \lambda I)^{-1}$) stabilizes the weights cleanly. If you need **causal or interpretable coefficients**, drop redundant unit-scaled columns or merge them via domain knowledge; never interpret raw collinear weights causally.
- **Cross-questions to expect:**
  - *What happens at test time if a row violates the training collinearity (e.g., data entry error in `square_feet` alone)?* → Opposite huge weights no longer cancel, causing catastrophic extrapolation errors—another reason to apply Ridge or prune collinear columns.
  - *How does SVD solve OLS more stably than explicitly forming $(X^\top X)^{-1}$?* → Forming $X^\top X$ squares the condition number $\kappa(X)$ to $\kappa(X)^2$, amplifying floating-point precision loss; SVD / QR operates directly at condition number $\kappa(X)$.
- **Trap:** Looking only at `R^2` and assuming negative coefficient signs mean a variable truly lowers price.

## 7. Takeaways & Connections

- **Regularization is conditioning:** Ridge stabilizes collinear $(X^\top X)^{-1}$ via $\lambda I$; Lasso induces sparsity via axis-aligned $L_1$ corners; ElasticNet gets both safely.
- **Scale before penalizing:** Always place `StandardScaler` inside a `Pipeline` prior to regularized linear/logistic models.
- **Log-loss yields calibrated probabilities:** Because cross-entropy is a convex proper scoring rule, well-specified logistic regression stays calibrated without extra post-hoc steps.
- **Next:** [SVM, k-NN & Naive Bayes](02-svm-knn-and-naive-bayes.md) explores margin maximization, kernel spaces, distance-based local learners, and generative conditional independence.
- **Related:** [Feature Selection](../02-data/05-feature-selection.md) uses Lasso/ElasticNet for embedded pruning; [Calibration & Uncertainty](../04-evaluation/README.md) covers Platt scaling and reliability diagrams when linear log-odds assumptions break.
