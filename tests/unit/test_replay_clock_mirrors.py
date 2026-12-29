"""TFPS v1.3.1 Bar Replay decision-clock correction — offline mirror tests.

These are Python mirrors of the Pine model clock, freshness and chart-projection
logic. They prove the clock semantics and the source structure of the released
v1.3.1 Pine source. They are NOT a Pine runtime certification: TradingView
compile/render and Bar Replay behaviour require real TradingView evidence (see
docs/LIMITATIONS.md and validation/VALIDATION_REPORT_1.3.1.md).

The v1.3.1 correction: every confirmed chart bar — including the most recently
confirmed, realtime-flagged bar during Bar Replay — evaluates its decision clock
at its own ``time_close``. Wall time (``timenow``) is used only for the still
open live preview. The coupling freshness header uses the same decision clock.
This keeps replayed events independent of the date the replay is run on.

Adapted from the RC4 Replay-Clock qualification package (operator-verified
candidate RC4, 2026-12-29); the release source is that candidate minus two
version labels.
"""
import math
import os
import re
import unittest
from datetime import datetime, timedelta, timezone
from zoneinfo import ZoneInfo

NY = ZoneInfo("America/New_York")
UTC = timezone.utc

# Modeled NYSE holiday calendar (2026-2027), mirrored from the Pine source.
HOL = {
    2026: {(1, 1), (1, 19), (2, 16), (4, 3), (5, 25), (6, 19), (7, 3), (9, 7), (11, 26), (12, 25)},
    2027: {(1, 1), (1, 18), (2, 15), (3, 26), (5, 31), (6, 18), (7, 5), (9, 6), (11, 25), (12, 24)},
}
EARLY = {2026: {(11, 27), (12, 24)}, 2027: {(11, 26)}}

REPO_ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
SOURCE_PATH = os.path.join(REPO_ROOT, "src", "TFPS_TradFi_Pressure_Score.pine")


def dt(y, mo, d, h, m=0):
    return datetime(y, mo, d, h, m, tzinfo=UTC)


# --- v1.3 (RC3) clock: the defective behaviour under correction -------------
def old_clock(confirmed, last, realtime, close, now):
    if confirmed and not last:
        return close, "HISTORICAL_BAR_CLOSE"
    if realtime:
        return now, "REALTIME_WALL_CLOCK"
    return close, "HISTORICAL_BAR_CLOSE"


# --- v1.3.1 clock: confirmed bars (incl. last confirmed) use bar close ------
def new_clock(confirmed, last, realtime, close, now):
    if realtime and not confirmed:
        return now, "REALTIME_WALL_CLOCK"
    return close, "CONFIRMED_BAR_CLOSE" if realtime else "HISTORICAL_BAR_CLOSE"


def expected(t):
    d = t.astimezone(NY)
    m = d.hour * 60 + d.minute
    key = (d.month, d.day)
    if d.weekday() >= 5 or key in HOL.get(d.year, set()):
        return (False,) * 4
    close = 780 if key in EARLY.get(d.year, set()) else 960
    return (240 <= m < close, 570 <= m < close, True, not (1020 <= m < 1080))


def status(clock, source_closes, model_min=60):
    return tuple(
        "NO_DATA" if sc is None
        else "EXPECTED_STALE" if not exp
        else "CURRENT" if 0 <= int((clock - sc).total_seconds() // 60) <= 3 * model_min and sc <= clock
        else "UNEXPECTED_STALE"
        for sc, exp in zip(source_closes, expected(clock))
    )


def histogram(show, can_update, feed_status, raw):
    return None if not show or not can_update else 0.0 if "CURRENT" not in feed_status else raw


def eligible(can_update, coarse, sts, new, returns_ok, raw):
    return (
        can_update and not coarse and "CURRENT" in sts
        and all(s in ("CURRENT", "EXPECTED_STALE") for s in sts)
        and any(new) and all(not n or ok for n, ok in zip(new, returns_ok))
        and raw is not None
    )


def impulse(new, values, weights=(.35, .2, .3, .15)):
    # Signed normalized contributions, same zero placeholder / watermark rule.
    return math.tanh(.5 * sum(w * v for w, v, n in zip(weights, values, new) if n and v is not None))


class ClockTests(unittest.TestCase):
    """Behavioural mirrors of the decision-clock correction."""

    def setUp(self):
        self.close = dt(2026, 11, 27, 15)
        self.now = dt(2026, 12, 29, 15)
        self.src = (self.close - timedelta(hours=1),) * 4
        self.raw = .37

    def test_confirmed_replay_counterexample(self):
        old, om = old_clock(True, True, True, self.close, self.now)
        new, nm = new_clock(True, True, True, self.close, self.now)
        self.assertEqual(om, "REALTIME_WALL_CLOCK")
        self.assertEqual(nm, "CONFIRMED_BAR_CLOSE")
        self.assertEqual(status(old, self.src), ("UNEXPECTED_STALE",) * 4)
        self.assertEqual(status(new, self.src), ("CURRENT",) * 4)
        self.assertEqual(histogram(True, True, status(old, self.src), self.raw), 0.0)
        self.assertEqual(histogram(True, True, status(new, self.src), self.raw), self.raw)

    def test_replay_historical_flag_negative_control(self):
        # If Replay uses only historical flags, the old clock already chose bar time.
        for last in (False, True):
            self.assertEqual(old_clock(True, last, False, self.close, self.now),
                             new_clock(True, last, False, self.close, self.now))

    def test_confirmed_anchor_independent_of_execution_date(self):
        for now in (self.now, self.close + timedelta(seconds=30),
                    dt(2027, 6, 20, 1), dt(2028, 1, 1, 0)):
            self.assertEqual(new_clock(True, True, True, self.close, now)[0], self.close)

    def test_open_live_preview_retains_wall_clock(self):
        for now in (self.close - timedelta(minutes=2), self.close + timedelta(minutes=10)):
            self.assertEqual(old_clock(False, True, True, self.close, now),
                             new_clock(False, True, True, self.close, now))

    def test_closure_weekend_even_outside_holiday_calendar(self):
        for close in (dt(2026, 11, 28, 15), dt(2025, 11, 15, 12), dt(2028, 1, 1, 10)):
            c, _ = new_clock(True, True, True, close, self.now)
            st = status(c, (close - timedelta(hours=1),) * 4)
            self.assertEqual(st, ("EXPECTED_STALE",) * 4)
            self.assertEqual(histogram(True, True, st, self.raw), 0.0)
            self.assertFalse(eligible(True, False, st, [True] * 4, [True] * 4, self.raw))

    def test_holiday_and_early_close(self):
        for close in (dt(2026, 11, 26, 16), dt(2026, 12, 25, 16)):
            self.assertEqual(expected(new_clock(True, True, True, close, self.now)[0]), (False,) * 4)
        # 13:00 ET early close: equities/stress inactive; DXY and US10Y expectations remain broader.
        close = dt(2026, 11, 27, 18)
        st = status(new_clock(True, True, True, close, self.now)[0], (close - timedelta(hours=1),) * 4)
        self.assertEqual(st, ("EXPECTED_STALE", "EXPECTED_STALE", "CURRENT", "CURRENT"))
        self.assertEqual(histogram(True, True, st, self.raw), self.raw)
        self.assertTrue(eligible(True, False, st, [False, False, True, True], [True] * 4, self.raw))

    def test_missing_and_late_feeds_do_not_become_current(self):
        c, _ = new_clock(True, True, True, self.close, self.now)
        st = status(c, (None, c - timedelta(hours=5), c - timedelta(minutes=5), c + timedelta(minutes=1)))
        self.assertEqual(st, ("NO_DATA", "UNEXPECTED_STALE", "CURRENT", "UNEXPECTED_STALE"))
        # A partial histogram may show, while bad source status forbids admission.
        self.assertEqual(histogram(True, True, st, self.raw), self.raw)
        self.assertFalse(eligible(True, False, st, [True] * 4, [True] * 4, self.raw))

    def test_no_source_update_no_synthetic_impulse(self):
        st = status(self.close, self.src)
        raw = impulse([False] * 4, [2., -1., 1., -.5])
        self.assertEqual(raw, 0.0)
        self.assertEqual(histogram(True, True, st, raw), 0.0)
        self.assertFalse(eligible(True, False, st, [False] * 4, [True] * 4, raw))

    def test_real_zero_return_still_eligible(self):
        st = status(self.close, self.src)
        self.assertTrue(eligible(True, False, st, [True, False, False, False], [True] * 4, 0.0))
        self.assertEqual(histogram(True, True, st, 0.0), 0.0)

    def test_display_toggle_and_model_confirmation(self):
        st = status(self.close, self.src)
        self.assertIsNone(histogram(False, True, st, self.raw))
        self.assertIsNone(histogram(True, False, st, self.raw))
        self.assertTrue(eligible(True, False, st, [True] * 4, [True] * 4, self.raw))
        self.assertFalse(eligible(False, False, st, [True] * 4, [True] * 4, self.raw))
        self.assertFalse(eligible(True, True, st, [True] * 4, [True] * 4, self.raw))

    def test_coupling_freshness_uses_event_clock(self):
        last = self.close - timedelta(hours=1)
        old, _ = old_clock(True, True, True, self.close, self.now)
        new, _ = new_clock(True, True, True, self.close, self.now)
        self.assertGreater(old - last, timedelta(hours=2))
        self.assertLessEqual(new - last, timedelta(hours=2))

    def test_freshness_scales_to_model_tf(self):
        for tf in (5, 15, 60, 240):
            c, _ = new_clock(True, True, True, self.close, self.now)
            within = c - timedelta(minutes=3 * tf)
            outside = within - timedelta(minutes=1)
            self.assertEqual(status(c, (within,) * 4, tf), ("CURRENT",) * 4)
            self.assertEqual(status(c, (outside,) * 4, tf), ("UNEXPECTED_STALE",) * 4)


class ReleaseSourceClockTests(unittest.TestCase):
    """Structural checks that the RELEASED v1.3.1 Pine source implements the fix.

    These read src/TFPS_TradFi_Pressure_Score.pine and assert the corrected clock
    block is present, the defective RC3 block is gone, coupling freshness shares
    the decision clock, and the version label is the release label (not RC4).
    """

    @classmethod
    def setUpClass(cls):
        with open(SOURCE_PATH, encoding="utf-8") as f:
            cls.src = f.read()

    def test_corrected_decision_clock_block_present(self):
        self.assertIn("bool use_live_clock = barstate.isrealtime and not barstate.isconfirmed", self.src)
        self.assertIn("float decisionClock = float(use_live_clock ? timenow : time_close)", self.src)
        self.assertIn('string decisionClockMode = use_live_clock ? "REALTIME_WALL_CLOCK" : barstate.isrealtime ? "CONFIRMED_BAR_CLOSE" : "HISTORICAL_BAR_CLOSE"', self.src)

    def test_defective_rc3_clock_block_absent(self):
        # The RC3 block keyed the wall clock off barstate.isrealtime for the last bar.
        self.assertNotIn("if barstate.isconfirmed and not barstate.islast", self.src)

    def test_coupling_freshness_shares_decision_clock(self):
        self.assertIn("int coup_decision_ms = int(decisionClock)", self.src)
        # The old coupling line keyed off timenow directly; it must be gone.
        self.assertNotIn("int coup_decision_ms = int(barstate.isrealtime ? timenow : time_close)", self.src)

    def test_model_event_gate_unchanged(self):
        self.assertIn("bool can_update = is_model_bar and barstate.isconfirmed", self.src)

    def test_histogram_plot_line_unchanged(self):
        line = ('plot(show_impulse and can_update ? (macroActivity == "MACRO_ACTIVITY_CLOSED" ? 0.0 : '
                'tfps_impulse) : na, "TFPS IMPULSE", color=imp_col, linewidth=2, style=plot.style_columns, histbase=0)')
        self.assertIn(line, self.src)

    def test_version_label_is_release_not_rc(self):
        self.assertIn("// TFPS v90 1.3.1 | TradFi Pressure Score", self.src)
        self.assertIn('"TFPS v90 1.3.1 · "', self.src)
        self.assertNotIn("1.3.1 RC4", self.src)
        self.assertNotIn("1.3.1 RC3", self.src)

    def test_no_orphan_rc_suffix_in_labels(self):
        # Guard: no stray ' RCn' candidate suffix survives in any label string.
        self.assertEqual(re.findall(r"1\.3\.1 RC\d", self.src), [])


if __name__ == "__main__":
    unittest.main(verbosity=2)
