---
module: "18 — How LLMs Are Trained"
topic: "Open Recipes, DPO, and Data Quality"
subtopic: "LLaMA, synthetic SFT, DPO, constitutional AI, FineWeb, annealing"
prerequisites:
  - "18-how-llms-are-trained/03-instruction-tuning-and-rlhf.md"
difficulty: advanced
tags:
  - dpo
  - llama
  - fineweb
  - rlaif
  - annealing
status: unread
---

# Open Recipes, DPO, and Data Quality

```mermaid
flowchart TD
    LLAMA["LLaMA 2023<br/>a base model outsiders can study"] --> ALPACA["Synthetic SFT<br/>imitate a stronger teacher"]
    ALPACA --> DPO["DPO 2023<br/>preferences without PPO"]
    DPO --> DATA["2024 data work<br/>FineWeb, DCLM, annealing"]
    DATA --> STACK["Open post-train stack<br/>SFT then DPO, on a cleaner base"]
```

## 1. The Problem & Intuition

InstructGPT told you the stages. It did not give you a base model or a stable RL stack. Through 2023 and 2024 two separate improvements landed, and they solve different problems.

The first is access plus a cheaper post-train. LLaMA put a real pretrained decoder in reach of groups that could not pretrain 175 billion parameters. Alpaca-style projects then showed that supervised fine-tuning on synthetic instructions, often distilled from a stronger closed model, reproduces a surprising amount of chat behavior. DPO (Rafailov et al., 2023) then showed that the preference stage does not need a reward model or PPO if you already have pairs. The policy itself is the reward, up to the log-ratio against a frozen reference.

The second improvement is the base model again. Once the post-train recipe was cheap enough to repeat, the bottleneck moved back to tokens. FineWeb, DCLM, and the Llama 3 report are not new objectives. They are the claim that throwing away most of the web, and spending the last slice of training on a cleaner mix, moves loss more than a clever auxiliary head.

## 2. First-Principles Mechanics & Math

### 2.1 Synthetic SFT copies the teacher, including the teacher's mistakes

If a strong model writes 50,000 instruction-response pairs and a smaller model trains with causal loss on those responses, the student learns the teacher's format and a slice of the teacher's errors. That is distillation by imitation, not a new pretraining objective. It is why the open ecosystem could stand up chat models in weeks, and why those models plateau until the base model or the teacher improves. Synthetic SFT is a stage you still use. It is not a substitute for pretraining.

### 2.2 DPO is the preference stage with the reward model algebraically removed

Start from the KL-constrained reward objective of the previous lesson. The optimal policy has a closed form, and the reward can be written as a log-ratio of that policy to the reference. Substitute into Bradley-Terry and the reward parameters disappear. For a preferred completion $y_w$ and a rejected completion $y_l$,

$$\mathcal{L}_{\mathrm{DPO}} = -\log \sigma\!\left(\beta \log \frac{\pi_\theta(y_w\mid x)}{\pi_{\mathrm{ref}}(y_w\mid x)} - \beta \log \frac{\pi_\theta(y_l\mid x)}{\pi_{\mathrm{ref}}(y_l\mid x)}\right)$$

One language model, one frozen copy, one offline dataset of pairs, one logistic loss. No samples from the policy during training, which is also the limitation: if the pairs were collected under an older policy, DPO never sees the failures of the policy you are training now. On-policy methods came back later for reasoning, where that gap hurts.

IPO, KTO, ORPO, and SimPO are the 2023–2024 arguments about the shape of that logistic: how hard to push down the rejected answer, whether you need a reference model at all, whether an unpaired "good enough" label is sufficient. They are variants of the preference stage, not new stages. The full derivations are in [preference tuning](../04-pretraining-alignment-and-reasoning/04-preference-tuning-rlhf-dpo-and-variants.md).

### 2.3 Constitutional AI is a way to manufacture the pairs

Constitutional AI (Bai et al., 2022) has the model critique and revise its own answer against a written list of principles, then trains on those revisions, and can train a reward model on AI preferences instead of human ones (RLAIF). The gain is scale and consistency of the label. The risk is the same as any synthetic label: the constitution says what you wrote down, and the model preference inherits the teacher's blind spots. It sits beside human preferences. It does not delete the preference stage.

### 2.4 Data quality and annealing

FineWeb-style pipelines keep the causal objective and change $D$. Educational classifiers, deduplication, and benchmark decontamination are pretraining improvements. Annealing, emphasized in the Llama 3 report, is the last portion of the run: up-weight code, math, and high-quality text, and often lower the learning rate, so the checkpoint you keep has just trained on the mix you care about. That is still pretraining. It is how "the end of the run" became its own design choice. Details of the filters are in [pretraining pipeline and data](../04-pretraining-alignment-and-reasoning/01-pretraining-pipeline-and-data.md).

QLoRA belongs to this era as infrastructure, not as a stage. It is how a single GPU could run the post-train. The mechanics are in [LoRA and QLoRA](../10-fine-tuning-and-adaptation/03-lora-qlora-and-peft-mechanics.md).

## 3. Worked Numerical Example

DPO's logit for one pair is the difference of two log-ratios, scaled by $\beta$.

Take $\beta = 0.1$. On the preferred answer the policy puts probability $0.40$ where the reference put $0.20$, a ratio of $2$. On the rejected answer the policy puts $0.10$ where the reference put $0.20$, a ratio of $0.5$.

$$\beta \log 2 - \beta \log 0.5 = 0.1 \times (0.693 - (-0.693)) = 0.139$$

$$\sigma(0.139) \approx 0.535, \qquad -\log \sigma(0.139) \approx 0.626$$

The loss is moderate. The policy has only started to separate the pair. If the preferred ratio were $8$ and the rejected ratio were $0.25$, the logit would be $0.1 \times (\log 8 - \log 0.25) = 0.1 \times (2.079 - (-1.386)) = 0.347$, and $\sigma(0.347) \approx 0.586$. The gradient gets smaller as the policy already ranks the pair the way the label asks. DPO is not "push forever." It saturates, which is why a too-large $\beta$ or a too-small one both mis-scale how hard you chase the offline pairs.

## 4. Minimal Code Pattern

```python
import math


def dpo_loss(beta: float, pi_w: float, ref_w: float, pi_l: float, ref_l: float) -> float:
    """One-pair DPO loss. Probabilities are sequence probabilities, not tokens."""
    logit = beta * (math.log(pi_w / ref_w) - math.log(pi_l / ref_l))
    # Stable sigmoid for the values this lesson uses.
    sigma = 1.0 / (1.0 + math.exp(-logit))
    return -math.log(sigma)


print(round(dpo_loss(0.1, 0.40, 0.20, 0.10, 0.20), 3))
```

The print is `0.626`. In a trainer, $\pi(y\mid x)$ is the sum of token log-probs under the policy, and $\pi_{\mathrm{ref}}$ is the same sum under the frozen SFT checkpoint. The algebra above does not change.

## 5. Failure Modes, Tradeoffs & Production Reality

| Failure mode | Symptom | Root cause | Fix |
|---|---|---|---|
| Synthetic SFT collapse | The student is a narrower, more confident copy of the teacher | The SFT set has one style and the teacher's errors | Mix human and synthetic data; do not train for endless epochs on 50k rows |
| Offline DPO staleness | The model repeats failures that were not in the pair set | No on-policy samples | Collect new pairs from the current policy, or switch that stage to online RL |
| Over-filtered web | Loss on a quiz drops and the model sounds like a textbook everywhere | The quality classifier's positives were encyclopedic | Keep explicit buckets for code, dialogue, and books |
| Annealing too late or too pure | The final checkpoint forgot an earlier domain | The cooldown mix was a spike, not a blend | Anneal by up-weighting, and keep a slice of the original mix |
| RLAIF echo | The constitution is satisfied on paper and users still hit the same harms | The judge is the same family as the policy | Hold out human audits; do not train and judge with one prompt |

**What breaks first when a team "just runs DPO" on a new base model:** the reference checkpoint is wrong. DPO's ratios are against $\pi_{\mathrm{ref}}$. If the reference is the base model and the pairs assume a chat template, the ratios are noise. The reference is the SFT model that defines the format.

## 6. Interview Angles

### Q1 (Easy): What problem was DPO solving that more PPO tuning was not?

**Answer:** PPO-RLHF needs a reward model, on-policy samples, a value function, and a KL implementation that does not explode. DPO writes the optimal reward as a log-ratio and trains the policy with a logistic loss on a static set of pairs. You give up on-policy freshness. You delete a whole model and a whole RL loop. For open recipes in 2023 and 2024 that trade was worth it.

**Cross-questions to expect:**

- *Is DPO reinforcement learning?* It optimizes the same KL-constrained objective's optimum. It does not sample and update in a loop. Call it the offline solution of that objective.

**Trap:** Saying DPO "doesn't use a reward." It uses an implicit reward, $\beta \log(\pi/\pi_{\mathrm{ref}})$. You never fit it as a separate network.

### Q2 (Medium): Why did data-curation papers matter in 2024 if the loss was unchanged since GPT-2?

**Answer:** The loss is next-token cross-entropy either way. Chinchilla had already said tokens are half the allocation. Once you are spending trillions of tokens, the marginal token from an unfiltered crawl is SEO and duplication. FineWeb-style filters and a late annealing mix change which tokens receive those FLOPs. That is a change in $D$'s composition, and it shows up as lower loss on the domains you up-weighted, not as a new equation.

**Cross-questions to expect:**

- *Why anneal instead of mixing the high-quality data in from step zero?* Early training wants diversity and volume. The checkpoint you ship is dominated by the latest updates, so you spend those updates on the mix you want the model to remember.

**Trap:** Describing annealing as fine-tuning. The objective and the optimization state are still the pretraining run. You have not switched to demonstrations yet.

### Q3 (Hard): When do you refuse DPO and go back to on-policy RL?

**Answer:** When the behavior you care about is absent from the offline pairs. DPO can only up-weight completions somebody already wrote down and labeled. Reasoning traces that the current model has not produced, or exploits that only the current model has found, are invisible to it. Verifiable-reward RL samples those completions on purpose. Preference chat is where DPO is enough. Search under a grader is where it is not. That split is the next lesson.

**Cross-questions to expect:**

- *Can you refresh DPO by relabeling new samples?* Yes. Iterated DPO is the offline method inching back toward on-policy. At some point you are doing RL with extra steps.

**Trap:** Treating "DPO versus PPO" as a moral question. It is a question about whether your labels are a fixed dataset or a moving policy.

## 7. Takeaways & Connections

- 2023 made post-training reproducible: a public base model, synthetic SFT, then DPO on pairs.
- DPO is Bradley-Terry plus the closed form of the KL-constrained reward. One pair with a mild log-ratio already has a finite loss near $0.63$ in the worked example.
- 2024 spent the pretraining FLOPs more carefully. Cleaner tokens and a deliberate anneal, same next-token loss.
- Next, the stage DPO cannot see: [reasoning RL and distillation](05-reasoning-rl-and-distillation.md).
- Run this on your own pairs with adapters: [when to fine-tune](../10-fine-tuning-and-adaptation/01-when-to-fine-tune-decision-framework.md).
