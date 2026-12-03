---
module: "Trading / Options"
topic: "Option Pricing"
subtopic: "Black-Scholes-Merton, d1 and d2, binomial trees, put-call parity, implied volatility as a quoting convention"
prerequisites: ["01-calls-and-puts.md"]
difficulty: "intermediate"
tags: ["options", "black-scholes", "binomial", "put-call-parity", "pricing", "implied-volatility"]
status: "unread"
---

# Option Pricing

```mermaid
flowchart LR
    A["Inputs: S, K, T, r, sigma"] --> B["Compute d1 and d2"]
    B --> C["Call = S N(d1) - K e^(-rT) N(d2)"]
    B --> D["Put = K e^(-rT) N(-d2) - S N(-d1)"]
    C --> E["Market price differs"]
    E --> F["Solve for sigma: implied volatility"]
```

## 1. The Problem & Intuition

You are offered a 30-day call on a \$100 stock with strike \$100. What is it worth? The payoff at expiry is max(S − K, 0), but you do not know S at expiry. Averaging over possible outcomes seems natural, yet it raises two questions: which probabilities, and what discount rate? Different traders would disagree about the stock's drift, and no one can observe the true distribution.

Black, Scholes and Merton removed the disagreement with a hedging argument. If you can continuously trade the stock to offset the option's exposure, the option's payoff can be replicated, and its price must equal the cost of that replication. The stock's expected return drops out of the answer. The only thing left uncertain is **volatility**: how wildly the stock moves. That is why volatility, not direction, is the central quantity that options traders quote, argue over and trade.

## 2. First-Principles Mechanics

### The Black-Scholes-Merton formula

For a European option on a non-dividend-paying stock, assuming continuous trading, constant volatility and rate, and log-normally distributed returns:

- d1 = [ln(S/K) + (r + σ²/2) T] / (σ √T)
- d2 = d1 − σ √T
- Call: C = S N(d1) − K e^(−rT) N(d2)
- Put: P = K e^(−rT) N(−d2) − S N(−d1)

N(x) is the standard normal cumulative distribution. Read the call formula as: the value of receiving the stock if the option finishes ITM, S N(d1), minus the present value of paying the strike, K e^(−rT) N(d2). N(d2) is the risk-neutral probability the option expires ITM, and N(d1) is the call's delta (see [Delta and Gamma](03-delta-and-gamma.md)).

### The five inputs

| Input | Symbol | Effect on call | Effect on put |
|---|---|---|---|
| Underlying price | S | Up | Down |
| Strike | K | Down | Up |
| Time to expiry (years) | T | Up | Up (usually) |
| Risk-free rate | r | Up (slightly) | Down (slightly) |
| Volatility | σ | Up | Up |

Four inputs are observable. Volatility is not, so the market quotes options by the σ that reproduces the price, called **implied volatility**.

| Concept | Meaning |
|---|---|
| Theoretical value | Black-Scholes output for a chosen σ |
| Market price | What trades on the exchange, set by supply and demand |
| Implied volatility | The σ that makes theoretical equal market |

If IV exceeds the volatility the stock subsequently realises, the option was expensive and sellers win on average; if IV is below realised volatility, buyers win.

### Limitations

Black-Scholes assumes constant volatility, but real markets show a skew (see [Volatility Skew and Surface](06-volatility-skew-and-surface.md)). It assumes log-normal returns, but real returns have fat tails and crash risk is underpriced by the model. It cannot handle early exercise, so it prices European options only. It assumes continuous paths, but earnings gaps jump. Despite all this it remains the quoting standard, because IV is a convenient unit and the Greeks come out of the same formula.

### Binomial trees

The binomial model handles what Black-Scholes cannot. Build a tree where each step the stock moves up by factor u or down by factor d. At the terminal nodes compute the payoff, then discount backward using risk-neutral probabilities. At each node you can compare exercising now with holding, which prices **American** early exercise correctly. As the number of steps grows, the tree converges to Black-Scholes. It is also the clearest demonstration that an option is a discounted, probability-weighted payoff.

### Put-call parity

For European options on the same underlying, strike and expiry:

C − P = S − K e^(−rT)

Equivalently, a call plus the present value of the strike equals a put plus the stock. Violate it and a risk-free arbitrage exists. It gives synthetic positions: long call plus short put equals synthetic long stock; long put plus long stock equals a synthetic long call; long call plus short stock equals a synthetic long put. A risk reversal (sell a put, buy a call) is a common way to get long exposure for little or no net premium. For American options early exercise turns the equality into bounds: S − K ≤ C − P ≤ S − K e^(−rT) for a non-dividend stock. Dividends and borrow costs also push observed prices off the simple relationship.

### What drives the premium

Moneyness is the biggest driver of premium level, time value peaks ATM, and time decays roughly with the square root of the remaining time. IV scales everything: the 1-standard-deviation expected move over T years is S σ √T, so daily moves are about S σ / √252, weekly S σ / √52 and monthly S σ / √12 (a 30% IV stock at \$100 implies about \$1.89 per day).

| Moneyness | Approx. call delta | Time value | Intrinsic |
|---|---|---|---|
| Deep OTM | 0.05–0.15 | Low | Zero |
| OTM | 0.15–0.40 | Moderate | Zero |
| ATM | about 0.50 | Maximum | About zero |
| ITM | 0.60–0.85 | Moderate | Yes |
| Deep ITM | 0.85–1.00 | Very low | Most of premium |

## 3. Worked Numerical / Trace Example

Base case: S = 100, K = 100, T = 30/365 = 0.08219, r = 5%, σ = 25%.

1. σ √T = 0.25 × √0.08219 = 0.25 × 0.28669 = 0.07167.
2. ln(S/K) = 0. (r + σ²/2) T = (0.05 + 0.03125) × 0.08219 = 0.006678.
3. d1 = 0.006678 / 0.07167 = 0.0932. d2 = 0.0932 − 0.0717 = 0.0215.
4. N(d1) = 0.5371, N(d2) = 0.5086.
5. K e^(−rT) = 100 × e^(−0.004110) = 99.590.
6. Call = 100 × 0.5371 − 99.590 × 0.5086 = 53.71 − 50.65 = **\$3.06**.
7. Put = 99.590 × N(−0.0215) − 100 × N(−0.0932) = 99.590 × 0.4914 − 100 × 0.4629 = **\$2.65**.

**Parity check.** C − P = 3.0626 − 2.6525 = 0.4101, and S − K e^(−rT) = 100 − 99.5899 = 0.4101. They match exactly.

**Other strikes (same 30-day, 25% IV):**

| Strike | Call | Put | Call N(d1) |
|---|---|---|---|
| 90 | 10.56 | 0.19 | 0.941 |
| 95 | 6.27 | 0.88 | 0.791 |
| 100 | 3.06 | 2.65 | 0.537 |
| 105 | 1.19 | 5.76 | 0.278 |
| 110 | 0.36 | 9.91 | 0.108 |

**Implied volatility.** If the ATM call trades at \$3.50 instead, solving Black-Scholes for σ gives about 28.8%. The market is charging more volatility than the 25% assumed above. Check: Black-Scholes at σ = 28.84% returns \$3.50.

## 4. Minimal Code / Config / Execution Pattern

```python
import math


def norm_cdf(x):
    return 0.5 * (1.0 + math.erf(x / math.sqrt(2.0)))


def bs_price(S, K, T, r, sigma, kind="call"):
    d1 = (math.log(S / K) + (r + 0.5 * sigma ** 2) * T) / (sigma * math.sqrt(T))
    d2 = d1 - sigma * math.sqrt(T)
    disc = K * math.exp(-r * T)
    if kind == "call":
        return S * norm_cdf(d1) - disc * norm_cdf(d2)
    return disc * norm_cdf(-d2) - S * norm_cdf(-d1)


def implied_vol(price, S, K, T, r, kind="call", lo=1e-4, hi=5.0):
    """Bisection works because price is monotone increasing in sigma."""
    for _ in range(100):
        mid = 0.5 * (lo + hi)
        if bs_price(S, K, T, r, mid, kind) > price:
            hi = mid
        else:
            lo = mid
    return 0.5 * (lo + hi)


if __name__ == "__main__":
    S, K, T, r, sigma = 100.0, 100.0, 30 / 365, 0.05, 0.25
    c = bs_price(S, K, T, r, sigma, "call")
    p = bs_price(S, K, T, r, sigma, "put")
    print(round(c, 4), round(p, 4), round(c - p - (S - K * math.exp(-r * T)), 10))
    print(round(implied_vol(3.50, S, K, T, r), 4))
```

## 5. Failure Modes, Tradeoffs & Reality

| Failure Mode | Symptom | Root Cause | Fix |
|---|---|---|---|
| Using one σ for all strikes | Model prices far OTM puts too cheaply | Constant-volatility assumption ignores skew | Use each strike's own IV; read the surface |
| Pricing American options with BSM | Mispriced deep ITM puts and dividend-paying calls | No early exercise in the formula | Use a binomial tree or adjust for dividends |
| Wrong T convention | Prices off by a few cents | Mixing 252 trading days and 365 calendar days | Use one convention consistently (calendar days here) |
| Arbitrage "found" in parity | Puts look overpriced vs calls | Dividends, borrow cost, or American exercise | Adjust parity for carry before trading it |
| Trusting model price as truth | Sold "expensive" options that kept rising | Model price depends on a guessed σ | Compare IV to realised vol and events |

**What breaks first in practice:** the constant-volatility assumption. Traders who compute a Black-Scholes price with a single σ find that far OTM puts trade well above it, and gap events invalidate the continuous-hedging argument entirely. The model is a translator between price and IV, not an oracle of fair value.

## 6. Interview Angles

### [Easy] State put-call parity and what it is used for.

C − P = S − K e^(−rT) for European options with the same strike and expiry. It lets you build synthetics (call minus put equals forward on the stock), spot mispricings, and understand why a risk reversal replicates long stock. With S = 100, K = 100, T = 30/365, r = 5% the parity value is 0.41, which equals C − P = 3.06 − 2.65.

**Cross-questions to expect:** What happens with dividends? (Subtract the PV of dividends from S.) What about American options? (Only inequalities hold.)

**Trap:** Dropping the discount factor on the strike.

### [Medium] A call is trading at \$3.50 with the base inputs. Is it cheap or expensive?

Inverting Black-Scholes gives IV of about 28.8%. Whether that is rich depends on what realised volatility you expect and on the stock's own IV history, not on the 25% I picked. If 30-day realised volatility is 18% and IV Rank is high, it is expensive; if an earnings release is due, 28.8% might be cheap.

**Cross-questions to expect:** How do you solve for IV? (Bisection or Newton using vega.) What sets the volatility risk premium?

**Trap:** Comparing the \$3.50 to the \$3.06 model price as if the model were truth rather than a function of an assumed σ.

### [Hard] Why does Black-Scholes not depend on the stock's expected return?

Because the option can be replicated by dynamically trading stock and cash. Replication cost is the price, whatever the drift. Under the risk-neutral measure the stock grows at r, so expected return disappears and σ remains. The catch is that replication is only exact with continuous trading and no jumps, which is why gaps and transaction costs create residual risk that the model does not price.

**Cross-questions to expect:** Where does N(d2) as a probability come from? (Risk-neutral measure, not real-world.) What breaks hedging in practice? (Gaps, discrete rebalancing, costs.)

**Trap:** Claiming N(d2) is the real-world probability of finishing ITM.

## 7. Takeaways & Connections

- Black-Scholes prices an option as the cost of replicating it; the stock's drift drops out, and only σ is unknown.
- d1 = [ln(S/K) + (r + σ²/2) T] / (σ √T), d2 = d1 − σ √T; call = S N(d1) − K e^(−rT) N(d2).
- Put-call parity C − P = S − K e^(−rT) is exact for European options and bounds American ones.
- IV is the σ that matches the market price and is how options are actually quoted.
- Binomial trees price early exercise and show the probability-weighted discounting intuition.

**Connections:** [Calls and Puts](01-calls-and-puts.md); [Delta and Gamma](03-delta-and-gamma.md) differentiates this formula; [Theta and Vega](04-theta-and-vega.md); [Implied vs Historical Volatility](05-implied-vs-historical-volatility.md); [Volatility Skew and Surface](06-volatility-skew-and-surface.md); [Module README](README.md).
