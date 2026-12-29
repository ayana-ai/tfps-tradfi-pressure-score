# Coupling Parity Evidence — Pine vs Python Golden Oracle

Independent verification that the TFPS Pine indicator's coupling pairs match
the repaired Python Golden Oracle: **pair identity + return identity** (not
merely similar correlations), per the project's acceptance standard.

## Verdict (archived measurement, 2026-12-23/24)

**Convention B (close-to-close, `ln(f_c/prev_close)` — the v154b Pine
convention), tolerance 1e-9 relative. ALL MATCH on finalized bars:**

| Chart TF | SPY | VIX | DXY | US10Y | Source |
|---|---|---|---|---|---|
| 5m  | 3/3   | 9/9   | 20/20  | 18/18  | `oracle_parity_5m_summary.json` (p43_final_comparison) |
| 15m | 15/15 | 33/33 | 65/65  | 61/61  | `oracle_parity_15m_summary.json` (p45) + rerun `oracle_parity_15m_rerun_summary.json` |
| 1h  | 36/36 | 83/83 | 185/185| 170/170| `oracle_parity_1h_summary.json` (p3) |

Pair counts above are the *compared* events on finalized bars inside the
export window; forming bars at CSV-export time were excluded (documented
boundary-bar artifact, causally explained in `r2_execution_log.md` §3 —
the CSV caught forming bars; Pine saw final closes; no Pine logic
divergence).

## Reproduce the synthetic reference

The [Python implementation](sa1_reference/coupling_ref.py) and [eight synthetic fixtures](sa1_reference/fixtures/README.md) explore correlations, gap exclusions, coverage, sign conflicts, yield changes and split-window stability. From the repository root:

```bash
python -m pytest validation/coupling_parity/sa1_reference/test_coupling.py -q
```

The reference fixtures test a simplified hourly contract; exact, offset-aware endpoint and actual-close validation is exercised separately in the [golden oracle](../golden_oracle/README.md). These are complementary tests.

## Scope of the archived measurements

The source filenames in the table identify the original research summaries; those JSONs and vendor exports are not included here. The archived run used BATS:SPY, CBOE_DLY:VIX, TVC:DXY, TVC:US10Y and CRYPTO:BTCUSD as its reported feed identifiers. The source defaults in this release are listed in [Data sources](../../docs/DATA_SOURCES.md). The earlier 1h retention problem and its correction are explained in the [timeframe parity summary](../timeframe_parity/README.md).
