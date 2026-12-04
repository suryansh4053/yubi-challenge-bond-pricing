import unittest
from datetime import date
from decimal import Decimal, localcontext

from bondengine.dates import adjust_date, parse_date, shift_months, year_fraction
from bondengine.numeric import CONTEXT

D = Decimal


class TestDates(unittest.TestCase):
    def setUp(self):
        self.ctx = localcontext(CONTEXT)
        self.ctx.__enter__()

    def tearDown(self):
        self.ctx.__exit__(None, None, None)

    def test_actual_360_leap(self):
        self.assertEqual(year_fraction(date(2024, 2, 1), date(2024, 3, 1), "ACT/360"), D(29)/360)

    def test_actual_365_fixed(self):
        self.assertEqual(year_fraction(date(2024, 1, 1), date(2025, 1, 1), "ACT/365F"), D(366)/365)

    def test_isda_spans_leap_boundary(self):
        self.assertEqual(year_fraction(date(2023, 12, 15), date(2024, 2, 15), "ACT/ACT-ISDA"), D(17)/365+D(45)/366)

    def test_isda_whole_years(self):
        self.assertEqual(year_fraction(date(2023, 1, 1), date(2025, 1, 1), "ACT/ACT-ISDA"), D(2))

    def test_30e_february_is_not_isda(self):
        self.assertEqual(year_fraction(date(2024, 2, 29), date(2024, 3, 31), "30E/360"), D(31)/360)

    def test_30e_clips_31(self):
        self.assertEqual(year_fraction(date(2024, 1, 31), date(2024, 7, 31), "30E/360"), D(".5"))

    def test_icma_long_stub(self):
        refs = ((date(2024, 1, 31), date(2024, 7, 31)), (date(2024, 7, 31), date(2025, 1, 31)))
        actual = year_fraction(date(2024, 3, 1), date(2025, 1, 31), "ACT/ACT-ICMA", refs, 2)
        self.assertEqual(actual, D(152)/(182*2)+D(".5"))

    def test_icma_missing_reference_rejected(self):
        with self.assertRaises(ValueError):
            year_fraction(date(2024, 1, 1), date(2025, 1, 1), "ACT/ACT-ICMA")

    def test_icma_overlapping_reference_rejected(self):
        refs = ((date(2024, 1, 1), date(2024, 7, 1)),)*2
        with self.assertRaises(ValueError):
            year_fraction(date(2024, 1, 1), date(2024, 7, 1), "ACT/ACT-ICMA", refs)

    def test_reversed_dates(self):
        with self.assertRaises(ValueError):
            year_fraction(date(2025, 1, 1), date(2024, 1, 1), "ACT/360")

    def test_same_date(self):
        self.assertEqual(year_fraction(date(2024, 1, 1), date(2024, 1, 1), "ACT/360"), 0)

    def test_unknown_convention_even_for_empty_interval(self):
        with self.assertRaises(ValueError):
            year_fraction(date(2024, 1, 1), date(2024, 1, 1), "ACT/ACT")

    def test_maturity_anchor_prevents_drift(self):
        anchor = date(2024, 8, 30)
        self.assertEqual(shift_months(anchor, -6, False), date(2024, 2, 29))
        self.assertEqual(shift_months(anchor, -12, False), date(2023, 8, 30))

    def test_eom_anchor(self):
        self.assertEqual(shift_months(date(2024, 2, 29), 6, True), date(2024, 8, 31))

    def test_following_skips_holiday(self):
        self.assertEqual(adjust_date(date(2024, 8, 31), "following", {date(2024, 9, 2)}), date(2024, 9, 3))

    def test_modified_following_stays_in_month(self):
        self.assertEqual(adjust_date(date(2024, 8, 31), "modified_following"), date(2024, 8, 30))

    def test_preceding(self):
        self.assertEqual(adjust_date(date(2024, 9, 1), "preceding"), date(2024, 8, 30))

    def test_date_format_is_strict(self):
        with self.assertRaises(ValueError):
            parse_date("20240101")

    def test_supported_date_range(self):
        with self.assertRaises(ValueError):
            parse_date("1800-01-01")
