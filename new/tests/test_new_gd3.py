"""Kiểm thử GĐ3 (turnover trôi giá, kinh tế theo giai đoạn, nhóm tham số, kiểm định)."""
import unittest

import numpy as np
import pandas as pd

from experiments.ledoit_wolf_2008 import lw_test
from new.src import economics as ec
from new.src import metrics as mt
from new.src.run_sensitivity import configs, param_condition
from new.src.sharpe_tests import significance


class TestDrift(unittest.TestCase):
    def test_drifted_weights_hand(self):
        R = np.array([[0.10, 0.0], [0.10, 0.0]])
        xd = ec.drifted_end_weights(R, np.array([0.5, 0.5]))
        np.testing.assert_allclose(xd, [1.21 / 2.21, 1.0 / 2.21])

    def test_drift_consistent_with_buy_and_hold(self):
        rng = np.random.default_rng(1)
        R = rng.normal(0.01, 0.05, (12, 5)); x = rng.dirichlet(np.ones(5))
        r = mt.buy_and_hold_returns(R, x)
        # Tỷ trọng trôi cuối kỳ = x∘∏(1+R) / ∏(1+r_p)
        np.testing.assert_allclose(ec.drifted_end_weights(R, x), x * np.prod(1 + R, 0) / np.prod(1 + r))


class TestTurnover(unittest.TestCase):
    def test_initial_and_drift_vs_target(self):
        idx = ["a", "b"]
        targets = pd.DataFrame([[0.5, 0.5], [0.5, 0.5]], index=["W1", "W2"], columns=idx)
        drifted = pd.DataFrame([[0.6, 0.4], [0.5, 0.5]], index=["W1", "W2"], columns=idx)
        T = ec.turnover_series(targets, drifted)
        self.assertAlmostEqual(T.to_trading[0], 0.5)              # mua ban đầu ½‖x₁‖₁
        self.assertAlmostEqual(T.to_target[1], 0.0)               # (3.1) của Sơn: Naive = 0
        self.assertAlmostEqual(T.to_trading[1], 0.1)              # ½(|0.5−0.6|+|0.5−0.4|)
        self.assertEqual(list(T.kind), ["initial", "rebalance"])

    def test_asset_leaving_universe_is_sold(self):
        targets = pd.DataFrame([[0.5, 0.5, 0.0], [0.5, 0.0, 0.5]], index=["W1", "W2"], columns=list("abc"))
        drifted = pd.DataFrame([[0.5, 0.5, 0.0], [0.5, 0.0, 0.5]], index=["W1", "W2"], columns=list("abc"))
        self.assertAlmostEqual(ec.turnover_series(targets, drifted).to_trading[1], 0.5)


class TestPeriodEconomics(unittest.TestCase):
    def test_costs_and_full_mean(self):
        periods = [("2000-01", "2000-12"), ("2001-01", "2001-12"), ("2000-01", "2001-12")]
        dates = [f"2000-{m:02d}" for m in range(1, 13)] + [f"2001-{m:02d}" for m in range(1, 13)]
        wins = ["W1"] * 12 + ["W2"] * 12
        rng = np.random.default_rng(2)
        r = rng.normal(0.01, 0.03, 24)
        to = pd.Series({"W1": 0.5, "W2": 0.2})
        E = ec.period_economics(r, dates, wins, to, periods, 0.005, 2.0)
        p1 = mt.performance(r[:12])
        self.assertAlmostEqual(E.U_gross[0], p1["m"] - p1["sigma"] ** 2)
        self.assertAlmostEqual(E.m_net[0], p1["m"] - 0.005 * 0.5)
        self.assertAlmostEqual(E.m_net[1], mt.performance(r[12:])["m"] - 0.005 * 0.2)
        self.assertAlmostEqual(E.U_gross[2], E.U_gross[:2].mean())   # toàn kỳ = TB các giai đoạn
        self.assertAlmostEqual(E.m[2], mt.performance(r)["m"])        # m toàn kỳ tính lại trực tiếp
        self.assertAlmostEqual(E.m_net[2], E.m[2] - 0.005 * 0.7 / 2)

    def test_gain(self):
        self.assertAlmostEqual(ec.utility_gain(0.15, 0.12), 25.0)
        self.assertIsNone(ec.utility_gain(0.1, -0.02))


class TestSensitivityHelpers(unittest.TestCase):
    def test_grid(self):
        self.assertEqual(len(configs(dict(c_grid=[0, .1, .5, 1], c_fixed_p=1.1, p_grid=[1.1, 1.5, 2, 3], p_fixed_c=.5))), 7)

    def test_condition(self):
        a = param_condition(0.8, 0.5, 0.1, 1.0, 1.1)
        self.assertAlmostEqual(a["mu_max"], 0.5 + 2 ** -1.1)
        self.assertEqual(a["group"], "A")
        self.assertEqual(param_condition(0.8, 0.5, 0.1, 2.0, 1.1)["group"][0], "B")  # μ_max ≥ 1
        self.assertEqual(param_condition(0.8, 0.5, 0.0, 0.0, 2.0)["group"], "A")


class TestStatistics(unittest.TestCase):
    def test_identical_series_degenerate(self):
        r = np.random.default_rng(3).normal(0.01, 0.04, 60)
        self.assertEqual(lw_test(r, r.copy(), K=2, M_calib=9, M=19)["status"], "identical")

    def test_significance_marks(self):
        self.assertEqual(significance(0.004), "**")
        self.assertEqual(significance(0.03), "*")
        self.assertEqual(significance(0.3), "")
        self.assertEqual(significance(None), "—")


if __name__ == "__main__":
    unittest.main()
