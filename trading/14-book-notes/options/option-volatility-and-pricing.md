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

This is the definitive guide to understanding how options are priced and how volatility affects those prices. It is a cornerstone text for professional traders, market makers, and institutional investors.

## Key Theoretical Foundations

### 1. The Nature of Risk
Natenberg defines risk not just as "losing money," but as the uncertainty of future outcomes. Options are the primary tool for quantifying and trading this uncertainty.

### 2. The Black-Scholes Framework
The book provides a rigorous walkthrough of the Black-Scholes model, explaining the five key inputs:
- **Underlying Price**
- **Exercise (Strike) Price**
- **Time to Expiration**
- **Interest Rates**
- **Volatility** (The only unknown and the most important variable).

### 3. The "Greeks" in Detail
Natenberg provides the most thorough explanation of the Greeks available in literature:
- **Delta:** The "Hedge Ratio"—how many shares of stock you need to offset the option's risk.
- **Gamma:** The "Curvature"—how the Delta changes as the stock moves.
- **Theta:** The "Rental Fee"—the daily cost of owning the option.
- **Vega:** The "Volatility Risk"—how much you stand to gain or lose from a 1% change in IV.

## Advanced Volatility Concepts

### 1. The Volatility Surface
Understanding that volatility is not a single number, but a "surface" that varies across strike prices (Skew) and time (Term Structure).
- **Smiles and Skews:** Why out-of-the-money puts often trade at higher IVs than out-of-the-money calls (fear vs. greed).

### 2. Volatility Arbitrage
The core strategy of many hedge funds—identifying when the market's implied volatility is significantly different from what the trader believes the actual future volatility will be.

## Practical Trading Applications
- **Spreads and Combinations:** How to build positions that isolate specific Greeks (e.g., a "Vega positive" but "Delta neutral" trade).
- **The Market Maker's Edge:** How professionals manage large portfolios of options by focusing on their net Greek exposure rather than individual trades.

## Probability, Models and Strategy (from the strategies edition)

This book is widely considered one of the most important texts on the theory of option pricing and volatility. It is essential for traders who want to understand the "Greeks" and how professional market makers approach the market.

### Core Concepts

#### 1. Probability and the Normal Distribution
Natenberg starts with the basics of probability, explaining how option prices are essentially a reflection of the market's expectation of the probability of future price movements.

#### 2. Option Pricing Models
- **Black-Scholes Model:** The foundation of modern option pricing.
- **Binomial Model:** A more intuitive, step-by-step approach to pricing.
- Natenberg emphasizes that models are just tools—they provide a "theoretical value," but the market price is determined by supply and demand.

#### 3. The Greeks: Measuring Risk
The "Greeks" are the most critical part of the book for active traders:
- **Delta:** Sensitivity to the underlying asset's price change.
- **Gamma:** Sensitivity of Delta to the underlying asset's price change.
- **Theta:** Sensitivity to the passage of time (time decay).
- **Vega:** Sensitivity to changes in implied volatility.
- **Rho:** Sensitivity to changes in interest rates.

#### 4. Understanding Volatility
This is the heart of the book.
- **Historical Volatility:** How much the stock has moved in the past.
- **Implied Volatility (IV):** What the market expects the stock to move in the future, as "implied" by the current option price.
- **Volatility Skew:** The fact that different strikes often have different implied volatilities.
- **Term Structure:** How implied volatility differs across different expiration dates.

#### 5. Strategies and Risk Management
Natenberg doesn't just list strategies; he explains them through the lens of the Greeks.
- **Delta Neutral Trading:** Strategies like straddles and strangles where you are betting on volatility rather than price direction.
- **Spreads:** Using combinations of options to offset certain Greeks (e.g., a vertical spread reduces Vega and Theta risk compared to buying a single option).

### Professional Perspectives
- **The Role of the Market Maker:** How professionals manage their "book" of options to remain delta neutral and profit from the "bid-ask spread" and "volatility edge."
- **Arbitrage:** Identifying and profiting from pricing discrepancies.


## Conclusion
If you want to understand the *why* behind option prices, this is the book. It transforms options from simple directional bets into a sophisticated language for trading risk and volatility.
