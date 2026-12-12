---
module: "Trading / Book Notes"
topic: "Options Reading List"
subtopic: "Which options book to read, in what order, and which lesson it reinforces"
prerequisites: []
difficulty: "beginner"
tags: ["book-notes", "options", "reading-list"]
status: "unread"
---

# Options Reading List

Most options books either teach strategy shapes (what a spread looks like at expiry) or teach pricing (why the spread's value moves before expiry). Read in that order: shapes first so the payoffs feel concrete, then pricing and volatility so you understand why the same shape can win or lose depending on implied volatility.

| Order | Book | Author | Level | What it adds | Reinforces |
|---|---|---|---|---|---|
| 1 | *The Options Playbook* ([notes](the-options-playbook.md)) | Brian Overby | Beginner | One page per strategy: setup, max gain/loss, breakeven, when to use it | [Calls & Puts](../../12-options/01-calls-and-puts.md), [Directional Strategies](../../12-options/07-directional-strategies.md) |
| 2 | *Options Made Easy* ([notes](options-made-easy.md)) | Guy Cohen | Beginner | Plain-language mechanics and risk profiles | [Calls & Puts](../../12-options/01-calls-and-puts.md) |
| 3 | *The Bible of Options Strategies* ([notes](the-bible-of-options-strategies.md)) | Guy Cohen | Beginner–Intermediate | A reference catalogue of ~60 strategies grouped by market view | [Income & Neutral Strategies](../../12-options/08-income-and-neutral-strategies.md) |
| 4 | *Trading Options Greeks* ([notes](trading-options-greeks.md)) | Dan Passarelli | Intermediate | Managing a position by its Delta, Gamma, Theta and Vega instead of by its expiry chart | [Delta & Gamma](../../12-options/03-delta-and-gamma.md), [Theta & Vega](../../12-options/04-theta-and-vega.md) |
| 5 | *The Complete Guide to Option Strategies* ([notes](the-complete-guide-to-option-strategies.md)) | Michael Mullaney | Intermediate | How each strategy's Greeks evolve through time and price changes | [Volatility Strategies](../../12-options/09-volatility-strategies.md) |
| 6 | *Options as a Strategic Investment* ([notes](options-as-a-strategic-investment.md)) | Lawrence G. McMillan | Intermediate–Advanced | The encyclopaedic reference: covered writing, spreads, hedging, follow-up actions and adjustments | [Hedging Strategies](../../12-options/10-hedging-strategies.md), [Assignment & Expiration](../../12-options/11-assignment-and-expiration.md) |
| 7 | *Option Volatility and Pricing* ([notes](option-volatility-and-pricing.md)) | Sheldon Natenberg | Advanced | Pricing models, implied vs realised volatility, and how market makers think about volatility spreads | [Option Pricing](../../12-options/02-option-pricing.md), [Implied vs Historical Volatility](../../12-options/05-implied-vs-historical-volatility.md), [Skew & Surface](../../12-options/06-volatility-skew-and-surface.md) |
| 8 | *Volatility Trading* | Euan Sinclair | Advanced | Measuring an edge in volatility, sizing it, and forecasting realised volatility | [Volatility Strategies](../../12-options/09-volatility-strategies.md) |

## How to use this list

- **If you trade directional spreads:** read books 1, 4 and 6. Overby gives you the shapes, Passarelli explains why a correct directional call can still lose to Theta or a drop in implied volatility, and McMillan shows how to adjust the position.
- **If you sell premium:** read books 3, 4 and 7. Natenberg is the book that explains why short-premium P&L depends on implied volatility being above realised volatility, not on the direction of the market.
- **If you are preparing for a derivatives desk interview:** books 7 and 8 match what interviewers ask: put-call parity, Greeks scenarios, and how to tell whether volatility is cheap or expensive.

Only books 1 and 4 have chapter-by-chapter notes in this handbook. The others are listed for reference.

See also: [Book Notes index](../README.md) · [Options module](../../12-options/README.md)
