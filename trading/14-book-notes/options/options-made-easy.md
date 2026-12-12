---
module: "Trading / Book Notes"
topic: "Options Made Easy"
subtopic: "Options — book notes (Guy Cohen)"
prerequisites: []
difficulty: "beginner"
tags: ["book-notes", "options", "option-strategies", "risk-profiles"]
status: "unread"
---

# Options Made Easy

*By Guy Cohen.* Where this book sits in the sequence: [Options Reading List](options-reading-list.md).

Cohen wrote this for the individual investor who looks at the math in Natenberg or McMillan and stalls. Instead of equations, he leans on pictures: every strategy comes with a risk/reward graph, and you learn to read the graph before you read anything else. It is the right first book if your goal is to apply strategies rather than derive prices.

The idea to carry away: before you place a trade, you should be able to say its maximum profit, its maximum loss and its breakeven, and the profile graph shows all three at once.

## The core argument

A strategy is understandable if you can see its shape. Cohen's risk profile shows three things: the most you can make, the most you can lose, and the breakeven point where the trade starts to pay. If you cannot state those three numbers, you do not yet understand the position. The rest of the book is plain-English explanations of why each shape looks the way it does.

## Four trades and two forces

Everything begins with the four basic trades.

| Trade | Outlook | Risk |
|---|---|---|
| Buy a call | Bullish speculation | Limited to premium |
| Buy a put | Bearish speculation | Limited to premium |
| Sell a call (naked) | Bearish or neutral | Extremely high; generally discouraged for beginners |
| Sell a put | Bullish or neutral | Used to acquire stock lower or collect income |

Two forces explain most of the behaviour. Leverage is controlling a large amount of stock with a small amount of money. Time decay is why options lose value as expiration approaches. Leverage is what makes options attractive, and time decay is the price you pay for it when you are a buyer.

## Choosing by outlook

Cohen's strategy table maps a view to a structure:

- **Bullish:** long calls, bull call spreads, and for some investors naked puts.
- **Bearish:** long puts, bear put spreads.
- **Neutral:** covered calls, credit spreads, iron condors.
- **Volatile:** straddles and strangles.

Three strategies get detailed treatment. The covered call is described as the bread and butter for conservative investors, with advice on picking the strike and expiration so you earn income while keeping protection against a crash. Vertical spreads, buying one option and selling another of the same type at a different strike, show how selling an option "finances" the one you buy and lowers the total cost. The iron condor combines a bull put spread and a bear call spread to aim for consistent income in a range-bound market.

## Using it in practice

- Draw or look up the risk profile before every trade, and write the three numbers (max profit, max loss, breakeven) next to the order.
- Start with covered calls and vertical spreads. Both have defined outcomes and teach strike and expiry selection.
- Treat selling a naked call as off limits until you can size the worst case.
- Use the outlook table as a first filter, then check the profile to confirm the trade fits your risk tolerance.

## Where it's weak or dated

The notes give outcomes and labels but no numbers, so the risk-profile idea is described rather than demonstrated. Listing iron condors as "consistent income" sounds more comfortable than the risk justifies: the loss on a breached condor is larger than the credit collected. The book is built around the US market; the underlying logic carries over to NSE options but contract specifications differ.

## Connections

- [Calls and Puts](../../12-options/01-calls-and-puts.md)
- [Directional Strategies](../../12-options/07-directional-strategies.md)
- [Income and Neutral Strategies](../../12-options/08-income-and-neutral-strategies.md)
- [Volatility Strategies](../../12-options/09-volatility-strategies.md)
