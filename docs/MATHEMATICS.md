# Mathematical conventions and scope

## Cash flows

Let `N_i` be outstanding principal at the start of accrual period i, `c_i` its annual contractual rate, and `a_i` its coupon day-count fraction. Interest is `C_i = N_i c_i a_i`. A principal repayment `R_i` then reduces outstanding principal. At maturity the residual balance is redeemed, giving `sum(R_i) = original face`. Principal and rates are never rounded per coupon by default.

The grid is constructed backward from the original maturity anchor, not by repeatedly subtracting months from a previously clipped date. This avoids permanent February date drift. Short/long front stubs use reference periods on the same nominal grid. Business-day changes affect payment timing only, not contractual coupon accrual boundaries.

ACT/ACT-ICMA allocates actual days to nominal coupon intervals, dividing each allocation by that interval's length times frequency. The implementation indexes reference boundaries and accounts for fully covered periods as `count/frequency`. ACT/ACT-ISDA splits elapsed days at calendar-year boundaries and uses each year's length. 30E/360 clips both day numbers to 30; it is not the separate 30E/360-ISDA convention.

## Yield valuation and risk

For remaining payment amounts `A_i`, settlement-to-payment year fractions `t_i`, frequency `m`, annual yield `y`, and `b = 1 + y/m > 0`:

```text
DF_i     = b^(-m t_i)
PV_i     = A_i DF_i
P_dirty  = sum(PV_i)
P_clean  = P_dirty - accrued
D_Mac    = sum(t_i PV_i) / P_dirty
D_mod    = sum((t_i / b) PV_i) / P_dirty
Convexity = sum(t_i (t_i + 1/m) PV_i / b^2) / P_dirty
DV01     = P_dirty D_mod * 0.0001
E_y      = (y/P_dirty)(dP_dirty/dy) = -y D_mod
```

The same formula applies to irregular payment times under the explicitly selected discount clock. This is a generalized periodic discounted-cash-flow convention, not a claim to implement all sovereign/bond-market quoting conventions. A regular ICMA bond at a coupon boundary prices at par when coupon equals yield. Yield is supported above `-m` and up to `1e6`. The solver brackets within `[-m + 1e-12, 1e6]`; an unbracketable target raises a descriptive error.

Positive future cash flows make price continuous and strictly decreasing in yield on the valid domain, giving a unique yield for a bracketed target. Bisection requires no derivative initialization and stops on **price residual**, by default `1e-20` per 100 face, with a bounded 240-iteration budget. A failure to converge is reported, not silently accepted. Tests compare the price against independent geometric-annuity and float references, plus 80-digit powers for optimized discount factors.

## Accrued interest and entitlement

Payments strictly later than settlement belong to the buyer. For each unpaid coupon, accrued interest equals its coupon rate times opening principal times elapsed contractual accrual, capped at the full coupon when the accrual period has finished. A delayed but unpaid coupon remains an accrued receivable. Already paid coupons contribute no accrued receivable, including a coupon advanced by a preceding adjustment. This policy also makes final shifted payments explicit.

It is a **receivable-based clean-price convention**. Some venues instead reset accrued interest on contractual dates or have ex-coupon periods and special final-period rules. Those venue rules require additional input and separate adapters; they are outside this version. A negative clean value in a delayed-receivable edge case is not clipped. Dirty present value remains the economic claim under the stated assumptions.

## Curve valuation

For a zero quote `z_j` at maturity `T_j`, construct `log DF(T_j) = -z_j * ACT/365F(as_of,T_j)`. Interpolate **log discount factors** linearly, including the implicit origin `(as_of, 0)`. Relative discounting is:

```text
DF(settlement, payment) = exp(log DF(payment) - log DF(settlement))
```

That normalization prevents charging discount twice when settlement follows the quote date. Positive discount factors are guaranteed by exponentiation. They need not be decreasing when negative rates are present. There is no claim that arbitrary supplied curves satisfy every market no-arbitrage condition. Under a parallel continuous-rate shift `s`, relative discount factors multiply by `exp(-s*t)`, so modified duration is `sum(t PV)/P`, convexity is `sum(t^2 PV)/P`, and DV01 remains `P D * 0.0001`.

## Demand elasticity

The descriptive model is `ln Q = alpha + epsilon ln P + residual`. Ordinary least squares estimates epsilon, the percentage quantity change associated with a one-percent price change under a constant-elasticity assumption. This differs from `E_y`, which is bond-price sensitivity to yield. The project reports in-sample R-squared, observation count and observed price range. Exact constant quantity uses the explicit convention epsilon=0 and R-squared=1. No causal identification, confidence interval, future demand guarantee or empirical market validation is claimed. Confounding, simultaneity, heteroskedasticity and changing regimes would require an identified economic model and real data.

## Precision, determinism and sources

All numerical operations use local 50-digit precision with round-half-even. There is no global context mutation. Bounded caches store immutable values; concurrent callers can harmlessly repeat a first calculation, but cannot mutate cached outputs. Discounting reuses a logarithm per yield/compounding base, retains integer powers where applicable, and uses Decimal exponentiation for fractional discounting. Numerical agreement is tolerance-based; irrational discount factors are not symbolically exact. Monetary outputs retain raw decimal strings, and presentation rounding happens separately.

The implemented date definitions were checked against [OpenGamma Strata's official day-count documentation](https://strata.opengamma.io/day_counts/). TreasuryDirect's [pricing overview](https://www.treasurydirect.gov/marketable-securities/understanding-pricing/) supports the qualitative par/discount/premium checks; Treasury-specific bill, final-period and auction rules are not asserted here. Formulas and tests in this repository are independently written for the stated model.
