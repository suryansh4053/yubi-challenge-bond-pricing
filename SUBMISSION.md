# Problem 1 - High-Precision Bond Pricing Engine

**Candidate Name:** Suryansh Kumar

**Institution & Registration Number:** VIT Bhopal University | 23BCE11409

**GitHub Repository Link:** https://github.com/suryansh4053/yubi-challenge-bond-pricing (planned; publication pending)

**Target Commit Hash:** [CODE-FREEZE SHA - TO BE FILLED; see docs/DEFENSE.md]

## 1. Problem Definition

PrecisionBond values contractual fixed-income cash flows deterministically from explicit term sheets and market snapshots. It exposes clean/dirty prices, accrued interest, yield recovery and risk, with reproducible evidence for date conventions and numerical invariants. It separately estimates descriptive price-demand elasticity.

## 2. Solution Approach with Usecase

1. A user supplies dated terms and either per-bond yields or a zero curve in JSON.
2. The engine validates fields, generates schedules and computes coupon/principal payments.
3. It excludes settled payments, discounts remaining claims and computes analytical risk.
4. The user inspects JSON, CSV or the offline HTML report and changes inputs for scenarios.
5. `python run.py` executes tests and the complete sample evaluation without network access.

The project prioritizes transparent mathematical correctness and explicit scope over unsupported instrument coverage. Python's standard library avoids external dependency resolution. CPython 3.12.16 is pinned in pyproject.toml and a digest-pinned Dockerfile; Docker Compose builds and runs verification in one command. Container execution remains unverified because Docker is unavailable on the authoring machine.

## 3. User Interface Design

A documented CLI supports price, yield, demand, benchmark, test and demo commands. The report presents a valuation ledger, yield scenarios and expandable cash-flow traces. All financial values originate in the Decimal backend. Inputs are editable sample files; no credentials are needed.

## 4. System Architecture & Technical Approach

Immutable term sheets feed separate date, schedule, curve, pricing and reporting modules. Coupons equal opening principal times rate times accrual fraction. Five day counts, front stubs, supplied holidays, step coupons and amortization are supported.

Periodic discount factors are `(1+y/m)^(-m*t)`. Dirty price sums discounted payments; clean price subtracts accrued receivables. Analytical first/second derivatives produce duration, convexity and DV01. A monotone, bracketed bisection solver recovers yield using a price-residual stopping rule. Curve mode interpolates log discount factors and normalizes them to settlement. Demand elasticity is the slope of log quantity against log price, with no causal claim.

Calculations use isolated 50-digit decimal contexts. Bounded caches reuse immutable schedules, prepared flows and logarithms. Indexed reference periods accelerate ICMA calculations.

## 5. Invariants, Concurrency & Edge Conditions

The 82-test suite checks principal conservation, clean-plus-accrued identity, par pricing, face scaling, yield monotonicity and round trips. Independent annuity formulas, finite differences and an 80-digit power oracle verify numerical results. Eight-worker tests verify deterministic results under differing caller contexts; the production CLI itself runs serially.

Tests cover leap years, month ends, stubs, negative/zero yields, adjusted-payment settlement, stale/duplicate curve nodes, malformed inputs and unsupported fields. Eighty seeded random term sheets exercise unseen combinations. Settlement-day payments are excluded, and unsupported structures fail explicitly.

## 6. Empirical Benchmarks & Performance Metrics

Recorded environment: CPython 3.12.16, Windows 11 build 26200, AMD64, Intel family 6/model 191, 24 logical CPUs, one process, 50-digit precision. Inputs are synthetic; seed 731 covers 40 bonds with 1-12 coupons/year and approximately 2-25 years remaining. Each workload executes 1,000 operations.

Measured throughput: cold full valuation 362/s; warm changing-yield full valuation 375/s; repeated-input warm valuation 20,846/s. Warm dynamic p95/p99: 10.706/13.133 ms. Dynamic throughput improved about 3.30x over the recorded baseline. The 82-test plus 100-iteration demo completed in 3.00 seconds locally. Raw timings, approximate mean intervals, workload distinctions and environment details are preserved in evidence/. These are local observations, not service guarantees.

## 7. Trade-Off Analysis & Scalability Limits

Decimal precision costs CPU; fractional exponentials and long monthly schedules dominate dynamic workloads. At 10x volume, unique instruments also increase cache eviction and memory pressure. Process sharding by instrument and bounded per-snapshot caches are practical next steps; native batch arithmetic requires retained oracle tests.

The model excludes optionality, floating coupons, defaults, ex-coupon rules and venue-specific quote conventions. Supplied calendars and a documented receivable-based accrued policy make these boundaries explicit. Demand observations are synthetic and regression is descriptive.

## 8. AI Assistance Audit Log

OpenAI Codex (GPT-6 family; exact backend release not exposed) assisted implementation, tests and documentation. An actual AI-generated bug limited inputs to 40 significant digits while bisection generated 50-digit intermediates, causing a valid yield solve to fail. A smoke test exposed the mismatch; validation was aligned with the numerical contract and a round-trip regression added. Another test caught rounding residue producing incorrect constant-demand R-squared; an explicit degenerate-case convention fixed it. Full details appear in docs/AI-AUDIT.md. Candidate review and understanding remain necessary.
