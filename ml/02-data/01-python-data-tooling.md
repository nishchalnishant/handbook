---
module: "02 — Data"
topic: "Python & Data Tooling"
subtopic: "NumPy Broadcasting, Views vs Copies, Memory Dtypes, Pandas Pitfalls vs Polars Lazy Execution, and Sparse Matrices"
prerequisites:
  - "../01-math-foundations/README.md"
difficulty: "intermediate"
tags:
  - "python"
  - "numpy"
  - "pandas"
  - "polars"
  - "pyarrow"
  - "scipy-sparse"
  - "vectorization"
status: "unread"
---
# Python & Data Tooling

```mermaid
flowchart LR
    RAW["Raw CSV / Parquet on Disk"] -->|"Eager Pandas"| MEM["Full Materialization (object Strings + int64)"]
    RAW -->|"Lazy Polars scan_parquet"| PLAN["Query Optimizer (Predicate + Projection Pushdown)"]
    PLAN -->|"Streaming Arrow Batches"| COMPACT["Typed Numeric / Sparse Matrix (float32 / CSR)"]
    COMPACT -->|"Contiguous C-Order Buffer"| MODEL["Scikit-Learn / PyTorch / XGBoost"]
```

## 1. The Problem & Intuition

A feature script that processes 50,000 rows in 2 seconds on a laptop routinely blows past a 15-minute timeout or crashes with an out-of-memory (`OOM`) error when pointed at 10 million production rows. The algorithm did not change—the **memory layout and execution model** failed.

Standard Python lists and row-wise Pandas loops (`iterrows()`, `apply(axis=1)`) treat every number or string as a heap-allocated Python object (`~28` bytes per `int`, `~50+` bytes per short string) scattered across memory. Each iteration forces the CPython interpreter to unbox objects, chase pointers, and check types dynamically. Worse, eager file readers load every column into RAM before filtering, and naive one-hot encoding turns high-cardinality categoricals into terabyte-scale dense matrices.

Every fast Python ML data pipeline rests on four mechanical habits:
1. **Contiguous typed arrays (NumPy / Arrow)** so inner loops execute in compiled C or SIMD vector instructions instead of the Python interpreter.
2. **Explicit view-vs-copy and broadcast discipline** so you eliminate silent shape bugs and accidental memory mutations.
3. **Sparse representations (SciPy CSR/CSC)** whenever high-cardinality features are mostly zeros.
4. **Lazy query planning and chunked streaming (Polars / PyArrow)** when tables approach or exceed single-node RAM.

## 2. First-Principles Mechanics

### NumPy Memory Model, Views, and Cache Locality

A NumPy `ndarray` consists of a raw contiguous memory buffer plus a lightweight header storing `dtype`, `shape`, and `strides` (the byte offset required to step along each axis). Because every element has identical fixed width (e.g., 4 bytes for `float32`, 8 bytes for `float64`), operations compile down to tight C/BLAS loops without pointer chasing.

- **Slicing returns a view; fancy indexing returns a copy.** A slice such as `b = a[2:5]` creates a new header pointing into `a`'s underlying buffer with adjusted offset and strides—zero bytes copied, and mutating `b` mutates `a`. By contrast, `a[[2, 3, 4]]` or boolean masking `a[a > 0]` allocates a new buffer because arbitrary indices cannot be expressed with constant strides.
- **Row-major (C-order) cache locality.** By default (`order="C"`), the last axis is contiguous in memory. Summing `a.sum(axis=1)` on a `(10000, 10000)` matrix streams sequentially through CPU cache lines, whereas `a.sum(axis=0)` jumps by `10000 * 8 = 80 KB` per step, thrashing L1/L2 caches.
- **Dtype promotion traps.** Default numeric arrays are `int64` or `float64`. Mixing a `float32` feature matrix with a `float64` scalar or column silently upcasts the result to `float64`, doubling RAM consumption and halving SIMD lane density.

### Broadcasting Rules and Silent Shape Bugs

Broadcasting aligns arrays of different shapes without copying data by virtually stretching size-`1` dimensions. Shapes are compared **right-to-left**:
1. Pad the shorter shape with `1`s on the left until ranks match.
2. Along each axis, dimensions are compatible if they are equal or one of them is `1`.
3. Any axis of size `1` is given stride `0` during iteration—read repeatedly without allocating memory.

The classic trap is **unintended outer-product broadcasting**: adding a 1D vector of shape `(3,)` to a column vector of shape `(3, 1)` pads `(3,)` to `(1, 3)` and broadcasts both into `(3, 3)` with no error raised.

### Pandas Pitfalls vs. Polars & Apache Arrow

| Dimension | Pandas (`object` / NumPy backend) | Polars (`Apache Arrow` backend) | Production Impact |
|---|---|---|---|
| **Execution model** | Eager; every chained step materializes intermediates | Lazy (`scan_*` + `.collect()`); optimizes full DAG | Polars skips unused columns/rows via pushdown |
| **String storage** | `object` dtype stores Python `str` pointers unless `string[pyarrow]` or `category` | Contiguous UTF-8 Arrow buffers + offsets | Converting low-cardinality strings to `category` cuts Pandas RAM `10x+` |
| **Parallelism** | Single-threaded Python GIL for most `apply` / groupby ops | Multi-threaded Rust execution across all cores | `5x`–`15x` speedup on multi-GB joins and aggregations |
| **Out-of-core scale** | Manual `read_csv(..., chunksize=...)` loops | `collect(engine="streaming")` processes Arrow batches | Constant bounded RAM on datasets larger than memory |
| **Silent mutation bugs** | Chained `df[cond]["col"] = val` (`SettingWithCopyWarning`) | Immutable expressions (`with_columns`) | Always use `df.loc[cond, "col"] = val` in Pandas |

Two Pandas idioms break pipelines silently in practice:
1. **`iterrows()` / `apply(axis=1)`**: Boxes every row into a new `Series` object (`100x`–`500x` slower than vectorized NumPy/Pandas column arithmetic or `np.select`).
2. **Many-to-many join fan-out**: Merging `orders` onto `users` when `users` has duplicate keys silently multiplies row counts and inflates downstream sums. Always assert uniqueness or check `validate="many_to_one"` in `pd.merge(..., validate="many_to_one")`.

### SciPy Sparse Matrices (CSR vs. CSC)

One-hot encoding, bag-of-words, and TF-IDF produce matrices that are `>99%` zeros. Storing dense `float64` values wastes gigabytes and stalls memory bandwidth.

- **CSR (Compressed Sparse Row)**: Stores `data`, `indices`, and `indptr` grouped by row. Fast for **row slicing**, dot products with feature weights (`X @ w`), and feeding `scikit-learn` linear models or XGBoost.
- **CSC (Compressed Sparse Column)**: Grouped by column. Fast for **column slicing**, feature-wise variance/scaling, and tree split finding over sorted feature columns.

## 3. Worked Numerical / Trace Example

### Part A — Dense vs. Sparse Memory Footprint

Suppose you have $N = 1{,}000{,}000$ user events and a single categorical column `city_id` with $K = 50{,}000$ unique cities, plus 20 dense `float32` numeric features:
- **Dense `float64` OHE matrix:**
  $$1{,}000{,}000 \times 50{,}000 \times 8 \text{ bytes} = 4.0 \times 10^{11} \text{ bytes} = 400 \text{ GB}$$
  Even downcasting to `float32` requires `200 GB`—impossible on a standard `64 GB` training VM.
- **CSR Sparse `float32` OHE matrix:** Each row has exactly 1 nonzero entry ($\text{nnz} = 1{,}000{,}000$).
  - `data` (`float32`): $1{,}000{,}000 \times 4\text{ B} = 4.0\text{ MB}$
  - `indices` (`int32`): $1{,}000{,}000 \times 4\text{ B} = 4.0\text{ MB}$
  - `indptr` (`int32`, length $N+1$): $1{,}000{,}001 \times 4\text{ B} \approx 4.0\text{ MB}$
  - **Total CSR footprint:** $\approx 12.0\text{ MB}$—a **$33{,}333\times$ memory reduction**.

### Part B — Silent Broadcasting Bug & Pandas `object` vs. `category` Trace

1. **Silent broadcast:** Suppose `X` has shape `(3, 1)` (predicted scores per sample) and `y` has shape `(3,)` (true labels). Computing `err = X - y`:
   - Align right-to-left: `(3, 1)` vs `(1, 3)` (left-padded).
   - Output shape becomes **`(3, 3)`** instead of `(3,)`! Every sample is subtracted from every label, giving a `9`-element matrix instead of a `3`-element error vector, and `np.mean(err ** 2)` silently computes the wrong MSE without raising an exception.
   - **Fix:** Explicitly align with `y.reshape(-1, 1)` or `X.ravel() - y`.
2. **String column RAM:** For $1{,}000{,}000$ rows of 10-character country codes (`~60` bytes per Python `str` object + 8-byte pointer = `68 MB` in `object` dtype), converting to `category` with 200 unique countries stores `int16` codes (`2 MB`) + 200 unique strings (`~14 KB`), shrinking column memory from **`68 MB` to `2.01 MB` (`~34x` reduction)**.

## 4. Minimal Production / Reference Pattern

```python
from __future__ import annotations

import numpy as np
import pandas as pd
from scipy import sparse


def standardize_rows_safe(x: np.ndarray) -> np.ndarray:
    """Standardize a 2D float32 feature matrix along columns without silent broadcast bugs."""
    x32 = np.asarray(x, dtype=np.float32)
    if x32.ndim != 2:
        raise ValueError(f"Expected 2D array, got shape {x32.shape}")
    mean = x32.mean(axis=0, keepdims=True)  # shape (1, D)
    std = np.maximum(x32.std(axis=0, keepdims=True), np.float32(1e-6))
    return (x32 - mean) / std


def optimize_dataframe_dtypes(df: pd.DataFrame, cat_threshold: float = 0.05) -> pd.DataFrame:
    """Downcast numeric columns and convert low-cardinality object columns to category."""
    out = df.copy()
    for col in out.columns:
        series = out[col]
        if pd.api.types.is_float_dtype(series):
            out[col] = series.astype(np.float32)
        elif pd.api.types.is_integer_dtype(series):
            out[col] = pd.to_numeric(series, downcast="integer")
        elif pd.api.types.is_object_dtype(series):
            if len(series) > 0 and (series.nunique(dropna=False) / len(series)) < cat_threshold:
                out[col] = series.astype("category")
    return out


def encode_sparse_indices(indices: list[int], n_categories: int) -> sparse.csr_matrix:
    """Build a CSR one-hot matrix directly without materializing a dense array."""
    n_rows = len(indices)
    rows = np.arange(n_rows, dtype=np.int32)
    cols = np.asarray(indices, dtype=np.int32)
    vals = np.ones(n_rows, dtype=np.float32)
    return sparse.csr_matrix((vals, (rows, cols)), shape=(n_rows, n_categories))


if __name__ == "__main__":
    sample = np.array([[1.0, 10.0], [2.0, 20.0], [3.0, 30.0]], dtype=np.float64)
    normed = standardize_rows_safe(sample)
    sparse_ohe = encode_sparse_indices([0, 4, 2], n_categories=1000)
    print(normed.dtype, normed.shape, sparse_ohe.shape, sparse_ohe.nnz)
```

For multi-GB Parquet/CSV ETL before feeding NumPy or PyTorch, prefer Polars lazy evaluation with explicit column projection:

```python
from __future__ import annotations

import polars as pl


def aggregate_user_spend_lazy(parquet_glob: str, min_amount: float = 0.0) -> pl.DataFrame:
    """Push filters and column projections down to the Parquet reader."""
    lazy_plan = (
        pl.scan_parquet(parquet_glob)
        .filter(pl.col("amount") > min_amount)
        .select(["user_id", "amount", "country"])
        .group_by("user_id")
        .agg(
            pl.col("amount").sum().alias("total_spend"),
            pl.col("amount").count().alias("txn_count"),
        )
    )
    return lazy_plan.collect()
```

## 5. Failure Modes, Tradeoffs & Reality

| Failure Mode | Symptom | Root Cause | Fix |
|---|---|---|---|
| **Silent outer broadcast** | Shape jumps from `(N,)` to `(N, N)` and loss/MSE is silently wrong | Operating on `(N, 1)` and `(N,)` without matching rank | Assert shapes explicitly and use `keepdims=True` or `.reshape(-1, 1)` |
| **View mutation corruption** | Upstream training array changes unexpectedly after slice modification | NumPy slice `a[i:j]` shares memory buffer with parent | Call `.copy()` before mutating any sliced view |
| **Join fan-out inflation** | Downstream revenue/counts double or triple with zero exceptions | `pd.merge` on a key with duplicate rows on one or both sides | Pass `validate="many_to_one"` (or `"one_to_one"`) and assert row counts |
| **Chained indexing silent no-op** | Conditional column update leaves `NaN` or old values untouched | `df[mask]["col"] = val` mutates a temporary copy | Always use `df.loc[mask, "col"] = val` |
| **Dense OHE OOM crash** | Memory spikes to tens/hundreds of GB during `pd.get_dummies` | Dense `float64` matrix allocated for high-cardinality categories | Use `OneHotEncoder(sparse_output=True)` or SciPy CSR directly |
| **`float64` silent upcast** | RAM usage doubles mid-pipeline | Mixing `float32` matrix with `float64` scalar/Series | Cast explicitly with `np.float32(...)` and check `.dtype` in tests |

**What breaks first in practice:** Slow jobs almost always fail due to either **eager full-table materialization** (reading 30 columns when 4 are needed) or **Python-level row iteration** (`iterrows`, `groupby().apply(custom_fn)`). Switching `groupby().apply(...)` to vectorized built-ins or `transform()` and pruning columns at scan time typically yields a `10x`–`50x` speedup before touching hardware.

## 6. Interview Angles

### [Easy] Why is `df.apply(fn, axis=1)` dramatically slower than vectorized NumPy/Pandas column arithmetic, and how do you rewrite conditional row logic?
- **Answer:** `apply(axis=1)` invokes `fn` once per row inside the Python interpreter, constructing and boxing a temporary Pandas `Series` with index alignment overhead for every single row. Vectorized column operations (`df["a"] + df["b"]`) and conditional primitives (`np.where`, `np.select`) execute directly in contiguous C/SIMD loops over the underlying typed buffers without Python boxing.
- **Cross-questions to expect:**
  - *What if a custom function must run per group?* → Use built-in C-backed `.agg()` or `.transform()` aggregations (`sum`, `mean`, `shift`, `cumsum`) first; only fall back to `.apply()` on small pre-aggregated groups.
  - *How does `groupby().transform("mean")` differ from `groupby().agg("mean")`?* → `agg` collapses one row per group; `transform` broadcasts the group statistic back to the original index length so you can compute within-group deviations in one line.
- **Trap:** Claiming `df.apply()` is "vectorized" because it has no explicit `for` keyword in user code—it is still a Python loop under the hood.

### [Medium] Explain NumPy's broadcasting rules and construct an example where broadcasting creates a silent bug rather than raising a `ValueError`.
- **Answer:** Broadcasting compares shapes right-to-left: missing leading dimensions are padded with `1`, and two axes are compatible if they are equal or one is `1` (which is stretched virtually via `stride=0`). Silent bug: subtracting a `(100,)` target vector `y` from a `(100, 1)` prediction array `y_hat` pads `y` to `(1, 100)` and produces a `(100, 100)` pairwise difference matrix. Subsequent reductions like `.mean()` silently return an erroneous scalar.
- **Cross-questions to expect:**
  - *Does broadcasting allocate extra memory for the stretched array?* → No, NumPy sets the stride along the stretched axis to `0` so reads repeat the same offset. However, the *output* of `A + B` still allocates a full `(100, 100)` result buffer.
  - *When is a `(N, 1) - (1, N)` broadcast intentional?* → Computing pairwise distance matrices (e.g., for k-NN or RBF kernels), where you explicitly want all $N^2$ differences.
- **Trap:** Thinking NumPy compares shapes left-to-right; `(3, 4) + (3,)` fails (`4 != 3`), whereas `(3, 4) + (4,)` succeeds because alignment starts from the trailing axis.

### [Hard] You must join and aggregate a 40 GB Parquet clickstream table with a 2 GB user table on a single 32 GB RAM machine to build training features. Why does Pandas OOM, and how do Polars and Apache Arrow solve it?
- **Answer:** Eager `pd.read_parquet` materializes all columns in RAM, turns variable-length strings into heap-allocated Python `object` pointers (`3x`–`5x` inflation over Parquet size), and builds intermediate copies during `.merge()` and `.groupby()`. Polars with `pl.scan_parquet` builds a logical query plan first: **projection pushdown** reads only the columns referenced downstream, **predicate pushdown** skips Parquet row groups using min/max column statistics before decompression, Apache Arrow stores strings in contiguous flat buffers without Python object headers, and streaming execution processes bounded batches so peak memory stays well below 32 GB.
- **Cross-questions to expect:**
  - *If you feed the resulting features into `scikit-learn` or `XGBoost`, how do you avoid blowing up RAM at the `.to_pandas()` boundary?* → Downcast floats to `float32`, keep high-cardinality IDs out of dense OHE, or pass zero-copy Arrow/NumPy buffers (`df.to_numpy(dtype=np.float32)`) directly.
  - *What about CSR vs. CSC sparse matrices if the resulting feature matrix has 200k sparse columns?* → Store/slice rows in CSR for mini-batching and linear/MLP models; convert to CSC only if column-wise filtering or tree split scanning requires fast column access.
- **Trap:** Calling `pl.read_parquet()` instead of `pl.scan_parquet()`—eager `read_parquet` bypasses predicate/projection pushdown and still loads the entire table before filtering.

## 7. Takeaways & Connections

- **Think in buffers and strides:** Contiguous C-order `float32` arrays, `category`/Arrow strings, and SciPy CSR/CSC sparse matrices cut memory by `10x`–`1000x` over Python objects and dense `float64`.
- **Never trust silent shapes or joins:** Always check view-vs-copy semantics, guard rank alignment to prevent outer broadcasts, and pass `validate=` on DataFrame merges to catch fan-out early.
- **Push filters to disk:** Use lazy scanning (`pl.scan_parquet`) or explicit `usecols`/`chunksize` so you never materialize columns or rows you immediately discard.
- **Next:** [EDA, Cleaning & Preprocessing](02-eda-cleaning-and-preprocessing.md) turns these clean arrays and tables into leakage-free model inputs via `ColumnTransformer` pipelines.
- **Related:** [SQL for Interviews](04-sql-for-interviews.md) covers relational joins, fan-out bugs, and window aggregations directly in the warehouse before pulling data into Python.
