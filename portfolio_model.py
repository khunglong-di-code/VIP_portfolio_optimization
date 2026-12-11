"""Mô hình danh mục không bán khống (1.9) của Sơn dưới dạng 0 ∈ A(x)+B(x).

    min_x  f(x) + lambda_reg*||x||_1 + indicator_C(x)
    f(x)   = ||R@x - rho*1_T||_2**2 / T
    C      = {x : sum(x)=1, mean_returns@x=rho, x>=0}

B = ∇f(x) = (2/T) R.T (R x - rho 1_T), L = (2/T)||R||_2**2.
Trên C, ||x||_1 = sum(x) = 1, nên lambda_reg*||x||_1 là hằng số lambda_reg:
A = ∂(lambda_reg||.||_1 + indicator_C) và J_(gamma A) = projection_C với mọi
gamma, lambda_reg (đã được người dùng duyệt 2026-12-11). lambda_reg chỉ cộng
hằng vào objective, không tạo thưa và không đổi tập nghiệm.

Phép chiếu lên C giải chính xác: chiếu simplex bằng sắp xếp lồng trong Brent
cho nhân tử thứ hai; không gọi solver QP bên ngoài (solver độc lập chỉ dùng để kiểm chứng).
"""
from dataclasses import dataclass, field

import numpy as np

from common_libs import check_vector


class ProjectionError(RuntimeError):
    """Phép chiếu không đạt độ chính xác yêu cầu (solver ghi computational_error)."""


def _constraint_rows(mean_returns, rho):
    """Hai đẳng thức tương đương, d chuẩn hóa độ dài 1 để ngưỡng sai số không phụ thuộc thang mean_returns.

    sum(x)=1 và mean_returns@x=rho  <=>  sum(x)=1 và d@x=0 với
    d=(mean_returns-rho)/||mean_returns-rho||.
    """
    d = mean_returns - rho
    norm_d = float(np.linalg.norm(d))
    if not np.isfinite(norm_d) or norm_d <= 1e-14 * max(1.0, abs(rho)):
        raise ValueError("Hai đẳng thức phụ thuộc tuyến tính (mean_returns gần như hằng).")
    if not (mean_returns.min() <= rho <= mean_returns.max()):
        raise ValueError("rho nằm ngoài [min(mean_returns), max(mean_returns)]: C rỗng.")
    A = np.vstack([np.ones_like(mean_returns), d / norm_d])
    b = np.array([1.0, 0.0])
    return A, b, norm_d


def project_simplex(v):
    """Chiếu lên simplex {x>=0, sum(x)=1} bằng sắp xếp (Held–Wolfe–Crowder / Duchi)."""
    u = np.sort(v)[::-1]
    css = np.cumsum(u) - 1.0
    idx = np.arange(1, v.size + 1)
    k = idx[u - css / idx > 0][-1]
    tau = css[k - 1] / k
    return np.maximum(v - tau, 0.0)


def project_simplex_affine(z, mean_returns, rho, *, tol=1e-12, max_expand=200):
    """Chiếu z lên C={x>=0, sum(x)=1, mean_returns@x=rho}.

    Viết hai đẳng thức tương đương sum(x)=1, d@x=0, d=(mean_returns-rho)/||.||.
    Với nhân tử nu2 cố định, x(nu2)=project_simplex(z - nu2*d) là nghiệm đúng của
    Lagrangian riêng phần. h(nu2)=d@x(nu2) liên tục, không tăng (đạo hàm của hàm
    đối ngẫu lồi), h(-inf)=max(d)>0>min(d)=h(+inf) vì rho nằm trong miền. Tìm
    nghiệm h=0 bằng Brent. KKT thỏa theo cấu trúc; chỉ còn sai số |d@x| <= tol*max(1,||z||_inf).
    """
    from scipy.optimize import brentq

    z = check_vector(z, None, "z")
    mean_returns = check_vector(mean_returns, z.shape, "mean_returns")
    A, _, _ = _constraint_rows(mean_returns, float(rho))
    d = A[1]
    h = lambda nu2: float(d @ project_simplex(z - nu2 * d))

    tol = tol * max(1.0, float(np.max(np.abs(z))))  # sai số làm tròn tỉ lệ với thang z
    h0 = h(0.0)
    if abs(h0) <= tol:
        return project_simplex(z), dict(root_iterations=0, equality_residual=abs(h0))
    # Mở rộng khoảng chứa nghiệm theo hướng đúng dấu (h không tăng).
    step = max(1.0, float(np.max(np.abs(z))))
    lo, hi = (0.0, step) if h0 > 0 else (-step, 0.0)
    for _ in range(max_expand):
        if h(lo) >= 0 >= h(hi):
            break
        if h0 > 0:
            lo, hi = hi, hi * 2
        else:
            lo, hi = lo * 2, lo
    else:
        raise ProjectionError("Không tìm được khoảng chứa nhân tử cho phép chiếu lên C.")
    nu2, rr = brentq(h, lo, hi, xtol=1e-300, rtol=4 * np.finfo(float).eps, maxiter=500, full_output=True)
    x = project_simplex(z - nu2 * d)
    res = abs(float(d @ x))
    if not np.isfinite(res) or res > tol:
        raise ProjectionError(f"Phép chiếu lên C không hội tụ: phần dư đẳng thức {res:.3e}.")
    return x, dict(root_iterations=int(rr.iterations), equality_residual=res)


@dataclass
class PortfolioProblem:
    """Một cửa sổ huấn luyện; mọi đại lượng chỉ tính từ R_train."""
    R: np.ndarray
    lambda_reg: float = 0.0
    asset_ids: tuple = ()
    projection_tol: float = 1e-12
    mean_returns: np.ndarray = field(init=False)
    rho: float = field(init=False)
    T: int = field(init=False)
    n: int = field(init=False)
    L: float = field(init=False)
    n_projection_calls: int = field(init=False, default=0)
    max_root_iterations: int = field(init=False, default=0)

    def __post_init__(self):
        R = np.asarray(self.R, dtype=float)
        if R.ndim != 2 or not np.isfinite(R).all():
            raise ValueError("R phải là ma trận hữu hạn T x n.")
        if not np.isfinite(self.lambda_reg) or self.lambda_reg < 0:
            raise ValueError("lambda_reg phải không âm hữu hạn.")
        self.R = R
        self.T, self.n = R.shape
        self.mean_returns = R.mean(axis=0)
        self.rho = float(np.mean(self.mean_returns))  # lợi suất kỳ vọng của 1/N
        self.L = float(2.0 / self.T * np.linalg.norm(R, ord=2) ** 2)
        _constraint_rows(self.mean_returns, self.rho)  # kiểm tra C khác rỗng, không suy biến

    @property
    def x_equal(self):
        return np.full(self.n, 1.0 / self.n)

    def B(self, x):
        return (2.0 / self.T) * (self.R.T @ (self.R @ x - self.rho))

    def f(self, x):
        r = self.R @ x - self.rho
        return float(r @ r) / self.T

    def objective(self, x):
        """f(x) + lambda_reg*||x||_1 (không kèm indicator; dùng r_feas cho khả thi)."""
        return self.f(x) + self.lambda_reg * float(np.sum(np.abs(x)))

    def project(self, z):
        x, info = project_simplex_affine(z, self.mean_returns, self.rho, tol=self.projection_tol)
        self.n_projection_calls += 1
        self.max_root_iterations = max(self.max_root_iterations, info["root_iterations"])
        return x

    def prox(self, z, gamma):
        """J_(gamma A)(z) = projection_C(z), độc lập gamma và lambda_reg trên C."""
        if not np.isfinite(gamma) or gamma <= 0:
            raise ValueError("gamma phải dương hữu hạn.")
        return self.project(z)
