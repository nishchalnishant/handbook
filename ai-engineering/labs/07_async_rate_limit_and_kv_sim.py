"""Lab 07 - Async RPM/TPM rate limiter, incremental SSE parser, and KV-cache/roofline simulator.

    RPM/TPM reserve-settle: reserve(in_tok + max_tok), refund 100% on total failure
    SSE wire reassembly   : chunk-boundary safe frame parsing + tool-call delta stitching
    KV cache (MHA / GQA)  : 2 * L * n_kv * d_head * bytes_per_kv per token
    KV cache (MLA)        : L * (d_c + d_rope) * bytes_per_kv per token
    Causal attention FLOPs: 2 * L * S^2 * d_model (lower-triangle mask halves work)

Pairs with: ../02-python-and-api-foundations/02-async-concurrency-and-resilience.md,
            ../09-model-architectures-and-families/02-memory-efficient-attention-and-kv-cache.md,
            ../12-inference-serving-and-ai-infra/01-inference-physics-prefill-decode-and-roofline.md,
            ../13-ai-architecture-and-llmops/01-ai-application-architecture-and-gateway.md,
            ../13-ai-architecture-and-llmops/04-latency-engineering-and-ai-ux.md
"""
from __future__ import annotations

import asyncio
import json
import math
import time
from dataclasses import dataclass, field
from typing import Any, AsyncIterator, Callable, Iterable, Optional, Sequence


# ------------------------------------------------------ 1. Dual RPM + TPM bucket
@dataclass
class Reservation:
    reserved_tokens: int
    settled: bool = False


class AsyncDualTokenBucket:
    """Thread/task-safe async RPM + TPM rate limiter with leak-free reserve/settle."""

    def __init__(
        self,
        rpm: int,
        tpm: int,
        clock: Optional[Callable[[], float]] = None,
        sleeper: Optional[Callable[[float], Any]] = None,
    ) -> None:
        if rpm <= 0 or tpm <= 0:
            raise ValueError("rpm and tpm must be positive")
        self.rpm = float(rpm)
        self.tpm = float(tpm)
        self.req_tokens = float(rpm)
        self.tok_tokens = float(tpm)
        self._clock = clock or time.monotonic
        self._sleeper = sleeper or asyncio.sleep
        self._last_ts = self._clock()
        self._lock = asyncio.Lock()

    def _refill(self) -> None:
        now = self._clock()
        elapsed = max(0.0, now - self._last_ts)
        self._last_ts = now
        self.req_tokens = min(self.rpm, self.req_tokens + elapsed * (self.rpm / 60.0))
        self.tok_tokens = min(self.tpm, self.tok_tokens + elapsed * (self.tpm / 60.0))

    async def reserve(self, estimated_tokens: int) -> Reservation:
        if estimated_tokens < 0:
            raise ValueError("estimated_tokens must be >= 0")
        if estimated_tokens > self.tpm:
            raise ValueError(
                f"Single request ({estimated_tokens} tokens) exceeds TPM ceiling ({int(self.tpm)})"
            )
        while True:
            async with self._lock:
                self._refill()
                if self.req_tokens >= 1.0 and self.tok_tokens >= estimated_tokens:
                    self.req_tokens -= 1.0
                    self.tok_tokens -= float(estimated_tokens)
                    return Reservation(reserved_tokens=estimated_tokens)
                need_req = max(0.0, 1.0 - self.req_tokens) / (self.rpm / 60.0)
                need_tok = max(0.0, float(estimated_tokens) - self.tok_tokens) / (self.tpm / 60.0)
                wait_s = max(need_req, need_tok, 0.001)
            await self._sleeper(wait_s)

    async def settle(self, res: Reservation, actual_tokens: Optional[int] = None) -> None:
        """Settle consumed tokens; `actual_tokens=None` refunds 100% on upstream failure."""
        if res.settled:
            return
        async with self._lock:
            self._refill()
            if actual_tokens is None:
                self.tok_tokens = min(self.tpm, self.tok_tokens + res.reserved_tokens)
            else:
                if actual_tokens < 0:
                    raise ValueError("actual_tokens must be >= 0")
                delta = res.reserved_tokens - actual_tokens
                self.tok_tokens = min(self.tpm, max(0.0, self.tok_tokens + delta))
            res.settled = True


# ------------------------------------------------------ 2. Incremental SSE parser & resume
@dataclass
class SSEFrame:
    event: str = "message"
    data: str = ""
    event_id: Optional[str] = None


def iter_sse_frames(raw_chunks: Iterable[str]) -> list[SSEFrame]:
    """Reassemble complete SSE frames across arbitrary TCP/chunk splits."""
    buf = ""
    frames: list[SSEFrame] = []
    for chunk in raw_chunks:
        buf += chunk.replace("\r\n", "\n")
        while "\n\n" in buf:
            raw_block, buf = buf.split("\n\n", 1)
            if not raw_block.strip():
                continue
            event_name = "message"
            event_id: Optional[str] = None
            data_lines: list[str] = []
            for ln in raw_block.split("\n"):
                if not ln or ln.startswith(":"):
                    continue  # comment / keepalive heartbeat
                if ":" in ln:
                    key, val = ln.split(":", 1)
                    if val.startswith(" "):
                        val = val[1:]
                else:
                    key, val = ln, ""
                if key == "event":
                    event_name = val
                elif key == "id":
                    event_id = val
                elif key == "data":
                    data_lines.append(val)
            if data_lines or event_id is not None:
                frames.append(
                    SSEFrame(event=event_name, data="\n".join(data_lines), event_id=event_id)
                )
    return frames


@dataclass
class AccumulatedStream:
    text: str
    tool_calls: list[dict[str, Any]] = field(default_factory=list)
    last_event_id: Optional[str] = None
    finished: bool = False


def accumulate_chat_sse(raw_chunks: Iterable[str]) -> AccumulatedStream:
    """Stitch text deltas and fragmented tool_calls JSON across SSE chunks."""
    text_parts: list[str] = []
    tools_by_idx: dict[int, dict[str, Any]] = {}
    last_id: Optional[str] = None
    finished = False

    for frame in iter_sse_frames(raw_chunks):
        if frame.event_id is not None:
            last_id = frame.event_id
        payload = frame.data.strip()
        if payload == "[DONE]":
            finished = True
            break
        if not payload:
            continue
        obj = json.loads(payload)
        for choice in obj.get("choices", []):
            delta = choice.get("delta", {})
            if "content" in delta and delta["content"]:
                text_parts.append(delta["content"])
            for tc in delta.get("tool_calls", []):
                idx = int(tc.get("index", 0))
                entry = tools_by_idx.setdefault(
                    idx, {"id": tc.get("id", ""), "name": "", "arguments_raw": ""}
                )
                if tc.get("id"):
                    entry["id"] = tc["id"]
                fn = tc.get("function", {})
                if fn.get("name"):
                    entry["name"] += fn["name"]
                if fn.get("arguments"):
                    entry["arguments_raw"] += fn["arguments"]

    ordered_tools: list[dict[str, Any]] = []
    for idx in sorted(tools_by_idx):
        entry = dict(tools_by_idx[idx])
        raw_args = entry.pop("arguments_raw")
        entry["arguments"] = json.loads(raw_args) if raw_args else {}
        ordered_tools.append(entry)

    return AccumulatedStream(
        text="".join(text_parts),
        tool_calls=ordered_tools,
        last_event_id=last_id,
        finished=finished,
    )


def resume_frames_after(frames: Sequence[SSEFrame], last_event_id: Optional[str]) -> list[SSEFrame]:
    """Replay only unseen events strictly after `last_event_id` on SSE reconnect."""
    if last_event_id is None:
        return list(frames)
    for idx, f in enumerate(frames):
        if f.event_id == last_event_id:
            return list(frames[idx + 1 :])
    return list(frames)


# ------------------------------------------------------ 3. KV cache & roofline simulator
@dataclass(frozen=True)
class ModelSpec:
    name: str
    num_layers: int
    d_model: int
    n_heads: int
    n_kv_heads: int
    head_dim: int
    active_params_b: float
    total_params_b: float
    bytes_per_weight: int = 1
    bytes_per_kv: int = 1
    kv_latent_dim: Optional[int] = None  # DeepSeek MLA compressed c_KV + decoupled RoPE dim


@dataclass(frozen=True)
class GPUSpec:
    name: str
    hbm_gb: float
    hbm_bw_gbps: float
    peak_tflops: float  # dense FP8/BF16 Tensor Core peak matching bytes_per_weight


LLAMA3_70B_FP8 = ModelSpec(
    name="Llama-3-70B-FP8 (GQA-8)",
    num_layers=80,
    d_model=8192,
    n_heads=64,
    n_kv_heads=8,
    head_dim=128,
    active_params_b=70.0,
    total_params_b=70.0,
    bytes_per_weight=1,
    bytes_per_kv=1,
)

DEEPSEEK_MLA_MOE = ModelSpec(
    name="DeepSeek-style MoE FP8 (MLA)",
    num_layers=61,
    d_model=7168,
    n_heads=128,
    n_kv_heads=128,
    head_dim=128,
    active_params_b=37.0,
    total_params_b=671.0,
    bytes_per_weight=1,
    bytes_per_kv=1,
    kv_latent_dim=576,  # 512 latent c_KV + 64 decoupled RoPE key
)

H100_SXM_FP8 = GPUSpec(
    name="H100-SXM-80GB (FP8)",
    hbm_gb=80.0,
    hbm_bw_gbps=3350.0,
    peak_tflops=1979.0,
)


def kv_bytes_per_token(spec: ModelSpec) -> int:
    """Exact per-token KV footprint in bytes across all layers."""
    if spec.kv_latent_dim is not None:
        return spec.num_layers * spec.kv_latent_dim * spec.bytes_per_kv
    return 2 * spec.num_layers * spec.n_kv_heads * spec.head_dim * spec.bytes_per_kv


def max_concurrent_seqs(
    spec: ModelSpec,
    gpu: GPUSpec,
    tp_degree: int,
    seq_len: int,
    hbm_utilization: float = 0.90,
    runtime_reserve_gb: float = 4.0,
) -> int:
    """Maximum concurrent sequences at `seq_len` that fit in cluster HBM."""
    if tp_degree <= 0 or seq_len <= 0:
        raise ValueError("tp_degree and seq_len must be positive")
    total_vram_bytes = tp_degree * gpu.hbm_gb * (1024**3) * hbm_utilization
    weight_bytes = spec.total_params_b * 1e9 * spec.bytes_per_weight
    reserve_bytes = tp_degree * runtime_reserve_gb * (1024**3)
    kv_pool_bytes = total_vram_bytes - weight_bytes - reserve_bytes
    if kv_pool_bytes <= 0:
        return 0
    return int(kv_pool_bytes // (kv_bytes_per_token(spec) * seq_len))


def simulate_roofline(
    spec: ModelSpec,
    gpu: GPUSpec,
    tp_degree: int,
    prompt_len: int,
    context_len_at_decode: int,
    batch_size: int = 1,
    compute_eff: float = 0.60,
    bw_eff: float = 0.75,
) -> dict[str, Any]:
    """Estimate Prefill TTFT vs single-step Decode ITL via roofline physics."""
    # Causal prefill FLOPs = 2 * active_params * S (projections/FFN) + 2 * L * S^2 * (n_heads * d_head)
    attn_dim = spec.n_heads * spec.head_dim
    prefill_flops = (
        2.0 * spec.active_params_b * 1e9 * prompt_len
        + 2.0 * spec.num_layers * (prompt_len**2) * attn_dim
    )
    eff_tflops = tp_degree * gpu.peak_tflops * compute_eff
    prefill_bytes = spec.active_params_b * 1e9 * spec.bytes_per_weight
    eff_bw = tp_degree * gpu.hbm_bw_gbps * 1e9 * bw_eff

    t_prefill_compute_ms = (prefill_flops / (eff_tflops * 1e12)) * 1000.0
    t_prefill_bw_ms = (prefill_bytes / eff_bw) * 1000.0
    ttft_ms = max(t_prefill_compute_ms, t_prefill_bw_ms)
    prefill_regime = "compute-bound" if t_prefill_compute_ms >= t_prefill_bw_ms else "bw-bound"

    # Single decode step across `batch_size`: streams active weights once + batch KV entries
    kv_per_step_bytes = batch_size * context_len_at_decode * kv_bytes_per_token(spec)
    decode_bytes = spec.active_params_b * 1e9 * spec.bytes_per_weight + kv_per_step_bytes
    decode_flops = batch_size * (
        2.0 * spec.active_params_b * 1e9
        + 4.0 * spec.num_layers * context_len_at_decode * attn_dim
    )
    t_decode_compute_ms = (decode_flops / (eff_tflops * 1e12)) * 1000.0
    t_decode_bw_ms = (decode_bytes / eff_bw) * 1000.0
    itl_ms = max(t_decode_compute_ms, t_decode_bw_ms)
    decode_regime = "compute-bound" if t_decode_compute_ms >= t_decode_bw_ms else "bw-bound"

    return {
        "kv_kib_per_token": kv_bytes_per_token(spec) / 1024.0,
        "ttft_ms": round(ttft_ms, 2),
        "itl_ms": round(itl_ms, 2),
        "prefill_regime": prefill_regime,
        "decode_regime": decode_regime,
        "arithmetic_intensity_decode": round(decode_flops / decode_bytes, 2),
    }


def demo() -> None:
    # 1. Dual token bucket demo (reserve -> upstream failure refund)
    async def run_bucket_demo() -> None:
        bucket = AsyncDualTokenBucket(rpm=60, tpm=6000)
        res = await bucket.reserve(1500)
        await bucket.settle(res, actual_tokens=None)  # complete upstream failure -> 100% refund
        assert math.isclose(bucket.tok_tokens, 6000.0, rel_tol=1e-4)

    asyncio.run(run_bucket_demo())

    # 2. SSE chunk stitching demo (tool arguments split across TCP boundaries)
    chunks = [
        'id: 1\ndata: {"choices":[{"delta":{"content":"Checking "}}]}\n\n',
        'id: 2\ndata: {"choices":[{"delta":{"tool_calls":[{"index":0,"id":"c1","function":{"name":"get_w',
        'eather","arguments":"{\\"city\\":\\"BL"}}]}}]}\n\n',
        'id: 3\ndata: {"choices":[{"delta":{"tool_calls":[{"index":0,"function":{"arguments":"R\\"}"}}]}}]}\n\n',
        'data: [DONE]\n\n',
    ]
    acc = accumulate_chat_sse(chunks)
    print(f"SSE accumulated: text={acc.text!r}, tool_calls={acc.tool_calls}, last_id={acc.last_event_id}")

    # 3. KV cache + roofline comparison (GQA-8 vs MLA-MoE on 2x vs 8x H100)
    gqa_sim = simulate_roofline(LLAMA3_70B_FP8, H100_SXM_FP8, tp_degree=2, prompt_len=4096, context_len_at_decode=4096, batch_size=16)
    gqa_conc = max_concurrent_seqs(LLAMA3_70B_FP8, H100_SXM_FP8, tp_degree=2, seq_len=8192)
    mla_kv_kib = kv_bytes_per_token(DEEPSEEK_MLA_MOE) / 1024.0
    print(f"70B FP8 (GQA-8, 2xH100): {gqa_sim}, max_seqs@8k={gqa_conc}")
    print(f"DeepSeek MLA KV/token: {mla_kv_kib:.1f} KiB/tok vs 70B GQA-8 {kv_bytes_per_token(LLAMA3_70B_FP8)/1024:.1f} KiB/tok")


if __name__ == "__main__":
    demo()
