import json
import subprocess
import sys
import tempfile
import unittest
from dataclasses import replace
from datetime import date
from decimal import Decimal, localcontext
from pathlib import Path

from bondengine.curve import ZeroCurve
from bondengine.demand import fit_demand
from bondengine.io import dumps, evaluate, load_json, parse_market, save_csv
from bondengine.models import Bond
from bondengine.numeric import CONTEXT
from bondengine.pricing import price

D = Decimal
ROOT = Path(__file__).resolve().parents[1]


class TestCurveDemandIO(unittest.TestCase):
    def setUp(self):
        self.ctx=localcontext(CONTEXT)
        self.ctx.__enter__()
        self.curve=ZeroCurve("2024-01-01",(("2025-01-01",".06"),("2030-01-01",".06")),max_age_days=366)
        self.bond=Bond("CURVE","2024-01-01","2029-01-01",coupon=".08",yield_day_count="ACT/365F")

    def tearDown(self):
        self.ctx.__exit__(None,None,None)

    def test_curve_exact_node(self):
        expected=(-D(".06")*D(366)/365).exp()
        self.assertEqual(self.curve.discount(date(2024,1,1),date(2025,1,1)),expected)

    def test_curve_discount_between_dates(self):
        self.assertEqual(self.curve.discount(date(2024,6,1),date(2025,1,1)),(-D(".06")*214/365).exp())

    def test_curve_log_linear_midpoint(self):
        curve=ZeroCurve("2024-01-01",(("2024-01-11",".04"),("2024-01-21",".08")))
        expected=(-D(".04")*10/365-D(".08")*20/365)/2
        self.assertLess(abs(curve.log_discount(date(2024,1,16))-expected),D("1e-48"))

    def test_curve_no_extrapolation(self):
        with self.assertRaises(ValueError):
            self.curve.discount(date(2024,1,1),date(2031,1,1))

    def test_stale_curve_rejected(self):
        with self.assertRaises(ValueError):
            replace(self.curve,max_age_days=0).discount(date(2024,1,2),date(2025,1,1))

    def test_future_curve_rejected(self):
        with self.assertRaises(ValueError):
            self.curve.discount(date(2023,12,31),date(2025,1,1))

    def test_duplicate_and_unsorted_nodes(self):
        for nodes in ((("2025-01-01",".05"),("2025-01-01",".06")),(("2026-01-01",".05"),("2025-01-01",".06"))):
            with self.subTest(nodes=nodes),self.assertRaises(ValueError):
                ZeroCurve("2024-01-01",nodes)

    def test_curve_negative_rate_allowed(self):
        curve=ZeroCurve("2024-01-01",(("2025-01-01","-.01"),))
        self.assertGreater(curve.discount(date(2024,1,1),date(2025,1,1)),1)

    def test_continuous_curve_matches_equivalent_periodic_yield(self):
        periodic=2*((D(".06")/2).exp()-1)
        a=price(self.bond,"2024-01-01",periodic)
        b=price(self.bond,"2024-01-01",curve=self.curve)
        self.assertLess(abs(a.dirty_amount-b.dirty_amount),D("1e-44"))

    def test_curve_risk_finite_difference(self):
        h=D(".000001")
        p=price(self.bond,"2024-01-01",curve=self.curve)
        low=price(self.bond,"2024-01-01",curve=self.curve.shifted(-h)).dirty_amount
        high=price(self.bond,"2024-01-01",curve=self.curve.shifted(h)).dirty_amount
        self.assertLess(abs((low-high)/(2*h)-p.modified_duration*p.dirty_amount),D("1e-7"))
        self.assertLess(abs((low-2*p.dirty_amount+high)/(h*h*p.dirty_amount)-p.convexity),D("1e-8"))

    def test_one_pricing_source_required(self):
        for kwargs in ({},{"yield_rate":".08","curve":self.curve}):
            with self.subTest(kwargs=kwargs),self.assertRaises(ValueError):
                price(self.bond,"2024-01-01",**kwargs)

    def test_known_demand_elasticity(self):
        points=[(D(p),D(10000)/(D(p)**2)) for p in (10,20,40,80)]
        fit=fit_demand(points)
        self.assertLess(abs(fit.elasticity+2),D("1e-45"))
        self.assertLess(abs(fit.r_squared-1),D("1e-45"))
        self.assertLess(abs(fit.predict("20")-25),D("1e-44"))

    def test_constant_demand(self):
        fit=fit_demand([("10","100"),("20","100"),("30","100")])
        self.assertEqual(fit.elasticity,0)
        self.assertEqual(fit.r_squared,1)

    def test_demand_invalid_samples(self):
        for points in ([("10","1")]*3,[("0","1"),("1","1"),("2","1")],[("1","2")]*2):
            with self.subTest(points=points),self.assertRaises(ValueError):
                fit_demand(points)

    def test_demand_extrapolation_rejected(self):
        fit=fit_demand([("10","100"),("20","50"),("30","30")])
        with self.assertRaises(ValueError):
            fit.predict("40")

    def test_json_decimal_strings_roundtrip(self):
        result=price(self.bond,"2024-01-01",".08")
        data=json.loads(dumps(result))
        self.assertEqual(D(data["dirty_amount"]),result.dirty_amount)
        self.assertIsInstance(data["dirty_amount"],str)

    def test_json_duplicate_keys_rejected(self):
        with tempfile.TemporaryDirectory(prefix=".test-", dir=ROOT) as directory:
            path=Path(directory)/"bad.json"
            path.write_text('{"x":1,"x":2}',encoding="utf8")
            with self.assertRaises(ValueError):
                load_json(path)

    def test_json_nonfinite_rejected(self):
        with tempfile.TemporaryDirectory(prefix=".test-", dir=ROOT) as directory:
            path=Path(directory)/"bad.json"
            path.write_text('{"x":NaN}',encoding="utf8")
            with self.assertRaises(ValueError):
                load_json(path)

    def test_json_fraction_does_not_round_through_binary_float(self):
        with tempfile.TemporaryDirectory(prefix=".test-", dir=ROOT) as directory:
            path=Path(directory)/"value.json"
            path.write_text('{"x":0.12345678901234567890123456789}',encoding="utf8")
            self.assertEqual(load_json(path)["x"],D("0.12345678901234567890123456789"))

    def test_market_schema_rejects_unknown_and_duplicate_ids(self):
        data=load_json(ROOT/"samples/market.json")
        data["unknown"]=1
        with self.assertRaises(ValueError):
            parse_market(data)
        del data["unknown"]
        data["bonds"].append(data["bonds"][0])
        with self.assertRaises(ValueError):
            parse_market(data)

    def test_missing_market_quote(self):
        data=load_json(ROOT/"samples/market.json")
        del data["yields"][data["bonds"][0]["id"]]
        with self.assertRaises(ValueError):
            evaluate(data)

    def test_sample_files_end_to_end(self):
        self.assertEqual(len(evaluate(load_json(ROOT/"samples/market.json"))),6)
        self.assertEqual(len(evaluate(load_json(ROOT/"samples/curve-market.json"))),1)

    def test_csv_formula_identifier_is_escaped(self):
        with tempfile.TemporaryDirectory(prefix=".test-", dir=ROOT) as directory:
            path=Path(directory)/"data.csv"
            result=price(replace(self.bond,id="=1+1"),"2024-01-01",".08")
            save_csv(path,[result])
            self.assertIn("'=1+1",path.read_text(encoding="utf8"))

    def test_cli_runs_from_another_working_directory(self):
        with tempfile.TemporaryDirectory(prefix=".test-", dir=ROOT) as directory:
            result=subprocess.run([sys.executable,str(ROOT/"run.py"),"price",str(ROOT/"samples/curve-market.json")],cwd=directory,capture_output=True,text=True,timeout=20)
            self.assertEqual(result.returncode,0,result.stderr)
            self.assertEqual(json.loads(result.stdout)[0]["bond_id"],"CURVE-FIXED")

    def test_cli_invalid_input_exits_nonzero(self):
        with tempfile.TemporaryDirectory(prefix=".test-", dir=ROOT) as directory:
            path=Path(directory)/"bad.json"
            path.write_text("{}",encoding="utf8")
            result=subprocess.run([sys.executable,str(ROOT/"run.py"),"price",str(path)],capture_output=True,text=True,timeout=20)
            self.assertEqual(result.returncode,2)
            self.assertIn("ERROR:",result.stderr)
            self.assertNotIn("Traceback",result.stderr)
