---
module: "06 — Architectures"
topic: "RNN, LSTM, and GRU"
subtopic: "BPTT Vanishing Gradients, Additive Cell Highways, Gate Parameter Traces, Teacher Forcing, and Packed Sequences"
prerequisites: ["../05-deep-learning-core/01-backpropagation.md", "../01-math-foundations/01-linear-algebra-and-matrix-calculus.md"]
difficulty: "intermediate"
tags: ["rnn", "lstm", "gru", "bptt", "vanishing-gradients", "exposure-bias", "sequence-packing"]
status: "unread"
---
# RNN, LSTM, and GRU

```mermaid
flowchart LR
    C_PREV["Cell State c_(t-1)"] -->|"Elementwise Multiply (Forget Gate f_t)"| ADD["Cell Highway (+)"]
    H_PREV["Hidden State h_(t-1)"] --> GATES["4 Gates (f_t, i_t, c_tilde, o_t)"]
    X_T["Input x_t"] --> GATES
    GATES -->|"i_t * c_tilde"| ADD
    ADD --> C_T["Cell State c_t"]
    C_T --> TANH["tanh(c_t)"]
    GATES -->|"Output Gate o_t"| OUT_MUL["Elementwise Multiply"]
    TANH --> OUT_MUL
    OUT_MUL --> H_T["Hidden State h_t"]
```

## 1. The Problem & Intuition

Feedforward networks and standard CNNs assume fixed-size inputs or fixed spatial neighborhoods. Language, audio, sensor telemetry, and financial order streams arrive as variable-length sequences where an event at step $t=2$ (say, opening a negation `"not"` or a rare protein motif) can alter the meaning of step $t=80$.

A **vanilla RNN** handles arbitrary lengths by reusing one transition function at every step: $h_t = \tanh(W_{hh} h_{t-1} + W_{xh} x_t + b)$. Intuitively, $h_t$ acts as a fixed-size scratchpad updated across time. The catch is that backpropagating an error from step $T$ back to step $1$ (**Backpropagation Through Time, BPTT**) multiplies the gradient by the *same* recurrent matrix $W_{hh}^\top$ and activation derivative at every single step. Multiply any number slightly below $1$ fifty times and it collapses to zero; multiply anything slightly above $1$ fifty times and it overflows to `NaN`.

In practice, a vanilla RNN cannot reliably retain signal beyond $10\text{–}20$ steps. **LSTM** (Long Short-Term Memory) and **GRU** (Gated Recurrent Unit) break this multiplicative chain by replacing matrix-multiplied state overwrites with a **gated additive highway**—the exact temporal analogue of ResNet's residual skip connection—so gradients can travel across hundreds of steps when the model chooses to remember.

---

## 2. First-Principles Mechanics

### Vanilla RNN and the BPTT Gradient Product

Unrolling a vanilla RNN from $t = 1$ to $T$:

$$z_t = W_{hh} h_{t-1} + W_{xh} x_t + b, \qquad h_t = \tanh(z_t)$$

Because $W_{hh} \in \mathbb{R}^{h \times h}$ is shared across all steps, the gradient of the loss $\mathcal{L}_T$ at step $T$ with respect to an earlier hidden state $h_k$ ($k \ll T$) chains through every intermediate step:

$$\frac{\partial \mathcal{L}_T}{\partial h_k} = \frac{\partial \mathcal{L}_T}{\partial h_T} \prod_{t=k+1}^{T} \frac{\partial h_t}{\partial h_{t-1}} = \frac{\partial \mathcal{L}_T}{\partial h_T} \prod_{t=k+1}^{T} \operatorname{diag}\!\left(1 - h_t^2\right) W_{hh}$$

Look at the spectral behavior of that $(T - k)$-fold product:
- Since $|\tanh'(z)| = 1 - h_t^2 \le 1$, whenever the largest singular value $\sigma_{\max}(W_{hh}) < 1$ (or dominant eigenvalue $|\lambda_{\max}| < 1$), every factor shrinks the gradient norm: gradients **vanish exponentially**, making early tokens invisible to updates.
- Whenever $\sigma_{\max}(W_{hh}) > 1$ in regions where $\tanh'(z) \approx 1$, the product grows exponentially: gradients **explode** to `NaN`.

**Why exploding is easy to fix and vanishing is architectural:** Global gradient norm clipping ($\mathbf{g} \leftarrow \mathbf{g} \cdot \min(1, \tau / \|\mathbf{g}\|_2)$) caps spikes while preserving update direction, and orthogonal initialization (`nn.init.orthogonal_(W_hh)`) starts eigenvalues on the unit circle $|\lambda| = 1$. Neither prevents $W_{hh}$ from drifting into contraction during training, and **Truncated BPTT** (detaching $h_t$ every $k \approx 32\text{–}64$ steps to bound memory) caps the effective memory horizon at $k$. Fixing vanishing gradients requires changing the recurrence itself.

### LSTM: Additive Cell Highway and 4-Gate Parameter Count

Hochreiter & Schmidhuber (1997) split the recurrent state into a fast working state $h_t \in \mathbb{R}^h$ and a protected **cell state** $c_t \in \mathbb{R}^h$. Four parallel projections of the concatenated vector $[h_{t-1}; x_t] \in \mathbb{R}^{h+d}$ compute:

$$f_t = \sigma(W_f [h_{t-1}; x_t] + b_f) \qquad \text{(forget gate: what to erase from } c_{t-1}\text{)}$$
$$i_t = \sigma(W_i [h_{t-1}; x_t] + b_i) \qquad \text{(input gate: how much new candidate to write)}$$
$$\tilde{c}_t = \tanh(W_c [h_{t-1}; x_t] + b_c) \qquad \text{(candidate content)}$$
$$o_t = \sigma(W_o [h_{t-1}; x_t] + b_o) \qquad \text{(output gate: what to expose as } h_t\text{)}$$

$$c_t = f_t \odot c_{t-1} + i_t \odot \tilde{c}_t, \qquad h_t = o_t \odot \tanh(c_t)$$

Look at the cell-state Jacobian:

$$\frac{\partial c_t}{\partial c_{t-1}} = \operatorname{diag}(f_t) + \text{gate feedback terms}$$

Along the direct cell highway, there is **no matrix multiplication by $W_{hh}$** and **no $\tanh'$ squashing**—only element-wise multiplication by $f_t \in (0, 1)^h$. When the forget gate learns $f_t \approx 1$ (encouraged by initializing $b_f = 1.0$, known as the Jozefowicz et al. forget-bias trick), gradients flow unattenuated across hundreds of steps (the **Constant Error Carousel**).

**Parameter count formula:** Each of the 4 gates maps $(h + d)$ inputs to $h$ outputs with bias $h$:

$$\text{Params}_{\text{LSTM}} = 4 \cdot \big(h(h + d) + h\big) = 4h(h + d + 1)$$

*(Note: PyTorch `nn.LSTM` stores separate `bias_ih` and `bias_hh`, adding $4h$ redundant bias parameters in memory: $4(h(h+d) + 2h)$.)*

### GRU: 3-Gate Reduction and Comparison

Cho et al. (2014) merged $c_t$ and $h_t$ into one vector and coupled forgetting with writing via a single **update gate** $z_t$ and **reset gate** $r_t$:

$$r_t = \sigma(W_r [h_{t-1}; x_t] + b_r), \qquad z_t = \sigma(W_z [h_{t-1}; x_t] + b_z)$$
$$\tilde{h}_t = \tanh\!\big(W_h [r_t \odot h_{t-1}; x_t] + b_h\big), \qquad h_t = (1 - z_t) \odot h_{t-1} + z_t \odot \tilde{h}_t$$

Because GRU has 3 linear projections ($W_r, W_z, W_h$) instead of 4, its parameter count drops by $25\%$ to $3h(h + d + 1)$.

| Architecture | States | Projections | Parameters (single bias) | Highway Mechanism | When to Prefer |
|---|---|---|---|---|---|
| **Vanilla RNN** | $h_t$ | 1 | $h(h + d + 1)$ | None ($W_{hh}$ product) | Almost never; toy baselines $<15$ steps |
| **GRU** | $h_t$ | 3 | $3h(h + d + 1)$ | $(1 - z_t) \odot h_{t-1}$ | Tight edge/mobile budgets, moderate lengths ($<200$ steps) |
| **LSTM** | $c_t, h_t$ | 4 | $4h(h + d + 1)$ | $f_t \odot c_{t-1}$ | Long dependencies, counting/stack tasks, deeper seq2seq encoders |

### Sequence Nuances: Bidirectional, Teacher Forcing, Packing, and SSM Bridge

- **Bidirectional RNNs** run forward ($\overrightarrow{h}_t$) and backward ($\overleftarrow{h}_t$) passes and concatenate $[\overrightarrow{h}_t; \overleftarrow{h}_t] \in \mathbb{R}^{2h}$—essential for NER or classification where full context is known, but **impossible for autoregressive generation** because $\overleftarrow{h}_t$ leaks future tokens.
- **Teacher forcing vs. exposure bias:** In autoregressive sequence decoders, feeding ground-truth $y_{t-1}$ during training stabilizes optimization, but at inference the model receives its own noisy predictions $\hat{y}_{t-1}$. Any small error shifts the hidden state off the training manifold and compounds across steps (**exposure bias**). Mitigate with scheduled sampling (gradually annealing ground-truth probability $p \to 0$) or sequence-level objectives.
- **Packing variable-length batches:** Naive zero-padding wastes FLOPs on `<PAD>` tokens and—worse—corrupts the final hidden state $h_T$ by stepping through trailing zeros! Wrapping inputs in `pack_padded_sequence` skips pad steps completely so `h_n` always reflects each sequence's true final token.
- **Why Transformers and SSMs superseded RNNs:** Even with LSTMs, computing $h_t$ depends strictly on $h_{t-1}$, forcing $O(T)$ sequential steps during training and starving GPU Tensor Cores. Transformers parallelize all $T$ steps via attention at $O(T^2 d)$ cost; modern **State Space Models (Mamba)** recover $O(T d)$ parallel training via associative scans while retaining $O(1)$ per-step recurrent memory at inference—see [SSM, Mamba, and Hybrid Architectures](../../ai-engineering/09-model-architectures-and-families/04-ssm-mamba-and-hybrid-architectures.md).

---

## 3. Worked Numerical / Trace Example

### Part A: 4-Gate Parameter Count Trace

Suppose an embedding dimension $d = 128$ feeds a single-layer recurrent encoder with hidden dimension $h = 256$ (single bias per gate):
- **Vanilla RNN:** $256 \cdot (256 + 128 + 1) = 256 \times 385 = 98{,}560$ parameters.
- **GRU (3 projections):** $3 \times 256 \times (256 + 128 + 1) = 3 \times 98{,}560 = 295{,}680$ parameters.
- **LSTM (4 gates):** $4 \times 256 \times (256 + 128 + 1) = 4 \times 98{,}560 = 394{,}240$ parameters (PyTorch `nn.LSTM` adds a second bias vector per gate: $394{,}240 + 4 \times 256 = 395{,}264$).
- **Bidirectional 2-layer LSTM:** Layer 1 has forward + backward = $2 \times 395{,}264 = 790{,}528$; Layer 2 receives input size $2h = 512$, giving $2 \times 4(256(256+512)+512) = 1{,}576{,}960$, totaling $2{,}367{,}488$ parameters.

### Part B: Gradient Decay Trace Over $T = 20$ Steps

Consider a scalar recurrence across 20 steps with unit loss sensitivity $\frac{\partial \mathcal{L}_{20}}{\partial h_{20}} = 1.0$:
- **Vanilla RNN** with $w_{hh} = 0.9$ and typical operating $\tanh'(z_t) = 0.85$: each step multiplies the gradient by $0.9 \times 0.85 = 0.765$. After 20 steps:
  $$\frac{\partial \mathcal{L}_{20}}{\partial h_0} = (0.765)^{20} \approx 0.0049$$
  Over $99.5\%$ of the gradient vanishes within 20 tokens! If $w_{hh} = 1.3$ in the linear region ($\tanh'(z_t) \approx 0.95$), $(1.235)^{20} \approx 68.1$, and over 50 steps it explodes to $3.8 \times 10^4$.
- **LSTM cell highway** with forget gate bias initialized to $b_f = 1.0$ (or pushed by gradient descent to remember a key token with pre-activation $z_f = 3.5 \implies f_t = \sigma(3.5) \approx 0.9707$):
  $$\frac{\partial c_{20}}{\partial c_0} \approx (0.9707)^{20} \approx 0.551$$
  Over half of the gradient signal reaches step $0$ intact, explaining how LSTMs bridge 100+ step gaps that collapse vanilla RNNs.

---

## 4. Minimal Production / Reference Pattern

```python
from __future__ import annotations

import torch
import torch.nn as nn
from torch.nn.utils.rnn import pack_padded_sequence, pad_packed_sequence


class PackedLSTMClassifier(nn.Module):
    """Variable-length sequence classifier with proper packing, forget-bias=1, and orthogonal init."""

    def __init__(self, input_dim: int, hidden_dim: int, num_classes: int, num_layers: int = 2) -> None:
        super().__init__()
        self.lstm = nn.LSTM(
            input_size=input_dim,
            hidden_size=hidden_dim,
            num_layers=num_layers,
            batch_first=True,
            dropout=0.2 if num_layers > 1 else 0.0,
            bidirectional=True,
        )
        self.head = nn.Linear(hidden_dim * 2, num_classes)
        self._init_weights()

    def _init_weights(self) -> None:
        for name, param in self.lstm.named_parameters():
            if "weight_hh" in name:
                nn.init.orthogonal_(param)
            elif "weight_ih" in name:
                nn.init.xavier_uniform_(param)
            elif "bias" in name:
                nn.init.zeros_(param)
                # PyTorch LSTM gate order is (input, forget, cell, output): set forget bias to 1.0
                h = param.shape[0] // 4
                param.data[h : 2 * h].fill_(1.0)

    def forward(self, x: torch.Tensor, lengths: torch.Tensor) -> torch.Tensor:
        # lengths must be on CPU and > 0; enforce_sorted=False handles arbitrary batch order
        packed = pack_padded_sequence(
            x, lengths.cpu(), batch_first=True, enforce_sorted=False
        )
        packed_out, (h_n, _) = self.lstm(packed)
        # Optional unpacked sequence if token-level predictions are needed:
        _seq_out, _ = pad_packed_sequence(packed_out, batch_first=True)
        # Concatenate final forward & backward hidden states of top layer: (B, 2 * hidden_dim)
        final_repr = torch.cat([h_n[-2], h_n[-1]], dim=-1)
        return self.head(final_repr)


def train_step(
    model: nn.Module,
    optimizer: torch.optim.Optimizer,
    x: torch.Tensor,
    lengths: torch.Tensor,
    targets: torch.Tensor,
    max_grad_norm: float = 1.0,
) -> float:
    optimizer.zero_grad()
    logits = model(x, lengths)
    loss = nn.functional.cross_entropy(logits, targets)
    loss.backward()
    # Global norm clipping preserves update direction while halting exploding BPTT spikes
    torch.nn.utils.clip_grad_norm_(model.parameters(), max_norm=max_grad_norm)
    optimizer.step()
    return float(loss.item())
```

---

## 5. Failure Modes, Tradeoffs & Reality

| Failure Mode | Symptom | Root Cause | Fix |
|---|---|---|---|
| **Pad tokens corrupting `h_n`** | Accuracy degrades as batch max-length grows or shorter sentences get noisy predictions | Unpacked LSTM keeps stepping through trailing zero-padded positions, overwriting $h_T$ | Use `pack_padded_sequence` / `pad_packed_sequence` or gather at `lengths - 1` |
| **Exploding BPTT spikes** | Loss jumps to `NaN` mid-epoch on slightly longer sequences | Recurrent Jacobian eigenvalues $> 1$ along linear gate regions | Use `clip_grad_norm_(params, 1.0)` + orthogonal `weight_hh` init |
| **Exposure bias drift** | Low training perplexity, but autoregressive rollouts derail after 10–15 steps | 100% teacher forcing never exposes decoder to its own prediction errors | Anneal teacher forcing (scheduled sampling) or switch to non-autoregressive/Transformer decoders |
| **Recurrent dropout collapse** | Training fails to converge even with moderate dropout ($p=0.3$) | Standard per-step dropout samples fresh zero masks at every $t$, erasing memory | Apply `dropout` only between stacked layers, or use variational dropout (one mask per sequence) |
| **State contamination in stateful LSTMs** | Validation metrics depend on batch size or row ordering | Carrying `(h, c)` across mini-batches without resetting at sequence boundaries | Reset `(h, c)` to zeros whenever document/session IDs change |

**What breaks first in practice:** Engineers migrating from tabular PyTorch models routinely forget `pack_padded_sequence` and simply zero-pad batches to `max_len`. The LSTM runs 40 extra steps of zero inputs on short sequences, washing out the final hidden state `h_n` with forgotten memory before the classifier head ever reads it. The second silent failure is forgetting **CPU placement** for `lengths` inside `pack_padded_sequence` (PyTorch raises or slows down if `lengths` stays on CUDA) and omitting `b_f = 1.0`, which causes LSTMs on long sequences to start out with $\sigma(0) = 0.5$ forgetting at every step ($0.5^{20} < 10^{-6}$).

---

## 6. Interview Angles

### [Easy] Why do vanilla RNNs fail on long sequences, and how does the LSTM cell state fix this?

Vanilla RNN backpropagation multiplies gradients by $\prod_{t} \operatorname{diag}(1 - h_t^2) W_{hh}$ across time. If the largest singular value of $W_{hh}$ is below $1$ (or $\tanh'$ saturates), the product decays geometrically to zero within $\sim 15\text{–}20$ steps; if above $1$, it explodes. LSTMs introduce an additive cell state $c_t = f_t \odot c_{t-1} + i_t \odot \tilde{c}_t$ whose direct gradient path is $\partial c_t / \partial c_{t-1} = f_t$—an element-wise gate without matrix multiplication or $\tanh'$ squashing. Keeping $f_t \approx 1$ creates a Constant Error Carousel for long-range gradient flow.

**Cross-questions to expect:**
- *Why initialize LSTM forget gate bias $b_f = 1.0$ instead of $0.0$?* -> At $b_f = 0$, $\sigma(0) = 0.5$, so half the cell state decays every step ($0.5^{10} < 0.001$); $b_f = 1.0$ starts retention at $\sigma(1) \approx 0.73$ so early gradients reach step 1 before the model learns what to forget.
- *Why is gradient clipping by norm preferred over clipping by value?* -> Clipping individual elements distorts the gradient direction; global norm clipping scales the entire gradient vector uniformly while preserving its descent direction.

**Trap:** Claiming LSTMs solve *exploding* gradients alone. While gates prevent multiplicative $W_{hh}$ blow-up along $c_t$, exploding gradients can still occur through $h_t$ and gate weights—you still pair LSTMs with `clip_grad_norm_`.

### [Medium] Derive the parameter count difference between an LSTM and a GRU, and explain when an RNN/LSTM still beats a Transformer in production.

For input dimension $d$ and hidden dimension $h$, each projection of $[h_{t-1}; x_t]$ has $h(h+d) + h$ parameters. An LSTM uses 4 projections ($f, i, \tilde{c}, o$), totaling $4h(h+d+1)$; a GRU merges cell and hidden states and couples forgetting/writing into $z_t$, needing 3 projections ($r, z, \tilde{h}$) for $3h(h+d+1)$ parameters ($25\%$ smaller and faster). Although Transformers win training throughput via sequence-wide parallelism, LSTMs/GRUs still win in **ultra-low-memory streaming inference** ($O(1)$ state vs. $O(T)$ KV cache), on-device/edge audio wake-word models ($<1\text{ MB}$ RAM), and strict real-time sensor loops where each new sample updates $h_t$ in microseconds without recomputing attention over history.

**Cross-questions to expect:**
- *Why can't a bidirectional LSTM be used as an autoregressive decoder?* -> Its backward pass $\overleftarrow{h}_t$ reads tokens $t+1 \dots T$, which do not exist at generation time and would leak future ground truth during training.
- *What happens if you truncate BPTT to $k=32$ steps?* -> Memory stays $O(k)$ instead of $O(T)$, and training stabilizes, but gradient updates cannot learn dependencies spanning more than $k$ steps.

**Trap:** Saying Transformers replaced RNNs because RNNs "cannot model long sequences." LSTMs can model hundreds of steps; Transformers won primarily because RNNs are *sequentially dependent* ($h_t$ waits on $h_{t-1}$), wasting 99% of GPU parallel cores during training.

### [Hard] Explain exposure bias in teacher-forced RNN decoders and compare how RNNs, Transformers, and Mamba (SSMs) resolve the training-vs-inference compute tradeoff.

During teacher forcing, a decoder receives ground-truth $y_{t-1}$ at step $t$, optimizing one-step conditional likelihoods cleanly. At test time, it feeds on its own samples $\hat{y}_{t-1}$; a single misstep pushes the hidden state into regions never seen in training, causing compounding drift (**exposure bias**). Mitigations include scheduled sampling and sequence-level RL, though non-autoregressive or Transformer models with full cross-token visibility handle context errors better. Architecturally, RNNs pay $O(T)$ sequential steps at training and $O(1)$ memory at inference; Transformers invert that to $O(1)$ parallel depth at training (with $O(T^2)$ attention) and $O(T)$ growing KV cache at inference; selective State Space Models like **Mamba** execute a linear recurrence via parallel associative scan during training ($O(T)$) while collapsing to an $O(1)$-memory recurrence at inference.

**Cross-questions to expect:**
- *Why can't a vanilla RNN or LSTM be rewritten as a parallel convolution or associative scan like an LTI SSM?* -> Because $\tanh$ and $\sigma$ nonlinearities inside the state update prevent associative composition of transition matrices across timesteps.
- *How do you inspect whether an RNN failure is optimization (vanishing gradients) vs. exposure bias?* -> Compare teacher-forced validation perplexity against free-running rollout quality (BLEU/MSE at horizon $t=20$): low teacher-forced loss paired with diverging free-running rollouts isolates exposure bias.

**Trap:** Assuming scheduled sampling is an unbiased fix—mixing ground-truth and sampled tokens mid-sequence changes the target distribution unless handled carefully (e.g., DAgger or sequence-level losses).

---

## 7. Takeaways & Connections

- **Vanilla RNNs fail via $\prod \operatorname{diag}(1-h_t^2) W_{hh}$:** eigenvalues $< 1$ vanish gradients; $> 1$ explode them.
- **LSTMs fix vanishing gradients with an additive cell highway ($c_t = f_t \odot c_{t-1} + i_t \odot \tilde{c}_t$)** at $4h(h+d+1)$ parameters; **GRUs reduce this to $3h(h+d+1)$** with a single $h_t$.
- **Always pack padded batches, clip global gradient norms, and set forget-gate bias to $1.0$** when training recurrent networks in production.
- **Next in this module:** [03 — Attention and Transformers Bridge](03-attention-and-transformers-bridge.md) shows how Bahdanau attention and QKV self-attention broke the sequential bottleneck completely.
- **LLM/SSM deep dive:** [04 — SSM, Mamba, and Hybrid Architectures](../../ai-engineering/09-model-architectures-and-families/04-ssm-mamba-and-hybrid-architectures.md) covers selective state-space models that unify parallel training with $O(1)$-state inference.
- **Time-series usage:** [05 — Time Series: Deep & Foundation Models](../07-domains/05-time-series-deep-and-foundation.md) applies Seq2Seq LSTMs, teacher forcing, and RevIN to multi-horizon forecasting.
