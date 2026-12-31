"""Checks the code against numbers printed or plotted in the paper."""

import io
import statistics
import tempfile
import unittest
from contextlib import redirect_stdout
from pathlib import Path
from unittest import mock

from flowmodel import calibration as cal
from flowmodel import classroom as room
from flowmodel import coherence as co
from flowmodel import relations as rel
from flowmodel import schoolday as day

# Points read by eye from Figure 4: {minute: coherence}.
FIGURE_4 = {
    "Good fit": {0: 0.86, 2: 0.95, 4: 0.97, 20: 0.97, 50: 0.97},
    "No review": {8: 0.95, 10: 0.79, 12: 0.70, 14: 0.61, 16: 0.49, 20: 0.40,
                  24: 0.23, 26: 0.17, 32: 0.12, 50: 0.12},
    "Early short review": {10: 0.79, 12: 0.83, 14: 0.89, 16: 0.77, 18: 0.80, 50: 0.82},
    "Late short review": {26: 0.23, 28: 0.26, 30: 0.18, 32: 0.14, 50: 0.12},
    "Late long review": {26: 0.28, 28: 0.41, 30: 0.62, 32: 0.87, 34: 0.96,
                         36: 0.98, 38: 0.90, 40: 0.85, 50: 0.83},
}


class Figure4(unittest.TestCase):
    def test_matches_plotted_points(self):
        for name, points in FIGURE_4.items():
            values = co.simulate(*co.SCENARIOS[name])[1]
            for minute, expected in points.items():
                with self.subTest(scenario=name, minute=minute):
                    self.assertAlmostEqual(values[minute * 10], expected, delta=0.015)

    def test_outcomes_do_not_depend_on_step_size(self):
        for name, (lesson, review) in co.SCENARIOS.items():
            coarse = co.simulate(lesson, review)[1][-1]
            fine = co.simulate(lesson, review, steps_per_min=200)[1][-1]
            with self.subTest(scenario=name):
                self.assertAlmostEqual(coarse, fine, delta=0.01)


class Dynamics(unittest.TestCase):
    def test_flow_is_minus_gradient_of_potential(self):
        h = 1e-5
        for m in (0.1, 0.55, 0.8):
            for c in (0.1, 0.4, 0.5, 0.9):
                slope = (co.potential(c + h, m) - co.potential(c - h, m)) / (2 * h)
                self.assertAlmostEqual(co.dcdt(c, m), -slope, places=7)

    def test_ordinary_content_is_bistable(self):
        self.assertEqual([s for _, s in co.fixed_points(0.55)], [True, False, True])
        for m in (0.1, 0.8):
            self.assertEqual([s for _, s in co.fixed_points(m)], [True])

    def test_bistable_range_agrees_with_fixed_points(self):
        low, high = co.bistable_range()
        self.assertTrue(low < 0.55 < high)
        for m, count in ((low - 0.01, 1), (low + 0.01, 3), (high - 0.01, 3), (high + 0.01, 1)):
            self.assertEqual(len(co.fixed_points(m)), count)

    def test_no_bistability_without_feedback(self):
        self.assertIsNone(co.bistable_range(co.CoherenceParams(alpha=0.5)))


class SchoolDay(unittest.TestCase):
    def test_fitted_parameters_give_figure_labels(self):
        self.assertAlmostEqual(day.simulate_day(True, day.FITTED)[0][-1], 24.7, delta=0.05)
        self.assertAlmostEqual(day.simulate_day(False, day.FITTED)[0][-1], 1.6, delta=0.05)

    def test_fitted_parameters_round_to_printed_ones(self):
        self.assertEqual(round(day.FITTED.base, 2), day.PRINTED.base)
        self.assertEqual(round(day.FITTED.slope, 2), day.PRINTED.slope)

    def test_focus_is_lost_when_the_paper_says(self):
        self.assertEqual(day.focus_lost_at(day.simulate_day(False)[1]), 13)
        self.assertEqual(day.focus_lost_at(day.simulate_day(True, day.FITTED)[1]), 215)


class Calibration(unittest.TestCase):
    def test_commute(self):
        self.assertAlmostEqual(cal.crowding_multiplier(4), 1.48, delta=0.005)
        self.assertEqual(round(30 * cal.crowding_multiplier(4)), 44)
        self.assertEqual(round(30 * cal.crowding_multiplier(4, s=1.3)), 49)

    def test_relative_scale_keeps_the_original_calibration(self):
        for s in (0.3, 1.0, 1.3, 2.1):
            for rho in (0, 1, 2.5, 4):
                original = 1 + 0.119 * s * rho  # as first posted: k = 0.119, b = 1
                self.assertAlmostEqual(cal.crowding_multiplier(rho, s), original)
                self.assertLessEqual(rel.mismatch_floor(s, rho), 1)

    def test_dynamics_give_two_multipliers_at_four_per_square_metre(self):
        stable = [c for c, ok in co.fixed_points(rel.mismatch_floor(1, 4)) if ok]
        rates = [rel.subjective_time_rate(rel.prediction_error(c)) for c in stable]
        self.assertEqual([round(r, 2) for r in rates], [1.84, 1.14])

    def test_dilation_is_at_most_double(self):
        self.assertEqual(cal.crowding_multiplier(100), 2)

    def test_literature_ranges(self):
        self.assertEqual(round(cal.sensitivity_from_multiplier(1.15, 4), 1), 0.3)
        self.assertEqual(round(cal.sensitivity_from_multiplier(2.0, 4), 1), 2.1)
        self.assertEqual(round(cal.learning_rate(), 2), 0.46)
        self.assertEqual(round(cal.daytime_sleep_ratio(4), 2), 0.45)
        self.assertEqual(round(cal.daytime_sleep_ratio(1), 2), 0.83)


class Relations(unittest.TestCase):
    def test_boredom_and_overload_are_symmetric(self):
        self.assertAlmostEqual(rel.rate_mismatch(5, 10), rel.rate_mismatch(15, 10))

    def test_learning_fades_to_floor(self):
        self.assertAlmostEqual(rel.mismatch_after(5, 1.0), 0.1, places=2)
        self.assertAlmostEqual(rel.mismatch_after(1000, 1.0, floor=0.3), 0.3)

    def test_attention(self):
        even = rel.attention_shares([0.2, 0.9], beta=0)
        self.assertEqual(even, [0.5, 0.5])
        sharp = rel.attention_shares([0.2, 0.9], beta=5000)
        self.assertAlmostEqual(sharp[1], 1.0)

    def test_load_falls_only_in_recovery(self):
        kw = dict(pe_eff=0.5, a_fit=0.5, kappa=10, r=1, r_sleep=8)
        self.assertGreater(rel.load_rate("depleting", **kw), 0)
        self.assertEqual(rel.load_rate("ordinary", **kw), 0)
        self.assertLess(rel.load_rate("recovery", **kw), 0)

    # Expected values below are worked out by hand from the paper's formulas.

    def test_relation_1_and_target_coherence(self):
        self.assertAlmostEqual(rel.prediction_error(0.7), 0.3)
        self.assertAlmostEqual(rel.target_coherence(0.55), 0.45)
        self.assertEqual(rel.target_coherence(4), 0)  # C is defined on 0-1

    def test_relation_2_floor(self):
        self.assertAlmostEqual(rel.mismatch_floor(s=1.5, rho=4, b=0.1), 0.6)
        self.assertEqual(rel.mismatch_floor(s=1, rho=50), 1)  # saturates

    def test_relation_3_attention_lowers_error(self):
        self.assertAlmostEqual(rel.effective_prediction_error(0.8, 0.25), 0.6)

    def test_relation_4_both_sources_of_dilation(self):
        rate = rel.subjective_time_rate(
            0.6, pe_base=0.1, a_time=0.5, a_base=0.3, k=0.2, k_a=0.4)
        self.assertAlmostEqual(rate, 1.18)
        self.assertLess(rel.subjective_time_rate(0.0, pe_base=0.2), 1)  # flow

    def test_relation_5_power(self):
        self.assertAlmostEqual(rel.power_expenditure(0.5, e0=80, kappa=10), 85)

    def test_relation_6_values(self):
        kw = dict(pe_eff=0.5, a_fit=0.4, kappa=10, r=2, r_sleep=8)
        self.assertAlmostEqual(rel.load_rate("depleting", **kw), 4.2)
        self.assertAlmostEqual(rel.load_rate("recovery", **kw), -8.8)
        with self.assertRaises(ValueError):
            rel.load_rate("asleep")

    def test_relation_7_sleep_recovery(self):
        self.assertAlmostEqual(rel.sleep_recovery(20, 0.5, 0.8), 8)

    def test_relation_8_three_layers(self):
        self.assertAlmostEqual(rel.total_prediction_error(0.1, 0.2, 0.4), 0.7)

    def test_relation_9_fit_falls_with_load(self):
        self.assertAlmostEqual(rel.effective_fit(0.8, load=25, load_max=100), 0.6)
        self.assertEqual(rel.effective_fit(0.8, load=100, load_max=100), 0)

    def test_relation_11_entropy(self):
        self.assertAlmostEqual(rel.available_resources(1000, s_int=2), 380)
        self.assertAlmostEqual(rel.internal_entropy_rate(sigma=0.3, phi_rec=0.5), -0.2)

    def test_relation_12_sensory_channels(self):
        s = {"sound": 1.0, "touch": 2.0}
        self.assertAlmostEqual(
            rel.spatial_prediction_error(s, {"sound": 0.1, "touch": 0.3}), 0.7)
        with self.assertRaises(ValueError):
            rel.spatial_prediction_error(s, {"sound": 0.1})

    def test_relation_13_reward(self):
        self.assertAlmostEqual(rel.task_fit(0.2, reward=0.5, expectation=-0.1), 0.6)

    def test_relation_14_sleep_needed(self):
        self.assertAlmostEqual(rel.sleep_needed(0.5, t_awake=16, recovery=2), 4)

    def test_free_energy_and_work(self):
        delta_g = rel.gibbs_change(delta_h=-20, delta_s=0.1, temperature=300)
        self.assertAlmostEqual(delta_g, -50)
        self.assertAlmostEqual(rel.effective_work(0.6, delta_g), 30)


class MinimumReview(unittest.TestCase):
    """The review lengths quoted in the README."""

    def test_late_review_lengths(self):
        self.assertEqual(co.minimum_review(25, 0.1), 5)
        self.assertEqual(co.minimum_review(25, 0.3), 14)

    def test_lengths_hold_in_direct_fine_step_simulations(self):
        for mismatch, minutes in ((0.1, 5), (0.3, 14)):
            for length, recovers in ((minutes, True), (minutes - 1, False)):
                review = co.Review(25, 25 + length, mismatch)
                final = co.simulate(co.Lesson(), review, steps_per_min=200)[1][-1]
                with self.subTest(mismatch=mismatch, length=length):
                    self.assertEqual(final > 0.5, recovers)

    def test_none_when_no_review_is_enough(self):
        self.assertIsNone(co.minimum_review(25, 0.8))


class Classroom(unittest.TestCase):
    def finals(self, name, sd):
        return [room.final_coherence(s, name) for s in room.class_sensitivities(200, sd=sd)]

    def test_average_student_is_figure_4(self):
        for name in room.CLASS_SCENARIOS:
            expected = co.simulate(*co.SCENARIOS[name])[1][-1]
            self.assertEqual(room.final_coherence(1.0, name), expected)

    def test_sensitivities(self):
        s = room.class_sensitivities(1000, sd=0.2)
        self.assertAlmostEqual(statistics.mean(s), 1.0, places=3)
        self.assertAlmostEqual(statistics.pstdev(s), 0.2, places=2)
        wide = room.class_sensitivities(1000, sd=2)
        self.assertEqual((min(wide), max(wide)), (0.3, 2.1))

    def test_conclusions_hold_for_every_assumed_spread(self):
        for sd in (0.1, 0.2, 0.3):
            with self.subTest(sd=sd):
                finals = {n: self.finals(n, sd) for n in room.CLASS_SCENARIOS}
                share = {n: room.share_keeping_up(v) for n, v in finals.items()}
                self.assertFalse([c for c in finals["No review"] if 0.3 < c < 0.7])
                self.assertGreater(share["Early short review"], share["Late short review"] + 0.1)
                self.assertLess(share["Late short review"] - share["No review"], 0.05)
                self.assertGreater(share["Late long review"], share["Early short review"])

    def test_critical_sensitivities_quoted_in_readme(self):
        expected = {"No review": 0.98, "Early short review": 1.16,
                    "Late short review": 0.99, "Late long review": 1.31}
        for name, s in expected.items():
            with self.subTest(scenario=name):
                self.assertAlmostEqual(room.critical_sensitivity(name), s, delta=0.005)


class Reproduce(unittest.TestCase):
    def test_script_writes_every_file(self):
        import reproduce

        expected = {
            "figures/figure_4_hysteresis.png", "figures/bifurcation.png",
            "figures/figure_S1_school_day.png", "figures/figure_S2_first_lesson.png",
            "figures/classroom.png", "data/classroom.csv",
            "data/figure_4.csv", "data/figure_S1.csv",
        }
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            with mock.patch.object(reproduce, "ROOT", root), redirect_stdout(io.StringIO()):
                reproduce.main()
            written = {p.relative_to(root).as_posix() for p in root.rglob("*.*")}
            self.assertEqual(written, expected)
            for name in ("figure_4.csv", "figure_S1.csv", "classroom.csv"):
                committed = Path(reproduce.__file__).parent / "data" / name
                self.assertEqual((root / "data" / name).read_text(), committed.read_text())

if __name__ == "__main__":
    unittest.main()
