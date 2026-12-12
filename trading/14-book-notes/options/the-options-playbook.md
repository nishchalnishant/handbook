---
module: "Trading / Book Notes"
topic: "The Options Playbook"
subtopic: "Options — book notes (Brian Overby)"
prerequisites: []
difficulty: "beginner"
tags: ["book-notes", "options", "option-strategies"]
status: "unread"
---

# The Options Playbook

*By Brian Overby.* Where this book sits in the sequence: [Options Reading List](options-reading-list.md).

The Playbook is a practical, plain-language guide for people who want to use options without first learning pricing theory. It deliberately skips the Black-Scholes math and instead concentrates on how to set up and manage 40 specific strategies ("plays"), with break-even points and the Greeks explained only as far as they affect a trade. Beginners can use it to get started; experienced traders can use it as a reference for strategy set-ups.

The idea to carry away: with options you can profit when a stock goes up, down or sideways, but the same flexibility brings complexity and real risk, so learn each play's maximum profit, maximum loss and break-even before you place it.

## The core argument

Stocks reward one thing, buying low and selling high. Options let you control risk and leverage and make money from movement in any direction, or from no movement at all. Overby is upfront that options are complex and risky, and that losses can exceed the initial investment when you sell options without protection.

His advice for new traders is deliberately modest. Trade the same number of contracts as the number of 100-share lots you are used to, so if you normally trade 100 shares, trade one contract. Start with the plays he labels beginner-friendly: covered call writing, LEAPS and selling puts. And stay calm: profits and losses are both part of the game, and emotional reactions are what turn small losses into large ones.

## What an option is

An option is a contract that gives the buyer the right, but not the obligation, to buy or sell an asset at a set strike price on or before an expiration date. The seller (writer) takes the opposite obligation if the buyer exercises. Options are usually written on a stock but can also be based on ETFs or indexes.

| | Call | Put |
|---|---|---|
| Buyer's right | Buy the underlying at the strike | Sell the underlying at the strike |
| Buyer expects | Price to rise | Price to fall |
| Seller's obligation | Sell the stock if exercised | Buy the stock if exercised |
| Seller's danger | Stock rallies above the strike | Stock falls below the strike |

"Long" means you hold the right (you bought the option) and "short" means you hold the obligation (you sold it). Assignment is what happens when a seller is required to deliver.

The price you pay is the premium, which has two parts. Intrinsic value is what the option would be worth if exercised now: for a call, stock price minus strike when positive; for a put, strike minus stock price when positive. Time value is everything above that, and it shrinks as expiration approaches, which is time decay. Premium responds to the stock price, strike, time remaining and volatility. An option at the money has a strike equal to the current stock price.

Two settlement styles matter. Stock options are physically settled, meaning shares change hands on exercise. Index options are cash settled, meaning the intrinsic value is paid in cash. Some strategies also need margin, extra funds held against potential losses, and commissions apply to opening and closing trades.

## Volatility

Volatility is how much a stock's price moves, regardless of direction. Historical volatility measures what already happened, typically over about a year, as a standard deviation of past moves. A stock that swings widely and ends the year at the same price is still volatile. Implied volatility is forward-looking: it is derived from current option prices and says what the market expects. Events such as earnings announcements or court decisions push it up because the outcome is uncertain.

Implied volatility affects only the time value of an option, not its intrinsic value. When it rises, option prices rise; when it falls, they fall. So if implied volatility goes up after you buy an option, you gain, and the seller loses. If it falls, the seller gains.

Overby also uses implied volatility to size an expected move. Expressed as an annual percentage, it describes one standard deviation. His example: a $50 stock with 20% implied volatility implies roughly a 68% chance of finishing the year between $40 and $60. He adds that implied volatility can be a better guide to the future than the historical price record, and that skews, where volatility differs across strikes or expirations, matter when you build straddles, strangles and condors.

## The Greeks

Overby treats the Greeks as risk measures rather than math.

| Greek | What it tells you | Rules of thumb from the book |
|---|---|---|
| Delta | Option price change per $1 move in the stock | Calls 0 to 1, puts 0 to -1; in-the-money options have higher delta |
| Gamma | How much delta changes per $1 move | High gamma means delta shifts fast; matters most for short-dated options |
| Theta | Price decline per day, all else equal | Grows as expiration nears, especially at the money; hurts buyers, helps sellers |
| Vega | Price change per 1% move in implied volatility | Longer-dated options have higher vega |
| Rho | Price change per 1% move in interest rates | Matters more for long-dated options; positive for calls, negative for puts |

## Closing a position and open interest

There are three ways out of an option: close it before expiration, let it expire worthless, or exercise it if it is in the money. Overby argues that closing early is the most common outcome, not expiry, which contradicts the popular belief that most options expire worthless. If an in-the-money option is near expiration, selling it locks in the intrinsic value and avoids the cost of buying or selling the stock. If an out-of-the-money option is not going your way, many traders close it early rather than wait for it to expire, and the most you can lose as a buyer is the premium.

Open interest is the number of outstanding contracts for a given strike and expiration. It rises when traders open new positions and falls when they close, and it is reported by the Options Clearing Corporation after the trading day, which makes it a lagging indicator. Volume, by contrast, is the contracts traded in a day. High open interest points to liquidity and tighter bid-ask spreads. It does not tell you whether the market is bullish or bearish, since every buyer has a seller. Watching open interest together with volume shows whether new positions are being opened, and a rising stock with rising open interest suggests conviction, while falling open interest may mean the trend is tiring.

## The plays

The notes cover a subset of the book's 40 plays. Their risk and reward summaries:

| Play | Set-up | Max profit | Max loss |
|---|---|---|---|
| Long call | Buy a call | Unlimited as the stock rises | Premium paid |
| Short call | Sell a call | Premium received | Theoretically unlimited |
| Long put | Buy a put | Substantial, up to stock going to zero | Premium paid |
| Short put | Sell a put | Premium received | Strike minus premium (stock to zero) |
| Covered call | Own stock, sell a call | Stock gain to the strike plus premium | Stock decline, cushioned by premium |
| Protective put | Own stock, buy a put | Stock gain minus cost of the put | Limited by the put's strike |
| Long call spread | Buy a call, sell a higher call | Strike difference minus net premium | Net premium paid |
| Long put spread | Buy a put, sell a lower put | Strike difference minus premium | Premium paid |
| Iron condor | Sell a call spread and a put spread | Net premium received | Spread width minus net credit |
| Long butterfly | Buy outer strikes, sell two at the middle | Stock finishes at middle strike | Net debit |
| Iron butterfly | Short straddle plus protective wings | Net premium received | Spread width minus premium |
| Long straddle | Buy call and put, same strike | Unlimited either way | Total premium paid |
| Short straddle | Sell call and put, same strike | Premium received | Unlimited up, substantial down |
| Diagonal spread | Different strikes and expirations | Stock near the short strike at expiry | Net debit |
| Double diagonal | Call and put diagonals | Stock between the short strikes | Net debit |

Use the neutral plays (condor, butterfly, short straddle) when you expect little movement; use the long straddle when you expect a large move but not its direction, such as around earnings. The book notes that many plays need an understanding of volatility, decay and the Greeks, since some benefit from rising volatility while long options suffer from time decay.

## Using it in practice

- Write down max profit, max loss and break-even for every play before you trade it.
- Begin with one contract per 100-share lot you would have traded, and with covered calls, LEAPS or short puts.
- Check implied volatility before you decide to buy or sell premium, and be aware of scheduled events.
- Check open interest and bid-ask spread before entering; thin strikes cost you on the way out.
- Expect to close most trades before expiration instead of waiting.

## Where it's weak or dated

The notes cover only about a dozen of the 40 plays, and the book also points readers to TradeKing's Learning Center, a resource tied to its era. The notes also contain a stray artifact of the note-taking, where the plays section says it "found" the strategies rather than citing the book. A few entries are loose: the protective put's maximum loss is garbled, and the iron condor is filed under two-leg plays though it has four legs. The advice that traders might buy options when volatility is expected to rise and sell when it is low is a rough heuristic; in practice, selling is usually favoured when implied volatility is high and buying when it is low, so do not apply it mechanically. Finally, the book is written for US markets (per-contract commissions, a TradeKing-era platform), so check current NSE contract specifications and settlement rules before applying any play.

## Connections

- [Calls and Puts](../../12-options/01-calls-and-puts.md)
- [Delta and Gamma](../../12-options/03-delta-and-gamma.md)
- [Directional Strategies](../../12-options/07-directional-strategies.md)
- [Income and Neutral Strategies](../../12-options/08-income-and-neutral-strategies.md)
- [Assignment and Expiration](../../12-options/11-assignment-and-expiration.md)
