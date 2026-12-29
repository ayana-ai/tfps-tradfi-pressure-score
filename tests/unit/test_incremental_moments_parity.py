"""Numerical parity of the incremental Pearson moment computation (v1.3.1).

The v1.3.1 performance optimization replaces the per-bar ordered Pearson scan
with an incremental five-raw-moment accumulator (sx, sy, sxx, syy, sxy, count)
that adds a pair on push, removes the oldest on FIFO eviction, and is rebuilt
from the retained sample at a bounded rebase interval to suppress accumulated
floating-point drift. The ordered reference reducer is retained for numerically
sensitive windows.

These offline mirrors prove the ALGORITHMIC parity claim: the incremental
accumulator reproduces the direct Pearson correlation on the same window, for
even and odd sizes, missing/zero observations, FIFO eviction, window boundaries
and long-run drift bounded by rebase. They are Python mirrors of the Pine
kernel, NOT a Pine runtime certification (see docs/LIMITATIONS.md).
"""
import math
import random
import unittest

# Mirrors the Pine constants: moment_rebase_interval = 256, minimum sample 20
# for IC / 2 for coupling split halves. Tolerances mirror the Pine error model.
REBASE_INTERVAL = 256
EPS0 = 2.220446049250313e-16


class Moments:
    """Incremental five-moment Pearson accumulator (mirror of TfpsMoments)."""

    __slots__ = ("sx", "sy", "sxx", "syy", "sxy", "count", "ops")

    def __init__(self):
        self.sx = self.sy = self.sxx = self.syy = self.sxy = 0.0
        self.count = 0
        self.ops = 0

    def update(self, x, y, direction):
        if x is None or y is None:
            return
        xx, yy = x * x, y * y
        self.sx += direction * x
        self.sy += direction * y
        self.sxx += direction * xx
        self.syy += direction * yy
        self.sxy += direction * (x * y)
        self.count += direction
        self.ops += 1

    def reset(self):
        self.sx = self.sy = self.sxx = self.syy = self.sxy = 0.0
        self.count = 0
        self.ops = 0


def direct_pearson(pairs):
    """Direct Pearson correlation over the retained (x, y) sample. Ground truth."""
    pts = [(x, y) for x, y in pairs if x is not None and y is not None]
    n = len(pts)
    if n < 2:
        return None, n
    mx = sum(x for x, _ in pts) / n
    my = sum(y for _, y in pts) / n
    cov = sum((x - mx) * (y - my) for x, y in pts) / n
    vx = sum((x - mx) ** 2 for x, _ in pts) / n
    vy = sum((y - my) ** 2 for _, y in pts) / n
    if vx <= 1e-10 or vy <= 1e-10:
        return None, n
    return cov / math.sqrt(vx * vy), n


def incremental_rho(m):
    """Pearson rho from the incremental moments (mirror of f_rolling_range core)."""
    n = m.count
    if n < 2:
        return None
    mx = m.sx / n
    my = m.sy / n
    vx = m.sxx / n - mx * mx
    vy = m.syy / n - my * my
    cov = m.sxy / n - mx * my
    if vx <= 1e-10 or vy <= 1e-10:
        return None
    return cov / math.sqrt(vx * vy)


def rebuild_from_sample(m, sample):
    """Rebase: reset and re-accumulate the retained sample (drift suppression)."""
    m.reset()
    for x, y in sample:
        m.update(x, y, 1)


class ParityTests(unittest.TestCase):
    def _build_window(self, sample, cap):
        """Feed a sample through a cap-limited incremental window (push + evict)."""
        m = Moments()
        retained = []
        for x, y in sample:
            m.update(x, y, 1)
            retained.append((x, y))
            while len(retained) > cap:
                ox, oy = retained.pop(0)
                m.update(ox, oy, -1)
        return m, retained

    def test_parity_random_windows(self):
        rng = random.Random(20261229)
        for trial in range(200):
            n = rng.randint(2, 220)
            sample = [(rng.uniform(-3, 3), rng.uniform(-3, 3)) for _ in range(n)]
            m, retained = self._build_window(sample, cap=200)
            inc = incremental_rho(m)
            direct, dn = direct_pearson(retained)
            if direct is None:
                self.assertIsNone(inc)
            else:
                self.assertIsNotNone(inc)
                self.assertAlmostEqual(inc, direct, places=9,
                                       msg=f"trial {trial} n={n}")

    def test_parity_even_and_odd_sizes(self):
        rng = random.Random(7)
        for n in list(range(2, 40)) + [50, 60, 61, 100, 120, 121, 200, 201]:
            sample = [(rng.gauss(0, 1), rng.gauss(0, 1)) for _ in range(n)]
            m, retained = self._build_window(sample, cap=500)
            inc = incremental_rho(m)
            direct, _ = direct_pearson(retained)
            self.assertIsNotNone(inc, f"n={n}")
            self.assertAlmostEqual(inc, direct, places=9, msg=f"n={n}")

    def test_missing_observations_skipped_not_counted(self):
        # A missing pair contributes nothing to count or moments (neutral rule).
        sample = [(1.0, 2.0), (None, 3.0), (2.0, 4.0), (3.0, None), (4.0, 6.0)]
        m, retained = self._build_window(sample, cap=200)
        # retained keeps all rows; direct_pearson skips None pairs
        direct, dn = direct_pearson(retained)
        self.assertEqual(dn, 3)  # only the 3 complete pairs count
        inc = incremental_rho(m)
        self.assertAlmostEqual(inc, direct, places=9)

    def test_real_zero_values_eligible(self):
        # Genuine zero returns are valid observations, not missing data.
        sample = [(1.0, 0.0), (2.0, 0.0), (3.0, 0.0)]
        m, retained = self._build_window(sample, cap=200)
        # y is constant -> variance zero -> rho undefined (matches Pine)
        self.assertIsNone(incremental_rho(m))
        direct, _ = direct_pearson(retained)
        self.assertIsNone(direct)

    def test_fifo_eviction_preserves_parity(self):
        rng = random.Random(99)
        cap = 60
        sample = [(rng.gauss(0, 1), rng.gauss(0, 1)) for _ in range(300)]
        m, retained = self._build_window(sample, cap=cap)
        self.assertLessEqual(len(retained), cap)
        inc = incremental_rho(m)
        direct, _ = direct_pearson(retained)
        self.assertAlmostEqual(inc, direct, places=9)

    def test_rebase_suppresses_drift(self):
        # Long run of push/evict without rebase can accumulate error; rebase
        # from the retained sample restores parity with the direct computation.
        rng = random.Random(1234)
        cap = 120
        sample = [(rng.gauss(0, 1), rng.gauss(0, 1)) for _ in range(5000)]
        m = Moments()
        retained = []
        for i, (x, y) in enumerate(sample):
            m.update(x, y, 1)
            retained.append((x, y))
            if len(retained) > cap:
                ox, oy = retained.pop(0)
                m.update(ox, oy, -1)
            if (i + 1) % REBASE_INTERVAL == 0:
                rebuild_from_sample(m, retained)
        inc_rebased = incremental_rho(m)
        direct, _ = direct_pearson(retained)
        self.assertAlmostEqual(inc_rebased, direct, places=10)

    def test_correlation_edge_cases(self):
        # Perfect positive / negative correlation and near-collinear windows.
        for slope in (1.0, -1.0, 2.5, -0.5):
            sample = [(i * slope, i) for i in range(1, 51)]
            m, retained = self._build_window(sample, cap=200)
            inc = incremental_rho(m)
            direct, _ = direct_pearson(retained)
            self.assertAlmostEqual(inc, direct, places=9)
            self.assertAlmostEqual(abs(inc), 1.0, places=6)

    def test_constant_x_undefined(self):
        # Zero variance in x -> rho undefined (Pine floors variance at 1e-10).
        sample = [(2.0, i * 1.0) for i in range(30)]
        m, _ = self._build_window(sample, cap=200)
        self.assertIsNone(incremental_rho(m))

    def test_split_window_half_parity(self):
        # Coupling split-window: two disjoint halves each match direct Pearson.
        rng = random.Random(555)
        n = 120
        sample = [(rng.gauss(0, 1), rng.gauss(0, 1)) for _ in range(n)]
        half = n // 2
        for seg in (sample[:half], sample[half:2 * half]):
            m, retained = self._build_window(seg, cap=500)
            inc = incremental_rho(m)
            direct, _ = direct_pearson(retained)
            self.assertAlmostEqual(inc, direct, places=9)


if __name__ == "__main__":
    unittest.main(verbosity=2)
