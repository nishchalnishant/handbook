---
module: "Trading / Study Aids"
topic: "Decision Flowcharts"
subtopic: "Pre-Trade, Regime, Sizing, Options, Valuation, Backtest and Drawdown Decision Trees"
prerequisites: ["13-interview-prep/01-pre-trade-checklist-and-rules.md"]
difficulty: "intermediate"
tags: ["trading", "flowchart", "decision-tree", "risk", "options", "backtesting", "fundamentals"]
status: "unread"
---

# Trading Decision Flowcharts

These seven decision trees turn the handbook's rules into yes-or-no gates you can run before a trade, a backtest or a portfolio review. Each chart ends at an action, and the lessons behind each gate are linked below it.

## 1. Pre-trade gate

Run this before every order. A "no" at any gate means you do not take the trade, not that you tweak the size until it fits.

```mermaid
flowchart TD
    A["Is the higher timeframe aligned?"] -->|"No"| B["Label as counter-trend or pass"]
    A -->|"Yes"| C["Is a level and a trigger marked?"]
    C -->|"No"| B
    C -->|"Yes"| D["Is a major release within 30 to 60 minutes?"]
    D -->|"Yes"| E["Wait or cut size"]
    D -->|"No"| F["Is the stop set from structure with a defined R?"]
    F -->|"No"| B
    F -->|"Yes"| G["Is today's loss below the 2% to 3% daily limit and trade count under 3 to 5?"]
    G -->|"No"| H["Stop trading for the day"]
    G -->|"Yes"| I["Size by risk budget and take the trade"]
```

Lessons: [Pre-Trade Checklist and Rules](13-interview-prep/01-pre-trade-checklist-and-rules.md), [Multiple Timeframe Analysis](06-advanced-concepts/01-multiple-timeframe-analysis.md), [Exchanges and Sessions](01-market-basics/02-exchanges-and-sessions.md), [Emotional Discipline: Fear and Greed](09-psychology-and-discipline/01-emotional-discipline-fear-and-greed.md)

## 2. Trend or range: which strategy family

Classify the regime before choosing a setup, because a trend strategy in a range and a fade in a trend both lose for the same reason.

```mermaid
flowchart TD
    A["Are there higher highs and higher lows, or lower highs and lower lows?"] -->|"Yes, clear sequence"| B["Trending regime"]
    A -->|"No, price is rotating between levels"| C["Ranging regime"]
    A -->|"Unclear or just broke a range"| D["Transition: wait for a close and a retest"]
    B --> E["Trend following or pullback entries with a structural stop"]
    C --> F["Fade at range edges with a time stop"]
    D --> G["Breakout strategy with a close beyond the level and volume"]
    E --> H["Check expectancy net of costs"]
    F --> H
    G --> H
```

Lessons: [Trend and Market Structure](02-price-action/01-trend-and-market-structure.md), [Range vs Trend](02-price-action/04-range-vs-trend.md), [Trend Following](07-trading-strategies/01-trend-following.md), [Mean Reversion](07-trading-strategies/03-mean-reversion.md), [Breakout Strategies](07-trading-strategies/02-breakout-strategies.md)

## 3. Position sizing

Stop first, size second. The stop distance determines the share count, and the share count never changes to match conviction.

```mermaid
flowchart TD
    A["Set invalidation from structure or ATR"] --> B["Compute stop distance = |Entry - Stop|"]
    B --> C["Risk budget = Equity x Risk percent"]
    C --> D["Size = Risk budget / stop distance, rounded down"]
    D --> E{"Is size times stop distance within the risk budget?"}
    E -->|"No"| F["Round down further or pass"]
    E -->|"Yes"| G{"Is total open risk under the portfolio cap?"}
    G -->|"No"| H["Reduce size or close a correlated position"]
    G -->|"Yes"| I["Check liquidity against the book; place order"]
```

Lessons: [Position Sizing and Risk per Trade](08-risk-management/01-position-sizing-and-risk-per-trade.md), [Volatility Indicators](05-indicators/03-volatility-indicators.md), [Drawdown and Portfolio Risk](08-risk-management/03-drawdown-and-portfolio-risk.md), [Bid-Ask Spread and Liquidity](01-market-basics/05-bid-ask-spread-and-liquidity.md)

## 4. Options: choose the structure from view and implied volatility

Start from your directional view, then use implied volatility rank to decide whether you are buying or selling premium.

```mermaid
flowchart TD
    A["What is your directional view?"] -->|"Bullish"| B["Bullish structure"]
    A -->|"Bearish"| C["Bearish structure"]
    A -->|"Neutral"| D["Neutral structure"]
    A -->|"Big move, direction unknown"| E["Volatility structure"]
    B --> F{"Is implied volatility rank above 50%?"}
    C --> F
    D --> F
    E --> F
    F -->|"Yes, premium is rich"| G["Sell defined-risk premium: credit spread or iron condor"]
    F -->|"No, premium is cheap"| H["Buy premium: long call or put, debit spread, or straddle"]
    G --> I["Check event calendar and max loss before entry"]
    H --> I
    I --> J{"Is an event within the expiry window?"}
    J -->|"Yes"| K["Compare expected move with the breakeven move; watch IV crush"]
    J -->|"No"| L["Size by max loss, not by premium or credit"]
```

Lessons: [Directional Strategies](12-options/07-directional-strategies.md), [Income and Neutral Strategies](12-options/08-income-and-neutral-strategies.md), [Volatility Strategies](12-options/09-volatility-strategies.md), [Implied vs Historical Volatility](12-options/05-implied-vs-historical-volatility.md), [Theta and Vega](12-options/04-theta-and-vega.md)

## 5. Fundamental screen and valuation

Screen for quality first, then value. A cheap multiple on a declining business is a trap, so the quality gate comes before the price gate.

```mermaid
flowchart TD
    A["Do operating cash flow and net income track each other?"] -->|"No, persistent gap"| B["Pass: earnings quality is in doubt"]
    A -->|"Yes"| C["Is ROIC above WACC over a full cycle?"]
    C -->|"No"| B
    C -->|"Yes"| D["Is the business shrinking or is the moat eroding?"]
    D -->|"Yes, structural decline"| B
    D -->|"No"| E["Run DCF in bear, base and bull cases"]
    E --> F["Price versus value: is the margin of safety above the required level?"]
    F -->|"No"| G["Wait for a lower price or a better thesis"]
    F -->|"Yes"| H["Check terminal value share and the WACC to g sensitivity"]
    H --> I["Buy with the margin of safety sized to uncertainty"]
```

Lessons: [Cash Flow Statement](11-fundamental-analysis/03-cash-flow-statement.md), [Earnings Quality](11-fundamental-analysis/15-earnings-quality.md), [Economic Moat](11-fundamental-analysis/10-economic-moat.md), [DCF Valuation](11-fundamental-analysis/07-dcf-valuation.md), [Margin of Safety](11-fundamental-analysis/09-margin-of-safety.md)

## 6. Backtest and overfitting triage

Use this when a strategy looks good on paper. Each "no" is a specific reason the result cannot yet be trusted.

```mermaid
flowchart TD
    A["Backtest result looks strong"] --> B{"Is the signal lagged one bar, with fills on the next bar?"}
    B -->|"No"| C["Fix lookahead bias and rerun"]
    B -->|"Yes"| D{"Are costs and slippage included and stress-tested at double?"}
    D -->|"No"| E["Add costs; re-check expectancy"]
    D -->|"Yes"| F{"Does performance hold across parameter neighbours, not one peak?"}
    F -->|"No"| G["Reject as overfit; prefer a robust plateau"]
    F -->|"Yes"| H{"Is walk-forward efficiency above 0.5 with stable parameters?"}
    H -->|"No"| I["Treat as unproven; redesign"]
    H -->|"Yes"| J{"Does forward paper trading match the backtest within noise?"}
    J -->|"No"| K["Diagnose: execution, rule breaks, regime, or sample size"]
    J -->|"Yes"| L["Minimum-size live, then scale"]
```

Lessons: [Backtesting Basics](10-backtesting-and-systematic-trading/01-backtesting-basics.md), [Overfitting and Robustness](10-backtesting-and-systematic-trading/02-overfitting-and-robustness.md), [Walk Forward and Forward Testing](10-backtesting-and-systematic-trading/03-walk-forward-and-forward-testing.md), [Quant Trading and Automation](10-backtesting-and-systematic-trading/06-quant-trading-and-automation.md)

## 7. Drawdown response

Decide the response before the drawdown arrives. The rule is pre-set; the market does not get a vote on your plan mid-losing-streak.

```mermaid
flowchart TD
    A["Track drawdown from peak equity"] --> B{"Is drawdown past the preset de-risk trigger?"}
    B -->|"No"| C["Keep the plan and the size"]
    B -->|"Yes"| D{"Is the cause a rule break or a bad execution?"}
    D -->|"Yes"| E["Fix the process first; keep size at the reduced level"]
    D -->|"No, system is following its rules"| F["Cut risk per trade by the preset step"]
    F --> G{"Is the strategy still within its backtest drawdown range?"}
    G -->|"Yes"| H["Hold reduced size and review monthly"]
    G -->|"No, outside the simulated range"| I["Pause the system and re-test it"]
    E --> J["Never double size to recover"]
    H --> J
    I --> J
```

Lessons: [Drawdown and Portfolio Risk](08-risk-management/03-drawdown-and-portfolio-risk.md), [Revenge Trading and Overtrading](09-psychology-and-discipline/03-revenge-trading-and-overtrading.md), [Trading Journal and Performance Review](09-psychology-and-discipline/04-trading-journal-and-performance-review.md), [Leverage Margin and Risk of Ruin](08-risk-management/04-leverage-margin-and-risk-of-ruin.md)
