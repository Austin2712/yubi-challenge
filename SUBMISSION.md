# Submission Header

**Submission Header:** Problem 1 - High-Precision Bond Pricing Engine  
**Candidate Name:** Ayush Kamal  
**Institution & Roll Identifier:** VIT Bhopal University | 23BAI11372  
**GitHub Repository Link:** https://github.com/Austin2712/yubi-challenge  
**Target Commit Hash:** e97dbf6e25d2b51f30652631477d121e6da56ba6

## 1. Problem Definition

The task is to produce deterministic prices from bond terms and market yields while handling coupon schedules, day-count conventions, and a simple demand response to price changes. It must be reproducible: identical inputs yield identical cash flows and prices, and assumptions are explicit.

## 2. Solution Approach with Use Case

An analyst supplies a bond's issue and maturity dates, coupon, frequency, face, day-count convention, settlement date, and yield. The engine builds the contractual cash flows, discounts those after settlement, and reports dirty price, accrued interest, and clean price. A bisection solver recovers the yield from a clean price. A separate scenario function estimates demand after a price change under a stated constant-elasticity model.

The design chooses a small standard-library-only core for reproducible installation and review. Bisection is slower than Newton iteration but does not need a derivative or a starting guess. Backward schedule construction anchors payments at maturity and supports end-of-month dates and a short first coupon period. Flat-yield pricing keeps the assignment runnable with its sample data; a curve bootstrapping service would add external data and convention choices that this brief does not define.

## 3. User Interface Design

The first interface is a deterministic CSV fixture and one command: `python -m src.bond_engine`. It prints identifier, clean price, dirty price, accrued interest, implied yield, and illustrative demand at a 1% higher price. This gives a reviewer a fast reproducible path without requiring credentials, a database, or a market feed.

## 4. System Architecture & Technical Approach

`src/bond_engine/core.py` contains immutable validated input/result records, coupon schedules, five day-count conventions, present-value pricing, yield inversion, and demand response. The command-line entry point parses ISO dates and CSV values. `data/sample_bonds.csv` is synthetic and fixed. The test suite exercises day-count calculations, month-end schedules, accrued interest, price/yield inversion, monotonicity, settlement bounds, and demand behavior.

For each remaining cash flow, price is the sum of cash flow divided by `(1 + y/f) ** (f * t)`, where `f` is coupon frequency and `t` is the configured day-count year fraction from settlement. Clean price is dirty price less accrued interest. The demand model is `Q0 * (P/P0)^(-e)`. All input rates are decimal fractions and prices are per 100 face in the sample.

## 5. Invariants, Consistency & Edge Conditions

Dates must be ordered; settlement must fall between issue and maturity; coupon, face, yield, and demand inputs must be finite and in their valid domains. A clean price is dirty price minus accrued interest. For positive fixed cash flows, price decreases as yield increases. Schedule dates remain anchored to maturity, and the final cash flow includes principal exactly once. Tests cover month-end dates, a leap-year boundary in ACT/ACT-ISDA, negative/invalid domain inputs, and round-trip pricing.

The implementation explicitly assumes no settlement lag, holiday calendar, ex-coupon period, amortization, floating coupon, embedded option, or tax. ACT/ACT-ISDA with fractional-period yield discounting is the declared engine convention; production instruments may require ACT/ACT-ICMA or another market-specific compounding rule. The demand curve omits inventory, cross-price effects, and market impact.

## 6. Empirical Benchmarks & Performance Metrics

The included command reports one local elapsed time for three synthetic bonds and completes far below the three-minute limit. That value is only an execution sanity check; it is not a validated throughput or latency benchmark. No production dataset, hardware target, or latency SLO was supplied. A fair benchmark should record machine and Python version, warm-up, repeated runs, bond count and schedule sizes, median and tail latency, and throughput under representative workload before setting performance claims.

## 7. Trade-Off Analysis & Scalability Limits

`math.fsum` improves stable summation, and all computations are pure and request-local. The core prioritizes auditable conventions over vectorization. Current pricing is per bond and uses one flat yield; repeated date schedule construction and Python-level discount loops are the principal costs. At 10x volume, profile first, then cache immutable schedule templates and batch common-date discounting. If market curves are introduced, persist curve source and timestamp, interpolate discount factors under a chosen convention, and validate curve shape. Do not infer demand parameters from the synthetic fixture.

## 8. AI Assistance Audit Log (Mandatory)

AI assistance was used to draft the initial architecture, implementation, tests, and documentation. During code review, I checked the date schedule around month ends and added an explicit end-of-month anchor, then added tests for month-end flows, leap-year ACT/ACT splitting, clean/dirty identity, yield inversion, and invalid settlement. These tests are the empirical check for those assumptions; the engine's stated unsupported conventions remain outside the tested scope. No external market data or third-party AI coding utility was used.

