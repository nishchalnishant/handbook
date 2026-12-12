---
module: "Trading / Book Notes"
topic: "Trading Options Greeks"
subtopic: "Options — book notes (Dan Passarelli)"
prerequisites: []
difficulty: "intermediate"
tags: ["book-notes", "options", "greeks", "volatility"]
status: "unread"
---

# Trading Options Greeks

*By Dan Passarelli, subtitled "How Time, Volatility, and Other Pricing Factors Drive Profits".* Where this book sits in the sequence: [Options Reading List](options-reading-list.md).

Most beginners think of an option as a bet on direction. Passarelli's argument is that price direction is only one of the things moving your position. Time passing, implied volatility shifting, interest rates and dividends all change an option's value, and the Greeks are the tools that separate those forces so you can see which one is making or losing you money. The book is for traders who already know what a call and a put are and want to manage positions rather than just enter them.

The idea to carry away: every option position is a bundle of delta, gamma, theta, vega and rho exposures, and your strategy choice is really a choice about which of those you want to own and which you want to sell.

## The core argument

An option has a price (what the market charges) and a value (what a pricing model such as Black-Scholes says it is worth). Traders reconcile the two by adjusting the model's inputs until theoretical value matches market price, and that reveals what the market is assuming, usually about volatility. Because the inputs are judgment calls, the Greeks you see on a broker screen are only as good as the volatility, rate and dividend assumptions behind them. Passarelli warns that automatic Greeks can be inaccurate and that you sometimes need to override them. He calls the habit of reading every position in Greek terms "thinking Greek".

## Contract basics and the five Greeks

An option gives the right to buy (call) or sell (put) a set amount of an underlying at a set price within a set time. Buyers hold the right and are long; sellers carry the obligation and are short. Unlike stockholders, option holders get no voting rights or dividends. The four order types are buy to open, sell to close, sell to open and buy to close. The Options Clearing Corporation guarantees listed trades so neither side has to worry about the other's credit.

Listed contracts are standardised: normally 100 shares per contract, defined by underlying, expiration month and strike, and standard options expire on the third Friday of the month. American-style options can be exercised any time; European-style only at expiration. Index options settle in cash. Volume is contracts traded in a period, open interest is contracts outstanding.

| Greek | Measures | Key behaviour |
|---|---|---|
| Delta | Option price change per $1 in the underlying; also a rough guide to the chance of finishing in the money | Positive for calls, negative for puts. A 0.50 delta call gains $0.50 per $1 stock rise |
| Gamma | Rate of change of delta | Highest at the money, lower in and out of the money. High gamma means delta moves fast |
| Theta | Value lost per day to time decay | A theta of -0.10 costs $0.10 a day. At-the-money options decay fastest as expiry nears; in and out of the money decay more steadily |
| Vega | Price change per 1% in implied volatility | Higher IV raises option prices because bigger moves are more likely |
| Rho | Price change per 1% in interest rates | Positive for calls, negative for puts; larger for long-dated options |

## Understanding volatility

The book separates three kinds of volatility. Historical (realised) volatility is the annualised standard deviation of daily returns. Implied volatility is the market's forecast, backed out of option prices; it is not directly observable and rises when demand for options rises. Expected volatility is your own forecast, combining history and market expectations, and it is what you actually trade against. Implied volatility is a useful forecast but the market can be wrong, so adjust it for your time frame.

Volatility charts plot historical and implied volatility next to the stock price, which lets you tell whether an option's move came from delta (the stock moved) or vega (volatility changed). Passarelli frames the volatility trader as someone who predicts the magnitude of a move rather than its direction.

Chapter 14 reads the relationship between implied and realised volatility through nine patterns. The notes cover five:

| Realised vol | Implied vol | Reading |
|---|---|---|
| Rises | Rises | News or events driving movement; more volatility may follow |
| Rises | Flat | A one-off unexpected move not expected to continue |
| Rises | Falls | Rare; options may be cheap, a case for buying volatility |
| Flat | Rises | Often an anticipated event such as earnings; a time to sell volatility |
| Flat | Falls | Calm market with no events ahead; favours short-volatility strategies |

The general rule: when implied volatility is well above realised, sell options; when realised is rising but implied has not caught up, buy them. Volatility tends to revert to its mean, so unusually high or low readings create trades, and charts should be combined with technical and fundamental analysis. Around earnings you see "rush and crush": implied volatility is bid up before the event and collapses after it, and selling volatility just before the event profits from the crush.

## Reading single-option risk

Passarelli walks through simple long positions to show the Greeks in action. Kim buys a Disney March 35 call for $1.10 with a three-week horizon and 44 days to expiry. She has positive delta, negative theta, vega exposure and gamma that helps delta grow as the stock rises. Mick buys a Disney March 35 put at $0.80, so his delta is negative and theta hurts him the same way. In both cases the practical lesson is to exit before too much time value erodes, particularly with at-the-money options, which decay fastest.

Moving the strike changes the mix. An out-of-the-money call is cheaper but needs a bigger move to profit. An in-the-money call has higher delta and behaves more like the stock, costs more, and carries lower theta and vega risk.

The strategies sort naturally into two camps:

- **Volatility sellers** (short calls and puts, covered calls, credit spreads) have positive theta but negative gamma and negative vega. They want a quiet market.
- **Volatility buyers** (long calls and puts, straddles, strangles, backspreads, debit spreads) have positive gamma and vega but pay theta. They want movement.

The notes record Passarelli's "fair game" idea: since options are priced on volatility, neither buying nor selling should offer a lasting statistical advantage if the market prices volatility efficiently. The edge comes from your forecast of volatility being better than the market's.

## Selling volatility

Time value must reach zero at expiry, and volatility sellers lean on that certainty, which is why these trades are often called income strategies. The price is the gamma-theta trade-off: a short option earns theta each day but loses if the stock moves sharply (negative gamma) or if implied volatility rises (negative vega). The basic trades are the short call, short put, covered call and covered put (a short put against short stock). Uncovered positions need stop-loss levels, which the notes describe as "mental stops". Iron butterflies and iron condors add protective wings to cap the risk and keep the time decay. Passarelli's point is that understanding the Greeks gives sellers flexibility and better risk control, even though some of them ignore the Greeks entirely.

## Put-call parity, synthetics, rho and dividends

For European options with the same underlying, strike and expiry, put-call parity ties calls, puts and stock together:

```
call + PV(strike) = put + stock        (c + PV(x) = p + s)
call + strike - interest = put + stock (trader's version)
```

Because of this, a trader can replicate any position with stock and the other option type, which means calls and puts are interchangeable if you add or remove stock. The synthetics:

- Synthetic long stock: buy a call and sell a put at the same strike and expiry.
- Synthetic long call: buy a put and hold the stock (a married put).
- Synthetic long put: sell stock and buy a call.

A conversion is long stock, long put, short call (same strike and expiry): delta neutral with little risk. A reversal is the opposite: short stock, long call, short put. Mispricing relative to parity is an arbitrage that professionals exploit. Holding stock or the stock-plus-put synthetic gets you dividends; a plain long call does not. Parity is strictly for European options, with adjustments needed for American early exercise.

Rho follows from parity. When rates rise, call prices rise and put prices fall to keep the equation balanced. The effect grows with time to expiry and strike.

| Option | Days to expiry | Rho |
|---|---|---|
| July 120 call | 38 | 0.068 |
| January 120 call | 221 | 0.385 |

A LEAPS call with rho of 0.793 would gain about 0.20 on a 25 basis point rate rise, but that gain is easily swamped by delta, theta and vega. That is why rho matters mostly to market makers and holders of long-dated options, and is the least traded Greek.

Dividends work through the stock price, which typically drops by the dividend on the ex-dividend date. That hurts calls and helps puts. Call holders may exercise early to capture a dividend, and the rule of thumb is to do so only when the dividend exceeds the remaining time value; otherwise hold. Early exercise of puts for dividend reasons is rarer. Pricing models need accurate dividend amounts and dates, and for American options the early-exercise possibility makes pricing harder.

## Spreads: vertical, wing, calendar, diagonal and ratio

A vertical spread buys and sells two options of the same type and expiry at different strikes, which limits risk and reduces exposure to theta and vega. There are four: bull call and bear put (debit spreads), bull put and bear call (credit spreads).

| Spread | Example | Net | Max profit | Max loss | Breakeven |
|---|---|---|---|---|---|
| Bull call | Buy AAPL 395 call at $14.60, sell 405 call at $10.20 | Debit $4.40 | $10 - $4.40 = $5.60 | $4.40 | 395 + 4.40 = $399.40 |
| Bear put | Buy June 80 put at $1.75, sell June 75 put at $0.45 | Debit $1.30 | $5 - $1.30 = $3.70 | $1.30 | 80 - 1.30 = $78.70 |
| Bull put | Sell June 80 put at $1.75, buy June 75 put at $0.45 | Credit $1.30 | $1.30 | $3.70 | $78.70 |
| Bear call | Sell 395 call at $14.60, buy 405 call at $10.20 | Credit $4.40 | $4.40 | $5.60 | $399.40 |

In the bull call spread, both options expire worthless below 395 and the debit is lost; above 405 the profit is capped. In the bull put spread, the trader keeps the credit if the stock stays above 80; between the strikes the short put is in the money and assignment is possible. The notes claim bull call spreads benefit from falling volatility and that spreads help manage theta, which is a loose statement; see the section on limits below.

Wing spreads use three or four strikes and aim to profit from low volatility. They are two vertical spreads combined, with equal-width wings.

- **Condor:** buy A, sell B, sell C, buy D (all calls or all puts). Long condors profit from quiet markets; short condors profit from large moves.
- **Iron condor:** sell a put spread and a call spread (sell A put, buy B put, sell C call, buy D call). Limited risk and reward, profits from minimal movement.
- **Butterfly:** buy one at A, sell two at B, buy one at C. Limited risk and reward; the short version profits from a big move. A directional butterfly aimed at a target price is a cheap way to bet that the stock lands there.
- **Iron butterfly:** a short straddle at the centre strike with bought wings, like a short straddle with capped risk.

Wing spreads have wide breakevens and limited vega, so delta and theta are the main concerns, and iron condors can be adjusted as the stock moves.

A calendar spread buys the longer-dated option and sells the nearer one at the same strike. It profits from the near option's faster decay and has positive vega and positive theta. In the notes' example, BBBY near $57.50: sell the January 57.50 call at $1.30, buy the February at $2.10, net debit $0.80. The main risk is a large move in the stock, which creates negative gamma, or a fall in implied volatility in the longer-dated option. A diagonal uses different strikes and expirations, which adds a directional tilt; the AAPL example sells a January 420 call and buys a February 400 call. Double calendars and double diagonals extend the idea to both sides and resemble an iron condor built from time spreads. You can roll a calendar forward to keep earning, hedge delta with stock when gamma turns negative, and should study the volatility term structure before entering.

Ratio spreads trade unequal quantities. A backspread buys more than it sells, giving a long volatility position: sell one 70 call at $3.20 and buy two 75 calls at $1.10 each for a $1.00 credit. It profits from a large move (far above 75) but loses if the stock sits near 70 where theta bites. A ratio vertical is the reverse: buy one 70 call, sell two 75 calls for a debit, with maximum profit at 75 and exposure to a big move. Market makers use these to build delta-neutral books.

## Delta-neutral trading and gamma scalping

A delta-neutral position has zero delta, so it is indifferent to small price moves and leaves you trading volatility. Passarelli distinguishes direction-neutral trades (iron condors, long time spreads, OTM credit spreads, which want quiet and are sensitive to gamma and theta) from direction-indifferent trades (long options with positive gamma, which want movement in either direction).

To build one, balance option delta with stock: buy 20 ATM calls at 0.50 delta and short 1,000 shares (20 contracts x 100 shares x 0.50). In his example Bobby does exactly this with 50-strike calls before earnings. Implied volatility rises into the event, and the vega gain is the largest contributor to a $400 net profit, with small effects from delta, gamma and theta.

Gamma scalping is how you earn from realised volatility with this structure. As the stock rises, delta becomes positive and you sell stock to neutralise; when it falls, you buy it back. Each round trip locks in a small gain, and the total must exceed the daily theta cost of the long options. If implied volatility also rises, the long options gain further. It is not risk-free, since theta keeps eroding the position. Volatility tends to revert to its mean, so you position when volatility is outside its normal range. Portfolio margining, which sets margin by portfolio risk, has made these strategies more accessible to retail traders.

Straddles and strangles are the purest volatility trades. A long straddle on a $70 stock buys the 70 call at $2.25 and the 70 put at $2.00 for $4.25. The most you lose is $4.25 if the stock closes exactly at 70, and breakevens are $65.75 and $74.25. A long strangle is cheaper but needs a bigger move: buy the 75 call at $0.60 and the 65 put at $0.40 for $1.00, so the stock must finish above 76 or below 64. Both long structures are exposed to vega, so a drop in implied volatility can lose money even if the stock moves as expected. Short straddles and strangles benefit from decay and falling IV but carry unlimited risk, so monitor delta closely; the short strangle is profitable over a wider range than the short straddle but the tail risk remains.

## Putting the Greeks to work

The last chapter pulls this together. Choose the strategy according to your view on direction, volatility and time. In volatile markets use long straddles or strangles; in stable ones use iron condors. Manage by monitoring your Greek exposure: if delta gets too positive, close part of the position or add trades to bring it back toward neutral. Adjust by rolling one side of a condor up or down, shifting delta, or closing and reopening, using a Halliburton iron condor as the worked example.

Passarelli's joke index, the "Hope and Pray Index" (HAPI), is a contraindicator: if you are hoping and praying, you are in a bad trade and should decide on analysis, probabilities and Greeks instead. For learning, he recommends three steps: study, paper trade, then trade small with real money to learn to handle emotions.

## Using it in practice

- Split every position into its Greek exposures and ask which one you are being paid to own.
- Check whether implied volatility is high or low against realised volatility, then decide whether to be long or short vega.
- Before an event such as earnings, expect the rush and the crush; selling premium into the event and buying back after is a defined volatility trade.
- Size and hedge delta with stock when a short-gamma position starts to move against you.
- For Indian markets, apply the same logic to Nifty and stock options, but verify settlement, lot size and expiry conventions against current NSE rules, since the book's examples are US contracts.

## Where it's weak or dated

These notes are a chapter-by-chapter digest and carry some flaws. Chapter 12 appears twice in the source and has been merged here. Chapter 14 lists nine volatility patterns but only five are recorded, and the notes' wording for the flat-realised, falling-implied case reads oddly. The historical volatility example (10% volatility meaning a 68% chance of staying within plus or minus 10%) is loose. The notes say vertical spreads help manage theta and that bull call spreads gain when volatility falls, which depends on strike placement. The long iron butterfly's leg description is garbled in the source, and the Bobby profit breakdown quotes an initial delta of 0.20 that does not match the 0.50 delta hedge.  Treat those as places to check against the book. The strategies are US equity examples with US conventions (third-Friday expiries, HOLDRs, which are largely obsolete), and tax, margin and settlement differ in India.

## Connections

- [Delta and Gamma](../../12-options/03-delta-and-gamma.md)
- [Theta and Vega](../../12-options/04-theta-and-vega.md)
- [Implied vs Historical Volatility](../../12-options/05-implied-vs-historical-volatility.md)
- [Volatility Strategies](../../12-options/09-volatility-strategies.md)
- [Portfolio Greeks and Concentration](../../12-options/14-portfolio-greeks-and-concentration.md)
