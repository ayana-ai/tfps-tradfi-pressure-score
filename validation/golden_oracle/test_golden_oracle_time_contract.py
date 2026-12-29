#!/usr/bin/env python3
"""test_golden_oracle_time_contract.py — executable tests for the REPAIRED
TFPS coupling Golden Oracle time contract (internal research archive, 2026-12).

Runs on PURELY SYNTHETIC inputs (make_synthetic_oracle_inputs.py).
No market data. pytest-compatible (pytest collects test_* with no args) AND
directly runnable:  python3 test_golden_oracle_time_contract.py

Acceptance criteria verified (from the repair specification):
  1. TIME IDENTITY — every accepted pair's two legs cover the SAME absolute
     interval (variant A: [f_open, f_close]; variant B: [prev_close, f_close]).
  2. NON-CONSECUTIVE EXCLUSION — bars whose previous close is not contiguous
     with the current open (session gaps) NEVER enter the primary statistic;
     they are registered in the separate gap registry with a reason.
  3. GAP HANDLING — gap records carry the ACTUAL interval length (never an
     assumed 3600 s) and are flagged, never silently included.
  4. PAIR MATCHING / EXCLUSIONS — missing BTC endpoints produce explicit
     exclusion reason codes; counts reconcile:
     total events == primary + gap + endpoint-excluded.
  5. NUMERICAL TOLERANCE — stored pair returns equal the log returns
     recomputed independently from the same inputs within 1e-12.
  6. DEFECT REGRESSION (negative control) — the ORIGINAL defective contract
     (close-to-close factor return compared against an open-based BTC window
     with unconditional duration) is demonstrated to be NON-time-identical
     across a session gap; the repaired contract excludes exactly those
     cases. A suite that only ever passes proves nothing — this is the
     fail-closed control.
  7. DETERMINISM — regenerating the synthetic inputs yields identical data.
"""
from __future__ import annotations

import json
import math
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)

import oracle_time_contract as oc  # noqa: E402
from make_synthetic_oracle_inputs import make_inputs  # noqa: E402

TOL = 1e-12
_DATA = None
PASSED = 0
FAILED = 0
FAILURES = []

EXCL_VOCAB = {
    "no_btc_at_interval_start", "no_btc_at_interval_end",
    "no_btc_at_prev_close", "no_btc_at_current_close",
    "nonpositive_btc", "nonpositive_factor",
}


def get_data():
    global _DATA
    if _DATA is None:
        _DATA = make_inputs()
    return _DATA


def check(name, cond, detail=""):
    global PASSED, FAILED
    if cond:
        PASSED += 1
        print(f"  PASS  {name}")
    else:
        FAILED += 1
        FAILURES.append(name)
        print(f"  FAIL  {name}  {detail}")
        raise AssertionError(f"{name}: {detail}")


def load_bars(raw):
    return [(int(b[0]), float(b[1]), float(b[2]), float(b[3]), float(b[4])) for b in raw]


def btc_map():
    data = get_data()
    return {int(k): float(v) for k, v in data["btc_fine_close_map"].items()}


# --------------------------------------------------------------------------
def test_time_identity_variant_a():
    """[1] Variant A: every accepted event's BTC legs sit exactly on the
    factor interval [f_open, f_close], and stored returns equal independent
    recomputation from the same bar/map values (tolerance 1e-12)."""
    print("[1] time identity (variant A)")
    cmap = btc_map()
    data = get_data()
    for name, raw in data["factors"].items():
        fb = load_bars(raw)
        _prim, _gap, events, _exc = oc.align_variant_a(fb, cmap, 3600)
        checked = 0
        for ev in events:
            if "exclusion_reason" in ev:
                continue
            checked += 1
            tag = f"A/{name}/idx{ev['idx']}"
            check(f"{tag}/legs-on-factor-interval",
                  ev["btc_start_time"] == ev["current_factor_open_timestamp"]
                  and ev["btc_end_time"] == ev["current_factor_close_timestamp"],
                  f"btc window != factor window: {ev}")
            bar = fb[ev["idx"]]
            check(f"{tag}/factor-return-recompute",
                  abs(ev["factor_return"] - math.log(bar[4] / bar[1])) <= TOL,
                  "factor return != ln(close/open) of the same bar")
            check(f"{tag}/btc-return-recompute",
                  abs(ev["btc_return"] - math.log(cmap[ev["btc_end_time"]] / cmap[ev["btc_start_time"]])) <= TOL,
                  "btc return != ln(close@end / close@start)")
        check(f"A/{name}/some-events-checked", checked > 0, "no accepted events at all")


def test_time_identity_variant_b():
    """[1b] Variant B: both legs sit on the SAME two absolute timestamps
    [prev_close, f_close]."""
    print("[1b] time identity (variant B)")
    cmap = btc_map()
    data = get_data()
    for name, raw in data["factors"].items():
        fb = load_bars(raw)
        _prim, _gap, events, _exc = oc.align_variant_b(fb, cmap, 3600)
        checked = 0
        for ev in events:
            if "exclusion_reason" in ev:
                continue
            checked += 1
            check(f"B/{name}/idx{ev['idx']}/legs-same-two-times",
                  ev["btc_start_time"] == ev["prev_factor_close_timestamp"]
                  and ev["btc_end_time"] == ev["current_factor_close_timestamp"],
                  f"legs not on the same two timestamps: {ev}")
        check(f"B/{name}/some-events-checked", checked > 0)


def test_nonconsecutive_exclusion():
    """[2] Session-gap bars never enter the primary statistic; every primary
    event is contiguous + standard duration."""
    print("[2] non-consecutive intervals excluded from primary")
    cmap = btc_map()
    fb = load_bars(get_data()["factors"]["SPY"])  # SPY carries the 32h gap
    _prim, _gap, events, _exc = oc.align_variant_a(fb, cmap, 3600)
    gap_events = [ev for ev in events
                  if "exclusion_reason" not in ev and ev.get("in_primary_statistic") is False]
    check("SPY/gap-registry-not-empty", len(gap_events) >= 1, f"gap events: {len(gap_events)}")
    for ev in gap_events:
        check(f"SPY/gap-idx{ev['idx']}/not-contiguous-std",
              ev["interval_continuity"] != "contiguous" or ev["actual_interval_length_s"] != 3600,
              f"gap event claims contiguous+std: {ev}")
        check(f"SPY/gap-idx{ev['idx']}/has-gap-reason", "gap_reason" in ev, "gap event without gap_reason")
    n_primary = 0
    for ev in events:
        if ev.get("in_primary_statistic") is True:
            n_primary += 1
            check(f"SPY/primary-idx{ev['idx']}/contiguous-std",
                  ev["interval_continuity"] == "contiguous" and ev["actual_interval_length_s"] == 3600,
                  f"primary event violates contract: {ev}")
    check("SPY/primary-nonempty", n_primary > 0, "no primary pairs at all — scenario broken")


def test_gap_actual_duration():
    """[3] Gap records carry the ACTUAL span (variant B) and are never
    primary; variant A flags continuity='gap' for post-gap bars."""
    print("[3] gap handling: actual length, separate registry")
    cmap = btc_map()
    fb = load_bars(get_data()["factors"]["SPY"])
    _p, _g, events, _x = oc.align_variant_a(fb, cmap, 3600)
    post_gap = [ev for ev in events if ev.get("interval_continuity") == "gap"]
    check("SPY/A-post-gap-events-exist", len(post_gap) >= 1)
    for ev in post_gap:
        check(f"SPY/A-gap-idx{ev['idx']}/flagged-not-primary",
              ev.get("in_primary_statistic") is False, f"post-gap event wrongly primary: {ev}")
    _p2, _g2, eventsB, _e2 = oc.align_variant_b(fb, cmap, 3600)
    span_events = [ev for ev in eventsB if ev.get("interval_continuity") == "gap"]
    check("SPY/B-gap-events-exist", len(span_events) >= 1)
    for ev in span_events:
        check(f"SPY/B-gap-idx{ev['idx']}/true-span-recorded",
              ev["actual_interval_length_s"] > 3600,
              f"gap span collapsed to std duration: {ev}")
        check(f"SPY/B-gap-idx{ev['idx']}/not-primary",
              ev.get("in_primary_statistic") is False, "non-std span entered primary")


def test_pair_count_reconciliation():
    """[4] total events == primary + gap + endpoint-excluded, for every
    factor x variant; exclusion reasons come from the registered vocabulary."""
    print("[4] pair matching + count reconciliation")
    cmap = btc_map()
    data = get_data()
    for name, raw in data["factors"].items():
        fb = load_bars(raw)
        for variant, fn in (("A", oc.align_variant_a), ("B", oc.align_variant_b)):
            prim, gap, events, exc = fn(fb, cmap, 3600)
            n_excluded = sum(1 for ev in events if "exclusion_reason" in ev)
            n_gap = sum(1 for ev in events if "exclusion_reason" not in ev and ev.get("in_primary_statistic") is False)
            n_prim = sum(1 for ev in events if ev.get("in_primary_statistic") is True)
            check(f"{variant}/{name}/reconciles",
                  len(events) == n_prim + n_gap + n_excluded
                  and len(prim) == n_prim and len(gap) == n_gap,
                  f"events={len(events)} prim={n_prim} gap={n_gap} excl={n_excluded} "
                  f"| prim_len={len(prim)} gap_len={len(gap)}")
            for ev in events:
                if "exclusion_reason" in ev:
                    check(f"{variant}/{name}/reason-{ev['exclusion_reason']}",
                          ev["exclusion_reason"] in EXCL_VOCAB,
                          f"unregistered exclusion reason: {ev['exclusion_reason']}")


def test_numerical_tolerance():
    """[5] pearson/n consistency + guard behaviour; primary returns finite."""
    print("[5] numerical tolerance / estimator guards")
    cmap = btc_map()
    data = get_data()
    for name, raw in data["factors"].items():
        fb = load_bars(raw)
        prim, _g, _e, _x = oc.align_variant_a(fb, cmap, 3600)
        check(f"A/{name}/primary-finite",
              all(isinstance(br, float) and isinstance(fr, float)
                  and not math.isnan(br) and not math.isnan(fr) for br, fr in prim))
        rho, n = oc.pearson(prim)
        check(f"A/{name}/pearson-n-consistent", n == len(prim))
        if len(prim) >= 30:
            check(f"A/{name}/rho-bounds", rho is not None and -1.0 <= rho <= 1.0)
        else:
            check(f"A/{name}/rho-none-below-30", rho is None,
                  "rho computed numerically below the n>=30 registration")


def test_defect_regression_negative_control():
    """[6] NEGATIVE CONTROL (fail-closed): rebuild the ORIGINAL defective
    contract on the synthetic SPY series and prove it produces
    non-time-identical pairs across the session gap; then prove the repaired
    contract contains zero such cases."""
    print("[6] negative control: defective contract regression")
    cmap = btc_map()
    fb = load_bars(get_data()["factors"]["SPY"])
    old_pairs = 0
    old_nonidentical = 0
    for i in range(1, len(fb)):
        f_open_s = fb[i][0]
        prev_close_s = fb[i - 1][0] + 3600
        f_close_s = f_open_s + 3600
        b_start, _t1 = oc.btc_close_at(cmap, f_open_s)   # old BTC window start
        b_end, _t2 = oc.btc_close_at(cmap, f_close_s)    # old BTC window end
        if b_start is None or b_end is None:
            continue
        if fb[i - 1][4] <= 0 or fb[i][4] <= 0:
            continue
        old_pairs += 1
        # OLD contract: factor leg = [prev_close, f_close] (close-to-close),
        # BTC leg = [f_open, f_open+3600) (open-based). Non-identical iff
        # prev_close != f_open (i.e. across any gap).
        if prev_close_s != f_open_s:
            old_nonidentical += 1
    check("negative-control/old-contract-produces-pairs", old_pairs > 0, f"old_pairs={old_pairs}")
    check("negative-control/old-contract-has-non-identical", old_nonidentical >= 1,
          f"expected >=1 non-time-identical old pair across the gap, got {old_nonidentical}")
    _p, _g, events, _x = oc.align_variant_a(fb, cmap, 3600)
    repaired_bad = 0
    for ev in events:
        if "exclusion_reason" in ev:
            continue
        if (ev["btc_start_time"] != ev["current_factor_open_timestamp"]
                or ev["btc_end_time"] != ev["current_factor_close_timestamp"]):
            repaired_bad += 1
        if ev.get("in_primary_statistic") is True and ev["interval_continuity"] != "contiguous":
            repaired_bad += 1
    check("negative-control/repaired-zero-nonidentical", repaired_bad == 0,
          f"repaired contract leaked {repaired_bad} non-identical cases")


def test_determinism():
    """[7] synthetic inputs regenerate identically (fixed seeds)."""
    print("[7] determinism")
    a = json.dumps(make_inputs(), sort_keys=True)
    b = json.dumps(make_inputs(), sort_keys=True)
    check("determinism/identical-regeneration", a == b)


def main():
    get_data()
    for t in (
        test_time_identity_variant_a,
        test_time_identity_variant_b,
        test_nonconsecutive_exclusion,
        test_gap_actual_duration,
        test_pair_count_reconciliation,
        test_numerical_tolerance,
        test_defect_regression_negative_control,
        test_determinism,
    ):
        t()
    print(f"\n{PASSED} passed, {FAILED} failed")
    if FAILED:
        print("FAILURES:", FAILURES)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
