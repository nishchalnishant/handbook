---
module: "ML Overview"
topic: "ML Engineering Handbook Home"
subtopic: "16-Module Curriculum Architecture, Practical Companion & AI Engineering Bridge"
prerequisites: []
difficulty: "beginner"
tags: ["handbook", "ml", "curriculum", "roadmap", "interview-prep"]
status: "unread"
---

# Machine Learning Engineering Handbook: First Principles to Production

Welcome to the **Machine Learning Engineering Handbook** — an intuition-first, systems-grounded curriculum taking software and ML practitioners from linear algebra and tabular baselines through deep learning, generative & RL foundations, production MLOps, and senior ML system design.

> [!NOTE]
> The restructured `ml/` track spans **16 progressive modules (`00`–`15`)** plus **`practical/`** coding workflows, totaling **224 Markdown guides**, **77 runnable Python scripts**, **12 ML system design case studies**, **5 hands-on projects**, **29 EA condensed ML/AI scenarios**, and **8 Go inference infrastructure drills**. For modern LLM internals, RAG, MCP agents, PEFT fine-tuning, and vLLM serving depth, see our companion handbook at [`../ai-engineering/README.md`](../ai-engineering/README.md).

---

## 1. Quick Navigation & Study Aids

| Resource | Purpose | Best Time to Open |
|---|---|---|
| **[Cheatsheet](CHEATSHEET.md)** | Core equations, numerical defaults, complexity/VRAM sizing, and loss/CV/metric matrices | Before coding rounds or 1-hour final review |
| **[Flowcharts](FLOWCHARTS.md)** | 5 Mermaid decision & incident triage trees (model choice, CV/leakage, DL bugs, eval/AB, prod drift) | When framing a problem or debugging a failure |
| **[Flashcards](FLASHCARDS.md)** | Active-recall Q&A deck across `01`–`13` with formulas, failure modes, and interview traps | Daily 10-minute recall drills |
| **[Glossary](GLOSSARY.md)** | Problem-first ML terminology covering stats, classical ML, DL, evaluation, and production skew | Fast concept lookup without textbook bloat |
| **[Study Plans](15-interview-prep/study-plans/README.md)** | 1-Day Rapid Review, 1-Week Classical ML Loop, and 4-Week Full-Stack ML + AI tracks | When calibrating a schedule to your interview date |
| **[Table of Contents](SUMMARY.md)** | Complete file-by-file map across all 224 Markdown lessons, drills, and templates | Browsing every sub-lesson in sequence |

---

## 2. How Every Core Lesson Is Structured

Every core tutorial lesson follows a consistent **7-Section Blueprint** engineered to build causal intuition before formalism:

1. **The Problem & Intuition:** Concrete failure of the naive approach and the mental model that fixes it.
2. **First-Principles Mechanics:** Equations, geometry, and invariances derived directly from the bottleneck.
3. **Worked Numerical / Trace Example:** Hand-computed arithmetic or step-by-step execution traces with real numbers.
4. **Minimal Production / Reference Pattern:** Clean, runnable Python/PyTorch/sklearn patterns checked with `ast.parse`.
5. **Failure Modes, Tradeoffs & Reality:** Diagnostic tables and what breaks first under production traffic or drift.
6. **Interview Angles:** Calibrated Easy, Medium, and Hard Q&As complete with **Cross-questions to expect:** and **Trap:** alerts.
7. **Takeaways & Connections:** Synthesis and verified links forward, backward, and upward into `ai-engineering/`.

---

## 3. Curriculum Architecture & Learning Flow

```mermaid
flowchart TD
    subgraph ACT1["Act 1 · Orientation, Math & Data"]
        M00["00 Overview & Tracks"] --> M01["01 Math Foundations"]
        M01 --> M02["02 Data & Leakage"]
    end

    subgraph ACT2["Act 2 · Classical ML & Rigorous Evaluation"]
        M02 --> M03["03 Classical ML"]
        M03 --> M04["04 Evaluation & Causal"]
    end

    subgraph ACT3["Act 3 · Deep Learning, Domains, GenAI & RL"]
        M04 --> M05["05 Deep Learning Core"]
        M05 --> M06["06 Architectures"]
        M06 --> M07["07 Applied Domains"]
        M06 --> M08["08 Generative Models"]
        M05 --> M09["09 Reinforcement Learning"]
    end

    subgraph ACT4["Act 4 · Systems, Production & Design"]
        M07 --> M10["10 Systems & Scale"]
        M08 --> M10
        M09 --> M10
        M10 --> M11["11 Production ML"]
        M11 --> M12["12 Responsible AI"]
        M12 --> M13["13 System Design (12 Cases)"]
    end

    subgraph ACT5["Act 5 · Execution & AI Bridge"]
        M13 --> M14["14 Projects (5) & Practical"]
        M14 --> M15["15 Interview Prep & Drills"]
        M15 -->|"LLM, RAG, Agents & vLLM"| AIE["ai-engineering/ Handbook"]
    end
```

---

## 4. Complete Module Map (`00`–`15` + `practical/`)

| Module | Focus Area | Key Contents & Artifacts |
|---|---|---|
| **[00 Overview](00-overview/README.md)** | Orientation & Tracks | [ML Engineering Landscape](00-overview/01-ml-engineering-landscape.md), [ML-to-AI Roadmap](00-overview/02-ml-to-ai-engineering-roadmap.md), [Books & Reading Guide](00-overview/03-books-and-reading-guide.md) |
| **[01 Math Foundations](01-math-foundations/README.md)** | Analytical Rigor | [Linear Algebra & Matrix Calculus](01-math-foundations/01-linear-algebra-and-matrix-calculus.md), [Probability](01-math-foundations/02-probability-and-distributions.md), [Stats Traps](01-math-foundations/03-hypothesis-testing-and-stats-traps.md), [Optimization](01-math-foundations/04-optimization-and-loss-landscapes.md), [Learning Theory](01-math-foundations/05-statistical-learning-theory.md), [Core Derivations](01-math-foundations/06-core-ml-derivations.md), [Rapid-Fire Stats](01-math-foundations/_rapid-fire.md) |
| **[02 Data](02-data/README.md)** | Pipelines & Features | [Python/Polars Tooling](02-data/01-python-data-tooling.md), [EDA & Preprocessing](02-data/02-eda-cleaning-and-preprocessing.md), [Feature Engineering & Leakage](02-data/03-feature-engineering-and-leakage.md), [SQL](02-data/04-sql-for-interviews.md), [Feature Selection](02-data/05-feature-selection.md), [Imbalanced Data](02-data/06-imbalanced-data.md), [Data Engineering](02-data/07-data-engineering.md) |
| **[03 Classical ML](03-classical-ml/README.md)** | Tabular Baselines | [Linear/Logistic](03-classical-ml/01-linear-and-logistic-regression.md), [SVM/k-NN/NB](03-classical-ml/02-svm-knn-and-naive-bayes.md), [Trees](03-classical-ml/03-decision-trees.md), [Ensembles & GBDTs](03-classical-ml/04-ensemble-methods.md), [Clustering](03-classical-ml/05-clustering-and-unsupervised.md), [Dim Reduction](03-classical-ml/06-dimensionality-reduction.md), [When Classical Wins](03-classical-ml/07-when-classical-ml-wins.md), [HPO](03-classical-ml/08-hyperparameter-optimization.md), [Anomaly Detection](03-classical-ml/09-anomaly-detection.md), [Comparison](03-classical-ml/_comparison.md) |
| **[04 Evaluation](04-evaluation/README.md)** | Offline & Online Truth | [Metrics](04-evaluation/01-classification-regression-ranking-metrics.md), [Error Analysis](04-evaluation/02-error-analysis-and-offline-online-gap.md), [Cross-Validation](04-evaluation/03-cross-validation.md), [Calibration & Conformal](04-evaluation/04-calibration-and-uncertainty.md), [Interpretation](04-evaluation/05-model-interpretation.md), [A/B Testing & CUPED](04-evaluation/06-ab-testing-experimentation.md), [Causal Inference](04-evaluation/07-causal-inference.md) |
| **[05 Deep Learning Core](05-deep-learning-core/README.md)** | Neural Mechanics | [Backprop](05-deep-learning-core/01-backpropagation.md), [Activations](05-deep-learning-core/02-activation-functions.md), [Weight Init](05-deep-learning-core/03-weight-initialization.md), [Skip Connections](05-deep-learning-core/04-hidden-layers-and-skip-connections.md), [Losses](05-deep-learning-core/05-loss-functions.md), [Optimisers & AMP](05-deep-learning-core/06-optimisers.md), [Normalization](05-deep-learning-core/07-normalization.md), [Regularization](05-deep-learning-core/08-regularization.md), [PyTorch](05-deep-learning-core/09-pytorch-fundamentals.md), [Transfer Learning](05-deep-learning-core/10-transfer-learning.md), [10-Min Card](05-deep-learning-core/_cheatsheet.md) |
| **[06 Architectures](06-architectures/README.md)** | Inductive Biases | [CNNs & ResNet](06-architectures/01-cnn-and-resnet.md), [RNN/LSTM/GRU](06-architectures/02-rnn-lstm-gru.md), [Attention & Transformer Bridge](06-architectures/03-attention-and-transformers-bridge.md), [GNNs & Selection](06-architectures/04-gnn-and-architecture-selection.md) |
| **[07 Domains](07-domains/README.md)** | NLP, CV & Time Series | [Classical & Task NLP](07-domains/01-classical-and-task-nlp.md), [CV: CNNs & ViTs](07-domains/02-cv-foundations-cnns-and-vits.md), [Detection & Segmentation](07-domains/03-object-detection-and-segmentation.md), [TS Classical & Features](07-domains/04-time-series-classical-and-features.md), [TS Deep & Foundation](07-domains/05-time-series-deep-and-foundation.md), [TS Anomaly & Drift](07-domains/06-time-series-anomaly-and-drift.md) |
| **[08 Generative](08-generative/README.md)** | Likelihood & Sampling | [Autoencoders & VAEs](08-generative/01-autoencoders-and-vaes.md), [GANs](08-generative/02-gans.md), [Diffusion & Flow Matching](08-generative/03-diffusion-and-flow-matching.md), [Flows & Autoregressive](08-generative/04-normalizing-flows-and-autoregressive.md) |
| **[09 Reinforcement Learning](09-reinforcement-learning/README.md)** | Sequential Decisions | [MDPs & Bellman](09-reinforcement-learning/01-rl-foundations.md), [Bandits](09-reinforcement-learning/02-bandits-and-exploration.md), [Value-Based / DQN](09-reinforcement-learning/03-value-based-methods.md), [PPO, GRPO & SAC](09-reinforcement-learning/04-policy-gradient-methods.md), [Offline, MuZero & MARL](09-reinforcement-learning/05-advanced-and-deep-rl.md) |
| **[10 Systems & Scale](10-systems-and-scale/README.md)** | Compute & Memory | [Distillation](10-systems-and-scale/01-model-compression-and-distillation.md), [Quantization & Pruning](10-systems-and-scale/02-quantization-and-pruning.md), [ML FinOps](10-systems-and-scale/03-cost-optimization-and-finops.md), [DDP, ZeRO & FSDP](10-systems-and-scale/04-distributed-training-and-reliability.md) |
| **[11 Production ML](11-production-ml/README.md)** | Serving & Monitoring | [Lifecycle & Drift](11-production-ml/01-mlops-lifecycle-and-monitoring.md), [Rollouts](11-production-ml/02-deployment-patterns.md), [Governance](11-production-ml/03-model-governance.md), [Streaming ML](11-production-ml/04-real-time-and-streaming-ml.md), [Data Pipelines](11-production-ml/05-data-engineering-pipelines.md), [Feature Stores](11-production-ml/06-feature-store-architecture.md), [Embedding Pipelines](11-production-ml/07-embedding-pipelines-for-search-recsys.md), [Registry](11-production-ml/08-model-registry-and-versioning.md), [Diagnosis Playbook](11-production-ml/09-production-diagnosis-playbook.md), [10-Min Card](11-production-ml/_revision.md) |
| **[12 Responsible AI](12-responsible-ai/README.md)** | Trust & Safety | [Privacy & Fairness](12-responsible-ai/01-privacy-and-fairness.md), [Adversarial Robustness](12-responsible-ai/02-adversarial-robustness.md), [Governance & LLM Bridge](12-responsible-ai/03-governance-safety-and-llm-bridge.md) |
| **[13 System Design](13-system-design/README.md)** | Architecture & 12 Cases | [45-Min Framework](13-system-design/01-ml-system-design-framework.md), [Design Patterns](13-system-design/02-ml-engineering-and-patterns.md), 12 cases ([Ad CTR](13-system-design/cases/01-ad-ctr-prediction.md), [LTV](13-system-design/cases/02-customer-ltv-prediction.md), [ETA/Surge](13-system-design/cases/03-eta-and-surge-pricing.md), [RTB](13-system-design/cases/04-real-time-bidding.md), [Fraud](13-system-design/cases/05-fraud-detection.md), [Clinical](13-system-design/cases/06-clinical-ml-system.md), [Moderation](13-system-design/cases/07-content-moderation.md), [Feed](13-system-design/cases/08-news-feed-ranking.md), [Search](13-system-design/cases/09-search-ranking.md), [Personalization](13-system-design/cases/10-personalization.md), [RecSys](13-system-design/cases/11-recommendation-system.md), [Video Recs](13-system-design/cases/12-video-recommendation.md)) |
| **[14 Projects](14-projects/README.md)** | 5 Runnable Builds | [01 Tabular ML](14-projects/01-tabular-ml-pipeline/README.md), [02 RAG Pipeline](14-projects/02-rag-pipeline/README.md), [03 LoRA Fine-Tuning](14-projects/03-llm-finetuning/README.md), [04 Multi-Agent A2A+MCP](14-projects/04-multi-agent-a2a-mcp/README.md), [05 Interview Template](14-projects/05-interview-template/README.md) |
| **[15 Interview Prep](15-interview-prep/README.md)** | Drills & Mock Loops | [90-Min Playbook](15-interview-prep/02-playbook-90min.md), [Tradeoff Bank](15-interview-prep/04-tradeoffs.md), [ML Coding Patterns](15-interview-prep/11-ml-coding-patterns.md), [Master Q&A](15-interview-prep/_interview-questions.md), [Study Plans](15-interview-prep/study-plans/README.md), [29 EA Scenarios](15-interview-prep/ea/sde2-handbook/README.md), [8 Go Inference Drills](15-interview-prep/practice/go-inference/README.md), [System Design Mocks](15-interview-prep/practice/system-design/README.md) |
| **[Practical Companion](practical/README.md)** | Copy-Paste Templates | [sklearn Workflow](practical/sklearn_standard_workflow.py), [PyTorch Workflow](practical/pytorch_standard_workflow.py), [sklearn Cheatsheet](practical/sklearn_cheatsheet.md), [PyTorch Cheatsheet](practical/pytorch_cheatsheet.md), [Round 3 Prep](practical/files/README.md) |

---

## 5. Role-Specific Study Tracks

Choose the track matched to your timeline and target role (full daily schedules in [`15-interview-prep/study-plans/README.md`](15-interview-prep/study-plans/README.md)):

- **1-Day Rapid Review (Last 24 Hours):** Lock answer framing with [Communication Framework](15-interview-prep/01-communication-framework.md), run [DAY-ONE Diagnostic](15-interview-prep/practice/DAY-ONE.md), drill [Tradeoffs](15-interview-prep/04-tradeoffs.md), and write core NumPy/PyTorch blocks from [ML Coding Patterns](15-interview-prep/11-ml-coding-patterns.md).
- **1-Week Classical ML & Production Loop:** Focus on [`02-data`](02-data/README.md), [`03-classical-ml`](03-classical-ml/README.md), [`04-evaluation`](04-evaluation/README.md), [`11-production-ml`](11-production-ml/README.md), and high-leverage cases in [`13-system-design`](13-system-design/README.md) ([Fraud](13-system-design/cases/05-fraud-detection.md), [RecSys](13-system-design/cases/11-recommendation-system.md)).
- **4-Week Full-Stack ML + AI Engineering Track:** Pair Weeks 1–2 (`01`–`13` + [Tabular Project](14-projects/01-tabular-ml-pipeline/README.md)) with Weeks 3–4 inside [`../ai-engineering/README.md`](../ai-engineering/README.md) for transformers, RAG, agents, fine-tuning, and inference serving.
- **Inference Data Plane / AI Infrastructure Track:** Follow [`15-interview-prep/inference-data-plane/README.md`](15-interview-prep/inference-data-plane/README.md) and complete the **8 Go inference drills** ([`15-interview-prep/practice/go-inference/README.md`](15-interview-prep/practice/go-inference/README.md)) alongside [`../ai-engineering/12-inference-serving-and-ai-infra/README.md`](../ai-engineering/12-inference-serving-and-ai-infra/README.md).

---

## 6. Bridge to AI Engineering (`../ai-engineering/`)

This handbook deliberately stops at the transformer, RL, and distributed-training boundary so classical ML, tabular modeling, experimentation, and MLOps stay sharp and self-contained. When your interview or project shifts to foundation models, use the verified handoff points below:

- **Transformers, Tokenization, Attention & KV Cache:** [06-architectures/03-attention-and-transformers-bridge.md](06-architectures/03-attention-and-transformers-bridge.md) $\rightarrow$ [`../ai-engineering/08-transformer-and-nlp-foundations/README.md`](../ai-engineering/08-transformer-and-nlp-foundations/README.md)
- **Embeddings, Hybrid Search & Production RAG:** [11-production-ml/07-embedding-pipelines-for-search-recsys.md](11-production-ml/07-embedding-pipelines-for-search-recsys.md) $\rightarrow$ [`../ai-engineering/05-rag-systems/README.md`](../ai-engineering/05-rag-systems/README.md)
- **PEFT, LoRA/QLoRA, RLHF/DPO & Reasoning RL (GRPO):** [09-reinforcement-learning/04-policy-gradient-methods.md](09-reinforcement-learning/04-policy-gradient-methods.md) $\rightarrow$ [`../ai-engineering/11-fine-tuning-and-adaptation/README.md`](../ai-engineering/11-fine-tuning-and-adaptation/README.md)
- **PagedAttention, Roofline Physics & Multi-Tenant LLM Serving:** [10-systems-and-scale/04-distributed-training-and-reliability.md](10-systems-and-scale/04-distributed-training-and-reliability.md) $\rightarrow$ [`../ai-engineering/12-inference-serving-and-ai-infra/README.md`](../ai-engineering/12-inference-serving-and-ai-infra/README.md)
- **GenAI System Design & Interview Bank:** [`15-interview-prep/llm-interview-notes/README.md`](15-interview-prep/llm-interview-notes/README.md) $\rightarrow$ [`../ai-engineering/18-interview-prep/README.md`](../ai-engineering/18-interview-prep/README.md)
