# PrecisionBond

**Yubi Engineering Campus Challenge - Problem 1: High-Precision Bond Pricing Engine**

Candidate: **Suryansh Kumar**, **VIT Bhopal University**. GitHub account: **suryansh4053**. Intended repository: `suryansh4053/yubi-challenge-bond-pricing`; publication is pending.

A working, offline fixed-income analytics project. It builds contractual cash flows, prices them from a yield or a dated zero curve, recovers yield from price, computes interest-rate risk, and estimates descriptive demand elasticity from supplied observations. Financial calculations use an isolated 50-significant-digit Decimal context. There are no third-party Python dependencies and no API keys.

## Run the entire project

Reference runtime: **CPython 3.12.16**, pinned in `pyproject.toml` and `.python-version`. With that interpreter available, run from this directory:

```sh
python run.py
```

This one command runs the automated tests, prices six sample term sheets, verifies yield recovery, evaluates a zero curve, fits demand elasticity, benchmarks four workloads, and writes `artifacts/report.html` plus machine-readable JSON and CSV. No package installation, internet access, compilation or paid service is needed. Open the HTML file in a browser. The checked-in `evidence/report.html` is a pre-generated example.

On this Windows computer, `run-demo.cmd` also finds the bundled Codex Python runtime automatically. The portable command above remains the evaluation entry point. Other Python versions may run, but the reproducible reference environment and reported measurements use the exact pinned version. The runner prints a version warning when it differs.

## Run with Docker

Install and start [Docker Desktop](https://docs.docker.com/desktop/setup/install/windows-install/) with Linux containers enabled, then run this single command from the project directory:

```sh
docker compose up --build --abort-on-container-exit --exit-code-from precisionbond
```

This builds the image and runs all tests plus the full demo. The Python base is pinned to a verified immutable image digest; no application packages are downloaded. The build needs registry access for the initial base-image pull, while the container runs with networking disabled. Initial download time depends on your connection and is separate from the measured local execution time.

After the service exits successfully, copy the generated report and data to your computer before removing the container:

```sh
docker compose cp precisionbond:/app/artifacts/. ./artifacts
docker compose down
```

Open `artifacts/report.html`. For the classic Docker CLI:

```sh
docker build -t precisionbond:local .
docker run --rm --network none precisionbond:local test
docker run --rm --network none precisionbond:local price samples/market.json
```

The default container user is unprivileged. `Dockerfile`, `compose.yaml` and `.dockerignore` are included. **Container execution has not been verified on the authoring computer because Docker is not installed.** Native Python tests are verified; see [Docker setup and troubleshooting](docs/DOCKER.md) and [GitHub publishing commands](docs/GITHUB.md).

## What is implemented

- Fixed-rate, zero-coupon, step-coupon and amortizing bonds; redemption of remaining original principal at maturity.
- Annual, semiannual, quarterly and monthly schedules anchored to maturity; explicit end-of-month behavior; short and long **front** stubs.
- ACT/360, ACT/365F, ACT/ACT-ISDA, ACT/ACT-ICMA and European 30E/360. Coupon accrual and yield discount clocks are independently selectable.
- Unadjusted, following, modified following and preceding payment dates, with caller-supplied holidays. Accrual boundaries remain contractual dates.
- Clean/dirty/accrued values in currency amounts and per 100 of **original** face; cash-flow-level discount factors and present values.
- Bracketed yield-to-maturity solving; Macaulay/modified duration, convexity, monetary DV01, and signed price elasticity with respect to yield.
- Continuous zero curves with log-discount interpolation, settlement-relative discounting, staleness checks and no extrapolation.
- Descriptive price-demand elasticity using log-log regression. It is distinct from bond price sensitivity to yield.
- Strict JSON validation, bounded caches, isolated decimal contexts, deterministic threaded results and adversarial/generated tests.
- A responsive offline HTML report with yield scenarios and expandable cash-flow detail. No financial calculations run in JavaScript.

All supplied observations and quotes are **synthetic**, not live prices or investment recommendations.

## Commands

```sh
python run.py test
python run.py demo
python run.py price samples/market.json --output artifacts/custom-prices.json
python run.py price samples/curve-market.json
python run.py yield samples/market.json --bond INR-FIXED-2031 --clean-price 100
python run.py demand samples/demand.json
python run.py benchmark --iterations 1000 --output artifacts/benchmark.json
python run.py verify --out artifacts --iterations 100
```

Paths supplied on the command line are relative to your current directory. Bundled sample paths used by the default demo are resolved relative to `run.py`, so the demo also works when invoked from elsewhere. Exit code 0 means success; code 2 indicates a validation, input or verification error.

## Architecture and execution flow

```text
JSON term sheets + market snapshot
              |
      strict parser / immutable Bond
              |
  maturity grid -> contractual accrual -> adjusted payments
              |
  settlement filter -> yield or zero-curve discount factors
              |
      PV + accrued + analytical derivatives
              |
    CLI JSON / CSV / offline HTML report

Separate demand observations -> log-log fit -> elasticity / fit diagnostics
```

`src/bondengine/` separates numerical context, date conventions, term-sheet validation, schedules, curves, pricing, demand estimation, IO, benchmarking and presentation. `tests/` contains unit, integration, generated invariant, numerical-oracle and concurrent-execution checks. `samples/` provides editable inputs; `evidence/` preserves measured outputs; `docs/` explains the mathematics, schema and defense.

## Input example

```json
{
  "settlement": "2026-04-15",
  "bonds": [{
    "id": "MY-BOND",
    "issue": "2024-01-31",
    "maturity": "2031-01-31",
    "face": "1000000",
    "coupon": "0.075",
    "frequency": 2,
    "coupon_day_count": "ACT/ACT-ICMA",
    "yield_day_count": "ACT/ACT-ICMA",
    "business_day": "unadjusted",
    "end_of_month": true
  }],
  "yields": {"MY-BOND": "0.078"}
}
```

Rates are fractions: `"0.075"` means 7.5%. Monetary and rate fields should be decimal strings. JSON fractional numbers are parsed directly as Decimal; Python API floats are rejected. Numerical output uses decimal strings, preserving precision. Human report display rounding does not change exported raw values.

See [input contract](docs/INPUTS.md), [mathematical conventions](docs/MATHEMATICS.md), [benchmark interpretation](docs/BENCHMARKS.md) and [defense guide](docs/DEFENSE.md).

## Evidence and limitations

The test suite and benchmark are executable evidence, not a claim of exchange certification. The financial identities are checked within stated numerical tolerances; 50 digits means finite precision, not symbolic exactness. Bisection defaults to an absolute price residual of `1e-20` per 100 original face.

The model excludes callable/putable, floating-rate, inflation-linked and default-contingent bonds, ex-coupon entitlement, taxes, FX, accrued interest on settlement day after intraday payment cutoffs, and long/back stubs. Unknown input fields are rejected so unsupported structures cannot silently price as vanilla bonds. The holiday calendar is supplied data, not a built-in national calendar. Negative yields and zero rates are supported; contractual negative coupons are rejected.

The receipt-based accrued-interest policy for shifted payments is explicit in `docs/MATHEMATICS.md`; it should be replaced with the target exchange's quotation convention when integrating a venue feed. Market-specific simple-interest final-period rules are not implemented. The report does not claim exact parity with a particular country's bond quoting standard.

## Why this option

Problem 1 offers a self-contained way to demonstrate the assignment's strongest grading areas: numerical correctness and invariants, maintainable implementation, measured performance, and defensible mathematical decisions. Alternatives involving learned valuations, adversarial trading or language-agent policy judgments would need additional datasets, simulators or independently validated labels to make equally strong correctness claims. This is a project-selection judgment, not a claim that the other options are inherently worse.

The brief contains inconsistent examples referring to other problem numbers. This project follows the actual **Problem 1** title on page 1 and the common repository/write-up requirements on pages 2-3. No unofficial evaluator API was supplied, so a documented JSON/CLI contract is provided.

## Before submitting

1. Read and understand the code and the defense guide. Run the demo on the machine you will use.
2. Review your completed candidate details in `SUBMISSION.md`: Suryansh Kumar, VIT Bhopal University, registration number 23BCE11409.
3. Create `suryansh4053/yubi-challenge-bond-pricing` on GitHub using `docs/GITHUB.md`, then remove the publication-pending note from the write-up after confirming the repository is accessible. The project has not been uploaded or submitted on your behalf.
4. Commit the completed source before the coordinator's deadline. Record the exact SHA from `git rev-parse HEAD` in the submission message. A commit cannot contain its own final hash; use the documented freeze-reference workflow in `docs/DEFENSE.md` if a literal hash is required inside the write-up.
5. Confirm the intended calendar date with the coordinator: the supplied brief states **Sunday, 5:00 PM IST** without giving a calendar date. Freeze the submitted branch as instructed.

AI assistance and actual bugs found during construction are disclosed in `SUBMISSION.md` and `docs/AI-AUDIT.md`.
