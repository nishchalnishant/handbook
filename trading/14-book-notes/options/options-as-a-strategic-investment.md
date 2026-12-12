---
module: "Trading / Book Notes"
topic: "Options as a Strategic Investment"
subtopic: "Options — book notes (Lawrence G. McMillan)"
prerequisites: []
difficulty: "intermediate"
tags: ["book-notes", "options", "option-strategies", "hedging"]
status: "unread"
---

# Options as a Strategic Investment

*By Lawrence G. McMillan.* Where this book sits in the sequence: [Options Reading List](options-reading-list.md).

McMillan's book is often called the bible of options trading because it tries to cover almost every strategy and say when each one fits. It is a reference more than a first read: you come to it with a market view and a position to manage, and look up what the structure is, what it risks, and what to do next.

The idea to carry away: options are professional tools for three jobs (hedging, earning income, and leveraged speculation with defined risk), and the real skill is choosing the right one for the situation and then managing it after it is open.

## The core argument

McMillan frames options around three uses. Risk control means hedging positions you already hold. Income generation means enhancing the return on a portfolio. Speculation means using leverage to profit from a market move while keeping the loss defined. The same instruments serve all three, so the question is never "is this strategy good?" but "does this strategy fit my outlook and my purpose?"

He also puts weight on expected value and probability, and on using Black-Scholes and similar models to look for mispriced options. That is what moves the book beyond simple betting.

## The strategies, grouped by purpose

**Income and protection.** Covered call writing means selling calls against stock you already own. It generates income and gives a small buffer against a decline, but it caps your upside if the stock rallies hard. Index options and futures extend the hedging idea to a whole portfolio or to a macro view.

**Outright directional bets.** Buying calls (bullish) or puts (bearish) gives leverage and a loss limited to the premium. The cost is time decay: theta works against the buyer every day.

**Spreads.** Vertical bull and bear spreads reduce the cost of a position and define both the maximum risk and the maximum reward. Calendar (time) spreads sell a short-term option and buy a longer-term one at the same strike, and they pay off if the stock stays stable.

**Neutral and volatility structures.** A straddle or strangle buys both a call and a put when you expect a large move but not its direction. A butterfly sells two options at the middle strike and buys one above and one below, for when you expect the stock to stay in a tight range. McMillan also covers volatility directly: the difference between historical and implied volatility, and trades built on the skew and term structure.

| Outlook | Structure | What you give up |
|---|---|---|
| Hold stock, want income | Covered call | Upside above the strike |
| Bullish or bearish, defined loss | Long call or put | Premium decays with time |
| Directional, cheaper | Vertical spread | Capped profit |
| Big move, unknown direction | Straddle or strangle | Premium if the stock stays put |
| Tight range | Butterfly, calendar | Profit only near the target |

## Principles that run through the book

Three habits separate this from a catalogue. Selection: match the strategy to the specific market outlook. Follow-up action: decide in advance how you will manage the position once it is open, by rolling, closing or adjusting. Discipline: follow a plan and apply risk control consistently.

## Using it in practice

- State the purpose of the trade first (hedge, income or speculation) and let that choose the structure.
- Write the exit and adjustment plan at the same time as the entry. McMillan's emphasis on follow-up is the part most retail traders skip.
- Use the historical versus implied volatility comparison to decide whether options are cheap or expensive before you buy or sell them.
- For a stock portfolio, a covered call or a protective position on an index is the simplest way to apply the hedging and income themes.

## Where it's weak or dated

The notes are a table of contents with one-line descriptions; they do not preserve McMillan's actual rules, numbers or worked examples, so they will not tell you how to adjust a position. The book is also long and encyclopedic, which suits reference use more than a first pass. Because it covers futures and index options in a US context, translate the mechanics to NSE contracts and lot sizes yourself.

## Connections

- [Directional Strategies](../../12-options/07-directional-strategies.md)
- [Income and Neutral Strategies](../../12-options/08-income-and-neutral-strategies.md)
- [Volatility Strategies](../../12-options/09-volatility-strategies.md)
- [Hedging Strategies](../../12-options/10-hedging-strategies.md)
