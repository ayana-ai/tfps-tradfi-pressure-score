# Session / Calendar Contract Tests

Synthetic fault-injection tests for the TFPS session/freshness/calendar
contract (scenarios S1–S10 + 2026 calendar boundaries).

## What is tested

- **Event semantics:** an event fires ONLY on source bar identity change —
  forward-fill of the same bar is never an event; recalculation of a known
  bar never duplicates an event; weekend-reopen gaps fire exactly one event.
- **Freshness states:** `NO_DATA` / `EXPECTED_STALE` (session closed) /
  `CURRENT` (age ≤ 180 min cadence tolerance) / `UNEXPECTED_STALE`
  (age > tolerance or temporal anomaly).
- **Per-source sessions:** SPY/VIX on the NYSE calendar incl. early closes
  (13:00 ET); DXY trading overnight (24h ICE) except holidays; US10Y with
  the additional 17:00–18:00 ET maintenance pause.
- **2026 boundaries:** Christmas (full closure), Christmas Eve (early
  close), Thanksgiving, weekend reopen.

The final display-classifier regression also covers twelve cases, including known weekends before/after holiday coverage, ordinary active days, a covered feed outage and genuinely unknown weekday closures. It compares old and corrected classification rules using synthetic inputs.

## Run

```bash
python3 -m pytest test_session_calendar.py -q
```

## Scope and evidence

These synthetic cases exercise a minimal reference kernel for the session rules. The explicit holiday calendar covers **2026–2027**; weekly weekend recognition in the final Pine source is independent of holiday-table coverage. Uncovered weekday holidays may remain uncertain.

Three feed/calendar divergences were observed during earlier research: the SPY feed traded through the 27.11.
early close; ICE traded DXY through the Thanksgiving full closure (the
calendar's "seen-but-not-counted" G2 approximation); the US10Y modeled
maintenance window does not exactly match the real feed-gap rhythm (G3).
These are conservative freshness-label approximations, not impulse defects —
see [Data sources](../../docs/DATA_SOURCES.md) for the scope of the modeled sessions.

## Provenance

The scenarios derive from the December 19, 2026 synthetic fault-injection suite. Its core calculations and scenarios are unchanged; standalone result-file writes were replaced by assertions.

## Evidence state

| Item | State |
|---|---|
| Contract kernel on synthetic scenarios | VERIFIED (12 tests, including the 12-case display classifier) |
| Historical temporal correctness (1h macro context) | VERIFIED in archive (98.4% reference parity, 0 kernel defects — `ABSCHLUSSBERICHT_20261220.md`, verdict PARTIAL_EVIDENCE_REQUIRES_FOLLOWUP at the time) |
| Final-source historical weekend behavior | Contract-level evidence; specific out-of-calendar TradingView replay remains outstanding |
