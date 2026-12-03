---
module: "09 — Agents & Agentic Systems"
topic: "Agent Reasoning Loops"
subtopic: "ReAct, Plan-and-Execute, Reflection/Reflexion, Tree-of-Thoughts, Quadratic Token Growth, and Stopping Conditions"
prerequisites: ["../09-agents-and-agentic-systems/01-workflows-vs-agents-and-orchestration-patterns.md", "../05-prompt-and-context-engineering/03-context-engineering.md"]
difficulty: intermediate
tags: ["react", "plan-and-execute", "reflexion", "tree-of-thoughts", "stopping-conditions", "token-growth", "reasoning-loops"]
status: unread
---

# Agent Reasoning Loops

```mermaid
flowchart TB
    subgraph ReAct["ReAct (Interleaved Local Loop)"]
        R1["Thought: reason from obs"] --> R2["Action: tool call"] --> R3["Observation: tool result"] --> R1
    end
    subgraph PlanExec["Plan-and-Execute (Decoupled)"]
        P1["Planner LLM: full step DAG"] --> P2["Executor: run step(s) / tool(s)"]
        P2 --> P3{"Replan needed?"}
        P3 -->|"Yes"| P1
        P3 -->|"No"| P2
    end
    subgraph ToT["Tree-of-Thoughts (Branch & Prune)"]
        T0["State s_0"] --> T1["Branch b candidates"] --> T2["Value Score & Prune top-k"] --> T3["Expand / Backtrack"]
    end
```

## 1. The Problem & Intuition

Plain Chain-of-Thought (CoT) keeps reasoning locked inside parametric weights: if the model needs live facts or hits an error halfway through, it hallucinates confidently. Tool use bridges external reality, yet an agent still needs a **cognitive control loop** to decide *when* to think, *whether* to plan ahead or react step-by-step, *how* to critique failed attempts, and *when* to stop before burning infinite tokens.

Four canonical reasoning loops trade off **adaptability, token cost, latency, and search breadth**:
1. **ReAct** (Reason + Act): Step-by-step interleaved `Thought` $\to$ `Action` $\to$ `Observation`.
2. **Plan-and-Execute** (and **ReWOO / LLMCompiler**): Upfront multi-step plan generation separated from execution (and optional replanning).
3. **Reflection / Reflexion**: Explicit post-hoc self-critique (and verbal episodic memory across trials).
4. **Tree-of-Thoughts (ToT)**: Multi-branch search with scoring, pruning, and backtracking over reasoning states.

---

## 2. First-Principles Mechanics & Math

### Comparing the Four Reasoning Loops

| Loop Pattern | Control Flow | LLM Calls per Task | Strengths | Failure Modes & Limits |
| :--- | :--- | :--- | :--- | :--- |
| **ReAct** | Greedy sequential: $T$ interleaved think+act steps | $T + 1$ | Grounded in live observations; adapts immediately to surprises | Quadratic context growth; tunnel vision; loops on unhelpful errors |
| **Plan-and-Execute** | 1 large Planner call $\to$ $k$ small Executor steps ($\pm$ Replan) | $1 + k$ (or $1$ if **ReWOO**/compiled DAG runs tools without intermediate LLM calls) | Cheap executors; parallelizes independent steps (**LLMCompiler**); resists goal drift | Upfront plan goes stale if step 1 fails unexpectedly; requires replanner |
| **Reflection / Reflexion** | Draft/Trajectory $\to$ Evaluator/Critique $\to$ Revised Trial (+ episodic reflection note) | $m \cdot (T + 2)$ for $m$ trials | Converts execution failures (unit tests, tracebacks) into actionable verbal constraints | Self-critique without external ground truth reinforces model blind spots |
| **Tree-of-Thoughts (ToT)** | Breadth/Best-first search: branch factor $b$, beam width $k$, depth $d$ | $O(k \cdot b \cdot d)$ | Escapes greedy local optima via lookahead & backtracking | Exponential token/latency blowup; evaluator model can mis-score branches |

*Note on reasoning models (`o3`, Claude thinking, DeepSeek-R1)*: Native extended-thinking models perform implicit CoT + backtracking inside hidden/visible `thinking` tokens *within* a single ReAct turn, reducing the need for explicit external ToT on many coding/math tasks—yet they still require external tool loops and hard budgets when interacting with the world.

### Quadratic Token Growth Across Steps

In a standard ReAct loop where full history accumulates without compaction or tool-result clearing, turn $t \in \{0, \dots, T\}$ resends the entire prefix $P_0 = P_{\text{sys}} + S_{\text{tools}} + u_0$ plus all prior `(thought + action + observation)` increments $\Delta$ (typically $\Delta \approx 300\text{–}2{,}000$ tokens/step):

$$N_{\text{in}}(T) = \sum_{t=0}^{T} (P_0 + t \cdot \Delta) = (T + 1) P_0 + \frac{T(T + 1)}{2} \Delta$$

- Because of the $\frac{1}{2} T^2 \Delta$ term, **doubling steps from $T=10$ to $T=20$ roughly quadruples the incremental context cost** (and even with prompt caching, the cache only covers the prefix up to turn $t-1$, meaning each step still pays cache-read/write + fresh $\Delta$ attention compute).
- **Plan-and-Execute / ReWOO mitigation**: By planning a dependency DAG upfront (`#E1 = search(X)`, `#E2 = search(Y)`, `#E3 = synthesize(#E1, #E2)`), independent tools run in parallel and intermediate raw tool blobs never repeatedly inflate $T$ sequential planner turns.

### Tree-of-Thoughts Compute Complexity

With branching factor $b$ candidate thoughts per node, beam width $k$ retained states per level, and depth $d$:

$$N_{\text{nodes}} \approx 1 + b + k \cdot b \cdot (d - 1) \quad (\text{beam search}), \quad \text{or } O(b^d) \text{ (unpruned)}$$

Only use ToT when (a) branching is genuinely combinatorial (puzzles, multi-path architecture search), (b) an objective verifier scores states, and (c) latency/cost of $20\text{–}100\times$ calls is acceptable.

### Duplicate-Call & Stopping Conditions (Hard Guardrails)

Never rely on *"Stop when you have enough information"* in the prompt as your only exit condition. Enforce deterministic stopping rules in the orchestrator:

| Condition | Implementation Rule | Action on Trigger |
| :--- | :--- | :--- |
| **Max turns / tool calls** | `steps >= max_steps` (e.g., 8–15 interactive, 50+ background) | Inject `"Step limit reached"` and call LLM once with `tool_choice="none"` |
| **Token & USD budget** | Track `cum_input + cum_output` and running `usd >= max_usd` | Abort loop cleanly; return partial state + missing items |
| **Wall-clock deadline** | `time.monotonic() - t0 >= max_seconds` | Cancel pending async tool tasks; return partial answer |
| **Duplicate-call detector** | Normalize `(tool_name, canonical_json(args))`; count hits per run | On count $== 2$: inject system warning *"Already called with identical args; change approach."* On count $\ge 3$: halt or escalate |
| **No-progress detector** | Track consecutive steps where tool calls return empty/error or state hash is unchanged | Terminate loop after $N = 3$ zero-progress turns |

---

## 3. Worked Numerical Example

Compare token cost for a **10-step research task** ($T = 10$ tool turns + 1 final synthesis = 11 LLM calls) under **Standard Uncompacted ReAct** vs. **ReAct with Tool-Result Clearing** vs. **Plan-and-Execute (with cheap executor)**:

- **Parameters**: $P_0 = 2{,}500$ tokens (system + tools + query). Each tool step adds $c = 100$ output tokens (`Thought` + `Action`) and $r = 1{,}200$ observation tokens ($\Delta = 1{,}300$ tok/step).
- **Pricing (uncached Frontier)**: $\$3.00 / 1\text{M}$ input, $\$15.00 / 1\text{M}$ output.

1. **Standard ReAct ($T = 10$):**
   $$N_{\text{in}} = 11(2{,}500) + \frac{10 \times 11}{2}(1{,}300) = 27{,}500 + 71{,}500 = 99{,}000\text{ input tokens}$$
   Output tokens = $10(100) + 400 = 1{,}400$.
   Total Cost = $0.099 \times \$3.00 + 0.0014 \times \$15.00 = \$0.297 + \$0.021 = \mathbf{\$0.318}$.

2. **ReAct + Tool-Result Clearing (keep only the last 2 full observations verbatim; older observations replaced by 60-token summary stubs):**
   - Average retained observation history after turn 2 caps at $\sim 2(1{,}300) + (t - 2)(160)$ instead of $t(1{,}300)$.
   - Input tokens drop to $\approx 11(2{,}500) + 1{,}300 + 2{,}600 + \sum_{t=3}^{10}(2{,}600 + 160(t-2)) \approx 57{,}500$ input tokens (**42% reduction**, cost $\approx \mathbf{\$0.194}$).

3. **Plan-and-Execute (1 Frontier Planner + 4 parallel batches on Small Model `$0.20/1M` + 1 Frontier Synthesis):**
   - Frontier Planner (`2,500` in, `250` out) + Frontier Synthesizer (`2,500 + 3,000` condensed facts in, `400` out) = `8,000` in + `650` out = $\$0.0338$.
   - Small-model extraction over $10$ tool outputs ($\sim 25{,}000$ in total) = $\$0.005$.
   - Total Cost $\approx \mathbf{\$0.039}$ (**88% cheaper than uncompacted ReAct**) and runs in ~3–4s instead of 12–15s!

---

## 4. Minimal Code Pattern

A ReAct loop with explicit **duplicate-call detection**, **no-progress tracking**, **budget enforcement**, and **Reflexion-style retry note** on repeated errors:

```python
import hashlib, json, time
from collections import Counter
from dataclasses import dataclass, field


@dataclass
class LoopGuard:
    max_steps: int = 10
    max_usd: float = 0.25
    max_seconds: float = 45.0
    max_duplicate_calls: int = 2
    max_no_progress: int = 3

    steps: int = 0
    usd: float = 0.0
    t0: float = field(default_factory=time.monotonic)
    call_counts: Counter = field(default_factory=Counter)
    consecutive_errors: int = 0

    def check_before_step(self) -> str | None:
        if self.steps >= self.max_steps:
            return "max_steps"
        if self.usd >= self.max_usd:
            return "max_usd"
        if time.monotonic() - self.t0 >= self.max_seconds:
            return "max_seconds"
        if self.consecutive_errors >= self.max_no_progress:
            return "no_progress"
        return None

    def check_tool_call(self, name: str, args: dict) -> str | None:
        sig = f"{name}:{hashlib.sha256(json.dumps(args, sort_keys=True).encode()).hexdigest()[:12]}"
        self.call_counts[sig] += 1
        if self.call_counts[sig] > self.max_duplicate_calls:
            return f"LOOP_DETECTED: You already called {name} with identical arguments {self.max_duplicate_calls} times. Pick a different strategy or stop."
        return None


async def react_with_guards(goal: str, llm, exec_tool, guard: LoopGuard) -> dict:
    messages = [{"role": "user", "content": goal}]
    while (stop_reason := guard.check_before_step()) is None:
        resp = await llm(messages)
        guard.steps += 1
        guard.usd += resp.cost_usd
        messages.append(resp.assistant_msg)

        if not resp.tool_calls:
            return {"status": "done", "answer": resp.text, "steps": guard.steps, "usd": guard.usd}

        results = []
        turn_had_success = False
        for call in resp.tool_calls:
            dup_err = guard.check_tool_call(call.name, call.args)
            if dup_err:
                out = {"ok": False, "error": dup_err}
            else:
                out = await exec_tool(call.name, call.args)
                if out.get("ok"):
                    turn_had_success = True
            results.append({"role": "tool", "tool_call_id": call.id, "content": json.dumps(out)})

        guard.consecutive_errors = 0 if turn_had_success else guard.consecutive_errors + 1
        messages.extend(results)

    # Graceful partial answer when stopped by guard
    messages.append({"role": "user", "content": f"Stopped ({stop_reason}). Summarize findings and gaps."})
    final = await llm(messages, tool_choice="none")
    return {"status": f"stopped:{stop_reason}", "answer": final.text, "steps": guard.steps, "usd": guard.usd}
```

---

## 5. Failure Modes, Tradeoffs & Production Reality

| Failure Mode | Symptom | Root Cause | Mitigation |
| :--- | :--- | :--- | :--- |
| **Infinite identical retry loop** | Calls `get_order(id="123")` 8 times | Opaque error `"Error 400"` gives model no hint | Return semantic error hints + hard duplicate-call detector |
| **Plan staleness in Plan-and-Execute** | Steps 3–5 fail because Step 1 returned unexpected shape | Open-loop execution without replanning check | Trigger replanner when any step fails or invalidates plan assumptions |
| **Reflexion sycophancy** | Self-critique says *"Looks great!"* on broken answer | Model lacks grounded external feedback | Pair reflection with **code/test/validator signals** or a stronger separate judge |
| **Quadratic cost spike** | Step 12 costs 10x Step 1 | Raw 4KB HTML/JSON tool outputs kept in history | Prune/stub tool outputs older than 2 turns; store blobs externally by reference |
| **ToT compute explosion** | Single query runs 60 LLM calls and hits 45s timeout | Unbounded branching $b$ and depth $d$ | Prefer single-model thinking tokens or `best-of-N` with verifier before ToT |
| **Premature stopping** | Answers after 1 partial search | Missing completion criteria in prompt | Add explicit stop checklist and `tool_choice="required"` on mandatory lookup step 1 |

---

## 6. Interview Angles

### Q1 (Easy): How does ReAct improve on Chain-of-Thought, and what new failure modes does it introduce?
**Answer:** Chain-of-Thought (CoT) keeps reasoning purely inside the model's parametric weights, so it fails or hallucinates whenever live data, private state, or exact external computation is required. **ReAct** interleaves `Thought` $\to$ `Action` (tool call) $\to$ `Observation` (grounded external result), letting each reasoning step condition on real environment feedback. However, ReAct introduces new operational failure modes: quadratic input token growth ($O(T^2)$) across steps, infinite retry loops on ambiguous errors, latency per round trip, and indirect prompt injection from external observations.

- **Cross-questions to expect:**
  - *What happens if a tool returns a 10,000-token result on step 1 of a 10-step ReAct loop?* — Every subsequent step re-pays for those 10,000 tokens ($10 \times 10\text{K} = 100\text{K}$ extra input tokens) and suffers "lost-in-the-middle" attention dilution.
  - *Why do you still need a step cap even if you tell the model "stop once you know"?* — Prompt instructions are soft constraints; ambiguous or contradictory observations regularly trap models in endless verification loops.
- **Trap:** Claiming CoT and ReAct are mutually exclusive—ReAct *is* CoT interleaved with external tool observations.

### Q2 (Medium): Compare Plan-and-Execute (or ReWOO/LLMCompiler) against ReAct. When does each win?
**Answer:** **ReAct** interleaves planning and acting one step at a time—it wins when the environment is highly unpredictable and every next action depends heavily on the previous result (e.g., debugging an unknown codebase error). **Plan-and-Execute** generates a multi-step plan (or parallelizable DAG in ReWOO/LLMCompiler) upfront using a strong planner model, executes independent steps concurrently with cheap workers/code, and only calls a replanner on deviations. It wins on cost and latency for tasks with structured, parallelizable subgoals (e.g., multi-source research or multi-entity lookups), but fails if the planner makes rigid assumptions that break on step 1 without a replanning trigger.

- **Cross-questions to expect:**
  - *How does ReWOO reduce token cost compared to ReAct?* — ReWOO plans symbolic variable placeholders (`#E1`, `#E2`) upfront so the planner doesn't re-read every raw tool observation between every single step.
  - *How does Reflexion differ from basic single-turn Reflection?* — Basic reflection critiques within one run; **Reflexion** stores verbal self-reflection lessons in episodic memory across *multiple trials* using environment feedback (like test failures) so trial $t+1$ avoids trial $t$'s mistakes.
- **Trap:** Recommending Plan-and-Execute without a replanning loop for dynamic tasks—open-loop plans break on the first unexpected 404.

### Q3 (Hard): An agent exhibits quadratic token growth and occasionally enters a 12-step loop alternating between two search queries (`search("A")` $\to$ `search("B")` $\to$ `search("A")`...). How do you prevent both mathematically and in code?
**Answer:** Alternating A-B-A-B loops bypass naive consecutive-duplicate checks (`prev_call == curr_call`), and quadratic growth comes from keeping all prior raw observations in `messages`.
1. **Window-wide duplicate & oscillation detection**: Maintain a normalized `Counter` of `(tool_name, canonical_args)` across the *entire run* (not just `step - 1`). At count 2, inject a steering note forcing a strategy pivot; at count 3 (or if total unique new facts added over the last 3 turns is zero), terminate with `tool_choice="none"` and return a partial answer.
2. **Flatten token growth from $O(T^2)$ to near-$O(T)$**: Keep a compact structured working memory (`TaskState`) of extracted facts/IDs, replace tool outputs older than the last 2 turns with 1-line stub references (`[search("A") returned 5 docs; key IDs stored in TaskState]`), and keep the system + tools prefix static for prompt caching.

- **Cross-questions to expect:**
  - *Does prompt caching eliminate quadratic cost completely?* — No: prompt caching discounts repeated *prefix* tokens (typically 75–90%), yet each turn $t$ still writes new uncached observation tokens $\Delta$ and consumes attention KV cache memory—and if you mutate/prune earlier messages mid-run, you *bust* the cache prefix! To combine caching with pruning, only compact at fixed checkpoint intervals (e.g., every 6 turns) rather than sliding-window trimming on every turn.
  - *When is Tree-of-Thoughts worth its $O(k \cdot b \cdot d)$ cost over ReAct + Reflection?* — Only when local choices are irreversible/combinatorial and a cheap deterministic evaluator can prune bad branches early (e.g., SQL/theorem search), otherwise single-model test-time thinking + Reflexion is far more cost-effective.
- **Trap:** Checking only `last_call == current_call` for loop detection, which completely misses A-B-A-B or A-B-C-A-B-C cycles, or sliding-window trimming every turn while assuming prompt caching still hits 100%.

---

## 7. Takeaways & Connections

- **Match loop to uncertainty**: Use **ReAct** for tight observation-dependent exploration, **Plan-and-Execute** for parallelizable multi-step plans, **Reflexion** when tests/validators provide ground truth, and **ToT** only for high-value combinatorial search.
- **Tame $O(T^2)$ token growth**: Cap step counts, stub out old tool outputs at periodic compaction checkpoints (preserving prefix cache hits), and store large artifacts by reference.
- **Hard stops beat soft prompts**: Track run-wide `(tool, args)` counters, zero-progress turns, token/USD spend, and wall-clock time outside the model.
- **Next steps**: Manage long-horizon context and state across turns in [Agent Memory Systems](../09-agents-and-agentic-systems/03-agent-memory-systems.md), and scale beyond a single loop in [Multi-Agent Architectures](../09-agents-and-agentic-systems/04-multi-agent-architectures.md).
