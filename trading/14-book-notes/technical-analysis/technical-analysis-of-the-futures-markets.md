---
module: "Trading / Book Notes"
topic: "Technical Analysis of the Futures Markets"
subtopic: "Charting, trend, patterns, indicators, cycles, money management and intermarket analysis for futures (John J. Murphy)"
prerequisites: []
difficulty: "intermediate"
tags: ["book-notes", "technical-analysis", "futures", "intermarket"]
status: "unread"
---

# Technical Analysis of the Futures Markets

John Murphy's book is the standard desk reference for chart-based trading. It starts from charts and the Dow Theory, moves through patterns, volume and open interest, moving averages, oscillators, candlesticks, point and figure, Elliott Wave and cycles, then closes on computers, money management and intermarket analysis. It was written for futures, where leverage makes timing matter more than almost anything else, but nearly everything transfers to stocks and indices.

Read it as a toolbox with one organising idea: every tool is a way of reading the same price series, and the tools are most useful when they agree. This note groups the material by job rather than by chapter order.

## The core argument

Technical analysis studies price, volume and open interest, and rests on three premises:

- Market action discounts everything, so price already contains the fundamentals.
- Prices move in trends.
- History repeats, because crowd psychology changes slowly.

Fundamental analysis explains the cause, technical analysis reads the effect. In leveraged futures, being right about direction but wrong about timing still loses money, so the chart's job is timing. The same methods work across markets and timeframes. Commodity charts also act as a clue to inflation and economic strength.

Murphy separates the chartist (reads charts) from the statistical technician (builds systems). He answers the two standard criticisms briefly: self-fulfilling prophecy is a feature, since the crowd acting on the same levels creates them, and random walk theory is rejected on the grounds that trends demonstrably exist.

## Dow Theory and chart construction

Charles Dow and Edward Jones founded Dow Jones & Company in 1882. The theory has six tenets:

1. The averages discount everything.
2. There are three trends: primary (over a year), secondary (weeks to months, retracing one third to two thirds of the primary move) and minor (under three weeks). Think tide, waves and ripples.
3. A primary trend has three phases: accumulation, public participation and distribution.
4. The averages must confirm each other.
5. Volume must confirm the trend.
6. A trend persists until a clear reversal signal.

Lines (sideways ranges) can substitute for secondary corrections. The classic criticism is that Dow signals miss 20-25% of a move, but the theory is built to capture the middle. In futures, minor trends matter more because they drive timing.

Chart types:

| Chart | What it shows |
|---|---|
| Bar | High-low range, open tic to the left, close tic to the right |
| Line | Closes only |
| Candlestick | Bar data with a body (white if close above open, black if below) and shadows for the range |
| Point and figure | Price only, X and O columns, no time |

Use arithmetic scale for short-term work and log scale for long-range percentage trends. Volume goes at the bottom; open interest (contracts outstanding at day end) is plotted as a line above the volume bars. Weekly charts cover up to about five years and monthly charts up to about twenty.

## Trend, support and resistance

An uptrend is a series of higher highs and higher lows, a downtrend the reverse, and a sideways market neither. Support and resistance swap roles once broken. Murphy's trend classes are major (over six months to a year), intermediate (three weeks to several months) and near-term (under three weeks).

- **Trendlines** need two points to draw and are more trustworthy on the third touch. A break of a significant line is the first warning of a reversal.
- **Channels:** a breakout from a channel tends to move about the channel width.
- **Percentage retracements:** corrections tend to retrace 33%, 50% or 66% of the prior move, with 33-50% the usual buy or sell zone. Later he quotes 40-60% for tactical entries.
- **Fan principle:** draw successively flatter trendlines; the break of the third is the signal.
- **Key reversal day:** in an uptrend, a day that makes a new high, opens higher but closes below the prior close.
- **Gaps:** breakaway (start a move), runaway (mid-move) and exhaustion (end of move).

## Reversal and continuation patterns

General rules for reversals:

- A prior trend must exist.
- A trendline break comes first.
- Bigger patterns lead to bigger moves.
- Tops are quicker and more volatile, bottoms slower, and volume matters more at bottoms.

| Pattern | Key points |
|---|---|
| Head and shoulders | Neckline break confirms; volume falls through the formation, rises on the break |
| Double / triple tops and bottoms | Confirmed only when the intervening trough or peak breaks |
| Rounding (saucer) bottom | Slow turn, gradual volume build |
| V or spike reversal | Sharp turn on a volume surge |

Measure by projecting the pattern height from the breakout point; that gives a minimum target. Patterns fail, typically by re-crossing the neckline, and anticipating a pattern before confirmation is risky.

Continuation patterns:

| Pattern | Reading |
|---|---|
| Symmetrical triangle | Neutral until breakout |
| Ascending triangle | Bullish |
| Descending triangle | Bearish |
| Flag / pennant | Short, mid-move, volume falls then surges on breakout |
| Rectangle | Sideways pause; trade the breakout direction |
| Rising wedge | Bearish |
| Falling wedge | Bullish |
| Measured move | Move, correction of one third to one half, then a second leg about equal to the first |

A head and shoulders can also form as a continuation. Volume should confirm every breakout, and the height projection gives the target.

## Volume and open interest

Rising volume supports the current trend; rising prices on falling volume warn of a reversal. Open interest is the number of unsettled contracts. Rising open interest means new money is entering and usually supports the trend, while falling open interest signals a waning trend or consolidation. A new trend with both volume and open interest rising is more reliable. Declining volume and open interest at the end of a trend often precede a reversal, and volume changes can lead price.

Extremes:

- **Blowoff:** a sharp rally on heavy volume that peaks suddenly at tops.
- **Selling climax:** a sharp drop on huge volume at bottoms, followed by a quick rebound.

**Put/call ratio** is a contrarian sentiment gauge. A high ratio means a lot of puts and an oversold market (buying opportunity); a low ratio means overbought.

**Commitments of Traders report** (CFTC) splits open interest into large hedgers (commercials, the "smart money"), large speculators (mostly trend followers) and small traders (often wrong at turns). Commercials net long while speculators are net short can mark a bottom.

## Moving averages and bands

Moving averages smooth noise and follow rather than predict. Types:

- **Simple (SMA):** equal weights. Common lengths are 10, 20, 50, 100 and 200.
- **Linearly weighted:** more weight on recent prices.
- **Exponential (EMA):** weights recent data more but keeps all past data, cutting lag.

Signal methods:

- **Single average:** buy when price crosses above, sell when it falls below.
- **Double crossover:** for example 5-day and 20-day. Buy when the short average crosses above the long one.
- **Triple crossover:** for example 4, 9 and 18 days. The 4-day crossing both others is the alert; the 9-day crossing above the 18-day confirms.
- **Golden cross and death cross:** the 50-day crossing the 200-day, up or down.

A rising average marks an uptrend and a falling one a downtrend, and averages act as dynamic support or resistance. Shorter averages give more signals and more false ones; longer ones give fewer, more reliable signals. A 20-day average corresponds to the monthly cycle (20-21 trading days), and 5, 10, 20 and 40 days are its harmonics. Perry Kaufman's **adaptive moving average** uses an efficiency ratio (price direction versus volatility): it speeds up in trends and slows in sideways markets to avoid whipsaws.

**Envelopes** sit a fixed percentage above and below an average; **Bollinger Bands** sit at standard deviations and adapt to volatility. Touching an outer band marks a potential extreme, and in an uptrend price riding between the upper band and the 20-day average shows strength.

The trade-off is plain. Averages force you to stay with a trend and cut losses short, but they lag and whipsaw in choppy markets.

## Oscillators and contrary opinion

Oscillators are bounded indicators plotted under price, most useful in sideways markets where trend systems struggle. Three rules apply: extreme readings flag overbought or oversold conditions, divergence between price and oscillator at an extreme warns of reversal, and a midline (zero) crossing confirms direction.

| Oscillator | Notes |
|---|---|
| RSI (Wilder) | 0-100; above 70 overbought, below 30 oversold; divergences are strong signals |
| Stochastics | %K crossing %D above 80 or below 20 |
| MACD | Two moving averages; line/signal-line crossovers; histogram shows fading strength |
| CCI (Lambert) | Above +100 overbought, below -100 oversold |
| Momentum / ROC | Current price minus past price; ROC as a percentage |

Subordinate oscillators to the trend. At the start of a breakout they hit extremes quickly and fade early; in mature trends they matter more for spotting exhaustion.

**Contrary opinion** holds that the majority is wrong at turning points. The Bullish Consensus Index polls traders: above 75% suggests a top, below 25% a bottom.

## Candlesticks, point and figure

**Candlesticks** show the same data as bars, with white bodies when the close is above the open and black when below. Long days show conviction, short days and spinning tops show indecision, and a doji (open equals close) marks indecision: gravestone (long upper shadow, bearish), dragonfly (long lower shadow, bullish) and long-legged.

| Pattern | Definition |
|---|---|
| Dark cloud cover (bearish) | Long white candle, then black candle opening above the prior high and closing below the white body midpoint |
| Piercing line (bullish) | Long black candle, then white candle opening below the prior low and closing above the black body midpoint |
| Evening star (bearish) | Long white, small star, long black closing below the first candle's midpoint |
| Morning star (bullish) | Long black, star, long white closing above the first candle's midpoint |
| Rising three methods (bullish continuation) | Long white, three short black, long white |
| Falling three methods (bearish continuation) | Mirror in a downtrend |

Combine them with stochastics, RSI or moving averages to filter weak signals. See [candlestick patterns](../../03-candlesticks/03-two-candlestick-patterns.md) for the full treatment.

**Point and figure** charts ignore time and volume and plot only price change, in columns of X (rising) and O (falling). You choose a box size (for example 1 dollar) and a reversal criterion (a minimum number of boxes, commonly 3, to switch columns). One-box reversal charts suit very short term, 3-box intermediate and 5-box long-term trends. Trendlines are drawn at 45 degrees: up from the bottom of an O column, down from the top of an X column. A buy signal is an X column exceeding the prior X column; a sell is an O column breaking below the prior O column. Triangles and double tops and bottoms also appear.

Price targets come from two counts. The **horizontal count** uses the width of the base (more columns means a bigger projected move). The **vertical count** multiplies the height of the first column of a new trend by the reversal number. Logarithmic P&F uses percentage boxes for stocks with wide price ranges. Advantages: noise filtering, clear signals and adjustable sensitivity.

## Elliott Wave and Fibonacci

Ralph Nelson Elliott (1930s) proposed that markets advance in five waves and correct in three, driven by crowd psychology. Waves 1, 3 and 5 are impulse waves, waves 2 and 4 are corrections, and the correction is labelled A-B-C. Waves come in nine degrees from Grand Supercycle to subminuette, and each wave subdivides into the same pattern at a smaller scale.

Three rules are hard:

1. Wave 2 cannot retrace more than 100% of wave 1.
2. Wave 3 is never the shortest of waves 1, 3 and 5.
3. Wave 4 does not enter wave 1's territory, except in a diagonal triangle.

Guidelines:

- One impulse wave (usually the third) often extends. When one extends, the other two tend to be similar in length.
- Alternation: if wave 2 is sharp, wave 4 is likely a flat or complex correction.
- Corrections come as zigzags (5-3-5), flats (3-3-5) or triangles (five waves, preceding the final move).
- Fibonacci ratios set targets. Wave 3 often reaches 1.618 times wave 1; wave 5 may be 1.618 times wave 1 or equal to wave 1 or 3. Corrections retrace 38%, 50% or 62%.
- Channels: connect the ends of waves 1 and 2, then draw a parallel through the wave 3 peak. Triangle height projected from the breakout gives another target.

It works best in liquid, widely followed markets. In commodities, wave 5 tends to be stronger and extended, and "contained" bull markets can occur where a completed five-wave move fails to exceed prior highs. Combine with Fibonacci, moving averages and oscillators.

## Time cycles

Cycle analysts argue time matters as much as price. Four principles:

- **Summation:** price is the sum of several cycles.
- **Harmonicity:** neighbouring cycles relate by small whole numbers, usually 2 (a 20-day cycle has 10- and 5-day relatives).
- **Synchronicity:** cycles of different lengths tend to bottom together.
- **Proportionality:** longer cycles have larger amplitude.

Types:

| Cycle | Length |
|---|---|
| Long-term (for example Kondratieff wave) | Two or more years; Kondratieff is 54 years |
| Seasonal | One year |
| Intermediate or primary | 9 to 26 weeks |
| Trading | 4 weeks, split into two alpha and beta cycles of about 2 weeks |

Many commodity markets show a 28-day cycle, possibly lunar-related. Richard Donchian's **4-week rule** exploits it: buy above the prior 4-week high and sell below the prior 4-week low.

**Translation** measures strength. A peak after the cycle midpoint (right translation) is bullish; a peak before it (left translation) is bearish. Seasonal examples: soybeans tend to peak in May and bottom in October; copper bottoms around February and peaks between March and May; grains often bottom around harvest. Stock cycles include the January barometer and the presidential cycle. Maximum Entropy Spectral Analysis (MESA) is a computer method for isolating dominant cycles from noise. Tune moving averages and oscillators to the dominant cycle (a 20-day cycle suggests a 10-day oscillator), as in Walt Bressert's work with RSI and CCI.

## Systems and computers

Computers give access to studies, backtests and screens but do not make a poor trader good. Wilder's systems are the book's examples:

- **Directional Movement (DMI):** +DI and -DI lines; their crossover gives signals.
- **Parabolic SAR:** stop and reverse, always in the market; works in trends and struggles in ranges.
- **ADX:** a rising ADX means a trending market (use trend systems), a falling ADX means a non-trending one (use oscillators).

Mechanical systems remove emotion, keep you with the trend and ensure you catch every major move, but they perform poorly in sideways markets, cannot spot major reversals and ignore divergences. Platforms such as TradeStation (with EasyLanguage) let you code and test systems, automate alerts and use signals as screens. Optimise and backtest before going live.

## Money management and tactics

Murphy names three requirements: forecasting, timing and money management. His guidelines:

| Rule | Level |
|---|---|
| Capital deployed | No more than 50%; keep the rest in reserve (such as Treasury bills) |
| Per market | 10-15% of equity |
| Risk per trade | At most 5% of equity |
| Reward-to-risk | At least 3:1 |

Worked example: risking 5% of 100,000 means a maximum loss of 5,000; a 3:1 target needs at least 15,000 of potential profit. At that ratio you can lose more trades than you win and still make money.

Further rules:

- Diversify, but not into correlated markets such as several currencies against the dollar, and not so widely that profits dilute.
- Place stops with care: too close and noise stops you out, too far and the loss grows.
- Breakouts: you can anticipate, trade the break, or wait for the pullback; splitting positions across these spreads risk.
- Use trendline breaks, support and resistance, 40-60% retracements and gaps as entry points, with stops just beyond them.
- Do not size up after a winning streak; adding after a drawdown can improve timing because equity curves also peak and trough.
- Pyramid into winners with each add smaller than the last, never into losers, and move stops to breakeven once ahead.
- Trade with the trend, cut losses and let profits run, use intraday charts to refine entries, and be comfortable in the minority.
- Plan trades in advance and make big decisions outside market hours.

For stocks, the same tactics apply with less emphasis on intraday work.

## Intermarket analysis and breadth

Markets influence each other. A weaker dollar lifts commodities, rising commodities signal inflation and push bond prices down, and rising yields hurt stocks. The linkages:

| Pair | Relationship |
|---|---|
| Bonds and stocks | Rising bond prices (falling yields) help stocks |
| Bonds and commodities | Rising commodities push bonds down; falling commodities lift them |
| Commodities and dollar | A strong dollar depresses dollar-denominated commodities |

This guides sector choice. Strong bonds with weak commodities favour rate-sensitive sectors such as utilities and financials; strong commodities favour energy and gold miners. Relative strength compares sectors and funds. Murphy also mentions neural-network tools, such as Louis Mendelsohn's VantagePoint, for tracking these linkages.

**Breadth** measures participation:

- **Advance-decline line:** cumulative daily advancers minus decliners on the NYSE, plotted against an index.
- **New highs versus new lows:** more new highs than lows confirms strength, and a divergence with a rising index suggests weakness.
- **Upside versus downside volume:** high upside volume in rallies shows strength.
- **Breadth thrust:** an explosive move in breadth that often starts a new rally.

Confirmation means index and breadth agree; divergence (index at new highs, A-D line not) signals a weakening market. The more averages and breadth indicators agree, the higher the odds the trend continues.

## The technical checklist

Murphy's closing checklist is an ordering to work through before any trade:

1. Overall market direction.
2. Sector trends.
3. Weekly and monthly charts as well as daily.
4. Alignment of major, intermediate and minor trends.
5. Support and resistance.
6. Trendlines and channels.
7. Volume and open interest confirming price.
8. Retracement levels of 33%, 50% and 66%.

Then apply money management, a 3:1 reward-to-risk ratio, pyramiding rules and breakeven stops. Experience tells you which items to weight in current conditions.

## Using it in practice

- Work top-down: market and sector first, then the weekly chart, then the daily chart for entry.
- Use a trend filter (ADX, or price against the 200-day) to decide between trend tools and oscillators.
- Treat patterns as measured-risk setups: enter on confirmation, project the height for a target, and place the stop beyond the pattern.
- Check that volume and, in futures, open interest agree with the breakout.
- Size positions with the 5% risk cap and require at least 3:1 reward-to-risk.
- Use intermarket and breadth checks as context. They are not entry signals.

## Where it's weak or dated

- Several chapters in the source notes overlap (moving averages appear twice, Elliott Wave twice, cycles twice). The book itself has one pass each; the repetition is an artefact of the note-taking.
- The notes list wedges under continuation patterns with a muddled description. Rising wedges are normally bearish and falling wedges bullish, and they often mark reversals, not continuations.
- The COT report is described as "bi-monthly"; it is published weekly in current practice. The note also says the 28-day cycle may be lunar-related, which is speculative.
- Elliott Wave counts are subjective and are the easiest tool here to fit after the fact. The 3:1 ratio and the 5%/10-15%/50% limits are rules of thumb for 1990s futures traders, not tested optima.
- Software, neural-network and computer content (TradeStation, VantagePoint) is dated. The advice to add after a losing streak is risky and contradicts the pyramiding rule. Backtesting standards have moved on; see the backtesting module.

## Connections

- [Trend and market structure](../../02-price-action/01-trend-and-market-structure.md)
- [Reversal patterns](../../04-chart-patterns/02-reversal-patterns.md)
- [Momentum indicators](../../05-indicators/02-momentum-indicators.md)
- [Intermarket analysis](../../06-advanced-concepts/02-intermarket-analysis.md)
- [Overfitting and robustness](../../10-backtesting-and-systematic-trading/02-overfitting-and-robustness.md)
