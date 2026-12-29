# TFPS — Data Sources

TFPS uses four traditional-market feeds plus a Bitcoin benchmark. Each is a
user-selectable input; the defaults below are the source defaults.

| Role | Default feed | What it represents |
|------|--------------|--------------------|
| Risk Appetite | `AMEX:SPY` | S&P 500 ETF — equity-market risk appetite |
| Market Stress | `CBOE:VIX` | VIX volatility index — expected U.S. equity volatility |
| USD Liquidity | `TVC:DXY` | U.S. Dollar Index — dollar strength |
| Opportunity Cost | `TVC:US10Y` | U.S. 10-year Treasury yield |
| BTC Reference Feed | `CRYPTO:BTCUSD` | Bitcoin feed for IC/coupling return series |

## Feed characteristics that matter

- **Feeds are not interchangeable.** Different exchanges/providers can have
  different trading sessions, bar timestamps, and data coverage even for the
  same instrument. The benchmark feed supplies the return series used for IC
  and coupling; it is not automatically interchangeable with the chart's
  trading symbol.
- **Session grids differ.** SPY/VIX follow NYSE-like sessions; DXY and US10Y
  use broader approximations (with a modeled daily maintenance pause for
  US10Y). The indicator classifies each source's freshness against its own
  expected publication window.
- **The benchmark is separate from the chart symbol.** A chart on `BTCUSDT.P`
  (an exchange perpetual) still uses the configured benchmark feed
  (`CRYPTO:BTCUSD` by default) for its return statistics.

## Freshness classification

Each source is classified per model bar:

| Status | Meaning |
|--------|---------|
| `CURRENT` | Update received within the expected cadence |
| `EXPECTED_STALE` | Source not expected to publish now (e.g. market closed) |
| `UNEXPECTED_STALE` | Publishing expected, but no recent update (possible delay/outage) |
| `NO_DATA` | No usable observation |

A closed market (`EXPECTED_STALE`) is **not** treated as a broken feed.

## Calendar coverage

The explicit holiday and early-close calendar covers **2026–2027 (New York time)**. Ordinary weekly closures are recognized independently of the holiday table. Outside the table, uncovered weekday holidays may produce `CALENDAR_INCOMPLETE` / `UNKNOWN_CALENDAR`. Exceptional provider sessions can differ from these approximations.

## Data rights and redistribution

> **Important:** This repository does **not** redistribute raw vendor market
> data. TradingView, exchange, and index-provider feeds are subject to their
> respective usage rights. Public test fixtures are synthetic or clearly
> licensed. The [verification package](../validation/README.md) contains synthetic fixtures and summaries of earlier measurements.

## Reproduction for authorized users

Authorized users with legitimate feed access can reproduce coupling/IC results
by:
1. Loading the canonical Pine source into their own TradingView environment.
2. Enabling the optional **Oracle Logger** (bounded-period confirmed-event log).
3. Comparing the emitted diagnostics against the offline golden oracle in
   `validation/golden_oracle/`.

Raw historical exports used during research are not included. The archived oracle used BATS:SPY and CBOE_DLY:VIX as reported by its interface; the current source specifies the defaults above. When reproducing numerical results, record effective feeds and data entitlements rather than assuming matching display names imply identical observations.
