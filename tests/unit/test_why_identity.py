"""
TFPS WHY-decomposition identity test (offline, deterministic, synthetic).

Validates the core numerical identity enforced by the Pine source (section 11/14):

    dSTATE ≈ d_factor + d_weight + d_interaction + d_nonlinear

where S = tanh(0.5 * W), W = sum(w_i * x_i), and the decomposition uses a
midpoint derivative of tanh. The residual must be <= 1e-6, and the reconstructed
dS must match the observed dSTATE.

This test is SELF-CONTAINED: it generates its own synthetic factor values and
weights (fixed seed) and contains NO real market data. It is safe for public
redistribution and runs offline.

Mirrors the Pine implementation:
    f_coup_tanh(x)  -> clamped exp-based tanh
    f_explain_state_change(...) -> [dF, dWt, dI, dNL, d_state, resid, ok]
"""
import math
import random


# --- Mirror of the Pine kernel (section 11) ---

def f_tanh(x: float) -> float:
    """Explicit hyperbolic tangent with clamped exponent (Pine f_tanh / f_coup_tanh)."""
    clamped = max(-50.0, min(50.0, x))
    e2x = math.exp(2.0 * clamped)
    return (e2x - 1.0) / (e2x + 1.0)


def sech2_at(w_bar: float) -> float:
    """4 / ((e^x + e^-x)^2) at x = 0.5 * w_bar  (Pine: ex=exp(0.5*W_bar), em=exp(-0.5*W_bar))."""
    ex = math.exp(0.5 * w_bar)
    em = math.exp(-0.5 * w_bar)
    return 4.0 / ((ex + em) * (ex + em))


def explain_state_change(
    x_prev, x_t, w_prev, w_t, state_prev, state_t
):
    """
    Mirror of Pine f_explain_state_change.

    x_prev/x_t:   list of 4 normalized factor values [SPY, VIX(inverted), DXY(inverted), US10Y(inverted)]
    w_prev/w_t:   list of 4 weights
    state_prev/state_t: observed STATE values

    Returns (dF, dWt, dI, dNL, d_state, resid, ok)
    """
    W_prev = sum(w_prev[i] * x_prev[i] for i in range(4))
    W_t = sum(w_t[i] * x_t[i] for i in range(4))
    S_prev = f_tanh(0.5 * W_prev)
    S_t = f_tanh(0.5 * W_t)
    dS = S_t - S_prev
    dW = W_t - W_prev
    W_bar = 0.5 * (W_prev + W_t)
    g = 0.5 * sech2_at(W_bar)

    # factor-movement contribution (midpoint-scaled)
    dF = 0.5 * sum((w_prev[i] + w_t[i]) * (x_t[i] - x_prev[i]) for i in range(4)) * g
    # weight-movement contribution (midpoint-scaled)
    dWt = sum((w_t[i] - w_prev[i]) * 0.5 * (x_prev[i] + x_t[i]) for i in range(4)) * g
    # nonlinear residual
    dNL = dS - g * dW
    # interaction (closes the identity)
    dI = dS - dF - dWt - dNL

    d_state = state_t - state_prev
    resid = abs(dF + dWt + dI + dNL - d_state)
    ok = resid <= 1e-6 and abs(d_state - dS) <= 1e-6
    return dF, dWt, dI, dNL, d_state, resid, ok


def state_from(x, w):
    """tfps_state = tanh(0.5 * sum(w_i * x_i))"""
    return f_tanh(0.5 * sum(w[i] * x[i] for i in range(4)))


# --- Tests ---

def _normalize_weights(w):
    s = sum(w)
    return [wi / s for wi in w] if s > 0 else [0.25] * 4


def test_why_identity_random_events():
    """The WHY identity must hold (residual <= 1e-6) for many random synthetic events."""
    rng = random.Random(20261224)  # fixed seed -> deterministic
    n_checked = 0
    for _ in range(500):
        # synthetic normalized factor values in [-3, +3]
        x_prev = [rng.uniform(-3.0, 3.0) for _ in range(4)]
        x_t = [rng.uniform(-3.0, 3.0) for _ in range(4)]
        # synthetic weights (nonnegative, will be normalized)
        w_prev = _normalize_weights([rng.uniform(0, 1) for _ in range(4)])
        w_t = _normalize_weights([rng.uniform(0, 1) for _ in range(4)])

        state_prev = state_from(x_prev, w_prev)
        state_t = state_from(x_t, w_t)

        dF, dWt, dI, dNL, d_state, resid, ok = explain_state_change(
            x_prev, x_t, w_prev, w_t, state_prev, state_t
        )
        assert ok, f"WHY identity failed: resid={resid}"
        assert resid <= 1e-6
        # the four contributions must sum to d_state
        assert abs((dF + dWt + dI + dNL) - d_state) <= 1e-6
        n_checked += 1
    assert n_checked == 500


def test_why_identity_zero_change():
    """No change in factors or weights -> dSTATE == 0, residual == 0."""
    x = [0.5, -0.3, 0.2, -0.1]
    w = _normalize_weights([35, 20, 30, 15])
    state = state_from(x, w)
    dF, dWt, dI, dNL, d_state, resid, ok = explain_state_change(
        x, x, w, w, state, state
    )
    assert ok
    assert abs(d_state) < 1e-12
    assert abs(resid) < 1e-12


def test_why_identity_pure_factor_move():
    """Only factors move (weights fixed): d_weight must be ~0, identity still holds."""
    rng = random.Random(7)
    w = _normalize_weights([35, 20, 30, 15])
    for _ in range(100):
        x_prev = [rng.uniform(-3, 3) for _ in range(4)]
        x_t = [rng.uniform(-3, 3) for _ in range(4)]
        state_prev = state_from(x_prev, w)
        state_t = state_from(x_t, w)
        dF, dWt, dI, dNL, d_state, resid, ok = explain_state_change(
            x_prev, x_t, w, w, state_prev, state_t
        )
        assert ok
        # with fixed weights, the weight-movement term should be zero
        assert abs(dWt) < 1e-9


def test_why_identity_pure_weight_move():
    """Only weights move (factors fixed): d_factor must be ~0, identity still holds."""
    rng = random.Random(11)
    x = [rng.uniform(-3, 3) for _ in range(4)]
    for _ in range(100):
        w_prev = _normalize_weights([rng.uniform(0, 1) for _ in range(4)])
        w_t = _normalize_weights([rng.uniform(0, 1) for _ in range(4)])
        state_prev = state_from(x, w_prev)
        state_t = state_from(x, w_t)
        dF, dWt, dI, dNL, d_state, resid, ok = explain_state_change(
            x, x, w_prev, w_t, state_prev, state_t
        )
        assert ok
        # with fixed factors, the factor-movement term should be zero
        assert abs(dF) < 1e-9


def test_tanh_bounded():
    """tanh must stay in (-1, +1) and match math.tanh for moderate inputs."""
    for x in [-10, -1, 0, 1, 10]:
        v = f_tanh(x)
        assert -1.0 < v < 1.0
    for x in [-2, -0.5, 0, 0.5, 2]:
        assert abs(f_tanh(x) - math.tanh(x)) < 1e-9


if __name__ == "__main__":
    test_why_identity_random_events()
    test_why_identity_zero_change()
    test_why_identity_pure_factor_move()
    test_why_identity_pure_weight_move()
    test_tanh_bounded()
    print("ALL WHY-IDENTITY TESTS PASSED")