"""Bond cash-flow generation and fixed-rate bullet bond analytics.

Rates are decimal fractions (0.05 == 5%). Prices are currency units per 100
face value. The engine intentionally uses only the Python standard library.
"""

from __future__ import annotations

from dataclasses import dataclass
from datetime import date
from enum import Enum
import calendar
import math


class DayCount(str, Enum):
    ACT_360 = "ACT/360"
    ACT_365F = "ACT/365F"
    ACT_ACT_ISDA = "ACT/ACT-ISDA"
    THIRTY_360_US = "30/360-US"
    THIRTY_E_360 = "30E/360"


class Frequency(int, Enum):
    ANNUAL = 1
    SEMIANNUAL = 2
    QUARTERLY = 4
    MONTHLY = 12


@dataclass(frozen=True)
class Bond:
    identifier: str
    issue_date: date
    maturity_date: date
    coupon_rate: float
    frequency: Frequency = Frequency.SEMIANNUAL
    day_count: DayCount = DayCount.ACT_ACT_ISDA
    face_value: float = 100.0

    def __post_init__(self) -> None:
        if not self.identifier.strip():
            raise ValueError("identifier must not be empty")
        if self.maturity_date <= self.issue_date:
            raise ValueError("maturity_date must be after issue_date")
        if not math.isfinite(self.coupon_rate) or self.coupon_rate < 0:
            raise ValueError("coupon_rate must be a finite non-negative decimal")
        if not math.isfinite(self.face_value) or self.face_value <= 0:
            raise ValueError("face_value must be finite and positive")
        if self.frequency not in tuple(Frequency):
            raise ValueError("frequency must be annual, semiannual, quarterly, or monthly")


@dataclass(frozen=True)
class MarketQuote:
    settlement_date: date
    yield_rate: float
    clean_market_price: float | None = None


@dataclass(frozen=True)
class CashFlow:
    accrual_start: date
    payment_date: date
    amount: float


@dataclass(frozen=True)
class PriceResult:
    identifier: str
    clean_price: float
    dirty_price: float
    accrued_interest: float
    cash_flow_count: int


def _add_months(d: date, months: int, anchor_eom: bool) -> date:
    month_index = d.year * 12 + (d.month - 1) + months
    year, month0 = divmod(month_index, 12)
    month = month0 + 1
    last = calendar.monthrange(year, month)[1]
    day = last if anchor_eom else min(d.day, last)
    return date(year, month, day)


def payment_schedule(bond: Bond) -> tuple[tuple[date, date], ...]:
    """Return accrual periods, built backward from maturity; supports a short front stub."""
    months = 12 // int(bond.frequency)
    anchor_eom = bond.maturity_date.day == calendar.monthrange(
        bond.maturity_date.year, bond.maturity_date.month
    )[1]
    reverse_dates = [bond.maturity_date]
    cursor = bond.maturity_date
    while True:
        prior = _add_months(cursor, -months, anchor_eom)
        if prior <= bond.issue_date:
            reverse_dates.append(bond.issue_date)
            break
        reverse_dates.append(prior)
        cursor = prior
    dates = list(reversed(reverse_dates))
    return tuple(zip(dates[:-1], dates[1:]))


def year_fraction(start: date, end: date, convention: DayCount) -> float:
    if end < start:
        return -year_fraction(end, start, convention)
    if end == start:
        return 0.0
    if convention is DayCount.ACT_360:
        return (end - start).days / 360.0
    if convention is DayCount.ACT_365F:
        return (end - start).days / 365.0
    if convention is DayCount.ACT_ACT_ISDA:
        total = 0.0
        cursor = start
        while cursor < end:
            next_year = date(cursor.year + 1, 1, 1)
            segment_end = min(end, next_year)
            denominator = 366.0 if calendar.isleap(cursor.year) else 365.0
            total += (segment_end - cursor).days / denominator
            cursor = segment_end
        return total
    d1, d2 = start.day, end.day
    if convention is DayCount.THIRTY_E_360:
        d1, d2 = min(d1, 30), min(d2, 30)
    elif convention is DayCount.THIRTY_360_US:
        start_last_feb = start.month == 2 and d1 == calendar.monthrange(start.year, 2)[1]
        end_last_feb = end.month == 2 and d2 == calendar.monthrange(end.year, 2)[1]
        if start_last_feb:
            d1 = 30
        if end_last_feb and start_last_feb:
            d2 = 30
        if d1 == 31:
            d1 = 30
        if d2 == 31 and d1 >= 30:
            d2 = 30
    else:
        raise ValueError(f"unsupported day-count convention: {convention}")
    return ((end.year - start.year) * 360 + (end.month - start.month) * 30 + d2 - d1) / 360.0


def cash_flows(bond: Bond) -> tuple[CashFlow, ...]:
    result = []
    for start, payment in payment_schedule(bond):
        coupon = bond.face_value * bond.coupon_rate * year_fraction(start, payment, bond.day_count)
        principal = bond.face_value if payment == bond.maturity_date else 0.0
        result.append(CashFlow(start, payment, coupon + principal))
    return tuple(result)


def accrued_interest(bond: Bond, settlement: date) -> float:
    if settlement < bond.issue_date or settlement > bond.maturity_date:
        raise ValueError("settlement_date must be between issue and maturity")
    for start, end in payment_schedule(bond):
        if start <= settlement < end:
            if settlement == start:
                return 0.0
            return bond.face_value * bond.coupon_rate * year_fraction(start, settlement, bond.day_count)
    if settlement == bond.maturity_date:
        return 0.0
    raise ValueError("settlement date falls outside the coupon schedule")


def price_bond(bond: Bond, quote: MarketQuote) -> PriceResult:
    y, settlement = quote.yield_rate, quote.settlement_date
    if not math.isfinite(y) or y <= -float(bond.frequency):
        raise ValueError("yield_rate must be finite and greater than -frequency")
    if settlement < bond.issue_date or settlement > bond.maturity_date:
        raise ValueError("settlement_date must be between issue and maturity")
    flows = [cf for cf in cash_flows(bond) if cf.payment_date > settlement]
    if not flows:
        return PriceResult(bond.identifier, 0.0, 0.0, 0.0, 0)
    f = int(bond.frequency)
    base = 1.0 + y / f
    dirty = math.fsum(cf.amount / (base ** (f * year_fraction(settlement, cf.payment_date, bond.day_count))) for cf in flows)
    accrued = accrued_interest(bond, settlement)
    return PriceResult(bond.identifier, dirty - accrued, dirty, accrued, len(flows))


def solve_ytm(bond: Bond, settlement: date, target_clean_price: float,
              tolerance: float = 1e-11, max_iterations: int = 200) -> float:
    """Solve annual nominal yield by monotone bisection over the positive base domain."""
    if not math.isfinite(target_clean_price) or target_clean_price <= 0:
        raise ValueError("target_clean_price must be finite and positive")
    if not (0 < tolerance < 1) or max_iterations <= 0:
        raise ValueError("invalid solver tolerance or iteration limit")
    low = -float(bond.frequency) + 1e-10
    high = 1.0
    price_low = price_bond(bond, MarketQuote(settlement, low)).clean_price
    price_high = price_bond(bond, MarketQuote(settlement, high)).clean_price
    while price_high > target_clean_price and high < 1e6:
        high = high * 2.0 + 1.0
        price_high = price_bond(bond, MarketQuote(settlement, high)).clean_price
    if target_clean_price >= price_low:
        raise ValueError("target price is outside the supported yield bracket")
    for _ in range(max_iterations):
        mid = (low + high) / 2.0
        price_mid = price_bond(bond, MarketQuote(settlement, mid)).clean_price
        if abs(price_mid - target_clean_price) <= tolerance:
            return mid
        if price_mid > target_clean_price:
            low = mid
        else:
            high = mid
    return (low + high) / 2.0


def demand_at_price(reference_quantity: float, reference_price: float,
                    scenario_price: float, elasticity: float) -> float:
    """Constant-elasticity demand: Q(P)=Q0*(P/P0)^(-elasticity)."""
    values = (reference_quantity, reference_price, scenario_price, elasticity)
    if any(not math.isfinite(v) for v in values):
        raise ValueError("demand inputs must be finite")
    if reference_quantity < 0 or reference_price <= 0 or scenario_price <= 0 or elasticity < 0:
        raise ValueError("quantity must be non-negative; prices positive; elasticity non-negative")
    if reference_quantity == 0:
        return 0.0
    return reference_quantity * math.exp(-elasticity * math.log(scenario_price / reference_price))

