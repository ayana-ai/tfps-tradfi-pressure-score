# TFPS — Release Notes

## v1.3.1 — Performance & Bar Replay Update (2026-12-29)

A focused maintenance release. The analytical model, the default settings and
the visual experience are unchanged from v1.3 — STATE, IMPULSE, the adaptive
weights, the coupling contract and the normalization are identical.

**What improved**

- **Faster statistical calculations.** The IC and coupling correlation windows
  now update incrementally: a five-raw-moment accumulator adds each new pair and
  removes the oldest on eviction, instead of re-scanning the whole retained
  sample. Split-window stability reuses the two half-window accumulators, and
  identical source data requests are reused so redundant work is dropped.
- **Reduced redundant data processing.** Calendar and time computations are
  shared where the context is identical, and the statistical caches refresh only
  when their contents actually change.
- **Corrected Bar Replay time reference.** Every confirmed chart bar — including
  the most recently confirmed bar during Bar Replay — now evaluates its decision
  clock at its own bar close. Wall time is used only for the still-open live
  preview. This is a time-semantics correction: freshness-driven model events
  (IMPULSE admission, the adaptive band, momentum and reliability) key off the
  bar's own close during replay, so the **IMPULSE histogram renders correctly in
  the tested replay configuration**.
- **Bounded numerical drift.** The incremental accumulators are rebuilt from the
  retained sample at a fixed interval, and an ordered Pearson reference is
  retained for numerically sensitive windows, so the optimizations do not change
  results.

**Operator-observed (TradingView, 2026-12-29)**

With the operator's plan, chart and data set, the Pine Profiler completed in
under 5 seconds (an earlier candidate measured 5.9 s), and Bar Replay was tested
successfully at 3×–10× with the IMPULSE histogram, STATE, adaptive band and
Research dashboard all behaving as expected. These are configuration-specific
observations, not guarantees across every TradingView account or data history.

| Field | Value |
|---|---|
| Version | TFPS v90 1.3.1 |
| Source | [Pine Script v6](../src/TFPS_TradFi_Pressure_Score.pine) |
| SHA256 | `f7e89e092a37b48af2da38a774cbd93b90a01b2df7b72023c933f4986b91d1e0` |
| Size | 155,429 bytes / 2,939 lines |
| License | Apache-2.0 |

The release source is the operator-verified RC4 candidate minus two
version-label lines; there is no functional difference. Read the
[v1.3.1 verification report](../validation/VALIDATION_REPORT_1.3.1.md) for the
evidence classes and remaining limitations. The two operator-reported v1.3
issues (Pine Profiler timeout #1, Bar Replay IMPULSE histogram #2) are resolved
in the tested configuration by this release.

---

## Previous release — v1.3: A closer look at the markets around Bitcoin (2026-12-28)

TFPS began with a question prompted by the growing participation of Wall Street in Bitcoin between 2020 and 2025. The legacy indicator introduced the four-factor view, but simplified market schedules using the NYSE clock. I underestimated how much the differences in those schedules matter when Bitcoin trades continuously, and I owe users of the earlier version an apology.

This update revisits that foundation. With the help of Qwen4, Sol and independent verification work, we have brought the time alignment, event accounting and visual language into much closer agreement with the behavior of the individual feeds.

## What's new

- **Session-aware data:** separate source clocks and freshness classifications distinguish ordinary closures from potential feed gaps.
- **Confirmed IMPULSE:** each new source return is consumed once; a repeated, forward-filled return no longer creates a new impulse.
- **Better BTC/TradFi coupling:** actual closing timestamps and exact BTC endpoints establish matching intervals. Short or discontinuous intervals are counted separately.
- **An explainable STATE:** WHY reconciles changes in the score and ranks the contributions using previous and current observations.
- **The adaptive IMPULSE band returns:** its limits use previous eligible model events. Circles mark unusual new impulses, and the range holds between observations. It hides when markets are inactive and resumes with its retained history.
- **Clearer visual language:** blue/cyan for support and amber for headwinds, matching background tints, no STATE entry-like triangles, optional momentum diamonds and exhaustion crosses.
- **Flexible viewing:** fixed or chart-following analysis timeframes; Compact, Standard and Research dashboards over the same calculations.
- **Open verification:** the illustrated handbook, complete Pine source and executable synthetic tests accompany this version.

## Getting started

The default configuration uses a fixed 1-hour analysis, AMEX:SPY, CBOE:VIX, TVC:DXY, TVC:US10Y and CRYPTO:BTCUSD. Try it on a Bitcoin chart at 1h or below. For longer timeframes, choose an analysis timeframe at least as large as the chart. The hourly COUPLING module is unavailable above a 1h chart; STATE and IMPULSE remain separate.

The band requires 100 eligible observations by default. On 5m charts with a fixed 4h model, the warm-up can require around a month of chart history. Once the range is established, scheduled closures do not reset it.

## Verification and identity

| Field | Value |
|---|---|
| Version | TFPS v90 1.3 |
| Source | [Pine Script v6](../src/TFPS_TradFi_Pressure_Score.pine) |
| SHA256 | `4b627c0e6b1e5e640b200bf9fbdf6e69e044c445a9b4ff8ae97956db8d9c86bb` |
| Size | 150,228 bytes / 2,864 lines |
| License | Apache-2.0 |
| Author | Jorge Steffen · ayana aiLab |
| TradingView | Final source compiled and rendered in the author's manual check (1h chart, fixed 1h, Research profile, editor version 150) |

Read the [quantitative verification report](../validation/VALIDATION_REPORT_1.3.md) for the distinction between offline checks, archived runtime results and the final TradingView check. Full live-to-history equality and predictive performance remain unestablished. The explicit holiday calendar covers 2026–2027; ordinary weekly weekend recognition also works outside that range, while uncovered holiday dates may be uncertain.

## Known limitations reported at release

Two operator-reported observations were disclosed immediately before publication. They are accepted for v1.3, tracked as public GitHub issues, and reserved for the v1.3.1 maintenance release. No mathematical semantics were modified in response.

- **Pine Profiler execution timeout ([#1](https://github.com/ayana-ai/tfps-tradfi-pressure-score/issues/1)).** Under TradingView's Pine Profiler, TFPS exceeded the execution-time allowance of the operator's account. Ordinary realtime chart operation was observed to work. The precise bottleneck and the contribution of profiling overhead remain unverified.
- **Bar Replay IMPULSE histogram ([#2](https://github.com/ayana-ai/tfps-tradfi-pressure-score/issues/2)).** In Bar Replay (chart 1h, fixed TFPS analysis timeframe 1h, follow-chart disabled, replay speed 3×) STATE and the adaptive IMPULSE envelope remained visible and the research dashboard kept updating, but the IMPULSE histogram bars were absent. The underlying cause and the numerical-versus-presentation scope remain unverified.

Full disclosure: [Limitations](../docs/LIMITATIONS.md) (items 22–23).

The [illustrated handbook](../docs/USER_GUIDE.md) is the best place to begin. Thank you to everyone who used the earlier TFPS and kept exploring what makes Bitcoin move.
