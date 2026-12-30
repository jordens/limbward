"""Piecewise linear occultation geometry on a local clock. Only NumPy is required."""

from dataclasses import dataclass
from functools import cached_property
from itertools import pairwise

import numpy as np

# Deterministic allowances in metres on the adopted terrain.
RAY_ALLOWANCE = 0.02
SKYLINE_TOLERANCE = 0.03
INTERPOLATION_TOLERANCE = 0.05


def refine(time, value, depth, rate, evaluate, *, limit=32768):
    """Bisect wherever a clearance changing at most rate m/s can cross zero.

    The skyline search underestimates height by at most SKYLINE_TOLERANCE.
    Bound cost on long near-tangencies and return the unresolved duration.
    """
    violation = np.zeros(len(time) - 1, dtype=bool)
    while True:
        width = np.diff(time)
        reach = rate * width / 2
        mean = (value[:-1] + value[1:]) / 2
        possible = (mean <= reach + SKYLINE_TOLERANCE) & (mean >= -reach)
        # A sampled change larger than the motion envelope plus the
        # one-sided search tolerance invalidates exclusion on this interval.
        violation |= abs(np.diff(value)) > 2 * reach + SKYLINE_TOLERANCE
        pending = (possible | violation) & (reach > INTERPOLATION_TOLERANCE)
        i = np.flatnonzero(pending)
        if not i.size or i.size > limit:
            break
        limit -= i.size
        mid = time[i] + width[i] / 2
        heights, depths = evaluate(mid)
        time = np.insert(time, i + 1, mid)
        value = np.insert(value, i + 1, heights)
        depth = np.insert(depth, i + 1, depths)
        # Both halves inherit the contradiction even if each change alone
        # fits within a fresh skyline tolerance.
        violation = np.insert(violation, i, violation[i])
    unresolved = float(width[violation | pending].sum())
    curve = Clearance(time, value)
    # A long grazing segment may exhaust the search. Still polish the
    # identified crossings, without claiming coverage between them.
    for _ in range(3):
        roots = curve.endpoints[curve.contacts]
        if not roots.size:
            break
        residual, depths = evaluate(roots)
        bad = abs(residual) > INTERPOLATION_TOLERANCE
        if not bad.any():
            break
        j = time.searchsorted(roots[bad])
        time = np.insert(time, j, roots[bad])
        value = np.insert(value, j, residual[bad])
        depth = np.insert(depth, j, depths[bad])
        curve = Clearance(time, value)
    return curve, depth, unresolved


@dataclass(frozen=True)
class Clearance:
    """Ray minus skyline (m) at strictly increasing times (s). Negative is hidden."""

    time: np.ndarray
    value: np.ndarray

    def __post_init__(self):
        # Cached crossings and derivatives must describe the same samples.
        for field in ("time", "value"):
            samples = np.array(getattr(self, field), dtype=float)
            samples.flags.writeable = False
            object.__setattr__(self, field, samples)
        if (
            self.time.ndim != 1
            or self.value.shape != self.time.shape
            or self.time.size < 2
            or not np.all(np.diff(self.time) > 0)
            or not np.isfinite(self.time).all()
            or not np.isfinite(self.value).all()
        ):
            raise ValueError("use finite clearance samples at increasing times")

    @cached_property
    def dark(self):
        """D/R pairs including clipped ends. A single zero between negatives is a touch."""
        t, c = self.time, self.value
        hidden = c < 0
        edges = [t[0]] if hidden[0] else []
        for i in np.flatnonzero(hidden[1:] != hidden[:-1]):
            # Preserve exact knots so adjacent segments share the very same endpoint.
            if c[i] == 0:
                root = t[i]
            elif c[i + 1] == 0:
                root = t[i + 1]
            else:
                root = t[i] + (t[i + 1] - t[i]) * c[i] / (c[i] - c[i + 1])
            if edges and root == edges[-1]:
                edges.pop()
            else:
                edges.append(root)
        if hidden[-1]:
            edges.append(t[-1])
        return tuple(zip(edges[::2], edges[1::2], strict=True))

    @property
    def clipped(self):
        """Whether the first and last endpoints represent window limits."""
        return bool(self.value[0] < 0), bool(self.value[-1] < 0)

    @cached_property
    def endpoints(self):
        """Flattened coverage boundaries. Even indices are D, odd R, unless clipped."""
        roots = np.ravel(self.dark)
        roots.flags.writeable = False
        return roots

    @property
    def contacts(self):
        """Indices of actual D/R contacts in the original endpoint order."""
        left, right = self.clipped
        return range(int(left), self.endpoints.size - int(right))

    @cached_property
    def extrema(self):
        """Sample indices of deepest dips and brightest enclosed gaps, earliest on ties."""

        def peak(start, end, select):
            left = self.time.searchsorted(start)
            right = self.time.searchsorted(end, side="right")
            return left + select(self.value[left:right])

        return (
            np.array([peak(a, b, np.argmin) for a, b in self.dark], dtype=int),
            np.array(
                [peak(b, c, np.argmax) for (_, b), (c, _) in pairwise(self.dark)],
                dtype=int,
            ),
        )

    @cached_property
    def rates(self):
        """Clearance derivatives (m/s) by endpoint. No two-sided rate at a corner."""

        def rate(root):
            t, c = self.time, self.value
            i = t.searchsorted(root)
            if root <= t[0] or root >= t[-1]:
                return None
            slope = (c[i] - c[i - 1]) / (t[i] - t[i - 1])
            if t[i] == root:
                right = (c[i + 1] - c[i]) / (t[i + 1] - t[i])
                if not np.isclose(slope, right, atol=0, rtol=1e-10):
                    return None
            return float(slope) if slope else None

        return tuple(rate(root) for root in self.endpoints)

    def linear_crossing(self, index, span):
        """Require one crossing and both flanks within 25% of the linear prediction."""
        rate = self.rates[index]
        roots = self.endpoints
        root = roots[index]
        left, right = root - span, root + span
        if (
            rate is None
            or left < self.time[0]
            or right > self.time[-1]
            or (index and left <= roots[index - 1])
            or (index + 1 < len(roots) and right >= roots[index + 1])
        ):
            return False
        # A ridge between the two outer samples can reverse the crossing.
        # On each linear segment the bounds need checking only at its ends.
        start, stop = self.time.searchsorted([left, right])
        knots = np.r_[left, self.time[start:stop], right]
        expected = rate * (knots - root)
        actual = np.interp(knots, self.time, self.value)
        return np.all(np.diff(actual) * rate >= 0) and np.all(
            abs(actual - expected) <= 0.25 * abs(expected)
        )

    def timing_scale(self, index, height):
        """Largest timing shift (s) for ±height (m) along the two monotone flanks."""
        time, clearance = self.time, self.value
        root = self.endpoints[index]
        shifts = []
        for direction in (-1, 1):
            i = (
                np.searchsorted(time, root, side="left") - 1
                if direction < 0
                else np.searchsorted(time, root, side="right")
            )
            sign = -direction if index % 2 == 0 else direction
            previous_time, previous_height = root, 0.0
            while 0 <= i < len(time):
                level = sign * clearance[i]
                if level < previous_height:
                    return "turn"
                if level >= height:
                    crossing = np.interp(
                        height, [previous_height, level], [previous_time, time[i]]
                    )
                    shifts.append(abs(crossing - root))
                    break
                previous_time, previous_height = time[i], level
                i += direction
        # A known turn on either flank takes precedence over missing coverage.
        return max(shifts) if len(shifts) == 2 else "window"

    def compare_sampling(self, grid):
        """Seconds of opposing visibility on two grids spanning the same window."""
        indices = self.time.searchsorted(grid)
        if (
            grid[0] != self.time[0]
            or grid[-1] != self.time[-1]
            or not np.array_equal(self.time[indices], grid)
        ):
            raise ValueError("Compare a subset spanning the same time window.")
        coarse = Clearance(grid, self.value[indices])
        # A boundary in just one solution toggles disagreement. Simultaneous
        # transitions leave it unchanged, including at the two clipping limits.
        edges = np.setxor1d(self.endpoints, coarse.endpoints, assume_unique=True)
        durations = edges[1::2] - edges[::2]
        shift = None
        if self.contacts and len(self.dark) == len(coarse.dark):
            delta = self.endpoints[self.contacts] - coarse.endpoints[coarse.contacts]
            shift = float(np.max(abs(delta)))
        return {
            "step": coarse.time[1] - coarse.time[0],
            "disagreement": durations.sum(),
            "longest": durations.max(initial=0.0),
            "max_contact_shift": shift,
        }
