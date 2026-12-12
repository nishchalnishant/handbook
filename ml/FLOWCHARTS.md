---
module: "ML Overview"
topic: "Flowcharts"
subtopic: "Decision Trees and Incident Debugging Playbooks"
prerequisites: []
difficulty: "intermediate"
tags: ["flowcharts", "decision-trees", "debugging", "ml", "interview-prep"]
status: "unread"
---

# ML Engineering Flowcharts: Decision & Debugging Trees

Five practical Mermaid decision and triage trees mapped directly to Modules `01`–`15` for framing problems, preventing leakage, debugging training loops, calibrating experiments, and triaging production incidents.

---

## 1. Problem Framing & Model Selection

```mermaid
flowchart TD
    Start["New ML Problem Framing"] --> Q1{"What is the primary data modality?"}

    Q1 -->|"Structured / Tabular"| Tab["Compare Logistic/Ridge Baseline vs GBDT (XGBoost / LightGBM / CatBoost)"]
    Tab -->|"High-Cardinality Text or Images Joined"| Hybrid["GBDT + Pretrained Embedding Features"]

    Q1 -->|"Time-Series Forecasting"| TSQ{"Horizon, Covariates & History Depth?"}
    TSQ -->|"Short History or Interpretable Seasonal"| TSClass["STL + SARIMA / ETS or Shift-Safe Lag GBDT"]
    TSQ -->|"Multi-Series Long Horizon / Cold Start"| TSDeep["TFT / PatchTST / Chronos + Conformal Intervals"]

    Q1 -->|"Unstructured Vision, Audio, or Classical NLP"| UnstQ{"Need Generative Sampling or Classification?"}
    UnstQ -->|"Classification / Detection / Bi-Encoder"| Enc["Fine-Tuned ViT / ConvNeXt / DeBERTa / YOLO"]
    UnstQ -->|"Image or Audio Generation"| Gen["VAE / Latent Diffusion / Rectified Flow Matching"]
    UnstQ -->|"Open-Ended Text, RAG, or Tool Agents"| LLM["Handoff to ai-engineering/ (LLM, RAG, MCP, PEFT)"]

    Q1 -->|"Sequential Decisions / Exploration Feedback"| RLQ{"Delayed Trajectory State Transitions?"}
    RLQ -->|"Stateless Context -> Reward"| Bandits["Contextual Bandits (LinUCB / Thompson Sampling)"]
    RLQ -->|"Multi-Step MDP / Simulator or Offline Logs"| RL["PPO / SAC / Offline RL (CQL / IQL)"]
```

*References:* [ML Engineering Landscape](00-overview/01-ml-engineering-landscape.md) · [When Classical ML Wins](03-classical-ml/07-when-classical-ml-wins.md) · [Architecture Selection](06-architectures/04-gnn-and-architecture-selection.md) · [Applied Domains](07-domains/README.md) · [Generative Models](08-generative/README.md) · [Reinforcement Learning](09-reinforcement-learning/README.md) · [AI Engineering Handbook](../ai-engineering/README.md)

---

## 2. CV Split & Leakage Guardrail Tree

```mermaid
flowchart TD
    Start["Choose Cross-Validation & Pipeline Isolation"] --> Q1{"Are rows ordered in time or do features/labels span windows?"}
    Q1 -->|"Yes"| TS["Walk-Forward TimeSeriesSplit (Train strictly < Val)"]
    TS --> Q2{"Do rolling windows or multi-horizon labels overlap the split boundary?"}
    Q2 -->|"Yes"| Purge["Add Purge Gap + Embargo Window Between Train & Val"]
    Q2 -->|"No"| AsOf["Enforce Point-in-Time ASOF Joins (feature_ts <= label_ts)"]

    Q1 -->|"No (Static Snapshot)"| Q3{"Do multiple rows share a user, patient, session, or document ID?"}
    Q3 -->|"Yes"| Group["Use StratifiedGroupKFold (Never Split Same Entity Across Folds)"]
    Q3 -->|"No (True IID Rows)"| Strat["Use StratifiedKFold (Classification) or KFold (Regression)"]

    Purge --> Nest{"Tuning Hyperparameters with Limited N?"}
    AsOf --> Nest
    Group --> Nest
    Strat --> Nest

    Nest -->|"Yes"| NestedCV["Use Nested CV (Inner Loop HPO, Outer Loop Unbiased Score)"]
    Nest -->|"No (Large Held-Out Test Set)"| Pipe["Wrap Imputer, Scaler, OOF Target Encoder & SMOTE Inside sklearn Pipeline"]
```

*References:* [Feature Engineering & Leakage](02-data/03-feature-engineering-and-leakage.md) · [Data Engineering](02-data/07-data-engineering.md) · [Hyperparameter Optimization](03-classical-ml/08-hyperparameter-optimization.md) · [Cross-Validation](04-evaluation/03-cross-validation.md)

---

## 3. Deep Learning & Training Failure Triage

```mermaid
flowchart TD
    Start["Neural Training Failure"] --> Q1{"What symptom appears first?"}

    Q1 -->|"NaN / Inf Loss or Spiking Norm"| NaNQ{"Using FP16 or High Learning Rate?"}
    NaNQ -->|"FP16 Underflow / Overflow"| AMP["Switch to BF16 (or Enable GradScaler) + Check Log-Sum-Exp Stability"]
    NaNQ -->|"Unstable Early Steps"| Stab["Add LR Warmup (5-10%), Gradient Clipping (1.0), and QK-Norm / Pre-LN"]

    Q1 -->|"Loss Flat / Vanishing Gradients"| VanQ{"Check Activations, Init & Residuals"}
    VanQ -->|"Deep Saturation / Dead ReLUs"| ActInit["Use GELU/SiLU + Kaiming Init + Pre-Norm Residual Highways"]
    VanQ -->|"Overfit-One-Batch Test Fails"| Bug["Audit Shape Broadcasting, Wrong Loss/Logit Reduction, or Zeroed Grad Bug"]

    Q1 -->|"Train Loss Drops, Val Loss Rises (Overfitting)"| OverQ{"Dataset Size & Pipeline Check"}
    OverQ -->|"Val Too Easy or Suspiciously Good"| Leak["Audit Target Leakage, Duplicate Rows, or Train/Eval Mode Skew"]
    OverQ -->|"Genuine Generalization Gap"| Reg["Add Data Augmentation -> Early Stopping -> Weight Decay -> Dropout / MixUp"]

    Q1 -->|"Training Succeeds, Eval / Inference Drops"| EvalBug["Check model.eval() (BatchNorm/Dropout), Tokenizer/Norm Parity, and Dtype Cast"]
```

*References:* [Backpropagation](05-deep-learning-core/01-backpropagation.md) · [Weight Initialization](05-deep-learning-core/03-weight-initialization.md) · [Loss Functions](05-deep-learning-core/05-loss-functions.md) · [Optimisers & AMP](05-deep-learning-core/06-optimisers.md) · [Normalization](05-deep-learning-core/07-normalization.md) · [PyTorch Fundamentals](05-deep-learning-core/09-pytorch-fundamentals.md)

---

## 4. Evaluation Metric, Calibration & Experimentation Tree

```mermaid
flowchart TD
    Start["Offline Metrics -> Calibration -> Online Decision"] --> Q1{"What offline evaluation regime applies?"}

    Q1 -->|"Severe Class Imbalance"| Imb["Track PR-AUC + Cost-Weighted F-Beta (Never Accuracy Alone)"]
    Q1 -->|"Search / RecSys Ranking"| Rank["Track nDCG@k & MRR + IPS Weighting for Position Bias"]
    Q1 -->|"Probabilities Used in Expected Value / Thresholds"| Cal["Measure 15-Bin ECE -> Fit Platt / Isotonic / Temperature Scaling on Holdout"]
    Cal -->|"Distribution-Free Coverage Bounds Needed"| Conf["Add Split Conformal Prediction Set/Interval (1 - alpha Guarantee)"]

    Imb --> Online{"Can We Randomize Online?"}
    Rank --> Online
    Conf --> Online

    Online -->|"Yes (A/B Test)"| SRM{"Run Chi-Square SRM Check (p < 1e-4)"}
    SRM -->|"SRM Fails"| FixLog["Halt Readout & Debug Assignment / Redirect / Bot-Filter Bias"]
    SRM -->|"SRM Passes"| Power["Apply CUPED Pre-Experiment Variance Reduction + BH-FDR for Multiple Metrics"]

    Online -->|"No (Observational Policy Change)"| Causal["Draw Causal DAG -> Apply DiD, Synthetic Control, RDD, IV, or AIPW"]
```

*References:* [Imbalanced Data](02-data/06-imbalanced-data.md) · [Metrics](04-evaluation/01-classification-regression-ranking-metrics.md) · [Calibration & Conformal](04-evaluation/04-calibration-and-uncertainty.md) · [A/B Testing & CUPED](04-evaluation/06-ab-testing-experimentation.md) · [Causal Inference](04-evaluation/07-causal-inference.md)

---

## 5. Production Serving, Drift & MLOps Incident Triage

```mermaid
flowchart TD
    Start["Production Alert: KPI Drop with 200 OK Responses"] --> L1{"Step 1: Schema, Nulls & Feature Freshness Check"}
    L1 -->|"Null Spike, Wrong Enum, or Stale TTL"| FixPipe["Fail-Safe Fallback Score -> Fix Upstream Ingestion / Kafka Watermark"]
    L1 -->|"Schema & Freshness Healthy"| L2{"Step 2: Train-Serve Parity Replay on Production Logs"}

    L2 -->|"Offline Re-Scored Features != Online Logged Features"| FixSkew["Eliminate Window/Imputation Skew in Feature Store & Redeploy"]
    L2 -->|"Features Match (Parity Verified)"| L3{"Step 3: Reference-Locked PSI & Score Drift"}

    L3 -->|"Feature or Score PSI >= 0.25"| CovDrift["Covariate Shift / New Segment -> Trigger Shadow Eval & Retrain"]
    L3 -->|"Covariates Stable (PSI < 0.10)"| L4{"Step 4: Inspect Delayed Ground Truth & Slice Errors"}

    L4 -->|"P(Y|X) Shifted (Concept Drift)"| Retrain["Reweight Recent Window / Fine-Tune & Canary Rollout (1% -> 5% -> 50%)"]
    L4 -->|"P99 Latency SLA Breach"| Lat["Profile Feature Store I/O, Dynamic Batching, INT8 Quantization, or Cascade Fallback"]
```

*References:* [MLOps Lifecycle & Monitoring](11-production-ml/01-mlops-lifecycle-and-monitoring.md) · [Deployment Patterns](11-production-ml/02-deployment-patterns.md) · [Feature Store Architecture](11-production-ml/06-feature-store-architecture.md) · [Production Diagnosis Playbook](11-production-ml/09-production-diagnosis-playbook.md) · [ML System Design Patterns](13-system-design/02-ml-engineering-and-patterns.md)
