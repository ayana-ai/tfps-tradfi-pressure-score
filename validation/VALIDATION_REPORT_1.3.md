# TFPS v90 1.3 — Quantitative Verification Report

**Version:** TFPS v90 1.3 · **Verification update:** 2026-12-29 (CET)  
**Source:** [Pine Script v6](../src/TFPS_TradFi_Pressure_Score.pine) · 150,228 bytes · 2,864 lines  
**SHA256:** `4b627c0e6b1e5e640b200bf9fbdf6e69e044c445a9b4ff8ae97956db8d9c86bb`

**TradingView:** the author confirmed that the exact source supplied in this release compiled successfully and rendered on `BYBIT:BTCUSDT.P` (1h chart, Fixed 60, Research profile). The [chart and editor screenshot](realtime_reload/final-tradingview-render.webp) shows editor version 150 and the TFPS v90 1.3 dashboard. This is a manual compile/render check, not an independently captured compiler warning count, server source readback or a full live-session behavioral test.

This report connects each claim to the evidence available for it. The offline checks and synthetic examples can be reproduced from this repository. Historical TradingView measurements are identified as archived observations; their underlying market exports are not redistributed. The final manual chart check is recorded separately from all earlier runtime measurements.

---

## 1. Model and time contract

- **Model timeframe:** fixed 1h by default (`Fixed analysis timeframe`),
  independent of the chart timeframe. `Follow chart timeframe` switches the
  model to the chart's TF.
- **Observations:** only *confirmed* source bars are read (`[1]` references
  inside `request.security`). The still-forming bar never enters the model.
- **STATE raw** = `log(close / SMA20)` per source; **IMPULSE raw** =
  `log(close / close[1])` (confirmed one-model-bar log return), computed in
  each source's own model-timeframe context.
- **Normalization:** rolling median center, IQR/1.349 scale, clamp to [-3, +3].
  Missing/invalid source data contributes NEUTRAL (0.0), never a synthetic
  non-neutral value (E2 data-gap rule).
- **Combination:** `STATE = tanh(0.5 * Σ w_i x_i)` with oriented factors
  (VIX/DXY/US10Y sign-inverted); `IMPULSE = tanh(0.5 * Σ w_i x_i^impulse)`.
- **Adaptive weights:** priors (35/20/30/15) blended with evidence-derived
  weights (shrinkage λ, capped at 0.8, active only ≥ 50 valid pairs),
  normalized, then concentration-capped (default 50%) with redistribution.
- **Adaptive IMPULSE envelope:** limits = median ± 2 robust scales of the
  **previous** eligible model events (window default 100), clipped to [-1, +1]. The current
  observation never moves its own limits (causal). Band holds its last
  evaluated limits between eligible events; scheduled closures hide it;
  reopening restores the retained reference without a new warm-up.
- **Coupling:** confirmed hourly return pairs verified from ACTUAL source
  close timestamps (`time_close`); nonstandard-duration or non-contiguous
  intervals are rejected into a separate category and never enter the primary
  correlation. Requires coupling TF = 1h and chart TF ≤ 1h; otherwise the
  engine reports UNAVAILABLE.
- **Decision clock:** historical bars use bar-close time; only live bars use
  the wall clock. Source freshness is classified CURRENT / EXPECTED_STALE /
  UNEXPECTED_STALE / NO_DATA against session expectations, not raw age.

## 2. Test methodology

- **Offline mirror tests (public, deterministic):** Python transcriptions of
  the Pine kernel sections, run on synthetic fixtures. They prove the mirrors
  and the contract properties; Pine↔mirror equivalence rests on line-faithful
  transcription (verified by reading) plus the archived runtime evidence below.
- **Independent Python references:** golden-oracle time contract (source
  interval verification) and the coupling reference implementation
  (`validation/coupling_parity/sa1_reference/`, fixtures F1–F8).
- **Negative controls:** every fix class carries a planted-failure control
  (e.g. shortened-bar pairs must be rejected; stale-source replay must not
  manufacture impulses; tautological coupling assertions were replaced with
  real tests).
- **Real-chart runtime witnesses (archived):** earlier v1.3 TradingView runtime runs on `BYBIT:BTCUSDT.P` 1h. These require TradingView data rights to
  reproduce; they are summarized here and in `realtime_reload/DISCLOSURE.md`,
  not redistributed as raw data.

## 2a. Weekly closure outside the holiday calendar

The final source contains a display-only fix for a confirmed classification
defect: outside the explicit 2026–2027 holiday-calendar coverage, known weekly
weekend closures were classified `UNKNOWN_CALENDAR` instead of `MARKET_CLOSED`,
leaving the STATE line visible during closed TradFi sessions. The fix adds a
calendar-independent weekend recognition (day-of-week based, 2 hunks).

- **Earlier display-mirror verification:** 12/12 cases passed (defect cases fixed;
  in-coverage weekends unchanged; genuine unknown-calendar cases preserved;
  feed outages not masked; post-coverage weekends recognized).
- **Earlier contract tests:** 7/7 cases passed. The public session suite now also exercises the 12 corrected display-classification cases using explicit synthetic inputs and the previous classifier as a negative control.
- **Section invariance:** 20 of 22 code sections byte-identical to the
  previously qualified candidate; the two changed sections are display
  classification only. STATE, IMPULSE, adaptive weights, IC, WHY and coupling
  numerics are unchanged.
- **TradingView compile and display:** successful in the author’s manual final-source check. A targeted replay of a weekend outside the holiday-calendar coverage (e.g. November 2025) was not independently witnessed for this source.

## 3. Configuration matrix and evidence

| Chart TF | Analysis | Model events | Envelope eligible* | Coupling eligible* | Evidence |
|----------|----------|--------------|----------|----------|----------|
| 5m | Fixed 1h | timeframe.change(1h) | on | on | source review; archived 5m parity |
| 15m | Fixed 1h | timeframe.change(1h) | on | on | source review; archived 15m parity |
| 1h | Fixed 1h | every confirmed bar | on | on | earlier v1.3 witness (15/15 circles; closure cycle); final manual compile/render |
| 15m | Follow chart (15m) | every confirmed bar | on | on | source-qualified |
| 1h | Fixed 4h | 4h boundaries | on (fine topology) | on | source-qualified |
| 4h | Fixed 4h | every confirmed bar | on | **UNAVAILABLE** (chart > 1h) | source-qualified; honest unavailability |
| 1D | Follow chart (1D) | every confirmed bar | on | **UNAVAILABLE** | source-qualified; honest unavailability |

Extremum computation is independent of the number of additional chart bars:
model events, not chart bars, drive STATE momentum, the envelope reference and
the exhaustion regime. The 1h coupling engine is NOT reused as a general HTF
engine by constant-swapping; unsupported configurations report UNAVAILABLE.

*Eligibility assumes enabled settings, sufficient usable history and supported source semantics. A model-timeframe boundary may also need bar confirmation and a valid observation.

The archive contains earlier parity measurements and representative screenshots of additional timeframe combinations; the final source has a direct 1h/1h TradingView compile/render observation. A systematic, independently captured repeat of the full timeframe matrix for this exact source remains outstanding. The earlier observed and source-reviewed combinations should not be read as final-version numerical parity on every timeframe.

## 4. Sample sizes and data windows

- Offline suites: synthetic fixtures only (declared SYNTHETIC in
  `tests/fixtures/`); no market data.
- Earlier v1.3 runtime witness window: 2026-12-15 14:00 → 2026-12-28 01:00 UTC (300 × 1h
  bars, BYBIT:BTCUSDT.P), including the full Christmas closure cycle
  (Dec 24 early close → Dec 25 holiday → Dec 26–27 weekend → Dec 28 reopen).
- Earlier archived windows: 2026-09-01 → 2026-12-03 full re-run and
  5m/15m/1h parity replays (see `timeframe_parity/` for the summarized results; not independently reproducible here).
- Nov 30 – Dec 12 and Dec 13–14, 2026 lie outside the 300-bar witness window; no comparable event-level rerun is included for those periods.

## 5. Key results

- **Envelope circles (earlier v1.3 runtime witness):** 15 circle events, 15/15 with IMPULSE
  strictly outside the displayed envelope limits at that bar; 0 violations.
- **Closure semantics (earlier v1.3 runtime witness):** during the holiday the last confirmed STATE value was retained, IMPULSE plotted neutral 0.0 (no
  manufactured impulse), the band held its last limits, then hid during the
  fully inactive period and re-armed on reopening.
- **Causality (mirror tests):** limits derive exclusively from previous
  eligible observations; non-eligible events never advance the reference FIFO;
  warm-up and degenerate (flat) windows yield no limits and no circles.
- **Offline regression:** 107 tests pass (the original 102, four publication-audit tests and one twelve-case display-classifier test)
  (including 13 causal-envelope mirrors); kernel sections byte-identical to
  the previously independently-audited canonical (sections 01–14, 17–19) with the documented display changes reviewed separately.
- **Temporal contracts:** 16 mirror + negative-control tests
  green (stale-source replay protection; actual-close interval verification).
- **TradingView compilation and rendering:** the final source compiled and rendered in the author’s manual check. The earlier source had machine-reported 0 errors and 0 warnings; that compiler result belongs to the earlier source only.


The direct golden-oracle runner also completed **3,148 individual assertions, 0 failures**. These assertions are exercised within the oracle suite; they are not an additional set of independent market experiments.

## 5a. Claim-to-evidence table

| Claim | Verification | Configuration | Result | Limitation |
|-------|--------------|---------------|--------|------------|
| Confirmed-source observations only (no forming-bar leakage) | source audit (`[1]` refs in `request.security` tuples) + mirror tests | all TFs | PASS | Pine runtime equivalence via transcription + archived witness |
| Session-aware freshness (closed ≠ broken) | `session_calendar` tests (12) | 2026/2027 calendar | PASS | feed approximations, not live exchange calendar |
| Stale sources cannot replay impulses  | `test_temporal_contracts.py` (16 incl. negative controls) | synthetic events | PASS | mirror-level; runtime witness shows Dec 25 imp=0.0 hold |
| Coupling pairs time-identical from actual close timestamps  | temporal-contract tests + `sa1_reference` F1–F8 | synthetic + archived replay | PASS | hourly module unavailable above 1h chart |
| WHY numerical identity | `why_identity` tests + oracle | synthetic | PASS (resid ≤ 1e-6) | explanation withheld when identity fails |
| Robust normalization + weight bounds | `test_model_core_mirrors.py` (480 combos) | synthetic | PASS (sum=1, ≥0, ≤cap) | degenerate prior edge documented |
| Causal adaptive envelope | 13 ENV mirrors + runtime circles | 1h BYBIT witness | PASS (15/15 circles, 0 violations) | earlier v1.3 sample only |
| Band hold / closure hide / reopen restore | ENV mirrors T3/T9/T10 + runtime Dec 24–28 | 1h witness | PASS | single closure cycle witnessed |
| Display invariance (toggles ≠ numerics) | T15 source audit + profile tests | — | PASS | — |
| Supported timeframe matrix | source topology audit + archived 5m/15m/1h parity | see §3 | PARTIAL (1h runtime; others source-qualified) | full final-source numerical matrix not independently repeated |
| Final source compile/render | Author’s manual TradingView check and [screenshot](realtime_reload/final-tradingview-render.webp) | 1h / Fixed 60, Research | **Successful** | no automated source readback or warning-count capture |
| Weekend-closure display fix | public 12-case classifier + archived mirror/contract checks + section invariance 20/22 | offline | PASS (display-only) | targeted out-of-calendar weekend replay not witnessed |
| Prior-weight provenance (2020–2025 screening) | — | — | **UNVERIFIED** | labeled as working assumption |
| Leading-extrema performance | — | — | **INVALIDATED** | not published as evidence |
| Realtime non-repainting | earlier reload persistence | — | **NOT_FULLY_ESTABLISHED** | full live-session comparison outstanding |

## 6. Tolerances and negative controls

- Numerical identities use 1e-6 residuals (WHY decomposition; weights sum).
- Envelope scales require > 1e-6 (degenerate windows yield na, never fake
  limits).
- IC/coupling estimates require ≥ 20 (IC) / ≥ 30 (coupling) valid pairs and
  nonzero variance; below that they are withheld, not zero-filled.
- Negative controls: shortened-bar coupling pairs rejected into `coup_short_*`;
  stale sources contribute 0.0 to event IMPULSE; flat references produce no
  band; display toggles proven not to touch numerics (source audit + tests).

## 7. Known limitations

1. **Descriptive, not predictive.** IC and coupling correlations are
   historical associations. No out-of-sample alpha, no BTC-extrema prediction
   claim, no institutional flow measurement.
2. **Prior-weight provenance UNVERIFIED.** The 35/20/30/15 priors are working
   assumptions "based on reported 2020–2025 correlation screening"; the
   underlying study was not independently verified and is labeled as such.
3. **Leading-extrema study INVALIDATED** (tautological target + lookahead);
   not published as performance evidence.
4. **Realtime non-repainting NOT_FULLY_ESTABLISHED.** Historical reload
   persistence is confirmed; a full live-session proof is pending
   (`realtime_reload/DISCLOSURE.md`).
5. **Calendar coverage finite** (2026–2027, New York time); outside it the
   indicator may report incomplete holiday knowledge; regular weekly weekends are recognized separately. Session rules are feed
   approximations, not a live exchange calendar.
6. **Feed dependence.** Results depend on data quality, sessions and the
   selected feeds; realtime observations may differ from reconstructed
   history.
7. **Runtime coverage.** The final compile/render check is a 1h/1h observation. Historical matrix and out-of-calendar weekend replays remain distinct from that evidence.
8. **Pine Profiler execution timeout (operator-reported).** Under TradingView's Pine Profiler, TFPS exceeded the execution-time allowance of the operator's account; ordinary realtime chart operation was observed to work. The precise bottleneck and the contribution of profiling overhead remain unverified. Tracked as [issue #1](https://github.com/ayana-ai/tfps-tradfi-pressure-score/issues/1); targeted reproduction is reserved for v1.3.1.
9. **Bar Replay IMPULSE histogram (operator-reported).** In Bar Replay (1h chart, fixed 1h analysis timeframe, follow-chart disabled, 3× speed) STATE and the adaptive IMPULSE envelope remained visible and the research dashboard kept updating, but the IMPULSE histogram bars were absent. The underlying cause and the numerical-versus-presentation scope remain unverified. Tracked as [issue #2](https://github.com/ayana-ai/tfps-tradfi-pressure-score/issues/2); targeted reproduction is reserved for v1.3.1.

## 8. Reproduction guide

```bash
# offline suite (deterministic, no network, no market data)
python -m pytest tests/ validation/ -q

# source identity + structure + manifest
python scripts/verify_release.py

# publication-safety audit
python scripts/audit_public_files.py

# full offline chain
python scripts/reproduce_validation.py
```

Real-chart verification requires a TradingView account with the referenced
feeds. To reproduce the 1h runtime witness: add the canonical source to
`BYBIT:BTCUSDT.P` (or any BTC pair) on 1h with default inputs, enable the
Oracle Logger for event-level diagnostics, and compare IMPULSE envelope
circles against the band limits over the witness window. The earlier measurements are summarized in this report; the underlying vendor exports are not included. The final manual screenshot is available [here](realtime_reload/final-tradingview-render.webp).

---

*No claim in this report constitutes investment advice. TFPS models market
context; it does not measure institutional order flow and does not predict
Bitcoin price.*
