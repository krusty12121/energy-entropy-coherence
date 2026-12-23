"""The lesson of Figure 4 for a whole class that differs in sensitivity s.

An extension of the paper: only s varies between students, and it multiplies
every mismatch in the lesson. The mean of 1.0 and the 0.3-2.1 limits come from
the paper; the normal shape and the standard deviation are assumptions.
"""

from dataclasses import replace
from statistics import NormalDist

from .coherence import SCENARIOS, CoherenceParams, simulate

S_MIN, S_MAX = 0.3, 2.1
CLASS_SCENARIOS = [name for name in SCENARIOS if name != "Good fit"]


def class_sensitivities(n=1000, mean=1.0, sd=0.2):
    """n evenly spaced quantiles of a normal distribution, limited to 0.3-2.1.

    Quantiles instead of random draws, so results need no random seed.
    """
    dist = NormalDist(mean, sd)
    return [min(S_MAX, max(S_MIN, dist.inv_cdf((i + 0.5) / n))) for i in range(n)]


def final_coherence(s, scenario, steps_per_min=10):
    """Coherence at the end of the lesson for a student with sensitivity s."""
    lesson, review = SCENARIOS[scenario]
    lesson = replace(
        lesson, easy=s * lesson.easy, difficult=s * lesson.difficult, after=s * lesson.after
    )
    if review:
        review = replace(review, mismatch=s * review.mismatch)
    return simulate(lesson, review, steps_per_min=steps_per_min)[1][-1]


def share_keeping_up(finals, theta=CoherenceParams().theta):
    """Fraction of students who end the lesson above the threshold."""
    return sum(c > theta for c in finals) / len(finals)


def critical_sensitivity(scenario, steps_per_min=100):
    """Largest s that still ends the lesson above the threshold."""
    low, high = S_MIN, S_MAX
    while high - low > 1e-3:
        mid = (low + high) / 2
        if final_coherence(mid, scenario, steps_per_min) > CoherenceParams().theta:
            low = mid
        else:
            high = mid
    return low
