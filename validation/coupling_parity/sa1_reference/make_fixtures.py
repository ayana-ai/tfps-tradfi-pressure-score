#!/usr/bin/env python3
"""make_fixtures.py — generates synthetic fixtures F1-F8 (L3) for the
coupling engine. PURE STDLIB. Deterministic (fixed seeds).

Fixture JSON format (consumed by coupling_ref.load_fixture / test_coupling.py):
  {
    "name": str, "description": str,
    "btc_t": [int ms bar-open times, hourly, aligned],
    "btc_c": [float closes],
    "factors": { "spx"|"vix"|"dxy"|"us10y": {"t": [...], "c": [...]}, ... },
    "expected": { ... ground truth per fixture, see fixtures/README.md }
  }

Semantics note (Spec §1, Pine request.security): a factor "gap" (missing
hour) manifests in the aligned tuple stream as a STALE time (t_F[i] !=
t_B[i], caught by V1) followed by a resynchronization jump (t_F[i] -
t_F[i-1] != 3600000, caught by V2). Both exclusion reasons are counted.
A repeated close with CONSECUTIVE factor times is a REAL zero return and
is KEPT (C5) — forward-fill detection is a feed/session question (host §8),
not a correlation exclusion.

Run: python3 make_fixtures.py   (writes fixtures/*.json next to this file)
"""
import json
import math
import os
import random

H = 3_600_000
# Hour-aligned epoch base: 2023-01-03 05:00 UTC (a Tuesday) — arbitrary but fixed.
T0 = 1_672_722_000_000  # 1727... check: 2023-01-03T05:00:00Z
assert T0 % H == 0

FIX_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "fixtures")


def hours(n, t0=T0):
    return [t0 + i * H for i in range(n)]


def btc_walk(n, seed, vol=0.01, p0=43_000.0):
    rnd = random.Random(seed)
    c = [p0]
    for _ in range(n - 1):
        c.append(c[-1] * math.exp(rnd.gauss(0.0, vol)))
    return c


def factor_from_btc(btc_c, beta, noise, seed, p0=100.0):
    """Factor closes driven by BTC log-returns: rf = beta*rb + noise."""
    rnd = random.Random(seed)
    c = [p0]
    for i in range(1, len(btc_c)):
        rb = math.log(btc_c[i] / btc_c[i - 1])
        c.append(c[-1] * math.exp(beta * rb + rnd.gauss(0.0, noise)))
    return c


def factor_walk(n, seed, vol=0.005, p0=100.0):
    rnd = random.Random(seed)
    c = [p0]
    for _ in range(n - 1):
        c.append(c[-1] * math.exp(rnd.gauss(0.0, vol)))
    return c


def write_fixture(name, description, btc_t, btc_c, factors, expected):
    fx = {
        "name": name,
        "description": description,
        "btc_t": btc_t,
        "btc_c": btc_c,
        "factors": factors,
        "expected": expected,
    }
    path = os.path.join(FIX_DIR, name + ".json")
    with open(path, "w", encoding="utf-8") as fh:
        json.dump(fx, fh, indent=1)
    print("wrote", path, f"({len(btc_c)} btc bars)")


def main():
    os.makedirs(FIX_DIR, exist_ok=True)

    # ------------------------------------------------------------------
    # F1 baseline_konzentriert: BTC and all factors co-move strongly.
    #    Expected: rho ~ +1 for all, STRONGLY COUPLED (A_mag >= 0.70,
    #    cov >= 0.5, >= 2 stable). n = 80 pairs >= n_min_stable.
    # ------------------------------------------------------------------
    n = 81
    t = hours(n)
    btc = btc_walk(n, seed=101)
    spx = factor_from_btc(btc, 0.95, 0.002, 201)
    vix = factor_from_btc(btc, 0.90, 0.003, 202)
    dxy = factor_from_btc(btc, 0.85, 0.004, 203)
    us10y = factor_from_btc(btc, 0.80, 0.005, 204, p0=4.2)
    write_fixture(
        "F1_baseline_konzentriert",
        "BTC vs all four factors strongly co-moving (beta 0.80-0.95, low noise). "
        "Synthetic sign convention: ALL factors positive beta (mechanism test, "
        "not a domain claim about VIX).",
        t, btc,
        {"spx": {"t": t, "c": spx}, "vix": {"t": t, "c": vix},
         "dxy": {"t": t, "c": dxy}, "us10y": {"t": t, "c": us10y}},
        {"rho_min": 0.80, "rho_spx_min": 0.95, "sign_all": 1, "n_pairs_min": 70,
         "header_state": "STRONGLY COUPLED",
         "stable_min_count": 3, "K_conflicts": 0},
    )

    # ------------------------------------------------------------------
    # F2 invers: VIX inverse to BTC, second factor positive -> K_conflicts
    #    >= 1 -> MIXED RELATIONSHIPS. SPY also inverse (two negative, one
    #    positive => 2 conflict pairs). n = 80.
    # ------------------------------------------------------------------
    n = 81
    t = hours(n)
    btc = btc_walk(n, seed=301)
    spx = factor_from_btc(btc, -0.85, 0.004, 401)
    vix = factor_from_btc(btc, -0.80, 0.005, 402)
    dxy = factor_from_btc(btc, 0.85, 0.004, 403)
    us10y = factor_walk(n, seed=404, vol=0.004, p0=4.2)  # unrelated
    write_fixture(
        "F2_invers",
        "SPY and VIX inverse to BTC (beta<0), DXY positive, US10Y unrelated. "
        "Expected: negative signs for spx/vix, K_conflicts >= 1, header "
        "MIXED RELATIONSHIPS (S3 before any strength label).",
        t, btc,
        {"spx": {"t": t, "c": spx}, "vix": {"t": t, "c": vix},
         "dxy": {"t": t, "c": dxy}, "us10y": {"t": t, "c": us10y}},
        {"sign_spx": -1, "sign_vix": -1, "sign_dxy": 1,
         "K_conflicts_min": 1, "header_state": "MIXED RELATIONSHIPS"},
    )

    # ------------------------------------------------------------------
    # F3 weekend_gap: factor has a weekend-like gap (2 missing hours mid
    #    series). Pairs at the stale hours and the resync hour excluded,
    #    gap_count > 0. BTC continues 24/7. Also a variant flag for the
    #    all-feeds-inactive case (tested via host dataStatus in Pine; in
    #    Python the header S2 path is unit-tested separately).
    # ------------------------------------------------------------------
    n = 81
    t = hours(n)
    btc = btc_walk(n, seed=501)
    spx_full = factor_from_btc(btc, 0.9, 0.003, 601)
    # Aligned-tuple semantics: factor bars missing at hours 40-41 mean the
    # last confirmed bar (index 39) persists: stale timestamps at i=40,41
    # (V1 exclusions), then a 3h resync jump at i=42 (V2 exclusion).
    # This is exactly what request.security(..., "60", ...) returns for a
    # non-trading hour on TradingView.
    spx_t_aligned = list(t)
    spx_c_aligned = list(spx_full)
    spx_t_aligned[40] = t[39]
    spx_c_aligned[40] = spx_full[39]
    spx_t_aligned[41] = t[39]
    spx_c_aligned[41] = spx_full[39]
    vix = factor_from_btc(btc, 0.85, 0.004, 602)
    dxy = factor_from_btc(btc, 0.80, 0.005, 603)
    us10y = factor_from_btc(btc, 0.75, 0.006, 604, p0=4.2)
    write_fixture(
        "F3_weekend_gap",
        "SPY missing hours 40-41 (weekend-like gap): aligned stream shows stale "
        "times at i=40,41 (V1 exclusions) and a 3h resync jump at i=42 (V2 "
        "exclusion). gap_count >= 2 for spx. Other factors complete. Header "
        "must NOT become a computed decoupled state from the gap hours.",
        t, btc,
        {"spx": {"t": spx_t_aligned, "c": spx_c_aligned},
         "vix": {"t": t, "c": vix}, "dxy": {"t": t, "c": dxy},
         "us10y": {"t": t, "c": us10y}},
        {"gap_count_spx_min": 2, "v1_exclusions_spx_min": 2,
         "v2_exclusions_spx_min": 1, "header_state_not": "WEAKLY COUPLED"},
    )

    # ------------------------------------------------------------------
    # F4 forward_fill_falle: SPY prints the SAME close for 3 consecutive
    #    hours while its times stay consecutive (closed-session stale feed).
    #    Per Spec §1 these are REAL zero returns and are KEPT (engine never
    #    invents exclusions); the guard is the host session logic (dataStatus
    #    EXPECTED_STALE). Test asserts: zero-return pairs exist and count == 2
    #    (3 identical closes -> 2 zero returns), and NO pair is excluded for
    #    them. The "no synthetic zeros" rule is verified in the opposite
    #    direction by F3 (missing bars are excluded, not zero-filled).
    # ------------------------------------------------------------------
    n = 81
    t = hours(n)
    btc = btc_walk(n, seed=701)
    spx = factor_from_btc(btc, 0.9, 0.003, 801)
    # stale plateau: hours 31 and 32 repeat the close of hour 30 (feed frozen
    # during a closed session, times stay consecutive) -> exactly TWO
    # zero-return pairs (i=31, i=32), zero exclusions.
    plateau = spx[30]
    spx[31] = plateau
    spx[32] = plateau
    vix = factor_from_btc(btc, 0.85, 0.004, 802)
    dxy = factor_from_btc(btc, 0.80, 0.005, 803)
    us10y = factor_from_btc(btc, 0.75, 0.006, 804, p0=4.2)
    write_fixture(
        "F4_forward_fill_falle",
        "SPY close frozen at one value for hours 30-32 with CONSECUTIVE factor "
        "times (stale feed during closed session). Spec §1/C5: repeats with "
        "consecutive times are REAL zero returns and are KEPT (2 zero-return "
        "pairs); the engine never excludes them and never invents zeros for "
        "MISSING bars (that is F3). Feed-staleness guarding is the host §8 "
        "dataStatus job (EXPECTED_STALE), asserted via feeds_expected_stale.",
        t, btc,
        {"spx": {"t": t, "c": spx}, "vix": {"t": t, "c": vix},
         "dxy": {"t": t, "c": dxy}, "us10y": {"t": t, "c": us10y}},
        {"zero_return_pairs_spx": 2, "exclusions_spx": 0,
         "feeds_expected_stale_spx": True},
    )

    # ------------------------------------------------------------------
    # F5 low_sample: only 12 factor hours -> n = 11 pairs < 30.
    #    Expected: rho NOT numeric (None), header INSUFFICIENT EVIDENCE,
    #    dashboard text "n<30" (format decision documented in README).
    # ------------------------------------------------------------------
    n = 13
    t = hours(n)
    btc = btc_walk(n, seed=901)
    spx = factor_from_btc(btc, 0.9, 0.003, 1001)
    vix = factor_from_btc(btc, 0.85, 0.004, 1002)
    dxy = factor_from_btc(btc, 0.8, 0.005, 1003)
    us10y = factor_from_btc(btc, 0.75, 0.006, 1004, p0=4.2)
    write_fixture(
        "F5_low_sample",
        "Only 13 BTC hours => 12 factor observations => n = 12 valid pairs "
        "(< n_min_report=30). rho must be None (never a pseudo-precise "
        "number), header INSUFFICIENT EVIDENCE (S1: fewer than 2 factors "
        "with n>=30). Display format: 'n<30' + raw count (documented).",
        t, btc,
        {"spx": {"t": t, "c": spx}, "vix": {"t": t, "c": vix},
         "dxy": {"t": t, "c": dxy}, "us10y": {"t": t, "c": us10y}},
        {"n_pairs": 12, "rho_all_none": True,
         "header_state": "INSUFFICIENT EVIDENCE"},
    )

    # ------------------------------------------------------------------
    # F6 us10y_bp_vs_log: US10Y yield path with KNOWN bp moves. Both
    #    variants computable; bp variant must reproduce (c[i]-c[i-1])*100
    #    exactly. Deterministic small yield path.
    # ------------------------------------------------------------------
    n = 81
    t = hours(n)
    btc = btc_walk(n, seed=1101)
    # US10Y yield path: deterministic bp steps + tiny jitter-free drift
    us10y = [4.20]
    bp_steps = [5, -10, 15, -20, 8, -3, 12, -7, 0, 25, -15, 10, -5, 18, -12]
    for i in range(n - 1):
        bp = bp_steps[i % len(bp_steps)]
        us10y.append(us10y[-1] + bp / 100.0)
    spx = factor_from_btc(btc, 0.9, 0.003, 1201)
    vix = factor_from_btc(btc, 0.85, 0.004, 1202)
    dxy = factor_from_btc(btc, 0.8, 0.005, 1203)
    write_fixture(
        "F6_us10y_bp_vs_log",
        "US10Y with a deterministic bp-step yield path (steps cycle every 15 "
        "hours). Both size variants computable: log-return and bp-change. "
        "The bp variant must reproduce (c[i]-c[i-1])*100 EXACTLY (asserted "
        "pairwise in tests). Primary-variant decision (BP vs LOGRETURN) is "
        "registered in coupling_ref.COUPLING_CONSTANTS['US10Y_PRIMARY'] from "
        "the validation run (see VALIDATION_REPORT.md).",
        t, btc,
        {"spx": {"t": t, "c": spx}, "vix": {"t": t, "c": vix},
         "dxy": {"t": t, "c": dxy}, "us10y": {"t": t, "c": us10y}},
        {"bp_exact": True, "variants": ["logreturn", "bp"],
         "us10y_bp_first_values": [5.0, -10.0, 15.0, -20.0, 8.0, -3.0,
                                    12.0, -7.0, 0.0, 25.0, -15.0, 10.0,
                                    -5.0, 18.0, -12.0],
         "us10y_logreturn_rho": -0.0534,
         "note": "US10Y log-return rho vs BTC is noise by construction "
                 "(deterministic bp steps, unrelated BTC walk). The testable "
                 "ground truth is bp EXACTNESS: bp_pairs reproduces "
                 "(c[i]-c[i-1])*100 to <1e-12. Primary-variant evidence "
                 "sufficiency is EQUAL for both variants (same V1-V5 validity "
                 "=> same n), so the registered decision falls to the spec's "
                 "domain rationale: BP (US10Y is a yield in %; bp-change is "
                 "the domain-standard size). See VALIDATION_REPORT.md."},
    )

    # ------------------------------------------------------------------
    # F7 stability_flip: first half of pairs strongly positive, second half
    #    strongly negative (BTC sign flips mid-window). Expected:
    #    stable = False (sign(rho_first) != sign(rho_second)).
    # ------------------------------------------------------------------
    n = 81
    t = hours(n)
    btc = btc_walk(n, seed=1301)
    # SPY: beta +0.9 for first 40 returns, -0.9 for the rest
    rnd = random.Random(1401)
    spx = [100.0]
    for i in range(1, n):
        rb = math.log(btc[i] / btc[i - 1])
        beta = 0.9 if i <= 40 else -0.9
        spx.append(spx[-1] * math.exp(beta * rb + rnd.gauss(0.0, 0.002)))
    vix = factor_from_btc(btc, 0.85, 0.004, 1402)
    dxy = factor_from_btc(btc, 0.8, 0.005, 1403)
    us10y = factor_from_btc(btc, 0.75, 0.006, 1404, p0=4.2)
    write_fixture(
        "F7_stability_flip",
        "SPY beta flips from +0.9 to -0.9 at pair 40 (half-window sign flip). "
        "Expected: rho_first > 0, rho_second < 0, stable = False, "
        "stability_status UNSTABLE (n=80 >= 60 so stability is evaluated).",
        t, btc,
        {"spx": {"t": t, "c": spx}, "vix": {"t": t, "c": vix},
         "dxy": {"t": t, "c": dxy}, "us10y": {"t": t, "c": us10y}},
        {"rho_first_min": 0.5, "rho_second_max": -0.5, "stable_spx": False},
    )

    # ------------------------------------------------------------------
    # F8 decoupling_egal: SPY rho ~ +0.9, DXY rho ~ -0.9, VIX/US10Y weak.
    #    Expected: A_mag HIGH, A_signed near 0, header MIXED RELATIONSHIPS
    #    (C7: strong + and strong - must NOT average into WEAKLY/DECOUPLED).
    # ------------------------------------------------------------------
    n = 81
    t = hours(n)
    btc = btc_walk(n, seed=1501)
    spx = factor_from_btc(btc, 0.92, 0.002, 1601)
    dxy = factor_from_btc(btc, -0.92, 0.002, 1602)
    vix = factor_walk(n, seed=1603, vol=0.004)
    us10y = factor_walk(n, seed=1604, vol=0.005, p0=4.2)
    write_fixture(
        "F8_decoupling_egal",
        "SPY strongly positive (beta +0.92), DXY strongly negative (-0.92), "
        "VIX/US10Y unrelated noise. Expected: A_mag high (|rho| weighted), "
        "A_signed near 0 (cancellation), K_conflicts >= 1, header MIXED "
        "RELATIONSHIPS — NEVER a computed WEAKLY/DECOUPLED (C7 test).",
        t, btc,
        {"spx": {"t": t, "c": spx}, "vix": {"t": t, "c": vix},
         "dxy": {"t": t, "c": dxy}, "us10y": {"t": t, "c": us10y}},
        {"A_mag_min": 0.5, "A_signed_abs_max": 0.25,
         "K_conflicts_min": 1, "header_state": "MIXED RELATIONSHIPS",
         "header_state_not": "WEAKLY COUPLED"},
    )

    print("done: 8 fixtures in", FIX_DIR)


if __name__ == "__main__":
    main()
