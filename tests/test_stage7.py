"""Giai đoạn 7: cấu hình FF100, dữ liệu thiếu theo cửa sổ, nghiệm không duy nhất."""
import json
import unittest
from pathlib import Path

import numpy as np
import pandas as pd

from experiments.analyze_stage6 import face_uniqueness
from experiments.portfolio_data import load_dataset
from experiments.reference_solver import reference_solution
from experiments.rolling_window import make_windows, slice_window
from portfolio_model import PortfolioProblem


class ConfigTests(unittest.TestCase):
    def test_stage7_equals_stage6_except_dataset(self):
        c6 = json.loads(Path("configs/stage_06.json").read_text(encoding="utf-8"))
        c7 = json.loads(Path("configs/stage_07.json").read_text(encoding="utf-8"))
        self.assertEqual(c7["datasets"], ["FF100"])
        for k in set(c6) | set(c7):
            if k not in ("stage", "datasets", "scope"):
                self.assertEqual(c6.get(k), c7.get(k), k)
        self.assertEqual(c7["relaxed_mu"], {"c": 0.5, "p": 1.1})
        self.assertEqual(c7["irfbsm"], {"mu": 0.5, "theta": 0.8, "alpha": 0.1})
        self.assertEqual(c7["steps"]["IRFBSM_relaxed_mu"]["gamma_multiplier"], 1)


class MissingDataTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.data, cls.mask, _ = load_dataset("FF100")

    def test_affected_assets_and_windows(self):
        affected, with_fill = set(), []
        for w in make_windows():
            s = slice_window(self.data, w, self.mask)
            tr = self.mask.loc[pd.Period(w.train_start, "M"):pd.Period(w.test_end, "M")]
            affected |= {c for c in tr.columns if tr[c].any()}
            if s["filled_train"] or s["filled_test"]:
                with_fill.append(w.window_id)
            # dữ liệu đã điền phải bằng 0 đúng tại vị trí mask
            m = self.mask.loc[pd.Period(w.train_start, "M"):pd.Period(w.train_end, "M")].to_numpy()
            self.assertTrue((s["R_train"][m] == 0).all())
        self.assertEqual(affected, {"ME7 BM10", "ME10 BM8", "ME10 BM9", "BIG HiBM"})
        self.assertIn("W1", with_fill)
        self.assertLess(len(with_fill), 30)  # có cả cửa sổ không bị điền

    def test_rank_deficient_but_feasible_and_projection_works(self):
        s = slice_window(self.data, make_windows()[0], self.mask)
        P = PortfolioProblem(s["R_train"])
        self.assertEqual(np.linalg.matrix_rank(P.R), 60)
        x = P.project(np.random.default_rng(0).normal(size=100))
        self.assertLess(abs(x.sum() - 1) + abs(P.mean_returns @ x - P.rho), 1e-12)


class UniquenessTests(unittest.TestCase):
    def test_rank_deficient_problem_can_still_have_unique_solution(self):
        rng = np.random.default_rng(3)
        R = rng.normal(0.01, 0.05, (20, 40))  # rank 20 < 40
        P = PortfolioProblem(R)
        ref = reference_solution(P.R, P.mean_returns, P.rho)
        self.assertFalse(ref["unique"])  # chỉ là nhãn rank, không phải chứng nhận
        u = face_uniqueness(ref["best"]["x"], P.R, P.mean_returns, P.rho)
        self.assertLess(u["support_size"], 20)
        self.assertEqual(u["face_nullity"], 0)

    def test_duplicated_asset_gives_non_unique_solution(self):
        rng = np.random.default_rng(4)
        R = rng.normal(0.01, 0.05, (30, 6))
        R = np.column_stack([R, R[:, 0]])  # tài sản 7 trùng tài sản 1
        P = PortfolioProblem(R)
        x = reference_solution(P.R, P.mean_returns, P.rho)["best"]["x"]
        self.assertGreater(x[0] + x[6], 1e-3)  # tài sản trùng được chọn: tách tỷ trọng tùy ý giữa hai bản
        y = x.copy()
        y[0], y[6] = (x[0] + x[6]) / 2, (x[0] + x[6]) / 2
        self.assertAlmostEqual(P.f(x), P.f(y), places=12)
        u = face_uniqueness(y, P.R, P.mean_returns, P.rho)
        self.assertGreaterEqual(u["face_nullity"], 1)
        self.assertFalse(u["unique_certified"])


if __name__ == "__main__":
    unittest.main()
