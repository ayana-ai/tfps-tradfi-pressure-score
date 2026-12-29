#!/usr/bin/env python3
"""test_session_calendar.py — TFPS session/freshness/calendar contract tests
(synthetic fault-injection scenarios S1-S10).

PROVENANCE
==========
Adapted (pytest-collectable) from the archived synthetic fault-injection
suite:
  internal research archive: 03_repairs/tfps_temporal_validation/05_fault_injection/fault_injection_tests.py
  (sha256 pinned in the internal evidence inventory)
Archive run result (2026-12-19): 10/10 PASS
(fault_injection_results.json, same directory).
Adaptation = harness only: the minimal temporal/freshness kernel
(session_active, data_status, is_new_event) and all ten scenarios are
preserved unchanged in logic; the hardcoded datalake result write was
replaced by pytest assertions.

SCOPE / EVIDENCE LIMIT
======================
PURELY SYNTHETIC — this is MODEL evidence on a minimal contract kernel
derived from the v1.2.1 calendar spec. It does NOT replace a TradingView
runtime proof, and the Pine-side calendar (HOST SECTION 8) is only
covered here at the contract level. The hardcoded NYSE-like calendar in
the indicator covers 2026-2027 only (see docs/LIMITATIONS.md item 6).

Contract rules under test:
  - An event fires ONLY on source bar IDENTITY change (forward-fill of the
    same bar is never an event; recalculation of a known bar is never a
    duplicate event).
  - dataStatus: NO_DATA / EXPECTED_STALE (session closed) / CURRENT
    (age <= 180 min cadence tolerance) / UNEXPECTED_STALE (age > tolerance
    or temporal anomaly).
  - Per-source sessions: SPY/VIX follow the NYSE calendar incl. early
    closes (13:00 ET); DXY trades overnight/24h-except-holidays; US10Y has
    an additional 17:00-18:00 ET maintenance pause.
"""
from __future__ import annotations

from datetime import datetime, timedelta, timezone
from zoneinfo import ZoneInfo

ET = ZoneInfo("America/New_York")
UTC = timezone.utc

# --- Minimal temporal/freshness kernel (event-based, from the contract) ---

NYE_HOLIDAYS_2026 = {
    (2026, 1, 1), (2026, 1, 19), (2026, 2, 16), (2026, 4, 3), (2026, 5, 25),
    (2026, 6, 19), (2026, 7, 3), (2026, 9, 7), (2026, 11, 26), (2026, 12, 25),
}
EARLY_CLOSE_2026 = {(2026, 11, 27), (2026, 12, 24)}


def is_holiday(t):
    et = t.astimezone(ET)
    return (et.year, et.month, et.day) in NYE_HOLIDAYS_2026


def is_early_close(t):
    et = t.astimezone(ET)
    return (et.year, et.month, et.day) in EARLY_CLOSE_2026 and not is_holiday(t)


def session_active(t, source):
    """SPY/VIX: NYSE calendar. DXY: weekends+holidays only (no early close).
    US10Y: + 17:00-18:00 ET maintenance pause."""
    et = t.astimezone(ET)
    dow = et.weekday()  # 0=Mo ... 6=So
    weekend = dow >= 5
    if source in ("SPY", "VIX"):
        if weekend or is_holiday(t):
            return False
        lm = et.hour * 60 + et.minute
        close_min = 13 * 60 if is_early_close(t) else 16 * 60
        return (9 * 60 + 30) <= lm < close_min
    if source == "DXY":
        if weekend or is_holiday(t):
            return False
        return True
    if source == "US10Y":
        if weekend or is_holiday(t):
            return False
        lm = et.hour * 60 + et.minute
        if 17 * 60 <= lm < 18 * 60:  # maintenance pause
            return False
        return True
    raise ValueError(source)


def data_status(decision_clock, last_source_close, source, cadence_tol_min=180):
    """Contract: NO_DATA / EXPECTED_STALE / CURRENT / UNEXPECTED_STALE."""
    if last_source_close is None:
        return "NO_DATA"
    if not session_active(decision_clock, source):
        return "EXPECTED_STALE"
    age_min = (decision_clock - last_source_close).total_seconds() / 60.0
    if age_min < 0:
        return "UNEXPECTED_STALE"  # temporal anomaly -> treated as stale/defect
    return "CURRENT" if age_min <= cadence_tol_min else "UNEXPECTED_STALE"


def is_new_event(prev_bar_id, cur_bar_id):
    """Contract: event ONLY on source bar identity change. Same bar =
    forward-fill = no event."""
    return prev_bar_id != cur_bar_id


# --------------------------------------------------------------------------
# Scenarios S1-S10 (identical to the archived suite)
# --------------------------------------------------------------------------
def test_s1_forward_fill_no_event():
    bar_a = datetime(2026, 11, 25, 14, 30, tzinfo=UTC)
    assert not any(is_new_event(bar_a, bar_a) for _ in range(10))


def test_s2_new_bar_same_value_is_event():
    bar_a = datetime(2026, 11, 25, 14, 30, tzinfo=UTC)
    bar_b = datetime(2026, 11, 25, 15, 30, tzinfo=UTC)
    assert is_new_event(bar_a, bar_b) is True


def test_s3_new_bar_diff_value_is_event():
    bar_a = datetime(2026, 11, 25, 14, 30, tzinfo=UTC)
    bar_b = datetime(2026, 11, 25, 15, 30, tzinfo=UTC)
    assert is_new_event(bar_a, bar_b) is True


def test_s4_async_sources():
    # Normal overnight window: DXY (24h ICE) keeps publishing, SPY closed.
    # (The documented G2 approximation — DXY closed on NYSE full-day
    # holidays although the feed traded — is a separate feed-divergence
    # finding, not this scenario.)
    overnight_decision = datetime(2026, 11, 25, 2, 0, tzinfo=UTC)   # Wed 02:00 UTC = Tue 21:00 ET
    spy_old_bar = datetime(2026, 11, 24, 21, 0, tzinfo=UTC)         # last SPY bar previous day
    assert session_active(overnight_decision, "DXY") is True
    assert session_active(overnight_decision, "SPY") is False
    spy_age = (overnight_decision - spy_old_bar).total_seconds() / 60.0
    assert spy_age > 180


def test_s5_early_close_session_end():
    early_before = datetime(2026, 11, 27, 17, 59, tzinfo=UTC)  # 12:59 ET
    early_after = datetime(2026, 11, 27, 18, 1, tzinfo=UTC)    # 13:01 ET
    assert session_active(early_before, "SPY") is True
    assert session_active(early_after, "SPY") is False


def test_s6_late_update_recovers():
    late = datetime(2026, 11, 30, 14, 30, tzinfo=UTC)  # Monday RTH open
    assert session_active(late, "SPY") is True


def test_s7_missing_then_recover():
    base = datetime(2026, 11, 25, 15, 0, tzinfo=UTC)
    assert data_status(base, None, "SPY") == "NO_DATA"
    assert data_status(base, datetime(2026, 11, 25, 14, 30, tzinfo=UTC), "SPY") == "CURRENT"


def test_s8_freshness_boundary_180():
    src = datetime(2026, 11, 25, 14, 30, tzinfo=UTC)
    at_179 = src + timedelta(minutes=179)
    at_181 = src + timedelta(minutes=181)
    assert data_status(at_179, src, "SPY") == "CURRENT"
    assert data_status(at_181, src, "SPY") == "UNEXPECTED_STALE"


def test_s9_reopen_gap_event():
    pre_gap = datetime(2026, 11, 27, 21, 0, tzinfo=UTC)    # Friday close
    post_gap = datetime(2026, 11, 30, 14, 30, tzinfo=UTC)  # Monday open
    assert is_new_event(pre_gap, post_gap) is True
    assert (post_gap - pre_gap) > timedelta(hours=48)


def test_s10_recalc_no_duplicate_event():
    known = datetime(2026, 11, 25, 15, 30, tzinfo=UTC)
    assert not any(is_new_event(known, known) for _ in range(5))


def test_calendar_boundaries_2026():
    """Extra boundaries from the v1.2.1 calendar spec (holiday/early-close
    semantics used by the archived temporal validation)."""
    # Christmas 2026-12-25: full holiday -> all equity sessions closed
    xmas = datetime(2026, 12, 25, 16, 0, tzinfo=UTC)
    assert is_holiday(xmas)
    assert session_active(xmas, "SPY") is False
    assert session_active(xmas, "DXY") is False
    # Early close 2026-12-24 (Christmas Eve): SPY closes 13:00 ET
    ec_before = datetime(2026, 12, 24, 17, 59, tzinfo=UTC)  # 12:59 ET
    ec_after = datetime(2026, 12, 24, 18, 1, tzinfo=UTC)    # 13:01 ET
    assert is_early_close(ec_before)
    assert session_active(ec_before, "SPY") is True
    assert session_active(ec_after, "SPY") is False
    # US10Y maintenance pause 17:00-18:00 ET on a normal day
    normal = datetime(2026, 12, 22, 17, 30, tzinfo=UTC)  # Tue 12:30 ET
    pause = datetime(2026, 12, 22, 22, 30, tzinfo=UTC)   # Tue 17:30 ET
    before_pause = datetime(2026, 12, 22, 21, 30, tzinfo=UTC)  # Tue 16:30 ET
    assert session_active(before_pause, "US10Y") is True
    assert session_active(pause, "US10Y") is False
    assert session_active(normal, "US10Y") is True  # 12:30 ET is active


def test_weekly_closure_display_contract():
    """Exercise the corrected display classifier with twelve synthetic cases.

    The inputs are macro activity, calendar coverage and expected publication,
    with weekly weekend recognition in New York time. The earlier classifier
    is retained as a negative control for weekends outside the holiday table.
    This checks the display contract, not the TradingView renderer or actual
    historical feed availability.
    """
    def classify(active, calendar_ok, weekend, expected):
        if active:
            return "ACTIVE"
        if not (calendar_ok or weekend):
            return "UNKNOWN_CALENDAR"
        return "DATA_UNAVAILABLE" if expected else "MARKET_CLOSED"

    def previous(active, calendar_ok, expected):
        return classify(active, calendar_ok, False, expected)

    # timestamp UTC, current sources, calendar known, publication expected,
    # expected old and corrected display classification
    cases = [
        ((2025, 11, 15, 12), False, False, False, "UNKNOWN_CALENDAR", "MARKET_CLOSED"),
        ((2025, 9, 21, 12), False, False, False, "UNKNOWN_CALENDAR", "MARKET_CLOSED"),
        ((2026, 11, 26, 15), False, True, False, "MARKET_CLOSED", "MARKET_CLOSED"),
        ((2026, 12, 25, 15), False, True, False, "MARKET_CLOSED", "MARKET_CLOSED"),
        ((2026, 12, 26, 12), False, True, False, "MARKET_CLOSED", "MARKET_CLOSED"),
        ((2025, 10, 15, 14), True, False, True, "ACTIVE", "ACTIVE"),
        ((2026, 10, 15, 14), True, True, True, "ACTIVE", "ACTIVE"),
        ((2026, 11, 27, 18), True, True, True, "ACTIVE", "ACTIVE"),
        ((2025, 11, 27, 15), False, False, False, "UNKNOWN_CALENDAR", "UNKNOWN_CALENDAR"),
        ((2026, 11, 25, 15), False, True, True, "DATA_UNAVAILABLE", "DATA_UNAVAILABLE"),
        ((2028, 1, 8, 12), False, False, False, "UNKNOWN_CALENDAR", "MARKET_CLOSED"),
        ((2028, 1, 10, 12), False, False, False, "UNKNOWN_CALENDAR", "UNKNOWN_CALENDAR"),
    ]
    for parts, active, covered, expected, old, new in cases:
        ts = datetime(*parts, tzinfo=UTC)
        weekend = ts.astimezone(ET).weekday() >= 5
        assert previous(active, covered, expected) == old, ts
        assert classify(active, covered, weekend, expected) == new, ts
