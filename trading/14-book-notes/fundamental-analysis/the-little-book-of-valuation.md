---
module: "Trading / Book Notes"
topic: "The Little Book of Valuation"
subtopic: "Fundamental Analysis — valuing businesses by life stage (Aswath Damodaran)"
prerequisites: []
difficulty: "intermediate"
tags: ["book-notes", "valuation", "dcf", "relative-valuation"]
status: "unread"
---

# The Little Book of Valuation

Most people who buy stocks know the price of everything and, in Oscar Wilde's phrase about the cynic, the value of nothing. Aswath Damodaran's short book is a toolkit for closing that gap. It assumes you can read a financial statement and tells you how to turn one into a defensible number you can hold up against the quote on the screen.

The idea to walk away with: **value comes from cash flows, growth and risk, and the right way to estimate each of them depends on where the company is in its life.** A start-up, a fast grower, a mature giant, a decliner, a bank and a miner all get valued with the same logic, but you stress different inputs for each.

## The core argument

An investor should not pay more for an asset than it is worth, so you need a view on worth. Damodaran rejects the "value is whatever the next buyer pays" position. That is musical chairs: if your only justification is that someone will pay more later, you are left holding an overvalued asset when the music stops. Financial assets are bought for the cash flows they produce, and a property with long-term tenants and high rent is worth more than a speculative one with low, uncertain income for exactly that reason.

There are two ways to put a number on it.

| Approach | What it asks | Strength | Weakness |
|---|---|---|---|
| Intrinsic (DCF) | What are the cash flows, how fast will they grow, how risky are they? | Shows what actually drives value | Many inputs; easy to be precisely wrong |
| Relative | How does the market price similar assets? | Fast, needs little information, matches current mood | Inherits the market's errors if the whole peer group is mispriced |

His practical advice is to buy stocks that look undervalued on both bases. He also asks you to accept being wrong: success comes from being wrong less often than everyone else, not from being right every time. Uncertainty is not a reason to skip valuation; it is a reason to keep the model simple.

## The toolkit: time value, risk and statistics

Discounting translates future cash flows into today's money because people prefer to consume now, inflation erodes purchasing power, and future cash is uncertain. The formula is PV = CF / (1 + r)^t, where CF is the cash flow, r the discount rate and t the number of periods. The book classifies cash flows into five shapes: simple (one payment), annuities, growing annuities, perpetuities and growing perpetuities.

Risk enters through the discount rate. A risk premium compensates for uncertainty, and the book uses CAPM, which builds the rate from the risk-free rate, the asset's beta against the market and the expected market return. Beyond that you need the three statements (income statement for earnings, balance sheet for assets, liabilities and equity, cash flow statement for actual cash) and a little statistics: the median beats the mean when data is skewed, correlation runs from -1 to +1, and regression quantifies relationships such as inflation against interest rates.

## Intrinsic valuation: four inputs

Every discounted cash flow model rests on four inputs, whether you value the whole firm or just the equity.

1. **Cash flows from existing assets**, net of taxes and reinvestment needs.
2. **Expected growth** over an explicit forecast period, which must be realistic and sustainable, after which the firm moves to stable growth.
3. **Cost of financing**, meaning the cost of capital for the firm or the cost of equity for equity holders.
4. **Terminal value**, the worth of the business at the end of the forecast, usually a large share of the total.

The firm-versus-equity choice matters. In firm valuation you discount cash flows before debt payments at the overall cost of capital, then subtract debt to reach equity value. In equity valuation you discount cash flows after debt payments at the cost of equity. Dividends are the simplest cash flow measure, but because many companies return cash through buybacks, Damodaran suggests augmented dividends (dividends plus buybacks). The broader measure is free cash flow to equity (FCFE), the cash left after taxes, reinvestment and debt payments.

When your value disagrees with the price, there are three explanations: your cash flow, growth or risk inputs are wrong; your market risk premium is wrong; or the market really is mispriced. Even in the third case, the market may take a long time to agree with you.

## Relative valuation

Relative valuation has three steps: find comparable assets, standardise prices with a multiple, then adjust for differences. The multiples are P/E (equity value over net income), EV/EBITDA (operating asset value over operating cash flow), price-to-sales and price-to-book.

The book's illustration: Dell at 17 times earnings, Apple at 21 and Microsoft at 11. Which is the bargain? You cannot tell without controlling for growth (higher growth justifies a higher multiple), risk (higher risk justifies a lower one) and cash flow potential. Microsoft at 11 is cheap only if it is not also slower-growing or riskier than the others.

Four rules keep multiples honest:

- **Consistency**: numerator and denominator must refer to the same claim (equity price with equity earnings, enterprise value with operating earnings).
- **Distribution**: check whether the multiple is skewed across the sector.
- **Determinants**: know which fundamentals (growth, risk, payout) drive the multiple.
- **Comparison**: use genuinely comparable firms.

Relative and intrinsic can disagree. A stock can look overvalued on DCF and undervalued relative to peers if the peers are themselves overpriced.

## Valuing by life stage

The back half of the book is the most useful. The same four inputs get stressed differently at each stage.

| Stage | Where the value sits | Main difficulty | What the book suggests |
|---|---|---|---|
| Young growth (e.g. Groupon, which Google tried to buy for \$6 billion in 2010) | Almost entirely in the future | No history, losses, high failure risk, illiquid shares, VC claims ahead of common equity | Focus on revenue growth and scalability, project a target operating margin and the time to reach it, and estimate survival probability |
| Growth (e.g. Google) | Future investments | How long and how fast growth lasts; risk and cost of capital change as the firm scales | Model revenue scaling, normalise margins as the firm matures, and be careful with terminal value |
| Mature (e.g. Coca-Cola, Hormel, GE) | Existing investments | Growth near the economy's nominal rate; stable margins; excess cash; acquisition-led growth | Value existing assets, and look at leverage, capital structure and management changes (restructuring, spin-offs) as value levers |
| Declining | Existing assets, shrinking | Flat or falling revenue, shrinking or negative margins, excess capacity, returns below cost of capital, heavy debt | Assume stable decline, use liquidation value for severe cases, and weight survival, restructuring and bankruptcy outcomes |

On young companies, the book cites a study in which only 31% of companies founded in 1998 survived seven years. That is why survival probability is an explicit input rather than an afterthought. For growth companies, risk is the awkward one: revenue forecasts depend on market size and competition, and the discount rate has to reflect the chance that the competitive position erodes.

For declining firms the book describes two ways to make money. The **high-yield play** treats the shrinking company like a bond, collecting large dividends and buybacks as it runs off. The **turnaround play** bets on a recovery and needs solid assets and a credible path, such as debt restructuring or fresh capital.

## Special cases: banks, cyclicals and intangibles

**Financial service firms** (banks, insurers, investment banks, asset managers) break the standard framework. Their debt is deposits or premiums, so firm-level valuation is murky; reinvestment and working capital are hard to define; regulatory capital ratios (such as Tier 1) cap leverage; and assets are marked to market, so book value moves. Damodaran therefore values equity directly:

- **Dividend discount model**: discount expected dividends at the cost of equity. Growth depends on ROE and the payout (retention) ratio.
- **Excess return model**: value equals current book equity plus the present value of expected excess returns, where excess return is ROE minus cost of equity.
- **Relative**: P/B is central for banks and insurers, and rises with ROE and growth and falls with risk. P/E is also used.

Look for capital buffers above the regulatory minimum, transparent reporting, understood operating risk and high barriers to entry, which sustain high ROE.

**Cyclical and commodity companies** have earnings that swing with the economy or with prices they cannot control. Heavy fixed costs magnify small moves, and even well-run firms can hit distress in a bad stretch, so default risk belongs in the cost of capital. For commodity producers the resource is finite, which should cap terminal growth. P/E multiples are unreliable because earnings are volatile. Strategy-wise, commodity investors lean on price forecasts and favour firms with undeveloped reserves and enough capital to survive low prices; cyclical investors either time the cycle or pick the sector's most efficient firms. The book also argues that undeveloped reserves behave like options that gain value when prices are low, which a plain DCF can understate.

**Intangible-heavy firms** (technology, pharma, consumer brands) were about 14% of the S&P 500 in 2008, and more once pharma and consumer goods are added. Accounting expenses R&D, advertising and training instead of capitalising them, so earnings and capital expenditure are understated and book value is misleading. Heavy use of stock options in pay adds distortion, and these firms often avoid debt. The fix is to adjust the numbers, treating R&D and brand spending as investment, and then judge whether the firm earns high returns on that spending.

## Using it in practice

Start with the life stage; it tells you which input deserves your time. For a mature FMCG or IT company, spend it on margins, reinvestment and the discount rate. For a young listing, spend it on survival odds and the path to margin. For an Indian bank or NBFC, skip EV/EBITDA and work with P/B against ROE and an excess return or dividend model. Run both a DCF and a peer multiple, and only act when they agree or when you can explain the gap using the three reasons above. Always check how much of your DCF value is terminal value, because that is where optimism hides.

## Where it's weak or dated

- The book is a primer: it names the inputs but gives few worked numbers, so you will need the author's longer valuation texts or a spreadsheet to practise.
- Examples (Dell, Apple, Microsoft multiples; the 2008 S&P tech weight; Groupon in 2010) are old, so treat them as illustrations, not current data.
- The source note describes Chapter 9 twice with some overlap; the content here merges both without loss.
- The claim that buying stocks cheap on both measures raises your odds is asserted, not tested. Cheap on both can also mean cheap for a reason.
- CAPM is used as the default risk model without much discussion of its well-known empirical problems.

## Connections

- [Valuation ratios](../../11-fundamental-analysis/06-valuation-ratios.md)
- [DCF valuation](../../11-fundamental-analysis/07-dcf-valuation.md)
- [Relative valuation](../../11-fundamental-analysis/08-relative-valuation.md)
- [Margin of safety](../../11-fundamental-analysis/09-margin-of-safety.md)
