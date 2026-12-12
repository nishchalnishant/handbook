---
module: "Trading / Book Notes"
topic: "The Complete Guide to Option Strategies"
subtopic: "Options — book notes (Michael Mullaney)"
prerequisites: []
difficulty: "intermediate"
tags: ["book-notes", "options", "option-strategies", "greeks"]
status: "unread"
---

# The Complete Guide to Option Strategies

*By Michael Mullaney.* Where this book sits in the sequence: [Options Reading List](options-reading-list.md).

Mullaney's guide is for the trader who wants rules rather than inspiration. It emphasises systematic entry, exit and adjustment, and it spends its energy on what happens after the trade is placed, which is the part most strategy books skip.

The idea to carry away: treat options as a business. You are not predicting the next move; you are running a process with a statistical edge and strict risk management.

## The core argument

Two beliefs drive the book. First, trading options should be run as a business, with defined processes and risk management. Second, probabilities beat predictions: focus on the statistical probability that a trade succeeds instead of guessing where the market goes next.

From that follows Mullaney's preference for being a net seller of options. Selling premium is like being the house: you take many small, probable wins and accept occasional losses, and over time the odds favour the seller. That is the edge the book is built on.

## Credit spreads and income

The central tools are credit spreads. A bull put spread profits if the stock stays above a chosen level. A bear call spread profits if it stays below one. Combine them and you get an iron condor, and the book goes into how to choose the deltas of your short strikes to balance risk against reward.

Because things go wrong, the adjustment rules are the most valuable part. The book covers when and how to roll a position if the market moves against you, rather than leaving that to improvisation.

## Directional and synthetic structures

For directional views, debit spreads, vertical spreads that lower the cost compared with buying a single option, are the alternative. Mullaney compares debit and credit spreads and argues that one is better than the other depending on implied volatility.

Two further tools round out the toolkit. Synthetic long and short stock use options to mimic stock movement with less capital. A collar protects a long stock position by combining a long put with a short call.

## Risk and discipline

Position sizing gets detailed rules on how much capital to assign to each trade type. The Greeks are used at the portfolio level: monitor total delta, vega and theta so that you are not over-leveraged in one direction. And the book insists on staying mechanical, sticking to the plan so that fear and greed do not make the decisions.

## Using it in practice

- Decide the short-strike delta before entering a credit spread or condor, and write down the roll or exit rule at the same time.
- Choose between debit and credit structure by looking at implied volatility, not by habit.
- Add up portfolio delta, vega and theta each day; if one is dominant, adjust before the market does it for you.
- Size every trade type with a fixed fraction of capital and keep to it.

## Where it's weak or dated

The notes name the ideas but give no actual numbers, so the precise deltas, sizing percentages and roll triggers are missing and you will need the book for them. The net-seller edge is also conditional: it works only while losses stay controlled, and a breach in a sharp move can erase many small wins. Treat the "house" analogy as a risk-management stance, not a guarantee.

## Connections

- [Income and Neutral Strategies](../../12-options/08-income-and-neutral-strategies.md)
- [Directional Strategies](../../12-options/07-directional-strategies.md)
- [Hedging Strategies](../../12-options/10-hedging-strategies.md)
- [Portfolio Greeks and Concentration](../../12-options/14-portfolio-greeks-and-concentration.md)
