# Input and output contract

The root market JSON object accepts `settlement`, `bonds`, exactly one of `yields` or `curve`, and an optional descriptive string. A market contains 1-10,000 bonds with unique nonempty IDs. Yield-map keys must exactly match the bond IDs. Duplicate JSON object keys, non-finite numbers and unknown term-sheet fields are rejected. The file limit is 20 MB. Input order is preserved in output.

## Bond fields

- Required: `id`, `issue`, `maturity`.
- `face`: positive original principal, default `"100"`; range `1e-12` through `1e15`.
- `coupon`: annual coupon fraction, default `"0.08"`; range 0 through 2.
- `frequency`: integer 1, 2, 4 or 12; default 2. It controls both coupon-grid frequency and periodic yield compounding, including for zero coupons.
- `coupon_day_count` and `yield_day_count`: one of `ACT/360`, `ACT/365F`, `ACT/ACT-ISDA`, `ACT/ACT-ICMA`, `30E/360`; both default to `ACT/ACT-ICMA`.
- `business_day`: `unadjusted`, `following`, `modified_following`, `preceding`; default `unadjusted`.
- `end_of_month`: boolean, default true. End-of-month rolling applies when the maturity anchor itself is month end. Otherwise the maturity day is retained or clipped to the target month's last day.
- `first_coupon`: optional date on the maturity-anchored grid, after issue. Omitting it yields a regular or short first period; skipping grid dates creates a long front stub.
- `holidays`: date list. Weekends and supplied dates are nonbusiness days. Empty means weekend-only adjustments. Adjustment searches at most 31 calendar days; longer closures fail explicitly.
- `rate_steps`: list of `[effective_date, new_annual_rate]` pairs. Effective dates must coincide with actual accrual-period starts. The latest effective rate continues until changed.
- `amortization`: list of `[unadjusted_coupon_end, principal_amount]` pairs. Amounts are in currency units, not percentages. Interest is calculated on opening principal; redemption happens afterward. All remaining principal is repaid at maturity. An explicitly supplied maturity amortization amount is included in the total constraint, with any remaining balance added at maturity. Total specified amounts cannot exceed original face; full early redemption is unsupported.
- `currency`: a three-letter display label, default `INR`. There is no currency conversion or cross-currency aggregation.

All dates use `YYYY-MM-DD`, with supported input years 1900-2200 and bond tenor at most 36,600 days. Decimal inputs support at most 50 significant digits, finite magnitudes at most `1e30`, and nonzero magnitudes at least `1e-100`; individual fields impose narrower bounds. Python callers pass Decimal, string or integer, never float or boolean.

Settlement may be after the final payment: the resulting value and risk are zero, and yield recovery is undefined. Settlement before issue fails. Settlement-day cash flows are excluded. A selected yield day count that maps a positive payment interval to zero time fails rather than assigning a spurious infinite-duration yield model.

## Curve object

```json
{
  "as_of": "2026-04-14",
  "max_age_days": 2,
  "nodes": [["2027-04-14", "0.067"], ["2032-04-14", "0.074"]]
}
```

Quotes are annual continuously compounded zero rates from `as_of`, using ACT/365F. Node dates must increase strictly and follow `as_of`; 1-2,000 nodes are allowed. Rates are in [-2, 2]. `max_age_days` defaults to 7 and measures calendar days. There is an implicit discount factor of one at `as_of`. No extrapolation beyond the last node is allowed, including for holiday-delayed maturity payments. Future-dated and stale snapshots fail.

## Outputs and units

`dirty_amount`, `clean_amount`, `accrued_amount` and `dv01_amount` are instrument-currency amounts. `*_per_100` values use **original** face even after amortization. Duration is in years; convexity is per unit annual rate squared. DV01 is the positive magnitude of the first-order price decrease for a +0.0001 rate shift, not a finite-shock repricing difference. Curve duration/convexity refer to continuous parallel zero-rate shifts; yield-mode measures refer to periodic yield shifts. `yield_price_elasticity` is null in curve mode and when value is zero.

Each `cashflows` entry is `[flow_object, discount_time, discount_factor, present_value]`. The flow object includes unadjusted start/end, actual payment, opening principal, rate, accrual factor, coupon and principal. `discount_time` is the selected yield clock in yield mode and ACT/365F settlement-to-payment time in curve mode.

Demand input is an object with `observations` containing 3-100,000 positive `[price, quantity]` pairs and an optional `description`. The fit requires price variation; prediction is restricted to the observed price range. Output includes sample count, elasticity, log-intercept, in-sample R-squared and price bounds.
