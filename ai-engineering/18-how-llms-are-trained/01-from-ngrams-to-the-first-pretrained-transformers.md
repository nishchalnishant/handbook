---
module: "18 — How LLMs Are Trained"
topic: "From N-grams to the First Pretrained Transformers"
subtopic: "NNLM, word2vec, ELMo, GPT, BERT, GPT-2, T5"
prerequisites:
  - "02-transformer-and-nlp-foundations/03-self-attention-and-multi-head-attention.md"
difficulty: intermediate
tags:
  - history
  - ngram
  - bert
  - gpt
  - t5
  - masked-lm
status: unread
---

# From N-grams to the First Pretrained Transformers

```mermaid
flowchart LR
    N["N-gram counts"] --> NNLM["Fixed-window neural LM<br/>Bengio 2003"]
    NNLM --> EMB["Word vectors<br/>word2vec 2013"]
    EMB --> ELMO["BiLSTM language model<br/>ELMo 2018"]
    ELMO --> GPT["Causal pretrain, then fine-tune<br/>GPT 2018"]
    ELMO --> BERT["Masked LM<br/>BERT 2018"]
    GPT --> GPT2["Scale the causal LM<br/>GPT-2 2019"]
    BERT --> T5["Span corruption, text-to-text<br/>T5 2019"]
```

## 1. The Problem & Intuition

Every language model is trying to put a probability on the next piece of text. The methods before GPT-3 differ in how much of the past they can see, and in whether the training objective leaves you a model that can continue a document.

A bigram sees one previous word. A 2003 neural language model sees a fixed window of a few words and still has to softmax over the whole vocabulary. Word2vec learns a vector for each word and then stops; it is not a generator. BERT learns a powerful encoder by filling in masked tokens, then also stops short of writing the next paragraph. GPT trains a left-to-right transformer and discovers that the same model, after a small supervised fine-tune, can do several tasks. GPT-2 shows that if you scale that causal objective, some tasks fall out with no fine-tune at all.

The improvement at each step is the same shape: remove a limitation that was wasting the training signal. The limitation that remains, all the way through 2019, is that none of these models reliably follow an instruction they were not trained on as a task.

## 2. First-Principles Mechanics & Math

### 2.1 Counting, then a fixed window

An n-gram estimates

$$P(x_t \mid x_{t-n+1}, \ldots, x_{t-1}) = \frac{\mathrm{count}(x_{t-n+1:t})}{\mathrm{count}(x_{t-n+1:t-1})}$$

with some smoothing so unseen tuples are not probability zero. The table grows with vocabulary to the power $n$, so practical n-grams stay at $n = 3$ to $5$. Anything earlier than that window is invisible. "The cat that I saw yesterday sat" is not a fact a 3-gram can use when it predicts "sat."

Bengio's neural language model (2003) replaces the count table with a shared embedding and a small feedforward net on a fixed window. The probability of a word can now be similar to the probability of a word it never sat next to, because their vectors are close. The window is still fixed, and the softmax is still over the whole vocabulary, so this does not yet train on the web.

Word2vec (2013) throws away the generator. Skip-gram predicts nearby words from a center word. You keep the vectors. That is a representation result, not a language model you can sample from.

### 2.2 Pretrain a whole network, then two incompatible objectives

ELMo (2018) trains a deep bidirectional LSTM as a language model and hands the hidden states to downstream models as features. The LSTM is slow to scale, and the downstream model is still trained separately.

Two 2018 transformer papers split the objective:

| Model | Objective | What you can do after training | What you cannot do |
|---|---|---|---|
| GPT | Causal next token, then supervised fine-tune per task | Continue text; adapt with a labeled set | See future tokens; follow a free-form instruction it was not fine-tuned for |
| BERT | Masked language modeling, plus next-sentence prediction | Fill a blank; classify with a fine-tune | Sample a paragraph left to right |

Causal loss, which every later generative model keeps, is

$$\mathcal{L}_{\mathrm{LM}} = -\frac{1}{T}\sum_{t=1}^{T}\log P_\theta(x_t \mid x_{<t})$$

BERT's masked loss only trains the positions that were hidden, typically about 15% of tokens. That is a strong encoder objective and a poor generator: at sampling time there is no mask, and the model was never asked to produce the next token in order.

GPT-2 (2019) keeps GPT's objective, trains longer, and shows zero-shot task attempts by writing the task as text. T5 (2019) corrupts spans and trains an encoder-decoder to reconstruct them, phrasing every task as text-to-text. Span corruption is still not the product objective that won. The product that won is the causal decoder, because one sampling loop serves every task.

RoBERTa's later ablation is the cautionary note inside this era: BERT's next-sentence prediction task was not pulling its weight. A clever auxiliary loss is not automatically signal.

## 3. Worked Numerical Example

Take the bigram table for the context `"cat"`: `"sat"` was seen 4 times and `"ran"` once. The maximum-likelihood estimate is

$$P(\text{sat}\mid\text{cat}) = \frac{4}{5} = 0.8, \qquad \log P = \log 0.8 \approx -0.223$$

A 1-word window assigns that probability whether the sentence is "the cat sat" or "the cat that the dog chased sat." Both histories collapse to the same condition. A causal transformer does not collapse them: the hidden state at the prediction position is a function of every earlier token, so the relative clause can change the distribution. That is the entire content of moving from n-grams to GPT. The loss is still next-token cross-entropy. The conditioner got longer.

Add-one smoothing, which is only a toy, would have said $(4+1)/(5+1) = 0.833$. Smoothing changes the number. It does not restore the relative clause.

## 4. Minimal Code Pattern

```python
import math


def bigram_logprob(counts: dict[str, dict[str, int]], context: str, token: str) -> float:
    """Maximum-likelihood bigram. Unseen tokens are impossible, not merely rare."""
    ctx = counts.get(context, {})
    total = sum(ctx.values())
    if total == 0 or token not in ctx:
        return float("-inf")
    return math.log(ctx[token] / total)


table = {"cat": {"sat": 4, "ran": 1}}
print(round(bigram_logprob(table, "cat", "sat"), 3))
print(bigram_logprob(table, "cat", "slept"))
```

The print is `-0.223` and then `-inf`. A neural model with shared embeddings would have given `"slept"` a small but finite probability because of words it has seen in similar contexts. That finite probability is what made the 2003 model worth training.

## 5. Failure Modes, Tradeoffs & Production Reality

| Failure mode | Symptom | Root cause | What replaced it |
|---|---|---|---|
| Fixed window | The model ignores a clause five words back | N-gram or feedforward window cannot address arbitrary distance | Causal self-attention |
| Embedding-only training | Great features, no generation | word2vec never defines $P(\text{next token}\mid\text{past})$ | A language-model loss |
| Masked LM as the product | Strong classifier, cannot stream an answer | Loss is only on masked positions, and sampling has no masks | Causal decoder (GPT-2 and after) |
| Next-sentence prediction | Extra objective, little gain | The task was too easy and weakly related to token prediction | Dropped (RoBERTa-style ablations) |
| One fine-tune per task | A new labeled set for every product feature | GPT and BERT transfer by gradient steps, not by a prompt | GPT-3 in-context learning, next lesson |

**What breaks first if you ship a 2019 checkpoint as an assistant:** you write "Summarize this ticket" and the model continues with another instruction, or with the next line of a web page that looked like your prompt. The base objective has no notion of a user. That failure is not fixed by a bigger BERT.

## 6. Interview Angles

### Q1 (Easy): Why did GPT survive and BERT's objective did not, if BERT was better at classification?

**Answer:** Classification was the 2018 leaderboard. The product people actually sample from is a left-to-right continuation. Causal training gives you that sampler for free. A masked encoder needs a separate decoder, or a fine-tune, before it can write. Once one model had to serve many tasks, the causal decoder was the one you could prompt.

**Cross-questions to expect:**

- *Does that mean masked modeling is useless now?* No. It remains a strong encoder objective for embeddings and rerankers. It is the wrong generator.

**Trap:** Saying "attention replaced recurrence, so BERT and GPT are the same model." The attention block can be shared. The loss and the mask are not.

### Q2 (Medium): A bigram and GPT-2 optimize the same kind of conditional probability. What did the transformer actually buy?

**Answer:** A conditioner that is a learned function of the entire prefix, with cost that grows with sequence length rather than with vocabulary to the power $n$. The loss

$$\mathcal{L} = -\sum_t \log P(x_t \mid x_{<t})$$

is the n-gram loss with the count table deleted. Capacity moves into $\theta$. That is why scaling the transformer later worked and scaling a 10-gram table did not.

**Cross-questions to expect:**

- *Why not a bidirectional LSTM, which also sees more context?* It sees it, but it is slow to train at web scale, and a bidirectional model is awkward to sample from left to right.

**Trap:** Claiming the transformer "understands" because the loss went down. The loss going down means the prefix predicts the corpus, including its errors.

### Q3 (Hard): T5's span corruption and GPT-2's next token are both self-supervised. Why did labs standardize on next token?

**Answer:** Span corruption trains an encoder-decoder to repair a hole. Next token trains a decoder to continue. Continuation is the interface: chat, code, and tool calls are all "given this prefix, write the next tokens." An encoder-decoder can be made to do that, and T5 did, but you then maintain two stacks and a task prefix convention. The causal decoder has one stack and one inference loop. Standardization followed the simpler sampling story, not a proof that span corruption cannot represent the same function.

**Cross-questions to expect:**

- *Where do span-style objectives still show up?* As ablations, as some embedding training, and as occasional auxiliary losses. They are not the outer pretraining loop of a modern chat model.

**Trap:** Treating "self-supervised" as if it named one loss. The mask is the design.

## 7. Takeaways & Connections

- From 2003 to 2019 the loss stayed "predict missing or next text." The conditioner, the mask, and the scale changed.
- Causal next-token training is the line that continues. Masked BERT is an encoder detour you still meet in retrieval.
- None of these models are assistants yet. The next break is [GPT-3, scaling laws, and the base-model recipe](02-gpt3-scaling-laws-and-the-base-model.md).
- The modern form of the same loss, including packing and data filters, is [pretraining pipeline and data](../04-pretraining-alignment-and-reasoning/01-pretraining-pipeline-and-data.md).
- Attention itself is [self-attention and multi-head attention](../02-transformer-and-nlp-foundations/03-self-attention-and-multi-head-attention.md).
