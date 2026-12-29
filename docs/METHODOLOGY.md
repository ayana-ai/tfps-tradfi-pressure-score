# TFPS — Methodology

TFPS computes a bounded macro-pressure score from four traditional-market
feeds. The pipeline has five stages.

## 1. Confirmed source observations

For each feed (SPY, VIX, DXY, US10Y), TFPS requests a tuple in the **model
timeframe** (default: fixed 1h, independent of the chart timeframe). It reads
the **last confirmed** observation (`[1]` references), never the still-forming
bar. The tuple carries: previous confirmed close, open/close timestamps, prior
SMA20, three historical quantiles for STATE, three for IMPULSE, and the previous
confirmed log return.

- **STATE raw** = `log(close / SMA20)` — log distance from the 20-period mean.
- **IMPULSE raw** = `log(close / close[1])` — confirmed one-model-bar log return.

Computing IMPULSE in the source's own model-timeframe context is essential:
subtracting chart-timeframe samples would change its time unit.

## 2. Robust normalization

Each raw series is centered at its rolling median and scaled by an IQR-based
dispersion estimate (`IQR / 1.349`), then clamped to `[-3, +3]`:

```
z = (x - median) / max(IQR / 1.349, 1e-10)
normalized = clamp(z, -3, +3)
```

The denominator floor is a numerical safeguard for flat distributions, not
statistical evidence.

## 3. Adaptive factor weights

The four feeds start from user-configurable **priors** (defaults: SPY 35%, VIX 20%,
DXY 30%, US10Y 15%; normalized together). As confirmed signal/return pairs
accumulate, the model may shift weight toward factors with positive historical
information coefficient (IC):

- Adaptation is **inactive** below a maturity threshold (`eff_n < 50`).
- A shrinkage coefficient `lambda` (capped at 0.8) blends priors with evidence.
- A final projection keeps weights nonnegative, summing to 1, with no factor
  above the configured cap (`w_max_pct`, default 50%).

> **Provenance note:** the 35/20/30/15 priors are documented working
> assumptions (reported 2020–2025 correlation screening), **not** independently
> recovered optimizations. The prior-weight screening evidence is part of the
> internal research archive and is not part of this public package
> (PRIOR_CALIBRATION_PROVENANCE = UNVERIFIED).

## 4. Core scores

VIX, DXY and US10Y are **sign-inverted** so a positive normalized signal
consistently represents the hypothesized BTC-supportive side. These orientations
are modeling assumptions, not facts about every regime.

```
weighted_state   = w_spx·x_spx + w_vix·(−x_vix) + w_dxy·(−x_dxy) + w_us10y·(−x_us10y)
tfps_state       = tanh(0.5 · weighted_state)
```

IMPULSE is computed the same way from the impulse normalizations. `tanh` keeps
both on a bounded `(-1, +1)` scale.

**IMPULSE consumption contract.** Each source's confirmed
one-model-bar return is consumed at most once across model events, gated by a
per-source consumption watermark (`*_impulse_seen`). A source contributes its
normalized impulse to a model-event IMPULSE only if (a) its data is present
(the `*_impulse_ok` guard) and (b) its latest confirmed bar has not been
consumed yet (`*_impulse_new`). While a source is stale — market closed or
feed delayed — its last confirmed return is NOT re-mixed into later model
events; its impulse contribution is held neutral (0.0) for those events. This
prevents a forward-filled observation from manufacturing repeated impulses.
Asynchronous publication is preserved: a bar published between two model
events is consumed at the next event (the watermark compares against the last
consumed bar, not the previous chart bar). A genuine zero return (close equal
to the prior close, valid timestamps) stays a real observation. STATE is
level-based and is not gated by this mechanism, so STATE preservation is
independent of whether new IMPULSE evidence exists.

## 5. WHY decomposition

Each confirmed change in STATE is decomposed into four additive contributions
that reconstruct the observed change:

```
ΔSTATE ≈ Δfactor + Δweight + Δinteraction + Δnonlinear
```

The decomposition uses a midpoint derivative of `tanh`. The identity is checked
numerically (residual ≤ 1e-6); if the check fails, the explanation is **withheld**
rather than guessed. This is an accounting decomposition, not a causal
attribution of market orders.

## Coupling (separate module)

COUPLING measures **contemporaneous** association between confirmed hourly
factor returns and BTC returns over matching absolute time intervals. It:

- Uses exact BTC 5m endpoint reconstruction — no interpolation, forward
  fill, or lookahead substitution.
- Excludes nonconsecutive intervals and gaps.
- **Interval verification from actual close timestamps.** A
  candidate pair is accepted only when the source's ACTUAL close timestamps
  (`time_close`) verify the interval: the current bar's real close sits exactly
  one coupling interval after its open (`*_v5_dur`), and the previous bar's real close
  equals the current open (`*_v5_cont`). The BTC leg is then matched to the
  factor's real `[t_open, t_close]` boundaries, so both legs are time-identical
  by construction. A shortened final-session bar (e.g. before an early close)
  or any non-contiguous interval is registered in a separate rejection category
  (`coup_short_*`) and never enters the primary correlation. The earlier
  open-spacing-only check is retained as an additional gate.
- Reports Pearson correlation per factor, with a minimum sample (30) and a
  split-window stability check (≥60).
- **Does not** feed back into STATE, IMPULSE, or adaptive weights.
- **Does not** establish leadership or causation (leadership stays undetermined).

## Reproducibility

The numeric kernel is covered by offline deterministic tests
(`tests/`, `validation/`). The optional **Oracle Logger** emits bounded-period
confirmed-event diagnostics for independent comparison; it is observational and
changes no model output.
