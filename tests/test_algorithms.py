"""Kiểm thử nhỏ, không đọc dữ liệu tài chính và không chạy benchmark."""
import importlib
import inspect
import json
from pathlib import Path
import unittest
from unittest.mock import patch

import numpy as np

from common_libs import SolverMonitor, checked_norm


SPECS = {
    "FBM": ("fbm", {}),
    "MFBSM_Tseng": ("mfbm_tseng", {}),
    "MFBSM_Tseng_LS": ("mfbm_tseng_linesearch", {}),
    "RMFBSM": ("rmfbsm", {"theta": 0.8, "mu": 0.5}),
    "IRFBSM": ("irfbsm", {"theta": 0.8, "mu": 0.5, "alpha": 0.1}),
    "IRFBSM_relaxed_mu": ("irfbsm_relaxed_mu", {
        "theta": 0.8, "mu": 0.5, "alpha": 0.1, "c": 0.5, "p": 2.0}),
    "SA_IFB": ("sa_ifb", {}),
}
FUNCTIONS = {module: getattr(importlib.import_module(module), name)
             for module, (name, _) in SPECS.items()}
FIXTURE = json.loads((Path(__file__).parent / "fixtures/stage_01_legacy.json").read_text(encoding="utf-8"))


def arguments(module, **changes):
    x = np.array([1.5, -2.0])
    result = dict(x0=x.copy(), B=lambda v: np.array([1.0, 2.0])*v,
                  prox=lambda z, g: z/(1.0 + 0.3*g), gamma=0.2,
                  max_iter=12, tol=1e-12, iter_list=tuple(range(13)),
                  **SPECS[module][1])
    if "x_minus1" in inspect.signature(FUNCTIONS[module]).parameters:
        result["x_minus1"] = x.copy()
    if module == "SA_IFB":
        result["x1"] = x.copy()
    result.update(changes)
    return result


def snapshot_arguments(module, case):
    x = np.zeros(2) if case == "initial_solution" else np.array([1.5, -2.0])
    kw = arguments(module, x0=x.copy())
    if case == "l1":
        kw["prox"] = lambda z, g: np.sign(z)*np.maximum(np.abs(z)-0.2*g, 0.0)
    if "x_minus1" in kw:
        kw["x_minus1"] = x.copy() if case == "initial_solution" else x+np.array([0.1, -0.2])
    if "x1" in kw:
        kw["x1"] = x.copy() if case == "initial_solution" else x+np.array([-0.2, 0.1])
    return kw


class LegacyRegressionTests(unittest.TestCase):
    """Fixture chụp từ cả 7 file trước sửa; không tái sinh expected khi test."""


def legacy_test(module, case):
    def test(self):
        actual = FUNCTIONS[module](**snapshot_arguments(module, case))
        for key, expected in FIXTURE["cases"][case][module].items():
            with self.subTest(field=key):
                if isinstance(expected, dict):
                    self.assertEqual(set(actual[key]), {int(k) for k in expected})
                    for k, value in expected.items():
                        if value is None:
                            self.assertTrue(np.isnan(actual[key][int(k)]))
                        else:
                            np.testing.assert_array_equal(actual[key][int(k)], value)
                else:
                    np.testing.assert_array_equal(actual[key], expected)
    return test


for _case in FIXTURE["cases"]:
    for _module in SPECS:
        setattr(LegacyRegressionTests, f"test_{_case}_{_module}", legacy_test(_module, _case))


class InputValidationTests(unittest.TestCase):
    def assert_invalid(self, changes, exception=ValueError):
        for module in SPECS:
            with self.subTest(algorithm=module, changes=repr(changes)):
                with self.assertRaises(exception):
                    FUNCTIONS[module](**arguments(module, **changes))

    def test_empty_vectors(self):
        self.assert_invalid({"x0": []})
        for module in ("IRFBSM", "IRFBSM_relaxed_mu", "SA_IFB"):
            with self.subTest(algorithm=module), self.assertRaises(ValueError):
                FUNCTIONS[module](**arguments(module, x_minus1=[]))
        with self.assertRaises(ValueError):
            FUNCTIONS["SA_IFB"](**arguments("SA_IFB", x1=[]))

    def test_vector_dimensions(self):
        for value in [1.0, [[1.5, -2.0]], [[1.0], [2.0]], [1.0+2j, 3.0]]:
            self.assert_invalid({"x0": value})
        for module in ("IRFBSM", "IRFBSM_relaxed_mu", "SA_IFB"):
            with self.subTest(algorithm=module), self.assertRaises(ValueError):
                FUNCTIONS[module](**arguments(module, x_minus1=[1.0]))
        with self.assertRaises(ValueError):
            FUNCTIONS["SA_IFB"](**arguments("SA_IFB", x1=[1.0]))

    def test_nonfinite_vectors(self):
        for value in [np.nan, np.inf, -np.inf]:
            self.assert_invalid({"x0": [1.0, value]})

    def test_max_iter(self):
        for value in [0, -1, 1.5, True, np.bool_(True), np.nan, np.inf, "3", None]:
            self.assert_invalid({"max_iter": value})

    def test_tol(self):
        for value in [0, -1, np.nan, np.inf, -np.inf, True, [1e-8], 1j, "1e-8"]:
            self.assert_invalid({"tol": value})

    def test_gamma(self):
        for value in [0, -1, np.nan, np.inf, -np.inf, True, [0.1], "0.1"]:
            self.assert_invalid({"gamma": value})

    def test_optional_flag(self):
        for value in [1, "yes", None]:
            self.assert_invalid({"store_y": value})

    def test_control_finiteness(self):
        controls = {"RMFBSM": ["theta", "mu"],
                    "IRFBSM": ["theta", "mu", "alpha"],
                    "IRFBSM_relaxed_mu": ["theta", "mu", "alpha", "c", "p"],
                    "MFBSM_Tseng_LS": ["mu", "beta"],
                    "SA_IFB": ["mu_step", "tau", "alpha_power", "eta_power", "summable_power"]}
        for module, names in controls.items():
            for name in names:
                for value in [np.nan, np.inf, -np.inf, True, "0.5", [0.5]]:
                    with self.subTest(algorithm=module, parameter=name, value=value):
                        with self.assertRaises(ValueError):
                            FUNCTIONS[module](**arguments(module, **{name: value}))

    def test_control_domains(self):
        cases = {"RMFBSM": {"theta": [0, 1.1], "mu": [0, 1]},
                 "IRFBSM": {"theta": [0, 1.1], "mu": [0, 1], "alpha": [-0.1, 1, 0.9]},
                 "IRFBSM_relaxed_mu": {"theta": [0, 1.1], "mu": [0, 1], "alpha": [-0.1, 1, 0.9], "c": [-1], "p": [0, 1]},
                 "MFBSM_Tseng_LS": {"mu": [0, 1], "beta": [0, 1], "max_backtracks": [-1, 1.5, True, np.nan, np.inf]},
                 "SA_IFB": {"mu_step": [0, 1], "tau": [-1], "alpha_power": [0, 1.1], "eta_power": [0.9], "summable_power": [0, 1]}}
        for module, controls in cases.items():
            for name, values in controls.items():
                for value in values:
                    with self.subTest(algorithm=module, parameter=name, value=value):
                        with self.assertRaises(ValueError):
                            FUNCTIONS[module](**arguments(module, **{name: value}))

    def test_callable_operators(self):
        self.assert_invalid({"B": None})
        self.assert_invalid({"prox": None})

    def test_operator_returns(self):
        for value in [[], [1.0], [[1.0, 2.0]], [np.nan, 1.0], [np.inf, 1.0], [1j, 0.0], None]:
            self.assert_invalid({"B": lambda x, v=value: v})
            self.assert_invalid({"prox": lambda z, g, v=value: v})

    def test_second_B_call_validated(self):
        for module in SPECS:
            if module == "FBM":
                continue
            calls = []
            def B(x):
                calls.append(1)
                return x if len(calls) == 1 else np.full(x.shape, np.nan)
            with self.subTest(algorithm=module), self.assertRaises(ValueError):
                FUNCTIONS[module](**arguments(module, B=B))
            self.assertEqual(len(calls), 2)

    def test_residual_overflow(self):
        for module in SPECS:
            kw = arguments(module, x0=np.full(2, 1e200), B=lambda x: 0*x,
                           prox=lambda z, g: -z, max_iter=1)
            if "x_minus1" in kw:
                kw["x_minus1"] = kw["x0"].copy()
            if "x1" in kw:
                kw["x1"] = kw["x0"].copy()
            with self.subTest(algorithm=module), self.assertRaises(ValueError):
                FUNCTIONS[module](**kw)

    def test_nonfinite_iterate(self):
        # Finite B output multiplied by gamma overflows before prox.
        for module in SPECS:
            with self.subTest(algorithm=module), np.errstate(over="ignore", invalid="ignore"):
                with self.assertRaises(ValueError):
                    FUNCTIONS[module](**arguments(module, gamma=1e308, B=lambda x: np.full(2, 1e308)))

    def test_norm_and_gamma_guard(self):
        for value in [np.nan, np.inf]:
            with self.assertRaises(ValueError):
                checked_norm([value])
        monitor = SolverMonitor(lambda x: x, lambda z, g: z, (1,), False)
        for value in [0, -1, np.nan, np.inf]:
            with self.subTest(step=value), self.assertRaises(ValueError):
                monitor.record(1, 1.0, value, np.ones(1))


class MetadataAndCompatibilityTests(unittest.TestCase):
    def test_legacy_signatures_and_defaults(self):
        for module, function in FUNCTIONS.items():
            signature = inspect.signature(function)
            parameters = [p for p in signature.parameters.values() if p.name not in ("store_y", "stopping")]
            with self.subTest(algorithm=module):
                self.assertEqual(str(signature.replace(parameters=parameters)), FIXTURE["signatures"][module])
                self.assertEqual(signature.parameters["store_y"].kind, inspect.Parameter.KEYWORD_ONLY)
                self.assertIs(signature.parameters["store_y"].default, False)
                self.assertEqual(signature.parameters["stopping"].kind, inspect.Parameter.KEYWORD_ONLY)
                self.assertIsNone(signature.parameters["stopping"].default)

    def test_numpy_integer_max_iter(self):
        for module in SPECS:
            with self.subTest(algorithm=module):
                result = FUNCTIONS[module](**arguments(module, max_iter=np.int64(1)))
                self.assertEqual(result["iterations"], 1)

    def test_real_operator_call_counts(self):
        for module in SPECS:
            counts = {"B": 0, "prox": 0}
            def B(x):
                counts["B"] += 1
                return np.array([1., 2.])*x
            def prox(z, g):
                counts["prox"] += 1
                return z/(1+0.3*g)
            with self.subTest(algorithm=module):
                r = FUNCTIONS[module](**arguments(module, B=B, prox=prox))
                self.assertEqual(r["n_B"], counts["B"])
                self.assertEqual(r["n_prox"], counts["prox"])
                self.assertEqual(r["n_prox"], r["iterations"])
                self.assertEqual(r["n_B"], r["iterations"]*(1 if module == "FBM" else 2))

    def test_history_schema_and_step_meaning(self):
        for module in SPECS:
            kw = arguments(module)
            with self.subTest(algorithm=module):
                r = FUNCTIONS[module](**kw)
                steps = set(range(1, r["iterations"]+1))
                self.assertEqual(set(r["gamma_used_history"]), steps)
                self.assertEqual(set(r["gamma_next_history"]), steps)
                self.assertNotIn("y_history", r)
                self.assertEqual(r["gamma_used_history"][1], kw["gamma"])
                for k in steps:
                    self.assertTrue(np.isfinite(r["gamma_used_history"][k]))
                    self.assertGreater(r["gamma_used_history"][k], 0)
                    self.assertGreater(r["gamma_next_history"][k], 0)
                    if "gamma_history" in r:
                        expected = r["gamma_used_history"] if module == "MFBSM_Tseng_LS" else r["gamma_next_history"]
                        self.assertEqual(r["gamma_history"][k], expected[k])
                    if module != "MFBSM_Tseng_LS" and k < r["iterations"]:
                        self.assertEqual(r["gamma_next_history"][k], r["gamma_used_history"][k+1])

    def test_wall_time_history(self):
        for module in SPECS:
            with self.subTest(algorithm=module):
                r = FUNCTIONS[module](**arguments(module))
                self.assertEqual(set(r["time_history"]), set(range(r["iterations"]+1)))
                times = list(r["time_history"].values())
                self.assertEqual(times[0], 0)
                self.assertTrue(np.all(np.isfinite(times)))
                self.assertTrue(np.all(np.diff(times) >= 0))
                self.assertGreaterEqual(r["elapsed_time"], times[-1])

    def test_perf_counter_is_clock(self):
        with patch("common_libs.perf_counter", side_effect=[10.0, 10.25, 10.5]):
            r = FUNCTIONS["FBM"](**arguments("FBM", max_iter=1))
        self.assertEqual(r["time_history"], {0: 0.0, 1: 0.25})
        self.assertEqual(r["elapsed_time"], 0.5)

    def test_optional_y_history_and_sparse_res(self):
        for module in SPECS:
            with self.subTest(algorithm=module):
                r = FUNCTIONS[module](**arguments(module, store_y=True, iter_list=(2,)))
                self.assertEqual(set(r["res"]), {0, 2, r["iterations"]})
                self.assertEqual(set(r["y_history"]), set(range(1, r["iterations"]+1)))
                before = r["x"].copy()
                r["y_history"][r["iterations"]][:] = 99
                np.testing.assert_array_equal(r["x"], before)

    def test_no_input_mutation_or_output_aliases(self):
        for module in SPECS:
            kw = arguments(module)
            arrays = {key: value.copy() for key, value in kw.items() if isinstance(value, np.ndarray)}
            for key in arrays:
                kw[key].setflags(write=False)
            with self.subTest(algorithm=module):
                r = FUNCTIONS[module](**kw)
                for key, before in arrays.items():
                    np.testing.assert_array_equal(kw[key], before)
                    self.assertFalse(np.shares_memory(r["x"], kw[key]))
                self.assertFalse(np.shares_memory(r["res"][0], r["x"]))
                self.assertFalse(np.shares_memory(r["res"][r["iterations"]], r["x"]))

    def test_mutating_callbacks_are_isolated(self):
        for module in SPECS:
            def B_mutating(x):
                result = np.array([1., 2.])*x
                x[:] = 123
                return result
            def prox_mutating(z, g):
                result = z/(1+0.3*g)
                z[:] = 456
                return result
            with self.subTest(algorithm=module):
                pure = FUNCTIONS[module](**arguments(module))
                mutated = FUNCTIONS[module](**arguments(module, B=B_mutating, prox=prox_mutating))
                for k in pure["res"]:
                    np.testing.assert_array_equal(pure["res"][k], mutated["res"][k])

    def test_reused_operator_buffers_are_copied(self):
        # Callback tái sử dụng buffer không được làm đổi Bw sau lời gọi By.
        for module in SPECS:
            buffer = np.empty(2)
            def B(x):
                buffer[:] = np.array([1., 2.])*x
                return buffer
            with self.subTest(algorithm=module):
                expected = FUNCTIONS[module](**arguments(module))
                actual = FUNCTIONS[module](**arguments(module, B=B))
                for k in expected["res"]:
                    np.testing.assert_array_equal(actual["res"][k], expected["res"][k])

    def test_optional_history_adds_no_operator_calls(self):
        for module in SPECS:
            with self.subTest(algorithm=module):
                default = FUNCTIONS[module](**arguments(module))
                detailed = FUNCTIONS[module](**arguments(module, store_y=True))
                for key in ("n_B", "n_prox", "iterations", "stop_reason"):
                    self.assertEqual(default[key], detailed[key])
                for k in default["res"]:
                    np.testing.assert_array_equal(default["res"][k], detailed["res"][k])

    def test_max_iter_status(self):
        for module in SPECS:
            with self.subTest(algorithm=module):
                r = FUNCTIONS[module](**arguments(module, max_iter=1))
                self.assertFalse(r["converged"])
                self.assertEqual(r["iterations"], 1)
                self.assertEqual(r["stop_reason"], "max_iter")

    def test_initial_solution_legacy_checks_after_first_step(self):
        for module in SPECS:
            with self.subTest(algorithm=module):
                r = FUNCTIONS[module](**snapshot_arguments(module, "initial_solution"))
                self.assertTrue(r["converged"])
                self.assertEqual(r["iterations"], 1)
                self.assertEqual(r["stop_reason"], "step_tolerance")


class MathematicalTests(unittest.TestCase):
    def test_small_quadratic_known_zero_solution(self):
        # Q=diag(1,2), A=0.3 I; nghiệm duy nhất 0, B là 1/2-cocoercive.
        for module in SPECS:
            with self.subTest(algorithm=module):
                r = FUNCTIONS[module](**arguments(module, max_iter=200, tol=1e-10))
                self.assertTrue(r["converged"])
                np.testing.assert_allclose(r["x"], np.zeros(2), rtol=0, atol=1e-8)

    def test_singleton_prox_known_nonzero_solution(self):
        # A là nón pháp tuyến của {target}, B=0, thỏa cocoercivity cho FBM.
        target = np.array([2., -1.])
        for module in SPECS:
            with self.subTest(algorithm=module):
                # theta=1, alpha=0 cho phép chiếu trực tiếp; theta=.8 chỉ
                # tiến dần tới target, không trùng ngay sau một vòng.
                controls = {}
                if "theta" in inspect.signature(FUNCTIONS[module]).parameters:
                    controls["theta"] = 1.0
                if "alpha" in inspect.signature(FUNCTIONS[module]).parameters:
                    controls["alpha"] = 0.0
                r = FUNCTIONS[module](**arguments(module, B=lambda x: np.zeros_like(x),
                                                 prox=lambda z, g: target.copy(), max_iter=5,
                                                 **controls))
                self.assertTrue(r["converged"])
                np.testing.assert_array_equal(r["x"], target)

    def test_RFBSM_theta_one_matches_fixed_Tseng(self):
        r = FUNCTIONS["RMFBSM"](**arguments("RMFBSM", theta=1, mu=0.8))
        t = FUNCTIONS["MFBSM_Tseng"](**arguments("MFBSM_Tseng"))
        for k in r["res"]:
            np.testing.assert_array_equal(r["res"][k], t["res"][k])
        self.assertTrue(all(g == 0.2 for g in r["gamma_used_history"].values()))

    def test_IRFBSM_alpha_zero_matches_RFBSM(self):
        r = FUNCTIONS["RMFBSM"](**arguments("RMFBSM", gamma=1.2))
        i = FUNCTIONS["IRFBSM"](**arguments("IRFBSM", gamma=1.2, alpha=0))
        for key in ("res", "gamma_history", "residual_history"):
            for k in r[key]:
                np.testing.assert_array_equal(r[key][k], i[key][k])

    def test_SA_IFB_initial_point_and_one_step(self):
        kw = arguments("SA_IFB", x_minus1=np.array([0.1, -0.2]),
                       x0=np.array([0.4, -0.3]), x1=np.array([1.0, -0.8]),
                       max_iter=1, store_y=True)
        x, previous, previous2 = kw["x1"], kw["x0"], kw["x_minus1"]
        alpha, eta, summable = 2**(-0.99), 2**(-1.1), 2**(-3.0)
        theta = min(eta/np.linalg.norm(x-previous), 0.1)
        delta = max(-eta/np.linalg.norm(previous-previous2), -summable)
        w = (1-alpha)*x+theta*(x-previous)+delta*(previous-previous2)
        y = kw["prox"](w-0.2*kw["B"](w), 0.2)
        expected = y-0.2*(kw["B"](y)-kw["B"](w))
        next_gamma = min(0.2+summable, (0.5+summable)*np.linalg.norm(y-w)/np.linalg.norm(kw["B"](y)-kw["B"](w)))
        r = FUNCTIONS["SA_IFB"](**kw)
        np.testing.assert_array_equal(r["res"][0], x)
        np.testing.assert_allclose(r["x"], expected, rtol=0, atol=2e-16)
        np.testing.assert_allclose(r["y_history"][1], y, rtol=0, atol=2e-16)
        self.assertAlmostEqual(r["gamma_next_history"][1], next_gamma)

    def test_SA_IFB_zero_denominator_can_increase_step(self):
        r = FUNCTIONS["SA_IFB"](**arguments("SA_IFB", B=lambda x: 0*x,
                                            prox=lambda z, g: z, max_iter=1))
        self.assertEqual(r["gamma_next_history"][1], 0.2+1/2**3)

    def test_line_search_backtracks_and_counts(self):
        counts = {"B": 0, "prox": 0}
        def B(x):
            counts["B"] += 1
            return x
        def prox(z, g):
            counts["prox"] += 1
            return z
        # sigma=3: thử 3,1.5,.75; điều kiện g<=.9 nhận lần đầu ở .75.
        r = FUNCTIONS["MFBSM_Tseng_LS"](**arguments("MFBSM_Tseng_LS", B=B, prox=prox,
                                                  gamma=3.0, max_iter=2, store_y=True))
        self.assertEqual(r["backtrack_history"], {1: 2, 2: 2})
        self.assertEqual(r["total_backtracks"], 4)
        self.assertEqual(r["n_B"], 8)
        self.assertEqual(r["n_prox"], 6)
        self.assertEqual(r["prox_calls"], 6)
        self.assertEqual(counts, {"B": 8, "prox": 6})
        self.assertEqual(r["gamma_used_history"], {1: 0.75, 2: 0.75})
        self.assertEqual(r["gamma_next_history"], {1: 3.0, 2: 3.0})
        np.testing.assert_array_equal(r["res"][1], np.array([1.5, -2.0])*(1-.75+.75**2))

    def test_line_search_failure_preserves_exception(self):
        calls = []
        def B(x):
            calls.append("B")
            return x
        def prox(z, g):
            calls.append("prox")
            return z
        with self.assertRaises(RuntimeError):
            FUNCTIONS["MFBSM_Tseng_LS"](**arguments("MFBSM_Tseng_LS", B=B, prox=prox,
                                                    gamma=3., max_backtracks=0))
        self.assertEqual(calls, ["B", "prox", "B"])

    def test_false_stop_tiny_step_is_recorded_not_repaired(self):
        # Phần dư độc lập tại gamma_ref=1 còn lớn; chỉ chẩn đoán ở test,
        # ngoài số lời gọi của solver, không đổi tiêu chuẩn dừng.
        for module in ("FBM", "MFBSM_Tseng", "RMFBSM", "IRFBSM", "IRFBSM_relaxed_mu"):
            with self.subTest(algorithm=module):
                r = FUNCTIONS[module](**arguments(module, gamma=1e-20, B=lambda x: x,
                                                 prox=lambda z, g: z))
                self.assertTrue(r["converged"])
                self.assertEqual(r["stop_reason"], "step_tolerance")
                self.assertEqual(r["residual"], 0)
                self.assertGreater(np.linalg.norm(r["x"]-(r["x"]-r["x"])), 1)


if __name__ == "__main__":
    unittest.main()
