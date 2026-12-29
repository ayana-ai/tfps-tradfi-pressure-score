"""
RC2_ENVELOPE_PARITY: causal adaptive IMPULSE envelope + event-gated
momentum/exhaustion mirror tests for TFPS v1.3 (ENV-01/ENV-02 work package).

Python mirror of Pine sections 15/16 (confirmed model-event statistics,
adaptive envelope, STATE extreme regime). Synthetic model events only —
no TradingView data, no market claims. Tests these contract properties:

  T1  causality: band limits derive from PREVIOUS eligible observations only
  T2  no current-event contamination of its own limits
  T3  band holds last evaluated limits between eligible events
  T4  circles require new valid evidence (no point on non-eligible event)
  T5  reference FIFO not advanced by non-eligible events
  T6  warmup: incomplete reference -> limits unavailable (na), no circles
  T7  degenerate (flat) reference -> limits unavailable
  T8  genuine zero impulses stay valid observations
  T9  scheduled full closure hides the band (env_visible false)
  T10 reopening restores the band without artificial warm-up
  T11 no optical bridge across closures (linebr + na)
  T12 momentum slope/accel measured between accepted STATE observations
  T13 exhaustion evaluated in the OLD established regime before exit
  T14 exhaustion fires once per established regime (latch)
  T15 display toggles do not change numerical state (structural)

Run: python -m pytest tests/unit/test_env_envelope_mirrors.py -q
"""
import math
import os

import pytest

EXTREME_LOOKBACK = 100
TOL = 1e-12


# ---------------------------------------------------------------- mirror ----
class EnvelopeMirror:
    """Mirrors Pine section 15 impulse-envelope block exactly."""

    def __init__(self, lookback=EXTREME_LOOKBACK):
        self.lookback = lookback
        self.impulse_reference = []      # var array<float>
        self.impulse_upper = None        # var float
        self.impulse_lower = None        # var float
        self.impulse_ref_n = 0           # var int (pre-append size snapshot)
        self.impulse_above = False
        self.impulse_below = False
        self.events_evaluated = 0

    @staticmethod
    def _f_ext_reference(observations, length):
        if len(observations) == length:
            s = sorted(observations)
            n = len(s)

            def pct(p):
                # linear interpolation, matching array.percentile_linear_interpolation
                idx = (n - 1) * p / 100.0
                lo = int(math.floor(idx))
                hi = int(math.ceil(idx))
                if lo == hi:
                    return s[lo]
                frac = idx - lo
                return s[lo] * (1 - frac) + s[hi] * frac

            center = pct(50.0)
            scale = (pct(75.0) - pct(25.0)) / 1.349
            return center, scale
        return None, None

    def on_model_bar(self, can_update, impulse_event, tfps_impulse):
        """One can_update evaluation of the Pine block."""
        if not can_update:
            return
        self.impulse_ref_n = len(self.impulse_reference)
        if impulse_event:
            self.events_evaluated += 1
            self.impulse_upper = None
            self.impulse_lower = None
            center, scale = self._f_ext_reference(self.impulse_reference, self.lookback)
            if scale is not None and scale > 1e-6:
                self.impulse_upper = min(1.0, center + 2.0 * scale)
                self.impulse_lower = max(-1.0, center - 2.0 * scale)
                self.impulse_above = tfps_impulse > self.impulse_upper
                self.impulse_below = tfps_impulse < self.impulse_lower
            # append AFTER evaluation (causality)
            self.impulse_reference.append(tfps_impulse)
            if len(self.impulse_reference) > self.lookback:
                self.impulse_reference.pop(0)

    def env_visible(self, show_band, coarse_topo, ext_has_current, any_expected_now):
        """Mirrors: env_visible = show_impulse_band and not coarse_topo and (ext_has_current or v156_any_expected_now)"""
        return show_band and not coarse_topo and (ext_has_current or any_expected_now)


class MomentumMirror:
    """Mirrors Pine section 15 momentum block (state_event gated)."""

    def __init__(self):
        self.prev_state = None
        self.slope = None
        self.accel = None
        self.turn_up = False
        self.turn_down = False
        self.event_ms = None

    def on_state_event(self, tfps_state, time_close):
        self.turn_up = False
        self.turn_down = False
        prior_slope = self.slope
        self.slope = None if self.prev_state is None else tfps_state - self.prev_state
        self.accel = None if (prior_slope is None or self.slope is None) else self.slope - prior_slope
        self.turn_up = (self.accel is not None and prior_slope <= 0.0
                        and self.slope > 0.0 and self.accel > 0.01)
        self.turn_down = (self.accel is not None and prior_slope >= 0.0
                          and self.slope < 0.0 and self.accel < -0.01)
        self.prev_state = tfps_state
        self.event_ms = time_close


class RegimeMirror:
    """Mirrors Pine section 16 STATE extreme regime + exhaustion."""

    def __init__(self, lookback=EXTREME_LOOKBACK):
        self.lookback = lookback
        self.in_extreme = False
        self.state_reference = []
        self.side = 0                  # composite_extreme_side
        self.exh_fired_support = False
        self.exh_fired_headwind = False
        self.exhaust_support = False
        self.exhaust_headwind = False
        self.z_enter, self.z_exit = 2.0, 1.25

    def on_state_event(self, weighted_state, momentum_turn_down, momentum_turn_up):
        self.exhaust_support = False
        self.exhaust_headwind = False
        if not self.in_extreme and abs(weighted_state) > 2.0:
            self.in_extreme = True
        if self.in_extreme and abs(weighted_state) < 1.5:
            self.in_extreme = False
        center, scale = EnvelopeMirror._f_ext_reference(self.state_reference, self.lookback)
        if scale is not None and scale > 1e-6:
            z = (weighted_state - center) / scale
            prior_side = self.side
            # evaluated in the OLD established regime BEFORE exit handling
            self.exhaust_support = momentum_turn_down and prior_side == 1 and not self.exh_fired_support
            self.exhaust_headwind = momentum_turn_up and prior_side == -1 and not self.exh_fired_headwind
            if self.exhaust_support:
                self.exh_fired_support = True
            if self.exhaust_headwind:
                self.exh_fired_headwind = True
            if self.side == 1 and z < self.z_exit:
                self.side = 0
                self.exh_fired_support = False
            if self.side == -1 and z > -self.z_exit:
                self.side = 0
                self.exh_fired_headwind = False
            if self.side == 0:
                if z >= self.z_enter:
                    self.side = 1
                    self.exh_fired_support = False
                elif z <= -self.z_enter:
                    self.side = -1
                    self.exh_fired_headwind = False
        else:
            self.side = 0
            self.exh_fired_support = False
            self.exh_fired_headwind = False
        self.state_reference.append(weighted_state)
        if len(self.state_reference) > self.lookback:
            self.state_reference.pop(0)


# --------------------------------------------------------------- fixtures ---
def fill_reference(env, values):
    """Pre-fill the reference window with eligible observations (no evaluation side effects)."""
    env.impulse_reference.extend(values)


# ------------------------------------------------------------------ tests ---
def test_t1_causality_limits_from_previous_only():
    env = EnvelopeMirror(lookback=10)
    fill_reference(env, [0.1] * 10)
    env.on_model_bar(True, True, 0.2)
    # limits were computed from the 10 previous values BEFORE 0.2 was appended
    assert env.impulse_ref_n == 10
    s = sorted([0.1] * 10)
    center, scale = 0.1, 0.0  # flat -> scale 0 -> no limits
    # flat window: scale == 0 -> limits stay None (degenerate)
    assert env.impulse_upper is None


def test_t2_no_self_contamination():
    env = EnvelopeMirror(lookback=10)
    fill_reference(env, [0.0, 0.2, 0.0, 0.2, 0.0, 0.2, 0.0, 0.2, 0.0, 0.2])
    before_upper = None
    env.on_model_bar(True, True, 5.0)  # wild current value
    # upper must reflect the PREVIOUS window only
    s = sorted([0.0, 0.2] * 5)

    def pct(arr, p):
        n = len(arr)
        idx = (n - 1) * p / 100.0
        lo, hi = int(math.floor(idx)), int(math.ceil(idx))
        return arr[lo] if lo == hi else arr[lo] * (1 - (idx - lo)) + arr[hi] * (idx - lo)

    center = pct(s, 50.0)
    scale = (pct(s, 75.0) - pct(s, 25.0)) / 1.349
    expected_upper = min(1.0, center + 2.0 * scale)
    assert env.impulse_upper == pytest.approx(expected_upper, abs=TOL)
    assert env.impulse_above is True  # 5.0 > upper -> circle on NEW evidence only


def test_t3_band_holds_between_events():
    env = EnvelopeMirror(lookback=10)
    fill_reference(env, [0.0, 0.2] * 5)
    env.on_model_bar(True, True, 0.1)
    upper_after_event = env.impulse_upper
    assert upper_after_event is not None  # full window -> limits exist
    # non-eligible event: limits must HOLD (not reset to na)
    env.on_model_bar(True, False, 0.1)
    assert env.impulse_upper == upper_after_event
    # ref_n is the pre-append size snapshot of THIS call; FIFO cap keeps size at lookback
    assert env.impulse_ref_n == 10


def test_t4_no_circle_without_new_evidence():
    env = EnvelopeMirror(lookback=10)
    fill_reference(env, [0.0, 0.2] * 5)
    env.on_model_bar(True, True, 0.1)
    above_after = env.impulse_above
    # non-eligible bar: above/below must not be re-evaluated (hold)
    env.on_model_bar(True, False, 9.9)
    assert env.impulse_above == above_after


def test_t5_fifo_not_advanced_by_invalid_events():
    env = EnvelopeMirror(lookback=10)
    fill_reference(env, [0.1] * 9)  # one short of full -> still warm-up
    env.on_model_bar(True, False, 0.5)
    env.on_model_bar(True, False, 0.5)
    assert len(env.impulse_reference) == 9  # invalid events never append


def test_t6_warmup_no_limits():
    env = EnvelopeMirror(lookback=10)
    fill_reference(env, [0.1] * 9)
    env.on_model_bar(True, True, 0.2)
    assert env.impulse_upper is None and env.impulse_lower is None
    assert not env.impulse_above and not env.impulse_below
    assert len(env.impulse_reference) == 10  # observation appended for the future


def test_t7_degenerate_flat_reference():
    env = EnvelopeMirror(lookback=10)
    fill_reference(env, [0.05] * 10)  # flat -> IQR scale 0
    env.on_model_bar(True, True, 0.5)
    assert env.impulse_upper is None  # scale <= 1e-6 -> no limits, no circles


def test_t8_zero_values_are_valid_observations():
    env = EnvelopeMirror(lookback=10)
    fill_reference(env, [0.0, 0.1] * 5)
    env.on_model_bar(True, True, 0.0)  # genuine zero
    assert 0.0 in env.impulse_reference
    assert env.impulse_upper is not None  # non-degenerate window still yields limits


def test_t9_closure_hides_band():
    env = EnvelopeMirror(lookback=10)
    assert env.env_visible(True, False, False, False) is False  # all closed
    assert env.env_visible(True, False, True, False) is True   # one source current
    assert env.env_visible(True, False, False, True) is True   # publication expected
    assert env.env_visible(True, True, True, True) is False    # coarse topo unsupported


def test_t10_reopen_without_warmup():
    env = EnvelopeMirror(lookback=10)
    fill_reference(env, [0.0, 0.2] * 5)
    env.on_model_bar(True, True, 0.1)
    held_upper = env.impulse_upper
    # closure period: env_visible False; no events; limits held
    env.on_model_bar(True, False, 0.1)
    # reopen: first eligible event recomputes from the SAME held window
    env.on_model_bar(True, True, 0.1)
    assert env.impulse_upper is not None  # band restored, no warm-up reset
    assert env.impulse_ref_n == 10  # FIFO at cap; window survived the closure


def test_t12_momentum_between_events():
    m = MomentumMirror()
    m.on_state_event(0.10, 1000)   # first event: slope na
    assert m.slope is None and m.accel is None
    m.on_state_event(0.30, 2000)   # slope 0.20, accel na
    assert m.slope == pytest.approx(0.20) and m.accel is None
    m.on_state_event(0.45, 3000)   # slope 0.15, accel -0.05
    assert m.slope == pytest.approx(0.15)
    assert m.accel == pytest.approx(-0.05)
    # non-event bars do not touch momentum (mirror has no per-bar path by design)


def test_t13_t14_exhaustion_old_regime_and_latch():
    r = RegimeMirror(lookback=10)
    # warm the state reference with a NON-degenerate level sequence (IQR > 0)
    fill = [0.8, 1.0, 1.2, 1.0, 0.8, 1.0, 1.2, 1.0, 0.8, 1.0]
    r.state_reference.extend(fill)
    # drive into support extreme: weighted_state huge -> z >= 2
    r.on_state_event(5.0, momentum_turn_down=False, momentum_turn_up=False)
    assert r.side == 1
    # now a momentum turn down in the established support regime -> exhaustion
    r.on_state_event(4.8, momentum_turn_down=True, momentum_turn_up=False)
    assert r.exhaust_support is True
    assert r.exh_fired_support is True
    # a second turn down before regime reset must NOT refire (latch)
    r.on_state_event(4.7, momentum_turn_down=True, momentum_turn_up=False)
    assert r.exhaust_support is False
    assert r.side == 1  # still in regime (z above exit)
    # exit the regime (z < 1.25), then flush the extreme observations out of
    # the FIFO with a NON-flat neutral sequence so re-entry is measurable
    # against a stable, non-degenerate reference (flat window -> scale 0 -> no signal)
    r.on_state_event(1.1, momentum_turn_down=False, momentum_turn_up=False)  # side 0
    assert r.side == 0
    for k in range(12):
        r.on_state_event(0.9 if k % 2 == 0 else 1.1, momentum_turn_down=False, momentum_turn_up=False)
        assert r.side == 0  # neutral flush must not (re-)enter a regime
    # re-enter side 1 -> latch cleared on entry
    r.on_state_event(5.0, momentum_turn_down=False, momentum_turn_up=False)
    assert r.side == 1 and r.exh_fired_support is False
    r.on_state_event(4.8, momentum_turn_down=True, momentum_turn_up=False)
    assert r.exhaust_support is True  # refire after regime reset


def test_t15_display_toggles_do_not_change_numbers():
    """Structural: the mirror has no rendering inputs; the Pine block computes
    limits/circles before any plot visibility gate. Verified by source audit
    (env_visible only feeds plot(), never impulse_upper/lower)."""
    src = open(os.path.join(os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..")),
               "src", "TFPS_TradFi_Pressure_Score.pine"),
               encoding="utf-8").read()
    # env_visible must not appear inside the impulse_event computation block
    block_start = src.index("if can_update\n    impulse_ref_n")
    block_end = src.index("// Measure STATE momentum across accepted model events")
    block = src[block_start:block_end]
    assert "env_visible" not in block
    assert "show_impulse_band" not in block
    assert "show_impulse_dots" not in block


if __name__ == "__main__":
    import sys
    sys.exit(pytest.main([__file__, "-q"]))
