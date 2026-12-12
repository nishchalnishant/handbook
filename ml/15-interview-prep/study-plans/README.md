---
module: "Interview Prep"
topic: "Study Plans"
subtopic: "1-Day, 1-Week Classical ML, and 4-Week Full-Stack ML + AI Roadmaps"
prerequisites: ["../README.md"]
difficulty: "intermediate"
tags: ["interview-prep", "study-plan", "roadmap", "classical-ml", "ai-engineering"]
status: "unread"
---

# ML & AI Engineering Study Plans

Three execution schedules mapped directly to canonical modules in `ml/` and `ai-engineering/`. Pick the timeline that matches your interview date — do not try to read the entire handbook linearly under time pressure.

> For LLM-only / GenAI role tracks (RAG Engineer, Agent Systems, Inference Infra), also check [ai-engineering/00-overview/03-study-plans-and-role-tracks.md](../../../ai-engineering/00-overview/03-study-plans-and-role-tracks.md) and [02-ml-to-ai-engineering-roadmap.md](../../00-overview/02-ml-to-ai-engineering-roadmap.md).

---

## Track 1: 1-Day Rapid Review (Last 24 Hours)

Goal: calibrate structure, surface blind spots, and rehearse high-signal answers out loud. No new theory after tonight.

| Block | Time | Action & Canonical File |
|---|---|---|
| 1. Structure & Pacing | 45 min | Read [01-communication-framework.md](../01-communication-framework.md) and [02-playbook-90min.md](../02-playbook-90min.md) |
| 2. Diagnostic Baseline | 60 min | Run [practice/DAY-ONE.md](../practice/DAY-ONE.md) timed (don't peek at solutions first) |
| 3. Tradeoffs & Scenarios | 60 min | Drill [04-tradeoffs.md](../04-tradeoffs.md), [05-round3-tradeoff-drills.md](../05-round3-tradeoff-drills.md), and [07-practical-ml-scenarios.md](../07-practical-ml-scenarios.md) |
| 4. Rapid Recall Pass | 45 min | Scan [_revision-cheatsheet.md](../_revision-cheatsheet.md), [_comparison.md](../_comparison.md), and [ai-engineering tradeoffs](../../../ai-engineering/18-interview-prep/02-tradeoffs-and-comparisons-matrix.md) |
| 5. Coding & Checklist | 60 min | Write softmax, stable BCE, and attention from memory via [11-ml-coding-patterns.md](../11-ml-coding-patterns.md); finish with [03-pre-interview-checklist.md](../03-pre-interview-checklist.md) |

---

## Track 2: 1-Week Classical ML & Production Loop

Designed for ML Engineer / Applied Scientist loops emphasizing tabular ML, evaluation, coding, and production system design.

| Day | Focus | Canonical Study | Hands-On Practice |
|---|---|---|---|
| **Day 1** | Foundations, leakage, EDA & imbalance | [02-eda-cleaning-and-preprocessing.md](../../02-data/02-eda-cleaning-and-preprocessing.md), [03-feature-engineering-and-leakage.md](../../02-data/03-feature-engineering-and-leakage.md), [06-imbalanced-data.md](../../02-data/06-imbalanced-data.md) | [practice/DAY-ONE.md](../practice/DAY-ONE.md) |
| **Day 2** | Classical ML & selection criteria | [03-classical-ml/README.md](../../03-classical-ml/README.md), [04-ensemble-methods.md](../../03-classical-ml/04-ensemble-methods.md), [07-when-classical-ml-wins.md](../../03-classical-ml/07-when-classical-ml-wins.md) | [sklearn_standard_workflow.py](../../practical/sklearn_standard_workflow.py) |
| **Day 3** | Evaluation, CV, calibration & experimentation | [01-classification-regression-ranking-metrics.md](../../04-evaluation/01-classification-regression-ranking-metrics.md), [03-cross-validation.md](../../04-evaluation/03-cross-validation.md), [06-ab-testing-experimentation.md](../../04-evaluation/06-ab-testing-experimentation.md) | [practice/coding/01-ml-problems.md](../practice/coding/01-ml-problems.md) |
| **Day 4** | Deep learning core & PyTorch mechanics | [01-backpropagation.md](../../05-deep-learning-core/01-backpropagation.md), [06-optimisers.md](../../05-deep-learning-core/06-optimisers.md), [07-normalization.md](../../05-deep-learning-core/07-normalization.md), [09-pytorch-fundamentals.md](../../05-deep-learning-core/09-pytorch-fundamentals.md) | [pytorch_standard_workflow.py](../../practical/pytorch_standard_workflow.py) |
| **Day 5** | Production ML, skew & monitoring | [01-mlops-lifecycle-and-monitoring.md](../../11-production-ml/01-mlops-lifecycle-and-monitoring.md), [06-feature-store-architecture.md](../../11-production-ml/06-feature-store-architecture.md), [09-production-diagnosis-playbook.md](../../11-production-ml/09-production-diagnosis-playbook.md) | [07-practical-ml-scenarios.md](../07-practical-ml-scenarios.md), [08-scenario-based-questions.md](../08-scenario-based-questions.md) |
| **Day 6** | ML system design cases | [01-ml-system-design-framework.md](../../13-system-design/01-ml-system-design-framework.md), [05-fraud-detection.md](../../13-system-design/cases/05-fraud-detection.md), [11-recommendation-system.md](../../13-system-design/cases/11-recommendation-system.md) | [practice/system-design/01-ml-platform-mocks.md](../practice/system-design/01-ml-platform-mocks.md) |
| **Day 7** | Timed mocks, behavioral & checklist | [09-behavioral.md](../09-behavioral.md), [12-additional-production-topics.md](../12-additional-production-topics.md) | [_interview-questions.md](../_interview-questions.md), [03-pre-interview-checklist.md](../03-pre-interview-checklist.md) |

---

## Track 3: 4-Week Full-Stack ML + AI Engineering Roadmap

Designed for senior ML / full-stack AI Engineer loops covering classical ML, deep learning, production MLOps, RAG/agents, fine-tuning, and LLM inference serving.

### Week 1: Math, Data & Classical ML Core
- **Math & derivations:** [01-math-foundations/README.md](../../01-math-foundations/README.md), [03-hypothesis-testing-and-stats-traps.md](../../01-math-foundations/03-hypothesis-testing-and-stats-traps.md), [06-core-ml-derivations.md](../../01-math-foundations/06-core-ml-derivations.md), [_rapid-fire.md](../../01-math-foundations/_rapid-fire.md)
- **Data & leakage:** [02-data/README.md](../../02-data/README.md), [03-feature-engineering-and-leakage.md](../../02-data/03-feature-engineering-and-leakage.md), [04-sql-for-interviews.md](../../02-data/04-sql-for-interviews.md)
- **Classical models & evaluation:** [03-classical-ml/_comparison.md](../../03-classical-ml/_comparison.md), [04-evaluation/README.md](../../04-evaluation/README.md)
- **Practice:** Build and run [14-projects/01-tabular-ml-pipeline/README.md](../../14-projects/01-tabular-ml-pipeline/README.md) and [practice/coding/01-ml-problems.md](../practice/coding/01-ml-problems.md)

### Week 2: Deep Learning, Architectures & Production MLOps
- **DL core & architectures:** [05-deep-learning-core/_cheatsheet.md](../../05-deep-learning-core/_cheatsheet.md), [06-architectures/03-attention-and-transformers-bridge.md](../../06-architectures/03-attention-and-transformers-bridge.md), [07-domains/README.md](../../07-domains/README.md)
- **Scale & production ML:** [10-systems-and-scale/README.md](../../10-systems-and-scale/README.md), [11-production-ml/README.md](../../11-production-ml/README.md), [12-responsible-ai/README.md](../../12-responsible-ai/README.md)
- **Coding & debugging drills:** [11-ml-coding-patterns.md](../11-ml-coding-patterns.md), [practice/coding/03-debug-drills.md](../practice/coding/03-debug-drills.md), [14-projects/05-interview-template/README.md](../../14-projects/05-interview-template/README.md)

### Week 3: LLMs, RAG, Agents & Fine-Tuning (`ai-engineering/`)
- **Transformers & architectures:** [08-transformer-and-nlp-foundations/README.md](../../../ai-engineering/08-transformer-and-nlp-foundations/README.md), [09-model-architectures-and-families/02-memory-efficient-attention-and-kv-cache.md](../../../ai-engineering/09-model-architectures-and-families/02-memory-efficient-attention-and-kv-cache.md)
- **RAG, tools & agents:** [04-embeddings-and-vector-search/README.md](../../../ai-engineering/04-embeddings-and-vector-search/README.md), [05-rag-systems/README.md](../../../ai-engineering/05-rag-systems/README.md), [06-tool-use-and-protocols/03-model-context-protocol-mcp.md](../../../ai-engineering/06-tool-use-and-protocols/03-model-context-protocol-mcp.md), [07-agents-and-agentic-systems/README.md](../../../ai-engineering/07-agents-and-agentic-systems/README.md)
- **Fine-tuning & evals:** [11-fine-tuning-and-adaptation/README.md](../../../ai-engineering/11-fine-tuning-and-adaptation/README.md), [14-evaluation-and-error-analysis/README.md](../../../ai-engineering/14-evaluation-and-error-analysis/README.md), [15-safety-security-and-governance/README.md](../../../ai-engineering/15-safety-security-and-governance/README.md)
- **Hands-on labs:** [ai-engineering/labs/README.md](../../../ai-engineering/labs/README.md) and [14-projects/02-rag-pipeline/README.md](../../14-projects/02-rag-pipeline/README.md)

### Week 4: Inference Serving, System Design & Mock Loops
- **Inference & LLMOps:** [12-inference-serving-and-ai-infra/README.md](../../../ai-engineering/12-inference-serving-and-ai-infra/README.md), [13-ai-architecture-and-llmops/README.md](../../../ai-engineering/13-ai-architecture-and-llmops/README.md)
- **System design cases:** [13-system-design/README.md](../../13-system-design/README.md), [ai-engineering/17-ai-system-design-cases/README.md](../../../ai-engineering/17-ai-system-design-cases/README.md)
- **Timed mocks & drills:** [practice/system-design/01-ml-platform-mocks.md](../practice/system-design/01-ml-platform-mocks.md), [practice/system-design/02-llm-serving-mocks.md](../practice/system-design/02-llm-serving-mocks.md), [05-round3-tradeoff-drills.md](../05-round3-tradeoff-drills.md)
- **Behavioral & final calibration:** [09-behavioral.md](../09-behavioral.md), [ai-engineering/18-interview-prep/README.md](../../../ai-engineering/18-interview-prep/README.md), [03-pre-interview-checklist.md](../03-pre-interview-checklist.md)
