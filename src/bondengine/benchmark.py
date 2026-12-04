"""Measured cold, warm and dynamic workloads; no external timing claims."""
import hashlib
import math
import os
import platform
import random
import statistics
import sys
from decimal import Decimal
from time import perf_counter_ns

from .models import Bond
from .numeric import precise
from .pricing import clear_caches, dirty_only, price


def summarize(samples):
    ordered = sorted(samples)
    def percentile(p):
        return ordered[max(0, math.ceil(len(ordered) * p) - 1)] / 1000
    mean = statistics.mean(samples)
    half = 1.96 * statistics.stdev(samples) / math.sqrt(len(samples)) if len(samples) > 1 else 0
    return {"operations": len(samples), "throughput_per_second": 1e9 / mean,
            "p50_us": percentile(.50), "p95_us": percentile(.95), "p99_us": percentile(.99),
            "mean_us": mean / 1000, "approx_mean_95pct_ci_us": [(mean-half)/1000, (mean+half)/1000]}


@precise
def run_benchmark(iterations=1000, seed=731):
    if type(iterations) is not int or not 20 <= iterations <= 100000:
        raise ValueError("Benchmark iterations must be in [20, 100000]")
    randomizer = random.Random(seed)
    settlement = "2026-04-15"
    bonds = [Bond(f"BENCH-{i:02}", "2024-01-31", f"{2028+i%23}-01-31",
                  coupon=Decimal(randomizer.randrange(0, 1400))/10000,
                  frequency=(1, 2, 4, 12)[i % 4]) for i in range(40)]
    cases = [(bonds[i % len(bonds)], Decimal(randomizer.randrange(-50, 1800))/10000)
             for i in range(iterations)]
    results, checksum = {}, hashlib.sha256()
    for name, reuse, cold, full in (("cold_dynamic_full", False, True, True),
                                    ("warm_repeated_full", True, False, True),
                                    ("warm_dynamic_full", False, False, True),
                                    ("warm_dynamic_price_only", False, False, False)):
        clear_caches()
        if not cold:
            for bond, rate in cases[:40]:
                price(bond, settlement, rate)
        samples = []
        for index, (bond, rate) in enumerate(cases):
            if reuse:
                bond, rate = cases[0]
            if cold:
                clear_caches()  # Cache reset overhead excluded from operation timing.
            begin = perf_counter_ns()
            value = price(bond, settlement, rate).dirty_amount if full else dirty_only(bond, settlement, rate)
            samples.append(perf_counter_ns() - begin)
            checksum.update(str(value).encode("ascii"))
        results[name] = summarize(samples)
    return {"python": sys.version.split()[0], "implementation": platform.python_implementation(),
            "platform": platform.platform(), "machine": platform.machine(),
            "processor": platform.processor(), "logical_cpus": os.cpu_count(), "decimal_precision": 50,
            "seed": seed, "bond_count": len(bonds), "iterations_per_workload": iterations,
            "settlement": settlement, "workloads": results, "checksum_sha256": checksum.hexdigest(),
            "methodology": "Single process; perf_counter_ns per operation; deterministic synthetic inputs; "
                           "1-12 coupons/year; 2-25 year remaining maturities; negative/positive yields. "
                           "Cold resets excluded; warm dynamic prewarms first 40 cases. Full includes risk and "
                           "cash-flow detail; price_only excludes those. No disk IO in timed interval. "
                           "CI is a normal approximation over dependent observations, not a capacity guarantee."}
