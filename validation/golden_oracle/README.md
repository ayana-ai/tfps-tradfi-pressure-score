# TFPS Coupling Golden Oracle — Repaired Time Contract

This directory contains the Python Golden Oracle used for TFPS
coupling parity, plus independently executable tests on **synthetic** inputs.

## What the Golden Oracle is

The coupling engine compares each TradFi factor's return (SPY, VIX, DXY,
US10Y) against the BTC benchmark return over the **same absolute time
interval**. The Golden Oracle is the reference implementation of that
interval alignment, used to verify that the Pine indicator's coupling pairs
match an independent computation (pair identity + return identity, not just
similar correlations).

## Files

| File | Role |
|---|---|
| `oracle_time_contract.py` | **Public core**: function-level extraction of the repaired alignment logic (variants A/B, contiguity gate, gap registry, exclusion codes). Pure stdlib, synthetic-testable. |
| `make_synthetic_oracle_inputs.py` | Deterministic **synthetic** scenario generator (fixed seeds; NO market data): :30-offset factor grid with a session gap, alternating :15/:30 VIX-style offsets, complete :00 DXY-style grid, limited-window BTC fine endpoints. |
| `test_golden_oracle_time_contract.py` | Executable tests (pytest + direct runner): time identity, non-consecutive exclusion, gap handling, pair-count reconciliation, numerical tolerance, **negative control** (the defective contract is proven non-time-identical), determinism. |
| `SUPERSEDED_ORIGINS.md` | Why the ORIGINAL defective oracle must not be presented as the current reference. |

## Run

From this directory:

```bash
python3 test_golden_oracle_time_contract.py     # direct runner
python3 -m pytest test_golden_oracle_time_contract.py -q   # pytest
```

Both must exit 0. The suite includes a fail-closed negative control: it
rebuilds the ORIGINAL defective measurement on the synthetic series and
asserts that it produces non-time-identical pairs across the session gap,
while the repaired contract produces zero such cases.

## Contract summary (what "repaired" means)

- **Variant A (session-intrabar):** `factor_return = ln(f_close/f_open)` vs
  BTC over the SAME `[f_open, f_close]`. Time-identical by construction.
- **Variant B (close-to-close):** `factor_return = ln(f_close/prev_close)`
  vs BTC over the SAME two absolute timestamps `[prev_close_time,
  f_close_time]`. Time-identical by construction.
- **Primary statistic:** ONLY contiguous, standard-duration (3600 s)
  intervals. Session gaps (overnight/weekend) are registered SEPARATELY and
  excluded — never zero-filled, never silently included.
- **Exclusions:** missing BTC endpoints produce explicit reason codes
  (`no_btc_at_start`, `no_btc_at_end`, `nonpositive_*`); counts reconcile
  (`total == primary + gap + excluded`).
- **Symbol identity (frozen oracle identity):** BATS:SPY, CBOE_DLY:VIX,
  TVC:DXY, TVC:US10Y, benchmark CRYPTO:BTCUSD. For exact parity, use the same effective feeds, time coverage and interval semantics. The current source defaults are AMEX:SPY / CBOE:VIX / CRYPTO:BTCUSD for those three roles.

## Evidence state

| Item | State |
|---|---|
| Repaired time contract (this core) | VERIFIED on synthetic inputs (executable tests, incl. negative control) |
| Real-data oracle results (archived R1 run) | VERIFIED in archive (2026-12); summarized archival results; raw exports are not distributed |
| Pine-vs-oracle pair parity (5m/15m/1h) | VERIFIED in archive (ALL MATCH, Convention B, tol 1e-9) — see the [coupling summary](../coupling_parity/README.md) and [timeframe summary](../timeframe_parity/README.md) |
| Original defective oracle | INVALIDATED / SUPERSEDED — see `SUPERSEDED_ORIGINS.md` |
