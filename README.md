# High-Precision Bond Pricing Engine

Problem 1 for the Yubi Engineering Campus Challenge. This repository implements fixed-rate bullet bond schedules, deterministic present-value pricing, configurable day-count fractions, yield-to-maturity inversion, and constant-elasticity demand scenarios. It has no third-party runtime dependencies.

## Run the sample evaluation

From this repository root, with Python 3.11 or newer:

```console
python -m src.bond_engine
```

The command reads `data/sample_bonds.csv`, prints clean and dirty prices, accrued interest, a yield round-trip, an illustrative demand result for a 1% price increase, and elapsed local runtime. It completes well within three minutes for the included sample. That one-run elapsed time is an execution check, not a statistically valid throughput benchmark.

## Run tests

```console
python -m unittest discover -s tests -v
```

## Container

```console
docker build -t yubi-bond-engine .
docker run --rm yubi-bond-engine
```

The container image is pinned to the Python 3.13.1 slim release family. No packages are installed at build or run time.

## Input schema

`sample_bonds.csv` is a small, synthetic and deterministic evaluation fixture. Rates are decimals (`0.05` means 5%), prices are per 100 units of face, and dates use ISO `YYYY-MM-DD`. `frequency` is the number of coupon periods per year (1, 2, 4, or 12). `yield_rate` is a nominal annual yield compounded at that frequency. Demand is a scenario calculation, not an order-routing recommendation.

## Supported scope and conventions

- Fixed-rate, non-negative coupon, bullet principal instruments; annual, semiannual, quarterly, or monthly coupons.
- Schedule generation works backward from maturity, preserves end-of-month dates, and represents a short initial stub when issue date does not align. Coupon amount is coupon rate times the configured day-count fraction times face value.
- Day counts: ACT/360, ACT/365F, ACT/ACT-ISDA, 30/360 US, and 30E/360. ACT/ACT-ISDA splits accrual at calendar-year boundaries. 30/360 US applies last-February and 31st-day adjustments; 30E/360 caps both day numbers at 30.
- Settlement is assumed to have no lag and must lie from issue through maturity. No business-day calendar, ex-coupon rule, holiday adjustment, amortization, floating coupon, embedded option, or tax treatment is modeled.
- Dirty price is the present value of remaining contractual cash flows using nominal yield divided by coupon frequency and a fractional-period exponent derived from the selected day-count convention. Clean price equals dirty price less accrued interest. ACT/ACT-ISDA plus fractional-period discounting is a declared engine convention; instrument-specific ICMA/market compounding rules should be added when a target market requires them.
- Yield inversion uses monotone bisection on the supported compounding domain. It favors predictable convergence over a derivative-based fast solver.
- The demand curve is `Q(P)=Q0*(P/P0)^(-e)` for non-negative elasticity `e`. It is an explicit constant-elasticity assumption and omits inventory, cross-price effects, market impact, and stochastic order flow.

## Design and performance notes

All bond inputs are immutable dataclasses and validated at construction. Cash-flow summation uses `math.fsum`; cash-flow order is fixed; there are no random values, live market calls, mutable global caches, or hidden defaults for the supplied convention fields. The implementation favors correctness and auditability over vectorized throughput. For evaluation, use a representative external dataset and report warm-up, repetitions, hardware, throughput, and latency percentiles before making scale claims. A next optimization step is to cache immutable schedules and batch-discount repeated curve/scenario queries after profiling.

The current interface takes one flat yield per bond. A production curve engine would store a dated curve, bootstrap or load discount factors with provenance, interpolate log discount factors, and independently validate curve monotonicity and compounding conventions. That extension is intentionally outside this compact solution.

## Repository map

```text
README.md
SUBMISSION.md
Dockerfile
src/bond_engine/    pricing, schedules, yield solver, demand model
data/               synthetic evaluation fixture
tests/              invariant and edge-case tests
```

