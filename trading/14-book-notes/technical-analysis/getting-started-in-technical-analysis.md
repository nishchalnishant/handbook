---
module: "Trading / Book Notes"
topic: "Getting Started in Technical Analysis"
subtopic: "Technical Analysis — charts, trends, stops, exits, failed signals and system design (Jack D. Schwager)"
prerequisites: []
difficulty: "beginner"
tags: ["book-notes", "technical-analysis", "charting"]
status: "unread"
---

# Getting Started in Technical Analysis

Jack Schwager's book is an introduction to chart-based trading written for someone who has never drawn a trendline. It starts from the skeptic's objection (prices are a random walk, so charts are folklore) and ends with how to build, test and run a trading plan. Along the way it covers chart types, trends, ranges, volume, oscillators, entries and exits, a handful of more advanced signals, and the discipline needed to follow any of it. Its examples are mostly futures, but the logic carries to stocks and indices.

The idea to take away: charts are not a crystal ball, they are a framework for deciding where you are wrong. If you control losses, let profits run and act on failed signals, you can be right less than half the time and still make money.

## The core argument

The book opens as a debate between Faith N. Trend, a chartist, and Phillip A. Coin, a random-walk skeptic. Coin says prices are as unpredictable as the colour on a roulette wheel and past prices cannot influence future ones. He also cites academic studies finding that technical rules do not beat buy-and-hold once transaction costs are included. Trend replies that prices reflect the collective behaviour of participants, that human behaviour repeats, and that those academic studies test oversimplified rules rather than sophisticated chart analysis.

Schwager's position is that you do not need to settle the philosophical argument to get value from charts. Even a sceptic can use them as:

- a concise price history and a gauge of volatility;
- a way for fundamental analysts to see when and why big moves happened;
- a timing tool, and a way to define realistic stop points (money management);
- a window into repetitive behavioural patterns;
- a prerequisite for building technical systems;
- under some conditions, a source of contrarian opportunities.

Chapter 7 returns to the validity question with three objections: charts are too simple, floor traders hunt chart stops, and the method is too well known to work. His answers: success depends on controlling losses and letting winners run rather than on being right more than half the time; patterns reflect crowd psychology, which does not change; the method adapts because it is built on price; not everyone uses it; and human behaviour injects inefficiencies that charts can exploit. He adds that fundamentals and technicals both have a place.

## Chart types and data

Four chart types are covered, each with a trade-off.

| Chart | What it shows | Strength | Weakness |
|---|---|---|---|
| Bar | Daily low to high as a vertical bar, close as a tick on the right, open as a tick on the left | Clear range and close | None serious; the default |
| Close-only (line) | Closes only | Simple; some series (cash prices, spreads) exist only this way | Throws away highs and lows |
| Point-and-figure | Columns of X (price rising by one box) and O (falling); ignores time | Clean trends and patterns without time noise | Harder to build and read |
| Candlestick | Bar chart with a shaded real body between open and close | Visually rich, highlights reversals | Same data as a bar |

For futures, the data series matters too. **Nearest futures** splices the front contract and creates jumps at each rollover, which is fine for short-term trading but awkward for long-term analysis. **Continuous futures** adjusts for the rolls and gives a smoother series for backtesting, at the price of its own biases from the adjustment. A **constant-forward (perpetual)** series represents a theoretical constant-maturity contract. Pick the one that matches your question.

## Trends, ranges and levels

The job of chart analysis is to define and identify trends, because that is where the best profits are. An **uptrend** is a succession of higher highs and higher lows; it stays intact until a prior relative low is broken. A **downtrend** is lower highs and lower lows, intact until a prior relative high is exceeded. A break is a clue, not proof.

**Trendlines** connect higher lows (uptrend) or lower highs (downtrend); **channels** add a parallel line, and reactions against the trend often start near it. Schwager is cautious. Trendlines are useful but their importance is often overstated, and it is easy to overrate them when you draw them with hindsight. A penetration may warn of a reversal, but just as often it only means you have to redraw the line. His rules:

1. Declines to an uptrend line or rallies to a downtrend line are entry opportunities in the direction of the major trend.
2. Penetrating an uptrend line is a sell signal, and penetrating a downtrend line is a buy signal; confirmation usually needs a minimum percentage move or a minimum number of closes beyond the line.
3. The far end of a channel is a profit-taking zone for short-term traders.

A line connecting more points is more significant. Because drawing is subjective, he mentions Thomas DeMark's TD lines (connecting the most recent relative lows or highs) as an objective method, and **internal trendlines** that cut through the price series rather than hugging extremes, sometimes tracking a trend better. Lines should be redrawn as new swing points form.

**Moving averages** smooth a series to remove noise. A simple average is the mean close over N days; variants use opens, highs, lows or other intervals. One simple trend definition is the direction of change in the average. Short averages respond quickly but smooth little, long averages smooth more but lag. The appendix gives the exponential form:

$$EMA_t = P_t \cdot K + EMA_{t-1}\,(1-K), \qquad K = \frac{2}{n+1}$$

**Trading ranges** are horizontal corridors, and they are hard to trade profitably, so Schwager says to minimize participation. Oscillators can work inside a range and be disastrous in a trend. A breakout points the way the price is heading; to confirm it, look for a sustained move beyond the range (he gives five days as an example), a minimum percentage penetration, or a given number of thrust days. After an upside breakout the old upper boundary becomes support, and after a downside breakout the old lower boundary becomes resistance. Resistance forms near prior major highs and support near prior major lows, and clusters of relative highs and lows mark strong levels. Price-envelope bands identify extremes for buy and sell zones.

## Volume, open interest and oscillators

Volume shows conviction. Rising volume in the direction of a trend confirms it, and falling volume suggests weakness. Spikes often precede major moves, a dry-up can mark the end of a trend or a consolidation, and extremely high volume after a long trend can be a climax. Price moving without volume support is a divergence warning. **On-balance volume** adds volume on up-closing days and subtracts it on down-closing days, and volume moving averages smooth the series.

Open interest, the number of outstanding contracts, matters in futures and options. Rising open interest means new money is entering and confirms the trend, and falling open interest suggests positions are being closed. The source's pairing is: rising prices with rising open interest is bullish, and falling prices with rising open interest is bearish. Strong trends show both volume and open interest increasing.

**Oscillators** measure momentum, the rate of price change, because healthy trends show strong momentum and fading momentum precedes corrections. The building blocks are:

- Momentum = today's close minus the close N days ago (for example 10 days).
- Rate of change (ROC) = today's price divided by the price N days ago. Both have a zero or equilibrium line.
- RSI, ranging 0 to 100, with above 70 read as overbought and below 30 as oversold.
- Stochastics, which compares a close to the range over a period.
- MACD, a price oscillator using two EMAs (commonly 12-day and 26-day) with a signal line (the 9-day EMA of the difference); buy when MACD crosses above the signal line and sell when it crosses below.

Divergence, where price makes a new extreme but the oscillator does not, is a possible reversal clue. Shorter lookbacks make an oscillator more sensitive and longer ones smooth it. Oscillators are countertrend tools, which is why they suit ranges and hurt in trends.

## Entering, adding and getting out

**Midtrend entry** is entering after a trend is under way, and the risk is that a reversal is nearer. Schwager lists breakout entries from consolidations inside a trend, pullback entries (often at Fibonacci retracements), and entries timed by oscillators or moving averages.

**Pyramiding** means adding to a winning position to profit more from big trends. Rules from the book: add only to a position already showing a profit; do not add if the new stop would turn the whole position into a net loss; keep each added unit no larger than the base position; and add at logical points such as breakouts or support and resistance. His example system: define a reaction in an uptrend as a close below the prior 10-day low; add a long on a subsequent 10-day high if the add price is above the entry of the most recent long and net size is under three units; liquidate all pyramid units if an opposite trend signal appears. Exit rules for added units should be more sensitive than the rules used to enter.

**Stops.** Decide the exit before you enter and ideally place a good-till-canceled stop with the entry order. The principle is to get out before a move changes the technical picture. Reference points:

| Reference | Where to put the stop | Catch |
|---|---|---|
| Trendline | Below an uptrend line, above a downtrend line | Prone to false signals; lines get redrawn |
| Trading range | Opposite side of the range (or between the midpoint and the far edge for wide ranges) | Wide stop |
| Chart pattern | Just beyond the pattern's key level, for example the neckline of a head-and-shoulders | Pattern must be valid |
| Prior high/low | Just beyond a recent significant high or low | Level may be noisy |
| Moving average | Beyond the average as dynamic support or resistance | Lags |

Traders with strong discipline can use mental stops. Diversification reduces the damage when a stop is hit: a trader with \$20,000 may do better with one gold contract and one soybean contract than two contracts of a single market, since adverse moves are unlikely to coincide. System traders who reverse on major trend changes get the effect of a stop without a separate rule.

**Profit exits** are harder than loss exits. The book quotes Edwin Lefèvre on the value of sitting tight. Tools: the measured move (project the height of a pattern such as a head-and-shoulders or double top or bottom from the breakout point); support and resistance levels as targets; overbought and oversold readings (RSI, stochastics); contrary-opinion measures such as sentiment surveys and put/call ratios; trailing stops that lock in gains without predicting the top; and a willingness to change your market opinion, even to reverse.

## Failed signals: the most important rule

Chapter 11 is the book's sharpest idea. A failed signal, where the market does not follow through in the direction a chart signal indicated, is among the most reliable signals you can get, because it shows the crowd has been wrong-footed. Schwager lists the main types:

| Failed signal | What happens | Implication |
|---|---|---|
| Bull trap | Breakout above resistance quickly reverses | Weak market, often a big move down |
| Bear trap | Break below support rebounds | Often a big move up |
| False trendline breakout | Trendline broken but break not held | Trendline intact; original trend likely continues |
| Filled gap | Gap is later closed | Usually continuation of the previous trend |
| Return to spike extreme | Price returns to the extreme of a one-day spike | The spike was a false move; possible big reversal |
| Return to wide-range-day extreme | Price returns to the extreme of a wide-ranging day | Often reverses the initial move |
| Counter-to-anticipated flag/pennant breakout | Breakout opposite to the expected direction | Strong reversal; initial trend has lost momentum |
| Reverse breakout after a normal flag/pennant breakout | Normal breakout then reversal in the opposite direction | Failed continuation; significant opposite move |
| Failed top or bottom formation | Head-and-shoulders or double top/bottom penetrated but fails to hold | Big move opposite to the initial break |
| Broken curvature | Rounding top or bottom broken but not sustained | Possible reversal |

Practically: if you take a breakout and it fails, do not argue. The failure is itself a trade signal, and reversing the position is often appropriate.

## Real-world trades

Chapter 12 shows actual trade recommendations, wins and losses, with entry reasons, exit reasons and commentary, and invites you to analyse each chart before reading the outcome. The lead example is a December 1993 T-bond trade: entry on a breakout above a triangular consolidation, then a pullback to major support reinforced by an internal trendline and the triangle's top; exit on penetration of the triangle's lower end. The lesson: liquidate when the premise for the trade is violated. The framing emphasis is that hope and fear wreck traders (fear that losses will grow, hope that profits will increase), so a pre-planned stop is the antidote.

## Systems: structure, testing and the plan

**Why mechanical systems.** They remove emotion (overtrading, early exits, riding losers), give consistency by taking every signal from one set of rules, and build in risk control. The book does not promise a secret system. It describes three basic types: trend-following, moving-average and breakout systems.

Schwager lists ten typical problems with standard trend-following systems and a remedy for each:

| Problem | Remedy |
|---|---|
| Too many similar systems | Build original systems so you are not trading with the crowd |
| Whipsaws | Confirmation conditions, filters, diversification |
| Failure to exploit major moves | Add a pyramiding component |
| Giving back large profit percentages | Trade exit rules |
| No profits in trading ranges | Combine with countertrend systems |
| Temporary large losses | Multiple systems per market; trade lightly after signals |
| Extreme volatility | Diversification |
| Systems that fail after testing | Test properly |
| Parameter shifts | Trade variations of each system; adjust for market characteristics |
| Slippage | Use realistic assumptions |

Countertrend systems (buying dips in uptrends, selling rallies in downtrends) fill the gap where trend followers lose, and diversification across markets, strategies and asset classes reduces risk.

**Testing and optimizing** (Chapter 15) is mostly a catalogue of ways to fool yourself. Choose a price series and a time period that cover different market conditions. Assume realistic slippage and costs. Optimizing finds the best parameters but invites over-optimization, so split data into in-sample (to optimize) and out-of-sample (to test), and prefer blind simulation, where each period is tested on parameters fitted to earlier data. Look at the average performance across a range of parameter sets, not the single best set, and test across multiple markets. The book's construction sequence is: define rules, choose markets, run preliminary tests, optimize, validate out-of-sample, simulate in real time, then keep monitoring.

**Software** (Chapter 13) is a short section: look for the ability to load and manipulate data, multiple chart types and time frames, indicators, system testing, usability, compatibility with data feeds, and support. Analytical programs let you apply your own judgement; trading programs hand you packaged systems. Price-data quality matters as much as the software.

**The planned trading approach** (Chapter 16) has seven steps:

1. Define a trading philosophy: a structured decision method, not tips or instinct.
2. Choose markets suited to the approach, diversified, with volatility understood.
3. Specify risk control: maximum percentage risked per trade, stop strategy, diversification, leverage adjusted for correlations and equity changes, and adjustments during losing periods.
4. Set a nightly planning routine: update charts and systems, plan new trades, update stops and targets.
5. Keep a trader's notebook of entries, exits, rationale and outcomes.
6. Keep a trader's diary of thoughts and feelings.
7. Analyse your own trading by segmenting trades (by market, by strategy) and charting your equity curve.

## Rules of thumb

Chapter 17 lists 82 trading rules, but the source notes reproduce only the first 30: cut losses short; always use stops; do not overtrade; trade with the trend; let profits run; avoid holding through earnings announcements; do not fight the market; do not catch falling knives; use a plan; trade liquid markets; be patient; diversify; ignore tips; control emotions; keep records and review trades; favour good risk/reward; never add to losers; keep learning; do not try to predict tops or bottoms; avoid excess leverage; stay flexible; use technical analysis; avoid the herd; risk only what you can afford to lose; trade with discipline; take breaks; know when to walk away.

Chapter 18, adapted from *The New Market Wizards*, distils observations from successful traders into 42 points: be sure you really want to trade, examine your motives (not only excitement), match your method to your temperament, learn the basics, have a plan and follow it, be patient and disciplined, accept risk, learn from mistakes, stay flexible, and control greed and fear. The consistent themes across styles are risk management, consistency, adaptation and patience; the practical advice is to keep a diary and review your rules periodically.

## Appendix tools

| Tool | Definition |
|---|---|
| Reaction count | For trend re-entry: in a rising market, add 1 each day whose high and low are at or below those of the day setting the high; reset to 0 on new highs; a reaction is defined when the count reaches 4. After that, a thrust count rises by 1 on each upthrust day and resets if the reaction low is penetrated; trend resumption is signalled at 3 |
| Wide-ranging day | A day whose range is significantly above recent average volatility |
| True range | The greatest of high minus low, abs(high minus previous close), abs(low minus previous close) |
| ATR | Moving average of true range, a volatility measure |
| Volatility ratio | Current true range divided by the average true range of the past n periods; helps spot breakouts or trend changes |

## Using it in practice

A workable routine from this book: mark the trend with swing highs and lows and one moving average; mark range boundaries and prior highs and lows; enter with the trend on a pullback or breakout; set the stop at the technical level that invalidates the trade, then size the position so that stop costs a fixed fraction of capital; add only to winners; trail the stop; and treat a failed breakout as a signal to reverse or stand aside. In Indian markets, the same steps apply to Nifty and Bank Nifty index charts and to liquid F&O stocks, where open interest alongside price is the futures-and-options read the book describes.

## Where it's weak or dated

- The book is from the futures-trading era. The examples (T-bonds, gold, soybeans) and the idea of nearest versus continuous futures are less central if you trade equities.
- It gives no statistics on how often any pattern works. "Most reliable" for failed signals is Schwager's judgement, not a tested result.
- The source notes truncate the 82 rules and the 42 observations, and Chapter 12's case studies are summarized by only one trade, so details are missing here.
- Its answer to the efficiency critique is an argument, not evidence. Modern evidence for simple chart rules is mixed, which is exactly why the testing chapter matters most.
- The software chapter is dated; today's platforms and APIs make most of it moot.

## Connections

- [Trend and market structure](../../02-price-action/01-trend-and-market-structure.md)
- [Support and resistance](../../02-price-action/02-support-and-resistance.md)
- [Momentum indicators](../../05-indicators/02-momentum-indicators.md)
- [Position sizing and risk per trade](../../08-risk-management/01-position-sizing-and-risk-per-trade.md)
- [Overfitting and robustness](../../10-backtesting-and-systematic-trading/02-overfitting-and-robustness.md)
