---
module: "06 — Architectures"
topic: "CNNs and ResNets"
subtopic: "Spatial Equivariance, Receptive Fields, Bottlenecks, ConvNeXt, and Identity Skip Gradients"
prerequisites: ["../05-deep-learning-core/01-backpropagation.md", "../05-deep-learning-core/07-normalization.md"]
difficulty: "intermediate"
tags: ["cnn", "resnet", "convnext", "depthwise-separable", "receptive-field", "skip-connections"]
status: "unread"
---
# CNNs and Residual Networks

```mermaid
flowchart LR
    X["Input Tensor x (B, C_in, H, W)"] --> C1["1x1 Conv Compress (C_in -> C_mid)"]
    C1 --> C2["3x3 Spatial Conv (C_mid -> C_mid)"]
    C2 --> C3["1x1 Conv Expand (C_mid -> C_out)"]
    X -->|"Identity or 1x1 Stride Projection"| ADD["Element-wise Add (y = F(x) + x)"]
    C3 --> ADD
    ADD --> ACT["Activation Output"]
```

## 1. The Problem & Intuition

Feed a $224 \times 224 \times 3$ RGB image into a single fully connected hidden layer with $4{,}096$ units and you immediately burn $150{,}528 \times 4{,}096 \approx 616.6\text{M}$ parameters before learning a single semantic concept. Worse than the parameter explosion is the structural blindness: an MLP treats pixel $(0, 0)$ and pixel $(0, 1)$ identically to pixel $(0, 0)$ and pixel $(200, 200)$. If a cat's ear moves 20 pixels to the right, the MLP sees a brand-new input vector and must re-learn the ear detector from scratch at every coordinate.

Natural images obey two geometric priors that eliminate this waste:
1. **Locality:** Pixels within a small $3 \times 3$ neighborhood are strongly correlated and form local motifs (edges, corners, textures), whereas distant pixels interact mainly through composition of those motifs.
2. **Translation equivariance:** A horizontal edge detector useful at row 10 is the exact same detector needed at row 200. Sharing one $k \times k$ kernel across every $(i, j)$ spatial coordinate reduces parameters by orders of magnitude while guaranteeing that shifting the input shifts the feature map identically.

Yet stacking plain convolutional layers hits a second wall discovered during the VGG-to-ResNet transition: once depth passes roughly 20 layers, **training error itself gets worse**—not from overfitting, because validation and training loss rise together, and not solely from vanishing gradients, because BatchNorm already keeps forward activations normalized. A 56-layer plain network cannot even match a 20-layer network on CIFAR-10 because repeated compositions of nonlinearities fail to approximate simple identity mappings. **Residual connections** ($y = F(x) + x$) solve this degradation problem by making identity the effortless zero-weight baseline and giving gradients an unimpeded additive highway back to layer 1.

---

## 2. First-Principles Mechanics

### Discrete Convolution, Output Shapes, and Parameter Arithmetic

For an input feature map $X \in \mathbb{R}^{C_{\text{in}} \times H_{\text{in}} \times W_{\text{in}}}$, a 2D convolutional layer applies $C_{\text{out}}$ learned kernels of spatial size $k_h \times k_w$ across stride $s$ and zero-padding $p$ (typically square $k_h = k_w = k$):

$$H_{\text{out}} = \left\lfloor \frac{H_{\text{in}} + 2p - k}{s} \right\rfloor + 1, \qquad W_{\text{out}} = \left\lfloor \frac{W_{\text{in}} + 2p - k}{s} \right\rfloor + 1$$

Each output channel combines information across **all** $C_{\text{in}}$ input channels simultaneously. Including bias (typically omitted when followed immediately by BatchNorm, since BatchNorm subtracts the channel mean anyway), the parameter count and multiply-accumulate (MAC) FLOPs per forward pass are:

$$\text{Params} = C_{\text{out}} \cdot \left(C_{\text{in}} \cdot k^2 + \mathbb{1}_{\text{bias}}\right), \qquad \text{MACs} = H_{\text{out}} \cdot W_{\text{out}} \cdot C_{\text{out}} \cdot C_{\text{in}} \cdot k^2$$

Notice what a standard convolution couples together: **spatial filtering** ($k \times k$ neighborhood aggregation) and **channel mixing** ($C_{\text{in}} \to C_{\text{out}}$ linear projection) happen in one dense $k^2 C_{\text{in}} C_{\text{out}}$ tensor contraction.

### Equivariance vs. Invariance and Receptive Field Growth

A critical distinction separates convolutional layers from pooling layers:
- **Convolution is translation-equivariant:** If $T_\delta$ shifts an image by $\delta$ pixels, then $\text{Conv}(T_\delta(X)) = T_\delta(\text{Conv}(X))$ (up to boundary padding). Location is preserved—essential for object detection and segmentation.
- **Pooling and Global Average Pooling (GAP) build translation invariance:** $\text{MaxPool}$ over a $2 \times 2$ window discards sub-window coordinate shifts, and $\text{GAP}$ averages over the entire $H \times W$ map into a $C$-dimensional vector. Classification wants invariance; localization wants equivariance.

Because a single $3 \times 3$ kernel sees only 9 pixels, deep CNNs grow their **theoretical receptive field (RF)** by stacking layers and downsampling via stride $s > 1$:

$$\text{RF}_l = \text{RF}_{l-1} + (k_l - 1) \cdot j_{l-1}, \qquad j_l = j_{l-1} \cdot s_l$$

where $j_l$ is the cumulative stride (jump) at layer $l$, initialized at $\text{RF}_0 = 1, j_0 = 1$. Stacking two $3 \times 3$ stride-1 layers reaches $\text{RF}_2 = 1 + 2(1) + 2(1) = 5$—matching one $5 \times 5$ layer while using $2 \cdot 9 C^2 = 18 C^2$ parameters instead of $25 C^2$ ($28\%$ fewer) and inserting an extra nonlinearity. Keep in mind, however, that the **effective receptive field** (ERF) follows an approximate Gaussian concentrated near the center, scaling only as $O(\sqrt{L})$ rather than linearly as $O(L)$ unless dilated convolutions or larger kernels are introduced.

### Factorizing Convolutions: Bottlenecks, Depthwise Separable, and ConvNeXt

When feature maps grow wide ($C = 256$ or $512$), standard $3 \times 3$ blocks become prohibitively expensive. Three architectural factorizations solve this:

| Convolution Block | Operation Sequence | Parameters (no bias, $C_{\text{in}} = C_{\text{out}} = C$) | MACs Ratio vs. Dense $3\times 3$ | Core Tradeoff |
|---|---|---|---|---|
| **Standard $3\times 3$** | $3\times 3$ dense ($C \to C$) | $9C^2$ | $1.00\times$ | Highest capacity; expensive at large $C$ |
| **ResNet Bottleneck** | $1\times 1$ ($C \to C/4$) $\to 3\times 3$ ($C/4 \to C/4$) $\to 1\times 1$ ($C/4 \to C$) | $\frac{17}{16}C^2 \approx 1.06C^2$ | $\sim 0.12\times$ | Preserves high-dim residual stream while computing spatial conv in $C/4$ |
| **Depthwise Separable** | $3\times 3$ per-channel (`groups=C`) $\to 1\times 1$ ($C \to C$) | $9C + C^2$ | $\frac{1}{9} + \frac{1}{C} \approx 0.11\times$ | Extreme edge efficiency (MobileNet); weak cross-channel spatial mixing per step |
| **ConvNeXt Inverted Bottleneck** | $7\times 7$ depthwise ($C \to C$) $\to \text{LN} \to 1\times 1$ ($C \to 4C$) $\to \text{GELU} \to 1\times 1$ ($4C \to C$) | $49C + 8C^2$ | $\sim 0.89\times$ (plus wide ERF) | Matches ViT global inductive feel via $7\times 7$ depthwise + Transformer recipe |

**ConvNeXt (Liu et al., 2022)** demonstrated why Vision Transformers had appeared to surpass ResNets: when a ResNet-50 is modernized with a $4\times 4$ stride-4 patchify stem, depthwise $7 \times 7$ kernels, an inverted bottleneck ($C \to 4C \to C$), **LayerNorm** instead of BatchNorm, **GELU** instead of ReLU, and fewer normalization/activation layers per block, it matches or exceeds Swin Transformers at identical FLOPs—proving that macro-design and training recipes mattered as much as self-attention.

### Residual Identity Skip Connections and Gradient Flow

In a residual block, the output is formulated as:

$$\mathbf{y}_l = \mathbf{x}_l + \mathcal{F}(\mathbf{x}_l, \mathcal{W}_l)$$

Assuming matching dimensions (ignoring post-addition ReLU, as in Pre-Activation ResNet v2), applying this recursively from block $l$ to block $L$ yields:

$$\mathbf{x}_L = \mathbf{x}_l + \sum_{i=l}^{L-1} \mathcal{F}(\mathbf{x}_i, \mathcal{W}_i)$$

Differentiating the loss $\mathcal{L}$ with respect to early activation $\mathbf{x}_l$ gives the additive gradient decomposition:

$$\frac{\partial \mathcal{L}}{\partial \mathbf{x}_l} = \frac{\partial \mathcal{L}}{\partial \mathbf{x}_L} \left( \mathbf{I} + \frac{\partial}{\partial \mathbf{x}_l} \sum_{i=l}^{L-1} \mathcal{F}(\mathbf{x}_i, \mathcal{W}_i) \right)$$

Even if the residual branch gradients shrink toward zero across dozens of layers, the identity matrix $\mathbf{I}$ guarantees that $\frac{\partial \mathcal{L}}{\partial \mathbf{x}_L}$ propagates directly back to $\mathbf{x}_l$ unaltered. Notice also the optimization geometry: if the ideal function for an extra block is close to identity, driving $\mathcal{W}_l \to 0$ so $\mathcal{F}(\mathbf{x}_l) \approx 0$ is trivial compared to tuning a deep stack of nonlinearities to output $\mathbf{x}_l$ directly.

When spatial resolution halves ($s=2$) or channel depth changes ($C_{\text{in}} \ne C_{\text{out}}$), direct addition fails due to shape mismatch. The skip path inserts a $1 \times 1$ projection convolution with stride $s$ (`nn.Conv2d(C_in, C_out, 1, stride=s, bias=False)` + BatchNorm) to align dimensions.

---

## 3. Worked Numerical / Trace Example

Consider an input feature map of shape $(B=1, C_{\text{in}}=256, H=56, W=56)$ passing through three candidate blocks that output $(1, 256, 56, 56)$ (no bias terms, since BatchNorm follows):

1. **Two Standard $3 \times 3$ Convolutions (ResNet BasicBlock at $C=256$):**
   - Layer 1: $256 \times 256 \times 3 \times 3 = 589{,}824$ params.
   - Layer 2: $256 \times 256 \times 3 \times 3 = 589{,}824$ params.
   - **Total params:** $1{,}179{,}648$.
   - **Total MACs:** $56 \times 56 \times 1{,}179{,}648 = 3{,}699{,}376{,}128 \approx 3.70\text{ GFLOPs}$ (MACs).

2. **ResNet-50 Bottleneck ($256 \to 64 \to 64 \to 256$):**
   - $1 \times 1$ compress ($256 \to 64$): $256 \times 64 \times 1^2 = 16{,}384$ params.
   - $3 \times 3$ spatial ($64 \to 64$): $64 \times 64 \times 3^2 = 36{,}864$ params.
   - $1 \times 1$ expand ($64 \to 256$): $64 \times 256 \times 1^2 = 16{,}384$ params.
   - **Total params:** $16{,}384 + 36{,}864 + 16{,}384 = 69{,}632$ (**$16.9\times$ fewer parameters** than BasicBlock!).
   - **Total MACs:** $56 \times 56 \times 69{,}632 = 218{,}365{,}952 \approx 0.218\text{ GMACs}$.

3. **Depthwise Separable $3 \times 3$ ($256 \to 256$):**
   - Depthwise $3 \times 3$ (`groups=256`): $256 \times 1 \times 3^2 = 2{,}304$ params.
   - Pointwise $1 \times 1$ ($256 \to 256$): $256 \times 256 \times 1^2 = 65{,}536$ params.
   - **Total params:** $2{,}304 + 65{,}536 = 67{,}840$ (**$8.7\times$ fewer** than a single dense $3 \times 3$ layer of $589{,}824$ params; exact ratio $1/9 + 1/256 = 0.115$).

**Receptive Field Trace:** Suppose stage 1 applies a $7 \times 7$ conv ($s=2$), followed by $3 \times 3$ max-pool ($s=2$), followed by a $3 \times 3$ conv ($s=1$):
- After Layer 1 ($k_1=7, s_1=2, j_0=1$): $\text{RF}_1 = 1 + (7-1)\cdot 1 = 7$, $j_1 = 1 \cdot 2 = 2$.
- After Pool 2 ($k_2=3, s_2=2, j_1=2$): $\text{RF}_2 = 7 + (3-1)\cdot 2 = 11$, $j_2 = 2 \cdot 2 = 4$.
- After Layer 3 ($k_3=3, s_3=1, j_2=4$): $\text{RF}_3 = 11 + (3-1)\cdot 4 = 19$, $j_3 = 4 \cdot 1 = 4$.
Each pixel in the stage-2 feature map integrates a $19 \times 19$ input patch.

---

## 4. Minimal Production / Reference Pattern

```python
from __future__ import annotations

import torch
import torch.nn as nn


class DepthwiseSeparableConv(nn.Module):
    """Factorizes spatial filtering (depthwise) and channel mixing (pointwise)."""

    def __init__(self, in_channels: int, out_channels: int, stride: int = 1) -> None:
        super().__init__()
        self.depthwise = nn.Conv2d(
            in_channels,
            in_channels,
            kernel_size=3,
            stride=stride,
            padding=1,
            groups=in_channels,
            bias=False,
        )
        self.bn1 = nn.BatchNorm2d(in_channels)
        self.pointwise = nn.Conv2d(in_channels, out_channels, kernel_size=1, bias=False)
        self.bn2 = nn.BatchNorm2d(out_channels)
        self.act = nn.GELU()

    def forward(self, x: torch.Tensor) -> torch.Tensor:
        x = self.act(self.bn1(self.depthwise(x)))
        return self.act(self.bn2(self.pointwise(x)))


class ResNetBottleneck(nn.Module):
    """ResNet-50 style 1x1 -> 3x3 -> 1x1 bottleneck with optional stride-2 projection skip."""

    def __init__(self, in_channels: int, bottleneck_channels: int, stride: int = 1) -> None:
        super().__init__()
        out_channels = bottleneck_channels * 4
        self.conv1 = nn.Conv2d(in_channels, bottleneck_channels, kernel_size=1, bias=False)
        self.bn1 = nn.BatchNorm2d(bottleneck_channels)
        self.conv2 = nn.Conv2d(
            bottleneck_channels,
            bottleneck_channels,
            kernel_size=3,
            stride=stride,
            padding=1,
            bias=False,
        )
        self.bn2 = nn.BatchNorm2d(bottleneck_channels)
        self.conv3 = nn.Conv2d(bottleneck_channels, out_channels, kernel_size=1, bias=False)
        self.bn3 = nn.BatchNorm2d(out_channels)
        self.relu = nn.ReLU(inplace=True)

        # Zero-init last BN gamma so residual blocks start near identity at initialization.
        nn.init.zeros_(self.bn3.weight)

        if stride != 1 or in_channels != out_channels:
            self.shortcut: nn.Module = nn.Sequential(
                nn.Conv2d(in_channels, out_channels, kernel_size=1, stride=stride, bias=False),
                nn.BatchNorm2d(out_channels),
            )
        else:
            self.shortcut = nn.Identity()

    def forward(self, x: torch.Tensor) -> torch.Tensor:
        out = self.relu(self.bn1(self.conv1(x)))
        out = self.relu(self.bn2(self.conv2(out)))
        out = self.bn3(self.conv3(out))
        return self.relu(out + self.shortcut(x))


class ConvNeXtBlock(nn.Module):
    """Modern CNN block: 7x7 depthwise conv + LayerNorm + 4x inverted bottleneck + GELU."""

    def __init__(self, dim: int, expansion: int = 4) -> None:
        super().__init__()
        self.dwconv = nn.Conv2d(dim, dim, kernel_size=7, padding=3, groups=dim)
        self.norm = nn.LayerNorm(dim, eps=1e-6)
        self.pwconv1 = nn.Linear(dim, expansion * dim)
        self.act = nn.GELU()
        self.pwconv2 = nn.Linear(expansion * dim, dim)

    def forward(self, x: torch.Tensor) -> torch.Tensor:
        residual = x
        x = self.dwconv(x)
        x = x.permute(0, 2, 3, 1)  # (B, C, H, W) -> (B, H, W, C) for LayerNorm/Linear
        x = self.norm(x)
        x = self.pwconv2(self.act(self.pwconv1(x)))
        x = x.permute(0, 3, 1, 2)
        return residual + x
```

---

## 5. Failure Modes, Tradeoffs & Reality

| Failure Mode | Symptom | Root Cause | Fix |
|---|---|---|---|
| **BatchNorm small-batch collapse** | Training loss oscillates or eval accuracy drops sharply on detection/segmentation | Per-batch mean/variance is noisy when $B \le 4$ (common for high-res detection) | Freeze BN stats, use `SyncBatchNorm` across GPUs, or switch to `GroupNorm`/`LayerNorm` |
| **Missing `model.eval()` at inference** | Inference predictions fluctuate wildly with batch size or fail on `B=1` | `BatchNorm2d` still uses single-sample batch stats instead of running averages | Call `model.eval()` and `torch.inference_mode()` before evaluation |
| **Stride-2 info loss on small objects** | Small objects ($<32\times 32$ px) vanish in deep layers despite high ImageNet Top-1 | Aggressive early stride + pooling shrinks a $16\times 16$ object below 1 pixel | Use dilated convolutions, FPN lateral connections, or smaller stem stride |
| **Degradation / unaligned skip shape** | Runtime shape mismatch or gradient blockage through skip path | Projection shortcut omitted when `stride=2` or `C_in != C_out`, or nonlinearity placed on identity path | Use $1\times 1$ stride-$s$ projection; keep skip addition clean (Pre-Act or zero-init $\gamma$) |
| **Broken equivariance via position-dependent data** | CNN generalizes poorly on ECGs, centered portraits, or spectrograms | Translation equivariance discards absolute coordinate info (e.g., frequency axis in spectrograms) | Append coordinate channels (`CoordConv`) or use ViT/Transformer positional encodings |

**What breaks first in practice:** On high-resolution medical or satellite tasks ($1024 \times 1024$), GPU memory forces micro-batches of $B = 2$ or $B = 4$. Standard `BatchNorm2d` estimates noisy variances from 2 images and silently destabilizes training—replacing BatchNorm with `GroupNorm` (32 groups) or `LayerNorm` (as in ConvNeXt) fixes the collapse without changing FLOPs. A close second is forgetting that **ReLU after the residual addition** (`relu(out + x)`) clips negative skip signals; in very deep ResNets ($>100$ layers), Pre-Activation (`BN -> ReLU -> Conv` inside $F$, raw `out + x` on the highway) keeps the identity path strictly linear.

---

## 6. Interview Angles

### [Easy] Why does a CNN vastly outperform an MLP on images, and what is the difference between translation equivariance and translation invariance?

A CNN embeds two inductive biases directly into the layer topology: local receptive fields (nearby pixels share structure) and weight sharing across coordinates (the same kernel scans everywhere). An MLP on a $224\times 224\times 3$ image needs $150{,}528$ weights per hidden neuron and must re-learn edge detectors at every pixel coordinate. **Translation equivariance** (convolution) means shifting the input shifts the output feature map by the same offset—preserving *where* objects are. **Translation invariance** (max-pooling, global average pooling) means small input shifts leave the output unchanged—useful for classification, harmful if overused before localization heads.

**Cross-questions to expect:**
- *When is translation equivariance actually harmful?* -> When absolute coordinates carry class semantics, such as frequency bins along the y-axis of an audio spectrogram, centered medical scans, or UI screenshots; solutions include `CoordConv` or positional embeddings.
- *Why do two stacked $3 \times 3$ convs beat one $5 \times 5$ conv?* -> Identical $5 \times 5$ receptive field, $18C^2$ vs. $25C^2$ parameters ($28\%$ reduction), and an extra nonlinearity between layers.

**Trap:** Calling convolution itself "translation invariant." Convolution is *equivariant*; pooling and GAP create *invariance*.

### [Medium] Explain the degradation problem and derive mathematically why ResNet's $y = F(x) + x$ solves it.

Plain networks deeper than ~20 layers suffer higher **training** error than shallower counterparts—meaning optimization failed, not generalization. Even though extra layers could theoretically represent the identity mapping $H(x) = x$, gradient descent struggles to tune stacked nonlinearities to act as identity. Reformulating the block as $y = F(x) + x$ makes identity trivial ($F(x) = 0$ via zero-initialized weights or small updates). Backpropagating across $L - l$ blocks gives $\frac{\partial \mathcal{L}}{\partial x_l} = \frac{\partial \mathcal{L}}{\partial x_L}\left(I + \frac{\partial}{\partial x_l}\sum_{i=l}^{L-1} F(x_i)\right)$: the $I$ term ensures gradient signal passes straight back even when $\frac{\partial F}{\partial x}$ attenuates.

**Cross-questions to expect:**
- *What happens on the skip branch when spatial size halves or channels double?* -> Direct addition fails on mismatched shapes, so a learned $1\times 1$ conv with `stride=2` projects $x$ to match $F(x)$'s dimensions.
- *Why initialize the last BatchNorm scale $\gamma = 0$ in a ResNet bottleneck?* -> Each block starts as an exact identity $y = x$, allowing much deeper networks to train smoothly from step 0.

**Trap:** Saying "ResNet prevents overfitting." Skip connections fix *optimization degradation* (training error), not overfitting.

### [Hard] Compare a ResNet-50 bottleneck, a MobileNet depthwise-separable block, and a ConvNeXt block in compute, receptive field, and inductive bias.

At $C = 256$, a ResNet-50 bottleneck projects down to $C/4 = 64$ channels via $1 \times 1$, runs a $3 \times 3$ dense conv, and expands back ($69{,}632$ params), keeping a wide $256$-channel residual highway while running spatial filtering in low dimension. Depthwise-separable convolution decouples spatial filtering ($3\times 3$, `groups=C`) from channel mixing ($1\times 1$), cutting params and MACs by $\sim 8\text{–}9\times$ ($1/k^2 + 1/C$) at the cost of weaker immediate cross-channel spatial interactions. ConvNeXt inverts the bottleneck ($C \to 4C \to C$), expands the depthwise kernel to $7 \times 7$ (greatly enlarging the effective receptive field), replaces BatchNorm with LayerNorm and ReLU with GELU, and achieves ViT-level accuracy without quadratic self-attention.

**Cross-questions to expect:**
- *Why can depthwise convolutions actually run slower than dense convolutions on some GPUs despite $8\times$ fewer FLOPs?* -> Depthwise conv has low arithmetic intensity (few FLOPs per byte loaded from HBM), making it **memory-bandwidth bound** on GPUs unless fused kernels are used.
- *How does effective receptive field differ from theoretical receptive field?* -> Theoretical RF grows linearly with stacked $3\times 3$ layers, but central pixels contribute exponentially more paths, so the effective RF decays roughly as a Gaussian of radius $O(\sqrt{L})$.

**Trap:** Assuming fewer FLOPs always means lower wall-clock latency; memory-bound depthwise ops and batch-size bottlenecks often dominate GPU runtime.

---

## 7. Takeaways & Connections

- **Convolution = locality + weight sharing (equivariance)**; **Pooling/GAP = local/global invariance**. Choose according to whether downstream tasks need coordinates (detection/segmentation) or global labels (classification).
- **Factorization buys scale:** $1\times 1$ bottlenecks compress channels before $3\times 3$ spatial ops; depthwise-separable convolutions cut FLOPs $\sim 9\times$; ConvNeXt combines $7\times 7$ depthwise kernels with inverted bottlenecks and LayerNorm.
- **Identity skips ($y = x + F(x)$) eliminate degradation** by creating an additive gradient term $I$ and making zero-residual identity the initialization baseline.
- **Next in this module:** [02 — RNN, LSTM, and GRU](02-rnn-lstm-gru.md) applies the same gradient-highway intuition across *time* rather than depth; [04 — GNNs and Architecture Selection](04-gnn-and-architecture-selection.md) contrasts CNN grid priors with irregular graph topology.
- **Vision domain deep dives:** [02 — CV Foundations: CNNs & ViTs](../07-domains/02-cv-foundations-cnns-and-vits.md) and [03 — Object Detection & Segmentation](../07-domains/03-object-detection-and-segmentation.md) cover ViT comparisons, FPNs, U-Net, and Mask2Former.
- **Training mechanics:** [07 — Normalization](../05-deep-learning-core/07-normalization.md) and [10 — Transfer Learning](../05-deep-learning-core/10-transfer-learning.md) cover BatchNorm vs. LayerNorm/GroupNorm and fine-tuning pretrained CNN backbones.
