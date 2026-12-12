---
module: "Trading / Book Notes"
topic: "Encyclopedia of Chart Patterns"
subtopic: "Pattern statistics, measure rules and trade tactics for about 70 chart patterns (Thomas N. Bulkowski)"
prerequisites: []
difficulty: "intermediate"
tags: ["book-notes", "chart-patterns", "pattern-statistics"]
status: "unread"
---

# Encyclopedia of Chart Patterns

Thomas Bulkowski's reference is the closest thing technical analysis has to a lab manual. Instead of drawing the ideal pattern and hoping, he scanned decades of price history, counted what happened after each pattern broke out, and published the averages, failure rates and ranks. Each pattern gets the same treatment: how to identify it, how it performed in bull and bear markets, how often it threw back to the breakout, whether the measure rule worked, and how to place the trade.

These notes compress about 70 chapters into one table per pattern family. Every row keeps the numbers from the source; the prose around them covers how to use them. Throughout, a failure means price moved less than 5% past the breakout before reversing (the book's breakeven failure rate), and rank is out of 39 patterns for upward breakouts and 36 for downward ones unless stated.

## The core argument

A pattern is only worth trading if you know its failure rate. Bulkowski's central claim is that most patterns are mediocre, a few are excellent, and you cannot tell which from the picture. Rounding bottoms, cups with handles, head-and-shoulders bottoms and big W double bottoms earn their reputation; island reversals, rising wedges in bull markets, scallops and Fibonacci reversal points do not, despite their popularity.

Four ideas recur in every chapter:

- **Breakout direction is not the pattern's name.** Triangles, rectangles and wedges break either way; the tradable event is the close beyond the trendline, ideally with volume.
- **Market regime changes the odds.** Nearly every pattern is reported separately for bull and bear markets.
- **Throwbacks and pullbacks are the norm.** In most patterns 60-70% of breakouts return to the breakout price within about 12 days to a month, which gives a second, cheaper entry but also kills breakout-chasing profits.
- **Busted patterns are trades too.** When a breakout fails and price runs the other way, the reversal is often stronger than a normal break (busted downward breaks from bull-market rectangle tops average +71%).

## How to trade chart patterns

Bulkowski's own style is bottom fishing and buying dips, and he prefers it to momentum chasing because the entry is cheaper and the stop closer. Simple version: buy confirmed bullish patterns (a double bottom closing above its middle peak), sell confirmed bearish ones, and always use stops because the move can be volatile between confirmation and target. Align the trade with the market and the industry group; a rising stock in a rising industry in a bull market is a smoother ride.

His swing setups include short sideways "knots" inside a trend that signal a stock ready to resume, plus two sharp-move pullback setups; the source notes name them without enough detail to reproduce. His free Patternz software identifies patterns, tallies statistics and simulates trades, and he recommends using it on history to build instinct before risking money.

Execution rules that apply across the families:

1. **Wait for confirmation.** Enter on the close beyond the boundary. Anticipating the break is the most common way to lose money in these patterns.
2. **Use the measure rule, but know its hit rate.** Project the pattern height from the breakout. Hit rates range from over 70% for rectangles and double bottoms to only 32-46% for pennants, so take partial profits well short of the full target.
3. **Place stops at structure.** Beyond the opposite boundary, the right shoulder, the second bottom or the apex, depending on the pattern.
4. **Check overhead resistance** before buying a breakout.

## Fibonacci patterns (AB=CD, bat, butterfly, crab, Gartley)

These are the patterns where the ratios do the identifying. All of them predict a turn at point D, and the book's test is blunt: price usually does reach D, but it reverses there far less often than the geometry promises. Treat D as a place to look for a reaction, not a guaranteed turn, and keep the stop tight because the failure case is simply a trend that keeps going. A drop or rise under 5% counts as a failure throughout the book.

| Pattern | Identification | Performance | How to trade it |
|---|---|---|---|
| **AB=CD bearish** | 3-leg zigzag; CD equals AB in price and time; BC retraces 0.5/0.618/0.786 of AB; CD extends BC 1.618/2/2.24; volume usually falls | Bull: avg drop 12.7%, 5% failure 26.3%. Bear: 21.6%, 10.2%. Price reaches D 95-98% but reverses at D only 32-38% | Short at D; stop above/below pattern point C; breaking C invalidates |
| **AB=CD bullish** | BC retraces 0.382/0.5/0.618/0.786 of AB; CD extends BC 1.27/1.618/2.24; volume tends to rise | Bull: avg rise 38.4%, bear 30.5%. Reaches D ~100% (bull) / 99% (bear); reverses at D 38% / 33%. About 62% fail to reverse or rise under 5% (one case +119%) | Buy at D; stop below D |
| **Bearish bat** | 5 points X-A-B-C-D, W-shaped; BA/XA 0.382 or 0.5; BC/BA 0.382-0.886; DC/BC 1.618-2.618; DA/XA 0.886; max duration 6 months (arbitrary) | Bull: avg decline 14.3%, bear 20.2%. Reverses at D 86%. 5% failure 17.7% bull / 4.5% bear. ~70% in bull markets eventually break out upward past X | Short at D, targets B or C; stop just above D |
| **Bullish bat** | M-shaped; AB/AX 0.382 or 0.5; BC/AB 0.382-0.886; CD/BC 1.618/2.24/2.618; AD/AX 0.886 | Best Fibonacci pattern. Bull: avg rise 44.3%, failure 10.2%, reverses at D 91% (259 cases). Reaches B 86%, A 58% | Buy at D, target B/A or Fibonacci projection; stop just below D |
| **Bearish butterfly** | W-shaped; BA/XA 0.786; BC/BA 0.382-0.886; DC/BC 1.618/2/2.24; DA/XA extension 1.27 | Bull: avg drop 13% (non-Fibonacci avg 15%); bear 20.2% (vs 22.2%). Reverses at D 85-86% | Short at D; a drop under 5% is a failure/busted butterfly |
| **Bullish butterfly** | M-shaped; AB/AX 0.786; BC/AB 0.382/0.618/0.707/0.886; CD/BC 1.618/2/2.24; AD/AX 1.27 | Bull: rank 2 of 5, avg rise 39.5%, failure 11.4%, reverses at D 91%. Bear: rank 5 of 5, rise 27.8%, failure 2.6%, reverses 88% | Buy at D; swing-trade |
| **Bearish crab** | W-shaped X-A-B-C-D; BA/XA 0.382/0.5/0.618; BC/BA 0.382-0.886; DC/BC extension 2.618-3.618; DA/XA 1.618 | Bull: rank 1 of 5, avg drop 14.3%, failure 19.8%, reverses at D 87%. Bear: rank 2 of 5, drop 22.9%, failure 8.9%, reverses 91% | Short at D after reversal; target from A-C height; needs at least 5% drop |
| **Bullish crab** | M-shaped; AB/AX 0.382/0.5/0.618; BC/AB 0.382-0.886; CD/BC 2.618-3.618; AD/AX 1.618 | Bull: avg rise 39.1%, failure 7.1%, reverses at D 92%. Bear: 32.7%, failure 2.6%, reverses 84%. Rise reaches A only ~33% in bull markets | Buy at D; do not count on A, B or C as targets |
| **Bearish Gartley** | W-shaped; BA/XA 0.618; BC/BA 0.382-0.886; DC/BC extension 1.13/1.27/1.41/1.618; DA/XA 0.786; volume trends down 65-71% | Bear: avg drop 23.3%, failure 7.3%, reverses at D 89%. Bull: 14.1%, failure 21.5%, 87%. Reaches B 99%/98%, A 34% (bull) / 41% (bear) | Short at D; stop above D's high. A failure example managed only a 4% drop |
| **Bullish Gartley** | M-shaped; AB/AX 0.618; BC/AB 0.382-0.886; CD/BC 1.13-1.618; AD/AX 0.786 | Bull: avg rise 36.3%, failure 13.5%, reverses at D 90%, lowest-ranked Fibonacci pattern in bull markets. Bear: 29.2%, failure 5.9%, 86% | Buy at D, stop below D's low; targets B or A |

## Double and triple tops and bottoms

The Adam (narrow, V-shaped) and Eve (wide, rounded) labels matter more than they sound: Eve bottoms and Eve tops are the best variants, and wider patterns beat narrow ones. Roughly half of all double bottoms and 60% of Adam and Adam double tops never confirm, so the rule is to wait for the close beyond the middle peak or valley, never anticipate it. Measure rule for all of them: pattern height projected from the breakout.

| Pattern | Identification | Performance | How to trade it |
|---|---|---|---|
| **Big M (bearish)** | Two peaks at similar level after a steep run-up, deep valley between; volume falls peak to peak; confirm on close below valley low; median ~1 month between peaks | Bear avg decline 22%, bull 17%. Pullback 67% bull / 63% bear, within 12 days, 7-10% drop. 5% failure 14% bull / 8% bear; 37% fail to drop 10% in bull | Target = peak minus valley height from breakout; stop above pattern top; short the pullback; long the busted Big M |
| **Big W (bullish)** | Two bottoms at similar level after a steep drop, tall left side; confirm on close above middle peak; no set duration | Bull avg rise 46%, bear 30%; 5% failure 9%; ~18% bust (20% in bear). Measure rule hit 74% (bull); half-height target hit 88% | Stop below second bottom or volatility stop. Teradyne example: +194% over 1.8 years |
| **Adam and Adam** | Two narrow V bottoms near same price, about 10% rise between, median separation 16 days; heavier volume left | Avg +39.4%, failure 16%, rank 26/39, throwback 67%. About 48% of double bottoms never confirm | Wait for close above the middle peak |
| **Adam and Eve** | Narrow V first, wide rounded second; ~12% rise between; median separation 25 days | Avg +42%, failure 12%, rank 20/39, throwback 67% | Wait for confirmation |
| **Eve and Adam** | Rounded first, V second; ~10% rise between; median separation 23 days; volume higher on Eve | Avg +42%, failure 12%, rank 20/39, throwback 67% | Wait for confirmation; measure rule for target |
| **Eve and Eve** | Both rounded and wide; median rise ~10%, separation ~30 days | Avg +50%, failure 12%, rank 5/39, throwback 65%. 48% never confirm; one example +67% after breakout | Best double bottom; wider patterns do better |
| **Adam and Adam** | Two identical narrow inverted-V peaks, median price difference ~1%; confirm on close below valley low | Avg -15%, failure 25%, rank 19/36, pullback 64%. About 60% fail to confirm | Wait for confirmation |
| **Adam and Eve** | Narrow peak then rounded peak; valley ~10%; separation ~23 days | Avg -15%, failure 21%, rank 16/36, pullback 64% | Wait for confirmation |
| **Eve and Adam** | Rounded then narrow; valley ~9%; separation ~22 days; volume split (51% higher on right peak) | Avg -16%, failure 21%, rank 16/36, pullback 64% | Wait for confirmation |
| **Eve and Eve** | Two rounded peaks; valley ~12%; separation ~36 days | Avg -16%, failure 20%, rank 12/36, pullback 65%. A third peak turns it into a triple top | Best double top |
| **Triple bottom** | Three well-separated lows, minimal price variation; middle much lower becomes H&S | Bull +46% (ultimate high 267 days). Bear +27% (74 days). Throwback 65% within 12 days. Failure 13% bull | Confirm on close above the highest peak; target = height; stop below lowest bottom |
| **Triple top** | Three peaks at similar level; confirm below the lowest valley | Bull -14%, bear -22%. Pullback 66%. Failure 25% bull / 8% bear | Stop above nearest high; busted tops pay in bull markets |

## Head-and-shoulders

The neckline break is the trade. Target is the head-to-neckline height projected from the break, and stops go beyond the right shoulder or the head. Tops are more reliable in bear markets (5% failure) than bull markets (19%), and bottoms have lower failure rates than tops in either regime.

| Pattern | Identification | Performance | How to trade it |
|---|---|---|---|
| **Head-and-shoulders bottom** | Three lows, middle deepest; neckline across the two rally peaks | Bull +45%, failure 11%. Bear +28%, failure 9%. Throwback 65% | Target = head-to-neckline height added to breakout; stop below right shoulder or head |
| **Complex H&S bottom** | Multiple heads or shoulders; down-sloping necklines work better, up-sloping may never break out | Bull +47%, failure 7%, target met 71%. Bear +32%, failure 12%, target met 45%. Throwback 66% | Fails if price closes below the head before breakout |
| **Head-and-shoulders top** | Three highs, middle highest; volume highest at left shoulder | Bear -24%, failure 5%, rank 4/19. Bull -16%, failure 19%, rank 9/36. Pullback 68% | Confirm on close below neckline or right armpit; target = height subtracted |
| **Complex H&S top** | Multiple heads or shoulders | Bull -17%, failure 18%, target met 47%. Bear -23%, failure 7%, target met 46%. Pullback 65-66% | Same rules as the simple top |

## Broadening, diamonds, bump-and-run, cups and long-term bases

Broadening patterns are noisy because the swings grow, so the stats favor the ones with a flat side. Cup with handle is the standout here: rank 3 of 39 in bull markets with a 5% failure rate. Cloudbank and diving board are long-horizon setups rather than swing trades.

| Pattern | Identification | Performance | How to trade it |
|---|---|---|---|
| **Broadening bottom** | Megaphone after a downtrend; 5+ touches (3 on one line, 2 on other); volume rises; either breakout direction | Up: rank 15/39, avg +45%, failure 16%, throwback 69%, target met 65%. Down: rank 23/36, avg -15%, failure 26%, pullback 62%, target met 41% | Trade the close beyond the extreme; target = pattern height |
| **Broadening top** | Megaphone after an uptrend; either direction | Up: rank 22/39 bull, +42% bull / +25% bear; throwback 67%/64%. Down: rank 28/36 bull, -13% bull / -22% bear; pullback 67%. Half height reached 83% (up) / 70% (down); full height 66% / 42% | Buy near lower trendline with stop below lowest low, or short at top. Example: AMD bought \$19.64, sold \$15.70, -20% |
| **Right-angled ascending** | Flat bottom, rising top, 5+ touches, volume rising | Up: rank 18/39, +43%, failure 15%, throwback 68%, target met 67%. Down: rank 25/36, -14%, failure 28%, pullback 63%, target met 40% | Stop below flat bottom (long) or above sloping top (short) |
| **Right-angled descending** | Flat top, falling bottom, 5+ touches, volume rising | Up: rank 19/39, +43%, failure 21%, throwback 64%, target met 65%. Down: rank 18/36, -15%, failure 23%, pullback 69%, target met 51% | A partial rise (fails to reach upper line) often precedes a downward break |
| **Broadening wedge, ascending** | Both lines slope up, top steeper; 5+ touches; bearish after a rise | Up: rank 23/39, +41%, throwback 68%. Down: rank 33/36, -12%, failure 31%, pullback 62% | Short after a partial rise; exit if post-breakout drop stalls |
| **Broadening wedge, descending** | Both lines slope down, bottom steeper; volume rises | 72% break up: rank 27/39, +39%, failure 18%, throwback 62%. 28% break down: rank 29/36, -12%, failure 35%, pullback 62%. Partial decline leads to upward break 79% | Buy after a partial decline; busted downward breaks average +65% |
| **BARR bottom** | Frying-pan: lead-in 30-45 degree downtrend (at least a month), bump drops to 60+ degrees, price rounds and breaks the down-sloping trendline up; double bump in ~12% | Avg gains 35-55%; among the best reversals | Target = lead-in height added to breakout. Example: CKE Restaurants +350% |
| **BARR top** | Lead-in 30-45 degree uptrend (1-3 months); bump at 45+ degrees and at least twice lead-in height, volume surges; break below lead-in trendline | Avg decline 17% bull / 24% bear; failure 14% / 7%; pullback 64% / 65%; rank 3 of 36 (bull), 3 of 19 (bear) | Target = lead-in height subtracted from breakout; example Comsat -40% |
| **Cloudbank** | Multi-year sideways base on monthly chart, then plunge of 40% or more (60-70% in bears), V-shaped recovery | Avg rise 386% from low to cloudbank base; 86% recover to base, 64% of those climb above the top; 1.7 years to return, 2.8 to pass through | For investors holding years, not traders |
| **Cup with handle** | Rounded U cup, rims within ~2%, small downward handle; cup 7-65 weeks, median handle 22 days; volume dries up then surges on break above rim/handle high | Bull: avg +54%, failure 5%, throwback 62%, rank 3 of 39. Stop below handle low is hit about 18% of the time | Target = cup depth added to breakout (low 10, rim 19: 9 added = 28); shorter handles do better. AMD 1993: \$30 to \$120 in under two months |
| **Inverted cup with handle** | Upside-down cup, handle retraces 30-40% of cup depth; rims within 2-5%; breakout on close below right rim | Bear: avg -23%, failure 9%, pullback 60%. Bull: -17%, failure 18%, pullback 67%. About 29% bust | Short the break; target = handle height subtracted from rim (3-point handle from \$20 gives \$17); stop above handle top. Crane: -29% |
| **Diamond bottom** | Expanding then contracting swings after a downtrend; volume falls then surges on break | Up: rank 27/39, +39%, failure 13%, throwback 52%, target met 73%. Down (rare): rank 1/36, -19%, failure 15%, pullback 67%, target met 55% | Buy above the narrowing line with volume; target = widest height; stop below pattern low. Coors +20% in 3 months |
| **Diamond top** | Same shape after an uptrend; downward breaks are more common | Up: last of 39, +29%, failure 21%, throwback 57%. Down: rank 3/36, -17%, failure 15%, pullback 58% | Short the downside break; target = height (height 10 at breakout 50 gives 40). Baker Hughes 1995 returned to pre-pattern level |
| **Diving board** | Flat board of 5.5+ months, plunge of 14-19%, recovery; breakout always upward through board high; volume rises during plunge | Avg +73%, failure 4%, can take 15+ months to peak; throwbacks uncommon; height target hit 62% | Buy on close above board; bounce trade is riskier (29% fail to recover); skip a second plunge below first low. Arrow Electronics 2018: break \$80.53, target ~\$97.02 |

## Spikes, gaps and sharp reversals (horns, pipes, islands, V patterns)

Short, violent patterns that need a weekly chart (horns, pipes) or a straight-line move (V patterns). Their edge is size and speed; their weakness is that a one-bar mistake in identification flips the result. Gaps are listed at the end of the table because they matter mostly as a filter: a breakaway gap that rarely closes means do not fade it, while an exhaustion gap that usually closes within a week means take profits.

| Pattern | Identification | Performance | How to trade it |
|---|---|---|---|
| **Horn bottom** | Two downward spikes in adjacent weeks, weekly chart | Bull +59%, failure 6%. Bear +34%, failure 9%. Throwback 74% bull / 53% bear | Confirm above the three-week high; target = height. Michaels Stores +33% |
| **Horn top** | Two upward spikes a week apart | Bull -19%, failure 9%, 81% reach half height. Bear -26%, failure 3%, 83% | Confirm below the three-week low. Uneven spikes do better; taller than average does worse |
| **Pipe bottom** | Two adjacent downward spikes with large overlap on a weekly chart; third week rebounds | Bull +54%, target met 77%. Bear +33%, 60%. Failure about 8% | Confirm above the highest high of the two spikes; stop below the lower spike. EMC +120% in 9 months |
| **Pipe top** | Two tall upward spikes; 86% have above-average volume | Bull -19% over 53 days, failure 13%, target met 54%. Bear -24% over 39 days, failure 5%, 55%. Half-height target hit over 80% | Stop above the second spike |
| **Island reversal (top)** | Gaps on both sides within 13 cents of each other; gaps under 25 cents excluded; lasts 1 day to 3 weeks | Bull -13%, failure 34%, rank 31/36. Bear -22%, failure 14%, rank 12/19. Pullback 54-58% | Stop beyond the island extreme; target = island height |
| **Island reversal (bottom)** | Mirror image after a downtrend | Bull +31%, failure 31%, rank 38/39. Bear +20%, failure 30%, last of 20. Throwback 54-58% | One example (McDermott) failed outright |
| **V-bottom** | Sharp fall then equally fast recovery; price retraces at least 38.2% of the way up | Bull +40% in 74 days, failure 19%. Bear +32% in 47 days, failure 14%. Reversal 64% bull / 69% bear | Target = height of left side added to the low; buy at the 38.2% level; stop below the V low |
| **Extended V-bottom** | Straight-line drop of at least 15% (average 29%), partial recovery, then a flat or down extension of about 14 days | Full-height target met 51% bull / 36% bear. Half-height met 92-93%. Failure about 13% bull. 2x and 3x targets hit only 10-15% in bear markets | Buy stop a penny above the extension top; stop below the V low. Cabot: 2 losers, 1 winner |
| **V-top** | Straight-line rise of at least 15%, then equally steep drop retracing at least 38.2% | Bull -16%, bear -26%. Pullback 56% within a month. Failure 46% (bull) / 25% (bear) fail to drop 10% | Stop above the peak; busted V-tops hurt shorts. Weaker in bull markets |
| **Area gap** | Small gap inside a congestion area | Closes within 1-2 days; 85-92% within a week | Not tradeable |
| **Breakaway gap** | Gap out of a pattern that starts a new move | Only 1% close within a week; 781 up gaps average 337 days to close, 530 down gaps 209 days | Stop just below the lower rim of the gap |
| **Continuation (runaway/measuring) gap** | Gap mid-trend, marks the move's midpoint | About half still open after a month, some for 6+ months | Project the move's remaining half |
| **Exhaustion gap** | Gap near the end of a move | Closes 60-75% within a week | Short or exit on the fill |

## Flags, pennants and measured moves

Continuation patterns for short-term trades. They need a flagpole, they last days to three weeks, and they pay modestly except for the high and tight flag. Measure rules here are weak, so scale out early.

| Pattern | Identification | Performance | How to trade it |
|---|---|---|---|
| **Flag** | Needs a steep flagpole; small parallel-line rectangle lasting days to 3 weeks (longer becomes channel/rectangle); volume falls then rises on break | Up: +9% bull / +10% bear. Down: -8% bull / -16% bear. Target met 46% (bull) / 54% (bear). Throwback/pullback 67% | Short-term; act fast after confirmation; short pole with long flag fails |
| **High and tight flag** | Pole nearly doubles price in 2 months or less, then sideways/down flag of days to weeks; must break up | Bull +39%, bear +25%; failure 15% / 20%; rank 30/39 bull, 15/20 bear; throwback 67% | Enter on break above the pole top; stop below the flag bottom; target = half the pole height from breakout. Much weaker than earlier editions |
| **Measured move down** | Leg down, correction, equal leg down | First leg -20% in 26 days (bull) / -31% (bear); second leg -21% in 27 days / -34%. Correction retraces 46-48%. Rule works 43% bull / 38% bear | Target = first-leg height subtracted from the correction high; be wary if target nears zero |
| **Measured move up** | Leg up, correction, equal leg up | First leg +36% in 38 days (bull), +38% in 24 days (bear); second +31% in 33 / +32% in 23. Correction retraces 40-60%, over 80% unreliable. Target met 60% bull / 52% bear | Project from the correction low; failure often by a double top |
| **Pennant** | Needs a flagpole; converging lines tilting against the trend; days to 3 weeks (longer is a triangle or wedge) | Continues 75-76%. Pole-height measure rule works only 32-46%; fails to meet target 54% bull / 40% bear | Best near the yearly low; tall, wide pennants do better |

## Rectangles, triangles and wedges

The workhorse patterns. Rules shared by all: at least five trendline touches (three on one line, two on the other), price must fill the space (whitespace means a flawed pattern), volume tends to recede into the pattern, and the trade is the close beyond the line, not the anticipation of it. Stops sit at the opposite boundary or near the apex.

| Pattern | Identification | Performance | How to trade it |
|---|---|---|---|
| **Rectangle bottom** | At least 5 touches, horizontal lines, 3+ weeks (shorter looks like a flag) | Up break in bull +48%, failure 15%. Down break in bull -16%, failure 24%. Bear down break -26%, failure 6%, rank 2 for bear-market bearish continuation. Measure rule 55-79% | A partial rise predicts a downward break; about 43% of bull-market downward breaks bust |
| **Rectangle top** | Same shape after an uptrend; favors upward breaks even in bear markets; weeks to months | Up in bull +51% over 227 days, rank 4/39, failure 15%. Down in bull -13%, failure 34%. Bear: weaker both ways. Throwback/pullback 66-70%. Measure rule 78% (bull) | Stop beyond the opposite boundary; trade the range before the break; busted down-breaks in bull markets average +71% |
| **Ascending triangle** | Flat top, rising lows, 5 touches, weeks to months | No figures in the notes; works best in bull markets | Buy on volume break above resistance; stop below last low; target = height |
| **Descending triangle** | Flat bottom, falling top, 5 touches; 1,760 examples July 1991-March 2019 | Up: +38% bull / +30% bear. Down: -15% bull / -21% bear. Ultimate high 167 days (bull) vs 91 (bear). About 55% fail to rise 25% after an upward bull-market break | Short on break or pullback; stop near apex; wait for confirmation |
| **Symmetrical triangle** | Converging lines, 5 touches (3+2), whitespace crossed top to bottom; 3+ weeks | Up: +34% bull / +26% bear, failure 25-37%, throwback 62-65%. Down: -12% bull / -19% bear | Wait for the close beyond the line; stops near apex; 5% failures common at overhead resistance |
| **Falling wedge** | Two down-sloping converging lines (top steeper), 5 touches, 3 weeks to 4 months | Up: +38% bull / +26% bear. Full height met 62% / 53%. Failure 26% (37% fail 10%). Throwback 62% / 61% | Wait for close above upper line; target = highest high in wedge; stop below lower line; a brief downward break often precedes the up move. Freeport-McMoRan +51% |
| **Rising wedge** | Two up-sloping converging lines, 5 touches, 3+ weeks to 3 months | Down: -9% bull / -17% bear; bear rank 19/19. Failure 51% bull / 28% bear. Throwback/pullback 72% / 70%. About 76% of bull-market downward breaks bust | Target = lowest low in wedge; stop above high; take profits quickly. Fruit of the Loom hit 29.75 |
| **Bearish Wolfe wave** | Five turns, rising-wedge shape; EPA line from turn 1 to 4; ETA where lines 1-3 and 2-4 converge | Decline -12% bull / -19% bear; failure 30% / 13%; target met 37% / 41%; about 15 days to EPA | Short at turn 5, target EPA, stop above turn 5; wants heavy volume at turn 5 |
| **Bullish Wolfe wave** | Mirror image, falling-wedge shape | Bull +35% (weak), bear +32% (rank 4). Only about 24% hit target on time | Notes defer to Bill Wolfe's site for tactics |

## Rounding patterns, scallops, roofs and three-point reversals

Slow, curved bases and rare oddities. Rounding bottom is the exception: a 4% failure rate and rank 1 of 20 in bear markets. Scallops, rounding tops and the three-point patterns are thinly documented in these notes.

| Pattern | Identification | Performance | How to trade it |
|---|---|---|---|
| **Roof** | Pyramid-like peak with flat base; rare; any trend, mostly downtrends | Up: +34%, failure 26%, rank 35/39. Down: -15%, failure 22%, rank 16/36. Half-height target met 76% (up); 3x height 34% | Stop below base (long) or above top (short); Bulkowski advises avoiding it |
| **Inverted roof** | Horizontal top, V-shaped bottom; 67% follow an uptrend | Break up 51% / down 49%. Up +34%, failure 23%. Down -14%, failure 25%. Half-height target met 79% up / 63% down | Stop just beyond pattern boundary; low performer |
| **Rounding bottom** | Saucer, months to years; breaks above left or right rim; handles possible | Bull +48%, failure 4%, rank 7/39. Bear +37%, failure 6%, rank 1/20. Throwback 64%. Measure rule 65% | Target = rim minus low added to breakout; stop below low or mid-pattern; check overhead resistance |
| **Rounding top** | Inverted saucer after a long uptrend; volume falls into the top, rises on the decline | Notes give no figures; reported to work better in bear markets | Short on break below support; stop above the high. J.B. Hunt, Rowan examples |
| **Scallops (ascending, ascending-inverted, descending, descending-inverted)** | J-shaped curves in trend; volume falls in consolidation, rises on break | Notes give no statistics (see Where it's weak) | Enter on the confirmed break; stop beyond the scallop; target = scallop height |
| **Three falling peaks** | Three successively lower peaks after an uptrend | Notes give no figures; better in bear markets | Short below the low between the first two peaks; stop above the highest peak; target = height |
| **Three peaks and a domed house** | Lindsay 1971: three rising spikes, separating decline, then a rounded dome | Rare; no statistics | Short on dome completion; stop above dome high; target = start of the separating decline |
| **Three rising valleys** | Three higher troughs after a downtrend | No firm statistics | Buy above the peak between valleys 2 and 3; stop below third valley |

## Using it in practice

- Pick patterns by their stats, not their fame. Favor rounding bottoms, cups with handles, big W and Eve-and-Eve double bottoms, head-and-shoulders bottoms, rectangle breaks, and falling wedges in bear markets.
- Treat Fibonacci points as alerts. Price reached D 85-100% of the time but turned there only about a third of the time for AB=CD and nearly 90% for bat, butterfly, crab and Gartley, so use them with a tight stop and a minimum 5% target.
- Always check the regime column. A rising wedge shorts well in a bear market (28% failure) and badly in a bull market (51%).
- Plan the second entry: with 60-70% throwback rates, a limit order at the old breakout level often beats a market order on the break.
- Size positions so a stop-out at the pattern boundary costs a fixed fraction of capital, as in [position sizing](../../08-risk-management/01-position-sizing-and-risk-per-trade.md).

## Where it's weak or dated

- **The source notes are a patchwork.** Chapter numbering is inconsistent (the notes jump from chapter 71 to 73), headings repeat, stray citation artifacts were stripped, and several chapters (scallops, rounding top, three falling peaks, three peaks and domed house, three rising valleys, ascending triangle) carry no numbers at all, only generic advice. Some sample trades ("Gina", "Michelle", "Miles", "Honey") look thin or invented.
- **Internal inconsistencies:** the bullish butterfly is ranked 2 of 5 Fibonacci patterns while the bullish bat is called the best; the bearish bat's "70% break out upward" is ambiguous; the pipe bottom's measure-rule range of 43-77% is wide; the bearish AB=CD notes say sell around D while the structure implies a rise into D. Verify against the book before relying on any single figure.
- **Survivorship and sample issues.** The data are US stocks, mostly 1990s to the 2010s; descending-triangle stats cite 1,760 patterns between 1991 and 2019. Newer editions revised some patterns downward (the high and tight flag is "much weaker than earlier editions").
- **Fixed ratios and 5% failure thresholds** are arbitrary, and patterns are identified in hindsight. See [overfitting and robustness](../../10-backtesting-and-systematic-trading/02-overfitting-and-robustness.md) before trading any of these as a system.

## Connections

- [Pattern psychology and breakouts](../../04-chart-patterns/01-pattern-psychology-and-breakouts.md)
- [Reversal patterns](../../04-chart-patterns/02-reversal-patterns.md)
- [Continuation patterns](../../04-chart-patterns/03-continuation-patterns.md)
- [Breakout strategies](../../07-trading-strategies/02-breakout-strategies.md)
- [Support and resistance](../../02-price-action/02-support-and-resistance.md)
