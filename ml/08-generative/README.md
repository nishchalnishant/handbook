---
module: "08 — Generative Models"
topic: "Overview"
subtopic: "VAEs, GANs, Diffusion, Flow Matching, Normalizing Flows & Autoregressive Models"
prerequisites: ["../01-math-foundations/02-probability-and-distributions.md", "../05-deep-learning-core/05-loss-functions.md"]
difficulty: "intermediate"
tags: ["generative", "vae", "gan", "diffusion", "flow-matching", "normalizing-flows", "autoregressive", "index"]
status: "unread"
---

# 08 — Generative Models

Generative modeling learns a data distribution $p_{\text{data}}(x)$ (or conditional $p_{\text{data}}(x \mid c)$) well enough to synthesize new, coherent samples rather than merely predicting a label. Every major model family trades off three competing goals—**Sample Quality**, **Exact Likelihood / Mode Coverage**, and **Sampling Speed**—and each resolves that trade-off through a different mathematical trick.

| Lesson | Core Topics Covered | Key Mathematical Object |
| :--- | :--- | :--- |
| [01 — Autoencoders & VAEs](01-autoencoders-and-vaes.md) | Undercomplete/denoising/contractive/sparse AEs, ELBO derivation, reparameterization trick, posterior collapse, $\beta$-VAE, VQ-VAE STE & EMA | $\mathcal{L}_{\text{ELBO}} = \mathbb{E}_q[\log p(x \mid z)] - D_{\text{KL}}(q(z \mid x) \,\|\, p(z))$ |
| [02 — Generative Adversarial Networks](02-gans.md) | Minimax vs. Jensen-Shannon vanishing gradient proof, WGAN-GP Kantorovich-Rubinstein duality, Spectral Normalization, StyleGAN mapping, FID & Precision/Recall | $W_1(p_r, p_g) = \sup_{\|f\|_L \le 1} \mathbb{E}_{p_r}[f] - \mathbb{E}_{p_g}[f]$ |
| [03 — Diffusion Models & Flow Matching](03-diffusion-and-flow-matching.md) | Closed-form forward noising, DDPM vs. DDIM ODE, score matching, Classifier-Free Guidance, Rectified Flow, Consistency Models, Latent Diffusion & DiT | $x_t = (1-t)x_0 + t x_1,\quad \mathcal{L}_{\text{FM}} = \|v_\theta(x_t, t) - (x_1 - x_0)\|_2^2$ |
| [04 — Normalizing Flows & Autoregressive](04-normalizing-flows-and-autoregressive.md) | Change of variables, RealNVP/Glow affine coupling, CNFs, PixelCNN masked convs, KV-cached AR factorization, OOD likelihood paradox, Trilemma | $\log p_X(x) = \log p_Z(f^{-1}(x)) + \log\|\det J_{f^{-1}}\|$ |
| [06 — Synthetic Tabular Data & CTGAN](06-synthetic-tabular-data-ctgan.md) | CTGAN mode-specific normalisation, conditional sampling, constraints, fidelity/utility/privacy gates |

## How to Study This Module

1. **Follow the causal progression (`01` $\to$ `04`):** Start with VAEs (`01`) to understand latent bottlenecks and perceptual compression (which Diffusion still relies on today). Read GANs (`02`) to see why minimax games yield crisp 1-pass synthesis yet break on mode coverage and scaling. Move to Diffusion & Flow Matching (`03`) to see how $L_2$ regression over straight ODE paths conquered image/video generation. Finish with Flows & Autoregressive models (`04`) when you need exact log-likelihoods and want to connect image/audio generation to LLM decoding physics.
2. **Watch the terminology trap:** **Normalizing Flows** (`04`, invertible bijections with tractable Jacobians) and **Flow Matching / Rectified Flow** (`03`, simulation-free ODE velocity regression) share the word "flow" yet are completely different training algorithms with opposite architectural constraints.
3. **Production Multimodal & LLM Deep-Dives:**
   - [Image & Video Generation & Understanding](../../ai-engineering/16-multimodal-and-voice-ai/02-image-and-video-generation-and-understanding.md) — FLUX/SD3, ControlNet/LoRA workflows, video spacetime attention, and C2PA/SynthID watermarking.
   - [Architecture Selection](../06-architectures/04-gnn-and-architecture-selection.md) — choosing between classical ML, CNNs, Transformers, VAEs, GANs, and Diffusion in system design interviews.
