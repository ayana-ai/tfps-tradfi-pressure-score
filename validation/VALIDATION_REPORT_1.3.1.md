# TFPS v90 1.3.1 — Performance & Bar Replay Verification Report

**Version:** TFPS v90 1.3.1 · **Date:** 2026-12-29 (CET)
**Source:** [Pine Script v6](../src/TFPS_TradFi_Pressure_Score.pine) · 155,429 bytes · 2,939 lines
**SHA256:** `f7e89e092a37b48af2da38a774cbd93b90a01b2df7b72023c933f4986b91d1e0`

This report documents the v1.3.1 maintenance release: faster statistical
calculations, reduced redundant data processing, and a corrected time reference
for confirmed Bar Replay observations. It separates **operator-verified**
runtime evidence from **self-collected** offline evidence and states the
remaining limitations honestly.

---

## 1. What changed in v1.3.1

### 1.1 Performance (incremental statistics)

The IC and coupling correlation windows previously re-scanned their retained
sample. v1.3.1 keeps an incremental five-raw-moment accumulator
(`TfpsMoments`: `sx, sy, sxx, syy, sxy, count`) per window:

- A new pair is added once on push; the oldest pair is removed on FIFO eviction.
- Coupling split-window stability reuses the two disjoint half-window
  accumulators instead of recomputing both halves from scratch.
- Identical source data requests are reused; redundant calendar/time
  computation is reduced.
- The accumulators are rebuilt from the retained sample at a bounded rebase
  interval (`moment_rebase_interval = 256`) to suppress long-run floating-point
  drift. The budgets `qxx/qyy/ops` bound cancellation error.
- An ordered Pearson reference reducer (`f_rho_ordered`) is retained for
  numerically sensitive windows (near-zero variance, near decision boundaries).

**No mathematical semantics changed.** STATE, IMPULSE, the adaptive weights,
the coupling contract and the normalization are unchanged from v1.3. The
optimization changes how the same correlations are computed, not what they are.

### 1.2 Bar Replay decision-clock correction

In v1.3, the decision clock selected wall time (`timenow`) for any bar flagged
`barstate.isrealtime`, including the most recently confirmed bar. During Bar
Replay this could make a confirmed historical bar evaluate its freshness against
the replay's execution timestamp instead of its own bar close, suppressing the
IMPULSE histogram and mis-classifying feed freshness.

v1.3.1 evaluates every **confirmed** chart bar — including the last confirmed
bar — at its own `time_close`:

```pine
bool use_live_clock = barstate.isrealtime and not barstate.isconfirmed
float decisionClock = float(use_live_clock ? timenow : time_close)
```

Wall time (`timenow`) is retained only for the still-open live preview. The
coupling freshness header uses the same `decisionClock`. This is a
**time-semantics correction**, not only a presentation fix: freshness-driven
model events (IMPULSE admission, envelope, extreme/momentum classification,
reliability) now key off the bar's own close during replay. Consumed source
observations still never manufacture new synthetic impulses, and weekend /
holiday / data-gap behaviour is unchanged.

### 1.3 Version labels

The release source differs from the operator-verified RC4 candidate in exactly
two version-label lines (source header and dashboard identity string) and
nothing else. Byte delta = −8 bytes (the two `" RC4"` suffixes).

---

## 2. Evidence classes

| Class | Meaning |
|---|---|
| **OPERATOR_VERIFIED** | Observed by the operator (Jorge Steffen) in TradingView on 2026-12-29, with Sol for analysis and testing. Configuration-specific; not generalized to all accounts. |
| **SELF_COLLECTED_OFFLINE** | Deterministic Python mirrors / contract tests run from this repository. Not a Pine runtime certification. |
| **SYNTHETIC** | Offline fixtures; prove contract properties, not market behaviour. |

### 2.1 Operator-verified runtime evidence (TradingView, 2026-12-29)

| Version | Observation | Class |
|---|---|---|
| v1.3 | Regular operation OK; Pine Profiler exceeded the account runtime limit | OPERATOR_VERIFIED |
| RC1 | Compiles; Profiler still times out | OPERATOR_VERIFIED |
| RC2 | Profiler succeeds; total runtime 5.9 s | OPERATOR_VERIFIED |
| RC3 | Total runtime under 5 s; largest remaining hotspot just over 10 % | OPERATOR_VERIFIED |
| RC4 | Bar Replay tested successfully at 3×–10× speed | OPERATOR_VERIFIED |
| RC4 | IMPULSE histogram, STATE, adaptive band and Research dashboard observed visually | OPERATOR_VERIFIED |
| RC4 | Profiler re-run successful, still under 5 s | OPERATOR_VERIFIED |

The release source is the RC4 candidate minus two version labels (LABEL_ONLY_DIFF,
§1.3). A fresh TradingView readback of the label-only source was not performed;
the operator runtime evidence above applies to the functionally identical RC4
candidate. This is a platform/quota limitation, disclosed rather than worked
around.

### 2.2 Self-collected offline evidence (this repository)

- **Full offline suite:** `python -m pytest tests/ validation/ -q` — see §3.
- **Release identity:** `python scripts/verify_release.py` — source SHA256,
  size, Pine v6 header, Apache-2.0 SPDX, structure, manifest consistency.
- **Publication safety:** `python scripts/audit_public_files.py` — exact-path
  inventory + content scan.
- **Incremental-moment parity:** `tests/unit/test_incremental_moments_parity.py`
  proves the incremental accumulator reproduces direct Pearson correlation on
  the same window (even/odd sizes, missing vs. zero observations, FIFO eviction,
  rebase drift suppression, correlation edge cases, split-window halves).
- **Replay-clock mirrors:** `tests/unit/test_replay_clock_mirrors.py` proves the
  corrected clock semantics (confirmed replay bar uses bar close, open live
  preview keeps wall clock, execution-date invariance, closure/weekend/holiday/
  early-close handling, no synthetic impulses, coupling freshness shares the
  clock) and that the released source contains the fix and the release label.

These are Python mirrors of the Pine kernel. They prove the algorithmic and
contract properties; they are **not** a Pine runtime certification.

---

## 3. Offline test results

Run from the repository root with a Python that has pytest installed:

```
python -m pytest tests/ validation/ -q
python scripts/verify_release.py
python scripts/audit_public_files.py
python scripts/reproduce_validation.py
```

| Suite | Result |
|---|---|
| Existing model / coupling / temporal / WHY / golden-oracle / session-calendar / source-identity / publication tests | PASS |
| New: replay-clock mirrors (19) | PASS |
| New: incremental-moment parity (9) | PASS |
| `verify_release.py` | PASS |
| `audit_public_files.py` | PASS |
| `reproduce_validation.py` | PASS |

The exact per-suite counts are recorded in the release manifest
(`verification.pytest_count`) and reproduced by the commands above.

---

## 4. Reproducibility

A fresh clone can reproduce the offline evidence:

```
git clone https://github.com/ayana-ai/tfps-tradfi-pressure-score.git
cd tfps-tradfi-pressure-score
git checkout v1.3.1
python -m pip install pytest
python -m pytest tests/ validation/ -q
python scripts/reproduce_validation.py
```

No market data, TradingView credentials or network access are required for the
offline checks. The Pine source itself requires TradingView to compile/render.

---

## 5. Remaining limitations (unchanged from v1.3, plus v1.3.1 notes)

- **Pine runtime:** compile/render and Bar Replay behaviour require real
  TradingView evidence. The offline suite does not and cannot certify it.
- **Realtime-to-history parity:** a complete live-session value comparison over
  a full session is not established; the proven subset and test plan are
  documented in `realtime_reload/DISCLOSURE.md`.
- **Operator performance numbers are configuration-specific.** The sub-5 s
  profiler runtime and 3×–10× replay observations were made on the operator's
  TradingView plan, chart and data set. They are not guaranteed across all
  accounts, configurations or data histories.
- **Incremental-moment parity is an offline algorithmic proof.** It shows the
  accumulator matches direct Pearson on the modelled windows; it is not a
  TradingView numerical-runtime parity measurement.
- **COUPLING measures association, not causation.** No out-of-sample forecasting
  or trading performance is established.
- The 2026–2027 NYSE holiday calendar is an approximation; actual venue and
  feed hours can differ.

---

## 6. Source identity

| Field | Value |
|---|---|
| Release source | `src/TFPS_TradFi_Pressure_Score.pine` |
| SHA256 | `f7e89e092a37b48af2da38a774cbd93b90a01b2df7b72023c933f4986b91d1e0` |
| Size | 155,429 bytes |
| Lines | 2,939 |
| Version label | `TFPS v90 1.3.1` |
| Operator-verified candidate | RC4 `6e5122f6c4acad7d6d05c951f62ea566e388094829ae5c7942cc20fabfb346c1` |
| Relationship | LABEL_ONLY_DIFF (two version-label lines, −8 bytes) |
| Prior release | v1.3.0 `4b627c0e6b1e5e640b200bf9fbdf6e69e044c445a9b4ff8ae97956db8d9c86bb` |
| License | Apache-2.0 |
