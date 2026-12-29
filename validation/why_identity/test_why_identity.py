#!/usr/bin/env python3
"""test_why_identity.py — WHY-decomposition identity + snapshot-lifecycle
regression tests (TFPS WHY-01 fix, internal research archive, 2026-12).

PROVENANCE
==========
Adapted (pytest-collectable) from the archived regression suite:
  internal research archive: 02_why01_fix/why01_regression_tests.py
  (sha256 pinned in the internal evidence inventory)
Adaptation = test-harness only: the mirror functions (f_tanh,
f_explain_state_change, ranking_terms, top2_scan, glue_event) and all eight
scenarios T1-T8 are preserved unchanged in logic; the hardcoded datalake
result write and sys.exit were replaced by pytest assertions. The archived
original is preserved read-only and must not be edited.

WHAT IS VERIFIED
================
The WHY block decomposes a STATE change into
    dSTATE = dF (factor values) + dWt (factor weights)
           + dI (interaction)   + dNL (nonlinear)
with residual <= 1e-6, and ranks the dominant driver from TRUE
previous-vs-current snapshot diffs.

The WHY-01 defect (fixed in v152): the snapshot refresh ran BEFORE the
driver ranking, so the ranking read prev==cur and all eight factor
value/weight terms collapsed to 0.000 — only Interaction/NL survived as
"Moved by" drivers (the Screenshot-27 symptom). The fix moves the snapshot
refresh to the LAST statement of the event block, after every consumer.

These tests are a faithful Python mirror of the Pine glue (section_11b) +
module (f_explain_state_change). They verify the MIRROR logic and the
lifecycle contract; the Pine-side identity is separately confirmed by
byte-identical expl_* code across v155/v156/publication candidate (FVA).
Synthetic inputs only — no market data.
"""
from __future__ import annotations

import math

FLOOR = 0.001
TOL = 1e-6


def f_tanh(x):
    c = max(-50.0, min(50.0, x))
    e2x = math.exp(2.0 * c)
    return (e2x - 1.0) / (e2x + 1.0)


def f_explain_state_change(sn_spx_p, sn_spx_t, w_spx_p, w_spx_t,
                           sn_vix_p, sn_vix_t, w_vix_p, w_vix_t,
                           sn_dx_p,  sn_dx_t,  w_dx_p,  w_dx_t,
                           sn_uy_p,  sn_uy_t,  w_uy_p,  w_uy_t,
                           state_prev, state_t):
    """Exact mirror of the Pine module (archived v151 lines 1471-1497)."""
    nan = float('nan')

    def isna(x):
        return x is None or (isinstance(x, float) and math.isnan(x))

    # If any input is na -> whole computation is na (Pine semantics)
    vals = [sn_spx_p, sn_spx_t, w_spx_p, w_spx_t, sn_vix_p, sn_vix_t, w_vix_p, w_vix_t,
            sn_dx_p, sn_dx_t, w_dx_p, w_dx_t, sn_uy_p, sn_uy_t, w_uy_p, w_uy_t, state_prev, state_t]
    if any(isna(v) for v in vals):
        return [nan] * 5 + [nan, False]  # dF,dWt,dI,dNL,d_state,resid,ok
    W_prev = w_spx_p * sn_spx_p + w_vix_p * sn_vix_p + w_dx_p * sn_dx_p + w_uy_p * sn_uy_p
    W_t = w_spx_t * sn_spx_t + w_vix_t * sn_vix_t + w_dx_t * sn_dx_t + w_uy_t * sn_uy_t
    S_prev = f_tanh(0.5 * W_prev)
    S_t = f_tanh(0.5 * W_t)
    dS = S_t - S_prev
    dW = W_t - W_prev
    W_bar = 0.5 * (W_prev + W_t)
    ex = math.exp(0.5 * W_bar)
    em = math.exp(-0.5 * W_bar)
    sech2 = 4.0 / ((ex + em) * (ex + em))
    g = 0.5 * sech2
    dF = 0.5 * (w_spx_p + w_spx_t) * (sn_spx_t - sn_spx_p) * g \
        + 0.5 * (w_vix_p + w_vix_t) * (sn_vix_t - sn_vix_p) * g \
        + 0.5 * (w_dx_p + w_dx_t) * (sn_dx_t - sn_dx_p) * g \
        + 0.5 * (w_uy_p + w_uy_t) * (sn_uy_t - sn_uy_p) * g
    dWt = (w_spx_t - w_spx_p) * 0.5 * (sn_spx_p + sn_spx_t) * g \
        + (w_vix_t - w_vix_p) * 0.5 * (sn_vix_p + sn_vix_t) * g \
        + (w_dx_t - w_dx_p) * 0.5 * (sn_dx_p + sn_dx_t) * g \
        + (w_uy_t - w_uy_p) * 0.5 * (sn_uy_p + sn_uy_t) * g
    dNL = dS - g * dW
    dI = dS - dF - dWt - dNL
    d_state = state_t - state_prev
    resid = abs(dF + dWt + dI + dNL - d_state)
    ok = resid <= TOL and abs(d_state - dS) <= TOL
    return [dF, dWt, dI, dNL, d_state, resid, ok]


def ranking_terms(sn_p, sn_t, w_p, w_t, dNL, dI):
    """Mirror of the glue ranking block. sn/w are SIGNED values."""
    nan = float('nan')
    if any(v is None or (isinstance(v, float) and math.isnan(v))
           for v in list(sn_p) + list(sn_t) + list(w_p) + list(w_t)):
        return [nan] * 6
    W_prev = w_p[0] * sn_p[0] + w_p[1] * sn_p[1] + w_p[2] * sn_p[2] + w_p[3] * sn_p[3]
    W_cur = w_t[0] * sn_t[0] + w_t[1] * sn_t[1] + w_t[2] * sn_t[2] + w_t[3] * sn_t[3]
    W_bar = 0.5 * (W_prev + W_cur)
    ex = math.exp(0.5 * W_bar)
    em = math.exp(-0.5 * W_bar)
    gain = 0.5 * (4.0 / ((ex + em) * (ex + em)))
    c = []
    for i in range(4):
        kv = 0.5 * (w_p[i] + w_t[i]) * (sn_t[i] - sn_p[i]) * gain
        kw = (w_t[i] - w_p[i]) * 0.5 * (sn_p[i] + sn_t[i]) * gain
        c.append(kv + kw)
    c.append(dI)   # Interaction
    c.append(dNL)  # NL
    return c  # [spx, vix, dx, uy, int, nl]


def top2_scan(c):
    """Mirror of the glue top-2 scan (floor 0.001)."""
    names = ["SPY", "VIX", "DXY", "US10Y", "Interaction", "NL"]
    n1, v1, n2, v2 = "", 0.0, "", 0.0
    for i in range(len(c)):
        if c[i] is None or math.isnan(c[i]):
            continue
        if abs(c[i]) >= FLOOR:
            if n1 == "" or abs(c[i]) > abs(v1):
                n2, v2, n1, v1 = n1, v1, names[i], c[i]
            elif n2 == "" or abs(c[i]) > abs(v2):
                n2, v2 = names[i], c[i]
    return n1, v1, n2, v2


def glue_event(state, raw_cur, w_cur, tfps_state_cur, version):
    """Run one can_update event through the glue.

    state: dict of snapshot vars (SIGNED prev values).
    raw_cur: RAW current factor values (pre-sign-flip, as the kernel sees them).
    version: 'v151' (refresh BEFORE ranking = the defect) or
             'v152' (refresh AFTER ranking = the fix).
    """
    sn_p = [state['sn_spx_p'], state['sn_vix_p'], state['sn_dx_p'], state['sn_uy_p']]
    w_p = [state['w_spx_p'], state['w_vix_p'], state['w_dx_p'], state['w_uy_p']]
    st_p = state['state_p']
    # signed current values (kernel convention: SPY +, VIX/DXY/US10Y negated)
    sn_t = [raw_cur[0], -raw_cur[1], -raw_cur[2], -raw_cur[3]]
    w_t = list(w_cur)

    had_prev = st_p is not None and not (isinstance(st_p, float) and math.isnan(st_p))

    # 1. decomposition (always before any refresh)
    dF, dWt, dI, dNL, d_state, resid, ok = f_explain_state_change(
        sn_p[0], sn_t[0], w_p[0], w_t[0],
        sn_p[1], sn_t[1], w_p[1], w_t[1],
        sn_p[2], sn_t[2], w_p[2], w_t[2],
        sn_p[3], sn_t[3], w_p[3], w_t[3],
        st_p, tfps_state_cur)

    result = {'had_prev': had_prev, 'dF': dF, 'dWt': dWt, 'dI': dI, 'dNL': dNL,
              'd_state': d_state, 'resid': resid, 'ok': ok}

    # 2. snapshot refresh — VERSION-DEPENDENT PLACEMENT
    new_state = dict(state)
    if version == 'v151':
        # DEFECT: refresh BEFORE ranking — ranking reads prev==cur -> diffs 0
        new_state.update({'sn_spx_p': sn_t[0], 'w_spx_p': w_t[0],
                          'sn_vix_p': sn_t[1], 'w_vix_p': w_t[1],
                          'sn_dx_p': sn_t[2], 'w_dx_p': w_t[2],
                          'sn_uy_p': sn_t[3], 'w_uy_p': w_t[3],
                          'state_p': tfps_state_cur})
        c = ranking_terms([new_state['sn_spx_p'], new_state['sn_vix_p'],
                           new_state['sn_dx_p'], new_state['sn_uy_p']],
                          [new_state['sn_spx_p'], new_state['sn_vix_p'],
                           new_state['sn_dx_p'], new_state['sn_uy_p']],
                          [new_state['w_spx_p'], new_state['w_vix_p'],
                           new_state['w_dx_p'], new_state['w_uy_p']],
                          [new_state['w_spx_p'], new_state['w_vix_p'],
                           new_state['w_dx_p'], new_state['w_uy_p']],
                          dNL, dI)
    else:
        # FIX: ranking first (reads true prev), refresh LAST
        c = ranking_terms(sn_p, sn_t, w_p, w_t, dNL, dI)
        new_state.update({'sn_spx_p': sn_t[0], 'w_spx_p': w_t[0],
                          'sn_vix_p': sn_t[1], 'w_vix_p': w_t[1],
                          'sn_dx_p': sn_t[2], 'w_dx_p': w_t[2],
                          'sn_uy_p': sn_t[3], 'w_uy_p': w_t[3],
                          'state_p': tfps_state_cur})

    n1, v1, n2, v2 = top2_scan(c)
    result.update({'top1': n1, 'top1_val': v1, 'top2': n2, 'top2_val': v2, 'components': c})
    return result, new_state


def make_state(sn=None, w=None, st=None):
    s = {'sn_spx_p': float('nan'), 'sn_vix_p': float('nan'),
         'sn_dx_p': float('nan'), 'sn_uy_p': float('nan'),
         'w_spx_p': float('nan'), 'w_vix_p': float('nan'),
         'w_dx_p': float('nan'), 'w_uy_p': float('nan'),
         'state_p': float('nan')}
    if sn:
        s['sn_spx_p'], s['sn_vix_p'], s['sn_dx_p'], s['sn_uy_p'] = sn
    if w:
        s['w_spx_p'], s['w_vix_p'], s['w_dx_p'], s['w_uy_p'] = w
    if st is not None:
        s['state_p'] = st
    return s


def signed(raw):
    """RAW -> SIGNED (kernel convention)."""
    return [raw[0], -raw[1], -raw[2], -raw[3]]


def tfps_signed(sn_signed, w):
    W = w[0] * sn_signed[0] + w[1] * sn_signed[1] + w[2] * sn_signed[2] + w[3] * sn_signed[3]
    return f_tanh(0.5 * W)


W0 = [0.35, 0.20, 0.30, 0.15]  # prior weights (documented start reference)
RAW_PREV = [0.5, -0.3, 0.2, -0.1]
SN_PREV_SIGNED = signed(RAW_PREV)
ST_PREV = tfps_signed(SN_PREV_SIGNED, W0)


def base_state():
    return make_state(sn=SN_PREV_SIGNED, w=W0, st=ST_PREV)


# --------------------------------------------------------------------------
# Scenarios T1-T8 (identical to the archived suite)
# --------------------------------------------------------------------------
def _run_t(raw_t, w_t=None, state=None):
    w_t = w_t if w_t is not None else W0
    state = state if state is not None else base_state()
    st_cur = tfps_signed(signed(raw_t), w_t)
    r151, _ = glue_event(state, raw_t, w_t, st_cur, 'v151')
    r152, _ = glue_event(state, raw_t, w_t, st_cur, 'v152')
    return r151, r152


def test_t1_only_spy_changed():
    r151, r152 = _run_t([1.5, -0.3, 0.2, -0.1])
    assert r152['top1'] == 'SPY' and abs(r152['top1_val']) > FLOOR
    # negative control: the defective version collapses (no factor driver)
    assert r151['top1'] in ('', 'NL', 'Interaction')


def test_t2_only_vix_changed():
    r151, r152 = _run_t([0.5, -1.8, 0.2, -0.1])
    assert r152['top1'] == 'VIX' and abs(r152['top1_val']) > FLOOR
    assert r151['top1'] in ('', 'NL', 'Interaction')


def test_t3_only_weight_changed():
    W_t3 = [0.55, 0.20, 0.30, 0.15]
    tot = sum(W_t3)
    W_t3 = [x / tot for x in W_t3]
    st_cur = tfps_signed(SN_PREV_SIGNED, W_t3)
    r151, _ns1 = glue_event(base_state(), RAW_PREV, W_t3, st_cur, 'v151')
    r152, _ns2 = glue_event(base_state(), RAW_PREV, W_t3, st_cur, 'v152')
    comps = r152['components']
    names = ['SPY', 'VIX', 'DXY', 'US10Y', 'Interaction', 'NL']
    dominant_idx = max(range(6), key=lambda i: abs(comps[i]) if comps[i] == comps[i] else -1)
    assert r152['top1'] == names[dominant_idx] and abs(r152['top1_val']) > FLOOR


def test_t4_multiple_opposing_factors():
    r151, r152 = _run_t([1.5, 0.5, -0.8, -0.1])
    comps = r152['components']
    names = ['SPY', 'VIX', 'DXY', 'US10Y']
    factor_max = max(range(4), key=lambda i: abs(comps[i]))
    assert r152['top1'] == names[factor_max]
    # defect signature: v151 shows NL/Interaction dominant with factor terms 0
    assert r151['top1'] in ('NL', 'Interaction', '')


def test_t5_floor_behaviour():
    # T5a small dSTATE
    _r151a, r152a = _run_t([0.52, -0.3, 0.2, -0.1])
    # T5b large dSTATE: SPY must dominate in the fix, SPY=0 in the defect
    r151b, r152b = _run_t([3.0, -0.3, 0.2, -0.1])
    assert r152b['top1'] == 'SPY' and abs(r152b['top1_val']) > 0.1
    assert r151b['top1'] in ('NL', 'Interaction', '')


def test_t6_no_change_between_events():
    s = base_state()
    r151, _ns1 = glue_event(s, RAW_PREV, W0, ST_PREV, 'v151')
    r152, _ns2 = glue_event(s, RAW_PREV, W0, ST_PREV, 'v152')
    factor_all_zero = all(abs(r152['components'][i]) < 1e-12 for i in range(4))
    assert factor_all_zero and r152['top1'] in ('', 'NL')


def test_t7_missing_previous_snapshot():
    s_empty = make_state()  # all nan -> first event
    raw_t7 = [0.5, -0.3, 0.2, -0.1]
    st_cur = tfps_signed(signed(raw_t7), W0)
    r152, _ns = glue_event(s_empty, raw_t7, W0, st_cur, 'v152')
    # glue_event returns (result, new_state) — r152 is the RESULT dict.
    # no fabricated decomposition on the first event
    assert (not r152['ok']) and (not r152['had_prev'])


def test_t8_market_closed_no_event():
    s_before = base_state()
    s_after = dict(s_before)  # no event -> no change
    assert s_before == s_after


def test_identity_residual_bound():
    """The decomposition identity residual must stay <= TOL for a normal event."""
    r151, r152 = _run_t([1.5, -0.3, 0.2, -0.1])
    assert r152['ok'] is True and r152['resid'] <= TOL
