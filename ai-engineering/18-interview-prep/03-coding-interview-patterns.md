---
module: "18 — Interview Prep"
topic: "Interview Prep"
subtopic: "Coding Interview Patterns"
prerequisites: ["../00-overview/01-what-is-ai-engineering.md", "../labs/README.md"]
difficulty: "advanced"
tags: ["interview-prep", "coding-patterns", "pytorch", "python", "asyncio"]
status: "unread"
---

# Coding Interview Patterns

This guide provides **10 complete, runnable Python/PyTorch patterns** asked in AI Engineering live coding and take-home screens. Unlike skeleton stubs that skip edge cases, every snippet below includes the full working methods (`encode`/`decode`, chunked-prefill KV masks, zero-leak rate-limit settlement, `ndcg_at_k`, SSE delta assembly, and `idempotency_key is not None` guards) and pairs directly with the verified implementations in `../labs/`.

---

## 1. Byte-Level BPE Tokenizer (`train`, `encode`, `decode`)
- **What it tests:** Byte-level UTF-8 safety, deterministic greedy pair merges, special token splitting without corrupting multi-byte sequences.
- **Runnable Lab:** [Lab 01 (`01_bpe_tokenizer.py`)](../labs/01_bpe_tokenizer.py)

```python
from __future__ import annotations

import re
from typing import Dict, List, Optional, Tuple


class BPETokenizerFromScratch:
    def __init__(self) -> None:
        self.vocab: Dict[int, bytes] = {idx: bytes([idx]) for idx in range(256)}
        self.merges: Dict[Tuple[int, int], int] = {}
        self.special_tokens: Dict[str, int] = {}
        self.inv_special: Dict[int, str] = {}

    @staticmethod
    def _merge_pair(ids: List[int], pair: Tuple[int, int], new_id: int) -> List[int]:
        out: List[int] = []
        i = 0
        while i < len(ids):
            if i + 1 < len(ids) and ids[i] == pair[0] and ids[i + 1] == pair[1]:
                out.append(new_id)
                i += 2
            else:
                out.append(ids[i])
                i += 1
        return out

    def train(
        self,
        texts: List[str],
        vocab_size: int,
        special_tokens: Optional[List[str]] = None,
    ) -> None:
        self.vocab = {idx: bytes([idx]) for idx in range(256)}
        self.merges = {}
        self.special_tokens = {}
        self.inv_special = {}
        next_id = 256

        for st in special_tokens or []:
            self.special_tokens[st] = next_id
            self.inv_special[next_id] = st
            self.vocab[next_id] = st.encode("utf-8")
            next_id += 1

        splits = [list(text.encode("utf-8")) for text in texts]
        while next_id < vocab_size:
            stats: Dict[Tuple[int, int], int] = {}
            for chunk in splits:
                for pair in zip(chunk[:-1], chunk[1:]):
                    stats[pair] = stats.get(pair, 0) + 1
            if not stats:
                break
            best_pair = max(stats, key=lambda p: (stats[p], -p[0], -p[1]))
            self.merges[best_pair] = next_id
            self.vocab[next_id] = self.vocab[best_pair[0]] + self.vocab[best_pair[1]]
            splits = [self._merge_pair(chunk, best_pair, next_id) for chunk in splits]
            next_id += 1

    def _encode_ordinary(self, text: str) -> List[int]:
        ids = list(text.encode("utf-8"))
        while len(ids) >= 2:
            pairs = list(zip(ids[:-1], ids[1:]))
            best = min(pairs, key=lambda p: self.merges.get(p, float("inf")))
            if best not in self.merges:
                break
            ids = self._merge_pair(ids, best, self.merges[best])
        return ids

    def encode(self, text: str) -> List[int]:
        if not self.special_tokens:
            return self._encode_ordinary(text)
        pat = "(" + "|".join(re.escape(k) for k in sorted(self.special_tokens, key=len, reverse=True)) + ")"
        out: List[int] = []
        for part in re.split(pat, text):
            if part in self.special_tokens:
                out.append(self.special_tokens[part])
            elif part:
                out.extend(self._encode_ordinary(part))
        return out

    def decode(self, ids: List[int]) -> str:
        raw = b"".join(self.vocab[i] for i in ids)
        return raw.decode("utf-8", errors="replace")
```
- **Time/Space Complexity:** Training is $O(|V| \cdot N)$; encoding is $O(L \cdot |M|)$ per piece; space $O(|V| + |M|)$.
- **Interview Trap:** Merging pairs during `encode()` by max-frequency instead of lowest merge rank (`self.merges.get(p, inf)`), or forgetting `errors="replace"` in `decode()` when partial tokens cut mid-UTF-8 byte sequence.

---

## 2. RoPE + Causal GQA Attention + Chunk-Safe KV Cache
- **What it tests:** Tensor reshaping, rotary embeddings at arbitrary `past_len` offset, GQA head broadcasting, and building exact `(S, past_len + S)` causal masks (fixing the common `S > 1` crash during chunked prefill!).
- **Runnable Lab:** [Lab 02 (`02_attention_rope_gqa_kv_bert_gpt.py`)](../labs/02_attention_rope_gqa_kv_bert_gpt.py)

```python
from __future__ import annotations

import math
from typing import Optional, Tuple

import torch
import torch.nn as nn


def apply_rope(x: torch.Tensor, seq_offset: int = 0, base: float = 10000.0) -> torch.Tensor:
    # x: (B, n_heads, S, head_dim)
    _, _, S, D = x.shape
    half = D // 2
    inv_freq = 1.0 / (base ** (torch.arange(0, half, device=x.device, dtype=x.dtype) / half))
    pos = torch.arange(seq_offset, seq_offset + S, device=x.device, dtype=x.dtype)
    angles = torch.outer(pos, inv_freq)  # (S, half)
    cos = angles.cos()[None, None, :, :]
    sin = angles.sin()[None, None, :, :]
    x_even, x_odd = x[..., 0::2], x[..., 1::2]
    out = torch.empty_like(x)
    out[..., 0::2] = x_even * cos - x_odd * sin
    out[..., 1::2] = x_even * sin + x_odd * cos
    return out


class MinimalGQAAttention(nn.Module):
    def __init__(self, d_model: int, n_heads: int, n_kv_heads: int) -> None:
        super().__init__()
        self.d_model = d_model
        self.n_heads = n_heads
        self.n_kv_heads = n_kv_heads
        self.head_dim = d_model // n_heads
        self.group_size = n_heads // n_kv_heads
        self.q_proj = nn.Linear(d_model, n_heads * self.head_dim, bias=False)
        self.k_proj = nn.Linear(d_model, n_kv_heads * self.head_dim, bias=False)
        self.v_proj = nn.Linear(d_model, n_kv_heads * self.head_dim, bias=False)
        self.out_proj = nn.Linear(d_model, d_model, bias=False)

    def forward(
        self,
        x: torch.Tensor,
        past_kv: Optional[Tuple[torch.Tensor, torch.Tensor]] = None,
    ) -> Tuple[torch.Tensor, Tuple[torch.Tensor, torch.Tensor]]:
        B, S, _ = x.shape
        past_len = past_kv[0].shape[-2] if past_kv is not None else 0

        q = self.q_proj(x).view(B, S, self.n_heads, self.head_dim).transpose(1, 2)
        k = self.k_proj(x).view(B, S, self.n_kv_heads, self.head_dim).transpose(1, 2)
        v = self.v_proj(x).view(B, S, self.n_kv_heads, self.head_dim).transpose(1, 2)

        q = apply_rope(q, seq_offset=past_len)
        k = apply_rope(k, seq_offset=past_len)

        if past_kv is not None:
            k = torch.cat([past_kv[0], k], dim=-2)
            v = torch.cat([past_kv[1], v], dim=-2)
        new_kv = (k, v)

        if self.group_size > 1:
            k = k.repeat_interleave(self.group_size, dim=1)
            v = v.repeat_interleave(self.group_size, dim=1)

        total_len = past_len + S
        scores = torch.matmul(q, k.transpose(-1, -2)) / math.sqrt(self.head_dim)
        if S > 1:  # Handles both fresh prefill (past_len=0) and chunked prefill (past_len>0)
            causal = torch.triu(
                torch.full((S, total_len), float("-inf"), device=x.device, dtype=x.dtype),
                diagonal=past_len + 1,
            )
            scores = scores + causal

        probs = torch.softmax(scores, dim=-1)
        out = torch.matmul(probs, v).transpose(1, 2).contiguous().view(B, S, self.d_model)
        return self.out_proj(out), new_kv
```
- **Time/Space Complexity:** Prefill $O(S^2 d)$; single-token decode $O(S d)$; KV cache $O(B \cdot S \cdot L \cdot n_{\text{kv}} \cdot d_h)$.
- **Interview Trap:** Using an `(S, S)` mask when `past_len > 0` and `S > 1` (shape mismatch crash against `(B, H, S, past_len + S)`), or applying RoPE *before* recording `past_len` offset (reusing position 0!).

---

## 3. Top-K / Nucleus Sampling + GQA/MLA KV-Cache Calculator
- **What it tests:** Logit masking stability, cumulative probability boundary shifting, and serving VRAM formulas.
- **Runnable Lab:** [Lab 07 (`07_async_rate_limit_and_kv_sim.py`)](../labs/07_async_rate_limit_and_kv_sim.py)

```python
from __future__ import annotations

from typing import Optional

import torch
import torch.nn.functional as F


def sample_next_token(
    logits: torch.Tensor,
    temperature: float = 1.0,
    top_k: int = 0,
    top_p: float = 1.0,
) -> torch.Tensor:
    if temperature <= 0.0:
        return torch.argmax(logits, dim=-1, keepdim=True)
    scaled = logits / temperature
    if 0 < top_k < scaled.shape[-1]:
        kth = torch.topk(scaled, top_k, dim=-1).values[..., -1, None]
        scaled = scaled.masked_fill(scaled < kth, float("-inf"))
    if 0.0 < top_p < 1.0:
        sorted_logits, sorted_idx = torch.sort(scaled, descending=True, dim=-1)
        cum_probs = torch.cumsum(F.softmax(sorted_logits, dim=-1), dim=-1)
        remove = cum_probs > top_p
        remove[..., 1:] = remove[..., :-1].clone()
        remove[..., 0] = False  # Always retain top-probability token
        mask = torch.zeros_like(remove).scatter(-1, sorted_idx, remove)
        scaled = scaled.masked_fill(mask, float("-inf"))
    return torch.multinomial(F.softmax(scaled, dim=-1), num_samples=1)


def kv_cache_bytes(
    batch_size: int,
    seq_len: int,
    num_layers: int,
    num_kv_heads: int,
    head_dim: int,
    bytes_per_elem: int = 2,
    mla_latent_dim: Optional[int] = None,
) -> int:
    if mla_latent_dim is not None:
        return batch_size * seq_len * num_layers * mla_latent_dim * bytes_per_elem
    return 2 * batch_size * seq_len * num_layers * num_kv_heads * head_dim * bytes_per_elem
```
- **Interview Trap:** Shifting `sorted_indices_to_remove` right without setting `remove[..., 0] = False`, leaving all logits `-inf` (`NaN` in `softmax` -> `RuntimeError` in `torch.multinomial`).

---

## 4. Hybrid BM25 + Cosine Top-K + Reciprocal Rank Fusion (RRF)
- **What it tests:** Zero-norm-safe cosine similarity, Okapi BM25 TF-IDF saturation, score-agnostic RRF fusion.
- **Runnable Lab:** [Lab 04 (`04_hybrid_bm25_rrf_rag.py`)](../labs/04_hybrid_bm25_rrf_rag.py)

```python
from __future__ import annotations

import math
from collections import Counter
from typing import Dict, List, Tuple

import numpy as np


def bm25_rank(
    query_tokens: List[str],
    docs_tokens: List[List[str]],
    k1: float = 1.5,
    b: float = 0.75,
) -> List[Tuple[int, float]]:
    N = len(docs_tokens)
    if N == 0:
        return []
    avgdl = sum(len(d) for d in docs_tokens) / N
    df: Dict[str, int] = {}
    for doc in docs_tokens:
        for t in set(doc):
            df[t] = df.get(t, 0) + 1
    scores: List[Tuple[int, float]] = []
    for idx, doc in enumerate(docs_tokens):
        tf = Counter(doc)
        dl = len(doc)
        score = 0.0
        for q in set(query_tokens):
            if q not in tf:
                continue
            idf = math.log((N - df[q] + 0.5) / (df[q] + 0.5) + 1.0)
            num = tf[q] * (k1 + 1.0)
            den = tf[q] + k1 * (1.0 - b + b * (dl / max(avgdl, 1e-9)))
            score += idf * (num / den)
        scores.append((idx, score))
    return sorted(scores, key=lambda x: x[1], reverse=True)


def cosine_topk(query_vec: np.ndarray, doc_matrix: np.ndarray, k: int) -> List[Tuple[int, float]]:
    q_norm = max(float(np.linalg.norm(query_vec)), 1e-12)
    d_norms = np.maximum(np.linalg.norm(doc_matrix, axis=1), 1e-12)
    sims = (doc_matrix @ query_vec) / (d_norms * q_norm)
    top_idx = np.argsort(-sims)[:k]
    return [(int(i), float(sims[i])) for i in top_idx]


def reciprocal_rank_fusion(
    ranked_lists: List[List[str]],
    k: int = 60,
) -> List[Tuple[str, float]]:
    fused: Dict[str, float] = {}
    for ranked in ranked_lists:
        for rank, doc_id in enumerate(ranked, start=1):
            fused[doc_id] = fused.get(doc_id, 0.0) + 1.0 / (k + rank)
    return sorted(fused.items(), key=lambda x: x[1], reverse=True)
```
- **Interview Trap:** Dividing by `np.linalg.norm == 0` (`NaN` similarity poisoning sort order), or mixing uncalibrated raw BM25 scores directly with cosine similarities instead of RRF.

---

## 5. LoRA `nn.Linear` + Lossless Weight Merge
- **What it tests:** Freezing base weights, `B=0` identity initialization, `alpha / rank` scaling, and zero-latency weight merging.
- **Runnable Lab:** [Lab 03 (`03_lora_from_scratch.py`)](../labs/03_lora_from_scratch.py)

```python
from __future__ import annotations

import math

import torch
import torch.nn as nn
import torch.nn.functional as F


class LoRALinear(nn.Module):
    def __init__(self, base: nn.Linear, rank: int = 16, alpha: float = 32.0) -> None:
        super().__init__()
        self.base = base
        self.base.weight.requires_grad_(False)
        if self.base.bias is not None:
            self.base.bias.requires_grad_(False)
        self.rank = rank
        self.scaling = alpha / rank
        self.A = nn.Parameter(torch.empty(rank, base.in_features))
        self.B = nn.Parameter(torch.zeros(base.out_features, rank))
        nn.init.kaiming_uniform_(self.A, a=math.sqrt(5))
        self.merged = False

    def forward(self, x: torch.Tensor) -> torch.Tensor:
        out = self.base(x)
        if not self.merged:
            out = out + F.linear(F.linear(x, self.A), self.B) * self.scaling
        return out

    @torch.no_grad()
    def merge(self) -> nn.Linear:
        if not self.merged:
            self.base.weight.add_((self.B @ self.A) * self.scaling)
            self.merged = True
        return self.base
```
- **Interview Trap:** Computing explicit `B @ A` during forward pass (`O(d_out * d_in)`) instead of low-rank `(x @ A^T) @ B^T` (`O((d_in + d_out) * r)`), or initializing `B` non-zero and corrupting pre-trained outputs at step 0.

---

## 6. Leak-Free Async Dual Token Bucket (`RPM` + `TPM`) + Jitter Retry
- **What it tests:** Concurrency control, non-blocking lock discipline, atomic reservation settlement, and thundering-herd jitter.
- **Runnable Lab:** [Lab 07 (`07_async_rate_limit_and_kv_sim.py`)](../labs/07_async_rate_limit_and_kv_sim.py)

```python
from __future__ import annotations

import asyncio
import random
import time
from typing import Any, Awaitable, Callable, Optional, Tuple


class AsyncRPMTPMBucket:
    def __init__(self, rpm: int, tpm: int) -> None:
        self.rpm, self.tpm = float(rpm), float(tpm)
        self.req_tokens, self.tok_tokens = float(rpm), float(tpm)
        self.last_ts = time.monotonic()
        self.lock = asyncio.Lock()

    def _refill(self) -> None:
        now = time.monotonic()
        dt = max(0.0, now - self.last_ts)
        self.last_ts = now
        self.req_tokens = min(self.rpm, self.req_tokens + dt * (self.rpm / 60.0))
        self.tok_tokens = min(self.tpm, self.tok_tokens + dt * (self.tpm / 60.0))

    async def reserve(self, est_tokens: int) -> int:
        while True:
            async with self.lock:
                self._refill()
                if self.req_tokens >= 1.0 and self.tok_tokens >= est_tokens:
                    self.req_tokens -= 1.0
                    self.tok_tokens -= float(est_tokens)
                    return est_tokens
                wait = max(
                    max(0.0, 1.0 - self.req_tokens) / (self.rpm / 60.0),
                    max(0.0, est_tokens - self.tok_tokens) / (self.tpm / 60.0),
                    0.005,
                )
            await asyncio.sleep(wait)

    async def settle(self, reserved: int, actual_tokens: Optional[int]) -> None:
        async with self.lock:
            self._refill()
            # actual_tokens=None (upstream pre-stream failure) refunds 100% of reservation!
            refund = reserved if actual_tokens is None else (reserved - actual_tokens)
            self.tok_tokens = min(self.tpm, max(0.0, self.tok_tokens + refund))


async def call_with_budget_and_retry(
    bucket: AsyncRPMTPMBucket,
    est_tokens: int,
    fn: Callable[[], Awaitable[Tuple[Any, int]]],
    max_retries: int = 4,
    base_delay: float = 0.5,
) -> Any:
    for attempt in range(max_retries + 1):
        reserved = await bucket.reserve(est_tokens)
        try:
            result, used = await fn()
            await bucket.settle(reserved, used)
            return result
        except Exception:
            await bucket.settle(reserved, actual_tokens=None)  # No token leak on failure
            if attempt == max_retries:
                raise
            await asyncio.sleep(random.uniform(0.0, base_delay * (2**attempt)))
```
- **Interview Trap:** Refunding only `max_tokens` on upstream 500/429 failures instead of `(in_tokens + max_tokens)`, permanently bleeding TPM headroom during outages.

---

## 7. Incremental SSE Parser + Tool-Call Delta Stitcher
- **What it tests:** Arbitrary TCP chunk buffering, multiline `data:` framing, split JSON tool arguments, Pydantic schema enforcement.
- **Runnable Lab:** [Lab 07 (`07_async_rate_limit_and_kv_sim.py`)](../labs/07_async_rate_limit_and_kv_sim.py)

```python
from __future__ import annotations

import json
from typing import Any, Dict, Iterable, List, Optional, Type

from pydantic import BaseModel


class StreamAccumulator:
    def __init__(self) -> None:
        self._buf = ""
        self.text_parts: List[str] = []
        self.tool_bufs: Dict[int, Dict[str, str]] = {}
        self.last_event_id: Optional[str] = None
        self.done = False

    def feed_chunks(self, chunks: Iterable[str]) -> None:
        for chunk in chunks:
            self._buf += chunk.replace("\r\n", "\n")
            while "\n\n" in self._buf:
                block, self._buf = self._buf.split("\n\n", 1)
                self._process_block(block)

    def _process_block(self, block: str) -> None:
        data_lines: List[str] = []
        for ln in block.splitlines():
            if not ln or ln.startswith(":"):
                continue
            if ln.startswith("id:"):
                self.last_event_id = ln[3:].strip()
            elif ln.startswith("data:"):
                data_lines.append(ln[5:].lstrip())
        payload = "\n".join(data_lines).strip()
        if not payload:
            return
        if payload == "[DONE]":
            self.done = True
            return
        event = json.loads(payload)
        for choice in event.get("choices", []):
            delta = choice.get("delta", {})
            if delta.get("content"):
                self.text_parts.append(delta["content"])
            for tc in delta.get("tool_calls", []):
                idx = int(tc.get("index", 0))
                slot = self.tool_bufs.setdefault(idx, {"id": "", "name": "", "args": ""})
                slot["id"] = tc.get("id") or slot["id"]
                fn = tc.get("function", {})
                slot["name"] += fn.get("name", "")
                slot["args"] += fn.get("arguments", "")

    def parsed_tool_args(self, idx: int, model: Type[BaseModel]) -> BaseModel:
        return model.model_validate_json(self.tool_bufs[idx]["args"])
```
- **Interview Trap:** Calling `json.loads()` on raw incoming socket chunks assuming 1 TCP read = 1 `data:` SSE line.

---

## 8. Bounded Idempotent ReAct Loop (`LoopGuard` + Error-as-Data)
- **What it tests:** Step budgets, SHA-256 duplicate-action circuit breaking, non-null idempotency caching, and returning tool errors to the LLM instead of crashing.
- **Runnable Lab:** [Lab 05 (`05_tool_agent_policy_mcp.py`)](../labs/05_tool_agent_policy_mcp.py)

```python
from __future__ import annotations

import hashlib
import json
from typing import Any, Callable, Dict, List, Optional


class BoundedToolAgent:
    def __init__(self, max_steps: int = 6, max_duplicates: int = 2) -> None:
        self.max_steps = max_steps
        self.max_duplicates = max_duplicates
        self.idempotency_cache: Dict[str, Any] = {}

    @staticmethod
    def _call_sig(name: str, args: Dict[str, Any]) -> str:
        raw = json.dumps({"n": name, "a": args}, sort_keys=True)
        return hashlib.sha256(raw.encode("utf-8")).hexdigest()[:16]

    def run(
        self,
        prompt: str,
        llm_fn: Callable[[List[Dict[str, Any]]], Dict[str, Any]],
        tools: Dict[str, Callable[..., Any]],
    ) -> str:
        history: List[Dict[str, Any]] = [{"role": "user", "content": prompt}]
        seen_sigs: Dict[str, int] = {}

        for _ in range(self.max_steps):
            reply = llm_fn(history)
            tool_call = reply.get("tool_call")
            if not tool_call:
                return str(reply.get("content", ""))

            name = tool_call["name"]
            args = tool_call.get("args", {})
            idem_key: Optional[str] = tool_call.get("idempotency_key")
            sig = self._call_sig(name, args)
            seen_sigs[sig] = seen_sigs.get(sig, 0) + 1
            if seen_sigs[sig] > self.max_duplicates:
                raise RuntimeError(f"Duplicate tool-call loop detected for {name}")

            if idem_key is not None and idem_key in self.idempotency_cache:
                obs = {"status": "deduplicated", "cached": self.idempotency_cache[idem_key]}
            else:
                try:
                    if name not in tools:
                        raise KeyError(f"Unknown tool: {name}")
                    res = tools[name](**args)
                    if idem_key is not None:
                        self.idempotency_cache[idem_key] = res
                    obs = {"status": "ok", "result": res}
                except Exception as exc:
                    obs = {"status": "error", "message": str(exc)}  # Error-as-data recovery

            history.append({"role": "assistant", "content": "", "tool_call": tool_call})
            history.append({"role": "tool", "name": name, "content": json.dumps(obs)})

        raise TimeoutError("Agent exhausted max_steps without terminal answer")
```
- **Interview Trap:** Writing `if key in seen:` without checking `key is not None` — colliding every non-idempotent read tool call onto `None` after the first call!

---

## 9. IR Metrics (`Recall@k`, `MRR`, `nDCG@k`) + Judge Calibration
- **What it tests:** Exact ranking math, empty-set guards, and Rogan-Gladen TPR/TNR bias removal on noisy LLM judges.
- **Runnable Lab:** [Lab 06 (`06_eval_harness.py`)](../labs/06_eval_harness.py)

```python
from __future__ import annotations

import math
from typing import Dict, List, Set


def recall_at_k(retrieved: List[str], relevant: Set[str], k: int) -> float:
    if not relevant:
        return 0.0
    return len(set(retrieved[:k]) & relevant) / len(relevant)


def mrr(retrieved: List[str], relevant: Set[str]) -> float:
    for rank, doc_id in enumerate(retrieved, start=1):
        if doc_id in relevant:
            return 1.0 / rank
    return 0.0


def ndcg_at_k(retrieved: List[str], gains: Dict[str, float], k: int) -> float:
    dcg = sum(gains.get(doc_id, 0.0) / math.log2(rank + 1) for rank, doc_id in enumerate(retrieved[:k], start=1))
    ideal = sorted(gains.values(), reverse=True)[:k]
    idcg = sum(g / math.log2(rank + 1) for rank, g in enumerate(ideal, start=1))
    return dcg / idcg if idcg > 0.0 else 0.0


def rogan_gladen_true_rate(p_obs: float, tpr: float, tnr: float) -> float:
    denom = tpr + tnr - 1.0
    if denom <= 0.0:
        raise ValueError("Uninformative judge: TPR + TNR <= 1")
    return min(1.0, max(0.0, (p_obs + tnr - 1.0) / denom))
```
- **Interview Trap:** Using `any(d in relevant for d in retrieved[:k])` (Hit Rate@k) and calling it `Recall@k`, or dividing by `0` in `nDCG@k` when a query has zero relevant judgments.

---

## 10. Speculative Decoding Lossless Verification Step
- **What it tests:** Rejection-sampling exactness guaranteeing output distribution identically equals target model $p(x)$ (`Leviathan et al.`).
- **Deep Dive:** [Speculative Decoding & Advanced Serving](../12-inference-serving-and-ai-infra/03-speculative-decoding-and-advanced-serving.md)

```python
from __future__ import annotations

from typing import Callable, List

import torch


def speculative_verify_step(
    draft_tokens: List[int],
    q_probs: torch.Tensor,  # (K, V) draft distributions for proposed tokens
    p_probs: torch.Tensor,  # (K + 1, V) target distributions evaluated in 1 parallel forward pass
    rand_u: Callable[[], float],
) -> List[int]:
    """Losslessly accept prefix of draft tokens and sample 1 corrected/bonus token from target."""
    K = len(draft_tokens)
    accepted: List[int] = []
    for t in range(K):
        tok = draft_tokens[t]
        p_t = float(p_probs[t, tok].item())
        q_t = max(float(q_probs[t, tok].item()), 1e-12)
        if rand_u() <= min(1.0, p_t / q_t):
            accepted.append(tok)
        else:
            # Sample fallback from normalized residual max(0, p_t - q_t)
            residual = torch.clamp(p_probs[t] - q_probs[t], min=0.0)
            residual = residual / residual.sum()
            bonus = int(torch.multinomial(residual, num_samples=1).item())
            accepted.append(bonus)
            return accepted
    # All K draft tokens accepted -> sample 1 extra free token from p_probs[K]
    bonus = int(torch.multinomial(p_probs[K], num_samples=1).item())
    accepted.append(bonus)
    return accepted
```
- **Time/Space Complexity:** Verifies $K$ draft tokens in 1 target forward pass ($O(K)$ memory bandwidth reuse).
- **Interview Trap:** Greedily discarding draft tokens whenever `tok != argmax(p)` — which breaks temperature sampling's exact target distribution instead of using $\min(1, p/q)$ plus normalized $(p - q)_+$ residual recovery.
