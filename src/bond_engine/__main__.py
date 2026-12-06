from __future__ import annotations

import csv
from datetime import date
from pathlib import Path
import sys
import time

from .core import Bond, DayCount, Frequency, MarketQuote, demand_at_price, price_bond, solve_ytm


def main() -> int:
    data_path = Path(__file__).resolve().parents[2] / "data" / "sample_bonds.csv"
    rows = list(csv.DictReader(data_path.open(newline="", encoding="utf-8")))
    started = time.perf_counter()
    prices = []
    for row in rows:
        bond = Bond(
            identifier=row["identifier"],
            issue_date=date.fromisoformat(row["issue_date"]),
            maturity_date=date.fromisoformat(row["maturity_date"]),
            coupon_rate=float(row["coupon_rate"]),
            frequency=Frequency(int(row["frequency"])),
            day_count=DayCount(row["day_count"]),
            face_value=float(row["face_value"]),
        )
        settle = date.fromisoformat(row["settlement_date"])
        result = price_bond(bond, MarketQuote(settle, float(row["yield_rate"])))
        implied = solve_ytm(bond, settle, result.clean_price)
        demand = demand_at_price(float(row["reference_quantity"]), result.clean_price,
                                 result.clean_price * 1.01, float(row["elasticity"]))
        prices.append((bond, result, implied, demand))
    elapsed_ms = (time.perf_counter() - started) * 1000.0
    print("Bond Pricing Engine | sample evaluation")
    print("ID                 Clean       Dirty      Accrued   Implied YTM  Demand@+1%")
    for bond, result, implied, demand in prices:
        print(f"{bond.identifier:<18} {result.clean_price:10.6f} {result.dirty_price:11.6f} "
              f"{result.accrued_interest:10.6f} {implied:11.8%} {demand:12.4f}")
    print(f"Priced {len(prices)} bonds in {elapsed_ms:.3f} ms (single local run; not a benchmark claim).")
    return 0


if __name__ == "__main__":
    sys.exit(main())

