---
module: "Trading / Fundamental Analysis"
topic: "DCF Valuation"
subtopic: "FCFF projection, WACC and CAPM, Gordon and exit-multiple terminal value, EV to equity bridge, sensitivity, scenarios, reinvestment"
prerequisites: ["06-valuation-ratios.md"]
difficulty: "advanced"
tags: ["fundamental-analysis", "dcf", "wacc", "terminal-value", "fcff", "sensitivity-analysis", "intrinsic-value"]
status: "unread"
---

# DCF Valuation

```mermaid
flowchart LR
    A["Forecast revenue, margin, CapEx, NWC"] --> B["FCFF per year"]
    B --> C["Discount at WACC"]
    D["Terminal value (Gordon or exit multiple)"] --> C
    C --> E["Enterprise value"]
    E --> F["Minus net debt = equity value"]
    F --> G["Divide by diluted shares = value per share"]
```

## 1. The Problem & Intuition

Multiples tell you what the market pays relative to peers, but peers may all be mispriced. If every software stock trades at 25x earnings in a bubble, a comparison with peers says "fair" while the whole sector is expensive. To anchor on something outside the market's mood, you value a business the way an owner would: by the cash it will hand back over its life, discounted for time and risk.

That is the discounted cash flow model. It is the most theoretically rigorous method and the most assumption-sensitive. The danger is false precision: a spreadsheet that outputs 19.87 per share looks authoritative while resting on a growth path, a margin and a discount rate that are each guesses. The discipline is therefore to build the model so that its assumptions are visible, to see how much of the value sits in the terminal value, and to report a range rather than a point. This lesson values Acme Tools from the cash-flow base built in the [cash flow statement](03-cash-flow-statement.md) and compares the result with the market multiples in [Valuation Ratios](06-valuation-ratios.md).

## 2. First-Principles Mechanics

The value of a business is the present value of the cash it can distribute:

`Value = Sum over t of FCF_t / (1 + WACC)^t + Terminal value / (1 + WACC)^n`

**Step 1: project FCFF (unlevered free cash flow)** over 5 to 10 years: `Revenue x Operating margin = EBIT; EBIT x (1 - tax) = NOPAT; NOPAT + D&A - CapEx - change in NWC = FCFF`. It is cash to all capital providers, before financing flows, which is why you discount it at the blended WACC and then subtract net debt. Inputs to estimate:

| Input | How to estimate |
|---|---|
| Revenue growth | History, industry growth, share trends, guidance; fade toward GDP |
| Operating margin | History and trajectory; normalize cyclical highs and lows |
| Tax rate | Normalized effective rate; adjust for loss carryforwards |
| D&A | Percent of revenue or of gross PP&E |
| CapEx | Maintenance as percent of revenue plus growth CapEx |
| Working capital | DSO, DIO, DPO against revenue growth (incremental NWC as percent of change in revenue) |

**Step 2: terminal value.** Beyond the explicit horizon the business keeps producing cash. TV usually carries 60 to 80% of total value, which is its importance and its danger. Two methods:

- Gordon growth: `TV = FCF_n x (1 + g) / (WACC - g)`. The growth rate g must be conservative, typically 2 to 3% for a US company (about nominal GDP); a perpetual 5% implies the firm eventually outgrows the economy.
- Exit multiple: `TV = EBITDA_n x multiple`, using what mature peers trade at. It is market-grounded but circular, because you use market multiples to justify a valuation based on the market.

Use both and compare: a large gap means one assumption is inconsistent. Convert the Gordon TV into an implied EV/EBITDA multiple to check it against today's multiples.

**Step 3: WACC.** `WACC = (E/V) x Re + (D/V) x Rd x (1 - t)`, with weights at market values (or a target structure). Cost of equity from CAPM: `Re = Risk-free + Beta x Equity risk premium`. Typical inputs: risk-free equals the 10-year government yield (about 4 to 5% in 2024 to 2025), ERP 4 to 6% (about 5%), and beta 0.5 to 2.0 for most stocks. Nuances: use the target capital structure if current leverage is temporary; add a small-company premium of 1 to 3% for illiquid small caps; distressed or highly uncertain firms may warrant 12 to 15% or more; beta is estimated with noise, so treat WACC as a range.

**Step 4: bridge to equity.** `EV = PV(FCFF) + PV(TV)`; `Equity value = EV - Net debt + Non-operating assets`; `Value per share = Equity value / Diluted shares` (include dilution from options and SBC).

**Step 5: sensitivity and scenarios.** Because value is so sensitive, build a table of value against WACC and terminal growth, and a bull, base and bear scenario weighted by probability. If the stock looks cheap across most of the table it is robustly cheap; if only in a corner, the margin of safety is thin (see [Margin of Safety](09-margin-of-safety.md)).

**Reinvestment discipline.** Growth is not free: `Reinvestment rate = (CapEx - D&A + change in NWC) / NOPAT`, and steady-state growth equals reinvestment rate x ROIC. A company growing 10% while reinvesting 80% of NOPAT leaves less FCF than one growing 6% and reinvesting 40%. A 2-point difference in long-run growth can change value by 30 to 50%, and a 1-point change in WACC typically moves value by 15 to 25%.

## 3. Worked Numerical / Trace Example

Acme assumptions (USD millions): FY2025 revenue 1,000; growth 10%, 9%, 8%, 7%, 6% over five years; EBIT margin held at 20%; tax 25%; D&A 5% of revenue; CapEx 8% of revenue; incremental NWC 20% of the change in revenue (FY2025 actual: 20 on a revenue change of 100); terminal growth 3%; net debt 150; 100M shares.

WACC: Re = 4.5% + 1.2 x 5.0% = 10.5%. Pre-tax cost of debt 7% (interest 20 on about 300 of average debt is 6.7%), after tax 7% x 0.75 = 5.25%. With a target structure of 80% equity and 20% debt: WACC = 0.80 x 10.5% + 0.20 x 5.25% = 8.40% + 1.05% = 9.45%. (Current market weights are 2,160 equity and 270 debt, 88.9% and 11.1%, which would give 9.9%; the sensitivity table covers that.)

Projected cash flows:

| Year | Revenue | EBIT | NOPAT | D&A | CapEx | Change in NWC | FCFF | PV at 9.45% |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| 1 | 1,100.0 | 220.0 | 165.0 | 55.0 | (88.0) | (20.0) | 112.0 | 102.3 |
| 2 | 1,199.0 | 239.8 | 179.9 | 60.0 | (95.9) | (19.8) | 124.1 | 103.6 |
| 3 | 1,294.9 | 259.0 | 194.2 | 64.7 | (103.6) | (19.2) | 136.2 | 103.9 |
| 4 | 1,385.6 | 277.1 | 207.8 | 69.3 | (110.8) | (18.1) | 148.1 | 103.2 |
| 5 | 1,468.7 | 293.7 | 220.3 | 73.4 | (117.5) | (16.6) | 159.6 | 101.6 |

Year 1 check: 165.0 + 55.0 - 88.0 - 20.0 = 112.0; discounted 112.0 / 1.0945 = 102.3. Sum of PV of FCFF = 514.6.

Terminal value: TV = 159.6 x 1.03 / (0.0945 - 0.03) = 164.4 / 0.0645 = 2,548.9. PV(TV) = 2,548.9 / 1.0945^5 = 2,548.9 / 1.5707 = 1,622.8. Enterprise value = 514.6 + 1,622.8 = 2,137.5, so terminal value is 1,622.8 / 2,137.5 = 75.9% of EV, inside the 60 to 80% typical range but a reminder of where the risk sits. Equity value = 2,137.5 - 150 = 1,987.5, or 19.87 per share against a 21.60 market price: the stock trades 8.7% above this base-case value.

Cross-check of terminal value: Gordon TV of 2,548.9 over year-5 EBITDA of 367.2 is an implied exit multiple of 6.9x, well below today's 9.24x. Using 9.24x instead gives TV 3,392.7 and 25.25 per share; using 7.0x gives 20.01. The gap between 19.87 and 25.25 is the market assuming Acme keeps today's multiple while the model fades it as growth slows to 3%.

Reinvestment check: year-5 reinvestment rate = (117.5 - 73.4 + 16.6) / 220.3 = 27.6%. For terminal growth of 3% at an ROIC of 18% (see [Profitability Ratios](04-profitability-ratios.md)), steady-state reinvestment need is only 3 / 18 = 16.7%. Normalizing the terminal FCF to NOPAT x 1.03 x (1 - 16.7%) = 189.1 lifts TV to 2,931.7 and value to 22.31 per share, above the price. The base case is conservative because it carries growth-phase reinvestment into perpetuity; deciding which terminal reinvestment you believe is the real analytic decision.

Sensitivity (value per share):

| WACC \ g | 2.0% | 2.5% | 3.0% | 3.5% | 4.0% |
|---|---:|---:|---:|---:|---:|
| 8.45% | 20.6 | 22.1 | 23.9 | 26.0 | 28.7 |
| 8.95% | 19.0 | 20.2 | 21.7 | 23.5 | 25.6 |
| 9.45% | 17.6 | 18.6 | 19.9 | 21.3 | 23.0 |
| 9.95% | 16.3 | 17.2 | 18.3 | 19.5 | 20.9 |
| 10.45% | 15.2 | 16.0 | 16.9 | 18.0 | 19.2 |

A 1-point lower WACC raises value 20.2%; a 1-point higher WACC cuts it 14.8%, asymmetric because discounting is convex. The 21.60 price is only reached with WACC of 8.95% and g of 3.0%, or 9.45% with g of 3.5%: the market is underwriting the optimistic side.

Scenarios: Bull (growth 13% fading to 9%, margin 22%, g 3.5%, WACC 9.45%) gives 26.72. Bear (growth 7% fading to 3%, margin 18%, g 2.0%, WACC 10.45%) gives 11.98. With weights of 25/50/25 the probability-weighted value is 0.25 x 26.72 + 0.50 x 19.87 + 0.25 x 11.98 = 19.61, about 9% under the market price. Asking for a 20% margin of safety on the base value gives a purchase price near 19.87 x 0.80 = 15.90.

## 4. Minimal Code / Config / Execution Pattern

```python
def dcf(rev0=1000.0, growth=(0.10, 0.09, 0.08, 0.07, 0.06), margin=0.20,
        tax=0.25, da=0.05, capex=0.08, nwc=0.20, wacc=0.0945, g=0.03,
        net_debt=150.0, shares=100.0):
    prev, pv, fcf = rev0, 0.0, 0.0
    for t, gr in enumerate(growth, start=1):
        rev = prev * (1 + gr)
        nopat = rev * margin * (1 - tax)
        fcf = nopat + rev * da - rev * capex - nwc * (rev - prev)
        pv += fcf / (1 + wacc) ** t
        prev = rev
    n = len(growth)
    tv = fcf * (1 + g) / (wacc - g)
    pv_tv = tv / (1 + wacc) ** n
    ev = pv + pv_tv
    return {"ev": ev, "tv_share": pv_tv / ev, "per_share": (ev - net_debt) / shares}


base = dcf()
print(f"EV {base['ev']:.1f}, TV share {base['tv_share']:.1%}, per share {base['per_share']:.2f}")
for w in (0.0845, 0.0945, 0.1045):
    row = [dcf(wacc=w, g=gg)["per_share"] for gg in (0.02, 0.03, 0.04)]
    print(f"WACC {w:.2%}: " + "  ".join(f"{v:5.1f}" for v in row))
assert round(base["per_share"], 2) == 19.87 and 0.75 < base["tv_share"] < 0.77
```

## 5. Failure Modes, Tradeoffs & Reality

| Failure Mode | Symptom | Root Cause | Fix |
|---|---|---|---|
| Perpetually high growth | 10% growth for 10+ years, huge value | Ignores competition and mean reversion | Fade growth to GDP; check TAM and share |
| Margin permanence | Peak margin held forever | Moat assumed without evidence | Mean-revert margins unless ROIC persistence is proven (see [Economic Moat](10-economic-moat.md)) |
| Too-low WACC | Value jumps when rates fall | Using spot risk-free with unchanged ERP and beta | Use a range; stress WACC up 1 to 2 points |
| Terminal value dominance | TV above 80% of EV | Short explicit horizon or high g | Lengthen horizon; cross-check implied exit multiple and g vs ROIC |
| Missing reinvestment | Growth with no CapEx or NWC | FCF not tied to growth | Keep growth = reinvestment x ROIC consistent |
| Ignoring dilution | Per-share value ignores SBC and options | Using basic shares | Use diluted shares; treat SBC as a cost |
| Circular exit multiple | DCF reproduces market price | Multiple taken from peak-cycle peers | Use mid-cycle multiple; show Gordon-implied multiple |
| Single-point answer | One value printed to the cent | No sensitivity table | Report a range and a probability-weighted value |

**What breaks first in practice:** the terminal value and the discount rate. Together they carry over three quarters of the value in the Acme case, and both are nearly unobservable. Adjusting WACC by a point or terminal reinvestment by a few percent swings the answer by more than most of the operating forecast does.

## 6. Interview Angles

### [Easy] Why do we discount at WACC for FCFF but subtract net debt afterward?

FCFF is cash available to both lenders and shareholders before financing, so it is discounted at the blended cost of all capital, giving enterprise value. Lenders have a claim on part of that, so subtract net debt (and add non-operating assets) to reach equity value, then divide by diluted shares.

**Cross-questions to expect:** When would you use FCFE and cost of equity instead? How do leases change net debt?

**Trap:** Discounting FCFF at the cost of equity, or subtracting debt twice.

### [Medium] Your DCF says 19.87 and the market says 21.60. A colleague says your terminal growth is too low. How do you respond?

Show the sensitivity table: at g = 3.5% the value is 21.3, close to the price, so the debate is about one assumption. Then test internal consistency. Terminal growth of 3% with an ROIC of 18% needs reinvestment of only 16.7% of NOPAT, but the year-5 cash flow carries 27.6%, which understates terminal FCF; normalizing it gives 22.31. So the conclusion depends on whether you accept growth-phase reinvestment continuing forever. Report the range 17 to 23 rather than defending a point.

**Cross-questions to expect:** What would justify 3.5% in perpetuity? What does the implied exit multiple of 6.9x tell you?

**Trap:** Raising g to match the price instead of identifying which assumption the market is paying for.

### [Hard] In Acme's base case TV is 75.9% of EV. A PM asks how to make the valuation less dependent on it.

Lengthen the explicit horizon until growth has faded to the terminal rate (a 10-year fade rather than 5 puts more value in modeled cash flows), cross-check against an exit multiple and the Gordon-implied multiple (6.9x versus 9.24x today), and use the value-driver formula `TV = NOPAT x (1 - g / ROIC) / (WACC - g)` so that growth and reinvestment are linked. Then present a scenario-weighted value (19.61 here) rather than the base. Even with a longer horizon a large share of value still sits in the terminal period for a growing firm: you cannot remove the dependence, only make its inputs explicit.

**Cross-questions to expect:** How does the TV share change if WACC drops to 8.45%? What if ROIC is assumed to fade to WACC in terminal?

**Trap:** Assuming a longer forecast makes the DCF accurate, when it only moves the guessing earlier.

## 7. Takeaways & Connections

- Value is the present value of FCFF discounted at WACC plus a discounted terminal value, less net debt, divided by diluted shares.
- Terminal value is 60 to 80% of the answer; test it with the implied exit multiple and with reinvestment consistent with growth and ROIC.
- WACC is a range, not a point: CAPM cost of equity, after-tax cost of debt, target weights.
- Always show a sensitivity table (WACC against g) and scenarios; the width of the range is the message.
- Growth is valuable only when ROIC exceeds WACC and the reinvestment needed is explicit.

**Connections:** FCFF comes from the [Cash Flow Statement](03-cash-flow-statement.md); multiples that cross-check the result are in [Valuation Ratios](06-valuation-ratios.md) and [Relative Valuation](08-relative-valuation.md); the buffer against model error is the [Margin of Safety](09-margin-of-safety.md); and how the cost of capital moves with the cycle is in [Macro Drivers](13-macro-drivers.md).
