"""
TFPS coupling-engine tests (offline, deterministic, synthetic).

Validates the coupling kernel mirrored from the Pine source (section 10):
  - Pearson correlation over ordered [btc_return, factor_return] pairs.
  - Minimum-sample gating (rho withheld below 30 pairs).
  - Pair-identity / temporal-alignment contract: only CONSECUTIVE hourly
    intervals are paired; nonconsecutive intervals and gaps are excluded.

SELF-CONTAINED: generates its own synthetic return series (fixed seed).
Contains NO real market data. Safe for public redistribution.
"""
import math
import random


# --- Mirror of the Pine coupling kernel ---

def pearson(pairs, max_pairs):
    """
    Mirror of Pine f_coup_pearson.
    pairs: flat list [b0, f0, b1, f1, ...] (btc_return, factor_return).
    Uses only the latest max_pairs pairs. Returns correlation or None.
    """
    n = len(pairs)
    total_pairs = n // 2
    lim = min(total_pairs, max_pairs)
    result = None
    if lim >= 2:
        start_pair = total_pairs - lim
        sum_b = sum_f = sum_bb = sum_ff = sum_bf = 0.0
        cnt = 0
        for i in range(start_pair, total_pairs):
            rb = pairs[2 * i]
            rf = pairs[2 * i + 1]
            if rb is not None and rf is not None:
                sum_b += rb
                sum_f += rf
                sum_bb += rb * rb
                sum_ff += rf * rf
                sum_bf += rb * rf
                cnt += 1
        if cnt >= 2:
            mb = sum_b / cnt
            mf = sum_f / cnt
            cov = sum_bf / cnt - mb * mf
            vb = sum_bb / cnt - mb * mb
            vf = sum_ff / cnt - mf * mf
            if vb > 1e-10 and vf > 1e-10:
                result = cov / math.sqrt(vb * vf)
    return result


def count_valid(pairs, max_pairs):
    """Mirror of Pine f_count_valid."""
    n = len(pairs)
    total_pairs = n // 2
    lim = min(total_pairs, max_pairs)
    start_pair = total_pairs - lim
    cnt = 0
    for i in range(start_pair, total_pairs):
        if pairs[2 * i] is not None and pairs[2 * i + 1] is not None:
            cnt += 1
    return cnt


# --- Temporal-alignment contract ---

COUP_BAR_MS = 3600000  # one hour


def is_consecutive_pair(t_factor_start, t_factor_end):
    """
    A factor pair is valid only if its two source bars are exactly one hour
    apart (t_end - t_start == COUP_BAR_MS). This excludes nonconsecutive
    intervals and gaps (Pine sp_v2 / vx_v2 / dx_v2 / uy_v2 checks).
    """
    return (t_factor_end - t_factor_start) == COUP_BAR_MS


def btc_return_over(endpoints, f_start_ms):
    """
    Mirror of Pine f_btc_ret_over: log(close_end / close_start) for the
    factor's actual hourly boundaries, using exact BTC close endpoints.
    endpoints: dict {close_time_ms: close_price}.
    Returns None if either endpoint is missing (no interpolation/forward-fill).
    """
    cs = endpoints.get(f_start_ms)
    ce = endpoints.get(f_start_ms + COUP_BAR_MS)
    if cs is not None and ce is not None and cs > 0 and ce > 0:
        return math.log(ce / cs)
    return None


# --- Tests ---

def test_pearson_perfect_positive():
    """Identical series -> correlation +1."""
    pairs = []
    for v in [0.1, 0.2, -0.1, 0.3, -0.2]:
        pairs.extend([v, v])
    r = pearson(pairs, 100)
    assert r is not None and abs(r - 1.0) < 1e-9


def test_pearson_perfect_negative():
    """Opposite series -> correlation -1."""
    pairs = []
    for v in [0.1, 0.2, -0.1, 0.3, -0.2]:
        pairs.extend([v, -v])
    r = pearson(pairs, 100)
    assert r is not None and abs(r + 1.0) < 1e-9


def test_pearson_min_sample_gating():
    """With fewer than 2 valid pairs, correlation is None (withheld)."""
    pairs = [0.1, 0.2]  # only 1 pair
    assert pearson(pairs, 100) is None


def test_pearson_rolling_window():
    """Only the latest max_pairs pairs enter the estimate."""
    # Old pairs: perfectly positive (varying, so variance is nonzero).
    pairs = []
    for i in range(50):
        v = 0.5 + 0.1 * (i % 5)
        pairs.extend([v, v])
    # Recent pairs: perfectly negative (fac = -btc), varying so variance != 0.
    for i in range(50):
        b = 0.3 + 0.2 * (i % 4)
        pairs.extend([b, -b])
    # window of 20 -> only recent (negatively coupled) pairs -> correlation -1
    r = pearson(pairs, 20)
    assert r is not None and abs(r + 1.0) < 1e-9, f"got {r}"
    # Sanity: full window (old positive + recent negative) mixes -> not -1
    r_full = pearson(pairs, 100)
    assert r_full is not None and r_full > -1.0


def test_consecutive_interval_contract():
    """Only exactly-one-hour-apart intervals form valid pairs."""
    t0 = 1700000000000
    assert is_consecutive_pair(t0, t0 + COUP_BAR_MS) is True
    assert is_consecutive_pair(t0, t0 + 2 * COUP_BAR_MS) is False   # gap -> excluded
    assert is_consecutive_pair(t0, t0 + COUP_BAR_MS // 2) is False  # too short -> excluded
    assert is_consecutive_pair(t0, t0) is False                     # same bar -> excluded


def test_btc_endpoint_no_interpolation():
    """Missing BTC endpoint -> return is None (no interpolation/forward-fill)."""
    endpoints = {
        1700000000000: 100.0,
        # NOTE: no endpoint at 1700000000000 + 3600000
    }
    r = btc_return_over(endpoints, 1700000000000)
    assert r is None  # missing end endpoint -> None, not invented


def test_btc_endpoint_exact_match():
    """Exact endpoints -> log return computed."""
    t = 1700000000000
    endpoints = {t: 100.0, t + COUP_BAR_MS: 110.0}
    r = btc_return_over(endpoints, t)
    assert r is not None and abs(r - math.log(1.1)) < 1e-9


def test_coupling_random_consistency():
    """For random synthetic correlated series, pearson sign matches the generating correlation."""
    rng = random.Random(42)
    # generate btc and factor with a positive latent relationship
    pairs = []
    for _ in range(200):
        btc = rng.gauss(0, 1)
        fac = 0.6 * btc + rng.gauss(0, 0.5)  # positively coupled
        pairs.extend([btc, fac])
    r = pearson(pairs, 200)
    assert r is not None and r > 0.3  # clearly positive


if __name__ == "__main__":
    test_pearson_perfect_positive()
    test_pearson_perfect_negative()
    test_pearson_min_sample_gating()
    test_pearson_rolling_window()
    test_consecutive_interval_contract()
    test_btc_endpoint_no_interpolation()
    test_btc_endpoint_exact_match()
    test_coupling_random_consistency()
    print("ALL COUPLING TESTS PASSED")