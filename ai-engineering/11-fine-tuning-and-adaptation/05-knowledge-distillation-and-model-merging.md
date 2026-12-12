---
module: "11 — Fine-Tuning & Adaptation"
topic: "Knowledge Distillation & Model Merging"
subtopic: "White-Box Logit KL vs Black-Box Distillation, SLERP, Task Arithmetic, TIES, DARE & Frankenmerging"
prerequisites:
  - "10-pretraining-alignment-and-reasoning/03-sft-and-instruction-tuning.md"
  - "11-fine-tuning-and-adaptation/03-lora-qlora-and-peft-mechanics.md"
difficulty: advanced
tags:
  - knowledge-distillation
  - model-merging
  - slerp
  - task-arithmetic
  - ties
  - dare
  - frankenmerging
status: unread
---

# Knowledge Distillation & Model Merging

```mermaid
flowchart TD
    subgraph KD["Knowledge Distillation (Compress Big -> Small)"]
        T["Frontier Teacher Model"] -->|"White-Box (Same Tokenizer)"| LOG["Soft Logits p_T^T<br/>(Forward or Reverse KL + T^2)"]
        T -->|"Black-Box (API / Traces)"| SEQ["Filtered Output & <think> Traces<br/>(Student SFT)"]
        LOG & SEQ --> STU["Fast Small Student (1B - 8B)"]
    end
    subgraph MM["Model Merging (Combine Specialists, Zero Retraining)"]
        B["Shared Pretrained Base theta_base"] --> M1["Specialist 1 (Math)"] & M2["Specialist 2 (Code)"]
        M1 & M2 --> TV["Task Vectors tau_i = theta_i - theta_base"]
        TV --> DARE["DARE: Random Drop (p=0.6-0.9)<br/>+ Rescale 1/(1-p)"]
        DARE --> TIES["TIES: Trim Noise -> Elect Sign -> Merge"]
        TIES --> MRG["Merged Multi-Skill Model"]
    end
```

## 1. The Problem & Intuition

Two recurring production bottlenecks motivate distillation and merging:

1. **Cost & latency compression:** A 70B or frontier proprietary model nails your domain task at 96% accuracy, but costs $\$0.01$/request and takes $2.5\text{ s}$ TTFT—unusable at 50M requests/month or $300\text{ ms}$ SLAs. Training a small 3B–8B model from scratch on hard labels hits a steep data-efficiency ceiling. **Knowledge distillation** transfers the teacher's richer uncertainty ("dark knowledge") or step-by-step reasoning traces into a fast small student.
2. **Multi-skill composition without retraining:** You separately fine-tuned three models from `Llama-3-8B-Base`—one for SQL, one for Python, one for tone/safety. Running three separate 8B deployments triples GPU cost, while launching a joint multi-task retraining run is slow and risks forgetting. **Model merging** exploits the fact that fine-tunes from a shared pretrained base sit inside the same flat loss basin, enabling direct arithmetic in weight space to combine skills with zero extra gradient steps.

---

## 2. First-Principles Mechanics & Math

### 2.1 White-Box Logit Distillation vs. Black-Box Sequence Distillation

1. **White-Box Logit Distillation (requires open teacher weights + matching tokenizer):**
   A teacher trained on next-token prediction assigns non-zero probability to semantically related alternatives (e.g., `"Postgres": 0.65, "PostgreSQL": 0.25, "MySQL": 0.05`)—carrying far richer gradient structure than a one-hot hard label `[1, 0, 0]`. Using temperature $T > 1$ softens logits $z_v$ to expose these small off-target probabilities:
   $$p^T(v \mid x_{<t}) = \frac{\exp(z_v / T)}{\sum_{v' \in \mathcal{V}} \exp(z_{v'} / T)}$$
   The standard distillation loss mixes hard ground-truth cross-entropy with $T^2$-scaled KL divergence:
   $$\mathcal{L}_{\text{KD}}(\theta) = (1 - \alpha)\,\mathcal{L}_{\text{CE}}\!\big(y, p_S^1\big) + \alpha \, T^2 \, D_{\text{KL}}\!\big(p_T^T \,\|\, p_S^T\big)$$
   **Why the $T^2$ multiplier?** Differentiating $\text{softmax}(z_S / T)$ introduces a $1/T$ factor inside both probabilities and logits, scaling gradients by $1/T^2$. Multiplying KL by $T^2$ keeps gradient magnitudes invariant as temperature $T$ changes!
   - **Forward KL ($D_{\text{KL}}(p_T \| p_S)$):** *Mode-covering*—penalizes the student wherever $p_T > 0$ and $p_S \approx 0$. Can force a tiny student to smear mass between incompatible teacher modes.
   - **Reverse KL ($D_{\text{KL}}(p_S \| p_T)$):** *Mode-seeking* (used in MiniLLM / Generalized KD)—penalizes the student heavily for placing mass where $p_T \approx 0$, letting smaller students lock cleanly onto high-confidence teacher modes without hallucinating spread-out tails.
2. **Black-Box Output / Sequence Distillation (works with any API teacher & cross-family tokenizers):**
   Generate verified outputs or `<think>...</think>` reasoning traces from the teacher, filter by execution/judge, and run standard SFT on the student. **Practical rule:** check teacher API Terms of Service before distilling commercial models into competing models.

### 2.2 Weight Averaging, Model Soup & SLERP

Fine-tuned checkpoints sharing the same pretrained initialization often obey **linear mode connectivity**—their linear interpolation stays inside a shared low-loss basin:
- **Linear Weight Averaging / Model Soup:** $\theta_{\text{merge}} = \sum_{i=1}^K w_i \theta_i$ ($\sum w_i = 1$). **Uniform soup** averages all hyperparameter sweep checkpoints; **greedy soup** adds checkpoints one-by-one sorted by validation score, keeping only additions that improve held-out validation accuracy.
- **SLERP (Spherical Linear Interpolation):** Linear interpolation of orthogonal weight vectors shrinks vector norm ($\|\frac{1}{2}(u+v)\| = \frac{1}{\sqrt{2}} \approx 0.707$ for orthogonal unit vectors), shrinking internal layer activations. SLERP interpolates along the shortest hypersphere arc for two models, preserving norm identically:
  $$\text{SLERP}(\theta_0, \theta_1, t) = \frac{\sin\big((1-t)\Omega\big)}{\sin \Omega}\theta_0 + \frac{\sin(t\Omega)}{\sin \Omega}\theta_1, \qquad \Omega = \arccos\!\left(\frac{\theta_0 \cdot \theta_1}{\|\theta_0\|_2 \|\theta_1\|_2}\right)$$
  *(Limitation: defined only for 2 models at a time; combining $\ge 3$ requires sequential order-dependent merges.)*

### 2.3 Task Arithmetic, TIES & DARE Merging

Instead of blending raw weights, **Task Arithmetic** (Ilharco et al., 2023) isolates what fine-tuning actually changed via the **task vector**:

$$\tau_i = \theta_i - \theta_{\text{base}}, \qquad \theta_{\text{new}} = \theta_{\text{base}} + \sum_{i=1}^K \lambda_i \tau_i$$

(Negating $-\lambda \tau_{\text{toxic}}$ can even unlearn undesirable traits, while typical $\lambda \in [0.3, 1.0]$ avoids overriding general priors.)

**Why naive Task Arithmetic breaks:** Fine-tuning introduces lots of low-magnitude parameter noise, and when task $A$ increases a parameter ($+0.4$) while task $B$ decreases it ($-0.3$), summing cancels both signals (**sign conflict**).

**TIES Merging** (Yadav et al., 2023 — **T**r**I**m, **E**lect sign, di**S**card/merge) resolves interference in 3 steps per parameter $p$:
1. **Trim:** Zero out the smallest-magnitude $(1-k)\%$ entries of each $\tau_i$ (e.g., keep only top 20–50% weights by $|\tau_{i,p}|$).
2. **Elect Sign:** Take majority/magnitude-weighted aggregate sign across models: $\gamma_p = \text{sgn}\!\big(\sum_{i=1}^K \tau_{i,p}\big)$.
3. **Disjoint Merge:** Keep only parameters matching elected sign $\gamma_p$ and average those surviving non-zero values:
   $$\tau_{\text{merged}, p} = \text{mean}\!\big\{\tau_{i,p} \;\big|\; \tau_{i,p} \ne 0 \text{ and } \text{sgn}(\tau_{i,p}) = \gamma_p\big\}, \qquad \theta_{\text{merged}} = \theta_{\text{base}} + \lambda \, \tau_{\text{merged}}$$

**DARE (Drop And REscale, Yu et al., 2024):** Observed that 60–90% of fine-tuning deltas $\tau_i$ are redundant. As a preprocessing step before Task Arithmetic or TIES, DARE applies weight-delta dropout with drop rate $p \in [0.6, 0.9]$ and rescales survivors so $\mathbb{E}[\tilde{\tau}_i] = \tau_i$:

$$m_{i,j} \sim \text{Bernoulli}(1 - p), \qquad \tilde{\tau}_{i,j} = \frac{m_{i,j} \cdot \tau_{i,j}}{1 - p}$$

Sparsifying each task vector dramatically lowers parameter overlap probability across $K$ models before merging.

### 2.4 Frankenmerging (Layer Passthrough)

Concatenates intact transformer layers from two same-dimension models (e.g., layers `0..15` of Model A + `16..31` of Model B, or repeating middle layers `16..23` twice to build a 40-layer model from 32-layer models). Because residual-stream hidden norms and KV coordinate bases can misalign at spliced boundaries, Frankenmerging frequently causes perplexity spikes unless lightly healed with a short post-merge SFT pass.

---

## 3. Worked Numerical Example

### Part A: White-Box Temperature Softening ($T=1$ vs. $T=3$)

Suppose the teacher produces logits $z = [5.0, 2.0, 1.0]$ over `[PostgreSQL, Postgres, MySQL]`:
- **At $T = 1$:** $\exp(z) = [148.41, 7.39, 2.72]$, sum $= 158.52 \implies p^1 = [0.936, 0.047, 0.017]$. Almost a hard one-hot target; relational similarity between `PostgreSQL` and `Postgres` is suppressed below $5\%$.
- **At $T = 3$:** $z/3 = [1.667, 0.667, 0.333]$, $\exp(z/3) = [5.294, 1.948, 1.396]$, sum $= 8.638$:
  $$p^3 = \left[\frac{5.294}{8.638},\, \frac{1.948}{8.638},\, \frac{1.396}{8.638}\right] = [0.613, 0.226, 0.162]$$
  Now the student receives rich gradient signal showing `Postgres` ($22.6\%$) and `MySQL` ($16.2\%$) are plausible semantic neighbors!

### Part B: TIES Merging Step-by-Step

Suppose $\theta_{\text{base}} = [1.00, 2.00, -1.00, 0.50]$, and 3 models fine-tuned from $\theta_{\text{base}}$ yield task vectors:
- $\tau_{\text{math}} = [+0.40, -0.02, -0.30, +0.20]$
- $\tau_{\text{code}} = [-0.10, +0.01, -0.25, +0.40]$
- $\tau_{\text{chat}} = [+0.20, +0.30, +0.05, -0.15]$

Apply **TIES** with trim threshold $|\tau| < 0.08 \to 0$ and $\lambda = 1.0$:
1. **Trim ($<0.08 \to 0$):**
   - $\tau_{\text{math}}' = [+0.40, \mathbf{0}, -0.30, +0.20]$
   - $\tau_{\text{code}}' = [-0.10, \mathbf{0}, -0.25, +0.40]$
   - $\tau_{\text{chat}}' = [+0.20, +0.30, \mathbf{0}, -0.15]$
2. **Elect Sign ($\text{sgn}(\sum \tau_i')$):**
   - Index 0: $+0.40 - 0.10 + 0.20 = +0.50 \implies \gamma_0 = +1$
   - Index 1: $0 + 0 + 0.30 = +0.30 \implies \gamma_1 = +1$
   - Index 2: $-0.30 - 0.25 + 0 = -0.55 \implies \gamma_2 = -1$
   - Index 3: $+0.20 + 0.40 - 0.15 = +0.45 \implies \gamma_3 = +1$
3. **Disjoint Mean (drop entries opposing $\gamma$ and zeros):**
   - Index 0: drop $-0.10$; average $\{+0.40, +0.20\} = +0.30$ (vs naive mean $+0.167$!)
   - Index 1: average $\{+0.30\} = +0.30$ (vs naive mean $+0.097$ diluted by tiny noise!)
   - Index 2: average $\{-0.30, -0.25\} = -0.275$ (vs naive mean $-0.167$)
   - Index 3: drop $-0.15$; average $\{+0.20, +0.40\} = +0.30$
4. **Result:** $\theta_{\text{merged}} = [1.30, 2.30, -1.275, 0.80]$. Both destructive sign cancellation and zero-noise dilution were avoided cleanly.

---

## 4. Minimal Code Pattern

```python
from __future__ import annotations

import torch
import torch.nn.functional as F


def logit_kd_loss(
    student_logits: torch.Tensor,  # [B, T, V]
    teacher_logits: torch.Tensor,  # [B, T, V] (requires identical tokenizer!)
    labels: torch.Tensor,          # [B, T] with -100 on masked prompt tokens
    temperature: float = 2.0,
    alpha: float = 0.5,
    reverse_kl: bool = False,
) -> torch.Tensor:
    """White-box KL distillation with T^2 gradient scaling and completion-only masking."""
    mask = (labels != -100).unsqueeze(-1)  # [B, T, 1]
    valid_tokens = mask.sum().clamp(min=1)

    ce_loss = F.cross_entropy(
        student_logits.view(-1, student_logits.size(-1)),
        labels.view(-1),
        ignore_index=-100,
    )

    s_log_p = F.log_softmax(student_logits / temperature, dim=-1)
    t_log_p = F.log_softmax(teacher_logits / temperature, dim=-1)
    if reverse_kl:
        # Mode-seeking D_KL(p_student || p_teacher)
        kl_elem = s_log_p.exp() * (s_log_p - t_log_p)
    else:
        # Mode-covering D_KL(p_teacher || p_student)
        kl_elem = t_log_p.exp() * (t_log_p - s_log_p)

    kl_loss = (kl_elem * mask).sum() / valid_tokens
    return (1.0 - alpha) * ce_loss + alpha * (temperature ** 2) * kl_loss


def _safe_quantile(tensor: torch.Tensor, q: float) -> torch.Tensor:
    """Exact quantile without PyTorch's 2^24 (16,777,216) element torch.quantile limit."""
    flat = tensor.flatten()
    n = flat.numel()
    if n == 0:
        return torch.tensor(0.0, dtype=tensor.dtype, device=tensor.device)
    if q <= 0.0:
        return flat.min()
    if q >= 1.0:
        return flat.max()
    k = max(1, min(n, int(round(q * (n - 1))) + 1))
    return flat.kthvalue(k).values


def dare_ties_merge(
    base_state: dict[str, torch.Tensor],
    finetuned_states: list[dict[str, torch.Tensor]],
    density: float = 0.5,     # Keep 50% of task deltas via DARE (drop_rate = 1 - density)
    trim_quantile: float = 0.2,
    lam: float = 1.0,
    seed: int = 42,
) -> dict[str, torch.Tensor]:
    """DARE sparsification + TIES (Trim, Elect Sign, Disjoint Merge) in pure PyTorch."""
    gen = torch.Generator().manual_seed(seed)
    merged: dict[str, torch.Tensor] = {}

    for key, base_w in base_state.items():
        if not base_w.is_floating_point():
            merged[key] = base_w.clone()
            continue

        deltas = []
        for st in finetuned_states:
            tau = (st[key] - base_w).float()
            # 1. DARE: Bernoulli dropout + 1/density unbiased rescale
            mask = torch.bernoulli(torch.full_like(tau, density), generator=gen)
            tau = (tau * mask) / density
            # 2. TIES Trim: zero bottom trim_quantile magnitudes (safe past 2^24 elements)
            if trim_quantile > 0.0 and tau.numel() > 1:
                thresh = _safe_quantile(tau.abs(), trim_quantile)
                tau = tau.masked_fill(tau.abs() < thresh, 0.0)
            deltas.append(tau)

        stacked = torch.stack(deltas, dim=0)         # [K, ...]
        elected_sign = torch.sign(stacked.sum(dim=0))
        agree = (torch.sign(stacked) == elected_sign) & (stacked != 0)
        counts = agree.sum(dim=0).clamp(min=1)
        disjoint_mean = (stacked * agree).sum(dim=0) / counts
        merged[key] = (base_w.float() + lam * disjoint_mean).to(base_w.dtype)

    return merged
```

*(In production, declarative libraries like **MergeKit** run lazy out-of-core DARE/TIES/SLERP merges over sharded 70B+ safetensors via YAML.)*

---

## 5. Failure Modes, Tradeoffs & Production Reality

| Failure Mode / Choice | What Breaks | Root Cause | Fix / Reality Check |
| :--- | :--- | :--- | :--- |
| **Merging different base models** | Output collapses to incoherent gibberish | Separate initializations lie in disjoint loss basins; midpoint crosses a massive loss barrier | Strictly require identical architecture, tokenizer, AND shared pretrained ancestor checkpoint |
| **White-box KD across different tokenizers** | Logit dimensions/token boundaries don't align (`Llama` 128k vs `Qwen` 151k) | KL over logits requires 1-to-1 vocabulary alignment | Use **black-box sequence/trace distillation**, or vocabulary-projection/optimal-transport alignment |
| **Distillation ceiling & error cloning** | Student replicates subtle teacher hallucinations | Student cannot exceed unverified teacher priors | Filter teacher rollouts with execution tests/RAG verification before training student |
| **Merging >4–5 models or $\lambda > 1.0$** | General instruction ability & safety drop | Cumulative interference and over-scaled task vectors overwhelm $\theta_{\text{base}}$ | Merge 2–4 specialists, tune $\lambda \in [0.4, 0.8]$, gate on general + safety evals |
| **Frankenmerging boundary shock** | Perplexity spikes on layer concatenation | Hidden-state scale/basis discontinuity between donor layer $i$ and base layer $i+1$ | Prefer TIES/DARE; if passthrough-merging, run brief healing SFT |
| **Enterprise SLA vs Merging** | Unpredictable edge-case regressions after weight arithmetic | No explicit joint loss guarantees task calibration | Enterprises usually prefer **multi-task SFT** or **multi-LoRA routing**; merging shines for fast open-weight iteration |

**What breaks first in production:** **Tokenizer mismatch and silent regression on non-target tasks.** Even merging two healthy Llama-3 fine-tunes can quietly damage refusal boundaries or tool-call JSON syntax unless gated by the full multi-axis eval suite.

---

## 6. Interview Angles

### Q1 (Easy): Compare white-box logit distillation with black-box output/reasoning distillation. When is each used, and why does temperature $T > 1$ help in logit KD?
**Answer:** **Black-box distillation** generates verified outputs (or `<think>` traces) from a frontier teacher API and trains the student via standard SFT cross-entropy—requiring zero access to teacher weights and working across different model families and tokenizers. **White-box logit distillation** aligns the student's full next-token probability distribution $p_S^T$ with the teacher's soft distribution $p_T^T$ via $T^2$-scaled KL divergence, requiring an open-weight teacher sharing the exact same tokenizer. Setting $T > 1$ flattens sharp peaks, exposing the teacher's "dark knowledge"—which alternative tokens are semantically plausible and where the teacher is uncertain—transferring far more information per training example.

**Cross-questions to expect:**
- *Can a distilled student ever beat its teacher?* -> Not via pure imitation alone; however, if you filter teacher rollouts through an external verifier (rejection sampling) or follow distillation with RLVR on the student, the student can surpass the raw unverified teacher on checkable domains.
- *Why multiply the KL loss by $T^2$?* -> Scaling logits by $1/T$ attenuates backprop gradients by $1/T^2$; multiplying by $T^2$ keeps KL and hard-label CE gradients balanced regardless of $T$.

**Trap:** Forgetting that white-box logit KD fails immediately if teacher and student have different vocabularies/tokenizers (e.g., distilling Llama-3 into Qwen-2.5).

---

### Q2 (Medium): Why does naive linear weight averaging work between two fine-tunes of `Llama-3-8B-Base`, fail completely between `Llama-3` and `Mistral`, and how does SLERP improve on linear averaging?
**Answer:** Models fine-tuned from the **exact same pretrained base** travel short distances inside a shared flat, roughly convex loss basin (**linear mode connectivity**), so their midpoint stays at low loss. Two separately pretrained architectures (`Llama-3` vs `Mistral`) live in completely different symmetry/permutation basins—even with identical dimensions, averaging them lands on a high-loss barrier producing nonsense.

Even within the same basin, linear averaging shrinks vector norms whenever two update vectors point at an angle (two orthogonal unit vectors average to norm $1/\sqrt{2} \approx 0.707$), distorting activation magnitudes across depth. **SLERP** interpolates along the shortest geodesic arc on the hypersphere, preserving parameter vector magnitudes cleanly at every $t \in [0, 1]$.

**Cross-questions to expect:**
- *How do you verify empirically if two checkpoints share a linear mode-connected basin?* -> Evaluate the $t=0.5$ midpoint on validation loss; if there is no spike ("loss barrier"), the basin assumption holds.
- *What is the main limitation of SLERP?* -> It is strictly pairwise (2 models); sequential SLERP over $\ge 3$ models depends on merge order and doesn't resolve parameter sign conflicts.

**Trap:** Assuming matching layer count and hidden dimension is enough to merge two models—they must also share the exact tokenizer AND pretrained initialization.

---

### Q3 (Hard): Walk through TIES + DARE merging mathematically, and compare Forward KL vs. Reverse KL in LLM logit distillation.
**Answer:**
1. **DARE + TIES:** Let task vectors be $\tau_i = \theta_i - \theta_{\text{base}}$. **DARE** randomly drops fraction $p \in [0.6, 0.9]$ of entries in each $\tau_i$ and rescales survivors by $1/(1-p)$ so $\mathbb{E}[\tilde{\tau}_i] = \tau_i$, exploiting high parameter redundancy to reduce inter-model collision before merging. **TIES** then (a) *Trims* small-magnitude noise below a quantile threshold; (b) *Elects* the dominant sign $\gamma_p = \text{sgn}(\sum_i \tau_{i,p})$ per coordinate; and (c) *Discards* entries disagreeing with $\gamma_p$ before averaging remaining non-zero deltas—preventing opposite-sign cancellation and zero-dilution.
2. **Forward KL ($D_{\text{KL}}(p_T \| p_S)$) vs Reverse KL ($D_{\text{KL}}(p_S \| p_T)$):** Forward KL is *mode-covering*—if $p_T$ places probability across multiple valid phrasings, a capacity-limited student gets penalized wherever $p_S$ misses any mode, pushing $p_S$ to smear mass onto invalid tokens *between* modes (causing hallucinations). Reverse KL is *mode-seeking*—any token where $p_S > 0$ and $p_T \approx 0$ incurs massive loss, letting the student concentrate capacity tightly on high-probability teacher modes (higher precision, slightly lower diversity).

**Cross-questions to expect:**
- *Why is DARE sensitive across runs if you don't fix a seed, and when does it fail?* -> Stochastic Bernoulli masking varies per seed and breaks if drop rate $>90\%$ removes critical sparse weights; always benchmark with fixed seed and fallback to TIES without aggressive dropout.
- *Why do enterprise teams often avoid model merging in production even when benchmarks look good?* -> Weight merging lacks joint optimization guarantees across edge cases and safety boundaries; multi-task SFT or Multi-LoRA routing offers predictable SLAs and instant per-task rollback.

**Trap:** Confusing Forward KL and Reverse KL behavior—it is *Forward* KL ($p_T \| p_S$) that forces mode-covering (potentially causing over-smoothed tails in small students), and *Reverse* KL ($p_S \| p_T$) that is mode-seeking.

---

## 7. Takeaways & Connections

- **Distillation cuts inference cost 5–20×:** Use black-box verified `<think>` trace SFT across model families, or $T^2$-scaled Reverse/Forward KL when weights and tokenizers match.
- **Merging combines same-base specialists for free:** Task vectors + DARE sparsification + TIES sign election resolve interference, subject to identical base ancestry and regression testing.
- **Validate merges empirically:** Always check MMLU, task accuracy, and safety refusals after merging or distilling.

**Connected Modules:**
- Previous: [Applied Preference & RL Fine-Tuning](04-applied-preference-and-rl-fine-tuning.md).
- Next: [Evaluating & Serving Fine-Tuned Models](06-evaluating-and-serving-fine-tuned-models.md).
- Related Reasoning & Quantization: [Reasoning Models & Test-Time Compute](../10-pretraining-alignment-and-reasoning/05-reasoning-models-and-test-time-compute.md), [Quantization & Model Compression](../12-inference-serving-and-ai-infra/04-quantization-and-model-compression.md).
