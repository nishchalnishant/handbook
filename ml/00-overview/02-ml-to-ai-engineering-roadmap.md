---
module: "00 — Overview & Roadmap"
topic: "ML to AI Engineering Roadmap"
subtopic: "Role Tracks & Progression from Classical ML to Foundation-Model Systems"
prerequisites: ["01-ml-engineering-landscape.md"]
difficulty: "beginner"
tags: ["roadmap", "role-tracks", "ai-engineering", "career", "study-plan"]
status: "unread"
---
# ML to AI Engineering Roadmap

```mermaid
flowchart TB
    subgraph CORE["ml/ — Core ML & Production Foundations (00-15)"]
        direction LR
        M01["01 Math & 02 Data"] --> M03["03 Classical ML & 04 Eval"]
        M03 --> M05["05-06 DL & Architectures"]
        M05 --> M07["07-09 Vision, TS, GenAI & RL"]
        M07 --> M10["10-13 Scale, MLOps & Design"]
    end
    subgraph AIE["ai-engineering/ — Modern LLM, Agent & Serving Stack"]
        direction LR
        A08["08 Transformers & Context"] --> A10["10 Pretraining, RLVR & GRPO"]
        A10 --> A11["11 Fine-Tuning & LoRA/DPO"]
        A11 --> A12["12 vLLM, KV-Cache & Infra"]
        A12 --> A17["17 AI System Design Cases"]
    end
    M05 -->|"Attention, Backprop, Optimizers"| A08
    M09 -->|"Bandits, Policy Gradients, KL"| A10
    M10 -->|"Quantization, Distributed Training"| A12
    M13 -->|"ML Systems Patterns"| A17
```

## 1. The Problem & Intuition

Engineers preparing for AI and ML roles in 2026 hit an immediate scoping problem: **"ML Engineer" and "AI Engineer" span four completely different interview loops.** A Classical MLE loop grills gradient-boosted trees, feature leakage, calibration, and ranking system design; an Applied Data Scientist loop emphasizes A/B power, multiple testing, and causal inference; an AI Infra engineer gets probed on Roofline arithmetic intensity, PagedAttention KV-cache fragmentation, and tensor parallelism; and a Full-Stack AI Engineer must ship reliable RAG, tool-calling agents, and calibrated LLM judges while still knowing when a `5 ms` logistic regression or LightGBM model beats a `400 ms` LLM call.

Studying every module at equal depth wastes weeks. The cleaner approach is understanding **how `ml/` builds the mathematical, statistical, and production bedrock**, **where `ai-engineering/` takes over for modern foundation-model systems**, and **which path through both handbooks matches your target role**.

## 2. First-Principles Mechanics

### How `ml/` Connects Upward to `ai-engineering/`

The two handbooks are intentionally partitioned at the boundary where *training bespoke models from scratch* hands off to *composing, aligning, and serving foundation models*. Every modern AI engineering primitive inherits a core mechanism from `ml/`:

| `ml/` Foundation Module | Core Primitive Mastered Here | Where It Graduates in `ai-engineering/` |
|---|---|---|
| [01 — Math Foundations](../01-math-foundations/README.md) & [05 — Deep Learning Core](../05-deep-learning-core/README.md) | Matrix calculus, AdamW decoupled decay, softmax Jacobian, cross-entropy vs. KL, backprop | [`08 — Transformer & NLP Foundations`](../../ai-engineering/08-transformer-and-nlp-foundations/README.md) (self-attention, RoPE, BPE, transformer blocks) |
| [09 — Reinforcement Learning](../09-reinforcement-learning/README.md) | MDPs, policy gradients, reward baselines, KL-constrained updates | [`10 — Pretraining, Alignment & Reasoning`](../../ai-engineering/10-pretraining-alignment-and-reasoning/README.md) (SFT, RLHF, DPO, GRPO, RLVR) |
| [05 — Deep Learning Core](../05-deep-learning-core/README.md) & [06 — Architectures](../06-architectures/README.md) | Transfer learning, low-rank SVD intuition, representation learning | [`11 — Fine-Tuning & Adaptation`](../../ai-engineering/11-fine-tuning-and-adaptation/README.md) (LoRA, QLoRA, synthetic data, distillation) |
| [10 — Systems & Scale](../10-systems-and-scale/README.md) | Quantization, pruning, DP/TP/PP parallelism, memory/latency budgeting | [`12 — Inference Serving & AI Infra`](../../ai-engineering/12-inference-serving-and-ai-infra/README.md) (prefill/decode physics, PagedAttention, speculative decoding) |
| [04 — Evaluation](../04-evaluation/README.md) & [11 — Production ML](../11-production-ml/README.md) | Offline/online parity, calibration, A/B power, drift monitoring, MLOps | [`13 — AI Arch & LLMOps`](../../ai-engineering/13-ai-architecture-and-llmops/README.md) & [`14 — Evaluation & Error Analysis`](../../ai-engineering/14-evaluation-and-error-analysis/README.md) |
| [13 — System Design](../13-system-design/README.md) | Recommender/ads/fraud ranking, feature stores, batch vs. real-time serving | [`17 — AI System Design Cases`](../../ai-engineering/17-ai-system-design-cases/README.md) (ACL RAG, support/coding agents, multi-tenant serving) |

### Four Role Tracks & Competency Calibration

Rate every module group as **Deep** (derive equations, write from scratch, debug edge cases), **Core** (explain tradeoffs and failure modes clearly), or **Skim** (baseline literacy only):

| Curriculum Pillar | Classical MLE | Applied Data Scientist | AI Infra & Serving | Full-Stack AI Engineer |
|---|---|---|---|---|
| **`ml/01` Math Foundations** | **Deep** (`01`–`06`) | **Deep** (`02`, `03`, `06`) | **Core** (`01`, `04` conditioning) | **Core** (`02`, `03` stats, `04` AdamW) |
| **`ml/02` Data & `03` Classical ML** | **Deep** (GBDTs, TS, HPO) | **Deep** (EDA, SQL, features) | Skim | **Core** (tabular vs. LLM triage) |
| **`ml/04` Evaluation & Causal** | **Deep** (CV, calibration, SHAP) | **Deep** (A/B, DiD, IV, power) | Skim (`latency/SLA`) | **Deep** (online evals, calibration) |
| **`ml/05`–`07` DL, Arch & Domains** | **Core** (PyTorch, embeddings) | Skim | **Deep** (`05`–`06` memory/FLOPs) | **Core** (embeddings, VLMs) |
| **`ml/08`–`09` GenAI & RL** | Skim | Skim (contextual bandits) | **Core** (autoregressive/diffusion cost) | **Core** (bandits, DPO/RLHF intuition) |
| **`ml/10`–`13` Scale, MLOps & Design** | **Deep** (feature stores, ranking) | **Core** (experimentation infra) | **Deep** (`10`–`11` serving/DP/TP) | **Core** (gateways, cost, drift) |
| **`ai-engineering/00`–`07` Applied LLM** | **Core** (`04`–`05` embeddings/RAG) | Skim | **Core** (`02`–`03` prefix caching) | **Deep** (APIs, RAG, MCP, Agents) |
| **`ai-engineering/08`–`12` LLM Internals & Infra** | **Core** (`11` LoRA decision) | Skim | **Deep** (`08`, `09`, `12` all) | **Core** (`08-03`, `09-02`, `12-01/04`) |
| **`ai-engineering/13`–`18` LLMOps & Cases** | **Core** (`14` evals) | **Core** (`14` judge calibration) | **Deep** (`13`, `17-06`, `18`) | **Deep** (`13`–`18`) |

## 3. Worked Numerical / Trace Example

Consider a senior backend engineer with **60 hours of prep budget** over 4 weeks (`15 hours/week`) targeting a **Full-Stack AI Engineer** loop that includes a classical ML screening round. Instead of reading all `ml/` modules linearly (which would burn 60 hours before ever touching RAG or serving), allocate hours by interview leverage:

1. **Week 1 (15 hrs) — Mathematical & Statistical Bedrock (`ml/01`, `ml/04`):**
   - `4 hrs`: `ml/01` Lessons `01`, `02`, `04` (SVD/PCA intuition, Bayes/MLE/MAP/KL, AdamW/conditioning).
   - `5 hrs`: `ml/01` Lesson `03` + `ml/04` A/B testing & calibration (`alpha`, power, MDE, Simpson's paradox, peeking, ECE).
   - `6 hrs`: `ml/03` & `ml/02` high-yield pass (leakage traps, GBDT vs. linear baseline, precision-recall under imbalance).
2. **Week 2 (15 hrs) — Deep Learning & Classical System Design (`ml/05`, `ml/11`, `ml/13`):**
   - `6 hrs`: `ml/05` (backprop, LayerNorm vs. BatchNorm, loss functions, PyTorch training loop) + `ml/10` quantization basics.
   - `9 hrs`: `ml/11` & `ml/13` (training-serving skew, feature stores, two-stage retrieval + ranking architecture).
3. **Week 3 (15 hrs) — Applied LLM Stack (`ai-engineering/00`–`07`, `14`–`15`):**
   - `8 hrs`: [`ai-engineering/00-overview/01-what-is-ai-engineering.md`](../../ai-engineering/00-overview/01-what-is-ai-engineering.md), hybrid BM25+dense RAG + reranking, ACL filtering, structured outputs.
   - `7 hrs`: MCP tool schemas, bounded agent loops, prompt injection defenses, and LLM-judge calibration (`Rogan-Gladen` / error coding).
4. **Week 4 (15 hrs) — Serving Physics, Cases & Mocks (`ai-engineering/08`, `12`, `17` & `ml/15`):**
   - `7 hrs`: Attention $O(T^2)$ & KV-cache sizing ($2 b s l n_{\text{kv}} h_d$), prefill vs. decode roofline, PagedAttention, INT8/INT4 trade-offs.
   - `8 hrs`: Two timed 45-minute designs (one classical ranking system from `ml/13`, one ACL RAG / agent from `ai-engineering/17`) + `ml/15` rapid-fire tradeoff drills.

**Result:** `15 + 15 + 15 + 15 = 60 hrs` covers 100% of likely screening and loop topics without getting bogged down in derivations that never appear in a Full-Stack AI loop.

## 4. Minimal Production / Reference Pattern

Use this Python track planner to generate a prioritized module sequence given your target role and available hours:

```python
from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class ModuleAllocation:
    path: str
    hours: int
    priority: str


TRACKS: dict[str, list[ModuleAllocation]] = {
    "classical_mle": [
        ModuleAllocation("../01-math-foundations/README.md", 12, "Deep"),
        ModuleAllocation("../02-data/README.md", 8, "Deep"),
        ModuleAllocation("../03-classical-ml/README.md", 12, "Deep"),
        ModuleAllocation("../04-evaluation/README.md", 10, "Deep"),
        ModuleAllocation("../11-production-ml/README.md", 10, "Deep"),
        ModuleAllocation("../13-system-design/README.md", 8, "Deep"),
    ],
    "applied_ds": [
        ModuleAllocation("../01-math-foundations/03-hypothesis-testing-and-stats-traps.md", 10, "Deep"),
        ModuleAllocation("../02-data/README.md", 8, "Deep"),
        ModuleAllocation("../03-classical-ml/README.md", 8, "Core"),
        ModuleAllocation("../04-evaluation/README.md", 14, "Deep"),
        ModuleAllocation("../../ai-engineering/14-evaluation-and-error-analysis/README.md", 6, "Core"),
    ],
    "ai_infra": [
        ModuleAllocation("../05-deep-learning-core/README.md", 8, "Deep"),
        ModuleAllocation("../10-systems-and-scale/README.md", 10, "Deep"),
        ModuleAllocation("../../ai-engineering/08-transformer-and-nlp-foundations/README.md", 10, "Deep"),
        ModuleAllocation("../../ai-engineering/12-inference-serving-and-ai-infra/README.md", 18, "Deep"),
        ModuleAllocation("../../ai-engineering/17-ai-system-design-cases/README.md", 8, "Deep"),
    ],
    "fullstack_ai": [
        ModuleAllocation("../01-math-foundations/README.md", 8, "Core"),
        ModuleAllocation("../03-classical-ml/README.md", 6, "Core"),
        ModuleAllocation("../04-evaluation/README.md", 8, "Deep"),
        ModuleAllocation("../../ai-engineering/00-overview/01-what-is-ai-engineering.md", 6, "Deep"),
        ModuleAllocation("../../ai-engineering/11-fine-tuning-and-adaptation/README.md", 6, "Core"),
        ModuleAllocation("../../ai-engineering/17-ai-system-design-cases/README.md", 12, "Deep"),
    ],
}


def build_study_plan(role: str, budget_hours: int) -> list[tuple[str, int, str]]:
    """Fit prioritized modules into a fixed hour budget."""
    plan: list[tuple[str, int, str]] = []
    remaining = budget_hours
    for item in TRACKS.get(role, []):
        if remaining <= 0:
            break
        allocated = min(item.hours, remaining)
        plan.append((item.path, allocated, item.priority))
        remaining -= allocated
    return plan


if __name__ == "__main__":
    for path, hrs, prio in build_study_plan("fullstack_ai", 32):
        print(f"[{prio}] {hrs:2d}h -> {path}")
```

## 5. Failure Modes, Tradeoffs & Reality

| Failure Mode | Symptom | Root Cause | Fix |
|---|---|---|---|
| **Bottom-Up Paralysis** | Spending 3 weeks proving convex bounds while unable to explain RAG chunking or LightGBM | Reading `ml/01`–`08` exhaustively before checking role fit | Gate depth by the Role Track Matrix; start timed cases by week 3 |
| **LLM-Only Blindness** | Suggesting GPT-4o + vector DB for every structured scoring problem | Skipping classical ML (`ml/03`) and cost/latency math | Always ask: *"Can a `5 ms` GBDT or rules engine solve 90% of this for $1/1000\times$ the cost?"* |
| **Prompt-Engineering Ceiling** | Tweaking prompt wording when retrieval recall or base-rate calibration is broken | No statistical evaluation discipline (`ml/04` & `ai-engineering/14`) | Build labeled eval sets, measure precision/recall separately, compute paired CIs |
| **Duplicate / Drifting Notes** | Studying outdated transformer or LoRA notes across multiple folders | Not knowing which handbook owns which layer | Use `ml/` for math, stats, classical ML, DL core, and MLOps; use `ai-engineering/` for modern LLMs & serving |

**What breaks first in practice:** Candidates crossing from SWE into AI/ML almost always over-index on **model architectures** and under-index on **evaluation, data leakage, and system economics**. Interviewers reject far more candidates for failing to catch target leakage or misinterpreting an underpowered A/B test than for forgetting a hyperparameter default.

## 6. Interview Angles

### [Easy] When should a team build a classical ML pipeline instead of calling a foundation LLM?

Choose classical ML (linear models, GBDTs, collaborative filtering) when inputs are structured/tabular, latency budgets are under `10–20 ms`, predictions run at high QPS where per-token inference economics fail, or strict monotonicity/interpretability (for example, credit underwriting) is legally required. Use foundation models when inputs are unstructured text/images/audio or require open-ended synthesis and tool orchestration.

**Cross-questions to expect:** Can the two be combined in one product? (Yes: cheap classical router or LightGBM candidate ranker in front of an LLM, or frozen LLM embeddings feeding a fast tabular classifier.)

**Trap:** Treating LLMs as a universal replacement for tabular regression and classification.

### [Medium] How does classical ML evaluation (`ml/04`) translate into evaluating a RAG or agentic LLM system (`ai-engineering/14`)?

The statistical invariants are identical, even though the outputs are unstructured text: you still separate retrieval metrics (Recall@k, MRR) from generation metrics (faithfulness, schema validity), avoid data leakage between prompt few-shots and eval sets, calibrate LLM-as-a-judge bias against human labels (sensitivity/specificity correction), and run powered online A/B tests with multiple-testing correction before shipping.

**Cross-questions to expect:** Why does an uncalibrated LLM judge overstate improvement when both models are weak? How do you compute confidence intervals on pass/fail eval metrics?

**Trap:** Relying on "vibe checks" or uncalibrated raw LLM-judge percentages without human-labeled ground truth.

### [Hard] Design a career & architecture ramp for a backend SWE moving into a Full-Stack AI Engineer role owning both tabular risk scoring and an internal LLM copilot.

Anchor the roadmap on shared engineering invariants first: leak-free data pipelines and evaluation harnesses (`ml/02`, `ml/04`). For the tabular risk service, ship calibrated LightGBM behind a feature-parity pipeline with shadow scoring and PSI drift alerts (`ml/03`, `ml/11`). For the internal copilot, climb the adaptation escalation ladder from [`01 — What Is AI Engineering`](../../ai-engineering/00-overview/01-what-is-ai-engineering.md)—structured outputs, hybrid ACL-filtered RAG, bounded MCP tools, and OTel tracing—reserving LoRA fine-tuning (`ai-engineering/11`) only if evals prove prompting and retrieval hit a ceiling.

**Cross-questions to expect:** What shared infrastructure (feature/document ingestion, gateway, observability, A/B experimentation) serves both systems? Where do their serving bottlenecks diverge (CPU batch/latency vs. GPU KV-cache memory bandwidth)?

**Trap:** Treating the two systems as unrelated stacks instead of unifying evaluation, monitoring, and experimentation standards.

## 7. Takeaways & Connections

- **`ml/` owns the foundations:** Math, statistics, data pipelines, classical ML, evaluation/causal inference, deep learning core, CV/TS/RL, and classical MLOps.
- **`ai-engineering/` owns the foundation-model stack:** Transformers/RoPE, pretraining/RLVR, PEFT/LoRA, vLLM/KV-cache serving, RAG, MCP agents, and LLM system design.
- **Role focus beats completionism:** Use the Role-Track Matrix to decide where to go **Deep** vs. **Core** vs. **Skim**.

**Key Bridges Into `ai-engineering/`:**
- Orientation & Escalation Ladder: [`../../ai-engineering/00-overview/01-what-is-ai-engineering.md`](../../ai-engineering/00-overview/01-what-is-ai-engineering.md) and [`02-the-ai-landscape-and-model-selection.md`](../../ai-engineering/00-overview/02-the-ai-landscape-and-model-selection.md)
- Transformers & Attention Math: [`../../ai-engineering/08-transformer-and-nlp-foundations/README.md`](../../ai-engineering/08-transformer-and-nlp-foundations/README.md)
- Alignment & Reasoning RL: [`../../ai-engineering/10-pretraining-alignment-and-reasoning/README.md`](../../ai-engineering/10-pretraining-alignment-and-reasoning/README.md)
- Fine-Tuning & PEFT: [`../../ai-engineering/11-fine-tuning-and-adaptation/README.md`](../../ai-engineering/11-fine-tuning-and-adaptation/README.md)
- Inference Serving & GPU Infra: [`../../ai-engineering/12-inference-serving-and-ai-infra/README.md`](../../ai-engineering/12-inference-serving-and-ai-infra/README.md)
- AI System Design Cases: [`../../ai-engineering/17-ai-system-design-cases/README.md`](../../ai-engineering/17-ai-system-design-cases/README.md)
