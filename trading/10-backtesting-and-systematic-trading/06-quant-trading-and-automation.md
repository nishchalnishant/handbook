---
module: "Trading / Backtesting and Systematic Trading"
topic: "Quant Trading and Automation"
subtopic: "Strategy families, hypothesis-to-live workflow, execution loop, kill switches, monitoring, infrastructure and automation levels"
prerequisites: ["05-market-data-and-broker-apis.md"]
difficulty: "advanced"
tags: ["quant-trading", "automation", "kill-switch", "monitoring", "stat-arb", "trend-following", "mean-reversion", "market-making"]
status: "unread"
---

# Quant Trading and Automation

```mermaid
flowchart TD
    A["Hypothesis with economic rationale"] --> B["Precise rules"]
    B --> C["Backtest with costs"]
    C --> D["Walk-forward, WFE above 0.5"]
    D --> E["Paper trading"]
    E --> F["Live at minimum size"]
    F --> G["Scale with hard limits"]
    G --> H["Monitor: logs, P&L, heartbeat"]
    H -->|"Limit breached"| I["Kill switch: flatten and halt"]
    I --> J["Formal review"]
    J --> B
```

## 1. The Problem & Intuition

Discretionary traders fail in predictable ways: they skip valid signals after a loss, hold losers past the stop, and cannot watch five markets for 24 hours. Quantitative trading answers by encoding the rules, position sizing and risk limits in code so that the computer runs the same process every time. Automation reduces emotion and delay. It does not create edge. A badly specified or overfit strategy automated simply loses money faster and without hesitation.

The engineering problem then flips. A human notices that something looks wrong; a program does not. A bug that sends the wrong side, a feed that goes stale, or a strategy that stops behaving like its backtest will trade confidently into a loss. So a production system is a trading strategy surrounded by controls whose job is to stop it: position limits, daily loss limits, heartbeats and a way to flatten everything. Most of the discipline in this lesson is about that perimeter.

## 2. First-Principles Mechanics

**What a quant system does.** It generates signals (a moving-average cross, RSI below 30 at support), sizes positions (for example 1% risk per trade from ATR and account equity), executes orders (limit at a level or market on signal) and manages risk (maximum positions, maximum daily loss, stop orders).

**Strategy families.** Each has a characteristic payoff shape, which drives sizing and expectations.

| Family | Idea | Win rate | Avg win:loss | Main risk |
|---|---|---|---|---|
| Trend following | Buy strength, short weakness (MA cross, Donchian breakout, 12-month momentum) | 30 to 45% | 2:1 to 5:1 | Long drawdowns in choppy ranges |
| Mean reversion | Fade extremes (RSI(2), Bollinger touches, z-score) | 55 to 70% | 1:1 to 1.5:1 | Strong trends, "oversold" keeps falling |
| Statistical arbitrage | Trade the spread of cointegrated pairs (Engle-Granger, Johansen, z-score) | 60 to 75% | 1:1 to 2:1 | Permanent pair decoupling |
| Market making | Quote both sides, earn the spread | 70 to 85% | 0.5:1 to 1:1 | Fast directional moves, adverse selection |

Trend following is typified by the Turtle system and time-series momentum; its low win rate demands psychological and capital tolerance (see [Trend Following](../07-trading-strategies/01-trend-following.md)). Mean reversion at daily horizons includes RSI(2) and overnight gap fills (see [Mean Reversion](../07-trading-strategies/03-mean-reversion.md)). Stat arb needs two legs and beta hedging and works until relationships break. Pure market making is a millisecond business for institutions; a retail analogue is limit-order scalping in illiquid names or selling options premium.

**Hypothesis to live.** Start from an economic or behavioral rationale rather than a mined pattern: "momentum persists because institutions accumulate over weeks." Write rules in plain language first, because every ambiguous word becomes a bug: entry trigger, stop placement, exit, size formula, maximum positions, daily loss limit. Code them exactly and verify a short period trade by trade. Backtest with at least 1 to 2 ticks per side and no lookahead, aiming for 200 or more trades (see [Backtesting Basics](01-backtesting-basics.md)). Validate with walk-forward requiring WFE above 0.5 (see [Walk-Forward and Forward Testing](03-walk-forward-and-forward-testing.md)). Paper trade 30 to 100 trades verifying signal timing, partial-fill and reject handling, and feed stability. Go live at the smallest size to stress execution, not to earn. Scale only when live metrics match paper within tolerance, with hard limits on position per instrument, daily loss (auto kill) and drawdown from peak that requires human review.

**Execution loop.** The production loop is: receive data event, update state, compute target position, diff against actual position, submit idempotent orders for the difference, process fill events, reconcile with the broker, log everything, check risk limits. Computing target position and sending the delta (rather than "buy 100") makes the system self-healing after missed fills.

**Latency and infrastructure.** If the edge lasts days, a well-coded Python process on a cloud VPS suffices and a few hundred milliseconds are irrelevant. If the edge lasts seconds, you need co-location and direct market access, i.e. institutional infrastructure. Use a VPS rather than a laptop, heartbeats that alert when no activity is logged for X minutes, automatic reconnection and token refresh, and tested failure modes (feed drops mid-trade; order sent without confirmation).

**Levels of automation.** Manual with a checklist, then semi-automated (alerts, you place orders), then fully automated. Move up only when the strategy is validated and execution (slippage, partial fills, errors) is understood.

**LLMs in the workflow.** Language-model agents can assist research (summarizing filings, drafting backtest code, triaging alerts) but should not sit in the order path without deterministic guardrails: the risk layer, position limits and kill switch must be ordinary code. See [AI agents and agentic systems](../../ai-engineering/09-agents-and-agentic-systems/README.md) for tool-use and guardrail patterns, and [ML](../../ml/README.md) for model-based signals and their validation pitfalls.

## 3. Worked Numerical / Trace Example

**Sizing from ATR.** Account \$50,000, risk 1% = \$500 per trade. ATR(14) is \$2.00, stop 1.5 ATR = \$3.00 per share. Shares $=500/3=166$. Notional at \$80 is $166\times80=\$13{,}280$, 26.6% of the account, so a gross-exposure cap (say 25%) would trim it to $12{,}500/80=156$ shares. The cap, not the risk rule, binds.

**Kill switch.** Daily loss limit 2% = \$1,000. Position 156 shares, stop \$3: a stop-out costs about \$468. Two stop-outs total \$936 and the third trade is the last that can run; any further fill pushing realized plus unrealized below -\$1,000 flattens and halts. Because slippage can exceed the stop, set the limit with margin below the true tolerance.

**Backtest versus live comparison.** Backtest: expectancy +0.30R over 200 trades, max drawdown 9R. Live after 60 trades: +0.22R, drawdown 5R, slippage 0.4 ticks worse. Degradation is 27%, in the "investigate, do not scale" band; slippage explains roughly 0.05R, leaving 0.03R unexplained, within noise ($1.4/\sqrt{60}=0.18$R standard error).

**Heartbeat.** Strategy trades every 5 to 30 minutes in market hours. Alert if no log line for 15 minutes during sessions. A silent 45-minute data stall would have missed 2 to 9 expected signals.

## 4. Minimal Code / Config / Execution Pattern

```python
from dataclasses import dataclass, field

@dataclass
class RiskLimits:
    max_position: int = 200
    max_daily_loss: float = 1000.0
    max_drawdown_pct: float = 0.10

@dataclass
class Engine:
    limits: RiskLimits
    equity_start: float
    equity_peak: float = 0.0
    realized_today: float = 0.0
    position: int = 0
    halted: bool = False
    log: list = field(default_factory=list)

    def on_fill(self, qty_signed, price, pnl_realized=0.0):
        self.position += qty_signed
        self.realized_today += pnl_realized
        self.log.append(("fill", qty_signed, price))

    def check_limits(self, unrealized, equity):
        self.equity_peak = max(self.equity_peak or equity, equity)
        dd = 1 - equity / self.equity_peak
        if (self.realized_today + unrealized <= -self.limits.max_daily_loss
                or dd >= self.limits.max_drawdown_pct):
            self.halted = True                         # flatten and stop trading
            self.log.append(("KILL", self.realized_today + unrealized, dd))
        return self.halted

    def order_delta(self, target):
        """Send the difference to target, never a fixed 'buy 100'."""
        if self.halted:
            return -self.position                     # only allowed action: flatten
        target = max(-self.limits.max_position, min(self.limits.max_position, target))
        return target - self.position

if __name__ == "__main__":
    e = Engine(RiskLimits(), equity_start=50_000.0)
    print(e.order_delta(156))                         # 156
    e.on_fill(156, 80.0)
    print(e.check_limits(unrealized=-1200.0, equity=48_800.0))   # True
    print(e.order_delta(156))                         # -156 (flatten)
```

The loop that calls this must also write every order, fill and cancellation with timestamps, push alerts (email, Telegram, Slack) on trades, errors and anomalous drawdown, and run in separate environments (development, backtest, paper, live) with code promoted through tests and version control.

## 5. Failure Modes, Tradeoffs & Reality

| Failure Mode | Symptom | Root Cause | Fix |
|---|---|---|---|
| Runaway orders | Position far above intended | Retry loop without idempotency or limits | Position cap; idempotent ids; delta-to-target orders |
| Silent outage | No signals for hours | Feed drop, crash, expired token | Heartbeat alerts; auto-reconnect; token refresh |
| Cost underestimation | Backtest edge gone live | Zero or minimal costs; HFT-style turnover | 1 to 2 ticks per side; half-spread; impact for size |
| Overfit automation | Fast losses live | Curve-fit strategy deployed | Walk-forward, forward test, simple rules |
| Ad-hoc live edits | Unexplained behavior | Hot-fixing code after a loss | Version control; formal review; staged environments |
| Overriding the algo | Results diverge from model | Discretionary interference | Trust the system or turn it off |
| Pair decoupling | Stat-arb spread never reverts | Structural break | Hard stop on spread z-score and time stop; cointegration re-test |

**What breaks first in practice:** the human around the system. The code usually works as written; the failures are an unmonitored outage, a manual override after a drawdown, or a hotfix pushed into a live process. Changes should flow only through a formal review, with live losses logged and compared with backtest expectations rather than acted on emotionally.

## 6. Interview Angles

### [Easy] Does automating a strategy improve it?

No. It removes emotion and delay and enables 24-hour coverage, but a flawed or overfit strategy loses faster when automated. The edge comes from the logic and risk management.

**Cross-questions to expect:** What do you gain from semi-automation first? Which parts of the system must never be generated by an LLM?

**Trap:** Claiming automation increases returns by itself.

### [Medium] Account \$100,000, risk 0.5% per trade, daily loss kill at 2%. Stop distance \$2.50. How many shares and how many consecutive full losses before the kill?

Risk per trade is \$500, so shares $=500/2.50=200$. A full loss is \$500, so the kill at \$2,000 triggers on the fourth consecutive full loss ($2000/500=4$), earlier if slippage makes any stop worse than \$500. At a 45% win rate, four straight losses has probability $0.55^4\approx9.2\%$ for any given four-trade stretch, so a system that trades four or more times a day will hit the kill on a meaningful minority of days (roughly one in eleven for exactly four trades) even with a genuine edge.

**Cross-questions to expect:** Would you set the kill below your pain threshold? How does the kill interact with open orders?

**Trap:** Ignoring slippage on the stop.

### [Hard] Live results lag backtest: expectancy 0.12R versus 0.35R over 80 trades, and a colleague wants to reoptimize. Respond.

First test whether the gap is statistically meaningful: with trade sigma 1.4R the standard error is $1.4/\sqrt{80}=0.157$R, so the 0.23R gap is about 1.5 standard errors, suggestive, not conclusive. Break it down: measured slippage versus assumed (convert to R), rule adherence in the trade log, regime (volatility, trend character), and hidden backtest bias. Do not reoptimize on 80 trades; that fits noise and invalidates the test. Hold size, extend the sample to a pre-agreed trade count, and apply a stop rule such as halting if expectancy is below zero at 150 trades or drawdown exceeds the Monte Carlo 95th percentile.

**Cross-questions to expect:** How does the Monte Carlo drawdown inform the review threshold? When would you deprecate the strategy?

**Trap:** Retuning in response to a drawdown instead of diagnosing.

## 7. Takeaways & Connections

- Automation enforces process; it does not create edge.
- Choose a strategy family by its payoff shape (win rate versus win:loss) and match the sizing and psychology to it.
- Follow hypothesis, rules, backtest, walk-forward, paper, minimum-size live, scale.
- Order the delta to target; make orders idempotent; reconcile with the broker.
- Hard limits (position, daily loss, drawdown) and a tested kill switch are part of the strategy.
- Monitor with logs, P&L tracking, heartbeats and alerts; change code only through review.
- LLM agents may assist research but must not bypass deterministic risk controls.

**Connections:** [Backtesting Basics](01-backtesting-basics.md), [Overfitting and Robustness](02-overfitting-and-robustness.md), [Walk-Forward and Forward Testing](03-walk-forward-and-forward-testing.md), [Market Data and Broker APIs](05-market-data-and-broker-apis.md), [Leverage, Margin and Risk of Ruin](../08-risk-management/04-leverage-margin-and-risk-of-ruin.md), [Position Sizing](../08-risk-management/01-position-sizing-and-risk-per-trade.md), [AI agents and agentic systems](../../ai-engineering/09-agents-and-agentic-systems/README.md), [ML overview](../../ml/README.md).
