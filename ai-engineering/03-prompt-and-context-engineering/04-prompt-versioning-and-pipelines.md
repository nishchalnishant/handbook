---
module: "03 — Prompt & Context Engineering"
topic: "Prompt Versioning & Pipelines"
subtopic: "Prompts as Code, Registries, Jinja Hygiene, Portability & CI Gating"
prerequisites: ["01-prompt-anatomy-and-design.md"]
difficulty: intermediate
tags: ["prompt-versioning", "jinja2", "prompt-registry", "ci-cd", "observability", "ssti"]
status: unread
---
# Prompt Versioning & Pipelines

```mermaid
flowchart LR
    GIT["Git Repo: prompts/*.yaml + *.j2 + tests/golden/*.jsonl"] --> CI["CI Gate: Render + Schema + Golden Eval + Significance Test"]
    CI -->|"Pass (no regression)"| REG["Prompt Registry (Labels: canary / production)"]
    CI -->|"Fail"| BLOCK["Block Merge"]
    REG -->|"Cached fetch + bundled fallback"| APP["App Pipeline (Chain / Router / Map-Reduce)"]
    APP -->|"OTel Trace (prompt.name, prompt.version, model, cost)"| OBS["Observability & Rollback Monitor"]
```

## 1. The Problem & Intuition

In prototypes, prompts live as inline Python f-strings (`f"Summarize {doc}..."`). In production, inline strings quickly become unmaintainable: nobody can diff prompt edits against cost spikes, a tweak for one model silently breaks another, missing variables render silently as `"None"`, and rolling back a bad prompt requires a full service redeploy.

Production teams treat **prompts + model + hyperparameters + output schema as a single versioned software artifact**:
- **Templated** (Jinja2 with `StrictUndefined`, never concatenating user text into template source).
- **Semantically versioned** (`major.minor.patch`) in Git and/or a **Prompt Registry** with mutable deployment labels (`canary`, `production`) for instant pointer rollback.
- **CI-gated** against render tests, schema tests, and a golden eval suite before reaching traffic.
- **Traced** in production with `prompt.name`, `prompt.version`, model, latency, tokens, and user feedback.

### Semantic Versioning for Prompts

| Bump | Trigger | Example |
|---|---|---|
| **MAJOR (`2.0.0`)** | Breaks downstream code or output schema | Adding a required JSON key, renaming an enum value |
| **MINOR (`1.3.0`)** | Intentional behavior/quality change | New business rule, added few-shot example, changing `model` or `temperature` |
| **PATCH (`1.2.1`)** | Typo or whitespace cleanup with zero intended behavior change | Fixing a spelling error in instructions |

**Crucial rule:** Prompt text and model/params are coupled—a prompt tuned on `claude-sonnet-4` often fails or changes verbosity on `gpt-4.1-mini`. Store `model`, `temperature`, `max_tokens`, and `schema` inside the same versioned YAML manifest.

## 2. First-Principles Mechanics & Math

Before diving into statistical tests, think of a tiny 30-example prompt eval like flipping a slightly weighted coin: even if a new prompt actually changed nothing, random sampling noise swings the observed pass rate by $\pm 11\%$, tricking teams into shipping regressions or rejecting real wins.

### Cross-Provider Portability Normalization

Different providers diverge on system fields (`system` role vs top-level `system` vs `instructions`), token parameter names (`max_completion_tokens` vs `max_tokens`), and tool/schema modes. Store provider-neutral prompt manifests and compile them through a thin adapter layer at call time, re-running your full golden eval suite whenever swapping providers.

### CI Regression Gating & Statistical Significance

A common trap in prompt CI is promoting or blocking changes based on noisy differences on tiny eval sets. For a binary pass/fail metric on $N$ paired eval cases between `production` ($v_1$) and `candidate` ($v_2$), let $p$ be baseline accuracy. The standard error of a single proportion is:

$$\text{SE} = \sqrt{\frac{p(1 - p)}{N}}$$

For paired comparisons on the **exact same $N$ inputs**, **McNemar's test** (binary pass/fail) or the **Wilcoxon signed-rank test** (continuous judge/F1 scores) isolates discordant pairs ($v_1$ pass / $v_2$ fail vs. $v_1$ fail / $v_2$ pass), giving much higher statistical power than unpaired $t$-tests.

### Compounding Failure & Cost in Multi-Step Pipelines

In sequential pipelines (Chain: `Extract -> Classify -> Retrieve -> Draft`), errors compound multiplicatively ($R = \prod_i p_i$) while latencies sum ($\sum_i T_i$). In Router and Fan-Out (Map-Reduce) pipelines, validate typed outputs at every step boundary so malformed data never cascades downstream.

## 3. Worked Numerical Example

**Scenario:** A CI gate tests a candidate prompt `v2.4.0` against `production` (`v2.3.0`, baseline pass rate $p = 0.88$) on a golden eval set.

1. **Why $N = 30$ is too noisy:**
   - Standard error: $\text{SE} = \sqrt{\frac{0.88 \times 0.12}{30}} = \mathbf{5.93\%}$.
   - A $95\%$ confidence interval is $\pm 1.96 \times 5.93\% = \pm 11.6\%$! A "2% improvement" on 30 examples is pure coin-flip noise.
2. **Paired test on $N = 200$ golden cases:**
   - Suppose `v2.3.0` passed 176/200 ($88.0\%$) and `v2.4.0` passed 186/200 ($93.0\%$).
   - Inspect discordant pairs: $b = 14$ cases fixed by `v2.4.0` (fail $\to$ pass), $c = 4$ cases regressed (pass $\to$ fail).
   - McNemar statistic (with continuity correction):
     $$\chi^2 = \frac{(|b - c| - 1)^2}{b + c} = \frac{(|14 - 4| - 1)^2}{14 + 4} = \frac{81}{18} = 4.50 \quad (p \approx 0.034 < 0.05)$$
   - Statistically significant improvement **plus** CI inspects the 4 regressions to ensure none violate a critical safety/blocker case before promoting to `canary`.

## 4. Minimal Code Pattern

```python
from __future__ import annotations

import threading
import time
from collections import OrderedDict
from dataclasses import dataclass
from typing import Generic, TypeVar
from jinja2 import BaseLoader, Environment, StrictUndefined
import yaml


# StrictUndefined fails loudly on missing vars; pass untrusted inputs strictly as data vars
_JINJA_ENV = Environment(loader=BaseLoader(), undefined=StrictUndefined, autoescape=False)
T = TypeVar("T")


class TTLCache(Generic[T]):
    """Thread-safe bounded LRU cache with monotonic TTL expiration (unlike @lru_cache)."""

    def __init__(self, maxsize: int = 256, ttl_seconds: float = 60.0) -> None:
        self.maxsize = maxsize
        self.ttl_seconds = ttl_seconds
        self._store: OrderedDict[tuple[str, str], tuple[T, float]] = OrderedDict()
        self._lock = threading.Lock()

    def get(self, key: tuple[str, str]) -> T | None:
        now = time.monotonic()
        with self._lock:
            entry = self._store.get(key)
            if entry is None:
                return None
            val, expires_at = entry
            if now >= expires_at:
                del self._store[key]
                return None
            self._store.move_to_end(key)
            return val

    def set(self, key: tuple[str, str], value: T) -> None:
        expires_at = time.monotonic() + self.ttl_seconds
        with self._lock:
            if key in self._store:
                self._store.move_to_end(key)
            self._store[key] = (value, expires_at)
            while len(self._store) > self.maxsize:
                self._store.popitem(last=False)


@dataclass(frozen=True)
class PromptArtifact:
    name: str
    version: str
    model: str
    params: dict
    system_template: str
    user_template: str

    def render(self, **variables) -> list[dict[str, str]]:
        """Pass user input ONLY as variables—never compile user strings as template source."""
        sys_txt = _JINJA_ENV.from_string(self.system_template).render(**variables)
        usr_txt = _JINJA_ENV.from_string(self.user_template).render(**variables)
        return [
            {"role": "system", "content": sys_txt},
            {"role": "user", "content": usr_txt},
        ]


class PromptRegistry:
    def __init__(self, remote_client, fallback_dir: str = "prompts/", ttl_seconds: float = 60.0):
        self.remote = remote_client
        self.fallback_dir = fallback_dir
        # Real TTL cache so mutable label rollbacks (e.g. production -> v1.2) take effect within ttl_seconds
        self._cache: TTLCache[PromptArtifact] = TTLCache(maxsize=256, ttl_seconds=ttl_seconds)

    def get_by_label(self, name: str, label: str = "production") -> PromptArtifact:
        """Fetch from registry with monotonic TTL cache; fall back to bundled Git YAML on outage."""
        key = (name, label)
        cached = self._cache.get(key)
        if cached is not None:
            return cached
        try:
            data = self.remote.fetch(name=name, label=label, timeout=1.5)
        except Exception:
            with open(f"{self.fallback_dir}/{name}.yaml", encoding="utf-8") as f:
                data = yaml.safe_load(f)
        artifact = PromptArtifact(**data)
        self._cache.set(key, artifact)
        return artifact
```

## 5. Failure Modes, Tradeoffs & Production Reality

| Failure Mode | Cause | Mitigation |
|---|---|---|
| **Server-Side Template Injection (SSTI)** | Formatting user text with `env.from_string(user_template_with_user_input)` | Always keep templates in static repo/registry; pass untrusted text strictly via `.render(user_msg=raw)` |
| **Silent `"None"` / empty variables** | Using Python `.format()` or default Jinja `Undefined` when a dict key is missing | Use `jinja2.StrictUndefined` + render unit tests on every commit |
| **Registry outage or stale cache** | App blocks on HTTP call, or `@lru_cache` never expires after a label rollback | Synchronous uncached fetch or unbounded/no-TTL in-memory cache | Use a bounded `TTLCache` (`time.monotonic()`) + **bundle last-known-good YAML** in the container |
| **Prompt changes bypass code review** | Non-engineers edit `"production"` label live in a SaaS UI with no eval gate | Treat UI edits as PRs or restrict `production` promotion to CI-verified version hashes |
| **Unattributable prod regression** | Logs record answer text, not `prompt_version` + `model` + `rendered_hash` | Emit OpenTelemetry GenAI attributes (`prompt.name`, `prompt.version`, `gen_ai.request.model`) on every span |

## 6. Interview Angles

### Q1 (Easy): Why shouldn't production prompts be hardcoded as Python f-strings inside application services?
**Answer:** Hardcoded f-strings tangle prompt wording with business logic, lack semantic versioning and parameter coupling (`model`, `temperature`, `schema`), silently turn `None` values into literal `"None"` strings, cannot be rolled back without a full binary deploy, and prevent non-broken observability (traces can't attribute cost or complaint spikes to a specific prompt version). Moving prompts into versioned YAML/Jinja templates with `StrictUndefined`, CI golden tests, and labeled registry pointers fixes all five issues.

**Cross-questions to expect:**
- *What happens if the external prompt registry service goes down?* -> Applications must cache resolved versions in memory with a TTL and fall back to a bundled default manifest shipped inside the container image.
- *Should `model` and `temperature` live in the prompt manifest or global app config?* -> In the prompt manifest: a prompt's behavior is coupled to the exact model and sampling settings it was evaluated against.

**Trap:** Letting anyone edit the `"production"` prompt live in a web UI without running the CI regression suite or keeping an immutable audit trail.

### Q2 (Medium): Explain Jinja2 Server-Side Template Injection (SSTI) in LLM pipelines and how you prevent it while supporting dynamic templates.
**Answer:** SSTI occurs if untrusted user or retrieved text is interpolated *before* template compilation—for example, `f"Review: {user_input} {{% if tier=='pro' %}}..."` passed into `jinja_env.from_string(...)`. An attacker submitting `{{ self.__init__.__globals__ }}` or `{{ config }}` can execute arbitrary code or leak secrets! Prevention: (1) Never construct template *source strings* from user/RAG data—load only static, version-controlled templates; (2) Pass untrusted data exclusively as variables to `.render(query=user_input)`; (3) Use `StrictUndefined` (and `SandboxedEnvironment` if tenants can ever customize templates) plus unit tests verifying `{{ 7*7 }}` inside user input renders literally as `{{ 7*7 }}`, never `49`.

**Cross-questions to expect:**
- *Can retrieved RAG documents trigger SSTI too?* -> Yes! Any scraped webpage or doc containing `{{...}}` or `{...}` breaks Python `str.format()` (`KeyError` on JSON examples!) or triggers SSTI if concatenated prior to rendering.
- *Why does Python `.format()` frequently crash on prompts containing JSON examples?* -> Literal curly braces `{` in JSON must be doubled `{{`, which humans constantly forget; Jinja2 `{{ var }}` avoids colliding with single-brace JSON.

**Trap:** Thinking SSTI is only a web HTML bug (`autoescape=True` doesn't stop code execution in `from_string`, and `autoescape=True` corrupts quotes in LLM text with `&quot;`).

### Q3 (Hard): Design a CI/CD and canary rollout pipeline for prompt updates that prevents both silent quality regressions and runaway cost/latency spikes.
**Answer:** Four-stage promotion pipeline:
1. **Static & Fast Checks (Every PR, $<10\text{ s}$):** Lint YAML schema, verify Jinja rendering with `StrictUndefined` on fixture payloads, and assert rendered prefix token count stays within budget (catching accidental prefix-cache invalidation or bloat).
2. **Offline Golden Eval Gate (Every Prompt PR):** Run 100–500 stratified golden cases + critical regression/injection cases against `candidate` vs. `production`. Gate on: (a) 100% pass on critical invariant/schema tests, (b) paired statistical check (McNemar/Wilcoxon $p < 0.05$ for claims of improvement, or non-inferiority bound for cost-saving swaps), and (c) output token & latency delta bounds.
3. **Canary Rollout (Deterministic Hash Routing):** Tag version in registry as `canary` (e.g., 5% of `user_id` hashes so multi-turn sessions stay consistent on one version). Log `prompt.name`, `prompt.version`, schema failure rate, latency P95/P99, cost/request, and user thumbs-down.
4. **Automated Rollback:** Trigger instant label revert (`production -> prev_version`) if JSON validation failure spikes, P99 breaches SLA (new prompt increased output length), or online judge/feedback drops $>5\%$.

**Cross-questions to expect:**
- *Why route canary traffic by `hash(user_id)` or `hash(session_id)` instead of random per-request 5%?* -> Random per-request routing flips prompt behavior mid-conversation and pollutes session-level metrics.
- *How do you keep golden eval CI fast and cheap when a prompt is non-deterministic?* -> Run deterministic schema/assertion checks on every commit, cache unchanged responses, and run full $3$-repeat LLM-judge evals only on PRs touching `prompts/`.

**Trap:** Relying on a single overall mean score in CI—a prompt can gain +4% on easy FAQs while silently regressing -20% on high-value enterprise billing tickets. Always slice metrics by category!

## 7. Takeaways & Connections

- **Version the whole contract:** Bundle template + model + params + output schema under semantic versioning.
- **Sanitize templates & resilience:** Use `StrictUndefined`, never pass user/RAG text as template source, and pair remote registries with in-memory TTL + local fallback.
- **Ship like code:** Gate PRs with paired statistical evals on stratified golden sets, roll out via session-consistent canary labels, and log versions on every trace.

**Next & Related Reading:**
- [Programmatic Prompt Optimization & DSPy](./05-programmatic-prompt-optimization-dspy.md)
- [CI/CD, Rollouts & Prompt Lifecycle](../13-ai-architecture-and-llmops/05-cicd-rollouts-and-prompt-lifecycle.md)
- [Observability, Tracing & Incident Response](../13-ai-architecture-and-llmops/06-observability-tracing-and-incident-response.md)
- [Eval-Driven Development](../14-evaluation-and-error-analysis/01-eval-driven-development.md)
