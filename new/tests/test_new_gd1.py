"""Kiểm thử GĐ1 đợt NEW. Chạy từ gốc repo:
    .venv/bin/python -B -m unittest discover -s new/tests -t . -v  (new/, new/src, new/tests có __init__.py)
"""
import unittest

import numpy as np
import pandas as pd

from experiments.rolling_window import Window
from new.src import metrics as mt
from new.src import rolling as rl


class TestBuyAndHold(unittest.TestCase):
    def test_hand_computed(self):
        R = np.array([[0.10, 0.00], [0.00, 0.10]])
        x = np.array([0.5, 0.5])
        r = mt.buy_and_hold_returns(R, x)
        # Tháng 1: 0.05. Trọng số trôi: (0.55, 0.5)/1.05. Tháng 2: 0.5/1.05*0.10.
        np.testing.assert_allclose(r, [0.05, 0.05 / 1.05])
        # Giá trị cuối = Σ x_i ∏(1+R_i)
        self.assertAlmostEqual(np.prod(1 + r), 0.5 * 1.1 + 0.5 * 1.1)

    def test_equals_fixed_weight_for_single_month(self):
        R = np.array([[0.02, -0.01, 0.03]])
        x = np.array([0.2, 0.3, 0.5])
        self.assertAlmostEqual(mt.buy_and_hold_returns(R, x)[0], float(R[0] @ x))

    def test_input_not_mutated(self):
        x = np.array([0.5, 0.5]); x0 = x.copy()
        mt.buy_and_hold_returns(np.array([[0.1, 0.2]]), x)
        np.testing.assert_array_equal(x, x0)


class TestMetrics(unittest.TestCase):
    def test_performance(self):
        r = np.array([0.01, 0.03])
        p = mt.performance(r)
        self.assertAlmostEqual(p["m"], 0.24)
        self.assertAlmostEqual(p["sigma"], np.sqrt(12) * np.std(r, ddof=1))

    def test_zero_vol_undefined(self):
        self.assertIsNone(mt.performance(np.full(12, 0.01))["sharpe"])

    def test_turnover_and_initial(self):
        self.assertAlmostEqual(mt.target_turnover([0.5, 0.5, 0], [0, 0.5, 0.5]), 0.5)
        self.assertAlmostEqual(mt.target_turnover(np.full(4, .25), np.zeros(4)), 0.5)

    def test_utility_matches_son_table(self):
        # Sơn Bảng 3.5/3.9: m=23.12%, σ=13.92% -> U=21.18%. Dựng chuỗi có đúng m, σ.
        z = np.tile([1.0, -1.0], 30)
        r = 0.2312 / 12 + z * 0.1392 / np.sqrt(12) / np.std(z, ddof=1)
        self.assertAlmostEqual(100 * mt.period_utility(r), 21.18, places=2)
        # Naive: phí mua ban đầu 0.5 * 50bps chia 5 năm = 0.05 điểm %.
        self.assertAlmostEqual(100 * (mt.period_utility(r) - mt.period_utility_net(r, [0.5], 0.005, 5)), 0.05)


class TestUniverse(unittest.TestCase):
    def setUp(self):
        idx = pd.period_range("2000-01", periods=72, freq="M")
        rng = np.random.default_rng(0)
        self.R = pd.DataFrame(rng.normal(0, .05, (72, 3)), index=idx, columns=["a", "b", "c"])
        self.M = pd.DataFrame(False, index=idx, columns=["a", "b", "c"])
        self.w = Window("W1", "2000-01", "2004-12", "2005-01", "2005-12")

    def test_exclude_train_sentinel(self):
        self.M.loc[pd.Period("2001-03", "M"), "b"] = True
        wd = rl.slice_window(self.R, self.M, "X", self.w)
        self.assertEqual(wd.assets, ["a", "c"])
        self.assertEqual(wd.excluded, ["b"])
        self.assertEqual(wd.R_train.shape, (60, 2))

    def test_test_sentinel_does_not_change_universe(self):
        self.M.loc[pd.Period("2005-03", "M"), "b"] = True
        wd = rl.slice_window(self.R, self.M, "X", self.w)
        self.assertEqual(wd.assets, ["a", "b", "c"])
        self.assertEqual(wd.sentinel_test_used, 1)

    def test_train_unchanged_when_test_altered(self):
        wd1 = rl.slice_window(self.R, self.M, "X", self.w)
        R2 = self.R.copy(); R2.loc["2005-01":] = 9.0
        M2 = self.M.copy(); M2.loc["2005-01":] = True
        wd2 = rl.slice_window(R2, M2, "X", self.w)
        np.testing.assert_array_equal(wd1.R_train, wd2.R_train)
        self.assertEqual(wd1.assets, wd2.assets)


if __name__ == "__main__":
    unittest.main()
