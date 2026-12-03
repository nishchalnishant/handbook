---
module: "18 — How LLMs Are Trained"
topic: "GPT-3, Scaling Laws, and the Base Model"
subtopic: "In-context learning, Kaplan, Chinchilla, overtraining"
prerequisites:
  - "18-how-llms-are-trained/01-from-ngrams-to-the-first-pretrained-transformers.md"
difficulty: advanced
tags:
  - gpt-3
  - scaling-laws
  - chinchilla
  - pretraining
status: unread
---

# GPT-3, Scaling Laws, and the Base Model

```mermaid
flowchart TD
    GPT2["GPT-2<br/>zero-shot attempts, still weak"] --> GPT3["GPT-3, 2020<br/>few-shot in the prompt"]
    GPT3 --> KAP["Kaplan 2020<br/>loss falls as a power of compute"]
    KAP --> CHIN["Chinchilla 2022<br/>scale parameters and tokens together"]
    CHIN --> OVER["Later runs<br/>overtrain a smaller model on purpose"]
```

## 1. The Problem & Intuition

GPT-2 could be prompted, but a new task still usually wanted a fine-tune and a labeled set. That does not survive contact with a product that has hundreds of tasks. GPT-3 (2020) is the point where the training story changes status: you pretrain one giant causal model, and at test time you paste a few examples into the context. No gradient update. The base model is the product.

The next argument, which took until 2022 to settle, is how to spend a fixed pile of GPU time. Early scaling practice made the model as wide as possible and hoped the data would keep up. Chinchilla showed that a model starved of tokens loses to a smaller model that read more, at the same training FLOPs. After that, labs often went further and overtrained the smaller model, because you pay for parameters on every request forever and you pay for the extra tokens only once.

## 2. First-Principles Mechanics & Math

### 2.1 What GPT-3 changed, and what it did not

The objective is still

$$\mathcal{L} = -\frac{1}{T}\sum_t \log P_\theta(x_t \mid x_{<t})$$

on a large web-scale mix. There is no instruction loss and no reward model. The new empirical fact is in-context learning: if the prefix contains a few input-output pairs, the next-token distribution on a fresh input tracks the pattern. The weights are frozen. The "learning" is a forward pass.

That fact is why task-specific fine-tunes stopped being the default plan. It does not make the model an assistant. A base GPT-3 completion of "Explain this function" is often another exam question, because that is what the web does after a line like that.

### 2.2 Two scaling answers to one FLOP budget

A decoder's training cost is approximated by

$$C \approx 6ND$$

with $N$ the number of parameters and $D$ the number of tokens. The 6 counts a forward and a backward pass, the backward being about twice the forward. Kaplan et al. (2020) fit power laws of loss against compute and, in the allocation that was widely followed, put most new compute into $N$. Hoffmann et al. (Chinchilla, 2022) refit the allocation and found that, for a compute-optimal model, tokens and parameters should grow together. The rule of thumb that came out of that fit is on the order of **20 tokens per parameter**. A 10 billion parameter model wants about 200 billion tokens before extra parameters are the right purchase.

Compute-optimal is not the same as inference-optimal. If the model will be served for a year, a 70 billion parameter checkpoint costs more per token than a 7 billion one even when both were trained well. The later recipe, visible in the Llama generation of reports, is to pick a size you can serve and train it on far more than 20 tokens per parameter. You are buying a lower loss at a serving size you already chose. You are not claiming to sit on the Chinchilla frontier.

## 3. Worked Numerical Example

Hold the FLOP budget fixed and compare two allocations.

$$C = 6 \times (10 \times 10^9) \times (200 \times 10^9) = 1.2 \times 10^{22}$$

$$C = 6 \times (40 \times 10^9) \times (50 \times 10^9) = 1.2 \times 10^{22}$$

Same $1.2 \times 10^{22}$ FLOPs. The first model sees 20 tokens per parameter. The second sees 1.25. Kaplan-era instinct spent the budget on the 40 billion parameter model. Chinchilla says the 10 billion parameter model, having read four times as much text per parameter, is the better use of that budget if you are free to choose $N$.

Now change the question. Suppose you must serve a model and the 10 billion parameter model is the largest that meets latency. Chinchilla's 200 billion tokens are a floor, not a ceiling. Training it on 2 trillion tokens is 200 tokens per parameter, ten times the compute-optimal ratio, and it can still be the right call because every extra point of loss is paid back on each request. The training bill goes up by about $10\times$. The serving bill does not.

## 4. Minimal Code Pattern

```python
def training_flops(n_params: float, n_tokens: float) -> float:
    """Kaplan/Chinchilla approximation: forward plus backward is about 6ND."""
    return 6.0 * n_params * n_tokens


def tokens_per_param(n_params: float, n_tokens: float) -> float:
    return n_tokens / n_params


small = training_flops(10e9, 200e9)
wide = training_flops(40e9, 50e9)
print(small == wide)
print(round(tokens_per_param(10e9, 200e9), 1))
print(round(tokens_per_param(10e9, 2e12), 1))
```

The prints are `True`, `20.0`, and `200.0`. The first number is the Chinchilla-shaped budget. The third is an overtrained serving-sized model on the same parameter count. Both are legitimate. They answer different constraints.

## 5. Failure Modes, Tradeoffs & Production Reality

| Failure mode | Symptom | Root cause | Fix |
|---|---|---|---|
| Undertrained giant | A larger model loses to a smaller one at the same cost | Parameters grew faster than tokens | Reallocate toward $D$ until you are near ~20 tokens per parameter, or admit you are not compute-optimal |
| Chinchilla literalism | You stop at 20 tokens per parameter and the small model you serve is still hungry | Compute-optimal ignores lifetime inference cost | Overtrain the size you will actually deploy |
| Few-shot as a product | Demos in the prompt help one call and blow the context on the next | In-context examples are tokens you pay for every request | Fine-tune or cache a system behavior once it is stable |
| Base model in production | Completions look like the web, including more questions and more spam | No post-training has retargeted the distribution | Instruction tuning and preference tuning, next lessons |
| Contaminated scaling chart | The loss or the benchmark improves because the eval leaked | Web data contains the test | Decontaminate, and keep a private holdout. See [pretraining data](../04-pretraining-alignment-and-reasoning/01-pretraining-pipeline-and-data.md) |

**What breaks first when someone quotes a scaling law in a design review:** they treat $C \approx 6ND$ as a license to double the cluster without saying whether $N$ or $D$ moves. The law is an allocation, not a slogan.

## 6. Interview Angles

### Q1 (Easy): What did GPT-3 change about training, if the loss was the same as GPT-2?

**Answer:** The objective did not change. The scale did, and with it the interface. A few examples in the context were enough to steer a frozen model, so the default transfer method stopped being "collect a labeled set and fine-tune." That is a change in how you use the checkpoint, earned by a change in how large a next-token model you were willing to train.

**Cross-questions to expect:**

- *Then why isn't a base GPT-3 checkpoint a chatbot?* Because the web is not a chat transcript. The model continues the genre you prompt it with.

**Trap:** Saying GPT-3 was "trained to follow instructions." It was trained to continue documents. Instruction following is the next lesson.

### Q2 (Medium): You have a fixed GPU-month budget. Do you train a bigger model or read more tokens?

**Answer:** If you may choose the serving size later, move both $N$ and $D$ and stay near the Chinchilla ratio, on the order of 20 tokens per parameter. If serving size is already capped, spend the budget on tokens for that $N$, even past 20 per parameter. Quote $C \approx 6ND$ and show the two allocations have the same FLOPs before you claim one is "more compute."

**Cross-questions to expect:**

- *Why did people over-scale parameters before 2022?* The earlier fit rewarded parameter count more heavily. Chinchilla refit the tradeoff on runs that were actually trained long enough to see the data term.

**Trap:** Calling every small model that read a lot of text "Chinchilla-optimal." Overtraining is a different, often correct, decision.

### Q3 (Hard): In-context learning looks like fine-tuning. Why do we still fine-tune?

**Answer:** A prompt conditions one forward pass. It does not change the weights, it consumes context, and it is a weak way to install a format you want on every request. Fine-tuning, and later preference training, move probability mass so the format happens even when the prompt is short. GPT-3 made fine-tuning optional for many tasks. It did not make the base distribution a good user interface.

**Cross-questions to expect:**

- *Where do the FLOPs of a few-shot prompt show up?* In prefill, on every request, proportional to the number of demonstration tokens.

**Trap:** Describing in-context learning as gradient descent on the examples. There is no weight update. Whatever computation happens is inside the frozen forward pass.

## 7. Takeaways & Connections

- GPT-3 kept the causal loss and changed the product: one base model, many tasks, examples in the prompt.
- $C \approx 6ND$ is how you compare two training plans. Chinchilla allocates that budget near 20 tokens per parameter. Serving concerns push you to overtrain a smaller $N$.
- A base model is still not an assistant. Next: [instruction tuning and RLHF](03-instruction-tuning-and-rlhf.md).
- The fuller stability and scaling treatment is [scaling laws and training stability](../04-pretraining-alignment-and-reasoning/02-scaling-laws-and-training-stability.md).
