"""Lab 03 - LoRA from scratch in pure PyTorch.

    y = x W^T + (alpha / r) * x A^T B^T          W: (out, in) frozen
                                                  A: (r, in)  ~ small random
                                                  B: (out, r) = 0  at init

Because B starts at zero, the adapted model is *identical* to the base model at
step 0, so fine-tuning starts from a known-good point. Trainable params per
layer drop from out*in to r*(in+out).

Pairs with: ../11-fine-tuning-and-adaptation/03-lora-qlora-and-peft-mechanics.md
"""
from __future__ import annotations

import math
from typing import Collection

import torch
import torch.nn as nn


class LoRALinear(nn.Module):
    def __init__(
        self,
        base_linear: nn.Linear,
        r: int = 4,
        alpha: float = 8.0,
        *,
        rank: int | None = None,
    ) -> None:
        super().__init__()
        eff_rank = rank if rank is not None else r
        if eff_rank <= 0:
            raise ValueError("LoRA rank must be positive")
        self.base = base_linear
        for p in self.base.parameters():
            p.requires_grad_(False)  # frozen: no grads, no optimizer state for W
        self.r = eff_rank
        self.rank = eff_rank
        self.alpha = alpha
        self.scaling = alpha / eff_rank  # keeps update magnitude stable when you change r
        self.A = nn.Parameter(torch.empty(eff_rank, base_linear.in_features))
        self.B = nn.Parameter(torch.zeros(base_linear.out_features, eff_rank))
        # Kaiming init for A (as in the paper); B = 0 gives the identity-at-init property.
        nn.init.kaiming_uniform_(self.A, a=math.sqrt(5))
        self.merged = False

    def forward(self, x: torch.Tensor) -> torch.Tensor:
        out = self.base(x)
        if self.merged:
            return out
        # Compute (x A^T) first: cost r*(in+out) per token instead of forming the full delta.
        return out + self.scaling * (x @ self.A.T) @ self.B.T

    @torch.no_grad()
    def merge(self) -> None:
        """Fold the adapter into W: W' = W + (alpha/r) B A. Zero inference overhead."""
        if not self.merged:
            self.base.weight += self.scaling * (self.B @ self.A)
            self.merged = True

    @torch.no_grad()
    def unmerge(self) -> None:
        if self.merged:
            self.base.weight -= self.scaling * (self.B @ self.A)
            self.merged = False


def trainable_parameter_summary(model: nn.Module) -> dict[str, int | float]:
    """Return trainable, frozen, total parameter counts and trainable percentage."""
    total = sum(p.numel() for p in model.parameters())
    trainable = sum(p.numel() for p in model.parameters() if p.requires_grad)
    frozen = total - trainable
    return {
        "trainable": trainable,
        "frozen": frozen,
        "total": total,
        "trainable_pct": (100.0 * trainable / total) if total else 0.0,
    }


def count_params(model: nn.Module) -> tuple[int, int]:
    summary = trainable_parameter_summary(model)
    return int(summary["trainable"]), int(summary["total"])


def make_mlp(d: int = 32, h: int = 64) -> nn.Sequential:
    return nn.Sequential(nn.Linear(d, h), nn.ReLU(), nn.Linear(h, d))


def _replace_targeted_linears(
    module: nn.Module,
    target_names: set[str] | None,
    rank: int,
    alpha: float,
    prefix: str = "",
) -> None:
    for name, child in list(module.named_children()):
        if isinstance(child, LoRALinear):
            continue
        full_name = f"{prefix}.{name}" if prefix else name
        if isinstance(child, nn.Linear) and (
            target_names is None or name in target_names or full_name in target_names
        ):
            setattr(module, name, LoRALinear(child, rank=rank, alpha=alpha))
        else:
            _replace_targeted_linears(child, target_names, rank, alpha, full_name)


def apply_lora(
    model: nn.Module,
    target_names: Collection[str] | None = None,
    rank: int = 4,
    alpha: float = 8.0,
) -> nn.Module:
    """Freeze all base weights, then wrap matching nn.Linear modules with LoRALinear."""
    for p in model.parameters():
        p.requires_grad_(False)
    targets = set(target_names) if target_names is not None else None
    _replace_targeted_linears(model, targets, rank=rank, alpha=alpha)
    return model


def add_lora(model: nn.Module, r: int = 4, alpha: float = 8.0) -> nn.Module:
    """Convenience wrapper adapting every nn.Linear in `model`."""
    return apply_lora(model, target_names=None, rank=r, alpha=alpha)


def merge_lora(model: nn.Module) -> None:
    """Merge all LoRALinear adapters in `model` into their frozen base weights."""
    for mod in model.modules():
        if isinstance(mod, LoRALinear):
            mod.merge()


def train_lora(steps: int = 200, seed: int = 0) -> tuple[nn.Module, float, float]:
    """Adapt a frozen random MLP to a new target mapping. Returns (model, loss_before, loss_after)."""
    torch.manual_seed(seed)
    d = 32
    base = make_mlp(d)
    target = make_mlp(d)  # the "task" the frozen model must learn to imitate
    x = torch.randn(256, d)
    with torch.no_grad():
        y = target(x)
    model = apply_lora(base, target_names=None, rank=4, alpha=8.0)
    opt = torch.optim.Adam([p for p in model.parameters() if p.requires_grad], lr=1e-2)
    loss_fn = nn.MSELoss()
    first = loss_fn(model(x), y).item()
    for _ in range(steps):
        opt.zero_grad()
        loss = loss_fn(model(x), y)
        loss.backward()
        opt.step()
    return model, first, loss_fn(model(x), y).item()


class TinyAttentionProjections(nn.Module):
    """Minimal module illustrating selective targeting (`wq`, `wv` only)."""

    def __init__(self, d: int = 32) -> None:
        super().__init__()
        self.wq = nn.Linear(d, d, bias=False)
        self.wk = nn.Linear(d, d, bias=False)
        self.wv = nn.Linear(d, d, bias=False)
        self.wo = nn.Linear(d, d, bias=False)

    def forward(self, x: torch.Tensor) -> torch.Tensor:
        return self.wo(self.wq(x) + self.wk(x) + self.wv(x))


def demo() -> None:
    torch.manual_seed(0)
    full_summary = trainable_parameter_summary(make_mlp())
    adapted = apply_lora(make_mlp(), rank=4, alpha=8.0)
    lora_summary = trainable_parameter_summary(adapted)
    print(f"full fine-tune trainable: {full_summary['trainable']:,}")
    print(
        f"LoRA r=4 trainable:      {lora_summary['trainable']:,} of {lora_summary['total']:,} "
        f"({lora_summary['trainable_pct']:.1f}%)"
    )

    attn_proj = apply_lora(TinyAttentionProjections(32), target_names={"wq", "wv"}, rank=4, alpha=8.0)
    attn_summary = trainable_parameter_summary(attn_proj)
    print(
        f"selective (wq,wv) LoRA:  {attn_summary['trainable']:,} of {attn_summary['total']:,} "
        f"({attn_summary['trainable_pct']:.1f}%)"
    )

    model, before, after = train_lora()
    print(f"loss before {before:.4f} -> after {after:.4f}")
    x = torch.randn(8, 32)
    pre = model(x)
    merge_lora(model)
    post = model(x)
    print("max |merged - unmerged| =", (pre - post).abs().max().item())
    assert torch.allclose(pre, post, atol=1e-5)


if __name__ == "__main__":
    demo()
