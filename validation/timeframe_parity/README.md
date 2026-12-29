# Multi-Timeframe Parity Evidence

TFPS runs a fixed **1h macro model** while the chart can be on a lower
timeframe. This summary records earlier comparisons of coupled return pairs on 5m, 15m and native 1h charts, for the four
factor feeds (SPY, VIX, DXY, US10Y) against the BTC benchmark.

## Verdict (archived measurement, 2026-12-23/24)

**5m / 15m / 1h charts vs the 1h TFPS model: ALL MATCH** (Python-oracle
comparison, Convention B, tolerance 1e-9, finalized bars only):

| Chart TF | Result | Mechanism proven |
|---|---|---|
| 5m  | ALL MATCH (DXY/US10Y/SPY/VIX bit-exact on finalized bars) | BTC-5m retention, array-push path |
| 15m | ALL MATCH (SPY 15/15, VIX 33/33, DXY 65/65, US10Y 61/61) | array-push path (15m = 900 s gate) + security_lower_tf cross-validation rerun: SPY 14/14, VIX 32/32, DXY 63/63, US10Y 59/59 |
| 1h  | ALL MATCH (SPY 36/36, VIX 83/83, DXY 185/185, US10Y 170/170) | intrabar retention (v155+ line) |

Source: summarized archival measurements; see the [pair counts](../coupling_parity/README.md). Underlying vendor exports and previous diagnostic harnesses are not included.

## How the hourly retention problem was solved

On a **1h chart**, the v154b-line BTC-5m retention pushes only at the :00
boundary, so it holds only :00 closes; :30/:15-anchored factors (SPY :30,
VIX :15/:30) then find no BTC endpoint and lose their pairs (SPY 0, VIX 0),
while :00-grid factors (DXY, US10Y) are unaffected (306/306, 282/282 MATCH).
This was causally analyzed (`r2_execution_log.md` §3b) and fixed in the
v155 intrabar-retention line; the 1h parity verdict above belongs to that
fixed line. The fix allows matching offset endpoints on the hourly chart without discarding the lower-timeframe observations.

## What can be reproduced here?

Run the [independent time-contract oracle](../golden_oracle/README.md) and its synthetic offset and gap cases. The earlier finalized-bar parity results above are useful historical measurements; they are not a universal proof of final-source realtime equivalence. The [verification report](../VALIDATION_REPORT_1.3.md) describes the configuration matrix and the final-source chart check.
