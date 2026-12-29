# Realtime / Reload Disclosure

**Scope:** full live-to-history equality is not yet established. Historical reload checks provide useful evidence of script and configuration persistence. They answer a different question from whether every value observed live is reproduced after reload.

## Final-source TradingView check

The author manually compiled the repository's exact Pine source (SHA256 `4b627c0e6b1e5e640b200bf9fbdf6e69e044c445a9b4ff8ae97956db8d9c86bb`) and confirmed that it rendered on `BYBIT:BTCUSDT.P`, chart 1h / Fixed 60, Research profile. The screenshot shows editor version 150 and the running TFPS v90 1.3 dashboard on December 28 UTC / December 29 CET.

[![Final source running in TradingView with the Pine Editor and settings visible](final-tradingview-render.webp)](final-tradingview-render.webp)

This observation establishes successful manual compilation and rendering. It does not contain a separate automated compiler-warning report, LF-normalized source readback, or a tested out-of-calendar weekend replay. 

## Earlier archived observations

| # | Claim | Evidence | State |
|---|---|---|---|
| 1 | **Historical reload persistence** — the saved script and its inputs survive a full page reload; dashboard values are consistent pre/post reload | `v156_realchart_render_evidence.json` (v156 survived Page.reload; editor Line 3753 persisted; no unsaved label; dashboard consistent); `browser_test_status.json` (REALTIME_RELOAD_STABILITY: PASS structural) | VERIFIED (structural) |
| 2 | **Configuration persistence** — oracle inputs (BATS:SPY, CBOE_DLY:VIX, TVC:DXY, TVC:US10Y, CRYPTO:BTCUSD, fixed TF=60, window=120) survive reload via the saved layout | `r2_execution_log.md` §3c (parity tab reload test: all inputs persisted) | VERIFIED |
| 3 | **Historical-mode causality** — on historical bars the computation uses confirmed bars only (`close[1]`/`time[1]`, `barstate.isconfirmed` gates, no lookahead args, no `[0]`-offsets on decision paths) | `track_c_verdicts_final.json` (TFPS_5M_1H_CAUSALITY: PASS); parity runs 5m/15m/1h ALL MATCH vs the Python oracle on finalized bars | VERIFIED (historical mode) |
| 4 | **Kernel invariance across candidate lineage** — STATE/IMPULSE/coupling/WHY code regions byte-identical v153→v154b→v155→v156→publication candidate | `track_c_verdicts_final.json` (TFPS_FUNCTIONAL_CORRECTNESS, TFPS_WHY_IDENTITY: PASS, FVA-confirmed) | VERIFIED (static) |

## Remaining realtime questions

- **Realtime forming-bar behavior.** The earlier numerical parity evidence was computed in
  historical mode (`is_realtime=0`); true realtime forming-bar rollback
  (does a value shown on a forming bar change after the bar confirms?) was
  not directly observable in the available evidence. The reload-persistence
  tests confirm the *script and configuration* persist — they do not prove
  that *realtime-computed values* never repaint.
- **Live-to-history equality over a full trading session** (open → close,
  including early closes, holidays, and gap reopens) with recorded
  forming-vs-confirmed value traces.

## How to investigate further

1. **Instrumented realtime trace.** Run the indicator on a live chart during
   a full session; export a CSV trace that records, per model event, the
   value as seen on the *forming* bar and the value after *confirmation*
   (two columns per quantity: STATE, IMPULSE, coupling strength/pairs, WHY
   components).
2. **Forming-vs-confirmed diff.** Assert: for every confirmed event, the
   confirmed value equals the value recomputed from confirmed history only;
   any forming-vs-confirmed difference must be explainable by the documented
   confirmation gate (event fires only on `barstate.isconfirmed`), not by
   silent revision of already-published values.
3. **Reload-during-session test.** During a live session, force a page reload
   at a random bar; re-export the window; assert the historical values are
   bit-identical pre/post reload (no repaint of history), and that the
   forming bar resumes from confirmed history without a value jump beyond
   the documented bar-boundary semantics.
4. **Session-boundary cases.** Repeat 1–3 across: normal RTH, early close
   (13:00 ET), full holiday, weekend reopen gap, and a maintenance-pause
   window (US10Y 17:00–18:00 ET) — the states where freshness/session logic
   is most likely to expose a repaint.
5. **Verdict.** Only when 1–4 pass on a recorded live session may
   `REALTIME_NON_REPAINTING` be promoted above NOT_FULLY_ESTABLISHED. The test should document the configurations and sessions actually covered.

## Provenance of earlier observations

The following earlier records are retained in the research archive and summarized above; they are not files in this repository:

- `v156_realchart_render_evidence.json` — reload persistence + render (structural PASS; limitation note: historical mode)
- `v155_realchart_compile_evidence.json` — realchart compile PASS (0 errors) + paste-integrity readback
- `browser_test_status.json` — browser CDP test status incl. REALTIME_RELOAD_STABILITY (structural) and the deferred visual/state matrix
- `track_c_verdicts_final.json` — final verdict registry (TFPS_REALTIME_RELOAD: CONDITIONAL; causality PASS; leading-extrema INVALID_TEST)

The previous-version measurements are distinct from the final-source manual compile/render observation.
