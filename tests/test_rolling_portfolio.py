"""Giai đoạn 5: rolling window, chỉ tiêu tài chính, runner một lượt."""
import json
import unittest
from pathlib import Path

import numpy as np
import pandas as pd

import portfolio_metrics as pm
from experiments.portfolio_data import load_dataset
from experiments.portfolio_stage5 import run_one
from experiments.reference_solver import reference_solution
from experiments.rolling_window import make_windows, slice_window
from portfolio_model import PortfolioProblem

CONFIG = json.loads(Path("configs/stage_05.json").read_text(encoding="utf-8"))


class WindowTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.windows = make_windows()
        cls.ff100 = load_dataset("FF100")

    def test_thirty_windows_first_and_last(self):
        w = self.windows
        self.assertEqual(len(w), 30)
        self.assertEqual((w[0].train_start, w[0].train_end, w[0].test_start, w[0].test_end),
                         ("1971-07", "1976-06", "1976-07", "1977-06"))
        self.assertEqual((w[-1].train_start, w[-1].train_end, w[-1].test_start, w[-1].test_end),
                         ("2000-07", "2005-06", "2005-07", "2006-06"))
        self.assertEqual(w[-1].window_id, "W30")

    def test_oos_months_contiguous_non_overlapping(self):
        months = []
        for w in self.windows:
            self.assertLess(pd.Period(w.train_end, "M"), pd.Period(w.test_start, "M"))
            self.assertEqual(len(pd.period_range(w.train_start, w.train_end, freq="M")), 60)
            months += list(pd.period_range(w.test_start, w.test_end, freq="M"))
        self.assertEqual(len(months), 360)
        self.assertEqual(len(set(months)), 360)
        self.assertEqual(months, list(pd.period_range("1976-07", "2006-06", freq="M")))

    def test_slice_shapes_and_values(self):
        returns, mask, _ = self.ff100
        for w in self.windows:
            s = slice_window(returns, w, mask)
            self.assertEqual(s["R_train"].shape, (60, 100))
            self.assertEqual(s["R_test"].shape, (12, 100))
            np.testing.assert_array_equal(s["R_test"][0], returns.loc[pd.Period(w.test_start, "M")].to_numpy())

    def test_sentinel_fill_counts_per_window(self):
        returns, mask, _ = self.ff100
        total_test = sum(slice_window(returns, w, mask)["filled_test"] for w in self.windows)
        # Tháng test của 30 cửa sổ phủ 1976-07..2006-06; ô thiếu trong 1971-07..1976-06 chỉ thuộc train W1.
        w1 = slice_window(returns, self.windows[0], mask)
        self.assertEqual(w1["filled_train"], 36)
        self.assertEqual(total_test + w1["filled_train"], 136)
        filled = slice_window(returns, self.windows[0], mask)["R_train"][mask.loc["1971-07":"1976-06"].to_numpy()]
        self.assertTrue((filled == 0).all())

    def test_no_leakage_weights_independent_of_test_data(self):
        returns, mask, _ = self.ff100
        w = self.windows[0]
        s = slice_window(returns, w, mask)
        P1 = PortfolioProblem(s["R_train"])
        perturbed = returns.copy()
        perturbed.loc[pd.Period(w.test_start, "M"):pd.Period(w.test_end, "M")] += 0.5
        s2 = slice_window(perturbed, w, mask)
        np.testing.assert_array_equal(s["R_train"], s2["R_train"])
        P2 = PortfolioProblem(s2["R_train"])
        self.assertEqual((P1.rho, P1.L), (P2.rho, P2.L))
        z = np.linspace(-1, 1, 100)
        np.testing.assert_array_equal(P1.project(z), P2.project(z))


class MetricTests(unittest.TestCase):
    def test_oos_return_formula_is_monthly_rebalanced(self):
        R = np.array([[0.1, -0.1], [0.0, 0.2]])
        x = np.array([0.25, 0.75])
        np.testing.assert_allclose(pm.oos_returns(R, x), [0.025 - 0.075, 0.15])

    def test_annualization_and_sharpe(self):
        r = np.array([0.01, 0.03, -0.02, 0.02])
        p = pm.performance(r)
        self.assertAlmostEqual(p["annual_return"], 12 * r.mean())
        self.assertAlmostEqual(p["annual_volatility"], np.sqrt(12) * r.std(ddof=1))
        self.assertAlmostEqual(p["sharpe_m_over_sigma"], p["annual_return"] / p["annual_volatility"])
        self.assertAlmostEqual(p["final_wealth"], np.prod(1 + r))
        self.assertIsNone(pm.performance(np.array([0.01, 0.01]))["sharpe_m_over_sigma"])

    def test_turnover_target_vs_trading(self):
        R = np.array([[0.10, 0.0], [0.0, 0.0], [0.0, 0.0]])
        x = np.array([0.5, 0.5])
        t = pm.turnover([x, x, x], R)
        drift = np.array([0.55, 0.5]) / 1.05
        self.assertAlmostEqual(t["trading_turnover_total"], np.abs(x - drift).sum())
        self.assertEqual(t["target_turnover_total"], 0.0)  # mục tiêu không đổi nhưng vẫn phải giao dịch
        y = np.array([1.0, 0.0])
        t2 = pm.turnover([x, y], np.zeros((2, 2)))
        self.assertAlmostEqual(t2["target_turnover_total"], 1.0)
        self.assertAlmostEqual(t2["trading_turnover_total"], 1.0)

    def test_equal_weight_benchmark_herfindahl_active(self):
        x = np.full(48, 1 / 48)
        self.assertAlmostEqual(pm.herfindahl(x), 1 / 48)
        self.assertEqual(pm.n_active(x), 48)
        self.assertEqual(pm.n_active(np.array([0.5, 0.5, 1e-7])), 2)
        R = np.random.default_rng(0).normal(0.01, 0.05, (12, 48))
        np.testing.assert_allclose(pm.oos_returns(R, x), R.mean(axis=1))


class RunnerTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        rng = np.random.default_rng(11)
        cls.P = PortfolioProblem(rng.normal(0.01, 0.05, (60, 12)))
        cls.R_test = rng.normal(0.01, 0.05, (12, 12))
        cls.ref = reference_solution(cls.P.R, cls.P.mean_returns, cls.P.rho)

    def stop(self, case, tol=1e-5, max_iter=100000):
        return dict(name=f"case{case}", case=case, tol=tol, strict=True, max_iter=max_iter)

    def test_final_projection_makes_feasible_and_keeps_raw_status(self):
        row, x_raw, x_port, r = run_one(self.P, self.R_test, "Tseng", CONFIG, self.stop(3), self.ref)
        self.assertTrue(row["official"])
        self.assertLess(row["r_feas_portfolio"], 1e-12)
        self.assertAlmostEqual(row["projection_correction_norm"], np.linalg.norm(x_port - x_raw))
        np.testing.assert_allclose(r, self.R_test @ x_port)
        self.assertLess(abs(row["objective_gap_portfolio"]), 1e-6)

    def test_case2_zero_iterations_not_optimal(self):
        row, *_ = run_one(self.P, self.R_test, "FBM", CONFIG, self.stop(2), self.ref)
        self.assertEqual(row["iterations"], 0)
        self.assertTrue(row["zero_iteration_stop"])
        self.assertFalse(row["optimality_met"])
        self.assertFalse(row["official"])

    def test_max_iter_failure_is_not_official(self):
        row, *_ = run_one(self.P, self.R_test, "IRFBSM", CONFIG, self.stop(3, max_iter=3), self.ref)
        self.assertEqual(row["status"], "max_iter")
        self.assertFalse(row["official"])

    def test_reproducible(self):
        a = run_one(self.P, self.R_test, "IRFBSM_relaxed_mu", CONFIG, self.stop(3), self.ref, repeats=2)
        b = run_one(self.P, self.R_test, "IRFBSM_relaxed_mu", CONFIG, self.stop(3), self.ref)
        self.assertTrue(a[0]["reproducible_across_repeats"])
        np.testing.assert_array_equal(a[1], b[1])
        self.assertEqual(a[0]["iterations"], b[0]["iterations"])


if __name__ == "__main__":
    unittest.main()
