"""Kiểm tra hạ tầng thí nghiệm bằng N nhỏ; không chạy lưới benchmark."""
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

import numpy as np

from experiments.synthetic_problems import make_problem, validate_problem, soft_threshold
from experiments.benchmark_vi import (parameter_group, solver_arguments, solve,
                                      assert_equivalent, spec_id, write_csv,
                                      development_specs, main_specs)
from experiments.analyze_vi import paired_comparisons, pair_stats


CONFIG = json.loads(Path("configs/stage_03.json").read_text(encoding="utf-8"))


class SyntheticProblemTests(unittest.TestCase):
    def test_reference_and_checks_for_both_families(self):
        for family in ("linear", "l1"):
            for condition in (10, 100):
                p = make_problem(family, 10, condition, 11)
                report = validate_problem(p)
                self.assertLess(report["kkt_residual"], 1e-10)
                self.assertLess(report["reference_residual"], 1e-10)
                self.assertGreater(p.L, 0)

    def test_linear_diagonal_solve_matches_independent_dense_solve(self):
        p = make_problem("linear", 10, 100, 29)
        M, Q = np.diag(p.m), np.diag(p.q)
        np.testing.assert_allclose(p.x_star, np.linalg.solve(M+Q, -p.b), rtol=0, atol=1e-14)
        self.assertTrue(np.all(np.linalg.eigvalsh(M) >= 0))
        self.assertTrue(np.all(np.linalg.eigvalsh(Q) >= 0))
        np.testing.assert_allclose(p.prox(p.x0, .7), np.linalg.solve(np.eye(10)+.7*M, p.x0), rtol=0, atol=1e-14)

    def test_l1_KKT_active_and_zero_coordinates(self):
        p = make_problem("l1", 50, 100, 29)
        gradient = p.t*(p.t*p.x_star-p.z)+2*p.sigma2*p.x_star
        active = p.x_star != 0
        self.assertTrue(np.any(active) and np.any(~active))
        np.testing.assert_allclose(gradient[active], -p.sigma1*np.sign(p.x_star[active]), rtol=0, atol=1e-12)
        self.assertTrue(np.all(np.abs(gradient[~active]) <= p.sigma1))

    def test_l1_gradient_and_objective_gap(self):
        p = make_problem("l1", 10, 10, 11)
        np.testing.assert_allclose(p.B(p.x0), p.t*(p.t*p.x0-p.z)+2*p.sigma2*p.x0, rtol=1e-14)
        self.assertAlmostEqual(p.objective_gap(p.x0), p.objective(p.x0)-p.objective(p.x_star), places=11)
        self.assertAlmostEqual(p.objective_gap(p.x_star), 0)

    def test_reproducible_problem_and_shared_start(self):
        a = make_problem("linear", 10, 10, 11)
        b = make_problem("linear", 10, 10, 11)
        c = make_problem("linear", 10, 10, 29)
        self.assertEqual(a.checksum(), b.checksum())
        self.assertNotEqual(a.checksum(), c.checksum())
        for spec in main_specs(CONFIG):
            _, kw = solver_arguments(a, spec, CONFIG)
            for key in ("x0", "x_minus1", "x1"):
                if key in kw:
                    np.testing.assert_array_equal(kw[key], a.x0)
                    self.assertFalse(np.shares_memory(kw[key], a.x0))

    def test_soft_threshold_exact(self):
        np.testing.assert_array_equal(soft_threshold(np.array([-2., -.5, 0, .5, 2.]), .5), [-1.5, 0, 0, 0, 1.5])


class BenchmarkProtocolTests(unittest.TestCase):
    def test_domain_classification_uses_upper_and_condition(self):
        self.assertEqual(parameter_group(.5, .8, .1, 1, 2)["parameter_group"], "A")
        self.assertEqual(parameter_group(.5, .8, .1, 2, 2)["parameter_group"], "B_exploratory")
        self.assertFalse(parameter_group(.5, .8, .1, 2, 2)["mu_eff_always_below_one"])

    def test_development_and_evaluation_seeds_disjoint(self):
        self.assertFalse(set(CONFIG["development"]["seeds"]) & set(CONFIG["evaluation"]["seeds"]))
        specs = development_specs(CONFIG)
        self.assertEqual(len(specs), 42)
        self.assertEqual({s["c"] for s in specs if s.get("p") == 2}, set(CONFIG["c_grid"]))

    def test_fixed_steps_are_safe_and_reference_is_shared(self):
        p = make_problem("linear", 10, 100, 11)
        for spec in main_specs(CONFIG):
            _, kw = solver_arguments(p, spec, CONFIG)
            self.assertEqual(kw["stopping"].gamma_ref, 1/p.L)
            if spec["algorithm"] in ("FBM", "Tseng"):
                self.assertLess(kw["gamma"]*p.L, 1)

    def test_history_observer_does_not_change_algorithm_or_counts(self):
        p = make_problem("linear", 10, 10, 11)
        spec = dict(algorithm="IRFBSM_relaxed_mu", gamma_multiplier=1., c=.5, p=2.)
        traced, samples = solve(p, spec, CONFIG, history=True)
        timed, _ = solve(p, spec, CONFIG, history=False)
        assert_equivalent(traced, timed)
        self.assertEqual(len(samples), traced["iterations"]+1)
        self.assertEqual(samples[-1]["r_vi"], traced["r_vi"])
        self.assertGreaterEqual(samples[-1]["cpu_seconds"], samples[0]["cpu_seconds"])

    def test_configuration_id_distinguishes_parameters_and_phase(self):
        p = make_problem("linear", 10, 10, 11)
        a = dict(algorithm="IRFBSM_relaxed_mu", gamma_multiplier=1., c=.5, p=2.)
        self.assertNotEqual(spec_id(p, "development", a), spec_id(p, "evaluation", a))
        self.assertNotEqual(spec_id(p, "evaluation", a), spec_id(p, "evaluation", dict(a, c=1)))

    def test_csv_gzip_preserves_nulls_and_numeric_values(self):
        import gzip
        import csv
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder)/"history.csv.gz"
            write_csv(path, [dict(iteration=0, residual=None), dict(iteration=1, residual=.25)])
            with gzip.open(path, "rt", encoding="utf-8") as stream:
                rows = list(csv.DictReader(stream))
            self.assertEqual(rows[0]["residual"], "")
            self.assertEqual(float(rows[1]["residual"]), .25)


class AnalysisProtocolTests(unittest.TestCase):
    def records(self, reached=True, baseline_cpu=1., relaxed_cpu=.8):
        base = dict(problem_id="test", family="linear", dimension=10, condition=10,
                    seed=101, gamma_multiplier=1., configuration_id="baseline",
                    algorithm="IRFBSM", stop_met=True, stop_reason="case_3_tolerance",
                    iterations=100, wall_seconds=1., cpu_seconds=baseline_cpu, r_vi=9e-6)
        relaxed = dict(base, configuration_id="relaxed", algorithm="IRFBSM_relaxed_mu", c=.5, p=2.,
                       iterations=80, wall_seconds=.8, cpu_seconds=relaxed_cpu,
                       stop_met=reached, stop_reason="case_3_tolerance" if reached else "max_iter")
        return [base, relaxed]

    def test_paired_percentage_and_denominator(self):
        row = paired_comparisons(self.records())[0]
        self.assertAlmostEqual(row["iteration_reduction_pct"], 20.)
        self.assertAlmostEqual(row["wall_reduction_pct"], 20.)
        self.assertAlmostEqual(row["wall_speedup"], 1.25)
        self.assertEqual(row["iteration_outcome"], "win")

    def test_failure_is_retained_but_not_called_a_speedup(self):
        row = paired_comparisons(self.records(reached=False))[0]
        self.assertFalse(row["both_reached"])
        self.assertIsNone(row["wall_speedup"])
        self.assertEqual(row["iteration_outcome"], "not_comparable")
        summary = pair_stats([row], ["family"])[0]
        self.assertEqual(summary["cases"], 1)
        self.assertEqual(summary["excluded"], 1)
        self.assertEqual(summary["paired_valid"], 0)

    def test_zero_CPU_does_not_generate_infinity(self):
        for baseline, relaxed in ((0., 0.), (1., 0.), (0., 1.)):
            row = paired_comparisons(self.records(baseline_cpu=baseline, relaxed_cpu=relaxed))[0]
            self.assertIsNone(row["cpu_reduction_pct"])
            self.assertIsNone(row["cpu_speedup"])

    def test_wall_tie_band_does_not_change_iteration_tie(self):
        records = self.records()
        records[1].update(iterations=100, wall_seconds=1.03)
        row = paired_comparisons(records)[0]
        self.assertEqual(row["wall_outcome"], "tie")
        self.assertEqual(row["iteration_outcome"], "tie")

    def test_no_pair_when_gamma_differs(self):
        records = self.records()
        records[1]["gamma_multiplier"] = 5.
        self.assertEqual(paired_comparisons(records), [])


if __name__ == "__main__":
    unittest.main()
