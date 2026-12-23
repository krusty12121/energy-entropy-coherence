"""Back-of-envelope calibrations from "Parameters and calibration"."""

import math

from .relations import B_CROWDING, K_DILATION, mismatch_floor, subjective_time_rate


def crowding_multiplier(rho, s=1.0, k=K_DILATION, b=B_CROWDING):
    """Steady-state rate of subjective time, 1 + k * min(1, s*b*rho).

    As in the paper's calibration, prediction error is set equal to mismatch.
    The coherence dynamics add positive feedback, which this leaves out.
    """
    return subjective_time_rate(mismatch_floor(s, rho, b), k=k)


def sensitivity_from_multiplier(multiplier, rho, k=K_DILATION, b=B_CROWDING):
    """Invert 1 + k*s*b*rho = multiplier (below saturation)."""
    return (multiplier - 1.0) / (k * b * rho)


def learning_rate(fraction_removed=0.9, exposures=5):
    """lambda such that `fraction_removed` of learnable error is gone."""
    return -math.log(1.0 - fraction_removed) / exposures


def daytime_sleep_ratio(hours_lost, night_hours=7.5, day_eff=0.90, night_eff=0.94):
    """Daytime relative to night-time recovery (duration * sleep efficiency)."""
    return (night_hours - hours_lost) * day_eff / (night_hours * night_eff)
