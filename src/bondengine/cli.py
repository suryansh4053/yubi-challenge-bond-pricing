import argparse
import hashlib
import json
import platform
import sys
import unittest
from decimal import Decimal, DecimalException
from pathlib import Path
from time import perf_counter

from .benchmark import run_benchmark
from .demand import fit_demand
from .io import dumps, evaluate, load_json, parse_market, save_csv, save_json
from .numeric import precise
from .pricing import price, yield_to_maturity
from .report import render_report


def test_suite(root):
    suite = unittest.defaultTestLoader.discover(str(root / "tests"))
    result = unittest.TextTestRunner(verbosity=2).run(suite)
    if not result.wasSuccessful():
        raise ValueError("Verification failed; demo not generated")
    return result.testsRun


@precise
def demo(root, output, iterations):
    output.mkdir(parents=True, exist_ok=True)
    data = load_json(root / "samples/market.json")
    results = evaluate(data)
    settlement, bonds, yields, _ = parse_market(data)
    scenarios = [{"shift_bps": shift,
                  "clean_per_100": price(bonds[0], settlement, yields[bonds[0].id] + Decimal(shift)/10000).clean_per_100}
                 for shift in (-200, -100, -50, 0, 50, 100, 200)]
    recovered = {b.id: yield_to_maturity(b, settlement, v.clean_per_100)
                 for b, v in zip(bonds, results)}
    benchmark = run_benchmark(iterations)
    demand = fit_demand(load_json(root / "samples/demand.json")["observations"])
    save_json(output / "valuations.json", results)
    save_csv(output / "valuations.csv", results)
    save_json(output / "curve-valuations.json", evaluate(load_json(root / "samples/curve-market.json")))
    save_json(output / "scenarios.json", scenarios)
    save_json(output / "yield-roundtrips.json", {"input_yields": yields, "recovered_yields": recovered})
    save_json(output / "demand-fit.json", demand)
    save_json(output / "benchmark.json", benchmark)
    render_report(output / "report.html", results, scenarios, benchmark, demand)
    manifest = {"engine": "1.0.0", "python": platform.python_version(), "reference_python": "3.12.16",
                "inputs_sha256": {p.name: hashlib.sha256(p.read_bytes()).hexdigest() for p in sorted((root / "samples").glob("*.json"))},
                "scope": "Synthetic samples; no live market data", "outputs": ["benchmark.json", "curve-valuations.json", "demand-fit.json", "manifest.json", "report.html", "scenarios.json", "valuations.csv", "valuations.json", "yield-roundtrips.json"]}
    save_json(output / "manifest.json", manifest)
    print(f"Demo complete: {output / 'report.html'}")
    print(f"{len(results)} term sheets priced; yields recovered; curve valuation and demand fit exported.")


def main(root):
    parser = argparse.ArgumentParser(description="PrecisionBond: reproducible fixed-income analytics")
    sub = parser.add_subparsers(dest="command")
    for name in ("verify", "demo"):
        command = sub.add_parser(name)
        command.add_argument("--out", type=Path, default=root / "artifacts")
        command.add_argument("--iterations", type=int, default=100)
    sub.add_parser("test")
    command = sub.add_parser("price")
    command.add_argument("market", type=Path)
    command.add_argument("--output", type=Path)
    command = sub.add_parser("yield")
    command.add_argument("market", type=Path)
    command.add_argument("--bond", required=True)
    command.add_argument("--clean-price", required=True, help="Price per 100 original face")
    command = sub.add_parser("benchmark")
    command.add_argument("--iterations", type=int, default=1000)
    command.add_argument("--output", type=Path)
    command = sub.add_parser("demand")
    command.add_argument("input", type=Path)
    args = parser.parse_args()
    begin = perf_counter()
    try:
        if args.command is None:
            count = test_suite(root)
            demo(root, root / "artifacts", 100)
            print(f"PASS: {count} tests; full verification took {perf_counter()-begin:.2f}s")
        elif args.command == "test":
            test_suite(root)
        elif args.command in ("verify", "demo"):
            count = test_suite(root) if args.command == "verify" else None
            demo(root, args.out, args.iterations)
            if count is not None:
                print(f"PASS: {count} tests; full verification took {perf_counter()-begin:.2f}s")
        elif args.command == "price":
            results = evaluate(load_json(args.market))
            if args.output:
                save_json(args.output, results)
            else:
                print(dumps(results), end="")
        elif args.command == "yield":
            settlement, bonds, _, _ = parse_market(load_json(args.market))
            bond = next((b for b in bonds if b.id == args.bond), None)
            if bond is None:
                raise ValueError(f"Unknown bond: {args.bond}")
            print(dumps({"bond_id": bond.id, "yield": yield_to_maturity(bond, settlement, args.clean_price)}), end="")
        elif args.command == "benchmark":
            result = run_benchmark(args.iterations)
            if args.output:
                save_json(args.output, result)
            else:
                print(dumps(result), end="")
        elif args.command == "demand":
            record = load_json(args.input)
            if not isinstance(record, dict) or set(record) - {"description", "observations"}:
                raise ValueError("Demand input requires an observations object")
            print(dumps(fit_demand(record["observations"])), end="")
        return 0
    except (ValueError, OSError, KeyError, TypeError, DecimalException, OverflowError, RecursionError) as exc:
        print(f"ERROR: {exc}", file=sys.stderr)
        return 2
