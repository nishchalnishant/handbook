---
module: "Trading / Book Notes"
topic: "Option Volatility and Pricing"
subtopic: "Options — book notes (Sheldon Natenberg)"
prerequisites: []
difficulty: "advanced"
tags: ["book-notes", "options", "volatility", "option-pricing", "greeks"]
status: "unread"
---

# Option Volatility and Pricing

*By Sheldon Natenberg.* Where this book sits in the sequence: [Options Reading List](options-reading-list.md).

Most people learn options as a menu of strategies and never find out why the prices on the screen are what they are. Natenberg's book fills that gap. It is the text professional traders and market makers are usually pointed to, and it explains how an option's price is built from a handful of inputs, why one of those inputs (volatility) dominates, and how to think about a whole book of options as a bundle of risk exposures rather than a pile of separate bets.

The idea to carry away: an option price is a statement about the probability distribution of future price moves. Once you see that, options stop being directional bets and become a language for trading risk and volatility.

## The core argument

Natenberg defines risk not simply as "losing money" but as the uncertainty of future outcomes, and options are the main tool for quantifying and trading that uncertainty. He starts from probability and the normal distribution because an option price is, at bottom, the market's expectation of how likely various future prices are.

Pricing models turn that expectation into a number. The book walks through Black-Scholes in detail and also covers the binomial model, which is the more intuitive step-by-step approach. Black-Scholes takes five inputs:

| Input | Role |
|---|---|
| Underlying price | Where the stock trades now |
| Exercise (strike) price | The price fixed in the contract |
| Time to expiration | How long the uncertainty has to play out |
| Interest rate | Cost of carrying the position |
| Volatility | The only unknown, and the most important input |

Four of those are observable. Volatility is not, which is why the rest of the book keeps coming back to it. Natenberg is also careful about what a model is: it produces a theoretical value, but the market price is set by supply and demand. The trader's job is to compare the two, not to treat the model as truth.

## Measuring risk with the Greeks

Natenberg's treatment of the Greeks is described in these notes as the most thorough in the literature, and the useful habit it builds is reading each one as a plain-language risk statement.

- **Delta** is the hedge ratio: how many shares offset the option's directional risk.
- **Gamma** is curvature: how fast delta itself changes as the stock moves.
- **Theta** is the rental fee: the daily cost of owning the option as time passes.
- **Vega** is volatility risk: how much you gain or lose from a 1% change in implied volatility.
- **Rho** is the sensitivity to interest rates, the least important of the group for most positions.

## Volatility is the heart of the book

Volatility comes in two flavours. Historical volatility is how much the stock has actually moved. Implied volatility is what the current option price says the market expects, backed out of the pricing model. The gap between them is where the trade is.

The book also insists that volatility is not one number. It varies across strikes (the skew) and across expirations (the term structure), so you should picture a surface rather than a single figure. A familiar consequence is that out-of-the-money puts often trade at higher implied volatility than out-of-the-money calls, which Natenberg's framing ties to fear versus greed.

That leads to volatility arbitrage, the core business of many hedge funds: identify where implied volatility differs materially from the volatility you believe will actually be realised, then trade that difference.

## From theory to positions

Because Greeks add across positions, you can build trades that isolate one exposure. A position that is vega positive but delta neutral, for instance, expresses a pure view on volatility. Straddles and strangles are the standard delta-neutral examples: you are betting on how much the stock moves, not which way.

Spreads work the same way through the Greeks. A vertical spread reduces vega and theta risk compared with buying a single option, which is why it is often a cleaner way to hold a directional view.

Market makers sit at the end of this logic. They do not manage individual trades; they manage the net Greek exposure of the whole book, stay close to delta neutral, and earn the bid-ask spread plus whatever volatility edge they can find. Arbitrage, spotting and capturing pricing discrepancies, is part of the same toolkit.

## Using it in practice

- Before any trade, write down your volatility view: do you expect realised volatility to come in above or below what the option implies? That one question decides whether you want to be long or short vega.
- Read your positions as net delta, gamma, theta and vega, not as a list of legs. The same discipline scales from one spread to a portfolio.
- Compare model value with market price, and ask what the market is pricing in when they differ, rather than assuming the market is wrong.
- Check the skew and term structure before choosing strikes and expiries; the cheap leg and the expensive leg are often at different strikes.

## Where it's weak or dated

These notes are a thin summary: they list topics (surface, arbitrage, market-maker risk) without working through the numbers, so they will not teach you to price anything. The book itself is aimed at professionals and is demanding for a beginner; start with [Options Made Easy](options-made-easy.md) if the math feels heavy. The notes also contain two overlapping passes over the same material (one from a strategies edition), which this rewrite merges. Black-Scholes assumes constant volatility, which is exactly what the skew contradicts, so treat the model as a quoting convention rather than a description of reality.

## Connections

- [Option Pricing](../../12-options/02-option-pricing.md)
- [Delta and Gamma](../../12-options/03-delta-and-gamma.md)
- [Theta and Vega](../../12-options/04-theta-and-vega.md)
- [Implied vs Historical Volatility](../../12-options/05-implied-vs-historical-volatility.md)
- [Volatility Skew and Surface](../../12-options/06-volatility-skew-and-surface.md)
