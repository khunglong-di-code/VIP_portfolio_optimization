"""Giai đoạn 4: mô hình danh mục, phép chiếu, dữ liệu, nghiệm tham chiếu."""
import unittest

import numpy as np
from scipy.optimize import minimize

from experiments.portfolio_data import load_dataset, missing_summary, window
from experiments.reference_solver import kkt_certificate, reference_solution
from portfolio_model import PortfolioProblem, project_simplex, project_simplex_affine


def slsqp_projection(z, m, rho):
    n = z.size
    res = minimize(lambda x: .5 * np.sum((x - z) ** 2), np.full(n, 1 / n), jac=lambda x: x - z,
                   method="SLSQP", bounds=[(0, None)] * n,
                   constraints=[dict(type="eq", fun=lambda x: x.sum() - 1),
                                dict(type="eq", fun=lambda x: m @ x - rho)],
                   options=dict(ftol=1e-15, maxiter=1000))
    return res.x


def random_problem(rng, T=40, n=8):
    R = rng.normal(0.01, 0.05, size=(T, n))
    return PortfolioProblem(R, lambda_reg=1e-3)


class ProjectionTests(unittest.TestCase):
    def test_simplex_projection_matches_definition(self):
        rng = np.random.default_rng(1)
        for _ in range(50):
            v = rng.normal(scale=rng.choice([.01, 1, 100]), size=7)
            x = project_simplex(v)
            self.assertAlmostEqual(x.sum(), 1, places=12)
            self.assertGreaterEqual(x.min(), 0)
            # KKT: v - x = tau trên support, v - x <= tau ngoài support
            S = x > 0
            tau = np.mean((v - x)[S])
            np.testing.assert_allclose((v - x)[S], tau, atol=1e-10)
            self.assertTrue(np.all(v[~S] <= tau + 1e-12))

    def test_projection_onto_C_matches_independent_solver_and_kkt(self):
        rng = np.random.default_rng(2)
        for _ in range(20):
            P = random_problem(rng)
            z = P.x_equal + rng.normal(scale=.5, size=P.n)
            x, info = project_simplex_affine(z, P.mean_returns, P.rho)
            ref = slsqp_projection(z, P.mean_returns, P.rho)
            np.testing.assert_allclose(x, ref, atol=1e-6)
            # SLSQP chỉ khả thi xấp xỉ nên objective có thể thấp hơn ~1e-10
            self.assertLessEqual(.5 * np.sum((x - z) ** 2), .5 * np.sum((ref - z) ** 2) + 1e-8)
            self.assertLess(abs(x.sum() - 1), 1e-12)
            self.assertLess(abs(P.mean_returns @ x - P.rho), 1e-12)
            self.assertGreaterEqual(x.min(), 0)
            # Đặc trưng phép chiếu: <z - x, c - x> <= 0 với mọi c thuộc C
            self.assertLessEqual((z - x) @ (P.x_equal - x), 1e-12)
            self.assertLessEqual((z - x) @ (ref - x), 1e-8)  # ref chỉ khả thi xấp xỉ

    def test_projection_nonexpansive_idempotent_and_extreme_scales(self):
        rng = np.random.default_rng(3)
        P = random_problem(rng, n=20)
        for scale in (1e-8, 1e-3, 1, 1e3, 1e6):
            z1, z2 = P.x_equal + rng.normal(scale=scale, size=(2, P.n))
            p1, p2 = P.project(z1), P.project(z2)
            self.assertLessEqual(np.linalg.norm(p1 - p2), np.linalg.norm(z1 - z2) + 1e-12)
            np.testing.assert_allclose(P.project(p1), p1, atol=1e-10)  # sai số ~1e-12*max(1,|z|)
        x_eq = P.project(P.x_equal)
        np.testing.assert_allclose(x_eq, P.x_equal, atol=1e-14)

    def test_prox_independent_of_gamma_and_lambda(self):
        rng = np.random.default_rng(4)
        R = rng.normal(0.01, 0.05, size=(30, 6))
        z = rng.normal(size=6)
        outputs = [PortfolioProblem(R, lambda_reg=lam).prox(z, g) for lam in (0, 1e-3, 5) for g in (1e-4, 1, 1e3)]
        for o in outputs[1:]:
            np.testing.assert_array_equal(o, outputs[0])
        with self.assertRaises(ValueError):
            PortfolioProblem(R).prox(z, 0.0)

    def test_infeasible_or_degenerate_constraints_raise(self):
        R = np.tile(np.array([.01, .02, .03]), (12, 1))
        P = PortfolioProblem(R)
        with self.assertRaises(ValueError):
            project_simplex_affine(np.zeros(3), P.mean_returns, 0.5)  # rho ngoài [min,max]
        with self.assertRaises(ValueError):
            PortfolioProblem(np.full((12, 3), .01))  # mean_returns hằng: hai đẳng thức phụ thuộc


class ModelTests(unittest.TestCase):
    def test_gradient_lipschitz_and_constant_l1(self):
        rng = np.random.default_rng(5)
        P = random_problem(rng)
        x, v = rng.normal(size=P.n), rng.normal(size=P.n)
        h = 1e-6
        fd = (P.f(x + h * v) - P.f(x - h * v)) / (2 * h)
        self.assertAlmostEqual(fd, P.B(x) @ v, delta=1e-7 * max(1, abs(fd)))
        self.assertAlmostEqual(P.L, np.linalg.eigvalsh(2 / P.T * P.R.T @ P.R).max(), places=12)
        a, b = rng.normal(size=(2, P.n))
        self.assertLessEqual(np.linalg.norm(P.B(a) - P.B(b)), P.L * np.linalg.norm(a - b) * (1 + 1e-12))
        xc = P.project(rng.normal(size=P.n))
        self.assertAlmostEqual(P.objective(xc) - P.f(xc), P.lambda_reg, places=14)
        self.assertAlmostEqual(P.rho, P.mean_returns @ P.x_equal, places=15)

    def test_reference_solvers_agree_and_certify_kkt(self):
        rng = np.random.default_rng(6)
        P = random_problem(rng, T=50, n=10)
        ref = reference_solution(P.R, P.mean_returns, P.rho)
        self.assertTrue(ref["unique"])
        self.assertLess(ref["solver_agreement_inf"], 1e-6)
        kkt = ref["best"]["kkt"]
        self.assertLess(kkt["stationarity"], 1e-6)
        self.assertLess(kkt["dual_feasibility"], 1e-6)
        self.assertLess(kkt["primal_feasibility"], 1e-8)
        # Điểm bất động của FB với projection độc lập tại x*: ||x - P(x - B x / L)|| nhỏ
        x = ref["best"]["x"]
        self.assertLess(np.linalg.norm(x - P.project(x - P.B(x) / P.L)), 1e-6)

    def test_kkt_certificate_detects_non_optimal_point(self):
        rng = np.random.default_rng(7)
        P = random_problem(rng, T=50, n=10)
        kkt = kkt_certificate(P.x_equal, P.R, P.mean_returns, P.rho)
        self.assertGreater(kkt["stationarity"], 1e-3)


class DataTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.data = {name: load_dataset(name) for name in ("FF10", "FF48", "FF100")}

    def test_manifest_units_and_fill_zero_policy(self):
        for name, (returns, mask, info) in self.data.items():
            self.assertEqual(returns.shape[1], info["n_assets"])
            self.assertTrue(np.isfinite(returns.values).all())
            self.assertTrue((returns.values[mask.values] == 0).all())
            self.assertLess(np.abs(returns.values).max(), 10)  # decimal, không phải %
            self.assertEqual(len(info["sha256"]), 64)
        ff100 = missing_summary(self.data["FF100"][1], "1971-07", "2006-06")
        self.assertEqual(ff100["cells"], 136)
        self.assertEqual(ff100["columns"], {"ME7 BM10": 12, "ME10 BM8": 24, "ME10 BM9": 24, "BIG HiBM": 76})
        for name in ("FF10", "FF48"):
            self.assertEqual(missing_summary(self.data[name][1], "1971-07", "2006-06")["cells"], 0)

    def test_window_calendar_and_no_overlap(self):
        returns = self.data["FF10"][0]
        w = window(returns, "1971-07", "1976-06", "1976-07", "1977-06")
        self.assertEqual(w["R_train"].shape, (60, 10))
        self.assertEqual(w["R_test"].shape, (12, 10))
        self.assertEqual(w["train_months"][-1], "1976-06")
        self.assertEqual(w["test_months"][0], "1976-07")
        with self.assertRaises(ValueError):
            window(returns, "1971-07", "1976-06", "1976-06", "1977-05")


if __name__ == "__main__":
    unittest.main()
