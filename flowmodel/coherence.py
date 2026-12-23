"""Coherence dynamics, bistability and the 50-minute lesson of Figure 4.

    dC/dt = gamma (C* - C) + alpha C (1 - C)(C - theta)

Time is in minutes in the lesson simulation, so gamma and alpha are per minute.
"""

import math
from dataclasses import dataclass

from .relations import target_coherence


@dataclass(frozen=True)
class CoherenceParams:
    gamma: float = 0.25
    alpha: float = 2.0
    theta: float = 0.5


@dataclass(frozen=True)
class Review:
    """A review that replaces the lesson's mismatch from start to end (minutes)."""

    start: float
    end: float
    mismatch: float


@dataclass(frozen=True)
class Lesson:
    """The lesson of Figure 4.

    The paper states all values except `easy` and `c0`, which were recovered
    from the plotted points of Figure 4.
    """

    duration: float = 50.0
    difficult_start: float = 8.0
    difficult_end: float = 16.0
    easy: float = 0.15
    difficult: float = 0.8
    after: float = 0.55
    c0: float = 0.85

    def mismatch(self, t, review=None):
        if review and review.start <= t < review.end:
            return review.mismatch
        if t < self.difficult_start:
            return self.easy
        if t < self.difficult_end:
            return self.difficult
        return self.after


# Recovered from Figure 4. The long review's 0.1 is stated in the paper.
SHORT_REVIEW_MISMATCH = 0.3
SCENARIOS = {
    "Good fit": (Lesson(difficult=0.15, after=0.15), None),
    "No review": (Lesson(), None),
    "Early short review": (Lesson(), Review(11, 14, SHORT_REVIEW_MISMATCH)),
    "Late short review": (Lesson(), Review(25, 28, SHORT_REVIEW_MISMATCH)),
    "Late long review": (Lesson(), Review(25, 37, 0.1)),
}


def dcdt(c, mismatch, p=CoherenceParams()):
    return p.gamma * (target_coherence(mismatch) - c) + p.alpha * c * (1 - c) * (
        c - p.theta
    )


def potential(c, mismatch, p=CoherenceParams()):
    """Landau-type potential Phi(C), with dC/dt = -dPhi/dC."""
    well = c**4 / 4 - (1 + p.theta) * c**3 / 3 + p.theta * c**2 / 2
    return p.alpha * well + p.gamma / 2 * (c - target_coherence(mismatch)) ** 2


def simulate(lesson=Lesson(), review=None, params=CoherenceParams(), steps_per_min=10):
    """Integrate with forward Euler; return (times, coherence).

    The value listed at time t is the state after the step that begins at t.
    This convention, with 0.1-minute steps, is what matches Figure 4.
    """
    times, values = [], []
    c = lesson.c0
    for i in range(round(lesson.duration * steps_per_min) + 1):
        t = i / steps_per_min
        c += dcdt(c, lesson.mismatch(t, review), params) / steps_per_min
        c = min(1.0, max(0.0, c))
        times.append(t)
        values.append(c)
    return times, values


def fixed_points(mismatch, p=CoherenceParams(), n=4001):
    """Return [(C, is_stable), ...] on [0, 1], found by sign changes of dC/dt."""
    found = []
    grid = [i / (n - 1) for i in range(n)]
    for lo, hi in zip(grid, grid[1:]):
        f_lo, f_hi = dcdt(lo, mismatch, p), dcdt(hi, mismatch, p)
        if f_lo == 0:
            slope = dcdt(lo + 1e-7, mismatch, p) - dcdt(lo - 1e-7, mismatch, p)
            found.append((lo, slope < 0))
        elif f_lo * f_hi < 0:
            falling = f_lo > 0
            for _ in range(60):
                mid = (lo + hi) / 2
                if (dcdt(mid, mismatch, p) > 0) == falling:
                    lo = mid
                else:
                    hi = mid
            found.append(((lo + hi) / 2, falling))
    if dcdt(1.0, mismatch, p) == 0:
        found.append((1.0, dcdt(1.0 - 1e-7, mismatch, p) > 0))
    return found


def bistable_range(p=CoherenceParams()):
    """Mismatch interval with two stable states, or None if there is none.

    The folds are where dC/dt = 0 and its derivative in C is 0.
    """
    # d/dC [C(1-C)(C-theta)] = -3C^2 + 2(1+theta)C - theta = gamma/alpha
    disc = (1 + p.theta) ** 2 - 3 * (p.theta + p.gamma / p.alpha)
    if disc <= 0:
        return None
    folds = []
    for sign in (1, -1):
        c = ((1 + p.theta) + sign * math.sqrt(disc)) / 3
        c_star = c - p.alpha / p.gamma * c * (1 - c) * (c - p.theta)
        folds.append(1 - c_star)
    low, high = max(0.0, min(folds)), min(1.0, max(folds))
    return (low, high) if low < high else None


def minimum_review(start, mismatch, lesson=Lesson(), params=CoherenceParams()):
    """Shortest review (whole minutes) from `start` that ends the lesson with
    C above theta, or None if none that fits in the lesson does.

    A review running to the bell does not count: at least 10 minutes of ordinary
    lesson must follow, so that the recovery is seen to hold. Uses 0.01-minute
    steps: with Figure 4's 0.1, the answer can be a minute too long.
    """
    for minutes in range(0, int(lesson.duration - start - 10) + 1):
        review = Review(start, start + minutes, mismatch) if minutes else None
        if simulate(lesson, review, params, steps_per_min=100)[1][-1] > params.theta:
            return minutes
    return None
