---
module: "18 — How LLMs Are Trained"
topic: "The Training Stack through 2026"
subtopic: "Ordered stages, settled choices, how to file a new paper"
prerequisites:
  - "18-how-llms-are-trained/05-reasoning-rl-and-distillation.md"
difficulty: intermediate
tags:
  - training-stack
  - mid-training
  - post-training
  - 2026
status: unread
---

# The Training Stack through 2026

```mermaid
flowchart TD
    TOK["Tokenizer"] --> PRE["1. Pretrain<br/>next-token, web plus code plus math"]
    PRE --> MID["2. Mid-train and anneal<br/>cleaner mix, longer context"]
    MID --> SFT["3. SFT<br/>instructions, tools, readable traces"]
    SFT --> PREF["4. Preference<br/>DPO or online RLHF"]
    PREF --> RLVR["5. Reasoning RL<br/>verifier, group baseline"]
    RLVR --> DIST["6. Distill and safety pass<br/>smaller models, allowed behavior"]
```

## 1. The Problem & Intuition

By late 2026 a new model report is hard to read because every lab uses the same verbs for different stages. "We aligned the model" might mean a DPO run, a constitutional rewrite, or a math RL job. "We continued training" might mean long-context pretraining or a chat fine-tune. The chronology in the previous lessons collapses to one ordered stack. You stay current by filing each claim into a row, not by memorizing product names.

The stack below is the one technical reports converged on through 2025 and that still organizes reports after that. A 2026 paper is allowed to change a row. It is not a new kind of object until the objective and the data are both different from every row.

## 2. First-Principles Mechanics & Math

Each stage has a different target distribution. That is why the order is stable even when the tricks inside a stage churn.

| Stage | Objective | Data | What it fixes | What it does not fix |
|---|---|---|---|---|
| Pretrain | Causal next token | Filtered web, code, math, books. Often an MoE. | General capability | Chat behavior, truthfulness beyond the corpus |
| Mid-train / anneal | Same next-token loss, new mix, often a longer context | High-quality slice, long documents, more code and math | The checkpoint you keep; context length | Instruction following |
| SFT | Causal loss on assistant tokens only | Demonstrations, tool calls, some readable traces | Format | Ranking two fluent answers; hard search |
| Preference | Logistic on pairs (DPO family) or RL against a reward model | Human or AI comparisons | Helpfulness, tone, refusal shape | Domains where raters cannot verify |
| Reasoning RL | Group-relative (or similar) policy gradient | Questions with a checker | Long search on math, code, formal tasks | Open-ended writing |
| Distill / safety | SFT on verified traces, plus preference or refusal data | Traces and policy examples | Smaller, readable, shippable models | Discovery of new solutions |

A few choices look like new stages and are not.

- **MoE** changes how many parameters you activate in the pretrain. The loss is still next token. See [mixture of experts](../03-model-architectures-and-families/03-mixture-of-experts.md).
- **Multi-token prediction** and similar auxiliary heads change the pretrain loss slightly. The outer loop is still "read the corpus."
- **Long context** is usually continued pretraining: raise the sequence length, adjust RoPE, spend a mid-train budget. It is not a separate objective.
- **Multimodal pretraining** adds image or audio tokens to stage 1 or stage 2, then reuses stages 3–6. The post-train stack does not get redesigned because pixels showed up.
- **On-policy preference updates** are stage 4 with fresh samples. They are not reasoning RL unless the reward is a verifier.

What is still moving, and should stay in the "watch this row" column rather than a new row:

- More of stage 4 and stage 5 is on-policy. Offline pairs are the cheap default, not the ceiling.
- Synthetic tokens are a growing share of stage 2 and stage 3. The teacher model's errors become the student's data.
- Verifiers spread from exact answers to hidden tests and rubric judges. A rubric judge is a reward model. Treat it as one.
- Safety is sometimes its own pass and sometimes a slice of SFT and preference data. Either way it is not pretraining.

## 3. Worked Numerical Example

Post-training feels important because it is the distribution you sample, not because it is most of the tokens.

$$
\frac{10 \times 10^{12}}{1 \times 10^{9}} = 10{,}000
$$

Ten trillion pretraining tokens against one billion supervised tokens is a ten-thousand-fold gap. A mid-train of 200 billion tokens is still only 2% of that pretrain. The SFT set can retarget behavior because every one of its tokens is in the chat template, and almost none of the pretraining tokens are. If a report boasts about "a million instruction examples" and is silent on the pretrain, you have learned about stage 3 only.

A second arithmetic check files a paper quickly. If the reported loss is next-token cross-entropy on documents, it is stage 1 or 2. If prompts are masked and the targets are demonstrations, it is stage 3. If the loss is a logistic of two log-ratios, it is stage 4. If the batch is groups of samples and a grader returns 0 or 1, it is stage 5.

## 4. Minimal Code Pattern

```python
def training_stage(objective: str, graded_by: str) -> str:
    """File a paper into the stack from the loss, not from the abstract's adjectives."""
    if objective == "next_token" and graded_by == "corpus":
        return "pretrain_or_midtrain"
    if objective == "next_token" and graded_by == "demonstration":
        return "sft"
    if objective == "pairwise_logistic":
        return "preference"
    if objective == "group_policy_gradient" and graded_by == "verifier":
        return "reasoning_rl"
    if objective == "next_token" and graded_by == "verified_trace":
        return "distillation"
    return "unclassified"


print(training_stage("pairwise_logistic", "human_or_ai_pair"))
print(training_stage("group_policy_gradient", "verifier"))
print(training_stage("next_token", "corpus"))
```

The prints are `preference`, `reasoning_rl`, and `pretrain_or_midtrain`. Mid-train and pretrain share an objective. You separate them by whether the run is the main corpus or a late mix and a longer context, which is a data question, not a loss question.

## 5. Failure Modes, Tradeoffs & Production Reality

| Failure mode | Symptom | Root cause | Fix |
|---|---|---|---|
| Stage confusion in a report | You implement DPO when they ran RL against tests | The word "alignment" covered two rows | Map the loss and the grader before the architecture |
| Rubric judge treated as a verifier | The model flatters the rubric and misses the task | A learned judge is a proxy | Keep a slice of programmatic checks and human audits |
| Synthetic data feedback loop | Later models repeat one teacher's structure | Stage 2 and 3 data were mostly model-written | Cap the synthetic fraction; keep raw human text in the mix |
| Long-context bolted on at SFT | The model accepts a long prompt and ignores the middle | Positions were never trained before the chat fine-tune | Continued pretraining at the target length, then SFT |
| Safety pass overwrites capability | Refusals fire on benign technical requests | The last stage dominated the latest updates | Mix allowed technical answers into that same pass |

**What breaks first when you try to "add 2026 training" to an old base model:** you start at stage 5. Reasoning RL on a model that never saw a chat template produces traces you cannot ship, and reasoning RL on a model that never solves the item produces empty groups. The order in the diagram is the order of dependencies, not a suggestion.

## 6. Interview Angles

### Q1 (Easy): List the stages from raw text to a small reasoning model, and name the objective at each one.

**Answer:** Pretrain and mid-train are next-token loss on documents, the second with a sharper mix and often a longer context. SFT is next-token loss on assistant tokens. Preference is a logistic on pairs, or RL against a reward model. Reasoning RL is a policy gradient on groups scored by a verifier. Distillation is SFT on traces that verifier already accepted. Anything else in a 2026 report is a change inside one of those rows until the loss says otherwise.

**Cross-questions to expect:**

- *Where does tool use go?* Mostly SFT, with the tool result fed back as tokens, sometimes reinforced if you can verify the outcome. It is not its own pretraining objective.

**Trap:** Putting RLHF and reasoning RL in one bucket called "RL." One optimizes a learned preference. The other optimizes a checker.

### Q2 (Medium): A lab says their new model "uses reinforcement learning to align to human values and to reason." What do you ask before you believe it is one stage?

**Answer:** What is the reward, who labels it, and is the update on-policy? Human values, if the labels are pairwise preferences, are stage 4. Reasoning, if the reward is tests or an exact answer, is stage 5. One training section that mixes both is two stages sharing an optimizer. Ask for the fraction of prompts that have a programmatic checker. That fraction is the reasoning stage. The rest is preference, whatever the blog calls it.

**Cross-questions to expect:**

- *Why does the distinction matter for production?* Preference failures look like tone and refusal. Verifier failures look like a right-looking chain of thought with a wrong or exploited answer. You debug them differently.

**Trap:** Assuming a named product from 2026 implies a new objective. Read the grader.

### Q3 (Hard): Which pieces of this stack would you refuse to freeze in a written "final recipe," and why?

**Answer:** Freeze the order and the meaning of each objective. Do not freeze the implementation inside a row. On-policy versus offline preference, the synthetic fraction of mid-training, the context length of the anneal, and how much of the verifier is a rubric model are all moving because they are cost and data choices, not a different task. A recipe that hard-codes "DPO, never online" or "no synthetic data" will be wrong about the next report even when the stack diagram is still right. Update the row. Add a stage only when you can point at a loss that is not in the table.

**Cross-questions to expect:**

- *What would actually force a new stage?* A training signal that is neither next-token prediction, nor a pairwise preference, nor a graded sample from the policy. Most announcements are not that.

**Trap:** Maintaining a private list of model names as a substitute for the table. Names go stale inside a year. The grader does not.

## 7. Takeaways & Connections

- The history from n-grams to 2026 is one causal decoder, then a sequence of extra stages that retarget it: mid-train, SFT, preference, verifiable RL, distillation.
- Ten trillion pretraining tokens to one billion SFT tokens is a $10{,}000\times$ gap. Behavior still moves because the smaller set is the one you sample.
- File every new report by objective and grader. Add a row only when neither matches.
- A new attention variant or a sparse FFN is an architecture change, not a new training stage. That chronology is [the 2017 block](07-from-the-2017-transformer-to-the-first-blocks.md), [the dense decoder](08-the-modern-dense-decoder.md), and [GQA, MoE, and hybrids](09-attention-moe-and-hybrid-blocks.md).
- Equations for the rows: [module 04](../04-pretraining-alignment-and-reasoning/README.md). Adapting them on your data: [module 10](../10-fine-tuning-and-adaptation/README.md). Serving the long traces stage 5 creates: [inference physics](../11-inference-serving-and-ai-infra/01-inference-physics-prefill-decode-and-roofline.md).
- Start of the chronology: [n-grams to the first pretrained transformers](01-from-ngrams-to-the-first-pretrained-transformers.md).
- Where each default is still a compromise, and what to try instead: [where performance can still improve](10-where-performance-can-still-improve.md).
