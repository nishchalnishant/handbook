---
module: "18 — How LLMs Are Trained"
topic: "Instruction Tuning and RLHF"
subtopic: "FLAN, InstructGPT, reward models, PPO, KL penalty"
prerequisites:
  - "18-how-llms-are-trained/02-gpt3-scaling-laws-and-the-base-model.md"
difficulty: advanced
tags:
  - instruction-tuning
  - flan
  - rlhf
  - instructgpt
  - ppo
status: unread
---

# Instruction Tuning and RLHF

```mermaid
flowchart TD
    BASE["Base model<br/>continues the web"] --> SFT["Stage 1: supervised fine-tune<br/>on demonstrations"]
    SFT --> RM["Stage 2: reward model<br/>on pairwise preferences"]
    RM --> PPO["Stage 3: PPO<br/>maximize reward, stay near SFT"]
    PPO --> CHAT["Assistant distribution<br/>ChatGPT-class models"]
```

## 1. The Problem & Intuition

A base model completes text. A user wants an answer. Those are different distributions, and no amount of clean web text removes the gap, because the web is full of questions followed by more questions.

The 2021–2022 fix has two layers, and people collapse them. Instruction tuning (FLAN, T0, and the supervised stage of InstructGPT) fine-tunes on prompts paired with good responses, so the model learns the genre of "instruction, then answer." RLHF, in the InstructGPT sense, then asks humans which of two answers they prefer and trains against that ranking. Demonstrations teach the format. Preferences teach the tradeoffs the demonstrators were inconsistent about: brevity versus detail, caution versus usefulness, following the user versus following a hidden default.

InstructGPT (Ouyang et al., 2022) is the paper that made the three-stage stack legible. The result people remember is not a benchmark table. Smaller models trained with that stack were preferred by raters to a much larger base GPT-3. Post-training moved the distribution more than another jump in pretraining scale did.

## 2. First-Principles Mechanics & Math

### 2.1 Stage 1 is still next-token loss, on a different dataset

Supervised fine-tuning minimizes the same causal loss, only on the assistant's tokens in (prompt, demonstration) pairs. The prompt tokens are usually masked out of the loss. You are not teaching the model to predict the user's question. You are teaching it to predict a good answer given the question. Thousands to tens of thousands of high-quality demonstrations move behavior a lot, because every token is on the distribution you will actually sample.

FLAN-style instruction tuning is this idea across many academic tasks rewritten as natural-language instructions. It improves generalization to unseen task wordings. It does not, by itself, rank two fluent answers that are both on-format.

### 2.2 Stage 2 learns a scalar from pairs

Humans compare two completions. A reward model $r_\phi(x, y)$ is trained so the preferred completion $y_w$ scores higher than the rejected one $y_l$. The Bradley-Terry model says

$$P(y_w \succ y_l \mid x) = \sigma\!\big(r_\phi(x, y_w) - r_\phi(x, y_l)\big)$$

where $\sigma$ is the logistic function. The reward model is a language model with a scalar head. It is not the policy. It will be gamed if the policy can find text that scores high and is not what the raters meant. That is reward hacking, and it is why stage 3 does not optimize $r_\phi$ alone.

### 2.3 Stage 3 is PPO with a leash

The policy $\pi_\theta$ is initialized from the supervised model $\pi_{\mathrm{SFT}}$ and optimized for

$$\mathbb{E}\big[r_\phi(x, y)\big] - \beta\,\mathrm{KL}\!\big(\pi_\theta(\cdot\mid x)\,\|\,\pi_{\mathrm{SFT}}(\cdot\mid x)\big)$$

The KL term is the leash. Without it, the policy drifts into nonsense that happens to excite the reward model. With it, every token of drift has to pay for itself in reward. PPO supplies the actual update, which needs samples from the current policy and, in the classical setup, a value function. That machinery is why this stage was expensive and brittle, and why the next lesson's DPO result mattered.

ChatGPT (late 2022) is this stack pointed at conversation, not a new loss. The public experience changed because the sampling distribution changed.

## 3. Worked Numerical Example

A reward model scores answer A at $2.0$ and answer B at $0.0$. Bradley-Terry says

$$P(A \succ B) = \sigma(2.0) = \frac{1}{1+e^{-2}} \approx 0.881$$

The rater's preference is not certain. It is a soft target. Training the reward model pulls $r(A) - r(B)$ upward when A was chosen. It does not require the margin to be infinite.

Now the leash. Suppose one token has policy probability $0.90$ and reference probability $0.50$. Its contribution to $\mathrm{KL}(\pi\|\pi_{\mathrm{ref}})$, weighted by the policy probability, is

$$0.90 \times \log\frac{0.90}{0.50} = 0.90 \times \log 1.8 \approx 0.90 \times 0.588 = 0.529\ \text{nats}$$

At $\beta = 0.1$ that token costs $0.053$ of reward. A reward model that only gains $0.02$ by emitting the token does not get to keep it. This is the whole content of "don't drift": the KL is priced per token, not applied as a vague regularizer at the end of the epoch.

## 4. Minimal Code Pattern

```python
import math


def prefer_prob(score_chosen: float, score_rejected: float) -> float:
    """Bradley-Terry probability that the rater picks the first answer."""
    margin = score_chosen - score_rejected
    return 1.0 / (1.0 + math.exp(-margin))


def kl_cost(policy_prob: float, ref_prob: float, beta: float) -> float:
    """Token contribution beta * pi * log(pi / pi_ref), for a single outcome."""
    return beta * policy_prob * math.log(policy_prob / ref_prob)


print(round(prefer_prob(2.0, 0.0), 3))
print(round(kl_cost(0.90, 0.50, 0.1), 3))
```

The prints are `0.881` and `0.053`. The first is how soft a preference label is. The second is how hard the leash pulls on a token that has already moved from $0.50$ to $0.90$.

## 5. Failure Modes, Tradeoffs & Production Reality

| Failure mode | Symptom | Root cause | Fix |
|---|---|---|---|
| SFT on a tiny, narrow set | The model copies one writer's tone and refuses everything nearby | Demonstrations were style, not coverage | More tasks, more refusal and non-refusal examples, then preferences |
| Reward hacking | The reward goes up and humans like the outputs less | $r_\phi$ is a proxy with blind spots | KL leash, refresh the reward model, spot-check with humans |
| Over-refusal | Harmless requests get a lecture | Preference data punished borderline answers too globally | Counterexamples of allowed answers in SFT and in the pairs |
| Sycophancy | The model agrees with a false user premise | Raters rewarded agreement | Preferences that reward correction, not warmth |
| PPO instability | The run collapses or the KL blows up | On-policy RL with a stale reward model | Lower step size, tighter KL, or leave PPO for DPO when the pairs are already collected |

**What breaks first in a from-scratch RLHF attempt:** the reward model, not the PPO hyperparameters. If the pairs are noisy, every later stage amplifies them. InstructGPT's order is load-bearing. You do not start with PPO on a base model and hope the reward model invents the chat format.

## 6. Interview Angles

### Q1 (Easy): Why wasn't a cleaner pretraining corpus enough to get ChatGPT?

**Answer:** Pretraining matches the internet. The internet is not a helpful assistant. Instruction tuning changes the genre to "answer the request." Preference training then ranks answers that are already on-genre. Both stages are tiny in token count next to pretraining and large in how the model behaves at temperature 1 in a chat template.

**Cross-questions to expect:**

- *How can a small SFT set beat more pretraining?* Because every SFT token is on the distribution you sample. Most pretraining tokens are not.

**Trap:** Calling RLHF the thing that "teaches the model knowledge." Knowledge is mostly the base model. RLHF retargets which knowledge is said, and in what shape.

### Q2 (Medium): Walk through InstructGPT's three stages and say what each loss is.

**Answer:** Stage 1 is causal cross-entropy on demonstration tokens, prompts masked. Stage 2 is binary cross-entropy under Bradley-Terry on pairs, producing $r_\phi$. Stage 3 samples from the policy and runs PPO on $r_\phi(x, y) - \beta \mathrm{KL}(\pi_\theta \| \pi_{\mathrm{SFT}})$. Drop stage 1 and the policy does not know the format. Drop the KL and stage 3 reward-hacks. Drop stage 2 and you have no scalar to optimize beyond imitating the demonstrations.

**Cross-questions to expect:**

- *Why a separate reward model instead of asking humans online forever?* Humans are the slow, expensive step. The reward model is a cache of their rankings, and it goes stale, which is why it has to be refreshed or replaced.

**Trap:** Saying PPO "replaces" the pretraining loss. The reference policy is the SFT model, which is the pretrained model after stage 1. Pretraining is still in the weights.

### Q3 (Hard): FLAN and InstructGPT both use supervised instruction data. What did RLHF add that more FLAN data would not?

**Answer:** A demonstration is one person's attempt at a good answer. A preference is a comparison. Comparisons express "A is better than B" even when the rater could not have written A. That signal is sharper about verbosity, hedging, and harmlessness than another thousand imitated answers, and it is the signal a reward model can turn into a scalar. More SFT keeps you imitating. RLHF lets the policy exceed the demonstrator on the axes the raters actually ranked. It also lets the policy exceed them in ways they did not mean, which is the hacking problem.

**Cross-questions to expect:**

- *When would you stop at SFT?* When you have a format to imitate, a verifier you trust more than a rater, or too little preference data to fit $r_\phi$. Reasoning models later take the verifier path. See [reasoning](05-reasoning-rl-and-distillation.md).

**Trap:** Treating "instruction tuning" and "RLHF" as synonyms. The first is imitation. The second is ranking.

## 7. Takeaways & Connections

- The assistant stack in 2022 is SFT, then a reward model, then PPO with a KL leash back to the SFT policy.
- Preferences are soft logistic targets. A margin of 2 is about an 88% chance the rater picks that side, not a hard label.
- Post-training is small in tokens and large in behavior because it is the distribution you sample.
- DPO later removes the reward model and the PPO loop: [open recipes](04-open-recipes-dpo-and-data-quality.md).
- The derivation and the modern variants live in [preference tuning](../04-pretraining-alignment-and-reasoning/04-preference-tuning-rlhf-dpo-and-variants.md). SFT mechanics, including loss masking, are in [SFT and instruction tuning](../04-pretraining-alignment-and-reasoning/03-sft-and-instruction-tuning.md).
