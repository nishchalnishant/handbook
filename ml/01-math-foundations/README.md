---
module: "01 — Math Foundations"
topic: "Overview"
subtopic: "Linear Algebra, Probability, Hypothesis Testing, Optimization, Learning Theory & Derivations"
prerequisites: ["../00-overview/README.md"]
difficulty: "intermediate"
tags: ["math-foundations", "linear-algebra", "probability", "statistics", "optimization", "learning-theory", "derivations"]
status: "unread"
---
# 01 — Math Foundations

Every model failure in production or on a whiteboard traces back to a mathematical assumption breaking: an ill-conditioned feature matrix blowing up OLS/LoRA updates, a misspecified prior or likelihood collapsing tail probabilities, unchecked peeking inflating A/B false positives, Adam weight-decay entanglement, or an over-parameterized model memorizing noise before crossing the double-descent threshold.

Read Lessons `01`–`06` in order for a unified progression from linear algebra and probability to optimization, generalization theory, and pen-and-paper ML derivations—then drill `_rapid-fire.md` before interviews.

```mermaid
flowchart LR
    LA["01. Linear Algebra & Matrix Calculus"] --> PROB["02. Probability & Distributions"]
    PROB --> STATS["03. Hypothesis Testing & Stats Traps"]
    LA --> OPT["04. Optimization & Loss Landscapes"]
    PROB --> SLT["05. Statistical Learning Theory"]
    OPT --> SLT
    LA --> DER["06. Core ML Derivations"]
    PROB --> DER
    OPT --> DER
    STATS --> RF["_rapid-fire.md (Stats Drill)"]
```

## Module Lessons

| Lesson | Core Focus | Key Invariants & Takeaways |
|---|---|---|
| [01 — Linear Algebra and Matrix Calculus](01-linear-algebra-and-matrix-calculus.md) | Spectral Geometry, SVD/PCA, Jacobians, Hessians, Conditioning | Eigenvalues vs. singular values, `SVD` stability over $X^TX$, condition number $\kappa(A)$, `einsum` shapes |
| [02 — Probability and Distributions](02-probability-and-distributions.md) | Bayes, MLE/MAP, Conjugates, LLN/CLT, Information Theory | Gaussian/Laplace MAP as $L_2$/$L_1$, bias-variance decomposition, forward vs. reverse KL asymmetry |
| [03 — Hypothesis Testing and Statistical Traps](03-hypothesis-testing-and-stats-traps.md) | p-Values, Power & MDE, Parametric/Non-Parametric Tests, FDR | Sample-size inverse-square law, Welch vs. Student $t$-test, BH FDR, peeking & Simpson's paradox |
| [04 — Optimization and Loss Landscapes](04-optimization-and-loss-landscapes.md) | Convexity, Saddle Points, Momentum, AdamW, L-BFGS, SAM | Decoupled weight decay vs. adaptive $L_2$, K-FAC/natural gradient, cosine schedules & gradient clipping |
| [05 — Statistical Learning Theory](05-statistical-learning-theory.md) | Bias-Variance, PAC Bounds, VC Dimension, Rademacher, Double Descent | Uniform convergence bounds, No-Free-Lunch theorem, grokking & benign overfitting in deep nets |
| [06 — Core ML Derivations](06-core-ml-derivations.md) | OLS, Ridge MAP, Logistic BCE, Softmax Jacobian, SVM KKT, ELBO, PCA | Whiteboard-ready step-by-step gradients, KKT complementary slackness, VAE/EM ELBO decomposition |

## Quick Reference & Study Aids

| Resource | What it covers |
|---|---|
| [Statistics & Probability Rapid-Fire](_rapid-fire.md) | Fast Q&A drill on distributions, Bayes, MLE/MAP, hypothesis tests, CI traps, and A/B pitfalls |
| [Root ML Cheatsheet](../CHEATSHEET.md) | High-density formulas and decision rules across all 16 ML modules |
| [Root ML Flashcards](../FLASHCARDS.md) | Active-recall prompts for core definitions and failure modes |
| [Root ML Flowcharts](../FLOWCHARTS.md) | End-to-end model, metric, and optimizer selection trees |
| [Root ML Glossary](../GLOSSARY.md) | Canonical definitions for ML and statistical terminology |

## Next Modules

- **Build leak-free feature matrices:** [02 — Data](../02-data/README.md)
- **Apply math to tabular baselines:** [03 — Classical ML](../03-classical-ml/README.md)
- **Connect stats to online testing & causality:** [04 — Evaluation](../04-evaluation/README.md)
- **Scale gradients into neural architectures:** [05 — Deep Learning Core](../05-deep-learning-core/README.md)
