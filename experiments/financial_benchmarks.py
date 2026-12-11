"""Benchmark tài chính Giai đoạn 8B: GMV, IVP, Ledoit–Wolf shrinkage GMV (không bán khống).

Tất cả chỉ dùng R_train (T x N, decimal). Không có ràng buộc lợi suất mục tiêu.

* Covariance mẫu: Sigma = Xc.T @ Xc / (T-1), Xc = R_train - mean (ddof=1).
  GMV: min x'Sigma x s.t. sum x = 1, x >= 0. Không nghịch đảo Sigma (FF100: T=60<N);
  giải dưới dạng ||Xc x||^2/(T-1) (luôn PSD).
* IVP: w_i = (1/std_i)/sum_j(1/std_j), std ddof=1. Nếu std_i <= ZERO_VOL thì báo lỗi
  (cần người dùng quyết định), không thêm epsilon.
* Ledoit–Wolf (2004, J. Multivariate Anal. 88:365–411, "A well-conditioned estimator
  for large-dimensional covariance matrices"), mục tiêu F = m I:
      S = Xc.T Xc / T (chuẩn hóa 1/T như bài báo), m = tr(S)/N,
      d2 = ||S - m I||_F^2 / N,
      b2_bar = (1/T^2) sum_t ||x_t x_t' - S||_F^2 / N, b2 = min(b2_bar, d2),
      delta = b2/d2,  Sigma_shrink = (1-delta) S + delta m I.
  Lưu ý: bài báo không có trong thư mục reference/ (nguồn còn thiếu); công thức đối chiếu
  bằng test độc lập (tính bằng vòng lặp) trong tests/test_stage8b.py.
"""
import numpy as np
from scipy.optimize import minimize

ZERO_VOL = 1e-12


def center(R):
    R = np.asarray(R, dtype=float)
    return R - R.mean(axis=0)


def sample_cov(R):
    Xc = center(R)
    return Xc.T @ Xc / (R.shape[0] - 1)


def ledoit_wolf(R):
    Xc = center(R)
    T, N = Xc.shape
    S = Xc.T @ Xc / T
    m = np.trace(S) / N
    d2 = np.sum((S - m * np.eye(N)) ** 2) / N
    # sum_t ||x_t x_t' - S||_F^2 = sum_t ||x_t||^4 - T ||S||_F^2  (vì sum_t x_t x_t' = T S)
    sq = np.sum(Xc ** 2, axis=1)
    b2_bar = (np.sum(sq ** 2) - T * np.sum(S ** 2)) / (T ** 2) / N
    b2 = min(b2_bar, d2)
    delta = float(b2 / d2) if d2 > 0 else 1.0
    return dict(delta=delta, m=float(m), S=S, Sigma=(1 - delta) * S + delta * m * np.eye(N))


def ivp(R):
    std = np.asarray(R, dtype=float).std(axis=0, ddof=1)
    if np.any(std <= ZERO_VOL):
        raise ValueError(f"IVP: tài sản có độ biến động ~0 tại chỉ số {np.where(std <= ZERO_VOL)[0].tolist()}")
    w = (1.0 / std) / np.sum(1.0 / std)
    return w, dict(min_std=float(std.min()), max_std=float(std.max()))


def gmv_kkt(x, Sigma, support_tol=1e-9):
    """KKT của min x'Σx, sum x=1, x>=0: g=2Σx; g_S = ν, g_i >= ν ngoài S."""
    g = 2 * Sigma @ x
    S = x > support_tol
    nu = float(np.mean(g[S])) if S.any() else float(g.min())
    red = g - nu
    scale = max(float(np.max(np.abs(g))), 1e-300)
    return dict(stationarity=float(np.max(np.abs(red[S])) / scale) if S.any() else None,
                dual_feasibility=float(max(0.0, -red[~S].min()) / scale) if (~S).any() else 0.0,
                complementarity=float(np.max(np.abs(x[~S] * red[~S]))) if (~S).any() else 0.0,
                primal_feasibility=float(abs(x.sum() - 1) + np.abs(np.minimum(x, 0)).sum()),
                support_size=int(S.sum()))


def _clarabel(F, ridge):
    """min ||F x||^2 + ridge ||x||^2, sum x = 1, x >= 0 (F hệ số đã chia sẵn)."""
    try:
        import cvxpy as cp
    except ImportError:
        return None
    n = F.shape[1]
    x = cp.Variable(n)
    obj = cp.sum_squares(F @ x) + (ridge * cp.sum_squares(x) if ridge > 0 else 0)
    prob = cp.Problem(cp.Minimize(obj), [cp.sum(x) == 1, x >= 0])
    prob.solve(solver=cp.CLARABEL, tol_gap_abs=1e-14, tol_gap_rel=1e-14, tol_feas=1e-14, max_iter=500)
    return dict(solver="CLARABEL", status=prob.status, x=np.asarray(x.value, dtype=float))


def _slsqp(Sigma):
    n = Sigma.shape[0]
    scale = 1.0 / max(float(np.ones(n) @ Sigma @ np.ones(n)) / n ** 2, 1e-300)
    res = minimize(lambda x: scale * float(x @ Sigma @ x), np.full(n, 1.0 / n),
                   jac=lambda x: 2 * scale * (Sigma @ x), method="SLSQP", bounds=[(0, None)] * n,
                   constraints=[dict(type="eq", fun=lambda x: x.sum() - 1, jac=lambda x: np.ones(n))],
                   options=dict(ftol=1e-16, maxiter=5000))
    return dict(solver="SLSQP", status="optimal" if res.success else res.message, x=np.asarray(res.x, dtype=float))


def solve_gmv(R, shrink=False):
    """Trả về x và chẩn đoán. shrink=True dùng Σ Ledoit–Wolf."""
    T = R.shape[0]
    Xc = center(R)
    info = {}
    if shrink:
        lw = ledoit_wolf(R)
        Sigma, info["delta"], info["lw_m"] = lw["Sigma"], lw["delta"], lw["m"]
        F, ridge = np.sqrt((1 - lw["delta"]) / T) * Xc, lw["delta"] * lw["m"]
    else:
        Sigma = Xc.T @ Xc / (T - 1)
        F, ridge = Xc / np.sqrt(T - 1), 0.0
    eig = np.linalg.eigvalsh(Sigma)
    info.update(min_eig=float(eig.min()), max_eig=float(eig.max()), rank=int(np.linalg.matrix_rank(Xc)))
    cands = [c for c in (_clarabel(F, ridge), _slsqp(Sigma)) if c is not None]
    for c in cands:
        c["objective"] = float(c["x"] @ Sigma @ c["x"])
        c["kkt"] = gmv_kkt(c["x"], Sigma)
        k = c["kkt"]
        c["kkt_max"] = max(k["stationarity"] or 0.0, k["dual_feasibility"], k["primal_feasibility"])
    feas = [c for c in cands if c["kkt"]["primal_feasibility"] < 1e-8]
    if not feas:
        raise RuntimeError("GMV: không bộ giải nào khả thi.")
    best = min(feas, key=lambda c: c["kkt_max"])
    objs = [c["objective"] for c in feas]
    info.update(solver=best["solver"], status=best["status"], objective=best["objective"],
                kkt_max=best["kkt_max"], support=best["kkt"]["support_size"],
                objective_spread=float(max(objs) - min(objs)),
                solver_agreement=float(np.max(np.abs(feas[0]["x"] - feas[-1]["x"]))))
    return best["x"], info
