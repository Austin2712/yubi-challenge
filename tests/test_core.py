from datetime import date
import math
from pathlib import Path
import sys
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from bond_engine.core import (
    Bond, DayCount, Frequency, MarketQuote, accrued_interest, cash_flows,
    demand_at_price, payment_schedule, price_bond, solve_ytm, year_fraction,
)


class DayCountTests(unittest.TestCase):
    def test_actual_360(self):
        self.assertAlmostEqual(year_fraction(date(2024, 1, 1), date(2024, 7, 1), DayCount.ACT_360), 182 / 360)

    def test_actual_actual_splits_at_year_boundary(self):
        expected = 1 / 365 + 1 / 366
        self.assertAlmostEqual(year_fraction(date(2023, 12, 31), date(2024, 1, 2), DayCount.ACT_ACT_ISDA), expected)

    def test_30e_360(self):
        self.assertAlmostEqual(year_fraction(date(2024, 1, 31), date(2024, 2, 28), DayCount.THIRTY_E_360), 28 / 360)


class ScheduleAndPricingTests(unittest.TestCase):
    def setUp(self):
        self.bond = Bond("T1", date(2024, 1, 31), date(2026, 1, 31), 0.06,
                         Frequency.SEMIANNUAL, DayCount.THIRTY_E_360)

    def test_month_end_schedule_and_cashflows(self):
        schedule = payment_schedule(self.bond)
        self.assertEqual([end.day for _, end in schedule], [31, 31, 31, 31])
        self.assertEqual(len(cash_flows(self.bond)), 4)
        self.assertAlmostEqual(cash_flows(self.bond)[-1].amount, 103.0)

    def test_accrued_interest(self):
        self.assertAlmostEqual(accrued_interest(self.bond, date(2024, 4, 30)), 1.5)

    def test_price_clean_dirty_identity_and_yield_round_trip(self):
        settlement = date(2024, 4, 30)
        result = price_bond(self.bond, MarketQuote(settlement, 0.055))
        self.assertAlmostEqual(result.dirty_price - result.clean_price, result.accrued_interest)
        solved = solve_ytm(self.bond, settlement, result.clean_price)
        self.assertAlmostEqual(solved, 0.055, places=8)

    def test_yield_price_monotonicity(self):
        settlement = date(2024, 4, 30)
        low_yield = price_bond(self.bond, MarketQuote(settlement, 0.02)).clean_price
        high_yield = price_bond(self.bond, MarketQuote(settlement, 0.08)).clean_price
        self.assertGreater(low_yield, high_yield)

    def test_settlement_bounds(self):
        with self.assertRaises(ValueError):
            price_bond(self.bond, MarketQuote(date(2023, 12, 1), 0.05))


class DemandTests(unittest.TestCase):
    def test_unit_elasticity(self):
        self.assertAlmostEqual(demand_at_price(100, 100, 110, 1), 100 / 1.1)

    def test_zero_elasticity_is_constant(self):
        self.assertEqual(demand_at_price(50, 100, 120, 0), 50)

    def test_invalid_price(self):
        with self.assertRaises(ValueError):
            demand_at_price(1, 0, 100, 1)


if __name__ == "__main__":
    unittest.main()

