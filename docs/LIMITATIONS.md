# TFPS — Limitations

These notes explain how to interpret the readings, how far the evidence extends, and where future research can improve the model.

## What TFPS measures

TFPS (TradFi Pressure Score) is a **descriptive macro-context indicator**. It
summarizes the prevailing macroeconomic environment around Bitcoin using four
traditional-market feeds (SPY, VIX, DXY, US10Y) and reports:

- **STATE** — prevailing balance of macro support vs. headwinds.
- **IMPULSE** — direction/strength of recent changes in macro pressure.
- **COUPLING** — historical co-movement between Bitcoin and the four markets.

## Interpretation boundaries

1. **Forecasting.** TFPS describes macro context.
   Historical information coefficients (IC) and coupling correlations are
   **descriptive associations**, not evidence of out-of-sample predictive alpha.
2. **Chart interpretation.** The visual markers highlight conditions of the model; trading decisions and order execution are separate.
3. **Institutional order flow.** Factor weights describe this
   model's influence, not actual institutional buying/selling.
4. **Causal interpretation.** Coupling correlations do not establish causation or
   leadership. The module explicitly keeps leadership *undetermined*.

## Data and coverage limitations

5. **Feed-dependent.** Results depend on the selected price feeds, their data
   quality, trading sessions, and publication grids. Different exchanges or
   index providers can produce different statistics.
6. **Finite calendar.** The hardcoded NYSE-like holiday/session calendar covers
   **2026–2027 only**. Ordinary weekly closures are recognized independently of the table. Outside it, weekday holidays can remain uncertain (`CALENDAR_INCOMPLETE` / `UNKNOWN_CALENDAR`).
7. **Session rules are approximations.** Pre/post-market and closure handling
   are pragmatic feed approximations, not a live exchange-calendar service.
8. **Bounded working caches.** The BTC 5m endpoint cache is bounded (≈400
   endpoints); it is not a promise of unlimited historical coverage.

## Validation limitations

9. **Realtime non-repainting is NOT_FULLY_ESTABLISHED.** Historical reload
   persistence is confirmed, but a complete realtime-to-history non-repainting
   comparison over a live session is still outstanding.
10. **CI does not compile Pine.** The GitHub Actions workflow runs offline,
    deterministic checks only. Pine compile/render acceptance requires separate,
    real TradingView evidence.
11. **Prior-weight provenance is UNVERIFIED.** The 35/20/30/15 priors are
    documented working assumptions (reported 2020–2025 correlation screening),
    not independently recovered, empirically optimized facts.
12. **Historical IC is in-sample.** Any positive historical IC describes
    association within the observation window; it is not proof of tradable
    predictive performance.

## A research result that was withdrawn

13. **Leading-extrema 1.13× precision lift = INVALID_TEST.** The prior result
    was invalidated by a tautological target definition (any non-empty price
    window trivially has a maximum) and lookahead contamination in the TFPS
    reconstruction. The leading-extrema hypothesis remains
    **UNTESTED_CONCLUSIVELY**. The invalid lift and median lead times are **not**
    published as performance evidence.

## General

14. **Past observations do not guarantee future behavior.** Markets change
    regimes; correlations and weights can shift.
15. **Research/education use only.** TFPS is provided for research, education,
    and market analysis. It does not constitute investment advice.

## Further technical limits

16. **Missing-data samples are statistically neutral, not excluded.**
    When a source's data is missing at a model event, its neutralized
    contribution (0.0) still enters the STATE signal that the IC arrays
    (`arr_sig`/`arr_c*`) store, and `f_compute_ic`/`f_count_valid` count that
    sample as valid. Adaptive weighting (`eff_n`, `lambda`, `wd_*`) can
    therefore be mildly inflated by missing-data events. "Missing" and
    "genuinely neutral" remain statistically indistinguishable on those
    surfaces. The STATE channel retains its level-based semantics; explicitly marking missing statistical samples as unavailable is a possible future improvement. The dataStatus layer (NO_DATA / EXPECTED_STALE /
    UNEXPECTED_STALE) still distinguishes the cases for display.

17. **IMPULSE consumption watermark semantics.** A confirmed source bar
    whose return is unavailable (`ir_raw` na) is marked consumed without
    contributing (the contribution is neutral). This is sound under Pine
    `[1]`-offset semantics — a confirmed bar's return is final — but it means a
    feed that published a timestamped-but-return-less bar would not be
    re-evaluated for that bar. Stale sources contribute nothing new to IMPULSE
    (by design); their STATE level is still preserved.

18. **Coupling shortened-bar category and oracle independence.**
    Shortened / non-contiguous source intervals are rejected from the primary
    correlation into a separate `coup_short_*` counter (displayed as `s` in the
    FEEDS row); they change no correlation, coverage, or model output. The
    independent golden oracle was extended to be `time_close`-aware (an optional
    6th bar element carries the actual close timestamp) so it no longer shares
    the assumed-duration limitation for shortened bars; 5-element bars keep the
    historic behavior. A negative-control test pins the repair (fail-closed).

19. **Live-session verification of event and interval handling.** The watermark commit
    runs at the model-bar confirmed gate (`can_update`), consistent with the
    repo's confirmation model, but live-session non-repainting remains
    NOT_FULLY_ESTABLISHED (item 9). The author successfully compiled and rendered the final source in TradingView. The out-of-calendar historical weekend comparison and full live-session behavioral proof remain separate checks.

20. **Envelope warm-up.** The adaptive IMPULSE band requires 100 prior eligible events at the default lookback. History availability and feed cadence determine when it opens; a representative simulation required 8,689 five-minute bars (about 30.2 days) for fixed 4h. See [handbook chapter 11](USER_GUIDE.md#11-time-evidence-and-confirmation).

21. **Hourly coupling scope.** The separate module requires a 1h coupling timeframe and a chart no coarser than 1h; unsupported configurations display UNAVAILABLE. The macro scores retain their own analysis clock.

## Operator-reported observations (v1.3)

The two observations below were reported by the operator immediately before the v1.3 publication and were accepted for v1.3. They were subsequently addressed in the v1.3.1 maintenance release (incremental statistics and the Bar Replay decision-clock correction); no mathematical semantics were modified in response. The resolution notes are recorded per item.

22. **TradingView Pine Profiler execution timeout (issue A).** Using TradingView's Pine Profiler, TFPS exceeded the execution-time allowance of the operator's account. Ordinary realtime chart operation was observed to work. The precise bottleneck and the contribution of profiling overhead remain unverified. Tracked as [issue #1](https://github.com/ayana-ai/tfps-tradfi-pressure-score/issues/1). *Resolved in v1.3.1 for the tested configuration by the incremental-statistics optimization; the operator measured a profiler run under five seconds. This is a configuration-specific observation, not a universal guarantee.*
23. **Bar Replay IMPULSE histogram (issue B).** Observed configuration: chart timeframe 1 hour, fixed TFPS analysis timeframe 1 hour, *Follow chart timeframe* disabled, Bar Replay speed 3×. STATE and the adaptive IMPULSE envelope remained visible and the research dashboard continued updating, but the IMPULSE histogram bars were absent. The underlying cause and the numerical-versus-presentation scope remain unverified. Tracked as [issue #2](https://github.com/ayana-ai/tfps-tradfi-pressure-score/issues/2). *Resolved in v1.3.1 for the tested configuration by the Bar Replay decision-clock correction (confirmed bars key off their own bar close); the operator verified the histogram at 3×–10× replay speeds. See [validation/VALIDATION_REPORT_1.3.1.md](../validation/VALIDATION_REPORT_1.3.1.md).*
24. **Operator performance and replay evidence is configuration-specific.** The v1.3.1 profiler runtime and Bar Replay observations were made on the operator's TradingView plan, chart and data set on 2026-12-29. They are reported as operator-verified evidence, not as guarantees; other accounts, configurations or data histories may differ. A fresh TradingView readback of the final label-only release source was not performed; the evidence applies to the functionally identical operator-verified candidate.
