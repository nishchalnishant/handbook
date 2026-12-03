---
module: "Trading / Advanced Concepts"
topic: "Intermarket Analysis"
subtopic: "Bonds, equities, commodities and currencies; yield curve, copper, credit spreads, gold/copper ratio, commodity currencies"
prerequisites: ["01-multiple-timeframe-analysis.md"]
difficulty: "intermediate"
tags: ["intermarket", "yield-curve", "credit-spreads", "dxy", "risk-on-risk-off", "macro-confirmation"]
status: "unread"
---

# Intermarket Analysis

```mermaid
flowchart LR
    Y["Bond yields"] -->|"Discount rate"| E["Equities"]
    D["US dollar (DXY)"] -->|"Inverse pricing effect"| C["Commodities"]
    C -->|"Export revenue"| F["Commodity currencies (AUD, CAD)"]
    K["Credit spreads"] -->|"Risk appetite"| E
    E -->|"Confirm or diverge"| T["Your chart signal"]
    C --> T
    F --> T
```

## 1. The Problem & Intuition

You have a clean bullish setup on the S&P 500: a bounce off the 200-day average on strong volume. You buy, and the index slices through support two days later. What the equity chart could not show was that the 10-year yield had just jumped 40 basis points, high-yield credit spreads were widening for three weeks, and copper had broken a multi-month floor. The signals that mattered were on other screens.

Markets are not independent. Capital is finite and moves between stocks, bonds, commodities and currencies according to growth expectations, inflation, interest rates and risk appetite. A signal on one chart is a statement about one slice of that flow, and other slices often move first or disagree. Intermarket analysis (the term is associated with John Murphy's work) means checking whether related markets confirm or contradict your trade before you commit.

The mental model is a set of instruments on a dashboard. One gauge reading oddly may be noise; three gauges telling the same story is information. You are not predicting the macro economy. You are using related markets to adjust the probability and the size of a chart-based trade.

## 2. First-Principles Mechanics

**The four asset classes.** Each responds to different primary drivers, and the relationships between the drivers produce the intermarket links.

| Asset class | Primary drivers | Common instruments |
|---|---|---|
| Equities | Growth, earnings, risk appetite | S&P 500, Nasdaq, sector ETFs |
| Bonds | Rate expectations, inflation, credit risk | US 10-year, TLT, HYG |
| Commodities | Supply and demand, inflation, USD | Gold, WTI/Brent, copper, wheat |
| Currencies | Rate differentials, trade flows, risk sentiment | DXY, EUR/USD, USD/JPY, AUD/USD |

**Yields and equity valuation.** A stock is worth the discounted value of its future cash flows. When the discount rate rises, the present value falls, and it falls most for cash flows far in the future, which is why growth stocks suffer more than near-term earners such as banks. The chain is: yield rises, discount rate rises, present value of distant earnings falls, P/E contracts; the reverse holds when yields fall. One qualification keeps this from being a naive rule: if yields fall because investors fear recession, equities may fall too. The direction of yields only helps when you know why they are moving.

**Yield curve.** The 2-year yield tracks expected policy rates; the 10-year adds growth and inflation expectations. The spread 10Y minus 2Y is normally positive. A flattening curve says policy tightening is catching up with growth expectations (late cycle). An inverted curve (2Y above 10Y) has historically preceded recessions by roughly 6 to 24 months. The moment of re-steepening from deep inversion is often the most dangerous because it typically occurs as the front end falls on rate cuts forced by weakening data. Inversion is not a sell-everything trigger: equities often keep rising for months afterward. It raises the bar for adding long exposure.

**Dollar and commodities.** Most major commodities are priced in dollars. A stronger dollar makes them dearer for non-US buyers, weakening demand and price in USD terms; a weaker dollar does the opposite. The link varies in strength.

| Commodity | Link to USD | Other main driver |
|---|---|---|
| Gold | Strong negative | Real yields (nominal yield minus inflation), safe-haven demand |
| Oil (WTI/Brent) | Moderate negative | Supply, OPEC, geopolitics |
| Copper | Moderate negative | China demand, manufacturing cycle |
| Wheat, corn | Weak to moderate negative | Local weather and supply |

**Commodity currencies.** Exporters' currencies track what they sell.

| Currency | Linked commodity | Notes |
|---|---|---|
| AUD | Iron ore, coal, gold | Chinese demand, RBA differentials |
| CAD | Crude oil | WTI/Brent, US trade relationship |
| NOK | North Sea oil | Brent, European energy |
| BRL | Iron ore, soybeans, oil | China demand, global risk appetite |
| CLP | Copper | One of the tightest links |
| RUB | Oil and gas | Geopolitics and sanctions dominate |

AUD tends to rise in risk-on and fall in risk-off. CAD/JPY works as a sentiment proxy because CAD is commodity-linked and JPY is a safe haven: rising CAD/JPY signals risk-on, falling signals risk-off. If oil rises and CAD does not follow, something else, perhaps broad USD strength or Canadian weakness, is intervening, and that divergence is worth investigating.

**Leading indicators.** Copper ("Dr. Copper") is used in construction and manufacturing, so a falling price signals slowing industrial demand; equities making new highs while copper falls is a bearish divergence. High-yield credit spreads (junk-bond yield minus Treasury yield) widen when default fear rises, often before equity corrections; very wide spreads that begin to narrow are frequently a contrarian buy signal, and extreme levels indicate systemic stress and forced selling. The gold/copper ratio compares a safe-haven metal with an industrial one: a rising ratio means demand for safety is outpacing industrial demand (risk-off), and a falling ratio is risk-on.

**Confirmation versus divergence.** A chart signal gains probability when related markets agree and loses it when they conflict.

| Chart signal | Confirming intermarket context | Contradicting context |
|---|---|---|
| S&P 500 bullish breakout | HY spreads tightening, DXY steady or falling, copper rising | Spreads widening, copper breaking down |
| Gold breakout | DXY rolling over, real yields falling | DXY breaking to new highs |
| Oil bullish reversal | DXY stable, growth data improving, AUD and CAD firm | DXY also breaking out (caps the rally) |
| Equity index at support | Credit calm, curve steepening gently | Inverted curve, spreads spiking, copper weak |

## 3. Worked Numerical / Trace Example

**Why yields hit growth stocks harder.** Take two cash flows of \$100: one arriving in 2 years (a near-term earner) and one in 10 years (a growth story). Discount at 3% and then at 5%.

- 10 years: 100 / 1.03^10 = 100 / 1.3439 = 74.41; at 5%, 100 / 1.05^10 = 100 / 1.6289 = 61.39. Drop = (74.41 - 61.39) / 74.41 = 17.5%.
- 2 years: 100 / 1.03^2 = 100 / 1.0609 = 94.26; at 5%, 100 / 1.05^2 = 100 / 1.1025 = 90.70. Drop = (94.26 - 90.70) / 94.26 = 3.8%.

A two-point rise in the discount rate cuts the distant cash flow's value by about 17.5% but the near one by about 3.8%, which is the arithmetic behind "rising yields pressure growth stocks".

**Scoring the S&P long.** A trader uses a five-item checklist (DXY, 10Y trend, credit spreads, copper, commodity currency) and scores each as +1 confirming, 0 neutral, -1 contradicting. Account \$50,000, risk 1% = \$500, trading SPY with entry 500 and stop 490 (risk \$10 per share).

- Full size = 500 / 10 = 50 shares.
- Reading: DXY steady (0), 10Y breaking out higher (-1), HY spreads widening (-1), copper at multi-month support break (-1), AUD/USD flat (0). Score = -3.
- Rule: score of +2 or better takes full size, -1 to +1 takes half, -2 or worse skips or takes quarter size. Here the score is -3, so the trader takes a quarter: 12 shares (50 / 4 = 12.5, rounded down), risking 12 x 10 = \$120, which is 0.24% of the account.

The chart setup did not change; its priced-in probability did. Had all five confirmed (+5), full size of 50 shares and \$500 risk would apply. The rule is a size adjustment, not a prediction.

## 4. Minimal Code / Config / Execution Pattern

Two helpers are enough to monitor intermarket relationships: a rolling correlation (to detect when a normally strong link breaks down) and a z-score of a ratio such as gold/copper. Both use only past data, and the resulting flag is shifted one bar before use.

```python
import numpy as np
import pandas as pd

def rolling_link(a: pd.Series, b: pd.Series, window: int = 60) -> pd.Series:
    """Rolling correlation of daily returns between two markets."""
    return a.pct_change().rolling(window).corr(b.pct_change())

def ratio_zscore(num: pd.Series, den: pd.Series, window: int = 120) -> pd.Series:
    ratio = num / den
    return (ratio - ratio.rolling(window).mean()) / ratio.rolling(window).std()

def risk_regime(gold: pd.Series, copper: pd.Series, hy_spread: pd.Series) -> pd.Series:
    z = ratio_zscore(gold, copper)
    spread_up = hy_spread > hy_spread.rolling(20).mean()
    risk_off = (z > 1.0) & spread_up
    return risk_off.shift(1).fillna(False)   # known only after bar close

if __name__ == "__main__":
    idx = pd.bdate_range("2022-01-03", periods=300)
    rng = np.random.default_rng(1)
    gold = pd.Series(1800 + rng.normal(0, 10, 300).cumsum(), index=idx)
    copper = pd.Series(4 + rng.normal(0, 0.02, 300).cumsum(), index=idx)
    hy = pd.Series(4 + rng.normal(0, 0.05, 300).cumsum(), index=idx)
    print(risk_regime(gold, copper, hy).sum(), rolling_link(gold, copper).iloc[-1])
```

## 5. Failure Modes, Tradeoffs & Reality

| Failure Mode | Symptom | Root Cause | Fix |
|---|---|---|---|
| Treating correlations as constants | A "reliable" link flips sign and you are on the wrong side | Correlations are regime-dependent (stocks and bonds can fall together in inflation shocks) | Monitor rolling correlation; treat links as priors, not rules |
| Inversion as a timing tool | Exit equities a year before the top | Lead time is long and variable (6 to 24 months) | Use inversion to cap risk, not to short |
| Too many indicators | Always finding one contradicting signal | Unbounded checklist | Fixed five-item checklist with a pre-set size rule |
| Ignoring the cause of a yield move | Wrong reading of "yields fall, buy stocks" | Falling yields can be a recession signal | Ask whether the move is inflation, growth or flight to safety |
| Lookahead in backtests | Intermarket filter looks brilliant | Using same-day close of another market, or revised macro data | Shift filters by one bar; use point-in-time data |

**What breaks first in practice:** the stability of the relationships. Most of the rules here are averages over long samples; during a policy regime change or a geopolitical shock, links decouple for months. A trader who sizes by the checklist survives that; a trader who treats it as a signal generator takes repeated losses. Evidence that intermarket filters add reliable alpha after costs is thin, so the defensible use is risk context.

## 6. Interview Angles

### [Easy] Why do rising yields tend to hurt growth stocks more than value stocks?

Growth stocks derive most of their value from cash flows far in the future, and the present value of distant cash flows is more sensitive to the discount rate. Discounting \$100 ten years out at 3% versus 5% lowers the value by 17.5%, while a two-year cash flow falls only 3.8%. Banks can even benefit from higher yields through wider net interest margins.

**Cross-questions to expect:** When do yields and equities fall together? What is the role of real versus nominal yields?

**Trap:** Stating it as an unconditional inverse relationship. A yield drop caused by recession fear is bearish for equities.

### [Medium] Gold is breaking out of a base, but the dollar index is also breaking out. How do you proceed?

The two signals conflict because gold is priced in USD and has a strong negative link to it. I would reduce size or wait: a dollar breakout is a headwind that may cap the gold move. I would check real yields and the cause of dollar strength; if the dollar rises on risk-off flight, gold may be bid by the same fear and the negative link can temporarily fail. A reasonable plan is a smaller starter position with a stop below the base and adding only if the DXY loses momentum.

**Cross-questions to expect:** How would you measure whether the gold-DXY link has recently weakened? What target would you use?

**Trap:** Assuming correlation guarantees direction; both can rise together during safe-haven flows.

### [Hard] Design a rule to size an S&P long using five intermarket signals, and show the P&L impact.

Score DXY, 10Y trend, HY spreads, copper and a commodity currency at +1, 0 or -1; use full size at +2 or better, half for -1 to +1, quarter at -2 or worse. With a \$50,000 account, 1% risk and SPY entry 500 and stop 490, full size is 50 shares and \$500 risk. At a score of -3 the quarter size is 12 shares and \$120 risk. If the stop is hit, the loss is \$120 instead of \$500; if the trade reaches a 520 target, the gain is 12 x 20 = \$240 instead of 50 x 20 = \$1,000. The rule gives up upside on the trades that work in exchange for lower loss on those that fail, and is only worthwhile if low-score trades have a measurably lower win rate, which must be verified out of sample with point-in-time data.

**Cross-questions to expect:** How do you avoid overfitting the thresholds? How would you validate with walk-forward testing?

**Trap:** Presenting reduced size as free. It lowers profit on the cases where the filter was wrong.

## 7. Takeaways & Connections

- A chart signal is one vote; related markets supply the rest of the ballot.
- Yields act through the discount rate, so long-duration (growth) assets react most, but always ask why yields moved.
- The dollar is inversely linked to dollar-priced commodities; real yields matter for gold; commodity currencies echo their exports.
- Copper, credit spreads, the yield curve and the gold/copper ratio are leading risk gauges; inversion is a risk cap, not a timer.
- Use intermarket context to adjust size and targets, and verify any filter with point-in-time data.

**Connections:** [Multiple Timeframe Analysis](01-multiple-timeframe-analysis.md) | [Macro Drivers](../11-fundamental-analysis/13-macro-drivers.md) | [Sector Rotation](../11-fundamental-analysis/14-sector-rotation.md) | [Position Sizing](../08-risk-management/01-position-sizing-and-risk-per-trade.md) | [Trading Strategies: Trend Following](../07-trading-strategies/01-trend-following.md)
