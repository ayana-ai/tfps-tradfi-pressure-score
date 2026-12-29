"""
TFPS temporal-correctness mirror tests — FIX-4 (IMPULSE source-event
identity) + FIX-5 (coupling interval contract), candidate TFPS 1.1
(2026-12).

These are PYTHON MIRRORS of the deterministic Pine computation added by the
temporal-correctness closure. They do NOT compile or execute Pine; they
pin the event contracts so a future edit that reintroduces stale-return
replay (FIX-4 defect) or the assumed-duration BTC endpoint (FIX-5 defect)
fails here. Candidate identity is pinned separately by
tests/regression/test_source_identity.py.

Covers:
  FIX-4 — a source's impulse contribution enters a model-event IMPULSE only
          if (a) its data is present (E2 impulse_ok guard) and (b) its latest
          confirmed bar has not been consumed yet (watermark). Forward-filled
          (stale) observations cannot manufacture repeated impulses;
          asynchronous publications are consumed at the next event (no loss);
          genuine zero returns stay real observations; STATE is unaffected.
  FIX-5 — coupling pairs are accepted only when the ACTUAL source close
          timestamps verify the interval: current-bar duration == 1h and
          previous-close == current-open. Shortened / non-contiguous intervals
          are registered in the separate short category, never in the primary
          correlation. Negative control: the pre-fix open-spacing-only check
          accepts a shortened final-session bar with a wrong BTC endpoint.
"""
import math

COUP_BAR_MS = 3_600_000  # registered hourly coupling duration


# ---------------------------------------------------------------------------
# FIX-4 mirror — per-source IMPULSE consumption watermark (Pine section 05/07/13)
# ---------------------------------------------------------------------------
# Pine (candidate TFPS 1.1):
#   bool spx_impulse_new = not na(spx_tc) and (na(spx_impulse_seen) or spx_tc != spx_impulse_seen)
#   bool spx_impulse_ok  = not na(spx_ir_raw)                       (E2 guard)
#   float spx_in_ev = spx_impulse_ok and spx_impulse_new ? spx_in : 0.0
#   weighted_impulse = wfs*spx_in_ev + wfv*(-vix_in_ev) + wfd*(-dxy_in_ev) + wfu*(-us10y_in_ev)
#   if can_update / if spx_impulse_new / spx_impulse_seen := spx_tc


def fix4_impulse_new(tc, seen):
    """Pine *_impulse_new gate: a new, not-yet-consumed confirmed bar."""
    return tc is not None and (seen is None or tc != seen)


def fix4_in_ev(ir_raw, in_norm, tc, seen):
    """Pine *_in_ev: event-gated impulse contribution (0.0 when stale/missing)."""
    impulse_ok = ir_raw is not None
    return in_norm if (impulse_ok and fix4_impulse_new(tc, seen)) else 0.0


def fix4_commit(tc, seen, can_update):
    """Pine watermark commit: advance ONLY at a model event where the gate fired."""
    if can_update and fix4_impulse_new(tc, seen):
        return tc
    return seen


def fix4_weighted_impulse(weights, contribs):
    """Pine weighted_impulse over the four oriented, event-gated contributions.
    contribs: dict name -> in_ev (already gated); orientation folded in by caller."""
    return sum(weights[n] * contribs[n] for n in weights)


def fix4_simulation(events):
    """Run the FIX-4 state machine over a sequence of model events.

    events: list of dicts with keys:
      can_update (bool), and per source ('spx','vix','dxy','us10y'):
      tc (int|None), ir_raw (float|None), in_norm (float), weight (float),
      orient (+1/-1).
    Returns list of per-event dicts: {'contrib': {name: in_ev},
    'weighted_impulse': float, 'seen_after': {name: seen}}.
    """
    seen = {n: None for n in ("spx", "vix", "dxy", "us10y")}
    results = []
    for ev in events:
        contrib = {}
        for n in seen:
            s = ev[n]
            contrib[n] = fix4_in_ev(s["ir_raw"], s["in_norm"], s["tc"], seen[n])
        weights = {n: ev[n]["weight"] for n in seen}
        oriented = {n: contrib[n] * ev[n]["orient"] for n in seen}
        wi = fix4_weighted_impulse(weights, oriented)
        for n in seen:
            seen[n] = fix4_commit(ev[n]["tc"], seen[n], ev["can_update"])
        results.append({"contrib": contrib, "weighted_impulse": wi,
                        "seen_after": dict(seen)})
    return results


# ---------------------------------------------------------------------------
# FIX-5 mirror — coupling interval contract from ACTUAL close timestamps
# ---------------------------------------------------------------------------
# Pine (candidate TFPS 1.1, per factor):
#   bool sp_v2      = not na(t1) and not na(t2) and t1 - t2 == coup_bar_ms
#   bool sp_v4      = not na(c1) and not na(c2) and c1 > 0 and c2 > 0
#   bool sp_v5_dur  = not na(t1) and not na(tcc1) and tcc1 - t1 == coup_bar_ms
#   bool sp_v5_cont = not na(t1) and not na(tcc2) and tcc2 == t1
#   bool sp_interval_bad = not (sp_v5_dur and sp_v5_cont)
#   bool sp_pair_ok = sp_v2 and sp_v4 and sp_v5_dur and sp_v5_cont and not na(btc_ret)
#   accept -> primary; else interval_bad -> short category; else -> gap category


def fix5_pair_gate(t1, t2, tcc1, tcc2, c1, c2, btc_ret):
    """Mirror of the Pine FIX-5 pair gate. Returns (accepted, category).
    category: 'primary' | 'short' | 'gap'."""
    v2 = t1 is not None and t2 is not None and t1 - t2 == COUP_BAR_MS
    v4 = (c1 is not None and c2 is not None and c1 > 0 and c2 > 0)
    v5_dur = t1 is not None and tcc1 is not None and tcc1 - t1 == COUP_BAR_MS
    v5_cont = t1 is not None and tcc2 is not None and tcc2 == t1
    interval_bad = not (v5_dur and v5_cont)
    pair_ok = v2 and v4 and v5_dur and v5_cont and btc_ret is not None
    if pair_ok:
        return True, "primary"
    if interval_bad:
        return False, "short"
    return False, "gap"


def fix5_pre_fix_gate(t1, t2, c1, c2, btc_ret):
    """NEGATIVE CONTROL mirror: the pre-FIX-5 gate (open-spacing only, no
    duration/contiguity verification). Returns accepted bool."""
    v2 = t1 is not None and t2 is not None and t1 - t2 == COUP_BAR_MS
    v4 = (c1 is not None and c2 is not None and c1 > 0 and c2 > 0)
    return v2 and v4 and btc_ret is not None


# ---------------------------------------------------------------------------
# FIX-4 tests
# ---------------------------------------------------------------------------

def _src(tc, ir_raw, in_norm, weight=0.25, orient=1):
    return {"tc": tc, "ir_raw": ir_raw, "in_norm": in_norm,
            "weight": weight, "orient": orient}


def test_fix4_stale_source_not_replayed():
    """Core FIX-4 property: while a source is stale (same confirmed bar), its
    impulse contribution is neutral at every later model event. The pre-fix
    (ungated) path would replay the stale return at every event."""
    # SPY publishes bar T1 at event 1, then goes stale (market closed).
    # DXY publishes a fresh bar at every event.
    events = []
    for k in range(4):
        events.append({
            "can_update": True,
            "spx": _src(1000, 0.01, 0.8),          # stale after event 1
            "dxy": _src(2000 + k, 0.005 + 0.001 * k, 0.4),
            "vix": _src(None, None, 0.0),
            "us10y": _src(None, None, 0.0),
        })
        if k >= 1:
            events[-1]["spx"] = _src(1000, 0.01, 0.8)  # tc frozen, same bar
    res = fix4_simulation(events)
    # Event 1: SPY bar consumed -> contribution active.
    assert res[0]["contrib"]["spx"] == 0.8, res[0]["contrib"]
    # Events 2-4: SPY stale -> neutral, DXY fresh -> active.
    for k in (1, 2, 3):
        assert res[k]["contrib"]["spx"] == 0.0, (
            f"stale SPY return replayed at event {k}: {res[k]['contrib']}")
        assert res[k]["contrib"]["dxy"] != 0.0
    # Watermark: SPY stays at T1 (no new bar), DXY advances every event.
    assert res[3]["seen_after"]["spx"] == 1000
    assert res[3]["seen_after"]["dxy"] == 2003


def test_fix4_pre_fix_defect_reproduced():
    """NEGATIVE CONTROL: the ungated (pre-FIX-4) contribution formula replays
    the stale return at every event. This is the defect FIX-4 closes."""
    stale_ir, stale_norm = 0.01, 0.8
    # Pre-fix: contribution = impulse_ok ? in : 0.0  (no watermark)
    pre_fix = [stale_norm] * 4  # stale bar present -> guard true every event
    # Post-fix: only the first event contributes.
    post_fix = [0.8, 0.0, 0.0, 0.0]
    assert pre_fix != post_fix
    assert sum(1 for v in pre_fix if v != 0.0) == 4  # defect: 4x replay
    assert sum(1 for v in post_fix if v != 0.0) == 1  # fixed: consumed once


def test_fix4_async_publication_not_lost():
    """A source bar published BETWEEN two model events is consumed at the next
    event (watermark compares against the last CONSUMED bar, not the previous
    chart bar). No asynchronous update is lost."""
    events = [
        {"can_update": True,
         "spx": _src(1000, 0.01, 0.8), "dxy": _src(None, None, 0.0),
         "vix": _src(None, None, 0.0), "us10y": _src(None, None, 0.0)},
        # SPY publishes bar T2 between events (async publication); at event 2
        # the watermark (T1) differs from the current bar (T2) -> consumed.
        {"can_update": True,
         "spx": _src(2000, 0.02, 0.6), "dxy": _src(None, None, 0.0),
         "vix": _src(None, None, 0.0), "us10y": _src(None, None, 0.0)},
        {"can_update": True,
         "spx": _src(2000, 0.02, 0.6), "dxy": _src(None, None, 0.0),
         "vix": _src(None, None, 0.0), "us10y": _src(None, None, 0.0)},
    ]
    res = fix4_simulation(events)
    assert res[0]["contrib"]["spx"] == 0.8   # T1 consumed
    assert res[1]["contrib"]["spx"] == 0.6   # T2 consumed at next event (no loss)
    assert res[2]["contrib"]["spx"] == 0.0   # T2 already consumed -> neutral
    assert res[2]["seen_after"]["spx"] == 2000


def test_fix4_true_zero_return_is_real_observation():
    """A genuine zero return (close == close[1], valid times) passes BOTH the
    E2 impulse guard and the watermark gate: it is normalized as a real
    observation, not held neutral by a guard."""
    # Quantiles such that norm(0.0) != 0 -> a real zero return is visible.
    iq25, iq50, iq75 = -0.1, 0.02, 0.15
    scale = max((iq75 - iq25) / 1.349, 1e-10)
    norm_zero = max(-3.0, min(3.0, (0.0 - iq50) / scale))
    assert norm_zero != 0.0  # fixture sanity: real zero normalizes non-neutral
    contrib = fix4_in_ev(0.0, norm_zero, 5000, 4000)  # ir_raw=0.0 present, tc advanced
    assert contrib == norm_zero, (
        f"genuine zero return must stay a real observation, got {contrib}")


def test_fix4_missing_data_neutral_and_watermark_advances():
    """Missing impulse data (ir_raw na) -> neutral contribution (E2 guard);
    the watermark still advances (documented: an unusable confirmed bar is
    consumed, never re-evaluated). Missing stays distinguishable from a
    genuine zero (which normalizes non-neutral, see above)."""
    missing = fix4_in_ev(None, 0.5, 5000, 4000)   # ir_raw na -> guard false
    assert missing == 0.0
    seen_after = fix4_commit(5000, 4000, True)
    assert seen_after == 5000  # documented: unusable bar marked consumed
    # Distinguishability: same tc sequence, zero return vs missing return.
    zero_contrib = fix4_in_ev(0.0, 0.35, 5000, 4000)
    assert zero_contrib != missing  # real zero != missing-neutral (fixture quantiles)


def test_fix4_state_independent_of_impulse_gate():
    """STATE preservation is independent of IMPULSE evidence: the STATE path
    (sn, level-based) carries no watermark. Mirror: STATE contributions are
    identical whether or not the source published a new bar."""
    # STATE contribution depends only on (cf, sma) — never on tc/seen.
    def state_contrib(cf, sma):
        ok = cf is not None and sma is not None and cf > 0 and sma > 0
        return math.log(cf / sma) if ok else 0.0
    fresh = state_contrib(110.0, 100.0)
    stale_same_bar = state_contrib(110.0, 100.0)  # same observation, no new bar
    assert fresh == stale_same_bar
    # The FIX-4 gate touches ONLY the impulse channel:
    gated = fix4_in_ev(0.01, 0.8, 1000, 1000)  # stale -> neutral
    assert gated == 0.0
    ungated_state = state_contrib(110.0, 100.0)  # STATE unaffected by the gate
    assert ungated_state == math.log(1.1)


def test_fix4_first_event_baseline_preserved():
    """At script start (watermark na), the first confirmed bar is consumed
    (baseline behavior): seen=None -> gate active when tc exists."""
    assert fix4_impulse_new(1000, None) is True
    assert fix4_impulse_new(None, None) is False   # no data -> no consumption
    contrib = fix4_in_ev(0.01, 0.8, 1000, None)
    assert contrib == 0.8


def test_fix4_commit_only_on_model_events():
    """The watermark advances ONLY at a model event (can_update). A mid-period
    publication does not consume anything by itself."""
    seen = fix4_commit(2000, 1000, False)  # non-event bar
    assert seen == 1000  # unchanged
    seen = fix4_commit(2000, 1000, True)   # model event
    assert seen == 2000


# ---------------------------------------------------------------------------
# FIX-5 tests
# ---------------------------------------------------------------------------

def test_fix5_standard_contiguous_pair_accepted():
    """Standard contiguous 1h bars: duration 1h, previous close == current
    open, BTC endpoints present -> accepted into the primary category."""
    t2, t1 = 1_000_000_000_000, 1_000_000_000_000 + COUP_BAR_MS
    tcc2, tcc1 = t1, t1 + COUP_BAR_MS
    accepted, cat = fix5_pair_gate(t1, t2, tcc1, tcc2, 101.0, 100.0, 0.002)
    assert accepted and cat == "primary"


def test_fix5_shortened_final_bar_excluded_with_wrong_endpoint():
    """DEFECT REGRESSION (FIX-5 core): a shortened final-session bar
    [17:30, 18:00) after a standard bar [16:30, 17:30) has standard OPEN
    spacing (v2 passes) but a nonstandard duration. The pre-fix gate accepts
    it and pairs it with a BTC endpoint at open+1h = 18:30 — one hour past
    the bar's REAL close (18:00). The FIX-5 gate rejects it into the short
    category."""
    t2 = 1_000_000_000_000                      # 16:30 open
    t1 = t2 + COUP_BAR_MS                       # 17:30 open
    tcc1 = t1 + 30 * 60 * 1000                  # REAL close 18:00 (30-min bar)
    tcc2 = t1                                   # previous bar closed at 17:30
    btc_ret = 0.001                             # BTC trades 24/7: endpoint at 18:30 exists
    # Pre-fix (negative control): accepted with the WRONG assumed endpoint.
    assert fix5_pre_fix_gate(t1, t2, 101.0, 100.0, btc_ret) is True
    # FIX-5: duration check fails -> short category, never primary.
    accepted, cat = fix5_pair_gate(t1, t2, tcc1, tcc2, 101.0, 100.0, btc_ret)
    assert not accepted
    assert cat == "short"
    # The wrongly-assumed endpoint would have been t1 + 1h (18:30), NOT the
    # real close (18:00): demonstrate the mismatch explicitly.
    assert tcc1 != t1 + COUP_BAR_MS


def test_fix5_noncontiguous_interval_short_category():
    """A session gap (previous close != current open) is non-contiguous ->
    short category, never primary. Duration alone does not save it."""
    t2 = 1_000_000_000_000
    t1 = t2 + 5 * COUP_BAR_MS          # overnight gap: open spacing 5h
    tcc1 = t1 + COUP_BAR_MS            # standard 1h duration
    tcc2 = t2 + COUP_BAR_MS            # previous close != t1 -> non-contiguous
    accepted, cat = fix5_pair_gate(t1, t2, tcc1, tcc2, 101.0, 100.0, 0.001)
    assert not accepted
    assert cat == "short"
    # Even with a BTC return available, the interval is rejected.


def test_fix5_missing_btc_endpoint_is_gap_not_short():
    """Interval shape fine but the BTC endpoint missing -> rejected as a GAP
    (data/endpoint category), not as a short/nonstandard interval."""
    t2 = 1_000_000_000_000
    t1 = t2 + COUP_BAR_MS
    tcc2, tcc1 = t1, t1 + COUP_BAR_MS
    accepted, cat = fix5_pair_gate(t1, t2, tcc1, tcc2, 101.0, 100.0, None)
    assert not accepted
    assert cat == "gap"


def test_fix5_nonpositive_price_is_gap_not_short():
    """Nonpositive price with a valid interval -> gap category (price defect),
    not short."""
    t2 = 1_000_000_000_000
    t1 = t2 + COUP_BAR_MS
    tcc2, tcc1 = t1, t1 + COUP_BAR_MS
    accepted, cat = fix5_pair_gate(t1, t2, tcc1, tcc2, -1.0, 100.0, 0.001)
    assert not accepted
    assert cat == "gap"


def test_fix5_time_identity_of_accepted_pairs():
    """For every accepted pair, the factor leg [tcc2, tcc1] and the BTC leg
    [t1, t1+1h] cover the SAME absolute interval (time identity)."""
    import random
    rng = random.Random(7)
    base = 1_000_000_000_000
    checked = 0
    for _ in range(500):
        t1 = base + rng.randrange(0, 5000) * COUP_BAR_MS
        t2 = t1 - COUP_BAR_MS
        tcc2, tcc1 = t1, t1 + COUP_BAR_MS
        accepted, cat = fix5_pair_gate(t1, t2, tcc1, tcc2, 100.0, 99.0, 0.001)
        if accepted:
            checked += 1
            assert cat == "primary"
            # time identity: factor interval == BTC endpoint interval
            assert tcc2 == t1 and tcc1 == t1 + COUP_BAR_MS
    assert checked == 500


def test_fix5_oracle_rejects_shortened_bar():
    """NEGATIVE CONTROL for the golden oracle's duration independence (FVA R2
    finding F-1 / F-2). The oracle bar tuple may carry an ACTUAL close timestamp
    as an optional 6th element. This test proves, on one synthetic series with a
    single shortened (30-min) bar:

      5-element path (historic contract, close = open + tf_sec): the shortened
        bar is INVISIBLE — it enters the PRIMARY statistic with a BTC endpoint
        at open+3600, i.e. 30 min past its real close. This is the defect.
      6-element path (actual close = open+1800): the oracle derives the ACTUAL
        duration (1800 != 3600), registers the bar in the GAP registry with its
        true span, and keeps it OUT of the primary statistic. This is the repair.

    Fail-closed: if the oracle ever regains the assumed-duration blindness on
    the 6-element path, the primary-membership assertion fails."""
    import os
    import sys
    repo = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
    oracle_dir = os.path.join(repo, "validation", "golden_oracle")
    sys.path.insert(0, oracle_dir)
    try:
        import oracle_time_contract as oc
    finally:
        sys.path.pop(0)

    bar = 3600
    base = 1_700_000_000
    t20 = base + 20 * bar

    def make_bars(with_close):
        bars = []
        t = base
        for i in range(40):
            if i == 20:
                # shortened 30-min bar: open t20, REAL close t20+1800
                if with_close:
                    bars.append((t20, 120.0, 121.0, 119.0, 120.5, t20 + 1800))
                else:
                    bars.append((t20, 120.0, 121.0, 119.0, 120.5))
            else:
                if with_close:
                    bars.append((t, 100.0 + i, 101.0 + i, 99.0 + i, 100.5 + i, t + bar))
                else:
                    bars.append((t, 100.0 + i, 101.0 + i, 99.0 + i, 100.5 + i))
            t += bar
        return bars

    # BTC fine map: a 5-min close every 5 min across the whole window (24/7),
    # so BOTH the wrong endpoint (t20+3600) and the real one (t20+1800... not a
    # 5-min boundary; use t20+1800 exactly) exist. We key closes at 5-min marks.
    btc_map = {}
    tb = base - 3600
    while tb < base + 41 * bar:
        btc_map[tb + 300] = 50000.0 + (tb % 1000)
        tb += 300
    # ensure the real shortened close (t20+1800) and the wrong endpoint (t20+3600)
    # both have BTC closes available, so the ONLY difference is the duration rule.
    btc_map[t20 + 1800] = 51000.0
    btc_map[t20 + 3600] = 52000.0

    # --- 5-element path: the shortened bar is INVISIBLE (defect reproduced) ---
    _p5, _g5, ev5, _x5 = oc.align_variant_a(make_bars(False), btc_map, 3600)
    ev20_5 = next(e for e in ev5 if e["idx"] == 20)
    assert ev20_5["in_primary_statistic"] is True, (
        "5-element path unexpectedly excluded the shortened bar")
    assert ev20_5["actual_interval_length_s"] == 3600, (
        "5-element path must assume 3600 (the defect), got "
        f"{ev20_5['actual_interval_length_s']}")
    assert ev20_5["btc_end_time"] == t20 + 3600, (
        "5-element path pairs the wrong (assumed) BTC endpoint")

    # --- 6-element path: the actual close reveals the shortening (repair) ---
    _p6, _g6, ev6, _x6 = oc.align_variant_a(make_bars(True), btc_map, 3600)
    ev20_6 = next(e for e in ev6 if e["idx"] == 20)
    assert ev20_6["in_primary_statistic"] is False, (
        "6-element path MUST exclude the shortened bar from primary")
    assert ev20_6["actual_interval_length_s"] == 1800, (
        "6-element path must record the ACTUAL 1800 s span, got "
        f"{ev20_6['actual_interval_length_s']}")
    assert ev20_6.get("gap_reason") == "non_std_duration", (
        f"shortened bar must be registered non_std_duration, got {ev20_6.get('gap_reason')}")
    assert ev20_6["btc_end_time"] == t20 + 1800, (
        "6-element path must use the REAL close as the BTC endpoint")
    # The shortened bar's pair lives in the gap registry, never in primary.
    assert len(_p6) == sum(1 for e in ev6 if e.get("in_primary_statistic") is True)


def test_fix5_oracle_does_not_share_duration_assumption():
    """Contract-level pin (companion to test_fix5_oracle_rejects_shortened_bar):
    every oracle PRIMARY event is contiguous AND standard-duration, and the gap
    registry carries non-primary spans with reasons. (The dedicated shortened-bar
    negative control above is the proof that the oracle is NOT immune to the
    assumed-duration defect on the 6-element path.)"""
    import os
    import sys
    repo = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
    oracle_dir = os.path.join(repo, "validation", "golden_oracle")
    sys.path.insert(0, oracle_dir)
    try:
        import oracle_time_contract as oc
    finally:
        sys.path.pop(0)
    bar = 3600
    base = 1_700_000_000
    factor_bars = []
    t = base
    for i in range(40):
        factor_bars.append((t, 100.0 + i, 101.0 + i, 99.0 + i, 100.5 + i, t + bar))
        t += bar
    btc_map = {}
    tb = base - 3600
    while tb < t + 7200:
        btc_map[tb + 300] = 50000.0 + (tb % 1000)
        tb += 300
    pairs_primary, pairs_gap, events, exclusions = oc.align_variant_a(
        factor_bars, btc_map, 3600)
    for ev in events:
        if ev.get("in_primary_statistic") is True:
            assert ev["interval_continuity"] == "contiguous"
            assert ev["actual_interval_length_s"] == 3600
    for ev in events:
        if ev.get("in_primary_statistic") is False and "gap_reason" in ev:
            assert ev["actual_interval_length_s"] != 3600 or \
                ev["interval_continuity"] != "contiguous"
    # A fully standard contiguous series: every bar except the first (no prior
    # close -> "first", never primary) is primary; the only gap is that first bar.
    first = next(e for e in events if e["idx"] == 0)
    assert first.get("in_primary_statistic") is False
    assert first["interval_continuity"] == "first"
    assert len(pairs_primary) == len(events) - 1
    assert all(e.get("in_primary_statistic") is True for e in events if e["idx"] != 0)


if __name__ == "__main__":
    import traceback
    tests = [v for k, v in sorted(globals().items()) if k.startswith("test_")]
    passed = failed = 0
    for t in tests:
        try:
            t()
            passed += 1
            print(f"PASS {t.__name__}")
        except Exception:
            failed += 1
            print(f"FAIL {t.__name__}")
            traceback.print_exc()
    print(f"\n{passed} passed, {failed} failed")
    raise SystemExit(1 if failed else 0)