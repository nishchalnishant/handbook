---
module: "18 — How LLMs Are Trained"
topic: "Reasoning RL and Distillation"
subtopic: "o1, DeepSeek-R1, GRPO, verifiable rewards, distilled traces"
prerequisites:
  - "18-how-llms-are-trained/04-open-recipes-dpo-and-data-quality.md"
difficulty: advanced
tags:
  - reasoning
  - grpo
  - rlvr
  - deepseek-r1
  - distillation
status: unread
---

# Reasoning RL and Distillation

```mermaid
flowchart TD
    SFT["Cold-start SFT<br/>a few readable traces"] --> SAMPLE["Sample a group of answers<br/>for the same question"]
    SAMPLE --> GRADE["Grade with a verifier<br/>exact answer or unit tests"]
    GRADE --> GRPO["Group-relative advantage<br/>no learned critic"]
    GRPO --> THINK["Policy that spends tokens thinking<br/>before the final answer"]
    THINK --> DISTILL["Distill verified traces<br/>into smaller models by SFT"]
```

## 1. The Problem & Intuition

Preference models are a bad grader for a proof or a patch. A rater, and a reward model fit to that rater, cannot reliably tell a correct 40-step derivation from a fluent wrong one. If you optimize that proxy, you get longer answers that sound careful.

On math and code you often have a checker that does not have this problem. The number in the box is right or it is not. The tests pass or they do not. Reinforcement learning with verifiable rewards (RLVR) optimizes the policy against that checker. OpenAI's o1 (2024) showed that a model trained to spend hidden test-time compute this way jumps on hard reasoning benchmarks. The training recipe itself stayed private. DeepSeek-R1 (January 2025) is the public account of a related stack: sample a group of answers, score them with a verifier, update with a group-relative policy gradient, and then distill the resulting traces into smaller models by ordinary supervised fine-tuning.

The new stage is not "chain of thought" as a prompt trick. Prompting a base model to think helps a little. Training the model so that long, self-correcting traces are what it produces when those traces earn reward is a different object. The traces are the behavior. The verifier is the loss.

## 2. First-Principles Mechanics & Math

### 2.1 Why the critic became optional

Classical PPO trains a value network to estimate how good a prefix is. That network is another transformer-scale model. GRPO, introduced for math reasoning and used at scale in the R1 training report, deletes it. For one question you sample a group of $G$ completions, score each with the verifier, and use the group's own mean and standard deviation as the baseline. A completion is reinforced when it beats the other samples you just drew for that question, not when it beats a learned guess.

For rewards $r_1, \ldots, r_G$,

$$A_i = \frac{r_i - \mathrm{mean}(r)}{\mathrm{std}(r)}$$

$A_i$ multiplies the policy gradient on completion $i$. A KL penalty to a reference policy is still there, for the same reason it was there in RLHF: the verifier is narrow, and unconstrained search will find degenerate text that happens to contain the right final number.

R1-Zero is the ablation that matters historically. With little or no supervised warm start, RL against a verifier was enough to grow long chains of thought, including self-checks. Those traces were often hard to read and mixed languages. The released recipe adds a short cold-start SFT on readable traces, then the RL, then a further alignment pass. The cold start is not what creates the search. It is what keeps the search in a format you can ship.

### 2.2 What o1 added, even without a paper-length recipe

o1 made test-time compute a product axis. Accuracy on hard items rose when the model was allowed to spend more tokens before answering, and that spend was trained, not just prompted. You should not invent the unpublished loss. You should remember the split the field actually got: a private demonstration that the axis exists, then a public training recipe (group sampling, verifiable reward, no critic) that reproduces the same kind of behavior.

### 2.3 Distillation is how the expensive policy pays for smaller models

After RL, you sample verified traces from the large reasoner and fine-tune a smaller model on them with causal loss. The student does not run GRPO. It imitates traces that already survived the verifier. This is why a small distilled model can look like it "reasons" without anyone having paid for RL at that size. It is also why the student fails when the teacher's traces are wrong in a way the verifier did not catch, or when the question is outside the verifiable domains the teacher searched.

Process reward models, best-of-N, and search at inference time are deployments of the same idea: spend extra compute where a grader can reject a branch. They are not required to train the policy. The training-stack treatment is [reasoning models and test-time compute](../04-pretraining-alignment-and-reasoning/05-reasoning-models-and-test-time-compute.md).

## 3. Worked Numerical Example

Four samples for one math item. The verifier returns $1, 0, 0, 1$. The mean is $0.5$. The population standard deviation is

$$\sqrt{\frac{4 \times (0.5)^2}{4}} = 0.5$$

Advantages:

$$A = \frac{1 - 0.5}{0.5}, \frac{0 - 0.5}{0.5}, \frac{0 - 0.5}{0.5}, \frac{1 - 0.5}{0.5} = +1, -1, -1, +1$$

The two correct traces are reinforced equally. The two wrong traces are suppressed equally. There is no learned value head to be wrong about "this prefix looked promising." If all four samples are wrong, every reward is $0$, the standard deviation is $0$, and a careful implementation skips the update. A group with no contrast is not a training signal. That is why you sample more than one completion, and why questions the model always gets right also stop teaching it.

## 4. Minimal Code Pattern

```python
def group_advantages(rewards: list[float]) -> list[float] | None:
    """GRPO-style baseline. None means the group has no contrast."""
    mean = sum(rewards) / len(rewards)
    var = sum((reward - mean) ** 2 for reward in rewards) / len(rewards)
    if var == 0.0:
        return None
    std = var ** 0.5
    return [(reward - mean) / std for reward in rewards]


print(group_advantages([1.0, 0.0, 0.0, 1.0]))
print(group_advantages([0.0, 0.0, 0.0, 0.0]))
```

The prints are `[1.0, -1.0, -1.0, 1.0]` and `None`. The second group is a skipped update, not a vector of zeros you still backpropagate. Zeros would look like "do nothing" only if the implementation actually skips; a bug that divides by a tiny std instead will explode the advantage.

## 5. Failure Modes, Tradeoffs & Production Reality

| Failure mode | Symptom | Root cause | Fix |
|---|---|---|---|
| Right answer, junk reasoning | The boxed value matches and the derivation is nonsense | The verifier only reads the final answer | Check the trace format, and do not treat the trace as a proof |
| Unreadable search | Accuracy rises and users cannot follow the answer | R1-Zero-style RL with no format prior | Cold-start SFT on readable traces before or between RL rounds |
| Reward hacking the checker | Tests pass via a hard-coded return or an overflow | The verifier is a program with seams | Hide tests, add invariant checks, reject trivial exploits |
| Distilled student on a new domain | The small model writes a long trace and is confidently wrong | It imitated style, and this item was never verified | Do not deploy a distilled reasoner outside the teacher's graded domains |
| Always-correct or always-wrong groups | RL loss is flat | No advantage inside the group | Sample more, or drop items the policy has saturated |

**What breaks first when this stage is pointed at open-ended writing:** there is no verifier. A rubric model reintroduces exactly the proxy RLHF already had. Reasoning RL belongs on domains where a checker is cheaper and sharper than a rater. Everywhere else you are back to preferences.

## 6. Interview Angles

### Q1 (Easy): Why did preference tuning plateau on math, and what replaced it?

**Answer:** A preference model judges fluency and surface plausibility. Math and code have a sharper label: the answer or the tests. RL against that label, with several samples per question so you can see a contrast, is what grew the long thinking traces. o1 demonstrated the behavior. R1 published a recipe you can name: verifiable reward, group-relative advantages, then distillation.

**Cross-questions to expect:**

- *Is chain-of-thought prompting the same thing?* No. Prompting spends test-time tokens in a pattern the model already has. This training changes which patterns are likely.

**Trap:** Saying the model "learned to reason" as if a new architecture appeared. The architecture is still a decoder. The objective on that stage is new.

### Q2 (Medium): Compute the advantage of a correct sample in a group of four with two successes. Why is the group size doing the job of a critic?

**Answer:** Rewards $1,0,0,1$ have mean $0.5$ and standard deviation $0.5$, so a success has advantage $+1$ and a failure $-1$. The baseline is the other samples of this question, drawn from the current policy. A critic would have predicted that baseline from the prefix alone, at the cost of a second model and with bias if the predictor is wrong. The group estimate is noisy and unbiased given the samples you drew. For a verifier that returns a single number per completion, that trade is favorable.

**Cross-questions to expect:**

- *What if the std is zero?* Skip the question. There is no contrast to learn from.

**Trap:** Using the mean of the whole batch, mixing different questions, and calling it GRPO. The baseline is within the group that shares a prompt. A hard question and an easy question do not belong in one mean.

### Q3 (Hard): Why distill instead of running GRPO on the small model directly?

**Answer:** GRPO cost scales with group size times policy size, and the large policy is the one that can already find a non-zero success rate on hard items. A small model that almost never solves the item produces groups with no contrast, so RL starves. Distillation takes traces the large model has already verified and teaches them with SFT, which needs one sequence, not a group, and does not require the student to discover the trace. You pay RL once. You copy the result down the size ladder. The student will not out-search the teacher on items the teacher never solved.

**Cross-questions to expect:**

- *When do you RL the small model anyway?* When the domain is easy enough that the small model already has a spread of successes and failures, so the group baseline is informative.

**Trap:** Describing distillation as "the small model did RL too." Look at the loss. If it is causal cross-entropy on saved traces, no verifier ran during the student update.

## 7. Takeaways & Connections

- 2024–2025 added a stage after preferences: sample, grade with a checker, update from within-group advantages.
- Two successes in four samples is advantage $+1$ on the successes and $-1$ on the failures. A group with no spread is not a step.
- Distillation moves that behavior to smaller models without repeating the search.
- The equations, KL estimator, and test-time search options are in [reasoning models and test-time compute](../04-pretraining-alignment-and-reasoning/05-reasoning-models-and-test-time-compute.md).
- How the stages sit together, including what is still moving: [the stack through 2026](06-the-training-stack-through-2026.md).
