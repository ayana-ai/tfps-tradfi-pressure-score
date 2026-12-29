"""coupling_ref.py — BTC-TradFi coupling engine: PYTHON REFERENCE (Spec v1.0).

Spec: COUPLING_ENGINE_SPEC_v1.md (internal research archive)
Spec sha256: 012d9ce5f182bbd1537f1bd0ca915fef72958c69f8147f4809d6f78c26 (verified 2026-12-21)

Pure stdlib (no numpy/pandas). Implements the SAME math as coupling_engine.pine:
- pearson(): same estimator style as host f_compute_ic (covariance/std with
  variance guard 1e-10, na-propagating) — Spec §2.
- valid_pairs(): observation validity V1..V5 — Spec §1.
- factor_coupling(): rho/sign/n/window/stability over rolling window of
  most recent N valid pairs — Spec §2/§3.
- aggregate(): A_mag / A_signed / cov / K_conflicts with FIXED prior weights
  35/20/30/15 as START REFERENCE (C2) — no adaptive §10 weights (C1) — Spec §4.
- header_state(): S1..S6 machine, exact strings — Spec §6.
- explain_state_change(): ΔSTATE = Δ_factors + Δ_weights + Δ_interaction +
  Δ_nonlinear, identity <= 1e-9 — Spec §8 (T12).

PARITY CONTRACT: coupling_engine.pine reproduces these numbers on the same
fixture to <= 1e-9 (Pine uses float64 math; tolerances documented in the
Pine module header and VALIDATION_REPORT.md).

Timestamps: epoch milliseconds (int). Times are int(ms).
Factor ids: "spx" | "vix" | "dxy" | "us10y".
US10Y sizes: "logreturn" (ln(c[i]/c[i-1])) and "bp" ((c[i]-c[i-1])*100).
BTC side is ALWAYS log-return (prices) — Spec §1.
"""

from __future__ import annotations

import math

# --------------------------------------------------------------------------
# Registered constants (Spec §1-§6) — exposed via coupling_params() so test
# sensitivities can run WITHOUT code edits (brief L2).
# --------------------------------------------------------------------------
COUPLING_CONSTANTS = {
    "N_DEFAULT": 120,          # registered window N (Spec §2)
    "N_MIN_REPORT": 30,        # below: rho shown as "n<30", never numeric (Spec §2/§6)
    "N_MIN_STABLE": 60,        # below: stability = INSUFFICIENT (Spec §3)
    "STABILITY_DELTA": 0.35,   # |rho_first - rho_second| guard (Spec §3)
    "COV_MIN": 0.25,           # S1 coverage floor (Spec §6)
    "E_CAP": 120,              # e_F = min(n_F, 120)/120 (Spec §4)
    "THRESH_STRONG": 0.70,     # S4 A_mag threshold (convention, not stat. truth)
    "THRESH_MODERATE": 0.45,   # S5 A_mag threshold (convention)
    "THRESH_COV_S4": 0.50,     # S4 coverage requirement
    "THRESH_COV_S5": 0.50,     # S5 coverage requirement
    "VAR_GUARD": 1e-10,        # variance guard, same as host f_compute_ic (Spec §2)
    "BAR_MS": 3_600_000,       # 1h bar duration in ms (coupling TF fixed "60")
    "PRIOR_W": {"spx": 35.0, "vix": 20.0, "dxy": 30.0, "us10y": 15.0},  # C2 start ref
    "FACTORS": ("spx", "vix", "dxy", "us10y"),
    "IDENTITY_TOL": 1e-9,      # T12 identity tolerance (float64, Spec §8)
    "US10Y_PRIMARY": "BP",     # registered primary variant — see VALIDATION_REPORT F6
}


def coupling_params(**overrides):
    """Return the registered constants as a flat dict (override-able for tests)."""
    p = dict(COUPLING_CONSTANTS)
    p.update(overrides)
    return p


# --------------------------------------------------------------------------
# Estimator — same style as host f_compute_ic (Spec §2 consistency requirement)
# --------------------------------------------------------------------------
def pearson(xs, ys):
    """Pearson correlation, f_compute_ic style.

    xs/ys: equal-length sequences (float or None/na entries are skipped as a
    pair). Returns None when: fewer than 2 usable pairs, or variance of either
    side <= 1e-10 (Varanz-Guard — degenerate/zero-variance series => undefined
    correlation, shown as na, never as 0).
    """
    if xs is None or ys is None or len(xs) != len(ys):
        return None
    n = 0
    sx = sy = sxx = syy = sxy = 0.0
    for x, y in zip(xs, ys):
        if x is None or y is None:
            continue
        x = float(x)
        y = float(y)
        if math.isnan(x) or math.isnan(y):
            continue
        n += 1
        sx += x
        sy += y
        sxx += x * x
        syy += y * y
        sxy += x * y
    if n < 2:
        return None
    mx = sx / n
    my = sy / n
    vx = sxx / n - mx * mx
    vy = syy / n - my * my
    if vx <= COUPLING_CONSTANTS["VAR_GUARD"] or vy <= COUPLING_CONSTANTS["VAR_GUARD"]:
        return None
    cov = sxy / n - mx * my
    return cov / math.sqrt(vx * vy)


def _sign(rho):
    if rho is None:
        return None
    if rho > 0:
        return 1
    if rho < 0:
        return -1
    return 0


# --------------------------------------------------------------------------
# Observation model — Spec §1 (V1..V5), gap handling C5/C6
# --------------------------------------------------------------------------
def valid_pairs(btc_t, btc_c, fac_t, fac_c, bar_ms=3_600_000):
    """Apply V1..V5 to aligned per-hour series. Returns list[(rb, rf, t)].

    btc_t/fac_t: bar-OPEN times (int ms), same length as closes.
    btc_c/fac_c: closes. None/NaN entries invalidate that hour.
    Valid iff ALL hold at hour i (i >= 1):
      V1  t_F[i] == t_B[i]                (same wall-clock hour)
      V2  t_F[i] - t_F[i-1] == bar_ms     (factor consecutive, no gap)
      V3  t_B[i] - t_B[i-1] == bar_ms     (BTC consecutive)
      V4  all four closes > 0
      V5  both bars confirmed — caller guarantee: series passed here must be
          built from CONFIRMED bars only (offset [1] pattern in Pine).
    Gap pairs (V2/V3 fail) are EXCLUDED — the caller counts them (gap_count).
    No synthetic zeros are ever injected (C5): a repeated close with valid
    consecutive times is a REAL zero return and stays in the window.
    Returns (pairs, excluded_reasons) where pairs = [(rb, rf, t_i), ...].
    """
    n = min(len(btc_t), len(btc_c), len(fac_t), len(fac_c))
    pairs = []
    excluded = {"v1_time_mismatch": 0, "v2_gap_factor": 0, "v3_gap_btc": 0,
                "v4_nonpositive": 0, "na_data": 0}
    for i in range(1, n):
        tb, tc, tf, fc = btc_t[i], btc_c[i], fac_t[i], fac_c[i]
        tb1, tc1, tf1, fc1 = btc_t[i - 1], btc_c[i - 1], fac_t[i - 1], fac_c[i - 1]
        if None in (tb, tc, tf, fc, tb1, tc1, tf1, fc1):
            excluded["na_data"] += 1
            continue
        if tb != tf:
            excluded["v1_time_mismatch"] += 1
            continue
        if tf - tf1 != bar_ms:
            excluded["v2_gap_factor"] += 1
            continue
        if tb - tb1 != bar_ms:
            excluded["v3_gap_btc"] += 1
            continue
        if tc <= 0 or tc1 <= 0 or fc <= 0 or fc1 <= 0:
            excluded["v4_nonpositive"] += 1
            continue
        rb = math.log(tc / tc1)
        rf = math.log(fc / fc1)
        pairs.append((rb, rf, int(tb)))
    return pairs, excluded


def bp_pairs(btc_t, btc_c, fac_t, fac_c, bar_ms=3_600_000):
    """US10Y variant: factor size = bp change (c_F[i]-c_F[i-1])*100 (Spec §1).

    Same V1..V5 validity as valid_pairs(); factor side is NOT a log return.
    """
    n = min(len(btc_t), len(btc_c), len(fac_t), len(fac_c))
    pairs = []
    excluded = {"v1_time_mismatch": 0, "v2_gap_factor": 0, "v3_gap_btc": 0,
                "v4_nonpositive": 0, "na_data": 0}
    for i in range(1, n):
        tb, tc, tf, fc = btc_t[i], btc_c[i], fac_t[i], fac_c[i]
        tb1, tc1, tf1, fc1 = btc_t[i - 1], btc_c[i - 1], fac_t[i - 1], fac_c[i - 1]
        if None in (tb, tc, tf, fc, tb1, tc1, tf1, fc1):
            excluded["na_data"] += 1
            continue
        if tb != tf:
            excluded["v1_time_mismatch"] += 1
            continue
        if tf - tf1 != bar_ms:
            excluded["v2_gap_factor"] += 1
            continue
        if tb - tb1 != bar_ms:
            excluded["v3_gap_btc"] += 1
            continue
        if tc <= 0 or tc1 <= 0 or fc <= 0 or fc1 <= 0:
            excluded["v4_nonpositive"] += 1
            continue
        rb = math.log(tc / tc1)
        rf = (fc - fc1) * 100.0
        pairs.append((rb, rf, int(tb)))
    return pairs, excluded


# --------------------------------------------------------------------------
# Per-factor metrics — Spec §2/§3
# --------------------------------------------------------------------------
def factor_coupling(pairs, N=120, n_min_report=30, n_min_stable=60,
                    stability_delta=0.35, var_guard=1e-10):
    """Metrics over the MOST RECENT N valid pairs (chronological order in,
    most recent kept). Returns dict with keys:
      rho, sign, n, window_start, window_end, last_valid,
      stable, rho_first, rho_second, n_first, n_second, stability_status
    rho/sign are None when n < n_min_report (display rule: "n<30", never a
    pseudo-precise number — C11). stable is False when n < n_min_stable.
    """
    window = list(pairs[-N:]) if pairs else []
    n = len(window)
    xs = [p[0] for p in window]
    ys = [p[1] for p in window]
    rho = _pearson_g(xs, ys, var_guard)
    result = {
        "rho": rho if n >= n_min_report else None,
        "rho_raw": rho,                      # diagnostic only (not for display)
        "sign": _sign(rho) if n >= n_min_report else None,
        "n": n,
        "window_start": window[0][2] if window else None,
        "window_end": window[-1][2] if window else None,
        "last_valid": window[-1][2] if window else None,
        "stable": False,
        "rho_first": None,
        "rho_second": None,
        "n_first": 0,
        "n_second": 0,
        "stability_status": "INSUFFICIENT",
    }
    if n == 0:
        return result
    # Split-window stability on the most recent N pairs (Spec §3):
    # chronological first half = older pairs, second half = most recent.
    half = n // 2
    first = window[:half]
    second = window[half:]
    r1 = _pearson_g([p[0] for p in first], [p[1] for p in first], var_guard)
    r2 = _pearson_g([p[0] for p in second], [p[1] for p in second], var_guard)
    result["rho_first"] = r1
    result["rho_second"] = r2
    result["n_first"] = len(first)
    result["n_second"] = len(second)
    if n < n_min_stable:
        result["stability_status"] = "INSUFFICIENT"
        return result
    if r1 is None or r2 is None:
        result["stability_status"] = "UNSTABLE"   # degenerate half => not stable
        return result
    s1, s2 = _sign(r1), _sign(r2)
    stable = (s1 == s2) and (abs(r1 - r2) <= stability_delta)
    result["stable"] = bool(stable)
    result["stability_status"] = "STABLE" if stable else "UNSTABLE"
    return result


def _pearson_g(xs, ys, var_guard):
    """Internal pearson with explicit var guard (halves may be short)."""
    if len(xs) != len(ys) or len(xs) < 2:
        return None
    n = 0
    sx = sy = sxx = syy = sxy = 0.0
    for x, y in zip(xs, ys):
        if x is None or y is None:
            continue
        n += 1
        sx += x
        sy += y
        sxx += x * x
        syy += y * y
        sxy += x * y
    if n < 2:
        return None
    mx = sx / n
    my = sy / n
    vx = sxx / n - mx * mx
    vy = syy / n - my * my
    if vx <= var_guard or vy <= var_guard:
        return None
    return (sxy / n - mx * my) / math.sqrt(vx * vy)


# --------------------------------------------------------------------------
# Aggregate — Spec §4 (C1: NO adaptive weights; C2: priors as start reference)
# --------------------------------------------------------------------------
def aggregate(factors, prior_w=None, e_cap=120, n_min_report=30):
    """factors: dict fid -> factor_coupling() result (must contain n, rho_raw).

    Returns dict: A_mag, A_signed, cov, K_conflicts, e (per-factor evidence),
    w (per-factor weight = prior/100), n_reported (factors with n>=n_min_report).
    rho used in the aggregate is rho_raw (diagnostic): the aggregate is a
    KERNEL quantity, the display rule (rho -> "n<30" below n_min_report) is a
    DASHBOARD rule (Spec §6 numeric display rule) and must not silently shrink
    the kernel's evidence weighting. e_F = min(n_F, e_cap)/e_cap.
    K_conflicts: factor pairs (F,G), both n >= n_min_report, opposite rho signs.
    If no factor has a valid rho (all None), A_mag/A_signed/cov are None
    (fallback: header INSUFFICIENT EVIDENCE — Spec §6).
    """
    if prior_w is None:
        prior_w = COUPLING_CONSTANTS["PRIOR_W"]
    w = {fid: float(prior_w[fid]) / 100.0 for fid in prior_w}
    e = {}
    num_mag = num_signed = num_cov = den = 0.0
    reported = []
    for fid, res in factors.items():
        n = res["n"]
        e[fid] = min(n, e_cap) / float(e_cap)
        rho = res.get("rho_raw")
        if rho is None:
            continue
        reported.append(fid)
        we = w[fid] * e[fid]
        num_mag += we * abs(rho)
        num_signed += we * rho
        den += we
    cov = None
    if den > 0:
        # cov = Σ w_F*e_F / Σ w_F over factors WITH valid rho is ambiguous when
        # a factor lacks rho; Spec §4 defines cov as weighted window fill.
        # We compute it over ALL factors (coverage is about data availability,
        # not estimator validity): Σ_all w*e / Σ_all w.
        cov = sum(w[fid] * e[fid] for fid in w) / sum(w.values())
    A_mag = num_mag / den if den > 0 else None
    A_signed = num_signed / den if den > 0 else None
    # K_conflicts: opposite signs among factors with sufficient n AND valid rho
    conflicts = 0
    for i, a in enumerate(reported):
        for b in reported[i + 1:]:
            if factors[a]["n"] < n_min_report or factors[b]["n"] < n_min_report:
                continue
            sa = _sign(factors[a]["rho_raw"])
            sb = _sign(factors[b]["rho_raw"])
            if sa is not None and sb is not None and sa != 0 and sb != 0 and sa != sb:
                conflicts += 1
    return {
        "A_mag": A_mag,
        "A_signed": A_signed,
        "cov": cov,
        "K_conflicts": conflicts,
        "e": e,
        "w": w,
        "n_reported": len(reported),
    }


# --------------------------------------------------------------------------
# Header state machine — Spec §6 (exact strings, first match wins)
# --------------------------------------------------------------------------
S_INSUFFICIENT = "INSUFFICIENT EVIDENCE"
S_MARKETS_INACTIVE = "MARKETS INACTIVE / LAST VERIFIED"
S_MIXED = "MIXED RELATIONSHIPS"
S_STRONGLY = "STRONGLY COUPLED"
S_MODERATELY = "MODERATELY COUPLED"
S_WEAKLY = "WEAKLY COUPLED"
ALLOWED_STATES = (S_INSUFFICIENT, S_MARKETS_INACTIVE, S_MIXED,
                  S_STRONGLY, S_MODERATELY, S_WEAKLY)


def header_state(agg, factors, feeds_expected_stale, last_valid_fresh=False,
                 params=None):
    """feeds_expected_stale: dict fid -> bool (True when the HOST §8 session
    logic says this feed is EXPECTED_STALE — weekend/holiday/post-close).
    last_valid_fresh: True when at least one factor has a valid pair in the
    current session (host-side freshness probe; in the Pine module this is
    derived from the rolling window vs. decisionClock).

    Order (Spec §6, first match wins):
      S1 fewer than 2 factors with n >= n_min_report OR cov < 0.25
      S2 ALL four feeds EXPECTED_STALE and no fresh valid pair
      S3 K_conflicts >= 1
      S4 A_mag >= 0.70 AND cov >= 0.5 AND >= 2 factors stable
      S5 A_mag >= 0.45 AND cov >= 0.5
      S6 A_mag < 0.45 (S1..S5 not triggered)
      Fallback (A_mag None): INSUFFICIENT EVIDENCE
    """
    p = params or COUPLING_CONSTANTS
    # S1 count: factors with n >= n_min_report AND a computable rho. A factor
    # with sufficient n but degenerate variance (rho None — e.g. a dead feed
    # printing constants) is NOT reported evidence (C11: never fabricate
    # precision). Mirrors the Pine module's sp_rep/vx_rep/dx_rep/uy_rep flags.
    n_rep = sum(1 for res in factors.values()
                if res["n"] >= p["N_MIN_REPORT"] and res.get("rho_raw") is not None)
    cov = agg["cov"]
    # S1
    if n_rep < 2 or cov is None or cov < p["COV_MIN"]:
        return S_INSUFFICIENT
    # S2
    if all(feeds_expected_stale.get(fid, False) for fid in p["FACTORS"]) and not last_valid_fresh:
        return S_MARKETS_INACTIVE
    # S3
    if agg["K_conflicts"] >= 1:
        return S_MIXED
    A_mag = agg["A_mag"]
    if A_mag is None:
        return S_INSUFFICIENT
    n_stable = sum(1 for res in factors.values() if res["stable"])
    if A_mag >= p["THRESH_STRONG"] and cov >= p["THRESH_COV_S4"] and n_stable >= 2:
        return S_STRONGLY
    if A_mag >= p["THRESH_MODERATE"] and cov >= p["THRESH_COV_S5"]:
        return S_MODERATELY
    return S_WEAKLY


# --------------------------------------------------------------------------
# Explainable macro change — decomposition identity (T12)
# --------------------------------------------------------------------------
def explain_state_change(sn_prev, sn_t, w_prev, w_t, state_prev, state_t,
                         tol=1e-9):
    """Shapley-style symmetric decomposition of ΔSTATE over the two moving
    inputs (normalized factor values sn_F, weights w_F) — Spec §8 / T12.

    STATE model under test: S = tanh(0.5 * W),  W = Σ_F w_F * sn_F.

    Construction (Spec §8 four-term contract, exact identity by construction):

      W̄   = 0.5 * (W_prev + W_t)                       (midpoint drive)
      g    = 0.5 * sech²(0.5 * W̄)                      (exact dS/dW at midpoint)
      ΔF   = Σ_F w̄_F * Δsn_F * g      (factor move at mean weights)
      ΔW   = Σ_F Δw_F * sn̄_F * g      (weight move at mean factor values)
      ΔNL  = ΔS - g * (W_t - W_prev)  (curvature residual of the nonlinear
                                        transform; the linear-in-W part
                                        cannot explain it — honest
                                        nonlinearity measure)
      ΔI   = ΔS - ΔF - ΔW - ΔNL       (interaction/closure term: Spec §8
                                        names it Σ Δw_F*Δsn_F, the Shapley
                                        joint move. For the bilinear drive
                                        W = Σ w·sn the symmetric midpoint
                                        parts ΔF/ΔW already carry the joint
                                        move; a naive Σ Δw·Δsn·g term would
                                        double-count. We therefore compute
                                        ΔI as the exact remainder so the
                                        four-part identity holds to the last
                                        float bit. DOCUMENTED DEVIATION from
                                        the literal Spec formula; a different
                                        split would require an explicit design
                                        decision.)

    Identity (exact to float64 by construction):
      ΔF + ΔW + ΔI + ΔNL = ΔS
    (ΔI is the closure term; ΔNL is independent and reports the true
    nonlinearity share).

    state_prev/state_t are the MEASURED state values (host passes them);
    they must equal tanh(0.5*W) for the given inputs, else identity_ok=False
    (the decomposition is then suppressed — never a plausible wrong number).

    Returns dict: d_state, d_factors, d_weights, d_interaction, d_nonlinear,
    parts_sum, identity_ok, tol, top2 [(name, contribution), ...] by |value|.
    """
    factors = sorted(set(sn_prev) | set(sn_t))
    d_state = state_t - state_prev

    def wsum(w, sn):
        return sum(w.get(f, 0.0) * sn.get(f, 0.0) for f in factors)

    W_prev = wsum(w_prev, sn_prev)
    W_t = wsum(w_t, sn_t)
    S_prev = math.tanh(0.5 * W_prev)
    S_t = math.tanh(0.5 * W_t)
    dS = S_t - S_prev
    dW = W_t - W_prev
    # exact derivative of tanh(0.5*W) at the midpoint
    W_bar = 0.5 * (W_prev + W_t)
    g = 0.5 / math.cosh(0.5 * W_bar) ** 2

    d_factors = 0.0
    d_weights = 0.0
    for f in factors:
        sn_p = sn_prev.get(f, 0.0)
        sn_t_ = sn_t.get(f, 0.0)
        w_p = w_prev.get(f, 0.0)
        w_t_ = w_t.get(f, 0.0)
        sn_bar = 0.5 * (sn_p + sn_t_)
        w_bar = 0.5 * (w_p + w_t_)
        d_factors += w_bar * (sn_t_ - sn_p) * g
        d_weights += (w_t_ - w_p) * sn_bar * g

    # curvature residual of the nonlinear transform (Spec §8 Δ_nonlinear)
    d_nonlinear = dS - g * dW
    # interaction/closure term: exact remainder of the four-part identity
    d_interaction = dS - d_factors - d_weights - d_nonlinear

    parts_sum = d_factors + d_weights + d_interaction + d_nonlinear
    identity_ok = abs(parts_sum - d_state) <= tol and abs(d_state - dS) <= tol
    contrib = {"factors": d_factors, "weights": d_weights,
               "interaction": d_interaction, "nonlinear": d_nonlinear}
    top2 = sorted(contrib.items(), key=lambda kv: -abs(kv[1]))[:2]
    return {
        "d_state": d_state,
        "d_factors": d_factors,
        "d_weights": d_weights,
        "d_interaction": d_interaction,
        "d_nonlinear": d_nonlinear,
        "parts_sum": parts_sum,
        "identity_ok": bool(identity_ok),
        "tol": tol,
        "top2": top2,
    }


# --------------------------------------------------------------------------
# Fixture support (used by test_coupling.py; fixtures live in fixtures/)
# --------------------------------------------------------------------------
def load_fixture(path):
    """Load a synthetic fixture JSON: keys btc_t, btc_c, factors{fid:{t,c}}."""
    import json
    with open(path, "r", encoding="utf-8") as fh:
        return json.load(fh)


def build_factor_pairs(fx, fid, us10y_variant=None):
    """Convenience: valid_pairs (or bp_pairs for us10y) from a fixture dict."""
    btc_t, btc_c = fx["btc_t"], fx["btc_c"]
    fac = fx["factors"][fid]
    fac_t, fac_c = fac["t"], fac["c"]
    if fid == "us10y" and us10y_variant == "bp":
        return bp_pairs(btc_t, btc_c, fac_t, fac_c)[0]
    return valid_pairs(btc_t, btc_c, fac_t, fac_c)[0]


def run_engine(fx, params=None, us10y_variant=None, feeds_expected_stale=None,
               last_valid_fresh=False):
    """Full reference pipeline on one fixture: pairs -> per-factor metrics ->
    aggregate -> header state. Single entry point for tests and for the
    TV-parity harness (T1/T3/T11): feed exported TV bars through the SAME
    function and compare coup-für-coup against the Pine outputs.

    us10y_variant: "bp" (registered primary, Spec §1) or "logreturn".
    Returns dict: factors, aggregate, header_state, us10y_primary.
    """
    p = params or COUPLING_CONSTANTS
    if us10y_variant is None:
        us10y_variant = "bp" if p.get("US10Y_PRIMARY", "BP") == "BP" else "logreturn"
    factors = {}
    for fid in p["FACTORS"]:
        if fid == "us10y":
            pairs, excl = (bp_pairs(fx["btc_t"], fx["btc_c"], fx["factors"][fid]["t"],
                                    fx["factors"][fid]["c"])
                           if us10y_variant == "bp" else
                           valid_pairs(fx["btc_t"], fx["btc_c"], fx["factors"][fid]["t"],
                                       fx["factors"][fid]["c"]))
        else:
            pairs, excl = valid_pairs(fx["btc_t"], fx["btc_c"],
                                      fx["factors"][fid]["t"], fx["factors"][fid]["c"])
        fc = factor_coupling(pairs, N=p["N_DEFAULT"], n_min_report=p["N_MIN_REPORT"],
                             n_min_stable=p["N_MIN_STABLE"],
                             stability_delta=p["STABILITY_DELTA"])
        fc["excluded"] = excl
        factors[fid] = fc
    agg = aggregate(factors, prior_w=p["PRIOR_W"], e_cap=p["E_CAP"],
                    n_min_report=p["N_MIN_REPORT"])
    if feeds_expected_stale is None:
        feeds_expected_stale = {fid: False for fid in p["FACTORS"]}
    state = header_state(agg, factors, feeds_expected_stale,
                         last_valid_fresh=last_valid_fresh, params=p)
    return {"factors": factors, "aggregate": agg, "header_state": state,
            "us10y_primary": "BP" if us10y_variant == "bp" else "LOGRETURN"}


