---
module: "Trading / Fundamental Analysis"
topic: "Earnings Season Playbook"
subtopic: "Expectations and whisper numbers, straddle-implied move, IV crush, beat-and-raise reactions, guidance, post-earnings drift"
prerequisites: ["15-earnings-quality.md"]
difficulty: "intermediate"
tags: ["earnings", "implied-move", "iv-crush", "guidance", "pead", "whisper-number", "consensus"]
status: "unread"
---

# Earnings Season Playbook

```mermaid
flowchart LR
    P["Pre-earnings (consensus, whisper, implied move)"] --> R["Release (EPS, revenue, guidance)"]
    R --> C["Call (tone, Q&A)"]
    C --> X["Reaction (day 1)"]
    X --> D["Drift (PEAD, 30-90 days)"]
```

## 1. The Problem & Intuition

Four times a year every listed company reports results against expectations, and single stocks can move 5 to 20% or more in one session. The surprise is that good results often produce falling prices and mediocre results produce rallies. The reason is that the price before the report already contains a forecast; the move reflects the gap between what was delivered and what was priced, and guidance about the future usually matters more than the quarter just ended. A trader or investor who reads only the headline EPS compared with consensus misses almost all of the information that moves the stock.

Options add a second layer. The options market publishes its own estimate of the size of the move through the price of the at-the-money straddle, and it inflates implied volatility into the event and collapses it afterward. Someone who buys options for the announcement can be right on direction and still lose money. The playbook below covers what to prepare, how to read the release and call, why reactions are asymmetric, how drift continues after day one, and how to handle the volatility crush.

## 2. First-Principles Mechanics

**Calendar.** For US companies, Q1 (January to March) reports in April and May, Q2 in July and August, Q3 in October and November, and Q4 in January and February of the following year. Large caps report within 2 to 4 weeks of quarter end; smaller companies may take 5 to 6 weeks. Dates come from Earnings Whispers, EDGAR, investor relations pages or Bloomberg; set reminders 2 to 3 weeks ahead for important positions. On the day: the release (press release, usually pre-market around 6 to 7 AM or after the close around 4 to 5 PM) carries headline EPS, revenue and guidance and drives most of the move; the call follows, lasting 30 to 60 minutes with prepared remarks and analyst Q&A; the 10-Q is filed within 40 days of quarter end with full statements and footnotes.

**Consensus versus whisper.** Published consensus (Bloomberg, FactSet, Yahoo Finance) is the official estimate. The whisper number is the unspoken buy-side expectation and can be higher. If consensus EPS is \$1.00 and the whisper is \$1.10, a \$1.05 print is a beat versus consensus but feels like a miss. Estimate the whisper from the direction of estimate revisions in the 2 to 4 weeks before the report, and from the beat history: a company that beats by 5% every quarter has a beat priced in, so a 2% beat can disappoint. Revenue beats are generally better received than pure EPS beats, which can come from buybacks or tax changes; a revenue miss with an EPS beat is usually punished.

**Implied move.** The options market's expected move is approximately the ATM straddle price divided by the stock price. A \$100 stock with an ATM straddle at \$8 implies about 8%. For a normal distribution, the straddle price equals the expected absolute move (about 0.8 of one standard deviation), so a one-standard-deviation move is roughly 1.25 times the straddle-implied figure. Compare it to the average actual post-earnings move over the last 4 to 8 quarters: a historical average of 5% against 10% implied suggests overpriced volatility favoring premium selling; a historical 12% against 8% implied suggests buying premium. The mechanics of why implied volatility rises into events and falls after are in [Implied vs Historical Volatility](../12-options/05-implied-vs-historical-volatility.md); implied volatility typically rises 30 to 100% or more above normal in the week before earnings and collapses immediately afterward (the IV crush).

**Reading the release.** Check headline EPS, revenue (organic versus total) and gross margin versus consensus, then guidance: raised, maintained or lowered; whether a raise is large enough relative to what was priced; and whether full-year and next-quarter guidance diverge. The four combinations:

| Outcome | Reading | Typical reaction |
|---|---|---|
| Beat and raise | Momentum and management confidence | Largest sustained move up |
| Beat, guidance maintained | Market hoped for a raise; beat may be one-time or guidance conservative | Mixed |
| In line, raised | Confidence without dependence on a big current beat | Often well received if the raise is meaningful |
| Miss and lower | Deteriorating conditions | Sharp sell-off; question is whether guidance fully resets expectations |

**Call signals.**

| Positive | Negative |
|---|---|
| Specific, quantified commentary on demand | Vague language such as "cautious but optimistic" |
| Unprompted disclosure of good news | Problems buried in prepared remarks |
| Guidance raised by more than the quarterly beat | Raise equals the beat exactly, so no real raise |
| Clear, confident answers in Q&A | Short, evasive answers |
| Buybacks at current levels | Insiders selling into the report |
| New products or customers with specifics | Strategic reviews (often distress) |

Also note analysts repeating the same concern across questions (a known problem), a key metric management stops quantifying (hiding deterioration), and whether leaders make excuses or take accountability. The prepared remarks are scripted; the Q&A is where information surfaces.

**Asymmetric reactions.** Loss aversion means miss-and-lower stocks often fall more than the change in value justifies, while beat-and-raise stocks rise at once and may give part back. Stocks that rallied into the report often sell off on a beat (sell the news) because the good news was priced. Conversely, a strong-moat company with a minor miss (a supply delay, one weak region) often oversells, and the opportunity belongs to investors who know whether value has actually changed.

**Post-earnings announcement drift (PEAD).** Documented by Ball and Brown (1968), stocks with positive surprises tend to keep drifting up over the next 30 to 90 days and negative surprises keep drifting down. Reasons: limited attention, slow model updates at institutions, investors waiting for confirmation, and slow analyst revisions. The drift is largest in the extreme surprise deciles. It is smaller in liquid, heavily covered large caps, has diminished as algorithms exploit it, and follows the direction of the surprise only about 60 to 65% of the time, so it is not a standalone trade.

## 3. Worked Numerical / Trace Example

**Implied versus historical move.** A \$100 stock has a straddle at \$8, so implied move is 8%. Last eight quarters average actual absolute moves: 5.0%. The market is paying 8% for a 5% average realization, a premium of 3 points (60% above history). A short premium structure has a statistical edge, but the tail is the risk: a 15% move on a short straddle at \$8 loses 15 - 8 = \$7 per share.

**IV crush on a long option.** Assume 30 days to expiry, pre-earnings IV of 60% and a 100 strike on a \$100 stock, zero rates (Black-Scholes):

1. ATM call: \$6.85. ATM straddle: \$13.71, an implied move of 13.7%.
2. Earnings come out and the stock rises 5% to \$105. IV falls to 30%, 29 days remain.
3. The call is now worth \$6.52, a loss of \$0.34 despite a 5% move in the right direction.
4. A long straddle bought at \$13.71 is worth \$8.03 at \$105 (and \$7.75 at \$95), a loss of about \$5.68 or 41%. It needs a move of roughly 13.7% to break even.

**Debit spread.** Buy the \$100 call for \$4 or the \$100/\$110 call spread for \$2.50. The spread has 37.5% less premium at risk, and both legs lose value in the crush, so the net hit is smaller; the cost is capped upside at \$110.

**Beat versus bar.** Consensus \$1.00, whisper \$1.10, actual \$1.05: beat of 5% versus consensus but a 4.5% miss versus the whisper (1.05 / 1.10 - 1 = -4.5%). Guidance raise of \$0.02 versus a quarterly beat of \$0.05 reads as a weak raise.

## 4. Minimal Code / Config / Execution Pattern

```python
from math import erf, exp, log, sqrt


def norm_cdf(x: float) -> float:
    return 0.5 * (1 + erf(x / sqrt(2)))


def bs_call(s: float, k: float, t: float, vol: float, r: float = 0.0) -> float:
    d1 = (log(s / k) + (r + vol * vol / 2) * t) / (vol * sqrt(t))
    d2 = d1 - vol * sqrt(t)
    return s * norm_cdf(d1) - k * norm_cdf(d2)


def bs_put(s: float, k: float, t: float, vol: float, r: float = 0.0) -> float:
    return bs_call(s, k, t, vol, r) - s + k * exp(-r * t)


def implied_move(straddle: float, spot: float) -> float:
    return straddle / spot


def crush_pnl(spot_after: float, k: float, days_left: int, iv_after: float, premium: float) -> float:
    return bs_call(spot_after, k, days_left / 365, iv_after) - premium


def surprise_vs_bar(actual: float, bar: float) -> float:
    return actual / bar - 1


if __name__ == "__main__":
    t = 30 / 365
    call0 = bs_call(100, 100, t, 0.60)
    straddle0 = call0 + bs_put(100, 100, t, 0.60)
    print(round(call0, 2), round(straddle0, 2), round(implied_move(straddle0, 100), 3))
    print(round(crush_pnl(105, 100, 29, 0.30, call0), 2))
    print(round(surprise_vs_bar(1.05, 1.10), 3))
```

## 5. Failure Modes, Tradeoffs & Reality

| Failure Mode | Symptom | Root Cause | Fix |
|---|---|---|---|
| Beat but stock falls | Positive headline, negative reaction | Whisper above consensus, stock ran into the print, weak guidance | Compare to the bar and guidance, not to consensus alone |
| Long options lose on correct direction | Stock moves 5%, option barely changes or loses | IV crush exceeds directional gain | Use debit spreads, or require expected move above the implied move |
| Short premium blow-up | One large gap wipes out many small wins | Tail beyond the implied move | Defined-risk structures; size so max loss is known |
| Trading the first print | Entry at the open after gap, then reversal | Release reaction differs from call reaction | Wait for the call and Q&A before judging |
| Ignoring quality of beat | Chasing EPS beats from buybacks or tax | Low-quality surprise | Check revenue, margins and cash flow (see earnings quality) |
| Assuming PEAD always works | Holding after a surprise and losing | Drift matches only 60-65% of the time, weaker in large caps | Treat as a modest tilt, size small |

**What breaks first in practice:** the assumption that being right on direction is enough. The implied move, the guidance bar and the volatility crush all sit between the thesis and the P&L, and the first loss typically comes from paying elevated implied volatility for a move smaller than the market already priced.

## 6. Interview Angles

### [Easy] A company beats consensus EPS and the stock falls 6%. Why?

The price reflects expectations, not consensus alone: the whisper may have been higher, the stock may have run up (sell the news), revenue or margins may have been weak, or guidance may have been inadequate. Guidance often drives the reaction more than the quarter.

**Cross-questions to expect:** How do you estimate the whisper? What role does revenue quality play?

**Trap:** Concluding the market is irrational instead of identifying the bar.

### [Medium] A \$100 stock has an ATM straddle at \$8 and averages 5% post-earnings moves. What do you do?

Implied move is 8% versus a 5% history, suggesting overpriced volatility. I would favor selling premium in a defined-risk form (iron condor or butterfly) rather than a naked straddle, because the tail can reach 15%, which would cost \$7 per share on a short straddle. I would also check whether the current quarter has a catalyst that makes history unrepresentative.

**Cross-questions to expect:** Why use the last 4 to 8 quarters? What if the stock has gapped 20% before?

**Trap:** Selling naked premium because the average is below implied; the average hides the tail.

### [Hard] You expect a +5% move on earnings. Pre-earnings IV is 60%, the ATM call costs \$6.85, post-report IV is 30%. Is the long call a good trade?

No. After a +5% move and IV falling to 30% with 29 days left, the call is worth about \$6.52, a \$0.34 loss despite being right on direction. The call is priced for a roughly 13.7% straddle-implied move. A debit spread such as \$100/\$110 reduces the premium and the crush exposure, or I would look for a position that benefits from direction without paying for volatility, such as entering earlier or using shares. A long option only makes sense if I expect a move well above the implied one.

**Cross-questions to expect:** What changes if IV is 40% pre-earnings? How would you hedge vega?

**Trap:** Treating a correct directional call as sufficient for a profitable option trade.

## 7. Takeaways & Connections

- The price moves on surprise relative to the bar (consensus and whisper) and on guidance, not on the headline beat.
- Implied move is roughly the ATM straddle divided by price; compare it to 4 to 8 quarters of realized moves.
- Beat-and-raise and miss-and-lower are the strong outcomes; maintained guidance after a beat is mixed.
- IV crush can turn a correct directional option trade into a loss; use spreads or require a move beyond the implied.
- PEAD gives a modest drift after extreme surprises, weaker in large caps; do not assume the whole move is on day one.
- Use this checklist: before (date, consensus, key metric, implied move, sentiment), during (release, guidance, call), after (revisions, drift, thesis update).

**Connections:** [Implied vs Historical Volatility](../12-options/05-implied-vs-historical-volatility.md), [Theta and Vega](../12-options/04-theta-and-vega.md), [Volatility Strategies](../12-options/09-volatility-strategies.md), [Options with Fundamental Analysis](../12-options/13-options-with-fundamental-analysis.md), [Earnings Quality](15-earnings-quality.md), [Position Sizing](../08-risk-management/01-position-sizing-and-risk-per-trade.md).
