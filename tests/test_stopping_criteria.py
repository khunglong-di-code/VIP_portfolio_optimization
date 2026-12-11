"""Giai đoạn 2: chỉ dùng dữ liệu tổng hợp N=1/2, không đọc Data/."""
import inspect
import unittest
from dataclasses import FrozenInstanceError
from unittest.mock import patch

import numpy as np

from stopping_criteria import (StoppingCriteria, iterate_residual, portfolio_feasibility,
                               make_portfolio_feasibility, fixed_point_residual,
                               vip_residual, run_solver)
from test_algorithms import FUNCTIONS, SPECS, arguments


class ResidualFormulaTests(unittest.TestCase):
    def test_case1_by_hand(self):
        self.assertEqual(iterate_residual([4., 6.], [1., 2.]), 5.)

    def test_feasible_vector(self):
        self.assertEqual(portfolio_feasibility([.5, .5], [1., 3.], 2.), 0.)

    def test_return_violation_only(self):
        self.assertEqual(portfolio_feasibility([1., 0.], [1., 3.], 2.), 1.)

    def test_budget_violation_only(self):
        self.assertEqual(portfolio_feasibility([1., 1.], [0., 0.], 0.), 1.)

    def test_no_short_violation_only(self):
        self.assertEqual(portfolio_feasibility([-.25, 1.25], [0., 0.], 0.), .25)

    def test_all_violations_by_hand(self):
        # return: |-.5+1.5-2|=1, budget: |.5-1|=.5, negative=.5
        self.assertEqual(portfolio_feasibility([-.5, 1.], [1., 1.5], 2.), 2.)

    def test_short_allowed_omits_negative_term(self):
        self.assertEqual(portfolio_feasibility([-.25, 1.25], [0., 0.], 0., no_short=False), 0.)

    def test_fixed_point_independent_formula(self):
        # B(x)=2x, gamma_ref=.25, prox(z,g)=z/(1+g): y=.4x.
        self.assertAlmostEqual(fixed_point_residual([3., 4.], lambda x: 2*x,
                                                  lambda z, g: z/(1+g), .25), 3.)

    def test_case3_sum_by_hand(self):
        x = np.array([-.5, 1.])
        feas = make_portfolio_feasibility([1., 1.5], 2.)
        self.assertAlmostEqual(vip_residual(x, lambda x: x, lambda z, g: z, .5, feas),
                               .5*np.linalg.norm(x)+2.)

    def test_generic_VIP_has_no_portfolio_constraints(self):
        r = vip_residual([3., 4.], lambda x: x, lambda z, g: z, 1.)
        self.assertEqual(r, 5.)

    def test_callback_captures_own_mean_vector(self):
        means = np.array([1., 3.])
        callback = make_portfolio_feasibility(means, 2.)
        means[:] = 99
        self.assertEqual(callback(np.array([.5, .5])), 0.)

    def test_config_defaults_and_immutable_gamma_ref(self):
        c = StoppingCriteria(3, gamma_ref=.5)
        self.assertEqual(c.tol, 1e-5)
        self.assertTrue(c.strict)
        with self.assertRaises(FrozenInstanceError):
            c.gamma_ref = .25

    def test_strict_source_sign_and_inclusive_option(self):
        strict = StoppingCriteria(1, gamma_ref=1., tol=.5)
        inclusive = StoppingCriteria(1, gamma_ref=1., tol=.5, strict=False)
        self.assertFalse(strict.met(.5))
        self.assertTrue(inclusive.met(.5))

    def test_config_invalid(self):
        for field, values in {
            "case": [0, 4, True, 1.5], "gamma_ref": [0, -1, np.nan, np.inf, True],
            "tol": [0, -1, np.nan, np.inf], "feasibility": [1], "strict": [1],
            "check_initial": [1], "record_history": [1], "final_diagnostics": [1],
        }.items():
            for value in values:
                kw = dict(case=3, gamma_ref=1.); kw[field] = value
                with self.subTest(field=field, value=value), self.assertRaises(ValueError):
                    StoppingCriteria(**kw)
        with self.assertRaises(ValueError):
            StoppingCriteria(2, gamma_ref=1.)

    def test_residual_invalid(self):
        with self.assertRaises(ValueError):
            iterate_residual([1.], [1., 2.])
        with self.assertRaises(ValueError):
            portfolio_feasibility([1., 2.], [1.], 2.)
        with self.assertRaises(ValueError):
            portfolio_feasibility([1., 2.], [1., 2.], np.nan)
        with self.assertRaises(ValueError):
            fixed_point_residual([1.], lambda x: [np.nan], lambda z, g: z, 1.)
        with self.assertRaises(ValueError):
            vip_residual([1.], lambda x: x, lambda z, g: z, 1., lambda x: -1.)


class StoppingIntegrationTests(unittest.TestCase):
    def config(self, case, **changes):
        kw = dict(case=case, gamma_ref=.5, check_initial=False, record_history=True)
        if case == 2:
            kw["feasibility"] = lambda x: np.linalg.norm(x)
        kw.update(changes)
        return StoppingCriteria(**kw)

    def test_all_seven_solvers_with_all_three_cases(self):
        for module in SPECS:
            for case in (1, 2, 3):
                with self.subTest(algorithm=module, case=case):
                    r = run_solver(FUNCTIONS[module], **arguments(module, max_iter=200,
                                   stopping=self.config(case, feasibility=lambda x: np.linalg.norm(x))))
                    self.assertTrue(r["stop_met"])
                    self.assertEqual(r["optimality_met"], r["r_vi"] < 1e-5)
                    self.assertEqual(r["feasible_met"], r["r_feas"] < 1e-5)
                    self.assertEqual(r["stop_reason"], f"case_{case}_tolerance")
                    self.assertEqual(r["status"], "stopped")
                    self.assertEqual(r["converged"], r["optimality_met"])
                    for key in ("r_x", "r_feas", "r_fixed_point", "r_vi"):
                        self.assertIsNotNone(r[key])
                    self.assertGreaterEqual(r["cpu_seconds"], 0)

    def test_feasible_not_optimal_initial_case2(self):
        feas = make_portfolio_feasibility([0., 0.], 0.)
        x = np.array([1., 0.])
        for module in SPECS:
            kw = arguments(module, x0=x, stopping=self.config(2, feasibility=feas, check_initial=True))
            if "x_minus1" in kw: kw["x_minus1"] = x.copy()
            if "x1" in kw: kw["x1"] = x.copy()
            with self.subTest(algorithm=module):
                r = FUNCTIONS[module](**kw)
                self.assertEqual(r["iterations"], 0)
                self.assertTrue(r["stop_met"])
                self.assertTrue(r["feasible_met"])
                self.assertFalse(r["optimality_met"])
                self.assertFalse(r["converged"])
                self.assertIsNone(r["r_x"])
                self.assertIsNone(r["residual"])
                self.assertEqual(r["n_B"], 0)
                self.assertEqual(r["n_B_diagnostic"], 1)

    def test_case3_stops_at_initial_solution(self):
        for module in SPECS:
            kw = arguments(module, x0=np.zeros(2), stopping=self.config(3, check_initial=True))
            if "x_minus1" in kw: kw["x_minus1"] = np.zeros(2)
            if "x1" in kw: kw["x1"] = np.zeros(2)
            with self.subTest(algorithm=module):
                r = FUNCTIONS[module](**kw)
                self.assertEqual(r["iterations"], 0)
                self.assertTrue(r["converged"])
                self.assertEqual(r["n_B_stopping"], 1)
                self.assertEqual(r["n_B_diagnostic"], 0)
                self.assertIsNone(r["feasible_met"])
                self.assertEqual(set(r["stopping_residual_history"]), {0})

    def test_case2_is_evaluated_at_returned_x_not_old_x(self):
        x0 = np.array([.5, .5])
        feasibility = make_portfolio_feasibility([1., 3.], 2.)
        self.assertEqual(feasibility(x0), 0.)
        for module in SPECS:
            kw = arguments(module, x0=x0, B=lambda x: np.zeros_like(x),
                           prox=lambda z, g: np.array([1., 0.]), max_iter=1,
                           stopping=self.config(2, feasibility=feasibility))
            if "x_minus1" in kw: kw["x_minus1"] = x0.copy()
            if "x1" in kw: kw["x1"] = x0.copy()
            with self.subTest(algorithm=module):
                r = FUNCTIONS[module](**kw)
                self.assertEqual(r["r_feas"], feasibility(r["x"]))
                self.assertGreater(r["r_feas"], .1)
                self.assertFalse(r["stop_met"])
                self.assertAlmostEqual(r["r_x"], np.linalg.norm(r["x"]-x0))

    def test_initial_case1_does_not_invent_zero_step(self):
        r = FUNCTIONS["FBM"](**arguments("FBM", max_iter=1,
                    stopping=self.config(1, check_initial=True)))
        self.assertEqual(r["iterations"], 1)
        self.assertIsNone(r["stopping_residual_history"][0]["r_x"])

    def test_case1_false_stop_is_not_optimality(self):
        for module in ("FBM", "MFBSM_Tseng", "RMFBSM", "IRFBSM", "IRFBSM_relaxed_mu"):
            with self.subTest(algorithm=module):
                r = FUNCTIONS[module](**arguments(module, gamma=1e-20, B=lambda x: x,
                      prox=lambda z, g: z, stopping=self.config(1, gamma_ref=1.)))
                self.assertTrue(r["stop_met"])
                self.assertEqual(r["r_x"], 0.)
                self.assertGreater(r["r_fixed_point"], 1.)
                self.assertFalse(r["optimality_met"])
                self.assertFalse(r["converged"])

    def test_case3_rejects_tiny_algorithm_step_false_stop(self):
        r = FUNCTIONS["IRFBSM"](**arguments("IRFBSM", gamma=1e-20, B=lambda x: x,
                prox=lambda z, g: z, max_iter=2, stopping=self.config(3, gamma_ref=1.)))
        self.assertEqual(r["r_x"], 0.)
        self.assertFalse(r["stop_met"])
        self.assertFalse(r["optimality_met"])
        self.assertEqual(r["stop_reason"], "max_iter")

    def test_gamma_ref_fixed_and_identical_across_solvers(self):
        config = self.config(3, gamma_ref=.125, check_initial=True)
        for module in SPECS:
            diagnostic_steps = []
            def prox(z, g):
                diagnostic_steps.append(g)
                return z/(1+.3*g)
            with self.subTest(algorithm=module):
                r = FUNCTIONS[module](**arguments(module, gamma=.2, prox=prox, max_iter=3, stopping=config))
                # Một prox chẩn đoán ở đầu và mỗi vòng, không dùng gamma_k.
                self.assertEqual(diagnostic_steps.count(.125), r["n_prox_stopping"])
                self.assertEqual(r["gamma_ref"], .125)
                self.assertEqual(r["n_prox_stopping"], r["iterations"]+1)

    def test_new_strict_boundary_vs_old_inclusive(self):
        kw = arguments("FBM", x0=np.array([1.]), B=lambda x: x, prox=lambda z, g: z,
                       gamma=.5, max_iter=1, tol=.5)
        legacy = FUNCTIONS["FBM"](**kw)
        strict = FUNCTIONS["FBM"](**(kw | dict(stopping=self.config(1, tol=.5))))
        inclusive = FUNCTIONS["FBM"](**(kw | dict(stopping=self.config(1, tol=.5, strict=False))))
        self.assertTrue(legacy["converged"])
        self.assertFalse(strict["stop_met"])
        self.assertTrue(inclusive["stop_met"])

    def test_history_records_only_computed_residuals(self):
        r = FUNCTIONS["FBM"](**arguments("FBM", max_iter=2, stopping=self.config(1)))
        self.assertEqual(set(r["stopping_residual_history"]), {1, 2})
        for k, values in r["stopping_residual_history"].items():
            self.assertEqual(values["r_x"], r["residual_history"][k])
            self.assertIsNone(values["r_fixed_point"])
            self.assertIsNone(values["r_feas"])
        self.assertIsNotNone(r["r_fixed_point"])

    def test_history_optional_and_diagnostics_optional(self):
        r = FUNCTIONS["FBM"](**arguments("FBM", max_iter=1,
              stopping=self.config(1, record_history=False, final_diagnostics=False)))
        self.assertNotIn("stopping_residual_history", r)
        self.assertIsNone(r["optimality_met"])
        self.assertIsNone(r["r_vi"])
        self.assertEqual(r["n_B_stopping"], 0)
        self.assertEqual(r["n_B_diagnostic"], 0)

    def test_case2_final_diagnostics_cache_feasibility(self):
        calls = []
        def feasibility(x):
            calls.append(1)
            return 1.
        r = FUNCTIONS["FBM"](**arguments("FBM", max_iter=2,
              stopping=self.config(2, feasibility=feasibility)))
        self.assertEqual(len(calls), 2)
        self.assertEqual(r["n_feas_stopping"], 2)
        self.assertEqual(r["n_feas_diagnostic"], 0)
        self.assertEqual(r["n_B_diagnostic"], 1)

    def test_diagnostics_cost_and_line_search_counted_separately(self):
        actual = {"B": 0, "prox": 0}
        def B(x):
            actual["B"] += 1
            return x
        def prox(z, g):
            actual["prox"] += 1
            return z
        r = FUNCTIONS["MFBSM_Tseng_LS"](**arguments("MFBSM_Tseng_LS", B=B, prox=prox,
                    gamma=3., max_iter=2, stopping=self.config(3)))
        self.assertEqual(r["n_B"], 8)
        self.assertEqual(r["n_prox"], 6)
        self.assertEqual(r["n_B_stopping"], 2)
        self.assertEqual(r["n_prox_stopping"], 2)
        self.assertEqual(r["n_B_diagnostic"], 0)
        self.assertEqual(r["n_B_total"], actual["B"])
        self.assertEqual(r["n_prox_total"], actual["prox"])

    def test_final_diagnostics_counted_separately(self):
        for module in SPECS:
            with self.subTest(algorithm=module):
                r = FUNCTIONS[module](**arguments(module, max_iter=2, stopping=self.config(1)))
                self.assertEqual(r["n_B_stopping"], 0)
                self.assertEqual(r["n_B_diagnostic"], 1)
                self.assertEqual(r["n_prox_diagnostic"], 1)
                self.assertEqual(r["n_B_total"], r["n_B"]+1)

    def test_wall_and_cpu_include_stopping_and_final_checks(self):
        for case in (1, 3):
            clock = dict(wall=0., cpu=0.)
            def cost():
                clock["wall"] += 1.; clock["cpu"] += .25
            def B(x):
                cost(); return x
            def prox(z, g):
                cost(); return z
            with self.subTest(case=case), patch("common_libs.perf_counter", side_effect=lambda: clock["wall"]), patch("common_libs.process_time", side_effect=lambda: clock["cpu"]):
                r = FUNCTIONS["MFBSM_Tseng"](**arguments("MFBSM_Tseng", B=B, prox=prox,
                            max_iter=1, stopping=self.config(case)))
            self.assertEqual(r["elapsed_time"], 5.)
            self.assertEqual(r["cpu_seconds"], 1.25)
            self.assertEqual(r["time_history"][1], 3. if case == 1 else 5.)

    def test_c_zero_each_criterion_every_iterate(self):
        for case in (1, 2, 3):
            c = self.config(case, feasibility=lambda x: np.linalg.norm(x), tol=1e-7)
            original = FUNCTIONS["IRFBSM"](**arguments("IRFBSM", max_iter=200,
                       iter_list=range(201), stopping=c))
            relaxed = FUNCTIONS["IRFBSM_relaxed_mu"](**arguments("IRFBSM_relaxed_mu", c=0,
                      max_iter=200, iter_list=range(201), stopping=c))
            with self.subTest(case=case):
                for field in ("iterations", "converged", "stop_met", "stop_reason", "optimality_met",
                              "feasible_met", "n_B", "n_prox", "n_B_stopping", "n_B_diagnostic"):
                    self.assertEqual(original[field], relaxed[field])
                for field in ("res", "residual_history", "gamma_history", "gamma_used_history", "gamma_next_history"):
                    self.assertEqual(original[field].keys(), relaxed[field].keys())
                    for k in original[field]:
                        np.testing.assert_array_equal(original[field][k], relaxed[field][k])
                self.assertEqual(original["stopping_residual_history"], relaxed["stopping_residual_history"])

    def test_max_iter_has_final_residuals_without_false_success(self):
        for module in SPECS:
            with self.subTest(algorithm=module):
                r = FUNCTIONS[module](**arguments(module, max_iter=1, stopping=self.config(3)))
                self.assertFalse(r["stop_met"])
                self.assertFalse(r["converged"])
                self.assertEqual(r["stop_reason"], "max_iter")
                self.assertIsNotNone(r["r_vi"])

    def test_computational_error_status_in_main_operators(self):
        for module in SPECS:
            with self.subTest(algorithm=module):
                r = FUNCTIONS[module](**arguments(module, B=lambda x: np.full_like(x, np.nan),
                    stopping=self.config(1)))
                self.assertFalse(r["stop_met"])
                self.assertFalse(r["converged"])
                self.assertEqual(r["stop_reason"], "computational_error")
                self.assertIn("ValueError", r["error_message"])

    def test_bad_feasibility_stopping_error(self):
        for value in (np.nan, np.inf, -1):
            with self.subTest(value=value):
                r = FUNCTIONS["FBM"](**arguments("FBM", stopping=self.config(2, feasibility=lambda x: value)))
                self.assertEqual(r["stop_reason"], "computational_error")

    def test_arithmetic_error_in_callback(self):
        def B(x):
            raise ZeroDivisionError("Synthetic arithmetic failure")
        for module in SPECS:
            with self.subTest(algorithm=module):
                r = FUNCTIONS[module](**arguments(module, B=B, stopping=self.config(1)))
                self.assertEqual(r["stop_reason"], "computational_error")
                self.assertIn("ZeroDivisionError", r["error_message"])
                self.assertEqual(r["n_B"], 1)
                with self.assertRaises(ZeroDivisionError):
                    FUNCTIONS[module](**arguments(module, B=B))

    def test_final_diagnostic_failure_not_reported_as_convergence(self):
        def prox(z, g):
            return np.full_like(z, np.nan) if g == .5 else z
        r = FUNCTIONS["FBM"](**arguments("FBM", gamma=1e-20, B=lambda x: x, prox=prox,
              stopping=self.config(1)))
        self.assertEqual(r["stop_reason"], "computational_error")
        self.assertFalse(r["stop_met"])
        self.assertFalse(r["converged"])
        self.assertIsNone(r["optimality_met"])
        self.assertEqual(r["n_prox_diagnostic"], 1)

    def test_line_search_failure_new_status_old_exception(self):
        kw = arguments("MFBSM_Tseng_LS", gamma=3., B=lambda x: x, prox=lambda z, g: z, max_backtracks=0)
        with self.assertRaises(RuntimeError):
            FUNCTIONS["MFBSM_Tseng_LS"](**kw)
        r = FUNCTIONS["MFBSM_Tseng_LS"](**(kw | dict(stopping=self.config(3))))
        self.assertEqual(r["stop_reason"], "computational_error")
        self.assertEqual(r["n_B"], 2)
        self.assertEqual(r["n_prox"], 1)

    def test_invalid_stopping_option_is_input_error(self):
        for module in SPECS:
            with self.subTest(algorithm=module), self.assertRaises(ValueError):
                FUNCTIONS[module](**arguments(module, stopping="case3"))


if __name__ == "__main__":
    unittest.main()
