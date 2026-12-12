---
module: "08 — Generative Models"
topic: "Generative Adversarial Networks"
subtopic: "Minimax Game, Jensen-Shannon Vanishing Gradients, WGAN-GP, Spectral Normalization, StyleGAN & FID Metrics"
prerequisites: ["01-autoencoders-and-vaes.md", "../01-math-foundations/02-probability-and-distributions.md"]
difficulty: "intermediate"
tags: ["gan", "wgan-gp", "spectral-norm", "stylegan", "mode-collapse", "fid", "adversarial-training"]
status: "unread"
---

# Generative Adversarial Networks

```mermaid
flowchart LR
    Z["Prior Noise z ~ N(0, I)"] --> MAP["StyleGAN Mapping MLP (z -> w)"]
    MAP --> GEN["Generator G(w)"]
    GEN -->|"Fake x_tilde"| INTERP["Interpolate x_hat = eps*x + (1-eps)*x_tilde"]
    REAL["Real Data x ~ p_data"] --> INTERP
    REAL --> CRIT["Critic / Discriminator D (Spectral Norm)"]
    GEN --> CRIT
    INTERP -->|"Gradient Penalty (||grad D(x_hat)||_2 - 1)^2"| CRIT
    CRIT -->|"Wasserstein Score D(x) - D(G(z))"| LOSS["Update D (k steps) then G (1 step)"]
```

## 1. The Problem & Intuition

VAEs avoid mode-averaged blur only when you replace pixel-wise MSE with a perceptual criterion—otherwise, explicit density bounds push probability mass toward safe, blurry averages. **Generative Adversarial Networks (GANs)** bypass explicit likelihoods entirely. Instead of writing down $p_\theta(x)$ or a variational bound, you pit two networks against each other in a zero-sum game: a **Generator** $G_\theta(z)$ transforms random noise $z \sim p_z$ into synthetic samples, and a **Discriminator** $D_\psi(x)$ learns to tell real data from generated samples.

Because $D_\psi$ inspects a complete generated sample rather than averaging independent pixel losses, $G_\theta$ cannot hedge between two plausible modes by blurring them together—the blur itself would be trivially flagged as fake. That yields crisp, single-pass generation. The catch is that $D_\psi$ is a *moving* loss function: whenever $D_\psi$ learns too fast, $G_\theta$'s gradients vanish; whenever $G_\theta$ finds one blind spot in $D_\psi$, diversity collapses onto a handful of outputs. Most of GAN research—from minimax to WGAN-GP and Spectral Normalization—is the engineering story of stabilizing this two-player game.

---

## 2. First-Principles Mechanics

### Minimax Game & Jensen-Shannon Vanishing Gradient Proof

In the original formulation (Goodfellow et al., 2014), $D$ outputs a probability in $(0, 1)$ trained via binary cross-entropy, while $G$ minimizes the same objective:

$$\min_G \max_D V(D, G) = \mathbb{E}_{x \sim p_{\text{data}}}[\log D(x)] + \mathbb{E}_{z \sim p_z}[\log(1 - D(G(z)))]$$

For any fixed generator distribution $p_g$, taking the pointwise derivative of $p_{\text{data}}(x)\log D(x) + p_g(x)\log(1 - D(x))$ with respect to $D(x)$ yields the optimal discriminator:

$$D^*_G(x) = \frac{p_{\text{data}}(x)}{p_{\text{data}}(x) + p_g(x)}$$

Substituting $D^*_G$ back into $V(D^*_G, G)$ recovers the **Jensen-Shannon divergence**:

$$V(D^*_G, G) = -\log 4 + 2 \, D_{\text{JS}}\!\left(p_{\text{data}} \,\|\, p_g\right)$$

where $D_{\text{JS}}(P \| Q) = \frac{1}{2} D_{\text{KL}}(P \| M) + \frac{1}{2} D_{\text{KL}}(Q \| M)$ with $M = \frac{1}{2}(P + Q)$.

**Why gradients vanish on real high-dimensional data:** Natural images lie on low-dimensional manifolds embedded inside $\mathbb{R}^D$ (e.g., $D = 10^6$). Early in training, the support of $p_g$ and the support of $p_{\text{data}}$ are disjoint with probability $1$ (their intersection has measure zero). Wherever $p_{\text{data}}(x) > 0$ and $p_g(x) = 0$, $D^*(x) = 1$; wherever $p_g(x) > 0$ and $p_{\text{data}}(x) = 0$, $D^*(x) = 0$. Therefore:

$$D_{\text{JS}}(p_{\text{data}} \| p_g) = \frac{1}{2}\log 2 + \frac{1}{2}\log 2 = \log 2 \quad \text{(constant!)}$$

Because $D_{\text{JS}}$ is flat at $\log 2$ whenever two distributions do not overlap—regardless of whether they are $0.01$ units apart or $1000$ units apart—$\nabla_\theta D_{\text{JS}}(p_{\text{data}} \| p_g) = 0$. An optimal discriminator kills the generator's gradient completely.

Switching to the **non-saturating generator loss** ($\max_G \mathbb{E}_z[\log D(G(z))]$) prevents saturation when $D(G(z)) \approx 0$, yet Arjovsky & Bottou showed its implicit objective equals $D_{\text{KL}}(p_g \| p_{\text{data}}) - 2 D_{\text{JS}}(p_{\text{data}} \| p_g)$. The reverse KL $D_{\text{KL}}(p_g \| p_{\text{data}})$ assigns infinite penalty when $G$ generates off-manifold samples ($p_g > 0, p_{\text{data}} = 0$) and near-zero penalty for dropping modes ($p_g = 0, p_{\text{data}} > 0$)—directly incentivizing **mode collapse**.

### Wasserstein GAN (WGAN), Kantorovich-Rubinstein Duality & WGAN-GP

To fix vanishing gradients structurally, **WGAN** replaces Jensen-Shannon divergence with the **Earth Mover (Wasserstein-1) distance** $W_1(p_r, p_g)$, which measures the minimum transport cost to reshape $p_g$ into $p_r$. Even on disjoint supports separated by distance $\theta$, $W_1$ varies linearly with $\theta$, providing smooth, informative gradients everywhere.

Computing the infimum over all joint couplings is intractable, so WGAN invokes **Kantorovich-Rubinstein duality**:

$$W_1(p_r, p_g) = \sup_{\|f\|_L \le 1} \mathbb{E}_{x \sim p_r}[f(x)] - \mathbb{E}_{\tilde{x} \sim p_g}[f(\tilde{x})]$$

Here the discriminator becomes an unbounded real-valued **critic** $D_\psi(x) \in \mathbb{R}$ (no final sigmoid!) constrained to be **1-Lipschitz** ($\|D_\psi(x_1) - D_\psi(x_2)\| \le \|x_1 - x_2\|_2$).

- **Why weight clipping failed:** Clamping weights to $[-c, c]$ forces the critic toward overly simple functions (pushing weights to the boundary $\pm c$) and causes gradients to vanish or explode across deep layers.
- **WGAN-GP (Gradient Penalty):** A differentiable 1-Lipschitz function has gradient norm $\|\nabla_{\hat{x}} D(\hat{x})\|_2 \le 1$ everywhere (and $=1$ along optimal transport lines). WGAN-GP penalizes deviations from unit gradient norm along straight-line interpolations $\hat{x} = \epsilon x + (1 - \epsilon)\tilde{x}$ ($\epsilon \sim \text{Uniform}(0, 1)$):
  $$\mathcal{L}_{\text{critic}} = \mathbb{E}_{\tilde{x} \sim p_g}[D(\tilde{x})] - \mathbb{E}_{x \sim p_r}[D(x)] + \lambda_{\text{gp}}\, \mathbb{E}_{\hat{x}}\!\left[\left(\|\nabla_{\hat{x}} D(\hat{x})\|_2 - 1\right)^2\right]$$
  Typically $\lambda_{\text{gp}} = 10$ and the critic runs $n_{\text{critic}} = 5$ updates per generator update.

### Spectral Normalization & StyleGAN Mapping Networks

WGAN-GP requires an expensive second-order backward pass through $\nabla_{\hat{x}} D(\hat{x})$ at every critic step. **Spectral Normalization (SNGAN)** enforces the 1-Lipschitz constraint cheaply layer by layer. Since the Lipschitz constant of a linear map $h \mapsto Wh$ equals its largest singular value $\sigma(W)$ (spectral norm), dividing each weight matrix by $\sigma(W)$ guarantees every layer is $1$-Lipschitz:

$$W_{\text{SN}} = \frac{W}{\sigma(W)}$$

Rather than running an $O(d^3)$ SVD every step, SNGAN estimates $\sigma(W)$ in $O(d^2)$ via **1 step of power iteration** ($v \leftarrow W^T u / \|W^T u\|_2$, $u \leftarrow W v / \|W v\|_2$, $\sigma(W) \approx u^T W v$), tracking $(u, v)$ across batches.

On the generator side, sampling $z \sim \mathcal{N}(0, I)$ directly forces curved, entangled latent directions when attributes like age and hair length correlate in data. **StyleGAN** resolves this with an **8-layer Mapping Network** $f: z \mapsto w \in \mathcal{W}$ before injecting $w$ into each synthesis block via Adaptive Instance Normalization (AdaIN / weight modulation), enabling linear, disentangled style mixing and coarse-to-fine spatial control.

### Evaluation: FID & Precision-Recall Traps

Because GANs have no tractable likelihood, quality is measured via distribution distance in pretrained Inception-v3 feature space:

- **Fréchet Inception Distance (FID):** Fit Gaussians $(\mu_r, \Sigma_r)$ to real features and $(\mu_g, \Sigma_g)$ to generated features:
  $$\text{FID} = \|\mu_r - \mu_g\|_2^2 + \text{Tr}\!\left(\Sigma_r + \Sigma_g - 2(\Sigma_r \Sigma_g)^{1/2}\right)$$
  Lower is better; zero means identical feature mean and covariance.
- **Precision & Recall for Distributions:** **Precision** measures the fraction of generated samples falling inside the real data manifold (sample fidelity); **Recall** measures the fraction of the real data manifold covered by generated samples (diversity / mode coverage).

---

## 3. Worked Numerical / Trace Example

### Part A — Disjoint Support: Why Minimax Vanishes While Wasserstein Scales Linearly

Consider two 1D Dirac delta distributions: real data at $x = 0$ ($p_r = \delta_0$) and generator at $x = \theta$ ($p_g = \delta_\theta$, with $\theta \neq 0$). They have **zero overlap**.

1. **Minimax Discriminator & JS Divergence:** The optimal discriminator outputs $D^*(0) = 1$ and $D^*(\theta) = 0$. Plugging into $D_{\text{JS}}(p_r \| p_g)$ with mixture $M = \frac{1}{2}(\delta_0 + \delta_\theta)$:
   $$D_{\text{JS}} = \frac{1}{2}\log\frac{1}{1/2} + \frac{1}{2}\log\frac{1}{1/2} = \log 2 \approx 0.6931$$
   Notice $\frac{\partial}{\partial \theta} D_{\text{JS}} = \mathbf{0}$ for every $\theta \neq 0$: whether $\theta = 10$ or $\theta = 0.001$, the generator receives zero slope toward $0$.
2. **Wasserstein-1 Distance:** Under 1-Lipschitz constraint $|f(x) - f(y)| \le |x - y|$, the optimal critic is $f^*(x) = \text{sign}(-\theta)\, x$ (slope $\pm 1$). Evaluating $\mathbb{E}_{p_r}[f^*(x)] - \mathbb{E}_{p_g}[f^*(x)]$:
   $$W_1(\delta_0, \delta_\theta) = |\theta - 0| = |\theta|, \qquad \left|\frac{\partial W_1}{\partial \theta}\right| = \mathbf{1}$$
   The critic gradient points cleanly toward $0$ with unit magnitude regardless of support separation.

### Part B — One WGAN-GP Critic Loss Step

Suppose a minibatch yields mean critic scores $\bar{D}_{\text{real}} = 2.4$, $\bar{D}_{\text{fake}} = -1.1$, interpolated gradient norm $\|\nabla_{\hat{x}} D(\hat{x})\|_2 = 1.6$, and $\lambda_{\text{gp}} = 10$:

- **Wasserstein critic objective (to minimize):** $\bar{D}_{\text{fake}} - \bar{D}_{\text{real}} = -1.1 - 2.4 = \mathbf{-3.5}$ (estimated Earth Mover distance is $+3.5$).
- **Gradient penalty:** $\lambda_{\text{gp}} (1.6 - 1.0)^2 = 10 \times 0.36 = \mathbf{+3.6}$.
- **Total critic loss:** $-3.5 + 3.6 = \mathbf{+0.1}$.
- **Generator loss:** $-\bar{D}_{\text{fake}} = -(-1.1) = \mathbf{+1.1}$ (pushing $\bar{D}_{\text{fake}}$ upward toward $\bar{D}_{\text{real}}$).

---

## 4. Minimal Production / Reference Pattern

```python
from __future__ import annotations

import torch
import torch.nn as nn
from torch.nn.utils import spectral_norm


class DCGANCritic(nn.Module):
    """Spectral-normalized critic (or LayerNorm for WGAN-GP; never BatchNorm!)."""

    def __init__(self, in_channels: int = 3, base_ch: int = 32) -> None:
        super().__init__()
        self.net = nn.Sequential(
            spectral_norm(nn.Conv2d(in_channels, base_ch, 4, stride=2, padding=1)),
            nn.LeakyReLU(0.2, inplace=True),
            spectral_norm(nn.Conv2d(base_ch, base_ch * 2, 4, stride=2, padding=1)),
            nn.LeakyReLU(0.2, inplace=True),
            spectral_norm(nn.Conv2d(base_ch * 2, base_ch * 4, 4, stride=2, padding=1)),
            nn.LeakyReLU(0.2, inplace=True),
            nn.AdaptiveAvgPool2d(1),
            nn.Flatten(),
            spectral_norm(nn.Linear(base_ch * 4, 1)),
        )

    def forward(self, x: torch.Tensor) -> torch.Tensor:
        return self.net(x).squeeze(-1)


def wgan_gp_critic_loss(
    critic: nn.Module,
    real: torch.Tensor,
    fake: torch.Tensor,
    lambda_gp: float = 10.0,
) -> tuple[torch.Tensor, torch.Tensor]:
    """Compute WGAN-GP critic loss and gradient penalty on straight-line interpolates."""
    batch_size = real.size(0)
    # Broadcast alpha across spatial/channel dimensions
    alpha = torch.rand(batch_size, *([1] * (real.ndim - 1)), device=real.device)
    interpolates = (alpha * real + (1.0 - alpha) * fake.detach()).requires_grad_(True)

    d_interp = critic(interpolates)
    grads = torch.autograd.grad(
        outputs=d_interp.sum(),
        inputs=interpolates,
        create_graph=True,  # Retain graph so critic parameters receive GP gradients
        retain_graph=True,
    )[0]
    grad_norm = grads.view(batch_size, -1).norm(2, dim=1)
    gp = lambda_gp * ((grad_norm - 1.0) ** 2).mean()

    w_dist_neg = critic(fake.detach()).mean() - critic(real).mean()
    return w_dist_neg + gp, gp


if __name__ == "__main__":
    critic = DCGANCritic(in_channels=3, base_ch=16)
    real_imgs = torch.randn(4, 3, 32, 32)
    fake_imgs = torch.randn(4, 3, 32, 32)
    loss, gp_val = wgan_gp_critic_loss(critic, real_imgs, fake_imgs)
    loss.backward()
    assert critic(real_imgs).shape == (4,) and gp_val.item() >= 0.0
```

---

## 5. Failure Modes, Tradeoffs & Reality

| Failure Mode | Symptom | Root Cause | Fix |
| :--- | :--- | :--- | :--- |
| **Mode Collapse** | Generator outputs near-identical images; FID spikes despite steady loss | Non-saturating loss penalizes bad samples far more than missing modes | WGAN-GP / hinge loss, minibatch std-dev layer, R1 regularization |
| **Vanishing Generator Gradients** | $D(x) \to 1$, $D(G(z)) \to 0$; generator weights freeze | Disjoint supports make Jensen-Shannon divergence flat at $\log 2$ | Replace BCE minimax with Wasserstein or hinge loss + Spectral Norm |
| **BatchNorm Breaking WGAN-GP** | Gradient penalty fluctuates wildly or fails to stabilize critic | BatchNorm couples samples across the batch, violating per-sample $\nabla_{\hat{x}} D(\hat{x})$ | Use LayerNorm, InstanceNorm, or Spectral Norm without BatchNorm in critic |
| **Training Oscillation (Limit Cycles)** | Quality cycles up and down across checkpoints without converging | Minimax game has imaginary eigenvalues (rotation around Nash equilibrium) | Two-Timescale Update Rule (TTUR), EMA of generator weights, R1 penalty |
| **FID Evaluation Trap** | Low FID despite missing object categories or broken fine text | FID merges fidelity and diversity into one Gaussian statistic biased at low $N$ | Compute on $N \ge 50\text{k}$ samples; track Precision & Recall separately |

**What breaks first in practice:** Two subtle implementation bugs kill WGAN-GP runs before architecture tuning even starts: placing `BatchNorm` inside the critic (which makes $\nabla_{\hat{x}_i} D(\hat{x})$ depend on the entire batch instead of single sample $\hat{x}_i$) and forgetting `create_graph=True` in `torch.autograd.grad` (which silently zeros out the gradient penalty's effect on critic weights). Meanwhile, at the industry level, GANs lost the general synthesis crown to diffusion and flow-matching models not because of inference speed—GANs remain faster in 1 pass—but because minimax games lack clean scaling laws and collapse unpredictably on diverse datasets like open-vocabulary text-to-image.

---

## 6. Interview Angles

### Q1 [Easy]: Why do GANs suffer from vanishing gradients when the discriminator gets too strong, and how does WGAN fix it?
In standard GANs, an optimal discriminator yields an objective proportional to the Jensen-Shannon divergence $D_{\text{JS}}(p_{\text{data}} \| p_g)$. When $p_{\text{data}}$ and $p_g$ occupy non-overlapping low-dimensional manifolds (almost always true early in training), $D_{\text{JS}}$ saturates at the constant $\log 2$ regardless of how close or far the manifolds are, yielding zero gradient for the generator. WGAN switches to the Wasserstein-1 (Earth Mover) distance via a 1-Lipschitz critic; because Wasserstein-1 scales linearly with transport distance even on disjoint supports, gradients remain non-zero and smooth everywhere.

**Cross-questions to expect:**
- *"Doesn't the non-saturating loss $-\log D(G(z))$ fix vanishing gradients?"* — It avoids zero gradients when $D(G(z)) \approx 0$, yet when $D$ is optimal on disjoint supports it still breaks down and introduces severe gradient variance plus reverse-KL mode-dropping pressure.
- *"How do you interpret WGAN critic loss curves vs standard GAN loss curves?"* — Unlike BCE minimax loss (which oscillates uninformatively), $\bar{D}_{\text{real}} - \bar{D}_{\text{fake}}$ estimates $W_1$ and actually correlates monotonically with sample quality convergence.

**Trap:** Explaining WGAN merely as "removing the sigmoid." Removing the sigmoid without enforcing the 1-Lipschitz constraint allows $D(x) \to +\infty$ and $D(G(z)) \to -\infty$, exploding immediately.

### Q2 [Medium]: Compare WGAN-GP and Spectral Normalization. Why can't you use BatchNorm in a WGAN-GP critic?
Both enforce the 1-Lipschitz constraint required by Kantorovich-Rubinstein duality, via different mechanisms:
- **WGAN-GP** adds a soft penalty $\lambda (\|\nabla_{\hat{x}} D(\hat{x})\|_2 - 1)^2$ on interpolated points, requiring a second-order gradient pass (`create_graph=True`) that increases memory and step time.
- **Spectral Normalization** normalizes each layer's weight matrix by its largest singular value $\sigma(W)$ estimated via 1-step power iteration, guaranteeing a global Lipschitz bound $\le 1$ in $O(1)$ extra forward overhead with no double backward pass.

**BatchNorm breaks WGAN-GP** because the gradient penalty enforces $\|\nabla_{\hat{x}_i} D(\hat{x}_i)\|_2 = 1$ *independently per sample* $\hat{x}_i$. BatchNorm makes the critic's output for $\hat{x}_i$ a function of the batch mean and variance across all samples, corrupting the per-sample gradient norm. Use LayerNorm or Spectral Normalization instead.

**Cross-questions to expect:**
- *"Why does spectral norm use 1 power-iteration step per training step instead of exact SVD?"* — Weights change slowly each SGD step, so reusing the singular vectors $(u, v)$ from the previous step tracks $\sigma(W)$ accurately at negligible cost compared to $O(d^3)$ SVD.
- *"Can you combine Hinge loss with Spectral Normalization?"* — Yes—SNGAN, SAGAN, and BigGAN all pair Spectral Normalization with hinge loss ($\max(0, 1 - D(x)) + \max(0, 1 + D(G(z)))$) for fast, stable large-scale GAN training.

**Trap:** Assuming BatchNorm is harmless in any critic architecture. In WGAN-GP it directly invalidates the mathematical assumption behind the gradient penalty.

### Q3 [Hard]: You are tasked with shipping a 60 fps real-time neural avatar or video-filter model on a single consumer GPU (<16 ms frame budget). Would you choose a GAN or Diffusion, and how do you guard against mode collapse and FID traps?
At a hard $<16\text{ ms}$ single-frame latency budget, a **GAN (or GAN-distilled single-step generator)** is the natural choice because inference requires exactly **1 forward pass**, whereas standard diffusion or flow matching takes 15–50 iterative denoising passes (and $2\times$ passes with CFG). Even 1–4 step consistency/distilled diffusion models typically carry heavy UNet/DiT backbones that exceed 16 ms at HD resolution without aggressive quantization.

To train stably and evaluate honestly:
1. **Stabilize training:** Use Spectral Norm + Hinge loss (or non-saturating loss with R1 gradient penalty $\frac{\gamma}{2}\|\nabla_x D(x_{\text{real}})\|_2^2$), EMA of generator weights for inference, and StyleGAN-style mapping networks if latent manipulation is required.
2. **Avoid evaluation traps:** Never rely on FID alone on small sample counts ($N < 10\text{k}$ has severe positive bias) or domain-mismatched Inception features. Track **Precision & Recall** separately (to detect mode collapse via falling Recall immediately), **KID** (unbiased for smaller $N$), and identity-preservation metrics (e.g., ArcFace cosine similarity for avatars).

**Cross-questions to expect:**
- *"What if the latency budget relaxed to 200 ms?"* — Switch to Latent Diffusion / Flow Matching distilled to 4 steps (or ControlNet + LCM/FLUX-schnell), trading single-pass latency for vastly superior compositional robustness and zero mode collapse.
- *"How are GAN losses still used inside modern diffusion systems?"* — Inside **VQ-GAN / Latent Diffusion VAEs** (PatchGAN discriminator keeps decodes sharp) and **adversarial diffusion distillation** (ADD / SDXL-Turbo) where a discriminator teaches a 1–4 step diffusion student to produce crisp textures.

**Trap:** Repeating "diffusion killed GANs everywhere." Diffusion won offline and general-purpose synthesis, while adversarial discriminators remain foundational in perceptual autoencoders, super-resolution, and ultra-low-latency 1-step distillation.

---

## 7. Takeaways & Connections

- GANs replace intractable likelihoods with a learned discriminator, producing sharp single-pass samples at the cost of non-stationary minimax dynamics.
- Original minimax GANs saturate on disjoint data manifolds because $D_{\text{JS}}$ flattens to $\log 2$; **WGAN-GP** and **Spectral Normalization** restore informative gradients via 1-Lipschitz constraints.
- **FID** conflates sample fidelity and diversity—always monitor **Precision & Recall** separately to catch mode collapse early.
- **Next:** [03 — Diffusion Models & Flow Matching](03-diffusion-and-flow-matching.md) (how regression-based denoising and straight ODE paths replaced GANs for frontier image/video generation).
- **Related:** [01 — Autoencoders & VAEs](01-autoencoders-and-vaes.md) · [04 — Normalizing Flows & Autoregressive Models](04-normalizing-flows-and-autoregressive.md) · [CNNs & ResNets](../06-architectures/01-cnn-and-resnet.md) · [Architecture Selection](../06-architectures/04-gnn-and-architecture-selection.md).
