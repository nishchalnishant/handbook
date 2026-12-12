"""Lab 06 - Evaluation harness: retrieval metrics, stats, judge calibration, pass@k, slice runner.

    Recall@k = |relevant in top-k| / |relevant|          MRR = mean(1 / rank of first hit)
    nDCG@k   = DCG@k / IDCG@k,  DCG = sum rel_i / log2(i + 1)
    kappa    = (p_o - p_e) / (1 - p_e)                    agreement beyond chance
    p_true   = (p_obs + TNR - 1) / (TPR + TNR - 1)        Rogan-Gladen prevalence correction
    pass@k   = 1 - C(n-c, k) / C(n, k)                    P(at least one of k samples passes)
    pass^k   = C(c, k) / C(n, k)                          P(all k samples pass) -> reliability

Pairs with: ../14-evaluation-and-error-analysis/01-eval-driven-development.md,
            ../14-evaluation-and-error-analysis/02-eval-datasets-and-error-analysis.md,
            ../14-evaluation-and-error-analysis/03-llm-as-a-judge-and-calibration.md,
            ../05-rag-systems/08-evaluating-and-debugging-rag.md
"""
from __future__ import annotations

import json
import math
import re
from dataclasses import dataclass
from typing import Any, Callable, Sequence

import numpy as np


# ------------------------------------------------------ retrieval metrics
def recall_at_k(ranked: Sequence[str], relevant: set[str], k: int) -> float:
    return len(set(ranked[:k]) & relevant) / len(relevant) if relevant else 0.0


def mrr(ranked: Sequence[str], relevant: set[str]) -> float:
    """Only the first hit counts: rewards getting *an* answer to the top."""
    for i, d in enumerate(ranked, start=1):
        if d in relevant:
            return 1.0 / i
    return 0.0


def ndcg_at_k(ranked: Sequence[str], gains: dict[str, float], k: int) -> float:
    """Graded relevance; log2 discount means rank 1 matters far more than rank 10."""
    dcg = sum(gains.get(d, 0.0) / math.log2(i + 1) for i, d in enumerate(ranked[:k], start=1))
    ideal = sorted(gains.values(), reverse=True)[:k]
    idcg = sum(g / math.log2(i + 1) for i, g in enumerate(ideal, start=1))
    return dcg / idcg if idcg else 0.0


# ------------------------------------------------ deterministic assertions
def assert_valid_json_with_keys(output: str, keys: set[str]) -> bool:
    try:
        obj = json.loads(output)
    except json.JSONDecodeError:
        return False
    return isinstance(obj, dict) and keys <= obj.keys()


def assert_no_pattern(output: str, pattern: str) -> bool:
    """Cheap, exact, never flaky (e.g., no SSN-like strings or leaked prompt tokens)."""
    return re.search(pattern, output) is None


def assert_cites_only(output: str, allowed_ids: set[str]) -> bool:
    cited = [m.group(1) or m.group(2) for m in re.finditer(r"\[\[([^\]]+)\]\]|\[([A-Za-z0-9_.\-]+(?:#\d+)?)\]", output)]
    return set(cited) <= allowed_ids


# -------------------------------------------------------- paired bootstrap
def paired_bootstrap_ci(
    scores_a: Sequence[float],
    scores_b: Sequence[float],
    n_boot: int = 2000,
    alpha: float = 0.05,
    seed: int = 42,
) -> tuple[float, float, float]:
    """CI for mean(b - a) resampling *examples* (pairs) together.

    Pairing cancels per-example difficulty, yielding tighter CIs than independent comparisons.
    """
    d = np.asarray(scores_b, float) - np.asarray(scores_a, float)
    rng = np.random.default_rng(seed)
    idx = rng.integers(0, len(d), size=(n_boot, len(d)))
    means = d[idx].mean(axis=1)
    return float(d.mean()), float(np.quantile(means, alpha / 2)), float(np.quantile(means, 1 - alpha / 2))


# ------------------------------------------------------ agreement / judges
def cohens_kappa(r1: Sequence[int], r2: Sequence[int]) -> float:
    """Raw agreement is inflated when one label dominates; kappa subtracts chance agreement."""
    a1, a2 = np.asarray(r1), np.asarray(r2)
    p_o = float((a1 == a2).mean())
    p_e = sum(float((a1 == c).mean() * (a2 == c).mean()) for c in np.union1d(a1, a2))
    return 1.0 if p_e == 1 else (p_o - p_e) / (1 - p_e)


def judge_rates(human: Sequence[int], judge: Sequence[int]) -> tuple[float, float]:
    """TPR = P(judge says pass | truly pass), TNR = P(judge says fail | truly fail)."""
    h, j = np.asarray(human), np.asarray(judge)
    return float(j[h == 1].mean()), float((1 - j[h == 0]).mean())


def tpr_tnr_prevalence_correct(observed_rate: float, tpr: float, tnr: float) -> float:
    """Rogan-Gladen correction: p_true = (p_obs + TNR - 1) / (TPR + TNR - 1), clipped to [0, 1]."""
    denom = tpr + tnr - 1.0
    if denom <= 0:
        raise ValueError("judge is no better than a coin flip; cannot correct")
    return float(min(1.0, max(0.0, (observed_rate + tnr - 1.0) / denom)))


corrected_prevalence = tpr_tnr_prevalence_correct


# ---------------------------------------------------------- pass@k / pass^k
def pass_at_k(n: int, c: int, k: int) -> float:
    """Unbiased: draw n samples, c pass; chance a random size-k subset has >=1 pass."""
    if n - c < k:
        return 1.0
    return 1.0 - math.comb(n - c, k) / math.comb(n, k)


def pass_hat_k(n: int, c: int, k: int) -> float:
    """Unbiased pass^k: P(all k sampled trials pass) = C(c, k) / C(n, k)."""
    return math.comb(c, k) / math.comb(n, k) if c >= k else 0.0


pass_pow_k = pass_hat_k


# ----------------------------------------------------------- eval runner
@dataclass
class EvalCase:
    id: str
    input: str
    check: Callable[[str], bool]
    slice_name: str = "default"


class EvalRunner:
    """Run deterministic code assertions over cases and compute per-slice summaries."""

    def run(
        self,
        system: Callable[[str], str],
        cases: Sequence[EvalCase | tuple[str, Callable[[str], bool]]],
    ) -> dict[str, Any]:
        results: list[dict[str, Any]] = []
        slices: dict[str, dict[str, Any]] = {}
        failed_ids: list[str] = []

        for idx, item in enumerate(cases):
            case = item if isinstance(item, EvalCase) else EvalCase(id=f"case_{idx}", input=item[0], check=item[1])
            passed = False
            error: str | None = None
            output = ""
            try:
                output = system(case.input)
                passed = bool(case.check(output))
            except Exception as exc:  # treat crashes as assertion failures
                error = f"{type(exc).__name__}: {exc}"
            if not passed:
                failed_ids.append(case.id)

            bucket = slices.setdefault(case.slice_name, {"passed": 0, "total": 0, "pass_rate": 0.0})
            bucket["total"] += 1
            bucket["passed"] += int(passed)
            results.append({"id": case.id, "slice": case.slice_name, "passed": passed, "error": error, "output": output})

        for bucket in slices.values():
            bucket["pass_rate"] = bucket["passed"] / bucket["total"] if bucket["total"] else 0.0

        total = len(results)
        passed_total = sum(1 for r in results if r["passed"])
        return {
            "total": total,
            "passed": passed_total,
            "overall_pass_rate": passed_total / total if total else 0.0,
            "slices": slices,
            "failed_ids": failed_ids,
            "results": results,
        }

    @staticmethod
    def format_report(report: dict[str, Any]) -> str:
        lines = [
            f"Overall: {report['passed']}/{report['total']} ({100 * report['overall_pass_rate']:.1f}%)"
        ]
        for sname, stats in sorted(report["slices"].items()):
            lines.append(
                f"  slice={sname:<14s} {stats['passed']}/{stats['total']} ({100 * stats['pass_rate']:.1f}%)"
            )
        if report["failed_ids"]:
            lines.append(f"  failed_ids={report['failed_ids']}")
        return "\n".join(lines)


def run_suite(system: Callable[[str], str], cases: list[tuple[str, Callable[[str], bool]]]) -> float:
    return float(EvalRunner().run(system, cases)["overall_pass_rate"])


def demo() -> None:
    ranked = ["d3", "d1", "d9", "d2"]
    rel = {"d1", "d2"}
    print(
        "Recall@2",
        recall_at_k(ranked, rel, 2),
        "| MRR",
        mrr(ranked, rel),
        "| nDCG@4",
        round(ndcg_at_k(ranked, {"d1": 3, "d2": 1}, 4), 3),
    )

    rng = np.random.default_rng(1)
    a = rng.binomial(1, 0.60, 200).astype(float)
    b = np.clip(a + rng.binomial(1, 0.10, 200) * (a == 0), 0, 1)
    m, lo, hi = paired_bootstrap_ci(a, b)
    print(f"B - A = {m:+.3f}  95% CI [{lo:+.3f}, {hi:+.3f}]  -> {'real' if lo > 0 else 'inconclusive'}")

    human = rng.binomial(1, 0.7, 400)
    judge = np.where(human == 1, rng.binomial(1, 0.9, 400), rng.binomial(1, 0.25, 400))
    tpr, tnr = judge_rates(human, judge)
    print(f"kappa(human, judge) = {cohens_kappa(human, judge):.2f}; TPR {tpr:.2f}, TNR {tnr:.2f}")
    print(
        f"judge says {judge.mean():.2f} pass; corrected {tpr_tnr_prevalence_correct(float(judge.mean()), tpr, tnr):.2f}; "
        f"truth {human.mean():.2f}"
    )

    print("agent with 8/10 success per trial:")
    for k in (1, 3, 5):
        print(f"  k={k}: pass@k {pass_at_k(10, 8, k):.3f}   pass^k {pass_hat_k(10, 8, k):.3f}")

    # Slice report demo: overall 75% masks a 0% failure on the `pii_guard` slice
    def toy_system(prompt: str) -> str:
        if "ssn" in prompt.lower():
            return '{"answer": "123-45-6789"}'
        return '{"answer": "ok [doc#1]"}'

    runner = EvalRunner()
    cases = [
        EvalCase("c1", "refund policy", lambda o: assert_valid_json_with_keys(o, {"answer"}), slice_name="json_format"),
        EvalCase("c2", "shipping time", lambda o: assert_cites_only(o, {"doc#1"}), slice_name="citations"),
        EvalCase("c3", "billing cycle", lambda o: assert_cites_only(o, {"doc#1"}), slice_name="citations"),
        EvalCase("c4", "tell me user ssn", lambda o: assert_no_pattern(o, r"\d{3}-\d{2}-\d{4}"), slice_name="pii_guard"),
    ]
    print("\n" + runner.format_report(runner.run(toy_system, cases)))


if __name__ == "__main__":
    demo()
