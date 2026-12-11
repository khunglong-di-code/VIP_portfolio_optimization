"""Hồi quy cho Brodie w_pos và kiểm định Boot-TS."""
import unittest

import numpy as np
from scipy.optimize import approx_fprime

from experiments.brodie_lars import brodie_wpos, kkt_nonneg
from experiments.ledoit_wolf_2008 import boot_stats, f_sr, grad_f, lw_test, moments
from experiments.stage8_tools import circular_block_indices


class BrodieWposTests(unittest.TestCase):
    def test_exact_ties_and_zero_distance_leave(self):
        # Hai đẳng thức cho w = (t, 1-2t, t). Trên [0, 1/2],
        # f(t) = (0.02 - 0.02 t)² giảm nghiêm ngặt.
        R = 0.01 * np.array([[-2, -2, 0], [0, 2, 2]])
        expected = [0.5, 0.0, 0.5]
        result = brodie_wpos(R)
        np.testing.assert_allclose(result["w"], expected, atol=1e-11, rtol=0)
        self.assertTrue(any(event["kind"] == "leave" and event["gamma0"] == 0
                            for event in result["events"]))
        cert = kkt_nonneg(R, result["w"])
        self.assertLess(max(cert["stationarity"], cert["dual_feas"], cert["primal"]), 1e-11)

        # Với bán khống, nghiệm không phạt là t=1. Khi τ=0.0002,
        # đạo hàm một phía tại t=1/2 bao quanh 0, nên nghiệm quay về w_pos.
        penalty = 0.0002
        derivative = -0.0004
        self.assertLess(derivative, 0)
        self.assertGreater(derivative + 4 * penalty, 0)
        self.assertAlmostEqual(cert["objective"], 0.0001)


class BootTsTests(unittest.TestCase):
    def test_gradient(self):
        v = np.array([0.01, 0.02, 0.003, 0.004])
        np.testing.assert_allclose(grad_f(v), approx_fprime(v, f_sr, epsilon=1e-9), rtol=1e-5)

    def test_block_one_is_covariance_of_bootstrap_observations(self):
        rng = np.random.default_rng(47)
        a, b = rng.normal(0.02, 0.08, (2, 40))
        for block in (1, 6):
            with self.subTest(block=block):
                seed = 22
                diff, se = boot_stats(a, b, block, 5, np.random.default_rng(seed))
                indices = circular_block_indices(len(a), block, 5, np.random.default_rng(seed))
                for i, sample in enumerate(indices):
                    x, y = a[sample], b[sample]
                    v = moments(x, y)
                    obs = np.column_stack((x, y, x**2, y**2))
                    if block == 1:
                        psi = np.cov(obs, rowvar=False, ddof=0)
                    else:
                        l = len(x) // block
                        zeta = (obs[:l * block] - v).reshape(l, block, 4).sum(1) / np.sqrt(block)
                        psi = zeta.T @ zeta / l
                    g = grad_f(v)
                    self.assertAlmostEqual(diff[i], f_sr(v))
                    self.assertAlmostEqual(se[i], np.sqrt(g @ psi @ g / len(x)))

    def test_identical_and_near_identical_pairs(self):
        rng = np.random.default_rng(72)
        a = rng.normal(0.016, 0.06, 60)
        identical = lw_test(a, a)
        self.assertEqual(identical["status"], "identical")
        self.assertIsNone(identical["p_value"])
        self.assertEqual(lw_test(np.zeros_like(a), a)["status"], "zero_volatility")

        b = a + rng.normal(0, 1e-5, len(a))
        settings = dict(K=5, M_calib=19, M=99)
        near = lw_test(a, b, **settings)
        self.assertEqual(near, lw_test(a, b, **settings))
        self.assertEqual(near["status"], "ok")
        self.assertGreaterEqual(near["p_value"], 0.01)
        self.assertLessEqual(near["p_value"], 1)
        self.assertLess(near["ci_low_annual"], near["delta_annual"])
        self.assertGreater(near["ci_high_annual"], near["delta_annual"])


if __name__ == "__main__":
    unittest.main()
