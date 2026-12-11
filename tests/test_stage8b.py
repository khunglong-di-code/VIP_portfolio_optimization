"""Kiểm thử Giai đoạn 8B: GMV, IVP, Ledoit–Wolf, không rò rỉ, tái sử dụng kết quả lịch sử."""
import json
import sys
import unittest
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT), str(ROOT / "experiments")]
import financial_benchmarks as fb  # noqa: E402

RUN = ROOT / "results" / "stage08b_benchmarks_20261211"


class TestBenchmarks(unittest.TestCase):
    def setUp(self):
        self.R = np.random.default_rng(0).normal(0.01, 0.05, size=(60, 8))

    def test_ledoit_wolf_matches_loop_definition(self):
        R = self.R
        Xc = R - R.mean(0)
        T, N = Xc.shape
        S = Xc.T @ Xc / T
        m = np.trace(S) / N
        d2 = np.linalg.norm(S - m * np.eye(N), "fro") ** 2 / N
        b2bar = sum(np.linalg.norm(np.outer(x, x) - S, "fro") ** 2 / N for x in Xc) / T ** 2
        delta = min(b2bar, d2) / d2
        lw = fb.ledoit_wolf(R)
        self.assertAlmostEqual(lw["delta"], delta, places=12)
        np.testing.assert_allclose(lw["Sigma"], (1 - delta) * S + delta * m * np.eye(N), atol=1e-15)
        self.assertTrue(0 <= lw["delta"] <= 1)

    def test_gmv_two_asset_closed_form(self):
        # Σ chéo: nghiệm không bán khống x_i ∝ 1/σ_i^2
        rng = np.random.default_rng(1)
        Z = rng.normal(size=(400, 2))
        Z = (Z - Z.mean(0))
        Q, _ = np.linalg.qr(Z)  # cột trực chuẩn => covariance chéo
        R = Q * np.array([1.0, 2.0]) * np.sqrt(399)
        x, info = fb.solve_gmv(R)
        np.testing.assert_allclose(x, np.array([4.0, 1.0]) / 5.0, atol=1e-7)
        self.assertLess(info["kkt_max"], 1e-7)

    def test_gmv_kkt_and_feasibility(self):
        x, info = fb.solve_gmv(self.R)
        self.assertAlmostEqual(x.sum(), 1.0, places=9)
        self.assertGreaterEqual(x.min(), -1e-9)
        self.assertLess(info["kkt_max"], 1e-6)
        Sigma = fb.sample_cov(self.R)
        for _ in range(200):  # không điểm khả thi ngẫu nhiên nào tốt hơn
            y = np.random.default_rng(_).dirichlet(np.ones(8))
            self.assertGreaterEqual(y @ Sigma @ y, info["objective"] - 1e-12)

    def test_gmv_rank_deficient_no_inverse(self):
        R = np.random.default_rng(2).normal(0, 0.05, size=(20, 40))  # T < N
        x, info = fb.solve_gmv(R)
        self.assertLess(info["rank"], 40)
        self.assertAlmostEqual(x.sum(), 1.0, places=9)
        # T<N ngẫu nhiên: tồn tại danh mục long-only phương sai 0 => min = 0, nghiệm không duy nhất,
        # KKT tương đối không xác định (gradient ~0); kiểm tra objective đạt cận dưới 0 của dạng PSD.
        self.assertTrue(info["kkt_max"] < 1e-6 or abs(info["objective"]) < 1e-14)
        xs, si = fb.solve_gmv(R, shrink=True)
        self.assertGreater(si["min_eig"], 0)

    def test_ivp(self):
        w, _ = fb.ivp(self.R)
        s = self.R.std(0, ddof=1)
        np.testing.assert_allclose(w, (1 / s) / np.sum(1 / s))
        R = self.R.copy()
        R[:, 3] = 0.01
        with self.assertRaises(ValueError):
            fb.ivp(R)

    def test_no_look_ahead(self):
        import pandas as pd
        from portfolio_data import load_dataset
        from rolling_window import make_windows, slice_window
        returns, mask, _ = load_dataset("FF48", ROOT)
        w = make_windows()[0]
        a = slice_window(returns, w)
        r2 = returns.copy()
        r2.loc[pd.period_range(w.test_start, w.test_end, freq="M")] *= -3
        b = slice_window(r2, w)
        np.testing.assert_array_equal(fb.solve_gmv(a["R_train"])[0], fb.solve_gmv(b["R_train"])[0])
        np.testing.assert_array_equal(fb.ivp(a["R_train"])[0], fb.ivp(b["R_train"])[0])


@unittest.skipUnless((RUN / "complete.json").exists(), "chưa chạy GĐ8B")
class TestStage8BOutputs(unittest.TestCase):
    def test_metadata_and_reuse(self):
        import pandas as pd
        self.assertEqual(json.loads((RUN / "complete.json").read_text())["stage"], "8B")
        reuse = pd.read_csv(RUN / "tables" / "table4_reuse_consistency.csv")
        self.assertEqual(len(reuse), 16)
        self.assertTrue((reuse.n_months == 360).all())
        self.assertLess(reuse.max_abs_diff.max(), 1e-12)
        t = pd.read_csv(RUN / "tables" / "table1_financial_all.csv")
        self.assertEqual(len(t), 22)
        self.assertTrue((t.n_months == 360).all())
        W = pd.read_csv(RUN / "weights.csv.gz")
        A = W.drop(columns=["dataset", "window_id", "strategy"]).to_numpy()
        self.assertTrue(np.allclose(np.nansum(A, axis=1), 1, atol=1e-8))
        self.assertGreater(np.nanmin(A), -1e-8)


if __name__ == "__main__":
    unittest.main()
