---
module: "Trading / Technical Indicators"
topic: "Volatility Indicators"
subtopic: "True range, Wilder ATR, Bollinger Bands 20/2, bandwidth and %B, Keltner Channels, squeeze, ATR stops and sizing"
prerequisites: ["02-momentum-indicators.md"]
difficulty: "intermediate"
tags: ["indicators", "atr", "bollinger-bands", "keltner", "squeeze", "volatility", "stops"]
status: "unread"
---

# Volatility Indicators

```mermaid
flowchart LR
    A["Price range per bar"] --> B["True range (gaps included)"]
    B --> C["ATR (Wilder, n = 14)"]
    A --> D["Std dev of closes (n = 20)"]
    D --> E["Bollinger Bands (SMA +/- 2 sd)"]
    C --> F["Keltner (EMA +/- k x ATR)"]
    C --> G["Stops and position size"]
    E --> H{"Bands inside Keltner?"}
    F --> H
    H -->|"Yes"| I["Squeeze: expansion likely"]
```

## 1. The Problem & Intuition

A trader who risks "50 cents" on every stock is not using one risk level; they are using wildly different ones. Fifty cents is a huge stop on a quiet utility that moves 30 cents a day and a trivial one on a biotech that moves 5 dollars. Stops placed by feel are stopped out by normal noise on the volatile name and are far too loose on the quiet one. The missing quantity is how much an instrument typically moves, and volatility indicators measure it.

They answer three practical questions. How far should the stop be, so that it sits outside ordinary noise? How large should the position be, given that distance? And is the market currently compressed or expanded? Volatility clusters: quiet periods tend to be followed by quiet periods, and large moves by large moves, but compression eventually resolves in expansion. That makes a squeeze useful as a setup. What volatility indicators never tell you is direction. A wide Bollinger Band does not say "up" or "down", and treating a band touch as a directional signal is the most common misuse.

## 2. First-Principles Mechanics

### True range and ATR

A bar's high minus low misses gaps, so **true range** takes the largest of three distances:

TR = max(High - Low, |High - PrevClose|, |Low - PrevClose|).

**Average True Range** smooths TR. Wilder's version, with n = 14: the first ATR is the simple mean of the first 14 TRs, and thereafter

ATR_t = (ATR_{t-1} x (n - 1) + TR_t) / n.

That is an EMA with alpha = 1/n, the same smoothing used in RSI. Some platforms use an SMA of TR instead; state which you use. ATR is in price units, so to compare instruments or time use ATR divided by price (ATR percent).

Uses: **stop distance** (entry minus k x ATR for a long, with k commonly 1.5 to 2 for swing trades, a larger k for position trades), **target distance** (a multiple of ATR), a **volatility filter** (avoid or reduce size when ATR is far above normal; expect expansion after unusually low ATR), and **position sizing** where shares = risk dollars / (k x ATR). Because the stop distance scales with volatility and the share count scales inversely with it, risk per trade stays constant across calm and wild regimes. This is the bridge to [Position Sizing and Risk per Trade](../08-risk-management/01-position-sizing-and-risk-per-trade.md).

### Bollinger Bands

- Middle band = SMA(Close, 20).
- Upper band = Middle + k x sigma, Lower band = Middle - k x sigma, with k = 2 and sigma the standard deviation of the last 20 closes. Bollinger uses the population standard deviation (divide by n), not the sample version (divide by n - 1); pandas `rolling().std()` defaults to the sample version, so set `ddof=0` to match.
- Bandwidth = (Upper - Lower) / Middle. %B = (Close - Lower) / (Upper - Lower), which is 0 at the lower band, 1 at the upper, and exceeds the 0 to 1 range outside the bands.

Because sigma is computed on closes, the bands widen when closes disperse and tighten when they cluster. A **squeeze** is bandwidth at a multi-month low; expansion tends to follow, but the squeeze says nothing about direction. Price touching the upper band is not a sell signal: in a strong trend, price can "walk the band" for many bars with the middle band acting as support. In a range, band touches are fade candidates; in a trend, pullbacks to the middle or lower band offer entries. A standard deviation interpretation: if closes were normally distributed, about 95 percent would fall inside 2-sigma bands, but market returns have fat tails and clustered volatility, so touches are far more common than 5 percent in trends and cannot be read as probabilities.

### Keltner Channels

Middle = EMA(Close, 20); Upper = Middle + k x ATR(10); Lower = Middle - k x ATR(10), with k often 2 (some use 1.5). Because the width is driven by range (ATR) rather than closing dispersion, Keltner channels are smoother and less sensitive to a single large close than Bollinger Bands. Price closing outside the channel indicates a strong move. They are used like Bollinger Bands: breakout, mean reversion in ranges, dynamic support in trends.

### The squeeze

When Bollinger Bands (standard deviation-based, reacts quickly) move inside the Keltner Channel (ATR-based, smoother), volatility is at a local low relative to range. This **Bollinger inside Keltner** state is the standard squeeze definition. When the bands exit the channel, the squeeze "fires". Direction is chosen separately, for example by the sign of a momentum measure or by a close beyond a structure level.

### Comparison

| Indicator | Based on | Output | Use | Weakness |
|---|---|---|---|---|
| ATR(14) | True range, Wilder smoothing | One price-unit number | Stops, targets, sizing, filter | No direction; lags |
| Bollinger(20, 2) | Std dev of closes around SMA | Three bands, bandwidth, %B | Squeeze, fades in ranges, trend pullbacks | Walks the band in trends |
| Keltner(20, ATR 10, 2) | EMA and ATR | Three bands | Squeeze, breakouts, dynamic S/R | Parameter sensitive |

## 3. Worked Numerical / Trace Example

**True range.** A bar prints H = 105, L = 101, with previous close 107 (a gap down). High minus low = 4; |105 - 107| = 2; |101 - 107| = 6. TR = 6. Ignoring the gap would have understated the real movement by 2.

**ATR update.** Previous ATR(14) = 3.00 and today's TR = 6.00. ATR = (3.00 x 13 + 6.00) / 14 = 45 / 14 = 3.214. One big bar lifted ATR by about 7 percent, showing the slow response.

**ATR stop and sizing.** Account \$50,000, risk 1 percent = \$500. Long entry at 100, stop at 2 x ATR below.

- Stop distance = 2 x 3.214 = 6.43, so stop = 100 - 6.43 = 93.57.
- Shares = 500 / 6.43 = 77.8, so 77 shares. Dollar risk = 77 x 6.4286 = \$495.0.
- 2R target = 100 + 12.86 = 112.86.

If volatility doubles (ATR 6.43), the stop becomes 12.86 away and shares drop to 500 / 12.86 = 38.9, so 38 shares. Dollar risk stays near \$500 while exposure halves.

**Bollinger by hand (n = 5 to keep it small).** Closes: 98, 100, 102, 101, 99.

1. Mean = 500 / 5 = 100.
2. Deviations: -2, 0, 2, 1, -1; squares: 4, 0, 4, 1, 1 = 10.
3. Population variance = 10 / 5 = 2; sigma = 1.414.
4. Bands (k = 2): 100 +/- 2.828 = 97.17 and 102.83.
5. Bandwidth = 5.657 / 100 = 5.66 percent.
6. For a close of 101.5: %B = (101.5 - 97.17) / 5.657 = 0.765.

With sample variance (divide by 4), sigma would be 1.581 and the bands slightly wider (96.84 and 103.16): a reminder to fix the convention.

**Keltner.** EMA(20) = 100, ATR(10) = 2.5, k = 2: upper = 105, lower = 95. If Bollinger bands are 97.17 to 102.83 they sit entirely inside 95 to 105, so a squeeze is on.

## 4. Minimal Code / Config / Execution Pattern

```python
import pandas as pd


def true_range(df: pd.DataFrame) -> pd.Series:
    prev_close = df["close"].shift(1)
    parts = pd.concat(
        [df["high"] - df["low"], (df["high"] - prev_close).abs(), (df["low"] - prev_close).abs()], axis=1
    )
    return parts.max(axis=1)


def atr_wilder(df: pd.DataFrame, n: int = 14) -> pd.Series:
    """Wilder ATR: SMA seed over the first n true ranges, then (prev*(n-1)+TR)/n."""
    tr = true_range(df)
    out = pd.Series(index=df.index, dtype="float64")
    out.iloc[n] = tr.iloc[1:n + 1].mean()
    for i in range(n + 1, len(df)):
        out.iloc[i] = (out.iloc[i - 1] * (n - 1) + tr.iloc[i]) / n
    return out


def bollinger(close: pd.Series, n: int = 20, k: float = 2.0) -> pd.DataFrame:
    mid = close.rolling(n).mean()
    sd = close.rolling(n).std(ddof=0)  # population sd, as Bollinger specifies
    upper, lower = mid + k * sd, mid - k * sd
    return pd.DataFrame(
        {"mid": mid, "upper": upper, "lower": lower, "bandwidth": (upper - lower) / mid,
         "pct_b": (close - lower) / (upper - lower)}
    )


def keltner(df: pd.DataFrame, n: int = 20, atr_n: int = 10, k: float = 2.0) -> pd.DataFrame:
    mid = df["close"].ewm(span=n, adjust=False).mean()
    a = atr_wilder(df, atr_n)
    return pd.DataFrame({"mid": mid, "upper": mid + k * a, "lower": mid - k * a})


def squeeze_on(df: pd.DataFrame) -> pd.Series:
    bb, kc = bollinger(df["close"]), keltner(df)
    return ((bb["upper"] < kc["upper"]) & (bb["lower"] > kc["lower"])).shift(1).fillna(False)


def atr_position(equity: float, risk_pct: float, entry: float, atr: float, k: float = 2.0):
    """Return (shares, stop) so that a k-ATR stop risks risk_pct of equity."""
    risk_per_share = k * atr
    return int((equity * risk_pct) // risk_per_share), entry - risk_per_share


print(atr_position(50_000, 0.01, 100.0, 3.2143))
```

The squeeze flag is shifted by one bar so that a decision made on today's close is based on yesterday's finished state in any backtest loop.

## 5. Failure Modes, Tradeoffs & Reality

| Failure Mode | Symptom | Root Cause | Fix |
|---|---|---|---|
| Fading band touches in a trend | Repeated losses as price walks the band | Bands measure dispersion, not exhaustion | Check regime; use middle-band pullbacks in trends |
| Squeeze traded without direction | Stopped on a fakeout in both directions | Squeeze signals expansion, not direction | Wait for a close outside the structure or channel |
| Stop inside noise | Frequently stopped, then price continues | Stop smaller than about 1 ATR | Use 1.5 to 2 ATR and size down |
| ATR stop after a spike | Stop far too wide | One huge bar inflated ATR | Cap ATR percent or use a median-based range |
| Sample vs population sd | Bands differ from the platform | Different standard deviation convention | Use ddof=0 for Bollinger |
| Ignoring gap risk | Loss exceeds planned risk | Stop cannot execute through an overnight gap | Size for gap risk and avoid holding through events |

**What breaks first in practice:** the stop distance versus the position size. ATR-based stops are logically sound, but traders override them with "tighter" stops to boost reward-to-risk, and the tighter stop sits inside noise. The real cost of a tight stop is not the stop distance but the compounding of many small stop-outs. Also, an ATR stop only caps loss if the market trades through it continuously; gaps and halts bypass it.

## 6. Interview Angles

### [Easy] Why does true range include the previous close?

Because gaps are real price movement that high minus low would ignore. If a stock closes at 107 and next day trades 101 to 105, the bar's range is 4, but anyone holding from 107 experienced a 6-point move. True range takes the maximum of high-low, |high - prev close| and |low - prev close|, capturing this.

**Cross-questions to expect:** How is ATR smoothed? (Wilder: (prev x 13 + TR) / 14.) Why divide by price sometimes? (To compare across instruments.)

**Trap:** Describing ATR as the average of high minus low.

### [Medium] A stock at 100 has ATR(14) = 3.2. How do you place a stop and size the position for a \$50,000 account risking 1 percent?

Use a 2 ATR stop: 6.4 below entry at 93.6. Risk budget is \$500, so shares = 500 / 6.4 = 78.1, i.e. 78 shares (rounding down to stay within budget). If the ATR later doubles, I keep the same \$500 risk but the share count falls to about 39. Exposure shrinks in volatile conditions and grows in calm ones, so risk per trade is stable. I would also check whether a 2 ATR stop is consistent with the structure (below a swing low), since a stop in the middle of a structure's noise is arbitrary.

**Cross-questions to expect:** What if the overnight gap exceeds the stop? (Loss exceeds 1 percent; consider smaller size around events.) What multiple? (1.5 to 2 for swings, test per strategy.)

**Trap:** Saying "tighter stop means less risk" without noticing that the share count then rises.

### [Hard] Bollinger Bands(20, 2) on a stock show bandwidth at a 6-month low, and %B just reached 1.05. A colleague wants to short because "it touched the upper band after a squeeze". Respond.

A squeeze indicates compressed volatility and a probable expansion, but not its direction. A %B above 1 following a squeeze is more consistent with a breakout (volatility expanding upward, price outside the band) than with mean reversion, because bands widen as the expansion begins and price can walk the upper band. Shorting here is fading the very expansion the squeeze predicted. A fade is defensible only with other evidence of failure, such as a rejection at a prior resistance level and a close back inside the bands with a lower close than the prior bar. Otherwise the plan is to trade the breakout side with a stop under the middle band or 1.5 ATR, or stay out until the close confirms. I would check against a Keltner squeeze signal and volume.

**Cross-questions to expect:** How do you define a six-month low in bandwidth? (Percentile rank, e.g. below the 10th percentile of the last 126 bars.) How to avoid a false break? (Wait for a close outside plus follow-through.)

**Trap:** Treating a two-sigma touch as a 5 percent probability event, ignoring clustering and fat tails.

## 7. Takeaways & Connections

- Volatility indicators size moves, not direction; ATR is the working tool for stops, targets and position size.
- Wilder ATR: ATR = (prev x 13 + TR) / 14, with TR including gaps; Bollinger uses the population standard deviation of 20 closes with k = 2.
- Bandwidth, %B and the Bollinger-inside-Keltner squeeze flag compression; direction must come from elsewhere.
- ATR-based sizing keeps risk constant across volatility regimes; gaps still bypass any stop.
- Fix conventions (smoothing, ddof) so results reproduce across platforms.

**Connections:** [Momentum Indicators](02-momentum-indicators.md) | [Volume Indicators](04-volume-indicators.md) | [Position Sizing and Risk per Trade](../08-risk-management/01-position-sizing-and-risk-per-trade.md) | [Breakout Strategies](../07-trading-strategies/02-breakout-strategies.md) | [Module README](README.md)
