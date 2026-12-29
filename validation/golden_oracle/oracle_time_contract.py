#!/usr/bin/env python3
"""oracle_time_contract.py — TFPS coupling Golden Oracle: repaired time contract (pure core).

PROVENANCE
==========
Represents the REPAIRED Golden Oracle time contract (repaired 2026-12-23
during the TFPS correctness-and-release workstream).

Original repaired script (read-only internal archive, DO NOT edit):
  05_coupling/golden_oracle_real_r1.py
  sha256 d2b47c826634813b... (full hash pinned in the internal evidence inventory)

This module is a FUNCTION-LEVEL EXTRACTION of the alignment logic
(align_variant_a / align_variant_b / build_btc_close_map / pearson / stability)
from that script, with the TradingView-CSV loading and the hardcoded datalake
EXPORT_DIR removed so the contract can be exercised on SYNTHETIC inputs in a
public repository. The arithmetic and gating rules are unchanged:

  REPAIR (what was wrong before — the ORIGINAL defective oracle):
    The pre-repair oracle (golden_oracle_real.py, sha256
    3e3a9898934cdc65...) computed
      factor_return = log(f_close / prev_close)          [close-to-close]
    but compared it against BTC over [f_open, f_open+3600)  [open-based window]
    and set duration_s = tf_sec UNCONDITIONALLY (no continuity check).
    Across session gaps prev_close_time != f_open, so the two legs did NOT
    cover the same absolute interval. That oracle is SUPERSEDED and must not
    be presented as the current reference (see SUPERSEDED_ORIGINS.md).

  REPAIR (this contract):
    VARIANT A (session-intrabar):
      factor_return_A = ln(f_close / f_open)
      btc_return_A    = ln(btc_close_at(f_close) / btc_close_at(f_open))
      Both legs use the SAME interval [f_open, f_close] -> time-identical by
      construction.
    VARIANT B (close-to-close):
      factor_return_B = ln(f_close / prev_close)
      btc_return_B    = ln(btc_close_at(f_close) / btc_close_at(prev_close))
      Both legs use the SAME two absolute timestamps
      [prev_close_time, f_close_time] -> time-identical by construction.
    PRIMARY statistic: ONLY pre-registered, time-comparable intervals
      (contiguous: prev_close_time == f_open, AND standard duration 3600 s).
      Overnight/weekend gaps are registered SEPARATELY and excluded from the
      primary statistic. Non-consecutive intervals are NEVER zero-filled or
      silently included.

TIME-CLOSE REPAIR (runtime-closure line, 2026-12-26)
====================================================
Independent-review finding F-1 (MEDIUM): this module built factor close timestamps as
`open + tf_sec` by construction, and its 5-element bar tuple carried NO actual
close time. A SHORTENED final-session bar (e.g. a 30-minute bar before an
early close) was therefore structurally invisible: it entered the PRIMARY
statistic with a BTC endpoint up to 1h past the bar's real close — the same
unverified-duration assumption the Pine FIX-5 closed on the indicator side.
The acceptance standard requires the independent oracle NOT to share that
assumption.

REPAIR (additive, backward-compatible):
  - A bar tuple MAY carry an optional 6th element: the ACTUAL close timestamp
    (epoch seconds). 5-element bars keep the historic `open + tf_sec` behavior
    (frozen-contract continuity for the existing fixtures/tests).
  - When an actual close time is present, interval length and contiguity are
    derived from ACTUAL timestamps. A bar whose actual duration != the
    registered std duration, or whose previous actual close != current open
    (non-contiguous), is registered in the GAP registry with its ACTUAL span
    and never enters the primary statistic.
  - `test_fix5_oracle_rejects_shortened_bar` (tests/unit/test_temporal_contracts.py)
    is the negative control: it demonstrates the defect on the 5-element path
    and the repair on the 6-element path (fail-closed).

SYMBOL IDENTITY (frozen oracle identity, 2026-12)
===============================================
  SPY   -> BATS:SPY        (factor: risk appetite)
  VIX   -> CBOE_DLY:VIX    (factor: market stress)
  DXY   -> TVC:DXY         (factor: USD liquidity)
  US10Y -> TVC:US10Y       (factor: 10y yield)
  BTC   -> CRYPTO:BTCUSD   (coupling benchmark; NOT the chart instrument)
Live-chart inputs (AMEX:SPY, CBOE:VIX, INDEX:BTCUSD defaults) are a DIFFERENT
experiment and must not be mixed with oracle identities (archived finding).

Unit conventions: timestamps are epoch SECONDS (int); prices are positive
floats. Pair tuples are (btc_return, factor_return) as log returns.
"""
from __future__ import annotations

import math
from collections import Counter

STD_DURATION_S = 3600  # registered primary-interval duration (1h)


def _bar_close_s(bar, tf_sec, i, prev_bars=None):
    """Actual close timestamp (epoch s) of factor bar i.

    6-element bar: (open, o, h, l, c, close_s) -> use the actual close_s.
    5-element bar: historic contract -> open + tf_sec.
    """
    if len(bar) >= 6 and bar[5] is not None:
        return int(bar[5])
    return int(bar[0]) + tf_sec


def build_btc_close_map(btc_bars, tf_sec):
    """Build {close_time_epoch_s: close_price}. A bar [t, t+tf) closes at t+tf."""
    close_map = {}
    for b in btc_bars:
        open_s, _o, _h, _l, c = b[0], b[1], b[2], b[3], b[4]
        close_s = _bar_close_s(b, tf_sec, 0)
        close_map[close_s] = c
    return close_map


def btc_close_at(close_map, t_s):
    """BTC close at absolute time t (close of the bar that ENDS at t)."""
    p = close_map.get(t_s)
    if p is None:
        return None, None
    return p, t_s


def pearson(pairs):
    """Pearson rho with the registered variance guard (1e-10) and n<30 -> None."""
    if len(pairs) < 30:
        return None, len(pairs)
    xs = [p[0] for p in pairs]
    ys = [p[1] for p in pairs]
    n = len(xs)
    mx = sum(xs) / n
    my = sum(ys) / n
    cov = sum((x - mx) * (y - my) for x, y in zip(xs, ys))
    vx = sum((x - mx) ** 2 for x in xs)
    vy = sum((y - my) ** 2 for y in ys)
    if vx < 1e-10 or vy < 1e-10:
        return None, n
    return cov / math.sqrt(vx * vy), n


def stability(pairs, chunk=30):
    """|rho_first_half - rho_second_half| (stability guard); None if too few."""
    if len(pairs) < 2 * chunk:
        return None
    half = len(pairs) // 2
    rho1, _ = pearson(pairs[:half])
    rho2, _ = pearson(pairs[half:])
    if rho1 is None or rho2 is None:
        return None
    return round(abs(rho1 - rho2), 4)


def align_variant_a(factor_bars, btc_close_map, tf_sec, std_duration_s=STD_DURATION_S):
    """Variant A (session-intrabar): factor ln(close/open) vs BTC over the
    SAME [f_open, f_close].

    TIME_CLOSE-AWARE (2026-12 repair): when a bar carries an actual close
    timestamp (6th element), f_close is that actual time. Primary membership
    requires contiguous (prev actual close == current open) AND standard
    duration (actual close - open == std). A shortened or non-contiguous bar
    is registered in the gap registry with its ACTUAL span, never primary.
    """
    pairs_primary = []
    pairs_gap = []
    events = []
    exclusions = Counter()

    for i in range(len(factor_bars)):
        f_open_s = int(factor_bars[i][0])
        f_o = factor_bars[i][1]
        f_c = factor_bars[i][4]
        f_close_s = _bar_close_s(factor_bars[i], tf_sec, i)
        actual_dur_s = f_close_s - f_open_s

        prev_close_s = None
        if i > 0:
            prev_close_s = _bar_close_s(factor_bars[i - 1], tf_sec, i - 1)

        contiguous = (prev_close_s == f_open_s) if prev_close_s is not None else False
        is_std_duration = (actual_dur_s == std_duration_s)

        btc_start, btc_start_t = btc_close_at(btc_close_map, f_open_s)
        btc_end, btc_end_t = btc_close_at(btc_close_map, f_close_s)

        ev = {
            "idx": i,
            "prev_factor_close_timestamp": prev_close_s,
            "current_factor_open_timestamp": f_open_s,
            "current_factor_close_timestamp": f_close_s,
            "interval_continuity": (
                "contiguous" if contiguous else ("gap" if prev_close_s is not None else "first")
            ),
            "actual_interval_length_s": actual_dur_s,
            "btc_start_time": btc_start_t,
            "btc_end_time": btc_end_t,
            "return_convention": "A_session_intrabar_open_to_close",
        }

        if btc_start is None:
            ev["exclusion_reason"] = "no_btc_at_interval_start"
            exclusions["no_btc_at_start"] += 1
            events.append(ev)
            continue
        if btc_end is None:
            ev["exclusion_reason"] = "no_btc_at_interval_end"
            exclusions["no_btc_at_end"] += 1
            events.append(ev)
            continue
        if btc_start <= 0 or btc_end <= 0:
            ev["exclusion_reason"] = "nonpositive_btc"
            exclusions["nonpositive_btc"] += 1
            events.append(ev)
            continue
        if f_o <= 0 or f_c <= 0:
            ev["exclusion_reason"] = "nonpositive_factor"
            exclusions["nonpositive_factor"] += 1
            events.append(ev)
            continue

        btc_return = math.log(btc_end / btc_start)
        factor_return = math.log(f_c / f_o)  # open-to-close (SAME interval)

        ev["btc_return"] = btc_return
        ev["factor_return"] = factor_return
        ev["time_identical"] = True  # same [f_open, f_close] for both legs

        if contiguous and is_std_duration:
            pairs_primary.append((btc_return, factor_return))
            ev["in_primary_statistic"] = True
        else:
            pairs_gap.append((btc_return, factor_return))
            ev["in_primary_statistic"] = False
            ev["gap_reason"] = "non_contiguous" if not contiguous else "non_std_duration"
            exclusions["gap_not_in_primary"] += 1
        events.append(ev)

    return pairs_primary, pairs_gap, events, exclusions


def align_variant_b(factor_bars, btc_close_map, tf_sec, std_duration_s=STD_DURATION_S):
    """Variant B (close-to-close): factor ln(close/prev_close) vs BTC over the
    SAME two absolute timestamps [prev_close, f_close].

    TIME_CLOSE-AWARE (2026-12 repair): both close timestamps come from the bars'
    ACTUAL close times when present. Primary membership requires contiguous
    (prev actual close == current open) AND actual span == std duration. Gap
    spans carry their TRUE duration, never an assumed 3600 s.
    """
    pairs_primary = []
    pairs_gap = []
    events = []
    exclusions = Counter()

    for i in range(1, len(factor_bars)):
        f_open_s = int(factor_bars[i][0])
        f_c = factor_bars[i][4]
        f_close_s = _bar_close_s(factor_bars[i], tf_sec, i)
        prev_close_s = _bar_close_s(factor_bars[i - 1], tf_sec, i - 1)
        prev_close_val = factor_bars[i - 1][4]

        contiguous = (prev_close_s == f_open_s)
        actual_span = f_close_s - prev_close_s

        btc_start, btc_start_t = btc_close_at(btc_close_map, prev_close_s)
        btc_end, btc_end_t = btc_close_at(btc_close_map, f_close_s)

        ev = {
            "idx": i,
            "prev_factor_close_timestamp": prev_close_s,
            "current_factor_open_timestamp": f_open_s,
            "current_factor_close_timestamp": f_close_s,
            "interval_continuity": "contiguous" if contiguous else "gap",
            "actual_interval_length_s": actual_span,  # prev_close -> f_close (ACTUAL)
            "btc_start_time": btc_start_t,
            "btc_end_time": btc_end_t,
            "return_convention": "B_close_to_close",
        }

        if btc_start is None:
            ev["exclusion_reason"] = "no_btc_at_prev_close"
            exclusions["no_btc_at_start"] += 1
            events.append(ev)
            continue
        if btc_end is None:
            ev["exclusion_reason"] = "no_btc_at_current_close"
            exclusions["no_btc_at_end"] += 1
            events.append(ev)
            continue
        if btc_start <= 0 or btc_end <= 0:
            ev["exclusion_reason"] = "nonpositive_btc"
            exclusions["nonpositive_btc"] += 1
            events.append(ev)
            continue
        if prev_close_val is None or prev_close_val <= 0 or f_c <= 0:
            ev["exclusion_reason"] = "nonpositive_factor"
            exclusions["nonpositive_factor"] += 1
            events.append(ev)
            continue

        btc_return = math.log(btc_end / btc_start)
        factor_return = math.log(f_c / prev_close_val)

        ev["btc_return"] = btc_return
        ev["factor_return"] = factor_return
        ev["time_identical"] = True

        if contiguous and actual_span == std_duration_s:
            pairs_primary.append((btc_return, factor_return))
            ev["in_primary_statistic"] = True
        else:
            pairs_gap.append((btc_return, factor_return))
            ev["in_primary_statistic"] = False
            ev["gap_reason"] = "non_contiguous" if not contiguous else f"span_{actual_span}s"
            exclusions["gap_not_in_primary"] += 1
        events.append(ev)

    return pairs_primary, pairs_gap, events, exclusions


def infer_tf_sec(bars):
    """Infer bar timeframe (s) from the most common small positive spacing
    (robust to session gaps). Same rule as the original repaired script."""
    if len(bars) < 2:
        return 3600
    spacings = [bars[i][0] - bars[i - 1][0] for i in range(1, len(bars)) if bars[i][0] > bars[i - 1][0]]
    if not spacings:
        return 3600
    cnt = Counter(s for s in spacings if s <= 7200)
    if cnt:
        return min(cnt, key=lambda s: -cnt[s])
    return min(spacings)