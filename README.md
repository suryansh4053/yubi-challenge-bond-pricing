# PrecisionBond

**High-Precision Bond Pricing Engine**  
Yubi Engineering Campus Challenge — Problem 1

**Author:** Suryansh Kumar  
**University:** VIT Bhopal University  
**Registration Number:** 23BCE11409

PrecisionBond is an offline fixed-income analytics engine built with Python. It generates contractual cash flows, calculates bond prices from yields or zero curves, recovers yield from price, and measures interest-rate risk.

Financial calculations use an isolated **50-significant-digit Decimal context**. The application uses the Python standard library, with no third-party Python dependencies or API keys.

## Features

- Fixed-rate, zero-coupon, step-coupon, and amortizing bonds.
- Annual, semiannual, quarterly, and monthly coupon schedules.
- End-of-month handling and short or long front stubs.
- Five day-count conventions: ACT/360, ACT/365F, ACT/ACT-ISDA, ACT/ACT-ICMA, and European 30E/360.
- Following, modified following, preceding, and unadjusted payment conventions with supplied holiday calendars.
- Clean price, dirty price, accrued interest, and detailed discounted cash flows.
- Yield-to-maturity calculation using a bracketed bisection solver.
- Macaulay duration, modified duration, convexity, DV01, and yield-price elasticity.
- Continuous zero-curve valuation with log-discount interpolation.
- Descriptive demand-elasticity estimation using log-log regression.
- JSON and CSV exports, an offline HTML report, and reproducible benchmarks.

All supplied market quotes and demand observations are synthetic.

## Requirements

Use either:

- **CPython 3.12.16**, the reference runtime pinned in `.python-version` and `pyproject.toml`.
- **Docker Engine with Docker Compose v2**. On Windows, Docker Desktop must be running with Linux containers enabled.

Run the following commands from the project directory containing `run.py`, `Dockerfile`, and `compose.yaml`.

## Run with Python

```sh
python run.py
```

This command:

- Runs the automated test suite.
- Prices six sample instruments.
- Checks yield recovery and zero-curve valuation.
- Estimates demand elasticity.
- Benchmarks four workloads.
- Generates an HTML report and JSON/CSV results.

Open `artifacts/report.html` in a browser after execution.

A pre-generated sample report is available at `evidence/report.html`. Python execution uses local inputs and requires no network access.

## Run with Docker

Build the image and run the tests and demonstration:

```sh
docker compose up --build --abort-on-container-exit --exit-code-from precisionbond
```

The container exits when verification finishes. A successful run returns exit code `0`.

The image uses a pinned Python base image and an unprivileged application user. The initial image download requires internet access; the application container runs with networking disabled.

After successful execution, copy the generated results before removing the container.

For Windows PowerShell:

```powershell
New-Item -ItemType Directory -Force artifacts
docker compose cp precisionbond:/app/artifacts/. ./artifacts
docker compose down
```

For Linux or macOS:

```sh
mkdir -p artifacts
docker compose cp precisionbond:/app/artifacts/. ./artifacts
docker compose down
```

Open `artifacts/report.html` to view the results.

See [Docker documentation](docs/DOCKER.md) for direct Docker commands, troubleshooting, and verification notes.

## CLI Commands

### Run tests

```sh
python run.py test
```

### Generate the demonstration report

```sh
python run.py demo
```

### Price bonds using supplied yields

```sh
python run.py price samples/market.json --output artifacts/custom-prices.json
```

### Price bonds using a zero curve

```sh
python run.py price samples/curve-market.json
```

### Recover yield from a clean price

```sh
python run.py yield samples/market.json --bond INR-FIXED-2031 --clean-price 100
```

### Estimate demand elasticity

```sh
python run.py demand samples/demand.json
```

### Run benchmarks

```sh
python run.py benchmark --iterations 1000 --output artifacts/benchmark.json
```

### Run complete verification

```sh
python run.py verify --out artifacts --iterations 100
```

Paths supplied as command arguments are relative to the current directory. The default demonstration resolves bundled sample paths relative to `run.py`.

Exit code `0` indicates success. Exit code `2` indicates a validation, input, or verification error.

## Input Example

```json
{
  "settlement": "2026-04-15",
  "bonds": [
    {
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
    }
  ],
  "yields": {
    "MY-BOND": "0.078"
  }
}
```

Rates are expressed as fractions: `"0.075"` means **7.5%**.

Monetary and rate fields should use decimal strings. JSON fractional numbers are parsed directly as `Decimal`; Python API floats are rejected. Numerical exports preserve decimal strings, while the HTML report rounds values for display.

Prices per 100 are expressed relative to the bond's **original face value**.

See the [input contract](docs/INPUTS.md) for supported fields and validation rules.

## Architecture

```text
JSON term sheets + market snapshot
              |
      Strict parser / immutable Bond
              |
  Maturity grid and contractual accrual periods
              |
      Adjusted payment dates
              |
  Settlement filter and yield/curve discounting
              |
  Present value, accrued interest, and risk measures
              |
      JSON / CSV / offline HTML report

Demand observations
              |
        Log-log regression
              |
    Elasticity and fit diagnostics
```

- `src/bondengine/` — Numerical context, schedules, day counts, curves, pricing, demand estimation, input/output, reporting, and benchmarks.
- `tests/` — Unit, integration, invariant, numerical-reference, and concurrency tests.
- `samples/` — Example term sheets, market snapshots, curves, and demand observations.
- `evidence/` — Recorded verification results, benchmark data, and a sample report.
- `docs/` — Input specifications, mathematical conventions, and implementation documentation.
- `artifacts/` — Generated reports and data exports; excluded from Git.

## Testing and Numerical Precision

The project includes **82 automated tests**, covering pricing identities, schedule behavior, yield recovery, risk measures, input validation, and numerical-context isolation.

Calculations use finite Decimal precision with explicit tolerances. The yield solver defaults to an absolute price residual of `1e-20` per 100 of original face.

Benchmark results depend on instrument complexity, cache usage, runtime, and hardware. Recorded measurements and workload definitions are described in [benchmark interpretation](docs/BENCHMARKS.md).

## Model Limitations

- Callable, putable, floating-rate, inflation-linked, and default-contingent bonds are outside the current model.
- Ex-coupon entitlement, taxes, FX, and intraday payment-cutoff rules are not implemented.
- Back stubs and market-specific simple-interest final-period rules are not supported.
- Holiday calendars must be supplied; there is no built-in national calendar.
- Zero curves reject extrapolation beyond their supported range.
- Negative yields and zero rates are supported; negative contractual coupons are rejected.
- Demand-elasticity estimates are descriptive and do not establish causality.
- General pricing conventions may differ from the quotation rules of a particular exchange.

Accrued interest around shifted payment dates follows the receipt-based convention documented in [mathematical conventions](docs/MATHEMATICS.md).

## Documentation

- [Input contract](docs/INPUTS.md)
- [Mathematical conventions](docs/MATHEMATICS.md)
- [Benchmark interpretation](docs/BENCHMARKS.md)
- [Docker setup and troubleshooting](docs/DOCKER.md)
- [AI assistance and development audit](docs/AI-AUDIT.md)
