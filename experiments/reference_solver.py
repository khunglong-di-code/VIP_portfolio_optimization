"""Nghiệm tham chiếu độc lập cho mô hình danh mục không bán khống.

Không dùng projection/solver của dự án. Hai bộ giải:
  * CLARABEL (interior point, qua CVXPY) nếu cài được;
  * SciPy SLSQP (SQP) với gradient giải tích.
Chứng nhận KKT độc lập: trên support S, grad_S = nu1 + nu2*mean_returns_S
(bình phương tối thiểu); ngoài S, grad_i - nu1 - nu2*mean_returns_i >= 0.
"""
import numpy as np
from scipy.optimize import minimize


def _objective_parts(R, rho):
    T = R.shape[0]
    f = lambda x: float(np.sum((R @ x - rho) ** 2)) / T
    g = lambda x: (2.0 / T) * (R.T @ (R @ x - rho))
    return f, g


def solve_clarabel(R, mean_returns, rho):
    try:
        import cvxpy as cp
    except ImportError:
        return None
    T, n = R.shape
    x = cp.Variable(n)
    prob = cp.Problem(cp.Minimize(cp.sum_squares(R @ x - rho) / T),
                      [cp.sum(x) == 1, mean_returns @ x == rho, x >= 0])
    prob.solve(solver=cp.CLARABEL, tol_gap_abs=1e-14, tol_gap_rel=1e-14,
               tol_feas=1e-14, max_iter=500)
    return dict(solver="CLARABEL", status=prob.status, x=np.asarray(x.value, dtype=float))


def solve_slsqp(R, mean_returns, rho, x0=None):
    T, n = R.shape
    f, g = _objective_parts(R, rho)
    scale = 1.0 / max(f(np.full(n, 1.0 / n)), 1e-300)  # đưa objective về bậc 1 cho ftol
    x0 = np.full(n, 1.0 / n) if x0 is None else x0
    res = minimize(lambda x: scale * f(x), x0, jac=lambda x: scale * g(x), method="SLSQP",
                   bounds=[(0, None)] * n,
                   constraints=[dict(type="eq", fun=lambda x: np.sum(x) - 1, jac=lambda x: np.ones(n)),
                                dict(type="eq", fun=lambda x: mean_returns @ x - rho, jac=lambda x: mean_returns)],
                   options=dict(ftol=1e-16, maxiter=5000))
    return dict(solver="SLSQP", status="optimal" if res.success else res.message, x=np.asarray(res.x, dtype=float))


def kkt_certificate(x, R, mean_returns, rho, support_tol=1e-9):
    """Phần dư KKT độc lập (không dùng projection của dự án)."""
    _, g = _objective_parts(R, rho)
    grad = g(x)
    S = x > support_tol
    M = np.column_stack([np.ones(S.sum()), mean_returns[S]])
    nu, *_ = np.linalg.lstsq(M, grad[S], rcond=None)
    reduced = grad - nu[0] - nu[1] * mean_returns
    scale = max(float(np.max(np.abs(grad))), 1e-300)
    return dict(
        stationarity=float(np.max(np.abs(reduced[S])) / scale) if S.any() else None,
        dual_feasibility=float(max(0.0, -reduced[~S].min()) / scale) if (~S).any() else 0.0,
        complementarity=float(np.max(np.abs(x[~S] * reduced[~S]))) if (~S).any() else 0.0,
        primal_feasibility=float(abs(np.sum(x) - 1) + abs(mean_returns @ x - rho) + np.abs(np.minimum(x, 0)).sum()),
        support_size=int(S.sum()), nu=nu.tolist())


def reference_solution(R, mean_returns, rho):
    """Chạy cả hai bộ giải; chọn nghiệm khả thi có sai số KKT lớn nhất nhỏ nhất.

    Không chọn theo objective: nghiệm vi phạm ràng buộc nhẹ có thể có objective thấp hơn.
    """
    f, _ = _objective_parts(R, rho)
    candidates = [c for c in (solve_clarabel(R, mean_returns, rho), solve_slsqp(R, mean_returns, rho)) if c is not None]
    for c in candidates:
        c["objective"] = f(c["x"])
        c["kkt"] = kkt_certificate(c["x"], R, mean_returns, rho)
    feasible = [c for c in candidates if c["kkt"]["primal_feasibility"] < 1e-8]
    if not feasible:
        raise RuntimeError("Không bộ giải tham chiếu nào khả thi.")
    best = min(feasible, key=lambda c: max(c["kkt"]["stationarity"] or 0.0, c["kkt"]["dual_feasibility"],
                                              c["kkt"]["primal_feasibility"]))
    best["kkt_max_error"] = max(best["kkt"]["stationarity"] or 0.0, best["kkt"]["dual_feasibility"], best["kkt"]["primal_feasibility"])
    rank = int(np.linalg.matrix_rank(R))
    return dict(best=best, candidates=candidates, rank_R=rank, unique=rank == R.shape[1],
                solver_agreement_inf=float(np.max(np.abs(candidates[0]["x"] - candidates[-1]["x"]))) if len(candidates) > 1 else None,
                objective_spread=float(max(c["objective"] for c in candidates) - min(c["objective"] for c in candidates)))
