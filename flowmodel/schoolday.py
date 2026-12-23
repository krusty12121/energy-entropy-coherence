"""Early simplified simulation: the 6-hour school day (Figures S1 and S2).

This is the supplementary model (attention = 1.1 - PE), not the formal
coherence dynamics.
"""

from dataclasses import dataclass

LESSON_MIN = 50
CYCLE_MIN = 60
FOCUS_THRESHOLD = 0.5


@dataclass(frozen=True)
class DayParams:
    """Expenditure = base + slope * PE, in % of resources per minute."""

    base: float
    slope: float
    recovery: float = 0.15


# As printed in the paper.
PRINTED = DayParams(base=0.26, slope=0.12)
# Solved from the end values labelled in Figure S1 (24.7% and 1.6%). They round
# to the printed values, but they are a reconstruction, not the author's numbers.
FITTED = DayParams(base=0.2634, slope=0.1176)


def lesson_pe(minute, good_fit):
    """Prediction error at a given minute of a lesson."""
    if good_fit:
        return 0.15
    if minute < 10:
        return 0.25
    return min(1.0, 0.25 + 0.15 * (minute - 10))


def simulate_day(good_fit, params=PRINTED, hours=6):
    """Return (resources, concentration).

    resources[t] is the % left at minute t (0 .. 60*hours). concentration[t] is
    resources * attention during lessons and None during breaks.
    """
    resources, concentration = [100.0], []
    for t in range(hours * CYCLE_MIN):
        left = resources[-1]
        minute = t % CYCLE_MIN
        if minute < LESSON_MIN:
            pe = lesson_pe(minute, good_fit)
            concentration.append(left / 100 * (1.1 - pe))
            left -= params.base + params.slope * pe
        else:
            concentration.append(None)
            left += params.recovery
        resources.append(min(100.0, max(0.0, left)))
    return resources, concentration


def focus_lost_at(concentration, threshold=FOCUS_THRESHOLD):
    """First minute at which effective concentration is below the threshold."""
    for t, value in enumerate(concentration):
        if value is not None and value < threshold:
            return t
    return None
