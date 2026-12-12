---
module: "02 — Python and API Foundations"
topic: "Python Patterns for AI"
subtopic: "Generators, Decorators, Dataclasses, and Pydantic v2"
prerequisites: ["../01-how-llms-work-primer/README.md"]
difficulty: beginner
tags: ["python", "generators", "decorators", "dataclasses", "pydantic-v2", "validation"]
status: unread
---
# Python Patterns for AI

```mermaid
flowchart LR
    RAW["Untrusted Boundary (User / LLM / File / Env)"] -->|"Pydantic BaseModel / BaseSettings"| VAL{"Validate + Coerce"}
    VAL -->|"ValidationError"| ERR["Field-Level Error Feedback"]
    VAL -->|"Valid Typed Object"| PIPE["Pipeline (Decorators: timing -> retry -> cache)"]
    PIPE -->|"yield delta (O(1) memory)"| STREAM["Lazy Generator Stream / Batches"]
```

## 1. The Problem & Intuition

Production AI pipelines fail at two places: **unbounded memory/latency** when ingesting documents or streaming tokens, and **unvalidated data crossing boundaries** (LLM JSON outputs, tool arguments, webhook payloads, environment secrets).

Four Python primitives solve these cleanly without heavy frameworks:
1. **Generators (`yield`):** Stream LLM deltas and process multi-gigabyte JSONL corpora in $O(1)$ memory instead of materializing full lists.
2. **Decorators (`@functools.wraps`):** Compose cross-cutting concerns—latency timing, transient retries, and memoization—without tangling business logic.
3. **`@dataclass(frozen=True)` (with `slots=True` on Python 3.10+):** Lightweight, fast internal state carriers (e.g., conversation turns, retrieval hits) where data is already trusted.
4. **Type Hints + Pydantic v2 (`BaseModel`, `BaseSettings`):** Static documentation for mypy/pyright *plus* runtime parsing, coercion, business-rule enforcement, and JSON Schema generation for LLM structured outputs.

## 2. First-Principles Mechanics & Math

### Memory Complexity: Eager Lists vs. Lazy Generators

Reading an ingestion corpus of $N$ documents averaging $b$ bytes each:
- **List comprehension (`[json.loads(line) for line in f]`):** Peak RAM is $O(N \cdot b)$ plus Python object overhead (~2–4$\times$ raw UTF-8 size).
- **Generator (`yield json.loads(line)` + `batched(gen, B)` via `islice`):** Peak RAM is $O(B \cdot b)$ where batch size $B \ll N$ (e.g., $B = 64$).

### Decorator Composition Order

`@A` stacked above `@B` on `fn` compiles to `fn = A(B(fn))`. Calls enter `A` first, then `B`, then `fn`:
- Putting `@timing` **above** `@retry` measures total wall-clock latency *including* backoff sleeps.
- Putting `@retry` **above** `@timing` measures each individual attempt's latency.

### Dataclass vs. Pydantic v2 Validation Cost

Python type annotations (`x: int`) have **zero runtime enforcement**. Pydantic v2 compiles validation trees in Rust (`pydantic-core`), making `model_validate_json()` fast enough for API edges ($\sim 1\text{–}10\,\mu\text{s}$ per small object), while `@dataclass(frozen=True)` (plus `slots=True` on Python 3.10+) avoids validation overhead for hot inner loops (e.g., scoring 50,000 vector chunks).

## 3. Worked Numerical Example

**Scenario:** Ingesting a **4.0 GB** `.jsonl` corpus containing $N = 2{,}000{,}000$ documents (average $b = 2{,}048$ bytes/doc) for embedding, with batch size $B = 128$.

1. **Eager List Approach:**
   - Raw strings + parsed dicts in Python typically expand memory by $\sim 3\times$:
     $$\text{RAM}_{\text{eager}} \approx 4.0\text{ GB} \times 3 = 12.0\text{ GB}$$
   - Plus time-to-first-batch = full disk read + full parse before the first embedding API call starts.
2. **Lazy Generator + `batched(..., 128)`:**
   - Only one batch of 128 parsed dicts sits in memory at a time:
     $$\text{RAM}_{\text{gen}} \approx 128 \times 2{,}048\text{ B} \times 3 \approx 786\text{ KB}$$
   - Memory drops by **$15{,}000\times$**, and the first embedding API call starts in **$<1\text{ ms}$**.

## 4. Minimal Code Pattern

```python
from __future__ import annotations
import functools
import json
import time
from dataclasses import dataclass
from itertools import islice
from typing import Iterable, Iterator, Literal, Optional, TypeVar
from pydantic import BaseModel, ConfigDict, Field, SecretStr, field_validator, model_validator
from pydantic_settings import BaseSettings, SettingsConfigDict

T = TypeVar("T")


def batched(iterable: Iterable[T], n: int) -> Iterator[tuple[T, ...]]:
    """Python 3.9+ batching helper (equivalent to stdlib itertools.batched in 3.12+)."""
    if n < 1:
        raise ValueError("n must be at least 1")
    it = iter(iterable)
    while True:
        chunk = tuple(islice(it, n))
        if not chunk:
            return
        yield chunk


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", env_prefix="AI_")
    api_key: SecretStr  # Fails fast at boot; masked in repr/logs
    default_model: str = "gpt-4o-mini"


class ExtractedClaim(BaseModel):
    """Schema sent to LLM AND enforced at runtime boundary."""
    model_config = ConfigDict(extra="forbid")  # Reject hallucinated keys

    claim: str = Field(min_length=5, description="Atomic factual claim from the source")
    polarity: Literal["supported", "contradicted", "unverified"]
    confidence: float = Field(ge=0.0, le=1.0)
    source_id: Optional[str] = Field(default=None, description="Null if unverified")

    @field_validator("claim")
    @classmethod
    def normalize_whitespace(cls, v: str) -> str:
        return " ".join(v.split())

    @model_validator(mode="after")
    def require_source_when_supported(self) -> "ExtractedClaim":
        if self.polarity == "supported" and not self.source_id:
            raise ValueError("supported claims must cite a source_id")
        return self


# Add slots=True on Python 3.10+ to eliminate per-instance __dict__ memory
@dataclass(frozen=True)
class Chunk:
    """Trusted internal carrier: zero validation overhead in hot scoring loops."""
    doc_id: str
    text: str
    score: float


def timing(fn):
    @functools.wraps(fn)  # Preserves __name__, __doc__, and type introspection
    def wrapper(*args, **kwargs):
        t0 = time.perf_counter()
        try:
            return fn(*args, **kwargs)
        finally:
            elapsed_ms = (time.perf_counter() - t0) * 1000
            print(f"{fn.__name__} elapsed={elapsed_ms:.1f}ms")
    return wrapper


def stream_jsonl(path: str, batch_size: int = 64) -> Iterator[tuple[dict, ...]]:
    """O(batch_size) memory streaming reader compatible with Python 3.9+."""
    def _rows():
        with open(path, encoding="utf-8") as f:
            for line in f:
                if line.strip():
                    yield json.loads(line)
    return batched(_rows(), batch_size)
```

## 5. Failure Modes, Tradeoffs & Production Reality

| Pattern | Common Trap / Failure Mode | Fix |
|---|---|---|
| **`@functools.lru_cache` on class methods** | Caches `self` strongly, preventing garbage collection (memory leak) and breaking across instances | Use module-level functions, `functools.cache` on pure helpers, or Redis for multi-worker sharing |
| **Missing `@functools.wraps`** | Breaks FastAPI/OpenTelemetry/pytest introspection (`wrapper` replaces `fn.__name__`) | Always apply `@functools.wraps(fn)` in decorators |
| **Generator exhaustion** | Iterating a generator twice silently yields 0 items on the second pass (e.g., logging then sending) | Keep generators single-consumer, or explicitly materialize small iterables |
| **Pydantic lax coercion** | `"true"` $\to$ `True` or `3.9` $\to$ `3` silently if not careful; unknown keys silently ignored by default | Use `ConfigDict(extra="forbid", strict=True)` at strict LLM/tool boundaries |
| **Putting `os.getenv` in functions** | Missing key crashes 20 minutes into a batch job instead of at container startup | Use `pydantic_settings.BaseSettings` validated at process boot |

## 6. Interview Angles

### Q1 (Easy): Why doesn't Python's `def parse(x: dict) -> Answer:` enforce types at runtime, and when should you choose `dataclass` vs. `Pydantic BaseModel`?
**Answer:** Python type annotations are metadata stored in `__annotations__` for static checkers (mypy, pyright) and IDEs; the interpreter ignores them at runtime. Use **Pydantic `BaseModel`** at **untrusted boundaries** (HTTP requests, LLM JSON responses, tool arguments, env config) because it validates, coerces, runs custom validators, and exports `model_json_schema()`. Use **`@dataclass(frozen=True)`** (with `slots=True` on Python 3.10+) for **internal, already-validated** objects inside tight loops (chunks, tokens, spans) to avoid validation overhead.

**Cross-questions to expect:**
- *What does `Field(description=...)` do beyond Python documentation?* -> It injects the description directly into `model_json_schema()`, acting as prompt guidance for the LLM.
- *What happens if an LLM adds an unexpected key like `"notes": "..."` to JSON?* -> By default Pydantic ignores extra keys; set `model_config = ConfigDict(extra="forbid")` to reject key drift.

**Trap:** Assuming `answer: Answer = json.loads(text)` validates anything at runtime—if `text` has wrong types, Python silently assigns a raw `dict`.

### Q2 (Medium): You stack `@timing`, `@retry(max_retries=3)`, and `@lru_cache` on an embedding function. What order should they be in, and what subtle bugs can happen?
**Answer:** Correct top-to-bottom order: `@timing` (outermost), `@lru_cache` (middle), `@retry` (innermost—or `@lru_cache` outside `@retry` depending on whether you want cache hits timed). Specifically: `@timing` $\to$ `@lru_cache` $\to$ `@retry` ensures cache hits return in microseconds (timed accurately), cache misses retry transient failures without caching exceptions, and `@timing` captures total end-to-end call time including retries. Subtle bugs: (1) `list[str]` inputs raise `TypeError: unhashable type` in `lru_cache` (pass `tuple`); (2) `lru_cache` is per-process, not shared across Gunicorn/Uvicorn workers; (3) caching on `self` leaks memory.

**Cross-questions to expect:**
- *What happens if you put `@retry` outside `@timing`?* -> You log per-attempt time instead of total request latency, masking retry tail latency in dashboards.
- *Why shouldn't `@retry` catch `Exception` blindly?* -> Retrying 400 Bad Request, 401 Auth errors, or non-idempotent write tools wastes budget and creates duplicate side effects.

**Trap:** Passing mutable arguments (`list`, `dict`) to `@lru_cache`, or forgetting `@functools.wraps` so OpenTelemetry traces label every span `"wrapper"`.

### Q3 (Hard): How would you design a Pydantic v2 validation + streaming pipeline for an LLM that emits 500 structured records in one response?
**Answer:** Never wait for a massive single JSON blob if latency or truncation (`max_tokens`) is a risk. Two production patterns: (1) **JSONL / NDJSON streaming** where the model outputs one self-contained JSON object per line, and an async generator yields and validates each line via `ExtractedClaim.model_validate_json(line)` incrementally—if line 412 truncates, the first 411 records are already saved; or (2) **Partial-JSON streaming + per-item validation** on array elements as each object closes. Always check `finish_reason != "length"`, isolate per-record `ValidationError` so one bad item doesn't discard 499 valid ones, and feed exact `e.errors()` back on targeted retry.

**Cross-questions to expect:**
- *Why is `model_validate_json(s)` preferred over `model_validate(json.loads(s))`?* -> `model_validate_json` parses directly inside `pydantic-core` (Rust) in one pass, avoiding intermediate Python dict allocation and handling strict JSON types more cleanly.
- *How do you enforce cross-record uniqueness (e.g., no duplicate IDs) in Pydantic?* -> Wrap the batch in a parent model with `@model_validator(mode="after")` for full-batch checks, or maintain a seen-set in the streaming generator.

**Trap:** Calling `json.loads()` on partial SSE chunks—partial JSON is syntactically invalid until balanced, and `max_tokens` truncation corrupts an entire monolithic array.

## 7. Takeaways & Connections

- **Stream with generators:** Keep ingestion and token delivery at $O(1)$ or $O(\text{batch})$ memory.
- **Stack decorators deliberately:** Order changes semantics (`@timing` outer, `@retry` inner); always use `@functools.wraps`.
- **Enforce trust boundaries with Pydantic v2:** Use `extra="forbid"`, `Field(description=...)`, `@model_validator`, and `BaseSettings` with `SecretStr`.

**Next & Related Reading:**
- [Async Concurrency & Resilience](./02-async-concurrency-and-resilience.md)
- [Structured Outputs & Constrained Decoding](./04-structured-outputs-and-constrained-decoding.md)
- [Designing Tool Schemas & Scaling Tools](../06-tool-use-and-protocols/02-designing-tool-schemas-and-tool-scaling.md)
