"""Ưu tiên hồi quy c=0 và quy tắc nới lỏng mu; tất cả bài toán N=2."""
import unittest
import numpy as np

from IRFBSM import irfbsm
from IRFBSM_relaxed_mu import irfbsm_relaxed_mu


class RelaxedMuTests(unittest.TestCase):
    def parameters(self, **changes):
        kw = dict(x_minus1=np.array([1.2, -1.8]), x0=np.array([1., -2.]),
                  B=lambda x: np.array([1., 3.])*x-np.array([0.1, -0.2]),
                  prox=lambda z, g: z/(1+0.2*g), gamma=1.2,
                  theta=0.8, mu=0.5, alpha=0.1, max_iter=80, tol=1e-12,
                  iter_list=tuple(range(81)))
        kw.update(changes)
        return kw

    def compare_c_zero(self, **changes):
        kw = self.parameters(**changes)
        original = irfbsm(**kw)
        relaxed = irfbsm_relaxed_mu(**kw, c=0)
        for key in ("iterations", "converged", "stop_reason", "n_B", "n_prox"):
            self.assertEqual(original[key], relaxed[key])
        np.testing.assert_array_equal(original["x"], relaxed["x"])
        self.assertEqual(original["residual"], relaxed["residual"])
        for key in ("res", "residual_history", "gamma_history", "gamma_used_history", "gamma_next_history"):
            self.assertEqual(original[key].keys(), relaxed[key].keys())
            for k in original[key]:
                np.testing.assert_array_equal(original[key][k], relaxed[key][k])
        self.assertTrue(all(v == 0 for v in relaxed["mu_k_history"].values()))
        self.assertTrue(all(v == kw["mu"] for v in relaxed["mu_history"].values()))
        return original

    def test_c_zero_every_iterate_adaptive_step(self):
        r = self.compare_c_zero()
        self.assertLess(r["gamma_next_history"][1], 1.2)

    def test_c_zero_small_constant_step(self):
        r = self.compare_c_zero(gamma=0.01)
        self.assertTrue(all(g == 0.01 for g in r["gamma_history"].values()))

    def test_c_zero_l1_prox(self):
        self.compare_c_zero(prox=lambda z, g: np.sign(z)*np.maximum(np.abs(z)-0.1*g, 0))

    def test_c_zero_zero_denominator(self):
        self.compare_c_zero(B=lambda x: np.zeros_like(x))

    def test_c_zero_initial_solution(self):
        r = self.compare_c_zero(x_minus1=np.zeros(2), x0=np.zeros(2), B=lambda x: x)
        self.assertTrue(r["converged"])
        self.assertEqual(r["iterations"], 1)

    def test_c_zero_noninitial_tolerance_stop(self):
        # Kiểm tra số vòng dừng thực sự tại nghiệm khác điểm đầu.
        r = self.compare_c_zero(gamma=0.2, max_iter=200, tol=1e-9,
                                iter_list=tuple(range(201)))
        self.assertTrue(r["converged"])
        self.assertGreater(r["iterations"], 1)
        self.assertEqual(r["stop_reason"], "step_tolerance")

    def test_c_zero_max_iter(self):
        r = self.compare_c_zero(max_iter=1)
        self.assertFalse(r["converged"])
        self.assertEqual(r["stop_reason"], "max_iter")

    def test_one_step_independent_calculation(self):
        kw = self.parameters(max_iter=1, store_y=True)
        c, p = 0.8, 2.0
        x, old, g = kw["x0"], kw["x_minus1"], kw["gamma"]
        w = x+0.1*(x-old)
        Bw = np.array([1., 3.])*w-np.array([0.1, -0.2])
        y = (w-g*Bw)/(1+0.2*g)
        By = np.array([1., 3.])*y-np.array([0.1, -0.2])
        expected = 0.2*w+0.8*y+0.8*g*(Bw-By)
        mu_k = c/2**p
        next_gamma = min(g, (0.5+mu_k)*np.linalg.norm(w-y)/np.linalg.norm(Bw-By))
        r = irfbsm_relaxed_mu(**kw, c=c, p=p)
        np.testing.assert_allclose(r["x"], expected, rtol=0, atol=1e-15)
        np.testing.assert_array_equal(r["y_history"][1], y)
        self.assertEqual(r["mu_k_history"][1], mu_k)
        self.assertEqual(r["mu_history"][1], 0.5+mu_k)
        self.assertEqual(r["gamma_used_history"][1], g)
        self.assertEqual(r["gamma_next_history"][1], next_gamma)
        self.assertEqual(r["gamma_history"][1], next_gamma)
        self.assertAlmostEqual(r["residual"], np.linalg.norm(expected-x))

    def test_monotone_positive_finite_gamma(self):
        for c in (0, 0.8, 10):
            with self.subTest(c=c):
                r = irfbsm_relaxed_mu(**self.parameters(), c=c)
                values = np.array(list(r["gamma_history"].values()))
                self.assertTrue(np.all(np.isfinite(values)))
                self.assertTrue(np.all(values > 0))
                self.assertTrue(np.all(np.diff(values) <= 0))
                for k, value in r["mu_k_history"].items():
                    self.assertEqual(value, c/(k+1)**2)
        r = irfbsm(**self.parameters())
        self.assertTrue(np.all(np.diff(list(r["gamma_history"].values())) <= 0))

    def test_zero_denominator_retains_gamma(self):
        for solver, extra in ((irfbsm, {}), (irfbsm_relaxed_mu, {"c": 0.8})):
            with self.subTest(solver=solver.__name__):
                r = solver(**self.parameters(B=lambda x: np.zeros_like(x), max_iter=1), **extra)
                self.assertEqual(r["gamma_next_history"][1], 1.2)

    def test_min_retains_small_gamma(self):
        original = irfbsm(**self.parameters(gamma=0.01))
        relaxed = irfbsm_relaxed_mu(**self.parameters(gamma=0.01), c=0.8)
        for k in original["res"]:
            np.testing.assert_array_equal(original["res"][k], relaxed["res"][k])
        self.assertTrue(all(g == 0.01 for g in relaxed["gamma_history"].values()))

    def test_min_reduces_gamma(self):
        original = irfbsm(**self.parameters(max_iter=1))
        relaxed = irfbsm_relaxed_mu(**self.parameters(max_iter=1), c=0.8)
        self.assertLess(original["gamma_next_history"][1], relaxed["gamma_next_history"][1])
        self.assertLess(relaxed["gamma_next_history"][1], 1.2)
        np.testing.assert_array_equal(original["x"], relaxed["x"])

    def test_mu_effective_above_one_not_clipped(self):
        # Chỉ kiểm tra số học exploratory; không tuyên bố bảo đảm hội tụ.
        r = irfbsm_relaxed_mu(**self.parameters(max_iter=1), c=10)
        self.assertEqual(r["mu_history"][1], 3.0)
        kw = self.parameters()
        w = kw["x0"]+kw["alpha"]*(kw["x0"]-kw["x_minus1"])
        y = kw["prox"](w-kw["gamma"]*kw["B"](w), kw["gamma"])
        ratio = np.linalg.norm(w-y)/np.linalg.norm(kw["B"](w)-kw["B"](y))
        self.assertEqual(r["gamma_next_history"][1], min(1.2, 3.0*ratio))
        self.assertNotEqual(r["gamma_next_history"][1], min(1.2, ratio))


if __name__ == "__main__":
    unittest.main()
