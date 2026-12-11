"""Kiểm thử rà soát 9A: điều kiện (21) và nhãn nhóm; tỷ lệ lời gọi toán tử."""
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT), str(ROOT / "experiments")]
from stage9a_review import group  # noqa: E402

OUT = ROOT / "results" / "stage09a_review_20261211"


class TestGroups(unittest.TestCase):
    def test_c1_p11_group_A(self):
        g = group(0.5, 0.8, 0.1, 1.0, 1.1)
        self.assertAlmostEqual(g["mu_eff_upper"], 0.5 + 2 ** -1.1)
        self.assertTrue(g["cond_mu_below_1"] and g["cond_C_gt_bound"])
        self.assertEqual(g["group_recomputed"], "A")

    def test_both_conditions_needed(self):
        g = group(0.5, 0.8, 0.1, 2.0, 1.5)  # C > bound nhưng mu_eff_upper > 1
        self.assertTrue(g["cond_C_gt_bound"]); self.assertFalse(g["cond_mu_below_1"])
        self.assertEqual(g["group_recomputed"], "B_exploratory")
        self.assertEqual(group(0.5, 0.8, 0.1, 0, 2)["group_recomputed"], "A")

    @unittest.skipUnless((OUT / "complete.json").exists(), "9A chưa chạy")
    def test_outputs(self):
        import pandas as pd
        G = pd.read_csv(OUT / "table1_parameter_groups_recomputed.csv")
        self.assertTrue(G.match.all())
        C = pd.read_csv(OUT / "table2_operator_calls_per_iteration.csv")
        irf = C[C.algorithm.str.startswith("IRFBSM") & (C.stop_run == "case3_1e-5")]
        self.assertTrue((irf.B_main_per_iter_min == 2).all() and (irf.prox_main_per_iter_max == 1).all())
        self.assertTrue((irf.extra_B_minus_iter_min == 1).all())  # kiểm tra dừng: iterations+1 lần


if __name__ == "__main__":
    unittest.main()
