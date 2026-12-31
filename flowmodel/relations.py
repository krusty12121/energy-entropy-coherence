"""The fourteen relations of the formal model, as plain functions.

Numbers in the docstrings are the relation numbers used in the paper.
Parameters without a literature value (kappa, r, R_max, beta, L_max, ...) have
no default here on purpose: the paper lists them as assumed or unmeasured.
"""

import math

# Crowding data fix only the product k * b = 0.119 per (person/m^2). Prediction
# error is a relative value on 0-1, so the product is split by convention: k = 1
# means that full prediction error doubles subjective time. The paper as
# first posted used k = 0.119 and b = 1, with PE proportional to mismatch; the
# multipliers are the same.
K_DILATION = 1.0  # k: dilation at full prediction error (PE = 1)
B_CROWDING = 0.119  # b: relative mismatch per (person/m^2)
LEARNING_RATE = 0.46  # lambda: per exposure
DAYTIME_SLEEP_EFFICIENCY = 0.65  # eta: daytime relative to night-time recovery
BODY_TEMPERATURE = 310.0  # T, in kelvin


def _clip01(x):
    return min(1.0, max(0.0, x))


# --- Inputs: mismatch between internal and external information rates ---------


def rate_mismatch(i_ext, i_int, s=1.0):
    """mismatch = s * |I_ext - I_int| / I_int (dimensionless, not clipped)."""
    if i_int <= 0:
        raise ValueError("i_int must be positive")
    return s * abs(i_ext - i_int) / i_int


def target_coherence(mismatch):
    """C* = 1 - mismatch, clipped to the range 0-1 on which C is defined."""
    return _clip01(1.0 - mismatch)


# --- The fourteen relations ---------------------------------------------------


def prediction_error(c):
    """1. PE = 1 - C."""
    return 1.0 - c


def mismatch_floor(s, rho, b=B_CROWDING):
    """2. Irreducible floor: s * b * rho, saturating at 1 (complete mismatch)."""
    return _clip01(s * b * rho)


def mismatch_after(exposures, initial, floor=0.0, lam=LEARNING_RATE):
    """2. Closed-form solution of d(mismatch)/dt = -lambda (mismatch - floor)."""
    return floor + (initial - floor) * math.exp(-lam * exposures)


def effective_prediction_error(pe, a_fit):
    """3. PE_eff = PE * (1 - A_fit)."""
    return pe * (1.0 - a_fit)


def subjective_time_rate(
    pe_eff, pe_base=0.0, a_time=0.0, a_base=0.0, k=K_DILATION, k_a=0.0
):
    """4. dT_subj/dt = 1 + k (PE_eff - PE_base) + k_A (A_time - A_base)."""
    return 1.0 + k * (pe_eff - pe_base) + k_a * (a_time - a_base)


def power_expenditure(pe_eff, e0, kappa):
    """5. E = E_0 + kappa * PE_eff, in watts."""
    return e0 + kappa * pe_eff


def load_rate(state, pe_eff=0.0, a_fit=0.0, kappa=0.0, r=0.0, r_sleep=0.0):
    """6. dL/dt in watts, for state 'depleting', 'ordinary' or 'recovery'."""
    if state == "depleting":
        return kappa * pe_eff - r * a_fit
    if state == "ordinary":
        return 0.0
    if state == "recovery":
        return -r_sleep - r * a_fit
    raise ValueError(f"unknown load state: {state!r}")


def sleep_recovery(r_max, eta_space=1.0, eta_clock=1.0):
    """7. R_sleep = R_max * eta_space * eta_clock."""
    return r_max * eta_space * eta_clock


def total_prediction_error(task, space, phys):
    """8. Sum of the task, spatial and physiological layers."""
    return task + space + phys


def effective_fit(f0, load, load_max):
    """9. F_eff = F_0 * (1 - L / L_max)."""
    return f0 * (1.0 - load / load_max)


def attention_shares(fits, beta):
    """10. Boltzmann allocation: A_i = exp(beta F_i) / sum_j exp(beta F_j)."""
    top = max(beta * f for f in fits)
    weights = [math.exp(beta * f - top) for f in fits]
    total = sum(weights)
    return [w / total for w in weights]


def available_resources(w_total, s_int, temperature=BODY_TEMPERATURE):
    """11. W_avail = W_total - T * S_int."""
    return w_total - temperature * s_int


def internal_entropy_rate(sigma, phi_rec):
    """11. dS_int/dt = sigma(PE) - Phi_rec."""
    return sigma - phi_rec


def spatial_prediction_error(sensitivities, entropies):
    """12. PE_space = sum_c s_c * H_c, over matching channel names."""
    if sensitivities.keys() != entropies.keys():
        raise ValueError("sensitivities and entropies must cover the same channels")
    return sum(sensitivities[c] * entropies[c] for c in sensitivities)


def task_fit(intrinsic, reward=0.0, expectation=0.0):
    """13. F_task = F_intr + F_reward + F_expect."""
    return intrinsic + reward + expectation


def sleep_needed(pe_space, t_awake, recovery, scale=1.0):
    """14. T_sleep = scale * PE_space * T_awake / R (the paper gives only '~')."""
    return scale * pe_space * t_awake / recovery


# --- Free energy and effective work -------------------------------------------


def gibbs_change(delta_h, delta_s, temperature=BODY_TEMPERATURE):
    """Delta G = Delta H - T Delta S."""
    return delta_h - temperature * delta_s


def effective_work(c, delta_g):
    """W_eff = C * (-Delta G)."""
    return c * -delta_g
