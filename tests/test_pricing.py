import random
import unittest
from concurrent.futures import ThreadPoolExecutor
from dataclasses import replace
from datetime import date, timedelta
from decimal import Decimal, ROUND_UP, getcontext, localcontext

from bondengine.dates import year_fraction
from bondengine.models import Bond
from bondengine.numeric import CONTEXT, decimal
from bondengine.pricing import clear_caches, discount_factor, dirty_only, price, yield_to_maturity
from bondengine.schedule import accrued_interest, build_schedule

D = Decimal


class TestPricing(unittest.TestCase):
    def setUp(self):
        self.ctx = localcontext(CONTEXT)
        self.ctx.__enter__()
        self.bond = Bond("TEST", "2024-01-01", "2029-01-01", face="100", coupon="0.08")

    def tearDown(self):
        self.ctx.__exit__(None, None, None)

    def test_par_at_coupon_yield(self):
        self.assertLess(abs(price(self.bond, "2024-01-01", "0.08").clean_per_100-100), D("1e-45"))

    def test_independent_geometric_annuity(self):
        y, n, c = D(".075")/2, 10, D(4)
        reference = c*(1-(1+y)**(-n))/y+100*(1+y)**(-n)
        self.assertLess(abs(price(self.bond, "2024-01-01", "0.075").dirty_amount-reference), D("1e-45"))

    def test_independent_float_oracle(self):
        reference = sum(4/(1+.075/2)**k for k in range(1,11))+100/(1+.075/2)**10
        self.assertAlmostEqual(float(price(self.bond, "2024-01-01", "0.075").dirty_amount), reference, places=11)

    def test_optimized_discount_against_80_digit_power(self):
        for y in (D("-.02"), D("0"), D(".08"), D("1.5")):
            for m in (1,2,4,12):
                for t in (D(".0123"),D("3.45678"),D("33.333333")):
                    actual=discount_factor(y,m,t)
                    with localcontext() as ctx:
                        ctx.prec=80
                        reference=(1+y/m)**(-m*t)
                    with self.subTest(y=y,m=m,t=t):
                        self.assertLess(abs(actual-reference),max(D("1e-46"),abs(reference)*D("1e-46")))

    def test_zero_coupon_analytic(self):
        b = replace(self.bond, coupon=D(0))
        self.assertLess(abs(price(b, "2024-01-01", ".07").dirty_amount-100/(1+D(".07")/2)**10), D("1e-45"))

    def test_zero_yield_sum_of_cashflows(self):
        self.assertEqual(price(self.bond, "2024-01-01", "0").dirty_amount, 140)

    def test_negative_yield(self):
        self.assertGreater(price(self.bond, "2024-01-01", "-0.01").dirty_amount, 140)

    def test_yield_domain(self):
        for y in ("-2", "-3", "NaN", "Infinity", "1000001"):
            with self.subTest(y=y), self.assertRaises(ValueError):
                price(self.bond, "2024-01-01", y)

    def test_clean_dirty_accrued_identity(self):
        p = price(self.bond, "2025-03-15", ".08")
        self.assertLess(abs(p.dirty_amount-p.clean_amount-p.accrued_amount), D("1e-45"))
        self.assertEqual(p.accrued_amount, 100*D(".08")*D(73)/(181*2))

    def test_settlement_on_coupon_excludes_payment(self):
        p = price(self.bond, "2025-01-01", ".08")
        self.assertEqual(len(p.cashflows), 8)
        self.assertEqual(p.accrued_amount, 0)
        self.assertTrue(all(f.payment > date(2025,1,1) for f,_,_,_ in p.cashflows))

    def test_maturity_value_is_zero(self):
        p = price(self.bond, "2029-01-01", ".08")
        self.assertEqual((p.dirty_amount,p.accrued_amount,p.dv01_amount), (0,0,0))
        self.assertIsNone(p.yield_price_elasticity)

    def test_before_issue_is_rejected(self):
        with self.assertRaises(ValueError):
            price(self.bond, "2023-12-31", ".08")

    def test_solver_roundtrip_long_intermediates_regression(self):
        # A former 40-significant-digit guard rejected the solver's 50-digit values.
        p = price(self.bond, "2025-03-15", ".07321")
        y = yield_to_maturity(self.bond, "2025-03-15", p.clean_per_100)
        self.assertLess(abs(y-D(".07321")), D("1e-20"))

    def test_solver_negative_yield(self):
        p = price(self.bond, "2025-03-15", "-.01")
        y = yield_to_maturity(self.bond, "2025-03-15", p.clean_per_100)
        self.assertLess(abs(y+D(".01")), D("1e-20"))

    def test_solver_zero_yield(self):
        y = yield_to_maturity(self.bond, "2024-01-01", "140")
        self.assertLess(abs(y), D("1e-20"))

    def test_solver_no_cashflows(self):
        with self.assertRaises(ValueError):
            yield_to_maturity(self.bond, "2030-01-01", "100")

    def test_solver_impossible_price(self):
        with self.assertRaises(ValueError):
            yield_to_maturity(self.bond, "2024-01-01", "-1")

    def test_solver_failure_is_explicit(self):
        with self.assertRaises(ValueError):
            yield_to_maturity(self.bond, "2024-01-01", "100", max_iterations=1)

    def test_analytic_duration_against_central_difference(self):
        y,h = D(".08"),D(".000001")
        p = price(self.bond, "2025-03-15", y)
        low,high = dirty_only(self.bond,"2025-03-15",y-h),dirty_only(self.bond,"2025-03-15",y+h)
        finite_difference = (low-high)/(2*h)
        self.assertLess(abs(finite_difference-p.modified_duration*p.dirty_amount), D("1e-7"))

    def test_analytic_convexity_against_central_difference(self):
        y,h = D(".08"),D(".000001")
        p = price(self.bond, "2025-03-15", y)
        low,high = dirty_only(self.bond,"2025-03-15",y-h),dirty_only(self.bond,"2025-03-15",y+h)
        self.assertLess(abs((low-2*p.dirty_amount+high)/(h*h*p.dirty_amount)-p.convexity), D("1e-8"))

    def test_dv01_units(self):
        p = price(self.bond, "2025-03-15", ".08")
        self.assertLess(abs(p.dv01_amount-p.dirty_amount*p.modified_duration*D(".0001")),D("1e-45"))

    def test_price_yield_elasticity_definition(self):
        p = price(self.bond, "2025-03-15", ".08")
        self.assertEqual(p.yield_price_elasticity,-D(".08")*p.modified_duration)

    def test_principal_conservation_amortizing(self):
        b = replace(self.bond, amortization=(("2026-01-01","25"),("2027-01-01","25")))
        schedule = build_schedule(b)
        self.assertEqual(sum(f.principal for f in schedule.flows),100)
        self.assertEqual(schedule.flows[-1].principal,50)
        self.assertEqual(schedule.flows[-1].coupon,2)

    def test_step_coupon(self):
        b = replace(self.bond, rate_steps=(("2026-01-01",".1"),))
        f = next(f for f in build_schedule(b).flows if f.start==date(2026,1,1))
        self.assertEqual(f.coupon,5)

    def test_midperiod_step_is_rejected(self):
        with self.assertRaises(ValueError):
            build_schedule(replace(self.bond,rate_steps=(("2026-02-01",".1"),)))

    def test_full_early_amortization_is_rejected(self):
        with self.assertRaises(ValueError):
            build_schedule(replace(self.bond,amortization=(("2026-01-01","100"),)))

    def test_long_front_stub_has_reference_subperiods(self):
        b = Bond("LONG","2024-03-01","2029-01-31",first_coupon="2025-01-31")
        f = build_schedule(b).flows[0]
        self.assertEqual(f.accrual_factor,D(152)/(182*2)+D(".5"))

    def test_short_front_stub(self):
        b = Bond("SHORT","2024-03-01","2029-01-31")
        self.assertEqual(build_schedule(b).flows[0].accrual_factor,D(152)/(182*2))

    def test_off_grid_first_coupon_is_rejected(self):
        with self.assertRaises(ValueError):
            build_schedule(replace(self.bond, first_coupon="2025-02-01"))

    def test_holiday_roll_does_not_change_coupon(self):
        b = Bond("ROLL","2023-08-31","2025-08-31",business_day="following")
        flow = build_schedule(b).flows[-1]
        self.assertEqual(flow.end,date(2025,8,31))
        self.assertEqual(flow.payment,date(2025,9,1))
        self.assertEqual(flow.coupon,4)

    def test_delayed_final_coupon_remains_receivable(self):
        b = Bond("ROLL","2023-08-31","2025-08-31",business_day="following")
        p = price(b,"2025-08-31",".08")
        self.assertEqual(len(p.cashflows),1)
        self.assertEqual(p.accrued_amount,4)
        self.assertGreater(p.dirty_amount,0)

    def test_early_paid_coupon_has_no_accrued_receivable(self):
        b = Bond("ROLL","2023-08-31","2025-08-31",business_day="preceding")
        p = price(b,"2025-08-29",".08")
        self.assertEqual(p.accrued_amount,0)
        self.assertEqual(p.dirty_amount,0)

    def test_foreign_decimal_context_cannot_change_result(self):
        baseline = price(self.bond,"2025-03-15",".08")
        with localcontext() as context:
            context.prec=6
            context.rounding=ROUND_UP
            clear_caches()
            actual = price(self.bond,"2025-03-15",".08")
        self.assertEqual(actual,baseline)

    def test_concurrent_context_isolation_and_determinism(self):
        expected = price(self.bond,"2025-03-15",".08")
        def work(index):
            getcontext().prec=6+index%8
            getcontext().rounding=ROUND_UP
            return price(self.bond,"2025-03-15",".08")
        clear_caches()
        with ThreadPoolExecutor(max_workers=8) as pool:
            self.assertTrue(all(p==expected for p in pool.map(work,range(100))))

    def test_generated_invariants_and_scaling(self):
        rng=random.Random(20261203)
        for i in range(80):
            maturity=date(2027+rng.randrange(25),rng.randrange(1,13),rng.randrange(1,29))
            b=Bond(f"R{i}",date(2024,1,1),maturity,coupon=D(rng.randrange(1600))/10000,frequency=rng.choice([1,2,4,12]))
            y=D(rng.randrange(-100,2000))/10000
            low=price(b,"2026-04-15",y)
            high=price(b,"2026-04-15",y+D(".001"))
            with self.subTest(i=i):
                self.assertGreater(low.dirty_amount,high.dirty_amount)
                self.assertGreaterEqual(low.convexity,0)
                self.assertLess(abs(low.clean_amount+low.accrued_amount-low.dirty_amount),D("1e-44"))
                self.assertEqual(sum(f.principal for f in build_schedule(b).flows),b.face)
                scaled=price(replace(b,face=b.face*7),"2026-04-15",y)
                self.assertLess(abs(scaled.dirty_amount-7*low.dirty_amount),D("1e-43"))

    def test_non_finite_and_float_inputs(self):
        for value in (float("nan"), .08, True, "NaN", "-Infinity"):
            with self.subTest(value=value),self.assertRaises(ValueError):
                decimal(value)

    def test_unsupported_term_fields_fail_closed(self):
        with self.assertRaises(ValueError):
            Bond.from_dict({"id":"X","issue":"2024-01-01","maturity":"2029-01-01","callable":True})

    def test_invalid_term_sheet_constraints(self):
        for changes in ({"frequency":True},{"frequency":3},{"face":"-1"},{"coupon":"-1"},
                        {"maturity":"2023-01-01"},{"coupon_day_count":"ACT/ACT"},
                        {"amortization":(("2026-01-01","101"),)},
                        {"rate_steps":(("2026-01-01",".1"),("2026-01-01",".2"))}):
            with self.subTest(changes=changes),self.assertRaises(ValueError):
                replace(self.bond,**changes)
