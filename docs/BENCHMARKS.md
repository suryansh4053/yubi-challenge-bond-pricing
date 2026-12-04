# Performance evidence and interpretation

The canonical recorded run is `evidence/benchmark.json`. Reproduce the workload with:

```sh
python run.py benchmark --iterations 1000 --output artifacts/benchmark.json
```

The benchmark uses one process, CPython 3.12.16, 50-digit Decimal arithmetic, `perf_counter_ns`, 40 deterministic synthetic bonds and seed 731. Frequencies rotate through 1, 2, 4 and 12; maturities range from 2028 to 2050, viewed from settlement 2026-04-15. Rate quotes range from -0.0050 through 0.1799. No disk IO is included in operation timings. Environment: Windows 11 build 26200, AMD64, Intel64 family 6/model 191/stepping 2; 24 logical CPUs. This does not mean 24 workers were used.

## Recorded workloads

- **Cold dynamic full:** 1,000 valuations with all caches cleared before each timed operation. 362.00 valuations/s; p50 1.463 ms, p95 10.084 ms, p99 12.847 ms. Reset overhead is excluded. Schedule construction is included.
- **Warm repeated full:** the same first input is repeatedly evaluated after warm-up. 20,845.54 valuations/s; p50 0.0434 ms, p95 0.0637 ms, p99 0.1762 ms. This deliberately favorable case demonstrates reuse and must not be presented as changing-market throughput.
- **Warm dynamic full:** 40 term sheets with changing yield quotes; only the first 40 cases are prewarmed. 375.28 valuations/s; p50 1.392 ms, p95 10.706 ms, p99 13.133 ms. Risk and cash-flow detail are included.
- **Warm dynamic price-only:** same seeded cases, dirty present value only. 444.83 valuations/s; p50 1.137 ms, p95 8.950 ms, p99 11.673 ms. It excludes accrued interest, analytical risk and detail assembly.

These workloads include different coupon counts. Their mixed-distribution latency percentiles should not be interpreted as the distribution for one fixed instrument. Throughput is operation count divided by the sum of measured operation times, not wall-clock application throughput including parsing, warm-up and output generation.

## Measured optimization

`evidence/baseline-benchmark.json` records the earlier implementation before ICMA interval indexing and logarithm reuse. It used the same seed, workload generator, environment and 1,000 operations per workload. Its cold full throughput was 51.75/s and warm dynamic full throughput was 113.79/s. The corresponding final measured ratios are approximately 7.00x and 3.30x.

The earlier code scanned reference periods for each accrual/time calculation and evaluated fractional powers independently for each cash flow. The final implementation uses an indexed reference grid and one logarithm per yield base. This is a comparison of two local runs, not a randomized performance experiment: host scheduling, processor frequency and warm-up effects may contribute to differences. Preserved numerical-oracle tests guard correctness across the optimization. Different decimal operation order can change the last digit and therefore checksums.

## Statistical and reproducibility limits

JSON includes a normal-approximation 95% interval for mean latency: `mean +/- 1.96 * sample_sd / sqrt(n)`. Adjacent observations share cache and machine state, so independence is imperfect; the interval is descriptive, not a formal service-capacity confidence bound. P95/p99 use nearest-rank order statistics. Warm dynamic quotes may repeat by chance, so a minority can hit the discount-factor cache.

The checksum aggregates numerical results in workload order, not timings. Fixed inputs and a fixed runtime yield deterministic financial results; measured latency changes between runs. The sample one-command acceptance run, including 82 tests and the 100-operation demo benchmark, took 3.00 seconds locally. See `evidence/verification.txt` for the actual run log. The larger evidence run is separate from the default acceptance command.

## Ten-times-scale plan

Runtime increases with the number of unique payment times and yield quotes. Cache entry limits are 2,048 schedules, 2,048 ICMA reference indices, 8,192 prepared bond/settlement tuples, 8,192 logarithms, 65,536 discount factors and 32,768 curve log discounts. Entry size is variable: a monthly century-long instrument retains far more data than a short annual bond. Input limits are guards, not proof against every memory-pressure workload.

At ten times a sustained dynamic request rate, fractional Decimal exponentials remain the primary per-cash-flow arithmetic cost. Route instruments consistently to bounded process shards, batch quotes by market snapshot, keep schema validation at ingress, and measure resident memory and queue latency. For many new term sheets, schedule construction and cache churn also matter. Native decimal kernels or a verified lower-precision mode are possible later optimizations; no distributed or native implementation is claimed in this submission.
