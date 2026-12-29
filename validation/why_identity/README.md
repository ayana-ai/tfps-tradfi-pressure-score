# WHY Identity — Decomposition Identity + Snapshot Lifecycle

For an eligible event with a valid baseline, the TFPS dashboard explains the STATE change as a decomposition:

```
dSTATE = d_factor_values + d_factor_weights + d_interaction + d_nonlinear
```

with residual ≤ 1e-6, and ranks the dominant driver from true
previous-vs-current snapshot differences. Two contracts are verified here:

1. **Numerical identity** — the four components sum to the STATE change
   within tolerance (midpoint/tanh decomposition).
2. **Snapshot lifecycle (WHY-01 fix)** — the snapshot refresh must be the
   LAST statement of the event block, AFTER every consumer (decomposition +
   driver ranking). The historical defect (v151): the refresh ran BEFORE the
   ranking, so the ranking read `prev == cur` and all eight factor
   value/weight terms collapsed to 0.000 — only Interaction/NL survived as
   "Moved by" drivers (an observed dashboard symptom: "Moved by: Nonlinear
   -0.00003 · SPY 0.000").

## Test

`test_why_identity.py` — pytest-compatible AND directly runnable. Nine
tests: T1–T8 (single-factor changes, weight change, opposing factors,
floor behaviour, no-change, missing baseline, market closed) plus the
identity-residual bound. Each scenario runs BOTH the defective (v151) and
fixed (v152) snapshot lifecycle and asserts the fixed version attributes the
move correctly while the defective version reproduces the collapse — a
built-in negative control.

**Reproduction check (2026-12-24):** the reference suite reproduces the
archived evidence values exactly (T1 SPY +0.169298, T2 VIX +0.145747,
T3 SPY +0.026770, T4 SPY +0.166976, T5a SPY +0.003467, T5b SPY +0.397109;
archived: `why01_regression_results.json`, `all_pass: true`).

## Provenance

These tests adapt the archived regression suite to use assertions rather than writing results to a research directory. The scenarios and mirror calculations are unchanged, using only synthetic inputs.

## Evidence state

| Item | State |
|---|---|
| WHY-01 lifecycle defect + fix (mirror level) | VERIFIED (9/9 tests reproduce archived values) |
| Pine-side WHY block identity across candidate lineage | VERIFIED (static: `expl_*` regions byte-identical v155/v156/publication candidate, reported in the earlier independent review) |
| Live-dashboard rendering of the explanation | CONDITIONAL (rendering observed in realchart evidence; the 4-state suppression matrix was only partially exercised — see the [realtime scope](../realtime_reload/DISCLOSURE.md)) |
