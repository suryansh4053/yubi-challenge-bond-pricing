# Technical defense and demonstration guide

## A five-minute demonstration

1. **Explain the choice (30 seconds).** Problem 1 makes correctness observable: cash-flow conservation, exact schedule semantics, closed-form prices, inverse pricing and rate-risk derivatives all have independent checks.
2. **Run `python run.py` (30 seconds).** Show the passing tests and generated report. Explain that the process needs no API key, network call or third-party package.
3. **Inspect the fixed bond (60 seconds).** Open `artifacts/report.html`, compare clean, accrued and dirty values, then expand its cash-flow details. Point out original-face price units and monetary DV01.
4. **Change an input (60 seconds).** Copy `samples/market.json`, modify one quote and run `python run.py price your-copy.json`. Explain why rising yield reduces positive-cash-flow price. Add a holiday or change the discount day count and inspect payment dates.
5. **Show boundaries (60 seconds).** Demonstrate a zero coupon, an amortizing instrument and a front stub. Show rejection of unknown fields, a stale curve, or a missing quote. Explain that unsupported callable terms cannot silently become vanilla terms.
6. **Discuss the evidence (60 seconds).** Compare cold, warm repeated and warm changing-yield benchmarks. Explain the real AI-generated bugs and their regression tests. Close with the next extension you would implement.

## Questions to prepare for

**Why Decimal rather than float?** It makes precision and rounding explicit, accepts decimal market inputs without binary conversion, and supports deterministic high-precision calculations. The cost is substantially lower dynamic throughput than a vectorized double-precision implementation. High precision does not fix an incorrect convention or poor market data.

**How is performance improved?** Immutable schedules and valuation preparation are cached; nominal ICMA periods are indexed rather than rescanned; logarithms are reused across discount factors for the same yield base. Integer powers avoid the transcendental path. All cached financial results are calculated under the same local context. Cache entry counts are bounded, but entry sizes depend on instrument length.

**Is the warm repeated benchmark a real market-feed number?** No. It measures an intentionally favorable cache-heavy case. The warm dynamic case varies yields across 40 instruments. Cold cases clear all caches before every valuation. Throughput varies with coupon count, convention, precision, hardware and quote reuse. Use the relevant workload, not the largest headline number.

**Why bisection instead of Newton?** Positive cash flows make yield-price monotone. Bracketing is easy to validate and avoids a bad starting guess or a near-zero derivative. Newton or a safeguarded hybrid can reduce iterations later, with the same final price-residual test.

**Does this exactly match every Indian bond quote?** No. It implements the documented general model with INR sample labels, not a complete Indian market convention library. National calendars, ex-coupon treatment, instrument-specific final-period compounding and exchange rounding policies need explicit venue adapters and reference datasets.

**Why separate accrual and payment dates?** A weekend postponement changes discount timing, not the legal coupon period. Moving both dates would silently change interest. Entitlement and clean-price rules also require explicit treatment around adjusted dates.

**How does an amortizing bond work?** Each coupon uses opening outstanding principal, then scheduled principal reduces it. Maturity repays the residue. Prices per 100 use original face, so an amortized bond is not necessarily near 100 even at coupon yield.

**What does DV01 mean?** The first-order monetary price decline for a one-basis-point increase in the chosen yield or parallel continuous-curve shift. It is not a percent or a guaranteed exact finite-shock P&L. Convexity explains the second-order correction.

**How is uncertainty addressed?** This option is deterministic conditional on supplied terms, rates and conventions. It does not model credit events or claim statistical confidence for market inputs. Demand regression is explicitly descriptive, with synthetic data and no causal interpretation.

**What happens under concurrency?** Frozen data and local decimal contexts prevent result contamination. Threaded tests exercise different caller precisions. The CLI evaluates serially; it does not claim a parallel service or linear thread scaling. Process sharding is the next step for CPU-bound workloads.

**What breaks first at ten times the volume?** Cold term-sheet construction and fractional Decimal discounting dominate, especially for long monthly bonds. Many unique instruments also evict cached schedules and retain large cash-flow tuples. Bound request sizes, route a given instrument to a consistent process shard, cache per snapshot, and profile memory before increasing cache limits. A native batch kernel is a later optimization after preserving the current convention and oracle tests.

## Freeze-reference workflow

Fill your real identity and repository URL before publishing. The brief asks for a literal target SHA in the report, but a commit cannot contain its own final hash. A practical workflow is:

1. Complete and commit the source, tests, benchmark evidence and report, then record that code-freeze SHA using `git rev-parse HEAD`.
2. Put the recorded SHA into `SUBMISSION.md` as the code-freeze reference and make a documentation-only commit. Clearly label the code-freeze reference if using this method.
3. Send the exact final checkout SHA in the coordinator's submission message and include the code-freeze reference separately. Ask the coordinator whether they prefer this workflow or an external copy of the write-up containing the final checkout SHA.

Do not invent an identifier, repository URL or commit SHA. The supplied brief names Sunday at 5:00 PM IST but no calendar date. Confirm the actual date and submit the accessible repository link and exact checkout SHA before that deadline. These instructions describe the handoff; this project has not been sent to anyone.
