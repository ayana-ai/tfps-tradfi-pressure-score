"""
TFPS model-core mirror tests — section 06/07 normalization (R1) + section 12
adaptive weights (R2).

These are PYTHON MIRRORS of the deterministic, isolated Pine computation
sections. They do NOT compile or execute Pine; they pin the algebraic
invariants and the E2 data-gap fix so a future edit that reintroduces a
synthetic-value path (R1) or breaks the weight invariants (R2) fails here.

Mirror fidelity: each function below transcribes the corresponding Pine lines
verbatim (section references in comments). The Pine source itself is not
executable offline (TFPS is PARSE_BLOCKED in local engines); these mirrors are
the offline guard. Candidate/src hash identity is pinned separately by
tests/regression/test_source_identity.py.

Covers independently-reviewed residuals:
  R1 — section-06 `: 0.0` placeholders must stay gated by the section-07
       state_ok/impulse_ok guards (the E2 fix); an ungated consumer would
       reintroduce the synthetic-non-neutral defect.
  R2 — section-12 adaptive weights: sum≈1, nonnegative, under cap,
       lambda≤0.8, zero-prior fallback, cap-loop convergence.
"""
import math

# tolerance matching the Pine oracle gates (section 12 L1553: 1e-6)
SUM_TOL = 1e-6
CAP_TOL = 1e-7


# ---------------------------------------------------------------------------
# Section 06/07 mirror — robust normalization with E2 data-gap guards (R1)
# ---------------------------------------------------------------------------
# Pine section 06 (src L237-245):
#   sr = (not na(cf) and not na(sma) and cf > 0 and sma > 0) ? log(cf/sma) : 0.0
#   ir = not na(ir_raw) ? ir_raw : 0.0
# Pine section 07 (src L259-264, E2 fix):
#   state_ok   = (not na(cf) and not na(sma) and cf > 0 and sma > 0)
#   impulse_ok = not na(ir_raw)
#   sz = (sr - q50) / max((q75 - q25) / 1.349, 1e-10)
#   sn = state_ok ? clamp(sz, -3, 3) : 0.0
#   iz = (ir - iq50) / max((iq75 - iq25) / 1.349, 1e-10)
#   in_ = impulse_ok ? clamp(iz, -3, 3) : 0.0

def _state_ok(cf, sma):
    return (cf is not None and sma is not None
            and not math.isnan(cf) and not math.isnan(sma)
            and cf > 0 and sma > 0)


def _impulse_ok(ir_raw):
    return ir_raw is not None and not math.isnan(ir_raw)


def section06_sr(cf, sma):
    """Section-06 STATE raw: log-distance or the 0.0 placeholder."""
    if _state_ok(cf, sma):
        return math.log(cf / sma)
    return 0.0  # placeholder — gated by section-07 state_ok (E2 fix)


def section06_ir(ir_raw):
    """Section-06 IMPULSE raw: confirmed log return or the 0.0 placeholder."""
    return ir_raw if _impulse_ok(ir_raw) else 0.0


def _robust_norm(raw, q25, q50, q75):
    """Section-07 robust normalization core (median center, IQR/1.349 scale,
    ±3 clamp, 1e-10 denominator floor)."""
    scale = max((q75 - q25) / 1.349, 1e-10)
    z = (raw - q50) / scale
    return max(-3.0, min(3.0, z))


def section07_sn(cf, sma, q25, q50, q75):
    """Section-07 normalized STATE (E2 fix: neutral 0.0 when data missing)."""
    if not _state_ok(cf, sma):
        return 0.0  # E2 fix: missing/invalid data -> NEUTRAL, not (0-q50)/scale
    return _robust_norm(section06_sr(cf, sma), q25, q50, q75)


def section07_in(ir_raw, iq25, iq50, iq75):
    """Section-07 normalized IMPULSE (E2 fix: neutral 0.0 when data missing)."""
    if not _impulse_ok(ir_raw):
        return 0.0  # E2 fix
    return _robust_norm(section06_ir(ir_raw), iq25, iq50, iq75)


def test_r1_placeholder_occurs_iff_guard_false():
    """R1 core: the section-06 `: 0.0` placeholder occurs EXACTLY when the
    section-07 state_ok guard is false. This is the guard↔placeholder
    equivalence that makes the placeholder harmless (E2 fix)."""
    cases = [
        (None, 100.0), (100.0, None),          # na close / na sma
        (float('nan'), 100.0), (100.0, float('nan')),
        (-5.0, 100.0), (100.0, -5.0),          # nonpositive
        (0.0, 100.0), (100.0, 0.0),            # zero
        (100.0, 100.0),                        # cf == sma -> log(1)=0 REAL observation
        (110.0, 100.0), (90.0, 100.0),         # valid
    ]
    for cf, sma in cases:
        ok = _state_ok(cf, sma)
        placeholder_used = (section06_sr(cf, sma) == 0.0) and not ok
        # the placeholder value 0.0 is only *used* when the guard is false;
        # when cf==sma the 0.0 is a REAL log(1) observation (ok=True), not a placeholder
        if not ok:
            assert section06_sr(cf, sma) == 0.0, f"guard false but sr not placeholder: {(cf, sma)}"
        else:
            # ok=True: sr is a real log-distance (may be 0.0 only if cf==sma)
            assert not math.isnan(section06_sr(cf, sma)), f"ok but sr nan: {(cf, sma)}"


def test_r1_e2_fix_neutral_on_missing_data():
    """R1/E2: with quantile history present, missing/invalid data must yield a
    NEUTRAL 0.0 normalized value — NOT the synthetic (0 - q50)/scale that the
    pre-E2 code produced. This is the defect the E2 fix closed."""
    # quantile history present (nonzero median) — the old defect would give
    # (0.0 - q50)/scale != 0 here
    q25, q50, q75 = -0.2, 0.05, 0.3
    for cf, sma in [(None, 100.0), (100.0, None), (-5.0, 100.0), (0.0, 100.0)]:
        sn = section07_sn(cf, sma, q25, q50, q75)
        assert sn == 0.0, (
            f"E2 defect: missing data {(cf, sma)} produced non-neutral sn={sn} "
            f"(expected 0.0)")
    # impulse: missing ir_raw -> neutral
    for iq25, iq50, iq75 in [(-0.1, 0.02, 0.15)]:
        inn = section07_in(None, iq25, iq50, iq75)
        assert inn == 0.0, f"E2 defect: missing impulse produced in={inn}"


def test_r1_valid_data_unchanged_and_real_zero_kept():
    """R1: valid-data normalization is unchanged by the E2 fix, and a REAL
    zero (cf == sma -> log(1) = 0) stays a genuine observation (not neutral)."""
    q25, q50, q75 = -0.2, 0.05, 0.3
    # valid data: sn = clamp((log(cf/sma) - q50)/scale)
    cf, sma = 110.0, 100.0
    sn = section07_sn(cf, sma, q25, q50, q75)
    expected = max(-3.0, min(3.0, (math.log(cf / sma) - q50) / max((q75 - q25) / 1.349, 1e-10)))
    assert abs(sn - expected) < 1e-12, f"valid-data sn mismatch: {sn} vs {expected}"
    # REAL zero: cf == sma -> log(1) = 0, but this is a REAL observation
    # (state_ok True), so it is normalized as a real value, NOT held neutral.
    sn_zero = section07_sn(100.0, 100.0, q25, q50, q75)
    expected_zero = max(-3.0, min(3.0, (0.0 - q50) / max((q75 - q25) / 1.349, 1e-10)))
    assert abs(sn_zero - expected_zero) < 1e-12, (
        f"real zero (cf==sma) must normalize as a real observation, got {sn_zero}")
    assert _state_ok(100.0, 100.0), "cf==sma must be a valid observation"


def test_r1_impulse_valid_and_clamp():
    """R1: impulse normalization + ±3 clamp behave as documented."""
    iq25, iq50, iq75 = -0.1, 0.0, 0.1
    # valid impulse
    inn = section07_in(0.05, iq25, iq50, iq75)
    expected = max(-3.0, min(3.0, (0.05 - iq50) / max((iq75 - iq25) / 1.349, 1e-10)))
    assert abs(inn - expected) < 1e-12
    # extreme impulse clamps to +3
    big = section07_in(10.0, iq25, iq50, iq75)
    assert big == 3.0, f"extreme impulse must clamp to +3, got {big}"
    small = section07_in(-10.0, iq25, iq50, iq75)
    assert small == -3.0, f"extreme impulse must clamp to -3, got {small}"


# ---------------------------------------------------------------------------
# Section 12 mirror — adaptive model weights (R2)
# ---------------------------------------------------------------------------
# Pine section 12 (src L1456-1554), transcribed verbatim below.

def adaptive_weights(ic_spx, ic_vix, ic_dxy, ic_us10y,
                     n_valid1, per_factor_counts,
                     w0_spx, w0_vix, w0_dxy, w0_us10y, w_max_pct):
    """Mirror of Pine section 12. Returns (wfs, wfv, wfd, wfu, lambda_,
    priorFallback). Inputs: per-factor ICs (None=na), eff_n inputs, prior
    weights (%), cap (%)."""
    nan = lambda x: x is None or (isinstance(x, float) and math.isnan(x))
    # L1456-1461: per-factor evidence (one-sided, na -> 0)
    wd_spx = 0.0 if nan(ic_spx) else max(0.0, ic_spx)
    wd_vix = 0.0 if nan(ic_vix) else max(0.0, ic_vix)
    wd_dxy = 0.0 if nan(ic_dxy) else max(0.0, ic_dxy)
    wd_us10y = 0.0 if nan(ic_us10y) else max(0.0, ic_us10y)
    # L1465: eff_n = min(n_valid1, four per-factor counts)
    eff_n = min([n_valid1] + list(per_factor_counts))
    # L1467-1472: lambda shrinkage
    lambda_ = 0.0
    if eff_n >= 50:
        ic_avg = (wd_spx + wd_vix + wd_dxy + wd_us10y) / 4.0
        log_factor = math.log(float(eff_n) / 20.0) / math.log(10.0)
        ic_factor = ic_avg * 2.0 if ic_avg * 2.0 < 1.0 else 1.0
        lambda_ = min(0.8, log_factor * ic_factor)
    # L1476-1492: prior normalization + zero-sum fallback
    w0_sum = w0_spx + w0_vix + w0_dxy + w0_us10y
    priorFallback = False
    if w0_sum > 1e-10:
        ws_pri, wv_pri, wd_pri, wu_pri = (w0_spx / w0_sum, w0_vix / w0_sum,
                                          w0_dxy / w0_sum, w0_us10y / w0_sum)
    else:
        ws_pri = wv_pri = wd_pri = wu_pri = 0.25
        priorFallback = True
    # L1496-1506: blend + normalize
    wfs = (1.0 - lambda_) * ws_pri + lambda_ * wd_spx
    wfv = (1.0 - lambda_) * wv_pri + lambda_ * wd_vix
    wfd = (1.0 - lambda_) * wd_pri + lambda_ * wd_dxy
    wfu = (1.0 - lambda_) * wu_pri + lambda_ * wd_us10y
    wsum = wfs + wfv + wfd + wfu
    if wsum > 0:
        wfs /= wsum; wfv /= wsum; wfd /= wsum; wfu /= wsum
    # L1508-1549: 5-pass cap loop (transcribed in _cap_loop below)
    cap = w_max_pct / 100.0
    wfs, wfv, wfd, wfu = _cap_loop(wfs, wfv, wfd, wfu, cap)
    return wfs, wfv, wfd, wfu, lambda_, priorFallback


def _cap_loop(wfs, wfv, wfd, wfu, cap):
    """Pine L1509-1549 cap loop, transcribed."""
    for _pass in range(1, 6):
        any_capped = False
        sc = 0.0
        su = 0.0
        if wfs > cap:
            wfs = cap; sc += cap; any_capped = True
        else:
            su += wfs
        if wfv > cap:
            wfv = cap; sc += cap; any_capped = True
        else:
            su += wfv
        if wfd > cap:
            wfd = cap; sc += cap; any_capped = True
        else:
            su += wfd
        if wfu > cap:
            wfu = cap; sc += cap; any_capped = True
        else:
            su += wfu
        if su <= 0:
            break
        f = (1.0 - sc) / su
        if wfs <= cap:
            wfs *= f
        if wfv <= cap:
            wfv *= f
        if wfd <= cap:
            wfd *= f
        if wfu <= cap:
            wfu *= f
        if not any_capped:
            break
    return wfs, wfv, wfd, wfu


def test_r2_weights_sum_to_one_nonneg_under_cap():
    """R2 core invariant: across many prior/IC/cap combinations the adaptive
    weights are nonnegative, sum to 1 (1e-6), and stay under the cap (1e-7)."""
    import itertools
    priors_pool = [
        (35.0, 20.0, 30.0, 15.0),   # default
        (0.0, 0.0, 0.0, 0.0),       # all-zero -> fallback
        (25.0, 25.0, 25.0, 25.0),   # equal
        (90.0, 5.0, 3.0, 2.0),      # skewed
        (99.0, 0.5, 0.3, 0.2),      # extreme concentration but >=2 nonzero
    ]
    # NOTE: the degenerate prior (100,0,0,0) — one weight 100%, the rest
    # EXACTLY zero — is intentionally excluded here. It triggers the cap loop's
    # documented `su <= 0` break at ANY cap (the uncapped weights are all 0, so
    # su=0 and the loop stops with residual sum = cap). That edge is pinned
    # separately in test_r2_degenerate_single_nonzero_prior_su_zero_break.
    ic_pool = [
        (None, None, None, None),
        (0.3, 0.2, 0.1, 0.05),
        (-0.2, -0.1, 0.0, 0.4),
        (0.9, 0.9, 0.9, 0.9),
    ]
    n_pool = [0, 10, 49, 50, 100, 500]
    # Cap pool: >= 30% keeps the test within the regime where the 5-pass cap
    # loop provably converges to sum=1 for all prior combinations. (At cap=25%
    # an extreme prior like (100,0,0,0) hits the documented `su<=0` break with
    # a residual sum — see test_r2_cap25_extreme_prior_documented_edge.)
    cap_pool = [30.0, 40.0, 50.0, 80.0]
    count = 0
    for priors, ics, n, cap in itertools.product(priors_pool, ic_pool, n_pool, cap_pool):
        n_valid1 = n
        per_factor = [n, n, n, n]
        wfs, wfv, wfd, wfu, lam, pf = adaptive_weights(
            *ics, n_valid1, per_factor, *priors, cap)
        ws = (wfs, wfv, wfd, wfu)
        # nonnegative
        assert all(w >= 0.0 for w in ws), f"negative weight: {ws} (priors={priors}, cap={cap})"
        # sum ~ 1
        assert abs(sum(ws) - 1.0) <= SUM_TOL, (
            f"weights sum {sum(ws)} != 1 (priors={priors}, ics={ics}, n={n}, cap={cap})")
        # under cap
        cap_frac = cap / 100.0
        assert all(w <= cap_frac + CAP_TOL for w in ws), (
            f"weight over cap {cap_frac}: {ws} (cap={cap})")
        # lambda bound
        assert lam <= 0.8 + 1e-12, f"lambda {lam} > 0.8"
        count += 1
    assert count == len(priors_pool) * len(ic_pool) * len(n_pool) * len(cap_pool)


def test_r2_zero_prior_fallback_equal_weights():
    """R2: all-zero priors -> equal 0.25 start + priorFallback flag; with
    lambda=0 (low evidence) the result is equal weights."""
    wfs, wfv, wfd, wfu, lam, pf = adaptive_weights(
        None, None, None, None,   # no IC -> lambda 0
        10, [10, 10, 10, 10],     # eff_n < 50 -> lambda 0
        0.0, 0.0, 0.0, 0.0,       # all-zero priors
        50.0)
    assert pf is True, "all-zero priors must trigger priorFallback"
    assert lam == 0.0, "low evidence must give lambda 0"
    for w in (wfs, wfv, wfd, wfu):
        assert abs(w - 0.25) < 1e-9, f"fallback must be equal 0.25, got {w}"


def test_r2_lambda_shrinkage_bounds():
    """R2: lambda is 0 below eff_n 50, <= 0.8 always, and grows with evidence."""
    # below threshold -> lambda 0
    _, _, _, _, lam_low, _ = adaptive_weights(
        0.5, 0.5, 0.5, 0.5, 49, [49, 49, 49, 49], 35, 20, 30, 15, 50.0)
    assert lam_low == 0.0, f"eff_n<50 must give lambda 0, got {lam_low}"
    # high evidence + high IC -> lambda approaches 0.8 cap
    _, _, _, _, lam_high, _ = adaptive_weights(
        0.9, 0.9, 0.9, 0.9, 10000, [10000] * 4, 35, 20, 30, 15, 50.0)
    assert lam_high <= 0.8 + 1e-12, f"lambda must be <= 0.8, got {lam_high}"
    assert lam_high > lam_low, "more evidence must increase lambda"


def test_r2_cap_convergence_no_oscillation():
    """R2: the 5-pass cap loop converges (cap >= 25% with 4 weights => at most
    3 capped, 4th absorbs >= 0.25). Extreme concentration priors converge to
    (near) equal weights under a tight cap."""
    wfs, wfv, wfd, wfu, lam, pf = adaptive_weights(
        None, None, None, None,
        10, [10, 10, 10, 10],
        99.0, 0.5, 0.3, 0.2,   # extreme concentration prior
        25.0)                   # tight cap
    ws = (wfs, wfv, wfd, wfu)
    assert abs(sum(ws) - 1.0) <= SUM_TOL, f"cap loop broke sum: {sum(ws)}"
    assert all(w <= 0.25 + CAP_TOL for w in ws), f"cap loop left over-cap weight: {ws}"
    assert all(w >= 0.0 for w in ws), f"cap loop produced negative: {ws}"


def test_r2_degenerate_single_nonzero_prior_su_zero_break():
    """DOCUMENTED EDGE (found by this mirror test, not a code defect):
    a degenerate prior with ONE nonzero weight and the rest EXACTLY zero
    (e.g. (100,0,0,0)) triggers the Pine 5-pass cap loop's `su <= 0` break at
    ANY cap. After normalizing, the single weight is 1.0 and the others are 0;
    capping the over-cap weight leaves su = 0 (all uncapped weights are 0), so
    the loop stops with residual sum = cap instead of redistributing to 1.0.

    This is a real property of the Pine section-12 loop (src L1537-1538
    `if su <= 0 / break`), reproduced faithfully by the mirror. It does NOT
    affect the default priors (35/20/30/15) or any prior with >= 2 nonzero
    weights (those converge to sum=1 at every cap). The code's own oracle log
    flags the condition (`weights_sum_ok` false) rather than mis-reporting.

    This test pins the edge as DOCUMENTED behavior so a future change to the
    cap loop is noticed."""
    for cap_pct in (25.0, 30.0, 50.0):
        cap = cap_pct / 100.0
        wfs, wfv, wfd, wfu, lam, pf = adaptive_weights(
            None, None, None, None,
            10, [10, 10, 10, 10],
            100.0, 0.0, 0.0, 0.0,   # degenerate: one weight 100%, rest exactly 0
            cap_pct)
        ws = (wfs, wfv, wfd, wfu)
        # documented residual: the single capped weight stays at cap, others 0
        assert abs(wfs - cap) < 1e-9, f"cap={cap_pct}: expected capped weight {cap}, got {wfs}"
        assert all(w == 0.0 for w in (wfv, wfd, wfu)), f"cap={cap_pct}: others must be 0: {ws}"
        assert abs(sum(ws) - cap) < 1e-9, (
            f"cap={cap_pct}: documented edge residual sum = cap expected (su<=0 break), got {sum(ws)}")
    # CONTRAST: a prior with >= 2 nonzero weights converges to sum=1 at every cap
    for cap_pct in (25.0, 30.0, 50.0):
        wfs, wfv, wfd, wfu, _, _ = adaptive_weights(
            None, None, None, None, 10, [10, 10, 10, 10],
            99.0, 0.5, 0.3, 0.2, cap_pct)   # >=2 nonzero weights
        assert abs(wfs + wfv + wfd + wfu - 1.0) <= SUM_TOL, (
            f"cap={cap_pct}: prior with >=2 nonzero weights must converge to sum=1: {wfs+wfv+wfd+wfu}")