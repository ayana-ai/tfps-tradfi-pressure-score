# Changelog

Significant changes to the TFPS indicator and its verification tools.

## [1.3.1] — Performance & Bar Replay update (2026-12-29)

Maintenance release. No mathematical semantics, default settings or visual
design changed; STATE, IMPULSE, the adaptive weights, the coupling contract and
the normalization are identical to v1.3.

### Added
- **Incremental statistics.** IC and coupling correlation windows keep an
  incremental five-raw-moment accumulator (`TfpsMoments`) instead of re-scanning
  the retained sample each bar. Split-window stability reuses the two disjoint
  half-window accumulators; identical source requests are reused and redundant
  calendar/time computation is reduced. Accumulators are rebuilt from the
  retained sample at a bounded rebase interval (`moment_rebase_interval = 256`)
  to suppress long-run drift, with operation budgets (`qxx/qyy/ops`) bounding
  cancellation error. An ordered Pearson reference reducer is retained for
  numerically sensitive windows.
- **Replay-clock verification.** `tests/unit/test_replay_clock_mirrors.py`
  (19 mirrors) and `tests/unit/test_incremental_moments_parity.py` (9 parity
  tests) cover the corrected decision clock and the incremental-Pearson parity
  claim offline.
- **v1.3.1 verification report.** `validation/VALIDATION_REPORT_1.3.1.md`
  separates operator-verified runtime evidence from self-collected offline
  evidence.

### Changed
- Release source: TFPS v90 1.3.1, SHA256
  `f7e89e092a37b48af2da38a774cbd93b90a01b2df7b72023c933f4986b91d1e0`
  (155,429 bytes, 2,939 lines). The release source is the operator-verified RC4
  candidate (`6e5122f6…`) minus two version-label lines (LABEL_ONLY_DIFF,
  −8 bytes); no functional difference.

### Fixed
- **Bar Replay decision clock (time-semantics correction).** Every confirmed
  chart bar — including the most recently confirmed, realtime-flagged bar — now
  evaluates its decision clock at its own `time_close`; wall time (`timenow`) is
  used only for the still-open live preview. The coupling freshness header uses
  the same clock. This corrects freshness-driven model events (IMPULSE admission,
  envelope, extreme/momentum classification, reliability) during Bar Replay,
  which previously could key off the replay's execution timestamp. Consumed
  source observations still never manufacture new synthetic impulses; weekend,
  holiday and data-gap behaviour is unchanged. Resolves operator issue #2.
- **CI pin repair.** The `actions/setup-python` pin in
  `.github/workflows/validation.yml` carried a truncated 39-character SHA, so
  GitHub Actions could not resolve it. Corrected to the verified v5.3.0 commit
  SHA `0b93645e9fea7318ecaed2b359559ac225c90a2b` (confirmed via `git ls-remote`).
  The immutable `v1.3.0` tag is left unrewritten.

### Operator-verified (TradingView, 2026-12-29)
- Pine Profiler total runtime under 5 s (RC3 < 5 s; RC2 5.9 s); re-run successful.
- Bar Replay tested successfully at 3×–10×; IMPULSE histogram, STATE, adaptive
  band and Research dashboard observed. Resolves operator issue #1 (Profiler)
  and issue #2 (Replay histogram) in the tested configuration. These are
  configuration-specific observations, not universal performance guarantees.

## [1.3] — Adaptive range, visual design and calendar handling (2026-12-28)

### Changed
- Release source: TFPS v90 1.3, SHA256 `4b627c0e6b1e5e640b200bf9fbdf6e69e044c445a9b4ff8ae97956db8d9c86bb`.
- **Weekend-display fix (display-only, 2 hunks)** — known weekly weekend
  closures outside the 2026–2027 holiday-calendar coverage are now recognized
  calendar-independently (day-of-week) and classified `MARKET_CLOSED` instead of
  `UNKNOWN_CALENDAR`, so the STATE line hides consistently during closed TradFi
  sessions; genuine unknown-calendar cases (weekday closures outside coverage)
  remain honestly flagged. Numerical sections unchanged: 20 of 22 code sections
  byte-identical; 12/12 display-mirror verification cases pass. The author subsequently compiled and rendered the final source in TradingView (editor version 150).
- **Adaptive IMPULSE envelope made causal** — band limits derive exclusively from
  *previous* eligible model events (median ± 2 robust scales over the configured
  window). The current observation never moves its own limits; circles require
  new valid evidence; the reference FIFO is never advanced by non-eligible
  events; genuine zero values remain valid observations.
- **Band persistence and closure behavior** — between eligible events the last
  evaluated limits are held; scheduled full market closures hide the band;
  reopening restores it without artificial warm-up; `plot.style_linebr` prevents
  optical bridges across closures.
- **STATE momentum measured between confirmed events** — slope/acceleration are
  differences of accepted STATE observations, held between events (no chart-bar
  artifacts); momentum/exhaustion markers are event-gated.
- **STATE extreme regime rebuilt on the event clock** — the robust reference for
  exhaustion crosses now uses previous valid analysis events (event-gated FIFO);
  hysteresis (enter 2.0 / exit 1.25) preserved; exhaustion is evaluated in the
  old established regime before exit and fires once per regime.
- **STATE extreme-entry triangles removed** — the `show_extremes` input and its
  markers are gone (potential entry-marker misreading); internal extreme-regime
  detection for exhaustion crosses retained.
- **Coupling contract gating** — the coupling engine requires a 1h coupling
  timeframe and a chart timeframe ≤ 1h; unsupported configurations report
  `UNAVAILABLE · 1h / chart ≤1h required` instead of estimating.
- **Regime background colors unified with the TFPS palette** — strong positive /
  negative macro regimes tint the pane with subtle support-cyan / headwind-amber
  keyed to `support_col` / `headwind_col`, theme-aware transparency (Dark 88 /
  Light 93). Display-only: thresholds, regime conditions and all numerics
  unchanged.

### Added
- **Illustrated handbook, second edition** — `docs/USER_GUIDE.md` (14 chapters,
  10 chart examples, 8 explanatory diagrams, expandable
  technical notes) with assets under `docs/assets/charts/` and
  `docs/assets/diagrams/`; standalone HTML reading edition
  `docs/TFPS_Handbook_v1.3_Illustrated_Second_Edition.html` (self-contained).
- `tests/unit/test_env_envelope_mirrors.py` — 13 causal-envelope / event-momentum /
  exhaustion-latch mirror tests (synthetic model events).
- Earlier v1.3 runtime witness (TradingView runtime, BYBIT:BTCUSDT.P 1h): 15/15 envelope
  circles alignment-verified; Christmas closure cycle (Dec 24–28, 2026) shows
  hold → hide → reopen behavior on real data.

### Verified
- Offline suite (final public package): 107 passed (102 original tests, four publication-audit checks, one 12-case display-classifier regression)
  (`pytest tests/ validation/`); `verify_release.py`, `audit_public_files.py`
  and `reproduce_validation.py` PASS; the golden-oracle direct runner reports 3,148 assertions passed.
- The preceding source compiled with 0 errors and 0 warnings; the final source was subsequently compiled and rendered manually by the author. The manual check does not include an independent LF-normalized readback.
- Kernel sections byte-identical to the previously independently-audited canonical (sections
  01–14, 17–19); changed sections limited to the documented envelope and event-momentum changes,
  version labels, the display-only color change and the two weekend-display hunks.

### Known issues (operator-reported; v1.3.1 backlog)
- **Pine Profiler execution timeout ([#1](https://github.com/ayana-ai/tfps-tradfi-pressure-score/issues/1)).** TFPS exceeded TradingView Pine Profiler's execution-time allowance on the operator's account; ordinary realtime chart operation worked. Bottleneck and profiling-overhead contribution unverified.
- **Bar Replay IMPULSE histogram ([#2](https://github.com/ayana-ai/tfps-tradfi-pressure-score/issues/2)).** In Bar Replay (1h chart, fixed 1h analysis, follow-chart off, 3× speed) STATE, the adaptive envelope and the dashboard kept updating, but IMPULSE histogram bars were absent. Cause and numerical-vs-presentation scope unverified.
- Both are accepted for v1.3, tracked as public GitHub issues, and reserved for targeted reproduction in v1.3.1. No mathematical semantics were modified.


## [1.1] — Confirmed events and interval matching (2026-12-26)

### Changed
- **IMPULSE source-event identity.** Per-source consumption
  watermarks: a source's normalized impulse enters a model-event IMPULSE only
  if its data is present AND its latest confirmed bar has not been consumed
  yet. Stale / forward-filled returns can no longer be re-mixed into later
  model events. Asynchronous publications are consumed at the next event; genuine zero returns stay real observations; STATE is unaffected.
- **Coupling interval contract from actual close timestamps.**
  Candidate pairs are verified against the source's real `time_close`
  timestamps (current-bar duration + previous-close contiguity). Shortened /
  non-contiguous intervals are rejected into a separate `coup_short_*`
  category and never enter the primary correlation.
- **Golden oracle made `time_close`-aware** (`validation/golden_oracle/
  oracle_time_contract.py`): an optional 6th bar element carries the actual
  close timestamp, so the independent oracle no longer shares the
  assumed-duration limitation for shortened bars. 5-element bars keep the
  historic behavior (existing fixtures/tests unchanged).

### Added
- `tests/unit/test_temporal_contracts.py` — 16 mirror + negative-control tests
  for source-event consumption and interval matching, including the oracle shortened-bar fail-closed control.
- Synthetic-model evaluation of the consumption contract over the
  26–30 Nov 2026 window (labeled SYNTHETIC; not a runtime capture) — archived
  in the internal research repository.
- FEEDS-row `s` counter + oracle-log `coup_short_*` / `*_iN_ev` / `*_iNew` /
  `fixRev` diagnostic fields (display/observability only; no statistic changes).

### Verified
- Offline suite: 96 passed (`pytest tests/ validation/`); `verify_release.py`
  PASS; `reproduce_validation.py` PASS.
- Independent review (archived report): IMPULSE event consumption passed, and the coupling oracle finding was repaired,
  missing-data handling PASS_WITH_FINDINGS (pre-existing neutral-sample
  property, disclosed).
- TradingView: saved version readback LF-normalized SHA256 == `ab1ae7c9`;
  chart instance re-instantiated on reload and renders the `TFPS 1.1`
  identity band. 



## [1.0] — model foundation

### TFPS indicator (Pine v6)
- Multi-factor macro-pressure model: SPY, VIX, DXY, US10Y.
- Robust normalization (rolling median + IQR/1.349, clamped to [-3, +3]).
- Adaptive factor weighting with concentration cap (IC-driven, shrunk toward priors).
- Session-aware data freshness (CURRENT / EXPECTED_STALE / UNEXPECTED_STALE / NO_DATA).
- BTC–TradFi coupling on confirmed hourly intervals (exact endpoint reconstruction).
- WHY decomposition of STATE changes (factor / weight / interaction / nonlinear).
- Three dashboard profiles: COMPACT / STANDARD / RESEARCH; Dark / Light themes.
- Four display states: ACTIVE / MARKET_CLOSED / DATA_UNAVAILABLE / UNKNOWN_CALENDAR.
