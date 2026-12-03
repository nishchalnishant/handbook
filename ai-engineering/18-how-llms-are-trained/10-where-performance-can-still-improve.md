---
module: "18 — How LLMs Are Trained"
topic: "Where Model Performance Can Still Improve"
subtopic: "Existing fixes, alternative options, and open research fronts"
prerequisites:
  - "18-how-llms-are-trained/06-the-training-stack-through-2026.md"
  - "18-how-llms-are-trained/09-attention-moe-and-hybrid-blocks.md"
difficulty: advanced
tags:
  - research
  - data-curation
  - long-context
  - preference-tuning
  - reasoning
  - test-time-compute
status: unread
---

# Where Model Performance Can Still Improve

```mermaid
flowchart TD
    SYM["A measured failure"] --> Q1{"Is the knowledge missing<br/>or the behavior?"}
    Q1 -->|"Missing from the corpus"| DATA["Data and mid-train"]
    Q1 -->|"Behavior on a known skill"| POST["SFT, preference, or RL"]
    POST --> Q2{"Can a program grade it?"}
    Q2 -->|"Yes"| RL["Reasoning RL<br/>or best-of-N"]
    Q2 -->|"No"| PREF["Preference data<br/>or a rubric judge"]
    SYM --> Q3{"Is the context the problem?"}
    Q3 -->|"Needle in a long prompt"| CTX["RoPE continuation, sparse attention,<br/>or RAG"]
    SYM --> Q4{"Is serving the limit?"}
    Q4 -->|"Yes"| COST["Distill, GQA or MLA, quantize"]
```

## 1. The Problem & Intuition

The stack in the earlier lessons is good enough that "train a bigger model" is usually the wrong next experiment. A coding assistant that fails hard bugs, a contract tool that misses a clause at token 80,000, and a chat model that agrees with a false premise are three different shortages. Each one already has a default fix that ships, and a short list of alternatives that are still research because they are not yet the default.

Use this page in two directions. If you have a failure in hand, start from the existing solution and only leave it when you can say which assumption it violates. If you are looking for a research problem, start from the column that is still open: the place where the existing solution is known to be a proxy, a cache, or a compromise.

## 2. First-Principles Mechanics & Math

Performance moves when you change the tokens, the block, the reward, or the amount of compute at answer time. Those are not interchangeable. A new attention variant does not teach a fact that was never in the data. A preference pair does not check a proof.

### 2.1 Pretraining data

The existing solution is the 2024 data stack. Drop most of the raw web with heuristics, a quality classifier, and deduplication, then anneal the last slice of training onto code, math, and cleaner text. That is [lesson 04](04-open-recipes-dpo-and-data-quality.md) and the filter math in [pretraining data](../04-pretraining-alignment-and-reasoning/01-pretraining-pipeline-and-data.md).

| Option | What it buys | Why it is not yet the whole answer |
|---|---|---|
| More unique tokens, one epoch | Less memorization of duplicates | Public text is finite. Past a point you are rereading the web in a different scrape |
| Several epochs on a smaller clean set | Dense signal from books, code, and papers | Repeats increase memorization. You have to decide what is allowed to be seen more than once |
| Synthetic textbooks and rewritten web | A teacher model turns messy text into worked examples | The student inherits the teacher's errors, and the mix can collapse toward one style |
| Selecting tokens or documents by how much they would change the weights | Skip tokens the model already predicts | Selection itself costs a forward pass. Cheap proxies (perplexity, classifiers) are what people can run on trillions of tokens |

The open problem is a selector that beats a strong educational classifier at web scale without costing as much as training. Until that exists, the practical move is mix weights and annealing, not a new loss.

### 2.2 Architecture, memory, and context length

The existing solution for decode memory is grouped-query attention, or latent attention if you need a smaller cache than GQA. The existing solution for "the prompt is longer than training" is continued pretraining with a rescaled RoPE, not a hope that sinusoids extrapolate. The existing solution for "this document is huge and mostly irrelevant" is often retrieval, not a longer window. Cache math is in [lesson 09](09-attention-moe-and-hybrid-blocks.md).

| Option | Existing use | Open question |
|---|---|---|
| GQA or MQA | Default KV reduction | How few KV heads you can keep before copy and retrieval tasks drop |
| MLA | Cache stores a latent, heads are rebuilt | Kernel and quality trade against a well-tuned GQA model |
| Sliding window plus a few global layers | Cheap long prompts | Which facts must hit a global layer or they disappear |
| MoE on the FFN | More total parameters, fewer active FLOPs | Routing that does not collapse, and a memory budget that can hold idle experts |
| SSM or hybrid layers | Throughput when a full cache cannot exist | What the fixed state is allowed to forget |
| Retrieval instead of context | The model reads a short, selected packet | When the answer really does depend on the whole document |

Do not start a new architecture because a benchmark context grew. Compute the cache at the batch you will serve. If it fits, spend the research budget on data or reward. If it does not, GQA, MLA, or retrieval are the options already on the table.

### 2.3 Preference training

The existing solution for tone, helpfulness, and refusal is supervised fine-tuning on demonstrations, then an offline preference loss such as DPO on a fixed set of pairs. Human raters, or a model judging in their place, supply the pairs. The leash to a reference policy is what keeps the update from drifting into nonsense. Details are in [preference tuning](../04-pretraining-alignment-and-reasoning/04-preference-tuning-rlhf-dpo-and-variants.md).

| Option | When it is the right tool | Where it breaks |
|---|---|---|
| More SFT | You have a format or a skill to imitate | The model copies the demonstrator, including mistakes, and never ranks two fluent answers |
| Offline DPO and its cousins (IPO, KTO, ORPO, SimPO) | The pairs already exist and the policy that wrote them is close to today's policy | Failures the current model has invented are not in the dataset |
| Iterated DPO or online RLHF | You can label new samples from the current policy | You pay for sampling and labeling every round. A stale reward model gets hacked |
| RLAIF or a written constitution | Human labels do not scale and the rule can be written down | The judge shares the policy's blind spots |
| Rubric judges on open-ended answers | There is no unit test | The rubric is a proxy. The policy will flatter it |

The research front is on-policy preference data that stays cheaper than a full reward-model-plus-PPO stack, and judges that do not share the policy's errors. If your labels are static and your failures are new, more DPO epochs on the old pairs will not show those failures.

### 2.4 Reasoning and test-time compute

The existing solution on math and code is a verifier plus a group-relative update, then distillation of the traces. If you cannot retrain, the existing solution is to sample several answers and keep the one the same verifier accepts. Prompting the model to "think step by step" is the weak form of this. It spends tokens in a pattern the model already has. It does not install the search. See [lesson 05](05-reasoning-rl-and-distillation.md).

| Option | What you pay | What you get |
|---|---|---|
| Outcome reward (the final answer or the tests) | A checker, and several samples per question | Search that can be gamed if the checker only reads the last line |
| Process reward on intermediate steps | Labels on steps, which are expensive | A denser training signal, and a grader you can use to prune a search tree |
| Best-of-N or majority vote at inference | N times the decode cost, no weight update | Higher accuracy only while a verifier or a vote can reject the bad samples |
| Tree search guided by a process model | Still more inference compute | Useful when one long trace is a weak way to explore |
| Distillation of verified traces | One supervised pass on a smaller model | The student's style of reasoning, not the ability to out-search the teacher |

The open problems are verifiers for tasks that are not math or unit tests, and process labels that are cheaper than "a person checks every step." A rubric model on an essay is not a verifier. Treat it as preference training.

### 2.5 Factuality

The existing solution is to stop asking the weights to be the database. Retrieve, quote, and score the answer against the quotes. Alignment can make the model more willing to abstain. It does not insert a fact that was never stored. Retrieval design is [RAG systems](../07-rag-systems/README.md). Hallucination checks are [hallucination detection](../14-safety-security-and-governance/03-hallucination-detection-and-mitigation.md).

| Option | Use it when | Do not use it when |
|---|---|---|
| RAG or a tool call | The fact lives in a document or an API you can read at request time | The failure is reasoning over facts the model already has |
| Preference for abstention | A wrong answer is more expensive than no answer | You still need a calibrated score, not a blanket refusal |
| Training on citations | You can check that the citation supports the sentence | The model learns the shape of a citation and points it at the wrong passage |
| A confidence head or a second-pass critic | You can label "supported" versus "not" on a held-out set | The critic is the same model, asked to grade itself, with no external text |

### 2.6 The same quality at a lower serving cost

The existing solution is to overtrain a smaller dense model, distill a large reasoner into it, and quantize the checkpoint you serve. Grouped-query attention is the architectural half of that decision. Speculative decoding and quantization are serving techniques on top of a model you already trained. They are in [inference serving](../11-inference-serving-and-ai-infra/README.md).

Research that is still moving here is quantization-aware training that does not wait until after the run, distillation that transfers the search and not only the tone, and expert routing whose idle experts you can actually place on the hardware you have.

## 3. Worked Numerical Example

A coding eval is verifiable. Pass@1 is $0.40$, and you are willing to pretend for a moment that samples are independent. The chance that $k$ samples are all wrong is $0.6^k$, so

$$\mathrm{pass@}k = 1 - (1 - 0.40)^k$$

For $k = 4$, $0.6^4 = 0.1296$ and pass@4 is $0.870$. For $k = 8$, $0.6^8 \approx 0.0168$ and pass@8 is $0.983$. Eight independent draws turn a weak model into a strong one if, and only if, something can throw away the seven failures. That something is the test suite. You did not retrain.

Independence is the optimistic case. Real samples from one model repeat the same bug, so the measured pass@8 is lower. The calculation is still the right comparison. Best-of-8 costs about eight decode bills and zero training. A reasoning-RL run costs a cluster for days and, if it works, raises pass@1 so you can stop paying for eight samples. Pick best-of-N when you have a checker and a latency budget. Pick RL when the checker exists and the product cannot afford the samples. Pick neither when the task is an essay: there is nothing to reject the bad draws with.

If the bug is "the model never saw this repository," neither number matters. Retrieve the file. That failure is not a pass@k problem.

## 4. Minimal Code Pattern

```python
def pass_at_k(pass_at_1: float, k: int) -> float:
    """Optimistic pass@k if samples fail independently."""
    if not 0.0 <= pass_at_1 <= 1.0:
        raise ValueError("pass_at_1 must be a probability")
    return 1.0 - (1.0 - pass_at_1) ** k


def options_for(failure: str) -> tuple[str, tuple[str, ...]]:
    """Existing default first, then the alternatives still worth trying."""
    catalog = {
        "missing_fact": (
            "Retrieve or call a tool. Do not expect RLHF to insert the fact.",
            (
                "Cleaner pretraining or a mid-train on that domain",
                "Citation checking against the retrieved text",
            ),
        ),
        "wrong_but_verifiable": (
            "Grade with tests or an exact answer. Sample N and keep a pass, or run RL on the grader.",
            (
                "Process rewards if you can label steps",
                "Distill the verified traces into a smaller model",
            ),
        ),
        "tone_or_refusal": (
            "SFT for format, then offline preferences. Refresh pairs if the policy has moved.",
            (
                "Online RLHF",
                "A written constitution only if a human audit stays in the loop",
            ),
        ),
        "long_context": (
            "Continued pretraining at the target length, or retrieve a short packet instead.",
            (
                "Grouped-query or latent attention so the cache fits",
                "Local layers plus a few global layers",
            ),
        ),
    }
    if failure not in catalog:
        raise KeyError(failure)
    return catalog[failure]


print(round(pass_at_k(0.40, 4), 3))
print(round(pass_at_k(0.40, 8), 3))
print(options_for("wrong_but_verifiable")[0])
```

The pass rates print `0.870` and `0.983`. The last line is the default for a verifiable failure: grade it, then either search at inference or train against the grader. The tuple of alternatives is what you open only after that default is in place and still short of the product bar.

## 5. Failure Modes, Tradeoffs & Production Reality

| Failure mode | Symptom | Root cause | Fix |
|---|---|---|---|
| Research on the wrong row | A new router ships and the factual errors remain | The fact was never in the data, or the reward cannot see it | Name the shortage before the paper. Data, cache, preference, or verifier |
| Best-of-N without a grader | Eight answers, and a human still has to pick | The independence formula needs a rejector | Add a checker, or do not multiply decode cost |
| Rubric judge called a verifier | The model scores well and the user task is wrong | The judge and the policy share a blind spot | Keep a programmatic check, or a human slice the judge never trains on |
| Longer context by default | Latency and the middle of the prompt both get worse | Most tokens were irrelevant | Retrieve. Extend the window only for tasks that need the whole document |
| Synthetic data as the only data | Later models share one teacher's structure and one teacher's bugs | The selector and the generator were the same family | Cap the synthetic fraction. Keep raw human text in the mix |
| Distillation treated as a new search | The small model writes long traces and fails off-distribution | It imitated verified traces. It did not practice on failures | RL the small model only where it already sometimes succeeds |

**What breaks first when this list is used as a roadmap:** every item looks equally open, so a project starts at mixture-of-experts or process rewards because they sound like research. The existing solution is usually enough, and it is faster to measure. Leave it when you have a number that shows it is the bottleneck. Pass@1 of 0.4 with a working test suite is a reason to look at RL or best-of-N. Pass@1 of 0.4 with no test suite is a reason to build the test suite first.

## 6. Interview Angles

### Q1 (Easy): A chat model states a false policy from last year. What do you change first, and what are the other options?

**Answer:** Retrieve the current policy and require the answer to follow it. Preference training can make the model more cautious, and a mid-train on new documents can update the weights, but neither is the first move for a fact that changes. The options after retrieval are citation checking, an abstention preference when retrieval is empty, and only then a data refresh of the base model.

**Cross-questions to expect:**

- *Why not just RLHF the correct policy in?* Raters will reward the wording of the correction. Next quarter's policy is a new document. You would retrain forever.

**Trap:** Putting factuality, reasoning, and tone in one "alignment" bucket. They have different graders.

### Q2 (Medium): Pass@1 on a unit-test eval is 0.4. Compare best-of-8 with a reasoning-RL run. What has to be true for the arithmetic to apply?

**Answer:** Under independent failures, pass@8 is $1 - 0.6^8 \approx 0.983$. You get that only if a verifier rejects failures and the samples are not copies of one bug. Best-of-8 spends about eight times the decode cost and no training. RL spends training compute to raise pass@1, which is the right bill if the product cannot wait for eight samples. Neither helps if the tests are gameable or the repository was never shown to the model.

**Cross-questions to expect:**

- *What if you have no tests?* You do not have this lever. Process labels or preferences are a different, weaker grader. Say so before you quote pass@k.

**Trap:** Reporting pass@8 as if it were the single-sample quality of the deployed model.

### Q3 (Hard): Which of these fronts is actually open, as opposed to an engineering choice inside a known method?

**Answer:** Known methods include filtered pretraining, RoPE continuation, GQA, offline DPO, outcome RL on tests, distillation, and RAG. The open fronts are the places those methods are a proxy. Data selection that beats a classifier at trillion-token scale. KV compression that does not lose retrieval. Preference updates that see the current policy's new failures without a full PPO stack. Verifiers for tasks a program cannot check, without the verifier becoming another reward model to hack. A recurrent state that forgets less than attention for the lookups the product cannot stand to miss. A paper that only retunes mix weights or $\beta$ is not on that list. It is a run inside a row you already have.

**Cross-questions to expect:**

- *How do you decide your own next experiment?* Measure the failure. If a checker exists, try best-of-N before a new architecture. If the cache does not fit, change $n_{\mathrm{kv}}$ before you change the loss. If the fact is in a document, retrieve before you pretrain.

**Trap:** Collecting model names as the research agenda. The agenda is the column of problems the current default does not solve. Names in that column go stale. The shortage does not.

## 7. Takeaways & Connections

- Each shortage has a default: cleaner data and annealing, GQA or a longer RoPE continuation, SFT plus offline preferences, a verifier with best-of-N or RL, retrieval for fresh facts, distillation and quantization for cost.
- Leave the default when its assumption fails. Static pairs miss new failures. A final-answer checker misses a faked proof. A longer window is the wrong fix for a document you could have searched.
- Optimistic pass@4 at pass@1 of $0.40$ is about $0.87$, and pass@8 is about $0.98$, only while a grader can reject samples and the samples are not the same mistake repeated.
- The stages those defaults sit in: [the stack through 2026](06-the-training-stack-through-2026.md). The block: [cache, experts, and hybrids](09-attention-moe-and-hybrid-blocks.md).
- Equations and product detail: [pretraining data](../04-pretraining-alignment-and-reasoning/01-pretraining-pipeline-and-data.md), [preference tuning](../04-pretraining-alignment-and-reasoning/04-preference-tuning-rlhf-dpo-and-variants.md), [reasoning and test-time compute](../04-pretraining-alignment-and-reasoning/05-reasoning-models-and-test-time-compute.md), [RAG](../07-rag-systems/README.md), [serving](../11-inference-serving-and-ai-infra/README.md).
