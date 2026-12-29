# Why interval alignment matters: an earlier oracle error

The original Golden Oracle (`golden_oracle_real.py`) and
its frozen result set (`FROZEN_ORACLE_REFERENCE.json`: SPY 182 pairs /
rho +0.2054, VIX 371 / rho −0.4025, DXY 12191 / rho −0.1022, US10Y 10785 /
rho +0.0295) are **SUPERSEDED**. These numbers illustrate the old error; they are not current TFPS statistics.

## The defect (independent review finding, 2026-12)

The pre-repair oracle computed:

```
factor_return = log(f_close / prev_close)        # close-to-close leg
btc leg       = BTC over [f_open, f_open+3600)   # open-based window
duration_s    = tf_sec                           # set UNCONDITIONALLY
```

The two legs did **not** cover the same absolute interval: across session
gaps `prev_close_time != f_open`, and no continuity check existed. Every
pair spanning an overnight/weekend gap therefore compared a factor return
over one interval against a BTC return over a different interval.

## Consequences (documented in the archive)

- The old pair counts **contained gap pairs**: SPY 182 = 155 primary + 27
  gaps; VIX 371 = 317 primary + 54 gaps.
- The old rho values were computed on the faulty time contract and changed
  materially after repair: SPY +0.21 → **+0.48**, VIX −0.40 → **−0.50**
  (primary, time-comparable intervals only).
- The repair (2026-12, `golden_oracle_real_r1.py`) introduced the two
  time-identical variants A/B, the contiguity + standard-duration gate for
  the primary statistic, separate gap registries, and per-event records with
  explicit timestamps, continuity flags, and exclusion reasons.

## Reproduce the correction

The [current oracle](oracle_time_contract.py) and [synthetic tests](test_golden_oracle_time_contract.py) demonstrate the corrected interval contract and reproduce the old failure as a negative control. The original measurements and market exports are retained separately; the public suite needs none of those data.
