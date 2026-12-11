"""Kiểm thử Giai đoạn 8C/8D/8E: bootstrap ghép cặp, p-value/CI, Holm, JK–Memmel, chi phí giao dịch."""
import json
import sys
import unittest
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT), str(ROOT / "experiments")]
import stage8_tools as st  # noqa: E402
import portfolio_metrics as pm  # noqa: E402


class TestStats(unittest.TestCase):
    def test_msr_convention(self):
        r = np.array([0.01, 0.03, -0.02, 0.04])
        self.assertAlmostEqual(st.msr(r), 12 * r.mean() / (np.sqrt(12) * r.std(ddof=1)))

    def test_block_indices(self):
        idx = st.circular_block_indices(10, 4, 3, np.random.default_rng(0))
        self.assertEqual(idx.shape, (3, 10))
        for row in idx:  # khối liên tiếp có quấn vòng
            self.assertTrue(np.all((np.diff(row[:4]) % 10) == 1))
        self.assertTrue(((idx >= 0) & (idx < 10)).all())

    def test_bootstrap_identical_series(self):
        r = np.random.default_rng(1).normal(0.01, 0.04, 120)
        res = st.paired_block_bootstrap(r, r, 6, 500, 0)
        self.assertEqual(res["diff"], 0.0)
        self.assertEqual(res["p_value"], 1.0)  # Δ*=0 nên |Δ*-0| >= 0 với mọi lượt
        self.assertEqual(res["ci_low"], 0.0)

    def test_bootstrap_detects_large_difference_and_seed(self):
        rng = np.random.default_rng(2)
        z = rng.normal(0, 0.04, 360)
        a, b = z + 0.02, z + rng.normal(0, 0.01, 360)
        r1 = st.paired_block_bootstrap(a, b, 12, 2000, 7)
        r2 = st.paired_block_bootstrap(a, b, 12, 2000, 7)
        self.assertEqual(r1, r2)
        self.assertLess(r1["p_value"], 0.01)
        self.assertTrue(r1["ci_low"] < r1["diff"] < r1["ci_high"] and r1["ci_low"] > 0)

    def test_bootstrap_size_under_null(self):
        # tỷ lệ bác bỏ dưới H0 (cùng phân phối, độc lập) không quá lớn
        rej = 0
        for s in range(40):
            rng = np.random.default_rng(100 + s)
            rej += st.paired_block_bootstrap(rng.normal(.01, .04, 240), rng.normal(.01, .04, 240), 6, 400, s)["p_value"] < 0.05
        self.assertLessEqual(rej, 6)

    def test_holm(self):
        np.testing.assert_allclose(st.holm([0.01, 0.04, 0.03, 0.2]), [0.04, 0.09, 0.09, 0.2])
        self.assertTrue((st.holm([0.6, 0.9]) <= 1).all())

    def test_jkm_symmetric(self):
        rng = np.random.default_rng(3)
        a, b = rng.normal(.01, .04, 200), rng.normal(.008, .05, 200)
        x, y = st.jobson_korkie_memmel(a, b), st.jobson_korkie_memmel(b, a)
        self.assertAlmostEqual(x["z"], -y["z"]); self.assertAlmostEqual(x["p_value"], y["p_value"])


class TestCosts(unittest.TestCase):
    def setUp(self):
        rng = np.random.default_rng(4)
        self.R = rng.normal(0.01, 0.05, (24, 5))
        self.targets = [rng.dirichlet(np.ones(5)) for _ in range(2) for _ in range(12)]

    def test_zero_cost_equals_gross(self):
        net, tau = st.net_returns(self.targets, self.R, 0.0)
        np.testing.assert_allclose(net, [x @ r for x, r in zip(self.targets, self.R)])
        self.assertEqual(tau[0], 0.0)
        self.assertAlmostEqual(tau.sum(), pm.turnover(self.targets, self.R)["trading_turnover_total"])

    def test_hand_computed_month(self):
        c = 0.0025
        net, tau = st.net_returns(self.targets, self.R, c)
        x0, x1, r0, r1 = self.targets[0], self.targets[1], self.R[0], self.R[1]
        drift = x0 * (1 + r0) / (1 + x0 @ r0)
        t = np.abs(x1 - drift).sum()
        self.assertAlmostEqual(tau[1], t)
        self.assertAlmostEqual(net[1], (1 - c * t) * (1 + x1 @ r1) - 1)

    def test_wealth_compounds_monthly(self):
        net, tau = st.net_returns(self.targets, self.R, 0.005)
        gross = np.array([x @ r for x, r in zip(self.targets, self.R)])
        w = np.prod(1 + net)
        self.assertAlmostEqual(w, np.prod((1 - 0.005 * tau) * (1 + gross)))
        self.assertLess(w, np.prod(1 + gross))  # không trừ tổng phí năm vào wealth cuối kỳ
        self.assertNotAlmostEqual(w, np.prod(1 + gross) - 0.005 * tau.sum())

    def test_buy_and_hold_target_no_cost(self):
        # mục tiêu = trọng số trôi => không giao dịch, không phí
        x = np.full(3, 1 / 3); R = np.array([[0.1, 0.0, -0.05], [0.02, 0.01, 0.0]])
        t1 = pm.drifted_weights(x, R[0])
        net, tau = st.net_returns([x, t1], R, 0.01)
        self.assertAlmostEqual(tau[1], 0.0)


def _run(name):
    return ROOT / "results" / name


class TestOutputs(unittest.TestCase):
    @unittest.skipUnless((_run("stage08c_tests_20261211") / "complete.json").exists(), "8C chưa chạy")
    def test_8c(self):
        import pandas as pd
        d = _run("stage08c_tests_20261211")
        self.assertEqual(json.loads((d / "complete.json").read_text())["stage"], "8C")
        T = pd.read_csv(d / "tables" / "table1_sharpe_tests.csv")
        self.assertEqual(len(T), 8)
        self.assertTrue(((T.p_value > 0) & (T.p_value <= 1)).all())
        self.assertTrue((T.p_holm_all8 >= T.p_value).all())

    @unittest.skipUnless((_run("stage08d_sensitivity_20261211") / "complete.json").exists(), "8D chưa chạy")
    def test_8d_c0_reproduces_irfbsm(self):
        import pandas as pd
        d = _run("stage08d_sensitivity_20261211")
        self.assertEqual(json.loads((d / "complete.json").read_text())["stage"], "8D")
        chk = pd.read_csv(d / "tables" / "table1_c0_reproduces_irfbsm.csv")
        self.assertEqual(len(chk), 10)
        self.assertTrue(chk.match.all())
        raw = pd.read_csv(d / "tables" / "table0_raw_runs.csv")
        self.assertEqual(len(raw), 2 * 5 * (1 + 5 * 4))

    @unittest.skipUnless((_run("stage08e_missing_costs_20261211") / "complete.json").exists(), "8E chưa chạy")
    def test_8e(self):
        import pandas as pd
        d = _run("stage08e_missing_costs_20261211")
        self.assertEqual(json.loads((d / "complete.json").read_text())["stage"], "8E")
        T = pd.read_csv(d / "tables" / "table1_costs.csv")
        b = pd.read_csv(_run("stage08b_benchmarks_20261211") / "tables" / "table1_financial_all.csv")
        z = T[(T.cost_bps == 0) & (T.policy == "fill_zero")].merge(b, on=["dataset", "strategy"])
        np.testing.assert_allclose(z.net_wealth, z.final_wealth, rtol=1e-12)  # 0 bps khớp 8B
        np.testing.assert_allclose(z.annual_trading_turnover_x, z.annual_trading_turnover_y, rtol=1e-12)
        for _, g in T.groupby(["dataset", "policy", "strategy"]):
            self.assertTrue(np.all(np.diff(g.sort_values("cost_bps").net_wealth) < 0))
        U = pd.read_csv(d / "tables" / "table2_ff100_drop_universe.csv")
        self.assertEqual(len(U), 30)
        self.assertTrue((U.n_universe <= 100).all() and (U.n_universe >= 96).all())


class TestUniverseNoLookAhead(unittest.TestCase):
    def test_universe_uses_train_only(self):
        import pandas as pd
        from portfolio_data import load_dataset
        from rolling_window import make_windows
        _, mask, _ = load_dataset("FF100", ROOT)
        w = make_windows()[23]  # W24: train không thiếu, test có thiếu
        tr = pd.period_range(w.train_start, w.train_end, freq="M")
        te = pd.period_range(w.test_start, w.test_end, freq="M")
        self.assertFalse(mask.loc[tr].any().any())
        self.assertTrue(mask.loc[te].any().any())  # universe vẫn đủ 100 tài sản vì quyết định chỉ dựa train


if __name__ == "__main__":
    unittest.main()
