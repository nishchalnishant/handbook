---
module: "11 — Fine-Tuning & Adaptation"
topic: "When to Fine-Tune Decision Framework"
subtopic: "Prompt vs RAG vs Fine-Tuning vs CPT, RAFT, Hosted vs Self-Managed & Payback TCO"
prerequisites:
  - "10-pretraining-alignment-and-reasoning/03-sft-and-instruction-tuning.md"
  - "05-rag-systems/01-rag-architecture-and-when-to-use-it.md"
difficulty: intermediate
tags:
  - fine-tuning
  - decision-framework
  - raft
  - rag-vs-finetuning
  - tco
  - continual-pretraining
status: unread
---

# When to Fine-Tune Decision Framework

```mermaid
flowchart TD
    GAP["Eval Quality or Cost Gap"] --> STEP1{"Fixed by Prompting,<br/>Few-Shot, or Constrained Decoding?"}
    STEP1 -->|"Yes"| STOP["Ship Prompt / Schema Fix<br/>(Zero weight maintenance)"]
    STEP1 -->|"No"| STEP2{"Gap is Missing, Private,<br/>or Frequently Changing Facts?"}
    STEP2 -->|"Yes"| STEP3{"Does Model Fail to Ignore<br/>RAG Distractors / Domain Jargon?"}
    STEP3 -->|"No"| RAG["Use RAG + Tools<br/>(Real-time provenance)"]
    STEP3 -->|"Yes"| RAFT["RAFT: Retrieval-Aware SFT<br/>(Oracle + Distractors + Verbatim Citations)"]
    STEP2 -->|"No"| STEP4{"Stable Task + >=500 Clean Examples<br/>+ Eval Gate?"}
    STEP4 -->|"No"| COLL["Collect Production Data &<br/>Build Baseline Eval First"]
    STEP4 -->|"Yes"| FT["Choose Adaptation Tier:<br/>SFT / LoRA -> DPO/GRPO -> Distill -> CPT"]
```

## 1. The Problem & Intuition

When an LLM application underperforms in accuracy, schema adherence, or latency, engineers frequently reach straight for fine-tuning. In practice, **80%+ of early fine-tuning projects fail to beat a well-engineered prompt + RAG baseline** while locking the team into GPU infrastructure, brittle dataset maintenance, and painful re-training every time a frontier provider ships a better base model.

**The core heuristic — Knowledge vs. Behavior:**
- **Missing or dynamic knowledge $\to$ RAG / Tools.** Weights store a static snapshot from training time and provide zero source provenance; injecting retrieved context solves freshness and citations cleanly.
- **Persistent behavioral, style, format, latency, or cost gaps $\to$ Fine-Tuning.** Changing *how* the model responds—eliminating a 2,500-token system prompt at 10M calls/month, enforcing niche tool-calling patterns, speaking medical/legal jargon consistently, or distilling a frontier model into an 8B workhorse—lives inside the weights.
- **Domain RAG failure $\to$ RAFT (Retrieval-Aware Fine-Tuning).** When standard RAG fails because the model gets misled by noisy retrieved chunks or ignores domain nuance, combine both rather than picking one.

---

## 2. First-Principles Mechanics & Math

### 2.1 The Intervention Ladder (Climb Only When the Rung Below Plateaus)

| Intervention | What Changes | Typical Data Needed | Freshness / Provenance | Best Use Case | Primary Trap |
| :--- | :--- | :--- | :--- | :--- | :--- |
| **Prompting & Few-Shot** | Context conditioning only | 0–10 examples | N/A (portable across models) | Rapid iteration, shifting rules | High input token cost at huge scale |
| **Constrained Decoding** | Token-level logit mask (FSM/CFG) | JSON/Regex schema | N/A | Fixing 1–5% syntax/JSON drift | Doesn't fix semantic field errors |
| **RAG & Tools** | Context retrieved dynamically at query time | Indexed docs / APIs | Real-time + citations | Company docs, live pricing, ACLs | Retrieval noise; prompt length |
| **SFT / PEFT (LoRA)** | Weight subspace mapping input $\to$ style/skill | 500–5,000+ clean pairs | Static snapshot | Tone, prompt compression, classification, tool precision | Teaching unknown facts induces hallucination |
| **RAFT (Retrieval SFT)** | Weight skill at reading noisy context | 1k–10k `(Q, D*, D_neg, CoT)` | Real-time via RAG | Domain RAG with heavy distractors | Overfitting if distractors aren't realistic |
| **Preference / RL (DPO/GRPO)** | Policy ranking & verifiable reasoning | Pairs or programmatic grader | Static snapshot | Refusal balance, math/code/SQL reasoning | Reward hacking, length bias |
| **Knowledge Distillation** | Small student mimics frontier teacher | 5k–50k filtered traces | Static snapshot | Cutting latency & inference cost $5\text{--}20\times$ | Bounded by teacher ceiling & ToS |
| **Continual Pretraining (CPT)** | Broad domain representation & vocabulary | 100M–10B+ raw tokens | Static snapshot | Deep new language, genomics, proprietary codebase | High compute cost & catastrophic forgetting |

### 2.2 RAFT: Retrieval-Aware Fine-Tuning

Standard SFT on `(question, answer)` teaches a model to memorize closed-book facts, while off-the-shelf models often copy errors from top-$k$ RAG distractors. **RAFT (Zhang et al., 2024)** trains the model explicitly to behave like an open-book domain analyst:

- Construct each training sample with question $Q$, oracle document $D^*$ (containing the answer), and $k - 1$ hard-negative distractor documents $\{D_1, \ldots, D_{k-1}\}$ retrieved by the real production index.
- Mix a fraction $p$ (e.g., $20\%\text{--}40\%$) of **oracle-absent** examples containing *only* distractors so the model learns when to abstain (`"Insufficient information"`) rather than fabricate citations.
- Target output uses structured chain-of-thought citing exact verbatim spans (`##begin_quote## ... ##end_quote##`) extracted from $D^*$, conditioning the model to ground claims strictly in retrieved evidence.

### 2.3 Hosted Fine-Tuning APIs vs. Self-Managed Open Weights

| Dimension | Provider FT APIs (OpenAI, Gemini/Vertex, Bedrock, Fireworks) | Self-Managed Open Weights (Qwen/Llama + TRL/Unsloth + vLLM) |
| :--- | :--- | :--- |
| **Infra Setup** | Upload JSONL, pay per training token | Manage GPU cluster, FSDP/QLoRA, vLLM serving |
| **Algorithm Control** | Fixed SFT/DPO/RFT knobs | Full control (LoRA rank, target layers, custom loss, quantization) |
| **Data Residency** | Training data leaves VPC (unless enterprise zero-retention) | 100% inside your VPC / on-prem |
| **Serving Economics** | Often carries a $1.5\text{--}4\times$ per-token surcharge on FT endpoints | Marginal compute cost only; scales down cleanly at high steady QPS |
| **Portability** | Locked to provider's proprietary checkpoint | Portable adapters/weights across clouds |

### 2.4 Payback & TCO Economics

Before starting any fine-tuning project, evaluate lifetime Total Cost of Ownership (TCO) over horizon $H$ months, remembering **data engineering and base-model upgrade re-training usually exceed GPU training cost**:

$$C_{\text{upfront}} = C_{\text{data\_curation}} + C_{\text{train\_GPU}} + C_{\text{eval\_engineering}}$$

$$\Delta \text{Savings}_{\text{month}} = N_{\text{req}} \cdot \Big(c_{\text{prompted\_base}} - c_{\text{ft\_serve}}\Big) - C_{\text{ops\_and\_retrain/month}}$$

$$\text{Payback Months} = \frac{C_{\text{upfront}}}{\Delta \text{Savings}_{\text{month}}}$$

Notice the **base-model upgrade tax**: prompts port cleanly across GPT-4o $\to$ GPT-5 or Llama-3 $\to$ Llama-4 in hours; fine-tuned weights do **not** transfer across base models—every base upgrade forces re-running data preparation, fine-tuning, and full regression evaluation.

---

## 3. Worked Numerical Example

Compare two traffic volumes for compressing a **2,000-token** prompt + 5 few-shot examples + 300-token user payload (2,300 total input tokens, 200 output tokens) on a frontier API ($\$2.50$/M input, $\$10.00$/M output) vs a fine-tuned/distilled 8B open model (100-token prompt + 300 user = 400 input, 200 output) self-hosted at an effective blended rate of $\$0.20$/M input and $\$0.40$/M output:

1. **Per-Request Cost:**
   - Prompted Frontier: $(2300 \times 2.50 + 200 \times 10.00) \times 10^{-6} = \$0.00575 + \$0.00200 = \$0.00775/\text{req}$.
   - Fine-Tuned 8B: $(400 \times 0.20 + 200 \times 0.40) \times 10^{-6} = \$0.00008 + \$0.00008 = \$0.00016/\text{req}$.
   - Savings per request: $\$0.00759/\text{req}$.
2. **Upfront & Monthly Maintenance Costs:**
   - Data curation + verification + eval setup: $\$12{,}000$; GPU LoRA training: $\$300$; monthly hosting/monitoring/retraining ops overhead: $\$2{,}500/\text{month}$.
3. **High-Volume Scenario ($N_{\text{req}} = 10{,}000{,}000/\text{month}$):**
   - Gross monthly inference savings: $10^7 \times \$0.00759 = \$75{,}900/\text{month}$.
   - Net savings after ops: $\$75{,}900 - \$2{,}500 = \$73{,}400/\text{month}$.
   - **Payback period:** $\frac{\$12{,}300}{\$73{,}400} \approx 0.17\text{ months}$ (**~5 days!**)—overwhelming win.
4. **Low-Volume Scenario ($N_{\text{req}} = 100{,}000/\text{month}$):**
   - Gross monthly inference savings: $10^5 \times \$0.00759 = \$759/\text{month}$.
   - Subtracting $\$2{,}500/\text{month}$ GPU/MLOps maintenance gives **$- \$1{,}741/\text{month}$ net loss**—it *never* pays back! Prompt caching or a hosted small model wins decisively.

---

## 4. Minimal Code Pattern

```python
from __future__ import annotations

from dataclasses import dataclass


@dataclass
class FineTuneDecisionInput:
    monthly_requests: int
    base_cost_per_req: float
    ft_cost_per_req: float
    upfront_data_and_train_cost: float
    monthly_ops_and_retrain_cost: float
    prompt_eval_score: float
    target_eval_score: float
    gap_is_fresh_facts: bool
    num_clean_examples: int


def evaluate_ft_readiness(cfg: FineTuneDecisionInput) -> dict:
    """Gate fine-tuning on problem type, data readiness, and TCO payback."""
    if cfg.gap_is_fresh_facts:
        return {"decision": "DO_NOT_FT_USE_RAG", "reason": "Knowledge gap needs RAG, or RAFT if retrieval reading fails."}
    if cfg.num_clean_examples < 500:
        return {"decision": "COLLECT_DATA_FIRST", "reason": f"Only {cfg.num_clean_examples} rows; need >=500 clean rows + eval."}

    gross_savings = cfg.monthly_requests * (cfg.base_cost_per_req - cfg.ft_cost_per_req)
    net_monthly = gross_savings - cfg.monthly_ops_and_retrain_cost
    payback_months = (
        cfg.upfront_data_and_train_cost / net_monthly if net_monthly > 0 else float("inf")
    )
    return {
        "decision": "PROCEED_WITH_FT" if payback_months <= 6.0 else "STAY_PROMPTED_OR_HOSTED_API",
        "net_monthly_savings_usd": round(net_monthly, 2),
        "payback_months": round(payback_months, 2),
        "quality_gap_to_close": round(cfg.target_eval_score - cfg.prompt_eval_score, 4),
    }


def format_raft_example(question: str, oracle_doc: str, distractors: list[str], answer_cot: str) -> dict:
    """Format one Retrieval-Aware Fine-Tuning (RAFT) sample with oracle + distractors."""
    context_blocks = [f"[Doc {i+1}] {d}" for i, d in enumerate([oracle_doc] + distractors)]
    prompt = "Context:\n" + "\n\n".join(context_blocks) + f"\n\nQuestion: {question}"
    return {
        "messages": [
            {"role": "system", "content": "Answer strictly from context. Quote exact evidence with ##begin_quote##...##end_quote##."},
            {"role": "user", "content": prompt},
            {"role": "assistant", "content": answer_cot},
        ]
    }
```

---

## 5. Failure Modes, Tradeoffs & Production Reality

| Failure Mode | What Goes Wrong | Why Teams Hit It | Concrete Prevention |
| :--- | :--- | :--- | :--- |
| **Teaching unknown facts via SFT** | Training Q&A pairs on unseen proprietary facts without RAG | Model cannot reliably recall rare new entities and learns to hallucinate fluent answers | Keep facts in RAG; fine-tune only on style, extraction, or RAFT context-reading |
| **Skipping the prompted baseline** | Jumping directly to SFT without logging prompted frontier/base eval scores | Cannot prove fine-tuning helped (often a better prompt or constrained decoding wins) | Require frozen held-out eval baseline on prompted base & frontier models before training |
| **Unstable / shifting task spec** | Product team changes JSON schema or tone weekly | Every spec tweak invalidates datasets and forces full re-training | Only fine-tune stable schemas/behaviors; keep rapidly changing logic in system prompt |
| **Hosted FT per-token surcharge surprise** | Provider fine-tuned endpoints charge $2\text{--}4\times$ higher token rates | Savings from shortening system prompt vanish into higher token multiplier | Calculate exact blended token price using provider FT serving tiers before committing |
| **Safety regression from benign SFT** | Fine-tuning on seemingly harmless domain tasks weakens alignment refusals | Small weight updates shift refusal subspace | Mix general/safety replay data and re-run red-team suite before deployment |

**What breaks first in production:** **Base-model obsolescence and silent drift.** Six months after launch, your upstream base model releases a major upgrade that natively beats your fine-tune via zero-shot prompting—or production input distributions shift and your static fine-tuned adapter has no fallback route. Maintain automated eval pipelines so re-training or sunsetting an adapter takes hours, not quarters.

---

## 6. Interview Angles

### Q1 (Easy): How do you decide between Prompting, RAG, and Fine-Tuning when an LLM application has low accuracy?
**Answer:** Diagnose the *root cause* on an error-analysis eval set first:
- **Prompting / Few-Shot / Constrained Decoding:** Try first—zero training cost, instant iteration, fully portable across models. Fixes ambiguous instructions, simple output formatting, and basic reasoning scaffolding.
- **RAG:** Choose when the gap is **missing, private, or fast-changing knowledge** (e.g., internal wikis, live inventory, legal filings needing exact citations).
- **Fine-Tuning (SFT / LoRA):** Choose when the gap is **consistent behavior, complex style/domain skill, or latency/cost**—such as baking a 2,500-token system prompt into weights at high QPS, reliable multi-tool selection, or distilling a frontier model into a small open model.

**Cross-questions to expect:**
- *If RAG gives the model facts, why would you ever need fine-tuning alongside RAG?* -> When the model struggles with domain terminology, fails to extract answers amidst noisy distractor chunks, or breaks citation formatting—which is exactly what RAFT addresses.
- *What if a task needs 100% valid JSON syntax and is currently failing 3% of the time?* -> Use **constrained decoding / structured outputs** (FSM grammar masking) before fine-tuning; constrained decoding guarantees syntactic validity with zero training.

**Trap:** Saying "Fine-tuning teaches the model new private facts safely." Pure SFT on unseen facts increases confident hallucination and offers no ACLs or citation provenance.

---

### Q2 (Medium): Your medical RAG chatbot retrieves the correct clinical guideline 92% of the time, yet your fine-tuned 8B model still misses 25% of answers due to distractor chunks. How does RAFT solve this?
**Answer:** Standard SFT teaches closed-book QA without noise, while zero-shot 8B models often get distracted by top-$k$ semantically similar chunks returned by vector search. **RAFT (Retrieval-Aware Fine-Tuning)** constructs training samples containing the question, the oracle document $D^*$, *and* realistic hard-negative distractor chunks retrieved from your actual pipeline—plus a slice (~20–40%) of distractor-only samples where the target response explicitly abstains. The target completion walks through step-by-step reasoning quoting exact verbatim spans (`##begin_quote## ... ##end_quote##`) from $D^*$, directly training the model to ignore irrelevant context and anchor answers in retrieved evidence.

**Cross-questions to expect:**
- *What breaks if you train RAFT with random distractors instead of hard negatives from your real retriever?* -> At test time, your retriever surfaces near-miss chunks that share keywords with the query; random distractors are too easy to ignore, so the model remains vulnerable in production.
- *How should loss masking work in RAFT?* -> Compute cross-entropy strictly on the assistant's CoT + quoted answer (`assistant_only_loss=True` for conversational `messages` format in modern TRL, or `completion_only_loss=True` for prompt-completion pairs), masking out the retrieved chunks so the model doesn't memorize arbitrary documents.

**Trap:** Training RAFT *only* with oracle-present examples. Without negative distractor-only examples, the model learns that the answer *must* be somewhere in the chunks and invents fake quotes whenever retrieval fails.

---

### Q3 (Hard): A VP asks you to fine-tune Llama-3-8B to replace GPT-4o on a document extraction workflow handling 150k requests/month. Walk through the TCO payback analysis and technical risk register you'd present.
**Answer:** First establish baseline numbers: suppose GPT-4o costs $\$0.008/\text{req}$ at 150k req/month $= \$1{,}200/\text{month}$. Replacing it with a self-hosted fine-tuned 8B model saves at most $\sim \$1{,}100/\text{month}$ in token spend. However, upfront data curation/eval labeling costs $\sim\$10\text{k}\text{--}\$20\text{k}$ and self-hosting dedicated HA GPUs + observability + periodic base-model re-training costs $\sim\$2{,}000\text{--}\$3{,}000/\text{month}$ in engineering & infra! At 150k req/month, **self-hosted fine-tuning has negative ROI**.

Instead, evaluate three alternatives: (1) prompt-cache + GPT-4o-mini / Flash-tier API (likely $<\$150/\text{month}$ total with zero ops); (2) serverless LoRA / hosted FT if strict VPC isn't required; or (3) proceed with fine-tuned 8B *only* if driven by non-cost mandates (strict on-prem data residency, $<200\text{ ms}$ p95 SLA, or volume scaling $20\times+$ toward 5M+ req/month where payback drops under a month).

**Cross-questions to expect:**
- *What is the hidden maintenance cost people miss in fine-tuning TCO?* -> Base-model migration: prompts transfer to newer frontier models in an afternoon, whereas every base upgrade requires rebuilding templates, re-training adapters, and passing regression/safety gates.
- *When would you recommend Continual Pretraining (CPT) instead of SFT?* -> Only when you have 100M–10B+ tokens of genuinely underrepresented domain text (e.g., proprietary CAD logs, rare languages, genomics) where the base model lacks vocabulary/structural familiarity—never for simple formatting or 2,000 extraction templates.

**Trap:** Comparing raw GPU fine-tuning compute cost ($\$50$) against API spend while ignoring data curation, evaluation engineering, dedicated HA serving idle capacity, and model-upgrade re-training costs.

---

## 7. Takeaways & Connections

- **Knowledge $\to$ RAG; Behavior/Cost $\to$ Fine-Tuning; Noisy Domain RAG $\to$ RAFT.** Never fine-tune to inject volatile facts.
- **TCO decides viability:** Fine-tuning pays back fast at millions of high-prompt-token requests/month or strict latency/residency mandates, and loses money at low QPS once curation and maintenance are counted.
- **Climb the ladder empirically:** Prompt $\to$ Few-shot $\to$ Constrained decoding $\to$ RAG $\to$ SFT/LoRA $\to$ DPO/GRPO $\to$ Distillation, gated by one shared eval set.

**Connected Modules:**
- Next in Module 11: [Fine-Tuning Data Engineering & Synthetic Data](02-fine-tuning-data-engineering-and-synthetic-data.md) and [LoRA, QLoRA & PEFT Mechanics](03-lora-qlora-and-peft-mechanics.md).
- Related Foundations: [Structured Outputs & Constrained Decoding](../02-python-and-api-foundations/04-structured-outputs-and-constrained-decoding.md), [RAG Architecture & When to Use It](../05-rag-systems/01-rag-architecture-and-when-to-use-it.md), [Cost Modeling, Model Routing & Cascades](../13-ai-architecture-and-llmops/03-cost-modeling-model-routing-and-cascades.md).
