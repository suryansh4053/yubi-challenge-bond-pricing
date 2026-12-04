"""Strict JSON input and decimal-string output; no silent field fallbacks."""
import csv
import json
from dataclasses import asdict, is_dataclass
from datetime import date
from decimal import Decimal
from pathlib import Path

from .curve import ZeroCurve
from .dates import parse_date
from .models import Bond
from .numeric import decimal
from .pricing import price


def _pairs(pairs):
    result = {}
    for key, value in pairs:
        if key in result:
            raise ValueError(f"Duplicate JSON key: {key}")
        result[key] = value
    return result


def _constant(value):
    raise ValueError(f"Non-finite JSON number: {value}")


def load_json(path):
    path = Path(path)
    if path.stat().st_size > 20_000_000:
        raise ValueError("Input exceeds the 20 MB limit")
    return json.loads(path.read_text(encoding="utf-8-sig"), parse_float=Decimal,
                      parse_constant=_constant, object_pairs_hook=_pairs)


def serializable(value):
    if isinstance(value, Decimal):
        return str(value)
    if isinstance(value, date):
        return value.isoformat()
    if is_dataclass(value):
        return serializable(asdict(value))
    if isinstance(value, dict):
        return {str(k): serializable(v) for k, v in value.items()}
    if isinstance(value, (tuple, list)):
        return [serializable(v) for v in value]
    return value


def dumps(value):
    return json.dumps(serializable(value), indent=2, ensure_ascii=True, allow_nan=False) + "\n"


def save_json(path, value):
    Path(path).parent.mkdir(parents=True, exist_ok=True)
    Path(path).write_text(dumps(value), encoding="utf-8")


def parse_market(data):
    if not isinstance(data, dict) or set(data) - {"settlement", "bonds", "yields", "curve", "description"}:
        raise ValueError("Unknown market fields or invalid market object")
    if "settlement" not in data or "bonds" not in data:
        raise ValueError("Market requires settlement and bonds")
    settlement = parse_date(data["settlement"])
    if not isinstance(data["bonds"], list) or not 1 <= len(data["bonds"]) <= 10000:
        raise ValueError("Market requires 1-10000 bonds")
    bonds = [Bond.from_dict(b) for b in data["bonds"]]
    ids = [b.id for b in bonds]
    if len(set(ids)) != len(ids):
        raise ValueError("Duplicate bond ids")
    if ("yields" in data) == ("curve" in data):
        raise ValueError("Market requires exactly one of yields or curve")
    if "curve" in data:
        return settlement, bonds, None, ZeroCurve.from_dict(data["curve"])
    if not isinstance(data["yields"], dict) or set(data["yields"]) != set(ids):
        raise ValueError("Yield ids must match the bond ids exactly")
    yields = {key: decimal(value, "yield") for key, value in data["yields"].items()}
    return settlement, bonds, yields, None


def evaluate(data):
    settlement, bonds, yields, curve = parse_market(data)
    return [price(b, settlement, yields[b.id] if yields else None, curve) for b in bonds]


def save_csv(path, results):
    fields = [k for k in serializable(results[0]) if k != "cashflows"]
    with Path(path).open("w", newline="", encoding="utf-8") as stream:
        writer = csv.DictWriter(stream, fieldnames=fields)
        writer.writeheader()
        for item in results:
            row = {k: v for k, v in serializable(item).items() if k != "cashflows"}
            # Prevent spreadsheet formulas from untrusted instrument identifiers.
            for key in ("bond_id", "currency", "method"):
                if isinstance(row[key], str) and row[key].startswith(("=", "+", "-", "@", "\t", "\r")):
                    row[key] = "'" + row[key]
            writer.writerow(row)
