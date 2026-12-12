"""Lab 02 - Attention, RoPE, RMSNorm, SwiGLU, GQA, KV cache, BERT vs GPT.

    Attention(Q, K, V) = softmax(Q K^T / sqrt(d_k) + mask) V
    RoPE:    rotate each (x_i, x_{i+d/2}) pair by angle  pos * theta_i,  theta_i = base^(-2i/d)
             => <rope(q, m), rope(k, n)> depends only on (m - n)
    RMSNorm: y = x / sqrt(mean(x^2) + eps) * g
    SwiGLU:  FFN(x) = W_down( silu(W_gate x) * (W_up x) )

Mask convention: bool tensor with True = "may attend" (0/1 numeric masks are
also accepted, where 1 = "may attend" and 0 = masked).

Pairs with: ../08-transformer-and-nlp-foundations/03-self-attention-and-multi-head-attention.md,
            ../08-transformer-and-nlp-foundations/04-transformer-block-internals.md,
            ../08-transformer-and-nlp-foundations/05-positional-encodings-and-context-extension.md,
            ../09-model-architectures-and-families/01-bert-vs-gpt-vs-t5-architectures.md,
            ../09-model-architectures-and-families/02-memory-efficient-attention-and-kv-cache.md
"""
from __future__ import annotations

import math

import torch
import torch.nn as nn
import torch.nn.functional as F


# ---------------------------------------------------------------- attention
def scaled_dot_product_attention(
    q: torch.Tensor,
    k: torch.Tensor,
    v: torch.Tensor,
    mask: torch.Tensor | None = None,
) -> tuple[torch.Tensor, torch.Tensor]:
    """q: (..., Tq, d), k/v: (..., Tk, d), mask broadcastable to (..., Tq, Tk).

    Dividing by sqrt(d) keeps score variance ~1; without it softmax saturates
    as d grows and gradients vanish.
    """
    scores = q @ k.transpose(-2, -1) / math.sqrt(q.shape[-1])
    if mask is not None:
        keep = mask if mask.dtype == torch.bool else (mask != 0)
        scores = scores.masked_fill(~keep, float("-inf"))  # -inf -> exactly 0 weight
    weights = torch.softmax(scores, dim=-1)
    return weights @ v, weights


def causal_mask(t_q: int, t_k: int | None = None, device: torch.device | None = None) -> torch.Tensor:
    """Lower-triangular; with a cache, queries are the *last* t_q of t_k positions."""
    t_k = t_k or t_q
    return torch.ones(t_q, t_k, dtype=torch.bool, device=device).tril(diagonal=t_k - t_q)


def padding_mask(lengths: torch.Tensor, t: int) -> torch.Tensor:
    """(B, 1, 1, T): True for real tokens. Applied on the *key* axis so no query
    ever attends to padding (and no softmax row is fully masked)."""
    return (torch.arange(t, device=lengths.device)[None, :] < lengths[:, None])[:, None, None, :]


# --------------------------------------------------------------------- RoPE
def rope_angles(
    positions: torch.Tensor,
    d: int,
    base: float = 10000.0,
) -> tuple[torch.Tensor, torch.Tensor]:
    """cos/sin tables of shape (T, d/2) for integer `positions` (T,)."""
    if d % 2 != 0:
        raise ValueError(f"RoPE dimension must be even, got {d}")
    inv_freq = base ** (-torch.arange(0, d, 2, device=positions.device).float() / d)
    ang = positions.float()[:, None] * inv_freq[None, :]
    return ang.cos(), ang.sin()


def apply_rope(
    x: torch.Tensor,
    seq_offset: int | torch.Tensor = 0,
    base: float = 10000.0,
) -> torch.Tensor:
    """Apply rotary position embeddings along axis -2 (sequence length T).

    x: (..., T, d). `seq_offset` may be an integer offset (producing positions
    [seq_offset, ..., seq_offset + T - 1]) or an explicit 1D tensor of positions.
    """
    t, d = x.shape[-2], x.shape[-1]
    if isinstance(seq_offset, torch.Tensor):
        positions = seq_offset.to(x.device)
    else:
        positions = torch.arange(seq_offset, seq_offset + t, device=x.device)
    cos, sin = rope_angles(positions, d, base=base)
    x1, x2 = x[..., : d // 2], x[..., d // 2 :]
    return torch.cat([x1 * cos - x2 * sin, x1 * sin + x2 * cos], dim=-1)


def rope_relative_check(d: int = 16, seed: int = 0) -> float:
    """Max deviation of q.k scores between (m, n) and (m+s, n+s). Should be ~0:
    rotating both by the same extra angle cancels, so only m - n matters."""
    g = torch.Generator().manual_seed(seed)
    q, k = torch.randn(d, generator=g), torch.randn(d, generator=g)

    def score(m: int, n: int) -> float:
        qm = apply_rope(q[None], seq_offset=m)[0]
        kn = apply_rope(k[None], seq_offset=n)[0]
        return (qm @ kn).item()

    base = score(5, 2)
    return max(abs(score(5 + s, 2 + s) - base) for s in (1, 7, 100, 1000))


# ------------------------------------------------------------ norm and FFN
class RMSNorm(nn.Module):
    """Like LayerNorm minus mean-centering and bias: cheaper, works as well in practice."""

    def __init__(self, d: int, eps: float = 1e-6) -> None:
        super().__init__()
        self.g = nn.Parameter(torch.ones(d))
        self.eps = eps

    def forward(self, x: torch.Tensor) -> torch.Tensor:
        return x * torch.rsqrt(x.pow(2).mean(-1, keepdim=True) + self.eps) * self.g


class SwiGLU(nn.Module):
    """Gated FFN. Hidden size ~ (8/3) d keeps params equal to a 4d GELU FFN (3 matrices vs 2)."""

    def __init__(self, d: int, hidden: int) -> None:
        super().__init__()
        self.gate = nn.Linear(d, hidden, bias=False)
        self.up = nn.Linear(d, hidden, bias=False)
        self.down = nn.Linear(hidden, d, bias=False)

    def forward(self, x: torch.Tensor) -> torch.Tensor:
        return self.down(F.silu(self.gate(x)) * self.up(x))


# ------------------------------------------------------------- GQA + block
class GroupedQueryAttention(nn.Module):
    """n_heads query heads share n_kv_heads K/V heads (n_kv=1: MQA, n_kv=n_heads: MHA).

    KV-cache size per token = 2 * n_kv * head_dim * layers, so GQA shrinks it by n_heads/n_kv.
    Returns `(output, present_kv)` where `present_kv = (k, v)` is cached *before* KV expansion.
    """

    def __init__(self, d: int, n_heads: int, n_kv_heads: int, use_rope: bool = True) -> None:
        super().__init__()
        assert d % n_heads == 0 and n_heads % n_kv_heads == 0
        self.h = n_heads
        self.kv = n_kv_heads
        self.hd = d // n_heads
        self.use_rope = use_rope
        self.wq = nn.Linear(d, n_heads * self.hd, bias=False)
        self.wk = nn.Linear(d, n_kv_heads * self.hd, bias=False)
        self.wv = nn.Linear(d, n_kv_heads * self.hd, bias=False)
        self.wo = nn.Linear(n_heads * self.hd, d, bias=False)

    def forward(
        self,
        x: torch.Tensor,
        mask: torch.Tensor | None = None,
        seq_offset: int | None = None,
        past_kv: tuple[torch.Tensor, torch.Tensor] | None = None,
    ) -> tuple[torch.Tensor, tuple[torch.Tensor, torch.Tensor]]:
        B, T, _ = x.shape
        q = self.wq(x).view(B, T, self.h, self.hd).transpose(1, 2)
        k = self.wk(x).view(B, T, self.kv, self.hd).transpose(1, 2)
        v = self.wv(x).view(B, T, self.kv, self.hd).transpose(1, 2)

        offset = past_kv[0].shape[2] if (seq_offset is None and past_kv is not None) else (seq_offset or 0)
        if self.use_rope:
            q = apply_rope(q, seq_offset=offset)
            k = apply_rope(k, seq_offset=offset)  # K is cached *after* rotation

        if past_kv is not None:
            k_past, v_past = past_kv
            k = torch.cat([k_past, k], dim=2)
            v = torch.cat([v_past, v], dim=2)
        present_kv = (k, v)

        rep = self.h // self.kv  # expand shared KV heads to match query heads
        k_exp = k.repeat_interleave(rep, dim=1)
        v_exp = v.repeat_interleave(rep, dim=1)
        out, _ = scaled_dot_product_attention(q, k_exp, v_exp, mask)
        return self.wo(out.transpose(1, 2).reshape(B, T, -1)), present_kv


class GQAttention(GroupedQueryAttention):
    """Compatibility adapter accepting a mutable `cache` dict and returning only `out`."""

    def forward(  # type: ignore[override]
        self,
        x: torch.Tensor,
        mask: torch.Tensor | None = None,
        start_pos: int = 0,
        cache: dict[str, torch.Tensor] | None = None,
    ) -> torch.Tensor:
        past_kv = (cache["k"], cache["v"]) if (cache is not None and "k" in cache) else None
        out, (k, v) = super().forward(x, mask=mask, seq_offset=start_pos, past_kv=past_kv)
        if cache is not None:
            cache["k"], cache["v"] = k, v
        return out


class Block(nn.Module):
    """Pre-norm block: x + Attn(Norm(x)), then x + FFN(Norm(x))."""

    def __init__(self, d: int, n_heads: int, n_kv: int, use_rope: bool = True) -> None:
        super().__init__()
        self.n1, self.n2 = RMSNorm(d), RMSNorm(d)
        self.attn = GroupedQueryAttention(d, n_heads, n_kv, use_rope)
        self.ffn = SwiGLU(d, int(8 * d / 3))

    def forward(
        self,
        x: torch.Tensor,
        mask: torch.Tensor | None = None,
        seq_offset: int = 0,
        past_kv: tuple[torch.Tensor, torch.Tensor] | None = None,
    ) -> tuple[torch.Tensor, tuple[torch.Tensor, torch.Tensor]]:
        attn_out, present_kv = self.attn(self.n1(x), mask=mask, seq_offset=seq_offset, past_kv=past_kv)
        x = x + attn_out
        x = x + self.ffn(self.n2(x))
        return x, present_kv


class MinimalGPTDecoder(nn.Module):
    """GPT-style decoder: causal mask, RoPE + GQA, next-token logits, optional KV cache."""

    def __init__(self, vocab: int = 64, d: int = 32, n_layers: int = 2, n_heads: int = 4, n_kv: int = 2) -> None:
        super().__init__()
        self.emb = nn.Embedding(vocab, d)
        self.blocks = nn.ModuleList(Block(d, n_heads, n_kv, use_rope=True) for _ in range(n_layers))
        self.norm = RMSNorm(d)
        self.head = nn.Linear(d, vocab, bias=False)

    def forward(
        self,
        ids: torch.Tensor,
        past_kvs: list[tuple[torch.Tensor, torch.Tensor]] | None = None,
        return_kv: bool = False,
    ):
        x = self.emb(ids)
        T = ids.shape[1]
        past_len = past_kvs[0][0].shape[2] if past_kvs is not None else 0
        mask = causal_mask(T, past_len + T, device=ids.device)
        next_kvs: list[tuple[torch.Tensor, torch.Tensor]] = []
        for i, blk in enumerate(self.blocks):
            layer_past = past_kvs[i] if past_kvs is not None else None
            x, present_kv = blk(x, mask=mask, seq_offset=past_len, past_kv=layer_past)
            next_kvs.append(present_kv)
        logits = self.head(self.norm(x))
        return (logits, next_kvs) if return_kv else logits

    @torch.no_grad()
    def generate(
        self,
        prompt: torch.Tensor,
        n_new: int,
        use_kv_cache: bool | None = None,
        *,
        use_cache: bool | None = None,
    ) -> tuple[torch.Tensor, torch.Tensor]:
        """Greedy decode. Returns (tokens, per-step last-position logits)."""
        cached = use_kv_cache if use_kv_cache is not None else (use_cache if use_cache is not None else True)
        ids = prompt.clone()
        step_logits: list[torch.Tensor] = []
        past_kvs: list[tuple[torch.Tensor, torch.Tensor]] | None = None
        for step in range(n_new):
            if cached:
                inp = ids if step == 0 else ids[:, -1:]
                logits, past_kvs = self(inp, past_kvs=past_kvs, return_kv=True)
            else:
                logits = self(ids)  # recompute everything: O(T^2) work per step
            step_logits.append(logits[:, -1])
            ids = torch.cat([ids, logits[:, -1].argmax(-1, keepdim=True)], dim=1)
        return ids, torch.stack(step_logits, dim=1)


TinyDecoder = MinimalGPTDecoder


# ------------------------------------------------------- BERT vs GPT demo
class MinimalBERTEncoder(nn.Module):
    """BERT-style encoder: bidirectional (padding mask only, no causal mask).
    Uses RoPE-free blocks plus learned absolute positions, as BERT does."""

    def __init__(self, vocab: int = 64, d: int = 32, n_layers: int = 2, n_heads: int = 4, max_len: int = 64) -> None:
        super().__init__()
        self.emb = nn.Embedding(vocab, d)
        self.pos = nn.Embedding(max_len, d)
        self.blocks = nn.ModuleList(Block(d, n_heads, n_heads, use_rope=False) for _ in range(n_layers))

    def forward(self, ids: torch.Tensor, lengths: torch.Tensor | None = None) -> torch.Tensor:
        B, T = ids.shape
        if lengths is None:
            lengths = torch.full((B,), T, dtype=torch.long, device=ids.device)
        x = self.emb(ids) + self.pos(torch.arange(T, device=ids.device))[None]
        mask = padding_mask(lengths, T)  # no causal mask: every token sees every real token
        for blk in self.blocks:
            x, _ = blk(x, mask=mask)
        return x

    @staticmethod
    def cls_pool(h: torch.Tensor) -> torch.Tensor:
        return cls_pool(h)

    @staticmethod
    def mean_pool(h: torch.Tensor, lengths: torch.Tensor) -> torch.Tensor:
        return mean_pool(h, lengths)


TinyEncoder = MinimalBERTEncoder


def cls_pool(h: torch.Tensor) -> torch.Tensor:
    """BERT's classification head reads position 0 ([CLS])."""
    return h[:, 0]


def mean_pool(h: torch.Tensor, lengths: torch.Tensor) -> torch.Tensor:
    """Masked mean: padding tokens must not dilute the sentence representation."""
    m = (torch.arange(h.shape[1], device=h.device)[None, :] < lengths[:, None]).unsqueeze(-1).float()
    return (h * m).sum(1) / m.sum(1).clamp(min=1.0)


def demo() -> None:
    torch.manual_seed(0)
    print("RoPE relative-position max deviation:", f"{rope_relative_check():.2e}")
    dec = MinimalGPTDecoder().eval()
    prompt = torch.randint(0, 64, (1, 6))
    toks_c, lg_c = dec.generate(prompt, 8, use_kv_cache=True)
    toks_f, lg_f = dec.generate(prompt, 8, use_kv_cache=False)
    print(
        "cached == recomputed tokens:",
        torch.equal(toks_c, toks_f),
        "| max logit diff:",
        f"{(lg_c - lg_f).abs().max():.2e}",
    )
    # KV cache size: 2 (K and V) * layers * n_kv * head_dim * T
    for n_kv in (4, 2, 1):
        print(f"  n_kv={n_kv}: cache floats/token = {2 * 2 * n_kv * 8}")

    enc = MinimalBERTEncoder().eval()
    ids = torch.randint(1, 64, (1, 8))
    lens = torch.tensor([8])
    ids2 = ids.clone()
    ids2[0, -1] = (ids2[0, -1] + 1) % 64  # change only the LAST token
    with torch.no_grad():
        d_enc = (enc(ids, lens)[0, 0] - enc(ids2, lens)[0, 0]).abs().max()
        d_dec = (dec(ids)[0, 0] - dec(ids2)[0, 0]).abs().max()
    print(
        f"change last token -> position 0 output moves: encoder {d_enc:.3f} (sees future), "
        f"decoder {d_dec:.1e} (cannot)"
    )
    h = enc(ids, lens).detach()
    print("CLS pooled shape", tuple(cls_pool(h).shape), "| mean pooled shape", tuple(mean_pool(h, lens).shape))


if __name__ == "__main__":
    demo()
