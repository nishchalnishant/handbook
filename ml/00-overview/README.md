---
module: "00 — Overview & Roadmap"
topic: "ML Curriculum Overview"
subtopic: "16-Module Architecture & Bridge to AI Engineering"
prerequisites: []
difficulty: "beginner"
tags: ["module-overview", "ml", "roadmap", "curriculum", "systems"]
status: "unread"
---
# 00 — Overview & Roadmap

This module orients software engineers and ML practitioners before diving into linear algebra, loss surfaces, or model architectures. It establishes a single mental model for machine learning systems, maps the **16-module ML curriculum (`00`–`15` + `practical/`)**, and shows how classical ML and deep learning fundamentals connect upward into modern LLM and agent systems in [`../../ai-engineering/README.md`](../../ai-engineering/README.md).

Read the three lessons in order if you are calibrating your study track or transitioning from backend/SWE work into ML. If you already know your target role, jump straight to Lesson 02 for the role-track matrix, or skip ahead to [01 — Math Foundations](../01-math-foundations/README.md).

| Lesson | What it covers | Difficulty |
|---|---|---|
| [01 — The ML Engineering Landscape](01-ml-engineering-landscape.md) | SWE-to-ML pipeline mental model, 4 learning paradigms, tabular vs. unstructured regime choice, 5 core failure modes, and causal intuition | beginner |
| [02 — ML to AI Engineering Roadmap](02-ml-to-ai-engineering-roadmap.md) | How modules `00`–`15` map upward into `ai-engineering/` (`08`, `10`, `11`, `12`, `17`) plus Classical MLE, Applied DS, AI Infra, and Full-Stack AI role tracks | beginner |
| [03 — Books and Reading Guide](03-books-and-reading-guide.md) | Curated synthesis of core ML engineering, statistical learning, and deep learning books—plus routing for LLM/agent reading | beginner |

## The 16-Module ML Track + Practical Lab Companion

The `ml/` track focuses on **first-principles math, tabular & classical ML, rigorous evaluation, deep learning mechanics, classical modalities, and production MLOps/system design**. Modern transformer internals, RAG, MCP agents, PEFT fine-tuning, and vLLM serving live in [`../../ai-engineering/README.md`](../../ai-engineering/README.md) so neither track drifts out of date.

| Module | Focus Area | Primary Output |
|---|---|---|
| [00 — Overview](README.md) | Orientation, paradigms, role roadmaps, reading guide | Study plan & mental model |
| [01 — Math Foundations](../01-math-foundations/README.md) | Linear algebra, probability, stats traps, optimization, learning theory, derivations | Analytical & debugging rigor |
| [02 — Data](../02-data/README.md) | NumPy/Polars, EDA, SQL, feature engineering, imbalance, data pipelines | Leak-free feature pipelines |
| [03 — Classical ML](../03-classical-ml/README.md) | Supervised/unsupervised models, GBDTs, clustering, time series, HPO, anomaly detection | High-leverage tabular baselines |
| [04 — Evaluation](../04-evaluation/README.md) | Metrics, CV splits, calibration, SHAP/LIME, A/B experimentation, causal inference | Honest offline & online measurement |
| [05 — Deep Learning Core](../05-deep-learning-core/README.md) | Backprop, activations, init, losses, optimizers, normalization, PyTorch | Reliable neural training loops |
| [06 — Architectures](../06-architectures/README.md) | RNN/LSTM, attention, transformers, GNNs, architecture selection | Sequence & graph inductive biases |
| [07 — Domains](../07-domains/README.md) | Applied NLP, computer vision, and forecasting workflows | Domain-specific feature/model choices |
| [08 — Generative Models](../08-generative/README.md) | VAEs, GANs, diffusion, flow matching, consistency models | Likelihood & sample-quality trade-offs |
| [09 — Reinforcement Learning](../09-reinforcement-learning/README.md) | MDPs, contextual bandits, Q-learning, policy gradients, offline RL | Sequential decision policies |
| [10 — Systems and Scale](../10-systems-and-scale/README.md) | Model compression, quantization, pruning, distributed training, cost | Compute & memory scaling |
| [11 — Production ML](../11-production-ml/README.md) | MLOps, deployment patterns, governance, real-time serving, feature stores, drift | Production reliability & monitoring |
| [12 — Responsible AI](../12-responsible-ai/README.md) | Privacy, fairness, adversarial robustness, safety governance | Risk & compliance controls |
| [13 — System Design](../13-system-design/README.md) | ML design framework, design patterns, and production case studies | End-to-end architecture fluency |
| [14 — Projects](../14-projects/README.md) | Runnable end-to-end tabular, retrieval, and adaptation projects | Portfolio & implementation proof |
| [15 — Interview Prep](../15-interview-prep/README.md) | Communication frameworks, tradeoff drills, ML coding, mock interviews | Interview execution |
| [Practical Companion](../practical/README.md) | `scikit-learn` & PyTorch workflows, cheatsheets, domain code drills | Copy-pasteable baseline templates |

## Study Aids & Cross-Handbook Links

- **Root Study Aids:** [Cheatsheet](../CHEATSHEET.md) · [Flashcards](../FLASHCARDS.md) · [Flowcharts](../FLOWCHARTS.md) · [Glossary](../GLOSSARY.md)
- **Next Lesson:** [01 — The ML Engineering Landscape](01-ml-engineering-landscape.md)
- **LLM & Agent Engineering Companion:** [`../../ai-engineering/README.md`](../../ai-engineering/README.md)
