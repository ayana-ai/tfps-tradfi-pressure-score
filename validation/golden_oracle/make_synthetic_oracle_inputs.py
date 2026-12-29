#!/usr/bin/env python3
"""make_synthetic_oracle_inputs.py — deterministic SYNTHETIC inputs for the
TFPS coupling Golden Oracle time-contract tests.

PURE STDLIB, deterministic seeds. NO market data of any kind is embedded or
required: every price series here is a synthetic random walk / deterministic
path. The generated fixtures exercise exactly the interval structures the
repaired oracle must handle:

  - contiguous standard-duration (1h) intervals  -> PRIMARY pairs
  - session gaps (weekend-like multi-hour holes) -> GAP registry (excluded
    from the primary statistic, never zero-filled, never silently included)
  - missing BTC endpoints (factor bars outside the BTC data window) ->
    explicit exclusions with reason codes
  - :30-offset factor grids vs :00 BTC grids (the real SPY/VIX situation)

Output: tests/fixtures/synthetic_oracle_inputs.json (regenerable; the test
suite can also call make_inputs() in-process).

Run:  python3 make_synthetic_oracle_inputs.py [--out PATH]
"""
from __future__ import annotations

import argparse
import json
import math
import os
import random

H = 3600  # 1h in seconds
T0 = 1_700_000_000  # arbitrary fixed epoch start (2023-11-14T22:13:20Z-ish)
T0 = (T0 // H) * H  # align to the hour


def _walk(n, seed, vol=0.01, p0=100.0, dt=H):
    rnd = random.Random(seed)
    c = [p0]
    for _ in range(n - 1):
        c.append(c[-1] * math.exp(rnd.gauss(0.0, vol)))
    return c


def make_inputs():
    """Build the synthetic scenario dict consumed by the test suite."""
    # --- BTC benchmark: 24/7 hourly grid on :00, generous window ---
    btc_t = [T0 + i * H for i in range(400)]
    btc_c = _walk(400, seed=101, vol=0.008, p0=40_000.0)

    # --- SPY-like factor: :30-offset hourly grid, weekday-like session with
    #     a weekend-like gap (bars 100..131 missing => 32h hole) ---
    spy_t = []
    spy_c = []
    rnd = random.Random(202)
    prev = 450.0
    for i in range(260):
        if 100 <= i < 132:
            continue  # session gap (weekend-like): no bars at all
        spy_t.append(T0 + i * H + 1800)  # :30 open offset
        prev *= math.exp(rnd.gauss(0.0, 0.006))
        spy_c.append(prev)
    # bars are (open_s, open, high, low, close)
    spy_bars = []
    for k, (t, c) in enumerate(zip(spy_t, spy_c)):
        o = spy_c[k - 1] if k > 0 else c * 0.999
        spy_bars.append((t, o, max(o, c) * 1.001, min(o, c) * 0.999, c))

    # --- VIX-like factor: alternating :15/:30 open offsets (the real VIX
    #     feed behaviour documented in the experiment manifest). 300 bars so
    #     that indices >= 250 fall inside the BTC fine-endpoint window. ---
    vix_bars = []
    rnd = random.Random(303)
    prev = 15.0
    for i in range(300):
        off = 900 if i % 2 == 0 else 1800  # :15 / :30
        t = T0 + i * H + off
        prev *= math.exp(rnd.gauss(0.0, 0.02))
        c = prev
        o = vix_bars[-1][4] if vix_bars else c * 1.001
        vix_bars.append((t, o, max(o, c) * 1.01, min(o, c) * 0.99, c))

    # --- DXY-like factor: :00 grid, complete (no gaps) ---
    dxy_t = [T0 + i * H for i in range(300)]
    dxy_c = _walk(300, seed=404, vol=0.004, p0=103.0)
    dxy_bars = []
    for k, (t, c) in enumerate(zip(dxy_t, dxy_c)):
        o = dxy_c[k - 1] if k > 0 else c
        dxy_bars.append((t, o, max(o, c) * 1.001, min(o, c) * 0.999, c))

    # --- BTC fine (5m) map for endpoint lookup at :15/:30/:45 boundaries ---
    #     Simulate the 5m close map directly: close at every 5-min boundary
    #     within a LIMITED window (mirrors the real ~39-day rolling 5m
    #     history): only bars from index 60 onward have fine endpoints. The
    #     window deliberately starts BEFORE the SPY session gap (bars
    #     100..131) so post-gap bars reach the gap registry instead of being
    #     endpoint-excluded first.
    btc_fine_map = {}
    for i in range(60, 400):
        base_t = T0 + i * H
        for m in range(12):  # 5m closes at +5,+10,...,+60 min
            j = i * 12 + m
            btc_fine_map[base_t + (m + 1) * 300] = btc_c[i] * math.exp(
                random.Random(900 + j).gauss(0.0, 0.002)
            )

    return {
        "meta": {
            "synthetic": True,
            "description": "Deterministic synthetic scenario for the repaired "
                           "Golden Oracle time contract. No market data.",
            "seed_policy": "fixed seeds per series (101/202/303/404/900+j)",
            "btc_grid": ":00 hourly (24/7)",
            "factor_grids": {
                "SPY": ":30 offset, weekend-like gap bars 100..131",
                "VIX": "alternating :15/:30 offsets",
                "DXY": ":00 grid, complete",
            },
            "btc_fine_window": "5m endpoints only for BTC bars >= index 60",
        },
        "btc_bars": [[t, c, c, c, c] for t, c in zip(btc_t, btc_c)],
        "btc_fine_close_map": {str(k): v for k, v in btc_fine_map.items()},
        "factors": {
            "SPY": [list(b) for b in spy_bars],
            "VIX": [list(b) for b in vix_bars],
            "DXY": [list(b) for b in dxy_bars],
        },
    }


def main():
    ap = argparse.ArgumentParser()
    # Default output lives UNDER validation/golden_oracle/ (the test suite
    # calls make_inputs() in-process and needs no file at all; this path is
    # only for optional standalone regeneration).
    default_out = os.path.join(
        os.path.dirname(os.path.abspath(__file__)), "synthetic_oracle_inputs.json"
    )
    ap.add_argument("--out", default=default_out)
    args = ap.parse_args()
    data = make_inputs()
    os.makedirs(os.path.dirname(args.out), exist_ok=True)
    with open(args.out, "w", encoding="utf-8") as f:
        json.dump(data, f, indent=1)
    n = {k: len(v) for k, v in data["factors"].items()}
    print(f"wrote {args.out}")
    print(f"  btc bars: {len(data['btc_bars'])} | btc fine endpoints: {len(data['btc_fine_close_map'])}")
    print(f"  factor bars: {n}")


if __name__ == "__main__":
    main()
