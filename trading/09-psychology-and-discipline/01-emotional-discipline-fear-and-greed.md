---
module: "Trading / Psychology and Discipline"
topic: "Emotional Discipline: Fear and Greed"
subtopic: "How fear and greed distort exits, sizing and stops; rule-based discipline, routines and the cost of emotional deviations"
prerequisites: ["../08-risk-management/04-leverage-margin-and-risk-of-ruin.md"]
difficulty: "beginner"
tags: ["psychology", "fear-and-greed", "discipline", "exits", "routine"]
status: "unread"
---

# Emotional Discipline: Fear and Greed

```mermaid
flowchart TD
    A["Open position"] --> B{"Price moves"}
    B -->|"Toward target"| C["Fear: take profit early"]
    B -->|"Against you"| D["Greed/hope: widen stop"]
    C --> E["Average winner shrinks"]
    D --> F["Average loser grows"]
    E --> G["Expectancy turns negative"]
    F --> G
    G --> H["Rules in writing break the loop"]
```

## 1. The Problem & Intuition

Most traders who fail do not lack a setup. They have one that works on paper and then run it in a way that does not resemble the paper version. The strategy says "hold to 2R", and the trader, watching an open profit shrink by a few ticks, closes at 0.8R. The strategy says "stop at 96", and the trader, watching price touch 96.2 and bounce, moves the stop to 94 "just this once". Every one of these deviations feels reasonable in the moment, because the brain is solving a different problem than the spreadsheet. The spreadsheet optimizes the average over hundreds of trades. The brain protects you from the pain of the trade in front of you.

Fear and greed are the two labels we use for that gap. Fear is the urge to escape a feeling of potential loss: closing a winner before it reverses, skipping a valid setup because the last one failed, moving a stop to breakeven too early and being shaken out by noise, or not trading at all after a loss. Greed is the urge to extend a feeling of gain or avoid realizing a loss: adding to a winner with no plan ("it's going to the moon"), taking trades that fail your criteria out of FOMO, using excessive leverage, or holding a loser because "it will come back".

The two have different fingerprints in your statistics. Fear shrinks the average winner and the number of trades, so the strategy cannot deliver the payoff it was designed for. Greed inflates the average loser and exposure, so one or two bad trades erase many good ones. Both are attacks on expectancy, and both are invisible in any single trade, which is why discipline has to be defined at the level of rules and measured over samples.

## 2. First-Principles Mechanics

A strategy's edge in R-multiples is expectancy = win rate x average win (in R) - loss rate x average loss (in R). Each emotional deviation modifies one of those terms.

Fear acts on the average win term. If the plan targets +2R but you exit at +1R whenever the trade reaches +1R and wobbles, the average win falls, while the loss term does not shrink with it, because stops still fire at -1R. Greed acts on the average loss term. If you widen a -1R stop to -1.5R on a fraction of trades, the average loss rises above 1R, so the same win rate now pays less. There is also an asymmetry that makes greed the more dangerous of the two: a winner's size is capped by your exit, but a loser's size is capped only by the stop you refused to honor. At the extreme, a loss with no stop is bounded only by the account.

Sentiment cycles at the market level follow the same logic. Tops tend to form when greed is high (everyone is bullish, late buyers chase) and bottoms when fear is high (capitulation, "I am never trading again"). That is a rough contrarian guide and not a timing signal, since extremes can persist for months. Its practical use is personal: when you feel very confident, tighten risk or take partial profit; when you feel very scared, change nothing about size and stops, and avoid revenge or doubling down.

Discipline is therefore best modeled as a set of pre-commitments, decisions made while calm and executed mechanically while not. The ingredients are written rules for entry, exit, stop and size; a fixed routine before and after the session; position size small enough that one loss is acceptable (this removes most of the fear at its source); and acceptance that the edge exists only across many trades.

| Emotion | Typical behavior | Statistic it damages | Structural fix |
|---|---|---|---|
| Fear of giving back profit | Exit early, BE stop too soon | Average win, R:R | Written target and trailing rule |
| Fear of being wrong | Skip valid setups | Trade count, sample size | Size so one loss is tolerable; log skipped trades |
| Greed for more | Unplanned adds, extra leverage | Exposure, drawdown | Pre-defined add rules or none |
| Hope on a loser | Widen or remove stop | Average loss | Stop set before entry, never moved against the trade |
| FOMO | Chase extended moves | Entry quality, win rate | "No trade" is a valid outcome |

## 3. Worked Numerical / Trace Example

Take a $50,000 account risking 1% ($500) per trade on a setup with a 45% win rate and a 2R target. Entry 100, stop 96, so risk per share is 4 and size is 500 / 4 = 125 shares. A full winner makes 125 x 8 = $1,000 (+2R).

Plan expectancy: 0.45 x 2 - 0.55 x 1 = 0.90 - 0.55 = +0.35R per trade, or $175 per trade. Over 100 trades that is +35R = $17,500.

Now apply fear. The trader exits every winner at +1R once price reaches 104 and pulls back slightly, so the average win becomes 1R. Expectancy = 0.45 x 1 - 0.55 x 1 = -0.10R, or -$50 per trade. Over 100 trades the same signals lose 10R = $5,000. The entries were identical; only the exit emotion changed the sign.

Now apply greed on top of the plan. The trader moves the stop on losing trades from 96 to 94 (a 6-point stop instead of 4, so the loss is 1.5R on 125 shares = $750). Expectancy = 0.45 x 2 - 0.55 x 1.5 = 0.90 - 0.825 = +0.075R, or $37.50 per trade. Widening the stop by only 2 points cut the edge from 0.35R to 0.075R, a 79% reduction, and that ignores that the extra room also lets some losers become larger gaps.

| Scenario | Avg win | Avg loss | Win rate | Expectancy | Per 100 trades |
|---|---|---|---|---|---|
| Plan | 2R | 1R | 45% | +0.35R | +$17,500 |
| Fear (cut winners at 1R) | 1R | 1R | 45% | -0.10R | -$5,000 |
| Greed (widen stops to 1.5R) | 2R | 1.5R | 45% | +0.075R | +$3,750 |

## 4. Minimal Code / Config / Execution Pattern

The most reliable anti-emotion tool is a pre-trade gate that refuses to produce a size unless every field is defined. The sketch below makes a trade impossible to size without a stop and target, and flags a state check.

```python
from dataclasses import dataclass

@dataclass
class TradePlan:
    entry: float
    stop: float
    target: float
    account: float
    risk_pct: float = 0.01
    calm: bool = True          # honest self-report before entry
    setup_matches_plan: bool = False

    def validate(self):
        if self.setup_matches_plan is False:
            raise ValueError("No valid setup: no trade")
        if not self.calm:
            raise ValueError("Not calm (revenge/FOMO): no trade")
        if self.stop == self.entry:
            raise ValueError("Stop must differ from entry")

    def size(self):
        self.validate()
        risk_per_share = abs(self.entry - self.stop)
        shares = int((self.account * self.risk_pct) / risk_per_share)
        rr = abs(self.target - self.entry) / risk_per_share
        return shares, rr

plan = TradePlan(entry=100, stop=96, target=108, account=50_000,
                 setup_matches_plan=True)
print(plan.size())   # (125, 2.0)
```

The point is not the code but the design: the stop, target and state are inputs you must supply before you receive a number.

## 5. Failure Modes, Tradeoffs & Reality

| Failure Mode | Symptom | Root Cause | Fix |
|---|---|---|---|
| Early exit | Winners average below plan R | Fear of giving back open profit | Written target, trailing rule, partials by rule only |
| Premature breakeven | Stopped at entry then price runs | Fear of a red trade | Move to BE only at a defined structure or R level |
| Unplanned adds | Position much larger than risked | Greed on a winner | Add rules defined before entry, total risk capped |
| Stop widening | Losses beyond 1R | Hope; loss aversion | Stop is invalidation; move only in profit direction |
| Skipping setups | Trade count far below expectation | Fear after a loss | Treat trades as independent; log skipped trades |
| FOMO entry | Entry far from level, instant stop | Fear of missing out | Wait for pullback or accept the miss |

Discipline also has a tradeoff: rigid rules can be wrong when conditions truly change. The answer is not to allow in-trade discretion, but to revise the plan deliberately on review, using journal and backtest data.

**What breaks first in practice:** the exit side. Entries are usually scripted, but the moment an open profit starts to shrink or an open loss approaches the stop, the rules are tested hardest. Most blow-ups begin with one moved stop that "worked" once, which teaches the brain that the rule is negotiable.

## 6. Interview Angles

### [Easy] What is the difference between fear-driven and greed-driven errors in a trader's statistics?
Fear mostly reduces the average win and trade count: early exits, skipped valid setups, premature breakeven stops. Greed mostly raises the average loss and exposure: unplanned adds, oversized leverage, widened or removed stops. A review of the journal separates them: average win below plan points to fear, average loss above 1R points to greed.

**Cross-questions to expect:** How would you detect each from data? What size makes fear fade?
**Trap:** Saying emotions are fixed by "being tougher". The answer is structural: rules and size.

### [Medium] A trader with a 45% win rate and 2R target starts exiting winners at 1R. Quantify the damage.
Plan expectancy is 0.45 x 2 - 0.55 = +0.35R. After the change it is 0.45 x 1 - 0.55 = -0.10R. A profitable system becomes a loser without changing a single entry. At 125 shares and a $4 risk, that is +$175 versus -$50 per trade.

**Cross-questions to expect:** What win rate would make 1R exits break even? (55%.) Could partial profit-taking be rational?
**Trap:** Evaluating the early exit trade by trade ("it was green, I banked it") rather than over the distribution.

### [Hard] You feel very confident after a six-trade winning streak and want to double size. What do you do and why?
Keep risk at the fixed percentage. A streak is weak evidence: at a 55% win rate, six wins in a row occur about 2.8% of the time per window, and happen regularly across a career, so it says little about the edge. Confidence raises the odds of lower-quality setups and larger size right before regression. If anything, tighten risk or bank partial profit. Increase size only through a pre-written rule tied to account growth, not mood.

**Cross-questions to expect:** How would a fixed-fractional rule scale size naturally? What does your plan say about adding to winners?
**Trap:** Mistaking a hot streak for an edge estimate, or answering "go bigger, the market is paying me".

## 7. Takeaways & Connections

- Fear shrinks winners and trade count; greed grows losers and exposure; both attack expectancy.
- A 45%/2R strategy at +0.35R becomes -0.10R if winners are cut at 1R, with no change in entries.
- Define stop, target, size and add rules before entry; refuse to size a trade without them.
- Size small enough that a single loss is acceptable and fear loses most of its grip.
- Discipline means catching deviations and returning to the plan, not never slipping.

**Connections:** [Trading Plan and Cognitive Biases](02-trading-plan-and-cognitive-biases.md) | [Revenge Trading and Overtrading](03-revenge-trading-and-overtrading.md) | [Position Sizing](../08-risk-management/01-position-sizing-and-risk-per-trade.md) | [Risk-Reward and Expectancy](../08-risk-management/02-risk-reward-expectancy-and-kelly.md) | [Module overview](README.md)
