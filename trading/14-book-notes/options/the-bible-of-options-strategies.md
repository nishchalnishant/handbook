---
module: "Trading / Book Notes"
topic: "The Bible of Options Strategies"
subtopic: "Options — book notes (Guy Cohen)"
prerequisites: []
difficulty: "beginner"
tags: ["book-notes", "options", "option-strategies"]
status: "unread"
---

# The Bible of Options Strategies

*By Guy Cohen.* Where this book sits in the sequence: [Options Reading List](options-reading-list.md).

This is a reference book, not a narrative. It describes more than 60 option strategies, organised by market outlook so that you can start from what you expect the market to do and find the structure that fits. Think of it as the lookup volume that sits next to [Options Made Easy](options-made-easy.md), the same author's gentler introduction.

The idea to carry away: once you have a view on direction, volatility and time, there is almost certainly a defined-risk structure for it, and the book gives you the blueprint.

## The core argument

Every strategy is presented in the same format, which is the book's real strength. You get the market outlook (bullish, bearish, neutral or volatile), a risk/reward diagram, the setup (which options to buy and sell), how to calculate maximum profit and maximum loss, the breakeven formulas, and some context about when to use it and what to watch for. That fixed template lets you compare unlike strategies on the same terms.

## The strategy families

| Family | Strategies | What it is for |
|---|---|---|
| Basic | Covered calls, protective puts, long calls, long puts | Building blocks, hedging and simple directional views |
| Vertical spreads | Bull call, bear put, bull put (credit), bear call (credit) | Defined-risk directional trades |
| Volatility (non-directional) | Straddles, strangles, guts | Profit from a big move in either direction |
| Sideways (income) | Iron condors, iron butterflies, ratio spreads | Income when the market stays in a range |
| Advanced combinations | Butterflies, condors, backspreads | A specific price target, or a big move with limited risk on one side |
| Time-based | Calendar (horizontal) spreads, diagonal spreads | Different decay rates of near and far options, mixed with price view |

A guts position is a straddle-like trade built with in-the-money options. Iron condors and iron butterflies are the staple of non-directional income traders, while ratio spreads, which sell more options than you buy, are advanced and risky. Calendars profit from near options decaying faster than far ones, and diagonals add a price view on top.

## Two decisions that apply to every strategy

Cohen stresses that strategy choice depends on two variables beyond direction. Implied volatility tells you whether to be a net buyer (when IV is low) or a net seller (when IV is high). Time to expiration should be chosen according to the strategy's theta profile, since decay is the engine of income trades and the enemy of long ones.

## Using it in practice

- Start from your outlook, then filter by implied volatility: low IV favours net long structures, high IV favours net short ones.
- Pick the expiration to match the theta behaviour you want, not just the nearest date.
- Compute max profit, max loss and breakeven for the exact strikes before you trade; Cohen's template makes that a checklist.
- Use the book as a lookup when you meet an unfamiliar structure, rather than reading it cover to cover.

## Where it's weak or dated

The notes record the structure of the book but none of its formulas or examples, so they cannot replace it as a reference. They describe a guts position as a straddle using in-the-money options; in most definitions it is a strangle built with in-the-money strikes, so check against the book if the distinction matters. And "more than 60 strategies" is breadth, not depth: most traders need only a handful of them.

## Connections

- [Directional Strategies](../../12-options/07-directional-strategies.md)
- [Income and Neutral Strategies](../../12-options/08-income-and-neutral-strategies.md)
- [Volatility Strategies](../../12-options/09-volatility-strategies.md)
- [Implied vs Historical Volatility](../../12-options/05-implied-vs-historical-volatility.md)
