# TFPS — Dashboard Reference

The TFPS dashboard is a table rendered on the chart's last bar. It has three
presentation profiles. **All profiles consume the same model series** — changing
a profile cannot change STATE, IMPULSE, or COUPLING.

## Profiles

| Profile | Content |
|---------|---------|
| **COMPACT** | Essential reading: coupling chips, STATE/IMPULSE summary, REL, feed-quality flag |
| **STANDARD** | Adds STATE/IMPULSE interpretation, DIRECTION, WHY, THESIS, FEEDS |
| **RESEARCH** | Adds factor-by-factor detail (contribution/weight/IC/freshness), coupling A_signed, horizon IC, grid diagnostics |

## Identity band

The top band reads: `TFPS v90 1.3.1 · <PROFILE> · <TF_MODE>`
(e.g. `TFPS v90 1.3.1 · STANDARD · FIXED 60`), confirming the active version,
dashboard layout, and analysis-timeframe mode.

## Coupling header

`BTC-TRADFI COUPLING <STATE> · Strength <A_mag> · Pairs <n> · Cover <cov>% · Last <UTC>`

Header states (rule-based, descriptive):
`INSUFFICIENT EVIDENCE`, `MARKETS INACTIVE / LAST VERIFIED`, `PARTIAL EVIDENCE`,
`MIXED RELATIONSHIPS`, `STRONGLY COUPLED`, `MODERATELY COUPLED`, `WEAKLY COUPLED`. On unsupported coupling/chart timeframes it reports `UNAVAILABLE`.

> Strength and evidence are different properties. A weak measured correlation is
> distinct from insufficient evidence to estimate one.

## Feed badges

Per-source freshness badges:

| Badge | Meaning |
|-------|---------|
| `OK✓` | CURRENT — update within expected cadence |
| `EXP⏱` | EXPECTED_STALE — not expected to publish now (e.g. closed) |
| `LATE!` | UNEXPECTED_STALE — publishing expected, but overdue |
| `NA?` | NO_DATA — no usable observation |

A closed market is different from a broken feed.

## Display states (4-state logic)

The STATE line and context reflect one of four conditions:

| State | Condition |
|-------|-----------|
| `ACTIVE` | At least one source is current |
| `MARKET_CLOSED` | No current sources; no publication expected and a known weekly closure or covered calendar date |
| `DATA_UNAVAILABLE` | Publishing expected, but no source current (orange warning tint) |
| `UNKNOWN_CALENDAR` | Calendar cannot justify a closure classification |

## Key fields

- **STATE** — `tfps_state` with label (STRONG SUPPORT / SUPPORT / NEUTRAL /
  HEADWIND / STRONG HEADWIND) and `REL <n>/100` reliability.
- **IMPULSE** — `tfps_impulse` with label (POSITIVE / NEGATIVE / FLAT) and MOM
  direction.
- **DIRECTION** — momentum_state (e.g. SUPPORT ACCELERATING) + confirm UTC time.
- **WHY** — last confirmed ΔSTATE decomposition (only shown when the numerical
  identity check passed; otherwise "explanation unavailable").
- **THESIS** — plain-language macro backdrop summary (descriptive, not a forecast).
- **FEEDS** — per-source data quality string.

## Themes

`Dashboard Theme` input: **Dark** or **Light**. This changes only the dashboard
palette, not TradingView's overall chart theme or any indicator values.

## Screenshots

Illustrated dashboard screenshots per profile and theme (COMPACT / STANDARD /
RESEARCH, Dark / Light) are included in the user guide: see
[docs/USER_GUIDE.md](USER_GUIDE.md) the sections on chart reading and dashboard profiles, and the standalone
reading edition
[docs/TFPS_Handbook_v1.3_Illustrated_Second_Edition.html](TFPS_Handbook_v1.3_Illustrated_Second_Edition.html).
